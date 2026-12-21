"""Gate Cの証跡の集約を偽の成功報告で通せないことを検査する。"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/bitz-core"))
sys.path.insert(0, str(ROOT / "fixtures/core"))

import gate_c
import priority_closure
from conformance.selection import step_ids

SPEC = importlib.util.spec_from_file_location(
    "certify_gate_c", ROOT / "tests/bitz-core/certify_gate_c.py")
certify_gate_c = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(certify_gate_c)

COMMIT = "a" * 40
IDS = step_ids(5)
COUNTS = {"write": 21, "verify_aux": 40, "index": 47}
EMPTY = hashlib.sha256(b"").hexdigest()
REFERENCE_MANIFEST = {
    "schemaVersion": "1.0",
    "environmentId": "core-1-linux-wsl2-ryzen-9-9900x",
    "comparisonKey": {
        "os": "Linux",
        "platformClass": "WSL2",
        "architecture": "x86_64",
        "cpuModel": "AMD Ryzen 9 9900X 12-Core Processor",
        "logicalCores": 24,
        "minimumRamBytes": 8_053_063_680,
        "storageClass": "wsl2-virtual-disk",
        "filesystem": "ext4",
    },
    "requiredTools": {
        "pythonImplementation": "CPython",
        "pythonVersion": "3.12.x",
        "minimumGitVersion": "2.30",
        "memoryAccounting": "cgroup-v2-process-tree",
    },
    "isolation": {"networkDisabled": True, "persistentCoreCache": False,
                  "report": False, "parallelCases": False},
}


def evidence(role: str) -> dict:
    environment_id = ("minimum-cpython-3-12" if role == "minimum"
                      else REFERENCE_MANIFEST["environmentId"])
    host = ({
        "kernel": "6.6.87.2-microsoft-standard-WSL2",
        "cpuModel": "AMD Ryzen 9 9900X 12-Core Processor",
        "logicalCores": 24,
        "platformClass": "WSL2",
        "storageClass": "wsl2-virtual-disk",
    } if role == "reference" else {
        "kernel": "6.8.0-generic",
        "cpuModel": "Minimum CI CPU",
        "logicalCores": 4,
        "platformClass": "native-linux",
        "storageClass": "local-ssd",
    })
    report = {
        "core": f"/{role}/plugins/bitz-core",
        "environment": {"python": "3.12.3", "git": "git version 2.43.0"},
        "fixtures": [{"id": identifier, "result": "passed", "differences": []}
                     for identifier in IDS],
        "counts": {"passed": len(IDS), "failed": 0, "error": 0},
        "allPassed": True,
    }
    return {
        "schemaVersion": 1,
        "commit": COMMIT,
        "role": role,
        "environmentId": environment_id,
        "referenceManifestSha256": (gate_c.manifest_digest(REFERENCE_MANIFEST)
                                    if role == "reference" else None),
        "requestedPython": "3.12",
        "checkoutId": f"checkout-{role}",
        "cleanBefore": True,
        "cleanAfter": True,
        "environment": {
            "system": "Linux",
            "machine": "x86_64",
            "python": "3.12.3",
            "implementation": "CPython",
            "executable": f"/{role}/bin/python",
            "git": "git version 2.43.0",
            "ramBytes": 16_106_127_360,
            "filesystem": "ext4",
            "memoryAccounting": "cgroup-v2-process-tree",
            **host,
        },
        "conformance": {"exitCode": 0, "report": report, "stderrSha256": EMPTY},
        "cliSuites": {
            "write": {"exitCode": 0, "report": {"status": "Passed", "count": 21, "failures": {}}},
            "verify_aux": {"exitCode": 0, "report": {"status": "Passed", "cases": 40, "errors": []}},
            "index": {"exitCode": 0, "report": {"status": "Passed", "cases": 47, "errors": []}},
        },
        "unit": {"exitCode": 0, "testsRun": 552,
                 "stdoutSha256": EMPTY, "stderrSha256": EMPTY},
        "errors": [],
    }


def performance_evidence() -> dict:
    report = {
        "status": "Passed",
        "schemas": 8,
        "inputs": 12,
        "generationRunsPerDataset": 2,
        "shapeRejectionChecks": 2,
        "datasets": [{"datasetId": "core-single-v1"}],
        "baselines": [{
            "coreCommit": "b" * 40,
            "environmentId": REFERENCE_MANIFEST["environmentId"],
            "cases": 7,
            "status": "Passed",
            "sha256": EMPTY,
        }],
    }
    encoded = (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    return {
        "schemaVersion": 1,
        "commit": COMMIT,
        "checkoutId": "checkout-performance",
        "cleanBefore": True,
        "cleanAfter": True,
        "exitCode": 0,
        "report": report,
        "stdoutSha256": hashlib.sha256(encoded).hexdigest(),
        "stderrSha256": EMPTY,
        "errors": [],
    }


def priority_closure_evidence() -> dict:
    report = priority_closure.audit(ROOT)
    encoded = (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    return {
        "schemaVersion": 1,
        "commit": COMMIT,
        "checkoutId": "checkout-priority-closure",
        "cleanBefore": True,
        "cleanAfter": True,
        "exitCode": 0,
        "report": report,
        "stdoutSha256": hashlib.sha256(encoded).hexdigest(),
        "stderrSha256": EMPTY,
        "errors": [],
    }


def fake_checkout(commit, directory, files=("tests/bitz-core/test_alpha.py", "tests/unit/bitz-core/test_beta.py")):
    """`checkout`の代わりに、Core単体試験の置き場に試験ファイルだけを置く。"""
    for relative in files:
        path = Path(directory) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")


def collected(rows=None):
    return gate_c.collect(rows or [evidence("minimum"), evidence("reference")],
                          commit=COMMIT, fixture_ids=IDS, cli_counts=COUNTS,
                          reference_manifest=REFERENCE_MANIFEST,
                          performance_evidence=performance_evidence(),
                          priority_closure_evidence=priority_closure_evidence())


class CollectionTests(unittest.TestCase):
    def test_all_evidence_passes_gate_c(self):
        result = collected()
        self.assertEqual(result["gateCFoundation"], "Passed")
        self.assertEqual(result["gateCPerformance"], "Passed")
        self.assertEqual(result["gateCPriorityClosure"], "Passed")
        self.assertEqual(result["gateC"], "Passed")
        self.assertEqual(result["fixtureCount"], 1042)
        self.assertEqual(result["referenceManifestSha256"],
                         gate_c.manifest_digest(REFERENCE_MANIFEST))
        self.assertEqual(result["pending"], [])
        self.assertEqual(result["priorityClosure"]["findingCount"], 11)
        self.assertEqual(set(result["environments"]), {"minimum", "reference"})
        self.assertEqual(result["performance"]["baselines"][0]["cases"], 7)
        for environment in result["environments"].values():
            self.assertEqual(environment["cliSuiteCounts"], COUNTS)

    def test_target_definitions_include_additional_write_cases(self):
        self.assertEqual(certify_gate_c.load_definitions(ROOT), {"fixtureIds": IDS, "cliCounts": COUNTS})
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaises(RuntimeError):
                certify_gate_c.load_definitions(root)
            core = root / "fixtures/core"
            for suite in (*COUNTS, "conformance"):
                (core / suite).mkdir(parents=True)
            for suite in COUNTS:
                (core / suite / "vectors.json").write_text('[{"id":"one"}]', encoding="utf-8")
            (core / "conformance/selection.py").write_text(
                'def step_ids(step): return ["target"]', encoding="utf-8")
            (core / "write/additional.py").write_text(
                'def cases(): return range(2)\ndef validate(): return []', encoding="utf-8")
            self.assertEqual(certify_gate_c.load_definitions(root),
                             {"fixtureIds": ["target"], "cliCounts": {"write": 3, "verify_aux": 1, "index": 1}})
            (core / "index/vectors.json").write_text("[]", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                certify_gate_c.load_definitions(root)

    def test_each_role_requires_all_cli_suites(self):
        for role in gate_c.ROLES:
            rows = [evidence("minimum"), evidence("reference")]
            row = rows[gate_c.ROLES.index(role)]
            suites = row.pop("cliSuites")
            with self.assertRaises(ValueError):
                collected(rows)
            for suite in COUNTS:
                row["cliSuites"] = {key: value for key, value in suites.items() if key != suite}
                with self.assertRaises(ValueError):
                    collected(rows)
                row["cliSuites"][suite] = suites["verify_aux" if suite != "verify_aux" else "index"]
                with self.assertRaises(ValueError):
                    collected(rows)

    def test_cli_result_types_and_failures(self):
        suites = evidence("minimum")["cliSuites"]
        for suite, count in COUNTS.items():
            valid = suites[suite]
            key, failures = ("count", "failures") if suite == "write" else ("cases", "errors")
            for bad in (None, [], {}, {"exitCode": 0}, {"report": valid["report"]},
                        {**valid, "error": "failure"}, {**valid, "report": []},
                        *({**valid, "exitCode": code} for code in (1, False, 0.0, "0", None))):
                with self.subTest(suite=suite, bad=bad), self.assertRaises(ValueError):
                    gate_c.validate_cli_suites({**suites, suite: bad}, COUNTS)
            for field, values in (("status", ("Failed", True)), (key, (count - 1, count + 1, float(count),
                                                                        True, str(count), 0)),
                                  (failures, (["error"], {"case": "error"}, [] if suite == "write" else {}))):
                for value in (*values, None):
                    report = valid["report"].copy()
                    if value is None:
                        del report[field]
                    else:
                        report[field] = value
                    with self.subTest(suite=suite, field=field, value=value), self.assertRaises(ValueError):
                        gate_c.validate_cli_suites({**suites, suite: {**valid, "report": report}}, COUNTS)

    def test_integer_fields_reject_booleans_and_floats_in_both_roles(self):
        for path, values in (
            (("schemaVersion",), (True, 1.0)),
            (("environment", "logicalCores"), (True, 24.0)),
            (("environment", "ramBytes"), (True, 16_106_127_360.0)),
            (("conformance", "exitCode"), (False, 0.0)),
            (("conformance", "report", "counts", "passed"), (True, float(len(IDS)))),
            (("conformance", "report", "counts", "failed"), (False, 0.0)),
            (("conformance", "report", "counts", "error"), (False, 0.0)),
            (("unit", "exitCode"), (False, 0.0)),
            (("unit", "testsRun"), (True, 552.0)),
        ):
            for value in values:
                rows = [evidence("minimum"), evidence("reference")]
                # 両環境を同じ値にして、件数やハッシュの環境間比較では検出できないようにする。
                for row in rows:
                    target = row
                    for key in path[:-1]:
                        target = target[key]
                    target[path[-1]] = value
                with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                    collected(rows)

    def test_audit_integer_fields_reject_booleans_and_floats(self):
        for row, validate, kwargs, fields in (
            (performance_evidence(), gate_c.validate_performance_evidence,
             {"reference_manifest": REFERENCE_MANIFEST}, (
                 (("report", "schemas"), (True, 8.0)),
                 (("report", "inputs"), (True, 12.0)),
                 (("report", "generationRunsPerDataset"), (True, 2.0)),
                 (("report", "shapeRejectionChecks"), (True, 2.0)),
                 (("report", "baselines", 0, "cases"), (True, 7.0)),
             )),
            (priority_closure_evidence(), gate_c.validate_priority_closure_evidence,
             {"fixture_ids": IDS}, ((("report", "fixtureCount"), (True, float(len(IDS)))),)),
        ):
            for path, values in ((("schemaVersion",), (True, 1.0)),
                                 (("exitCode",), (False, 0.0)), *fields):
                for value in values:
                    bad = copy.deepcopy(row)
                    target = bad
                    for key in path[:-1]:
                        target = target[key]
                    target[path[-1]] = value
                    encoded = (json.dumps(bad["report"], ensure_ascii=False,
                                          sort_keys=True, indent=2) + "\n").encode()
                    bad["stdoutSha256"] = hashlib.sha256(encoded).hexdigest()
                    with self.subTest(audit=validate.__name__, path=path, value=value):
                        with self.assertRaises(ValueError):
                            validate(bad, commit=COMMIT, **kwargs)

    def test_both_roles_run_cli_suites_in_checkout(self):
        for role in gate_c.ROLES:
            row = evidence(role)
            suites = row["cliSuites"]
            for failed in (False, True):
                if failed:
                    suites["index"]["exitCode"] = 1
                with (mock.patch.object(certify_gate_c, "git", return_value=subprocess.CompletedProcess(
                          [], 0, stdout=COMMIT)),
                      mock.patch.object(certify_gate_c, "clean", return_value=True),
                      mock.patch.object(certify_gate_c, "checkout", side_effect=fake_checkout) as checkout,
                      mock.patch.object(certify_gate_c.shutil, "which", return_value="uv"),
                      mock.patch.object(certify_gate_c, "python_environment", return_value=row["environment"]),
                      mock.patch.object(certify_gate_c, "observed_host_environment", return_value={}),
                      mock.patch.object(certify_gate_c, "load_reference_manifest", return_value=REFERENCE_MANIFEST),
                      mock.patch.object(certify_gate_c, "load_definitions", return_value={"cliCounts": COUNTS}),
                      mock.patch.object(certify_gate_c, "run_cli_suites", return_value=tuple(suites.values())) as run,
                      mock.patch.object(certify_gate_c, "run_command", return_value={
                          "exitCode": 0, "stdout": b"{}", "stderr": b"Ran 1 test in 1s"})):
                    result, errors = certify_gate_c.run_evidence(role, row["environmentId"], "3.12")
                self.assertEqual(bool(errors), failed, errors)
                self.assertEqual(result["cliSuites"], suites)
                run.assert_called_once_with("uv", checkout.call_args.args[1], 900, python_spec="3.12")

    def test_forged_performance_success_is_rejected(self):
        def assert_rejected(performance):
            with self.assertRaises(ValueError):
                gate_c.collect(
                    [evidence("minimum"), evidence("reference")],
                    commit=COMMIT, fixture_ids=IDS, cli_counts=COUNTS,
                    reference_manifest=REFERENCE_MANIFEST,
                    performance_evidence=performance,
                    priority_closure_evidence=priority_closure_evidence(),
                )

        mutations = {
            "schemaVersion": 2,
            "commit": "c" * 40,
            "cleanBefore": False,
            "cleanAfter": False,
            "exitCode": 1,
            "errors": ["failure"],
            "stdoutSha256": "bad",
            "stderrSha256": "",
        }
        for key, value in mutations.items():
            with self.subTest(key=key):
                performance = performance_evidence()
                performance[key] = value
                assert_rejected(performance)

        report_mutations = {
            "status": "Failed",
            "schemas": 0,
            "inputs": 0,
            "generationRunsPerDataset": 1,
            "shapeRejectionChecks": 0,
            "baselines": [],
        }
        for key, value in report_mutations.items():
            with self.subTest(report=key):
                performance = performance_evidence()
                performance["report"][key] = value
                assert_rejected(performance)

        baseline_mutations = {
            "coreCommit": "bad",
            "environmentId": "another-environment",
            "cases": 0,
            "status": "Failed",
            "sha256": "bad",
        }
        for key, value in baseline_mutations.items():
            with self.subTest(baseline=key):
                performance = performance_evidence()
                performance["report"]["baselines"][0][key] = value
                assert_rejected(performance)

        duplicate = performance_evidence()
        duplicate["report"]["baselines"].append(
            copy.deepcopy(duplicate["report"]["baselines"][0]))
        assert_rejected(duplicate)

    def test_forged_priority_closure_success_is_rejected(self):
        def assert_rejected(closure):
            with self.assertRaises(ValueError):
                gate_c.collect(
                    [evidence("minimum"), evidence("reference")],
                    commit=COMMIT, fixture_ids=IDS, cli_counts=COUNTS,
                    reference_manifest=REFERENCE_MANIFEST,
                    performance_evidence=performance_evidence(),
                    priority_closure_evidence=closure,
                )

        mutations = {
            "schemaVersion": 2,
            "commit": "c" * 40,
            "cleanBefore": False,
            "cleanAfter": False,
            "exitCode": 1,
            "errors": ["failure"],
            "stdoutSha256": "bad",
            "stderrSha256": "",
        }
        for key, value in mutations.items():
            with self.subTest(key=key):
                closure = priority_closure_evidence()
                closure[key] = value
                assert_rejected(closure)

        def mutate_report(update):
            closure = priority_closure_evidence()
            update(closure["report"])
            encoded = (json.dumps(closure["report"], ensure_ascii=False,
                                  sort_keys=True, indent=2) + "\n").encode()
            closure["stdoutSha256"] = hashlib.sha256(encoded).hexdigest()
            return closure

        report_mutations = (
            lambda report: report.update(status="Failed"),
            lambda report: report.update(source="another.md"),
            lambda report: report["sourceFindings"]["P0"].pop(),
            lambda report: report.update(diagnosticCoverage="Pending"),
            lambda report: report.update(fixtureCount=0),
            lambda report: report["findings"].pop(),
            lambda report: report["findings"][0]["fixtureIds"].pop(),
        )
        for index, mutation in enumerate(report_mutations):
            with self.subTest(report=index):
                assert_rejected(mutate_report(mutation))

    def test_priority_closure_audit_matches_current_tree(self):
        report = priority_closure.audit(ROOT)
        self.assertEqual(report["status"], "Passed")
        self.assertEqual(report["errors"], [])
        self.assertEqual(len(report["findings"]), 11)

    def test_missing_duplicate_or_reused_environment_is_rejected(self):
        cases = [
            [evidence("minimum")],
            [evidence("minimum"), evidence("minimum")],
            [evidence("minimum"), evidence("reference"), evidence("reference")],
        ]
        same_id = [evidence("minimum"), evidence("reference")]
        same_id[1]["environmentId"] = same_id[0]["environmentId"]
        cases.append(same_id)
        same_checkout = [evidence("minimum"), evidence("reference")]
        same_checkout[1]["checkoutId"] = same_checkout[0]["checkoutId"]
        cases.append(same_checkout)
        wrong_id = [evidence("minimum"), evidence("reference")]
        wrong_id[1]["environmentId"] = "another-reference"
        cases.append(wrong_id)
        same_host = [evidence("minimum"), evidence("reference")]
        same_host[0]["environment"] = copy.deepcopy(same_host[1]["environment"])
        cases.append(same_host)
        for rows in cases:
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                collected(rows)

    def test_wrong_provenance_dirty_or_reported_error_is_rejected(self):
        mutations = {
            "commit": "b" * 40,
            "schemaVersion": 2,
            "cleanBefore": False,
            "cleanAfter": False,
            "errors": ["failure"],
        }
        for key, value in mutations.items():
            with self.subTest(key=key):
                rows = [evidence("minimum"), evidence("reference")]
                rows[0][key] = value
                with self.assertRaises(ValueError):
                    collected(rows)

    def test_non_linux_non_cpython_or_wrong_minor_is_rejected(self):
        mutations = {"system": "Darwin", "implementation": "PyPy", "python": "3.13.0",
                     "executable": ""}
        for key, value in mutations.items():
            with self.subTest(key=key):
                rows = [evidence("minimum"), evidence("reference")]
                rows[0]["environment"][key] = value
                with self.assertRaises(ValueError):
                    collected(rows)

    def test_reference_manifest_hash_is_required(self):
        rows = [evidence("minimum"), evidence("reference")]
        rows[1]["referenceManifestSha256"] = EMPTY
        with self.assertRaises(ValueError):
            collected(rows)

    def test_reference_environment_must_match_manifest(self):
        mutations = {
            "system": "Darwin",
            "machine": "aarch64",
            "cpuModel": "Another CPU",
            "logicalCores": 8,
            "platformClass": "native-linux",
            "ramBytes": REFERENCE_MANIFEST["comparisonKey"]["minimumRamBytes"] - 1,
            "storageClass": "unknown",
            "filesystem": "xfs",
            "implementation": "PyPy",
            "memoryAccounting": "unsupported",
            "python": "3.13.0",
            "git": "git version 2.29.9",
        }
        for key, value in mutations.items():
            with self.subTest(key=key):
                rows = [evidence("minimum"), evidence("reference")]
                rows[1]["environment"][key] = value
                with self.assertRaises(ValueError):
                    collected(rows)

    def test_forged_conformance_success_is_rejected(self):
        modes = ("exit", "allPassed", "count", "missing", "duplicate",
                 "unknown", "failed", "difference", "python")
        for mode in modes:
            with self.subTest(mode=mode):
                rows = [evidence("minimum"), evidence("reference")]
                conformance = rows[0]["conformance"]
                report = conformance["report"]
                if mode == "exit":
                    conformance["exitCode"] = 1
                elif mode == "allPassed":
                    report["allPassed"] = False
                elif mode == "count":
                    report["counts"]["passed"] -= 1
                elif mode == "missing":
                    report["fixtures"].pop()
                elif mode == "duplicate":
                    report["fixtures"][-1] = copy.deepcopy(report["fixtures"][0])
                elif mode == "unknown":
                    report["fixtures"][0]["id"] = "SINGLE-999"
                elif mode == "failed":
                    report["fixtures"][0]["result"] = "failed"
                elif mode == "difference":
                    report["fixtures"][0]["differences"] = ["wrong"]
                else:
                    report["environment"]["python"] = "3.13.0"
                with self.assertRaises(ValueError):
                    collected(rows)

    def test_failed_or_empty_unit_run_is_rejected(self):
        for key, value in (("exitCode", 1), ("testsRun", 0), ("testsRun", 551),
                           ("requestedPython", ""),
                           ("stdoutSha256", "bad"), ("stderrSha256", "")):
            with self.subTest(key=key):
                rows = [evidence("minimum"), evidence("reference")]
                target = rows[0] if key == "requestedPython" else rows[0]["unit"]
                target[key] = value
                with self.assertRaises(ValueError):
                    collected(rows)

    def test_collect_command_runs_performance_audit_for_target_commit(self):
        performance = performance_evidence()
        closure = priority_closure_evidence()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            inputs = []
            for role in gate_c.ROLES:
                path = root / f"{role}.json"
                path.write_text(json.dumps(evidence(role)), encoding="utf-8")
                inputs.extend(["--input", str(path)])
            output = root / "result.json"
            with (mock.patch.object(certify_gate_c, "load_target",
                                    return_value=(REFERENCE_MANIFEST, {"fixtureIds": IDS,
                                                                      "cliCounts": COUNTS})) as target,
                  mock.patch.object(certify_gate_c, "run_performance_evidence",
                                    return_value=(performance, [])) as performance_audit,
                  mock.patch.object(certify_gate_c, "run_priority_closure_evidence",
                                    return_value=(closure, [])) as closure_audit):
                code = certify_gate_c.main([
                    "collect", *inputs, "--commit", COMMIT, "--output", str(output),
                ])
            self.assertEqual(code, 0)
            target.assert_called_once_with(COMMIT)
            performance_audit.assert_called_once_with(COMMIT)
            closure_audit.assert_called_once_with(COMMIT)
            result = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(result["gateCPerformance"], "Passed")
            self.assertEqual(result["gateCPriorityClosure"], "Passed")
            self.assertEqual(result["pending"], [])

    def test_collect_rejects_matching_but_incomplete_results_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = [root / f"{role}.json" for role in gate_c.ROLES]
            for role, path in zip(gate_c.ROLES, paths, strict=True):
                path.write_text(json.dumps(evidence(role)), encoding="utf-8")
            output = root / "result.json"
            argv = ["collect", "--input", str(paths[0]), "--input", str(paths[1]),
                    "--commit", COMMIT, "--output", str(output)]
            definitions = {"fixtureIds": IDS, "cliCounts": {**COUNTS, "index": 48}}
            with (mock.patch.object(certify_gate_c, "load_target", return_value=(REFERENCE_MANIFEST, definitions)),
                  mock.patch.object(certify_gate_c, "run_performance_evidence", return_value=(performance_evidence(), [])),
                  mock.patch.object(certify_gate_c, "run_priority_closure_evidence",
                                    return_value=(priority_closure_evidence(), []))):
                self.assertEqual(certify_gate_c.main(argv), 1)
                self.assertIn("48件", json.loads(output.read_text(encoding="utf-8"))["errors"][0])
                definitions["cliCounts"] = COUNTS
                paths[0].write_text(json.dumps(evidence("minimum")).replace(
                    '"count": 21', '"count": 0, "count": 21'), encoding="utf-8")
                self.assertEqual(certify_gate_c.main(argv), 1)
                self.assertIn("重複", json.loads(output.read_text(encoding="utf-8"))["errors"][0])

    def test_unit_test_files_include_every_unit_layer_test_file(self):
        """REQ-007 AC-13: Gate C の単体試験の手順が集める試験ファイルに、`tests/unit/bitz-core/` の試験ファイルがすべて入る。

        従来の `tests/bitz-core/` の試験ファイルもすべて残り、ファイル名が2つの置き場で重ならないことも確かめる。
        """
        files = certify_gate_c.unit_test_files(ROOT)
        unit_layer = sorted(path.relative_to(ROOT).as_posix()
                            for path in (ROOT / "tests/unit/bitz-core").glob("test_*.py"))
        legacy = sorted(path.relative_to(ROOT).as_posix()
                        for path in (ROOT / "tests/bitz-core").glob("test_*.py"))
        self.assertTrue(unit_layer)
        self.assertTrue(legacy)
        self.assertEqual(files, sorted(unit_layer + legacy))
        self.assertEqual(len({Path(path).stem for path in files}), len(files))

    def test_unit_run_passes_both_directories_to_one_runner_call(self):
        """REQ-007 AC-13: `run_evidence` が、2つの置き場の試験ファイルを `run_test_files.py` の1回の実行に渡す。"""
        row = evidence("minimum")
        with (mock.patch.object(certify_gate_c, "git", return_value=subprocess.CompletedProcess(
                  [], 0, stdout=COMMIT)),
              mock.patch.object(certify_gate_c, "clean", return_value=True),
              mock.patch.object(certify_gate_c, "checkout", side_effect=fake_checkout),
              mock.patch.object(certify_gate_c.shutil, "which", return_value="uv"),
              mock.patch.object(certify_gate_c, "python_environment", return_value=row["environment"]),
              mock.patch.object(certify_gate_c, "observed_host_environment", return_value={}),
              mock.patch.object(certify_gate_c, "load_definitions", return_value={"cliCounts": COUNTS}),
              mock.patch.object(certify_gate_c, "run_cli_suites", return_value=tuple(row["cliSuites"].values())),
              mock.patch.object(certify_gate_c, "run_command", return_value={
                  "exitCode": 0, "stdout": b"{}", "stderr": b"Ran 2 tests in 1s"}) as run):
            result, errors = certify_gate_c.run_evidence("minimum", row["environmentId"], "3.12")
        self.assertEqual(errors, [])
        unit_calls = [call for call in run.call_args_list if certify_gate_c.UNIT_RUNNER in call.args[0]]
        self.assertEqual(len(unit_calls), 1)
        argv = unit_calls[0].args[0]
        self.assertEqual(argv[argv.index(certify_gate_c.UNIT_RUNNER) + 1:],
                         ["tests/bitz-core/test_alpha.py", "tests/unit/bitz-core/test_beta.py"])
        self.assertEqual(result["unit"]["testsRun"], 2)

    def test_unit_test_files_reject_missing_directory_and_duplicate_names(self):
        """REQ-007 AC-13: 置き場が空のときと、ファイル名が置き場をまたいで重なるときは、集めずに止める。"""
        cases = {
            "unit の層が空": ("tests/bitz-core/test_alpha.py",),
            "従来の置き場が空": ("tests/unit/bitz-core/test_beta.py",),
            "ファイル名の重なり": ("tests/bitz-core/test_alpha.py", "tests/unit/bitz-core/test_alpha.py"),
        }
        for label, files in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as temporary:
                fake_checkout(COMMIT, temporary, files)
                with self.assertRaises(ValueError):
                    certify_gate_c.unit_test_files(Path(temporary))

    def test_unit_count_parser_accepts_unittest_summary_only(self):
        self.assertEqual(certify_gate_c.unit_test_count(
            b"", b"Ran 552 tests in 3.000s\n\nOK\n"), 552)
        self.assertIsNone(certify_gate_c.unit_test_count(b"552 passed", b""))

    def test_platform_and_storage_class_for_wsl2(self):
        self.assertEqual(certify_gate_c.platform_class(
            "6.6.87.2-microsoft-standard-WSL2"), "WSL2")
        self.assertEqual(certify_gate_c.platform_class("6.8.0-generic"),
                         "native-linux")
        self.assertEqual(certify_gate_c.storage_class("/dev/sdc", "WSL2"),
                         "wsl2-virtual-disk")


if __name__ == "__main__":
    unittest.main()
