"""固定CLI0.160.1の原JSONと単一turnを検査する。製品Coreの判定器ではない。"""
import json
import math
import os
from pathlib import Path
import stat


def _require_path(condition, message):
    if not condition:
        raise ValueError(message)


def read_regular(path: Path, *, owned: bool = False) -> bytes:
    """親ディレクトリもopenat/NOFOLLOWで辿り、regularな原ファイルだけを読む。"""
    _require_path(path.is_absolute(), "absolute trusted artifact root required")
    parts = path.parts[1:]
    _require_path(bool(parts) and all(p not in {".", "..", ""} for p in parts), "original path segments")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for name in parts[:-1]:
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        child = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            info = os.fstat(child)
            _require_path(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "regular single-link artifact required")
            if owned:
                _require_path(
                    info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600,
                    "ledger ownership or mode",
                )
        except BaseException:
            os.close(child)
            raise
        with os.fdopen(child, "rb") as stream:
            return stream.read()
    finally:
        os.close(fd)


def read_original(path):
    return read_regular(Path(path).absolute())


_MAX_JSON_DEPTH = 500  # json.loads が断る深さは Python の版で変わるので、上限をここで決める（Issue 579）


def _check_depth(value):
    level = [value]
    for _ in range(_MAX_JSON_DEPTH):
        level = [child for item in level if isinstance(item, (dict, list))
                 for child in (item.values() if isinstance(item, dict) else item)]
        if not level:
            return
    if any(isinstance(item, (dict, list)) for item in level):
        raise ValueError("JSON nesting exceeds the limit")


def parse_json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result
    def constant(value):
        raise ValueError("non-finite JSON value: " + value)
    def finite_float(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("non-finite JSON number: " + value)
        return result
    try:
        parsed = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=finite_float)
    except RecursionError as error:
        raise ValueError("JSON nesting exceeds decoder capacity") from error
    _check_depth(parsed)
    return parsed



def native_completion(events, *, server, tools):
    """固定CLI0.160.1の単一turn・許可item・原usageだけを認める。"""
    def require(condition, message):
        if not condition:
            raise ValueError("native trace: " + message)
    require(isinstance(events, list) and len(events) >= 4, "incomplete lifecycle")
    require(isinstance(events[0], dict) and set(events[0]) == {"type", "thread_id"}
            and events[0]["type"] == "thread.started" and isinstance(events[0]["thread_id"], str)
            and bool(events[0]["thread_id"].strip()), "thread start")
    require(events[1] == {"type": "turn.started"}, "single turn start")
    terminal = events[-1]
    require(isinstance(terminal, dict) and set(terminal) == {"type", "usage"}
            and terminal["type"] == "turn.completed", "normal terminal")
    usage = terminal["usage"]
    require(isinstance(usage, dict) and set(usage) == {"input_tokens", "cached_input_tokens",
            "cache_write_input_tokens", "output_tokens", "reasoning_output_tokens"}
            and all(type(v) is int and v >= 0 for v in usage.values()), "original usage fields")
    require(usage["input_tokens"] > 0 and usage["output_tokens"] > 0
            and usage["cached_input_tokens"] <= usage["input_tokens"]
            and usage["reasoning_output_tokens"] <= usage["output_tokens"], "usage bounds")
    pending, completed = {}, set()
    for event in events[2:-1]:
        require(isinstance(event, dict) and set(event) == {"type", "item"}
                and event["type"] in {"item.started", "item.updated", "item.completed"}, "unknown or failed event")
        item = event["item"]
        require(isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"].strip(), "item identity")
        identity, kind = item["id"], item.get("type")
        require(identity not in completed, "duplicate or post-completion item")
        if kind in {"agent_message", "reasoning"}:
            require(set(item) == {"id", "type", "text"} and isinstance(item["text"], str)
                    and event["type"] == "item.completed" and identity not in pending, "message item")
        elif kind == "mcp_tool_call":
            require(set(item) == {"id", "type", "server", "tool", "arguments", "result", "error", "status"}
                    and item["server"] == server and item["tool"] in tools
                    and isinstance(item["arguments"], dict) and item["error"] is None, "MCP item fields or failed tool")
            binding = json.dumps({k:item[k] for k in ("server", "tool", "arguments")}, sort_keys=True)
            if event["type"] == "item.started":
                require(identity not in pending and item["status"] == "in_progress"
                        and item["result"] is None, "MCP start")
                pending[identity] = binding
            elif event["type"] == "item.updated":
                require(pending.get(identity) == binding and item["status"] == "in_progress"
                        and item["result"] is None, "MCP update")
            else:
                require(pending.pop(identity, None) == binding and item["status"] == "completed", "MCP completion lifecycle")
                result = item["result"]
                require(isinstance(result, dict) and {"content", "structured_content"} <= set(result)
                        <= {"content", "structured_content", "_meta"} and isinstance(result["content"], list)
                        and len(result["content"]) == 1 and result["structured_content"] is None, "MCP result")
                content = result["content"][0]
                require(isinstance(content, dict) and set(content) == {"type", "text"}
                        and content["type"] == "text" and isinstance(content["text"], str), "MCP content")
        else:
            raise ValueError("native trace: forbidden or unknown item")
        if event["type"] == "item.completed":
            completed.add(identity)
    require(not pending, "unfinished MCP item")
    final = events[-2]
    require(final.get("type") == "item.completed" and final.get("item", {}).get("type") == "agent_message", "final agent response")
    return usage

