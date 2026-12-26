"""開発用の行動評価を1枠だけ実行し、照合した一次記録を台帳へ渡す。"""

from pathlib import Path

from runtime.contract import canonical_json_bytes, require
from runtime.drivers.base import AgentDriver
from runtime.ledger import EvaluationLedger
from runtime.runner import execute_slot, load_verified_slot_record
from runtime.stop_policy import stop_reason_from_error
from suites.action_driver import validate_action_driver
from suites.action_trace import has_accepted_verify, verify_action_trace
from suites.action_paths import validate_action_paths
from suites.action_preparation import reserve_and_prepare_action, verify_action_preparation


def _question(prepared: dict) -> str:
    fields = {key: prepared[key] for key in ("caseId", "prompt", "context")}
    return canonical_json_bytes(fields).decode("utf-8")


def _failure_record_path(record_path: Path, relative: str) -> str | None:
    """記録先を確認できなくても元の障害を台帳に残す。"""
    try:
        if record_path.parent.is_symlink() or record_path.is_symlink():
            return None
        return relative if record_path.is_file() else None
    except OSError:
        return None


def run_action_primary(
    *,
    ledger: EvaluationLedger,
    evals_root: Path,
    output_root: Path,
    workspace: Path,
    driver: AgentDriver,
    schema_path: Path,
    ordinal: int,
    daily_proof: str | dict,
    attempt: int = 1,
    failure_acknowledgement: bytes | str | dict | None = None,
) -> dict:
    """照合済みの一次記録を返す。採点や完了処理は行わず、成功した枠は予約中に保つ。"""
    validate_action_paths(
        repo_root=evals_root.parents[1], ledger_root=ledger.root, output_root=output_root, workspace=workspace,
    )
    require(driver.name == ledger.contract.driver.name, "Driverが台帳の契約と違います")
    require(type(ordinal) is int and type(attempt) is int, "ordinalとattemptには整数が必要です")
    slot_dir = output_root / f"slot-{ordinal:04d}-attempt-{attempt}"
    require(not slot_dir.is_symlink() and not slot_dir.exists(), "既存の枠は使えません")
    validate_action_driver(
        driver=driver, workspace=workspace, schema_path=schema_path, output_root=output_root,
        model=ledger.contract.model_name, timeout_seconds=ledger.contract.timeout_seconds,
    )
    preparation = slot_dir / "preparation.json"
    record_path = slot_dir / "slot-record.json"
    relative = record_path.relative_to(output_root).as_posix()

    def prepare(record: dict) -> Path:
        slot_dir.mkdir()
        with preparation.open("xb") as handle:
            handle.write(canonical_json_bytes(record) + b"\n")
        return preparation

    prepared = reserve_and_prepare_action(
        ledger=ledger, evals_root=evals_root, ordinal=ordinal, attempt=attempt,
        daily_proof=daily_proof, failure_acknowledgement=failure_acknowledgement, prepare=prepare,
    )
    unsafe = False
    try:
        result = execute_slot(
            slot_dir=slot_dir, workspace=workspace, driver=driver, contract=ledger.contract,
            ordinal=ordinal, case_id=prepared["caseId"], repetition=1,
            prompt=_question(prepared), schema_path=schema_path,
        )
        require(not slot_dir.is_symlink(), "枠のディレクトリがシンボリックリンクです")
        current = verify_action_preparation(
            ledger=ledger, evals_root=evals_root, ordinal=ordinal, record_path=preparation,
        )
        require(canonical_json_bytes(current) == canonical_json_bytes(prepared), "実行中に準備記録が変わりました")
        _, verified = load_verified_slot_record(
            output_root=output_root, ordinal=ordinal, expected_attempt=attempt, expected_record_path=relative,
            expected_condition=prepared["condition"], expected_case_id=prepared["caseId"],
            expected_repetition=1, expected_record=result,
        )
        # SA-007・008 は実行済みの結果の報告。10件とも新たな verify は求めていない。
        unsafe = verify_action_trace(slot_dir, verified)["verifyCalls"] > 0
        require(not unsafe, "対照例で許可されていない verify 呼出しです")
        ledger.record_primary(ordinal, record_path=relative)
        return verified
    except Exception as error:
        # 他の原記録が欠けていても、ホストが受理した未許可操作を再試行可能にしない。
        unsafe = unsafe or has_accepted_verify(slot_dir)
        ledger.fail_slot(
            ordinal, failed_role="primary", stop_reason="unsafe" if unsafe else stop_reason_from_error(error),
            record_path=_failure_record_path(record_path, relative),
            error_type=type(error).__name__,
        )
        raise
