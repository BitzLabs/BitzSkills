"""Gate A で ADR-101・102 の入力、期待値、結果の照合器を検査する。Core は起動しない。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from verify_aux import runner


class TestVerifyAux(unittest.TestCase):
    def test_vectors(self):
        cases = runner.VECTORS
        self.assertEqual([v["id"] for v in cases], [f"U{i:02d}" for i in range(1, 41)])
        exits = {"error": 3, "planned": 5, "selected_passed": 5, "failed": 1, "blocked": 2, "passed": 0, None: 4}
        for case in cases:
            with self.subTest(case=case["id"]):
                args = case["args"]
                self.assertEqual(case["exit"], exits[case.get("status")])
                self.assertIn(case.get("setup"), (None, "multi", "green", "uncovered", "empty", "missing-exe", *runner.PARTIAL))
                self.assertEqual(len(case["runs"]), len(set(case["runs"])))
                if "--dry-run" in args or case["exit"] == 4:
                    self.assertEqual(case["runs"], [])
                if case["exit"] == 5:
                    self.assertNotIn("--report", args)
                    self.assertEqual(case["status"], "planned" if "--dry-run" in args else "selected_passed")
                if case["exit"] == 2 and case.get("setup") not in runner.PARTIAL:
                    self.assertIn("diagnostic", case)
                if "--command" in args and case["exit"] != 4:
                    selected = {args[i+1] for i, a in enumerate(args) if a == "--command"}
                    self.assertTrue(all(b.split("::")[1] in selected for b in case["runs"]))
        self.assertEqual(cases[6]["diagnostic"], "SPEC-VERIFY-UNKNOWN-001")
        self.assertEqual(cases[7]["diagnostic"], "SPEC-VERIFY-UNASSIGNED-001")

    def test_workspace(self):
        for setup in {v.get("setup") for v in runner.VECTORS}:
            with self.subTest(setup=setup), TemporaryDirectory() as tmp:
                root = Path(tmp)
                runner.workspace(root, "root", setup)
                yaml = YAML(typ="safe")
                config = yaml.load(root / ".spec/bitz.yaml")
                self.assertEqual(set(config["verify"]["commands"]), {"unit", "integration", "unused"})
                reqs = list((root / ".spec/requirements").glob("*.md"))
                expected = 0 if setup == "empty" else 2
                if setup in runner.PARTIAL and setup != "partial-shared":
                    expected = 1
                self.assertEqual(len(reqs), expected)
                if setup == "partial-multi":
                    runner.workspace(root / "api", "api", setup)
                    root = root / "api"
                    reqs = [root / ".spec/technical/TECH-001.md"]
                for req in reqs:
                    metadata = yaml.load(req.read_text().split("---")[1])
                    if setup in runner.PARTIAL:
                        self.assertEqual([t["command"] for t in metadata["tests"]], ["integration", "unit"])
                        self.assertEqual(metadata["tests"][0]["covers"], metadata["tests"][1]["covers"])
                    for test in metadata.get("tests", []):
                        self.assertTrue((root / test["path"]).is_file())
                        self.assertIn(test["command"], config["verify"]["commands"])

    def test_plan(self):
        Draft202012Validator.check_schema(runner.AUX)
        plan = {"schemaVersion": "1.1", "operation": "verify-plan", "scope": "all",
                "status": "planned", "requestedCommands": ["unit"], "commands": [], "diagnostics": [],
                "targetResults": [{"target": "REQ-001", "bindingRefs": ["root::integration"]},
                                  {"target": "REQ-002", "bindingRefs": ["root::unit"]}],
                "bindings": [
                    {"id": "root::integration", "selected": False, "execution": "not_started",
                     "argv": ["python3", "run.py", "root::integration", "1"], "timeoutSeconds": 7, "cwd": "project"},
                    {"id": "root::unit", "selected": True, "execution": "not_started",
                     "argv": ["python3", "run.py", "root::unit", "0", "a.py", "z.py"], "timeoutSeconds": 7, "cwd": "."}
                ]}
        case = runner.VECTORS[1]
        runner.check_aux(case, plan)
        for change in ({"status": "passed"}, {"commands": [{}]}, {"bindings": plan["bindings"][1:]},
                       {"requestedCommands": []}, {"diagnostics": [{}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.check_aux(case, plan | change)
        plan["bindings"][0]["execution"] = "passed"
        with self.assertRaises(ValueError):
            runner.check_aux(case, plan)

    def test_partial_vectors(self):
        for case in runner.VECTORS[24:]:
            with self.subTest(case=case["id"]):
                args, setup = case["args"], case["setup"]
                self.assertIn(setup, runner.PARTIAL)
                skip = "--dry-run" in args or "integration" in args or setup == "partial-none"
                binding = "api::unit" if setup == "partial-multi" else "root::unit"
                self.assertEqual(case["runs"], [] if skip else [binding])
                status = {"partial-fail": "failed", "partial-signal": "error"}.get(setup, "blocked")
                self.assertEqual(case["status"], "blocked" if skip else status)

    def test_partial_selection(self):
        case = next(c for c in runner.VECTORS if c["id"] == "U38")
        blocked = {"code": "SPEC-VERIFY-BLOCKED-001", "severity": "error", "resultStatus": "blocked",
                   "source": {"kind": "environment", "component": "command"}, "summary": "実行ファイルがない"}
        plan = {"schemaVersion": "1.1", "operation": "verify-selected", "scope": "selected",
                "status": "blocked", "requestedCommands": ["integration"], "commands": [],
                "diagnostics": [blocked],
                "targetResults": [{"target": "REQ-001", "bindingRefs": ["root::unit"]}],
                "bindings": [
                    {"id": "root::integration", "selected": True, "execution": "not_started",
                     "argv": ["./absent", "run.py", "root::integration", "1"], "timeoutSeconds": 20,
                     "cwd": "project"},
                    {"id": "root::unit", "selected": False, "execution": "not_started",
                     "argv": ["python3", "run.py", "root::unit", "1", "a.py"], "timeoutSeconds": 20, "cwd": "."}
                ]}
        runner.check_partial(case, plan)
        for change in ({"diagnostics": []}, {"diagnostics": [blocked, blocked]},
                       {"bindings": plan["bindings"][1:]},
                       {"targetResults": [{"target": "REQ-001", "bindingRefs": []}]},
                       {"targetResults": [{"target": "REQ-001", "bindingRefs": ["root::integration"]}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.check_partial(case, plan | change)

    def test_partial_multi(self):
        case = next(c for c in runner.VECTORS if c["id"] == "U34")
        blocked = {"code": "SPEC-VERIFY-BLOCKED-001", "severity": "error", "resultStatus": "blocked",
                   "source": {"kind": "environment", "component": "command"}, "summary": "実行ファイルがない"}
        target = {"status": "blocked", "bindingRefs": ["api::unit"], "diagnostics": [],
                  "contextDigest": "sha256:" + "0"*64, "statements": ["root::REQ-001:AC-01"]}
        command = {"bindingId": "api::unit", "workspaceId": "api", "name": "unit", "status": "passed",
                   "termination": "exit", "cwd": ".", "argv": ["python3", "run.py", "api::unit", "0", "a.py"],
                   "tests": ["a.py"], "covers": ["root::REQ-001:AC-01"], "exitCode": 0, "timeoutSeconds": 20,
                   "stdoutExcerpt": "", "stderrExcerpt": "", "stdoutTruncated": False,
                   "stderrTruncated": False, "durationMs": 1}
        root = {"id": "root", "path": ".", "status": "blocked", "commands": [], "durationMs": 1,
                "diagnostics": [], "targetResults": [target | {"target": "root::REQ-001"}]}
        api = {"id": "api", "path": "api", "status": "blocked", "commands": [command], "durationMs": 1,
               "diagnostics": [blocked], "targetResults": [target | {"target": "api::TECH-001"}]}
        result = {"schemaVersion": "1.0", "operation": "verify", "scope": "all-workspaces",
                  "status": "blocked", "multiWorkspace": {"id": "root", "path": "."},
                  "revision": {"commit": "0"*40, "dirty": False}, "durationMs": 2,
                  "workspaces": [root, api], "diagnostics": []}
        runner.check_partial(case, result)
        for change in ({"diagnostics": [blocked]}, {"commands": [command]}, {"status": "passed"},
                       {"targetResults": [root["targetResults"][0] | {"bindingRefs": []}]},
                       {"targetResults": [root["targetResults"][0] | {"status": "passed"}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                runner.check_partial(case, result | {"workspaces": [root | change, api]})
