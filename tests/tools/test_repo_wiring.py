"""CI と `.spec/bitz.yaml` の配線（REQ-007 の AC-12・AC-14、ADR-107）の試験。

`.github/workflows/ci.yml` と `.spec/bitz.yaml` を読み、UnitRunner の手順とコマンド、
および `.spec/` 配下のみの PR で軽量整合検査へ切り替える配線を確かめる。
CI の UnitRunner の手順、`unit` の集約手順、`spec-check` の検査手順は、
`run` のシェルを取り出して実際に `bash -e` で実行し、期待する終了コードと動作を確かめる。
Gate C の認定の手順（AC-13）は `tests/bitz-core/test_gate_c.py` で確かめる。

子のプロセス（bash、Git、UnitRunner）を起動するので、この試験は unit の層（`tests/unit/`）に置かない。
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
        """AC-12 / ADR-107: unit の層を実行するジョブが、通常経路の PR で確実に実行される条件を持つ。"""
        expected_conditions = {
            "core-unit": "needs.changes.outputs.run_full == 'true'",
            "sdd-unit": (
                "needs.changes.outputs.run_full == 'true' && "
                "(github.event_name == 'pull_request' || github.event_name == 'push')"
            ),
        }
        for directory, (job_name, _, _) in UNIT_LAYERS.items():
            with self.subTest(job=job_name):
                self.assertEqual(self.jobs[job_name].get("needs"), ["changes"])
                self.assertEqual(self.jobs[job_name].get("if"), expected_conditions[job_name])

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
        """分割した試験は `changes` のみに依存して独立に開始し、元のチェックで全ジョブを集約する。"""
        expected = {
            "unit": (["core-unit", "fixture-unit"], ["changes", "spec-check", "core-unit", "fixture-unit"]),
            "bitz-sdd": (
                ["sdd-unit", "sdd-acceptance", "sdd-acceptance-seed"],
                ["changes", "sdd-unit", "sdd-acceptance", "sdd-acceptance-seed"],
            ),
        }
        for check, (workers, aggregated) in expected.items():
            with self.subTest(check=check):
                self.assertCountEqual(self.jobs[check]["needs"], aggregated)
                for worker in workers:
                    self.assertEqual(self.jobs[worker].get("needs"), ["changes"])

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


def _step_by_name(job: dict, name: str) -> dict:
    matches = [step for step in job.get("steps", []) if step.get("name") == name]
    if len(matches) != 1:
        raise AssertionError(f"ステップ `{name}` が 1 件ではありません: {len(matches)}")
    return matches[0]


def _checkout_step(job: dict) -> dict:
    matches = [step for step in job.get("steps", []) if str(step.get("uses", "")).startswith("actions/checkout@")]
    if len(matches) != 1:
        raise AssertionError(f"`actions/checkout` ステップが 1 件ではありません: {len(matches)}")
    return matches[0]


class SpecOnlyFastPathWiringTests(unittest.TestCase):
    """ADR-107: `.spec/` 配下のみを変更する PR 向け軽量整合検査経路の配線試験。"""

    @classmethod
    def setUpClass(cls):
        cls.workflow = load_yaml(CI_WORKFLOW)
        cls.jobs = cls.workflow["jobs"]

    def test_pull_request_trigger_has_no_path_filters(self):
        """ワークフローレベルの `paths` / `paths-ignore` を使わない（必須チェック未報告を防ぐ）。"""
        on_section = self.workflow["on"]
        pr_config = on_section["pull_request"]
        if isinstance(pr_config, dict):
            self.assertNotIn("paths", pr_config)
            self.assertNotIn("paths-ignore", pr_config)

    def test_changes_job_wiring(self):
        """`changes` ジョブが先頭で全履歴チェックアウトし、4 つの出力を `ci_changes.py` から生成する。"""
        self.assertEqual(next(iter(self.jobs)), "changes")
        job = self.jobs["changes"]
        self.assertNotIn("needs", job)
        self.assertEqual(
            job["outputs"],
            {
                "spec_only": "${{ steps.changes.outputs.spec_only }}",
                "run_full": "${{ steps.changes.outputs.run_full }}",
                "base_sha": "${{ steps.changes.outputs.base_sha }}",
                "changed_count": "${{ steps.changes.outputs.changed_count }}",
            },
        )
        checkout = _checkout_step(job)
        checkout_with = checkout.get("with", {})
        self.assertEqual(checkout_with.get("fetch-depth"), 0)
        self.assertNotIn("ref", checkout_with)

        change_steps = [step for step in job["steps"] if step.get("id") == "changes"]
        self.assertEqual(len(change_steps), 1)
        step = change_steps[0]
        self.assertEqual(step.get("env"), {"EVENT_NAME": "${{ github.event_name }}"})
        self.assertEqual(
            step["run"].strip(),
            'python3 tests/tools/ci_changes.py --event "$EVENT_NAME" '
            '--github-output "$GITHUB_OUTPUT" --github-summary "$GITHUB_STEP_SUMMARY"',
        )

    def test_spec_check_job_wiring(self):
        """`spec-check` ジョブが `spec_only == 'true'` で実行され、全履歴チェックアウトと両検査を行う。"""
        job = self.jobs["spec-check"]
        self.assertEqual(job.get("name"), "仕様文書の軽量整合検査")
        self.assertEqual(job.get("needs"), ["changes"])
        self.assertEqual(job.get("if"), "needs.changes.outputs.spec_only == 'true'")
        checkout = _checkout_step(job)
        checkout_with = checkout.get("with", {})
        self.assertEqual(checkout_with.get("fetch-depth"), 0)
        self.assertNotIn("ref", checkout_with)

        step = _step_by_name(job, ".spec の整合検査（bitz check / bitz-sdd lint）")
        script = step["run"]
        self.assertIn('base_sha=$(git rev-parse --verify "HEAD^1^{commit}")', script)
        self.assertIn(
            'uv run --project plugins/bitz-core bitz check --full --base "$base_sha" --format json',
            script,
        )
        self.assertIn(
            'BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" '
            'uv run --project plugins/bitz-sdd bitz-sdd lint --base "$base_sha" --format json',
            script,
        )

    def test_skippable_jobs_and_certify_wiring(self):
        """スキップ対象ジョブは `changes` と `run_full == 'true'` に配線され、`certify` は独立を維持する。"""
        run_full_only = "needs.changes.outputs.run_full == 'true'"
        run_full_pr_or_push = (
            "needs.changes.outputs.run_full == 'true' && "
            "(github.event_name == 'pull_request' || github.event_name == 'push')"
        )
        for name in ("skill-eval-audit", "audit", "core-unit", "fixture-unit", "plan"):
            with self.subTest(job=name):
                self.assertEqual(self.jobs[name].get("needs"), ["changes"])
                self.assertEqual(self.jobs[name].get("if"), run_full_only)

        for name in ("sdd-unit", "sdd-acceptance", "sdd-acceptance-seed"):
            with self.subTest(job=name):
                self.assertEqual(self.jobs[name].get("needs"), ["changes"])
                self.assertEqual(self.jobs[name].get("if"), run_full_pr_or_push)

        self.assertCountEqual(
            self.jobs["bitz-sdd"].get("needs"),
            ["changes", "sdd-unit", "sdd-acceptance", "sdd-acceptance-seed"],
        )
        self.assertEqual(
            self.jobs["bitz-sdd"].get("if"),
            "always() && needs.changes.result == 'success' && " + run_full_pr_or_push,
        )

        self.assertEqual(self.jobs["conformance-shards"].get("needs"), "plan")
        self.assertCountEqual(
            self.jobs["conformance"].get("needs"),
            ["changes", "plan", "conformance-shards"],
        )
        self.assertEqual(
            self.jobs["conformance"].get("if"),
            "always() && needs.changes.result == 'success' && " + run_full_only,
        )

        self.assertNotIn("needs", self.jobs["certify"])
        self.assertEqual(self.jobs["certify"].get("if"), "github.event_name != 'pull_request'")

    def test_unit_aggregation_job_wiring_and_shell_behavior(self):
        """`unit` 集約ステップの配線とシェル実行を全経路・異常・矛盾ケースで検証する。"""
        job = self.jobs["unit"]
        self.assertEqual(job["name"], "Coreの単体試験")
        self.assertEqual(job.get("if"), "always()")
        self.assertCountEqual(job.get("needs"), ["changes", "spec-check", "core-unit", "fixture-unit"])

        step = _step_by_name(job, "全ジョブの成功を確認")
        self.assertEqual(
            step.get("env"),
            {
                "CHANGES_RESULT": "${{ needs.changes.result }}",
                "SPEC_ONLY": "${{ needs.changes.outputs.spec_only }}",
                "RUN_FULL": "${{ needs.changes.outputs.run_full }}",
                "SPEC_CHECK_RESULT": "${{ needs.spec-check.result }}",
                "CORE_UNIT_RESULT": "${{ needs.core-unit.result }}",
                "FIXTURE_UNIT_RESULT": "${{ needs.fixture-unit.result }}",
            },
        )
        script = step["run"]

        cases = [
            (
                "normal_success",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "false",
                    "RUN_FULL": "true",
                    "SPEC_CHECK_RESULT": "skipped",
                    "CORE_UNIT_RESULT": "success",
                    "FIXTURE_UNIT_RESULT": "success",
                },
                0,
            ),
            (
                "normal_core_unit_failure",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "false",
                    "RUN_FULL": "true",
                    "SPEC_CHECK_RESULT": "skipped",
                    "CORE_UNIT_RESULT": "failure",
                    "FIXTURE_UNIT_RESULT": "success",
                },
                1,
            ),
            (
                "normal_fixture_unit_failure",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "false",
                    "RUN_FULL": "true",
                    "SPEC_CHECK_RESULT": "skipped",
                    "CORE_UNIT_RESULT": "success",
                    "FIXTURE_UNIT_RESULT": "failure",
                },
                1,
            ),
            (
                "spec_only_success",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "true",
                    "RUN_FULL": "false",
                    "SPEC_CHECK_RESULT": "success",
                    "CORE_UNIT_RESULT": "skipped",
                    "FIXTURE_UNIT_RESULT": "skipped",
                },
                0,
            ),
            (
                "spec_only_spec_check_failure",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "true",
                    "RUN_FULL": "false",
                    "SPEC_CHECK_RESULT": "failure",
                    "CORE_UNIT_RESULT": "skipped",
                    "FIXTURE_UNIT_RESULT": "skipped",
                },
                1,
            ),
            (
                "spec_only_core_unit_not_skipped",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "true",
                    "RUN_FULL": "false",
                    "SPEC_CHECK_RESULT": "success",
                    "CORE_UNIT_RESULT": "success",
                    "FIXTURE_UNIT_RESULT": "skipped",
                },
                1,
            ),
            (
                "spec_only_fixture_unit_not_skipped",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "true",
                    "RUN_FULL": "false",
                    "SPEC_CHECK_RESULT": "success",
                    "CORE_UNIT_RESULT": "skipped",
                    "FIXTURE_UNIT_RESULT": "failure",
                },
                1,
            ),
            (
                "changes_failure",
                {
                    "CHANGES_RESULT": "failure",
                    "SPEC_ONLY": "",
                    "RUN_FULL": "",
                    "SPEC_CHECK_RESULT": "skipped",
                    "CORE_UNIT_RESULT": "skipped",
                    "FIXTURE_UNIT_RESULT": "skipped",
                },
                1,
            ),
            (
                "contradiction_both_true",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "true",
                    "RUN_FULL": "true",
                    "SPEC_CHECK_RESULT": "success",
                    "CORE_UNIT_RESULT": "skipped",
                    "FIXTURE_UNIT_RESULT": "skipped",
                },
                1,
            ),
            (
                "contradiction_both_false",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "false",
                    "RUN_FULL": "false",
                    "SPEC_CHECK_RESULT": "skipped",
                    "CORE_UNIT_RESULT": "success",
                    "FIXTURE_UNIT_RESULT": "success",
                },
                1,
            ),
            (
                "contradiction_empty_spec_only_with_run_full",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "",
                    "RUN_FULL": "true",
                    "SPEC_CHECK_RESULT": "skipped",
                    "CORE_UNIT_RESULT": "success",
                    "FIXTURE_UNIT_RESULT": "success",
                },
                1,
            ),
            (
                "normal_spec_check_not_skipped",
                {
                    "CHANGES_RESULT": "success",
                    "SPEC_ONLY": "false",
                    "RUN_FULL": "true",
                    "SPEC_CHECK_RESULT": "failure",
                    "CORE_UNIT_RESULT": "success",
                    "FIXTURE_UNIT_RESULT": "success",
                },
                1,
            ),
        ]

        with tempfile.TemporaryDirectory(prefix="bitz-unit-agg-") as temporary:
            script_file = Path(temporary) / "unit_agg.sh"
            script_file.write_text(script, encoding="utf-8")
            for case_name, env_vars, expected_code in cases:
                with self.subTest(case=case_name):
                    env = dict(os.environ)
                    env.update(env_vars)
                    completed = subprocess.run(
                        ["bash", "-e", str(script_file)],
                        cwd=ROOT,
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=CHILD_TIMEOUT,
                    )
                    if expected_code == 0:
                        self.assertEqual(completed.returncode, 0, completed.stderr)
                    else:
                        self.assertNotEqual(completed.returncode, 0, f"case={case_name} は失敗すべきです")

    def test_spec_check_shell_runs_both_checks_and_passes_head_parent(self):
        """`spec-check` のシェルが `HEAD^1` を基準版として渡し、片方失敗でも両方実行して失敗終了する。"""
        step = _step_by_name(self.jobs["spec-check"], ".spec の整合検査（bitz check / bitz-sdd lint）")
        script = step["run"]

        check_cmd = 'uv run --project plugins/bitz-core bitz check --full --base "$base_sha" --format json'
        lint_cmd = (
            'BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" '
            'uv run --project plugins/bitz-sdd bitz-sdd lint --base "$base_sha" --format json'
        )
        replaced = script.replace(check_cmd, '"$FAKE_CHECK" --base "$base_sha"')
        replaced = replaced.replace(
            lint_cmd,
            'BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" "$FAKE_LINT" --base "$base_sha"',
        )
        self.assertNotEqual(replaced, script)
        self.assertNotIn("uv run", replaced)

        with tempfile.TemporaryDirectory(prefix="bitz-spec-check-") as temporary:
            temp_path = Path(temporary)
            repo = temp_path / "repo"
            repo.mkdir()
            global_config = temp_path / "global.gitconfig"
            global_config.write_text("", encoding="utf-8")
            git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
            git_env.update(
                {
                    "GIT_CONFIG_GLOBAL": str(global_config),
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "Test User",
                    "GIT_AUTHOR_EMAIL": "test@example.com",
                    "GIT_COMMITTER_NAME": "Test User",
                    "GIT_COMMITTER_EMAIL": "test@example.com",
                }
            )

            def git(*args: str) -> str:
                res = subprocess.run(
                    ["git", *args],
                    cwd=repo,
                    env=git_env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                return res.stdout.strip()

            git("init", "-b", "main")
            (repo / ".spec").mkdir()
            (repo / ".spec/tasks.md").write_text("base\n", encoding="utf-8")
            git("add", ".spec/tasks.md")
            git("commit", "-m", "base")
            expected_base_sha = git("rev-parse", "HEAD")

            git("checkout", "-b", "pr")
            (repo / ".spec/tasks.md").write_text("pr\n", encoding="utf-8")
            git("add", ".spec/tasks.md")
            git("commit", "-m", "pr change")

            git("checkout", "main")
            git("merge", "--no-ff", "pr", "-m", "merge pr")

            fake_check = temp_path / "fake_check.sh"
            fake_check.write_text(
                "#!/usr/bin/env bash\n"
                'printf "check %s\\n" "$*" >> "$CALL_LOG"\n'
                'exit "$FAKE_CHECK_EXIT"\n',
                encoding="utf-8",
            )
            fake_check.chmod(0o755)

            fake_lint = temp_path / "fake_lint.sh"
            fake_lint.write_text(
                "#!/usr/bin/env bash\n"
                'printf "lint %s CORE=%s\\n" "$*" "$BITZ_SDD_CORE" >> "$CALL_LOG"\n'
                'exit "$FAKE_LINT_EXIT"\n',
                encoding="utf-8",
            )
            fake_lint.chmod(0o755)

            script_file = temp_path / "spec_check.sh"
            script_file.write_text(replaced, encoding="utf-8")

            matrix = [
                ("both_pass", 0, 0, 0),
                ("check_fail_lint_pass", 1, 0, 1),
                ("check_pass_lint_fail", 0, 1, 1),
                ("both_fail", 2, 3, 1),
            ]
            for name, check_exit, lint_exit, expected_exit in matrix:
                with self.subTest(case=name):
                    call_log = temp_path / f"calls-{name}.log"
                    env = dict(git_env)
                    env.update(
                        {
                            "FAKE_CHECK": str(fake_check),
                            "FAKE_LINT": str(fake_lint),
                            "FAKE_CHECK_EXIT": str(check_exit),
                            "FAKE_LINT_EXIT": str(lint_exit),
                            "CALL_LOG": str(call_log),
                        }
                    )
                    completed = subprocess.run(
                        ["bash", "-e", str(script_file)],
                        cwd=repo,
                        env=env,
                        capture_output=True,
                        text=True,
                        timeout=CHILD_TIMEOUT,
                    )
                    self.assertEqual(
                        completed.returncode,
                        expected_exit,
                        f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
                    )
                    lines = call_log.read_text(encoding="utf-8").splitlines()
                    self.assertEqual(
                        lines,
                        [
                            f"check --base {expected_base_sha}",
                            f"lint --base {expected_base_sha} CORE={repo}/plugins/bitz-core/.venv/bin/bitz",
                        ],
                    )
                    if expected_exit != 0:
                        self.assertIn(
                            f".spec の整合検査に失敗しました（bitz check={check_exit}, bitz-sdd lint={lint_exit}）",
                            completed.stdout,
                        )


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
