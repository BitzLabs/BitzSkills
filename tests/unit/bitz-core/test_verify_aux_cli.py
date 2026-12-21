"""ADR-101 の引数、ヘルプ、補助操作の表示を検査する。"""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import patch

from bitz import cli
from bitz.cliargs import parse_argv
from bitz.textrender import render_verify_text


def invoke(*args):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(["verify", *args])
    return code, out.getvalue(), err.getvalue()


class VerifyAuxArgsTests(unittest.TestCase):
    def test_names_are_unique_and_sorted_in_both_scopes(self):
        for prefix in (["--workspace", "api", "REQ-001"], ["--all-workspaces"]):
            with self.subTest(prefix=prefix):
                longest = "a" * 32
                parsed = parse_argv([
                    "verify", *prefix, "--command", "unit-1", "--dry-run",
                    "--command", longest, "--command", "unit-1", "--timeout", "9",
                ])
                self.assertIn("--dry-run", parsed.flags)
                self.assertEqual(parsed.repeat["--command"], [longest, "unit-1"])
                self.assertEqual(parsed.single["--timeout"], "9")

    def test_invalid_args_stop_before_workspace_access(self):
        invalid = [["--command", name] for name in ("", "a" * 33, "1", "Unit", "x_y", "名", "a\n", "--dry-run")]
        invalid.extend([
            ["--command"], ["--command=unit"], ["--dry-run", "--dry-run"],
            ["--dry-run", "--report"], ["--report", "--command", "unit"],
            ["--all-workspaces", "--command", "unit", "REQ-001"],
        ])
        with patch.object(cli.verify_op, "run") as run:
            for args in invalid:
                with self.subTest(args=args):
                    code, out, err = invoke(*args)
                    self.assertEqual((code, out), (4, ""))
                    self.assertTrue(err.startswith("bitz: verify: "))
                    self.assertEqual(len(err.splitlines()), 1)
            run.assert_not_called()

    def test_help_precedes_invalid_args(self):
        code, out, err = invoke("--dry-run", "--report", "--command", "--help")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("[--dry-run] [--command <name>]...", out)
        self.assertIn("終了コード5", out)


class VerifyAuxTextTests(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "schemaVersion": "1.1", "operation": "verify-plan", "status": "planned",
            "scope": "all-workspaces", "requestedCommands": ["unit"],
            "targetResults": [{"target": "api::REQ-001", "bindingRefs": ["api::unit"]}],
            "bindings": [
                {"id": "root::integration", "selected": False, "execution": "not_started",
                 "argv": ["suite"], "cwd": ".", "timeoutSeconds": 20},
                {"id": "api::unit", "selected": True, "execution": "not_started",
                 "argv": ["test", "a b", "日本語", "a\nb", "\x1b\x7f\x80"], "cwd": "my dir", "timeoutSeconds": 7},
            ],
            "commands": [], "diagnostics": [],
        }

    def test_format_preserves_status_and_values(self):
        with patch.object(cli.verify_op, "run", return_value=(self.plan, 5)):
            code, out, err = invoke("--dry-run", "--all-workspaces", "--command", "unit")
            self.assertEqual((code, err), (5, ""))
            self.assertEqual(len(out.splitlines()), 3)
            self.assertTrue(out.startswith("事前表示（全件判定には使用不可） planned scope=all-workspaces"))
            self.assertIn("targets=1 bindings=2 selected=1 started=0 diagnostics=0", out)
            self.assertIn("root::integration 除外 not_started", out)
            self.assertIn("api::unit 選択 not_started", out)
            self.assertIn(r'argv=["test", "a b", "日本語", "a\nb", "\u001b\u007f\u0080"]', out)
            self.assertIn('cwd="my dir" timeoutSeconds=7', out)
            code, out, err = invoke("--dry-run", "--all-workspaces", "--command", "unit", "--format", "json")
            self.assertEqual((code, err), (5, ""))
            self.assertEqual(json.loads(out)["bindings"][1]["argv"][-1], "\x1b\x7f\x80")

    def test_spawn_error_is_not_a_start(self):
        self.plan.update(operation="verify-selected", status="error", requestedCommands=["integration", "unit"])
        self.plan["bindings"][0].update(selected=True, execution="failed")
        self.plan["commands"] = [{"termination": "exit"}, {"termination": "spawn_error"}]
        self.plan["diagnostics"] = [{
            "source": {"kind": "invocation"}, "code": "SPEC-VERIFY-COMMAND-001", "severity": "error",
            "summary": "生成失敗\n詳細", "suggestedAction": "設定を確認",
        }]
        out = render_verify_text(self.plan)
        self.assertTrue(out.startswith("絞り込み実行（全件判定には使用不可） error"))
        self.assertIn("bindings=2 selected=2 started=1 diagnostics=1", out)
        self.assertIn("root::integration 選択 failed", out)
        self.assertIn("api::unit 選択 not_started", out)
        self.assertIn(r"SPEC-VERIFY-COMMAND-001: 生成失敗\u000a詳細", out)
        self.assertIn("  -> 設定を確認", out)

    def test_preflight_stop_and_unresolved_values(self):
        self.plan.update(status="blocked")
        self.plan["bindings"][1].update(argv=None, cwd=None, timeoutSeconds=None)
        self.assertIn("argv=null cwd=null timeoutSeconds=null", render_verify_text(self.plan))
        self.plan.update(bindings=[], targetResults=[])
        self.assertIn("targets=0 bindings=0 selected=0 started=0", render_verify_text(self.plan))
