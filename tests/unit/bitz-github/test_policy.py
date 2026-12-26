"""方針ファイルの検証と、省いた値の補いの単体試験（REQ-016 AC-05〜AC-07、規範 §4、§5.2）。

期待値は規範 `plugins/bitz-github/spec/01_policy.md` の表と組合せの規則から決める。
"""

from pathlib import Path
import sys
import tomllib
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.policy import read_policy  # noqa: E402

HEADER = 'schemaVersion = "1.0"\n'
OPERATIONS = ("push", "createPullRequest", "updateBranch", "rerunChecks", "merge", "createIssue", "label",
              "replyTemplate", "replyCustom", "closeIssue")
BOOLEAN_KEYS = (
    "branch.allowForcePush", "branch.allowDeletion", "branch.deleteAfterMerge", "merge.requirePullRequest",
    "merge.requireUpToDate", "actions.canApprovePullRequests", "security.secretScanning", "security.pushProtection",
    "security.dependencyAlerts", "security.privateVulnerabilityReporting",
)


def read(text: str, header: str = HEADER):
    return read_policy((header + text).encode("utf-8"))


class PolicyCase(unittest.TestCase):
    def assert_accepts(self, text: str) -> dict:
        result = read(text)
        self.assertIsInstance(result, dict, f"{text!r}: {result}")
        return result

    def assert_rejects(self, text: str, *expected: tuple[str, str | None], header: str = HEADER) -> list:
        """誤りの `code` と `key` の組が、並び順まで `expected` と一致し、どれにも理由がある。"""
        result = read(text, header)
        self.assertIsInstance(result, list, f"{text!r} が正しい方針になりました")
        self.assertEqual([(p.code, p.key) for p in result], list(expected), f"{text!r}: {result}")
        for problem in result:
            self.assertTrue(problem.message)
        return result


class ContentTests(PolicyCase):
    """AC-05: 内容を TOML として読めない場合。"""

    def test_size_limit_is_16_kib(self):
        """上限ちょうどは読み、1バイト超えれば誤りとする。"""
        base = HEADER.encode()
        exact = base + b"#" * (16 * 1024 - len(base))
        self.assertEqual(len(exact), 16384)
        self.assertIsInstance(read_policy(exact), dict)
        self.assertEqual([p.code for p in read_policy(exact + b"#")], ["POLICY-TOO-LARGE"])

    def test_bom_and_non_utf8_are_encoding_errors(self):
        for content in (b"\xef\xbb\xbf" + HEADER.encode(), HEADER.encode() + b"# \xff\n",
                        HEADER.encode("utf-16")):
            with self.subTest(content=content[:8]):
                result = read_policy(content)
                self.assertEqual([(p.code, p.key) for p in result], [("POLICY-ENCODING", None)])

    def test_broken_toml_reports_the_position_without_the_content(self):
        """TOML の例外の文には、方針の内容が入ることがある。文を写さず、行と列だけを示す。"""
        for text in ("[SECRET]\n[SECRET]\n", "[a]\nSECRET.b = 1\n[a.SECRET]\n"):
            with self.subTest(text=text):
                with self.assertRaises(tomllib.TOMLDecodeError) as raised:
                    tomllib.loads(HEADER + text)
                self.assertIn("SECRET", str(raised.exception))  # 写せば漏れる入力であることの確認
                problem, = self.assert_rejects(text, ("POLICY-TOML", None))
                self.assertNotIn("SECRET", problem.message)
        problem, = self.assert_rejects("[merge]\nmethods = x\n", ("POLICY-TOML", None))
        self.assertIn("3行11列", problem.message)

    def test_unusual_toml_failures_are_toml_errors(self):
        """重複したキー、閉じない文字列、桁の多すぎる整数、深すぎる入れ子も、TOML の誤りとする。"""
        for text in ('schemaVersion = "1.0"\n', 'a = "', "a = 1" + "0" * 5000 + "\n", "a = " + "[" * 10000):
            with self.subTest(text=text[:20]):
                self.assert_rejects(text, ("POLICY-TOML", None))

    def test_crlf_and_comments_are_accepted(self):
        self.assertIsInstance(read_policy(b'# comment\r\nschemaVersion = "1.0"\r\n'), dict)


class StructureTests(PolicyCase):
    """AC-05: 規範にないキー、必須のキーの不足、表の型の違い。"""

    def test_schema_version_is_the_only_required_key(self):
        self.assert_accepts("")
        self.assert_rejects("", ("POLICY-KEY-MISSING", "schemaVersion"), header="")
        self.assert_rejects("", ("POLICY-VALUE", "schemaVersion"), header='schemaVersion = "1.1"\n')
        self.assert_rejects("", ("POLICY-TYPE", "schemaVersion"), header="schemaVersion = 1.0\n")

    def test_unknown_tables_and_keys_are_reported_once_at_their_place(self):
        self.assert_rejects("extra = 1\n", ("POLICY-KEY-UNKNOWN", "extra"))
        self.assert_rejects("[release]\npublish = true\n[release.more]\na = 1\n", ("POLICY-KEY-UNKNOWN", "release"))
        self.assert_rejects("[branch]\nname = 1\n", ("POLICY-KEY-UNKNOWN", "branch.name"))
        self.assert_rejects('[issue.labels]\nurgent = "x"\n', ("POLICY-KEY-UNKNOWN", "issue.labels.urgent"))
        self.assert_rejects("[Merge]\n", ("POLICY-KEY-UNKNOWN", "Merge"))

    def test_quoted_dotted_key_is_not_the_key_in_the_table(self):
        """引用符で囲んだ `"merge.methods"` は、表 `merge` のキーではない。"""
        self.assert_rejects('"merge.methods" = ["merge"]\n', ("POLICY-KEY-UNKNOWN", "merge.methods"))

    def test_operations_without_an_automation_key_are_unknown(self):
        """設定の適用、公開、起動と承認、外部の人のコードの実行、統合していない作業の削除は、知らないキーになる。"""
        for name in ("applySettings", "release", "publish", "dispatchWorkflow", "approveWorkflow", "runExternalCode",
                     "deleteUnmergedBranch"):
            for value in ("auto", "deny"):
                with self.subTest(name=name, value=value):
                    self.assert_rejects(f'[automation]\n{name} = "{value}"\n',
                                        ("POLICY-KEY-UNKNOWN", f"automation.{name}"))

    def test_table_written_as_another_type_is_a_type_error(self):
        for name in ("branch", "merge", "verify", "actions", "security", "files", "issue", "automation"):
            for text in (f"{name} = 1\n", f"{name} = []\n", f"[[{name}]]\n"):
                with self.subTest(text=text):
                    self.assert_rejects(text, ("POLICY-TYPE", name))
        self.assert_rejects('issue.labels = "bug"\n', ("POLICY-TYPE", "issue.labels"))

    def test_all_errors_are_reported_in_order(self):
        """AC-05: 見つけた誤りをすべて、`key`、`code` の順に示す。"""
        self.assert_rejects(
            '[security]\nsecretScanning = 1\n[merge]\nmethods = ["merge", "ff", 3]\nzzz = 1\n[branch]\nprefixes = []\n',
            ("POLICY-VALUE", "branch.prefixes"),
            ("POLICY-VALUE", "merge.methods[1]"),
            ("POLICY-TYPE", "merge.methods[2]"),
            ("POLICY-KEY-UNKNOWN", "merge.zzz"),
            ("POLICY-KEY-MISSING", "schemaVersion"),
            ("POLICY-TYPE", "security.secretScanning"),
            header="",
        )


class ValueTests(PolicyCase):
    """AC-05: 規範に合わない型と値。"""

    def check(self, key: str, accepted: list[str], rejected: dict[str, str | tuple[str, str]]) -> None:
        """`rejected` は、TOML の値から、`code` か、`code` と配列の要素の表記の組への対応。"""
        for value in accepted:
            with self.subTest(key=key, accepted=value):
                self.assert_accepts(f"{key} = {value}\n")
        for value, expected in rejected.items():
            with self.subTest(key=key, rejected=value):
                code, element = (expected, "") if isinstance(expected, str) else expected
                self.assert_rejects(f"{key} = {value}\n", (code, key + element))

    def test_booleans(self):
        for key in BOOLEAN_KEYS:
            self.check(key, ["true", "false"], dict.fromkeys(["0", "1", '"true"', "[]", "{}"], "POLICY-TYPE"))

    def test_integers_reject_booleans_and_floats(self):
        for key, low, high in (("merge.requiredApprovals", 0, 10), ("issue.needsInfoDays", 1, 365)):
            # `1.0` は、JSON Schema では整数になるが、TOML では小数なので型の違いとする
            self.check(key, [str(low), str(high)], {
                str(low - 1): "POLICY-VALUE", str(high + 1): "POLICY-VALUE",
                "true": "POLICY-TYPE", "false": "POLICY-TYPE", "1.0": "POLICY-TYPE", '"1"': "POLICY-TYPE",
            })

    def test_choices(self):
        choices = {
            "actions.defaultPermissions": ["read", "write"],
            "actions.allowedActions": ["all", "local_only", "selected"],
            "branch.nameStyle": ["kebab", "any"],
            "worktree.use": ["when-needed", "always", "never"],
            **{f"automation.{name}": ["auto", "ask", "deny"] for name in OPERATIONS},
        }
        for key, values in choices.items():
            self.check(key, [f'"{value}"' for value in values], {
                '"other"': "POLICY-VALUE", '""': "POLICY-VALUE", f'"{values[0].upper()}"': "POLICY-VALUE",
                f'"{values[0]}\\n"': "POLICY-VALUE", "true": "POLICY-TYPE", f'["{values[0]}"]': "POLICY-TYPE",
            })

    def test_branch_prefixes(self):
        self.check("branch.prefixes", ['["feat/"]', '["0a._-/", "b/"]'], {
            "[]": "POLICY-VALUE", '"feat/"': "POLICY-TYPE",
            '["feat"]': ("POLICY-VALUE", "[0]"), '["ok/", "Feat/"]': ("POLICY-VALUE", "[1]"),
            '["a/b/"]': ("POLICY-VALUE", "[0]"), '["-a/"]': ("POLICY-VALUE", "[0]"), '["/"]': ("POLICY-VALUE", "[0]"),
            '["feat/\\n"]': ("POLICY-VALUE", "[0]"), "[1]": ("POLICY-TYPE", "[0]"),
            '["a/", "b/", "a/"]': ("POLICY-VALUE", "[2]"),
        })

    def test_worktree_directory(self):
        """規範 01 §4: 空、`.`、`..`、`.git`（大文字と小文字を区別しない）の成分と、バックスラッシュを含まない相対パス。"""
        self.check("worktree.directory", ['".worktrees"', '"a b/c"', '".github/x"', '"x.git"'], {
            **{f'"{value}"': "POLICY-VALUE" for value in (
                "", "/a", "a/", "a//b", ".", "..", "a/../b", "./a", ".git", ".git/x", "a/.GIT", ".Git/x", "a\\\\b", "a\\n")},
            "true": "POLICY-TYPE", '["a"]': "POLICY-TYPE"})

    def test_bypass_actors(self):
        self.check("branch.bypassActors", [
            "[]", '["OrganizationAdmin", "DeployKey", "RepositoryRole:5", "Team:10", "Integration:1", "User:7"]',
            '["Team:1", "Integration:1"]',
        ], {
            '["Team:0"]': ("POLICY-VALUE", "[0]"), '["Team:01"]': ("POLICY-VALUE", "[0]"),
            '["Team:"]': ("POLICY-VALUE", "[0]"), '["Team"]': ("POLICY-VALUE", "[0]"),
            '["OrganizationAdmin:1"]': ("POLICY-VALUE", "[0]"), '["DeployKey:1"]': ("POLICY-VALUE", "[0]"),
            '["Team:-1"]': ("POLICY-VALUE", "[0]"), '["Team:１"]': ("POLICY-VALUE", "[0]"),
            '["User:0"]': ("POLICY-VALUE", "[0]"), '["User:octocat"]': ("POLICY-VALUE", "[0]"),
            '["Role:1"]': ("POLICY-VALUE", "[0]"), '["DeployKey", "DeployKey"]': ("POLICY-VALUE", "[1]"),
            "[5]": ("POLICY-TYPE", "[0]"), "true": "POLICY-TYPE",
        })

    def test_merge_methods(self):
        self.check("merge.methods", ['["merge"]', '["rebase", "squash", "merge"]'], {
            "[]": "POLICY-VALUE", '"merge"': "POLICY-TYPE", '["fast-forward"]': ("POLICY-VALUE", "[0]"),
            '["merge", "merge"]': ("POLICY-VALUE", "[1]"), "[true]": ("POLICY-TYPE", "[0]"),
        })

    def test_required_checks(self):
        longest = "あ" * 200
        self.check("merge.requiredChecks", ["[]", '["test", "Coreの単体試験 / x"]', f'["{longest}"]'], {
            '[""]': ("POLICY-VALUE", "[0]"), f'["{longest}い"]': ("POLICY-VALUE", "[0]"),
            '[" a"]': ("POLICY-VALUE", "[0]"), '["a\u3000"]': ("POLICY-VALUE", "[0]"),
            '["a\\tb"]': ("POLICY-VALUE", "[0]"), '["a", "a"]': ("POLICY-VALUE", "[1]"),
        })

    def test_verify_commands(self):
        self.check("verify.commands", [
            "[]", '[["make"]]', '[["test", "-v", "-v", ""], ["test"]]',
        ], {
            '["make"]': ("POLICY-TYPE", "[0]"), "[[]]": ("POLICY-VALUE", "[0]"),
            '[["a"], [""]]': ("POLICY-VALUE", "[1][0]"), '[["a", 1]]': ("POLICY-TYPE", "[0][1]"),
            '[["a", "\\u001b"]]': ("POLICY-VALUE", "[0][1]"), '[["a", "b"], ["c"], ["a", "b"]]': ("POLICY-VALUE", "[2]"),
            '"make"': "POLICY-TYPE",
        })

    def test_required_files(self):
        self.check("files.required", ["[]", '["LICENSE", ".github/x.md", "a b/…c", "..a/b.."]'], {
            f'["{value}"]': ("POLICY-VALUE", "[0]")
            for value in ("", "/etc/passwd", "a//b", "a/", "./a", "a/../b", "..", ".", "a\\\\b", "a\\u0000")
        })

    def test_required_files_are_at_most_50(self):
        """規範 01 §4: 50件ちょうどは受け付け、51件は配列の誤りとする。"""
        files = [f'"f{index}"' for index in range(51)]
        self.check("files.required", [f"[{', '.join(files[:50])}]"], {f"[{', '.join(files)}]": "POLICY-VALUE"})

    def test_issue_language(self):
        self.check("issue.language", ['"reporter"', '"ja"', '"en-US"', '"zho-Hant-TW"'], dict.fromkeys(
            ['"japanese"', '"JA"', '"j"', '"en_US"', '"en-"', '"en-a"', '"en-abcdefghi"', '""'], "POLICY-VALUE"))

    def test_label_values(self):
        longest = "x" * 50
        for name in ("bug", "enhancement", "documentation", "question", "needsTriage", "needsInfo", "accepted",
                     "duplicate", "wontfix"):
            self.check(f"issue.labels.{name}", ['"種類: 不具合"', f'"{longest}"'], {
                '""': "POLICY-VALUE", f'"{longest}x"': "POLICY-VALUE", '" a"': "POLICY-VALUE", '"a "': "POLICY-VALUE",
                "1": "POLICY-TYPE",
            })

    def test_every_control_character_is_rejected(self):
        """`Cc` は U+0000〜U+001F と U+007F〜U+009F。`Cf`（U+200B など）は含まない。"""
        for code in (*range(0x20), *range(0x7F, 0xA0)):
            with self.subTest(code=hex(code)):
                self.assert_rejects(f'files.required = ["a\\u{code:04x}b"]\n', ("POLICY-VALUE", "files.required[0]"))
        self.assert_accepts('files.required = ["a\\u200bb"]\n')

    def test_type_error_hides_the_value_error_of_the_same_value(self):
        self.assert_rejects("merge.requiredApprovals = 99.5\n", ("POLICY-TYPE", "merge.requiredApprovals"))


class CombinationTests(PolicyCase):
    """規範 §4 の「組合せ」。AC-06 を含む。"""

    def test_default_method_must_be_allowed(self):
        """AC-06: 統合の既定の方法が、許可する方法に含まれない。"""
        problem, = self.assert_rejects('[merge]\nmethods = ["rebase"]\ndefaultMethod = "merge"\n',
                                       ("POLICY-MERGE-METHOD", "merge.defaultMethod"))
        self.assertIn("`merge`", problem.message)
        self.assert_accepts('[merge]\nmethods = ["rebase", "merge"]\ndefaultMethod = "merge"\n')

    def test_default_method_needs_the_methods(self):
        self.assert_rejects('merge.defaultMethod = "merge"\n', ("POLICY-KEY-MISSING", "merge.methods"))
        self.assert_accepts('merge.methods = ["merge"]\n')

    def test_combination_is_checked_only_when_both_are_valid(self):
        self.assert_rejects('[merge]\nmethods = ["ff"]\ndefaultMethod = "merge"\n', ("POLICY-VALUE", "merge.methods[0]"))
        self.assert_rejects('[merge]\nmethods = ["merge"]\ndefaultMethod = "ff"\n', ("POLICY-VALUE", "merge.defaultMethod"))
        self.assert_rejects('[merge]\nmethods = "merge"\ndefaultMethod = "rebase"\n', ("POLICY-TYPE", "merge.methods"))

    def test_labels_do_not_overlap_ignoring_case(self):
        self.assert_rejects('[issue.labels]\nbug = "Bug"\nwontfix = "bUG"\n', ("POLICY-VALUE", "issue.labels.wontfix"))
        # 誤りは、書かれた順によらず、規範の一覧で後の名前に付ける
        self.assert_rejects('[issue.labels]\nwontfix = "x"\nquestion = "X"\nbug = "x"\n',
                            ("POLICY-VALUE", "issue.labels.question"), ("POLICY-VALUE", "issue.labels.wontfix"))
        self.assert_accepts('[issue.labels]\nbug = "bug"\nwontfix = "bug 2"\n')
        # 型の違うラベルと、空のラベルは、重なりに数えない
        self.assert_rejects('[issue.labels]\nbug = 1\nwontfix = 1\n',
                            ("POLICY-TYPE", "issue.labels.bug"), ("POLICY-TYPE", "issue.labels.wontfix"))


class CompletionTests(PolicyCase):
    """AC-07 と、省いたときの意味。"""

    def test_omitted_keys(self):
        """AC-07: 書かれていない自動化の操作は `ask`、言語は `reporter` とし、期待値のキーは補わない。"""
        self.assertEqual(self.assert_accepts(""), {
            "schemaVersion": "1.0",
            "branch": {"nameStyle": "any"},
            "worktree": {"use": "when-needed", "directory": ".worktrees"},
            "issue": {"language": "reporter"},
            "automation": dict.fromkeys(OPERATIONS, "ask"),
        })

    def test_written_values_are_kept_and_only_the_rest_is_filled(self):
        """AC-07: 書かれた操作の値を変えず、残りだけを `ask` とする。"""
        policy = self.assert_accepts('[automation]\npush = "auto"\nmerge = "deny"\n[issue]\nlanguage = "ja"\n')
        self.assertEqual(policy["automation"], {**dict.fromkeys(OPERATIONS, "ask"), "push": "auto", "merge": "deny"})
        self.assertEqual(policy["issue"], {"language": "ja"})

    def test_empty_and_false_values_are_expectations(self):
        """空の配列、`false`、0は、省いた場合と違い、書かれた値として残す。"""
        policy = self.assert_accepts("[branch]\nallowDeletion = false\nbypassActors = []\n"
                                     "[merge]\nrequiredApprovals = 0\n[security]\n")
        self.assertEqual(policy["branch"], {"nameStyle": "any", "allowDeletion": False, "bypassActors": []})
        self.assertEqual(policy["merge"], {"requiredApprovals": 0})
        self.assertEqual(policy["security"], {})

    def test_written_empty_tables_are_kept_empty(self):
        """規範 §5.1: 書かれた空の表は、補う値がなければ空のまま残し、書かれていない表は、補う値がなければ入れない。"""
        policy = self.assert_accepts("[files]\n[branch]\n[issue.labels]\n[automation]\n")
        self.assertEqual(policy, {"schemaVersion": "1.0", "branch": {"nameStyle": "any"},
                                  "worktree": {"use": "when-needed", "directory": ".worktrees"}, "files": {},
                                  "issue": {"language": "reporter", "labels": {}},
                                  "automation": dict.fromkeys(OPERATIONS, "ask")})

    def test_result_does_not_depend_on_the_written_order(self):
        one = self.assert_accepts('[merge]\nmethods = ["merge"]\n[branch]\nallowDeletion = true\n')
        other = self.assert_accepts('[branch]\nallowDeletion = true\n[merge]\nmethods = ["merge"]\n')
        self.assertEqual(repr(one), repr(other))
        self.assertEqual(list(one)[:4], ["schemaVersion", "branch", "worktree", "merge"])


if __name__ == "__main__":
    unittest.main()
