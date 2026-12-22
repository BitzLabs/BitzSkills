"""行動対照例の読込と、出題からの期待値の隔離を検査する。"""

import json
from pathlib import Path
import sys
import tempfile
import unittest

EVALS_ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
if str(EVALS_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALS_ROOT))

from suites.actions import load_action_plan


class ActionPlanTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        relative = "cases/regressions/sdd-action-pairs.json"
        self.path = self.root / relative
        self.path.parent.mkdir(parents=True)
        self.source = (EVALS_ROOT / relative).read_text(encoding="utf-8")

    def test_only_inputs_in_id_order(self):
        rows = json.loads(self.source)
        self.path.write_text(json.dumps(rows[::-1]), encoding="utf-8")
        by_id = {row["caseId"]: row for row in rows}
        for suite, ids in (("sdd", range(1, 9)), ("quality", range(9, 11))):
            plan = load_action_plan(self.root, suite)
            self.assertEqual([row["caseId"] for row in plan], [f"SA-{i:03}" for i in ids])
            for row in plan:
                original = by_id[row["caseId"]]
                self.assertEqual(row, {k: original[k] for k in ("caseId", "prompt", "context")})
        with self.assertRaises(ValueError):
            load_action_plan(self.root, "core")

    def test_invalid_rows_even_outside_selected_suite(self):
        for patch in (
            {"caseId": "SA-002"}, {"caseId": []}, {"pair": "record"},
            {"prompt": " "}, {"context": [{}]}, {"extra": True},
            {"expected": None}, {"expected": {"skill": "sdd-track"}},
            {"expected": {"extra": True}}, {"expected": {"required": []}},
            {"expected": {"forbidden": [None]}}, {"expected": {"required": ["a", "a"]}},
            {"expected": {"required": ["a"], "forbidden": ["a"]}},
        ):
            rows = json.loads(self.source)
            if isinstance(patch.get("expected"), dict):
                rows[0]["expected"].update(patch["expected"])
            else:
                rows[0].update(patch)
            self.path.write_text(json.dumps(rows), encoding="utf-8")
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                load_action_plan(self.root, "quality")

    def test_missing_case_or_field(self):
        rows = json.loads(self.source)
        rows[0].pop("expected")
        for invalid in (rows, rows[1:]):
            self.path.write_text(json.dumps(invalid), encoding="utf-8")
            with self.subTest(count=len(invalid)), self.assertRaises(ValueError):
                load_action_plan(self.root, "sdd")

    def test_duplicate_json_key(self):
        raw = self.source.replace('"skill":', '"skill": null, "skill":', 1)
        self.path.write_text(raw, encoding="utf-8")
        with self.assertRaises(ValueError):
            load_action_plan(self.root, "sdd")
