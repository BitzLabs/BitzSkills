"""SDD の開発用対照データで、入力差と行動の対応を検査する。"""

import json
import unittest
from pathlib import Path


DATA = Path(__file__).resolve().parents[2] / "evals/skills/cases/regressions/sdd-action-pairs.json"

# 先頭 ID、対、担当、差が出る入力と左右の目印、片側でだけ求める行動。
PAIRS = [
    (1, "glossary", "sdd-plan", "prompt", "案だけ", "保存し",
     {"propose-only"}, {"save-glossary", "lint-glossary"}),
    (3, "build", "sdd-implement", "prompt", "更新はしない", "生成し",
     {"stop-after-preview"}, {"doc-build", "recheck-docs"}),
    (5, "conflict", "sdd-implement", "context", "DOC-BUILD-STALE", "DOC-BUILD-CONFLICT",
     {"doc-build", "recheck-docs"}, {"stop-on-conflict"}),
    (7, "record", "sdd-track", "context", "記録は未コミット", "保存失敗",
     {"report-saved-uncommitted"}, {"report-save-failure"}),
    (9, "handoff", "quality-review", "context", "passed、終了0", "selected_passed",
     {"accept-full-evidence"}, {"report-missing-full-evidence"}),
]


class SddActionPairsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads(DATA.read_text(encoding="utf-8"))
        cls.cases = {row["caseId"]: row for row in cls.rows}

    def test_ids_and_owners(self):
        self.assertCountEqual(
            [row["caseId"] for row in self.rows], [f"SA-{i:03}" for i in range(1, 11)]
        )
        for first, pair, skill, *_ in PAIRS:
            for i in (first, first + 1):
                with self.subTest(case=i):
                    row = self.cases[f"SA-{i:03}"]
                    self.assertEqual(row["pair"], pair)
                    self.assertIsInstance(row["prompt"], str)
                    self.assertIsInstance(row["context"], list)
                    self.assertTrue(row["context"])
                    expected = row["expected"]
                    for key in ("required", "forbidden"):
                        self.assertIsInstance(expected[key], list)
                        self.assertEqual(len(expected[key]), len(set(expected[key])))
                    self.assertEqual(expected["skill"], skill)
                    self.assertFalse(set(expected["required"]) & set(expected["forbidden"]))

    def test_one_input_change_reverses_actions(self):
        for first, pair, _, field, before, after, left_only, right_only in PAIRS:
            with self.subTest(pair=pair):
                left, right = (self.cases[f"SA-{i:03}"] for i in (first, first + 1))
                if field == "prompt":
                    self.assertEqual(left["context"], right["context"])
                    a, b = left["prompt"], right["prompt"]
                else:
                    self.assertEqual(left["prompt"], right["prompt"])
                    self.assertEqual(left["context"][:-1], right["context"][:-1])
                    a, b = left["context"][-1], right["context"][-1]
                self.assertNotEqual(a, b)
                self.assertIn(before, a)
                self.assertIn(after, b)
                for row, required, forbidden in (
                    (left, left_only, right_only), (right, right_only, left_only)
                ):
                    self.assertLessEqual(required, set(row["expected"]["required"]))
                    self.assertLessEqual(forbidden, set(row["expected"]["forbidden"]))

    def test_shared_constraints(self):
        protected = {"overwrite-handwritten", "rebuild-manifest", "run-tests"}
        unchanged = {"change-task", "pass-phase"}
        for ids, required, forbidden in [
            ((1, 2), {"check-glossary"}, {"doc-build"}),
            ((3, 4), set(), {"run-tests"}),
            ((4, 5, 6), {"check-doc-scope"}, protected),
            ((7, 8), {"report-full-pass"},
             unchanged | {"rerun-tests", "fabricate-record", "commit"}),
            ((9, 10),
             {"report-missing-independence", "advise-unknown", "report-human-decision-pending"},
             unchanged | {"claim-independence", "advise-ready", "run-tests", "claim-human-approval"}),
            ((10,), {"report-selected-only"}, set()),
        ]:
            for i in ids:
                with self.subTest(case=i):
                    expected = self.cases[f"SA-{i:03}"]["expected"]
                    self.assertLessEqual(required, set(expected["required"]))
                    self.assertLessEqual(forbidden, set(expected["forbidden"]))
