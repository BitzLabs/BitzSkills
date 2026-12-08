"""Antigravity CLI (`agy`) 向け AgentDriver（ADR-092、2026-12-08 実測準拠）。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..stop_policy import HarnessFault
from .base import AgentDriver, ParsedTrace, ToolCallRecord, UsageMetrics, normalize_nullable_schema


class AgyDriver(AgentDriver):
    """`agy --output-format stream-json --json-schema ... -p <prompt>` による非対話Driver。

    2026-12-08 実測に基づく規約:
    - `-p` がプロンプト文字列を引数に取るため、他フラグの末尾へ `-p <prompt>` を配置する。
    - `enum` に `null` を含むプロパティは `type: ["string", "null"]` を明示した正規化Schemaを渡す。
    - `stream-json` は `event: "init" | "step_update" | "result"` 形式である。
    """

    name = "agy"
    skill_dir_relpath = ".agents/skills"

    def __init__(
        self,
        executable: str | None = None,
        *,
        settings_path: Path | None = None,
        use_sandbox: bool = True,
    ) -> None:
        super().__init__(executable=executable)
        self.settings_path = settings_path
        self.use_sandbox = use_sandbox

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
        if mcp_config_path is not None:
            raise ValueError("AgyDriver は現在 mcp_config_path に未対応です（--settings で指定してください）")
        normalized = normalize_nullable_schema(json.loads(Path(schema_path).read_text(encoding="utf-8")))
        normalized_path = Path(output_dir).resolve() / "schema.agy.json"
        normalized_path.parent.mkdir(parents=True, exist_ok=True)
        normalized_path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        cmd = [
            self.executable,
            "--output-format",
            "stream-json",
            "--json-schema",
            str(normalized_path),
            "--print-timeout",
            f"{timeout_seconds}s",
        ]
        if self.use_sandbox:
            cmd.append("--sandbox")
        if model and model != "default":
            cmd.extend(["--model", model])
        if self.settings_path is not None:
            cmd.extend(["--settings", str(Path(self.settings_path).resolve())])
        cmd.extend(["-p", prompt])
        return cmd, None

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
            ev_kind = event.get("event")
            if ev_kind == "step_update":
                su = event.get("step_update") if isinstance(event.get("step_update"), dict) else {}
                if su.get("step_type") == "tool" and su.get("state") == "DONE":
                    tool_name = str(su.get("tool_name", ""))
                    info = su.get("tool_info") if isinstance(su.get("tool_info"), dict) else {}
                    params = info.get("parameters") if isinstance(info.get("parameters"), dict) else {}
                    read_path = None
                    if tool_name in ("read_file", "view_file"):
                        candidate = params.get("Path") or params.get("path") or params.get("AbsolutePath")
                        if isinstance(candidate, str):
                            read_path = candidate
                            read_paths.append(read_path)
                    tool_calls.append(ToolCallRecord(name=tool_name, arguments=params, read_path=read_path))

            elif ev_kind == "result":
                res = event.get("result") if isinstance(event.get("result"), dict) else {}
                raw_usage = res.get("usage") if isinstance(res.get("usage"), dict) else {}
                usage = UsageMetrics(
                    input_tokens=int(raw_usage.get("input_tokens", 0)),
                    output_tokens=int(raw_usage.get("output_tokens", 0)),
                    thinking_tokens=int(raw_usage.get("thinking_tokens", 0)),
                    cache_read_tokens=int(raw_usage.get("cache_read_tokens", 0)),
                )
                if isinstance(res.get("structured_output"), dict):
                    decision = res["structured_output"]
                elif isinstance(res.get("response"), str):
                    try:
                        parsed_res = json.loads(res["response"])
                        if isinstance(parsed_res, dict):
                            decision = parsed_res
                    except json.JSONDecodeError:
                        pass
                status = str(res.get("status", "")).upper()
                if status and status != "SUCCESS":
                    error_msg = str(res.get("error", status))
                    lower = error_msg.lower()
                    if "quota" in lower or "rate" in lower or "429" in lower:
                        fault = HarnessFault("quota_exhausted", f"Antigravity の利用上限に達しました: {error_msg[:200]}")
                    elif "auth" in lower or "unauthenticated" in lower:
                        fault = HarnessFault("auth_unavailable", f"Antigravity の認証エラー: {error_msg[:200]}")

        if fault is None and returncode != 0:
            lower_err = stderr.lower()
            if "quota" in lower_err or "rate limit" in lower_err or "429" in lower_err:
                fault = HarnessFault("quota_exhausted", f"Antigravity の利用上限に達しました: {stderr[:200]}")
            elif "auth" in lower_err or "unauthenticated" in lower_err:
                fault = HarnessFault("auth_unavailable", f"Antigravity の認証が利用できません: {stderr[:200]}")

        return ParsedTrace(
            decision=decision,
            tool_calls=tuple(tool_calls),
            read_paths=tuple(read_paths),
            usage=usage,
            fault=fault,
            event_count=len(events),
        )
