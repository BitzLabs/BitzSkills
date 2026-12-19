"""Step 5 の Gate B に追加 CLI 試験の両クローンの証拠を求める。"""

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


def aux_success():
    return {"exitCode": 0, "report": {"status": "Passed", "cases": 2, "errors": []}}


def index_success():
    return {"exitCode": 0, "report": {"status": "Passed", "cases": 1, "errors": []}}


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

    @patch.object(Path, "read_text", return_value='[{"id":"U01"},{"id":"U02"}]')
    def test_verify_aux_requires_every_case_in_both_reports(self, read):
        self.assertEqual(gate.judge_verify_aux([aux_success(), aux_success()]), [])
        for count in (0, 1, 3):
            self.assertTrue(gate.judge_verify_aux([aux_success()] * count))
        for invalid in ({}, {"exitCode": 0, "report": []}, {**aux_success(), "exitCode": 1},
                        {**aux_success(), "exitCode": False}, {**aux_success(), "error": "failed"}):
            self.assertTrue(gate.judge_verify_aux([aux_success(), invalid]))
        for field, bad in (("status", "Failed"), ("cases", 1), ("cases", 3), ("cases", "2"),
                           ("cases", 2.0), ("cases", True), ("errors", {}), ("errors", ["U01"])):
            result = aux_success()
            result["report"][field] = bad
            self.assertTrue(gate.judge_verify_aux([result, aux_success()]))
            del result["report"][field]
            self.assertTrue(gate.judge_verify_aux([aux_success(), result]))
        for read.return_value in ("[]", "{}", "invalid"):
            self.assertTrue(gate.judge_verify_aux([aux_success(), aux_success()]))
        read.side_effect = OSError()
        self.assertTrue(gate.judge_verify_aux([aux_success(), aux_success()]))

    @patch.object(Path, "read_text", autospec=True, return_value='[{"id":"I01"}]')
    def test_index_requires_its_own_vectors_in_both_clones(self, read):
        valid = index_success()
        self.assertEqual(gate.judge_index([valid, valid]), [])
        read.assert_called_once_with(gate.ROOT / "fixtures/core/index/vectors.json", encoding="utf-8")
        self.assertTrue(gate.judge_index([valid]))
        for invalid in (aux_success(), {**valid, "exitCode": 1},
                        {**valid, "report": {**valid["report"], "errors": ["I01"]}}):
            self.assertTrue(gate.judge_index([invalid, valid]))
            self.assertTrue(gate.judge_index([valid, invalid]))
        read.return_value = "[]"
        self.assertTrue(gate.judge_index([valid, valid]))

    def test_install_and_run_in_each_clone(self):
        def completed(code, data=b""):
            return subprocess.CompletedProcess([], code, stdout=data)

        directory = Path("/tmp/checkout1")
        with patch.object(gate.subprocess, "run", return_value=completed(1)) as run:
            failure, aux_failure, index_failure = gate.run_cli_suites("uv", directory, 900)
            self.assertTrue(gate.judge_writes([success(), failure]))
            self.assertIn("error", aux_failure)
            self.assertIn("error", index_failure)
            run.assert_called_once()
        for output in (b"", b"invalid", b'{"count":21,"count":21}', None):
            write = completed(0, output if output is not None else json.dumps(success()["report"]).encode())
            aux = completed(0, output if output is not None else json.dumps(aux_success()["report"]).encode())
            index = completed(0, output if output is not None else json.dumps(index_success()["report"]).encode())
            with patch.object(gate.subprocess, "run", side_effect=[completed(0), write, aux, index]) as run:
                reports = gate.run_cli_suites("uv", directory, 900)
                if output is None:
                    self.assertEqual(reports, (success(), aux_success(), index_success()))
                else:
                    for report in reports:
                        self.assertIn("error", report)
                install, write_run, aux_run, index_run = run.call_args_list
                self.assertEqual(install.args[0], ["uv", "sync", "--locked", "--project", gate.CORE_SOURCE])
                self.assertEqual(install.kwargs["cwd"], directory)
                self.assertEqual(install.kwargs["env"]["UV_PROJECT_ENVIRONMENT"],
                                 str(directory / gate.CORE_SOURCE / ".venv"))
                for runner, suite in ((write_run, "write"), (aux_run, "verify_aux"), (index_run, "index")):
                    self.assertEqual(runner.kwargs["cwd"], directory)
                    self.assertEqual(runner.args[0], ["uv", "run", f"fixtures/core/{suite}/runner.py", "--bitz",
                                                      str(directory / gate.CORE_SOURCE / ".venv/bin/bitz")])

    def test_explicit_python_and_checkout_override_inherited_environment(self):
        directory = Path("/tmp/checkout2")
        completed = subprocess.CompletedProcess([], 0, stdout=b"{}")
        with (patch.dict("os.environ", {"PYTHONPATH": "/other", "UV_PROJECT_ENVIRONMENT": "/other"}),
              patch.object(gate.subprocess, "run", return_value=completed) as run):
            gate.run_cli_suites("uv", directory, 900, python_spec="3.12")
        for call in run.call_args_list:
            args = call.args[0]
            self.assertEqual(args[args.index("--python") + 1], "3.12")
            env = call.kwargs["env"]
            self.assertNotIn("PYTHONPATH", env)
            self.assertEqual(env["UV_PROJECT_ENVIRONMENT"], str(directory / gate.CORE_SOURCE / ".venv"))

    def test_main_requires_all_suites_only_for_step_five(self):
        baseline = {"exitCode": 0, "stdout": b'{"allPassed":true}'}
        parser = {"exitCode": 0, "stdout": b"OK"}
        for step, result, aux, index in (
            (1, None, None, None), (4, None, None, None),
            (5, success(), aux_success(), index_success()),
            (5, {}, aux_success(), index_success()), (5, success(), {}, index_success()),
            (5, success(), aux_success(), {}),
        ):
            out = io.StringIO()
            with (patch.object(gate, "worktree_errors", return_value=[]),
                  patch.object(gate, "git", return_value=subprocess.CompletedProcess([], 0, stdout="abc")),
                  patch.object(gate.shutil, "which", return_value="uv"),
                  patch.object(gate, "version", return_value="ignored"),
                  patch.object(gate, "checkout"), patch.object(gate, "run_conformance", return_value=baseline),
                  patch.object(gate, "run_parser_adapter", return_value=parser),
                  patch.object(Path, "read_text", side_effect=[json.dumps([{}] * 16), "[{}, {}]", "[{}]"]) as read,
                  patch.object(gate, "run_cli_suites",
                               side_effect=[(success(), aux_success(), index_success()), (result, aux, index)]) as suites,
                  redirect_stdout(out)):
                code = gate.main(["--step", str(step)])
            data = json.loads(out.getvalue())
            self.assertEqual(code, int({} in (result, aux, index)))
            self.assertEqual(data["gateB"]["result"], "Failed" if code else "Passed")
            if step == 5:
                self.assertEqual(data["writeReports"], [success(), result])
                self.assertEqual(data["verifyAuxReports"], [aux_success(), aux])
                self.assertEqual(data["indexReports"], [index_success(), index])
                self.assertEqual(len({call.args[1] for call in suites.call_args_list}), 2)
            else:
                suites.assert_not_called()
                read.assert_not_called()
                self.assertNotIn("indexReports", data)
                self.assertNotIn("verifyAuxReports", data)
                self.assertNotIn("writeReports", data)
