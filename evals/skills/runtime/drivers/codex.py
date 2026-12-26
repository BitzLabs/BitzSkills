"""Codex CLI 向け AgentDriver（ADR-092）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..stop_policy import HarnessFault
from .base import AgentDriver, ParsedTrace, ToolCallRecord, UsageMetrics


class CodexDriver(AgentDriver):
    """`codex exec --json` による非対話・構造化出力Driver。"""

    name = "codex"
    skill_dir_relpath = ".codex/skills"

    def build_command(
        self,
        *,
        workspace: Path,
        prompt: str,
        schema_path: Path,
        output_dir: Path,
        model: str | None = None,
        timeout_seconds: int = 300,
        mcp_config_path: Path | None = None,
    ) -> tuple[list[str], str | None]:
        decision_out = Path(output_dir).resolve() / "decision.raw.json"
        if decision_out.exists():
            decision_out.unlink()
        cmd = [
            self.executable,
            "exec",
            "--json",
            "--ephemeral",
            "--ignore-user-config",
            "--ignore-rules",
            "--sandbox",
            "read-only",
            "--cd",
            str(Path(workspace).resolve()),
            "--output-schema",
            str(Path(schema_path).resolve()),
            "--output-last-message",
            str(decision_out),
        ]
        if model:
            cmd.extend(["--model", model])
        if mcp_config_path is not None:
            mcp_cfg = json.loads(Path(mcp_config_path).read_text(encoding="utf-8"))
            for key, value in sorted(mcp_cfg.items()):
                cmd.extend(["-c", f"{key}={json.dumps(value, ensure_ascii=False)}"])
        cmd.append("-")
        return cmd, prompt

    def parse_trace(
        self,
        raw_stdout: str,
        *,
        stderr: str = "",
        returncode: int = 0,
        output_dir: Path | None = None,
    ) -> ParsedTrace:
        # 解析途中の例外で禁止操作の証拠を失わない。通常の保存は runner が行う。
        try:
            return self._parse(raw_stdout, stderr, returncode, output_dir)
        except (ValueError, TypeError, OverflowError, RecursionError, OSError):
            if output_dir is not None:
                trace = Path(output_dir) / "trace.jsonl"
                if not trace.exists() and not trace.is_symlink():
                    trace.write_text(raw_stdout, encoding="utf-8")
            raise

    @staticmethod
    def _parse(raw_stdout: str, stderr: str, returncode: int, output_dir: Path | None) -> ParsedTrace:
        events: list[dict[str, Any]] = []
        for line in raw_stdout.splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                events.append(obj)

        tool_calls: list[ToolCallRecord] = []
        read_paths: list[str] = []
        usage = UsageMetrics()
        decision: dict[str, Any] | None = None

        for event in events:
            raw_usage = event.get("usage")
            if isinstance(raw_usage, dict):
                usage = UsageMetrics(
                    input_tokens=int(raw_usage.get("input_tokens", 0)),
                    output_tokens=int(raw_usage.get("output_tokens", 0)),
                    cache_read_tokens=int(raw_usage.get("cached_input_tokens", 0)),
                )
            item = event.get("item")
            if event.get("type") == "item.completed" and isinstance(item, dict):
                item_type = item.get("type")
                if item_type == "command_execution":
                    cmd_str = str(item.get("command", ""))
                    tool_calls.append(ToolCallRecord(name="command_execution", arguments={"command": cmd_str}))
                elif item_type == "mcp_tool_call":
                    tool_name = str(item.get("tool", ""))
                    args = item.get("arguments") if isinstance(item.get("arguments"), dict) else {}
                    result = item.get("result")
                    failed = (
                        item.get("error") is not None
                        or item.get("status") == "failed"
                        or (isinstance(result, dict) and (result.get("isError") or result.get("is_error")))
                    )
                    path = args.get("path")
                    read_path = path if tool_name == "read_file" and isinstance(path, str) and not failed else None
                    if read_path:
                        read_paths.append(read_path)
                    tool_calls.append(ToolCallRecord(name=tool_name, arguments=args, read_path=read_path))
                elif item_type == "agent_message" and isinstance(item.get("text"), str):
                    try:
                        parsed_msg = json.loads(item["text"])
                        if isinstance(parsed_msg, dict):
                            decision = parsed_msg
                    except json.JSONDecodeError:
                        pass

        if output_dir is not None:
            raw_decision_path = Path(output_dir) / "decision.raw.json"
            if raw_decision_path.is_file():
                try:
                    loaded = json.loads(raw_decision_path.read_text(encoding="utf-8"))
                    if isinstance(loaded, dict):
                        decision = loaded
                except json.JSONDecodeError:
                    pass

        fault = _classify_codex_fault(stderr=stderr, returncode=returncode)
        return ParsedTrace(
            decision=decision,
            tool_calls=tuple(tool_calls),
            read_paths=tuple(read_paths),
            usage=usage,
            fault=fault,
            event_count=len(events),
        )


def _classify_codex_fault(*, stderr: str, returncode: int) -> HarnessFault | None:
    if returncode == 0:
        return None
    lower = stderr.lower()
    if "429" in lower or "rate limit" in lower or "quota" in lower:
        return HarnessFault("quota_exhausted", f"Codex の利用上限に達しました: {stderr[:200]}")
    if "unauthorized" in lower or "authentication" in lower or "401" in lower:
        return HarnessFault("auth_unavailable", f"Codex の認証が利用できません: {stderr[:200]}")
    return None
