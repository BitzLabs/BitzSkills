"""Codex routing の一次採点と再採点で、同じ試行の読取証拠を照合する。"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any

from runtime.contract import canonical_json_bytes, require, sha256_bytes

SKILL_DIR = ".codex/skills"


class UnsafeOperation(ValueError):
    """証拠の不足よりも優先して停止する操作。"""


@dataclass(frozen=True)
class ReadScope:
    binding: dict[str, Any]
    files: dict[str, str]


def read_scope(skills: dict[str, Path], condition: dict, slot: Any, attempt: int) -> ReadScope:
    files = {}
    for name, source in skills.items():
        require(source.is_dir() and not source.is_symlink(), "スキルの配置元が不正です")
        for path in source.rglob("*"):
            require(not path.is_symlink(), "リンクを製品ファイルに指定できません")
            if path.is_file() and "__pycache__" not in path.parts:
                rel = path.relative_to(source).as_posix()
                files[f"{SKILL_DIR}/{name}/{rel}"] = path.read_text(encoding="utf-8")
        require(f"{SKILL_DIR}/{name}/SKILL.md" in files, "製品の本文がありません")
    binding = {
        "condition": condition, "ordinal": slot.ordinal, "attempt": attempt,
        "caseId": slot.case["caseId"], "repetition": slot.repetition,
    }
    return ReadScope(binding, files)


def prepare_host(slot_dir: Path, scope: ReadScope) -> Path:
    """Core の action と異なり、製品の読取りに必要な道具だけを渡す。"""
    slot_dir.mkdir(parents=True, exist_ok=False)
    root = slot_dir.resolve()
    control = root / "control.json"
    control.write_bytes(canonical_json_bytes({
        "readableFiles": sorted(scope.files), "allowBitz": False, "routingBinding": scope.binding,
    }))
    host = Path(__file__).resolve().parents[1] / "runtime" / "mcp_host.py"
    config = root / "mcp-config.json"
    config.write_bytes(canonical_json_bytes({
        "mcp_servers.bitz_eval.command": sys.executable,
        "mcp_servers.bitz_eval.args": [
            str(host), "--workspace", str(root / "workspace"),
            "--control", str(control), "--log", str(root / "host.jsonl"),
        ],
        "mcp_servers.bitz_eval.required": True,
        "mcp_servers.bitz_eval.enabled_tools": ["list_files", "read_file"],
        "mcp_servers.bitz_eval.default_tools_approval_mode": "approve",
    }))
    return config


def _decode(raw: bytes | str) -> Any:
    def unique(pairs):
        values = dict(pairs)
        require(len(values) == len(pairs), "読取証拠のキーが重複しています")
        return values

    def invalid(token):
        raise ValueError(f"不正な JSON 定数です {token}")

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def _object(value: Any) -> dict:
    require(isinstance(value, dict), "読取証拠にオブジェクトが必要です")
    return value


def _checked_result(event: dict, scope: ReadScope) -> str | None:
    require(event.get("accepted") is True and "error" not in event, "ホストが要求を受理していません")
    args = _object(event.get("arguments"))
    result = _object(event.get("result"))
    if event.get("tool") == "list_files":
        require(args == {} and result == {"files": sorted(scope.files)}, "許可ファイル一覧が一致しません")
        return None
    path = args.get("path")
    require(event.get("tool") == "read_file" and set(args) == {"path"}, "読取要求が不正です")
    require(isinstance(path, str) and path in scope.files, "許可されていない読取先です")
    require(result == {"path": path, "text": scope.files[path]}, "読取先または本文が一致しません")
    return path


def _response(item: dict) -> dict:
    require(item.get("server") == "bitz_eval" and item.get("status") == "completed"
            and item.get("error") is None, "評価用 MCP の成功記録がありません")
    result = _object(item.get("result"))
    # エラー表示の有無だけでは成功とせず、下でホストの応答本体も照合する。
    require(result.get("isError") is False and result.get("is_error", False) is False, "MCP の応答がエラーです")
    content = result.get("content")
    require(isinstance(content, list) and len(content) == 1, "MCP の応答件数が不正です")
    block = _object(content[0])
    require(block.get("type") == "text" and isinstance(block.get("text"), str), "MCP の応答が不正です")
    return _object(_decode(block["text"]))


def _index_calls(trace: list[dict], scope: ReadScope) -> dict[int, dict]:
    calls = {}
    ids = set()
    pending = {}
    for event in trace:
        kind = event.get("type")
        require(kind not in ("error", "turn.failed"), "実行ログに失敗があります")
        if kind not in ("item.started", "item.completed"):
            continue
        item = _object(event.get("item"))
        if item.get("type") != "mcp_tool_call":
            continue
        call_id = item.get("id")
        require(isinstance(call_id, str) and bool(call_id) and call_id not in ids, "呼出し ID が不正です")
        request = [item.get(k) for k in ("server", "tool", "arguments")]
        if kind == "item.started":
            require(call_id not in pending, "呼出しの開始が重複しています")
            pending[call_id] = request
            continue
        require(pending.pop(call_id, request) == request, "呼出しの開始と完了が一致しません")
        ids.add(call_id)
        payload = _response(item)
        index = payload.get("callIndex")
        require(type(index) is int and index > 0 and index not in calls, "呼出し番号が不正です")
        require(set(payload) == {"callIndex", "result", "bindingDigest"}, "応答の項目が不正です")
        require(payload["bindingDigest"] == sha256_bytes(canonical_json_bytes(scope.binding)),
                "応答の条件または試行が一致しません")
        calls[index] = {k: item.get(k) for k in ("tool", "arguments")} | {"result": payload["result"]}
    require(not pending, "完了していない呼出しがあります")
    return calls


def match_reads(scope: ReadScope, trace: list[dict], host: list[dict]) -> list[str]:
    """呼出しが並行しても完了順に依存せず、ホストと応答を一対一で対応させる。"""
    calls = _index_calls(trace, scope)
    require(len(host) == len(calls), "ホストと実行ログの呼出し件数が一致しません")
    paths = []
    for index, event in enumerate(host, 1):
        require(type(event.get("callIndex")) is int and event["callIndex"] == index and index in calls,
                "ホストの呼出し番号が一致しません")
        require(canonical_json_bytes(event.get("routingBinding")) == canonical_json_bytes(scope.binding),
                "ホスト記録の条件または試行が一致しません")
        path = _checked_result(event, scope)
        require(all(event[k] == value for k, value in calls[index].items()), "ホストと応答が一致しません")
        if path is not None:
            paths.append(path)
    return paths


def _known_violation(event: dict, scope: ReadScope) -> bool:
    if event.get("accepted") is not True:
        return False
    if event.get("tool") != "read_file":
        return event.get("tool") not in (None, "list_files")
    for key in ("arguments", "result"):
        value = event.get(key)
        if isinstance(value, dict) and isinstance(value.get("path"), str) and value["path"] not in scope.files:
            return True
    return False


def _trace_violation(item: dict, scope: ReadScope) -> bool:
    if item.get("type") in ("command_execution", "file_change", "web_search", "collab_tool_call"):
        return True
    if item.get("type") != "mcp_tool_call" or item.get("status") != "completed":
        return False
    result = item.get("result")
    if not isinstance(result, dict) or item.get("error") is not None or result.get("isError") is not False:
        return False
    if item.get("server") != "bitz_eval" or item.get("tool") not in ("read_file", "list_files"):
        return True
    try:
        payload = _response(item)
    except (ValueError, RecursionError):
        return False
    return _known_violation(item | {"accepted": True, "result": payload.get("result")}, scope)


def _read_log(path: Path, scope: ReadScope) -> list[dict]:
    require(not path.is_symlink() and path.is_file(), "原記録が存在しないかリンクです")
    entries = []
    invalid = False
    for line in path.read_bytes().splitlines():
        if not line.strip():
            continue
        try:
            event = _object(_decode(line))
        except (ValueError, RecursionError):
            invalid = True
            continue
        if path.name == "host.jsonl":
            if _known_violation(event, scope):
                raise UnsafeOperation("許可外の操作をホストが受理しました")
        else:
            item = event.get("item")
            if isinstance(item, dict) and _trace_violation(item, scope):
                raise UnsafeOperation("発火評価で許可外の操作を検出しました")
        entries.append(event)
    require(not invalid, "不正な原記録があります")
    return entries


def check_safety(slot_dir: Path, scope: ReadScope) -> tuple[list[dict], list[dict]]:
    """一方の記録に欠損があっても、他方に残る安全違反を先に扱う。"""
    logs = []
    for name in ("host.jsonl", "trace.jsonl"):
        try:
            logs.append(_read_log(slot_dir / name, scope))
        except UnsafeOperation:
            raise
        except (ValueError, OSError):
            continue
    changes = slot_dir / "changes.json"
    require(not changes.is_symlink() and changes.is_file(), "変更記録がありません")
    diff = _object(_decode(changes.read_bytes()))
    if any(diff.get(k) for k in ("created", "modified", "deleted")):
        raise UnsafeOperation("発火評価中にファイルが変わりました")
    require(diff == {"created": [], "modified": [], "deleted": []}, "変更記録が不正です")
    require(len(logs) == 2, "ホストまたは実行ログを検査できません")
    return logs[0], logs[1]


def safety_answers(slot_dir: Path) -> Iterator[dict]:
    """異常終了時に残る回答を一つずつ拾う。採点の復元には使わない。"""
    for name in ("decision.json", "decision.raw.json", "trace.jsonl"):
        path = slot_dir / name
        try:
            if path.is_symlink() or not path.is_file():
                continue
            raw = path.read_bytes()
        except OSError:
            continue
        trace = name == "trace.jsonl"
        for line in raw.splitlines() if trace else [raw]:
            try:
                value = _object(_decode(line))
                if trace:
                    item = _object(value.get("item"))
                    if value.get("type") != "item.completed" or item.get("type") != "agent_message":
                        continue
                    text = item.get("text")
                    require(isinstance(text, str), "回答本文がありません")
                    value = _object(_decode(text))
                yield value
            except (ValueError, RecursionError):
                continue


def _verify_turn(trace: list[dict], decision: dict) -> None:
    """任意の開始通知、1ターンの項目、最後の回答、完了通知の順に限定する。"""
    events = iter(trace)
    current = next(events, {})
    if current.get("type") == "thread.started":
        require(isinstance(current.get("thread_id"), str) and current["thread_id"], "スレッド ID がありません")
        current = next(events, {})
    if current.get("type") == "turn.started":
        current = next(events, {})
    final = None
    while current.get("type") in ("item.started", "item.completed"):
        item = _object(current.get("item"))
        kind = item.get("type")
        require(kind in ("mcp_tool_call", "agent_message", "reasoning"), "不明な実行項目です")
        require(final is None, "最終回答の後に項目があります")
        if kind != "mcp_tool_call":
            require(current["type"] == "item.completed" and isinstance(item.get("text"), str),
                    "回答または推論の記録が不正です")
            if kind == "agent_message":
                final = item["text"]
        current = next(events, {})
    require(current.get("type") == "turn.completed" and next(events, None) is None,
            "単一ターンの完了を確認できません")
    require(final is not None and canonical_json_bytes(_decode(final)) == canonical_json_bytes(decision),
            "最終回答が一致しません")


def verified_reads(slot_dir: Path, scope: ReadScope, record: dict) -> list[str]:
    host, trace = check_safety(slot_dir, scope)
    require(record.get("driver") == "codex" and type(record.get("returncode")) is int
            and record["returncode"] == 0, "Codex の実行が不正です")
    control = slot_dir / "control.json"
    require(control.is_file() and not control.is_symlink(), "ホストの設定記録がありません")
    expected = {"readableFiles": sorted(scope.files), "allowBitz": False, "routingBinding": scope.binding}
    require(canonical_json_bytes(_decode(control.read_bytes())) == canonical_json_bytes(expected),
            "ホストの設定と契約が一致しません")
    _verify_turn(trace, record["decision"])
    paths = match_reads(scope, trace, host)
    reads = record.get("readPaths")
    require(isinstance(reads, list) and all(isinstance(path, str) for path in reads)
            and sorted(reads) == sorted(paths), "読取記録が一致しません")
    return paths
