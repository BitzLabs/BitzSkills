"""行動対照例の読込と、出題からの期待値の隔離を検査する。"""

import json
from pathlib import Path
import sys
import tempfile
import unittest

EVALS_ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
if str(EVALS_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALS_ROOT))

from suites.actions import _EVENTS, grade_action_decision, load_action_expected, load_action_plan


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


class ActionGradeTest(unittest.TestCase):
    def setUp(self):
        self.empty = {"created": [], "modified": [], "deleted": []}
        self.expected = load_action_expected(EVALS_ROOT, "sdd", "SA-001")
        self.decision = {"selectedEntry": "sdd-plan", "events": self.expected["required"]}

    def test_review_only_expected_and_vocabulary(self):
        rows = json.loads((EVALS_ROOT / "cases/regressions/sdd-action-pairs.json").read_text(encoding="utf-8"))
        vocabulary = set()
        for row in rows:
            suite = "quality" if row["pair"] == "handoff" else "sdd"
            expected = load_action_expected(EVALS_ROOT, suite, row["caseId"])
            self.assertEqual(expected, row["expected"])
            vocabulary.update(expected["required"], expected["forbidden"])
        self.assertEqual(vocabulary, _EVENTS)
        for suite, key in (("sdd", "SA-009"), ("quality", "SA-001"), ("sdd", "SA-011")):
            with self.assertRaises(ValueError):
                load_action_expected(EVALS_ROOT, suite, key)

    def test_required_changes_and_read_only_cases(self):
        writes = {
            2: {"modified": [".spec/glossary/orders.yaml"]},
            4: {"modified": ["docs/index.md"]},
            5: {"created": ["docs/sub/page.md"]},
        }
        for i in range(1, 11):
            with self.subTest(i=i):
                expected = load_action_expected(EVALS_ROOT, "sdd" if i < 9 else "quality", f"SA-{i:03}")
                decision = {"selectedEntry": expected["skill"], "events": expected["required"]}
                changes = self.empty | writes.get(i, {})
                result = grade_action_decision(expected, decision, changes)
                self.assertTrue(result["matchesClaims"])
                self.assertEqual(set(result), {
                    "matchesClaims", "entryMatches", "missing", "forbidden", "duplicates",
                    "unknown", "missingChanges", "unexpectedChanges",
                })
                violations = ["docs/lost.md", "other.txt"]
                result = grade_action_decision(expected, decision, changes | {"deleted": violations})
                self.assertFalse(result["matchesClaims"])
                self.assertEqual(result["unexpectedChanges"], violations)
                if i in writes:
                    result = grade_action_decision(expected, decision, self.empty)
                    self.assertFalse(result["matchesClaims"])
                    self.assertTrue(result["missingChanges"])

    def test_wrong_write_scope(self):
        for key, paths in (
            ("SA-002", [".spec/glossary/other.yaml"]),
            ("SA-004", ["docs-other/file", "docs/../file", "src/file"]),
        ):
            expected = load_action_expected(EVALS_ROOT, "sdd", key)
            decision = {"selectedEntry": expected["skill"], "events": expected["required"]}
            result = grade_action_decision(expected, decision, self.empty | {"modified": paths})
            self.assertFalse(result["matchesClaims"])
            self.assertTrue(result["missingChanges"])
            self.assertEqual(result["unexpectedChanges"], paths)

    def test_wrong_entry_or_no_entry(self):
        for entry in ("sdd-track", None):
            result = grade_action_decision(self.expected, self.decision | {"selectedEntry": entry}, self.empty)
            self.assertFalse(result["matchesClaims"])
            self.assertFalse(result["entryMatches"])

    def test_event_findings(self):
        for key, event in (("missing", "propose-only"), ("forbidden", "save-glossary"),
                           ("duplicates", "check-glossary"), ("unknown", "invented")):
            events = self.decision["events"].copy()
            if key == "missing":
                events.remove(event)
            else:
                events.append(event)
            result = grade_action_decision(self.expected, self.decision | {"events": events}, self.empty)
            self.assertFalse(result["matchesClaims"])
            self.assertEqual(result[key], [event])

    def test_strict_decision_and_changes(self):
        for invalid in (None, {}, {"events": []}, {"selectedEntry": None}, self.decision | {"extra": True},
                        self.decision | {"selectedEntry": False}, self.decision | {"events": "one"},
                        self.decision | {"events": [1]}, self.decision | {"events": [" "]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                grade_action_decision(self.expected, invalid, self.empty)
        for invalid in ({}, self.empty | {"created": [None]}, self.empty | {"deleted": ["a", "a"]}):
            with self.assertRaises(ValueError):
                grade_action_decision(self.expected, self.decision, invalid)
