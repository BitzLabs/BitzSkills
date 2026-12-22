"""CI と `.spec/bitz.yaml` が unit の層を UnitRunner で実行するように配線してあることの試験（REQ-007 の AC-12、AC-14）。

`.github/workflows/ci.yml` と `.spec/bitz.yaml` を読み、UnitRunner の手順とコマンドを確かめる。
CI の UnitRunner の手順は、`run` のシェルを取り出し、UnitRunner を合成の試験ファイルに当てて実際に実行し、
報告なしに終了コード0で終わる場合（`os._exit(0)`）も失敗させることを確かめる。
Gate C の認定の手順（AC-13）は `tests/bitz-core/test_gate_c.py` で確かめる。

子のプロセス（bash と UnitRunner）を起動するので、この試験は unit の層（`tests/unit/`）に置かない。
YAML の読み込みに Core の依存の ruamel.yaml を使うので、`--project plugins/bitz-core` で実行する。
`uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_repo_wiring.py`
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

from ruamel.yaml import YAML

ROOT = Path(__file__).resolve().parents[2]
CI_WORKFLOW = ROOT / ".github/workflows/ci.yml"
BITZ_CONFIG = ROOT / ".spec/bitz.yaml"
UNIT_RUNNER = "tests/tools/unit_runner.py"
# `tests/tools/` の試験の実行の形。ArchCheck（REQ-008）の試験が ruff と coverage を使うので、版を固定して加える
TOOLS_WITH = ["--with", "ruff==0.17.8", "--with", "coverage==7.18.0"]
TOOLS_TESTS_COMMAND = ("uv run --project plugins/bitz-core " + " ".join(TOOLS_WITH)
                       + " python tests/bitz-core/run_test_files.py tests/tools/test_*.py")
CHILD_TIMEOUT = 120

# unit の層の置き場 -> (CI のジョブ、UnitRunner を実行する uv の project、.spec/bitz.yaml のコマンドの名前)
UNIT_LAYERS = {
    "tests/unit/bitz-core": ("core-unit", "plugins/bitz-core", "unit-core"),
    "tests/unit/bitz-sdd": ("sdd-unit", "plugins/bitz-sdd", "unit-sdd"),
}

SYNTHETIC_TESTS = {
    "passing": """
        import unittest

        class Passing(unittest.TestCase):
            def test_pass(self):
                self.assertTrue(True)
    """,
    "failing": """
        import unittest

        class Failing(unittest.TestCase):
            def test_fail(self):
                self.fail("合成の失敗")
    """,
    "silent_exit": """
        import os
        import unittest

        class SilentExit(unittest.TestCase):
            def test_exit(self):
                os._exit(0)
    """,
    "slow_passing": """
        import time
        import unittest

        class SlowPassing(unittest.TestCase):
            def test_slow(self):
                time.sleep(0.6)
    """,
}


def load_yaml(path: Path):
    return YAML(typ="safe", pure=True).load(path.read_text(encoding="utf-8"))


def unit_runner_steps(job: dict) -> list[dict]:
    return [step for step in job.get("steps", []) if UNIT_RUNNER in str(step.get("run", ""))]


def unit_runner_command(project: str, directory: str) -> str:
    return f"uv run --project {project} python {UNIT_RUNNER} {directory}/test_*.py"


class CiWorkflowTests(unittest.TestCase):
    """AC-12: `ci.yml` の単体試験の手順で、unit の層の試験ファイルをすべて UnitRunner で実行する。"""

    @classmethod
    def setUpClass(cls):
        cls.jobs = load_yaml(CI_WORKFLOW)["jobs"]

    def step_for(self, directory: str) -> dict:
        job_name, project, _ = UNIT_LAYERS[directory]
        steps = [step for step in unit_runner_steps(self.jobs[job_name])
                 if unit_runner_command(project, directory) in step["run"]]
        self.assertEqual(len(steps), 1, f"ジョブ`{job_name}`に {directory} を UnitRunner で実行する手順が1つではありません")
        return steps[0]

    def test_unit_runner_steps_run_every_unit_layer_with_the_right_project(self):
        """AC-12: 各 unit の層の `test_*.py` を、正しい `--project` の UnitRunner で、ちょうど1回実行する。"""
        for directory, (job_name, project, _) in UNIT_LAYERS.items():
            with self.subTest(directory=directory):
                step = self.step_for(directory)
                self.assertNotIn("continue-on-error", step)
                self.assertNotIn("if", step)
                # ほかの project で同じ置き場を実行する手順がない
                for other_job, job in self.jobs.items():
                    for other in unit_runner_steps(job):
                        if f"{directory}/" in other["run"]:
                            self.assertIs(other, step, f"`{other_job}`に {directory} を実行する別の手順があります")

    def test_unit_runner_jobs_run_on_pull_requests(self):
        """AC-12: unit の層を実行するジョブが、PR で実行されないような条件を持たない。"""
        for directory, (job_name, _, _) in UNIT_LAYERS.items():
            with self.subTest(job=job_name):
                condition = self.jobs[job_name].get("if")
                if condition is not None:
                    self.assertIn("pull_request", condition)

    def test_glob_reaches_every_unit_layer_test_file(self):
        """AC-12: シェルの `test_*.py` は再帰しないので、unit の層の試験ファイルがすべて置き場の直下にあることを確かめる。"""
        for directory in UNIT_LAYERS:
            with self.subTest(directory=directory):
                base = ROOT / directory
                direct = sorted(base.glob("test_*.py"))
                self.assertTrue(direct, f"{directory} に試験ファイルがありません")
                self.assertEqual(sorted(base.rglob("test_*.py")), direct)

    def test_unit_runner_steps_check_the_last_line(self):
        """AC-12: UnitRunner の手順は、パイプで終了コードを失わず、出力を残し、最後の行が `OK` で始まるかを確かめる。"""
        for directory in UNIT_LAYERS:
            with self.subTest(directory=directory):
                script = self.step_for(directory)["run"]
                self.assertIn("set -euo pipefail", script)
                self.assertIn("| tee ", script)
                self.assertIn("tail -n 1", script)
                self.assertIn("OK*)", script)

    def test_parallel_jobs_feed_their_original_checks(self):
        """分割した試験を独立に開始し、元のチェックで全ジョブを集約する。"""
        for check, workers in {
            "unit": ["core-unit", "fixture-unit"],
            "bitz-sdd": ["sdd-unit", "sdd-acceptance", "sdd-acceptance-seed"],
        }.items():
            with self.subTest(check=check):
                self.assertCountEqual(self.jobs[check]["needs"], workers)
                for worker in workers:
                    self.assertNotIn("needs", self.jobs[worker])

    def test_fixture_commands_run_once_in_separate_jobs(self):
        """基盤の単体試験と受入れの各条件を、それぞれのジョブで1回ずつ実行する。"""
        acceptance = "uv run fixtures/bitz-sdd/run_fixtures.py --jobs 4"
        for worker, command in {
            "fixture-unit": "uv run fixtures/run_fixture_tests.py",
            "sdd-acceptance": acceptance,
            "sdd-acceptance-seed": acceptance + " --hash-seed 12345",
        }.items():
            with self.subTest(worker=worker):
                matches = [name for name, job in self.jobs.items() for step in job.get("steps", [])
                           if step.get("run", "").strip() == command]
                self.assertEqual(matches, [worker])

    def test_tools_tests_run_in_core_unit_job(self):
        """AC-12 に付随する: ジョブ `core-unit` が `tests/tools/` の試験（UnitRunner 自身と配線の試験）をすべて実行する。"""
        runs = [str(step.get("run", "")) for step in self.jobs["core-unit"]["steps"]]
        self.assertEqual(sum(TOOLS_TESTS_COMMAND in run for run in runs), 1)
        self.assertEqual(sorted((ROOT / "tests/tools").rglob("test_*.py")),
                         sorted((ROOT / "tests/tools").glob("test_*.py")))

    def run_step(self, directory: str, test_source: str) -> subprocess.CompletedProcess:
        """ci.yml の手順のシェルを、UnitRunner を合成の試験ファイルに当てるように置き換えて実行する。"""
        _, project, _ = UNIT_LAYERS[directory]
        script = self.step_for(directory)["run"]
        original = unit_runner_command(project, directory)
        replaced = script.replace(original, f'"$UNIT_PYTHON" {UNIT_RUNNER} "$UNIT_TEST_FILE"')
        self.assertNotEqual(replaced, script)
        with tempfile.TemporaryDirectory(prefix="bitz-repo-wiring-") as temporary:
            temporary_path = Path(temporary)
            test_file = temporary_path / "test_synthetic.py"
            test_file.write_text(textwrap.dedent(test_source), encoding="utf-8")
            script_file = temporary_path / "step.sh"
            script_file.write_text(replaced, encoding="utf-8")
            environment = dict(os.environ)
            environment.update({
                "RUNNER_TEMP": str(temporary_path),
                "UNIT_PYTHON": sys.executable,
                "UNIT_TEST_FILE": str(test_file),
                "PYTHONDONTWRITEBYTECODE": "1",
            })
            # GitHub Actions の既定のシェル（`bash -e {0}`）と同じく、pipefail を付けずに起動する。
            return subprocess.run(["bash", "-e", str(script_file)], cwd=ROOT, env=environment,
                                  capture_output=True, text=True, timeout=CHILD_TIMEOUT)

    def test_unit_runner_steps_fail_unless_the_report_ends_with_ok(self):
        """AC-12: UnitRunner の手順は、成功した試験でだけ成功し、失敗と報告なしの終了（`os._exit(0)`）で失敗する。

        標準エラー出力の警告（遅い試験）は、最後の行の確認を壊さない。
        """
        expected = {"passing": 0, "failing": 1, "silent_exit": 1, "slow_passing": 0}
        for directory in UNIT_LAYERS:
            for name, code in expected.items():
                with self.subTest(directory=directory, test=name):
                    completed = self.run_step(directory, SYNTHETIC_TESTS[name])
                    message = f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
                    self.assertEqual(completed.returncode, code, message)
                    if name == "silent_exit":
                        self.assertIn("最後の行が OK で始まりません", completed.stdout, message)
                    if name == "slow_passing":
                        self.assertIn("警告:", completed.stderr, message)
                    if code == 0:
                        self.assertTrue(completed.stdout.rstrip("\n").splitlines()[-1].startswith("OK"), message)


class BitzConfigTests(unittest.TestCase):
    """AC-14: `.spec/bitz.yaml` に、UnitRunner で unit の層を実行するコマンドを定義する。"""

    def test_unit_commands_run_unit_runner_with_each_project(self):
        """AC-14: `unit-core` と `unit-sdd` の argv と cwd が、各 project の UnitRunner を `{tests}` に当てる形である。"""
        commands = load_yaml(BITZ_CONFIG)["verify"]["commands"]
        for directory, (_, project, name) in UNIT_LAYERS.items():
            with self.subTest(command=name):
                command = commands[name]
                self.assertEqual(command["argv"],
                                 ["uv", "run", "--project", project, "python", UNIT_RUNNER, "{tests}"])
                self.assertEqual(command["cwd"], ".")
                # cwd はワークスペース（.spec/ の親）からの相対パス
                cwd = BITZ_CONFIG.parent.parent / command["cwd"]
                self.assertTrue((cwd / project / "pyproject.toml").is_file())
                self.assertTrue((cwd / UNIT_RUNNER).is_file())
                self.assertTrue((cwd / directory).is_dir())

    def test_tools_arch_command_runs_tools_tests_with_ruff_and_coverage(self):
        """REQ-008 の試験: `tools-arch` は、版を固定した ruff と coverage を加えて run_test_files.py を `{tests}` に当てる。"""
        config = load_yaml(BITZ_CONFIG)
        command = config["verify"]["commands"]["tools-arch"]
        self.assertEqual(command["argv"], ["uv", "run", "--project", "plugins/bitz-core", *TOOLS_WITH, "python",
                                           "tests/bitz-core/run_test_files.py", "{tests}"])
        self.assertEqual(command["cwd"], ".")
        cwd = BITZ_CONFIG.parent.parent / command["cwd"]
        self.assertTrue((cwd / "plugins/bitz-core/pyproject.toml").is_file())
        self.assertTrue((cwd / "tests/bitz-core/run_test_files.py").is_file())
        for name in ("test_arch_check.py", "test_changed_lines.py"):
            self.assertTrue((cwd / "tests/tools" / name).is_file())

    def test_agents_md_lists_the_tools_commands(self):
        """AGENTS.md の検証コマンドの表が、CI と同じ形で `tests/tools/` の試験を実行し、ArchCheck の形を示す。"""
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(f"`{TOOLS_TESTS_COMMAND}`", text)
        self.assertIn("`uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py "
                      "--base <基準版> --config tests/tools/arch-config.json`", text)


if __name__ == "__main__":
    unittest.main()
