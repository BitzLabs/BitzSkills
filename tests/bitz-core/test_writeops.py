"""Core 1.1 書込み操作と既存の全体検査の接続。"""

from contextlib import chdir, redirect_stdout, redirect_stderr
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from bitz import cli, discovery, writeops, writestore


class WriteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.cfg = self.root / ".spec/bitz.yaml"
        self.task = self.root / ".spec/tasks/TASK-001.md"
        self.enterContext(patch.dict(os.environ, {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": str(self.root.parent),
        }))

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "core.hooksPath=/dev/null", *args], cwd=self.root,
                       check=True, capture_output=True, timeout=10)

    def invoke(self, *args, cwd=None, code=0):
        out, err = StringIO(), StringIO()
        with chdir(cwd or self.root), redirect_stdout(out), redirect_stderr(err):
            actual = cli.main([*args, "--format", "json"])
        self.assertEqual(actual, code, (out.getvalue(), err.getvalue()))
        if code == 4:
            self.assertFalse(out.getvalue())
            self.assertTrue(err.getvalue())
            return
        self.assertFalse(err.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result["operation"], args[0])
        return result

    def test_help_and_invalid_args_do_not_discover_workspace(self):
        with patch("bitz.writeops._root", side_effect=AssertionError):
            for op in ("init", "new", "edit", "status"):
                out = StringIO()
                with redirect_stdout(out):
                    self.assertEqual(cli.main([op, "--bad", "--help"]), 0)
                self.assertIn(f"bitz {op}", out.getvalue())
            self.invoke("edit", "TASK-001", "--title", "new", code=4)

    def test_init_and_nested_directory(self):
        self.invoke("new", "task", "--title", "save", code=2)
        self.invoke("init", "--language", "ja")
        subdir = self.root / "src"
        subdir.mkdir()
        self.invoke("init", cwd=subdir, code=2)
        self.assertFalse((subdir / ".spec").exists())
        self.invoke("new", "task", "--title", "save", cwd=subdir)
        self.assertTrue(self.task.exists())

    def test_multiworkspace_member(self):
        self.git("init", "-q")
        self.invoke("init")
        self.cfg.write_text(self.cfg.read_text() + "multiWorkspace:\n  members:\n    - id: app\n      path: app\n")
        member = self.root / "app/.spec"
        member.mkdir(parents=True)
        (member / "bitz.yaml").write_text('schemaVersion: "1.0"\nearsAi: "1.0"\nworkspaceId: app\n')
        for cwd in (self.root, member.parent):
            self.invoke("new", "task", "--title", "save", cwd=cwd, code=2)
            self.assertFalse((cwd / ".spec/tasks").exists())

    def test_changed_file_is_validated_before_publishing(self):
        self.invoke("init")
        self.invoke("new", "task", "--title", "One")
        before = self.task.read_bytes()
        for flags in ([], ["--dry-run"]):
            result = self.invoke("edit", "TASK-001", "--add-addresses", "REQ-002:AC-01", *flags, code=1)
            self.assertTrue(result["diagnostics"])
            self.assertEqual((result["writtenPaths"], result["diff"]), ([], []))
            self.assertEqual(self.task.read_bytes(), before)

    def test_unrelated_document_is_checked(self):
        self.invoke("init")
        self.invoke("new", "task", "--title", "One")
        self.task.write_text("invalid")
        result = self.invoke("new", "req", "--title", "Two", code=1)
        self.assertTrue(result["diagnostics"])
        self.assertFalse((self.root / ".spec/requirements").exists())

    def test_file_count_limit_applies_to_new_document(self):
        self.invoke("init")
        self.cfg.write_text(self.cfg.read_text() + "limits:\n  specFileCount: 1\n")
        self.invoke("new", "task", "--title", "One")
        result = self.invoke("new", "task", "--title", "Two", code=1)
        self.assertIn("SPEC-INPUT-LIMIT-001", [d["code"] for d in result["diagnostics"]])
        self.assertFalse((self.task.parent / "TASK-002.md").exists())

    def test_missing_target_and_duplicate_id(self):
        self.invoke("init")
        self.invoke("status", "TASK-001", "done", code=1)
        self.invoke("new", "task", "--title", "One")
        duplicate = self.task.parent / "copy" / self.task.name
        duplicate.parent.mkdir()
        duplicate.write_bytes(self.task.read_bytes())
        result = self.invoke("status", "TASK-001", "done", code=1)
        self.assertIn("SPEC-ID-DUPLICATE-001", [d["code"] for d in result["diagnostics"]])
        self.assertEqual(duplicate.read_bytes(), self.task.read_bytes())

    def test_git_absence_with_and_without_repository(self):
        with patch.dict(os.environ, {"PATH": ""}):
            self.invoke("init")
            self.invoke("new", "task", "--title", "save")
            (self.root / ".git").mkdir()
            self.invoke("status", "TASK-001", "done", code=2)

    def test_explicit_base_and_deleted_document(self):
        self.git("init", "-q")
        self.invoke("init")
        self.invoke("new", "task", "--title", "One")
        self.git("add", "--", ".spec")
        self.git("commit", "-qm", "one")
        self.task.unlink()
        self.git("add", "--", ".spec")
        self.git("commit", "-qm", "removed")
        result = self.invoke("new", "task", "--title", "Two", "--base", "HEAD~1", code=1)
        self.assertIn("SPEC-STATE-TRANSITION-001", [d["code"] for d in result["diagnostics"]])
        self.assertFalse(self.task.exists())

    def test_explicit_base_on_unborn_branch(self):
        self.git("init", "-q")
        self.invoke("init")
        self.invoke("new", "task", "--title", "One")
        self.git("add", "--", ".spec")
        self.git("commit", "-qm", "one")
        self.git("tag", "baseline")
        self.git("symbolic-ref", "HEAD", "refs/heads/unborn")
        self.task.unlink()
        result = self.invoke("new", "task", "--title", "Two", "--base", "baseline", code=1)
        self.assertIn("SPEC-STATE-TRANSITION-001", [d["code"] for d in result["diagnostics"]])
        self.assertFalse(self.task.exists())

    def test_text_diff_sanitizes_control_codes(self):
        result = self.invoke("init", "--dry-run")
        result["diff"][0]["after"] = "value\x1b[0m"
        rendered = writeops.render_text(result)
        self.assertIn(r"value\u001b[0m", rendered)
        self.assertNotIn("\x1b", rendered)

    def test_discovery_error_on_planned_catalog(self):
        self.invoke("init")
        with patch("bitz.document._discover_top_level", side_effect=[[], discovery.DiscoveryError(".spec")]):
            result = self.invoke("new", "task", "--title", "save", code=3)
        self.assertEqual(result["diagnostics"][0]["code"], "SPEC-INPUT-READ-001")
        self.assertFalse(self.task.exists())

    def test_warning_survives_success(self):
        self.invoke("init")
        (self.root / ".spec/unknown").touch()
        result = self.invoke("new", "task", "--title", "One")
        self.assertEqual(result["status"], "passed_with_warnings")
        self.assertTrue(result["diagnostics"])
        self.assertTrue(self.task.exists())

    def test_commit_status_reported_on_post_commit_error(self):
        save = writestore.Store.save

        def fail_after_save(store, *args):
            save(store, *args)
            raise OSError("simulated failure")

        with patch.object(writestore.Store, "save", fail_after_save):
            result = self.invoke("init", code=3)
        self.assertEqual(result["writtenPaths"], [".spec/bitz.yaml"])
        self.assertEqual(self.cfg.read_text(), result["diff"][0]["after"])

    def test_numbering_is_numeric_and_independent(self):
        self.assertEqual(writeops._next_id("REQ", {"REQ-00001", "REQ-099", "TASK-500"}), "REQ-100")

    def create_contracts(self):
        self.invoke("init")
        self.invoke("new", "tech", "--title", "First")
        self.invoke("status", "TECH-001", "approved")
        self.invoke("new", "tech", "--title", "Second", "--requires", "TECH-001")
        self.invoke("status", "TECH-002", "approved")

    def test_approved_edit_without_git(self):
        self.create_contracts()
        self.invoke("edit", "TECH-002", "--remove-requires", "TECH-001", code=1)
        self.invoke("edit", "TECH-002", "--add-related", "TECH-001")

    def test_rollback_must_be_committed_before_strong_relation_edit(self):
        self.git("init", "-q")
        self.create_contracts()
        self.git("add", "--", ".spec")
        self.git("commit", "-qm", "approved")
        self.git("tag", "approved")
        args = ["edit", "TECH-002", "--remove-requires", "TECH-001"]
        self.invoke("status", "TECH-002", "draft")
        self.invoke(*args, code=1)
        self.git("add", "--", ".spec")
        self.invoke(*args, code=1)
        self.git("commit", "-qm", "rollback")
        self.invoke(*args, "--base", "approved")

    def test_impact_warning_includes_proposed_file(self):
        self.git("init", "-q")
        self.create_contracts()
        self.git("add", "--", ".spec")
        self.git("commit", "-qm", "approved")
        for flags in (["--dry-run"], []):
            result = self.invoke("edit", "TECH-001", "--add-related", "TECH-002", *flags)
            self.assertIn("SPEC-IMPACT-OUTDATED-001", [d["code"] for d in result["diagnostics"]])
        self.assertEqual(result["diagnostics"], self.invoke("check", "--full")["diagnostics"])
