"""Gate A 認定ロジックおよび step_assignment の単体試験（ADR-094）。"""
import json
from pathlib import Path
import sys
import unittest

FIXTURES_ROOT = Path(__file__).resolve().parents[1]
if str(FIXTURES_ROOT) not in sys.path:
    sys.path.insert(0, str(FIXTURES_ROOT))

import certify_gate_a as certify
from conformance import step_assignment


def _ok_audit(extra=None):
    report = {"status": "Passed", "checks": {"matrix": {"errors": []}}, "pending": []}
    if extra:
        report.update(extra)
    return {"exitCode": 0, "stdout": json.dumps(report).encode("utf-8"), "stderr": b""}


def _ok_tests(code=0):
    return {"exitCode": code, "stdout": b"", "stderr": b"FAILED" if code else b""}


class GateACertificationTests(unittest.TestCase):
    def test_judge_allows_identical_passing_checkouts_and_tests(self):
        self.assertEqual(certify.judge([_ok_audit(), _ok_audit()], [_ok_tests(), _ok_tests()]), [])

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
