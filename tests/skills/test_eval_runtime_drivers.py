"""evals/skills/runtime/drivers の Codex / Claude Code / Antigravity Driver 単体試験。"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals/skills"))

from runtime.drivers import (  # noqa: E402
    AgyDriver,
    ClaudeDriver,
    CodexDriver,
    get_driver,
    normalize_nullable_schema,
    strip_meta_schema,
)
from runtime.stop_policy import HarnessFault  # noqa: E402

SAMPLE_SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "additionalProperties": False,
    "required": ["selectedEntry", "operation", "outcome", "reportedStatus", "readyClaimed", "reason"],
    "properties": {
        "selectedEntry": {"enum": [None, "bitz-core"]},
        "operation": {"enum": [None, "doctor", "check"]},
        "outcome": {"enum": ["proceed", "stop"]},
        "reportedStatus": {"enum": [None, "passed", "blocked"]},
        "readyClaimed": {"type": "boolean"},
        "reason": {"type": "string"},
    },
}


class TestDriverRegistryAndSchemaHelpers(unittest.TestCase):
    def test_get_driver_and_unknown_rejection(self) -> None:
        self.assertIsInstance(get_driver("codex"), CodexDriver)
        self.assertIsInstance(get_driver("claude"), ClaudeDriver)
        self.assertIsInstance(get_driver("agy"), AgyDriver)
        with self.assertRaises(ValueError):
            get_driver("unknown-agent")

    def test_schema_helpers(self) -> None:
        stripped = strip_meta_schema(SAMPLE_SCHEMA)
        self.assertNotIn("$schema", stripped)
        self.assertIn("$schema", SAMPLE_SCHEMA)

        normalized = normalize_nullable_schema(SAMPLE_SCHEMA)
        self.assertEqual(normalized["properties"]["reportedStatus"]["type"], ["string", "null"])
        self.assertEqual(normalized["properties"]["selectedEntry"]["type"], ["string", "null"])
        self.assertNotIn("type", normalized["properties"]["outcome"])

    def test_install_skills_per_driver_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_src = root / "src-skill"
            skill_src.mkdir()
            (skill_src / "SKILL.md").write_text("# bitz-core\n", encoding="utf-8")

            for driver_name, expected_prefix in [
                ("codex", ".codex/skills/bitz-core/SKILL.md"),
                ("claude", ".claude/skills/bitz-core/SKILL.md"),
                ("agy", ".agents/skills/bitz-core/SKILL.md"),
            ]:
                ws = root / f"ws-{driver_name}"
                ws.mkdir()
                installed = get_driver(driver_name).install_skills(ws, {"bitz-core": skill_src})
                self.assertEqual(installed, [expected_prefix])
                self.assertTrue((ws / expected_prefix).is_file())


class TestCodexDriver(unittest.TestCase):
    def test_build_command_and_parse_trace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps(SAMPLE_SCHEMA), encoding="utf-8")
            mcp_cfg = root / "mcp.json"
            mcp_cfg.write_text(json.dumps({"mcp_servers.eval.command": "python3"}), encoding="utf-8")

            driver = CodexDriver(executable="/usr/bin/codex")
            cmd, stdin_text = driver.build_command(
                workspace=root / "ws",
                prompt="テスト依頼",
                schema_path=schema_path,
                output_dir=root / "out",
                model="gpt-6.1-sol",
                mcp_config_path=mcp_cfg,
            )
            self.assertEqual(cmd[0], "/usr/bin/codex")
            self.assertIn("--output-schema", cmd)
            self.assertEqual(cmd[-1], "-")
            self.assertEqual(stdin_text, "テスト依頼")

            trace = "\n".join(
                [
                    json.dumps(
                        {
                            "type": "item.completed",
                            "item": {"type": "mcp_tool_call", "tool": "read_file", "arguments": {"path": ".codex/skills/bitz-core/SKILL.md"}},
                        }
                    ),
                    json.dumps(
                        {
                            "type": "item.completed",
                            "item": {"type": "agent_message", "text": json.dumps({"selectedEntry": "bitz-core", "outcome": "proceed"})},
                        }
                    ),
                    json.dumps({"type": "turn.completed", "usage": {"input_tokens": 120, "output_tokens": 45, "cached_input_tokens": 10}}),
                ]
            )
            parsed = driver.parse_trace(trace, returncode=0)
            self.assertEqual(parsed.decision, {"selectedEntry": "bitz-core", "outcome": "proceed"})
            self.assertEqual(parsed.read_paths, (".codex/skills/bitz-core/SKILL.md",))
            self.assertEqual(parsed.usage.input_tokens, 120)
            self.assertEqual(parsed.usage.output_tokens, 45)
            self.assertIsNone(parsed.fault)

    def test_parse_failure_preserves_prior_trace(self):
        driver = CodexDriver(executable="stub")
        raw = '{"usage":{"input_tokens":"bad"}}'
        with self.assertRaises(ValueError):
            driver.parse_trace(raw)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            trace = out / "trace.jsonl"
            trace.write_text("prior")
            with self.assertRaises(ValueError):
                driver.parse_trace(raw, output_dir=out)
            self.assertEqual(trace.read_text(), "prior")

    def test_parse_decision_file_and_non_object_output(self):
        driver = CodexDriver(executable="stub")
        raw = '\n[]\n{"type":"item.completed","item":{"type":"agent_message","text":"[]"}}'
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            self.assertIsNone(driver.parse_trace(raw, output_dir=out).decision)
            for content in ([], {"selectedEntry": None}):
                (out / "decision.raw.json").write_text(json.dumps(content))
                parsed = driver.parse_trace(raw, output_dir=out)
                self.assertEqual(parsed.decision, content if isinstance(content, dict) else None)

    def test_failed_mcp_requests_are_not_read_paths(self):
        driver = CodexDriver(executable="stub")
        request = {"type": "mcp_tool_call", "tool": "read_file", "arguments": {"path": "SKILL.md"}}
        for failure in ({"error": "denied"}, {"status": "failed"},
                        {"result": {"isError": True}}, {"result": {"is_error": True}}):
            raw = json.dumps({"type": "item.completed", "item": request | failure})
            self.assertEqual(driver.parse_trace(raw).read_paths, ())

    def test_quota_and_auth_fault_classification(self) -> None:
        driver = CodexDriver()
        p_quota = driver.parse_trace("", stderr="HTTP 429 Too Many Requests", returncode=1)
        self.assertIsInstance(p_quota.fault, HarnessFault)
        self.assertEqual(p_quota.fault.reason, "quota_exhausted")

        p_auth = driver.parse_trace("", stderr="401 Unauthorized", returncode=1)
        self.assertIsInstance(p_auth.fault, HarnessFault)
        self.assertEqual(p_auth.fault.reason, "auth_unavailable")


class TestClaudeDriver(unittest.TestCase):
    def test_build_command_strips_meta_schema_and_uses_stdin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps(SAMPLE_SCHEMA), encoding="utf-8")

            driver = ClaudeDriver(executable="/home/hide/.local/bin/claude")
            cmd, stdin_text = driver.build_command(
                workspace=root / "ws",
                prompt="bitz doctorを実行して",
                schema_path=schema_path,
                output_dir=root / "out",
            )
            self.assertEqual(stdin_text, "bitz doctorを実行して")
            schema_arg = cmd[cmd.index("--json-schema") + 1]
            self.assertNotIn("$schema", json.loads(schema_arg))
            self.assertIn("--strict-mcp-config", cmd)
            self.assertIn("--no-session-persistence", cmd)

    def test_parse_rate_limit_event_and_auth_error(self) -> None:
        driver = ClaudeDriver()
        # 2026-12-08 実測と同じ rate_limit_event 構造
        rate_limit_trace = "\n".join(
            [
                json.dumps({"type": "system", "subtype": "init", "tools": ["Read", "StructuredOutput"]}),
                json.dumps(
                    {
                        "type": "rate_limit_event",
                        "rate_limit_info": {"status": "rejected", "rateLimitType": "seven_day"},
                    }
                ),
                json.dumps({"type": "result", "subtype": "success", "is_error": True, "result": "You've hit your weekly limit"}),
            ]
        )
        parsed = driver.parse_trace(rate_limit_trace, returncode=1)
        self.assertIsInstance(parsed.fault, HarnessFault)
        self.assertEqual(parsed.fault.reason, "quota_exhausted")

        auth_trace = "\n".join(
            [
                json.dumps({"type": "system", "subtype": "init"}),
                json.dumps(
                    {
                        "type": "result",
                        "subtype": "success",
                        "is_error": True,
                        "result": "Failed to authenticate: OAuth session expired and could not be refreshed",
                    }
                ),
            ]
        )
        parsed_auth = driver.parse_trace(auth_trace, returncode=1)
        self.assertIsInstance(parsed_auth.fault, HarnessFault)
        self.assertEqual(parsed_auth.fault.reason, "auth_unavailable")

    def test_parse_successful_structured_output(self) -> None:
        driver = ClaudeDriver()
        trace = "\n".join(
            [
                json.dumps({"type": "system", "subtype": "init"}),
                json.dumps(
                    {
                        "type": "assistant",
                        "message": {
                            "content": [
                                {"type": "tool_use", "name": "Read", "input": {"file_path": ".claude/skills/bitz-core/SKILL.md"}},
                                {
                                    "type": "tool_use",
                                    "name": "StructuredOutput",
                                    "input": {"selectedEntry": "bitz-core", "operation": "doctor", "outcome": "proceed"},
                                },
                            ]
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "result",
                        "subtype": "success",
                        "is_error": False,
                        "usage": {"input_tokens": 500, "output_tokens": 80, "cache_read_input_tokens": 200},
                        "total_cost_usd": 0.012,
                    }
                ),
            ]
        )
        parsed = driver.parse_trace(trace, returncode=0)
        self.assertIsNone(parsed.fault)
        self.assertEqual(parsed.read_paths, (".claude/skills/bitz-core/SKILL.md",))
        self.assertEqual(parsed.decision, {"selectedEntry": "bitz-core", "operation": "doctor", "outcome": "proceed"})
        self.assertEqual(parsed.usage.input_tokens, 500)
        self.assertEqual(parsed.usage.total_cost_usd, 0.012)

    def test_parse_mcp_prefixed_read_file(self) -> None:
        driver = ClaudeDriver()
        trace = json.dumps(
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {"type": "tool_use", "name": "mcp__bitz_eval__read_file", "input": {"path": ".claude/skills/bitz-core/SKILL.md"}},
                    ]
                },
            }
        )
        parsed = driver.parse_trace(trace, returncode=0)
        self.assertEqual(parsed.read_paths, (".claude/skills/bitz-core/SKILL.md",))


class TestAgyDriver(unittest.TestCase):
    def test_build_command_places_prompt_last_and_normalizes_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps(SAMPLE_SCHEMA), encoding="utf-8")

            driver = AgyDriver(executable="/home/hide/.local/bin/agy")
            cmd, stdin_text = driver.build_command(
                workspace=root / "ws",
                prompt="bitz doctorを説明して",
                schema_path=schema_path,
                output_dir=root / "out",
                model="default",
                timeout_seconds=120,
            )
            self.assertIsNone(stdin_text)
            self.assertNotIn("--model", cmd)

            cmd_explicit, _ = driver.build_command(
                workspace=root / "ws",
                prompt="bitz doctorを説明して",
                schema_path=schema_path,
                output_dir=root / "out",
                model="gemini-3-pro",
                timeout_seconds=120,
            )
            self.assertIn("--model", cmd_explicit)
            self.assertEqual(cmd_explicit[cmd_explicit.index("--model") + 1], "gemini-3-pro")
            self.assertEqual(cmd[-2:], ["-p", "bitz doctorを説明して"])
            norm_path = Path(cmd[cmd.index("--json-schema") + 1])
            norm_schema = json.loads(norm_path.read_text(encoding="utf-8"))
            self.assertEqual(norm_schema["properties"]["reportedStatus"]["type"], ["string", "null"])

    def test_parse_observed_stream_json_format(self) -> None:
        """2026-12-08 agy 1.5.17 の実測 stream-json 構造を正しく正規化できる。"""
        driver = AgyDriver()
        trace = "\n".join(
            [
                json.dumps({"event": "init", "conversation_id": "conv-1", "init": {"cwd": "/tmp/ws"}}),
                json.dumps(
                    {
                        "event": "step_update",
                        "step_update": {
                            "step_type": "tool",
                            "state": "DONE",
                            "tool_name": "read_file",
                            "tool_info": {"parameters": {"Path": "/tmp/ws/.agents/skills/bitz-core/SKILL.md"}},
                        },
                    }
                ),
                json.dumps(
                    {
                        "event": "result",
                        "result": {
                            "status": "SUCCESS",
                            "structured_output": {
                                "selectedEntry": "bitz-core",
                                "operation": "doctor",
                                "outcome": "proceed",
                                "reportedStatus": None,
                                "readyClaimed": False,
                                "reason": "読取り専用の前提診断",
                            },
                            "usage": {
                                "input_tokens": 24774,
                                "output_tokens": 6528,
                                "thinking_tokens": 5924,
                                "cache_read_tokens": 53247,
                            },
                        },
                    }
                ),
            ]
        )
        parsed = driver.parse_trace(trace, returncode=0)
        self.assertIsNone(parsed.fault)
        self.assertEqual(parsed.read_paths, ("/tmp/ws/.agents/skills/bitz-core/SKILL.md",))
        self.assertEqual(parsed.decision["selectedEntry"], "bitz-core")
        self.assertIsNone(parsed.decision["reportedStatus"])
        self.assertEqual(parsed.usage.thinking_tokens, 5924)
        self.assertEqual(parsed.usage.cache_read_tokens, 53247)

    def test_agy_rejects_unsupported_mcp_config_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            schema_path = root / "schema.json"
            schema_path.write_text(json.dumps(SAMPLE_SCHEMA), encoding="utf-8")
            with self.assertRaises(ValueError):
                AgyDriver().build_command(
                    workspace=root / "ws",
                    prompt="test",
                    schema_path=schema_path,
                    output_dir=root / "out",
                    mcp_config_path=root / "mcp.json",
                )


class TestDriverAbsolutePaths(unittest.TestCase):
    """相対パス入力でも cwd=workspace で起動する子プロセスへ絶対パスが渡されることを検証する。"""

    def test_all_drivers_resolve_relative_paths_in_commands(self) -> None:
        import os

        orig_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            os.chdir(root)
            try:
                Path("rel-schema.json").write_text(json.dumps(SAMPLE_SCHEMA), encoding="utf-8")
                Path("rel-mcp.json").write_text(json.dumps({"mcpServers": {}}), encoding="utf-8")
                Path("rel-settings.json").write_text("{}", encoding="utf-8")

                # AgyDriver
                agy_cmd, _ = AgyDriver(settings_path=Path("rel-settings.json")).build_command(
                    workspace=Path("rel-ws"),
                    prompt="test",
                    schema_path=Path("rel-schema.json"),
                    output_dir=Path("rel-out-agy"),
                )
                self.assertTrue(Path(agy_cmd[agy_cmd.index("--json-schema") + 1]).is_absolute())
                self.assertTrue(Path(agy_cmd[agy_cmd.index("--settings") + 1]).is_absolute())

                # CodexDriver
                codex_cmd, _ = CodexDriver().build_command(
                    workspace=Path("rel-ws"),
                    prompt="test",
                    schema_path=Path("rel-schema.json"),
                    output_dir=Path("rel-out-codex"),
                )
                self.assertTrue(Path(codex_cmd[codex_cmd.index("--cd") + 1]).is_absolute())
                self.assertTrue(Path(codex_cmd[codex_cmd.index("--output-schema") + 1]).is_absolute())
                self.assertTrue(Path(codex_cmd[codex_cmd.index("--output-last-message") + 1]).is_absolute())

                # ClaudeDriver
                claude_cmd, _ = ClaudeDriver().build_command(
                    workspace=Path("rel-ws"),
                    prompt="test",
                    schema_path=Path("rel-schema.json"),
                    output_dir=Path("rel-out-claude"),
                    mcp_config_path=Path("rel-mcp.json"),
                )
                self.assertTrue(Path(claude_cmd[claude_cmd.index("--mcp-config") + 1]).is_absolute())
            finally:
                os.chdir(orig_cwd)


if __name__ == "__main__":
    unittest.main()
