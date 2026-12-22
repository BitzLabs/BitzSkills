"""設定のチェックの e2e の試験（REQ-017 AC-13）。

スキルのディレクトリだけを空の場所に複写し、標準ライブラリだけの Python と、`gh`（代役）と `git` だけがある環境で、
実プロセスとして動かす。`bitz`、`bitz-sdd`、`.spec/`、外部のパッケージ、利用者の設定は見えない。
"""

from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import CHILD_TIMEOUT, SCRIPTS, Result, ToolCase  # noqa: E402
from settings_replies import ACTIONS, REPORTING, http, message, settings_routes  # noqa: E402

# `-I` は環境変数と利用者の site-packages を、`-S` は site-packages のすべてを使わない
ISOLATED = ("-I", "-S")


class IsolatedEnvironmentTests(ToolCase):
    def setUp(self) -> None:
        super().setUp()
        self.skill = self.home / "skill"
        shutil.copytree(SCRIPTS.parent, self.skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.init_repository("https://github.com/owner/repo")

    def run_isolated(self, *arguments: str) -> Result:
        completed = subprocess.run(
            [sys.executable, *ISOLATED, str(self.skill / "scripts/github_setup.py"), *arguments], cwd=self.work,
            env={"PATH": str(self.bin)}, stdin=subprocess.DEVNULL, capture_output=True, timeout=CHILD_TIMEOUT, check=False)
        return Result(completed)

    def test_environment_is_isolated(self):
        """試験の前提: 外部のパッケージを import できず、`PATH` に `gh` と `git` のほかの道具がない。"""
        self.assertEqual({path.name for path in self.bin.iterdir() if path.name != "routes.json"}, {"gh", "git"})
        code = "import sys, importlib.util as u; print([n for n in ('ruamel', 'jsonschema', 'bitz', 'bitz_sdd') if u.find_spec(n)])"
        completed = subprocess.run([sys.executable, *ISOLATED, "-c", code], env={"PATH": str(self.bin)}, cwd=self.work,
                                   capture_output=True, text=True, timeout=CHILD_TIMEOUT, check=True)
        self.assertEqual(completed.stdout.strip(), "[]")

    def test_check_runs_with_the_standard_library_only(self):
        """AC-13: 主な導線（一致、不一致、確認不能、引数の誤り、使い方）を、実プロセスで終わりまで実行できる。"""
        cases = (({}, 0, "状態: matched"), ({REPORTING: http(200, {"enabled": False})}, 1, "[不一致]"),
                 ({ACTIONS: message(403)}, 3, "[確認不能]"))
        for changes, code, part in cases:
            with self.subTest(code=code):
                self.install_gh(settings_routes(**changes))
                result = self.run_isolated("check")
                self.assertEqual((result.code, result.stderr), (code, ""), result.stdout)
                self.assertIn("対象のリポジトリ: owner/repo", result.stdout)
                self.assertIn(part, result.stdout)
        self.assertEqual(self.run_isolated("check", "--fix").code, 4)
        self.assertEqual(self.run_isolated("--help").code, 0)
        self.assertEqual(list(self.skill.rglob("__pycache__")), [])


if __name__ == "__main__":
    unittest.main()
