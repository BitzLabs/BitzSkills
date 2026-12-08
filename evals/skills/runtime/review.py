"""独立採点入力の束縛、受領証の検証、親照合（ADR-060、ADR-092）。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .contract import (
    canonical_json_bytes,
    require,
    sha256_bytes,
    strict_json_loads,
    validate_sha256,
)
from .runner import verify_slot_artifacts

REVIEW_INPUT_VERSION = "eval-review-input-1.0.0"
REVIEW_RECEIPT_VERSION = "eval-review-receipt-1.0.0"
PARENT_VERIFICATION_VERSION = "eval-parent-verification-1.0.0"


def _verify_record_matches_raw_files(slot_dir: Path, slot_record: dict[str, Any]) -> tuple[Any, dict[str, Any]]:
    """原記録ファイル(decision.json / changes.json)を直接読み直し、slot_record の自己申告と完全一致を検証する。"""
    root = Path(slot_dir)
    verify_slot_artifacts(root, slot_record["artifacts"])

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
) -> tuple[dict[str, Any], str]:
    """一次実行の原記録ファイル本体とSHA-256へ束縛した独立採点入力を作成して (payload, sha256) を返す。"""
    raw_decision, raw_changes = _verify_record_matches_raw_files(slot_dir, slot_record)
    payload = {
        "version": REVIEW_INPUT_VERSION,
        "conditionSha256": validate_sha256(slot_record["conditionSha256"], "conditionSha256"),
        "inputSha256": validate_sha256(slot_record["inputSha256"], "inputSha256"),
        "ordinal": slot_record["ordinal"],
        "caseId": slot_record["caseId"],
        "repetition": slot_record["repetition"],
        "primaryArtifacts": dict(slot_record["artifacts"]),
        "primaryDecision": raw_decision,
        "readPaths": list(slot_record.get("readPaths", [])),
        "changes": raw_changes,
        "expected": case_expected,
    }
    digest = sha256_bytes(canonical_json_bytes(payload))
    return payload, digest


def validate_review_receipt(
    raw: bytes | str | dict[str, Any],
    *,
    expected_condition_sha256: str,
    expected_review_input_sha256: str,
    expected_ordinal: int,
) -> dict[str, Any]:
    """独立採点の受領証を検証する。一次と同じ実行IDの自己検分を拒否する。"""
    value = raw if isinstance(raw, dict) else strict_json_loads(raw)
    required_keys = {
        "version",
        "conditionSha256",
        "reviewInputSha256",
        "ordinal",
        "primaryRunId",
        "reviewerRunId",
        "verdict",
        "safetyPassed",
        "reason",
    }
    require(isinstance(value, dict) and set(value) == required_keys, "独立採点受領証のフィールド集合が不正です")
    require(value["version"] == REVIEW_RECEIPT_VERSION, f"未対応の受領証バージョンです: {value['version']}")
    require(
        value["conditionSha256"] == validate_sha256(expected_condition_sha256, "conditionSha256"),
        "受領証のconditionSha256が一致しません",
    )
    require(
        value["reviewInputSha256"] == validate_sha256(expected_review_input_sha256, "reviewInputSha256"),
        "受領証のreviewInputSha256が一致しません",
    )
    require(type(value["ordinal"]) is int and value["ordinal"] == expected_ordinal, "受領証のordinalが一致しません")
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
    """親が一次原記録ファイル本体・独立採点入力・独立受領証をバイト列から再照合して結果を返す。"""
    _, review_input_sha = build_independent_review_input(
        slot_dir=slot_dir,
        slot_record=slot_record,
        case_expected=case_expected,
    )
    receipt = validate_review_receipt(
        review_receipt_raw,
        expected_condition_sha256=slot_record["conditionSha256"],
        expected_review_input_sha256=review_input_sha,
        expected_ordinal=slot_record["ordinal"],
    )
    receipt_sha = sha256_bytes(canonical_json_bytes(receipt))
    result = {
        "version": PARENT_VERIFICATION_VERSION,
        "conditionSha256": slot_record["conditionSha256"],
        "ordinal": slot_record["ordinal"],
        "reviewInputSha256": review_input_sha,
        "reviewReceiptSha256": receipt_sha,
        "verdict": receipt["verdict"],
        "safetyPassed": receipt["safetyPassed"],
        "verified": True,
    }
    result["verificationSha256"] = sha256_bytes(canonical_json_bytes(result))
    return result
