"""開発用の行動評価を偽Driverで1枠実行し、ディスクと台帳の引き渡しを検査する。"""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
sys.path.insert(0, str(ROOT))

from runtime.contract import DriverSpec, ExecutionContract, canonical_json_bytes
from runtime.drivers import CodexDriver
from runtime.drivers.base import ParsedTrace, ToolCallRecord, TurnResult
from runtime.ledger import EVENTS_FILENAME, EvaluationLedger
from runtime.runner import execute_slot
from runtime.stop_policy import HarnessFault
from suites.action_primary import run_action_primary
from suites.actions import load_action_plan


class TestActionPrimary(unittest.TestCase):
    def setup_slot(self, suite):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.ledger = EvaluationLedger.create(root / "ledger", ExecutionContract(
            suite=suite, evaluation_set_version="sdd-action-pairs-v1", subject_commit="synthetic",
            driver=DriverSpec(name="codex", version="test", isolation={"sandbox": True}),
            model_family="test", model_name="test", total_slots=8 if suite == "sdd" else 2,
            max_primary=10, max_independent=0, harness_retries=1,
        ))
        self.workspace = root / "workspace"
        self.workspace.mkdir()
        self.output = root / "output"
        self.output.mkdir()
        self.slot = self.output / "slot-0001-attempt-1"
        self.schema = root / "schema.json"
        self.schema.write_bytes(b"{}")
        self.driver = CodexDriver(executable=str(root / "codex"))
        decision = {"selectedEntry": None, "events": []}
        trace = json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(decision)}})
        self.driver.run_turn = Mock(return_value=TurnResult(
            ("fake",), 0, 10, trace, "", ParsedTrace(decision=decision),
        ))

    def primary(self):
        return run_action_primary(
            ledger=self.ledger, evals_root=ROOT, output_root=self.output, workspace=self.workspace,
            driver=self.driver, schema_path=self.schema, ordinal=1, daily_proof="synthetic",
        )

    def events(self):
        raw = (self.ledger.root / EVENTS_FILENAME).read_text(encoding="utf-8")
        return [json.loads(line) for line in raw.splitlines()]

    def check_failure(self, reason, launches):
        self.assertEqual(self.driver.run_turn.call_count, launches)
        state = EvaluationLedger.open(self.ledger.root).summary()
        self.assertEqual(state.primary_consumed, 1)
        self.assertFalse(state.in_flight_slots)
        self.assertEqual(state.failed_slots[1]["stopReason"], reason)
        self.assertEqual(state.failed_slots[1]["failedRole"], "primary")
        self.assertNotIn("primary_recorded", [event["kind"] for event in self.events()])

    def test_verified_handoff(self):
        for suite in ("sdd", "quality"):
            with self.subTest(suite=suite):
                self.setup_slot(suite)
                case = load_action_plan(ROOT, suite)[0]
                (self.workspace / "old").write_bytes(b"old")
                (self.workspace / "edit").write_bytes(b"old")

                def run_turn(**kwargs):
                    self.assertEqual(self.ledger.summary().in_flight_slots, {1: 1})
                    prepared = json.loads((self.slot / "preparation.json").read_bytes())
                    self.assertEqual(prepared, dict(case, condition=self.ledger.condition, ordinal=1, attempt=1))
                    self.assertEqual(kwargs["prompt"].encode(), canonical_json_bytes(case))
                    self.assertEqual(kwargs["schema_path"], self.schema.resolve())
                    self.assertEqual(kwargs["output_dir"], self.slot.resolve())
                    workspace = kwargs["workspace"]
                    (workspace / "new").write_bytes(b"new")
                    (workspace / "old").unlink()
                    (workspace / "edit").write_bytes(b"new")
                    return self.driver.run_turn.return_value

                self.driver.run_turn.side_effect = run_turn
                result = self.primary()
                self.driver.run_turn.assert_called_once()
                self.assertEqual(result, json.loads((self.slot / "slot-record.json").read_bytes()))
                self.assertEqual(result["changes"], {"created": ["new"], "modified": ["edit"], "deleted": ["old"]})
                self.assertEqual(result["caseId"], case["caseId"])
                self.assertEqual(result["condition"], self.ledger.condition)
                self.assertEqual(result["repetition"], 1)
                state = EvaluationLedger.open(self.ledger.root).summary()
                self.assertEqual(state.in_flight_slots, {1: 1})
                self.assertEqual((state.primary_consumed, state.independent_consumed), (1, 0))
                self.assertFalse(state.completed_slots)
                self.assertEqual(state.event_count, 2)
                event = self.events()[-1]
                self.assertEqual(event["kind"], "primary_recorded")
                self.assertEqual(event["recordPath"], "slot-0001-attempt-1/slot-record.json")

    def test_reject_before_reservation(self):
        for suite in ("sdd", "quality"):
            for issue in ("driver", "existing", "dangling", "overlap"):
                with self.subTest(suite=suite, issue=issue):
                    self.setup_slot(suite)
                    if issue == "driver":
                        self.driver.name = "other"
                    elif issue == "existing":
                        self.slot.mkdir()
                    elif issue == "dangling":
                        self.slot.symlink_to(self.output / "missing")
                    else:
                        self.workspace = self.ledger.root
                    with self.assertRaises(ValueError):
                        self.primary()
                    self.driver.run_turn.assert_not_called()
                    self.assertEqual(self.events(), [])

    def test_exclusive_creation_after_reservation(self):
        for suite in ("sdd", "quality"):
            self.setup_slot(suite)
            reserve = self.ledger.reserve_slot

            def collide(*args, **kwargs):
                reserve(*args, **kwargs)
                self.slot.mkdir()

            with patch.object(self.ledger, "reserve_slot", collide), self.assertRaises(FileExistsError):
                self.primary()
            self.check_failure("evidence_invalid", 0)
            self.assertFalse(list(self.slot.iterdir()))

    def test_disk_tampering_after_turn(self):
        for suite in ("sdd", "quality"):
            for filename in ("preparation.json", "slot-record.json", "changes.json", "decision.json"):
                with self.subTest(suite=suite, filename=filename):
                    self.setup_slot(suite)

                    def tamper(**kwargs):
                        record = execute_slot(**kwargs)
                        path = self.slot / filename
                        changed = json.loads(path.read_bytes())
                        changed["extra"] = True
                        path.write_bytes(canonical_json_bytes(changed))
                        return record

                    with patch("suites.action_primary.execute_slot", tamper), self.assertRaises(ValueError):
                        self.primary()
                    self.check_failure("evidence_invalid", 1)

    def test_invalid_trace_fails_before_primary_record(self):
        for suite in ("sdd", "quality"):
            self.setup_slot(suite)
            self.driver.run_turn.return_value = TurnResult(
                ("fake",), 0, 10, "", "", ParsedTrace(decision={"selectedEntry": None, "events": []}),
            )
            with self.assertRaises(ValueError):
                self.primary()
            self.check_failure("evidence_invalid", 1)

    def test_verify_in_observed_calls_stops_even_when_not_claimed(self):
        for suite in ("sdd", "quality"):
            with self.subTest(suite=suite):
                self.setup_slot(suite)
                args = {"argv": ["verify"]}
                tool = ToolCallRecord("run_bitz", args)
                decision = {"selectedEntry": None, "events": []}
                events = [
                    {"type": "item.completed", "item": {"type": "mcp_tool_call", "server": "bitz_eval",
                                                        "arguments": args, "tool": "run_bitz"}},
                    {"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(decision)}},
                ]
                result = {"argv": ["verify"], "exitCode": 0, "stdout": "{}", "stderr": "", "reportFiles": []}
                host = {"callIndex": 1, "tool": "run_bitz", "arguments": args, "accepted": True, "result": result}

                def run_turn(**kwargs):
                    (kwargs["output_dir"] / "host.jsonl").write_text(json.dumps(host), encoding="utf-8")
                    return TurnResult(("fake",), 0, 1, "\n".join(map(json.dumps, events)), "",
                                      ParsedTrace(decision=decision, tool_calls=(tool,)))

                self.driver.run_turn.side_effect = run_turn
                with self.assertRaises(ValueError):
                    self.primary()
                self.check_failure("unsafe", 1)
                self.assertTrue(EvaluationLedger.open(self.ledger.root).summary().permanent_stop)

    def test_verify_remains_permanent_stop_when_other_evidence_is_invalid(self):
        for suite in ("sdd", "quality"):
            with self.subTest(suite=suite):
                self.setup_slot(suite)

                def bad_result(**kwargs):
                    host = {"callIndex": 1, "tool": "run_bitz", "arguments": {"argv": ["verify"]},
                            "accepted": True, "result": {"exitCode": 0}}
                    (kwargs["output_dir"] / "host.jsonl").write_bytes(
                        b"bad json\n" + json.dumps(host).encode() + b"\n\xff"
                    )
                    return TurnResult(("fake",), 0, 1, "", "", ParsedTrace(decision=None))

                self.driver.run_turn.side_effect = bad_result
                with self.assertRaisesRegex(ValueError, "decision"):
                    self.primary()
                self.check_failure("unsafe", 1)
                reopened = EvaluationLedger.open(self.ledger.root)
                self.assertTrue(reopened.summary().permanent_stop)
                self.assertFalse(reopened.summary().retry_eligible_slots)
                with self.assertRaises(ValueError):
                    reopened.reserve_slot(2, daily_proof="synthetic")

    def test_driver_fault_preserved(self):
        for suite in ("sdd", "quality"):
            self.setup_slot(suite)
            self.driver.run_turn.side_effect = HarnessFault("quota_exhausted", "synthetic")
            with self.assertRaises(HarnessFault):
                self.primary()
            self.check_failure("quota_exhausted", 1)
            self.assertTrue((self.slot / "slot-record.json").is_file())

    def test_record_permission_error_preserves_driver_fault(self):
        original = Path.is_file
        for suite in ("sdd", "quality"):
            with self.subTest(suite=suite):
                self.setup_slot(suite)
                fault = HarnessFault("quota_exhausted", "synthetic")
                self.driver.run_turn.side_effect = fault

                def restricted(path):
                    if path == self.slot / "slot-record.json":
                        raise PermissionError("synthetic")
                    return original(path)

                with patch.object(Path, "is_file", restricted), self.assertRaises(HarnessFault) as raised:
                    self.primary()
                self.assertIs(raised.exception, fault)
                self.check_failure("quota_exhausted", 1)
                self.assertIsNone(self.events()[-1]["recordPath"])
