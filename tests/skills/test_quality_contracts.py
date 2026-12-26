"""Public CLI connection and rejection of contradictory quality advice.

Synthetic references below are test inputs, not evidence of a real review.
The format checker cannot prove the truth of a supplied finding or hash.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "plugins/bitz-quality"
SPEC = importlib.util.spec_from_file_location("quality_format", PACKAGE / "scripts/validate_quality.py")
quality = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(quality)


def example(name):
    return json.loads((PACKAGE / "examples" / name).read_text(encoding="utf-8"))


def complete_review():
    value = example("missing-evidence-review.json")
    value["subjectCommit"] = "a" * 40
    value["independence"].update(independent=True, freshContext=True, directChecks=["合成試験の宣言"])
    value["collectedEvidence"] = [
        {"evidenceId": name, "source": "synthetic test input", "sha256": hashlib.sha256(name.encode()).hexdigest(), "subjectCommit": "a" * 40}
        for name in value["requiredEvidenceIds"]
    ]
    value["missingEvidenceIds"] = []
    value["notRerun"] = []
    value["coreResults"] = [core_observation(operation=operation) for operation in ("context", "check")]
    value["decision"] = "ready"
    return value


def core_observation(status="passed", operation="check", role="current_gate"):
    raw = {"operation": operation, "status": status, "revision": {"commit": "a" * 40, "dirty": False}, "diagnostics": []}
    if operation == "context":
        raw.update(resolution={"complete": True}, contextDigest="b" * 64)
    return {"operation": operation, "status": status, "exitCode": quality.EXIT_CODES[status],
            "source": "synthetic test input, not a real Core result", "sha256": hashlib.sha256(json.dumps(raw).encode()).hexdigest(),
            "subjectCommit": "a" * 40, "role": role, "roleReason": "合成入力の判定整合性試験", "argv": ["bitz", operation],
            "cwd": "synthetic", "rawResult": raw, "stderr": ""}


class QualityContractTests(unittest.TestCase):
    def assert_invalid(self, kind, value, text=None):
        errors = quality.validate(kind, value)
        self.assertTrue(errors)
        if text:
            self.assertTrue(any(text in e for e in errors), errors)

    def test_schemas_and_unproven_examples(self):
        for path in (PACKAGE / "schemas").glob("*.schema.json"):
            Draft202012Validator.check_schema(json.loads(path.read_text()))
        self.assertEqual([], quality.validate("plan", example("local-change-plan.json")))
        self.assertEqual([], quality.validate("review", example("missing-evidence-review.json")))

    def test_packaged_local_links_resolve(self):
        for file in PACKAGE.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
                if "://" not in link:
                    target = (file.parent / link.split("#", 1)[0]).resolve()
                    self.assertTrue(target.is_relative_to(PACKAGE.resolve()), (file, link))
                    self.assertTrue(target.is_file(), (file, link))

    def test_risk_cannot_omit_security(self):
        value = example("local-change-plan.json")
        del value["risk"]["areas"]["security"]
        self.assert_invalid("plan", value)

    def test_unknown_risk_cannot_be_presented_as_resolved_plan(self):
        value = example("local-change-plan.json")
        value["risk"]["areas"]["security"]["minimumBand"] = None
        value["planningStatus"] = "proposed"
        self.assert_invalid("plan", value, "unknown risk")

    def test_major_risk_cannot_be_averaged_away(self):
        value = example("local-change-plan.json")
        value["risk"]["areas"]["security"]["minimumBand"] = "Q3"
        self.assert_invalid("plan", value, "downgrade")

    def test_q2_requires_independent_review_and_full_flow(self):
        value = example("local-change-plan.json")
        value["risk"]["band"] = "Q2"
        value["independentReviewPlanned"] = False
        self.assert_invalid("plan", value, "independent")
        value["independentReviewPlanned"] = True
        self.assert_invalid("plan", value, "full flow")
        value["flow"] = "full"
        self.assertEqual([], quality.validate("plan", value))

    def partial_risk_plan(self, minimum="Q3"):
        value = example("local-change-plan.json")
        value["risk"]["band"] = None
        for area in value["risk"]["areas"].values():
            area.update(minimumBand=None, rationale="未確認の合成入力", openQuestions=["根拠の確認"])
        value["risk"]["areas"]["security"].update(minimumBand=minimum, rationale="合成一次資料で申告された下限")
        value.update(planningStatus="needs_information", flow="full", independentReviewPlanned=True)
        return value

    def test_known_minimum_with_unknown_overall_retains_obligations_without_assigning_band(self):
        value = self.partial_risk_plan()
        original = copy.deepcopy(value)
        self.assertEqual([], quality.validate("plan", value))
        self.assertEqual(original, value)
        self.assertIsNone(value["risk"]["band"])
        self.assertEqual("Q3", value["risk"]["areas"]["security"]["minimumBand"])
        self.assertIsNone(value["risk"]["areas"]["data"]["minimumBand"])
        self.assertTrue(value["humanDecisionPending"])

    def test_known_high_minimum_requires_review_while_overall_is_unknown(self):
        for minimum in ("Q2", "Q3"):
            for status in ("needs_information", "blocked"):
                value = self.partial_risk_plan(minimum)
                value.update(independentReviewPlanned=False, planningStatus=status)
                with self.subTest(minimum=minimum, status=status):
                    self.assert_invalid("plan", value, "independent")

    def test_known_high_minimum_requires_full_or_isolated_spike_while_overall_is_unknown(self):
        for minimum in ("Q2", "Q3"):
            for flow in (None, "simple"):
                value = self.partial_risk_plan(minimum)
                value["flow"] = flow
                with self.subTest(minimum=minimum, flow=flow):
                    self.assert_invalid("plan", value, "full flow")
            for flow in ("full", "spike"):
                value = self.partial_risk_plan(minimum)
                value["flow"] = flow
                with self.subTest(minimum=minimum, flow=flow):
                    self.assertEqual([], quality.validate("plan", value))

    def test_unknown_risk_or_security_words_do_not_invent_a_minimum(self):
        value = self.partial_risk_plan(None)
        value.update(flow=None, independentReviewPlanned=False)
        value["risk"]["areas"]["security"]["rationale"] = "資格情報とコマンド実行は質問の候補であり変更範囲は未確認"
        self.assertEqual([], quality.validate("plan", value))
        self.assertTrue(all(area["minimumBand"] is None for area in value["risk"]["areas"].values()))
        value["planningStatus"] = "proposed"
        self.assert_invalid("plan", value, "unknown risk")

    def test_known_low_minimum_does_not_force_high_risk_requirements(self):
        value = self.partial_risk_plan("Q1")
        value.update(flow=None, independentReviewPlanned=False)
        self.assertEqual([], quality.validate("plan", value))
        self.assertIsNone(value["risk"]["band"])

    def test_explicit_overall_downgrade_still_requires_human_approval_record(self):
        value = self.partial_risk_plan()
        value["risk"]["band"] = "Q1"
        value.update(flow="simple", independentReviewPlanned=False)
        self.assert_invalid("plan", value, "downgrade")
        value["risk"]["downgradeApproval"] = {"reason": "合成の再評価理由", "approvedBy": "synthetic human", "approvalReference": "synthetic-only"}
        self.assertEqual([], quality.validate("plan", value))
        self.assertEqual("Q3", value["risk"]["areas"]["security"]["minimumBand"])

    def test_all_evidence_cannot_be_demoted_to_recommended(self):
        value = example("local-change-plan.json")
        for item in value["evidencePlan"]:
            item["priority"] = "recommended"
        self.assert_invalid("plan", value, "required evidence")

    def test_duplicate_planned_evidence_is_ambiguous(self):
        value = example("local-change-plan.json")
        value["evidencePlan"].append(copy.deepcopy(value["evidencePlan"][0]))
        self.assert_invalid("plan", value, "duplicate")

    def test_missing_evidence_cannot_be_moved_to_conditions(self):
        value = example("missing-evidence-review.json")
        value["decision"] = "ready_with_conditions"
        value["conditions"] = [{"action": "不足試験を後日行う", "owner": "作業者", "dueOrDecisionPoint": "後日"}]
        self.assert_invalid("review", value, "expected unknown")

    def test_critical_defect_wins_over_missing_evidence_and_independence(self):
        value = example("missing-evidence-review.json")
        value["findings"] = [{"severity": "critical", "location": "synthetic auth boundary", "impact": "認可回避", "evidence": "合成入力で確認された欠陥という宣言", "resolved": False}]
        self.assert_invalid("review", value, "expected not_ready")
        value["decision"] = "not_ready"
        self.assertEqual([], quality.validate("review", value))
        self.assertFalse(value["independence"]["independent"])
        self.assertTrue(value["missingEvidenceIds"])

    def test_missing_ids_cannot_be_removed_without_evidence(self):
        value = example("missing-evidence-review.json")
        value["missingEvidenceIds"] = []
        self.assert_invalid("review", value, "missing evidence ids")

    def test_evidence_from_old_ref_cannot_support_new_ready(self):
        value = complete_review()
        value["collectedEvidence"][0]["subjectCommit"] = "b" * 40
        self.assert_invalid("review", value, "another subject")

    def test_same_id_different_hash_is_not_two_evidence_items(self):
        value = complete_review()
        extra = copy.deepcopy(value["collectedEvidence"][0])
        extra["sha256"] = hashlib.sha256(b"another result").hexdigest()
        value["collectedEvidence"].append(extra)
        self.assert_invalid("review", value, "duplicate")

    def test_same_run_cannot_self_certify_independence(self):
        value = complete_review()
        value["independence"]["reviewRunId"] = value["independence"]["implementationRunId"]
        self.assert_invalid("review", value, "another run")

    def test_inherited_history_cannot_claim_independent(self):
        value = complete_review()
        value["independence"]["implementationPrivateHistoryInherited"] = True
        self.assert_invalid("review", value)

    def test_q2_without_quality_plan_cannot_be_ready(self):
        value = complete_review()
        value["riskBand"] = "Q2"
        self.assert_invalid("review", value, "expected unknown")
        value["decision"] = "unknown"
        value["requiredEvidenceIds"].append("quality-plan")
        value["missingEvidenceIds"].append("quality-plan")
        value["notRerun"].append({"check": "品質計画の取得", "reason": "未提供の合成例", "evidenceIds": ["quality-plan"], "evidenceAvailable": False})
        self.assertEqual([], quality.validate("review", value))

    def test_explicit_noncritical_condition_and_ready_are_separate(self):
        value = complete_review()
        self.assertEqual([], quality.validate("review", value))

    def test_known_security_minimum_cannot_be_returned_to_unknown(self):
        value = example("missing-evidence-review.json")
        value["riskAssessment"] = {"minimumBand": "Q3", "rationale": "合成試験で宣言した認可境界の重大リスク"}
        for band in (None, "Q1", "Q2"):
            value["riskBand"] = band
            self.assert_invalid("review", value, "known minimum risk")

    def test_not_ready_still_requires_missing_quality_plan_evidence(self):
        value = example("missing-evidence-review.json")
        value["riskBand"] = "Q3"
        value["riskAssessment"] = {"minimumBand": "Q3", "rationale": "合成試験で宣言した認可境界の重大リスク"}
        value["decision"] = "not_ready"
        value["findings"] = [{"severity": "critical", "location": "synthetic authorization", "impact": "閲覧制限の欠落", "evidence": "合成検査の宣言", "resolved": False}]
        self.assert_invalid("review", value, "quality-plan in required")
        value["requiredEvidenceIds"].append("quality-plan")
        value["missingEvidenceIds"].append("quality-plan")
        self.assert_invalid("review", value, "unexecuted reason")
        value["notRerun"].append({"check": "品質計画の取得", "reason": "未提供の合成例", "evidenceIds": ["quality-plan"], "evidenceAvailable": False})
        self.assertEqual([], quality.validate("review", value))
        self.assertEqual("not_ready", value["decision"])
        self.assertIn("quality-plan", value["missingEvidenceIds"])

    def test_quality_plan_presence_is_backed_by_collected_evidence(self):
        value = complete_review()
        value["riskBand"] = "Q2"
        value["qualityPlanPresent"] = True
        value["requiredEvidenceIds"].append("quality-plan")
        value["missingEvidenceIds"].append("quality-plan")
        self.assert_invalid("review", value, "qualityPlanPresent")
        value["collectedEvidence"].append({"evidenceId": "quality-plan", "source": "synthetic plan input", "sha256": hashlib.sha256(b"synthetic plan").hexdigest(), "subjectCommit": value["subjectCommit"]})
        value["missingEvidenceIds"].remove("quality-plan")
        self.assertEqual([], quality.validate("review", value))
        value["conditions"] = [{"action": "運用窓口を確定", "owner": "利用者", "dueOrDecisionPoint": "受入れ判断前"}]
        self.assert_invalid("review", value, "ready_with_conditions")
        value["decision"] = "ready_with_conditions"
        self.assertEqual([], quality.validate("review", value))

    def test_minor_unresolved_finding_cannot_be_hidden_in_ready(self):
        value = complete_review()
        value["findings"] = [{"severity": "minor", "location": "synthetic docs", "impact": "説明不足", "evidence": "合成所見", "resolved": False}]
        self.assert_invalid("review", value, "noncritical condition")

    def test_cli_format_valid_does_not_certify_quality(self):
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"}
        result = subprocess.run([sys.executable, "-B", str(PACKAGE / "scripts/validate_quality.py"), "review", str(PACKAGE / "examples/missing-evidence-review.json")], env=env, capture_output=True, text=True, timeout=15)
        self.assertEqual(0, result.returncode, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual("valid", data["status"])
        self.assertFalse(data["certifiesQuality"])
        self.assertEqual("format-and-declared-consistency", data["scope"])

    def test_core_11_operations_retain_original_result(self):
        for operation in ("init", "new", "edit", "status", "index"):
            with self.subTest(operation=operation):
                value = complete_review()
                item = core_observation(operation=operation)
                del item["rawResult"]["revision"]
                value["coreResults"].append(item)
                self.assertEqual([], quality.validate("review", value))
                item["rawResult"]["operation"] = "verify"
                self.assert_invalid("review", value)

    def test_auxiliary_success_is_supplemental_and_cannot_satisfy_a_current_gate(self):
        for operation, status in (("verify-plan", "planned"), ("verify-selected", "selected_passed")):
            with self.subTest(operation=operation):
                review = complete_review()
                plan = example("local-change-plan.json")
                plan.update(subjectCommit=review["subjectCommit"], planningStatus="proposed")
                item = core_observation(status, operation, "supplemental")
                self.assertEqual(5, item["exitCode"])
                del item["rawResult"]["revision"]
                plan["coreResults"].append(item)
                review["coreResults"].append(item)
                self.assertEqual([], quality.validate("plan", plan))
                self.assertEqual([], quality.validate("review", review))
                item["role"] = "current_gate"
                self.assert_invalid("plan", plan, "non-success")
                plan["planningStatus"] = "needs_information"
                self.assertEqual([], quality.validate("plan", plan))
                self.assert_invalid("review", review, "expected unknown")
                review["decision"] = "unknown"
                self.assertEqual([], quality.validate("review", review))
                review["coreResults"].append(core_observation("failed", "verify"))
                self.assert_invalid("review", review, "expected not_ready")
                review["decision"] = "not_ready"
                self.assertEqual([], quality.validate("review", review))

    def test_auxiliary_observations_reject_contradictions_in_schema_and_checker(self):
        schema = json.loads((PACKAGE / "schemas/core-observation.schema.json").read_text())
        validator = Draft202012Validator(schema)
        for operation, status, code, role in (
            ("verify-plan", "selected_passed", 5, "current_gate"),
            ("verify-selected", "planned", 5, "current_gate"),
            ("verify-plan", "passed_with_warnings", 0, "current_gate"),
            ("verify-selected", "passed", 0, "current_gate"),
            ("verify-selected", "selected_passed", 0, "current_gate"),
            ("verify", "planned", 5, "current_gate"),
            ("check", "passed", 5, "current_gate"),
            ("index", "passed", 0, "supplemental"),
            ("verify-plan", "blocked", 2, "supplemental"),
        ):
            item = core_observation(status, operation, role)
            item["exitCode"] = code
            with self.subTest(operation=operation, status=status, code=code, role=role):
                self.assertFalse(validator.is_valid(item))
                self.assertTrue(quality.validate_core_results({"coreResults": [item], "subjectCommit": item["subjectCommit"]}))
        for field, replacement in (("operation", "verify"), ("status", "passed")):
            item = core_observation("selected_passed", "verify-selected", "supplemental")
            item["rawResult"][field] = replacement
            with self.subTest(raw_field=field):
                self.assertFalse(validator.is_valid(item))
                self.assertTrue(quality.validate_core_results({"coreResults": [item]}))

    def test_auxiliary_errors_remain_visible_as_current_gates(self):
        for operation in ("verify-plan", "verify-selected"):
            for status in ("blocked", "failed", "error", None):
                with self.subTest(operation=operation, status=status):
                    value = complete_review()
                    item = core_observation(status, operation)
                    if status is None:
                        item.update(rawResult=None, stderr="bitz: verify: invalid argument")
                    value["coreResults"].append(item)
                    expected = "not_ready" if status == "failed" else "unknown"
                    self.assert_invalid("review", value, f"expected {expected}")
                    value["decision"] = expected
                    self.assertEqual([], quality.validate("review", value))

    def test_current_core_failure_overrides_missing_evidence(self):
        value = example("missing-evidence-review.json")
        value["subjectCommit"] = "a" * 40
        value["coreResults"] = [core_observation("failed")]
        self.assert_invalid("review", value, "expected not_ready")
        value["decision"] = "not_ready"
        self.assertEqual([], quality.validate("review", value))

    def test_current_core_blocked_error_and_invalid_invocation_are_unknown(self):
        for status in ("blocked", "error", None):
            with self.subTest(status=status):
                value = complete_review()
                item = core_observation(status)
                if status is None:
                    item.update(rawResult=None, stderr="bitz: check: invalid argument")
                value["coreResults"][1] = item
                self.assert_invalid("review", value, "expected unknown")
                value["decision"] = "unknown"
                self.assertEqual([], quality.validate("review", value))

    def test_historical_and_expected_negative_do_not_replace_current_gates(self):
        for role in ("historical", "expected_negative"):
            value = complete_review()
            value["coreResults"].append(core_observation("failed", role=role))
            self.assertEqual([], quality.validate("review", value))
            value["coreResults"] = value["coreResults"][-1:]
            self.assert_invalid("review", value, "expected unknown")

    def test_core_original_status_exit_and_revision_cannot_be_rewritten(self):
        for field, replacement in (("exitCode", 1), ("status", "failed"), ("subjectCommit", "b" * 40)):
            value = complete_review()
            value["coreResults"][0][field] = replacement
            self.assert_invalid("review", value)

    def test_dirty_or_incomplete_context_cannot_support_ready(self):
        for mutation in ("dirty", "resolution", "digest"):
            value = complete_review()
            raw = value["coreResults"][0]["rawResult"]
            if mutation == "dirty":
                raw["revision"]["dirty"] = True
            elif mutation == "resolution":
                raw["resolution"]["complete"] = False
            else:
                raw["contextDigest"] = None
            self.assert_invalid("review", value, "expected unknown")

    def test_invalid_invocation_cannot_invent_a_core_result(self):
        value = complete_review()
        value["coreResults"][1]["status"] = None
        value["coreResults"][1]["exitCode"] = 4
        self.assert_invalid("review", value, "no Core result")

    def test_malformed_retained_metadata_is_rejected_without_crashing(self):
        for field in ("revision", "resolution"):
            value = complete_review()
            value["coreResults"][0]["rawResult"][field] = []
            self.assert_invalid("review", value, "schema:")

    def test_missing_reexecution_is_linked_to_evidence_availability(self):
        value = complete_review()
        value["notRerun"] = [{"check": "回帰試験", "reason": "独立に一次結果を直接検分した合成宣言", "evidenceIds": ["regression"], "evidenceAvailable": True}]
        self.assertEqual([], quality.validate("review", value))
        value["notRerun"][0]["evidenceAvailable"] = False
        self.assert_invalid("review", value, "unavailable evidence")
        value["collectedEvidence"] = [e for e in value["collectedEvidence"] if e["evidenceId"] != "regression"]
        value["missingEvidenceIds"] = ["regression"]
        value["decision"] = "unknown"
        self.assertEqual([], quality.validate("review", value))

    def test_plan_preserves_original_core_warnings_and_unexecuted_checks(self):
        value = example("local-change-plan.json")
        value["subjectCommit"] = "a" * 40
        item = core_observation("passed_with_warnings", operation="context")
        item["rawResult"]["diagnostics"] = [{"severity": "warning", "message": "合成警告"}]
        value["coreResults"] = [item]
        self.assertEqual([], quality.validate("plan", value))
        self.assertEqual("合成警告", value["coreResults"][0]["rawResult"]["diagnostics"][0]["message"])
        self.assertFalse(value["notRun"][0]["evidenceAvailable"])
        value["coreResults"] = [core_observation("blocked")]
        value["planningStatus"] = "proposed"
        self.assert_invalid("plan", value, "non-success")

    def test_real_core_pass_does_not_supply_missing_test_evidence(self):
        scratch = ROOT / ".venv"
        scratch.mkdir(exist_ok=True)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONPATH": os.environ.get("PYTHONPATH", str(ROOT / "plugins" / "bitz-core" / "src")), "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8"}
        with tempfile.TemporaryDirectory(prefix="quality-contract-", dir=scratch) as name:
            workspace = Path(name)
            (workspace / ".spec/requirements").mkdir(parents=True)
            (workspace / ".spec/bitz.yaml").write_text('schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n', encoding="utf-8")
            (workspace / ".spec/requirements/REQ-001.md").write_text('---\nid: REQ-001\ntitle: 空の入力を拒否する\nstatus: approved\n---\n\n# REQ-001 空の入力を拒否する\n\n## Intent\n\n空入力の理由を示す。\n\n## Acceptance Criteria\n\n- [REQ-001:AC-01] [ACTOR:TargetSystem] [WHEN] 空の入力を受け取った場合 [MUST] [THEN] 入力エラーを1件返す。\n\n## Verification\n\n実テストは未実装・未実証。\n', encoding="utf-8")
            for args in (["init", "-b", "quality-synthetic"], ["add", "--", ".spec/bitz.yaml", ".spec/requirements/REQ-001.md"], ["-c", "user.name=Quality synthetic test", "-c", "user.email=quality@invalid", "commit", "-m", "synthetic base"]):
                subprocess.run(["git", *args], cwd=workspace, env=env, check=True, capture_output=True, timeout=15)
            ref = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=workspace, env=env, text=True).strip()
            value = example("missing-evidence-review.json")
            value["subjectCommit"] = ref
            before = {p.relative_to(workspace).as_posix(): p.read_bytes() for p in (workspace / ".spec").rglob("*") if p.is_file()}
            for operation, args in [("context", ["context", "REQ-001", "--purpose", "interpret", "--format", "json"]), ("check", ["check", "REQ-001", "--format", "json"])]:
                result = subprocess.run([sys.executable, "-B", "-m", "bitz.cli", *args], cwd=workspace, env=env, capture_output=True, timeout=20)
                self.assertEqual(0, result.returncode, result.stderr)
                core = json.loads(result.stdout)
                self.assertIn(core["status"], {"passed", "passed_with_warnings"})
                self.assertEqual(operation, core["operation"])
                value["coreResults"].append({"operation": operation, "status": core["status"], "exitCode": result.returncode,
                    "source": "actual synthetic public CLI stdout", "sha256": hashlib.sha256(result.stdout).hexdigest(),
                    "subjectCommit": ref, "role": "current_gate", "roleReason": "同一合成workspaceの読取り検査",
                    "argv": [sys.executable, "-B", "-m", "bitz.cli", *args], "cwd": str(workspace), "rawResult": core, "stderr": result.stderr.decode()})
            self.assertEqual([], quality.validate("review", value))
            self.assertEqual("unknown", value["decision"])
            self.assertEqual([], value["collectedEvidence"])
            value["decision"] = "ready"
            self.assert_invalid("review", value, "expected unknown")
            self.assertEqual(before, {p.relative_to(workspace).as_posix(): p.read_bytes() for p in (workspace / ".spec").rglob("*") if p.is_file()})

    def test_revalidated_valid_forms_and_backward_compatibility(self):
        base = complete_review()
        self.assertEqual([], quality.validate("review", base))
        for valid_at in ("2026-12-26", "2024-02-29", "2026-12-26T00:00Z", "2026-12-26T23:59:59Z", "2026-12-26T12:34:56+09:00", "2026-12-26T12:34-05:30"):
            with self.subTest(at=valid_at):
                doc = copy.deepcopy(base)
                doc["collectedEvidence"][0]["revalidated"] = {
                    "commit": "b" * 40,
                    "by": "reviewer",
                    "at": valid_at,
                    "reason": "無関係ファイルの追加のみ",
                    "checkedPaths": ["src/other.py", "tests/unit/test_other.py"],
                }
                self.assertEqual([], quality.validate("review", doc))

    def test_revalidated_rejects_invalid_checked_paths_at_and_same_commit(self):
        base = complete_review()
        valid_reval = {
            "commit": "b" * 40,
            "by": "reviewer",
            "at": "2026-12-26T00:00:00Z",
            "reason": "無関係変更",
            "checkedPaths": ["src/other.py"],
        }

        # commit == subjectCommit
        same_commit = copy.deepcopy(base)
        same_commit["collectedEvidence"][0]["revalidated"] = {**valid_reval, "commit": "a" * 40}
        self.assert_invalid("review", same_commit, "differ from subjectCommit")

        # invalid at (non-existent dates, out-of-range time/tz, missing tz, trailing newline)
        for bad_at in (
            "2026-02-30",
            "2025-02-29",
            "2026-12-26T25:00:00Z",
            "2026-12-26T12:60:00Z",
            "2026-12-26T12:00:60Z",
            "2026-12-26T12:00:00+25:00",
            "2026-12-26T12:00:00+09:60",
            "2026-12-26T12:00:00",
            "2026-12-26\n",
        ):
            with self.subTest(bad_at=repr(bad_at)):
                doc = copy.deepcopy(base)
                doc["collectedEvidence"][0]["revalidated"] = {**valid_reval, "at": bad_at}
                self.assert_invalid("review", doc)

        # invalid checkedPaths
        for bad_paths in (
            [],
            ["src/a.py", "src/a.py"],
            [""],
            ["/abs/path.py"],
            ["src/"],
            ["src//a.py"],
            ["src\\a.py"],
            ["."],
            [".."],
            ["src/./a.py"],
            ["src/../a.py"],
            ["src/a\x00b.py"],
            ["src/a.py\n"],
            ["src/a.py\r"],
        ):
            with self.subTest(bad_paths=bad_paths):
                doc = copy.deepcopy(base)
                doc["collectedEvidence"][0]["revalidated"] = {**valid_reval, "checkedPaths": bad_paths}
                self.assert_invalid("review", doc)

        # whitespace-only by/reason and additionalProperties
        for field in ("by", "reason"):
            doc = copy.deepcopy(base)
            doc["collectedEvidence"][0]["revalidated"] = {**valid_reval, field: "   "}
            self.assert_invalid("review", doc)

        extra = copy.deepcopy(base)
        extra["collectedEvidence"][0]["revalidated"] = {**valid_reval, "extra": True}
        self.assert_invalid("review", extra)

    def test_quality_review_skill_documents_revalidated_usage(self):
        skill_text = (ROOT / "plugins" / "bitz-quality" / "skills" / "quality-review" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("revalidated", skill_text)
        self.assertIn("全面再レビュー", skill_text)
        self.assertIn("subjectCommit", skill_text)
        self.assertIn("checkedPaths", skill_text)


if __name__ == "__main__":
    unittest.main()
