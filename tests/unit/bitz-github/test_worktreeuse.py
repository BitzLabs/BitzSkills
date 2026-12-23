"""対象のブランチを使うワークツリーの判定の単体試験（REQ-022 AC-04、AC-07、AC-09、規範 05 §4）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.gitoutput import ListedWorktree  # noqa: E402
from bitz_github.reading import Reading  # noqa: E402
from bitz_github.worktreeuse import AdminDirectory, WorktreeUse, find_uses  # noqa: E402

REFERENCE = "refs/heads/feat/x"
COMMON, ADMIN = "/r/.git", "/r/.git/worktrees/wt"


def admin(directory: str = ADMIN, worktree: str | None = "/r/wt", **marks: object) -> AdminDirectory:
    names = {"merge": "rebase-merge/head-name", "apply": "rebase-apply/head-name", "refs": "rebase-merge/update-refs", "bisect": "BISECT_START"}
    return AdminDirectory(directory, worktree, {names[name]: value if isinstance(value, Reading) else Reading(value) for name, value in marks.items()})


class UseTests(unittest.TestCase):
    MAIN = ListedWorktree("/r", "refs/heads/main")
    DETACHED = ListedWorktree("/r/wt")

    def find(self, listed, admins):
        return find_uses("feat/x", listed, admins)

    def test_checked_out(self):
        """一覧の `branch` が、参照の全体で等しいものだけを、使うワークツリーとする。"""
        for branch, used in ((REFERENCE, True), ("refs/heads/feat/xy", False), ("refs/heads/feat", False), ("refs/heads/Feat/x", False), (None, False)):
            with self.subTest(branch=branch):
                uses, doubts = self.find((self.MAIN, ListedWorktree("/r/wt", branch)), (admin(COMMON, None), admin()))
                self.assertEqual((uses, doubts), ((WorktreeUse("/r/wt", ADMIN, False, False),) if used else (), ()))
        uses, _ = self.find((ListedWorktree("/r", REFERENCE), ListedWorktree("/r/wt", REFERENCE, locked=True)), (admin(COMMON, None), admin()))
        self.assertEqual(uses, (WorktreeUse("/r", COMMON, True, False), WorktreeUse("/r/wt", ADMIN, False, True)))

    def test_operations_in_progress(self):
        """AC-04: 途中のリベース（どちらの方式も）、`--update-refs`、二分探索。メインの作業ツリーでも同じに見つける。"""
        update = "refs/heads/other\naaaa\nbbbb\n{}\ncccc\ndddd\n"
        for marks, used in (
            ({"merge": f"{REFERENCE}\n"}, True), ({"apply": f"{REFERENCE}\n"}, True), ({"apply": REFERENCE}, True), ({"merge": "detached HEAD\n"}, False),
            ({"merge": "refs/heads/feat/xy\n"}, False), ({"merge": "feat/x\n"}, False),
            ({"merge": "refs/heads/top\n", "refs": update.format(REFERENCE)}, True), ({"refs": update.format("refs/heads/feat/xy")}, False),
            ({"bisect": "feat/x\n"}, True), ({"bisect": f"{REFERENCE}\n"}, True), ({"bisect": "a" * 40 + "\n"}, False), ({"bisect": "main\n"}, False),
            ({"merge": None, "apply": None, "refs": None, "bisect": None}, False),
        ):
            with self.subTest(marks=marks):
                uses, doubts = self.find((self.MAIN, self.DETACHED), (admin(COMMON, None), admin(**marks)))
                self.assertEqual((uses, doubts), ((WorktreeUse("/r/wt", ADMIN, False, False),) if used else (), ()))
                uses, _ = self.find((ListedWorktree("/r"),), (admin(COMMON, None, **marks),))
                self.assertEqual(uses, (WorktreeUse("/r", COMMON, True, False),) if used else ())

    def test_unread_files(self):
        """AC-09、規範 §4: どれかのファイルが、あるのに読めない場合。読めた範囲の判定も続ける。"""
        uses, doubts = self.find((self.MAIN, self.DETACHED), (admin(COMMON, None), admin(merge=Reading(reason="読めない"), bisect="feat/x\n")))
        self.assertEqual(uses, (WorktreeUse("/r/wt", ADMIN, False, False),))
        self.assertEqual(doubts, (f"`{ADMIN}` の `rebase-merge/head-name`: 読めない",))

    def test_directories_and_places_that_do_not_match(self):
        """規範 §4: 管理用のディレクトリとワークツリーの場所を結び付けられなければ、使っていないとはしない。"""
        for place in (None, "/elsewhere"):
            uses, doubts = self.find((self.MAIN,), (admin(COMMON, None), admin(worktree=place)))
            self.assertEqual((uses, len(doubts)), ((), 1))
            self.assertIn(ADMIN, doubts[0])
        uses, doubts = self.find((self.MAIN, ListedWorktree("/r/wt", REFERENCE), ListedWorktree("/z")), (admin(COMMON, None),))
        self.assertEqual(uses, (WorktreeUse("/r/wt", None, False, False),))
        self.assertEqual([("/r/wt" in doubt, "/z" in doubt) for doubt in doubts], [(True, False), (False, True)])

    def test_unread_list(self):
        """一覧を読めなくても、管理用のファイルから見つける。ロックの有無は分からないとする。一覧を読めないことは、呼び出し側が示す。"""
        uses, doubts = self.find((), (admin(COMMON, None, bisect="feat/x"), admin(merge=REFERENCE)))
        self.assertEqual(uses, (WorktreeUse(None, COMMON, True, None), WorktreeUse("/r/wt", ADMIN, False, None)))
        self.assertEqual(doubts, ())

    def test_worktree_whose_head_is_unknown(self):
        _, doubts = self.find((self.MAIN, ListedWorktree("/r/wt", known=False)), (admin(COMMON, None), admin()))
        self.assertEqual(len(doubts), 1)
        self.assertIn("/r/wt", doubts[0])


if __name__ == "__main__":
    unittest.main()
