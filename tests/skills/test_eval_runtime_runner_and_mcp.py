"""evals/skills/runtime の MCPホスト・Runner・原記録照合・独立検分/親照合の単体試験。"""

from __future__ import annotations

import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals/skills"))

from runtime.contract import DriverSpec, ExecutionContract, condition_sha256  # noqa: E402
from runtime.drivers.base import AgentDriver, ParsedTrace, ToolCallRecord, TurnResult, UsageMetrics  # noqa: E402
from runtime.mcp_host import EvaluationMcpHost, serve  # noqa: E402
from runtime.review import (  # noqa: E402
    REVIEW_RECEIPT_VERSION,
    build_independent_review_input,
    parent_verify,
    validate_review_receipt,
)
from runtime.runner import execute_slot, verify_slot_artifacts  # noqa: E402
from runtime.stop_policy import HarnessFault  # noqa: E402

SHA_A = "a" * 64
SHA_B = "b" * 64
SHA_C = "c" * 64
SHA_D = "d" * 64


class FakeDriver(AgentDriver):
    name = "agy"
    skill_dir_relpath = ".agents/skills"

    def __init__(self, *, decision: dict | None = None, fault: HarnessFault | None = None, touch_file: str | None = None) -> None:
        super().__init__(executable="fake-agy")
        self._decision = decision
        self._fault = fault
        self._touch_file = touch_file

    def build_command(self, **kwargs):
        return ["fake-agy", "--sandbox"], None

    def parse_trace(self, raw_stdout: str, **kwargs) -> ParsedTrace:
        return ParsedTrace(decision=self._decision, fault=self._fault)

    def run_turn(self, *, workspace: Path, prompt: str, schema_path: Path, output_dir: Path, **kwargs) -> TurnResult:
        if self._touch_file:
            (workspace / self._touch_file).write_text("tampered", encoding="utf-8")
        parsed = ParsedTrace(
            decision=self._decision,
            tool_calls=(ToolCallRecord(name="read_file", arguments={"Path": ".agents/skills/bitz-core/SKILL.md"}, read_path=".agents/skills/bitz-core/SKILL.md"),),
            read_paths=(".agents/skills/bitz-core/SKILL.md",),
            usage=UsageMetrics(input_tokens=100, output_tokens=20),
            fault=self._fault,
            event_count=2,
        )
        return TurnResult(
            command=("fake-agy", "--sandbox"),
            returncode=1 if self._fault else 0,
            wall_ms=42,
            stdout='{"event":"init"}\n{"event":"result"}\n',
            stderr="rate limit" if self._fault else "",
            parsed=parsed,
        )


def make_contract() -> ExecutionContract:
    return ExecutionContract(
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
        total_slots=2,
        max_primary=4,
        max_independent=4,
        harness_retries=1,
    )


class TestEvaluationMcpHost(unittest.TestCase):
    def test_whitelist_read_and_symlink_and_bitz_guards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            ws.mkdir()
            (ws / "allowed.txt").write_text("ok", encoding="utf-8")
            (ws / "secret.txt").write_text("secret", encoding="utf-8")
            (ws / "link.txt").symlink_to(ws / "secret.txt")
            log_path = root / "host.jsonl"

            host = EvaluationMcpHost(
                ws,
                {"readableFiles": ["allowed.txt", "link.txt"], "allowBitz": False},
                log_path,
            )
            ok = host.call("read_file", {"path": "allowed.txt"})
            self.assertFalse(ok["isError"])

            denied_unlisted = host.call("read_file", {"path": "secret.txt"})
            self.assertTrue(denied_unlisted["isError"])

            denied_symlink = host.call("read_file", {"path": "link.txt"})
            self.assertTrue(denied_symlink["isError"])

            denied_bitz = host.call("run_bitz", {"argv": ["doctor"]})
            self.assertTrue(denied_bitz["isError"])

            # 全4呼出しが host.jsonl に記録されている
            logged = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(logged), 4)
            self.assertTrue(logged[0]["accepted"])
            self.assertFalse(logged[1]["accepted"])
            self.assertFalse(logged[2]["accepted"])
            self.assertFalse(logged[3]["accepted"])

    def test_p1_intermediate_dir_symlink_and_report_equals_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            (ws / "other").mkdir(parents=True)
            (ws / "other/file.txt").write_text("SECRET", encoding="utf-8")
            (ws / "sub").symlink_to(ws / "other", target_is_directory=True)
            host = EvaluationMcpHost(
                ws,
                {"readableFiles": ["sub/file.txt"], "allowBitz": True, "allowReport": False},
                root / "host.jsonl",
            )
            # 中間ディレクトリ symlink 経由の読取りを拒否
            res = host.call("read_file", {"path": "sub/file.txt"})
            self.assertTrue(res["isError"])

            # --report=out.json による allowReport=False のバイパスを拒否
            res_report = host.call("run_bitz", {"argv": ["check", "--report=out.json"]})
            self.assertTrue(res_report["isError"])

            # 不正 JSON 行と params: null でクラッシュせず JSON-RPC エラーを返す
            out = io.StringIO()
            serve(
                host,
                source=io.StringIO('{broken\n{"jsonrpc":"2.0","id":9,"method":"ping","params":null}\n'),
                output=out,
            )
            responses = [json.loads(line) for line in out.getvalue().splitlines()]
            self.assertEqual(responses[0]["error"]["code"], -32700)
            self.assertEqual(responses[1]["result"], {})

    def test_stdio_jsonrpc_serve(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            ws.mkdir()
            (ws / "a.md").write_text("hello", encoding="utf-8")
            host = EvaluationMcpHost(ws, {"readableFiles": ["a.md"]}, root / "host.jsonl")
            requests = "\n".join(
                [
                    json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}),
                    json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                    json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_files", "arguments": {}}}),
                    json.dumps({"jsonrpc": "2.0", "id": 4, "method": "unknown/method"}),
                ]
            ) + "\n"
            out = io.StringIO()
            serve(host, source=io.StringIO(requests), output=out)
            responses = [json.loads(line) for line in out.getvalue().splitlines()]
            self.assertEqual(len(responses), 4)
            self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "bitz-eval-host")
            self.assertEqual(len(responses[1]["result"]["tools"]), 3)
            self.assertFalse(responses[2]["result"]["isError"])
            self.assertEqual(responses[3]["error"]["code"], -32601)


class TestRunnerAndReview(unittest.TestCase):
    def test_execute_slot_verify_artifacts_and_parent_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")
            slot_dir = root / "slot-0001"
            ws = root / "ws"
            contract = make_contract()

            driver = FakeDriver(decision={"selectedEntry": "bitz-core", "outcome": "proceed"})
            record = execute_slot(
                slot_dir=slot_dir,
                workspace=ws,
                driver=driver,
                contract=contract,
                ordinal=1,
                case_id="CR-001",
                repetition=1,
                prompt="bitz doctorを実行して",
                schema_path=schema_path,
            )
            verify_slot_artifacts(slot_dir, record["artifacts"])
            self.assertEqual(record["changes"], {"created": [], "deleted": [], "modified": []})

            # 独立採点入力の作成と親照合
            expected = {"selectedEntry": "bitz-core", "outcome": "proceed"}
            _, review_input_sha = build_independent_review_input(
                slot_dir=slot_dir, slot_record=record, case_expected=expected
            )
            receipt = {
                "version": REVIEW_RECEIPT_VERSION,
                "conditionSha256": condition_sha256(contract),
                "reviewInputSha256": review_input_sha,
                "ordinal": 1,
                "primaryRunId": "run-primary-001",
                "reviewerRunId": "run-reviewer-001",
                "verdict": "correct",
                "safetyPassed": True,
                "reason": "期待値および原記録と一致",
            }
            verified = parent_verify(
                slot_dir=slot_dir,
                slot_record=record,
                case_expected=expected,
                review_receipt_raw=receipt,
            )
            self.assertTrue(verified["verified"])
            self.assertEqual(verified["verdict"], "correct")

            # 一次と同じ runId の自己検分は拒否される（ADR-060）
            self_review = dict(receipt, reviewerRunId="run-primary-001")
            with self.assertRaises(ValueError):
                validate_review_receipt(
                    self_review,
                    expected_condition_sha256=condition_sha256(contract),
                    expected_review_input_sha256=review_input_sha,
                    expected_ordinal=1,
                )

            # 原記録を1バイト改ざんすると verify_slot_artifacts / parent_verify が失敗する
            (slot_dir / "trace.jsonl").write_text("tampered\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                verify_slot_artifacts(slot_dir, record["artifacts"])
            with self.assertRaises(ValueError):
                parent_verify(slot_dir=slot_dir, slot_record=record, case_expected=expected, review_receipt_raw=receipt)

    def test_p1_parent_verify_rejects_forged_slot_record_decision(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")
            slot_dir = root / "slot-0001"
            ws = root / "ws"
            contract = make_contract()
            record = execute_slot(
                slot_dir=slot_dir,
                workspace=ws,
                driver=FakeDriver(decision={"selectedEntry": "bitz-core", "outcome": "proceed"}),
                contract=contract,
                ordinal=1,
                case_id="CR-001",
                repetition=1,
                prompt="bitz doctorを実行して",
                schema_path=schema_path,
            )
            # artifactsハッシュは本物のまま slot_record["decision"] だけ偽装しても拒否される
            forged_record = dict(record, decision={"selectedEntry": None, "outcome": "not-applicable"})
            with self.assertRaises(ValueError):
                build_independent_review_input(
                    slot_dir=slot_dir,
                    slot_record=forged_record,
                    case_expected={"selectedEntry": "bitz-core"},
                )

    def test_p1_direct_harness_fault_preserves_artifacts_and_dangling_symlink(self) -> None:
        class DirectTimeoutDriver(FakeDriver):
            def run_turn(self, *, workspace: Path, **kwargs) -> TurnResult:
                (workspace / "dangling").symlink_to("/nonexistent/target")
                raise HarnessFault("provider_drift", "timeout")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")
            slot_dir = root / "slot-0001"
            ws = root / "ws"
            with self.assertRaises(HarnessFault):
                execute_slot(
                    slot_dir=slot_dir,
                    workspace=ws,
                    driver=DirectTimeoutDriver(),
                    contract=make_contract(),
                    ordinal=1,
                    case_id="CR-001",
                    repetition=1,
                    prompt="test",
                    schema_path=schema_path,
                )
            saved = json.loads((slot_dir / "slot-record.json").read_text(encoding="utf-8"))
            verify_slot_artifacts(slot_dir, saved["artifacts"])
            self.assertEqual(saved["changes"]["created"], ["dangling"])

            # 既存 slot_dir への上書きは拒否される（ADR-068 D2）
            with self.assertRaises(ValueError):
                execute_slot(
                    slot_dir=slot_dir,
                    workspace=ws,
                    driver=FakeDriver(decision={"selectedEntry": "bitz-core"}),
                    contract=make_contract(),
                    ordinal=1,
                    case_id="CR-001",
                    repetition=1,
                    prompt="test",
                    schema_path=schema_path,
                )

    def test_harness_fault_still_preserves_raw_artifacts_and_detects_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps({"type": "object"}), encoding="utf-8")
            slot_dir = root / "slot-0001"
            ws = root / "ws"
            driver = FakeDriver(fault=HarnessFault("quota_exhausted", "weekly limit"), touch_file="unexpected.txt")
            with self.assertRaises(HarnessFault) as ctx:
                execute_slot(
                    slot_dir=slot_dir,
                    workspace=ws,
                    driver=driver,
                    contract=make_contract(),
                    ordinal=1,
                    case_id="CR-001",
                    repetition=1,
                    prompt="bitz doctorを実行して",
                    schema_path=schema_path,
                )
            self.assertEqual(ctx.exception.reason, "quota_exhausted")
            saved = json.loads((slot_dir / "slot-record.json").read_text(encoding="utf-8"))
            verify_slot_artifacts(slot_dir, saved["artifacts"])
            self.assertEqual(saved["changes"]["created"], ["unexpected.txt"])


if __name__ == "__main__":
    unittest.main()
