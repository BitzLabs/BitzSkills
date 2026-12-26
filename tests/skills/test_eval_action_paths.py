"""行動評価のディレクトリ分離を合成した作業ツリーで調べる。"""

from itertools import permutations
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
sys.path.insert(0, str(ROOT))

from suites.action_paths import validate_action_paths


class TestActionPaths(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.paths = {
            name: self.base / name
            for name in ("repo_root", "ledger_root", "output_root", "workspace")
        }
        for path in self.paths.values():
            (path / "child").mkdir(parents=True)
            (path / "record").write_bytes(b"unchanged")

    def snapshot(self):
        return {
            path: (path.lstat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
            for path in self.base.rglob("*")
        }

    def reject(self, **changes):
        before = self.snapshot()
        with self.assertRaises(ValueError):
            validate_action_paths(**(self.paths | changes))
        self.assertEqual(before, self.snapshot())

    def test_disjoint_directories_are_read_only(self):
        before = self.snapshot()
        self.assertIsNone(validate_action_paths(**self.paths))
        self.assertEqual(before, self.snapshot())

    def test_all_pairs_in_both_directions(self):
        for name, other in permutations(self.paths, 2):
            with self.subTest(name=name, other=other):
                parent = self.paths[other]
                for path in (parent, parent / "child", parent / "child" / ".."):
                    self.reject(**{name: path})

    def test_missing_file_and_loop(self):
        loop = self.base / "loop"
        loop.symlink_to(loop)
        for name, root in self.paths.items():
            with self.subTest(name=name):
                for path in (root / "missing", root / "record", loop):
                    self.reject(**{name: path})

    def test_symlink_in_either_direction(self):
        repo = self.paths["repo_root"]
        link = self.base / "alias"
        link.symlink_to(repo / "child")
        self.reject(workspace=link)
        self.reject(workspace=link / "..")
        outward = repo / "outward"
        outward.symlink_to(self.paths["workspace"])
        self.reject(workspace=outward)
        repo_alias = self.base / "repo-alias"
        repo_alias.symlink_to(repo)
        self.reject(repo_root=repo_alias, workspace=outward)
        alias = self.base / "ledger-alias"
        alias.symlink_to(self.paths["ledger_root"])
        self.reject(output_root=alias / "child")

    def test_parent_repository_of_worktree(self):
        repo = self.paths["repo_root"]
        for location in (".worktrees", ".claude/worktrees"):
            with self.subTest(location=location):
                tree = repo / location / "topic"
                tree.mkdir(parents=True)
                validate_action_paths(**(self.paths | {"repo_root": tree}))
                self.reject(repo_root=tree, workspace=repo / "child")
