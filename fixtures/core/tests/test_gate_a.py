"""Gate A 認定ロジックおよび step_assignment の単体試験（ADR-094）。"""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

FIXTURES_ROOT = Path(__file__).resolve().parents[1]
if str(FIXTURES_ROOT) not in sys.path:
    sys.path.insert(0, str(FIXTURES_ROOT))

import certify_gate_a as certify
import validate_conformance as vc
from conformance import step_assignment


def _ok_audit(extra=None):
    report = {
        "status": "Passed",
        "checks": {"matrix": {"errors": []}, "write_vectors": {"cases": 16, "status": "Passed", "errors": []}},
        "pending": [],
    }
    if extra:
        report.update(extra)
    return {"exitCode": 0, "stdout": json.dumps(report).encode("utf-8"), "stderr": b""}


def _ok_tests(code=0):
    return {"exitCode": code, "stdout": b"", "stderr": b"FAILED" if code else b""}


class GateACertificationTests(unittest.TestCase):
    def test_judge_allows_identical_passing_checkouts_and_tests(self):
        self.assertEqual(certify.judge([_ok_audit(), _ok_audit()], [_ok_tests(), _ok_tests()]), [])

    def test_judge_requires_complete_write_audit(self):
        for write in (None, {"cases": 15}, {"cases": "16"}, {"status": "Failed"}, {"errors": ["bad"]}):
            with self.subTest(write=write):
                checks = {"matrix": {"errors": []}}
                if write is not None:
                    checks["write_vectors"] = {"cases": 16, "status": "Passed", "errors": [], **write}
                result = _ok_audit({"checks": checks})
                self.assertTrue(certify.judge([result, result], [_ok_tests(), _ok_tests()]))

    def test_write_check_alone(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(vc.main(["--check", "write_vectors"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["pending"], [])
        self.assertEqual(set(report["checks"]), {"write_vectors"})
        self.assertGreaterEqual(report["checks"]["write_vectors"]["cases"], 16)

    def test_write_read_failure_and_duplicate_keys_are_pending(self):
        duplicate = '[{"expect": {"exitCode": 0, "exitCode": 1}}]'
        for kwargs in ({"side_effect": OSError()}, {"return_value": duplicate}, {"return_value": "["}):
            with self.subTest(kwargs=kwargs), patch.object(Path, "read_text", **kwargs), redirect_stdout(StringIO()) as out:
                self.assertEqual(vc.main(["--check", "write_vectors"]), 1)
                report = json.loads(out.getvalue())
                self.assertEqual(report["pending"], ["write vectors"])
                check = report["checks"]["write_vectors"]
                self.assertEqual(check["status"], "Failed")
                self.assertEqual(check["cases"], 0)
                self.assertTrue(check["errors"])

    def test_judge_rejects_mismatched_reports(self):
        r1 = _ok_audit({"checks": {"matrix": {"errors": [], "matrix_ids": 1070}}})
        r2 = _ok_audit({"checks": {"matrix": {"errors": [], "matrix_ids": 1069}}})
        errors = certify.judge([r1, r2], [_ok_tests(), _ok_tests()])
        self.assertTrue(any("一致しません" in e for e in errors))

    def test_judge_rejects_nonzero_exit_or_pending_or_failed_tests(self):
        bad_exit = _ok_audit()
        bad_exit["exitCode"] = 1
        self.assertTrue(certify.judge([bad_exit, _ok_audit()], [_ok_tests(), _ok_tests()]))

        with_pending = _ok_audit({"pending": ["something"]})
        self.assertTrue(certify.judge([with_pending, with_pending], [_ok_tests(), _ok_tests()]))

        self.assertTrue(certify.judge([_ok_audit(), _ok_audit()], [_ok_tests(0), _ok_tests(1)]))

    def test_step_assignment_passes(self):
        res = step_assignment.validate()
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["status"], "Passed")


if __name__ == "__main__":
    unittest.main()
