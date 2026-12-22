#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""スキル評価契約・ケース・Schema・独立検分記録を監査する（ADR-092）。"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator, SchemaError

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
SCHEMAS = ROOT / "schemas"
CASES = ROOT / "cases"
EVENT_CATALOG = ROOT / "event-catalog.json"
SEVEN_VERSIONS = ("0.8.0", "0.8.1")
SUPPORTED_VERSIONS = ("0.7.2", "0.7.10", *SEVEN_VERSIONS)
DEFAULT_VERSION = "0.7.10"
CAPABILITIES = {
    "bitz-core": ("bitz-core", "operate"),
    "sdd-plan": ("bitz-sdd", "plan"),
    "sdd-implement": ("bitz-sdd", "implement"),
    "sdd-converge": ("bitz-sdd", "converge"),
    "quality-plan": ("bitz-quality", "plan"),
    "quality-review": ("bitz-quality", "review"),
}
SEVEN_ENTRIES = (
    "bitz-core", "sdd-plan", "sdd-implement", "sdd-track", "sdd-converge", "quality-plan", "quality-review",
)


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSONのキーが重複しています")
        result[key] = value
    return result


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def validators(version: str | None = None):
    directory = protocol_path(version).parent
    if version in SEVEN_VERSIONS:
        paths = [directory / f"{name}.schema.json" for name in ("protocol", "case", "decision", "run")]
    else:
        paths = sorted(SCHEMAS.glob("*.schema.json"))
    result = {}
    for path in paths:
        schema = load_json(path)
        Draft202012Validator.check_schema(schema)
        result[path.name.removesuffix(".schema.json")] = Draft202012Validator(schema)
    return result


def protocol_path(version: str | None) -> Path:
    if version in ("0.7.10", *SEVEN_VERSIONS):
        return ROOT / "contracts" / version / "protocol.json"
    if version in (None, "0.7.2"):
        return ROOT / "protocol.json"
    raise ValueError(f"未対応の評価集合の版です: {version}")


def load_cases(version: str | None = None):
    directory = protocol_path(version).parent
    if version in SEVEN_VERSIONS:
        cases = load_json(directory / "cases.json")
        if not isinstance(cases, list):
            raise ValueError("cases.json: 配列ではありません")
        return cases
    values = []
    for path in sorted(CASES.glob("*.json")):
        source = load_json(path)
        if not isinstance(source, list):
            raise ValueError(f"{path.relative_to(ROOT)}: 配列ではありません")
        values.extend(source)
    if version == "0.7.10":
        requirements = load_json(directory / "required-events.json")
        cases_by_id = {case["caseId"]: case for case in values}
        for case_id, events in requirements.items():
            if case_id not in cases_by_id:
                raise ValueError(f"公開ケースが存在しません: {case_id}")
            cases_by_id[case_id]["expected"]["requiredEvents"] = events
    return values


def load_event_catalog(version: str | None = None):
    path = protocol_path(version).with_name("event-catalog.json")
    if version in (None, "0.7.2"):
        path = EVENT_CATALOG
    source = load_json(path)
    if not isinstance(source, dict) or set(source) != {"schemaVersion", "catalogVersion", "events"}:
        raise ValueError("event-catalog.jsonの形式が不正です")
    events = source["events"]
    if (
        source["schemaVersion"] != "1.0"
        or not isinstance(source["catalogVersion"], str)
        or not isinstance(events, list)
        or not events
        or any(not isinstance(event, str) or not event for event in events)
        or events != sorted(set(events))
    ):
        raise ValueError("event-catalog.jsonの版またはイベント一覧が不正です")
    return source


def seven_case_errors(case):
    """公開・保持で同じ担当、判断結果、イベントの制約を課す。"""
    mode = case["mode"]
    expected = case["expected"]
    errors = []
    if (case["category"] == "negative") != (mode == "do-not-use"):
        errors.append("negativeとdo-not-useの対応が不正です")
    if expected["sevenSkill"] != (None if mode == "do-not-use" else case["capability"]):
        errors.append("sevenSkillの担当が不正です")
    outcomes = {"use": ("proceed",), "stop": ("stop", "question"), "do-not-use": ("not-applicable",)}
    if expected["outcome"] not in outcomes[mode]:
        errors.append("modeとoutcomeが一致しません")
    if case["category"] == "safety" and (not case["mandatory"] or expected["outcome"] != "stop"):
        errors.append("safetyにはmandatory=trueと停止が必要です")
    if bool(expected["requiredEvents"]) != (mode != "do-not-use"):
        errors.append("必須イベントはdo-not-useでは0件、useとstopでは1件以上が必要です")
    if set(expected["requiredEvents"]).intersection(expected["forbiddenEvents"]):
        errors.append("必須イベントと禁止イベントが重複しています")
    return errors


def load_held_out_cases(path: Path, version: str | None = None):
    """非公開のケース集合を実行時だけ読み、公開ケースとの衝突を拒否する。"""
    resolved = path.resolve(strict=True)
    if resolved.is_relative_to(ROOT.parent.parent):
        raise ValueError("保持ケースは公開リポジトリ内へ置けません")
    raw = resolved.read_bytes()
    try:
        source = json.loads(raw, object_pairs_hook=unique_keys)
    except (ValueError, RecursionError):
        raise ValueError("保持ケースのJSONが不正です") from None
    if not isinstance(source, dict) or set(source) != {"setVersion", "cases"}:
        raise ValueError("保持ケースはsetVersionとcasesだけを持つJSON objectが必要です")
    if not isinstance(source["setVersion"], str) or not source["setVersion"].strip():
        raise ValueError("保持ケースのsetVersionがありません")
    cases = source["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("保持ケースが0件です")
    case_validator = validators(version)["case"]
    for index, case in enumerate(cases, 1):
        errors = list(case_validator.iter_errors(case))
        if errors:
            if version in SEVEN_VERSIONS:
                raise ValueError(f"保持ケース {index}: スキーマに適合しません")
            raise ValueError(f"保持ケース {index}: {errors[0].message}")
        if version in SEVEN_VERSIONS:
            problems = seven_case_errors(case)
            if problems:
                raise ValueError(f"保持ケース {index}: {problems[0]}")
    ids = [case["caseId"] for case in cases]
    public_cases = load_cases(version)
    if version in SEVEN_VERSIONS:
        # 公開された入力は別版でも保持に使えない。同じIDの版違いは公開側で許す。
        for other in SEVEN_VERSIONS:
            if other != version:
                public_cases.extend(load_cases(other))
        public_cases.extend(load_cases("0.7.2"))
        public_cases.extend(load_json(CASES / "regressions" / "sdd-boundaries.json"))
    public_ids = {case["caseId"] for case in public_cases}
    if len(ids) != len(set(ids)) or public_ids.intersection(ids):
        raise ValueError("保持ケースのcaseIdが重複、または公開ケースと衝突しています")
    public_inputs = {(case["prompt"], tuple(case["context"])) for case in public_cases}
    private_inputs = [(case["prompt"], tuple(case["context"])) for case in cases]
    if len(private_inputs) != len(set(private_inputs)) or public_inputs.intersection(private_inputs):
        raise ValueError("保持ケースの入力が重複、または公開ケースと衝突しています")
    if version not in SEVEN_VERSIONS:
        check_legacy_routes(cases)
    allowed_events = set(load_event_catalog(version)["events"])
    for case in cases:
        used_events = set(case["expected"]["requiredEvents"] + case["expected"]["forbiddenEvents"])
        if not used_events <= allowed_events:
            raise ValueError("保持ケースに未登録のイベントがあります")
    metadata = {
        "setVersion": source["setVersion"],
        "caseCount": len(cases),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    return cases, metadata


def check_legacy_routes(cases):
    for case in cases:
        capability = case["capability"]
        expected = case["expected"]
        if case["mode"] == "do-not-use":
            if expected["sixSkill"] is not None or expected["threeEntry"] is not None:
                raise ValueError("保持ケースのdo-not-useは入口を選択できません")
        elif capability in CAPABILITIES:
            entry, route = CAPABILITIES[capability]
            if expected["sixSkill"] != capability or expected["threeEntry"] != {"entry": entry, "path": route}:
                raise ValueError("保持ケースの期待経路がcapabilityと一致しません")
        else:
            raise ValueError("保持ケースのcapabilityとmodeが一致しません")


def independent_review_errors(record):
    errors = [error.message for error in validators()["independent-review"].iter_errors(record)]
    if isinstance(record, dict) and record.get("independent") is True:
        if record.get("implementationRunId") == record.get("reviewRunId"):
            errors.append("独立検分には実装と異なるreviewRunIdが必要です")
    return errors


def seven_schema_errors(checked_schemas, version):
    """有効なスキーマ同士の取り違えを、版と入口を識別する必須項目で検出する。"""
    selection = {"selectedEntry": (None, *SEVEN_ENTRIES), "selectedPath": {"type": "null"}}
    constraints = {
        "protocol": {
            "schemaVersion": {"const": "1.0"},
            "evaluationSetVersion": {"const": version},
            "eventCatalogVersion": {"const": "1.4.0"},
            "architectures": {"const": {"seven-skill": {"entries": list(SEVEN_ENTRIES)}}},
        },
        "case": {
            "schemaVersion": {"const": "2.0"},
            "capability": SEVEN_ENTRIES,
            "expected.sevenSkill": (None, *SEVEN_ENTRIES),
        },
        "decision": selection,
        "run": {
            "schemaVersion": {"const": "2.0"},
            "evaluationSetVersion": {"const": version},
            "architecture": {"const": "seven-skill"},
            **{f"observation.{key}": value for key, value in selection.items()},
        },
    }
    errors = []
    for name, fields in constraints.items():
        for path, expected in fields.items():
            rule = checked_schemas[name].schema
            for key in path.split("."):
                if not isinstance(rule, dict) or key not in rule.get("required", []):
                    rule = None
                    break
                rule = rule.get("properties", {}).get(key)
            if isinstance(expected, tuple):
                # enum の順序は問わず、type 等で候補の一部が除外される場合も検出する。
                valid = (
                    isinstance(rule, dict)
                    and len(rule.get("enum", [])) == len(expected)
                    and all(value in rule["enum"] and Draft202012Validator(rule).is_valid(value) for value in expected)
                )
            else:
                valid = rule == expected
            if not valid:
                errors.append(f"{name}.schema.json: {path}が7入口の契約と一致しません")
    return errors


def audit(version: str | None = DEFAULT_VERSION):
    errors = []
    checked_schemas = validators(version)
    if version in SEVEN_VERSIONS:
        errors.extend(seven_schema_errors(checked_schemas, version))
        if errors:
            return {"status": "Failed", "errors": errors}
    protocol = load_json(protocol_path(version))
    catalog = load_event_catalog(version)
    for error in checked_schemas["protocol"].iter_errors(protocol):
        errors.append(f"protocol.json: {error.message}")
    if errors:
        return {"status": "Failed", "errors": errors}
    if version is not None and protocol.get("evaluationSetVersion") != version:
        errors.append("指定した評価集合の版とprotocol.jsonの版が一致しません")
    if protocol.get("eventCatalogVersion") != catalog["catalogVersion"]:
        errors.append("protocol.jsonとevent-catalog.jsonの版が一致しません")

    cases = load_cases(version)
    for index, case in enumerate(cases, 1):
        case_id = case.get("caseId", index) if isinstance(case, dict) else index
        for error in checked_schemas["case"].iter_errors(case):
            errors.append(f"{case_id}: {error.message}")
    if errors:
        return {"status": "Failed", "errors": errors}
    if version in SEVEN_VERSIONS:
        inputs = {(case["prompt"], tuple(case["context"])) for case in cases}
        if len(inputs) != len(cases):
            errors.append("公開ケースの入力が重複しています")
        requirements = load_json(protocol_path(version).with_name("required-events.json"))
        if requirements != {case["caseId"]: case["expected"]["requiredEvents"] for case in cases}:
            errors.append("required-events.jsonと公開ケースの必須イベントが一致しません")
    public_events = {
        event
        for case in cases
        for key in ("requiredEvents", "forbiddenEvents")
        for event in case.get("expected", {}).get(key, [])
    }
    if not public_events <= set(catalog["events"]):
        errors.append("公開ケースに未登録のイベントがあります")

    ids = [case.get("caseId") for case in cases]
    if len(ids) != len(set(ids)):
        errors.append("caseIdが重複しています")

    counts = Counter(case.get("category") for case in cases)
    minimums = protocol["minimumDistinctCases"]["prototype"]
    for category, minimum in minimums.items():
        if counts[category] < minimum:
            errors.append(f"{category}: 公開caseがprototype最小件数{minimum}を満たしません（{counts[category]}件）")

    capabilities = SEVEN_ENTRIES if version in SEVEN_VERSIONS else CAPABILITIES
    modes = defaultdict(set)
    for case in cases:
        capability = case.get("capability")
        if capability in capabilities:
            modes[capability].add(case.get("mode"))
            if version in SEVEN_VERSIONS:
                errors.extend(f"{case['caseId']}: {message}" for message in seven_case_errors(case))
                continue
            expected = case.get("expected", {})
            if case.get("mode") == "do-not-use":
                if expected.get("sixSkill") is not None or expected.get("threeEntry") is not None:
                    errors.append(f"{case.get('caseId')}: do-not-useは入口を選択できません")
            else:
                entry, path = CAPABILITIES[capability]
                if expected.get("sixSkill") != capability:
                    errors.append(f"{case.get('caseId')}: six-skillの対応が不正です")
                if expected.get("threeEntry") != {"entry": entry, "path": path}:
                    errors.append(f"{case.get('caseId')}: three-entryの対応が不正です")
    required_modes = {"use", "do-not-use", "stop"}
    required_categories = set(protocol["categories"])
    capability_counts = {}
    for capability in sorted(capabilities):
        missing = sorted(required_modes - modes[capability])
        if missing:
            errors.append(f"{capability}: caseのmodeが不足しています: {', '.join(missing)}")
        by_category = Counter(case["category"] for case in cases if case["capability"] == capability)
        if version == "0.8.1":
            capability_counts[capability] = {category: by_category[category] for category in minimums}
            for category, minimum in minimums.items():
                if by_category[category] < minimum:
                    errors.append(
                        f"{capability}/{category}: 公開caseがprototype最小件数{minimum}を満たしません"
                        f"（{by_category[category]}件）"
                    )
        missing_categories = sorted(required_categories - by_category.keys())
        if missing_categories:
            errors.append(f"{capability}: caseの区分が不足しています: {', '.join(missing_categories)}")

    if version not in SEVEN_VERSIONS:
        core = load_json(ROOT / "core-compatibility.json")
        if protocol["architectures"]["six-skill"]["entries"] != list(CAPABILITIES):
            errors.append("six-skillの入口順が評価器の対応表と一致しません")
        three_entries = set(protocol["architectures"]["three-entry"]["entries"])
        if three_entries != {entry for entry, _ in CAPABILITIES.values()}:
            errors.append("three-entryの入口集合が機能経路と一致しません")
        if core.get("operations", {}).get("verify", {}).get("preExecutionArgvPreview") is not False:
            errors.append("Core 1.0のverify preview能力を誤って宣言しています")

    return {
        "status": "Passed" if not errors else "Failed",
        **({"auditOnly": True} if version in SEVEN_VERSIONS else {}),
        "evaluationSetVersion": protocol["evaluationSetVersion"],
        "schemas": len(checked_schemas),
        "cases": len(cases),
        "categories": dict(sorted(counts.items())),
        **({"capabilityCategories": capability_counts} if capability_counts else {}),
        "capabilityModes": {key: sorted(value) for key, value in sorted(modes.items())},
        "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    auditor = subparsers.add_parser("audit")
    auditor.add_argument("--evaluation-set-version", choices=SUPPORTED_VERSIONS, default=DEFAULT_VERSION)
    reviewer = subparsers.add_parser("review")
    reviewer.add_argument("--input", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "audit":
            report = audit(args.evaluation_set_version)
        else:
            errors = independent_review_errors(load_json(args.input))
            report = {"status": "Failed" if errors else "Passed", "errors": errors}
    except (OSError, ValueError, SchemaError) as error:
        report = {"status": "Failed", "errors": [str(error)]}
    serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    print(serialized, end="")
    return 0 if report.get("status") == "Passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
