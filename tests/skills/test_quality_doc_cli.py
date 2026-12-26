"""Integration tests for plugins/bitz-quality/scripts/quality_doc.py."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = ROOT / "plugins/bitz-quality/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import quality_doc  # noqa: E402
import validate_quality  # noqa: E402


COMMIT_A = "a" * 40
COMMIT_B = "b" * 40


def _write_core_json(
    path: Path,
    *,
    operation: str = "check",
    status: str = "passed",
    commit: str | None = COMMIT_A,
    dirty: bool = False,
    extra: dict | None = None,
) -> dict:
    payload: dict = {"operation": operation, "status": status, "diagnostics": []}
    if commit is not None:
        payload["revision"] = {"commit": commit, "dirty": dirty}
    if operation == "context":
        payload["resolution"] = {"complete": True}
        payload["contextDigest"] = "c" * 64
    if extra:
        payload.update(extra)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


class QualityDocCliTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ws = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_init_plan_and_overwrite_guard(self):
        for band in (None, "Q0", "Q1", "Q2", "Q3"):
            out = self.ws / f"plan-{band or 'none'}.json"
            argv = ["init-plan", "--output", str(out), "--origin", "REQ-028", "--origin", "TASK-060"]
            if band is not None:
                argv += ["--band", band, "--commit", COMMIT_A]
            code, res = quality_doc.run_cli(argv)
            self.assertEqual(0, code, res)
            self.assertEqual("ok", res["status"])
            self.assertFalse(res["certifiesQuality"])
            self.assertEqual([], res["validationErrors"])
            doc = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual([], validate_quality.validate("plan", doc))

        # Existing file without --overwrite must fail without modifying file
        target = self.ws / "plan-Q2.json"
        before = target.read_bytes()
        code, res = quality_doc.run_cli(["init-plan", "--output", str(target), "--band", "Q0"])
        self.assertNotEqual(0, code)
        self.assertEqual("error", res["status"])
        self.assertFalse(res["certifiesQuality"])
        self.assertEqual(before, target.read_bytes())

        # With --overwrite it succeeds
        code, res = quality_doc.run_cli(["init-plan", "--output", str(target), "--band", "Q0", "--overwrite"])
        self.assertEqual(0, code, res)
        self.assertEqual("Q0", json.loads(target.read_text(encoding="utf-8"))["risk"]["band"])

        # Dangling symlink at output path must also be rejected without --overwrite
        dangling = self.ws / "dangling-plan.json"
        os.symlink(self.ws / "nonexistent-target.json", dangling)
        code, res = quality_doc.run_cli(["init-plan", "--output", str(dangling)])
        self.assertNotEqual(0, code)
        self.assertTrue(dangling.is_symlink())

    def test_init_review_with_and_without_plan_and_errors(self):
        plan_path = self.ws / "plan.json"
        code, _ = quality_doc.run_cli(["init-plan", "--output", str(plan_path), "--band", "Q2", "--commit", COMMIT_A])
        self.assertEqual(0, code)

        # With --plan (Q2)
        rev_path = self.ws / "review.json"
        code, res = quality_doc.run_cli(
            [
                "init-review",
                "--output",
                str(rev_path),
                "--plan",
                str(plan_path),
                "--commit",
                COMMIT_A,
                "--impl-run-id",
                "impl-1",
                "--review-run-id",
                "rev-1",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertFalse(res["certifiesQuality"])
        self.assertEqual([], res["validationErrors"])
        rev = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual([], validate_quality.validate("review", rev))
        self.assertEqual("Q2", rev["riskBand"])
        self.assertIn("quality-plan", rev["requiredEvidenceIds"])
        self.assertIn("quality-plan", rev["missingEvidenceIds"])
        self.assertEqual(1, len(rev["notRerun"]))

        # Overwrite protection on init-review
        before = rev_path.read_bytes()
        code, res = quality_doc.run_cli(["init-review", "--output", str(rev_path), "--band", "Q1"])
        self.assertNotEqual(0, code)
        self.assertEqual(before, rev_path.read_bytes())

        # Without --plan
        rev_no_plan = self.ws / "review-no-plan.json"
        code, res = quality_doc.run_cli(["init-review", "--output", str(rev_no_plan), "--band", "Q3"])
        self.assertEqual(0, code, res)
        self.assertEqual([], validate_quality.validate("review", json.loads(rev_no_plan.read_text(encoding="utf-8"))))

        # Error cases for --plan: missing, bad JSON, wrong kind, 0 required evidence
        err_out = self.ws / "should-not-exist.json"
        code, _ = quality_doc.run_cli(["init-review", "--output", str(err_out), "--plan", str(self.ws / "missing.json")])
        self.assertNotEqual(0, code)
        self.assertFalse(err_out.exists())

        bad_json = self.ws / "bad.json"
        bad_json.write_text("{broken", encoding="utf-8")
        code, _ = quality_doc.run_cli(["init-review", "--output", str(err_out), "--plan", str(bad_json)])
        self.assertNotEqual(0, code)
        self.assertFalse(err_out.exists())

        wrong_kind = self.ws / "wrong-kind.json"
        wrong_kind.write_text(json.dumps({"kind": "quality-review"}), encoding="utf-8")
        code, _ = quality_doc.run_cli(["init-review", "--output", str(err_out), "--plan", str(wrong_kind)])
        self.assertNotEqual(0, code)
        self.assertFalse(err_out.exists())

        no_req = json.loads(plan_path.read_text(encoding="utf-8"))
        for item in no_req["evidencePlan"]:
            item["priority"] = "recommended"
        no_req_path = self.ws / "no-req-plan.json"
        no_req_path.write_text(json.dumps(no_req), encoding="utf-8")
        code, _ = quality_doc.run_cli(["init-review", "--output", str(err_out), "--plan", str(no_req_path)])
        self.assertNotEqual(0, code)
        self.assertFalse(err_out.exists())

    def test_add_core_success_replace_exit4_and_status_lag(self):
        rev_path = self.ws / "review.json"
        code, _ = quality_doc.run_cli(["init-review", "--output", str(rev_path), "--band", "Q2", "--commit", COMMIT_A])
        self.assertEqual(0, code)

        # Normal check result
        check_file = self.ws / "check.json"
        _write_core_json(check_file, operation="check", status="passed", commit=COMMIT_A, extra={"customNote": "kept"})
        code, res = quality_doc.run_cli(
            [
                "add-core",
                str(rev_path),
                "--input",
                str(check_file),
                "--source",
                "evidence/check.json",
                "--argv",
                "bitz",
                "check",
                "--format",
                "json",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertEqual("appended", res["action"])
        self.assertEqual([], res["validationErrors"])
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(check_file.read_bytes()).hexdigest(), doc["coreResults"][0]["sha256"])
        self.assertEqual("kept", doc["coreResults"][0]["rawResult"]["customNote"])

        # Supplemental verify-plan (exit 5)
        vplan_file = self.ws / "verify-plan.json"
        _write_core_json(vplan_file, operation="verify-plan", status="planned", commit=COMMIT_A)
        code, res = quality_doc.run_cli(
            [
                "add-core",
                str(rev_path),
                "--input",
                str(vplan_file),
                "--role",
                "supplemental",
                "--role-reason",
                "事前計画確認",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertEqual([], res["validationErrors"])

        # exit-code 4 with non-JSON bytes
        bad_inv = self.ws / "invalid-invocation.bin"
        bad_inv.write_bytes(b"\x80\x81not-json")
        code, res = quality_doc.run_cli(
            [
                "add-core",
                str(rev_path),
                "--input",
                str(bad_inv),
                "--operation",
                "verify",
                "--exit-code",
                "4",
                "--role",
                "expected_negative",
                "--role-reason",
                "引数不正の検証",
                "--stderr",
                "error: invalid flag",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertEqual([], res["validationErrors"])
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertIsNone(doc["coreResults"][-1]["status"])
        self.assertIsNone(doc["coreResults"][-1]["rawResult"])
        self.assertEqual(hashlib.sha256(b"\x80\x81not-json").hexdigest(), doc["coreResults"][-1]["sha256"])

        # AC-07: adding a failed current_gate keeps decision='unknown' and reports validationErrors
        failed_file = self.ws / "check-failed.json"
        _write_core_json(failed_file, operation="check", status="failed", commit=COMMIT_A)
        code, res = quality_doc.run_cli(
            [
                "add-core",
                str(rev_path),
                "--input",
                str(failed_file),
                "--replace",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertEqual("replaced", res["action"])
        self.assertTrue(any("expected not_ready" in e for e in res["validationErrors"]), res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual("unknown", doc["decision"])

        # AC-07: adding a failed current_gate to a proposed plan keeps planningStatus='proposed' and reports lag
        plan_path = self.ws / "proposed-plan.json"
        quality_doc.run_cli(["init-plan", "--output", str(plan_path), "--band", "Q1", "--commit", COMMIT_A])
        plan_doc = json.loads(plan_path.read_text(encoding="utf-8"))
        plan_doc["planningStatus"] = "proposed"
        for area in plan_doc["risk"]["areas"].values():
            area["minimumBand"] = "Q1"
        plan_path.write_text(json.dumps(plan_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        code, res = quality_doc.run_cli(["add-core", str(plan_path), "--input", str(failed_file)])
        self.assertEqual(0, code, res)
        self.assertTrue(any("current Core non-success" in e for e in res["validationErrors"]), res)
        self.assertEqual("proposed", json.loads(plan_path.read_text(encoding="utf-8"))["planningStatus"])

    def test_add_core_errors_leave_document_unchanged(self):
        rev_path = self.ws / "review.json"
        quality_doc.run_cli(["init-review", "--output", str(rev_path), "--band", "Q1", "--commit", COMMIT_A])
        check_file = self.ws / "check.json"
        _write_core_json(check_file, operation="check", status="passed", commit=COMMIT_A)
        bad_commit_file = self.ws / "check-b.json"
        _write_core_json(bad_commit_file, operation="check", status="passed", commit=COMMIT_B)

        before = rev_path.read_bytes()
        error_cases = [
            ["add-core", str(rev_path), "--input", str(self.ws / "missing.json")],
            ["add-core", str(rev_path), "--input", str(check_file), "--operation", "context"],
            ["add-core", str(rev_path), "--input", str(check_file), "--exit-code", "1"],
            ["add-core", str(rev_path), "--input", str(check_file), "--commit", COMMIT_B],
            ["add-core", str(rev_path), "--input", str(bad_commit_file), "--role", "current_gate"],
            ["add-core", str(rev_path), "--input", str(check_file), "--role", "supplemental"],
            ["add-core", str(rev_path), "--input", str(check_file), "--operation", "check", "--exit-code", "4", "--stderr", ""],
        ]
        for argv in error_cases:
            with self.subTest(argv=argv):
                code, res = quality_doc.run_cli(argv)
                self.assertNotEqual(0, code, res)
                self.assertFalse(res["certifiesQuality"])
                self.assertEqual(before, rev_path.read_bytes())

        # Multiple matches with --replace must fail without modifying file
        self.assertEqual(0, quality_doc.run_cli(["add-core", str(rev_path), "--input", str(check_file)])[0])
        self.assertEqual(0, quality_doc.run_cli(["add-core", str(rev_path), "--input", str(check_file)])[0])
        before_dup = rev_path.read_bytes()
        code, res = quality_doc.run_cli(["add-core", str(rev_path), "--input", str(check_file), "--replace"])
        self.assertNotEqual(0, code)
        self.assertEqual(before_dup, rev_path.read_bytes())

    def test_update_evidence_hashes_refresh_and_no_auto_ready(self):
        # Create workspace files
        (self.ws / "ev").mkdir()
        plan_file = self.ws / "ev/plan.json"
        req_file = self.ws / "ev/req.md"
        diff_file = self.ws / "ev/diff.patch"
        quality_doc.run_cli(["init-plan", "--output", str(plan_file), "--band", "Q2", "--commit", COMMIT_A])
        req_file.write_text("# REQ\n", encoding="utf-8")
        diff_file.write_text("diff --git a/x b/x\n", encoding="utf-8")

        rev_path = self.ws / "ev/review.json"
        quality_doc.run_cli(["init-review", "--output", str(rev_path), "--plan", str(plan_file), "--commit", COMMIT_A])

        # Add context + check and set independent=True so that collecting all evidence triggers expected ready lag
        ctx_file = self.ws / "ev/context.json"
        chk_file = self.ws / "ev/check.json"
        _write_core_json(ctx_file, operation="context", status="passed", commit=COMMIT_A)
        _write_core_json(chk_file, operation="check", status="passed", commit=COMMIT_A)
        self.assertEqual(0, quality_doc.run_cli(["add-core", str(rev_path), "--input", str(ctx_file)])[0])
        self.assertEqual(0, quality_doc.run_cli(["add-core", str(rev_path), "--input", str(chk_file)])[0])

        rev = json.loads(rev_path.read_text(encoding="utf-8"))
        rev["independence"].update(
            independent=True,
            freshContext=True,
            implementationRunId="impl-1",
            reviewRunId="rev-1",
            directChecks=["直接検分済み"],
        )
        rev_path.write_text(json.dumps(rev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        # Collect quality-plan + requirements first
        code, res = quality_doc.run_cli(
            [
                "update-evidence",
                str(rev_path),
                "--workspace",
                str(self.ws),
                "--evidence",
                "quality-plan=ev/plan.json",
                "--evidence",
                "requirements=ev/req.md",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertEqual([], res["validationErrors"])
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertTrue(doc["qualityPlanPresent"])
        self.assertEqual(["diff-review"], doc["missingEvidenceIds"])
        self.assertEqual([], doc["notRerun"])

        # Collect final required evidence -> AC-07: decision stays 'unknown', validationErrors reports expected ready
        code, res = quality_doc.run_cli(
            [
                "update-evidence",
                str(rev_path),
                "--workspace",
                str(self.ws),
                "--evidence",
                "diff-review=ev/diff.patch",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertTrue(any("expected ready" in e for e in res["validationErrors"]), res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual("unknown", doc["decision"])
        self.assertEqual([], doc["missingEvidenceIds"])

        # Modify diff.patch and run --refresh
        diff_file.write_text("diff --git a/x b/x\n+updated\n", encoding="utf-8")
        new_sha = hashlib.sha256(diff_file.read_bytes()).hexdigest()
        code, res = quality_doc.run_cli(
            [
                "update-evidence",
                str(rev_path),
                "--workspace",
                str(self.ws),
                "--refresh",
            ]
        )
        self.assertEqual(0, code, res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        by_id = {e["evidenceId"]: e for e in doc["collectedEvidence"]}
        self.assertEqual(new_sha, by_id["diff-review"]["sha256"])

    def test_update_evidence_rejects_unsafe_paths_and_symlinks(self):
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        outside_file = Path(outside.name) / "secret.txt"
        outside_file.write_text("secret", encoding="utf-8")

        real_dir = self.ws / "real_dir"
        real_dir.mkdir()
        real_file = real_dir / "ok.txt"
        real_file.write_text("ok", encoding="utf-8")

        # Symlink file and symlink intermediate directory
        sym_file = self.ws / "sym.txt"
        os.symlink(real_file, sym_file)
        sym_dir = self.ws / "sym_dir"
        os.symlink(real_dir, sym_dir)

        rev_path = self.ws / "review.json"
        quality_doc.run_cli(["init-review", "--output", str(rev_path), "--band", "Q1", "--commit", COMMIT_A])
        before = rev_path.read_bytes()

        bad_paths = [
            "file:///etc/passwd",
            "/etc/passwd",
            "real_dir/ok\x00.txt",
            "../outside.txt",
            "real_dir/../../outside.txt",
            "sym.txt",
            "sym_dir/ok.txt",
            "real_dir",
            "missing.txt",
        ]
        for bad in bad_paths:
            with self.subTest(bad=bad):
                code, res = quality_doc.run_cli(
                    [
                        "update-evidence",
                        str(rev_path),
                        "--workspace",
                        str(self.ws),
                        "--evidence",
                        f"requirements={bad}",
                    ]
                )
                self.assertNotEqual(0, code, res)
                self.assertFalse(res["certifiesQuality"])
                self.assertEqual(before, rev_path.read_bytes())

        # Unresolved subjectCommit and wrong document kind
        rev_no_commit = self.ws / "review-no-commit.json"
        quality_doc.run_cli(["init-review", "--output", str(rev_no_commit), "--band", "Q1"])
        before_nc = rev_no_commit.read_bytes()
        code, _ = quality_doc.run_cli(
            ["update-evidence", str(rev_no_commit), "--workspace", str(self.ws), "--evidence", "requirements=real_dir/ok.txt"]
        )
        self.assertNotEqual(0, code)
        self.assertEqual(before_nc, rev_no_commit.read_bytes())

        plan_path = self.ws / "plan.json"
        quality_doc.run_cli(["init-plan", "--output", str(plan_path), "--band", "Q1", "--commit", COMMIT_A])
        before_plan = plan_path.read_bytes()
        code, _ = quality_doc.run_cli(
            ["update-evidence", str(plan_path), "--workspace", str(self.ws), "--evidence", "requirements=real_dir/ok.txt"]
        )
        self.assertNotEqual(0, code)
        self.assertEqual(before_plan, plan_path.read_bytes())

    def test_update_evidence_rejects_dangling_symlink_and_refresh_symlink_swap(self):
        rev_path = self.ws / "review.json"
        quality_doc.run_cli(["init-review", "--output", str(rev_path), "--band", "Q1", "--commit", COMMIT_A])

        # Dangling symlink must be rejected without modifying review.json
        dangling_ev = self.ws / "dangling_ev.txt"
        os.symlink(self.ws / "nonexistent_target.txt", dangling_ev)
        before_dangling = rev_path.read_bytes()
        code, res = quality_doc.run_cli(
            [
                "update-evidence",
                str(rev_path),
                "--workspace",
                str(self.ws),
                "--evidence",
                "requirements=dangling_ev.txt",
            ]
        )
        self.assertNotEqual(0, code, res)
        self.assertFalse(res["certifiesQuality"])
        self.assertEqual(before_dangling, rev_path.read_bytes())

        # Collect a legitimate file under a real subdirectory, then swap the directory to a symlink
        sub_dir = self.ws / "ev_sub"
        sub_dir.mkdir()
        req_file = sub_dir / "req.md"
        req_file.write_text("# req v1\n", encoding="utf-8")
        code, res = quality_doc.run_cli(
            [
                "update-evidence",
                str(rev_path),
                "--workspace",
                str(self.ws),
                "--evidence",
                "requirements=ev_sub/req.md",
            ]
        )
        self.assertEqual(0, code, res)

        moved_dir = self.ws / "ev_sub_moved"
        sub_dir.rename(moved_dir)
        (moved_dir / "req.md").write_text("# req v2\n", encoding="utf-8")
        os.symlink(moved_dir, sub_dir)

        before_refresh = rev_path.read_bytes()
        code, res = quality_doc.run_cli(
            [
                "update-evidence",
                str(rev_path),
                "--workspace",
                str(self.ws),
                "--refresh",
            ]
        )
        self.assertNotEqual(0, code, res)
        self.assertFalse(res["certifiesQuality"])
        self.assertEqual(before_refresh, rev_path.read_bytes())

    def test_add_core_argv_json_and_preprocessing_regressions(self):
        rev_path = self.ws / "review.json"
        quality_doc.run_cli(["init-review", "--output", str(rev_path), "--band", "Q1", "--commit", COMMIT_A])
        check_file = self.ws / "check.json"
        _write_core_json(check_file, operation="check", status="passed", commit=COMMIT_A)

        # --argv-json valid case with known flag name inside array
        code, res = quality_doc.run_cli(
            [
                "add-core",
                str(rev_path),
                "--input",
                str(check_file),
                "--argv-json",
                '["bitz","check","--cwd","/tmp"]',
            ]
        )
        self.assertEqual(0, code, res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual(["bitz", "check", "--cwd", "/tmp"], doc["coreResults"][-1]["argv"])
        self.assertEqual(".", doc["coreResults"][-1]["cwd"])

        # --argv-json invalid cases and simultaneous --argv + --argv-json must fail without modifying file
        before = rev_path.read_bytes()
        bad_cases = [
            ["add-core", str(rev_path), "--input", str(check_file), "--argv-json", "{invalid"],
            ["add-core", str(rev_path), "--input", str(check_file), "--argv-json", '{"a": 1}'],
            ["add-core", str(rev_path), "--input", str(check_file), "--argv-json", "[]"],
            ["add-core", str(rev_path), "--input", str(check_file), "--argv-json", '["bitz", ""]'],
            ["add-core", str(rev_path), "--input", str(check_file), "--argv-json", '["bitz", 123]'],
            [
                "add-core",
                str(rev_path),
                "--input",
                str(check_file),
                "--argv",
                "bitz",
                "check",
                "--argv-json",
                '["bitz","check"]',
            ],
            [
                "add-core",
                str(rev_path),
                "--input",
                str(check_file),
                "--argv-json",
                '["bitz","check"]',
                "--argv",
                "bitz",
                "check",
            ],
            ["add-core", "--input", str(check_file), "--argv", "--", str(rev_path)],
        ]
        for argv in bad_cases:
            with self.subTest(argv=argv):
                code, res = quality_doc.run_cli(argv)
                self.assertNotEqual(0, code, res)
                self.assertFalse(res["certifiesQuality"])
                self.assertEqual(before, rev_path.read_bytes())

        # --role-reason --argv must not treat '--argv' as starting --argv extraction
        code, res = quality_doc.run_cli(
            [
                "add-core",
                str(rev_path),
                "--input",
                str(check_file),
                "--role-reason",
                "--argv",
                "--replace",
            ]
        )
        self.assertEqual(0, code, res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual("--argv", doc["coreResults"][-1]["roleReason"])
        self.assertEqual(["bitz", "check"], doc["coreResults"][-1]["argv"])

        # --argv ... -- preserves known flag names (--cwd) and passes trailing positional document to argparse
        code, res = quality_doc.run_cli(
            [
                "add-core",
                "--input",
                str(check_file),
                "--replace",
                "--argv",
                "bitz",
                "check",
                "--cwd",
                "/tmp",
                "--",
                str(rev_path),
            ]
        )
        self.assertEqual(0, code, res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual(["bitz", "check", "--cwd", "/tmp"], doc["coreResults"][-1]["argv"])
        self.assertEqual(".", doc["coreResults"][-1]["cwd"])

        # --argv ... -- followed by regular options (--cwd) and positional document
        code, res = quality_doc.run_cli(
            [
                "add-core",
                "--input",
                str(check_file),
                "--replace",
                "--argv",
                "bitz",
                "check",
                "--cwd",
                "/tmp",
                "--",
                "--cwd",
                "/work",
                str(rev_path),
            ]
        )
        self.assertEqual(0, code, res)
        doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual(["bitz", "check", "--cwd", "/tmp"], doc["coreResults"][-1]["argv"])
        self.assertEqual("/work", doc["coreResults"][-1]["cwd"])

    def test_subprocess_cli_json_output_on_success_and_error(self):
        out = self.ws / "sub-plan.json"
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "quality_doc.py"), "init-plan", "--output", str(out), "--band", "Q2"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual("ok", payload["status"])
        self.assertFalse(payload["certifiesQuality"])

        # Argument error also returns JSON with certifiesQuality: false
        proc_err = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "quality_doc.py"), "init-plan"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(0, proc_err.returncode)
        err_payload = json.loads(proc_err.stdout)
        self.assertEqual("error", err_payload["status"])
        self.assertFalse(err_payload["certifiesQuality"])

    def test_existing_validator_and_examples_remain_intact(self):
        examples_dir = ROOT / "plugins/bitz-quality/examples"
        plan_ex = json.loads((examples_dir / "local-change-plan.json").read_text(encoding="utf-8"))
        review_ex = json.loads((examples_dir / "missing-evidence-review.json").read_text(encoding="utf-8"))
        self.assertEqual([], validate_quality.validate("plan", plan_ex))
        self.assertEqual([], validate_quality.validate("review", review_ex))

    def _make_valid_review_file(self, name: str = "review.json") -> Path:
        examples_dir = ROOT / "plugins/bitz-quality/examples"
        doc = json.loads((examples_dir / "missing-evidence-review.json").read_text(encoding="utf-8"))
        doc["subjectCommit"] = COMMIT_A
        doc["independence"].update(independent=True, freshContext=True, directChecks=["direct"])
        doc["collectedEvidence"] = [
            {
                "evidenceId": eid,
                # 実在しないパスでも revalidate-evidence は実ファイル照合を行わない（AC-05）
                "source": f"nonexistent/{eid}.txt",
                "sha256": hashlib.sha256(eid.encode("utf-8")).hexdigest(),
                "subjectCommit": COMMIT_A,
            }
            for eid in doc["requiredEvidenceIds"]
        ]
        doc["missingEvidenceIds"] = []
        doc["notRerun"] = []
        core_results = []
        for op in ("context", "check"):
            raw: dict = {"operation": op, "status": "passed", "revision": {"commit": COMMIT_A, "dirty": False}, "diagnostics": []}
            if op == "context":
                raw["resolution"] = {"complete": True}
                raw["contextDigest"] = "c" * 64
            core_results.append(
                {
                    "operation": op,
                    "status": "passed",
                    "exitCode": 0,
                    "source": f"core-{op}.json",
                    "sha256": hashlib.sha256(json.dumps(raw).encode("utf-8")).hexdigest(),
                    "subjectCommit": COMMIT_A,
                    "role": "current_gate",
                    "roleReason": "test",
                    "argv": ["bitz", op],
                    "cwd": ".",
                    "rawResult": raw,
                    "stderr": "",
                }
            )
        doc["coreResults"] = core_results
        doc["decision"] = "ready"
        self.assertEqual([], validate_quality.validate("review", doc))
        path = self.ws / name
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return path

    def test_revalidate_evidence_cli_success_default_at_and_replace(self):
        rev_path = self._make_valid_review_file()
        before_doc = json.loads(rev_path.read_text(encoding="utf-8"))
        eids = before_doc["requiredEvidenceIds"]
        first_eid = eids[0]
        orig_entry = dict(before_doc["collectedEvidence"][0])

        # --at 省略時は UTC ISO 8601 (YYYY-MM-DDTHH:MM:SSZ) が補完され、source 実ファイル不在でも成功する
        code, res = quality_doc.run_cli(
            [
                "revalidate-evidence",
                str(rev_path),
                "--evidence-id",
                first_eid,
                "--commit",
                COMMIT_B,
                "--by",
                "reviewer",
                "--reason",
                "無関係なファイル追加のみ",
                "--checked-path",
                "src/other.py",
            ]
        )
        self.assertEqual(0, code, res)
        self.assertEqual("revalidate-evidence", res["operation"])
        self.assertEqual("ok", res["status"])
        self.assertFalse(res["certifiesQuality"])
        self.assertEqual([first_eid], res["revalidatedEvidenceIds"])

        after_doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual([], validate_quality.validate("review", after_doc))
        entry = after_doc["collectedEvidence"][0]
        self.assertEqual(orig_entry["subjectCommit"], entry["subjectCommit"])
        self.assertEqual(orig_entry["source"], entry["source"])
        self.assertEqual(orig_entry["sha256"], entry["sha256"])
        self.assertRegex(entry["revalidated"]["at"], r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")

        # 既存 revalidated がある要素は --replace なしで exit 1（ファイル非変更）
        snapshot = rev_path.read_bytes()
        code_dup, res_dup = quality_doc.run_cli(
            [
                "revalidate-evidence",
                str(rev_path),
                "--evidence-id",
                first_eid,
                "--commit",
                "c" * 40,
                "--by",
                "reviewer-2",
                "--reason",
                "上書き試行",
                "--checked-path",
                "src/other.py",
            ]
        )
        self.assertEqual(1, code_dup)
        self.assertEqual("error", res_dup["status"])
        self.assertFalse(res_dup["certifiesQuality"])
        self.assertEqual(snapshot, rev_path.read_bytes())

        # --replace と明示 --at で上書き成功
        code_rep, res_rep = quality_doc.run_cli(
            [
                "revalidate-evidence",
                str(rev_path),
                "--evidence-id",
                first_eid,
                "--commit",
                "c" * 40,
                "--by",
                "reviewer-2",
                "--reason",
                "上書き確認",
                "--checked-path",
                "src/other.py",
                "--checked-path",
                "src/other2.py",
                "--at",
                "2026-12-26T09:00:00+09:00",
                "--replace",
            ]
        )
        self.assertEqual(0, code_rep, res_rep)
        rep_doc = json.loads(rev_path.read_text(encoding="utf-8"))
        self.assertEqual("c" * 40, rep_doc["collectedEvidence"][0]["revalidated"]["commit"])
        self.assertEqual("2026-12-26T09:00:00+09:00", rep_doc["collectedEvidence"][0]["revalidated"]["at"])

    def test_revalidate_evidence_cli_errors_do_not_modify_file(self):
        rev_path = self._make_valid_review_file()
        first_eid = json.loads(rev_path.read_text(encoding="utf-8"))["requiredEvidenceIds"][0]
        snapshot = rev_path.read_bytes()

        # 引数不足 → exit 2
        code_arg, res_arg = quality_doc.run_cli(["revalidate-evidence", str(rev_path), "--evidence-id", first_eid])
        self.assertEqual(2, code_arg)
        self.assertEqual("error", res_arg["status"])
        self.assertFalse(res_arg["certifiesQuality"])
        self.assertEqual(snapshot, rev_path.read_bytes())

        # 検証・処理誤り → exit 1 かつファイル非変更
        bad_invocations = [
            ["--evidence-id", "unknown-id", "--commit", COMMIT_B, "--by", "r", "--reason", "ok", "--checked-path", "a.py"],
            ["--evidence-id", first_eid, "--evidence-id", first_eid, "--commit", COMMIT_B, "--by", "r", "--reason", "ok", "--checked-path", "a.py"],
            ["--evidence-id", first_eid, "--commit", COMMIT_B, "--by", "r", "--reason", "ok", "--checked-path", "a.py", "--checked-path", "a.py"],
            ["--evidence-id", first_eid, "--commit", COMMIT_A, "--by", "r", "--reason", "ok", "--checked-path", "a.py"],
            ["--evidence-id", first_eid, "--commit", "bad-commit", "--by", "r", "--reason", "ok", "--checked-path", "a.py"],
            ["--evidence-id", first_eid, "--commit", COMMIT_B, "--by", "r", "--reason", "ok", "--checked-path", "a.py", "--at", "2026-02-30"],
            ["--evidence-id", first_eid, "--commit", COMMIT_B, "--by", "r", "--reason", "ok", "--checked-path", "../escape.py"],
            ["--evidence-id", first_eid, "--commit", COMMIT_B, "--by", "   ", "--reason", "ok", "--checked-path", "a.py"],
            ["--evidence-id", first_eid, "--commit", COMMIT_B, "--by", "r", "--reason", "  ", "--checked-path", "a.py"],
        ]
        for extra in bad_invocations:
            with self.subTest(extra=extra):
                code, res = quality_doc.run_cli(["revalidate-evidence", str(rev_path), *extra])
                self.assertEqual(1, code, res)
                self.assertEqual("error", res["status"])
                self.assertFalse(res["certifiesQuality"])
                self.assertEqual(snapshot, rev_path.read_bytes())

        # 対象が plan.json の場合も exit 1 かつファイル非変更
        plan_path = self.ws / "plan.json"
        quality_doc.run_cli(["init-plan", "--output", str(plan_path), "--band", "Q2", "--commit", COMMIT_A])
        plan_snapshot = plan_path.read_bytes()
        code_plan, res_plan = quality_doc.run_cli(
            [
                "revalidate-evidence",
                str(plan_path),
                "--evidence-id",
                "requirements",
                "--commit",
                COMMIT_B,
                "--by",
                "r",
                "--reason",
                "ok",
                "--checked-path",
                "a.py",
            ]
        )
        self.assertEqual(1, code_plan)
        self.assertEqual("error", res_plan["status"])
        self.assertEqual(plan_snapshot, plan_path.read_bytes())


if __name__ == "__main__":
    unittest.main()
