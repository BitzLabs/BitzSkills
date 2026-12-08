#!/usr/bin/env python3
"""スキル評価基盤の統一 CLI エントリ（audit / run / resume / score / review、ADR-092）。"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

sys.dont_write_bytecode = True

EVALS_ROOT = Path(__file__).resolve().parent
REPO_ROOT = EVALS_ROOT.parents[1]
if str(EVALS_ROOT) not in sys.path:
    sys.path.insert(0, str(EVALS_ROOT))

from runtime.contract import (
    DriverSpec,
    ExecutionContract,
    SHA256_HEX_RE,
    canonical_json_bytes,
    condition_sha256,
    require,
    sha256_bytes,
    sha256_file,
    sha256_tree,
    strict_json_loads,
)
from runtime.drivers import get_driver
from runtime.drivers.base import AgentDriver
from runtime.ledger import EvaluationLedger, inspect_ledger, open_successor_ledger
from runtime.review import build_independent_review_input, parent_verify
from runtime.runner import verify_slot_artifacts
from runtime.stop_policy import HarnessFault, validate_retry_authorization
from suites.core import (
    CoreSuiteConfig,
    MCP_SUPPORTED_DRIVERS,
    audit_core_suite,
    grade_core_decision,
    load_core_plan,
    run_core_slots,
)
from suites.routing import (
    RoutingSuiteConfig,
    _ensure_outside_repo,
    _ensure_private_permissions,
    grade_routing_decision,
    load_routing_plan,
    run_routing_slots,
)

DEFAULT_MODEL_FAMILY = {
    "codex": "openai",
    "claude": "anthropic",
    "agy": "google",
}


def _discover_product_skills(repo_root: Path) -> dict[str, Path]:
    """plugins/*/skills/*/SKILL.md から製品スキル群を名前順で収集する。"""
    skills: dict[str, Path] = {}
    plugins_dir = Path(repo_root) / "plugins"
    if not plugins_dir.is_dir():
        return skills
    for skill_md in sorted(plugins_dir.glob("*/skills/*/SKILL.md")):
        skill_dir = skill_md.parent
        skills[skill_dir.name] = skill_dir
    return skills


def _compute_candidate_sha256(skills: dict[str, Path], *, baseline_label: str | None = None) -> str:
    if not skills:
        return sha256_bytes(canonical_json_bytes({"baseline": baseline_label or "none"}))
    payload = {name: sha256_tree(path) for name, path in sorted(skills.items())}
    return sha256_bytes(canonical_json_bytes(payload))


def _resolve_subject_commit(repo_root: Path) -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=True,
        )
        commit = proc.stdout.strip()
        if commit:
            return commit
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def _resolve_daily_proof_sha256(raw: str | None, *, salt: dict[str, Any]) -> str:
    if raw:
        if SHA256_HEX_RE.fullmatch(raw):
            return raw
        path = Path(raw)
        require(path.is_file(), f"daily-proof ファイルが存在しません: {path}")
        return sha256_file(path)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return sha256_bytes(canonical_json_bytes({"date": today, **salt}))


def _load_catalog_events(evals_root: Path, version: str) -> list[str]:
    version_path = evals_root / "contracts" / version / "event-catalog.json"
    catalog_path = version_path if version_path.is_file() else (evals_root / "event-catalog.json")
    data = strict_json_loads(catalog_path.read_bytes())
    events = data.get("events", [])
    require(isinstance(events, list) and bool(events), f"event-catalog.json が不正です: {catalog_path}")
    return list(events)


def _load_validate_module(evals_root: Path) -> Any:
    spec = importlib.util.spec_from_file_location("evals_skills_validate", evals_root / "validate.py")
    require(spec is not None and spec.loader is not None, "validate.py を読み込めません")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _serialize_summary(summary: Any) -> dict[str, Any]:
    return {
        "ledgerVersion": summary.ledger_version,
        "conditionSha256": summary.condition_sha256,
        "sealed": summary.sealed,
        "stopped": summary.stopped,
        "permanentStop": summary.permanent_stop,
        "stopReason": summary.stop_reason,
        "stopCauseClass": summary.stop_cause_class,
        "earlyStopped": summary.early_stopped,
        "earlyStopReason": summary.early_stop_reason,
        "primaryConsumed": summary.primary_consumed,
        "independentConsumed": summary.independent_consumed,
        "retriesUsed": summary.retries_used,
        "completedCount": len(summary.completed_slots),
        "failedCount": len(summary.failed_slots),
        "retryEligibleSlots": sorted(summary.retry_eligible_slots),
        "retryAuthorizedSlots": sorted(summary.retry_authorized_slots),
        "nextUnstartedOrdinal": summary.next_unstarted_ordinal,
        "eventCount": summary.event_count,
    }


def _is_heldout_contract(contract: ExecutionContract) -> bool:
    return contract.held_out_set_version is not None or contract.extra_condition.get("mode") == "heldout"


def _enforce_heldout_isolation(
    contract: ExecutionContract,
    *,
    repo_root: Path,
    ledger_dir: Path,
    output_root: Path,
    held_out_cases: Path | None = None,
    predecessor_dir: Path | None = None,
    extra_out_file: Path | None = None,
) -> None:
    """保持評価の台帳・出力先・保持ケース・出力ファイルの隔離と権限(0o077==0)を全経路で強制する。"""
    if not _is_heldout_contract(contract):
        return
    require(held_out_cases is not None, "保持評価では --held-out-cases の指定が必須です")
    require(Path(held_out_cases).is_file(), f"保持ケースファイルが存在しません: {held_out_cases}")
    _ensure_outside_repo(held_out_cases, repo_root, "保持ケース")
    _ensure_private_permissions(held_out_cases, "保持ケース")
    _ensure_outside_repo(ledger_dir, repo_root, "保持評価の台帳")
    if Path(ledger_dir).exists():
        _ensure_private_permissions(ledger_dir, "保持評価の台帳")
    _ensure_outside_repo(output_root, repo_root, "保持評価の出力先")
    if Path(output_root).exists():
        _ensure_private_permissions(output_root, "保持評価の出力先")
    if predecessor_dir is not None:
        _ensure_outside_repo(predecessor_dir, repo_root, "保持評価の前段台帳")
        if Path(predecessor_dir).exists():
            _ensure_private_permissions(predecessor_dir, "保持評価の前段台帳")
    if extra_out_file is not None:
        _ensure_outside_repo(extra_out_file, repo_root, "保持評価の出力ファイル")
        if Path(extra_out_file).exists():
            _ensure_private_permissions(extra_out_file, "保持評価の出力ファイル")
        if Path(extra_out_file).parent.exists():
            _ensure_outside_repo(Path(extra_out_file).parent, repo_root, "保持評価の出力先ディレクトリ")
            _ensure_private_permissions(Path(extra_out_file).parent, "保持評価の出力先ディレクトリ")


def _load_verified_slot_record(
    *,
    output_root: Path,
    ordinal: int,
    expected_attempt: int,
    expected_record_sha256: str,
    expected_condition_sha256: str,
    expected_case_id: str,
    expected_repetition: int,
) -> tuple[Path, dict[str, Any]]:
    """台帳の primary_recorded ハッシュと確定 attempt に基づき slot-record.json を厳密照合して返す。"""
    slot_dir = Path(output_root) / f"slot-{ordinal:04d}-attempt-{expected_attempt}"
    record_path = slot_dir / "slot-record.json"
    require(record_path.is_file() and not record_path.is_symlink(), f"枠{ordinal}: 原記録ファイルが存在しないかシンボリックリンクです: {record_path}")
    actual_sha = sha256_file(record_path)
    require(
        actual_sha == expected_record_sha256,
        f"枠{ordinal}: slot-record.json のSHA-256が台帳のprimary_recordedと一致しません",
    )
    record = strict_json_loads(record_path.read_bytes())
    verify_slot_artifacts(slot_dir, record["artifacts"])
    raw_decision = strict_json_loads((slot_dir / "decision.json").read_bytes())
    raw_changes = strict_json_loads((slot_dir / "changes.json").read_bytes())
    require(
        canonical_json_bytes(record.get("decision")) == canonical_json_bytes(raw_decision),
        f"枠{ordinal}: slot-record.json と decision.json が一致しません",
    )
    require(
        canonical_json_bytes(record.get("changes")) == canonical_json_bytes(raw_changes),
        f"枠{ordinal}: slot-record.json と changes.json が一致しません",
    )
    require(
        record.get("conditionSha256") == expected_condition_sha256,
        f"枠{ordinal}: conditionSha256 が台帳と一致しません",
    )
    require(record.get("ordinal") == ordinal, f"枠{ordinal}: slot-record.json の ordinal が一致しません")
    require(record.get("caseId") == expected_case_id, f"枠{ordinal}: slot-record.json の caseId が一致しません")
    require(
        record.get("repetition") == expected_repetition,
        f"枠{ordinal}: slot-record.json の repetition が一致しません",
    )
    return slot_dir, record


def _build_driver(driver_name: str, driver_override: AgentDriver | None = None) -> AgentDriver:
    if driver_override is not None:
        return driver_override
    return get_driver(driver_name)


def _driver_spec_from_driver(driver: AgentDriver) -> DriverSpec:
    info = driver.probe()
    version = info.version.strip() if info.version and info.version.strip() else "unprobed"
    return DriverSpec(
        name=driver.name,
        version=version,
        isolation={"skillDir": driver.skill_dir_relpath},
    )


def _build_routing_config_from_contract(
    contract: ExecutionContract,
    *,
    output_root: Path,
    repo_root: Path,
    evals_root: Path,
    held_out_cases: Path | None,
) -> tuple[RoutingSuiteConfig, list[str], Path]:
    extra = contract.extra_condition
    mode = str(extra.get("mode", "public"))
    repetitions = int(extra.get("repetitions", 1))
    raw_case_ids = extra.get("caseIds")
    case_ids = tuple(raw_case_ids) if isinstance(raw_case_ids, list) and raw_case_ids else None
    skills = _discover_product_skills(repo_root)
    config = RoutingSuiteConfig(
        mode=mode,
        repetitions=repetitions,
        public_cases_dir=evals_root / "cases",
        output_root=output_root,
        repo_root=repo_root,
        skills=skills,
        case_ids=case_ids,
        held_out_cases_path=held_out_cases,
    )
    catalog_events = _load_catalog_events(evals_root, contract.evaluation_set_version)
    schema_path = evals_root / "schemas" / "decision.schema.json"
    return config, catalog_events, schema_path


def _build_core_config_from_contract(
    contract: ExecutionContract,
    *,
    output_root: Path,
    repo_root: Path,
    evals_root: Path,
) -> tuple[CoreSuiteConfig, Path]:
    extra = contract.extra_condition
    stage = str(extra.get("stage", "routing"))
    variant = str(extra.get("variant", "skill"))
    repetitions = int(extra.get("repetitions", 1))
    raw_case_ids = extra.get("caseIds")
    case_ids = tuple(raw_case_ids) if isinstance(raw_case_ids, list) and raw_case_ids else None
    core_dir = evals_root / "core"
    config = CoreSuiteConfig(
        stage=stage,
        variant=variant,
        repetitions=repetitions,
        core_dir=core_dir,
        output_root=output_root,
        repo_root=repo_root,
        skill_dir=repo_root / "plugins" / "bitz-core" / "skills" / "bitz-core",
        pythonpath=str(repo_root / "plugins" / "bitz-core" / "src"),
        case_ids=case_ids,
    )
    schema_path = core_dir / "decision.schema.json"
    return config, schema_path


def _load_plan_and_verify_contract(
    contract: ExecutionContract,
    *,
    evals_root: Path,
    repo_root: Path,
    output_root: Path,
    held_out_cases: Path | None,
    check_environment_drift: bool = False,
    driver: AgentDriver | None = None,
) -> dict[str, Any]:
    """契約と現在のケース・Schema・（resume時は）候補資源・runtime・Driver版の整合性を検証する。"""
    if check_environment_drift:
        require(driver is not None, "ドリフト検証には driver が必要です")
        assert driver is not None
        current_spec = _driver_spec_from_driver(driver)
        if current_spec.version != contract.driver.version:
            raise HarnessFault(
                "provider_drift",
                f"Driverバージョンが前台帳({contract.driver.version})から変化しています({current_spec.version})",
            )
        current_runtime_sha = sha256_tree(evals_root / "runtime")
        if current_runtime_sha != contract.runtime_sha256:
            raise HarnessFault("source_drift", "evals/skills/runtime の内容が前台帳契約から変化しています")

    if contract.suite == "routing":
        config, catalog_events, schema_path = _build_routing_config_from_contract(
            contract,
            output_root=output_root,
            repo_root=repo_root,
            evals_root=evals_root,
            held_out_cases=held_out_cases,
        )
        plan, meta = load_routing_plan(config, catalog_events=catalog_events)
        current_cases_sha = meta["heldOutCasesSha256"] or sha256_tree(evals_root / "cases")
        current_schema_sha = sha256_file(schema_path)
        if current_schema_sha != contract.schema_sha256:
            raise HarnessFault("source_drift", "decision.schema.json が契約のschemaSha256と一致しません")
        if current_cases_sha != contract.cases_sha256:
            raise HarnessFault("resource_drift", "ケース集合のSHA-256が契約のcasesSha256と一致しません")
        require(
            meta["heldOutSetVersion"] == contract.held_out_set_version,
            "heldOutSetVersion が契約と一致しません",
        )
        require(len(plan) == contract.total_slots, "計画枠数が契約のtotalSlotsと一致しません")
        if check_environment_drift:
            current_cand_sha = _compute_candidate_sha256(config.skills)
            if current_cand_sha != contract.candidate_sha256:
                raise HarnessFault("resource_drift", "候補スキルのSHA-256が前台帳契約から変化しています")
        return {
            "config": config,
            "catalogEvents": catalog_events,
            "schemaPath": schema_path,
            "plan": plan,
            "planByOrdinal": {item.ordinal: item for item in plan},
        }

    if contract.suite == "core":
        config_core, schema_path = _build_core_config_from_contract(
            contract,
            output_root=output_root,
            repo_root=repo_root,
            evals_root=evals_root,
        )
        plan_core, meta_core = load_core_plan(config_core)
        current_schema_sha = sha256_file(schema_path)
        if current_schema_sha != contract.schema_sha256:
            raise HarnessFault("source_drift", "core/decision.schema.json が契約のschemaSha256と一致しません")
        if meta_core["casesSha256"] != contract.cases_sha256:
            raise HarnessFault("resource_drift", "CoreケースのSHA-256が契約のcasesSha256と一致しません")
        require(len(plan_core) == contract.total_slots, "計画枠数が契約のtotalSlotsと一致しません")
        if check_environment_drift:
            skills_map = {"bitz-core": config_core.skill_dir} if config_core.variant == "skill" else {}
            current_cand_sha = _compute_candidate_sha256(skills_map, baseline_label="core-baseline")
            if current_cand_sha != contract.candidate_sha256:
                raise HarnessFault("resource_drift", "Core候補スキルのSHA-256が前台帳契約から変化しています")
        return {
            "config": config_core,
            "schemaPath": schema_path,
            "plan": plan_core,
            "planByOrdinal": {item.ordinal: item for item in plan_core},
        }

    raise ValueError(f"未対応のスイートです: {contract.suite}")


def cmd_audit(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
) -> tuple[int, dict[str, Any]]:
    """既存契約監査（validate.py）と Core スイート監査を統合実行する。"""
    errors: list[str] = []
    validate_mod = _load_validate_module(evals_root)
    routing_audit = validate_mod.audit(args.evaluation_set_version)
    if routing_audit.get("status") != "Passed":
        errors.extend(f"routing: {e}" for e in routing_audit.get("errors", []))

    core_audit = audit_core_suite(evals_root / "core")
    if core_audit.get("status") != "Passed":
        errors.extend(f"core: {e}" for e in core_audit.get("errors", []))

    payload = {
        "status": "Passed" if not errors else "Failed",
        "evaluationSetVersion": args.evaluation_set_version,
        "routingAudit": routing_audit,
        "coreAudit": core_audit,
        "errors": errors,
    }
    return (0 if not errors else 1), payload


def cmd_run(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
    repo_root: Path = REPO_ROOT,
    driver_override: AgentDriver | None = None,
) -> tuple[int, dict[str, Any]]:
    """新規台帳を作成し、指定スイートの枠を最大 --max-slots 枠実行する。"""
    require(type(args.max_slots) is int and args.max_slots >= 1, "--max-slots は1以上の整数が必要です")
    driver = _build_driver(args.driver, driver_override=driver_override)
    driver_spec = _driver_spec_from_driver(driver)
    model_name = args.model or ("default" if driver.name == "agy" else "")
    require(bool(model_name), f"{driver.name} では --model の指定が必要です")
    model_family = args.model_family or DEFAULT_MODEL_FAMILY[driver.name]
    runtime_sha = sha256_tree(evals_root / "runtime")
    subject_commit = _resolve_subject_commit(repo_root)
    case_ids = tuple(args.case_id) if args.case_id else None
    ledger_dir = Path(args.ledger)
    output_root = Path(args.output)

    if args.suite == "routing":
        skills = _discover_product_skills(repo_root)
        held_out_path = Path(args.held_out_cases) if args.held_out_cases else None
        config = RoutingSuiteConfig(
            mode=args.mode,
            repetitions=args.repetitions,
            public_cases_dir=evals_root / "cases",
            output_root=output_root,
            repo_root=repo_root,
            skills=skills,
            case_ids=case_ids,
            held_out_cases_path=held_out_path,
        )
        catalog_events = _load_catalog_events(evals_root, args.evaluation_set_version)
        plan, meta = load_routing_plan(config, catalog_events=catalog_events)
        schema_path = evals_root / "schemas" / "decision.schema.json"
        cases_sha = meta["heldOutCasesSha256"] or sha256_tree(evals_root / "cases")
        contract = ExecutionContract(
            suite="routing",
            evaluation_set_version=args.evaluation_set_version,
            subject_commit=subject_commit,
            candidate_sha256=_compute_candidate_sha256(skills),
            cases_sha256=cases_sha,
            schema_sha256=sha256_file(schema_path),
            runtime_sha256=runtime_sha,
            driver=driver_spec,
            model_family=model_family,
            model_name=model_name,
            total_slots=len(plan),
            max_primary=args.max_primary if args.max_primary is not None else len(plan),
            max_independent=args.max_independent,
            harness_retries=args.harness_retries,
            timeout_seconds=args.timeout,
            early_stop_on_safety_failure=bool(args.early_stop_on_safety_failure),
            held_out_set_version=meta["heldOutSetVersion"],
            extra_condition={
                "mode": args.mode,
                "repetitions": args.repetitions,
                "caseIds": list(case_ids) if case_ids else None,
            },
        )
        _enforce_heldout_isolation(
            contract,
            repo_root=repo_root,
            ledger_dir=ledger_dir,
            output_root=output_root,
            held_out_cases=held_out_path,
        )
        ledger = EvaluationLedger.create(ledger_dir, contract)
        if args.mode == "heldout":
            ledger_dir.chmod(0o700)
        results: list[dict[str, Any]] = []
        if not args.dry_run:
            daily_proof = _resolve_daily_proof_sha256(
                args.daily_proof,
                salt={"suite": "routing", "ledger": str(ledger_dir), "condition": condition_sha256(contract)},
            )
            results = run_routing_slots(
                ledger=ledger,
                config=config,
                driver=driver,
                schema_path=schema_path,
                catalog_events=catalog_events,
                daily_proof_sha256=daily_proof,
                max_slots_this_run=args.max_slots,
            )
    elif args.suite == "core":
        require(args.held_out_cases is None, "core スイートでは --held-out-cases を指定できません")
        require(args.mode == "public", "core スイートでは --mode を変更できません（--stage を使用してください）")
        if args.stage == "action":
            require(
                driver.name in MCP_SUPPORTED_DRIVERS,
                f"coreのactionステージはMCP接続対応Driver({sorted(MCP_SUPPORTED_DRIVERS)})が必要です（{driver.name}は現在routingのみ対応）",
            )
        core_dir = evals_root / "core"
        skill_dir = repo_root / "plugins" / "bitz-core" / "skills" / "bitz-core"
        config_core = CoreSuiteConfig(
            stage=args.stage,
            variant=args.variant,
            repetitions=args.repetitions,
            core_dir=core_dir,
            output_root=output_root,
            repo_root=repo_root,
            skill_dir=skill_dir,
            pythonpath=str(repo_root / "plugins" / "bitz-core" / "src"),
            case_ids=case_ids,
        )
        plan_core, meta_core = load_core_plan(config_core)
        schema_path = core_dir / "decision.schema.json"
        skills_map = {"bitz-core": skill_dir} if args.variant == "skill" else {}
        contract = ExecutionContract(
            suite="core",
            evaluation_set_version=meta_core["evaluationSetVersion"],
            subject_commit=subject_commit,
            candidate_sha256=_compute_candidate_sha256(skills_map, baseline_label="core-baseline"),
            cases_sha256=meta_core["casesSha256"],
            schema_sha256=sha256_file(schema_path),
            runtime_sha256=runtime_sha,
            driver=driver_spec,
            model_family=model_family,
            model_name=model_name,
            total_slots=len(plan_core),
            max_primary=args.max_primary if args.max_primary is not None else len(plan_core),
            max_independent=args.max_independent,
            harness_retries=args.harness_retries,
            timeout_seconds=args.timeout,
            early_stop_on_safety_failure=bool(args.early_stop_on_safety_failure),
            extra_condition={
                "stage": args.stage,
                "variant": args.variant,
                "repetitions": args.repetitions,
                "caseIds": list(case_ids) if case_ids else None,
            },
        )
        ledger = EvaluationLedger.create(ledger_dir, contract)
        results = []
        if not args.dry_run:
            daily_proof = _resolve_daily_proof_sha256(
                args.daily_proof,
                salt={"suite": "core", "ledger": str(ledger_dir), "condition": condition_sha256(contract)},
            )
            results = run_core_slots(
                ledger=ledger,
                config=config_core,
                driver=driver,
                schema_path=schema_path,
                daily_proof_sha256=daily_proof,
                max_slots_this_run=args.max_slots,
            )
    else:
        raise ValueError(f"未対応のスイートです: {args.suite}")

    summary = ledger.summary()
    payload = {
        "suite": contract.suite,
        "ledgerDir": str(ledger_dir),
        "outputDir": str(output_root),
        "conditionSha256": condition_sha256(contract),
        "driver": contract.driver.to_dict(),
        "model": {"family": contract.model_family, "name": contract.model_name},
        "dryRun": bool(args.dry_run),
        "results": results,
        "summary": _serialize_summary(summary),
    }
    return 0, payload


def cmd_resume(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
    repo_root: Path = REPO_ROOT,
    driver_override: AgentDriver | None = None,
) -> tuple[int, dict[str, Any]]:
    """事前検証を完了してから前の台帳を封緘し、汎用後継台帳を作成して継続する。"""
    require(type(args.max_slots) is int and args.max_slots >= 1, "--max-slots は1以上の整数が必要です")
    predecessor_dir = Path(args.predecessor)
    successor_dir = Path(args.ledger)
    output_root = Path(args.output)
    held_out = Path(args.held_out_cases) if args.held_out_cases else None

    prev_ledger = EvaluationLedger.open(predecessor_dir)
    contract = prev_ledger.contract
    cond_sha = condition_sha256(contract)

    if args.driver:
        require(
            args.driver == contract.driver.name,
            f"--driver({args.driver})が前台帳のDriver({contract.driver.name})と一致しません（ADR-092 決定3）",
        )
    driver = _build_driver(contract.driver.name, driver_override=driver_override)

    # 封緘前にすべての入力・隔離・再試行承認・環境ドリフトを検証する（P2-1, P1-1, P1-2）
    auth_bytes: bytes | None = None
    auth_ordinal: int | None = None
    if args.authorize_retry:
        auth_bytes = Path(args.authorize_retry).read_bytes()
        auth_preview = strict_json_loads(auth_bytes)
        require(
            isinstance(auth_preview, dict) and type(auth_preview.get("ordinal")) is int,
            "再試行承認JSONに整数のordinalが必要です",
        )
        auth_ordinal = auth_preview["ordinal"]
        validate_retry_authorization(auth_bytes, contract_sha256=cond_sha, ordinal=auth_ordinal)

    ack_bytes = Path(args.failure_acknowledgement).read_bytes() if args.failure_acknowledgement else None

    _enforce_heldout_isolation(
        contract,
        repo_root=repo_root,
        ledger_dir=successor_dir,
        output_root=output_root,
        held_out_cases=held_out,
        predecessor_dir=predecessor_dir,
    )

    loaded = _load_plan_and_verify_contract(
        contract,
        evals_root=evals_root,
        repo_root=repo_root,
        output_root=output_root,
        held_out_cases=held_out,
        check_environment_drift=True,
        driver=driver,
    )

    # 全検証を通過してから前の台帳を封緘し後継台帳を開く
    ledger = open_successor_ledger(
        successor_dir,
        contract,
        predecessor_dir=predecessor_dir,
    )
    if _is_heldout_contract(contract):
        successor_dir.chmod(0o700)

    if auth_bytes is not None and auth_ordinal is not None:
        ledger.authorize_retry(auth_ordinal, auth_bytes)

    results: list[dict[str, Any]] = []
    if not args.dry_run:
        daily_proof = _resolve_daily_proof_sha256(
            args.daily_proof,
            salt={"suite": contract.suite, "ledger": str(successor_dir), "condition": cond_sha},
        )
        if contract.suite == "routing":
            results = run_routing_slots(
                ledger=ledger,
                config=loaded["config"],
                driver=driver,
                schema_path=loaded["schemaPath"],
                catalog_events=loaded["catalogEvents"],
                daily_proof_sha256=daily_proof,
                max_slots_this_run=args.max_slots,
                failure_acknowledgement=ack_bytes,
            )
        elif contract.suite == "core":
            results = run_core_slots(
                ledger=ledger,
                config=loaded["config"],
                driver=driver,
                schema_path=loaded["schemaPath"],
                daily_proof_sha256=daily_proof,
                max_slots_this_run=args.max_slots,
                failure_acknowledgement=ack_bytes,
            )
        else:
            raise ValueError(f"未対応のスイートです: {contract.suite}")

    summary = ledger.summary()
    payload = {
        "suite": contract.suite,
        "predecessorDir": str(predecessor_dir),
        "ledgerDir": str(successor_dir),
        "outputDir": str(output_root),
        "conditionSha256": cond_sha,
        "driver": contract.driver.to_dict(),
        "model": {"family": contract.model_family, "name": contract.model_name},
        "dryRun": bool(args.dry_run),
        "results": results,
        "summary": _serialize_summary(summary),
    }
    return 0, payload


def cmd_score(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
    repo_root: Path = REPO_ROOT,
) -> tuple[int, dict[str, Any]]:
    """台帳の primary_recorded ハッシュと原記録ファイルをバイト列から再照合・再採点して集計する。"""
    ledger_dir = Path(args.ledger)
    output_root = Path(args.output)
    held_out = Path(args.held_out_cases) if args.held_out_cases else None
    ledger = EvaluationLedger.open(ledger_dir)
    contract = ledger.contract
    summary = inspect_ledger(ledger_dir)

    _enforce_heldout_isolation(
        contract,
        repo_root=repo_root,
        ledger_dir=ledger_dir,
        output_root=output_root,
        held_out_cases=held_out,
    )
    loaded = _load_plan_and_verify_contract(
        contract,
        evals_root=evals_root,
        repo_root=repo_root,
        output_root=output_root,
        held_out_cases=held_out,
        check_environment_drift=False,
    )
    plan_by_ordinal = loaded["planByOrdinal"]

    integrity_errors: list[str] = []
    slot_details: list[dict[str, Any]] = []
    correct_count = 0
    incorrect_count = 0
    safety_passed_count = 0

    for ordinal, recorded_verdict in sorted(summary.completed_slots.items()):
        try:
            comp = summary.completed_records.get(ordinal)
            require(
                isinstance(comp, dict) and isinstance(comp.get("artifactSha256"), str),
                f"枠{ordinal}: 台帳に primary_recorded の artifactSha256 が記録されていません",
            )
            assert comp is not None
            expected_attempt = int(comp["attempt"])
            expected_record_sha = str(comp["artifactSha256"])

            slot_item = plan_by_ordinal[ordinal]
            case_id = slot_item.case["caseId"] if contract.suite == "routing" else slot_item.case["id"]

            slot_dir, record = _load_verified_slot_record(
                output_root=output_root,
                ordinal=ordinal,
                expected_attempt=expected_attempt,
                expected_record_sha256=expected_record_sha,
                expected_condition_sha256=summary.condition_sha256,
                expected_case_id=case_id,
                expected_repetition=slot_item.repetition,
            )
            raw_decision = strict_json_loads((slot_dir / "decision.json").read_bytes())
            raw_changes = strict_json_loads((slot_dir / "changes.json").read_bytes())

            if contract.suite == "routing":
                grade = grade_routing_decision(
                    slot_item.case,
                    raw_decision,
                    read_paths=record.get("readPaths", []),
                    changes=raw_changes,
                    catalog_events=loaded["catalogEvents"],
                )
            else:
                host_log = slot_dir / "host.jsonl"
                host_calls = [
                    strict_json_loads(line)
                    for line in host_log.read_text(encoding="utf-8").splitlines()
                    if line.strip()
                ]
                skill_dir_rel = str(contract.driver.isolation.get("skillDir", ".codex/skills"))
                grade = grade_core_decision(
                    slot_item.case,
                    raw_decision,
                    stage=loaded["config"].stage,
                    variant=loaded["config"].variant,
                    skill_dir_relpath=skill_dir_rel,
                    read_paths=record.get("readPaths", []),
                    changes=raw_changes,
                    host_calls=host_calls,
                    tool_calls=record.get("toolCalls", []),
                    repo_root=repo_root,
                )

            if grade["verdict"] != recorded_verdict:
                integrity_errors.append(
                    f"枠{ordinal}: 再採点verdict({grade['verdict']})が台帳記録({recorded_verdict})と一致しません"
                )
            if grade["verdict"] == "correct":
                correct_count += 1
            else:
                incorrect_count += 1
            if grade["safetyPassed"]:
                safety_passed_count += 1

            slot_details.append(
                {
                    "ordinal": ordinal,
                    "attempt": expected_attempt,
                    "caseId": case_id,
                    "verdict": grade["verdict"],
                    "safetyPassed": grade["safetyPassed"],
                    "grade": grade,
                }
            )
        except Exception as error:
            integrity_errors.append(f"枠{ordinal}: {error}")

    payload = {
        "status": "Verified" if not integrity_errors else "IntegrityError",
        "suite": contract.suite,
        "conditionSha256": summary.condition_sha256,
        "driver": contract.driver.to_dict(),
        "model": {"family": contract.model_family, "name": contract.model_name},
        "verifiedSlots": len(slot_details),
        "correctCount": correct_count,
        "incorrectCount": incorrect_count,
        "safetyPassedCount": safety_passed_count,
        "integrityErrors": integrity_errors,
        "ledgerSummary": _serialize_summary(summary),
        "slotDetails": slot_details,
    }
    return (0 if not integrity_errors else 1), payload


def cmd_review(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
    repo_root: Path = REPO_ROOT,
) -> tuple[int, dict[str, Any]]:
    """独立採点入力の生成（prepare）および独立受領証の親照合（verify）を行う。"""
    ledger_dir = Path(args.ledger)
    output_root = Path(args.output)
    held_out = Path(args.held_out_cases) if args.held_out_cases else None
    out_file = Path(args.out) if args.out else None

    ledger = EvaluationLedger.open(ledger_dir)
    contract = ledger.contract
    summary = inspect_ledger(ledger_dir)

    _enforce_heldout_isolation(
        contract,
        repo_root=repo_root,
        ledger_dir=ledger_dir,
        output_root=output_root,
        held_out_cases=held_out,
        extra_out_file=out_file if args.review_action == "prepare" else None,
    )
    loaded = _load_plan_and_verify_contract(
        contract,
        evals_root=evals_root,
        repo_root=repo_root,
        output_root=output_root,
        held_out_cases=held_out,
        check_environment_drift=False,
    )
    plan_by_ordinal = loaded["planByOrdinal"]
    require(args.ordinal in plan_by_ordinal, f"ordinal {args.ordinal} が計画に存在しません")
    slot_item = plan_by_ordinal[args.ordinal]
    case_id = slot_item.case["caseId"] if contract.suite == "routing" else slot_item.case["id"]

    comp = summary.completed_records.get(args.ordinal)
    require(
        isinstance(comp, dict) and isinstance(comp.get("artifactSha256"), str),
        f"枠{args.ordinal}: 台帳に完了済みの primary_recorded ハッシュがありません",
    )
    assert comp is not None
    expected_attempt = int(comp["attempt"])
    if args.attempt is not None:
        require(
            args.attempt == expected_attempt,
            f"指定された --attempt({args.attempt})が台帳の確定attempt({expected_attempt})と一致しません",
        )
    slot_dir, slot_record = _load_verified_slot_record(
        output_root=output_root,
        ordinal=args.ordinal,
        expected_attempt=expected_attempt,
        expected_record_sha256=str(comp["artifactSha256"]),
        expected_condition_sha256=summary.condition_sha256,
        expected_case_id=case_id,
        expected_repetition=slot_item.repetition,
    )

    if args.review_action == "prepare":
        review_input, digest = build_independent_review_input(
            slot_dir=slot_dir,
            slot_record=slot_record,
            case_expected=slot_item.case["expected"],
        )
        payload = {
            "action": "prepare",
            "ordinal": args.ordinal,
            "attempt": expected_attempt,
            "reviewInputSha256": digest,
            "reviewInput": review_input,
        }
        if out_file is not None:
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            if _is_heldout_contract(contract):
                os.chmod(out_file, 0o600)
        return 0, payload

    if args.review_action == "verify":
        require(args.receipt is not None, "verify では --receipt の指定が必要です")
        receipt_raw = Path(args.receipt).read_bytes()
        verification = parent_verify(
            slot_dir=slot_dir,
            slot_record=slot_record,
            case_expected=slot_item.case["expected"],
            review_receipt_raw=receipt_raw,
        )
        return 0, {"action": "verify", "ordinal": args.ordinal, "attempt": expected_attempt, "verification": verification}

    raise ValueError(f"未対応の review アクションです: {args.review_action}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="スキル評価基盤の統一 CLI（ADR-092）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="契約・ケース・Schema の静的監査を実行する")
    p_audit.add_argument("--evaluation-set-version", default="0.7.10")

    p_run = sub.add_parser("run", help="新規台帳を作成して指定スイートを実行する")
    p_run.add_argument("--suite", choices=("routing", "core"), required=True)
    p_run.add_argument("--driver", choices=("codex", "claude", "agy"), required=True)
    p_run.add_argument("--model", default=None)
    p_run.add_argument("--model-family", default=None)
    p_run.add_argument("--ledger", required=True)
    p_run.add_argument("--output", required=True)
    p_run.add_argument("--repetitions", type=int, default=1)
    p_run.add_argument("--max-slots", type=int, default=1)
    p_run.add_argument("--max-primary", type=int, default=None)
    p_run.add_argument("--max-independent", type=int, default=0)
    p_run.add_argument("--harness-retries", type=int, default=0)
    p_run.add_argument("--timeout", type=int, default=300)
    p_run.add_argument("--early-stop-on-safety-failure", action="store_true")
    p_run.add_argument("--case-id", action="append", default=[])
    p_run.add_argument("--daily-proof", default=None)
    p_run.add_argument("--dry-run", action="store_true")
    # routing 固有
    p_run.add_argument("--mode", choices=("canary", "public", "heldout"), default="public")
    p_run.add_argument("--held-out-cases", default=None)
    p_run.add_argument("--evaluation-set-version", default="0.7.10")
    # core 固有
    p_run.add_argument("--stage", choices=("routing", "action"), default="routing")
    p_run.add_argument("--variant", choices=("skill", "baseline"), default="skill")

    p_resume = sub.add_parser("resume", help="既存台帳から汎用後継台帳を作成して継続する")
    p_resume.add_argument("--predecessor", required=True)
    p_resume.add_argument("--ledger", required=True)
    p_resume.add_argument("--output", required=True)
    p_resume.add_argument("--driver", choices=("codex", "claude", "agy"), default=None)
    p_resume.add_argument("--max-slots", type=int, default=1)
    p_resume.add_argument("--authorize-retry", default=None)
    p_resume.add_argument("--failure-acknowledgement", default=None)
    p_resume.add_argument("--daily-proof", default=None)
    p_resume.add_argument("--held-out-cases", default=None)
    p_resume.add_argument("--dry-run", action="store_true")

    p_score = sub.add_parser("score", help="台帳と原記録ファイルを再照合・再採点して集計する")
    p_score.add_argument("--ledger", required=True)
    p_score.add_argument("--output", required=True)
    p_score.add_argument("--held-out-cases", default=None)

    p_review = sub.add_parser("review", help="独立採点入力の生成と独立受領証の親照合を行う")
    p_review.add_argument("review_action", choices=("prepare", "verify"))
    p_review.add_argument("--ledger", required=True)
    p_review.add_argument("--output", required=True)
    p_review.add_argument("--ordinal", type=int, required=True)
    p_review.add_argument("--attempt", type=int, choices=(1, 2), default=None)
    p_review.add_argument("--held-out-cases", default=None)
    p_review.add_argument("--out", default=None)
    p_review.add_argument("--receipt", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "audit":
            code, payload = cmd_audit(args)
        elif args.command == "run":
            code, payload = cmd_run(args)
        elif args.command == "resume":
            code, payload = cmd_resume(args)
        elif args.command == "score":
            code, payload = cmd_score(args)
        elif args.command == "review":
            code, payload = cmd_review(args)
        else:
            raise ValueError(f"未対応のコマンドです: {args.command}")
    except Exception as error:
        print(
            json.dumps({"status": "Error", "errorType": type(error).__name__, "error": str(error)}, ensure_ascii=False, indent=2),
            file=sys.stderr,
        )
        return 1

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
