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
from write import base_cases, runner, save_cases


def _ok_audit(extra=None):
    report = {
        "status": "Passed",
        "checks": {"matrix": {"errors": []}, "write_vectors": {"cases": 21, "status": "Passed", "errors": []}},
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
        for write in (None, {"cases": 15}, {"cases": 16}, {"cases": 20}, {"cases": "21"}, {"status": "Failed"}, {"errors": ["bad"]}):
            with self.subTest(write=write):
                checks = {"matrix": {"errors": []}}
                if write is not None:
                    checks["write_vectors"] = {"cases": 21, "status": "Passed", "errors": [], **write}
                result = _ok_audit({"checks": checks})
                self.assertTrue(certify.judge([result, result], [_ok_tests(), _ok_tests()]))

    def test_write_check_alone(self):
        with redirect_stdout(StringIO()) as out:
            self.assertEqual(vc.main(["--check", "write_vectors"]), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["pending"], [])
        self.assertEqual(set(report["checks"]), {"write_vectors"})
        self.assertEqual(report["checks"]["write_vectors"]["cases"], 21)

    def test_write_audit_rejects_missing_or_substituted_ids(self):
        for module in (base_cases, save_cases):
            for identifier in module.CASES:
                remaining = dict(module.CASES)
                value = remaining.pop(identifier)
                for invalid in (remaining, {**remaining, "WRITE-099": value}):
                    with self.subTest(identifier=identifier, count=len(invalid)), patch.object(module, "CASES", invalid):
                        report = vc.write_vectors()
                        self.assertEqual(report["status"], "Failed")
                        self.assertTrue(report["errors"])

    def test_additional_audit_failure_stops_execution(self):
        for module in (base_cases, save_cases):
            with (patch.object(module, "validate", return_value=["bad case"]),
                  patch.object(sys, "argv", ["runner.py", "--bitz", sys.executable]),
                  patch.object(runner, "run_case") as initial, redirect_stdout(StringIO()) as out):
                self.assertEqual(vc.write_vectors()["errors"], ["bad case"])
                self.assertEqual(runner.main(), 1)
                initial.assert_not_called()
                self.assertEqual(json.loads(out.getvalue())["errors"], ["bad case"])

    def test_runner_dispatches_all_write_cases_and_reports_failure(self):
        with (patch.object(sys, "argv", ["runner.py", "--bitz", sys.executable]),
              patch.object(runner, "run_case", return_value=[]) as initial,
              patch.object(base_cases, "run_case", return_value=[]) as base,
              patch.object(save_cases, "run_case", side_effect=lambda key, _: ["bad"] if key == "WRITE-020" else []) as save,
              redirect_stdout(StringIO()) as out):
            self.assertEqual(runner.main(), 1)
            self.assertEqual(initial.call_count, 16)
            observed = [call.args[0] for call in base.call_args_list + save.call_args_list]
            self.assertCountEqual(observed, [f"WRITE-{i:03}" for i in range(17, 22)])
            self.assertEqual(json.loads(out.getvalue()), {
                "status": "Failed", "count": 21, "failures": {"WRITE-020": ["bad"]},
            })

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
