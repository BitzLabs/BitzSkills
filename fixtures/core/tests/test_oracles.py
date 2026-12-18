"""独立オラクル（診断網羅・target vectors・Context Digest 2系統・parser-ir・canonical）の単体試験。"""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

FIXTURES_ROOT = Path(__file__).resolve().parents[1]
CONFORMANCE_ROOT = FIXTURES_ROOT / "conformance"
if str(FIXTURES_ROOT) not in sys.path:
    sys.path.insert(0, str(FIXTURES_ROOT))

from conformance import (
    canonical,
    diagnostic_coverage,
    digest_crosscheck,
    digest_reference,
    multi_crosscheck,
    multi_reference,
    parser_expectations,
    target_vectors,
)


class DiagnosticCoverageTests(unittest.TestCase):
    def test_registry_rejects_changes_to_operations_effects_and_control(self):
        ledger = json.loads(diagnostic_coverage.LEDGER.read_text(encoding="utf-8"))
        registry = (diagnostic_coverage.ROOT / diagnostic_coverage.REGISTRY).read_text(encoding="utf-8")
        mutations = (
            ("VERIFY-UNKNOWN", "stop-operation", "skip-binding"),
            ("VERIFY-UNASSIGNED", "stop-operation", "skip-binding"),
            ("WORKSPACE-CONFIG-MISSING", ", index", ""),
            ("WORKSPACE-ENTRY-UNKNOWN", ", index", ""),
            ("INDEX-INPUT-CHANGED", "error | error", "error | failed"),
            ("INDEX-OUTPUT-LIMIT", "error | failed", "error | error"),
        )
        for condition, before, after in mutations:
            with self.subTest(condition=condition):
                row = next(line for line in registry.splitlines() if line.startswith(f"| `{condition}` |"))
                changed = registry.replace(row, row.replace(before, after))
                with patch.object(Path, "read_text", return_value=changed):
                    result = diagnostic_coverage.validate(ledger)
                self.assertIn(f"意味の回帰があります: {condition}", result["errors"])
                self.assertEqual(result["semantic_coverage"], "Pending")

    def test_registry_rejects_duplicate_conditions(self):
        ledger = json.loads(diagnostic_coverage.LEDGER.read_text(encoding="utf-8"))
        registry = (diagnostic_coverage.ROOT / diagnostic_coverage.REGISTRY).read_text(encoding="utf-8")
        row = next(line for line in registry.splitlines() if line.startswith("| `INDEX-INPUT-CHANGED` |"))
        with patch.object(Path, "read_text", return_value=registry + "\n" + row):
            result = diagnostic_coverage.validate(ledger)
        self.assertIn("診断レジストリの条件が重複しています", result["errors"])
        self.assertEqual(result["semantic_coverage"], "Pending")

    def test_ledger_passes_and_rejects_mutations(self):
        original = json.loads(diagnostic_coverage.LEDGER.read_text(encoding="utf-8"))
        res = diagnostic_coverage.validate(original)
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["semantic_coverage"], "Passed")
        self.assertEqual(res["sourceDocuments"], 19)

        missing = copy.deepcopy(original)
        missing["groups"][0]["conditionIds"].pop()
        self.assertTrue(diagnostic_coverage.validate(missing)["errors"])

        unknown = copy.deepcopy(original)
        unknown["groups"][0]["conditionIds"].append("UNKNOWN-CONDITION")
        self.assertTrue(diagnostic_coverage.validate(unknown)["errors"])

        missing_src = copy.deepcopy(original)
        missing_src["sources"][0] = "docs/03.詳細設計/00_共通契約/99_存在しない仕様.md"
        self.assertTrue(diagnostic_coverage.validate(missing_src)["errors"])

        false_pass = copy.deepcopy(original)
        false_pass["reviewStatus"] = "Passed"
        false_pass["openIssues"] = ["UNRESOLVED"]
        self.assertTrue(diagnostic_coverage.validate(false_pass)["errors"])

        pending = copy.deepcopy(false_pass)
        pending["reviewStatus"] = "Pending"
        self.assertEqual(diagnostic_coverage.validate(pending)["semantic_coverage"], "Pending")


class TargetVectorsTests(unittest.TestCase):
    def test_target_vectors_pass_and_reject_mutations(self):
        data = json.loads((CONFORMANCE_ROOT / "targets/cases.json").read_text(encoding="utf-8"))
        res = target_vectors.validate(data)
        self.assertEqual(res["errors"], [])
        self.assertEqual(res["status"], "Passed")

        missing = copy.deepcopy(data)
        missing["cases"] = [c for c in missing["cases"] if c["id"] != "BASIC-ADR-verify"]
        self.assertTrue(target_vectors.validate(missing)["errors"])

        leaked = copy.deepcopy(data)
        case = next(c for c in leaked["cases"] if c["id"] == "REFINEMENT-TRANSITIVE")
        case["expected"]["targetStatements"].append("REQ-009:AC-01")
        self.assertTrue(target_vectors.validate(leaked)["errors"])

        extra = copy.deepcopy(data)
        extra["contractSha256"] = "0" * 64
        self.assertTrue(target_vectors.validate(extra)["errors"])


class ContextDigestOracleTests(unittest.TestCase):
    def test_single_golden_two_independent_references_match(self):
        fdir = CONFORMANCE_ROOT / "single" / "SINGLE-042"
        a = digest_reference.canonical_bytes(digest_reference.reviewed_digest_input("SINGLE-042"))
        b = digest_crosscheck.canonical_bytes(digest_crosscheck.build(fdir / "repo", "REQ-001", purpose="verify"))
        self.assertEqual(a, b)
        self.assertEqual(a, (fdir / "expected/context.canonical.json").read_bytes())

    def test_multi_golden_two_independent_references_match(self):
        fdir = CONFORMANCE_ROOT / "multi" / "MULTI-002-01"
        a = multi_reference.canonical_bytes(multi_reference.reviewed_digest_input())
        b = multi_crosscheck.canonical_bytes(multi_crosscheck.build(fdir / "repo", "platform::REQ-001", purpose="verify"))
        self.assertEqual(a, b)
        self.assertEqual(a, (fdir / "expected/context.canonical.json").read_bytes())

    def test_parser_expectations_pass_on_single_096_01(self):
        fdir = CONFORMANCE_ROOT / "single" / "SINGLE-096-01"
        manifest = json.loads((fdir / "manifest.json").read_text(encoding="utf-8"))
        parser_expectations.validate_checks(fdir, manifest, fdir / "repo")

    def test_canonical_and_tree_digest_determinism(self):
        self.assertEqual(canonical.canonical_bytes({"b": 1, "a": 2}), b'{"a":2,"b":1}')
        d1 = canonical.tree_digest_bytes([("b.txt", b"2"), ("a.txt", b"1")])
        d2 = canonical.tree_digest_bytes([("a.txt", b"1"), ("b.txt", b"2")])
        self.assertEqual(d1, d2)


if __name__ == "__main__":
    unittest.main()
