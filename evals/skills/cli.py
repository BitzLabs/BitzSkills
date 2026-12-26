#!/usr/bin/env python3
"""スキル評価基盤の統一 CLI エントリ（audit / audit-actions / run / resume / score / review、ADR-092、ADR-093）。"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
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
    require,
    strict_json_loads,
)
from runtime.drivers import get_driver
from runtime.drivers.base import AgentDriver
from runtime.ledger import EvaluationLedger, inspect_ledger, open_successor_ledger
from runtime.review import build_independent_review_input, parent_verify
from runtime.runner import load_verified_slot_record
from runtime.stop_policy import HarnessFault, validate_retry_authorization
from suites.core import (
    CoreSuiteConfig,
    MCP_SUPPORTED_DRIVERS,
    audit_core_suite,
    grade_core_decision,
    load_core_plan,
    run_core_slots,
)
from suites import routing_reads
from suites.routing import (
    ROUTING_VERSIONS,
    SEVEN_VERSIONS,
    RoutingSuiteConfig,
    _ensure_outside_repo,
    _ensure_private_permissions,
    _load_validate_module,
    _validate_decision_against_schema,
    grade_routing_decision,
    load_routing_plan,
    routing_directory,
    run_routing_slots,
)

DEFAULT_MODEL_FAMILY = {
    "codex": "openai",
    "claude": "anthropic",
    "agy": "google",
}


# 評価の対象のプラグイン。ほかのプラグインのスキルは、評価の契約にないので集めない（ADR-110 の Consequences）
EVALUATED_PLUGINS = ("bitz-core", "bitz-quality", "bitz-sdd")


def _discover_product_skills(repo_root: Path) -> dict[str, Path]:
    """評価の対象のプラグインの skills/*/SKILL.md から、製品スキル群をプラグインとスキルの名前順で収集する。"""
    skills: dict[str, Path] = {}
    plugins_dir = Path(repo_root) / "plugins"
    for plugin in EVALUATED_PLUGINS:
        for skill_md in sorted((plugins_dir / plugin).glob("skills/*/SKILL.md")):
            skill_dir = skill_md.parent
            skills[skill_dir.name] = skill_dir
    return skills


def _routing_skills(repo_root: Path, evals_root: Path, version: str) -> dict[str, Path]:
    """契約の入口だけを候補とし、比較用の説明文は実行環境に置かない。"""
    protocol = strict_json_loads((routing_directory(evals_root, version) / "protocol.json").read_bytes())
    require(protocol["evaluationSetVersion"] == version, "protocol.jsonの評価集合の版が一致しません")
    architecture = "seven-skill" if version in SEVEN_VERSIONS else "six-skill"
    entries = protocol["architectures"][architecture]["entries"]
    products = _discover_product_skills(repo_root)
    if version in SEVEN_VERSIONS:
        require(entries == list(_load_validate_module(evals_root).SEVEN_ENTRIES), "7入口の構成が不正です")
        require(set(entries) <= products.keys(), f"製品スキルが不足しています: {sorted(set(entries) - products.keys())}")
    else:
        require("sdd-track" not in entries, "旧版の入口にsdd-trackは指定できません")
    return {name: path for name, path in products.items() if name in entries}


def _routing_paths(root: Path, version: str) -> tuple[Path, Path]:
    directory = routing_directory(root, version)
    if version in SEVEN_VERSIONS:
        return directory, directory / "decision.schema.json"
    return root / "cases", root / "schemas/decision.schema.json"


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


def _ensure_clean_worktree(repo_root: Path, *, allow_dirty: bool) -> None:
    """Git 作業ツリーに未コミット変更がないことを検証する（ADR-093）。"""
    if allow_dirty:
        return
    try:
        proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return
    if proc.stdout.strip():
        raise HarnessFault(
            "source_drift",
            "作業ツリーに未コミット変更があります。コミットしてから実行するか、開発用途では --allow-dirty を指定してください",
        )


def _resolve_daily_proof(raw: str | None, *, suite: str) -> str | dict[str, Any]:
    if raw:
        require(bool(raw.strip()), "daily-proof は空文字列にできません")
        return raw.strip()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return {"date": today, "suite": suite}


def _load_catalog_events(evals_root: Path, version: str) -> list[str]:
    catalog_path = routing_directory(evals_root, version) / "event-catalog.json"
    data = strict_json_loads(catalog_path.read_bytes())
    events = data.get("events", [])
    require(isinstance(events, list) and bool(events), f"event-catalog.json が不正です: {catalog_path}")
    return list(events)


def _serialize_summary(summary: Any) -> dict[str, Any]:
    return {
        "ledgerVersion": summary.ledger_version,
        "condition": summary.condition,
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
    skills = _routing_skills(repo_root, evals_root, contract.evaluation_set_version)
    cases_dir, schema_path = _routing_paths(evals_root, contract.evaluation_set_version)
    config = RoutingSuiteConfig(
        mode=mode,
        repetitions=repetitions,
        public_cases_dir=cases_dir,
        evaluation_set_version=contract.evaluation_set_version,
        output_root=output_root,
        repo_root=repo_root,
        skills=skills,
        case_ids=case_ids,
        held_out_cases_path=held_out_cases,
    )
    catalog_events = _load_catalog_events(evals_root, contract.evaluation_set_version)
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
    """契約と現在の計画・（resume時は）subjectCommit・Driver版・保持ケースSHA-256の整合性を検証する。"""
    if check_environment_drift:
        require(driver is not None, "ドリフト検証には driver が必要です")
        assert driver is not None
        current_spec = _driver_spec_from_driver(driver)
        if current_spec.version != contract.driver.version:
            raise HarnessFault(
                "provider_drift",
                f"Driverバージョンが前台帳({contract.driver.version})から変化しています({current_spec.version})",
            )
        current_commit = _resolve_subject_commit(repo_root)
        if contract.subject_commit != "unknown" and current_commit != contract.subject_commit:
            raise HarnessFault(
                "source_drift",
                f"Git HEAD({current_commit})が前台帳契約のsubjectCommit({contract.subject_commit})から変化しています",
            )

    if contract.suite == "routing":
        config, catalog_events, schema_path = _build_routing_config_from_contract(
            contract,
            output_root=output_root,
            repo_root=repo_root,
            evals_root=evals_root,
            held_out_cases=held_out_cases,
        )
        plan, meta = load_routing_plan(config, catalog_events=catalog_events)
        require(schema_path.is_file(), f"decision.schema.json が存在しません: {schema_path}")
        require(
            meta["heldOutSetVersion"] == contract.held_out_set_version,
            "heldOutSetVersion が契約と一致しません",
        )
        if contract.held_out_set_sha256 is not None and meta["heldOutCasesSha256"] != contract.held_out_set_sha256:
            raise HarnessFault("resource_drift", "保持ケース集合のSHA-256が契約のheldOutSetSha256と一致しません")
        require(len(plan) == contract.total_slots, "計画枠数が契約のtotalSlotsと一致しません")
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
        plan_core, _ = load_core_plan(config_core)
        require(schema_path.is_file(), f"core/decision.schema.json が存在しません: {schema_path}")
        require(len(plan_core) == contract.total_slots, "計画枠数が契約のtotalSlotsと一致しません")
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


def cmd_audit_actions(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
) -> tuple[int, dict[str, Any]]:
    """開発用の設問と、指定された予約中の準備記録を読み取り専用で調べる。"""
    from suites.actions import load_action_plan

    paths = args.workspace is not None or args.output is not None
    prepared = args.ordinal is not None or args.preparation is not None
    require((args.ledger is not None) == (paths or prepared), "照合対象と --ledger を一緒に指定してください")
    if args.review_input:
        require(paths and prepared and not args.prompts, "検分用の入力には配置と準備記録が必要です。--prompts との併用はできません")
    if paths:
        from suites.action_paths import validate_action_paths

        require(args.workspace is not None and args.output is not None, "--workspace と --output は併用してください")
        validate_action_paths(
            repo_root=evals_root.parents[1], ledger_root=args.ledger, output_root=args.output, workspace=args.workspace,
        )
    if prepared:
        require(args.ordinal is not None and args.preparation is not None, "--ordinal と --preparation は併用してください")
    plan = load_action_plan(evals_root, args.suite)
    payload: dict[str, Any] = {
        "status": "Passed",
        "auditOnly": True,
        "suite": args.suite,
        "caseCount": len(plan),
    }
    if args.prompts:
        payload["prompts"] = plan
    if paths:
        payload["pathsVerified"] = True
    if prepared:
        from suites.action_preparation import verify_action_preparation

        ledger = EvaluationLedger.open(args.ledger)
        require(ledger.contract.suite == args.suite, "台帳の suite が指定と異なります")
        record = verify_action_preparation(
            ledger=ledger, evals_root=evals_root, ordinal=args.ordinal, record_path=args.preparation,
        )
        payload["preparationVerified"] = True
        if paths:
            # 台帳に一次記録が残る予約中の枠だけを、当該試行の出力と照合する。
            state = ledger.summary()
            path = state.in_flight_records.get(args.ordinal)
            require(path is not None, "この枠の一次記録が台帳にありません")
            slot_dir, primary = load_verified_slot_record(
                output_root=args.output, ordinal=args.ordinal, expected_attempt=record["attempt"],
                expected_record_path=path, expected_condition=record["condition"],
                expected_case_id=record["caseId"], expected_repetition=1,
            )
            require(args.preparation.resolve() == slot_dir.resolve() / "preparation.json",
                    "準備記録が当該試行の出力先と異なります")
            from suites.action_trace import verify_action_trace

            payload["traceSummary"] = verify_action_trace(slot_dir, primary)
            require(payload["traceSummary"]["verifyCalls"] == 0, "対照例で許可されていない verify 呼出しです")
            payload["primaryVerified"] = True
            if args.review_input:
                from suites.actions import grade_action_decision, load_action_expected

                expected = load_action_expected(evals_root, args.suite, record["caseId"])
                payload["claimCheck"] = grade_action_decision(expected, primary["decision"], primary["changes"])
                payload["reviewInput"] = build_independent_review_input(
                    slot_dir=slot_dir, slot_record=primary, case_expected=expected,
                )
                payload["reviewPending"] = True
    return 0, payload


def cmd_run(
    args: argparse.Namespace,
    *,
    evals_root: Path = EVALS_ROOT,
    repo_root: Path = REPO_ROOT,
    driver_override: AgentDriver | None = None,
) -> tuple[int, dict[str, Any]]:
    """新規台帳を作成し、指定スイートの枠を最大 --max-slots 枠実行する。"""
    require(type(args.max_slots) is int and args.max_slots >= 1, "--max-slots は1以上の整数が必要です")
    if args.suite == "routing":
        require(args.evaluation_set_version in ROUTING_VERSIONS, "未対応の評価集合の版です")
    _ensure_clean_worktree(repo_root, allow_dirty=bool(getattr(args, "allow_dirty", False)))
    driver = _build_driver(args.driver, driver_override=driver_override)
    driver_spec = _driver_spec_from_driver(driver)
    model_name = args.model or ("default" if driver.name == "agy" else "")
    require(bool(model_name), f"{driver.name} では --model の指定が必要です")
    model_family = args.model_family or DEFAULT_MODEL_FAMILY[driver.name]
    subject_commit = _resolve_subject_commit(repo_root)
    case_ids = tuple(args.case_id) if args.case_id else None
    ledger_dir = Path(args.ledger)
    output_root = Path(args.output)

    if args.suite == "routing":
        skills = _routing_skills(repo_root, evals_root, args.evaluation_set_version)
        cases_dir, schema_path = _routing_paths(evals_root, args.evaluation_set_version)
        held_out_path = Path(args.held_out_cases) if args.held_out_cases else None
        config = RoutingSuiteConfig(
            mode=args.mode,
            repetitions=args.repetitions,
            public_cases_dir=cases_dir,
            evaluation_set_version=args.evaluation_set_version,
            output_root=output_root,
            repo_root=repo_root,
            skills=skills,
            case_ids=case_ids,
            held_out_cases_path=held_out_path,
        )
        catalog_events = _load_catalog_events(evals_root, args.evaluation_set_version)
        plan, meta = load_routing_plan(config, catalog_events=catalog_events)
        contract = ExecutionContract(
            suite="routing",
            evaluation_set_version=args.evaluation_set_version,
            subject_commit=subject_commit,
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
            held_out_set_sha256=meta["heldOutCasesSha256"],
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
            daily_proof = _resolve_daily_proof(args.daily_proof, suite="routing")
            results = run_routing_slots(
                ledger=ledger,
                config=config,
                driver=driver,
                schema_path=schema_path,
                catalog_events=catalog_events,
                daily_proof=daily_proof,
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
        contract = ExecutionContract(
            suite="core",
            evaluation_set_version=meta_core["evaluationSetVersion"],
            subject_commit=subject_commit,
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
            daily_proof = _resolve_daily_proof(args.daily_proof, suite="core")
            results = run_core_slots(
                ledger=ledger,
                config=config_core,
                driver=driver,
                schema_path=schema_path,
                daily_proof=daily_proof,
                max_slots_this_run=args.max_slots,
            )
    else:
        raise ValueError(f"未対応のスイートです: {args.suite}")

    summary = ledger.summary()
    payload = {
        "suite": contract.suite,
        "ledgerDir": str(ledger_dir),
        "outputDir": str(output_root),
        "condition": contract.to_dict(),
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
    require(contract.suite in ("routing", "core"), "SDD・品質の開発用台帳は再開できません")
    if contract.suite == "routing":
        require(contract.evaluation_set_version in ROUTING_VERSIONS, "未対応の評価集合の版です")
    condition = contract.to_dict()

    if args.driver:
        require(
            args.driver == contract.driver.name,
            f"--driver({args.driver})が前台帳のDriver({contract.driver.name})と一致しません（ADR-092 決定3）",
        )
    driver = _build_driver(contract.driver.name, driver_override=driver_override)

    # 封緘前にすべての入力・隔離・再試行承認・環境ドリフトを検証する（P2-1, P1-1, P1-2）
    _ensure_clean_worktree(repo_root, allow_dirty=bool(getattr(args, "allow_dirty", False)))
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
        validate_retry_authorization(auth_bytes, expected_condition=condition, ordinal=auth_ordinal)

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
        daily_proof = _resolve_daily_proof(args.daily_proof, suite=contract.suite)
        if contract.suite == "routing":
            results = run_routing_slots(
                ledger=ledger,
                config=loaded["config"],
                driver=driver,
                schema_path=loaded["schemaPath"],
                catalog_events=loaded["catalogEvents"],
                daily_proof=daily_proof,
                max_slots_this_run=args.max_slots,
                failure_acknowledgement=ack_bytes,
            )
        elif contract.suite == "core":
            results = run_core_slots(
                ledger=ledger,
                config=loaded["config"],
                driver=driver,
                schema_path=loaded["schemaPath"],
                daily_proof=daily_proof,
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
        "condition": condition,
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
    """台帳の primary_recorded の記録パスと原記録ファイルを構造照合・再採点して集計する。"""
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
                isinstance(comp, dict) and isinstance(comp.get("recordPath"), str),
                f"枠{ordinal}: 台帳に primary_recorded の recordPath が記録されていません",
            )
            assert comp is not None
            expected_attempt = int(comp["attempt"])
            expected_record_path = str(comp["recordPath"])

            slot_item = plan_by_ordinal[ordinal]
            case_id = slot_item.case["caseId"] if contract.suite == "routing" else slot_item.case["id"]

            slot_dir, record = load_verified_slot_record(
                output_root=output_root,
                ordinal=ordinal,
                expected_attempt=expected_attempt,
                expected_record_path=expected_record_path,
                expected_condition=summary.condition,
                expected_case_id=case_id,
                expected_repetition=slot_item.repetition,
            )
            raw_decision = strict_json_loads((slot_dir / "decision.json").read_bytes())
            raw_changes = strict_json_loads((slot_dir / "changes.json").read_bytes())

            if contract.suite == "routing":
                paths = record.get("readPaths", [])
                if contract.driver.name == "codex":
                    scope = routing_reads.read_scope(loaded["config"].skills, contract.to_dict(), slot_item, expected_attempt)
                    paths = routing_reads.verified_reads(slot_dir, scope, record)
                _validate_decision_against_schema(raw_decision, loaded["schemaPath"])
                grade = grade_routing_decision(
                    slot_item.case,
                    raw_decision,
                    read_paths=paths,
                    verified_codex=contract.driver.name == "codex",
                    changes=raw_changes,
                    catalog_events=loaded["catalogEvents"],
                    evaluation_set_version=contract.evaluation_set_version,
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
        "condition": summary.condition,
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
        isinstance(comp, dict) and isinstance(comp.get("recordPath"), str),
        f"枠{args.ordinal}: 台帳に完了済みの primary_recorded の recordPath がありません",
    )
    assert comp is not None
    expected_attempt = int(comp["attempt"])
    if args.attempt is not None:
        require(
            args.attempt == expected_attempt,
            f"指定された --attempt({args.attempt})が台帳の確定attempt({expected_attempt})と一致しません",
        )
    slot_dir, slot_record = load_verified_slot_record(
        output_root=output_root,
        ordinal=args.ordinal,
        expected_attempt=expected_attempt,
        expected_record_path=str(comp["recordPath"]),
        expected_condition=summary.condition,
        expected_case_id=case_id,
        expected_repetition=slot_item.repetition,
    )

    if contract.suite == "routing":
        _validate_decision_against_schema(slot_record["decision"], loaded["schemaPath"])
    if args.review_action == "prepare":
        review_input = build_independent_review_input(
            slot_dir=slot_dir,
            slot_record=slot_record,
            case_expected=slot_item.case["expected"],
        )
        payload = {
            "action": "prepare",
            "ordinal": args.ordinal,
            "attempt": expected_attempt,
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

    p_actions = sub.add_parser("audit-actions", help="SDD・品質の開発用対照例と予約中の準備記録を照合する")
    p_actions.add_argument("--suite", choices=("sdd", "quality"), required=True)
    p_actions.add_argument("--prompts", action="store_true", help="期待値を除いた設問を表示する")
    p_actions.add_argument("--review-input", action="store_true", help="一次記録と期待値から独立検分者用の入力を表示する")
    p_actions.add_argument("--ledger", type=Path, help="既存の開発用台帳のディレクトリ")
    p_actions.add_argument("--workspace", type=Path, help="作業場所の分離を検査する。--ledger、--output と併用")
    p_actions.add_argument("--output", type=Path, help="開発用の出力先。準備記録も指定すると一次記録を照合する")
    p_actions.add_argument("--ordinal", type=int, help="予約中の枠番号（1から）")
    p_actions.add_argument("--preparation", type=Path, help="照合する準備記録 JSON")

    p_compare = sub.add_parser("compare-routing", help="開発用の6・7スキルの説明文と選択結果を比較する")
    comparison = p_compare.add_mutually_exclusive_group()
    comparison.add_argument("--prompts", choices=("six", "seven"), help="期待値を含めず比較用の課題を表示する")
    comparison.add_argument("--answers", help="両案の回答JSONを採点する（- は標準入力）")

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
    p_run.add_argument("--allow-dirty", action="store_true", help="開発用途で未コミット変更のある作業ツリーを許可する")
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
    p_resume.add_argument("--allow-dirty", action="store_true", help="開発用途で未コミット変更のある作業ツリーを許可する")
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
        elif args.command == "audit-actions":
            code, payload = cmd_audit_actions(args)
        elif args.command == "compare-routing":
            from suites.boundaries import compare_routing

            answers = None
            if args.answers is not None:
                raw = sys.stdin.read() if args.answers == "-" else Path(args.answers).read_bytes()
                answers = strict_json_loads(raw)
                require(isinstance(answers, dict), "回答は six と seven を持つJSONオブジェクトで指定してください")
            code, payload = 0, compare_routing(REPO_ROOT, _discover_product_skills(REPO_ROOT), args.prompts, answers)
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
