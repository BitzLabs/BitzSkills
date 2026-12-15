"""汎用データ駆動監査・仕様文書検査・frontmatter スキーマ反例試験（ADR-094）。"""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator, ValidationError

FIXTURES_ROOT = Path(__file__).resolve().parents[1]
CONFORMANCE_ROOT = FIXTURES_ROOT / "conformance"
if str(FIXTURES_ROOT) not in sys.path:
    sys.path.insert(0, str(FIXTURES_ROOT))

import validate_conformance as vc
from conformance import audit
from conformance.schemas import schema_path


def _load_validators():
    return {
        name: Draft202012Validator(json.loads(schema_path(CONFORMANCE_ROOT, name).read_text(encoding="utf-8")))
        for name in ("manifest", "result", "side-effects")
    }


def _duplicate_tests(frontmatter):
    seen = set()
    for entry in frontmatter.get("tests", []):
        key = (entry.get("path"), tuple(entry.get("covers", [])), entry.get("command"))
        if key in seen:
            return True
        seen.add(key)
    return False


class AuditFoundationTests(unittest.TestCase):
    def test_public_json_rejects_invalid_example(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "result.md").write_text('```json\n{"operation":"check"}\n```\n', encoding="utf-8")
            with patch.object(vc, "DETAIL", root), patch.object(vc, "ROOT", root):
                result = vc.public_json()
            self.assertEqual(len(result["errors"]), 1)

    def test_grammar_and_matrix_and_environment_contract_pass(self):
        self.assertEqual(vc.grammar()["errors"], [])
        m = vc.matrix()
        self.assertEqual(m["errors"], [])
        self.assertEqual(m["missing_fixtures"], [])
        self.assertEqual(m["fixtures_without_side_effects"], [])
        self.assertEqual(audit.check_environment_contract(vc.ROOT)["errors"], [])

    def test_base_option_and_merge_sequence_rules(self):
        manifest = {
            "fixtureId": "SINGLE-999",
            "setup": {"git": True, "baseCommit": {"message": "base", "paths": ["."]}, "operations": []},
            "invocation": {"argv": ["check", "--format", "json"]},
        }
        self.assertTrue(audit.base_option_errors(manifest))
        manifest["fixtureId"] = "SINGLE-188-10"
        self.assertEqual(audit.base_option_errors(manifest), [])
        self.assertTrue(audit.merge_sequence_errors([{"op": "merge", "name": "b"}]))
        self.assertTrue(audit.merge_sequence_errors([{"op": "merge", "name": "b"}, {"op": "branch", "name": "c"}]))
        self.assertEqual(audit.merge_sequence_errors([{"op": "merge", "name": "b"}, {"op": "commit", "message": "m"}]), [])


class GenericAuditMutationTests(unittest.TestCase):
    def setUp(self):
        self.validators = _load_validators()

    def _copy_fixture(self, kind, identifier, tmpdir):
        dest = Path(tmpdir) / identifier
        shutil.copytree(CONFORMANCE_ROOT / kind / identifier, dest, symlinks=True)
        return dest

    def test_rejects_mismatched_fixture_id_and_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = self._copy_fixture("single", "SINGLE-001", tmp)
            audit._validate_standard_fixture(dest, "single", self.validators)

            m_path = dest / "manifest.json"
            original = json.loads(m_path.read_text(encoding="utf-8"))

            bad_id = copy.deepcopy(original)
            bad_id["fixtureId"] = "SINGLE-999"
            m_path.write_text(json.dumps(bad_id), encoding="utf-8")
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)

            bad_exit = copy.deepcopy(original)
            bad_exit["expect"]["exitCode"] = 1
            m_path.write_text(json.dumps(bad_exit), encoding="utf-8")
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)

    def test_rejects_unreferenced_expected_and_side_effect_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = self._copy_fixture("single", "SINGLE-001", tmp)
            extra = dest / "expected" / "stray.json"
            extra.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)
            extra.unlink()

            se_path = dest / "side-effects.json"
            se = json.loads(se_path.read_text(encoding="utf-8"))
            if "stateDigest" in se:
                se["stateDigest"] = "sha256:" + "0" * 64
            else:
                se["before"]["repository"][".spec/bitz.yaml"]["sha256"] = "0" * 64
                se["after"] = copy.deepcopy(se["before"])
            se_path.write_text(json.dumps(se), encoding="utf-8")
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)

    def test_rejects_corrupted_canonical_json_and_text_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = self._copy_fixture("single", "SINGLE-042", tmp)
            audit._validate_standard_fixture(dest, "single", self.validators)
            canon = dest / "expected" / "context.canonical.json"
            canon.write_bytes(canon.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)

        with tempfile.TemporaryDirectory() as tmp:
            dest = self._copy_fixture("single", "SINGLE-104-02", tmp)
            audit._validate_standard_fixture(dest, "single", self.validators)
            txt = dest / "expected" / "check.txt"
            txt.write_text("check failed scope=full targets=99 diagnostics=0 (0ms)\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)

    def test_rejects_missing_cli_output_for_stdout_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = self._copy_fixture("single", "SINGLE-127-20", tmp)
            audit._validate_standard_fixture(dest, "single", self.validators)
            (dest / "cli-output.json").unlink()
            with self.assertRaises(ValueError):
                audit._validate_standard_fixture(dest, "single", self.validators)


class FrontmatterSchemaContractTests(unittest.TestCase):
    """適合fixture仕様 §2: frontmatter.schema.json の正例受理・反例拒否を Core と独立に検証する。"""

    def setUp(self):
        self.schema = json.loads(schema_path(CONFORMANCE_ROOT, "frontmatter").read_text(encoding="utf-8"))

    def _validator(self, definition):
        return Draft202012Validator({"$ref": f"#/$defs/{definition}", "$defs": self.schema["$defs"]})

    def test_accepts_valid_requirement_and_task(self):
        req = {"id": "REQ-001", "title": "認証", "status": "approved"}
        task = {"id": "TASK-001", "title": "実装", "status": "open", "changes": ["src/auth.py"]}
        self._validator("reqFrontmatter").validate(req)
        self._validator("taskFrontmatter").validate(task)

    def test_rejects_invalid_frontmatter_counterexamples(self):
        bad_cases = [
            ("reqFrontmatter", {"id": "REQ-001", "title": "", "status": "approved"}),
            ("reqFrontmatter", {"id": "REQ-001", "title": "x", "status": "unknown"}),
            ("reqFrontmatter", {"id": "REQ-001", "title": "x", "status": "approved", "changes": ["../escape.py"]}),
            ("reqFrontmatter", {"id": "TECH-001", "title": "x", "status": "approved"}),
            ("taskFrontmatter", {"id": "TASK-001", "title": "x", "status": "approved"}),
        ]
        for definition, payload in bad_cases:
            with self.subTest(definition=definition, payload=payload):
                with self.assertRaises(ValidationError):
                    self._validator(definition).validate(payload)

    def test_detects_duplicate_tests_entries(self):
        entry = {"path": "tests/test_a.py", "covers": ["REQ-001:AC-01"], "command": "default"}
        self.assertFalse(_duplicate_tests({"tests": [entry]}))
        self.assertTrue(_duplicate_tests({"tests": [entry, dict(entry)]}))


if __name__ == "__main__":
    unittest.main()
