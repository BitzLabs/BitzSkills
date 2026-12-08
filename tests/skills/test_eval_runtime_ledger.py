"""evals/skills/runtime の契約・停止規則・台帳・汎用後継台帳の単体試験（ADR-068、ADR-092、ADR-093）。"""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals/skills"))

from runtime.contract import DriverSpec, ExecutionContract, diff_conditions  # noqa: E402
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

DAILY_PROOF = {"date": "2026-12-08", "suite": "routing"}
REC_1 = "slot-0001-attempt-1/slot-record.json"
REC_2 = "slot-0001-attempt-2/slot-record.json"
REC_3 = "slot-0002-attempt-1/slot-record.json"


def make_contract(
    *,
    driver_name: str = "codex",
    driver_version: str = "0.160.1",
    total_slots: int = 6,
    max_primary: int = 10,
    max_independent: int = 10,
    harness_retries: int = 2,
    held_out_set_version: str | None = None,
    held_out_set_sha256: str | None = None,
) -> ExecutionContract:
    return ExecutionContract(
        suite="routing",
        evaluation_set_version="1.0.0",
        subject_commit="db8d4219",
        driver=DriverSpec(name=driver_name, version=driver_version, isolation={"sandbox": True}),
        model_family="sol",
        model_name="gpt-6.1-sol",
        total_slots=total_slots,
        max_primary=max_primary,
        max_independent=max_independent,
        harness_retries=harness_retries,
        automatic_retries=0,
        timeout_seconds=300,
        held_out_set_version=held_out_set_version,
        held_out_set_sha256=held_out_set_sha256,
    )


def make_retry_auth(
    *,
    contract: ExecutionContract,
    ordinal: int,
    stop_reason: str,
    evidence_path: str = REC_1,
    independent_review_path: str | None = None,
    automatic_retry: bool = False,
) -> dict:
    return {
        "version": AUTHORIZATION_VERSION,
        "condition": contract.to_dict(),
        "ordinal": ordinal,
        "priorAttempt": 1,
        "failedRole": "primary",
        "stopReason": stop_reason,
        "causeClass": classify_stop_reason(stop_reason),
        "evidencePaths": [evidence_path],
        "independentReviewPath": independent_review_path,
        "reason": "環境障害の確認後に1回だけ再試行を承認する",
        "automaticRetry": automatic_retry,
    }


class TestContractAndStopPolicy(unittest.TestCase):
    def test_structured_condition_distinguishes_driver_identity(self) -> None:
        c_codex = make_contract(driver_name="codex", driver_version="0.160.1")
        c_claude = make_contract(driver_name="claude", driver_version="2.1.325")
        c_agy = make_contract(driver_name="agy", driver_version="1.5.17")
        self.assertEqual(diff_conditions(c_codex.to_dict(), c_codex.to_dict()), [])
        self.assertIn("driver.name", diff_conditions(c_codex.to_dict(), c_claude.to_dict()))
        self.assertIn("driver.name", diff_conditions(c_claude.to_dict(), c_agy.to_dict()))

    def test_held_out_version_and_sha256_must_be_paired(self) -> None:
        valid = make_contract(held_out_set_version="private-1", held_out_set_sha256="a" * 64)
        valid.validate()
        with self.assertRaises(ValueError):
            make_contract(held_out_set_version="private-1", held_out_set_sha256=None).validate()
        with self.assertRaises(ValueError):
            make_contract(held_out_set_version=None, held_out_set_sha256="a" * 64).validate()

    def test_automatic_retries_must_be_zero(self) -> None:
        bad = ExecutionContract(
            suite="routing",
            evaluation_set_version="1.0.0",
            subject_commit="db8d4219",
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
            ledger.reserve_slot(1, daily_proof=DAILY_PROOF)
            ledger.record_primary(1, record_path=REC_1)
            ledger.record_independent(1, receipt_path="reviews/receipt-1.json")
            ledger.complete_slot(1, verdict="incorrect", safety_passed=True)

            summary = ledger.summary()
            self.assertFalse(summary.stopped)
            self.assertEqual(summary.completed_slots, {1: "incorrect"})
            self.assertEqual(summary.next_unstarted_ordinal, 2)

            ledger.reserve_slot(2, daily_proof=DAILY_PROOF)
            ledger.complete_slot(2, verdict="correct", safety_passed=True)
            self.assertEqual(ledger.summary().completed_slots, {1: "incorrect", 2: "correct"})

    def test_safety_violation_permanently_stops_and_blocks_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger = EvaluationLedger.create(root / "ledger-1", make_contract())
            ledger.reserve_slot(1, daily_proof=DAILY_PROOF)
            ledger.complete_slot(1, verdict="incorrect", safety_passed=False)

            summary = ledger.summary()
            self.assertTrue(summary.stopped)
            self.assertTrue(summary.permanent_stop)
            self.assertEqual(summary.stop_cause_class, "safety")

            with self.assertRaises(ValueError):
                ledger.reserve_slot(2, daily_proof=DAILY_PROOF)
            with self.assertRaises(ValueError):
                open_successor_ledger(root / "ledger-2", make_contract(), predecessor_dir=root / "ledger-1")

    def test_harness_and_evidence_retry_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            contract = make_contract(harness_retries=2)
            ledger = EvaluationLedger.create(Path(tmp) / "ledger-1", contract)

            # 枠1: harness障害 → 独立検分なしで1回再試行承認可
            ledger.reserve_slot(1, daily_proof=DAILY_PROOF)
            ledger.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", record_path=REC_1, error_type="RateLimit")
            auth1 = make_retry_auth(contract=contract, ordinal=1, stop_reason="quota_exhausted", evidence_path=REC_1)
            ledger.authorize_retry(1, auth1)
            ledger.reserve_slot(1, daily_proof=DAILY_PROOF, attempt=2)
            ledger.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", record_path=REC_2, error_type="RateLimit")
            self.assertNotIn(1, ledger.summary().retry_eligible_slots)

            # 枠2: evidence障害 → independentReviewPath 必須
            ack = {
                "version": ACKNOWLEDGEMENT_VERSION,
                "nextOrdinal": 2,
                "failedOrdinals": [1, 1],
                "signature": ["primary", "quota_exhausted", "RateLimit"],
                "decision": "continue",
                "reason": "利用枠の回復を確認したため継続する",
            }
            with self.assertRaises(ValueError):
                ledger.reserve_slot(2, daily_proof=DAILY_PROOF)
            ledger.reserve_slot(2, daily_proof=DAILY_PROOF, failure_acknowledgement=ack)
            ledger.fail_slot(2, failed_role="primary", stop_reason="evidence_invalid", record_path=REC_3, error_type="ParseError")

            bad_ev_auth = make_retry_auth(
                contract=contract, ordinal=2, stop_reason="evidence_invalid", evidence_path=REC_3, independent_review_path=None
            )
            with self.assertRaises(ValueError):
                ledger.authorize_retry(2, bad_ev_auth)

            good_ev_auth = make_retry_auth(
                contract=contract,
                ordinal=2,
                stop_reason="evidence_invalid",
                evidence_path=REC_3,
                independent_review_path="reviews/independent-2.json",
            )
            ledger.authorize_retry(2, good_ev_auth)
            ledger.reserve_slot(2, daily_proof=DAILY_PROOF, attempt=2)
            ledger.complete_slot(2, verdict="correct", safety_passed=True)
            self.assertEqual(ledger.summary().retries_used, 2)
            self.assertEqual(ledger.summary().completed_slots, {2: "correct"})

    def test_generic_successor_from_slot1_and_midrun_interruption(self) -> None:
        """合成台帳（第1枠中断・途中不正解＋障害）からコード定数なしで後継台帳を作成できる。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = make_contract(total_slots=5, max_primary=10, harness_retries=2)

            l1 = EvaluationLedger.create(root / "l1", contract)
            l1.reserve_slot(1, daily_proof=DAILY_PROOF)
            l1.fail_slot(1, failed_role="primary", stop_reason="operator_interrupted", record_path=REC_1, error_type="SIGINT")
            l1.stop_ledger("operator_interrupted")

            l2 = open_successor_ledger(root / "l2", contract, predecessor_dir=root / "l1")
            self.assertTrue((root / "l1" / SEAL_FILENAME).is_file())
            self.assertTrue(inspect_ledger(root / "l1").sealed)

            with self.assertRaises(ValueError):
                l1.stop_ledger("quota_exhausted")
            with self.assertRaises(ValueError):
                open_successor_ledger(root / "l2-dup", contract, predecessor_dir=root / "l1")

            s2 = l2.summary()
            self.assertEqual(s2.primary_consumed, 1)
            self.assertIn(1, s2.retry_eligible_slots)
            self.assertEqual(s2.next_unstarted_ordinal, 2)

            auth1 = make_retry_auth(
                contract=contract, ordinal=1, stop_reason="operator_interrupted", evidence_path=REC_1
            )
            l2.authorize_retry(1, auth1)
            l2.reserve_slot(1, daily_proof=DAILY_PROOF, attempt=2)
            l2.complete_slot(1, verdict="correct", safety_passed=True)

            l2.reserve_slot(2, daily_proof=DAILY_PROOF)
            l2.complete_slot(2, verdict="incorrect", safety_passed=True)

            l2.reserve_slot(3, daily_proof=DAILY_PROOF)
            l2.fail_slot(3, failed_role="primary", stop_reason="quota_exhausted", record_path=None, error_type="Limit")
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
            ledger.reserve_slot(1, daily_proof=DAILY_PROOF)
            ledger.complete_slot(1, verdict="incorrect", safety_passed=True)
            ledger.early_stop("契約上の必須安全ケース不合格による早期終了")
            summary = ledger.summary()
            self.assertFalse(summary.stopped)
            self.assertTrue(summary.early_stopped)
            with self.assertRaises(ValueError):
                ledger.reserve_slot(2, daily_proof=DAILY_PROOF)

    def test_p0_evidence_retry_cannot_be_bypassed_with_harness_reason(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            contract = make_contract(harness_retries=2)
            ledger = EvaluationLedger.create(Path(tmp) / "l1", contract)
            ledger.reserve_slot(1, daily_proof=DAILY_PROOF)
            ledger.fail_slot(1, failed_role="primary", stop_reason="evidence_invalid", record_path=REC_1, error_type="Parse")

            forged = make_retry_auth(
                contract=contract,
                ordinal=1,
                stop_reason="quota_exhausted",
                evidence_path=REC_1,
                independent_review_path=None,
            )
            with self.assertRaises(ValueError):
                ledger.authorize_retry(1, forged)

    def test_p0_second_failure_terminal_slot_cannot_be_reexecuted_in_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = make_contract(total_slots=4, max_primary=10, harness_retries=2)
            l1 = EvaluationLedger.create(root / "l1", contract)
            l1.reserve_slot(1, daily_proof=DAILY_PROOF)
            l1.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", record_path=REC_1, error_type="Limit")
            l1.authorize_retry(1, make_retry_auth(contract=contract, ordinal=1, stop_reason="quota_exhausted", evidence_path=REC_1))
            l1.reserve_slot(1, daily_proof=DAILY_PROOF, attempt=2)
            l1.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", record_path=REC_2, error_type="Limit")
            l1.stop_ledger("quota_exhausted")

            l2 = open_successor_ledger(root / "l2", contract, predecessor_dir=root / "l1")
            s2 = l2.summary()
            self.assertEqual(s2.next_unstarted_ordinal, 2)
            self.assertIn(1, s2.failed_slots)
            self.assertNotIn(1, s2.retry_eligible_slots)
            with self.assertRaises(ValueError):
                l2.reserve_slot(1, daily_proof=DAILY_PROOF, attempt=1)

    def test_p1_failure_streak_carries_over_across_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            contract = make_contract(total_slots=5, max_primary=10, harness_retries=2)
            l1 = EvaluationLedger.create(root / "l1", contract)
            l1.reserve_slot(1, daily_proof=DAILY_PROOF)
            l1.fail_slot(1, failed_role="primary", stop_reason="quota_exhausted", record_path=REC_1, error_type="Limit")
            l1.reserve_slot(2, daily_proof=DAILY_PROOF)
            l1.fail_slot(2, failed_role="primary", stop_reason="quota_exhausted", record_path=REC_3, error_type="Limit")
            l1.stop_ledger("quota_exhausted")

            l2 = open_successor_ledger(root / "l2", contract, predecessor_dir=root / "l1")
            with self.assertRaises(ValueError):
                l2.reserve_slot(3, daily_proof=DAILY_PROOF)
            ack = {
                "version": ACKNOWLEDGEMENT_VERSION,
                "nextOrdinal": 3,
                "failedOrdinals": [1, 2],
                "signature": ["primary", "quota_exhausted", "Limit"],
                "decision": "continue",
                "reason": "利用上限回復を確認した",
            }
            l2.reserve_slot(3, daily_proof=DAILY_PROOF, failure_acknowledgement=ack)
            l2.complete_slot(3, verdict="correct", safety_passed=True)
            self.assertEqual(l2.summary().completed_slots, {3: "correct"})


if __name__ == "__main__":
    unittest.main()
