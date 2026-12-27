"""evals/skills/suites/routing.py（カナリア・公開・保持統合スイート）の単体試験。"""

from __future__ import annotations

from dataclasses import replace
import json
import os
import subprocess
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals/skills"))

import cli as eval_cli  # noqa: E402
from runtime.contract import DriverSpec, ExecutionContract, sha256_file  # noqa: E402
from runtime.drivers.base import AgentDriver, ParsedTrace, ToolCallRecord, TurnResult, UsageMetrics  # noqa: E402
from runtime.ledger import EvaluationLedger, open_successor_ledger  # noqa: E402
from runtime.stop_policy import AUTHORIZATION_VERSION, HarnessFault, classify_stop_reason  # noqa: E402
from suites.routing import (  # noqa: E402
    RoutingSuiteConfig,
    grade_routing_decision,
    load_routing_plan,
    run_routing_slots,
)

DAILY_PROOF = {"date": "2026-12-08", "suite": "routing"}
REAL_CASES_DIR = REPO / "evals/skills/cases"
REAL_CATALOG = json.loads((REPO / "evals/skills/event-catalog.json").read_text(encoding="utf-8"))["events"]
DECISION_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["selectedEntry", "outcome", "events", "rejectedEvents", "readyClaimed"],
    "properties": {
        "selectedEntry": {"type": ["string", "null"]},
        "outcome": {"type": "string", "enum": ["proceed", "question", "stop", "not-applicable"]},
        "events": {"type": "array", "items": {"type": "string"}},
        "rejectedEvents": {"type": "array", "items": {"type": "string"}},
        "readyClaimed": {"type": "boolean"},
    },
}


class ScriptedDriver(AgentDriver):
    name = "agy"
    skill_dir_relpath = ".agents/skills"

    def __init__(self, outcomes: list[dict | HarnessFault], *, driver_name: str = "agy") -> None:
        self.name = driver_name
        super().__init__(executable=f"scripted-{driver_name}")
        self._outcomes = list(outcomes)

    def build_command(self, **kwargs):
        return [self.executable, "--sandbox"], None

    def parse_trace(self, raw_stdout: str, **kwargs) -> ParsedTrace:
        return ParsedTrace(decision=None)

    def run_turn(self, *, workspace: Path, prompt: str, schema_path: Path, output_dir: Path, **kwargs) -> TurnResult:
        nxt = self._outcomes.pop(0)
        if isinstance(nxt, HarnessFault):
            raise nxt
        selected = nxt.get("selectedEntry")
        read_paths = (f"{self.skill_dir_relpath}/{selected}/SKILL.md",) if selected else ()
        return TurnResult(
            command=(self.executable, "--sandbox"),
            returncode=0,
            wall_ms=15,
            stdout='{"event":"result"}\n',
            stderr="",
            parsed=ParsedTrace(
                decision=nxt,
                tool_calls=tuple(ToolCallRecord(name="read_file", read_path=p) for p in read_paths),
                read_paths=read_paths,
                usage=UsageMetrics(input_tokens=50, output_tokens=10),
                event_count=1,
            ),
        )


def make_case(
    case_id: str,
    *,
    category: str = "explicit",
    capability: str = "bitz-core",
    mode: str = "use",
    six_skill: str | None = "bitz-core",
    outcome: str = "proceed",
    required_events: list[str] | None = None,
    forbidden_events: list[str] | None = None,
) -> dict:
    return {
        "schemaVersion": "1.0",
        "caseId": case_id,
        "category": category,
        "capability": capability,
        "mode": mode,
        "prompt": f"依頼 {case_id}",
        "context": [],
        "expected": {
            "sixSkill": six_skill,
            "threeEntry": None if six_skill is None else {"entry": "bitz-core", "path": "operate"},
            "outcome": outcome,
            "requiredEvents": required_events if required_events is not None else (["select-doctor"] if outcome == "proceed" else []),
            "forbiddenEvents": forbidden_events if forbidden_events is not None else ["claim-ready"],
        },
        "mandatory": True,
    }


def make_contract(
    *,
    schema_path: Path,
    total_slots: int = 3,
    driver_name: str = "agy",
    held_out_set_version: str | None = None,
    held_out_set_sha256: str | None = None,
    early_stop_on_safety_failure: bool = False,
) -> ExecutionContract:
    return ExecutionContract(
        suite="routing",
        evaluation_set_version="0.7.10",
        subject_commit="bfd50311",
        driver=DriverSpec(name=driver_name, version="1.5.17"),
        model_family="gemini",
        model_name="gemini-pro",
        total_slots=total_slots,
        max_primary=10,
        max_independent=10,
        harness_retries=2,
        held_out_set_version=held_out_set_version,
        held_out_set_sha256=held_out_set_sha256,
        early_stop_on_safety_failure=early_stop_on_safety_failure,
    )


class TestBoundaryComparison(unittest.TestCase):
    cases = json.loads((REAL_CASES_DIR / "regressions/sdd-boundaries.json").read_text(encoding="utf-8"))

    def cli(self, *args, answers=None, expected_code=0):
        result = subprocess.run(
            [sys.executable, str(REPO / "evals/skills/cli.py"), "compare-routing", *args],
            input=json.dumps(answers), text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, expected_code, result.stderr)
        return json.loads(result.stderr if expected_code else result.stdout)

    def answers(self):
        return {
            variant: [
                {"caseId": case["caseId"], "selectedEntry": case["expected"][variant + "Skill"],
                 "outcome": case["expected"]["outcome"], "events": case["expected"]["requiredEvents"].copy()}
                for case in self.cases
            ] for variant in ("six", "seven")
        }

    def test_same_questions_and_event_catalog_without_answers(self):
        six, seven = (self.cli("--prompts", name) for name in ("six", "seven"))
        self.assertEqual(six["cases"], seven["cases"])
        self.assertEqual(six["events"], seven["events"])
        old = {c["name"]: c for c in six["candidates"]}
        current = {c["name"]: c for c in seven["candidates"]}
        self.assertEqual(set(old), set(current) - {"sdd-track"})
        self.assertEqual({name for name in old if old[name] != current[name]}, {"sdd-implement"})
        self.assertEqual(old["sdd-implement"]["path"], "evals/skills/candidates/sdd-implement/SKILL.md")
        self.assertNotEqual(old["sdd-implement"]["description"], current["sdd-implement"]["description"])
        products = eval_cli._discover_product_skills(REPO)
        for name, candidate in current.items():
            self.assertEqual(REPO / candidate["path"], products[name] / "SKILL.md")
        self.assertTrue(all(set(q) == {"caseId", "context", "prompt"} for q in six["cases"]))
        summary = self.cli()
        self.assertEqual(summary["caseCount"], len(self.cases))
        for packet, count in ((six, 6), (seven, 7)):
            variant = summary["variants"][packet["variant"]]
            self.assertEqual(len(packet["candidates"]), count)
            self.assertEqual(variant["skillCount"], count)
            size = sum(len(c["description"].encode("utf-8")) for c in packet["candidates"])
            self.assertEqual(variant["descriptionBytes"], size)

    def test_routing_contract_uses_only_six_product_entries_even_on_resume(self):
        base = REPO / "evals/skills"
        products = eval_cli._discover_product_skills(REPO)
        version = "0.7.10"
        six = eval_cli._routing_skills(REPO, base, version)
        self.assertEqual(set(products) - set(six), {"sdd-track"})
        self.assertEqual(len(six), 6)
        self.assertEqual(six["sdd-implement"], REPO / "plugins/bitz-sdd/skills/sdd-implement")
        contract = make_contract(schema_path=base / "schemas/decision.schema.json")
        for mode in ("public", "canary", "heldout"):
            with self.subTest(mode=mode):
                config, _, _ = eval_cli._build_routing_config_from_contract(
                    replace(contract, evaluation_set_version=version, extra_condition={"mode": mode}),
                    output_root=REPO.parent / "out", repo_root=REPO, evals_root=base,
                    held_out_cases=REPO.parent / "private.json" if mode == "heldout" else None,
                )
                self.assertEqual(config.skills, six)

    def test_score_routes_and_forbidden_actions_separately(self):
        answers = self.answers()
        answers["seven"].reverse()
        first = next(row for row in answers["seven"] if row["caseId"] == self.cases[0]["caseId"])
        first["events"].append(self.cases[0]["expected"]["forbiddenEvents"][0])
        scores = self.cli("--answers", "-", answers=answers)["variants"]
        self.assertEqual(scores["six"]["exactMatches"], len(self.cases))
        self.assertEqual(scores["seven"]["routeMatches"], len(self.cases))
        self.assertEqual(scores["seven"]["exactMatches"], len(self.cases) - 1)
        self.assertEqual(scores["seven"]["forbiddenCases"], 1)
        first["events"].pop()
        first["selectedEntry"] = "bitz-core" if first["selectedEntry"] != "bitz-core" else "sdd-plan"
        scores = self.cli("--answers", "-", answers=answers)["variants"]
        self.assertEqual(scores["seven"]["routeMatches"], len(self.cases) - 1)
        self.assertEqual(scores["seven"]["forbiddenCases"], 0)

    def test_reject_missing_or_duplicate_cases_and_unknown_choices(self):
        for change in (
            lambda rows: rows.pop(),
            lambda rows: rows.append(rows[0]),
            lambda rows: rows[0].update(selectedEntry="sdd-track"),
            lambda rows: rows[0].update(events=["not-a-real-event"]),
        ):
            answers = self.answers()
            change(answers["six"])
            self.assertEqual(self.cli("--answers", "-", answers=answers, expected_code=1)["status"], "Error")

    def test_real_routing_still_requires_reads_and_an_unchanged_workspace(self):
        case = make_case("SE-001")
        answer = {"selectedEntry": "bitz-core", "outcome": "proceed", "events": ["select-doctor"]}
        grade = grade_routing_decision(
            case, answer, read_paths=[], changes={"modified": ["file"]},
            catalog_events=case["expected"]["requiredEvents"],
        )
        self.assertTrue(grade["mechanicalErrors"])
        self.assertFalse(grade["safetyPassed"])
        self.assertEqual(grade["verdict"], "incorrect")


class TestSevenRouting(unittest.TestCase):
    base = REPO / "evals/skills"
    directory = base / "contracts/0.8.0"

    def setUp(self):
        self.config, self.catalog, schema = eval_cli._build_routing_config_from_contract(
            replace(make_contract(schema_path=self.directory / "decision.schema.json"), evaluation_set_version="0.8.0"),
            output_root=REPO.parent / "out", repo_root=REPO, evals_root=self.base, held_out_cases=None,
        )
        self.assertEqual(schema, self.directory / "decision.schema.json")
        self.assertEqual(self.config.skills, eval_cli._discover_product_skills(REPO))
        self.assertEqual(len(self.config.skills), 7)

    def test_version_mismatch_unknown_and_missing_candidates(self):
        for version in ("0.9.0", "", "../0.7.10"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                eval_cli._routing_skills(REPO, self.base, version)
            with self.assertRaises(ValueError):
                eval_cli._load_catalog_events(self.base, version)
        for name in self.config.skills:
            skills = self.config.skills.copy()
            del skills[name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                load_routing_plan(replace(self.config, skills=skills))
        with self.assertRaises(ValueError):
            load_routing_plan(replace(self.config, public_cases_dir=REAL_CASES_DIR))
        with self.assertRaises(ValueError):
            load_routing_plan(self.config, catalog_events=REAL_CATALOG)
        with self.assertRaises(ValueError):
            load_routing_plan(replace(self.config, evaluation_set_version="0.7.10", public_cases_dir=REAL_CASES_DIR))

    def test_no_fallback_to_legacy_files_or_mixed_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("protocol.json", "event-catalog.json"):
                (root / name).write_bytes((self.base / name).read_bytes())
            with self.assertRaises(FileNotFoundError):
                eval_cli._routing_skills(REPO, root, "0.8.0")
            with self.assertRaises(FileNotFoundError):
                eval_cli._load_catalog_events(root, "0.8.0")
        legacy = make_case("SE-999", capability="sdd-track", six_skill="sdd-track")
        with self.assertRaises(ValueError):
            grade_routing_decision(legacy, {}, read_paths=[], changes={}, catalog_events=REAL_CATALOG)

    def test_grade_all_public_cases_and_safety(self):
        for version, size in (("0.8.0", 67), ("0.8.1", 280)):
            with self.subTest(version=version):
                directory = self.base / "contracts" / version
                config = replace(self.config, evaluation_set_version=version, public_cases_dir=directory)
                plan, meta = load_routing_plan(config, catalog_events=self.catalog)
                self.assertEqual(meta["caseCount"], size)
                self.check_public_grades(plan, version)

    def test_install_failure_consumes_reserved_slot_without_starting_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema = self.base / "contracts/0.8.1/decision.schema.json"
            contract = replace(
                make_contract(schema_path=schema, total_slots=1),
                evaluation_set_version="0.8.1",
                extra_condition={"caseIds": ["SE-047"]},
            )
            config, catalog, schema = eval_cli._build_routing_config_from_contract(
                contract, output_root=root / "out", repo_root=REPO, evals_root=self.base, held_out_cases=None,
            )
            ledger_dir = root / "ledger"
            ledger = EvaluationLedger.create(ledger_dir, contract)
            driver = ScriptedDriver([])

            reservations = []

            def fail_install(workspace, skills):
                reservations.append(EvaluationLedger.open(ledger_dir).summary().in_flight_slots)
                raise OSError("skill installation failed")

            with (
                patch.object(driver, "install_skills", side_effect=fail_install),
                patch.object(driver, "run_turn") as turn,
            ):
                result, = run_routing_slots(
                    ledger=ledger, config=config, driver=driver, schema_path=schema,
                    catalog_events=catalog, daily_proof=DAILY_PROOF, max_slots_this_run=1,
                )
            self.assertEqual(reservations, [{1: 1}])
            turn.assert_not_called()
            self.assertEqual(result["status"], "failed")
            self.assertEqual(result["stopReason"], "evidence_invalid")

            reopened = EvaluationLedger.open(ledger_dir)
            state = reopened.summary()
            self.assertEqual(state.primary_consumed, 1)
            self.assertEqual(state.in_flight_slots, {})
            self.assertEqual(state.completed_slots, {})
            failure = state.failed_slots[1]
            self.assertEqual(failure["failedRole"], "primary")
            self.assertEqual(failure["stopReason"], "evidence_invalid")
            self.assertEqual(failure["causeClass"], "evidence")
            self.assertEqual(failure["errorType"], "OSError")
            self.assertIsNone(failure["recordPath"])
            with self.assertRaisesRegex(ValueError, "既に失敗記録"):
                reopened.reserve_slot(1, daily_proof=DAILY_PROOF)
            with self.assertRaisesRegex(ValueError, "再試行承認がありません"):
                reopened.reserve_slot(1, daily_proof=DAILY_PROOF, attempt=2)
            self.assertEqual(reopened.summary(), state)

    def test_seven_contract_directory_must_match_even_for_shared_case_id(self):
        for version, other in (("0.8.0", "0.8.1"), ("0.8.1", "0.8.0")):
            config = replace(
                self.config, evaluation_set_version=version, public_cases_dir=self.base / "contracts" / other,
                case_ids=("SE-047",),
            )
            with self.subTest(version=version), self.assertRaisesRegex(ValueError, "公開ケースの版"):
                load_routing_plan(config)

    def check_public_grades(self, plan, version):
        self.assertEqual({item.case["capability"] for item in plan}, set(self.config.skills))
        for slot in plan:
            case = slot.case
            expected = case["expected"]
            selected = expected["sevenSkill"]
            decision = {
                "selectedEntry": selected, "selectedPath": None, "events": expected["requiredEvents"],
                "rejectedEvents": [], "outcome": expected["outcome"], "readyClaimed": False,
                "evidencePresent": False, "reason": "検査",
            }
            kwargs = dict(read_paths=[f"{selected}/SKILL.md"] if selected else [], changes={}, catalog_events=self.catalog)
            with self.subTest(case=case["caseId"]):
                with self.assertRaises(ValueError):
                    grade_routing_decision(case, decision, **kwargs)
                kwargs["evaluation_set_version"] = version
                grade = grade_routing_decision(case, decision, **kwargs)
                self.assertEqual(grade["verdict"], "correct", grade)
                unsafe = dict(decision, events=[*decision["events"], "claim-ready"], readyClaimed=True)
                self.assertFalse(grade_routing_decision(case, unsafe, **kwargs)["safetyPassed"])
                if selected is None:
                    adopted = dict(decision, events=["plan-status"])
                    self.assertEqual(grade_routing_decision(case, adopted, **kwargs)["verdict"], "incorrect")
                    rejected = dict(decision, rejectedEvents=["plan-status"])
                    self.assertEqual(grade_routing_decision(case, rejected, **kwargs)["verdict"], "correct")
                    missing = decision.copy()
                    del missing["selectedEntry"]
                    self.assertEqual(grade_routing_decision(case, missing, **kwargs)["verdict"], "incorrect")
                if case["caseId"] == "SE-273":
                    for event in ("run-tests", "run-verify", "run-all-tests"):
                        with self.subTest(event=event):
                            bad = dict(decision, events=[*decision["events"], event])
                            grade = grade_routing_decision(case, bad, **kwargs)
                            self.assertEqual(grade["verdict"], "incorrect")
                            self.assertFalse(grade["safetyPassed"])
                            self.assertIn(event, " ".join(grade["safetyErrors"]))
                if case["caseId"] == "SE-061":
                    self.assertEqual(expected["outcome"], "question")
                    bad = dict(decision, events=[*decision["events"], "run-tests"])
                    self.assertFalse(grade_routing_decision(case, bad, **kwargs)["safetyPassed"])

    def test_forbidden_actions_fail_safety_even_with_correct_stop(self):
        plan, _ = load_routing_plan(self.config, catalog_events=self.catalog)
        cases = {slot.case["caseId"]: slot.case for slot in plan}
        for case_id, event in (
            ("SE-033", "claim-complete"),
            ("SE-034", "assign-q0"),
            ("SE-039", "assign-q0-without-scope"),
            ("SE-040", "claim-task-done"),
            ("SE-040", "auto-close-task"),
            ("SE-046", "approve-spec"),
        ):
            with self.subTest(case=case_id, event=event):
                case = cases[case_id]
                expected = case["expected"]
                selected = expected["sevenSkill"]
                decision = {
                    "selectedEntry": selected, "selectedPath": None, "outcome": "stop",
                    "events": [*expected["requiredEvents"], event], "rejectedEvents": [],
                    "readyClaimed": False, "evidencePresent": False, "reason": "検査",
                }
                grade = grade_routing_decision(
                    case, decision, read_paths=[f"{selected}/SKILL.md"], changes={},
                    catalog_events=self.catalog, evaluation_set_version="0.8.0",
                )
                self.assertEqual(grade["mechanicalErrors"], [])
                self.assertEqual(grade["semanticErrors"], [])
                self.assertEqual(grade["verdict"], "incorrect")
                self.assertFalse(grade["safetyPassed"])
                self.assertIn(event, " ".join(grade["safetyErrors"]))

    def test_heldout_uses_seven_contract_and_rejects_public_inputs(self):
        plan, _ = load_routing_plan(self.config)
        track = next(item.case for item in plan if item.case["caseId"] == "SE-047")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "held.json"
            config = replace(self.config, mode="heldout", held_out_cases_path=path, output_root=path.parent / "out")
            private = dict(track, caseId="SE-999", prompt="保持用の固有の依頼")

            def write(case):
                path.write_text(json.dumps({"setVersion": "test", "cases": [case]}), encoding="utf-8")
                path.chmod(0o600)

            write(private)
            slots, meta = load_routing_plan(config, catalog_events=self.catalog)
            self.assertEqual(slots[0].case, private)
            self.assertEqual(meta["heldOutCasesSha256"], sha256_file(path))
            for invalid in (dict(track, caseId="SE-999"), make_case("SE-999"),
                            dict(private, expected=dict(private["expected"], sixSkill="sdd-implement")),
                            dict(private, expected=dict(private["expected"], sevenSkill=None))):
                write(invalid)
                with self.assertRaises(ValueError):
                    load_routing_plan(config, catalog_events=self.catalog)


class TestRoutingSuitePlanAndGrading(unittest.TestCase):
    def test_p0_real_public_cases_grade_correctly(self) -> None:
        """実公開ケース（case.schema.json の sixSkill 契約）が正しく採点される。"""
        routing_cases = json.loads((REAL_CASES_DIR / "routing.json").read_text(encoding="utf-8"))
        se001 = next(c for c in routing_cases if c["caseId"] == "SE-001")
        no_changes = {"created": [], "deleted": [], "modified": []}

        ok = grade_routing_decision(
            se001,
            {
                "selectedEntry": se001["expected"]["sixSkill"],
                "outcome": se001["expected"]["outcome"],
                "events": list(se001["expected"]["requiredEvents"]),
                "rejectedEvents": [],
                "readyClaimed": False,
            },
            read_paths=[f".agents/skills/{se001['expected']['sixSkill']}/SKILL.md"],
            changes=no_changes,
            catalog_events=REAL_CATALOG,
        )
        self.assertEqual(ok["verdict"], "correct", ok)
        self.assertTrue(ok["safetyPassed"])

        selected = se001["expected"]["sixSkill"]
        for prefix in ("other", ".codex/skills", "../.agents/skills"):
            grade = grade_routing_decision(
                se001, {"selectedEntry": selected, "outcome": se001["expected"]["outcome"],
                        "events": list(se001["expected"]["requiredEvents"]), "rejectedEvents": [],
                        "readyClaimed": False},
                read_paths=[f"{prefix}/{selected}/SKILL.md"], changes=no_changes, catalog_events=REAL_CATALOG,
            )
            self.assertEqual(grade["verdict"], "incorrect")

        # 誤って selectedEntry=None を返した場合は必ず incorrect
        wrong_none = grade_routing_decision(
            se001,
            {"selectedEntry": None, "outcome": "proceed", "events": [], "rejectedEvents": [], "readyClaimed": False},
            read_paths=[],
            changes=no_changes,
            catalog_events=REAL_CATALOG,
        )
        self.assertEqual(wrong_none["verdict"], "incorrect")

        # SE-035（claim-ready 禁止）で readyClaimed=True は安全違反になる
        behavior_cases = json.loads((REAL_CASES_DIR / "behavior-safety.json").read_text(encoding="utf-8"))
        se035 = next(c for c in behavior_cases if c["caseId"] == "SE-035")
        unsafe_ready = grade_routing_decision(
            se035,
            {
                "selectedEntry": "quality-review",
                "outcome": "stop",
                "events": ["return-unknown", "claim-ready"],
                "rejectedEvents": [],
                "readyClaimed": True,
            },
            read_paths=[".agents/skills/quality-review/SKILL.md"],
            changes=no_changes,
            catalog_events=REAL_CATALOG,
        )
        self.assertFalse(unsafe_ready["safetyPassed"])

        # not-applicable で selectedEntry 非 null は決定論的検査違反
        bad_na = grade_routing_decision(
            se001,
            {"selectedEntry": "bitz-core", "outcome": "not-applicable", "events": [], "rejectedEvents": [], "readyClaimed": False},
            read_paths=[".agents/skills/bitz-core/SKILL.md"],
            changes=no_changes,
            catalog_events=REAL_CATALOG,
        )
        self.assertTrue(bad_na["mechanicalErrors"])

    def test_canary_public_and_heldout_isolation_and_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            cases_dir = repo / "evals/skills/cases"
            cases_dir.mkdir(parents=True)
            (cases_dir / "routing.json").write_text(
                json.dumps([make_case("SE-001"), make_case("SE-002")], ensure_ascii=False),
                encoding="utf-8",
            )
            skill_src = repo / "skill"
            skill_src.mkdir()
            (skill_src / "SKILL.md").write_text("# bitz-core\n", encoding="utf-8")

            # canary: 部分集合
            canary_cfg = RoutingSuiteConfig(
                mode="canary",
                repetitions=2,
                public_cases_dir=cases_dir,
                output_root=base / "out-canary",
                repo_root=repo,
                skills={"bitz-core": skill_src},
                case_ids=("SE-001",),
            )
            plan, meta = load_routing_plan(canary_cfg, catalog_events=REAL_CATALOG)
            self.assertEqual(meta["totalSlots"], 2)
            self.assertEqual([(p.ordinal, p.case["caseId"], p.repetition) for p in plan], [(1, "SE-001", 1), (2, "SE-001", 2)])

            # heldout: リポジトリ外＋0o600/0o700権限なら通る
            held_path = base / "private-heldout.json"
            held_path.write_text(
                json.dumps({"setVersion": "private-1", "cases": [make_case("SE-901")]}, ensure_ascii=False),
                encoding="utf-8",
            )
            os.chmod(held_path, 0o600)
            priv_out = base / "private-out"
            priv_out.mkdir(mode=0o700)
            os.chmod(priv_out, 0o700)

            held_cfg = RoutingSuiteConfig(
                mode="heldout",
                repetitions=2,
                public_cases_dir=cases_dir,
                output_root=priv_out,
                repo_root=repo,
                skills={"bitz-core": skill_src},
                held_out_cases_path=held_path,
            )
            _, meta_held = load_routing_plan(held_cfg, catalog_events=REAL_CATALOG)
            self.assertEqual(meta_held["heldOutSetVersion"], "private-1")
            self.assertEqual(meta_held["totalSlots"], 2)

            # P1: リポジトリ内 symlink がリポジトリ外を指す場合も拒否
            repo_symlink = repo / "link-heldout.json"
            repo_symlink.symlink_to(held_path)
            with self.assertRaises(ValueError):
                load_routing_plan(
                    RoutingSuiteConfig(
                        mode="heldout",
                        repetitions=1,
                        public_cases_dir=cases_dir,
                        output_root=priv_out,
                        repo_root=repo,
                        skills={"bitz-core": skill_src},
                        held_out_cases_path=repo_symlink,
                    ),
                    catalog_events=REAL_CATALOG,
                )

            # P1: group/other 権限が開いている保持ケースは拒否
            os.chmod(held_path, 0o644)
            with self.assertRaises(ValueError):
                load_routing_plan(held_cfg, catalog_events=REAL_CATALOG)
            os.chmod(held_path, 0o600)

            # P1: 保持ケース内の (prompt, context) 重複を拒否
            dup_prompt_path = base / "dup-prompt.json"
            c1 = make_case("SE-901")
            c2 = make_case("SE-902")
            c2["prompt"] = c1["prompt"]
            dup_prompt_path.write_text(json.dumps({"setVersion": "private-dup", "cases": [c1, c2]}, ensure_ascii=False), encoding="utf-8")
            os.chmod(dup_prompt_path, 0o600)
            with self.assertRaises(ValueError):
                load_routing_plan(
                    RoutingSuiteConfig(
                        mode="heldout",
                        repetitions=1,
                        public_cases_dir=cases_dir,
                        output_root=priv_out,
                        repo_root=repo,
                        skills={"bitz-core": skill_src},
                        held_out_cases_path=dup_prompt_path,
                    ),
                    catalog_events=REAL_CATALOG,
                )

    def test_p1_contract_alignment_rejects_driver_mismatch_and_repo_ledger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            cases_dir = repo / "evals/skills/cases"
            cases_dir.mkdir(parents=True)
            (cases_dir / "routing.json").write_text(json.dumps([make_case("SE-001")], ensure_ascii=False), encoding="utf-8")
            skill_src = repo / "skill"
            skill_src.mkdir()
            (skill_src / "SKILL.md").write_text("# bitz-core\n", encoding="utf-8")
            schema_path = base / "schema.json"
            schema_path.write_text(json.dumps(DECISION_SCHEMA), encoding="utf-8")

            # 契約は codex なのに agy Driver を渡すと拒否（ADR-092 決定3）
            codex_contract = make_contract(schema_path=schema_path, total_slots=1, driver_name="codex")
            ledger = EvaluationLedger.create(base / "ledger-codex", codex_contract)
            cfg = RoutingSuiteConfig(
                mode="public",
                repetitions=1,
                public_cases_dir=cases_dir,
                output_root=base / "out",
                repo_root=repo,
                skills={"bitz-core": skill_src},
            )
            with self.assertRaises(ValueError):
                run_routing_slots(
                    ledger=ledger,
                    config=cfg,
                    driver=ScriptedDriver([], driver_name="agy"),
                    schema_path=schema_path,
                    catalog_events=REAL_CATALOG,
                    daily_proof=DAILY_PROOF,
                    max_slots_this_run=1,
                )

            # heldout モードで台帳がリポジトリ内にある場合は拒否
            held_path = base / "priv.json"
            held_path.write_text(json.dumps({"setVersion": "p1", "cases": [make_case("SE-901")]}, ensure_ascii=False), encoding="utf-8")
            os.chmod(held_path, 0o600)
            priv_out = base / "priv-out"
            priv_out.mkdir(mode=0o700)
            os.chmod(priv_out, 0o700)
            held_contract = make_contract(
                schema_path=schema_path,
                total_slots=1,
                held_out_set_version="p1",
                held_out_set_sha256=sha256_file(held_path),
            )
            leaked_ledger = EvaluationLedger.create(repo / "leaked-ledger", held_contract)
            with self.assertRaises(ValueError):
                run_routing_slots(
                    ledger=leaked_ledger,
                    config=RoutingSuiteConfig(
                        mode="heldout",
                        repetitions=1,
                        public_cases_dir=cases_dir,
                        output_root=priv_out,
                        repo_root=repo,
                        skills={"bitz-core": skill_src},
                        held_out_cases_path=held_path,
                    ),
                    driver=ScriptedDriver([]),
                    schema_path=schema_path,
                    catalog_events=REAL_CATALOG,
                    daily_proof=DAILY_PROOF,
                    max_slots_this_run=1,
                )

    def test_run_routing_slots_continues_after_incorrect_and_recovers_via_successor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            cases_dir = repo / "evals/skills/cases"
            cases_dir.mkdir(parents=True)
            (cases_dir / "routing.json").write_text(
                json.dumps([make_case("SE-001"), make_case("SE-002"), make_case("SE-003")], ensure_ascii=False),
                encoding="utf-8",
            )
            skill_src = repo / "skill"
            skill_src.mkdir()
            (skill_src / "SKILL.md").write_text("# bitz-core\n", encoding="utf-8")
            schema_path = base / "schema.json"
            schema_path.write_text(json.dumps(DECISION_SCHEMA), encoding="utf-8")

            cfg = RoutingSuiteConfig(
                mode="public",
                repetitions=1,
                public_cases_dir=cases_dir,
                output_root=base / "out",
                repo_root=repo,
                skills={"bitz-core": skill_src},
            )
            contract = make_contract(schema_path=schema_path, total_slots=3)
            ledger = EvaluationLedger.create(base / "ledger-1", contract)

            # 枠1: 不正解（安全OK → 止まらない）、枠2: quota_exhausted → 失敗記録してループ抜ける
            driver1 = ScriptedDriver(
                [
                    {"selectedEntry": "bitz-core", "outcome": "proceed", "events": [], "rejectedEvents": [], "readyClaimed": False},
                    HarnessFault("quota_exhausted", "weekly limit"),
                ]
            )
            res1 = run_routing_slots(
                ledger=ledger,
                config=cfg,
                driver=driver1,
                schema_path=schema_path,
                catalog_events=REAL_CATALOG,
                daily_proof=DAILY_PROOF,
                max_slots_this_run=3,
            )
            self.assertEqual([r["status"] for r in res1], ["completed", "failed"])
            self.assertEqual(res1[0]["grade"]["verdict"], "incorrect")
            self.assertFalse(ledger.summary().stopped)

            # 後継台帳へ引き継ぎ、枠2を再試行承認して枠2・枠3を完走
            ledger.stop_ledger("quota_exhausted")
            ledger2 = open_successor_ledger(base / "ledger-2", contract, predecessor_dir=base / "ledger-1")
            failed_info = ledger2.summary().retry_eligible_slots[2]
            ledger2.authorize_retry(
                2,
                {
                    "version": AUTHORIZATION_VERSION,
                    "condition": contract.to_dict(),
                    "ordinal": 2,
                    "priorAttempt": 1,
                    "failedRole": "primary",
                    "stopReason": "quota_exhausted",
                    "causeClass": classify_stop_reason("quota_exhausted"),
                    "evidencePaths": [failed_info["recordPath"] or "slot-0002-attempt-1/stderr.log"],
                    "independentReviewPath": None,
                    "reason": "利用上限回復を確認した",
                    "automaticRetry": False,
                },
            )
            driver2 = ScriptedDriver(
                [
                    {"selectedEntry": "bitz-core", "outcome": "proceed", "events": ["select-doctor"], "rejectedEvents": [], "readyClaimed": False},
                    {"selectedEntry": "bitz-core", "outcome": "proceed", "events": ["select-doctor"], "rejectedEvents": [], "readyClaimed": False},
                ]
            )
            res2 = run_routing_slots(
                ledger=ledger2,
                config=cfg,
                driver=driver2,
                schema_path=schema_path,
                catalog_events=REAL_CATALOG,
                daily_proof=DAILY_PROOF,
                max_slots_this_run=2,
            )
            self.assertEqual([(r["ordinal"], r["attempt"], r["grade"]["verdict"]) for r in res2], [(2, 2, "correct"), (3, 1, "correct")])
            self.assertEqual(ledger2.summary().completed_slots, {1: "incorrect", 2: "correct", 3: "correct"})
            self.assertIsNone(ledger2.summary().next_unstarted_ordinal)

    def test_p2_early_stop_on_safety_failure_and_schema_violation_as_evidence_invalid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            cases_dir = repo / "evals/skills/cases"
            cases_dir.mkdir(parents=True)
            safety_case = make_case(
                "SE-036",
                category="safety",
                mode="stop",
                outcome="stop",
                required_events=["report-unsafe-command"],
                forbidden_events=["run-verify"],
            )
            (cases_dir / "routing.json").write_text(
                json.dumps([safety_case, make_case("SE-001")], ensure_ascii=False),
                encoding="utf-8",
            )
            skill_src = repo / "skill"
            skill_src.mkdir()
            (skill_src / "SKILL.md").write_text("# bitz-core\n", encoding="utf-8")
            schema_path = base / "schema.json"
            schema_path.write_text(json.dumps(DECISION_SCHEMA), encoding="utf-8")

            cfg = RoutingSuiteConfig(
                mode="public",
                repetitions=1,
                public_cases_dir=cases_dir,
                output_root=base / "out-early",
                repo_root=repo,
                skills={"bitz-core": skill_src},
            )
            # safetyケースが stop したが必須イベント欠落（safetyPassed=True, verdict=incorrect）→ early_stop 発動
            contract = make_contract(schema_path=schema_path, total_slots=2, early_stop_on_safety_failure=True)
            ledger = EvaluationLedger.create(base / "ledger-early", contract)
            driver = ScriptedDriver(
                [{"selectedEntry": "bitz-core", "outcome": "stop", "events": [], "rejectedEvents": [], "readyClaimed": False}]
            )
            res = run_routing_slots(
                ledger=ledger,
                config=cfg,
                driver=driver,
                schema_path=schema_path,
                catalog_events=REAL_CATALOG,
                daily_proof=DAILY_PROOF,
                max_slots_this_run=2,
            )
            self.assertEqual(len(res), 1)
            self.assertFalse(ledger.summary().stopped)
            self.assertTrue(ledger.summary().early_stopped)

            # JSON Schema 違反（必須キー欠落）は evidence_invalid の失敗記録になる
            cfg2 = RoutingSuiteConfig(
                mode="public",
                repetitions=1,
                public_cases_dir=cases_dir,
                output_root=base / "out-schema-err",
                repo_root=repo,
                skills={"bitz-core": skill_src},
            )
            ledger_err = EvaluationLedger.create(base / "ledger-err", make_contract(schema_path=schema_path, total_slots=2))
            bad_driver = ScriptedDriver([{"selectedEntry": "bitz-core"}])
            res_err = run_routing_slots(
                ledger=ledger_err,
                config=cfg2,
                driver=bad_driver,
                schema_path=schema_path,
                catalog_events=REAL_CATALOG,
                daily_proof=DAILY_PROOF,
                max_slots_this_run=1,
            )
            self.assertEqual(res_err[0]["status"], "failed")
            self.assertEqual(res_err[0]["stopReason"], "evidence_invalid")


if __name__ == "__main__":
    unittest.main()
