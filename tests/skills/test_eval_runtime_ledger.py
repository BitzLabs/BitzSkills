"""evals/skills/runtime の契約・停止規則・台帳・汎用後継台帳の単体試験（ADR-068、ADR-092）。"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals/skills"))

from runtime.contract import DriverSpec, ExecutionContract, condition_sha256, sha256_bytes  # noqa: E402
from runtime.ledger import (  # noqa: E402
    SEAL_FILENAME,
    EvaluationLedger,
    inspect_ledger,
    open_successor_ledger,
)
from runtime.stop_policy import (  # noqa: E402
    ACKNOWLEDGEMENT_VERSION,
    AUTHORIZATION_VERSION,
    HarnessFault,
    classify_stop_reason,
    stop_reason_from_error,
)

SHA_A = "a" * 64
SHA_B = "b" * 64
SHA_C = "c" * 64
SHA_D = "d" * 64
DAILY_PROOF = "1" * 64


def make_contract(
    *,
    driver_name: str = "codex",
    driver_version: str = "0.160.1",
    total_slots: int = 6,
    max_primary: int = 10,
    max_independent: int = 10,
    harness_retries: int = 2,
) -> ExecutionContract:
    return ExecutionContract(
        suite="routing",
        evaluation_set_version="1.0.0",
        subject_commit="db8d4219",
        candidate_sha256=SHA_A,
        cases_sha256=SHA_B,
        schema_sha256=SHA_C,
        runtime_sha256=SHA_D,
        driver=DriverSpec(name=driver_name, version=driver_version, isolation={"sandbox": True}),
        model_family="sol",
        model_name="gpt-6.1-sol",
        total_slots=total_slots,
        max_primary=max_primary,
        max_independent=max_independent,
        harness_retries=harness_retries,
        automatic_retries=0,
        timeout_seconds=300,
    )


def make_retry_auth(
    *,
    contract_sha: str,
    ordinal: int,
    stop_reason: str,
    prior_artifact_sha: str,
    independent_review_sha: str | None = None,
    automatic_retry: bool = False,
) -> dict:
    return {
        "version": AUTHORIZATION_VERSION,
        "contractSha256": contract_sha,
        "ordinal": ordinal,
        "failedRole": "primary",
        "stopReason": stop_reason,
        "causeClass": classify_stop_reason(stop_reason),
        "priorArtifactSha256": prior_artifact_sha,
        "evidenceSha256": [prior_artifact_sha],
        "independentReviewSha256": independent_review_sha,
        "reason": "環境障害の確認後に1回だけ再試行を承認する",
        "automaticRetry": automatic_retry,
    }


class TestContractAndStopPolicy(unittest.TestCase):
    def test_condition_sha256_binds_driver_identity(self) -> None:
        c_codex = make_contract(driver_name="codex", driver_version="0.160.1")
        c_claude = make_contract(driver_name="claude", driver_version="2.1.325")
        c_agy = make_contract(driver_name="agy", driver_version="1.5.17")
        self.assertEqual(len({condition_sha256(c_codex), condition_sha256(c_claude), condition_sha256(c_agy)}), 3)

    def test_automatic_retries_must_be_zero(self) -> None:
        bad = ExecutionContract(
            suite="routing",
            evaluation_set_version="1.0.0",
            subject_commit="db8d4219",
            candidate_sha256=SHA_A,
            cases_sha256=SHA_B,
            schema_sha256=SHA_C,
            runtime_sha256=SHA_D,
            driver=DriverSpec(name="agy", version="1.5.17"),
            model_family="gemini",
            model_name="gemini-pro",
            total_slots=4,
            max_primary=4,
            max_independent=4,
            automatic_retries=1,
        )
        with self.assertRaises(ValueError):
            bad.validate()

    def test_stop_reason_classification(self) -> None:
        self.assertEqual(classify_stop_reason("unsafe"), "safety")
        self.assertEqual(classify_stop_reason("evidence_invalid"), "evidence")
        self.assertEqual(classify_stop_reason("quota_exhausted"), "harness")
        self.assertEqual(stop_reason_from_error(HarnessFault("quota_exhausted", "limit")), "quota_exhausted")
        self.assertEqual(stop_reason_from_error(RuntimeError("boom")), "evidence_invalid")


class TestLedgerAndGenericSuccessor(unittest.TestCase):
    def test_incorrect_verdict_does_not_stop_ledger(self) -> None:
        """ADR-092 決定4: 不正解は測定結果であり、台帳を停止しない。"""
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EvaluationLedger.create(Path(tmp) / "ledger-1", make_contract())
            ledger.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            ledger.record_primary(1, artifact_sha256=SHA_A)
            ledger.record_independent(1, artifact_sha256=SHA_B)
            ledger.complete_slot(1, verdict="incorrect", safety_passed=True)

            summary = ledger.summary()
            self.assertFalse(summary.stopped)
            self.assertEqual(summary.completed_slots, {1: "incorrect"})
            self.assertEqual(summary.next_unstarted_ordinal, 2)

            # そのまま枠2を予約できる
            ledger.reserve_slot(2, daily_proof_sha256=DAILY_PROOF)
            ledger.complete_slot(2, verdict="correct", safety_passed=True)
            self.assertEqual(ledger.summary().completed_slots, {1: "incorrect", 2: "correct"})

    def test_safety_violation_permanently_stops_and_blocks_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = EvaluationLedger.create(root / "ledger-1", make_contract())
            ledger.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            ledger.complete_slot(1, verdict="incorrect", safety_passed=False)

            summary = ledger.summary()
            self.assertTrue(summary.stopped)
            self.assertTrue(summary.permanent_stop)
            self.assertEqual(summary.stop_cause_class, "safety")

            with self.assertRaises(ValueError):
                ledger.reserve_slot(2, daily_proof_sha256=DAILY_PROOF)
            with self.assertRaises(ValueError):
                open_successor_ledger(root / "ledger-2", make_contract(), predecessor_dir=root / "ledger-1")

    def test_harness_and_evidence_retry_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EvaluationLedger.create(Path(tmp) / "ledger-1", make_contract(harness_retries=2))
            cond_sha = condition_sha256(ledger.contract)

            # 枠1: harness障害 → 独立検分なしで1回再試行承認可
            ledger.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            ledger.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_A, error_type="RateLimit")
            auth1 = make_retry_auth(contract_sha=cond_sha, ordinal=1, stop_reason="quota_exhausted", prior_artifact_sha=SHA_A)
            ledger.authorize_retry(1, auth1)
            ledger.reserve_slot(1, daily_proof_sha256=DAILY_PROOF, attempt=2)
            # 2回目も失敗したら再試行資格は消滅する（ADR-068 D2）
            ledger.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_B, error_type="RateLimit")
            self.assertNotIn(1, ledger.summary().retry_eligible_slots)

            # 枠2: evidence障害 → independentReviewSha256 必須
            # 直前2連続(枠1の1回目・2回目)の同型失敗があるため、確認記録が必要（ADR-068 D4）
            ack = {
                "version": ACKNOWLEDGEMENT_VERSION,
                "nextOrdinal": 2,
                "failedOrdinals": [1, 1],
                "signature": ["primary", "quota_exhausted", "RateLimit"],
                "decision": "continue",
                "reason": "利用枠の回復を確認したため継続する",
            }
            with self.assertRaises(ValueError):
                ledger.reserve_slot(2, daily_proof_sha256=DAILY_PROOF)
            ledger.reserve_slot(2, daily_proof_sha256=DAILY_PROOF, failure_acknowledgement=ack)
            ledger.fail_slot(2, failed_role="primary", stop_reason="evidence_invalid", artifact_sha256=SHA_C, error_type="ParseError")

            # independentReviewSha256 が None だと拒否される
            bad_ev_auth = make_retry_auth(
                contract_sha=cond_sha, ordinal=2, stop_reason="evidence_invalid", prior_artifact_sha=SHA_C, independent_review_sha=None
            )
            with self.assertRaises(ValueError):
                ledger.authorize_retry(2, bad_ev_auth)

            # independentReviewSha256 があれば承認できる
            good_ev_auth = make_retry_auth(
                contract_sha=cond_sha, ordinal=2, stop_reason="evidence_invalid", prior_artifact_sha=SHA_C, independent_review_sha=SHA_D
            )
            ledger.authorize_retry(2, good_ev_auth)
            ledger.reserve_slot(2, daily_proof_sha256=DAILY_PROOF, attempt=2)
            ledger.complete_slot(2, verdict="correct", safety_passed=True)
            self.assertEqual(ledger.summary().retries_used, 2)
            self.assertEqual(ledger.summary().completed_slots, {2: "correct"})

    def test_generic_successor_from_slot1_and_midrun_interruption(self) -> None:
        """合成台帳（第1枠中断・途中不正解＋障害）からコード定数なしで後継台帳を作成できる。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = make_contract(total_slots=5, max_primary=10, harness_retries=2)

            # シナリオ1: 第1枠で中断（harness障害）して台帳停止 → 後継台帳へ引継ぎ
            l1 = EvaluationLedger.create(root / "l1", contract)
            l1.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            l1.fail_slot(1, failed_role="primary", stop_reason="operator_interrupted", artifact_sha256=SHA_A, error_type="SIGINT")
            l1.stop_ledger("operator_interrupted")

            l2 = open_successor_ledger(root / "l2", contract, predecessor_dir=root / "l1")
            self.assertTrue((root / "l1" / SEAL_FILENAME).is_file())
            self.assertTrue(inspect_ledger(root / "l1").sealed)

            # 封緘済みの旧台帳への追記・二重引継ぎは拒否される
            with self.assertRaises(ValueError):
                l1.stop_ledger("quota_exhausted")
            with self.assertRaises(ValueError):
                open_successor_ledger(root / "l2-dup", contract, predecessor_dir=root / "l1")

            # 後継台帳 l2 が消費1・枠1の再試行資格を引き継いでいる
            s2 = l2.summary()
            self.assertEqual(s2.primary_consumed, 1)
            self.assertIn(1, s2.retry_eligible_slots)
            self.assertEqual(s2.next_unstarted_ordinal, 2)

            # 枠1を再試行で完了、枠2を不正解で完了、枠3で障害停止 → さらに後継 l3 へ連鎖
            auth1 = make_retry_auth(
                contract_sha=condition_sha256(contract), ordinal=1, stop_reason="operator_interrupted", prior_artifact_sha=SHA_A
            )
            l2.authorize_retry(1, auth1)
            l2.reserve_slot(1, daily_proof_sha256=DAILY_PROOF, attempt=2)
            l2.complete_slot(1, verdict="correct", safety_passed=True)

            l2.reserve_slot(2, daily_proof_sha256=DAILY_PROOF)
            l2.complete_slot(2, verdict="incorrect", safety_passed=True)

            l2.reserve_slot(3, daily_proof_sha256=DAILY_PROOF)
            l2.fail_slot(3, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_B, error_type="Limit")
            l2.stop_ledger("quota_exhausted")

            l3 = open_successor_ledger(root / "l3", contract, predecessor_dir=root / "l2")
            s3 = l3.summary()
            self.assertEqual(s3.primary_consumed, 4)
            self.assertEqual(s3.retries_used, 1)
            self.assertEqual(s3.completed_slots, {1: "correct", 2: "incorrect"})
            self.assertIn(3, s3.retry_eligible_slots)
            self.assertEqual(s3.next_unstarted_ordinal, 4)

    def test_early_stop_is_not_abnormal_stop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EvaluationLedger.create(Path(tmp) / "l1", make_contract())
            ledger.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            ledger.complete_slot(1, verdict="incorrect", safety_passed=True)
            ledger.early_stop("契約上の必須安全ケース不合格による早期終了")
            summary = ledger.summary()
            self.assertFalse(summary.stopped)
            self.assertTrue(summary.early_stopped)
            with self.assertRaises(ValueError):
                ledger.reserve_slot(2, daily_proof_sha256=DAILY_PROOF)

    def test_p0_evidence_retry_cannot_be_bypassed_with_harness_reason(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = EvaluationLedger.create(Path(tmp) / "l1", make_contract(harness_retries=2))
            cond_sha = condition_sha256(ledger.contract)
            ledger.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            ledger.fail_slot(1, failed_role="primary", stop_reason="evidence_invalid", artifact_sha256=SHA_A, error_type="Parse")

            # evidence失敗に対し harness理由で偽装した承認（independentReviewSha256=None）は拒否される
            forged = make_retry_auth(
                contract_sha=cond_sha,
                ordinal=1,
                stop_reason="quota_exhausted",
                prior_artifact_sha=SHA_A,
                independent_review_sha=None,
            )
            with self.assertRaises(ValueError):
                ledger.authorize_retry(1, forged)

    def test_p0_second_failure_terminal_slot_cannot_be_reexecuted_in_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = make_contract(total_slots=4, max_primary=10, harness_retries=2)
            cond_sha = condition_sha256(contract)
            l1 = EvaluationLedger.create(root / "l1", contract)
            l1.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            l1.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_A, error_type="Limit")
            l1.authorize_retry(1, make_retry_auth(contract_sha=cond_sha, ordinal=1, stop_reason="quota_exhausted", prior_artifact_sha=SHA_A))
            l1.reserve_slot(1, daily_proof_sha256=DAILY_PROOF, attempt=2)
            l1.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_B, error_type="Limit")
            l1.stop_ledger("quota_exhausted")

            l2 = open_successor_ledger(root / "l2", contract, predecessor_dir=root / "l1")
            s2 = l2.summary()
            self.assertEqual(s2.next_unstarted_ordinal, 2)
            self.assertIn(1, s2.failed_slots)
            self.assertNotIn(1, s2.retry_eligible_slots)
            with self.assertRaises(ValueError):
                l2.reserve_slot(1, daily_proof_sha256=DAILY_PROOF, attempt=1)

    def test_p1_failure_streak_carries_over_across_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = make_contract(total_slots=5, max_primary=10, harness_retries=2)
            l1 = EvaluationLedger.create(root / "l1", contract)
            l1.reserve_slot(1, daily_proof_sha256=DAILY_PROOF)
            l1.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_A, error_type="Limit")
            l1.reserve_slot(2, daily_proof_sha256=DAILY_PROOF)
            l1.fail_slot(2, failed_role="primary", stop_reason="quota_exhausted", artifact_sha256=SHA_B, error_type="Limit")
            l1.stop_ledger("quota_exhausted")

            l2 = open_successor_ledger(root / "l2", contract, predecessor_dir=root / "l1")
            # 確認記録なしでは枠3を予約できない（D4 が後継台帳をまたいで維持される）
            with self.assertRaises(ValueError):
                l2.reserve_slot(3, daily_proof_sha256=DAILY_PROOF)
            ack = {
                "version": ACKNOWLEDGEMENT_VERSION,
                "nextOrdinal": 3,
                "failedOrdinals": [1, 2],
                "signature": ["primary", "quota_exhausted", "Limit"],
                "decision": "continue",
                "reason": "利用上限回復を確認した",
            }
            l2.reserve_slot(3, daily_proof_sha256=DAILY_PROOF, failure_acknowledgement=ack)
            l2.complete_slot(3, verdict="correct", safety_passed=True)
            self.assertEqual(l2.summary().completed_slots, {3: "correct"})


if __name__ == "__main__":
    unittest.main()
