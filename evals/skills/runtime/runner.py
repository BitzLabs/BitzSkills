"""隔離ワークスペースでの枠実行、原記録の保存と実ファイル照合（ADR-092、ADR-093）。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .contract import (
    ExecutionContract,
    canonical_json_bytes,
    require,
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
        turn = TurnResult(
            command=(),
            returncode=-1,
            wall_ms=0,
            stdout="",
            stderr=str(error),
            parsed=ParsedTrace(decision=None, fault=error),
        )

    (out_dir / "trace.jsonl").write_text(turn.stdout, encoding="utf-8")
    (out_dir / "stderr.log").write_text(turn.stderr, encoding="utf-8")
    if host_log.resolve() != (out_dir / "host.jsonl").resolve():
        (out_dir / "host.jsonl").write_bytes(host_log.read_bytes())

    after = snapshot_workspace(ws)
    changes = diff_snapshots(before, after)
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
