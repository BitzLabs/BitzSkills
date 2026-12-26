"""引数の解釈の単体試験（REQ-016 AC-10、規範 §3.1、§5）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.arguments import USAGE, Options, is_help, parse  # noqa: E402


class ArgumentTests(unittest.TestCase):
    def assert_reasons(self, arguments: list[str], *parts: str) -> None:
        """理由の数と順序が合い、それぞれが `parts` の語を含む。"""
        result = parse(arguments)
        self.assertIsInstance(result, list, f"{arguments} が正しい引数になりました")
        self.assertEqual(len(result), len(parts), result)
        for reason, part in zip(result, parts):
            self.assertIn(part, reason)

    def test_defaults(self):
        self.assertEqual(parse(["policy"]), Options(command="policy", repo=None, draft=None, format="text"))

    def test_every_option_in_both_forms(self):
        expected = Options(command="policy", repo="owner/repo", draft="a b.toml", format="json")
        self.assertEqual(parse(["policy", "--repo", "owner/repo", "--draft", "a b.toml", "--format", "json"]), expected)
        self.assertEqual(parse(["--format=json", "--draft=a b.toml", "policy", "--repo=owner/repo"]), expected)

    def test_check_takes_the_same_options(self):
        """規範 02 §1: 引数の規則は `policy` と同じとする。"""
        self.assertEqual(parse(["check"]), Options(command="check", repo=None, draft=None, format="text"))
        self.assertEqual(parse(["check", "--draft=d", "--repo", "o/r", "--format", "json"]),
                         Options(command="check", repo="o/r", draft="d", format="json"))
        self.assert_reasons(["policy", "check"], "余分な引数")
        self.assert_reasons(["check", "--fix"], "`--fix`")

    def test_start_check(self):
        """規範 03 §1: 名前をちょうど1つ取り、`--draft` を受け付けない。`-` で始まる名前は、引数の誤りとする。"""
        self.assertEqual(parse(["start-check", "feat/x"]),
                         Options(command="start-check", repo=None, draft=None, format="text", branch="feat/x"))
        self.assertEqual(parse(["--format=json", "start-check", "--repo", "o/r", ""]),
                         Options(command="start-check", repo="o/r", draft=None, format="json", branch=""))
        self.assertIsNone(parse(["policy"]).branch)
        self.assert_reasons(["start-check"], "名前がない")
        self.assert_reasons(["start-check", "a", "b"], "余分な引数")
        self.assert_reasons(["start-check", "a", "--draft", "x"], "`--draft` を使えない")
        self.assert_reasons(["start-check", "a", "--draft"], "`--draft` の値がない", "`--draft` を使えない")
        for name in ("-x", "--feat/x", "-"):
            with self.subTest(name=name):
                self.assert_reasons(["start-check", name], "名前がない", "知らないオプション")
        self.assert_reasons(["policy", "feat/x"], "余分な引数")

    def test_merge_check(self):
        """規範 04 §1: 番号をちょうど1つ取り、`--draft` を受け付けない。`--expect-head` は、省略しない ID とする。"""
        head = "a" * 40
        self.assertEqual(parse(["merge-check", "12"]),
                         Options(command="merge-check", repo=None, draft=None, format="text", pull=12))
        self.assertEqual(parse(["merge-check", "--expect-head", head, "7", "--repo=o/r", "--format=json"]),
                         Options(command="merge-check", repo="o/r", draft=None, format="json", pull=7, expect_head=head))
        self.assertEqual(parse(["merge-check", "7", f"--expect-head={'0' * 64}"]).expect_head, "0" * 64)
        self.assert_reasons(["merge-check"], "番号がない")
        self.assert_reasons(["merge-check", "1", "2"], "余分な引数")
        self.assert_reasons(["merge-check", "1", "--draft", "x"], "`--draft` を使えない")
        for number in ("0", "01", "#1", "1.0", "x", "", "１", "1" * 30, "1 "):
            with self.subTest(number=number):
                self.assert_reasons(["merge-check", number], "整数でない")
        self.assert_reasons(["merge-check", "-1"], "番号がない", "知らないオプション")
        for value in ("a" * 39, "A" * 40, "a" * 41, "main", "", "g" * 40, "a" * 40 + "\n"):
            with self.subTest(value=value):
                self.assert_reasons(["merge-check", "1", f"--expect-head={value}"], "`--expect-head` の値")
        self.assert_reasons(["merge-check", "1", "--expect-head"], "`--expect-head` の値がない")

    def test_cleanup_check(self):
        """規範 05 §1: 名前をちょうど1つ取り、`--draft` を受け付けない。`-` で始まる名前は、引数の誤りとする。"""
        self.assertEqual(parse(["cleanup-check", "feat/x"]),
                         Options(command="cleanup-check", repo=None, draft=None, format="text", branch="feat/x"))
        self.assertEqual(parse(["--format=json", "cleanup-check", "--repo", "o/r", "x"]),
                         Options(command="cleanup-check", repo="o/r", draft=None, format="json", branch="x"))
        self.assert_reasons(["cleanup-check"], "消すブランチの名前がない")
        self.assert_reasons(["cleanup-check", "a", "b"], "余分な引数")
        self.assert_reasons(["cleanup-check", "a", "--draft", "x"], "`--draft` を使えない")
        for name in ("-x", "--feat/x", "-"):
            with self.subTest(name=name):
                self.assert_reasons(["cleanup-check", name], "名前がない", "知らないオプション")

    def test_expected_commit_is_only_for_the_merge_check(self):
        for arguments in (["policy"], ["check"], ["start-check", "x"], ["cleanup-check", "x"]):
            self.assert_reasons([*arguments, "--expect-head", "a" * 40], "`--expect-head` を使えない")

    def test_draft_path_is_kept_as_written(self):
        self.assertEqual(parse(["policy", "--draft", "./x/../y=z"]).draft, "./x/../y=z")
        self.assertEqual(parse(["policy", "--draft", "-"]).draft, "-")
        self.assertEqual(parse(["policy", "--draft=--odd"]).draft, "--odd")

    def test_command_is_required_and_single(self):
        self.assert_reasons([], "`policy`、`check`、`start-check`、`merge-check`、`cleanup-check` のどれかがない")
        self.assert_reasons(["apply"], "知らないコマンド")
        self.assert_reasons(["policy", "extra"], "余分な引数")

    def test_repeated_options(self):
        self.assert_reasons(["policy", "--repo", "a/b", "--repo", "a/b"], "`--repo` を2度")
        self.assert_reasons(["policy", "--format=json", "--format", "text"], "`--format` を2度")

    def test_abbreviations_and_unknown_options(self):
        for name in ("--rep", "--form", "--dr", "--hel", "--Repo"):
            with self.subTest(name=name):
                self.assert_reasons(["policy", f"{name}=json"], f"`{name}`")
        self.assert_reasons(["policy", "-h"], "知らないオプションがある")
        self.assert_reasons(["policy", "--"], "知らないオプションがある")

    def test_help_is_accepted_only_alone(self):
        """規範 §5: `--help` は単独で指定する。ほかの引数と一緒なら、引数の誤りとする。"""
        self.assertTrue(is_help(["--help"]))
        for arguments in (["policy", "--help"], ["--help", "policy"], ["policy", "--help=x"]):
            with self.subTest(arguments=arguments):
                self.assertFalse(is_help(arguments))
                self.assert_reasons(arguments, "`--help` は単独")
        self.assertFalse(is_help(["--help", "--help"]))
        self.assertIsInstance(parse(["--help", "--help"]), list)
        self.assertFalse(is_help([]))

    def test_missing_and_invalid_values(self):
        self.assert_reasons(["policy", "--repo"], "`--repo` の値がない")
        self.assert_reasons(["policy", "--draft", "--format", "json"], "`--draft` の値がない")
        for value in ("yaml", "JSON", ""):
            with self.subTest(value=value):
                self.assert_reasons(["policy", f"--format={value}"], "`--format` の値")

    def test_repo_must_be_owner_and_repo(self):
        for value in ("", "repo", "a/b/c", "a.b/c", "a/b c", "a/.", "a/..", "/b", "a/", "a/b\n", "あ/b",
                      "https://github.com/a/b"):
            with self.subTest(value=value):
                self.assert_reasons(["policy", f"--repo={value}"], "`--repo` の値")

    def test_owner_may_contain_an_underscore(self):
        """規範 §3.1: 組織が管理する利用者の名前には、下線がある。"""
        self.assertEqual(parse(["policy", "--repo", "octo_corp/repo"]).repo, "octo_corp/repo")

    def test_all_reasons_are_reported_together(self):
        self.assert_reasons(["apply", "--repo", "x", "--nope", "--format", "xml"],
                            "知らないコマンド", "`--repo`", "`--nope`", "`--format`")

    def test_reasons_never_repeat_values(self):
        """URL の利用者名とパスワードを、誤りの文に写さない。"""
        secret = "https://user:hunter2@github.com/a/b"
        for arguments in (["policy", "--repo", secret], ["policy", secret], [secret], ["policy", f"--url={secret}"],
                          ["policy", f"-u{secret}"], ["policy", f"--{secret}"], ["policy", "--format", secret]):
            with self.subTest(arguments=arguments):
                reasons = parse(arguments)
                self.assertIsInstance(reasons, list)
                self.assertNotIn("hunter2", "".join(reasons))
                self.assertNotIn("user", "".join(reasons))

    def test_usage_lists_every_option(self):
        for word in ("policy", "check", "start-check", "merge-check", "cleanup-check", "--expect-head", "--repo", "--draft", "--format", "json|text", "--help"):
            self.assertIn(word, USAGE)


if __name__ == "__main__":
    unittest.main()
