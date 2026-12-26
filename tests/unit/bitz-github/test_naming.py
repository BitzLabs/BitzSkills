"""作業ブランチの名前の規則と衝突の単体試験（REQ-020 AC-02、AC-03、規範 03 §3）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.naming import NameRules, clash_reasons, is_invalid, rule_reasons  # noqa: E402

PREFIXES = ("feat/", "fix/", "feat/api/")


class NameCase(unittest.TestCase):
    def assert_rules(self, name: str, *codes: str, valid: bool | None = True, prefixes: tuple | None = PREFIXES,
                     style: str = "kebab", default: str = "main") -> None:
        with self.subTest(name=name, prefixes=prefixes, style=style):
            reasons = rule_reasons(name, valid, default, NameRules(prefixes, style))
            self.assertEqual([reason.code for reason in reasons], list(codes))
            self.assertTrue(all(reason.message for reason in reasons))


class RuleTests(NameCase):
    def test_accepted_names(self):
        for name in ("feat/x", "feat/github-start-check", "fix/task-050-x", "feat/api/v2", "fix/0"):
            self.assert_rules(name)

    def test_invalid_name(self):
        """AC-02: Git の名前として正しくないか、`HEAD`（大文字だけ）なら、使えない。"""
        self.assert_rules("feat/x", "NAME-INVALID", valid=False)
        self.assert_rules("HEAD", "NAME-INVALID", prefixes=None, style="any")
        self.assert_rules("head", prefixes=None, style="any")
        self.assertTrue(is_invalid("HEAD", None))
        self.assertFalse(is_invalid("feat/x", None))  # 確かめられないことを、使えないとはしない
        self.assert_rules("feat/x", valid=None)

    def test_default_branch(self):
        """AC-02: 既定のブランチと、大文字と小文字の違いを除いて同じ名前。"""
        for name in ("main", "Main", "MAIN"):
            self.assert_rules(name, "NAME-DEFAULT", prefixes=None, style="any")
        self.assert_rules("release/A", "NAME-DEFAULT", prefixes=None, style="any", default="Release/a")
        self.assert_rules("main2", prefixes=None)

    def test_prefixes(self):
        """AC-02: 方針の種類のどれでも始まらないか、その後ろが空。"""
        for name in ("docs/x", "x", "Feat/x", "feat", "feat-x"):
            self.assert_rules(name, "NAME-PREFIX", style="any")
        self.assert_rules("feat/", "NAME-PREFIX", style="any")
        self.assert_rules("feat/api/", "NAME-PREFIX", style="any")
        self.assert_rules("docs/x", prefixes=None)

    def test_kebab_boundaries(self):
        """AC-02: 後ろの部分が `^[a-z0-9]+(-[a-z0-9]+)*$` に合うか。"""
        for rest in ("a", "0", "a-b", "a1-2b", "task-050-start"):
            self.assert_rules(f"fix/{rest}")
        for rest in ("A", "a_b", "a--b", "-a", "a-", "a.b", "a/b", "日本", "a b", "a\n"):
            self.assert_rules(f"fix/{rest}", "NAME-STYLE")
            self.assert_rules(f"fix/{rest}", style="any")

    def test_the_longest_prefix_is_removed(self):
        """規範 §3: 合った種類のうち、最も長いものの後ろを調べる。方針に書かれた順によらない。"""
        for prefixes in (PREFIXES, PREFIXES[::-1]):
            self.assert_rules("feat/api/x", prefixes=prefixes)
            self.assert_rules("feat/other/x", "NAME-STYLE", prefixes=prefixes)

    def test_rest_without_a_matching_prefix(self):
        """規範 §3: 種類がないか合わなければ、最初の `/` の後ろを、`/` がなければ全体を調べる。"""
        self.assert_rules("Any/x-y", prefixes=None)
        self.assert_rules("any/X", "NAME-STYLE", prefixes=None)
        self.assert_rules("a/b/c", "NAME-STYLE", prefixes=None)
        self.assert_rules("x-y", prefixes=None)
        self.assert_rules("X", "NAME-STYLE", prefixes=None)
        self.assert_rules("docs/ok", "NAME-PREFIX")
        self.assert_rules("docs/No", "NAME-PREFIX", "NAME-STYLE")

    def test_every_broken_rule_is_reported(self):
        self.assert_rules("MAIN", "NAME-INVALID", "NAME-DEFAULT", "NAME-PREFIX", "NAME-STYLE", valid=False)
        self.assert_rules("feat/", "NAME-INVALID", "NAME-PREFIX", "NAME-STYLE", valid=False)


class ClashTests(unittest.TestCase):
    """AC-03: 手元か GitHub のブランチとの衝突。"""

    def codes(self, name: str, *branches: str, default: str = "main") -> list[str]:
        return [reason.code for reason in clash_reasons(name, default, "手元", branches)]

    def test_same_name_ignoring_case(self):
        for branch in ("feat/x", "Feat/X", "FEAT/x"):
            self.assertEqual(self.codes("feat/x", "main", branch), ["NAME-EXISTS"])
        for branch in ("feat/xy", "feat/y", "fix/x", "x"):
            self.assertEqual(self.codes("feat/x", "main", branch), [])

    def test_names_that_cannot_be_placed_together(self):
        """AC-03: 一方が、もう一方に `/` を加えたもので始まる。どちらの向きも、大文字と小文字を区別しない。"""
        for branch in ("feat", "FEAT", "feat/x/y", "Feat/X/y"):
            self.assertEqual(self.codes("feat/x", branch), ["NAME-CONFLICT"], branch)
        for branch in ("fea", "feat-x", "feat/xy/z", "feature/x"):
            self.assertEqual(self.codes("feat/x", branch), [], branch)
        self.assertEqual(self.codes("feat", "feat/a", "feat/b"), ["NAME-CONFLICT"])

    def test_default_branch_is_not_counted_twice(self):
        """規範 §3: `NAME-DEFAULT` なら、同じ既定のブランチを `NAME-EXISTS` に数えない。"""
        self.assertEqual(self.codes("Main", "main"), [])
        self.assertEqual(self.codes("Main", "main", "MAIN"), ["NAME-EXISTS"])
        self.assertEqual(self.codes("main/x", "main"), ["NAME-CONFLICT"])

    def test_place_and_names_are_shown(self):
        """AC-03: どこにあるかを示す。多ければ、残りは件数だけとする。"""
        both = clash_reasons("feat/x", "main", "GitHub", ("feat/X", "feat/x/b", "feat/x/a"))
        self.assertEqual([reason.code for reason in both], ["NAME-EXISTS", "NAME-CONFLICT"])
        self.assertIn("GitHub", both[0].message)
        self.assertIn("`feat/X`", both[0].message)
        self.assertIn("`feat/x/a`、`feat/x/b`", both[1].message)
        many = clash_reasons("feat", "main", "手元", [f"feat/{index}" for index in range(8)])[0].message
        self.assertIn("ほか3件", many)
        self.assertNotIn("feat/5", many)


if __name__ == "__main__":
    unittest.main()
