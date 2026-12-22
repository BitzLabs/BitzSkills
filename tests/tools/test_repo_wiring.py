"""CI と `.spec/bitz.yaml` の配線の試験（REQ-007 の AC-12、AC-14 と、REQ-013 の AC-01〜07）。

`.github/workflows/ci.yml` と `.spec/bitz.yaml` を読み、UnitRunner の手順とコマンドを確かめる。
CI の UnitRunner の手順は、`run` のシェルを取り出し、UnitRunner を合成の試験ファイルに当てて実際に実行し、
報告なしに終了コード0で終わる場合（`os._exit(0)`）も失敗させることを確かめる。
Gate C の認定の手順（REQ-007 の AC-13）は `tests/bitz-core/test_gate_c.py` で確かめる。

CI の検査の手順（REQ-013。ArchCheck、分岐カバレッジのデータの採取、BranchCoverageCheck）は、`run` のシェルを取り出し、
合成の Git の履歴とパッケージに当てて実際に実行する。検査の道具と UnitRunner、ruff、coverage は本物を使う。`uv` だけは、
受けたコマンドを記録し、`--project` をこのリポジトリの絶対パスに直して本物の `uv` を起動するシェルに置き換える。
ruff と coverage は手順の中の `uv run --with` が用意するので、この試験を実行する環境には要らない。

子のプロセス（bash と UnitRunner）を起動するので、この試験は unit の層（`tests/unit/`）に置かない。
YAML の読み込みに Core の依存の ruamel.yaml を使うので、`--project plugins/bitz-core` で実行する。
`uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_repo_wiring.py`
"""

from __future__ import annotations

from concurrent.futures import Future, ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
from typing import NamedTuple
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

# CI の検査の手順（REQ-013）のコマンド。`{base}` は基準版、`{data}` は分岐カバレッジのデータのファイル
ARCH_COMMAND = ("uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py "
                "--base {base} --config tests/tools/arch-config.json")
COLLECT_COMMANDS = {
    "tests/unit/bitz-core": (
        "uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch "
        "--source=plugins/bitz-core/src/bitz --data-file={data} "
        f"{UNIT_RUNNER} tests/unit/bitz-core/test_*.py"),
    "tests/unit/bitz-sdd": (
        "uv run --project plugins/bitz-sdd --with coverage==7.18.0 python -m coverage run --branch --append "
        "--source=plugins/bitz-sdd/src/bitz_sdd --data-file={data} "
        f"{UNIT_RUNNER} tests/unit/bitz-sdd/test_*.py"),
}
BRANCH_COMMAND = ("uv run --project plugins/bitz-core --with coverage==7.18.0 python "
                  "tests/tools/branch_coverage_check.py --base {base} --config tests/tools/arch-config.json "
                  "--data {data}")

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


def collect_steps(job: dict) -> list[dict]:
    """分岐カバレッジのデータを採る手順（REQ-013）。unit の層の両方を、決まった形のコマンドで1回ずつ実行するもの。"""
    commands = [command.format(data='"$data"') for command in COLLECT_COMMANDS.values()]
    return [step for step in job.get("steps", [])
            if all(str(step.get("run", "")).count(command) == 1 for command in commands)]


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
        """AC-12: 各 unit の層の `test_*.py` を、正しい `--project` の UnitRunner で、ちょうど1回実行する。

        分岐カバレッジのデータを採る手順（REQ-013）は、ジョブ `core-unit` の1つだけを分けて数える。
        """
        collectors = [step for job in self.jobs.values() for step in collect_steps(job)]
        self.assertEqual(len(collectors), 1, "分岐カバレッジのデータを採る手順が1つではありません")
        self.assertTrue(any(step is collectors[0] for step in self.jobs["core-unit"]["steps"]))
        for directory, (job_name, project, _) in UNIT_LAYERS.items():
            with self.subTest(directory=directory):
                step = self.step_for(directory)
                self.assertNotIn("continue-on-error", step)
                self.assertNotIn("if", step)
                self.assertEqual(step["run"].count(f"{directory}/"), 1)
                # 分岐カバレッジのデータを採る手順（REQ-013）のほかに、同じ置き場を実行する手順がない
                self.assertNotIn(step, collectors)
                for other_job, job in self.jobs.items():
                    for other in job.get("steps", []):
                        if f"{directory}/" not in str(other.get("run", "")):
                            continue
                        if other is collectors[0]:
                            self.assertEqual(other["run"].count(f"{directory}/"), 1)
                            continue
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


# ---------------------------------------------------------------- CI の検査の手順（REQ-013）

ZERO_COMMIT = "0" * 40
CORE = "plugins/bitz-core/src/bitz"
SDD = "plugins/bitz-sdd/src/bitz_sdd"
CORE_TESTS, SDD_TESTS = COLLECT_COMMANDS

# 受けたコマンドを1行ずつ記録し、`--project` をこのリポジトリの絶対パスに直して本物の uv を起動する
FAKE_UV = """\
#!/bin/sh
printf '%s\\n' "uv $*" >> "$FAKE_UV_LOG"
case "$1 $2 $3" in
  "run --project plugins/bitz-core"|"run --project plugins/bitz-sdd") ;;
  *) echo "偽の uv: 想定しない引数です: $*" >&2; exit 97 ;;
esac
project="$FAKE_UV_ROOT/$3"
shift 3
exec "$FAKE_UV_REAL" run --project "$project" "$@"
"""

ARCH_CONFIG = """\
{"schemaVersion": "1.0", "packages": [
  {"name": "bitz", "path": "plugins/bitz-core/src/bitz",
   "pureCore": ["bitz", "bitz.core", "bitz.side"], "cycleExceptions": []},
  {"name": "bitz_sdd", "path": "plugins/bitz-sdd/src/bitz_sdd",
   "pureCore": ["bitz_sdd", "bitz_sdd.graph"], "cycleExceptions": []}]}
"""

BASE_SOURCES = {
    f"{CORE}/__init__.py": "",
    f"{CORE}/core.py": "VALUE = 1\n",
    f"{SDD}/__init__.py": "",
    f"{SDD}/graph.py": "VALUE = 1\n",
}
# 分岐2件。試験がなく、1件も通らない
SIDE_SOURCES = {f"{CORE}/side.py": """\
def side(x):
    if x:
        return 1
    return 2
"""}
# 分岐は bitz が2件（test_a と test_b で1件ずつ通る）、bitz_sdd が4件（test_a が1件、test_b が2件通る）
FEATURE_SOURCES = {
    f"{CORE}/core.py": """\
VALUE = 1


def grade(x):
    if x == 1:
        return "a"
    return "b"
""",
    f"{SDD}/graph.py": """\
VALUE = 1


def pick(x):
    if x == 1:
        return "a"
    if x == 2:
        return "b"
    return "c"
""",
}


def layer_test(source: str, module: str, function: str, argument: int, extra: str = "pass") -> str:
    """合成の unit の層の試験ファイル。合成のパッケージを、このリポジトリのパッケージより先に探す。"""
    return f"""\
import os
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / {str(Path(source).parent)!r}))

from {module} import {function}


class LayerTests(unittest.TestCase):
    def test_function(self):
        self.assertIsInstance({function}({argument}), str)

    def test_zz_extra(self):
        {extra}
"""


def core_test(argument: int, extra: str = "pass") -> str:
    return layer_test(CORE, "bitz.core", "grade", argument, extra)


def sdd_test(argument: int, extra: str = "pass") -> str:
    return layer_test(SDD, "bitz_sdd.graph", "pick", argument, extra)


LAYER_FILES = {
    f"{CORE_TESTS}/test_a.py": core_test(1),
    f"{CORE_TESTS}/test_b.py": core_test(2),
    f"{SDD_TESTS}/test_a.py": sdd_test(1),
    f"{SDD_TESTS}/test_b.py": sdd_test(2),
}

FAILING = "self.fail('合成の失敗')"
SILENT_EXIT = "os._exit(0)"
# 最後の行は OK で、終了コードだけが0でない。終了コードを捨てる欠陥を、最後の行の確認と分けて見つける
OK_WITH_EXIT_CODE = "print('OK', flush=True); os._exit(3)"
VIOLATION = {f"{CORE}/core.py": "import subprocess\n" + FEATURE_SOURCES[f"{CORE}/core.py"]}
# 変えた純粋核のモジュールがデータに入らないので、BranchCoverageCheck だけが終了コード2になる
OMITTED = {".coveragerc": "[run]\nomit = */src/bitz/core.py\n"}

# 名前 -> (起動の種類、合成の履歴に加える変更、`github.event.before` の値。None なら起動の種類に応じた値)
SCENARIOS: dict[str, tuple[str, dict[str, str], str | None]] = {
    "pull_request": ("pull_request", {}, None),
    "push": ("push", {}, None),
    "schedule": ("schedule", {}, None),
    "workflow_dispatch": ("workflow_dispatch", {}, None),
    "violation": ("push", VIOLATION, None),
    "violation_on_schedule": ("schedule", VIOLATION, None),
    # 純粋核でないモジュールの構文の誤りでは、ArchCheck だけが終了コード2になる
    "arch_error": ("push", {f"{CORE}/broken.py": "def broken(:\n"}, None),
    "branch_error": ("push", OMITTED, None),
    "both_checks_fail": ("push", {**VIOLATION, **OMITTED}, None),
    "unknown_base": ("push", {}, ZERO_COMMIT),
    "core_exit_code": ("push", {f"{CORE_TESTS}/test_b.py": core_test(2, OK_WITH_EXIT_CODE)}, None),
    "sdd_exit_code": ("push", {f"{SDD_TESTS}/test_b.py": sdd_test(2, OK_WITH_EXIT_CODE)}, None),
    "core_silent_exit": ("push", {f"{CORE_TESTS}/test_b.py": core_test(2, SILENT_EXIT)}, None),
    "sdd_silent_exit": ("push", {f"{SDD_TESTS}/test_b.py": sdd_test(2, SILENT_EXIT)}, None),
    "violation_and_failing_test": (
        "push", {**VIOLATION, f"{CORE_TESTS}/test_b.py": core_test(2, FAILING)}, None),
}


class StepRun(NamedTuple):
    """CI の検査の手順を合成のリポジトリに当てて実行した結果。"""

    code: int
    stdout: str
    stderr: str
    commands: list[str]  # 実行された uv のコマンド（実行した順）
    commits: dict[str, str]  # 合成の履歴のコミットの名前から ID
    data: str  # 分岐カバレッジのデータのファイル

    def message(self) -> str:
        return f"終了コード {self.code}\nstdout:\n{self.stdout}\nstderr:\n{self.stderr}"

    def errors(self) -> list[str]:
        return [line.removeprefix("::error::") for line in self.stdout.splitlines() if line.startswith("::error::")]


def core_unit_check_step() -> dict:
    return load_yaml(CI_WORKFLOW)["jobs"]["core-unit"]["steps"][-1]


def run_check_step(home: Path, step: dict, event: str, changes: dict[str, str], before: str | None) -> StepRun:
    """合成の履歴を `home` に作り、手順のシェルを GitHub Actions の既定のシェル（`bash -e {0}`）で実行する。

    履歴は、push と定期と手動では base、side、feature の3つのコミットを直列に並べる。PR では、base から分かれた
    side（`main` の側）と feature（PR の側）のマージコミットをチェックアウトし、1番目の親を side とする。
    `changes` は feature に加える。
    """
    root = home / "repo"
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(("GIT_", "COVERAGE_")) and key not in ("VIRTUAL_ENV", "PYTHONPATH")}
    environment.update({
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Sandbox", "GIT_AUTHOR_EMAIL": "sandbox@example.invalid",
        "GIT_COMMITTER_NAME": "Sandbox", "GIT_COMMITTER_EMAIL": "sandbox@example.invalid",
    })

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=root, env=environment, capture_output=True, text=True,
                              timeout=CHILD_TIMEOUT, check=True).stdout.strip()

    def write(files: dict[str, str]) -> None:
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")

    def commit(name: str, files: dict[str, str]) -> str:
        write(files)
        git("add", "--", *files)
        git("commit", "-q", "-m", name)
        return git("rev-parse", "HEAD")

    root.mkdir(parents=True)
    git("init", "-q", "-b", "main")
    feature = {**FEATURE_SOURCES, **LAYER_FILES, **changes}
    commits = {"base": commit("base", {**BASE_SOURCES, "tests/tools/arch-config.json": ARCH_CONFIG})}
    if event == "pull_request":
        git("checkout", "-q", "-b", "feature")
        commits["feature"] = commit("feature", feature)
        git("checkout", "-q", "main")
        commits["side"] = commit("side", SIDE_SOURCES)
        git("checkout", "-q", "--detach")
        git("merge", "-q", "--no-ff", "-m", "merge", "feature")
    else:
        commits["side"] = commit("side", SIDE_SOURCES)
        commits["feature"] = commit("feature", feature)
    commits["HEAD"] = git("rev-parse", "HEAD")
    # 検査の道具は、このリポジトリのものを複写する（パッケージの外なので、検査の対象にならない）
    for name in ("arch_check.py", "branch_coverage_check.py", "changed_lines.py", "unit_runner.py"):
        shutil.copyfile(ROOT / "tests/tools" / name, root / "tests/tools" / name)

    if before is None:
        # PR の `synchronize` の `before` は、PR の側の前のコミットである。基準版に使わないことを確かめる
        before = {"push": commits["base"], "pull_request": commits["feature"]}.get(event, "")
    context = {"${{ github.event_name }}": event, "${{ github.event.before }}": before}
    real_uv = shutil.which("uv")
    if real_uv is None:
        raise AssertionError("uv が PATH にありません")
    commands_directory = home / "bin"
    commands_directory.mkdir()
    fake_uv = commands_directory / "uv"
    fake_uv.write_text(FAKE_UV, encoding="utf-8")
    fake_uv.chmod(0o755)
    log = home / "uv.log"
    log.touch()
    runner_temp = home / "runner-temp"
    runner_temp.mkdir()
    script = home / "step.sh"
    script.write_text(step["run"], encoding="utf-8")
    environment.update({name: context[expression] for name, expression in step["env"].items()})
    environment.update({
        "PATH": f"{commands_directory}{os.pathsep}{environment['PATH']}",
        "FAKE_UV_LOG": str(log), "FAKE_UV_ROOT": str(ROOT), "FAKE_UV_REAL": real_uv,
        "RUNNER_TEMP": str(runner_temp), "PYTHONDONTWRITEBYTECODE": "1",
    })
    completed = subprocess.run(["bash", "-e", str(script)], cwd=root, env=environment, capture_output=True,
                               text=True, timeout=CHILD_TIMEOUT, check=False)
    return StepRun(completed.returncode, completed.stdout, completed.stderr,
                   log.read_text(encoding="utf-8").splitlines(), commits, str(runner_temp / "unit.coverage"))


class CoreUnitCheckStepTests(unittest.TestCase):
    """REQ-013: ジョブ `core-unit` の最後の手順の置き場、条件、コマンドの形。"""

    @classmethod
    def setUpClass(cls):
        cls.workflow = load_yaml(CI_WORKFLOW)
        cls.job = cls.workflow["jobs"]["core-unit"]
        cls.step = cls.job["steps"][-1]

    def test_last_step_runs_both_checks_without_conditions(self):
        """AC-01、AC-02、AC-04: ジョブの最後の1つの手順が2つの検査を実行し、条件と失敗の無視を持たない。"""
        checkers = [step for job in self.workflow["jobs"].values() for step in job.get("steps", [])
                    if any(tool in str(step.get("run", "")) for tool in ("arch_check.py", "branch_coverage_check.py"))]
        self.assertEqual(len(checkers), 1, "検査を実行する手順が1つではありません")
        self.assertIs(checkers[0], self.step, "検査の手順がジョブ`core-unit`の最後にありません")
        self.assertEqual(collect_steps(self.job), [self.step])
        # `if`、`continue-on-error`、`shell`、`working-directory` などを持たない
        self.assertEqual(set(self.step), {"name", "env", "run"})
        for key in ("if", "continue-on-error", "defaults"):
            self.assertNotIn(key, self.job)
        self.assertNotIn("defaults", self.workflow)

    def test_step_runs_the_pinned_commands_once(self):
        """AC-05、AC-06: コマンドの形（ruff と coverage の版、データのファイル）が決まったとおりで、閾値を渡さない。"""
        script = self.step["run"]
        values = {"base": '"$base"', "data": '"$data"'}
        for template in (ARCH_COMMAND, *COLLECT_COMMANDS.values(), BRANCH_COMMAND):
            command = template.format(**values)
            with self.subTest(command=command):
                self.assertEqual(script.count(command), 1)
        self.assertEqual(script.count("uv run "), 4)
        self.assertNotIn("--threshold", script)
        self.assertIn('data="$RUNNER_TEMP/unit.coverage"', script)

    def test_github_values_are_passed_through_the_environment(self):
        """AC-03: 基準版に使う `github` の値を、シェルの文へ埋め込まず、環境変数で渡す。"""
        self.assertNotIn("${{", self.step["run"])
        self.assertEqual(self.step["env"], {"EVENT_NAME": "${{ github.event_name }}",
                                            "PUSH_BEFORE": "${{ github.event.before }}"})

    def test_checkout_fetches_the_whole_history(self):
        """AC-03: 基準版のコミットを持つように、履歴をすべて取得し、`ref` を変えない。"""
        checkouts = [step for step in self.job["steps"] if str(step.get("uses", "")).startswith("actions/checkout@")]
        self.assertEqual(len(checkouts), 1)
        self.assertEqual(checkouts[0].get("with"), {"fetch-depth": 0})

    def test_required_check_needs_core_unit_success(self):
        """AC-04: 必須のチェック「Coreの単体試験」（ジョブ `unit`）が、ジョブ `core-unit` の成功を求める。"""
        unit = self.workflow["jobs"]["unit"]
        self.assertEqual(unit["name"], "Coreの単体試験")
        self.assertIn("core-unit", unit["needs"])
        self.assertEqual(unit["if"], "always()")
        self.assertNotIn("continue-on-error", unit)
        self.assertEqual([set(step) for step in unit["steps"]], [{"name", "run"}])
        # 前に`exit 0`や`set +e`が入ると無条件に通るので、行の全体を比べる
        self.assertEqual(unit["steps"][0]["run"].splitlines(),
                         [f'test "${{{{ needs.{job}.result }}}}" = success' for job in ("core-unit", "fixture-unit")])

    def test_workflow_starts_on_the_four_events_without_filters(self):
        """AC-01、AC-02、AC-03: CI の起動の種類は4つで、PR を絞り込まず、push は `main` だけである。"""
        events = self.workflow["on"]
        self.assertEqual(set(events), {"pull_request", "push", "schedule", "workflow_dispatch"})
        self.assertIsNone(events["pull_request"])
        self.assertEqual(events["push"], {"branches": ["main"]})
        self.assertTrue(events["schedule"])


class CoreUnitCheckStepRunTests(unittest.TestCase):
    """REQ-013: ジョブ `core-unit` の最後の手順のシェルを、合成の Git の履歴とパッケージに当てて実行する。

    合成のリポジトリは互いに独立なので、`SCENARIOS` を並行に実行し、各試験はその結果を読む。
    """

    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory(prefix="bitz-ci-checks-")
        cls.addClassCleanup(temporary.cleanup)
        executor = ThreadPoolExecutor(max_workers=4)
        cls.addClassCleanup(executor.shutdown, cancel_futures=True)
        step = core_unit_check_step()
        cls.futures: dict[str, Future[StepRun]] = {
            name: executor.submit(run_check_step, Path(temporary.name) / name, step, *scenario)
            for name, scenario in SCENARIOS.items()}

    def run_of(self, name: str) -> StepRun:
        return self.futures[name].result()

    def assert_commands(self, run: StepRun, base: str, *, branch: bool = True) -> None:
        """実行されたコマンドと順序が、ArchCheck、2つの層のデータの採取、（`branch` なら）BranchCoverageCheck である。

        層の試験ファイルがすべて渡り、2つの検査に `base` が渡り、BranchCoverageCheck に採ったデータが渡る。
        """
        expected = [ARCH_COMMAND, *(command.replace(f"{directory}/test_*.py",
                                                    f"{directory}/test_a.py {directory}/test_b.py")
                                    for directory, command in COLLECT_COMMANDS.items())]
        if branch:
            expected.append(BRANCH_COMMAND)
        self.assertEqual(run.commands, [command.format(base=base, data=run.data) for command in expected],
                         run.message())

    def assert_base_used(self, run: StepRun, commit: str, *, count: int = 2) -> None:
        """検査が書いた集計の行の基準版が `commit` で、手順もそのコミットを基準版として書いている。"""
        summaries = [line for line in run.stdout.splitlines() if line.startswith(("ArchCheck: ", "BranchCoverageCheck: "))]
        self.assertEqual(len(summaries), count, run.message())
        for line in summaries:
            self.assertTrue(line.endswith(f"（基準版 {commit[:12]}）"), run.message())
        self.assertIn(f"（{commit}）", next(line for line in run.stdout.splitlines() if "、基準版: " in line))

    def assert_clean(self, name: str, base: str, commit: str, report: str) -> StepRun:
        """2つの検査を `base` で実行して成功し、基準版が `commit` で、分岐カバレッジの報告が `report` である。"""
        run = self.run_of(name)
        self.assertEqual(run.code, 0, run.message())
        self.assertEqual(run.errors(), [], run.message())
        self.assert_commands(run, base)
        self.assert_base_used(run, run.commits[commit])
        self.assertIn("ArchCheck: 違反 0 件", run.stdout, run.message())
        self.assertIn(f"BranchCoverageCheck: {report}（基準版 ", run.stdout, run.message())
        return run

    def assert_failed(self, name: str, *errors: str, branch: bool) -> StepRun:
        """手順が失敗し、`::error::` の行が `errors` で始まるものだけで、`branch` のときだけ BranchCoverageCheck を実行する。"""
        run = self.run_of(name)
        self.assertEqual(run.code, 1, run.message())
        self.assertEqual(len(run.errors()), len(errors), run.message())
        for actual, expected in zip(run.errors(), errors):
            self.assertTrue(actual.startswith(expected), f"{expected!r} で始まりません\n{run.message()}")
        event, _, before = SCENARIOS[name]
        self.assert_commands(run, (before or run.commits["base"]) if event == "push" else "HEAD", branch=branch)
        return run

    def test_pull_request_compares_with_the_first_parent(self):
        """AC-01、AC-02、AC-03、AC-05: PR の基準版はマージコミットの1番目の親で、PR の側の変更だけを数える。

        2番目の親を基準にすると side の2件だけになる。2つの層の4つの試験ファイルのデータがすべて入って初めて5件通る。
        """
        run = self.assert_clean("pull_request", "HEAD^1", "side", "変えた行の分岐 通った 5 / 全体 6、割合 83.33%")
        self.assertEqual(len(set(run.commits.values())), 4)  # マージコミットは、どちらの親とも別のコミット

    def test_push_compares_with_the_commit_before_the_push(self):
        """AC-01、AC-02、AC-03、AC-06: push の基準版は push の前のコミットで、push したコミットの変更をすべて数える。

        直前のコミットを基準にすると side の2件が抜ける。割合が低くても、閾値を渡さないので成功する。
        """
        run = self.run_of("push")
        self.assert_clean("push", run.commits["base"], "base", "変えた行の分岐 通った 5 / 全体 8、割合 62.50%")

    def test_schedule_and_dispatch_compare_with_the_checked_out_commit(self):
        """AC-01、AC-02、AC-03: 定期と手動の基準版は、チェックアウトしたコミットである。"""
        for name in ("schedule", "workflow_dispatch"):
            with self.subTest(event=name):
                self.assert_clean(name, "HEAD", "HEAD", "純粋核のモジュールの変えた行に分岐がありません")

    def test_arch_violation_fails_after_running_branch_coverage(self):
        """AC-02、AC-04: ArchCheck の違反（終了コード1）で失敗し、BranchCoverageCheck も終わりまで実行する。"""
        for name in ("violation", "violation_on_schedule"):
            with self.subTest(scenario=name):
                run = self.assert_failed(name, "ArchCheck が終了コード 1 で終わりました", branch=True)
                self.assertIn("純粋核の違反: bitz.core", run.stdout)
                self.assertRegex(run.stdout, r"(?m)^BranchCoverageCheck: (変えた行の分岐|純粋核のモジュールの変えた行に)")

    def test_abnormal_exit_of_each_check_fails(self):
        """AC-02、AC-04: 一方の検査の異常（終了コード2）だけでも失敗する。"""
        run = self.assert_failed("arch_error", "ArchCheck が終了コード 2 で終わりました", branch=True)
        self.assertIn("BranchCoverageCheck: 変えた行の分岐", run.stdout, run.message())
        run = self.assert_failed("branch_error", "BranchCoverageCheck が終了コード 2 で終わりました", branch=True)
        self.assertIn("ArchCheck: 違反 0 件", run.stdout, run.message())

    def test_failures_of_both_checks_are_reported(self):
        """AC-02、AC-04: 2つの検査がどちらも0以外で終わると、両方を書いて失敗する。基準版を解決できない場合を含む。"""
        for name, code in {"both_checks_fail": 1, "unknown_base": 2}.items():
            with self.subTest(scenario=name):
                self.assert_failed(name, f"ArchCheck が終了コード {code} で終わりました",
                                   "BranchCoverageCheck が終了コード 2 で終わりました", branch=True)

    def test_failed_collection_fails_without_running_branch_coverage(self):
        """AC-07: データを採るコマンドの終了コードが0以外か、最後の行が OK で始まらなければ失敗し、検査を実行しない。

        `*_exit_code` は最後の行が OK のまま終了コード3で、`*_silent_exit` は報告なしに終了コード0で終わる。
        """
        skipped = "分岐カバレッジのデータを採れなかったので、BranchCoverageCheck を実行していません"
        for layer in ("core", "sdd"):
            collection = f"分岐カバレッジのデータの採取（bitz-{layer}）"
            with self.subTest(layer=layer, failure="終了コード"):
                self.assert_failed(f"{layer}_exit_code", f"{collection}が終了コード 3 で終わりました", skipped, branch=False)
            with self.subTest(layer=layer, failure="最後の行"):
                self.assert_failed(f"{layer}_silent_exit",
                                   f"{collection}で、UnitRunner の標準出力の最後の行が OK で始まりません", skipped, branch=False)

    def test_violation_and_failed_collection_are_both_reported(self):
        """AC-04、AC-07: ArchCheck の違反とデータを採る試験の失敗が重なると、両方を書いて失敗する。"""
        self.assert_failed(
            "violation_and_failing_test", "ArchCheck が終了コード 1 で終わりました",
            "分岐カバレッジのデータの採取（bitz-core）が終了コード 1 で終わりました",
            "分岐カバレッジのデータの採取（bitz-core）で、UnitRunner の標準出力の最後の行が OK で始まりません: FAILED",
            "分岐カバレッジのデータを採れなかったので", branch=False)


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
        self.assertIn(f"`{ARCH_COMMAND.format(base='<基準版>')}`", text)

    def test_agents_md_lists_the_same_branch_coverage_commands_as_ci(self):
        """AGENTS.md の表の分岐カバレッジのデータの採取と検査が、CI の検査の手順（REQ-013）と同じ形である。"""
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for command in COLLECT_COMMANDS.values():
            self.assertIn(f"{command.format(data='.venv/coverage/unit.coverage')}`", text)
        self.assertIn(f"`{BRANCH_COMMAND.format(base='<基準版>', data='<データのファイル>')}", text)


if __name__ == "__main__":
    unittest.main()
