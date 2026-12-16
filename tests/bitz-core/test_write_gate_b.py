"""Step 5 の Gate B に書込み試験の両クローンの証拠を求める。"""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import certify_gate_b as gate


def success():
    return {"exitCode": 0, "report": {"status": "Passed", "count": 21, "failures": {}}}


class WriteGateTests(unittest.TestCase):
    def test_both_reports_required(self):
        self.assertEqual(gate.judge_writes([success(), success()]), [])
        for count in (0, 1, 3):
            self.assertTrue(gate.judge_writes([success()] * count))

    def test_reject_invalid_evidence(self):
        for invalid in ({}, {"exitCode": 0}, {"exitCode": 0, "report": []},
                        {**success(), "exitCode": 1}, {**success(), "error": "installation failed"}):
            self.assertTrue(gate.judge_writes([success(), invalid]))
        for field, bad in (("status", "Failed"), ("count", 20), ("count", 22), ("count", "21"),
                           ("count", 21.0), ("failures", []), ("failures", {"WRITE-019": ["failure"]})):
            result = success()
            result["report"][field] = bad
            self.assertTrue(gate.judge_writes([result, success()]))
            del result["report"][field]
            self.assertTrue(gate.judge_writes([success(), result]))

    def test_install_and_run_in_each_clone(self):
        def completed(code, data=b""):
            return subprocess.CompletedProcess([], code, stdout=data)

        directory = Path("/tmp/checkout1")
        with patch.object(gate.subprocess, "run", return_value=completed(1)) as run:
            failure = gate.run_writes("uv", directory, 900)
            self.assertTrue(gate.judge_writes([success(), failure]))
            run.assert_called_once()
        for output in (b"", b"invalid", b'{"count":21,"count":21}', json.dumps(success()["report"]).encode()):
            with patch.object(gate.subprocess, "run", side_effect=[completed(0), completed(0, output)]) as run:
                report = gate.run_writes("uv", directory, 900)
                if output.startswith(b'{"status"'):
                    self.assertEqual(report, success())
                else:
                    self.assertIn("error", report)
                install, runner = run.call_args_list
                self.assertEqual(install.args[0], ["uv", "sync", "--locked", "--project", gate.CORE_SOURCE])
                self.assertEqual(install.kwargs["cwd"], directory)
                self.assertEqual(install.kwargs["env"]["UV_PROJECT_ENVIRONMENT"],
                                 str(directory / gate.CORE_SOURCE / ".venv"))
                self.assertEqual(runner.kwargs["cwd"], directory)
                self.assertEqual(runner.args[0], ["uv", "run", "fixtures/core/write/runner.py", "--bitz",
                                                  str(directory / gate.CORE_SOURCE / ".venv/bin/bitz")])

    def test_main_requires_writes_only_for_step_five(self):
        baseline = {"exitCode": 0, "stdout": b'{"allPassed":true}'}
        parser = {"exitCode": 0, "stdout": b"OK"}
        for step, result in ((1, None), (4, None), (5, success()), (5, {})):
            out = io.StringIO()
            with (patch.object(gate, "worktree_errors", return_value=[]),
                  patch.object(gate, "git", return_value=subprocess.CompletedProcess([], 0, stdout="abc")),
                  patch.object(gate.shutil, "which", return_value="uv"),
                  patch.object(gate, "version", return_value="ignored"),
                  patch.object(gate, "checkout"), patch.object(gate, "run_conformance", return_value=baseline),
                  patch.object(gate, "run_parser_adapter", return_value=parser),
                  patch.object(gate, "run_writes", side_effect=[success(), result]) as writes,
                  redirect_stdout(out)):
                code = gate.main(["--step", str(step)])
            data = json.loads(out.getvalue())
            self.assertEqual(code, int(result == {}))
            self.assertEqual(data["gateB"]["result"], "Failed" if code else "Passed")
            if step == 5:
                self.assertEqual(data["writeReports"], [success(), result])
                self.assertEqual(len({call.args[1] for call in writes.call_args_list}), 2)
            else:
                writes.assert_not_called()
                self.assertNotIn("writeReports", data)
