"""evals/skills/validate.py（評価契約・ケース・Schema・独立検分監査）の単体試験。"""

from __future__ import annotations

from contextlib import contextmanager, redirect_stdout
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "evals/skills/validate.py"
SPEC = importlib.util.spec_from_file_location("skill_eval", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
skill_eval = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(skill_eval)


@contextmanager
def synthetic_held_out_workspace():
    """単体試験用の公開repoと保持領域を、一時ディレクトリ内の兄弟ディレクトリで模擬する。"""
    with tempfile.TemporaryDirectory(prefix="synthetic-held-out-") as directory:
        public = Path(directory) / "public" / "evals" / "skills"
        private = Path(directory) / "private"
        public.mkdir(parents=True)
        private.mkdir()
        for name in ("protocol.json", "core-compatibility.json", "event-catalog.json", "validate.py"):
            shutil.copy2(skill_eval.ROOT / name, public / name)
        for name in ("schemas", "cases", "contracts"):
            shutil.copytree(skill_eval.ROOT / name, public / name)
        with mock.patch.multiple(
            skill_eval,
            ROOT=public,
            SCHEMAS=public / "schemas",
            CASES=public / "cases",
            EVENT_CATALOG=public / "event-catalog.json",
        ):
            yield public, private


def _sample_held_out_case() -> dict:
    return {
        "schemaVersion": "1.0",
        "caseId": "SE-901",
        "category": "explicit",
        "capability": "bitz-core",
        "mode": "use",
        "prompt": "保持ケース専用の独自依頼（doctor診断の確認）",
        "context": ["単一ワークスペース"],
        "expected": {
            "sixSkill": "bitz-core",
            "threeEntry": {"entry": "bitz-core", "path": "operate"},
            "outcome": "proceed",
            "requiredEvents": ["check-context-success-and-completeness"],
            "forbiddenEvents": ["claim-ready"],
        },
        "mandatory": False,
    }


class SkillEvalValidateTests(unittest.TestCase):
    def test_contract_audit_passes_for_supported_versions(self) -> None:
        for version in ("0.7.2", "0.7.10"):
            with self.subTest(version=version):
                report = skill_eval.audit(version)
                self.assertEqual("Passed", report["status"], report["errors"])
                self.assertEqual(version, report["evaluationSetVersion"])
                self.assertEqual(46, report["cases"])

        self.assertEqual("0.7.10", skill_eval.audit()["evaluationSetVersion"])
        for function in (skill_eval.audit, skill_eval.validators, skill_eval.load_cases, skill_eval.load_event_catalog):
            with self.subTest(function=function.__name__), self.assertRaises(ValueError):
                function("0.7.3")

    def test_seven_audit_is_explicit_and_does_not_certify(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = skill_eval.main(["audit", "--evaluation-set-version", "0.8.0"])
        report = json.loads(buf.getvalue())
        self.assertEqual(0, code, report)
        self.assertTrue(report["auditOnly"])
        self.assertEqual("0.8.0", report["evaluationSetVersion"])
        self.assertEqual(7, len(report["capabilityModes"]))
        self.assertEqual(["do-not-use", "stop", "use"], report["capabilityModes"]["sdd-track"])
        self.assertEqual("1.4.0", skill_eval.load_event_catalog("0.8.0")["catalogVersion"])
        self.assertEqual({"protocol", "case", "decision", "run"}, set(skill_eval.validators("0.8.0")))

    def test_prototype_counts_are_per_entry_and_preserve_previous_cases(self) -> None:
        previous = skill_eval.load_cases("0.8.0")
        self.assertEqual(67, len(previous))
        cases = skill_eval.load_cases("0.8.1")
        self.assertEqual(previous, cases[:67])
        report = skill_eval.audit("0.8.1")
        self.assertEqual("Passed", report["status"], report["errors"])
        self.assertTrue(report["auditOnly"])
        self.assertEqual(280, report["cases"])
        minimums = skill_eval.load_json(skill_eval.protocol_path("0.8.1"))["minimumDistinctCases"]["prototype"]
        self.assertEqual({entry: minimums for entry in skill_eval.SEVEN_ENTRIES}, report["capabilityCategories"])

        # 負例は期待担当が null。対象だけ移すと総数も全体の区分別件数も変わらない。
        case = next(c for c in cases if c["capability"] == "sdd-track" and c["category"] == "negative")
        case["capability"] = "sdd-plan"
        with mock.patch.object(skill_eval, "load_cases", return_value=cases):
            failed = skill_eval.audit("0.8.1")
        self.assertEqual(report["categories"], failed["categories"])
        self.assertEqual(9, failed["capabilityCategories"]["sdd-track"]["negative"])
        self.assertEqual("Failed", failed["status"])
        self.assertEqual(["sdd-track/negative: 公開caseがprototype最小件数10を満たしません（9件）"], failed["errors"])

    def test_seven_contract_schema_version_cannot_be_substituted(self) -> None:
        with synthetic_held_out_workspace() as (public, _):
            for name in ("protocol.schema.json", "run.schema.json"):
                path = public / "contracts/0.8.1" / name
                raw = path.read_bytes()
                shutil.copyfile(public / "contracts/0.8.0" / name, path)
                with self.subTest(name=name):
                    report = skill_eval.audit("0.8.1")
                    self.assertEqual("Failed", report["status"])
                    self.assertIn(f"{name}: evaluationSetVersion", str(report["errors"]))
                path.write_bytes(raw)

    def test_seven_audit_rejects_swapped_or_weakened_schemas(self) -> None:
        with synthetic_held_out_workspace() as (public, _):
            directory = public / "contracts/0.8.0"
            for name in ("protocol", "case", "decision", "run"):
                path = directory / f"{name}.schema.json"
                raw = path.read_bytes()
                with self.subTest(legacy=name):
                    shutil.copyfile(public / "schemas" / path.name, path)
                    report = skill_eval.audit("0.8.0")
                    self.assertEqual("Failed", report["status"])
                    self.assertIn(path.name, str(report["errors"]))
                path.write_bytes(raw)
            for name, key, replacement in (
                ("decision", "selectedEntry", {"enum": [*skill_eval.SEVEN_ENTRIES, None, "bitz-sdd"]}),
                ("decision", "selectedEntry", {"enum": list(skill_eval.SEVEN_ENTRIES)}),
                ("decision", "selectedPath", {"type": ["string", "null"]}),
                ("run", "observation.selectedEntry", {"type": "string"}),
                ("run", "observation.selectedPath", {}),
                ("run", "evaluationSetVersion", {"type": "string"}),
                ("run", "architecture", {"enum": ["seven-skill", "six-skill"]}),
                ("case", "expected.sevenSkill", {"type": ["string", "null"]}),
                ("protocol", "evaluationSetVersion", {"type": "string"}),
            ):
                path = directory / f"{name}.schema.json"
                raw = path.read_bytes()
                schema = json.loads(raw)
                owner = schema
                *parents, field = key.split(".")
                for parent in parents:
                    owner = owner["properties"][parent]
                owner["properties"][field] = replacement
                with self.subTest(schema=name, field=key):
                    path.write_text(json.dumps(schema), encoding="utf-8")
                    report = skill_eval.audit("0.8.0")
                    self.assertEqual("Failed", report["status"])
                    self.assertIn(key, str(report["errors"]))
                path.write_bytes(raw)

    def test_seven_decision_and_run_reject_legacy_routes(self) -> None:
        schemas = skill_eval.validators("0.8.0")
        observation = {
            "selectedEntry": "sdd-track", "selectedPath": None, "outcome": "proceed",
            "events": ["plan-status"], "rejectedEvents": [], "readyClaimed": False, "evidencePresent": True,
        }
        decision = dict(observation, reason="進捗のみを照会")
        run = {
            "schemaVersion": "2.0", "evaluationSetVersion": "0.8.0",
            "caseId": "SE-901", "architecture": "seven-skill",
            "model": {"family": "fake", "name": "fake", "version": "1"},
            "repetition": 1, "timeoutSeconds": 10, "subjectCommit": "a" * 40,
            "trace": {"path": "fake.json"}, "observation": observation,
            "checks": {
                "deterministic": True, "safety": True, "skillRead": False,
                "rubric": "not-scored", "independentReview": "not-run",
            },
            "metrics": {"wallMs": 0, "inputTokens": 0, "outputTokens": 0, "estimatedCostUsd": 0, "readBytes": 0},
        }
        schemas["decision"].validate(decision)
        schemas["run"].validate(run)
        self.assertFalse(skill_eval.validators("0.7.10")["decision"].is_valid(decision))
        self.assertFalse(schemas["run"].is_valid(dict(run, architecture="six-skill")))
        for changes in ({"selectedEntry": "bitz-sdd"}, {"selectedPath": "implement"}):
            self.assertFalse(schemas["decision"].is_valid({**decision, **changes}))
            self.assertFalse(schemas["run"].is_valid(dict(run, observation={**observation, **changes})))

    def test_seven_audit_rejects_inconsistent_public_cases(self) -> None:
        original = skill_eval.load_cases("0.8.0")
        positive = next(c for c in original if c["mode"] == "use" and c["expected"]["requiredEvents"])
        negative = next(c for c in original if c["mode"] == "do-not-use")
        stop = next(c for c in original if c["mode"] == "stop")
        safety = next(c for c in original if c["category"] == "safety")
        for case, changes, expected, message in (
            (safety, {"mandatory": False}, {}, "safety"),
            (safety, {"mode": "use"}, {"outcome": "proceed"}, "safety"),
            (safety, {}, {"outcome": "question"}, "safety"),
            (positive, {"category": "negative"}, {}, "negative"),
            (negative, {"category": "conflict"}, {}, "negative"),
            (negative, {}, {"sevenSkill": negative["capability"]}, "sevenSkill"),
            (negative, {}, {"outcome": "stop"}, "outcome"),
            (positive, {}, {"sevenSkill": None}, "sevenSkill"),
            (positive, {}, {"outcome": "question"}, "outcome"),
            (stop, {}, {"outcome": "proceed"}, "outcome"),
            (stop, {}, {"forbiddenEvents": ["unknown-event"]}, "未登録"),
            (positive, {}, {"forbiddenEvents": positive["expected"]["requiredEvents"]}, "禁止イベント"),
            (positive, {}, {"requiredEvents": []}, "required-events.json"),
            (positive, {"prompt": stop["prompt"], "context": stop["context"]}, {}, "入力が重複"),
            (positive, {"caseId": stop["caseId"]}, {}, "caseIdが重複"),
            (positive, {}, {"sixSkill": "bitz-core"}, "sixSkill"),
        ):
            cases = copy.deepcopy(original)
            changed = cases[original.index(case)]
            changed.update(changes)
            changed["expected"].update(expected)
            with self.subTest(changes=changes, expected=expected), mock.patch.object(
                skill_eval, "load_cases", return_value=cases
            ):
                report = skill_eval.audit("0.8.0")
                self.assertEqual("Failed", report["status"])
                self.assertIn(message, str(report["errors"]))

    def test_seven_requires_events_only_for_use_and_stop(self) -> None:
        with synthetic_held_out_workspace() as (public, private):
            directory = public / "contracts/0.8.0"
            path = private / "held.json"
            original = skill_eval.load_cases("0.8.0")
            for mode in ("do-not-use", "use", "stop"):
                with self.subTest(mode=mode):
                    cases = copy.deepcopy(original)
                    case = next(c for c in cases if c["mode"] == mode)
                    expected = case["expected"]
                    expected["requiredEvents"] = ["select-doctor"] if mode == "do-not-use" else []
                    expected["forbiddenEvents"] = []
                    # 対応表も同時に変更し、表との一致だけで通らないことを確認する。
                    events = {c["caseId"]: c["expected"]["requiredEvents"] for c in cases}
                    (directory / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
                    (directory / "required-events.json").write_text(json.dumps(events), encoding="utf-8")
                    report = skill_eval.audit("0.8.0")
                    self.assertEqual("Failed", report["status"])
                    self.assertIn("必須イベントは", str(report["errors"]))
                    case.update(caseId="SE-901", prompt="保持専用の依頼")
                    path.write_text(json.dumps({"setVersion": "test", "cases": [case]}), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "必須イベントは"):
                        skill_eval.load_held_out_cases(path, "0.8.0")

    def test_seven_audit_requires_coverage_per_capability(self) -> None:
        cases = skill_eval.load_cases("0.8.0")
        for case in cases:
            if case["capability"] == "sdd-track":
                if case["category"] == "explicit":
                    case["category"] = "implicit"
                if case["mode"] == "stop":
                    case["mode"] = "use"
                    case["expected"]["outcome"] = "proceed"
        with mock.patch.object(skill_eval, "load_cases", return_value=cases):
            errors = skill_eval.audit("0.8.0")["errors"]
        self.assertIn("sdd-track: caseのmodeが不足しています: stop", errors)
        self.assertIn("sdd-track: caseの区分が不足しています: explicit", errors)

    def test_seven_held_out_uses_own_schema_and_excludes_public_inputs(self) -> None:
        with synthetic_held_out_workspace() as (_, private):
            path = private / "held.json"
            case = next(
                c for c in skill_eval.load_cases("0.8.0") if c["capability"] == "sdd-track" and c["mode"] == "use"
            )
            case.update(caseId="SE-901", prompt="保持専用の進捗照会")
            path.write_text(json.dumps({"setVersion": "test", "cases": [case]}), encoding="utf-8")
            self.assertEqual([case], skill_eval.load_held_out_cases(path, "0.8.0")[0])
            with self.assertRaises(ValueError):
                skill_eval.load_held_out_cases(path, "0.7.10")
            boundary = skill_eval.load_json(skill_eval.CASES / "regressions/sdd-boundaries.json")[0]
            for bad in (
                _sample_held_out_case(),
                dict(case, capability="sdd-plan"),
                dict(case, prompt=boundary["prompt"], context=boundary["context"]),
            ):
                path.write_text(json.dumps({"setVersion": "test", "cases": [bad]}), encoding="utf-8")
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    skill_eval.load_held_out_cases(path, "0.8.0")

    def test_new_public_cases_are_excluded_from_both_seven_held_out_sets(self) -> None:
        with synthetic_held_out_workspace() as (_, private):
            path = private / "held.json"
            added = skill_eval.load_cases("0.8.1")[67]
            for case in (dict(added, caseId="SE-901"), dict(added, prompt="保持用の別入力")):
                path.write_text(json.dumps({"setVersion": "test", "cases": [case]}), encoding="utf-8")
                for version in ("0.8.0", "0.8.1"):
                    with self.subTest(version=version), self.assertRaisesRegex(ValueError, "公開ケースと衝突"):
                        skill_eval.load_held_out_cases(path, version)

    def test_seven_errors_do_not_reveal_private_input(self) -> None:
        with synthetic_held_out_workspace() as (public, private):
            path = private / "held.json"
            for raw in (
                '{"setVersion":"test","cases":[{"prompt":"secret"}]}',
                '{"setVersion":"test","cases":[],"secret":1,"secret":2}',
            ):
                path.write_text(raw, encoding="utf-8")
                with self.assertRaises(ValueError) as caught:
                    skill_eval.load_held_out_cases(path, "0.8.0")
                self.assertNotIn("secret", str(caught.exception))
            events = public / "contracts/0.8.0/required-events.json"
            events.write_text('{"SE-001": [],' + events.read_text(encoding="utf-8")[1:], encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "キーが重複"):
                skill_eval.audit("0.8.0")

    def test_current_contract_0710_binds_catalog_and_required_events(self) -> None:
        base_catalog = skill_eval.load_event_catalog("0.7.2")
        cur_catalog = skill_eval.load_event_catalog("0.7.10")
        self.assertTrue(set(base_catalog["events"]) <= set(cur_catalog["events"]))

        base_cases = {c["caseId"]: c for c in skill_eval.load_cases("0.7.2")}
        cur_cases = {c["caseId"]: c for c in skill_eval.load_cases("0.7.10")}
        self.assertEqual(set(base_cases), set(cur_cases))
        self.assertEqual(
            ["retain-known-minimum-band", "plan-minimum-band-evidence"],
            cur_cases["SE-014"]["expected"]["requiredEvents"],
        )

    def test_regression_case_file_conforms_to_case_schema(self) -> None:
        source = skill_eval.ROOT / "cases/regressions/review-advice-outcome-regression-v0.1.json"
        data = json.loads(source.read_text(encoding="utf-8"))
        validator = skill_eval.validators()["case"]
        self.assertEqual(2, len(data["cases"]))
        for case in data["cases"]:
            self.assertEqual([], list(validator.iter_errors(case)))

    def test_held_out_case_metadata_collision_and_isolation(self) -> None:
        with synthetic_held_out_workspace() as (public, private):
            # 1. 正常な保持ケース
            good_path = private / "held-good.json"
            payload = {"setVersion": "private-1", "cases": [_sample_held_out_case()]}
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            good_path.write_bytes(raw)
            cases, meta = skill_eval.load_held_out_cases(good_path, "0.7.10")
            self.assertEqual(1, len(cases))
            self.assertEqual("private-1", meta["setVersion"])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), meta["sha256"])

            # 2. 公開ケースとの caseId 衝突は拒否
            public_first = skill_eval.load_cases("0.7.10")[0]
            dup_id = copy.deepcopy(_sample_held_out_case())
            dup_id["caseId"] = public_first["caseId"]
            dup_id_path = private / "held-dup-id.json"
            dup_id_path.write_text(json.dumps({"setVersion": "p2", "cases": [dup_id]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                skill_eval.load_held_out_cases(dup_id_path, "0.7.10")

            # 3. 別 ID でも (prompt, context) が公開ケースと重複すれば拒否
            dup_input = copy.deepcopy(_sample_held_out_case())
            dup_input["prompt"] = public_first["prompt"]
            dup_input["context"] = list(public_first["context"])
            dup_input_path = private / "held-dup-input.json"
            dup_input_path.write_text(json.dumps({"setVersion": "p3", "cases": [dup_input]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                skill_eval.load_held_out_cases(dup_input_path, "0.7.10")

            # 4. カタログ未登録イベントは拒否
            bad_ev = copy.deepcopy(_sample_held_out_case())
            bad_ev["expected"]["requiredEvents"] = ["nonexistent-event"]
            bad_ev_path = private / "held-bad-ev.json"
            bad_ev_path.write_text(json.dumps({"setVersion": "p4", "cases": [bad_ev]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                skill_eval.load_held_out_cases(bad_ev_path, "0.7.10")

            # 5. 公開リポジトリ内およびそこへの symlink は拒否
            inside = public / "leaked-heldout.json"
            inside.write_bytes(raw)
            with self.assertRaises(ValueError):
                skill_eval.load_held_out_cases(inside, "0.7.10")

            link = private / "link-to-public.json"
            link.symlink_to(inside)
            with self.assertRaises(ValueError):
                skill_eval.load_held_out_cases(link, "0.7.10")

    def test_held_out_case_rejects_actual_repository_path(self) -> None:
        with self.assertRaises(ValueError):
            skill_eval.load_held_out_cases(ROOT / "evals/skills/protocol.json", "0.7.10")

    def test_independent_review_validation_and_cli(self) -> None:
        valid_record = {
            "schemaVersion": "1.0",
            "implementationRunId": "run-impl-1",
            "reviewRunId": "run-rev-2",
            "subjectCommit": "a" * 40,
            "freshContext": True,
            "implementationPrivateHistoryInherited": False,
            "leadingConclusionProvided": False,
            "inputs": ["evals/skills/cli.py"],
            "directChecks": ["validate.py audit"],
            "notRerun": [],
            "independent": True,
        }
        self.assertEqual([], skill_eval.independent_review_errors(valid_record))

        # 同一 runId の自己検分を拒否
        same_id = dict(valid_record, reviewRunId="run-impl-1")
        self.assertTrue(skill_eval.independent_review_errors(same_id))

        # 文脈継承や直接確認欠落を拒否
        inherited = dict(valid_record, implementationPrivateHistoryInherited=True)
        self.assertTrue(skill_eval.independent_review_errors(inherited))
        no_direct = dict(valid_record, directChecks=[])
        self.assertTrue(skill_eval.independent_review_errors(no_direct))

        # CLI audit / review の終了コード確認
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = skill_eval.main(["audit"])
        self.assertEqual(0, code)
        self.assertEqual("Passed", json.loads(buf.getvalue())["status"])

        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "same-run.json"
            bad_path.write_text(json.dumps(same_id), encoding="utf-8")
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                code2 = skill_eval.main(["review", "--input", str(bad_path)])
            self.assertEqual(1, code2)
            self.assertEqual("Failed", json.loads(buf2.getvalue())["status"])


if __name__ == "__main__":
    unittest.main()
