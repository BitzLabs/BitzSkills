"""`bitz-sdd journal` の状態「再確認」の結合試験（integration 層。REQ-043 AC-01〜AC-05）。"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

from bitz_sdd import cli
from bitz_sdd.schemas import Schemas

from sddtestlib import TempWorkspace, codes, lint_json, make_fake_core, run_cli
from test_schema_constants import modified_schemas

SCHEMAS = Schemas.load()


def _task_doc(task_id: str = "TASK-001", status: str = "open", *, plan: str | None = None, phase: str | None = None) -> str:
    extra = ""
    if plan is not None:
        extra += f"x-plan: {plan}\n"
    if phase is not None:
        extra += f"x-phase: {phase}\n"
    if plan is not None and status == "open":
        extra += "x-risk: Q1\n"
    return f"---\nid: {task_id}\ntitle: 作業 {task_id}\nstatus: {status}\n{extra}---\n\n# {task_id} 作業\n"


def _plan_doc(plan_id: str = "PLAN-001") -> str:
    return (
        f"---\nid: {plan_id}\ntitle: 計画 {plan_id}\nstatus: active\n"
        "phases:\n"
        "  - id: P1\n"
        "    title: 第1段階\n"
        "    exit:\n"
        "      - lint: clean\n"
        f"---\n\n# {plan_id} 計画 {plan_id}\n"
    )


class JournalReverifyIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.fake = make_fake_core(self.ws.tmp)
        self.schema_dirs: list[Path] = []

    def tearDown(self) -> None:
        self.ws.cleanup()
        for directory in self.schema_dirs:
            shutil.rmtree(directory, ignore_errors=True)

    def _run_journal_add(self, args: list[str], schemas: Schemas | None = None) -> tuple[int, str, str]:
        return run_cli(["journal", "add", *args], self.ws.root, self.fake, schemas)

    def test_ac01_done_and_cancelled_tasks_allow_reverify_append(self) -> None:
        """AC-01: done / cancelled の完了済み TASK に対して --status 再確認 --did <文> の追記を許可する。"""
        for idx, task_status in enumerate(("done", "cancelled"), start=1):
            with self.subTest(task_status=task_status):
                ws = TempWorkspace()
                try:
                    fake = make_fake_core(ws.tmp)
                    task_id = f"TASK-00{idx}"
                    ws.git("init", "-q")
                    ws.write(f".spec/tasks/{task_id}.md", _task_doc(task_id, status=task_status))
                    ws.write(
                        f".spec/journal/{task_id}.md",
                        f"# {task_id} 経過の記録\n\n## 2026-12-20T09:00+09:00\n- 状態: 進行中\n- 行ったこと: 初回実装\n",
                    )
                    ws.commit_all("base")

                    code, out, err = run_cli(
                        [
                            "journal",
                            "add",
                            task_id,
                            "--status",
                            " 再確認 ",
                            "--did",
                            "完了後の品質証拠を再確認した",
                            "--result",
                            "問題なし",
                            "--at",
                            "2026-12-30T10:00+09:00",
                            "--format",
                            "json",
                        ],
                        ws.root,
                        fake,
                    )
                    self.assertEqual(code, 0, out + err)
                    result = json.loads(out)
                    SCHEMAS.write_result_validator.validate(result)
                    self.assertEqual(result["status"], "passed")
                    self.assertEqual(result["written"], [{"path": f".spec/journal/{task_id}.md", "change": "appended"}])

                    text = (ws.root / f".spec/journal/{task_id}.md").read_text(encoding="utf-8")
                    expected_tail = (
                        "## 2026-12-30T10:00+09:00\n"
                        "- 状態: 再確認\n"
                        "- 行ったこと: 完了後の品質証拠を再確認した\n"
                        "- 検証と結果: 問題なし\n"
                    )
                    self.assertTrue(text.endswith(expected_tail), text)
                finally:
                    ws.cleanup()

    def test_ac01_missing_did_is_rejected_with_exit_4(self) -> None:
        """AC-01: --status 再確認 で --did が欠けている場合は引数の誤り（終了コード 4）で拒否する。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="done"))
        code, out, err = self._run_journal_add(
            [
                "TASK-001",
                "--status",
                "再確認",
                "--result",
                "結果のみ",
                "--at",
                "2026-12-30T10:00+09:00",
                "--format",
                "json",
            ]
        )
        self.assertEqual(code, 4)
        self.assertEqual(out, "")
        self.assertIn("引数の誤り", err)
        self.assertFalse((self.ws.root / ".spec/journal/TASK-001.md").exists())

    def test_ac02_lint_journal_closed_allows_correction_and_reverify_and_flags_others(self) -> None:
        """AC-02: 基準版で done / cancelled の TASK の JOURNAL で 訂正・再確認 は通過し、他状態は JOURNAL-CLOSED になる。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="done"))
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", status="cancelled"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-12-20T09:00+09:00\n- 状態: 進行中\n- 行ったこと: 初回\n",
        )
        self.ws.write(
            ".spec/journal/TASK-002.md",
            "# TASK-002 経過の記録\n\n## 2026-12-20T09:00+09:00\n- 状態: 進行中\n- 行ったこと: 初回\n",
        )
        self.ws.commit_all("base")

        # TASK-001（done）: 訂正と再確認のみ追記 -> JOURNAL-CLOSED なし
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n"
            "## 2026-12-20T09:00+09:00\n"
            "- 状態: 進行中\n"
            "- 行ったこと: 初回\n\n"
            "## 2026-12-21T09:00+09:00\n"
            "- 状態: 訂正\n"
            "- 訂正の理由: 誤記を直した\n\n"
            "## 2026-12-22T09:00+09:00\n"
            "- 状態: 再確認\n"
            "- 行ったこと: 完了後に証拠を再確認した\n",
        )
        # TASK-002（cancelled）: 再確認（許可）+ 進行中・停止・完了待ち（すべて JOURNAL-CLOSED）
        self.ws.write(
            ".spec/journal/TASK-002.md",
            "# TASK-002 経過の記録\n\n"
            "## 2026-12-20T09:00+09:00\n"
            "- 状態: 進行中\n"
            "- 行ったこと: 初回\n\n"
            "## 2026-12-21T09:00+09:00\n"
            "- 状態: 再確認\n"
            "- 行ったこと: 取りやめ後の影響を再確認した\n\n"
            "## 2026-12-22T09:00+09:00\n"
            "- 状態: 進行中\n"
            "- 行ったこと: 進行中を誤って追記\n\n"
            "## 2026-12-23T09:00+09:00\n"
            "- 状態: 停止\n"
            "- 行ったこと: 停止を誤って追記\n"
            "- 止まった理由: 理由\n"
            "- 再開の条件: 条件\n\n"
            "## 2026-12-24T09:00+09:00\n"
            "- 状態: 完了待ち\n"
            "- 行ったこと: 完了待ちを誤って追記\n",
        )

        lint_code, lint_res = lint_json(self.ws.root, self.fake)
        self.assertEqual((lint_code, lint_res["status"]), (1, "failed"))
        SCHEMAS.lint_validator.validate(lint_res)
        self.assertEqual(
            codes(lint_res),
            [
                ("JOURNAL-CLOSED", ".spec/journal/TASK-002.md", 11),
                ("JOURNAL-CLOSED", ".spec/journal/TASK-002.md", 15),
                ("JOURNAL-CLOSED", ".spec/journal/TASK-002.md", 21),
            ],
        )

    def test_ac03_reverify_with_reason_keeps_stop_reason_item(self) -> None:
        """AC-03: --status 再確認 と --reason を指定した場合、訂正の理由 ではなく 止まった理由 を書き出す。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="done"))
        self.ws.commit_all("base")

        code, out, err = self._run_journal_add(
            [
                "TASK-001",
                "--status",
                "再確認",
                "--did",
                "依存更新後の再確認を実施した",
                "--reason",
                "一時的に確認を保留した背景",
                "--at",
                "2026-12-30T10:00+09:00",
                "--format",
                "json",
            ]
        )
        self.assertEqual(code, 0, out + err)
        SCHEMAS.write_result_validator.validate(json.loads(out))
        text = (self.ws.root / ".spec/journal/TASK-001.md").read_text(encoding="utf-8")
        self.assertIn("- 状態: 再確認\n", text)
        self.assertIn("- 行ったこと: 依存更新後の再確認を実施した\n", text)
        self.assertIn("- 止まった理由: 一時的に確認を保留した背景\n", text)
        self.assertNotIn("- 訂正の理由:", text)

        lint_code, lint_res = lint_json(self.ws.root, self.fake)
        self.assertEqual((lint_code, lint_res["status"]), (0, "passed"))
        self.assertEqual(codes(lint_res), [])

    def test_ac04_plan_status_displays_open_task_with_last_reverify_as_not_started(self) -> None:
        """AC-04: open TASK の最後の状態を持つ記録が 再確認 のとき plan status の display は 未着手 になる。"""
        self.ws.write(".spec/plans/PLAN-001.md", _plan_doc("PLAN-001"))
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open", plan="PLAN-001", phase="P1"))
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", status="open", plan="PLAN-001", phase="P1"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n"
            "## 2026-12-20T09:00+09:00\n"
            "- 状態: 進行中\n"
            "- 行ったこと: 作業した\n\n"
            "## 2026-12-21T09:00+09:00\n"
            "- 状態: 再確認\n"
            "- 行ったこと: 前提を再確認した\n",
        )
        self.ws.write(
            ".spec/journal/TASK-002.md",
            "# TASK-002 経過の記録\n\n"
            "## 2026-12-20T09:00+09:00\n"
            "- 状態: 再確認\n"
            "- 行ったこと: 事前確認\n\n"
            "## 2026-12-21T09:00+09:00\n"
            "- 状態: 進行中\n"
            "- 行ったこと: 実装中\n",
        )

        code, out, err = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.fake)
        self.assertEqual(code, 0, out + err)
        result = json.loads(out)
        SCHEMAS.plan_status_validator.validate(result)
        displays = {row["id"]: row["display"] for row in result["phases"][0]["tasks"]}
        self.assertEqual(displays, {"TASK-001": "未着手", "TASK-002": "進行中"})

    def test_ac05_plan_status_follows_schema_closed_allowed_statuses(self) -> None:
        """AC-05: closedAllowedStatuses の変更に plan status の open TASK display も追従する。"""
        self.ws.write(".spec/plans/PLAN-001.md", _plan_doc("PLAN-001"))
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open", plan="PLAN-001", phase="P1"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-12-21T09:00+09:00\n- 状態: 再確認\n- 行ったこと: 再確認した\n",
        )

        def only_correction(documents: dict[str, dict[str, Any]]) -> None:
            documents["journal-entry.schema.json"]["$defs"]["rules"]["const"]["closedAllowedStatuses"] = ["訂正"]

        restricted, directory = modified_schemas(only_correction)
        self.schema_dirs.append(directory)

        code, out, err = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.fake, restricted)
        self.assertEqual(code, 0, out + err)
        result = json.loads(out)
        self.assertEqual(result["phases"][0]["tasks"][0]["display"], "再確認")

    def test_ac05_help_lists_reverify_status(self) -> None:
        """--help の journal add の --status 説明に 再確認 が含まれる。"""
        out = io.StringIO()
        self.assertEqual(cli.run(["--help"], stdout=out, stderr=io.StringIO()), 0)
        self.assertIn("進行中、停止、完了待ち、訂正、再確認", out.getvalue())

    def test_ac05_hash_seed_independence(self) -> None:
        """AC-05: PYTHONHASHSEED の違いによらず journal add・lint・plan status が同一 JSON を返す。"""
        add_outputs: list[bytes] = []
        lint_outputs: list[bytes] = []
        plan_outputs: list[bytes] = []

        for seed in ("0", "1", "12345"):
            ws = TempWorkspace()
            try:
                fake = make_fake_core(ws.tmp)
                ws.git("init", "-q")
                ws.write(".spec/plans/PLAN-001.md", _plan_doc("PLAN-001"))
                ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="done", plan="PLAN-001", phase="P1"))
                ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", status="open", plan="PLAN-001", phase="P1"))
                ws.write(
                    ".spec/journal/TASK-002.md",
                    "# TASK-002 経過の記録\n\n## 2026-12-20T09:00+09:00\n- 状態: 再確認\n- 行ったこと: 前提を再確認\n",
                )
                ws.commit_all("base")

                env = dict(os.environ)
                env.update({"PYTHONHASHSEED": seed, "BITZ_SDD_CORE": fake, "GIT_CEILING_DIRECTORIES": str(ws.tmp)})

                add_proc = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "bitz_sdd",
                        "journal",
                        "add",
                        "TASK-001",
                        "--status",
                        "再確認",
                        "--did",
                        "証拠を再確認した",
                        "--reason",
                        "確認の背景",
                        "--at",
                        "2026-12-30T10:00+09:00",
                        "--format",
                        "json",
                    ],
                    cwd=ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(add_proc.returncode, 0, add_proc.stderr.decode())
                add_outputs.append(add_proc.stdout)

                lint_proc = subprocess.run(
                    [sys.executable, "-m", "bitz_sdd", "lint", "--format", "json"],
                    cwd=ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(lint_proc.returncode, 0, lint_proc.stderr.decode())
                lint_outputs.append(lint_proc.stdout)

                plan_proc = subprocess.run(
                    [sys.executable, "-m", "bitz_sdd", "plan", "status", "PLAN-001", "--format", "json"],
                    cwd=ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(plan_proc.returncode, 0, plan_proc.stderr.decode())
                plan_outputs.append(plan_proc.stdout)
            finally:
                ws.cleanup()

        self.assertEqual(len(set(add_outputs)), 1)
        self.assertEqual(len(set(lint_outputs)), 1)
        self.assertEqual(len(set(plan_outputs)), 1)


if __name__ == "__main__":
    unittest.main()
