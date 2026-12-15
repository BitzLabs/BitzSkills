"""validate_benchmarks.py（性能基準・比較タスク監査）の単体試験（ADR-094）。"""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

FIXTURES_ROOT = Path(__file__).resolve().parents[1]
if str(FIXTURES_ROOT) not in sys.path:
    sys.path.insert(0, str(FIXTURES_ROOT))

import validate_benchmarks as vb


class BenchmarksAuditTests(unittest.TestCase):
    def test_comparison_audit_passes_and_rejects_mismatches(self):
        res = vb.audit_comparison(FIXTURES_ROOT)
        self.assertEqual(res["status"], "Passed")
        self.assertEqual(res["errors"], [])

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES_ROOT / "comparison", root / "comparison")
            # taskId とファイル名の不一致を拒否
            t_path = root / "comparison/tasks/CMP-001.json"
            task = json.loads(t_path.read_text(encoding="utf-8"))
            task["taskId"] = "CMP-999"
            t_path.write_text(json.dumps(task), encoding="utf-8")
            bad = vb.audit_comparison(root)
            self.assertEqual(bad["status"], "Failed")
            self.assertTrue(any("taskId" in e for e in bad["errors"]))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copytree(FIXTURES_ROOT / "comparison", root / "comparison")
            # answer-key.json の欠陥ID重複・プレフィックス不一致を拒否
            ak_path = root / "comparison/answer-key.json"
            ak = json.loads(ak_path.read_text(encoding="utf-8"))
            ak["defects"]["CMP-001"][0]["id"] = "CMP-002:D-01"
            ak_path.write_text(json.dumps(ak), encoding="utf-8")
            bad = vb.audit_comparison(root)
            self.assertEqual(bad["status"], "Failed")
            self.assertTrue(any("欠陥ID" in e for e in bad["errors"]))

    def test_performance_audit_passes_with_expected_gate_c_keys(self):
        res = vb.audit_performance(FIXTURES_ROOT, check_git_history=False)
        self.assertEqual(res["status"], "Passed", res["errors"])
        self.assertEqual(res["errors"], [])
        self.assertTrue(res["baselines"])
        self.assertEqual(len(res["datasets"]), 2)


if __name__ == "__main__":
    unittest.main()
