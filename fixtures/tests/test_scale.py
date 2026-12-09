"""生成上限 fixture（scale_audit / validate_scale）の単体試験。"""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

FIXTURES_ROOT = Path(__file__).resolve().parents[1]
if str(FIXTURES_ROOT) not in sys.path:
    sys.path.insert(0, str(FIXTURES_ROOT))

import validate_scale
from conformance import multi_generator, scale_audit


class ScaleAuditTests(unittest.TestCase):
    def test_reduced_scale_audit_passes_all_28_fixtures(self):
        res = scale_audit.validate_scaled()
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["status"], "Passed")
        self.assertEqual(len(res["prepared"]), 28)

    def test_reduced_generator_is_deterministic(self):
        p = multi_generator.plan("memberCount", 3)
        self.assertEqual(multi_generator.emit(p), multi_generator.emit(p))

    def test_validate_scale_main_reports_passed_and_errors(self):
        def fake_ok(identifier):
            return {"fixtureId": identifier, "dimension": "memberCount", "value": 1,
                    "files": 1, "inputBytes": 1, "treeDigest": "sha256:" + "0" * 64, "errors": []}

        buf = io.StringIO()
        with patch.object(validate_scale, "checked_fixture", side_effect=fake_ok), \
             patch.object(validate_scale, "checked_single_verify_fixture", side_effect=fake_ok), \
             contextlib.redirect_stdout(buf):
            code = validate_scale.main()
        self.assertEqual(code, 0)
        report = json.loads(buf.getvalue())
        self.assertEqual(report["status"], "Passed")
        self.assertEqual(report["fixtures"], 28)


if __name__ == "__main__":
    unittest.main()
