"""開発用の行動評価で、予約から一次起動直前の照合までを扱う。"""

from collections.abc import Callable
from copy import deepcopy
from pathlib import Path

from native_evidence import parse_json
from runtime.contract import canonical_json_bytes, require
from runtime.ledger import EvaluationLedger
from suites.actions import load_action_plan


ACTION_SET_VERSION = "sdd-action-pairs-v1"
_SLOT_COUNTS = {"sdd": 8, "quality": 2}


def _expected_record(ledger: EvaluationLedger, evals_root: Path, ordinal: int, *, attempt: int | None) -> dict:
    contract = ledger.contract
    require(contract.suite in _SLOT_COUNTS, "開発用の行動評価はsdd・qualityだけです")
    require(contract.evaluation_set_version == ACTION_SET_VERSION, "開発用の評価集合の版が違います")
    require(
        contract.held_out_set_version is None and contract.extra_condition.get("mode") != "heldout",
        "開発用の行動評価に保持集合は指定できません",
    )
    repetitions = contract.extra_condition.get("repetitions", 1)
    require(type(repetitions) is int and repetitions == 1, "開発用の行動評価は1反復だけです")
    plan = load_action_plan(evals_root, contract.suite)
    require(contract.total_slots == len(plan) == _SLOT_COUNTS[contract.suite], "1反復の枠数と一致しません")
    require(type(ordinal) is int and 1 <= ordinal <= len(plan), "ordinalが計画の範囲外です")
    state = ledger.summary()
    require(canonical_json_bytes(state.condition) == canonical_json_bytes(contract.to_dict()), "台帳の契約が違います")
    if attempt is None:
        require(not (state.sealed or state.stopped or state.early_stopped), "台帳が停止または封緘されています")
        require(ordinal in state.in_flight_slots, "予約中の枠が必要です")
        attempt = state.in_flight_slots[ordinal]
    elif attempt == 1:
        require(ordinal == state.next_unstarted_ordinal, "初回の予約は計画順に行ってください")
    case = plan[ordinal - 1]
    require(set(case) == {"caseId", "prompt", "context"}, "計画の項目が違います")
    return {"condition": state.condition, "ordinal": ordinal, "attempt": attempt, **case}


def _check_record(raw: bytes, expected: dict) -> dict:
    record = parse_json(raw.decode("utf-8"))
    # Pythonの値比較では true と 1、1.0 と 1 を区別できない。
    require(canonical_json_bytes(record) == canonical_json_bytes(expected), "準備記録が契約または計画と一致しません")
    return record


def verify_action_preparation(
    *, ledger: EvaluationLedger, evals_root: Path, ordinal: int, record_path: Path,
) -> dict:
    """予約中の枠を読み取り専用で照合する。台帳も準備記録も更新しない。"""
    expected = _expected_record(ledger, evals_root, ordinal, attempt=None)
    require(not record_path.is_symlink() and record_path.is_file(), "準備記録には通常ファイルが必要です")
    return _check_record(record_path.read_bytes(), expected)


def reserve_and_prepare_action(
    *,
    ledger: EvaluationLedger,
    evals_root: Path,
    ordinal: int,
    daily_proof: str | dict,
    prepare: Callable[[dict], Path],
    attempt: int = 1,
    failure_acknowledgement: bytes | str | dict | None = None,
) -> dict:
    """準備関数には計画の複製を渡す。成功時は照合済みの内容を返し、枠を予約中に保つ。"""
    require(type(attempt) is int and attempt in (1, 2), "attemptは1または2です")
    expected = _expected_record(ledger, evals_root, ordinal, attempt=attempt)
    ledger.reserve_slot(
        ordinal, daily_proof=daily_proof, attempt=attempt, failure_acknowledgement=failure_acknowledgement,
    )
    try:
        path = prepare(deepcopy(expected))
        record = verify_action_preparation(ledger=ledger, evals_root=evals_root, ordinal=ordinal, record_path=path)
        require(canonical_json_bytes(record) == canonical_json_bytes(expected), "準備中に計画または契約が変わりました")
        return record
    except Exception as error:
        ledger.fail_slot(ordinal, failed_role="primary", stop_reason="evidence_invalid", error_type=type(error).__name__)
        raise
