"""仕様文書の探索失敗で、不完全な一覧を使う前に操作を止める（ADR-098）。"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bitz import check, context, doctor, verify
from bitz.cliargs import parse_argv

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "fixtures/core/environment/discovery.json").read_text(encoding="utf-8"))
SINGLE = next(case for case in CASES if case["conditionId"] == "INPUT-IO-DISCOVERY")
MULTI = next(case for case in CASES if case["conditionId"] == "MULTI-IO-DISCOVERY")


class DiscoveryIO(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)

    def repo(self, case):
        root = self.root / case["conditionId"]
        shutil.copytree(ROOT / case["repo"], root)
        for args in (
            ["init", "-q"],
            ["add", "--", ".spec", "tests", *(["apps/web"] if case is MULTI else [])],
            ["-c", "user.name=test", "-c", "user.email=t@t", "commit", "-qm", "base"],
        ):
            subprocess.run(["git", *args], cwd=root, env=self.env, check=True, capture_output=True)
        return root

    def assert_fields(self, actual, expected):
        if isinstance(expected, dict):
            for key, value in expected.items():
                self.assertIn(key, actual)
                self.assert_fields(actual[key], value)
        elif isinstance(expected, list):
            self.assertEqual(len(actual), len(expected))
            for item, want in zip(actual, expected):
                self.assert_fields(item, want)
        else:
            self.assertEqual(actual, expected)

    def cli(self, root, case):
        return subprocess.run(
            [sys.executable, "-m", "bitz.cli", *case["argv"]], cwd=root, env=self.env,
            capture_output=True, text=True,
        )

    def test_permissions(self):
        for case in CASES:
            with self.subTest(case=case["conditionId"]):
                root = self.repo(case)
                directory = root / case["denyDirectory"]
                mode = directory.stat().st_mode
                try:
                    directory.chmod(0)
                    try:
                        os.listdir(directory)
                    except PermissionError:
                        pass
                    else:
                        self.skipTest("権限を外してもディレクトリを列挙できる環境")
                    proc = self.cli(root, case)
                    self.assertEqual(proc.returncode, case["exitCode"], proc.stderr)
                    self.assert_fields(json.loads(proc.stdout), case["expected"])
                finally:
                    directory.chmod(mode)
                self.assertEqual(self.cli(root, case).returncode, 0)

    def assert_failure(self, root, target, module, *args, function="listdir", after=0):
        real = getattr(os, function)
        calls = 0

        def fail(path, *a, **kw):
            nonlocal calls
            if path == str(target) or path == target:
                calls += 1
                if calls > after:
                    if function == "lstat":
                        raise FileNotFoundError(path)
                    raise PermissionError(path)
            return real(path, *a, **kw)

        parsed = parse_argv([module.__name__.split(".")[-1], *args, "--format", "json"])
        with patch.object(os, function, fail), patch.object(verify.procrun, "run") as launch:
            result, code = module.run(parsed, str(root), self.env)
            launch.assert_not_called()
        self.assertGreater(calls, after)
        self.assertEqual(code, 3, result)
        workspace = root / "apps/web" if (root / "apps/web").is_dir() else root
        self.assert_fields(result, {"status": "error", "diagnostics": [{
            "code": "SPEC-INPUT-READ-001", "resultStatus": "error", "severity": "error",
            "source": {"kind": "file", "workspaceId": "web", "path": target.relative_to(workspace).as_posix()},
        }]})
        if "--all-workspaces" in args:
            self.assertEqual(result["workspaces"], [])

    def test_discovery(self):
        root = self.repo(SINGLE)
        spec = root / ".spec"
        for sub in ("", "requirements", "technical", "decisions", "tasks", "requirements/sub"):
            with self.subTest(sub=sub):
                directory = spec / sub
                directory.mkdir(exist_ok=True)
                self.assert_failure(root, directory, check, "--full")
        self.assert_failure(root, spec / "requirements/REQ-001.md", check, "--full", function="lstat")
        for module in (context, verify):
            with self.subTest(operation=module.__name__):
                self.assert_failure(root, spec / "tasks", module, "REQ-001")

    def test_optional_and_reserved(self):
        root = self.repo(SINGLE)
        spec = root / ".spec"
        (spec / "reports").mkdir(exist_ok=True)
        real = os.listdir

        reserved = {str(spec / name) for name in ("reports", "journal", "plans")}

        def guard(path):
            if str(path) in reserved:
                self.fail(f"予約した場所を列挙した: {path}")
            return real(path)

        with patch.object(os, "listdir", guard):
            result, code = check.run(parse_argv(["check", "--full"]), str(root), self.env)
        self.assertEqual(code, 0, result)
        self.assertEqual(result["checkedDocumentCount"], 1)

    def test_multi(self):
        root = self.repo(MULTI)
        target = root / MULTI["denyDirectory"]
        for module, args in (
            (doctor, ()), (context, ("REQ-001",)), (check, ("--full",)),
            (verify, ("REQ-001",)), (check, ("--all-workspaces", "--base", "HEAD")),
            (verify, ("--all-workspaces",)),
        ):
            # 事前検査の列挙に成功しても、ほかのメンバーを読み直す時点で失敗し得る。
            for after in ((0,) if module is doctor else (0, 1)):
                with self.subTest(operation=module.__name__, args=args, after=after):
                    self.assert_failure(root, target, module, *args, after=after)


if __name__ == "__main__":
    unittest.main()
