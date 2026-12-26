"""`git` の機械向けの出力の解釈の単体試験（REQ-020 AC-05、規範 03 §2、§6、REQ-022 AC-04〜AC-07、規範 05 §2）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.gitoutput import (  # noqa: E402
    MARK_NAMES, Changes, ListedWorktree, Tracked, count_hidden, lines_of, main_worktree, operations, parse_ignored, parse_refs,
    parse_status, parse_tracked, parse_worktrees, worktree_branches,
)

ORDINARY = "1 {} N... 100644 100644 100644 aaaa bbbb {}"
RENAMED = "2 {} N... 100644 100644 100644 aaaa bbbb R100 {}"
UNMERGED = "u UU N... 100644 100644 100644 100644 a b c {}"


def status(*records: str) -> str:
    return "".join(f"{record}\0" for record in records)


class StatusTests(unittest.TestCase):
    def test_counts(self):
        """索引と作業ツリーの両方が変わったファイルは、両方に数える。"""
        output = status(ORDINARY.format("M.", "a"), ORDINARY.format(".M", "b"), ORDINARY.format("MM", "c"),
                        ORDINARY.format("A.", "d"), UNMERGED.format("e"), "? f", "? g h", "? i")
        self.assertEqual(parse_status(output), Changes(staged=3, unstaged=2, untracked=3, unmerged=1))

    def test_clean(self):
        for output in ("", status("# stash 1")):
            self.assertEqual(parse_status(output), Changes())
            self.assertFalse(parse_status(output).exist)

    def test_original_name_of_a_rename_is_not_a_record(self):
        """名前の変更では、元の名前が次の区切りまで続く。`? x` のような元の名前を、別のファイルに数えない。"""
        for old in ("? old", "1 M. x", "u"):
            output = status(RENAMED.format("R.", "new"), old, "? real")
            self.assertEqual(parse_status(output), Changes(staged=1, untracked=1))
        self.assertEqual(parse_status(status(RENAMED.format("RM", "n"), "o")), Changes(staged=1, unstaged=1))

    def test_names_with_newlines(self):
        self.assertEqual(parse_status(status("? a\n? b", ORDINARY.format(".D", "x\ny"))), Changes(unstaged=1, untracked=1))

    def test_unknown_record(self):
        for record in ("9 x", " M old-format", "M  old-format"):
            self.assertIsNone(parse_status(status(record)))

    def test_operations(self):
        cases = {("MERGE_HEAD",): ("merge",), ("rebase-merge",): ("rebase",), ("rebase-apply",): ("rebase",),
                 ("CHERRY_PICK_HEAD",): ("cherry-pick",), ("REVERT_HEAD",): ("revert",), (): (),
                 MARK_NAMES: ("merge", "rebase", "cherry-pick", "revert", "sequencer")}
        for marks, expected in cases.items():
            found = operations(marks, "")
            self.assertEqual(found, expected)
            self.assertEqual(parse_status("", found), Changes(in_progress=expected))
            self.assertEqual(parse_status("", found).exist, bool(expected))

    def test_kind_of_a_sequence(self):
        """規範 03 §2: `sequencer` だけが残れば、`todo` の注釈でない最初の命令で種類を決める。分からなければ `sequencer` とする。"""
        for todo, expected in {
            "pick aaaa one\npick bbbb two\n": "cherry-pick", "p aaaa one\n": "cherry-pick", "revert aaaa one\n": "revert",
            "# pick x\n\n  \nrevert aaaa\npick b\n": "revert", "": "sequencer", "# only\n": "sequencer", "edit aaaa\n": "sequencer",
            "picker a\n": "sequencer", "PICK a\n": "sequencer",
        }.items():
            with self.subTest(todo=todo):
                self.assertEqual(operations(("sequencer",), todo), (expected,))
        self.assertEqual(operations((), "pick aaaa\n"), ())
        self.assertEqual(operations(("CHERRY_PICK_HEAD", "sequencer"), "pick aaaa\n"), ("cherry-pick",))

    def test_hidden_files(self):
        """規範 03 §2: 小文字の印のファイルと、作業ツリーに実際にある `S` のファイルを数える。1つのファイルは1件とする。"""
        output = status("H a", "h b", "S there", "S gone", "s there too", "s gone", "M c", "m d")
        self.assertEqual(count_hidden(output, lambda path: path.startswith("there")), 5)
        self.assertEqual(count_hidden(status("H h a", "C S x"), lambda _: True), 0)
        self.assertEqual(count_hidden("", lambda _: True), 0)

    def test_each_kind_is_a_change(self):
        for name in ("staged", "unstaged", "untracked", "unmerged"):
            self.assertTrue(Changes(**{name: 1}).exist)


    def test_ignored(self):
        """REQ-022 AC-05: 無視される項目だけを、名前の順に返す。名前の変更の元の名前を、項目と取り違えない。"""
        output = status("? a", "! z/", "! .env", ORDINARY.format("M.", "! b"), RENAMED.format("R.", "new"), "! old", "! a b\nc")
        self.assertEqual(parse_ignored(output), (".env", "a b\nc", "z/"))
        self.assertEqual(parse_ignored(""), ())

    def test_tracked(self):
        """REQ-022 AC-04、AC-05、規範 05 §2: サブモジュールの場所と、索引にあるもののディレクトリ。途中のディレクトリを含み、重複を除く。"""
        output = status("100644 aaaa 0\t160000 x", "160000 bbbb 0\tsub", "160000 cccc 1\ta\tb", "160000 dddd 2\ta\tb", "120000 eeee 0\tlink")
        self.assertEqual(parse_tracked(output), Tracked(("sub", "a\tb"), ()))
        self.assertEqual(parse_tracked(""), Tracked((), ()))
        output = status(*(f"100644 aaaa 0\t{path}" for path in ("top", "d/a", "d/b", "d/e/f/g", "d/e/f/h", "z/x")), "160000 bbbb 0\tlibs/sub",
                        "160000 bbbb 1\tboth", "100644 aaaa 2\tboth/file")
        found = parse_tracked(output)
        self.assertEqual(found.gitlinks, ("libs/sub", "both"))
        self.assertCountEqual(found.directories, ("d", "d/e", "d/e/f", "z", "libs"))


class OutputTests(unittest.TestCase):
    def test_worktrees(self):
        """REQ-022 AC-06、AC-07: ブランチ、ロック（理由の有無によらない）、bare。取り出しているものを `git` が読めなかった場合も見分ける。"""
        output = ("worktree /a b\0HEAD aaaa\0branch refs/heads/main\0\0worktree /b\0HEAD bbbb\0detached\0locked\0\0"
                  "worktree /c\0HEAD 0000\0branch refs/heads/feat/new\0locked branch refs/heads/x\ny\0prunable z\0\0worktree /d\0HEAD 0000\0\0")
        self.assertEqual(parse_worktrees(output), (
            ListedWorktree("/a b", "refs/heads/main"), ListedWorktree("/b", locked=True), ListedWorktree("/c", "refs/heads/feat/new", True),
            ListedWorktree("/d", known=False)))
        self.assertEqual(parse_worktrees("worktree /x.git\0bare\0\0"), (ListedWorktree("/x.git", bare=True),))
        for broken in ("", "HEAD aaaa\0\0", "worktree \0\0", "worktree /a\0detached\0\0other /b\0\0"):
            self.assertIsNone(parse_worktrees(broken))

    def test_main_worktree(self):
        first = "worktree /main tree\0HEAD aaaa\0branch refs/heads/main\0\0"
        self.assertEqual(main_worktree(first + "worktree /other\0bare\0\0"), "/main tree")
        self.assertEqual(main_worktree("worktree /bare\nname\0HEAD a\0detached\0\0"), "/bare\nname")
        for output in ("worktree /repo.git\0bare\0\0" + first, "", "worktree \0\0", "HEAD aaaa\0\0"):
            self.assertIsNone(main_worktree(output))

    def test_worktree_branches(self):
        """まだコミットのないブランチを含む。切り離した HEAD と bare には、ブランチがない。"""
        output = ("worktree /a\0HEAD aaaa\0branch refs/heads/main\0\0worktree /branch refs/heads/no\0HEAD bbbb\0detached\0\0"
                  "worktree /c\0HEAD 0000\0branch refs/heads/feat/new\0locked\0\0worktree /d\0bare\0\0")
        self.assertEqual(worktree_branches(output), ["main", "feat/new"])
        self.assertEqual(worktree_branches(""), [])

    def test_refs(self):
        self.assertEqual(parse_refs("aa refs/heads/a\nbb refs/heads/b\u2028c\n"),
                         {"refs/heads/a": "aa", "refs/heads/b\u2028c": "bb"})
        self.assertEqual(parse_refs(""), {})
        self.assertEqual(lines_of("a\x85b\n\nc\n"), ["a\x85b", "", "c"])


if __name__ == "__main__":
    unittest.main()
