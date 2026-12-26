"""行動評価の起動条件を実Driverのコマンド生成だけで検査する。"""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2] / "evals/skills"
sys.path.insert(0, str(ROOT))

from runtime.drivers import AgentDriver, AgyDriver, ClaudeDriver, CodexDriver
from suites.action_driver import validate_action_driver


class TestActionDriver(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.workspace = root / "workspace"
        self.workspace.mkdir()
        self.schema = root / "schema.json"
        self.schema.write_text('{"$schema":"test","title":"合成"}', encoding="utf-8")
        self.output = root / "output"
        self.output.mkdir()
        self.original = {"decision.raw.json": b"decision", "schema.agy.json": b"schema"}
        for name, data in self.original.items():
            (self.output / name).write_bytes(data)
        for target in (AgentDriver.probe, AgentDriver.run_turn):
            self.enterContext(patch.object(AgentDriver, target.__name__, side_effect=AssertionError))

    def check(self, driver, model="test", **kwargs):
        try:
            validate_action_driver(driver, self.workspace, self.schema, self.output, model, **kwargs)
        finally:
            self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, self.original)
            self.assertEqual(list(self.workspace.iterdir()), [])

    def test_supported(self):
        for driver in (CodexDriver(), ClaudeDriver(), AgyDriver()):
            with self.subTest(name=driver.name):
                self.check(driver)
                self.check(driver, "default")

    def test_contract_timeout(self):
        for driver in (CodexDriver(), ClaudeDriver(), AgyDriver()):
            with self.subTest(name=driver.name), patch.object(driver, "build_command", wraps=driver.build_command) as build:
                self.check(driver, timeout_seconds=42)
                self.assertEqual(build.call_args.kwargs["timeout_seconds"], 42)

        driver = AgyDriver()
        build_default = driver.build_command

        def ignore_timeout(**kwargs):
            kwargs.pop("timeout_seconds")
            return build_default(**kwargs)

        with patch.object(driver, "build_command", ignore_timeout), self.assertRaises(ValueError):
            self.check(driver, timeout_seconds=42)

    def test_schema_requires_json_object_file(self):
        self.schema.unlink()
        for data in (None, b"[]", b"{", b'{"value":NaN}'):
            if data is not None:
                self.schema.write_bytes(data)
            for driver in (CodexDriver(), ClaudeDriver(), AgyDriver()):
                with self.subTest(name=driver.name, data=data), self.assertRaises(ValueError):
                    self.check(driver)

    def test_relaxed_settings(self):
        for driver in (
            ClaudeDriver(allowed_builtin_tools="Read,Write"), ClaudeDriver(setting_sources="user,project"),
            AgyDriver(use_sandbox=False), AgyDriver(settings_path=self.schema),
        ):
            with self.subTest(driver=driver), self.assertRaises(ValueError):
                self.check(driver)

    def test_changed_arguments_and_stdin(self):
        for driver, old, new in (
            (CodexDriver(), "read-only", "workspace-write"),
            (CodexDriver(), "--ignore-user-config", "--json"),
            (CodexDriver(), "--ignore-rules", "--json"),
            (CodexDriver(), str(self.workspace), str(self.output)),
            (ClaudeDriver(), "--strict-mcp-config", "--verbose"),
            (ClaudeDriver(), "--no-session-persistence", "--verbose"),
            (AgyDriver(), "--sandbox", "--settings"),
            (CodexDriver(), None, None), (ClaudeDriver(), None, None),
        ):
            build = driver.build_command

            def changed(**kwargs):
                command, stdin = build(**kwargs)
                if old is None:
                    return command, None
                command[command.index(old)] = new
                return command, stdin

            with self.subTest(name=driver.name, old=old), patch.object(driver, "build_command", changed):
                with self.assertRaises(ValueError):
                    self.check(driver)

    def test_duplicate_override(self):
        for driver, extra in (
            (CodexDriver(), ["--sandbox", "workspace-write"]),
            (ClaudeDriver(), ["--tools", "Bash"]),
            (AgyDriver(), ["--settings", "external"]),
        ):
            build = driver.build_command

            def changed(**kwargs):
                command, stdin = build(**kwargs)
                return command + extra, stdin

            with self.subTest(name=driver.name), patch.object(driver, "build_command", changed):
                with self.assertRaises(ValueError):
                    self.check(driver)

    def test_reject_before_build(self):
        class Unknown(CodexDriver):
            pass

        for driver, model in ((Unknown(), "test"), (CodexDriver(executable="other"), "test"),
                              (ClaudeDriver(), "--tools"), (AgyDriver(), "")):
            with patch.object(driver, "build_command", side_effect=AssertionError), self.assertRaises(ValueError):
                self.check(driver, model)
