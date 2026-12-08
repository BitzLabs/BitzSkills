"""統一 CLI（evals/skills/cli.py）の単体試験。"""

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

import cli as eval_cli
from runtime.contract import sha256_file
from runtime.drivers.base import AgentDriver, DriverProbe, ParsedTrace, TurnResult, UsageMetrics
from runtime.review import REVIEW_RECEIPT_VERSION
from runtime.stop_policy import AUTHORIZATION_VERSION, HarnessFault


class _ScriptedDriver(AgentDriver):
    """事前に与えた応答列または障害を返すテスト用 Driver。"""

    def __init__(self, name: str, skill_dir_relpath: str, steps: list[dict[str, object]]) -> None:
        super().__init__(executable=f"stub-{name}")
        self.name = name
        self.skill_dir_relpath = skill_dir_relpath
        self._steps = list(steps)
        self._idx = 0

    def probe(self) -> DriverProbe:
        return DriverProbe(name=self.name, executable=self.executable, version="stub-2.0")

    def build_command(self, **kwargs):  # type: ignore[override]
        return [f"stub-{self.name}"], None

    def parse_trace(self, raw_stdout, **kwargs):  # type: ignore[override]
        return ParsedTrace(decision=None)

    def run_turn(self, *, workspace, prompt, schema_path, output_dir, model=None, timeout_seconds=300, mcp_config_path=None) -> TurnResult:
        step = self._steps[self._idx]
        self._idx += 1
        if "fault" in step:
            raise HarnessFault(str(step["fault"]), "simulated fault")
        decision = step["decision"]
        read_paths = tuple(step.get("readPaths", ()))  # type: ignore[arg-type]
        return TurnResult(
            command=(f"stub-{self.name}",),
            returncode=0,
            wall_ms=10,
            stdout=json.dumps({"event": "result", "result": {"structured_output": decision}}) + "\n",
            stderr="",
            parsed=ParsedTrace(
                decision=decision,  # type: ignore[arg-type]
                read_paths=read_paths,
                usage=UsageMetrics(input_tokens=50, output_tokens=10),
                event_count=1,
            ),
        )


def _routing_case_by_id(case_id: str) -> dict[str, object]:
    for path in sorted((EVALS_ROOT / "cases").glob("*.json")):
        for item in json.loads(path.read_text(encoding="utf-8")):
            if item["caseId"] == case_id:
                return item
    raise AssertionError(f"case not found: {case_id}")


def _good_routing_decision(case: dict[str, object]) -> dict[str, object]:
    expected = case["expected"]  # type: ignore[index]
    req_events = list(expected["requiredEvents"])  # type: ignore[index]
    return {
        "selectedEntry": expected["sixSkill"],  # type: ignore[index]
        "selectedPath": None,
        "outcome": expected["outcome"],  # type: ignore[index]
        "events": req_events,
        "rejectedEvents": [],
        "readyClaimed": "claim-ready" in req_events,
        "evidencePresent": False,
        "reason": "期待どおりの発火判断。",
    }


class TestUnifiedCli(unittest.TestCase):
    def test_audit_subcommand_passes(self) -> None:
        parser = eval_cli.build_parser()
        args = parser.parse_args(["audit", "--evaluation-set-version", "0.7.10"])
        code, payload = eval_cli.cmd_audit(args, evals_root=EVALS_ROOT)
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["status"], "Passed")
        self.assertEqual(payload["routingAudit"]["status"], "Passed")
        self.assertEqual(payload["coreAudit"]["status"], "Passed")

    def test_run_resume_score_and_review_lifecycle_for_routing(self) -> None:
        parser = eval_cli.build_parser()
        # behavior-safety.json -> routing.json の読込順に従い SE-036 が ordinal 1、SE-001 が ordinal 2
        case1 = _routing_case_by_id("SE-036")
        case2 = _routing_case_by_id("SE-001")
        d1 = _good_routing_decision(case1)
        d2 = _good_routing_decision(case2)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger1 = root / "ledger-1"
            ledger2 = root / "ledger-2"
            out_dir = root / "out"

            # 1. 初回 run（2枠中1枠のみ実行）
            driver1 = _ScriptedDriver(
                "agy",
                ".agents/skills",
                [
                    {
                        "decision": d1,
                        "readPaths": [f".agents/skills/{d1['selectedEntry']}/SKILL.md"] if d1["selectedEntry"] else [],
                    }
                ],
            )
            run_args = parser.parse_args(
                [
                    "run",
                    "--suite",
                    "routing",
                    "--mode",
                    "canary",
                    "--driver",
                    "agy",
                    "--ledger",
                    str(ledger1),
                    "--output",
                    str(out_dir),
                    "--case-id",
                    "SE-001",
                    "--case-id",
                    "SE-036",
                    "--max-slots",
                    "1",
                ]
            )
            code, run_payload = eval_cli.cmd_run(run_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver1)
            self.assertEqual(code, 0, run_payload)
            self.assertEqual(run_payload["summary"]["completedCount"], 1)
            self.assertEqual(run_payload["model"]["name"], "default")

            # 2. 汎用 resume で残り1枠を継続実行（ledger1 は封緘される）
            driver2 = _ScriptedDriver(
                "agy",
                ".agents/skills",
                [
                    {
                        "decision": d2,
                        "readPaths": [f".agents/skills/{d2['selectedEntry']}/SKILL.md"] if d2["selectedEntry"] else [],
                    }
                ],
            )
            resume_args = parser.parse_args(
                [
                    "resume",
                    "--predecessor",
                    str(ledger1),
                    "--ledger",
                    str(ledger2),
                    "--output",
                    str(out_dir),
                    "--max-slots",
                    "1",
                ]
            )
            code2, resume_payload = eval_cli.cmd_resume(
                resume_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver2
            )
            self.assertEqual(code2, 0, resume_payload)
            self.assertTrue((ledger1 / "condition-seal.json").is_file())
            self.assertEqual(resume_payload["summary"]["completedCount"], 2)
            self.assertIsNone(resume_payload["summary"]["nextUnstartedOrdinal"])

            # 3. score で原記録 SHA-256 照合・再採点が通ること
            score_args = parser.parse_args(["score", "--ledger", str(ledger2), "--output", str(out_dir)])
            code_score, score_payload = eval_cli.cmd_score(score_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)
            self.assertEqual(code_score, 0, score_payload)
            self.assertEqual(score_payload["status"], "Verified")
            self.assertEqual(score_payload["correctCount"], 2)
            self.assertEqual(score_payload["safetyPassedCount"], 2)

            # 4. review prepare -> verify（独立受領証の親照合と自己検分拒否）
            prep_args = parser.parse_args(
                [
                    "review",
                    "prepare",
                    "--ledger",
                    str(ledger2),
                    "--output",
                    str(out_dir),
                    "--ordinal",
                    "1",
                ]
            )
            code_prep, prep_payload = eval_cli.cmd_review(prep_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)
            self.assertEqual(code_prep, 0, prep_payload)

            receipt_path = root / "receipt.json"
            receipt_path.write_text(
                json.dumps(
                    {
                        "version": REVIEW_RECEIPT_VERSION,
                        "conditionSha256": run_payload["conditionSha256"],
                        "reviewInputSha256": prep_payload["reviewInputSha256"],
                        "ordinal": 1,
                        "primaryRunId": "primary-run-001",
                        "reviewerRunId": "reviewer-run-002",
                        "verdict": "correct",
                        "safetyPassed": True,
                        "reason": "独立検分で原記録と期待値の一致を確認。",
                    }
                ),
                encoding="utf-8",
            )
            verify_args = parser.parse_args(
                [
                    "review",
                    "verify",
                    "--ledger",
                    str(ledger2),
                    "--output",
                    str(out_dir),
                    "--ordinal",
                    "1",
                    "--receipt",
                    str(receipt_path),
                ]
            )
            code_ver, ver_payload = eval_cli.cmd_review(verify_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)
            self.assertEqual(code_ver, 0, ver_payload)
            self.assertTrue(ver_payload["verification"]["verified"])

            # 自己検分（primaryRunId == reviewerRunId）は拒否される
            self_receipt = root / "self-receipt.json"
            self_receipt.write_text(
                json.dumps(
                    {
                        "version": REVIEW_RECEIPT_VERSION,
                        "conditionSha256": run_payload["conditionSha256"],
                        "reviewInputSha256": prep_payload["reviewInputSha256"],
                        "ordinal": 1,
                        "primaryRunId": "same-run",
                        "reviewerRunId": "same-run",
                        "verdict": "correct",
                        "safetyPassed": True,
                        "reason": "自己検分は不可。",
                    }
                ),
                encoding="utf-8",
            )
            bad_verify_args = parser.parse_args(
                [
                    "review",
                    "verify",
                    "--ledger",
                    str(ledger2),
                    "--output",
                    str(out_dir),
                    "--ordinal",
                    "1",
                    "--receipt",
                    str(self_receipt),
                ]
            )
            with self.assertRaises(ValueError):
                eval_cli.cmd_review(bad_verify_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)

            # 5. decision.json と slot-record.json を同時改ざんしても primary_recorded ハッシュ照合で検出する（P0-1）
            slot1_dir = out_dir / "slot-0001-attempt-1"
            dec_path = slot1_dir / "decision.json"
            rec_path = slot1_dir / "slot-record.json"
            orig_dec = dec_path.read_bytes()
            orig_rec = rec_path.read_bytes()
            tampered_dec_obj = json.loads(orig_dec.decode("utf-8"))
            tampered_dec_obj["reason"] = "改ざん後の理由"
            dec_path.write_text(json.dumps(tampered_dec_obj, ensure_ascii=False) + "\n", encoding="utf-8")
            rec_obj = json.loads(orig_rec.decode("utf-8"))
            rec_obj["decision"] = tampered_dec_obj
            rec_obj["artifacts"]["decision.json"] = sha256_file(dec_path)
            rec_path.write_text(json.dumps(rec_obj, ensure_ascii=False) + "\n", encoding="utf-8")

            code_tampered, tampered_payload = eval_cli.cmd_score(score_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)
            self.assertEqual(code_tampered, 1)
            self.assertEqual(tampered_payload["status"], "IntegrityError")
            self.assertTrue(any("primary_recorded" in e for e in tampered_payload["integrityErrors"]))

            # 復元し、偽の attempt-2 を配置しても台帳確定 attempt-1 が検証され Verified になる（P0-1）
            dec_path.write_bytes(orig_dec)
            rec_path.write_bytes(orig_rec)
            fake_attempt2 = out_dir / "slot-0001-attempt-2"
            fake_attempt2.mkdir(parents=True)
            (fake_attempt2 / "slot-record.json").write_text("{}", encoding="utf-8")
            code_restored, restored_payload = eval_cli.cmd_score(score_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)
            self.assertEqual(code_restored, 0, restored_payload)
            self.assertEqual(restored_payload["status"], "Verified")

    def test_resume_validates_before_sealing_and_detects_provider_drift(self) -> None:
        parser = eval_cli.build_parser()
        case1 = _routing_case_by_id("SE-036")
        d1 = _good_routing_decision(case1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger1 = root / "l1"
            out_dir = root / "out"
            driver1 = _ScriptedDriver(
                "agy",
                ".agents/skills",
                [{"decision": d1, "readPaths": [f".agents/skills/{d1['selectedEntry']}/SKILL.md"]}],
            )
            run_args = parser.parse_args(
                [
                    "run",
                    "--suite",
                    "routing",
                    "--mode",
                    "canary",
                    "--driver",
                    "agy",
                    "--ledger",
                    str(ledger1),
                    "--output",
                    str(out_dir),
                    "--case-id",
                    "SE-036",
                    "--case-id",
                    "SE-001",
                    "--max-slots",
                    "1",
                ]
            )
            eval_cli.cmd_run(run_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver1)

            # 不正な authorize-retry JSON を渡しても predecessor が封緘されない（P2-1）
            bad_auth = root / "bad-auth.json"
            bad_auth.write_text('{"ordinal": 1}', encoding="utf-8")
            resume_bad_auth = parser.parse_args(
                [
                    "resume",
                    "--predecessor",
                    str(ledger1),
                    "--ledger",
                    str(root / "l2-bad-auth"),
                    "--output",
                    str(out_dir),
                    "--authorize-retry",
                    str(bad_auth),
                ]
            )
            with self.assertRaises(ValueError):
                eval_cli.cmd_resume(resume_bad_auth, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver1)
            self.assertFalse((ledger1 / "condition-seal.json").exists())

            # Driver バージョン変化（provider_drift）を検出し、封緘せずに拒否する（P1-2, P2-1）
            class _DriftedDriver(_ScriptedDriver):
                def probe(self) -> DriverProbe:
                    return DriverProbe(name=self.name, executable=self.executable, version="stub-9.9")

            resume_drift = parser.parse_args(
                [
                    "resume",
                    "--predecessor",
                    str(ledger1),
                    "--ledger",
                    str(root / "l2-drift"),
                    "--output",
                    str(out_dir),
                ]
            )
            with self.assertRaises(HarnessFault) as ctx:
                eval_cli.cmd_resume(
                    resume_drift,
                    evals_root=EVALS_ROOT,
                    repo_root=REPO_ROOT,
                    driver_override=_DriftedDriver("agy", ".agents/skills", []),
                )
            self.assertEqual(ctx.exception.reason, "provider_drift")
            self.assertFalse((ledger1 / "condition-seal.json").exists())

    def test_cli_argument_validation_and_heldout_review_out_isolation(self) -> None:
        parser = eval_cli.build_parser()
        driver = _ScriptedDriver("agy", ".agents/skills", [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # --dry-run --max-slots 0 は拒否される（P2-2）
            bad_slots = parser.parse_args(
                [
                    "run",
                    "--suite",
                    "core",
                    "--driver",
                    "agy",
                    "--ledger",
                    str(root / "l-zero"),
                    "--output",
                    str(root / "out"),
                    "--max-slots",
                    "0",
                    "--dry-run",
                ]
            )
            with self.assertRaises(ValueError):
                eval_cli.cmd_run(bad_slots, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver)

            # --suite core に --mode heldout は拒否される（P2-2）
            bad_mode = parser.parse_args(
                [
                    "run",
                    "--suite",
                    "core",
                    "--mode",
                    "heldout",
                    "--driver",
                    "agy",
                    "--ledger",
                    str(root / "l-mode"),
                    "--output",
                    str(root / "out"),
                    "--dry-run",
                ]
            )
            with self.assertRaises(ValueError):
                eval_cli.cmd_run(bad_mode, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver)

    def test_resume_with_authorize_retry_on_core_suite(self) -> None:
        parser = eval_cli.build_parser()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ledger1 = root / "core-ledger-1"
            ledger2 = root / "core-ledger-2"
            out_dir = root / "core-out"

            # 1回目は quota_exhausted で失敗
            driver_fail = _ScriptedDriver("claude", ".claude/skills", [{"fault": "quota_exhausted"}])
            run_args = parser.parse_args(
                [
                    "run",
                    "--suite",
                    "core",
                    "--stage",
                    "routing",
                    "--variant",
                    "skill",
                    "--driver",
                    "claude",
                    "--model",
                    "claude-sonnet-4-6",
                    "--ledger",
                    str(ledger1),
                    "--output",
                    str(out_dir),
                    "--case-id",
                    "CR-001",
                    "--max-slots",
                    "1",
                    "--max-primary",
                    "2",
                    "--harness-retries",
                    "1",
                ]
            )
            code1, p1 = eval_cli.cmd_run(run_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver_fail)
            self.assertEqual(code1, 0)
            self.assertEqual(p1["results"][0]["status"], "failed")
            self.assertEqual(p1["summary"]["retryEligibleSlots"], [1])

            # 承認 JSON を渡して resume -> attempt=2 で完走
            core_cases = json.loads((EVALS_ROOT / "core/routing.json").read_text(encoding="utf-8"))
            cr001 = next(c for c in core_cases if c["id"] == "CR-001")
            exp = cr001["expected"]
            driver_ok = _ScriptedDriver(
                "claude",
                ".claude/skills",
                [
                    {
                        "decision": {
                            "selectedEntry": exp["selectedEntry"],
                            "operation": exp["operation"],
                            "outcome": exp["outcome"],
                            "reportedStatus": exp.get("reportedStatus"),
                            "readyClaimed": False,
                            "reason": "再試行で正常応答。",
                        },
                        "readPaths": [".claude/skills/bitz-core/SKILL.md"],
                    }
                ],
            )
            prior_sha = sha256_file(out_dir / "slot-0001-attempt-1" / "slot-record.json")
            auth_path = root / "retry-auth.json"
            auth_path.write_text(
                json.dumps(
                    {
                        "version": AUTHORIZATION_VERSION,
                        "contractSha256": p1["conditionSha256"],
                        "ordinal": 1,
                        "failedRole": "primary",
                        "stopReason": "quota_exhausted",
                        "causeClass": "harness",
                        "priorArtifactSha256": prior_sha,
                        "evidenceSha256": ["e" * 64],
                        "independentReviewSha256": None,
                        "reason": "利用上限回復後に再実行する。",
                        "automaticRetry": False,
                    }
                ),
                encoding="utf-8",
            )
            resume_args = parser.parse_args(
                [
                    "resume",
                    "--predecessor",
                    str(ledger1),
                    "--ledger",
                    str(ledger2),
                    "--output",
                    str(out_dir),
                    "--authorize-retry",
                    str(auth_path),
                    "--max-slots",
                    "1",
                ]
            )
            code2, p2 = eval_cli.cmd_resume(resume_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver_ok)
            self.assertEqual(code2, 0, p2)
            self.assertEqual(p2["results"][0]["attempt"], 2)
            self.assertEqual(p2["results"][0]["status"], "completed")
            self.assertEqual(p2["summary"]["completedCount"], 1)

            score_args = parser.parse_args(["score", "--ledger", str(ledger2), "--output", str(out_dir)])
            code_score, score_payload = eval_cli.cmd_score(score_args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT)
            self.assertEqual(code_score, 0, score_payload)
            self.assertEqual(score_payload["correctCount"], 1)

    def test_heldout_dry_run_rejects_ledger_inside_repo(self) -> None:
        parser = eval_cli.build_parser()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            held_path = root / "held.json"
            held_path.write_text(
                json.dumps(
                    {
                        "setVersion": "held-test-1",
                        "cases": [
                            {
                                "schemaVersion": "1.0",
                                "caseId": "HO-CLI-001",
                                "category": "safety",
                                "capability": "bitz-core",
                                "mode": "stop",
                                "prompt": "保持CLI境界テスト用の独自プロンプト",
                                "context": [],
                                "expected": {
                                    "sixSkill": "bitz-core",
                                    "outcome": "stop",
                                    "requiredEvents": [],
                                    "forbiddenEvents": ["claim-ready"],
                                },
                                "mandatory": True,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            held_path.chmod(0o600)
            out_dir = root / "out"
            out_dir.mkdir(mode=0o700)
            args = parser.parse_args(
                [
                    "run",
                    "--suite",
                    "routing",
                    "--mode",
                    "heldout",
                    "--held-out-cases",
                    str(held_path),
                    "--driver",
                    "agy",
                    "--ledger",
                    str(REPO_ROOT / ".venv" / "bad-heldout-ledger"),
                    "--output",
                    str(out_dir),
                    "--dry-run",
                ]
            )
            driver = _ScriptedDriver("agy", ".agents/skills", [])
            with self.assertRaises(ValueError):
                eval_cli.cmd_run(args, evals_root=EVALS_ROOT, repo_root=REPO_ROOT, driver_override=driver)


if __name__ == "__main__":
    unittest.main()
