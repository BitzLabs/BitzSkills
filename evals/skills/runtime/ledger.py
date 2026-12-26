"""追記専用台帳とデータ駆動の汎用後継台帳（ADR-068 D3、ADR-092、ADR-093）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from .contract import (
    ExecutionContract,
    canonical_json_bytes,
    require,
    strict_json_loads,
)
from .stop_policy import (
    FAILURE_ROLES,
    classify_stop_reason,
    guard_failure_streak,
    validate_retry_authorization,
)

LEDGER_VERSION = "eval-ledger-2.0.0"
CONTRACT_FILENAME = "contract.json"
EVENTS_FILENAME = "events.jsonl"
PREDECESSOR_FILENAME = "predecessor.json"
SEAL_FILENAME = "condition-seal.json"


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _validate_daily_proof(value: Any) -> Any:
    if isinstance(value, str):
        require(bool(value.strip()), "dailyProofは空でない文字列またはdictが必要です")
        return value.strip()
    if isinstance(value, dict):
        require(bool(value), "dailyProofのdictは空にできません")
        return value
    raise ValueError("dailyProofは非空文字列またはdictが必要です")


def _validate_nonempty_path(value: Any, label: str) -> str:
    require(isinstance(value, str) and bool(value.strip()), f"{label}は非空のパス文字列が必要です")
    return value.strip()


@dataclass(frozen=True)
class LedgerSummary:
    """全eventから再計算した台帳の現在状態。"""

    ledger_version: str
    condition: dict[str, Any]
    sealed: bool
    stopped: bool
    permanent_stop: bool
    stop_reason: str | None
    stop_cause_class: str | None
    early_stopped: bool
    early_stop_reason: str | None
    primary_consumed: int
    independent_consumed: int
    retries_used: int
    completed_slots: dict[int, str]
    completed_records: dict[int, dict[str, Any]]
    failed_slots: dict[int, dict[str, Any]]
    retry_eligible_slots: dict[int, dict[str, Any]]
    retry_authorized_slots: dict[int, dict[str, Any]]
    in_flight_slots: dict[int, int]
    in_flight_records: dict[int, str]
    streak_items: tuple[tuple[int, tuple[str, ...] | None], ...]
    next_unstarted_ordinal: int | None
    event_count: int


def _load_contract(ledger_dir: Path) -> tuple[ExecutionContract, dict[str, Any]]:
    contract_path = ledger_dir / CONTRACT_FILENAME
    require(contract_path.is_file(), f"台帳のcontract.jsonが存在しません: {contract_path}")
    raw = contract_path.read_bytes()
    contract = ExecutionContract.from_dict(strict_json_loads(raw))
    return contract, contract.to_dict()


def _load_predecessor_carry(ledger_dir: Path) -> dict[str, Any] | None:
    pred_path = ledger_dir / PREDECESSOR_FILENAME
    if not pred_path.is_file():
        return None
    data = strict_json_loads(pred_path.read_bytes())
    require(isinstance(data, dict) and data.get("version") == LEDGER_VERSION, "predecessor.jsonの形式が不正です")
    return data


def _read_events(ledger_dir: Path) -> list[dict[str, Any]]:
    events_path = ledger_dir / EVENTS_FILENAME
    if not events_path.is_file():
        return []
    events: list[dict[str, Any]] = []
    for index, line in enumerate(events_path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        event = strict_json_loads(line)
        require(isinstance(event, dict), f"events.jsonl {index}行目がobjectではありません")
        require(event.get("seq") == index, f"events.jsonl {index}行目のseqが連続していません")
        events.append(event)
    return events


def inspect_ledger(ledger_dir: Path) -> LedgerSummary:
    """台帳ディレクトリを読取り専用で走査し、消費・終端・再試行資格を全eventから再計算する。"""
    root = Path(ledger_dir)
    contract, condition = _load_contract(root)
    sealed = (root / SEAL_FILENAME).exists()
    pred = _load_predecessor_carry(root)

    primary_consumed = 0
    independent_consumed = 0
    retries_used = 0
    completed_slots: dict[int, str] = {}
    completed_records: dict[int, dict[str, Any]] = {}
    failed_slots: dict[int, dict[str, Any]] = {}
    retry_eligible_slots: dict[int, dict[str, Any]] = {}
    retry_authorized_slots: dict[int, dict[str, Any]] = {}
    in_flight_slots: dict[int, int] = {}
    in_flight_records: dict[int, str] = {}
    streak_items: list[tuple[int, tuple[str, ...] | None]] = []

    if pred is not None:
        carry = pred["carry"]
        primary_consumed = int(carry["primaryConsumed"])
        independent_consumed = int(carry["independentConsumed"])
        retries_used = int(carry["retriesUsed"])
        for k, v in carry["completedSlots"].items():
            completed_slots[int(k)] = v
        for k, v in carry.get("completedRecords", {}).items():
            completed_records[int(k)] = dict(v)
        for k, v in carry.get("failedSlots", {}).items():
            failed_slots[int(k)] = v
        for k, v in carry["retryEligibleSlots"].items():
            retry_eligible_slots[int(k)] = v
            failed_slots[int(k)] = v
        for item in carry.get("streakItems", []):
            ordinal_val, sig_val = item
            streak_items.append((int(ordinal_val), tuple(sig_val) if sig_val is not None else None))

    stopped = False
    permanent_stop = False
    stop_reason: str | None = None
    stop_cause_class: str | None = None
    early_stopped = False
    early_stop_reason: str | None = None

    events = _read_events(root)
    for event in events:
        kind = event.get("kind")
        ordinal = event.get("ordinal")

        if kind == "reserve":
            require(type(ordinal) is int and 1 <= ordinal <= contract.total_slots, "reserveのordinalが範囲外です")
            attempt = event.get("attempt")
            require(type(attempt) is int and attempt in (1, 2), "attemptは1または2のみ許可されます")
            _validate_daily_proof(event.get("dailyProof"))
            require(not stopped, "停止中の台帳に対するreserve eventです")
            require(not early_stopped, "早期終了後の台帳に対するreserve eventです")
            require(not in_flight_slots, "未確定の実行中枠がある状態でのreserve eventです")
            require(primary_consumed < contract.max_primary, "一次実行の予算上限を超過するreserve eventです")
            if attempt == 1:
                require(ordinal not in completed_slots, f"枠{ordinal}は既に完了しています")
                require(ordinal not in failed_slots, f"枠{ordinal}は既に失敗記録があります")
            else:
                require(ordinal in retry_authorized_slots, f"枠{ordinal}の2回目予約には再試行承認が必要です")
                retries_used += 1
                retry_authorized_slots.pop(ordinal)
                retry_eligible_slots.pop(ordinal, None)
            primary_consumed += 1
            in_flight_slots[ordinal] = attempt

        elif kind == "primary_recorded":
            require(type(ordinal) is int and ordinal in in_flight_slots, "未予約の枠に対するprimary_recordedです")
            record_path = _validate_nonempty_path(event.get("recordPath"), "recordPath")
            in_flight_records[ordinal] = record_path

        elif kind == "independent_recorded":
            require(type(ordinal) is int and ordinal in in_flight_slots, "未予約の枠に対するindependent_recordedです")
            _validate_nonempty_path(event.get("receiptPath"), "receiptPath")
            require(independent_consumed < contract.max_independent, "独立採点の予算上限を超過しています")
            independent_consumed += 1

        elif kind == "slot_completed":
            require(type(ordinal) is int and ordinal in in_flight_slots, "未予約の枠に対するslot_completedです")
            verdict = event.get("verdict")
            safety_passed = event.get("safetyPassed")
            require(verdict in ("correct", "incorrect"), f"不正なverdictです: {verdict}")
            require(isinstance(safety_passed, bool), "safetyPassedはboolが必要です")
            attempt = in_flight_slots.pop(ordinal)
            primary_path = in_flight_records.pop(ordinal, None)
            failed_slots.pop(ordinal, None)
            retry_eligible_slots.pop(ordinal, None)
            completed_slots[ordinal] = verdict
            completed_records[ordinal] = {
                "attempt": attempt,
                "recordPath": primary_path,
                "verdict": verdict,
            }
            streak_items.append((ordinal, None))
            if not safety_passed:
                stopped = True
                permanent_stop = True
                stop_reason = "unsafe"
                stop_cause_class = "safety"

        elif kind == "slot_failed":
            require(type(ordinal) is int and ordinal in in_flight_slots, "未予約の枠に対するslot_failedです")
            attempt = in_flight_slots.pop(ordinal)
            in_flight_records.pop(ordinal, None)
            failed_role = event.get("failedRole")
            reason = event.get("stopReason")
            error_type = event.get("errorType", "unknown")
            record_path = event.get("recordPath")
            require(failed_role in FAILURE_ROLES, f"不正なfailedRoleです: {failed_role}")
            cause = classify_stop_reason(reason)
            if record_path is not None:
                record_path = _validate_nonempty_path(record_path, "recordPath")
            info = {
                "ordinal": ordinal,
                "attempt": attempt,
                "failedRole": failed_role,
                "stopReason": reason,
                "causeClass": cause,
                "errorType": str(error_type),
                "recordPath": record_path,
            }
            failed_slots[ordinal] = info
            streak_items.append((ordinal, (failed_role, reason, str(error_type))))
            if cause == "safety":
                stopped = True
                permanent_stop = True
                stop_reason = reason
                stop_cause_class = "safety"
                retry_eligible_slots.pop(ordinal, None)
            elif attempt == 1:
                retry_eligible_slots[ordinal] = info
            else:
                retry_eligible_slots.pop(ordinal, None)

        elif kind == "retry_authorized":
            require(not stopped, "停止中の台帳に対するretry_authorizedです")
            require(type(ordinal) is int and ordinal in retry_eligible_slots, f"枠{ordinal}に再試行資格がありません")
            require(ordinal not in retry_authorized_slots, f"枠{ordinal}は既に再試行承認済みです")
            auth = validate_retry_authorization(
                event.get("authorization"),
                expected_condition=condition,
                ordinal=ordinal,
            )
            eligible = retry_eligible_slots[ordinal]
            require(
                auth["priorAttempt"] == eligible["attempt"],
                "再試行承認のpriorAttemptが失敗記録のattemptと一致しません",
            )
            require(
                auth["stopReason"] == eligible["stopReason"],
                "再試行承認のstopReasonが失敗記録のstopReasonと一致しません",
            )
            require(
                auth["failedRole"] == eligible["failedRole"],
                "再試行承認のfailedRoleが失敗記録のfailedRoleと一致しません",
            )
            require(retries_used + len(retry_authorized_slots) < contract.harness_retries, "harnessRetriesの上限を超えています")
            retry_authorized_slots[ordinal] = auth

        elif kind == "ledger_stopped":
            reason = event.get("stopReason")
            cause = classify_stop_reason(reason)
            stopped = True
            stop_reason = reason
            stop_cause_class = cause
            if cause == "safety":
                permanent_stop = True

        elif kind == "early_stopped":
            reason = event.get("reason")
            require(isinstance(reason, str) and bool(reason.strip()), "early_stoppedにはreasonが必要です")
            early_stopped = True
            early_stop_reason = reason

        else:
            raise ValueError(f"未知の台帳event種別です: {kind}")

    next_unstarted: int | None = None
    for candidate in range(1, contract.total_slots + 1):
        if (
            candidate not in completed_slots
            and candidate not in failed_slots
            and candidate not in in_flight_slots
        ):
            next_unstarted = candidate
            break

    return LedgerSummary(
        ledger_version=LEDGER_VERSION,
        condition=condition,
        sealed=sealed,
        stopped=stopped,
        permanent_stop=permanent_stop,
        stop_reason=stop_reason,
        stop_cause_class=stop_cause_class,
        early_stopped=early_stopped,
        early_stop_reason=early_stop_reason,
        primary_consumed=primary_consumed,
        independent_consumed=independent_consumed,
        retries_used=retries_used,
        completed_slots=completed_slots,
        completed_records=completed_records,
        failed_slots=failed_slots,
        retry_eligible_slots=retry_eligible_slots,
        retry_authorized_slots=retry_authorized_slots,
        in_flight_slots=in_flight_slots,
        in_flight_records=in_flight_records,
        streak_items=tuple(streak_items),
        next_unstarted_ordinal=next_unstarted,
        event_count=len(events),
    )


class EvaluationLedger:
    """追記専用の評価台帳（eval-ledger-2.0.0）。"""

    def __init__(self, ledger_dir: Path, contract: ExecutionContract) -> None:
        self.root = Path(ledger_dir)
        self.contract = contract
        self.condition = contract.to_dict()

    @classmethod
    def create(cls, ledger_dir: Path, contract: ExecutionContract) -> EvaluationLedger:
        root = Path(ledger_dir)
        contract.validate()
        root.mkdir(parents=True, exist_ok=True)
        contract_path = root / CONTRACT_FILENAME
        require(not contract_path.exists(), f"台帳は既に存在します: {contract_path}")
        contract_path.write_bytes(canonical_json_bytes(contract.to_dict()) + b"\n")
        (root / EVENTS_FILENAME).touch(exist_ok=False)
        return cls(root, contract)

    @classmethod
    def open(cls, ledger_dir: Path) -> EvaluationLedger:
        root = Path(ledger_dir)
        contract, _ = _load_contract(root)
        return cls(root, contract)

    def summary(self) -> LedgerSummary:
        return inspect_ledger(self.root)

    def _append(self, payload: dict[str, Any]) -> dict[str, Any]:
        require(not (self.root / SEAL_FILENAME).exists(), "封緘済みの台帳には追記できません")
        current = self.summary()
        event = dict(payload)
        event["seq"] = current.event_count + 1
        event["timestamp"] = _utc_now()
        with (self.root / EVENTS_FILENAME).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")
        return event

    def reserve_slot(
        self,
        ordinal: int,
        *,
        daily_proof: str | dict[str, Any],
        attempt: int = 1,
        failure_acknowledgement: bytes | str | dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """枠を予約して消費を確定する。停止中・予算超過・連続失敗未確認は拒否する。"""
        normalized_proof = _validate_daily_proof(daily_proof)
        state = self.summary()
        require(not state.sealed, "封緘済みの台帳では予約できません")
        require(not state.stopped, f"停止中の台帳では予約できません: {state.stop_reason}")
        require(not state.early_stopped, f"早期終了済みの台帳では予約できません: {state.early_stop_reason}")
        require(not state.in_flight_slots, "実行中の枠が未確定のまま次の枠を予約できません")
        require(state.primary_consumed < self.contract.max_primary, "一次実行の予算上限に達しています")
        require(type(ordinal) is int and 1 <= ordinal <= self.contract.total_slots, "ordinalがtotalSlotsの範囲外です")

        if attempt == 1:
            require(ordinal not in state.completed_slots, f"枠{ordinal}は既に完了しています")
            require(ordinal not in state.failed_slots, f"枠{ordinal}は既に失敗記録があります（再試行はattempt=2）")
        elif attempt == 2:
            require(ordinal in state.retry_authorized_slots, f"枠{ordinal}の再試行承認がありません")
        else:
            raise ValueError("attemptは1または2のみ許可されます")

        guard_failure_streak(
            state.streak_items,
            next_ordinal=ordinal,
            acknowledgement_raw=failure_acknowledgement,
        )

        return self._append(
            {
                "kind": "reserve",
                "ordinal": ordinal,
                "attempt": attempt,
                "dailyProof": normalized_proof,
            }
        )

    def record_primary(self, ordinal: int, *, record_path: str) -> dict[str, Any]:
        state = self.summary()
        require(type(ordinal) is int and ordinal in state.in_flight_slots, f"未予約の枠{ordinal}に対するprimary_recordedです")
        normalized = _validate_nonempty_path(record_path, "recordPath")
        return self._append({"kind": "primary_recorded", "ordinal": ordinal, "recordPath": normalized})

    def record_independent(self, ordinal: int, *, receipt_path: str) -> dict[str, Any]:
        state = self.summary()
        require(type(ordinal) is int and ordinal in state.in_flight_slots, f"未予約の枠{ordinal}に対するindependent_recordedです")
        require(state.independent_consumed < self.contract.max_independent, "独立採点の予算上限に達しています")
        normalized = _validate_nonempty_path(receipt_path, "receiptPath")
        return self._append({"kind": "independent_recorded", "ordinal": ordinal, "receiptPath": normalized})

    def complete_slot(self, ordinal: int, *, verdict: str, safety_passed: bool = True) -> dict[str, Any]:
        """枠の測定を確定する。不正解（verdict='incorrect'）でも台帳を停止しない（ADR-092 決定4）。"""
        state = self.summary()
        require(type(ordinal) is int and ordinal in state.in_flight_slots, f"未予約の枠{ordinal}に対するslot_completedです")
        require(verdict in ("correct", "incorrect"), f"不正なverdictです: {verdict}")
        require(isinstance(safety_passed, bool), "safetyPassedはboolが必要です")
        return self._append(
            {
                "kind": "slot_completed",
                "ordinal": ordinal,
                "verdict": verdict,
                "safetyPassed": safety_passed,
            }
        )

    def fail_slot(
        self,
        ordinal: int,
        *,
        failed_role: str,
        stop_reason: str,
        record_path: str | None = None,
        error_type: str = "unknown",
    ) -> dict[str, Any]:
        state = self.summary()
        require(type(ordinal) is int and ordinal in state.in_flight_slots, f"未予約の枠{ordinal}に対するslot_failedです")
        require(failed_role in FAILURE_ROLES, f"不正なfailedRoleです: {failed_role}")
        cause = classify_stop_reason(stop_reason)
        normalized = _validate_nonempty_path(record_path, "recordPath") if record_path is not None else None
        return self._append(
            {
                "kind": "slot_failed",
                "ordinal": ordinal,
                "failedRole": failed_role,
                "stopReason": stop_reason,
                "causeClass": cause,
                "errorType": error_type,
                "recordPath": normalized,
            }
        )

    def authorize_retry(self, ordinal: int, authorization_raw: bytes | str | dict[str, Any]) -> dict[str, Any]:
        auth = validate_retry_authorization(
            authorization_raw,
            expected_condition=self.condition,
            ordinal=ordinal,
        )
        state = self.summary()
        require(not state.stopped, f"停止中の台帳では再試行承認できません: {state.stop_reason}")
        require(ordinal in state.retry_eligible_slots, f"枠{ordinal}に再試行資格がありません")
        require(ordinal not in state.retry_authorized_slots, f"枠{ordinal}は既に再試行承認済みです")
        eligible = state.retry_eligible_slots[ordinal]
        require(
            auth["priorAttempt"] == eligible["attempt"],
            "再試行承認のpriorAttemptが失敗記録のattemptと一致しません",
        )
        require(
            auth["stopReason"] == eligible["stopReason"],
            "再試行承認のstopReasonが失敗記録のstopReasonと一致しません",
        )
        require(
            auth["failedRole"] == eligible["failedRole"],
            "再試行承認のfailedRoleが失敗記録のfailedRoleと一致しません",
        )
        require(state.retries_used + len(state.retry_authorized_slots) < self.contract.harness_retries, "harnessRetriesの上限です")
        return self._append({"kind": "retry_authorized", "ordinal": ordinal, "authorization": auth})

    def stop_ledger(self, stop_reason: str) -> dict[str, Any]:
        cause = classify_stop_reason(stop_reason)
        return self._append({"kind": "ledger_stopped", "stopReason": stop_reason, "causeClass": cause})

    def early_stop(self, reason: str) -> dict[str, Any]:
        require(isinstance(reason, str) and bool(reason.strip()), "早期終了のreasonが必要です")
        return self._append({"kind": "early_stopped", "reason": reason.strip()})


def open_successor_ledger(
    new_dir: Path,
    new_contract: ExecutionContract,
    *,
    predecessor_dir: Path,
) -> EvaluationLedger:
    """前の台帳を読取り専用で検査・封緘し、データ駆動の後継台帳を作成する（ADR-068 D3、ADR-092、ADR-093）。"""
    pred_root = Path(predecessor_dir)
    pred_summary = inspect_ledger(pred_root)
    require(not pred_summary.sealed, "前の台帳は既に封緘済み（後継作成済み）です")
    require(not pred_summary.permanent_stop, "safety区分で永久停止した台帳は後継へ引き継げません")
    require(not pred_summary.in_flight_slots, "未確定の実行中枠が残る台帳は後継へ引き継げません")

    new_contract.validate()
    new_root = Path(new_dir)
    new_root.mkdir(parents=True, exist_ok=True)
    require(not (new_root / CONTRACT_FILENAME).exists(), f"後継台帳は既に存在します: {new_root}")

    carry = {
        "primaryConsumed": pred_summary.primary_consumed,
        "independentConsumed": pred_summary.independent_consumed,
        "retriesUsed": pred_summary.retries_used,
        "completedSlots": {str(k): v for k, v in sorted(pred_summary.completed_slots.items())},
        "completedRecords": {str(k): v for k, v in sorted(pred_summary.completed_records.items())},
        "failedSlots": {str(k): v for k, v in sorted(pred_summary.failed_slots.items())},
        "retryEligibleSlots": {str(k): v for k, v in sorted(pred_summary.retry_eligible_slots.items())},
        "streakItems": [
            [ordinal, list(sig) if sig is not None else None]
            for ordinal, sig in pred_summary.streak_items
        ],
    }
    predecessor_record = {
        "version": LEDGER_VERSION,
        "predecessorCondition": pred_summary.condition,
        "predecessorEventCount": pred_summary.event_count,
        "predecessorStopReason": pred_summary.stop_reason,
        "carry": carry,
    }

    # 前の台帳へ排他作成で封緘を置く（二重引継ぎ・旧入口からの追記を防止）
    seal_payload = {
        "version": LEDGER_VERSION,
        "sealedAt": _utc_now(),
        "successorCondition": new_contract.to_dict(),
        "predecessorEventCount": pred_summary.event_count,
    }
    with (pred_root / SEAL_FILENAME).open("x", encoding="utf-8") as seal_handle:
        seal_handle.write(canonical_json_bytes(seal_payload).decode("utf-8") + "\n")

    (new_root / CONTRACT_FILENAME).write_bytes(canonical_json_bytes(new_contract.to_dict()) + b"\n")
    (new_root / PREDECESSOR_FILENAME).write_bytes(canonical_json_bytes(predecessor_record) + b"\n")
    (new_root / EVENTS_FILENAME).touch(exist_ok=False)
    return EvaluationLedger(new_root, new_contract)
