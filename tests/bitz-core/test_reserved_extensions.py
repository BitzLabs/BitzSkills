"""拡張用ディレクトリは仕様文書の探索だけから除く（ADR-103）。"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bitz import check
from bitz.cliargs import parse_argv

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT / "fixtures/core/conformance/multi/MULTI-070-01/repo"
NAMES = ("notes", "extensions", "glossary")


class ReservedExtensions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def git(self, root, *args):
        subprocess.run(["git", *args], cwd=root, env=self.env, check=True, capture_output=True)

    def repo(self, multi=False):
        root = self.root / ("multi" if multi else "single")
        shutil.copytree(REPO if multi else REPO / "apps/web", root)
        self.git(root, "init", "-q")
        return root

    def commit(self, root):
        self.git(root, "add", "--", ".spec", "tests", *(["apps/web"] if (root / "apps").exists() else []))
        self.git(root, "-c", "user.name=test", "-c", "user.email=t@t", "commit", "-qm", "base")

    def run_check(self, root, *args):
        return check.run(parse_argv(["check", *args, "--format", "json"]), str(root), self.env)

    def test_type_failure_stops_discovery(self):
        real = os.lstat
        for multi in (False, True):
            root = self.repo(multi)
            spec = (root / "apps/web" if multi else root) / ".spec"
            args = ("--all-workspaces", "--base", "HEAD") if multi else ("--full",)
            for name in NAMES:
                (spec / name).mkdir()
                (spec / name / "REQ-001.md").write_text("---\ninvalid: [", encoding="utf-8")
            self.commit(root)
            result, code = self.run_check(root, *args)
            self.assertEqual((code, result["status"]), (0, "passed"), result)
            for name in NAMES:
                with self.subTest(multi=multi, name=name):
                    def fail(path, *a, **kw):
                        if path == str(spec / name):
                            raise PermissionError(path)
                        return real(path, *a, **kw)

                    with patch.object(os, "lstat", fail):
                        result, code = self.run_check(root, *args)
                    self.assertEqual((code, result["status"]), (3, "error"), result)
                    diagnostic, = result["diagnostics"]
                    self.assertEqual(diagnostic["code"], "SPEC-INPUT-READ-001")
                    self.assertEqual(diagnostic["source"], {
                        "kind": "file", "workspaceId": "web", "path": f".spec/{name}",
                    })
                    if multi:
                        self.assertEqual(result["workspaces"], [])

    def test_task_boundary_includes_addition_edit_and_deletion(self):
        root = self.repo()
        spec = root / ".spec"
        (spec / "tasks").mkdir()
        (spec / "tasks/TASK-001.md").write_text(
            "---\nid: TASK-001\ntitle: 作業\nstatus: open\nrelations:\n"
            "  addresses: [REQ-001:AC-01]\nchanges: [other.py]\n---\n# TASK-001 作業\n",
            encoding="utf-8",
        )
        added, edited, deleted = paths = [spec / name / "item.md" for name in NAMES]
        for path in paths:
            path.parent.mkdir()
        for path in (edited, deleted):
            path.write_text("before", encoding="utf-8")
        self.commit(root)
        added.write_text("added", encoding="utf-8")
        self.git(root, "add", "--", ".spec/notes/item.md")
        edited.write_text("edited", encoding="utf-8")
        deleted.unlink()
        result, code = self.run_check(root, "TASK-001", "--base", "HEAD")
        self.assertEqual(code, 1, result)
        self.assertCountEqual(
            [(d["code"], d["source"]["path"]) for d in result["diagnostics"]],
            [("SPEC-TASK-BOUNDARY-001", p.relative_to(root).as_posix()) for p in paths],
        )


if __name__ == "__main__":
    unittest.main()
