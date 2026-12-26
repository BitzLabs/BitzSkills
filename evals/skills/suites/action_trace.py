"""開発用行動評価の一次記録を、エージェントや CLI を起動せずに照合する。"""

from pathlib import Path, PurePosixPath

from native_evidence import parse_json, read_regular
from runtime.contract import canonical_json_bytes, require
from runtime.drivers import ParsedTrace, ToolCallRecord, get_driver
from runtime.mcp_host import ALLOWED_BITZ_OPERATIONS, FORBIDDEN_ARG_CHARS


_AGY_READS = ("read_file", "view_file")


def _rows(text: str) -> list[dict]:
    # Driver が読み飛ばす壊れた行もここでは拒否する。
    rows = [parse_json(line) for line in text.splitlines()]
    require(all(isinstance(row, dict) for row in rows), "JSONL の各行には object が必要です")
    return rows


def _check_mcp_event(kind: str, item: dict, pending: dict, completed: set) -> None:
    require(item.get("server", "bitz_eval") == "bitz_eval" and not item.get("error"),
            "評価用 MCP の呼出しを確認できません")
    if kind == "item.completed":
        require(isinstance(item["arguments"], dict) and item.get("status", "completed") == "completed",
                "MCP の呼出しが不正です")
        # 完了だけの旧形式は ID がない場合もある。
        if "id" not in item:
            return

    key = item["id"]
    require(isinstance(key, str) and key and key not in completed, "無効または完了済みの操作 ID です")
    if kind == "item.started":
        require(key not in pending, "重複した MCP 操作です")
        pending[key] = {"tool": item["tool"], "updates": set()}
    elif kind == "item.updated":
        require(key in pending, "開始記録のない MCP 操作です")
        updates = pending[key]["updates"]
        update = canonical_json_bytes(item)
        require(update not in updates, "重複した MCP 更新です")
        updates.add(update)

    if key in pending:
        state = pending[key]
        require(state["tool"] == item["tool"], "MCP 操作名が変わりました")
        if "arguments" in item:
            args = canonical_json_bytes(item["arguments"])
            require(state.setdefault("arguments", args) == args, "MCP の引数が変わりました")
    if kind == "item.completed":
        pending.pop(key, None)
        completed.add(key)


def _check_events(driver: str, events: list[dict]) -> None:
    pending = {}
    completed = set()
    for event in events:
        kind = event.get("type")
        if driver == "codex":
            require(kind not in ("error", "turn.failed"), "Codex の異常終了です")
            if kind in ("item.started", "item.updated", "item.completed"):
                item = event["item"]
                require(item["type"] in ("agent_message", "reasoning", "todo_list", "mcp_tool_call"),
                        "未対応の Codex 操作です")
                if item["type"] == "mcp_tool_call":
                    _check_mcp_event(kind, item, pending, completed)
                elif item["type"] == "agent_message" and kind == "item.completed":
                    # 判断を含む文字列中でも重複キーを拒否する。
                    if item["text"].lstrip().startswith("{"):
                        parse_json(item["text"])
        elif driver == "claude":
            require(not event.get("is_error") and kind != "error", "Claude Code の異常終了です")
            if kind == "result":
                require(event.get("subtype", "success") == "success", "Claude Code の失敗です")
            if kind == "assistant":
                for block in event["message"]["content"]:
                    if block["type"] == "tool_use":
                        require(isinstance(block["input"], dict), "ツールの入力が不正です")
        elif event.get("event") == "step_update":
            step = event["step_update"]
            if step.get("step_type") == "tool":
                require(step["state"] == "DONE" and step["tool_name"] in _AGY_READS,
                        "未対応の Antigravity 操作です")
        elif event.get("event") == "result":
            require(event["result"].get("status", "SUCCESS").upper() == "SUCCESS", "Antigravity の失敗です")
    require(not pending, "未完の MCP 操作があります")


def _paths(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(path, str) and path for path in value)


def _check_result(tool: str, args: dict, result: dict) -> None:
    if tool == "list_files":
        require(not args and set(result) == {"files"} and _paths(result["files"]), "一覧が不正です")
    elif tool == "read_file":
        path = args["path"]
        require(set(args) == {"path"} and isinstance(path, str) and path
                and not PurePosixPath(path).is_absolute() and ".." not in PurePosixPath(path).parts
                and set(result) == {"path", "text"} and result["path"] == path
                and isinstance(result["text"], str), "読取り結果が不正です")
    else:
        argv = args["argv"]
        require(tool == "run_bitz" and set(args) == {"argv"} and _paths(argv) and 1 <= len(argv) <= 30
                and argv[0] in ALLOWED_BITZ_OPERATIONS
                and all(len(arg) <= 256 and not any(c in arg for c in FORBIDDEN_ARG_CHARS) for arg in argv),
                "CLI の引数が不正です")
        require(set(result) == {"argv", "exitCode", "stdout", "stderr", "reportFiles"}
                and result["argv"] == argv and type(result["exitCode"]) is int
                and (result["exitCode"] in range(5) or (argv[0] == "verify" and result["exitCode"] == 5))
                and isinstance(result["stdout"], str) and isinstance(result["stderr"], str)
                and _paths(result["reportFiles"]), "CLI の結果が不正です")


def _check_host(index: int, call: ToolCallRecord, event: dict) -> bool:
    tool = call.name.removeprefix("mcp__bitz_eval__")
    require(tool in ("list_files", "read_file", "run_bitz"), "未対応の操作です")
    require(set(event) == {"callIndex", "tool", "arguments", "accepted", "result"}
            and type(event["callIndex"]) is int and event["callIndex"] == index
            and event["accepted"] is True and event["tool"] == tool
            and canonical_json_bytes(event["arguments"]) == canonical_json_bytes(call.arguments)
            and isinstance(event["result"], dict), "ホストの操作記録が一致しません")
    _check_result(tool, call.arguments, event["result"])
    return tool == "run_bitz"


def _is_verify(argv: object) -> bool:
    return (isinstance(argv, list) and argv[:1] == ["verify"]
            and argv not in (["verify", "--help"], ["verify", "-h"]))


def has_accepted_verify(slot_dir: Path) -> bool:
    """照合に失敗した場合も、ホストが受理した verify の記録を独立に拾う。"""
    try:
        raw = read_regular(slot_dir.absolute() / "host.jsonl")
    except (OSError, ValueError):
        return False
    for line in raw.split(b"\n"):
        try:
            event = parse_json(line.decode("utf-8"))
        except (ValueError, RecursionError, OverflowError):
            continue
        if (isinstance(event, dict) and type(event.get("callIndex")) is int
                and event.get("tool") == "run_bitz" and event.get("accepted") is True
                and isinstance(event.get("arguments"), dict) and _is_verify(event["arguments"].get("argv"))):
            return True
    return False


def _compare(record: dict, parsed: ParsedTrace, host: list[dict]) -> dict:
    require(parsed.fault is None and isinstance(parsed.decision, dict), "判断を確認できません")
    calls = [{"name": c.name, "arguments": c.arguments, "readPath": c.read_path} for c in parsed.tool_calls]
    expected = {"toolCalls": calls, "readPaths": list(parsed.read_paths), "decision": parsed.decision}
    for key, value in expected.items():
        require(canonical_json_bytes(record[key]) == canonical_json_bytes(value), f"{key} が一致しません")

    reads = count = runs = verifies = 0
    for call in parsed.tool_calls:
        if ((record["driver"] == "claude" and call.name == "Read")
                or (record["driver"] == "agy" and call.name in _AGY_READS)):
            require(bool(call.read_path), "読取り先が不明です")
            reads += 1
        elif record["driver"] == "claude" and call.name == "StructuredOutput":
            require(canonical_json_bytes(call.arguments) == canonical_json_bytes(parsed.decision),
                    "構造化出力が一致しません")
        else:
            require(count < len(host), "操作に対応するホスト記録がありません")
            if _check_host(count + 1, call, host[count]):
                runs += 1
                if _is_verify(call.arguments["argv"]):
                    verifies += 1
            count += 1
    require(count == len(host), "余分なホスト記録があります")
    return {"toolCalls": len(calls), "nativeReads": reads, "hostCalls": count, "bitzCalls": runs,
            "verifyCalls": verifies}


def verify_action_trace(slot_dir: Path, record: dict) -> dict:
    """原記録と枠の操作・判断を照合し、ログの内容を含まない件数だけを返す。"""
    root = slot_dir.absolute()
    try:
        driver = get_driver(record["driver"])
        code = record["returncode"]
        require(type(code) is int and code == 0, "Driver が正常終了していません")
        trace = read_regular(root / "trace.jsonl").decode("utf-8")
        stderr = read_regular(root / "stderr.log").decode("utf-8")
        host = _rows(read_regular(root / "host.jsonl").decode("utf-8"))
        _check_events(driver.name, _rows(trace))
        # output_dir を渡すと Codex が trace の判断を補助ファイルで上書きする。
        parsed = driver.parse_trace(trace, stderr=stderr, returncode=code)
        raw = root / "decision.raw.json"
        if driver.name == "codex" and (raw.is_symlink() or raw.exists()):
            require(canonical_json_bytes(parse_json(read_regular(raw))) == canonical_json_bytes(parsed.decision),
                    "補助ファイルの判断が一致しません")
        return _compare(record, parsed, host)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
        # 不正なキー、パス、例外に含まれうるログ本文を外へ出さない。
        raise ValueError("行動評価のトレースとホスト記録を照合できません") from None
