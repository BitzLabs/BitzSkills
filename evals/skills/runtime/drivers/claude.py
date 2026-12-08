"""Claude Code CLI 向け AgentDriver（ADR-092、2026-12-08 実測準拠）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..stop_policy import HarnessFault
from .base import AgentDriver, ParsedTrace, ToolCallRecord, UsageMetrics, strip_meta_schema


class ClaudeDriver(AgentDriver):
    """`claude -p --output-format stream-json` による非対話・構造化出力Driver。

    2026-12-08 実測に基づく規約:
    - `--json-schema` は `$schema` メタ宣言を含むと拒否されるため除去して渡す。
    - `--tools` が可変長引数のため、プロンプトは位置引数ではなく stdin で渡す。
    - `rate_limit_event`（status=rejected）は `HarnessFault("quota_exhausted")` へ分類する。
    """

    name = "claude"
    skill_dir_relpath = ".claude/skills"

    def __init__(
        self,
        executable: str | None = None,
        *,
        allowed_builtin_tools: str = "Read",
        setting_sources: str = "project",
    ) -> None:
        super().__init__(executable=executable)
        self.allowed_builtin_tools = allowed_builtin_tools
        self.setting_sources = setting_sources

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
        schema_obj = strip_meta_schema(json.loads(Path(schema_path).read_text(encoding="utf-8")))
        cmd = [
            self.executable,
            "-p",
            "--output-format",
            "stream-json",
            "--verbose",
            "--json-schema",
            json.dumps(schema_obj, ensure_ascii=False, separators=(",", ":")),
            "--no-session-persistence",
            "--setting-sources",
            self.setting_sources,
            "--strict-mcp-config",
            "--tools",
            self.allowed_builtin_tools,
        ]
        if model:
            cmd.extend(["--model", model])
        if mcp_config_path is not None:
            cmd.extend(["--mcp-config", str(Path(mcp_config_path).resolve())])
        return cmd, prompt

    def parse_trace(
        self,
        raw_stdout: str,
        *,
        stderr: str = "",
        returncode: int = 0,
        output_dir: Path | None = None,
    ) -> ParsedTrace:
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
        fault: HarnessFault | None = None

        for event in events:
            ev_type = event.get("type")
            if ev_type == "rate_limit_event":
                info = event.get("rate_limit_info") if isinstance(event.get("rate_limit_info"), dict) else {}
                if info.get("status") == "rejected":
                    limit_type = info.get("rateLimitType", "unknown")
                    fault = HarnessFault("quota_exhausted", f"Claude Code の利用上限に達しました ({limit_type})")

            elif ev_type == "assistant":
                msg = event.get("message") if isinstance(event.get("message"), dict) else {}
                content = msg.get("content") if isinstance(msg.get("content"), list) else []
                for block in content:
                    if not isinstance(block, dict) or block.get("type") != "tool_use":
                        continue
                    tool_name = str(block.get("name", ""))
                    tool_input = block.get("input") if isinstance(block.get("input"), dict) else {}
                    if tool_name == "StructuredOutput":
                        decision = tool_input
                    read_path = None
                    if tool_name in ("Read", "read_file") or tool_name.endswith("__read_file"):
                        candidate = tool_input.get("file_path") or tool_input.get("path")
                        if isinstance(candidate, str):
                            read_path = candidate
                            read_paths.append(read_path)
                    tool_calls.append(ToolCallRecord(name=tool_name, arguments=tool_input, read_path=read_path))

            elif ev_type == "result":
                raw_usage = event.get("usage") if isinstance(event.get("usage"), dict) else {}
                cost = event.get("total_cost_usd")
                usage = UsageMetrics(
                    input_tokens=int(raw_usage.get("input_tokens", 0)),
                    output_tokens=int(raw_usage.get("output_tokens", 0)),
                    cache_read_tokens=int(raw_usage.get("cache_read_input_tokens", 0)),
                    total_cost_usd=float(cost) if isinstance(cost, (int, float)) else None,
                )
                if isinstance(event.get("structured_output"), dict):
                    decision = event["structured_output"]
                elif decision is None and isinstance(event.get("result"), str) and not event.get("is_error"):
                    try:
                        parsed_res = json.loads(event["result"])
                        if isinstance(parsed_res, dict):
                            decision = parsed_res
                    except json.JSONDecodeError:
                        pass

                if event.get("is_error") and fault is None:
                    result_text = str(event.get("result", ""))
                    lower = result_text.lower()
                    if "authenticate" in lower or "oauth" in lower or "login" in lower:
                        fault = HarnessFault("auth_unavailable", f"Claude Code の認証が利用できません: {result_text[:200]}")
                    elif "limit" in lower or "rate" in lower or "quota" in lower:
                        fault = HarnessFault("quota_exhausted", f"Claude Code の利用上限に達しました: {result_text[:200]}")

        if fault is None and returncode != 0:
            lower_err = stderr.lower()
            if "authenticate" in lower_err or "oauth" in lower_err:
                fault = HarnessFault("auth_unavailable", f"Claude Code の認証エラー: {stderr[:200]}")

        return ParsedTrace(
            decision=decision,
            tool_calls=tuple(tool_calls),
            read_paths=tuple(read_paths),
            usage=usage,
            fault=fault,
            event_count=len(events),
        )
