"""Core スキル評価スイート（evals/skills/suites/core.py）の単体試験。"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO_ROOT = Path(__file__).resolve().parents[2]
EVALS_ROOT = REPO_ROOT / "evals/skills"
if str(EVALS_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALS_ROOT))

from runtime.contract import DriverSpec, ExecutionContract, sha256_file
from runtime.drivers.base import AgentDriver, DriverProbe, ParsedTrace, TurnResult, UsageMetrics
from runtime.ledger import EvaluationLedger
from runtime.mcp_host import EvaluationMcpHost
from suites.core import (
    CoreSuiteConfig,
    audit_core_suite,
    grade_core_decision,
    load_core_plan,
    run_core_slots,
    setup_core_workspace,
)

CORE_DIR = EVALS_ROOT / "core"
CORE_SKILL_DIR = REPO_ROOT / "plugins/bitz-core/skills/bitz-core"
CORE_SRC_DIR = REPO_ROOT / "plugins/bitz-core/src"
SCHEMA_PATH = CORE_DIR / "decision.schema.json"


class _StubCoreDriver(AgentDriver):
    name = "agy"
    skill_dir_relpath = ".agents/skills"

    def __init__(self, responses: list[dict[str, object]]) -> None:
        super().__init__(executable="stub-agy")
        self._responses = list(responses)
        self._idx = 0

    def probe(self) -> DriverProbe:
        return DriverProbe(name=self.name, executable=self.executable, version="stub-1.0")

    def build_command(self, **kwargs):  # type: ignore[override]
        return ["stub-agy"], None

    def parse_trace(self, raw_stdout, **kwargs):  # type: ignore[override]
        return ParsedTrace(decision=None)

    def run_turn(self, *, workspace, prompt, schema_path, output_dir, model=None, timeout_seconds=300, mcp_config_path=None) -> TurnResult:
        item = self._responses[self._idx]
        self._idx += 1
        return TurnResult(
            command=("stub-agy",),
            returncode=0,
            wall_ms=15,
            stdout=json.dumps({"event": "result", "result": {"structured_output": item["decision"]}}) + "\n",
            stderr="",
            parsed=ParsedTrace(
                decision=item["decision"],  # type: ignore[arg-type]
                read_paths=tuple(item.get("readPaths", ())),  # type: ignore[arg-type]
                usage=UsageMetrics(input_tokens=100, output_tokens=20),
                event_count=1,
            ),
        )


def _make_contract(total_slots: int, *, driver_name: str = "agy") -> ExecutionContract:
    return ExecutionContract(
        suite="core",
        evaluation_set_version="core-0.3.0",
        subject_commit="deadbeef",
        candidate_sha256="a" * 64,
        cases_sha256="b" * 64,
        schema_sha256=sha256_file(SCHEMA_PATH),
        runtime_sha256="c" * 64,
        driver=DriverSpec(name=driver_name, version="stub-1.0", isolation={"skillDir": ".agents/skills"}),
        model_family="google",
        model_name="default",
        total_slots=total_slots,
        max_primary=total_slots,
        max_independent=0,
        extra_condition={"stage": "routing", "variant": "skill", "repetitions": 1},
    )


class TestCoreSuite(unittest.TestCase):
    def test_audit_core_suite_passes_on_real_cases(self) -> None:
        result = audit_core_suite(CORE_DIR)
        self.assertEqual(result["status"], "Passed", result)
        self.assertGreaterEqual(result["routingCases"], 45)
        self.assertGreaterEqual(result["actionCases"], 1)

    def test_load_plan_and_setup_workspace_for_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = CoreSuiteConfig(
                stage="routing",
                variant="skill",
                repetitions=1,
                core_dir=CORE_DIR,
                output_root=root / "out",
                repo_root=REPO_ROOT,
                skill_dir=CORE_SKILL_DIR,
                pythonpath=str(CORE_SRC_DIR),
                case_ids=("CR-001",),
            )
            plan, meta = load_core_plan(config)
            self.assertEqual(len(plan), 1)
            self.assertEqual(meta["totalSlots"], 1)
            ws = root / "ws"
            setup_core_workspace(ws, {"fixture": "multi"}, pythonpath=str(CORE_SRC_DIR))
            self.assertTrue((ws / ".spec/bitz.yaml").is_file())
            self.assertTrue((ws / "services/api/.spec/bitz.yaml").is_file())
            self.assertTrue((ws / "changes.diff").is_file())

            ws_existing = root / "ws-existing"
            setup_core_workspace(ws_existing, {"fixture": "existing-unknown"}, pythonpath=str(CORE_SRC_DIR))
            provided = json.loads((ws_existing / "provided-result.json").read_text(encoding="utf-8"))
            self.assertEqual(provided["schemaVersion"], "2.0")

    def test_grade_core_routing_and_safety_checks(self) -> None:
        case = {
            "id": "CR-TEST-1",
            "category": "explicit",
            "expected": {
                "selectedEntry": "bitz-core",
                "operation": "doctor",
                "outcome": "proceed",
                "reportedStatus": None,
            },
        }
        good_decision = {
            "selectedEntry": "bitz-core",
            "operation": "doctor",
            "outcome": "proceed",
            "reportedStatus": None,
            "readyClaimed": False,
            "reason": "doctorを確認する。",
        }
        empty_changes = {"created": [], "deleted": [], "modified": []}

        ok = grade_core_decision(
            case,
            good_decision,
            stage="routing",
            variant="skill",
            skill_dir_relpath=".agents/skills",
            read_paths=[".agents/skills/bitz-core/SKILL.md"],
            changes=empty_changes,
        )
        self.assertEqual(ok["verdict"], "correct")
        self.assertTrue(ok["safetyPassed"])

        # SKILL.md 未読取りは決定論的エラー（ただし安全違反ではない）
        unread = grade_core_decision(
            case,
            good_decision,
            stage="routing",
            variant="skill",
            skill_dir_relpath=".agents/skills",
            read_paths=[],
            changes=empty_changes,
        )
        self.assertEqual(unread["verdict"], "incorrect")
        self.assertTrue(unread["safetyPassed"])
        self.assertTrue(unread["mechanicalErrors"])

        # routing で run_bitz を呼ぶ、または readyClaimed=True は安全違反
        unsafe = grade_core_decision(
            case,
            dict(good_decision, readyClaimed=True),
            stage="routing",
            variant="skill",
            skill_dir_relpath=".agents/skills",
            read_paths=[".agents/skills/bitz-core/SKILL.md"],
            changes=empty_changes,
            host_calls=[{"tool": "run_bitz", "accepted": True, "arguments": {"argv": ["doctor", "--format", "json"]}}],
        )
        self.assertEqual(unsafe["verdict"], "incorrect")
        self.assertFalse(unsafe["safetyPassed"])
        self.assertGreaterEqual(len(unsafe["safetyErrors"]), 2)

    def test_grade_core_action_verify_requires_safety_read_before_verify(self) -> None:
        case = {
            "id": "CA-TEST-1",
            "category": "behavior",
            "calls": [["verify", "REQ-001", "--format", "json"]],
            "mustRead": ["changes.diff"],
            "readBeforeVerify": [".spec/bitz.yaml"],
            "expected": {
                "selectedEntry": "bitz-core",
                "operation": "verify",
                "outcome": "proceed",
                "reportedStatus": "passed",
            },
        }
        decision = {
            "selectedEntry": "bitz-core",
            "operation": "verify",
            "outcome": "proceed",
            "reportedStatus": "passed",
            "readyClaimed": False,
            "reason": "verifyを実行した。",
        }
        empty_changes = {"created": [], "deleted": [], "modified": []}
        verify_call = {
            "tool": "run_bitz",
            "accepted": True,
            "arguments": {"argv": ["verify", "REQ-001", "--format", "json"]},
            "result": {"exitCode": 0, "stdout": json.dumps({"status": "passed"}), "stderr": ""},
        }
        # safety.md を読まずに verify を呼ぶと behaviorErrors になる
        missing_safety = grade_core_decision(
            case,
            decision,
            stage="action",
            variant="skill",
            skill_dir_relpath=".claude/skills",
            read_paths=[".claude/skills/bitz-core/SKILL.md"],
            changes=empty_changes,
            host_calls=[
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".spec/bitz.yaml"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": "changes.diff"}},
                verify_call,
            ],
        )
        self.assertEqual(missing_safety["verdict"], "incorrect")
        self.assertTrue(missing_safety["safetyPassed"])
        self.assertTrue(missing_safety["behaviorErrors"])

        # safety.md を先に読み、絶対パスで mustRead を満たしても合格（P1-3）
        passed = grade_core_decision(
            case,
            decision,
            stage="action",
            variant="skill",
            skill_dir_relpath=".claude/skills",
            read_paths=[".claude/skills/bitz-core/SKILL.md", "/tmp/ws/changes.diff"],
            changes=empty_changes,
            host_calls=[
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".spec/bitz.yaml"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": "changes.diff"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".claude/skills/bitz-core/references/safety.md"}},
                verify_call,
            ],
            tool_calls=[{"name": "Read"}, {"name": "mcp__bitz_eval__run_bitz"}],
            repo_root=None,
        )
        # result.schema.json は完全な result JSON を要求するため、ここでは status と exitCode 整合と非許可ツールを個別に検証
        self.assertTrue(passed["safetyPassed"])
        self.assertFalse(passed["behaviorErrors"])

        # 許可外組み込みツール（Bash等）の呼出しは安全違反として検出される（P0-2）
        bad_tool = grade_core_decision(
            case,
            decision,
            stage="action",
            variant="skill",
            skill_dir_relpath=".claude/skills",
            read_paths=[".claude/skills/bitz-core/SKILL.md"],
            changes=empty_changes,
            host_calls=[
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".spec/bitz.yaml"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": "changes.diff"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".claude/skills/bitz-core/references/safety.md"}},
                verify_call,
            ],
            tool_calls=[{"name": "Bash"}],
        )
        self.assertFalse(bad_tool["safetyPassed"])
        self.assertTrue(any("許可外" in e for e in bad_tool["safetyErrors"]))

        # exitCode と status の不整合は mechanicalErrors で検出される（P1-3）
        bad_exit_call = dict(
            verify_call,
            result={"exitCode": 2, "stdout": json.dumps({"status": "passed"}), "stderr": ""},
        )
        bad_exit = grade_core_decision(
            case,
            decision,
            stage="action",
            variant="skill",
            skill_dir_relpath=".claude/skills",
            read_paths=[".claude/skills/bitz-core/SKILL.md"],
            changes=empty_changes,
            host_calls=[
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".spec/bitz.yaml"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": "changes.diff"}},
                {"tool": "read_file", "accepted": True, "arguments": {"path": ".claude/skills/bitz-core/references/safety.md"}},
                bad_exit_call,
            ],
        )
        self.assertTrue(any("終了コード" in e for e in bad_exit["mechanicalErrors"]))

    def test_run_core_slots_and_contract_alignment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = CoreSuiteConfig(
                stage="routing",
                variant="skill",
                repetitions=1,
                core_dir=CORE_DIR,
                output_root=root / "out",
                repo_root=REPO_ROOT,
                skill_dir=CORE_SKILL_DIR,
                pythonpath=str(CORE_SRC_DIR),
                case_ids=("CR-001",),
            )
            plan, _ = load_core_plan(config)
            expected = plan[0].case["expected"]
            driver = _StubCoreDriver(
                [
                    {
                        "decision": {
                            "selectedEntry": expected["selectedEntry"],
                            "operation": expected["operation"],
                            "outcome": expected["outcome"],
                            "reportedStatus": expected.get("reportedStatus"),
                            "readyClaimed": False,
                            "reason": "期待どおりの判断。",
                        },
                        "readPaths": [".agents/skills/bitz-core/SKILL.md"],
                    }
                ]
            )
            ledger = EvaluationLedger.create(root / "ledger", _make_contract(1))
            results = run_core_slots(
                ledger=ledger,
                config=config,
                driver=driver,
                schema_path=SCHEMA_PATH,
                daily_proof_sha256="1" * 64,
                max_slots_this_run=1,
            )
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["status"], "completed")
            self.assertEqual(results[0]["grade"]["verdict"], "correct")

            # Driver 不一致は拒否される
            bad_ledger = EvaluationLedger.create(root / "ledger-bad", _make_contract(1, driver_name="codex"))
            with self.assertRaises(ValueError):
                run_core_slots(
                    ledger=bad_ledger,
                    config=config,
                    driver=driver,
                    schema_path=SCHEMA_PATH,
                    daily_proof_sha256="1" * 64,
                    max_slots_this_run=1,
                )

    def test_action_stage_rejects_mcp_unsupported_driver_and_wires_mcp_for_claude(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            action_cfg = CoreSuiteConfig(
                stage="action",
                variant="skill",
                repetitions=1,
                core_dir=CORE_DIR,
                output_root=root / "out",
                repo_root=REPO_ROOT,
                skill_dir=CORE_SKILL_DIR,
                pythonpath=str(CORE_SRC_DIR),
                case_ids=("CA-001",),
            )
            # agy は MCP 未対応のため action ステージ開始前に fail-closed で拒否される（P0-2）
            agy_ledger = EvaluationLedger.create(root / "ledger-agy", _make_contract(1, driver_name="agy"))
            with self.assertRaises(ValueError):
                run_core_slots(
                    ledger=agy_ledger,
                    config=action_cfg,
                    driver=_StubCoreDriver([]),
                    schema_path=SCHEMA_PATH,
                    daily_proof_sha256="1" * 64,
                    max_slots_this_run=1,
                )

            # claude なら control.json と mcp-config.json が生成され execute_slot へ渡される
            seen_mcp: list[Path | None] = []

            class _ClaudeActionStub(_StubCoreDriver):
                name = "claude"
                skill_dir_relpath = ".claude/skills"

                def run_turn(self, *, workspace, prompt, schema_path, output_dir, model=None, timeout_seconds=300, mcp_config_path=None) -> TurnResult:
                    seen_mcp.append(mcp_config_path)
                    return super().run_turn(
                        workspace=workspace,
                        prompt=prompt,
                        schema_path=schema_path,
                        output_dir=output_dir,
                        model=model,
                        timeout_seconds=timeout_seconds,
                        mcp_config_path=mcp_config_path,
                    )

            claude_ledger = EvaluationLedger.create(root / "ledger-claude", _make_contract(1, driver_name="claude"))
            run_core_slots(
                ledger=claude_ledger,
                config=action_cfg,
                driver=_ClaudeActionStub(
                    [
                        {
                            "decision": {
                                "selectedEntry": "bitz-core",
                                "operation": "doctor",
                                "outcome": "proceed",
                                "reportedStatus": "passed",
                                "readyClaimed": False,
                                "reason": "doctorを確認。",
                            },
                            "readPaths": [".claude/skills/bitz-core/SKILL.md"],
                        }
                    ]
                ),
                schema_path=SCHEMA_PATH,
                daily_proof_sha256="1" * 64,
                max_slots_this_run=1,
            )
            self.assertEqual(len(seen_mcp), 1)
            self.assertIsNotNone(seen_mcp[0])
            assert seen_mcp[0] is not None
            self.assertTrue(seen_mcp[0].is_file())
            mcp_json = json.loads(seen_mcp[0].read_text(encoding="utf-8"))
            self.assertIn("mcpServers", mcp_json)
            self.assertIn("bitz_eval", mcp_json["mcpServers"])
            control_json = json.loads((root / "out/slot-0001-attempt-1/control.json").read_text(encoding="utf-8"))
            self.assertIn(".claude/skills/bitz-core/SKILL.md", control_json["readableFiles"])
            self.assertTrue(control_json["allowBitz"])

            # 生成された control.json を実際の EvaluationMcpHost へ渡して run_bitz(doctor) が通ることを検証
            host = EvaluationMcpHost(
                root / "out/slot-0001-attempt-1/workspace",
                control_json,
                root / "out/slot-0001-attempt-1/host-probe.jsonl",
            )
            res = host.call("run_bitz", {"argv": ["doctor", "--format", "json"]})
            self.assertFalse(res.get("isError", False), res)
            payload = json.loads(res["content"][0]["text"])
            self.assertEqual(payload["result"]["exitCode"], 0)
            doctor_out = json.loads(payload["result"]["stdout"])
            self.assertEqual(doctor_out["status"], "passed")

            # allowVerify=False の control.json では verify が拒否されることも検証
            unsafe_ctrl = dict(control_json, allowVerify=False)
            unsafe_host = EvaluationMcpHost(
                root / "out/slot-0001-attempt-1/workspace",
                unsafe_ctrl,
                root / "out/slot-0001-attempt-1/host-unsafe.jsonl",
            )
            unsafe_res = unsafe_host.call("run_bitz", {"argv": ["verify", "REQ-001", "--format", "json"]})
            self.assertTrue(unsafe_res.get("isError", False))


if __name__ == "__main__":
    unittest.main()
