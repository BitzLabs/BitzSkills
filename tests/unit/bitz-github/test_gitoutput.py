"""`git` の機械向けの出力の解釈の単体試験（REQ-020 AC-05、規範 03 §2、§6）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.gitoutput import MARK_NAMES, Changes, lines_of, main_worktree, parse_refs, parse_status  # noqa: E402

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
        self.assertEqual(parse_status(output, ()), Changes(staged=3, unstaged=2, untracked=3, unmerged=1))

    def test_clean(self):
        for output in ("", status("# stash 1")):
            self.assertEqual(parse_status(output, ()), Changes())
            self.assertFalse(parse_status(output, ()).exist)

    def test_original_name_of_a_rename_is_not_a_record(self):
        """名前の変更では、元の名前が次の区切りまで続く。`? x` のような元の名前を、別のファイルに数えない。"""
        for old in ("? old", "1 M. x", "u"):
            output = status(RENAMED.format("R.", "new"), old, "? real")
            self.assertEqual(parse_status(output, ()), Changes(staged=1, untracked=1))
        self.assertEqual(parse_status(status(RENAMED.format("RM", "n"), "o"), ()), Changes(staged=1, unstaged=1))

    def test_names_with_newlines(self):
        self.assertEqual(parse_status(status("? a\n? b", ORDINARY.format(".D", "x\ny")), ()), Changes(unstaged=1, untracked=1))

    def test_unknown_record(self):
        for record in ("9 x", " M old-format", "M  old-format"):
            self.assertIsNone(parse_status(status(record), ()))

    def test_operations(self):
        cases = {("MERGE_HEAD",): ("merge",), ("rebase-merge",): ("rebase",), ("rebase-apply",): ("rebase",),
                 ("CHERRY_PICK_HEAD",): ("cherry-pick",), ("REVERT_HEAD",): ("revert",), (): (),
                 MARK_NAMES: ("merge", "rebase", "cherry-pick", "revert")}
        for marks, operations in cases.items():
            changes = parse_status("", marks)
            self.assertEqual(changes.in_progress, operations)
            self.assertEqual(changes.exist, bool(operations))

    def test_each_kind_is_a_change(self):
        for name in ("staged", "unstaged", "untracked", "unmerged"):
            self.assertTrue(Changes(**{name: 1}).exist)


class OutputTests(unittest.TestCase):
    def test_main_worktree(self):
        first = "worktree /main tree\0HEAD aaaa\0branch refs/heads/main\0\0"
        self.assertEqual(main_worktree(first + "worktree /other\0bare\0\0"), "/main tree")
        self.assertEqual(main_worktree("worktree /bare\nname\0HEAD a\0detached\0\0"), "/bare\nname")
        for output in ("worktree /repo.git\0bare\0\0" + first, "", "worktree \0\0", "HEAD aaaa\0\0"):
            self.assertIsNone(main_worktree(output))

    def test_refs(self):
        self.assertEqual(parse_refs("aa refs/heads/a\nbb refs/heads/b\u2028c\n"),
                         {"refs/heads/a": "aa", "refs/heads/b\u2028c": "bb"})
        self.assertEqual(parse_refs(""), {})
        self.assertEqual(lines_of("a\x85b\n\nc\n"), ["a\x85b", "", "c"])


if __name__ == "__main__":
    unittest.main()
