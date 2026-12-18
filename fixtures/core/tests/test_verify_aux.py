"""Gate A で ADR-101 の入力、期待値、結果の照合器を検査する。Core は起動しない。"""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from verify_aux import runner


class TestVerifyAux(unittest.TestCase):
    def test_vectors(self):
        cases = runner.VECTORS
        self.assertEqual([v["id"] for v in cases], [f"U{i:02d}" for i in range(1, 25)])
        exits = {"planned": 5, "selected_passed": 5, "failed": 1, "blocked": 2, "passed": 0, None: 4}
        for case in cases:
            with self.subTest(case=case["id"]):
                args = case["args"]
                self.assertEqual(case["exit"], exits[case.get("status")])
                self.assertIn(case.get("setup"), (None, "multi", "green", "uncovered", "empty", "missing-exe"))
                self.assertEqual(len(case["runs"]), len(set(case["runs"])))
                if "--dry-run" in args or case["exit"] == 4:
                    self.assertEqual(case["runs"], [])
                if case["exit"] == 5:
                    self.assertNotIn("--report", args)
                    self.assertEqual(case["status"], "planned" if "--dry-run" in args else "selected_passed")
                if case["exit"] == 2:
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
                self.assertEqual(len(reqs), 0 if setup == "empty" else 2)
                for req in reqs:
                    metadata = yaml.load(req.read_text().split("---")[1])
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
