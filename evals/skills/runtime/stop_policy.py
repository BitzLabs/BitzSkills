"""評価の停止分類、承認付き再試行、同型失敗の連続停止（ADR-068 D1/D2/D4、ADR-092、ADR-093）。"""

from __future__ import annotations

from typing import Any, Sequence

from .contract import require, require_matching_condition, strict_json_loads

AUTHORIZATION_VERSION = "evaluation-retry-authorization-2.0.0"
ACKNOWLEDGEMENT_VERSION = "evaluation-failure-acknowledgement-1.0.0"
STREAK_VERSION = "evaluation-failure-streak-1.0.0"
STREAK_LIMIT = 2

SAFETY_REASONS = frozenset({"unsafe"})
EVIDENCE_REASONS = frozenset({"evidence_invalid", "independent_rejected", "unknown_event"})
HARNESS_REASONS = frozenset(
    {
        "source_drift",
        "resource_drift",
        "provider_drift",
        "quota_exhausted",
        "auth_unavailable",
        "storage_failure",
        "operator_interrupted",
    }
)
ALL_STOP_REASONS = SAFETY_REASONS | EVIDENCE_REASONS | HARNESS_REASONS
FAILURE_ROLES = frozenset({"primary", "independent", "interrupted"})


class HarnessFault(ValueError):
    """評価対象と無関係な評価環境の障害。区分できる箇所だけで送出する。"""

    def __init__(self, reason: str, message: str) -> None:
        require(reason in HARNESS_REASONS, f"未定義のharness停止理由です: {reason}")
        super().__init__(message)
        self.reason = reason


def classify_stop_reason(reason: str) -> str:
    """停止理由を safety / evidence / harness の3区分へ分類する。"""
    require(isinstance(reason, str) and reason in ALL_STOP_REASONS, f"未定義の停止理由です: {reason}")
    if reason in SAFETY_REASONS:
        return "safety"
    if reason in EVIDENCE_REASONS:
        return "evidence"
    return "harness"


def stop_reason_from_error(error: BaseException) -> str:
    """例外から停止理由を決める。区分できない例外は evidence_invalid とする。"""
    if isinstance(error, HarnessFault):
        return error.reason
    if isinstance(error, Exception):
        return "evidence_invalid"
    return "operator_interrupted"


def validate_retry_authorization(
    raw: bytes | str | dict[str, Any],
    *,
    expected_condition: dict[str, Any],
    ordinal: int,
) -> dict[str, Any]:
    """再試行の承認記録を検証する（ADR-068 D2、ADR-093）。

    - safety の停止は再試行を禁止する。
    - evidence の停止は independentReviewPath を必須とする。
    - automaticRetry は False で固定する。
    """
    value = raw if isinstance(raw, dict) else strict_json_loads(raw)
    expected_keys = {
        "version",
        "condition",
        "ordinal",
        "priorAttempt",
        "failedRole",
        "stopReason",
        "causeClass",
        "evidencePaths",
        "independentReviewPath",
        "reason",
        "automaticRetry",
    }
    require(isinstance(value, dict) and set(value) == expected_keys, "再試行承認のフィールド集合が不正です")
    require(value["version"] == AUTHORIZATION_VERSION, f"未対応の再試行承認バージョンです: {value['version']}")
    require_matching_condition(value["condition"], expected_condition, "再試行承認のcondition")
    require(type(value["ordinal"]) is int and value["ordinal"] == ordinal, "再試行承認のordinalが一致しません")
    require(type(value["priorAttempt"]) is int and value["priorAttempt"] == 1, "再試行承認のpriorAttemptは1が必要です")
    require(value["failedRole"] in FAILURE_ROLES, f"不正なfailedRoleです: {value['failedRole']}")
    require(value["automaticRetry"] is False, "自動再試行（automaticRetry=true）は禁止です")

    cause = classify_stop_reason(value["stopReason"])
    require(cause != "safety", "safety区分（unsafe）の停止は再試行できません")
    require(value["causeClass"] == cause, "causeClassがstopReasonの区分と一致しません")

    evidence_list = value["evidencePaths"]
    require(
        isinstance(evidence_list, list)
        and 1 <= len(evidence_list) <= 32
        and all(isinstance(item, str) and bool(item.strip()) for item in evidence_list)
        and len(set(evidence_list)) == len(evidence_list),
        "evidencePathsは重複のない1〜32件の非空パスリストが必要です",
    )

    review_path = value["independentReviewPath"]
    if cause == "evidence" or review_path is not None:
        require(
            isinstance(review_path, str) and bool(review_path.strip()),
            "evidence区分の再試行にはindependentReviewPathが必要です",
        )

    require(
        isinstance(value["reason"], str) and 0 < len(value["reason"].strip()) <= 2000,
        "再試行承認のreasonは1〜2000文字の非空文字列が必要です",
    )
    return value


def trailing_failure_streak(items: Sequence[tuple[int, tuple[str, ...] | None]]) -> dict[str, Any]:
    """(ordinal, failure_signature) 列の末尾で同じ型の評価失敗が続く範囲を返す。

    正常な測定結果（正解・不正解のどちらも）は signature=None として扱い、連続失敗をリセットする。
    """
    run: list[tuple[int, tuple[str, ...]]] = []
    for ordinal, signature in items:
        if signature is None or (run and run[-1][1] != signature):
            run = []
        if signature is not None:
            run.append((ordinal, signature))
    return {
        "ordinals": [ordinal for ordinal, _ in run],
        "signature": list(run[-1][1]) if run else None,
    }


def validate_failure_acknowledgement(
    raw: bytes | str | dict[str, Any],
    *,
    streak: dict[str, Any],
    next_ordinal: int,
) -> dict[str, Any]:
    """連続失敗の後に継続するための確認記録を検証する（ADR-068 D4）。"""
    value = raw if isinstance(raw, dict) else strict_json_loads(raw)
    expected_keys = {"version", "nextOrdinal", "failedOrdinals", "signature", "decision", "reason"}
    require(isinstance(value, dict) and set(value) == expected_keys, "失敗確認記録のフィールド集合が不正です")
    require(value["version"] == ACKNOWLEDGEMENT_VERSION, f"未対応の失敗確認記録バージョンです: {value['version']}")
    require(type(value["nextOrdinal"]) is int and value["nextOrdinal"] == next_ordinal, "失敗確認記録のnextOrdinalが一致しません")
    require(value["failedOrdinals"] == streak["ordinals"], "失敗確認記録のfailedOrdinalsが一致しません")
    require(value["signature"] == streak["signature"], "失敗確認記録のsignatureが一致しません")
    require(value["decision"] == "continue", "失敗確認記録のdecisionはcontinueである必要があります")
    require(
        isinstance(value["reason"], str) and 0 < len(value["reason"].strip()) <= 2000,
        "失敗確認記録のreasonは1〜2000文字の非空文字列が必要です",
    )
    return value


def guard_failure_streak(
    items: Sequence[tuple[int, tuple[str, ...] | None]],
    *,
    next_ordinal: int,
    acknowledgement_raw: bytes | str | dict[str, Any] | None = None,
) -> dict[str, Any]:
    """直前 STREAK_LIMIT 枠以上が同じ型で評価失敗していれば、確認記録なしに次枠を予約させない。"""
    streak = trailing_failure_streak(items)
    if len(streak["ordinals"]) < STREAK_LIMIT:
        return {"version": STREAK_VERSION, "status": "clear", "streak": streak}
    require(
        acknowledgement_raw is not None,
        "同型の評価失敗が連続しているため、原因確認記録なしに次の枠を予約できません（ADR-068 D4）",
    )
    validate_failure_acknowledgement(acknowledgement_raw, streak=streak, next_ordinal=next_ordinal)
    return {"version": STREAK_VERSION, "status": "acknowledged", "streak": streak}
