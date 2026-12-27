"""隔離ワークスペースでの枠実行、原記録の保存と実ファイル照合（ADR-092、ADR-093）。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

from native_evidence import parse_json

from .contract import (
    ExecutionContract,
    canonical_json_bytes,
    require,
    require_matching_condition,
    sha256_bytes,
    sha256_file,
)
from .drivers.base import AgentDriver, ParsedTrace, TurnResult
from .stop_policy import HarnessFault

ARTIFACT_FILES = ("trace.jsonl", "stderr.log", "host.jsonl", "changes.json", "decision.json")


def snapshot_workspace(workspace: Path) -> dict[str, str]:
    """ワークスペース内の全ファイル・シンボリックリンクの相対パス→ハッシュ対応を返す（.git配下を除く）。

    シンボリックリンクは外部ファイルを読まずにリンク先文字列をハッシュ化し、dangling/ディレクトリsymlinkも検出する。
    """
    root = Path(workspace)
    result: dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        rel_dir = current.relative_to(root)
        dirnames[:] = sorted(d for d in dirnames if d not in (".git", "__pycache__"))
        for dirname in list(dirnames):
            entry = current / dirname
            if entry.is_symlink():
                rel = (rel_dir / dirname).as_posix()
                result[rel] = "symlink:" + sha256_bytes(os.readlink(entry).encode("utf-8", errors="surrogateescape"))
                dirnames.remove(dirname)
        for filename in sorted(filenames):
            entry = current / filename
            rel = (rel_dir / filename).as_posix()
            if entry.is_symlink():
                result[rel] = "symlink:" + sha256_bytes(os.readlink(entry).encode("utf-8", errors="surrogateescape"))
            elif entry.is_file():
                result[rel] = sha256_file(entry)
    return dict(sorted(result.items()))


def diff_snapshots(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    """実行前後のスナップショットから created / deleted / modified を計算する。"""
    before_keys = set(before)
    after_keys = set(after)
    return {
        "created": sorted(after_keys - before_keys),
        "deleted": sorted(before_keys - after_keys),
        "modified": sorted(k for k in before_keys & after_keys if before[k] != after[k]),
    }


def verify_slot_artifacts(slot_dir: Path) -> None:
    """保存済み原記録ファイルがすべて非シンボリックリンクの実ファイルとして存在することを検証する。"""
    root = Path(slot_dir)
    for filename in ARTIFACT_FILES:
        target = root / filename
        require(not target.is_symlink(), f"原記録ファイルがシンボリックリンクです: {filename}")
        require(target.is_file(), f"原記録ファイルが存在しません: {target}")


def load_verified_slot_record(
    *,
    output_root: Path,
    ordinal: int,
    expected_attempt: int,
    expected_record_path: str,
    expected_condition: dict[str, Any],
    expected_case_id: str,
    expected_repetition: int,
    expected_record: dict[str, Any] | None = None,
) -> tuple[Path, dict[str, Any]]:
    """台帳の primary_recorded パスと確定 attempt に基づき slot-record.json と原記録を構造照合して返す。"""
    expected_rel = f"slot-{ordinal:04d}-attempt-{expected_attempt}/slot-record.json"
    require(
        expected_record_path == expected_rel,
        f"枠{ordinal}: 台帳の recordPath({expected_record_path}) が確定 attempt のパス({expected_rel})と一致しません",
    )
    slot_dir = Path(output_root) / f"slot-{ordinal:04d}-attempt-{expected_attempt}"
    require(not slot_dir.is_symlink(), f"枠{ordinal}: 原記録ディレクトリがシンボリックリンクです")
    record_path = slot_dir / "slot-record.json"
    require(record_path.is_file() and not record_path.is_symlink(), f"枠{ordinal}: 原記録ファイルが存在しないかシンボリックリンクです: {record_path}")
    record = parse_json(record_path.read_text(encoding="utf-8"))
    require(isinstance(record, dict), f"枠{ordinal}: slot-record.json はdictが必要です")
    verify_slot_artifacts(slot_dir)
    raw_decision = parse_json((slot_dir / "decision.json").read_text(encoding="utf-8"))
    raw_changes = parse_json((slot_dir / "changes.json").read_text(encoding="utf-8"))
    require(
        canonical_json_bytes(record.get("decision")) == canonical_json_bytes(raw_decision),
        f"枠{ordinal}: slot-record.json と decision.json が一致しません",
    )
    require(
        canonical_json_bytes(record.get("changes")) == canonical_json_bytes(raw_changes),
        f"枠{ordinal}: slot-record.json と changes.json が一致しません",
    )
    require_matching_condition(record.get("condition"), expected_condition, f"枠{ordinal}: slot-record.json の condition")
    require(type(record.get("ordinal")) is int and record["ordinal"] == ordinal, f"枠{ordinal}: slot-record.json の ordinal が一致しません")
    require(record.get("caseId") == expected_case_id, f"枠{ordinal}: slot-record.json の caseId が一致しません")
    require(
        type(record.get("repetition")) is int and record["repetition"] == expected_repetition,
        f"枠{ordinal}: slot-record.json の repetition が一致しません",
    )
    if expected_record is not None or expected_condition.get("suite") in ("sdd", "quality"):
        _verify_execution(record, expected_record, expected_condition, ordinal)
    return slot_dir, record


def _verify_execution(
    record: dict[str, Any], expected: dict[str, Any] | None, condition: dict[str, Any], ordinal: int,
) -> None:
    """行動評価では契約したドライバーの成功記録だけを受理し、実行直後は戻り値全体とも照合する。"""
    label = f"枠{ordinal}: slot-record.json"
    require(canonical_json_bytes(record["condition"]) == canonical_json_bytes(condition), f"{label} の condition が一致しません")
    changes = record.get("changes")
    require(
        isinstance(changes, dict)
        and set(changes) == {"created", "deleted", "modified"}
        and all(isinstance(paths, list) and all(isinstance(path, str) for path in paths) for paths in changes.values()),
        f"{label} の changes が不正です",
    )
    if expected is not None:
        require(canonical_json_bytes(record) == canonical_json_bytes(expected), f"{label} と実行結果が一致しません")
    driver = condition.get("driver")
    require(
        isinstance(driver, dict) and isinstance(driver.get("name"), str) and record.get("driver") == driver["name"],
        f"{label} の driver が契約と一致しません",
    )
    require(type(record.get("returncode")) is int and record["returncode"] == 0, f"{label} の終了コードが不正です")
    require(isinstance(record.get("decision"), dict), f"{label} の decision はdictが必要です")
    require(record.get("artifactFiles") == list(ARTIFACT_FILES), f"{label} の artifactFiles が一致しません")


def execute_slot(
    *,
    slot_dir: Path,
    workspace: Path,
    driver: AgentDriver,
    contract: ExecutionContract,
    ordinal: int,
    case_id: str,
    repetition: int,
    prompt: str,
    schema_path: Path,
    skills: dict[str, Path] | None = None,
    mcp_config_path: Path | None = None,
    host_log_path: Path | None = None,
) -> dict[str, Any]:
    """1枠を実行し、原記録・変更差分・slot-record.json を保存して返す。

    タイムアウト・起動失敗等の HarnessFault が発生した場合も原記録と変更差分を保存したうえで送出する。
    既存の原記録（slot-record.json）があるディレクトリへの上書きは拒否する（ADR-068 D2）。
    """
    contract.validate()
    out_dir = Path(slot_dir).resolve()
    require(not (out_dir / "slot-record.json").exists(), f"既存の原記録を上書きできません: {out_dir / 'slot-record.json'}")
    out_dir.mkdir(parents=True, exist_ok=True)
    ws = Path(workspace).resolve()
    ws.mkdir(parents=True, exist_ok=True)
    schema_abs = Path(schema_path).resolve()
    mcp_abs = Path(mcp_config_path).resolve() if mcp_config_path is not None else None

    if skills:
        driver.install_skills(ws, skills)

    host_log = Path(host_log_path) if host_log_path is not None else (out_dir / "host.jsonl")
    if not host_log.exists():
        host_log.touch()

    before = snapshot_workspace(ws)
    condition = contract.to_dict()

    codex_routing = contract.suite == "routing" and driver.name == "codex"
    raised_fault: HarnessFault | None = None
    try:
        turn: TurnResult = driver.run_turn(
            workspace=ws,
            prompt=prompt,
            schema_path=schema_abs,
            output_dir=out_dir,
            model=contract.model_name,
            timeout_seconds=contract.timeout_seconds,
            mcp_config_path=mcp_abs,
        )
    except HarnessFault as error:
        raised_fault = error
        partial = ""
        if codex_routing and isinstance(error.__cause__, subprocess.TimeoutExpired):
            output = error.__cause__.stdout or ""
            partial = output.decode("utf-8", errors="replace") if isinstance(output, bytes) else output
        turn = TurnResult(
            command=(),
            returncode=-1,
            wall_ms=0,
            stdout=partial,
            stderr=str(error),
            parsed=ParsedTrace(decision=None, fault=error),
        )
    finally:
        # ドライバーが解析中に失敗しても、実行前後の差分を残す。
        if codex_routing:
            changes = diff_snapshots(before, snapshot_workspace(ws))
            (out_dir / "changes.json").write_bytes(canonical_json_bytes(changes) + b"\n")

    (out_dir / "trace.jsonl").write_text(turn.stdout, encoding="utf-8")
    (out_dir / "stderr.log").write_text(turn.stderr, encoding="utf-8")
    if host_log.resolve() != (out_dir / "host.jsonl").resolve():
        (out_dir / "host.jsonl").write_bytes(host_log.read_bytes())

    if not codex_routing:
        changes = diff_snapshots(before, snapshot_workspace(ws))
        (out_dir / "changes.json").write_bytes(canonical_json_bytes(changes) + b"\n")

    decision_payload = turn.parsed.decision if turn.parsed.decision is not None else None
    (out_dir / "decision.json").write_bytes(canonical_json_bytes(decision_payload) + b"\n")

    record: dict[str, Any] = {
        "condition": condition,
        "ordinal": ordinal,
        "caseId": case_id,
        "repetition": repetition,
        "driver": driver.name,
        "command": list(turn.command),
        "returncode": turn.returncode,
        "wallMs": turn.wall_ms,
        "usage": turn.parsed.usage.to_dict(),
        "readPaths": list(turn.parsed.read_paths),
        "toolCalls": [
            {"name": call.name, "arguments": call.arguments, "readPath": call.read_path}
            for call in turn.parsed.tool_calls
        ],
        "changes": changes,
        "decision": decision_payload,
        "artifactFiles": list(ARTIFACT_FILES),
    }
    record_bytes = canonical_json_bytes(record) + b"\n"
    (out_dir / "slot-record.json").write_bytes(record_bytes)

    if raised_fault is not None:
        raise raised_fault
    if turn.parsed.fault is not None:
        raise turn.parsed.fault
    if turn.returncode != 0:
        raise ValueError(f"{driver.name} の終了コードが非0です: {turn.returncode}")
    if decision_payload is None:
        raise ValueError(f"{driver.name} の出力から構造化判断(decision)を取得できませんでした")

    return record
