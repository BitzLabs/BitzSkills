"""Issue を閉じるキーワードの抽出の単体試験（REQ-021 AC-17、規範 04 §7）。"""

from pathlib import Path
import sys
import time
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.closing import closed_issues  # noqa: E402


class ClosingTests(unittest.TestCase):
    def assert_found(self, text: str, *expected: str) -> None:
        with self.subTest(text=text[:80]):
            self.assertEqual(closed_issues((text,), "Owner/Repo"), sorted(expected))

    def test_every_keyword(self):
        for word in ("close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved"):
            for text in (f"{word} #12", f"{word.upper()} #12", f"{word.capitalize()}: #12"):
                self.assert_found(text, "Owner/Repo#12")

    def test_every_form_of_the_reference(self):
        """AC-17、規範 §7: 番号だけ、`GH-`、別のリポジトリ、Issue と PR の URL。全体で、大文字と小文字を区別しない。"""
        for text, expected in {
            "fixes #3": "Owner/Repo#3", "fixes GH-3": "Owner/Repo#3", "fixes gh-3": "Owner/Repo#3", "fixes a_b/c.d-e#3": "a_b/c.d-e#3",
            "fixes owner/repo#3": "Owner/Repo#3", "fixes https://github.com/a/b/issues/3": "a/b#3", "fixes http://github.com/a/b/issues/3": "a/b#3",
            "fixes https://www.github.com/a/b/issues/3": "a/b#3", "fixes https://github.com/a/b/pull/3": "a/b#3",
            "Fixes HTTPS://GitHub.com/OWNER/REPO/Issues/3#issuecomment-1": "Owner/Repo#3", "fixes <https://github.com/a/b/issues/3>": "a/b#3",
        }.items():
            self.assert_found(text, expected)

    def test_links(self):
        """規範 §7: GitHub の URL への Markdown のリンク。文と URL の番号が違えば、両方を示す。"""
        url = "https://github.com/a/b/issues/3"
        for text in (f"closes [#3]({url})", f"closes [説明の文]({url})", f"Closes: [b#3](<{url}>)", f"closes [`#3` ![x](y)]({url})",
                     f"closes [issue]({url})", f"closes issue [the bug]({url})", f"closes ([x]({url}))"):
            self.assertIn("a/b#3", closed_issues((text,), "Owner/Repo"), text)
        self.assert_found(f"closes [#4]({url})", "Owner/Repo#4", "a/b#3")
        self.assert_found("closes [#3](https://github.com/OWNER/repo/pull/3)", "Owner/Repo#3")
        self.assert_found(f"closes [{'x' * 200}]({url})", "a/b#3")
        self.assert_found(f"closes [{'x' * 201}]({url})")
        self.assert_found("closes [x](https://example.org/a/b/issues/3)")
        self.assert_found(f"closes the [x]({url})")

    def test_gaps(self):
        """規範 §7: 間は、空白と決まった記号の0〜20文字と、決まった語の1つまで。"""
        for gap in ("", " ", ":", ": ", " : ", "::", "\n", "\t \n", " (", " **", "** ", " ~~", " `", " \"", " '", " | ", " - ", " <", " _", " [",
                    " " * 20, ":" * 20):
            self.assert_found(f"close{gap}#1", "Owner/Repo#1")
        for word in ("issue", "issues", "Issue", "pr", "PR", "pull request", "Pull Requests"):
            for text in (f"closes {word} #1", f"closes: {word}: #1", f"closes ({word}#1)", f"closes {' ' * 10}{word}{' ' * 9}#1"):
                self.assert_found(text, "Owner/Repo#1")
        for text in ("close" + " " * 21 + "#1", f"closes {' ' * 10}issue{' ' * 10}#1", "closes issue issue #1", "closes the issue #1",
                     "closes issue number #1", "close; #1", "close, #1", "close. #1", "close = #1", "closes print #1", "closes issued #1"):
            self.assert_found(text)

    def test_forms_that_may_not_close_are_included(self):
        """規範 §7: 見落としを避けるため、GitHub が実際に閉じるかが分からない形も当てる。"""
        for text in ("closes (#1)", "closes issue #1", "**Closes** #1", "Closes__: #1", "Fixes : #1", "closes [#1]", "| closes | #1 |"):
            self.assert_found(text, "Owner/Repo#1")

    def test_following_references(self):
        """規範 §7: 空白と区切りを挟んで続く参照も、閉じるものとする。"""
        for separator in (", ", ",", "、", "; ", " & ", "/", " and ", ", and ", " ", ",\n"):
            self.assert_found(f"closes #1{separator}#2{separator}a/b#3 #x", "Owner/Repo#1", "Owner/Repo#2", "a/b#3")
        self.assert_found("closes [#1](https://github.com/a/b/issues/1), [#2](https://github.com/a/b/issues/2) and #3", "Owner/Repo#1", "a/b#1",
                          "Owner/Repo#2", "a/b#2", "Owner/Repo#3")
        self.assert_found("closes https://github.com/a/b/issues/1#issuecomment-5, https://github.com/a/b/pull/2", "a/b#1", "a/b#2")
        self.assert_found("Closes **#1**, **#2** and `#3`", "Owner/Repo#1", "Owner/Repo#2", "Owner/Repo#3")
        self.assert_found("closes (#1), (#2), [#3], [#4](https://github.com/a/b/issues/4)", "Owner/Repo#1", "Owner/Repo#2", "Owner/Repo#3",
                          "Owner/Repo#4", "a/b#4")
        self.assert_found("closes [#1], #5, [#2](https://github.com/a/b/issues/2)", "Owner/Repo#1", "Owner/Repo#5", "Owner/Repo#2", "a/b#2")
        for separator in (" or ", ". ", " see ", " android ", " + "):
            self.assert_found(f"closes #1{separator}#2", "Owner/Repo#1")

    def test_following_link_whose_text_is_not_a_number(self):
        """規範 §7: 続く参照が、番号でない文のリンクでも、URL の指すものを示し、その後ろも続ける。"""
        self.assert_found("closes #1, [説明の文](https://github.com/a/b/issues/2)", "Owner/Repo#1", "a/b#2")
        self.assert_found("closes #1 and [the bug](<https://github.com/a/b/pull/2>), #3", "Owner/Repo#1", "a/b#2", "Owner/Repo#3")
        self.assert_found("closes [x](https://github.com/a/b/issues/1), [y](https://github.com/a/b/issues/2)", "a/b#1", "a/b#2")
        self.assert_found("closes #1, [説明の文](https://example.org/a/b/issues/2)", "Owner/Repo#1")

    def test_limit_of_the_separators(self):
        """規範 §7: 区切りは、合わせて100個まで。`and` は1つに数える。"""
        for separators, found in ((" " * 100, True), (" " * 101, False), ("," * 100, True), ("," * 101, False),
                                  (" " * 99 + "and", True), (" " * 99 + "and ", False)):
            self.assert_found(f"closes #1{separators}#2", "Owner/Repo#1", *(["Owner/Repo#2"] if found else []))

    def test_text_before_the_keyword(self):
        """規範 §7: 直前か直後が英数字なら当てない。ほかの文字（日本語を含む）の後なら当てる。"""
        for text in ("disclose #1", "xfix #1", "9fixes #1", "prefixes #1", "prefix #1", "fixture #1", "closeGH-1", "fixtures/core#12"):
            self.assert_found(text)
        for text in ("(closes #1)", "-closes #1", "これはcloses #1", "`closes #1`", "> closes #1", "not closes #1", "\nfix #1",
                     "_fixes_ #1", "__Fixes__: #1", "closes#1"):
            self.assert_found(text, "Owner/Repo#1")

    def test_other_words_and_references(self):
        """規範 §7: 間にほかの語があるもの、番号のない `#`、別のサイトの URL は当てない。"""
        for text in ("fix: 説明 (#12)", "fix: add a test (#12)", "fixture #1", "closing #1", "closer #1", "fixing #1", "resolution #1", "see #1",
                     "close 1", "close #", "close #x", "close https://example.org/a/b/issues/1", "close https://github.com.example.org/a/b/issues/1",
                     "close https://github.com/a/b/actions/1", "close https://github.com/a/b", "close ftp://github.com/a/b/issues/1", "close"):
            self.assert_found(text)

    def test_all_texts_are_searched_and_sorted_without_duplicates(self):
        """規範 §7、§9: 重複を除き、コードポイントの順に並べる。"""
        self.assertEqual(closed_issues(("fix #10, fix #9", "", "CLOSES owner/REPO#9\nresolves b/x#1 and fixed B/X#1"), "Owner/Repo"),
                         ["Owner/Repo#10", "Owner/Repo#9", "b/x#1"])
        self.assert_found("close #007", "Owner/Repo#7")
        self.assert_found("close #0", "Owner/Repo#0")


class LongTextTests(unittest.TestCase):
    """処理の時間が、入力の長さに比例する。記号、空白、`[`、キーワードの長い繰返しで、時間をかけすぎない。"""

    UNITS = (" ", "[", ":", "close ", "close-", "close[", "close" + "[" * 20, "a/", "](", "close issue ", " #1", " and", "a", "1")

    def seconds(self, repeated: str, length: int) -> float:
        """1つの繰返しを読む時間。ほかの処理の影響を除くため、CPU の時間を測り、いちばん短いものを使う。"""
        texts = [(start + repeated * length)[:length] for start in ("close", "close #1")]
        measured = []
        for _ in range(3):
            started = time.process_time()
            closed_issues(texts, "Owner/Repo")
            measured.append(time.process_time() - started)
        return min(measured)

    def test_long_repetitions(self):
        """入力が16倍になったとき、時間は、比例なら16倍、2乗なら256倍になる。機械の速さによらないように、比で確かめる。"""
        for repeated in self.UNITS:
            with self.subTest(repeated=repeated):
                self.assertLess(self.seconds(repeated, 64_000), self.seconds(repeated, 4_000) * 40)

    def test_references_after_a_long_text_are_found(self):
        self.assertEqual(closed_issues(("close [" * 10_000 + "x closes #5",), "Owner/Repo"), ["Owner/Repo#5"])


if __name__ == "__main__":
    unittest.main()
