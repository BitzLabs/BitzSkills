"""Issue を閉じるキーワードの抽出の単体試験（REQ-021 AC-17、規範 04 §7）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.closing import closed_issues  # noqa: E402


class ClosingTests(unittest.TestCase):
    def found(self, *texts: str) -> list[str]:
        return closed_issues(texts, "Owner/Repo")

    def test_every_keyword(self):
        for word in ("close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved"):
            for text in (f"{word} #12", f"{word.upper()} #12", f"{word.capitalize()}: #12"):
                with self.subTest(text=text):
                    self.assertEqual(self.found(text), ["Owner/Repo#12"])

    def test_every_form_of_the_reference(self):
        """AC-17: 番号だけ、`GH-`、別のリポジトリ、URL の4つの形。"""
        for text, expected in {
            "fixes #3": "Owner/Repo#3", "fixes GH-3": "Owner/Repo#3", "fixes gh-3": "Owner/Repo#3", "fixes a_b/c.d-e#3": "a_b/c.d-e#3",
            "fixes https://github.com/a/b/issues/3": "a/b#3", "fixes owner/repo#3": "Owner/Repo#3",
            "Fixes https://github.com/OWNER/REPO/issues/3#issuecomment-1": "Owner/Repo#3",
        }.items():
            with self.subTest(text=text):
                self.assertEqual(self.found(text), [expected])

    def test_separators(self):
        """規範 §7: `:` は1つまで。`:` がなければ1つ以上の空白が要り、`:` の後の空白は省いてよい。"""
        for text in ("close:#1", "close: #1", "close:   #1", "close   #1", "close\t#1", "close\n#1", "close:\n#1"):
            self.assertEqual(self.found(text), ["Owner/Repo#1"], text)
        for text in ("close#1", "close:: #1", "close :#1", "close; #1", "close - #1", "closeGH-1", "close (#1)"):
            self.assertEqual(self.found(text), [], text)

    def test_text_before_the_keyword(self):
        """規範 §7: 直前が英数字か下線なら当てない。ほかの文字（日本語を含む）の後なら当てる。"""
        for text in ("disclose #1", "x_fix #1", "9fixes #1", "prefixes #1"):
            self.assertEqual(self.found(text), [], text)
        for text in ("(closes #1)", "-closes #1", "これはcloses #1", "`closes #1`", "> closes #1", "not closes #1", "\nfix #1"):
            self.assertEqual(self.found(text), ["Owner/Repo#1"], text)

    def test_other_words_and_references(self):
        for text in ("closing #1", "closer #1", "fixing #1", "resolution #1", "see #1", "close 1", "close issue #1", "close #", "close #x",
                     "close https://github.com/a/b/pull/1", "close https://example.org/a/b/issues/1", "close a/b/c#1", "close /b#1"):
            self.assertEqual(self.found(text), [], text)

    def test_all_texts_are_searched_and_sorted_without_duplicates(self):
        """規範 §7、§9: 重複を除き、コードポイントの順に並べる。"""
        self.assertEqual(self.found("fix #10, fix #9", "", "CLOSES owner/REPO#9\nresolves b/x#1 and fixed B/X#1"),
                         ["Owner/Repo#10", "Owner/Repo#9", "b/x#1"])
        self.assertEqual(self.found("close #1, #2"), ["Owner/Repo#1"])
        self.assertEqual(self.found("close #007"), ["Owner/Repo#7"])


if __name__ == "__main__":
    unittest.main()
