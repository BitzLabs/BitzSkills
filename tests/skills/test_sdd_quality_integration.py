"""公開CLIと公開形式でSDDから品質へ証拠を渡す合成試験。

モデル行動や独立レビューの成功を模擬しない。実際には未実施の
人手レビュー・独立検分を残し、Core通過だけではreadyにならないことを調べる。
"""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator
import test_sdd_implement_connection as implementation
import test_sdd_plan_examples as planning


ROOT = planning.ROOT
QUALITY = ROOT / "plugins/bitz-quality"


class SddQualityIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = implementation.SddImplementConnectionTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.workspace = self.fixture.workspace
        self.fixture.prepare()
        # 証拠は合成例の一時領域だけに保存し、Coreの対象差分へ入れない。
        self.artifacts = tempfile.TemporaryDirectory(prefix="bitz-integration-evidence-")
        self.addCleanup(self.artifacts.cleanup)
        self.evidence = Path(self.artifacts.name)

    def invoke(self, operation, *arguments):
        before = planning.snapshot(self.workspace)
        commit = self.fixture.fixture.git("rev-parse", "HEAD").stdout.strip()
        argv = [sys.executable, "-B", "-m", "bitz.cli", operation, *arguments, "--format", "json"]
        process = subprocess.run(argv, cwd=self.workspace, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                                 capture_output=True, timeout=20)
        raw = json.loads(process.stdout)
        self.assertEqual({"passed": 0, "passed_with_warnings": 0, "failed": 1,
                          "blocked": 2, "error": 3, "planned": 5, "selected_passed": 5}[raw["status"]], process.returncode, process.stderr)
        self.assertEqual(before, planning.snapshot(self.workspace))
        self.assertEqual(commit, self.fixture.fixture.git("rev-parse", "HEAD").stdout.strip())
        auxiliary = process.returncode == 5
        if auxiliary:
            self.assertEqual("verify", operation)
            operation = raw["operation"]
        else:
            self.assertEqual(commit, raw["revision"]["commit"])
        path = self.evidence / f"{operation}-{len(list(self.evidence.iterdir()))}.json"
        path.write_bytes(process.stdout)
        return {"operation": operation, "status": raw["status"], "exitCode": process.returncode,
                "source": str(path), "sha256": hashlib.sha256(process.stdout).hexdigest(),
                "subjectCommit": commit, "role": "supplemental" if auxiliary else "current_gate",
                "roleReason": "通常検証の代替には使わない" if auxiliary else "確定した合成対象を公開CLIで直接検査", "argv": argv,
                "cwd": str(self.workspace), "rawResult": raw, "stderr": process.stderr.decode()}

    def validate(self, kind, document, valid=True):
        path = self.evidence / f"{kind}.json"
        path.write_text(json.dumps(document, ensure_ascii=False))
        process = subprocess.run([sys.executable, "-B", str(QUALITY / "scripts/validate_quality.py"), kind, str(path)],
                                 capture_output=True, text=True, timeout=20)
        result = json.loads(process.stdout)
        self.assertEqual(0 if valid else 1, process.returncode, result)
        self.assertFalse(result["certifiesQuality"])
        return result

    def plan(self):
        plan = json.loads((QUALITY / "examples/local-change-plan.json").read_text())
        plan.update(subjectCommit=self.fixture.fixture.git("rev-parse", "HEAD").stdout.strip(),
                    planningStatus="proposed", flow="full", openQuestions=[], notRun=[])
        plan["goal"] = "合成公開契約の空入力エラー件数を実テストで検査する。型・内容は未検査。"
        plan["risk"]["band"] = "Q2"
        plan["risk"]["rationale"] = "この試験では公開契約を扱うQ2条件を固定する"
        for area in plan["risk"]["areas"].values():
            area["openQuestions"] = []
        plan["evidencePlan"] = [
            {"evidenceId": name, "priority": "required", "reason": reason,
             "checksCondition": reason, "method": "一次結果の直接検査", "command": None,
             "cwd": str(self.workspace), "safetyPrerequisites": ["合成対象と検査本文を確認"], "owner": "試験担当"}
            for name, reason in (("context", "承認済み要求とTASKの実装解決"),
                                 ("check", "TASK変更境界"), ("verify", "空入力のエラー件数が1"),
                                 ("human-review", "人手による受入れは未実施"))]
        plan["coreResults"] = [self.invoke("context", "TASK-001", "--purpose", "implement"),
                               self.invoke("check", "TASK-001")]
        self.validate("plan", plan)
        return plan

    def results(self, repair=False):
        if repair:
            (self.workspace / "src/input.py").write_text(implementation.FIXED_SOURCE)
            self.fixture.fixture.commit_fixture()
        return [self.invoke("context", "TASK-001", "--purpose", "implement"),
                self.invoke("check", "TASK-001"), self.invoke("verify", "TASK-001")]

    def handoff(self, observations):
        evidence = [{"evidenceId": item["operation"], "kind": "core-result",
                     "source": item["source"], "sha256": item["sha256"]} for item in observations]
        gates = [item for item in observations if item["role"] == "current_gate"]
        record = {"schemaVersion": "1.0", "subjectCommit": observations[0]["subjectCommit"],
                  "originIds": ["TASK-001"], "changedPaths": ["src/input.py"],
                  "risk": {"band": "Q2", "dimensions": ["compatibility"],
                           "rationale": "公開契約のQ2合成条件"},
                  "requiredEvidence": [e for e, item in zip(evidence, observations) if item["role"] == "current_gate"],
                   "collectedEvidence": copy.deepcopy(evidence),
                  "missingEvidence": [{"evidenceId": "human-review", "reason": "人手受入れは未実施"}],
                  "checks": [{"name": item["operation"], "command": item["argv"],
                              "result": "passed" if item["exitCode"] == 0 else "failed"}
                             for item in gates] + [{"name": "human-review", "command": None, "result": "not-run"}]}
        if not any(item["operation"] == "verify" for item in gates):
            record["missingEvidence"].insert(0, {"evidenceId": "verify", "reason": "通常の全件検証は未実施"})
            record["checks"].insert(-1, {"name": "verify", "command": None, "result": "not-run"})
        schema = json.loads((ROOT / "evals/skills/schemas/handoff.schema.json").read_text())
        self.assertEqual([], list(Draft202012Validator(schema).iter_errors(record)))
        for item in record["collectedEvidence"]:
            self.assertEqual(item["sha256"], hashlib.sha256(Path(item["source"]).read_bytes()).hexdigest())
        return record

    def review(self, handoff, observations, plan=None):
        review = json.loads((QUALITY / "examples/missing-evidence-review.json").read_text())
        review.update(subjectCommit=handoff["subjectCommit"], riskBand="Q2",
                      riskAssessment={"minimumBand": "Q2", "rationale": handoff["risk"]["rationale"]},
                      qualityPlanPresent=plan is not None, coreResults=observations,
                      requiredEvidenceIds=[e["evidenceId"] for e in handoff["requiredEvidence"]]
                                          + [e["evidenceId"] for e in handoff["missingEvidence"]] + ["quality-plan"],
                      collectedEvidence=[{k: v for k, v in e.items() if k != "kind"}
                                         | {"subjectCommit": handoff["subjectCommit"]}
                                         for e in handoff["collectedEvidence"]],
                      missingEvidenceIds=[e["evidenceId"] for e in handoff["missingEvidence"]],
                      notRerun=[{"check": "人手受入れ", "reason": "試験は人手レビューを代行しない",
                                 "evidenceIds": ["human-review"], "evidenceAvailable": False}])
        if "verify" in review["missingEvidenceIds"]:
            review["notRerun"].append({"check": "通常の全件検証", "reason": "下見・選択のみ",
                                       "evidenceIds": ["verify"], "evidenceAvailable": False})
        if plan is not None:
            # 計画は実装前のrefで作る。取得済みの計画を新対象へ適用する
            # という合成入力であり、独立検分済みとの宣言はしない。
            path = self.evidence / "plan.json"
            review["collectedEvidence"].append({"evidenceId": "quality-plan", "source": str(path),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "subjectCommit": handoff["subjectCommit"]})
            self.assertEqual([e["evidenceId"] for e in plan["evidencePlan"]], review["requiredEvidenceIds"][:-1])
        else:
            review["missingEvidenceIds"].append("quality-plan")
            review["notRerun"].append({"check": "品質計画", "reason": "未提供",
                                       "evidenceIds": ["quality-plan"], "evidenceAvailable": False})
        review["decision"] = "not_ready" if any(e["status"] == "failed" for e in observations) else "unknown"
        return review

    def test_auxiliary_verify_cannot_replace_full_verify_in_handoff(self):
        marker = self.evidence / "started"
        requirement = self.workspace / ".spec/requirements/REQ-001.md"
        requirement.write_text(requirement.read_text().replace(
            "    command: default\n", "    command: exact\n  - path: tests/test_smoke.py\n"
            "    covers: [REQ-001:AC-01]\n    command: default\n"))
        config = self.workspace / ".spec/bitz.yaml"
        data = json.loads(config.read_text())
        commands = data["verify"]["commands"]
        commands["exact"] = commands["default"]
        config.write_text(json.dumps(data))
        # 一方は呼び出せることだけを調べ、もう一方はエラー件数まで検査する。
        trace = f"with open({str(marker)!r}, 'a') as log:\n    print(__file__.split('/')[-1], file=log)\n"
        (self.workspace / "tests/test_smoke.py").write_text(
            trace + "import runpy\nrunpy.run_path('src/input.py')['validate']('')\n")
        (self.workspace / "tests/test_input.py").write_text(trace + implementation.REAL_TEST)
        self.fixture.fixture.commit_fixture()
        plan = self.plan()
        current = plan["coreResults"]
        for args, operation, status, started in (
            (("--dry-run",), "verify-plan", "planned", []),
            (("--command", "default"), "verify-selected", "selected_passed", ["test_smoke.py"]),
        ):
            with self.subTest(operation=operation):
                aux = self.invoke("verify", "TASK-001", *args)
                self.assertEqual((operation, status, 5), (aux["operation"], aux["status"], aux["exitCode"]))
                self.assertEqual(started, marker.read_text().splitlines() if marker.exists() else [])
                self.assertEqual(["default"] if started else [], [c["name"] for c in aux["rawResult"]["commands"]])
                observations = current + [aux]
                record = self.handoff(observations)
                self.assertEqual("not-run", next(c["result"] for c in record["checks"] if c["name"] == "verify"))
                review = self.review(record, observations, plan)
                self.assertIn("verify", review["missingEvidenceIds"])
                self.assertEqual("unknown", review["decision"])
                self.validate("review", review)
                # 原記録を残したまま通常の成功へ読み替えた申告を拒否する。
                false_success = copy.deepcopy(review)
                false_success["coreResults"][-1].update(operation="verify", status="passed",
                                                        exitCode=0, role="current_gate")
                result = self.validate("review", false_success, valid=False)
                self.assertIn("Core observation must retain matching original operation and status", result["errors"])

        for repair, status, exit_code, decision in ((False, "failed", 1, "not_ready"), (True, "passed", 0, "unknown")):
            with self.subTest(repair=repair):
                marker.write_text("")
                observations = self.results(repair=repair)
                full = observations[-1]
                if not repair:
                    self.assertEqual(current[0]["subjectCommit"], full["subjectCommit"])
                self.assertEqual(("verify", status, exit_code), (full["operation"], full["status"], full["exitCode"]))
                self.assertCountEqual(["test_smoke.py", "test_input.py"], marker.read_text().splitlines())
                self.assertCountEqual([("default", 0), ("exact", exit_code)],
                                      [(c["name"], c["exitCode"]) for c in full["rawResult"]["commands"]])
                review = self.review(self.handoff(observations), observations, plan)
                self.assertEqual(["human-review"], review["missingEvidenceIds"])
                self.assertFalse(review["independence"]["independent"])
                self.assertEqual(decision, review["decision"])
                self.validate("review", review)

    def test_plan_before_implementation_and_real_repair_keep_review_pending(self):
        original = (self.workspace / "src/input.py").read_bytes()
        plan = self.plan()
        self.assertEqual(original, (self.workspace / "src/input.py").read_bytes())
        failed = self.results()
        self.assertEqual("failed", failed[-1]["status"])
        passed = self.results(repair=True)
        self.assertEqual("passed", passed[-1]["status"])
        self.assertFalse(passed[-1]["rawResult"]["revision"]["dirty"])
        review = self.review(self.handoff(passed), passed, plan)
        self.validate("review", review)
        self.assertEqual("unknown", review["decision"])
        self.assertFalse(review["independence"]["independent"])
        self.assertIn("status: open", (self.workspace / ".spec/tasks/TASK-001.md").read_text())
        review["decision"] = "ready"
        self.validate("review", review, valid=False)

    def test_q2_without_plan_preserves_required_missing_evidence(self):
        passed = self.results(repair=True)
        review = self.review(self.handoff(passed), passed)
        self.validate("review", review)
        self.assertIn("quality-plan", review["missingEvidenceIds"])
        review["missingEvidenceIds"].remove("quality-plan")
        self.validate("review", review, valid=False)

    def test_actual_failed_verify_remains_not_ready_despite_missing_review(self):
        failed = self.results()
        review = self.review(self.handoff(failed), failed)
        self.validate("review", review)
        self.assertEqual("not_ready", review["decision"])
        self.assertEqual(1, review["coreResults"][-1]["exitCode"])
        review["decision"] = "unknown"
        self.validate("review", review, valid=False)

    def test_previous_ref_evidence_cannot_support_repaired_subject(self):
        old = self.results()
        current = self.results(repair=True)
        self.assertNotEqual(old[0]["subjectCommit"], current[0]["subjectCommit"])
        review = self.review(self.handoff(current), current)
        review["coreResults"][-1] = old[-1]
        self.validate("review", review, valid=False)


if __name__ == "__main__":
    unittest.main()
