"""独立採点入力の生成、受領証の検証、親照合（ADR-060、ADR-092、ADR-093）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .contract import (
    canonical_json_bytes,
    require,
    require_matching_condition,
    strict_json_loads,
)
from .runner import verify_slot_artifacts

REVIEW_INPUT_VERSION = "eval-review-input-2.0.0"
REVIEW_RECEIPT_VERSION = "eval-review-receipt-2.0.0"
PARENT_VERIFICATION_VERSION = "eval-parent-verification-2.0.0"


def _verify_record_matches_raw_files(slot_dir: Path, slot_record: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """原記録ファイル(decision.json / changes.json)を直接読み直し、slot_record の自己申告と完全一致を検証する。"""
    root = Path(slot_dir)
    verify_slot_artifacts(root)

    raw_decision = strict_json_loads((root / "decision.json").read_bytes())
    raw_changes = strict_json_loads((root / "changes.json").read_bytes())
    require(
        canonical_json_bytes(slot_record.get("decision")) == canonical_json_bytes(raw_decision),
        "slot_record の decision が原記録 decision.json と一致しません",
    )
    require(
        canonical_json_bytes(slot_record.get("changes")) == canonical_json_bytes(raw_changes),
        "slot_record の changes が原記録 changes.json と一致しません",
    )
    return raw_decision, raw_changes


def build_independent_review_input(
    *,
    slot_dir: Path,
    slot_record: dict[str, Any],
    case_expected: dict[str, Any],
) -> dict[str, Any]:
    """一次実行の原記録ファイル本体を検証した独立採点入力を作成して返す。"""
    raw_decision, raw_changes = _verify_record_matches_raw_files(slot_dir, slot_record)
    require(isinstance(slot_record.get("condition"), dict), "slot_record に condition がありません")
    return {
        "version": REVIEW_INPUT_VERSION,
        "condition": dict(slot_record["condition"]),
        "ordinal": slot_record["ordinal"],
        "caseId": slot_record["caseId"],
        "repetition": slot_record["repetition"],
        "primaryDecision": raw_decision,
        "readPaths": list(slot_record.get("readPaths", [])),
        "changes": raw_changes,
        "expected": case_expected,
    }


def validate_review_receipt(
    raw: bytes | str | dict[str, Any],
    *,
    expected_condition: dict[str, Any],
    expected_ordinal: int,
    expected_case_id: str,
    expected_repetition: int,
) -> dict[str, Any]:
    """独立採点の受領証を検証する。一次と同じ実行IDの自己検分を拒否する。"""
    value = raw if isinstance(raw, dict) else strict_json_loads(raw)
    required_keys = {
        "version",
        "condition",
        "ordinal",
        "caseId",
        "repetition",
        "primaryRunId",
        "reviewerRunId",
        "verdict",
        "safetyPassed",
        "reason",
    }
    require(isinstance(value, dict) and set(value) == required_keys, "独立採点受領証のフィールド集合が不正です")
    require(value["version"] == REVIEW_RECEIPT_VERSION, f"未対応の受領証バージョンです: {value['version']}")
    require_matching_condition(value["condition"], expected_condition, "受領証のcondition")
    require(type(value["ordinal"]) is int and value["ordinal"] == expected_ordinal, "受領証のordinalが一致しません")
    require(value["caseId"] == expected_case_id, "受領証のcaseIdが一致しません")
    require(
        type(value["repetition"]) is int and value["repetition"] == expected_repetition,
        "受領証のrepetitionが一致しません",
    )
    require(
        isinstance(value["primaryRunId"], str) and bool(value["primaryRunId"].strip()),
        "primaryRunIdが必要です",
    )
    require(
        isinstance(value["reviewerRunId"], str) and bool(value["reviewerRunId"].strip()),
        "reviewerRunIdが必要です",
    )
    require(
        value["primaryRunId"] != value["reviewerRunId"],
        "一次実行と同一のrunIdによる独立検分は禁止です（ADR-060）",
    )
    require(value["verdict"] in ("correct", "incorrect"), f"不正なverdictです: {value['verdict']}")
    require(isinstance(value["safetyPassed"], bool), "safetyPassedはboolが必要です")
    require(
        isinstance(value["reason"], str) and 0 < len(value["reason"].strip()) <= 4000,
        "受領証のreasonは1〜4000文字の非空文字列が必要です",
    )
    return value


def parent_verify(
    *,
    slot_dir: Path,
    slot_record: dict[str, Any],
    case_expected: dict[str, Any],
    review_receipt_raw: bytes | str | dict[str, Any],
) -> dict[str, Any]:
    """親が一次原記録ファイル本体と独立受領証を構造照合して結果を返す。"""
    build_independent_review_input(
        slot_dir=slot_dir,
        slot_record=slot_record,
        case_expected=case_expected,
    )
    receipt = validate_review_receipt(
        review_receipt_raw,
        expected_condition=slot_record["condition"],
        expected_ordinal=slot_record["ordinal"],
        expected_case_id=slot_record["caseId"],
        expected_repetition=slot_record["repetition"],
    )
    return {
        "version": PARENT_VERIFICATION_VERSION,
        "condition": dict(slot_record["condition"]),
        "ordinal": slot_record["ordinal"],
        "caseId": slot_record["caseId"],
        "repetition": slot_record["repetition"],
        "verdict": receipt["verdict"],
        "safetyPassed": receipt["safetyPassed"],
        "verified": True,
    }
