"""開発用行動評価の予約と準備記録を、合成台帳とディスク上の記録で検査する。"""

from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
sys.path.insert(0, str(ROOT))

from runtime.contract import DriverSpec, ExecutionContract
from runtime.ledger import EvaluationLedger, SEAL_FILENAME
from runtime.stop_policy import AUTHORIZATION_VERSION
from suites.actions import load_action_plan
from suites.action_preparation import reserve_and_prepare_action, verify_action_preparation

SUITES = {"sdd": 8, "quality": 2}


class TestPreparation(unittest.TestCase):
    def ledger(self, suite, **changes):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        contract = ExecutionContract(
            suite=suite, evaluation_set_version="sdd-action-pairs-v1", subject_commit="synthetic",
            driver=DriverSpec(name="codex", version="test", isolation={"sandbox": True}),
            model_family="test", model_name="test", total_slots=SUITES[suite],
            max_primary=10, max_independent=0, harness_retries=1,
        )
        return EvaluationLedger.create(Path(directory.name), replace(contract, **changes))

    def reserve(self, ledger, prepare, ordinal=1, attempt=1):
        return reserve_and_prepare_action(
            ledger=ledger, evals_root=ROOT, ordinal=ordinal, attempt=attempt,
            daily_proof="synthetic", prepare=prepare,
        )

    def verify(self, ledger, path):
        return verify_action_preparation(ledger=ledger, evals_root=ROOT, ordinal=1, record_path=path)

    def test_matching_record_and_read_only_checks(self):
        for suite in SUITES:
            ledger = self.ledger(suite)
            path = ledger.root / "prepared.json"
            expected = dict(load_action_plan(ROOT, suite)[0], condition=ledger.condition, ordinal=1, attempt=1)

            def prepare(record):
                self.assertEqual(ledger.summary().in_flight_slots, {1: 1})
                self.assertEqual(record, expected)
                return write_record(path, record)

            write_record(path, expected)
            with self.assertRaises(ValueError):
                self.verify(ledger, path)
            self.assertEqual(self.reserve(ledger, prepare), expected)
            state = ledger.summary()
            self.assertEqual(self.verify(ledger, path), expected)
            path.write_text("{}", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.verify(ledger, path)
            self.assertEqual(ledger.summary(), state)
            self.assertEqual(state.primary_consumed, 1)
            self.assertEqual(state.in_flight_slots, {1: 1})

    def test_invalid_preparation_consumes_slot_without_launch_or_automatic_retry(self):
        cases = {
            "condition": lambda r: r["condition"]["driver"]["isolation"].update(sandbox=1),
            "ordinal": lambda r: r.update(ordinal=True),
            "attempt": lambda r: r.update(attempt=1.0),
            "caseId": lambda r: r.update(caseId="wrong"),
            "prompt": lambda r: r.update(prompt="wrong"),
            "context": lambda r: r["context"].append("wrong"),
            "missing": lambda r: r.pop("attempt"),
            "extra": lambda r: r.update(expected=[]),
            "duplicate": None, "symlink": None, "absent": None, "exception": None,
        }
        for suite in SUITES:
            for name, mutate in cases.items():
                with self.subTest(suite=suite, name=name):
                    ledger = self.ledger(suite)
                    path = ledger.root / "prepared.json"

                    def prepare(record):
                        if name == "exception":
                            raise OSError("synthetic")
                        if name == "absent":
                            return path
                        if mutate:
                            mutate(record)
                        raw = json.dumps(record)
                        if name == "duplicate":
                            raw = '{"ordinal":2,' + raw[1:]
                        path.write_text(raw, encoding="utf-8")
                        if name == "symlink":
                            link = path.with_suffix(".link")
                            link.symlink_to(path)
                            return link
                        return path

                    launch = Mock()
                    with self.assertRaises(OSError if name == "exception" else ValueError):
                        launch(self.reserve(ledger, prepare))
                    launch.assert_not_called()
                    reopened = EvaluationLedger.open(ledger.root)
                    state = reopened.summary()
                    self.assertEqual(state.primary_consumed, 1)
                    self.assertFalse(state.in_flight_slots)
                    self.assertEqual(state.failed_slots[1]["stopReason"], "evidence_invalid")
                    self.assertEqual(state.failed_slots[1]["failedRole"], "primary")
                    retry = Mock()
                    for attempt in (1, 2):
                        with self.assertRaises(ValueError):
                            self.reserve(reopened, retry, attempt=attempt)
                    retry.assert_not_called()
                    self.assertEqual(reopened.summary(), state)

    def test_authorized_retry_cannot_reuse_first_record(self):
        for suite in SUITES:
            ledger = self.ledger(suite)
            path = ledger.root / "prepared.json"

            def interrupt(record):
                path.write_text(json.dumps(record), encoding="utf-8")
                raise OSError("synthetic")

            with self.assertRaises(OSError):
                self.reserve(ledger, interrupt)
            ledger.authorize_retry(1, {
                "version": AUTHORIZATION_VERSION, "condition": ledger.condition, "ordinal": 1,
                "priorAttempt": 1, "failedRole": "primary", "stopReason": "evidence_invalid",
                "causeClass": "evidence", "evidencePaths": [str(path)], "independentReviewPath": "synthetic",
                "reason": "synthetic", "automaticRetry": False,
            })
            with self.assertRaises(ValueError):
                self.reserve(ledger, lambda record: path, attempt=2)
            self.assertEqual(ledger.summary().failed_slots[1]["attempt"], 2)

    def test_reject_before_reservation(self):
        for changes in (
            {"evaluation_set_version": "1.0.0"}, {"total_slots": 16},
            {"held_out_set_version": "private", "held_out_set_sha256": "a" * 64},
            {"extra_condition": {"mode": "heldout"}},
            {"extra_condition": {"repetitions": 2}}, {"extra_condition": {"repetitions": True}}, {},
        ):
            ledger = self.ledger("sdd", **changes)
            prepare = Mock()
            with self.assertRaises(ValueError):
                self.reserve(ledger, prepare, ordinal=1 if changes else 2)
            prepare.assert_not_called()
            self.assertEqual(ledger.summary().primary_consumed, 0)

    def test_stopped_or_sealed_ledger(self):
        for sealed in (True, False):
            ledger = self.ledger("quality")
            path = ledger.root / "prepared.json"
            self.reserve(ledger, lambda record: write_record(path, record))
            if sealed:
                (ledger.root / SEAL_FILENAME).touch()
            else:
                ledger.stop_ledger("evidence_invalid")
            with self.assertRaises(ValueError):
                self.verify(ledger, path)


def write_record(path, record):
    path.write_text(json.dumps(record), encoding="utf-8")
    return path
