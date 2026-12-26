"""`bitz-sdd journal` の訂正理由分離の結合試験（integration 層。REQ-033 AC-01〜AC-05）。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

from bitz_sdd.schemas import Schemas

from sddtestlib import TempWorkspace, codes, lint_json, make_fake_core, run_cli
from test_schema_constants import modified_schemas

SCHEMAS = Schemas.load()


def _task_doc(task_id: str = "TASK-001", status: str = "open") -> str:
    return f"---\nid: {task_id}\ntitle: 作業 {task_id}\nstatus: {status}\n---\n\n# {task_id} 作業\n"


class JournalCorrectionReasonIntegration(unittest.TestCase):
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

    def test_ac01_correction_status_writes_correction_reason_in_table_order(self) -> None:
        """AC-01: --status 訂正（前後空白含む）+ --reason で 訂正の理由 が表の順に書き出され lint も通過する。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="done"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-12-12T09:00+09:00\n- 状態: 進行中\n- 行ったこと: 初回作業\n",
        )
        self.ws.commit_all("base")

        code, out, err = self._run_journal_add(
            [
                "TASK-001",
                "--summary",
                "訂正要約",
                "--next",
                "後続確認",
                "--resume",
                "再開メモ",
                "--reason",
                "誤記を直した\n2行目の補足",
                "--result",
                "再検証済み",
                "--did",
                "記録を訂正した",
                "--status",
                " 訂正 ",
                "--at",
                "2026-12-13T10:00+09:00",
                "--format",
                "json",
            ]
        )
        self.assertEqual(code, 0, out + err)
        result = json.loads(out)
        SCHEMAS.write_result_validator.validate(result)
        self.assertEqual(result["status"], "passed")

        text = (self.ws.root / ".spec/journal/TASK-001.md").read_text(encoding="utf-8")
        expected_entry = (
            "## 2026-12-13T10:00+09:00\n"
            "- 状態: 訂正\n"
            "- 行ったこと: 記録を訂正した\n"
            "- 検証と結果: 再検証済み\n"
            "- 訂正の理由: 誤記を直した\n"
            "  2行目の補足\n"
            "- 再開の条件: 再開メモ\n"
            "- 次に行うこと: 後続確認\n"
            "- 要約: 訂正要約\n"
        )
        self.assertTrue(text.endswith(expected_entry), text)

        lint_code, lint_res = lint_json(self.ws.root, self.fake)
        self.assertEqual((lint_code, lint_res["status"]), (0, "passed"))
        SCHEMAS.lint_validator.validate(lint_res)
        self.assertEqual(codes(lint_res), [])

    def test_ac01_multiline_code_block_and_invalid_values(self) -> None:
        """AC-01: 訂正の理由のコードブロック継続が通過し、空白のみ・制御文字は引数誤り（exit 4）になる。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open"))
        fenced_reason = "```text\nold -> new\n```"
        code, out, err = self._run_journal_add(
            [
                "TASK-001",
                "--status",
                "訂正",
                "--reason",
                fenced_reason,
                "--at",
                "2026-12-13T11:00+09:00",
                "--format",
                "json",
            ]
        )
        self.assertEqual(code, 0, out + err)
        SCHEMAS.write_result_validator.validate(json.loads(out))
        journal_text = (self.ws.root / ".spec/journal/TASK-001.md").read_text(encoding="utf-8")
        self.assertIn("- 訂正の理由:\n  ```text\n  old -> new\n  ```\n", journal_text)

        lint_code, lint_res = lint_json(self.ws.root, self.fake)
        self.assertEqual((lint_code, lint_res["status"]), (0, "passed"))
        SCHEMAS.lint_validator.validate(lint_res)

        for label, bad_reason in {
            "空白のみ": "   \t\n  ",
            "NUL 制御文字": "理由\x00文字",
            "DEL 制御文字": "理由\x7f文字",
            "行区切り文字 U+2028": "理由\u2028文字",
        }.items():
            with self.subTest(label=label):
                err_code, err_out, err_stderr = self._run_journal_add(
                    [
                        "TASK-001",
                        "--status",
                        "訂正",
                        "--reason",
                        bad_reason,
                        "--at",
                        "2026-12-13T12:00+09:00",
                        "--format",
                        "json",
                    ]
                )
                self.assertEqual(err_code, 4)
                self.assertEqual(err_out, "")
                self.assertIn("引数の誤り", err_stderr)

    def test_ac02_non_correction_statuses_write_stop_reason(self) -> None:
        """AC-02: 状態が 訂正 以外（進行中・停止・完了待ち）の --reason は従来どおり 止まった理由 で書き出す。"""
        for idx, (status, extra) in enumerate(
            (
                ("進行中", ["--did", "進めた"]),
                ("停止", ["--did", "調査した", "--resume", "仕様確定後"]),
                ("完了待ち", ["--did", "実装完了"]),
            ),
            start=1,
        ):
            with self.subTest(status=status):
                task_id = f"TASK-00{idx}"
                self.ws.write(f".spec/tasks/{task_id}.md", _task_doc(task_id, status="open"))
                code, out, err = self._run_journal_add(
                    [
                        task_id,
                        "--status",
                        status,
                        *extra,
                        "--reason",
                        f"{status}の理由",
                        "--at",
                        "2026-12-13T10:00+09:00",
                        "--format",
                        "json",
                    ]
                )
                self.assertEqual(code, 0, out + err)
                SCHEMAS.write_result_validator.validate(json.loads(out))
                written = (self.ws.root / f".spec/journal/{task_id}.md").read_text(encoding="utf-8")
                self.assertIn(f"- 止まった理由: {status}の理由\n", written)
                self.assertNotIn("- 訂正の理由:", written)

    def test_ac03_and_ac04_lint_accepts_correction_reason_and_backward_compat(self) -> None:
        """AC-03・AC-04: 訂正の理由（全角コロン・複数行・コードブロック・空値・他状態）と後方互換を許容する。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n"
            "## 2026-12-01T10:00+09:00\n"
            "- 状態: 訂正\n"
            "- 訂正の理由：全角コロンでの理由\n"
            "  2行目の継続\n\n"
            "## 2026-12-02T10:00+09:00\n"
            "- 状態: 訂正\n"
            "- 訂正の理由:\n"
            "  ```text\n"
            "  コードブロックの理由\n"
            "  ```\n\n"
            "## 2026-12-03T10:00+09:00\n"
            "- 状態: 訂正\n"
            "- 訂正の理由:\n"
            "- 訂正の理由: 2つ目の行は無視される\n\n"
            "## 2026-12-04T10:00+09:00\n"
            "- 状態: 進行中\n"
            "- 行ったこと: 進行中の記録へ手書きで記載\n"
            "- 訂正の理由: 任意のメモ\n\n"
            "## 2026-12-05T10:00+09:00\n"
            "- 状態: 訂正\n"
            "- 止まった理由: 後方互換の既存記録\n\n"
            "## 2026-12-06T10:00+09:00\n"
            "- 状態: 訂正\n",
        )
        lint_code, lint_res = lint_json(self.ws.root, self.fake)
        self.assertEqual((lint_code, lint_res["status"]), (0, "passed"))
        SCHEMAS.lint_validator.validate(lint_res)
        self.assertEqual(codes(lint_res), [])

    def test_ac04_stopped_with_only_correction_reason_triggers_journal_entry(self) -> None:
        """AC-04: 状態: 停止 で 止まった理由 の代わりに 訂正の理由 だけを書いた記録は JOURNAL-ENTRY 違反になる。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open"))
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n"
            "## 2026-12-01T10:00+09:00\n"
            "- 状態: 停止\n"
            "- 行ったこと: 確認した\n"
            "- 訂正の理由: 理由を誤った項目に書いた\n"
            "- 再開の条件: 仕様が確定したら\n",
        )
        lint_code, lint_res = lint_json(self.ws.root, self.fake)
        self.assertEqual((lint_code, lint_res["status"]), (1, "failed"))
        SCHEMAS.lint_validator.validate(lint_res)
        self.assertEqual(codes(lint_res), [("JOURNAL-ENTRY", ".spec/journal/TASK-001.md", 3)])

    def test_ac05_schema_rules_are_single_source_of_truth(self) -> None:
        """AC-05: journal-entry.schema.json の $defs/rules の定数変更に journal add が追従する。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open"))

        def change(documents: dict[str, dict[str, Any]]) -> None:
            entry = documents["journal-entry.schema.json"]
            entry["properties"]["改訂理由"] = {"$ref": "#/$defs/value"}
            rules = entry["$defs"]["rules"]["const"]
            rules["correctionReasonItem"] = "改訂理由"
            rules["itemLinePattern"] = "^- (状態|行ったこと|検証と結果|止まった理由|改訂理由|再開の条件|次に行うこと|要約)[:：][ \\t]?(.*)$"

        custom_schemas, directory = modified_schemas(change)
        self.schema_dirs.append(directory)

        code, out, err = self._run_journal_add(
            [
                "TASK-001",
                "--status",
                "訂正",
                "--reason",
                "スキーマ定数に追従する",
                "--at",
                "2026-12-13T10:00+09:00",
                "--format",
                "json",
            ],
            schemas=custom_schemas,
        )
        self.assertEqual(code, 0, out + err)
        custom_schemas.write_result_validator.validate(json.loads(out))
        written = (self.ws.root / ".spec/journal/TASK-001.md").read_text(encoding="utf-8")
        self.assertIn("- 改訂理由: スキーマ定数に追従する\n", written)
        self.assertNotIn("- 訂正の理由:", written)

    def test_ac05_hash_seed_independence_for_journal_add_and_lint(self) -> None:
        """AC-05: PYTHONHASHSEED の違いによらず journal add と lint が同一の出力を返す。"""
        add_outputs: list[bytes] = []
        written_files: list[bytes] = []
        lint_outputs: list[bytes] = []

        for seed in ("0", "1", "12345"):
            ws = TempWorkspace()
            try:
                fake = make_fake_core(ws.tmp)
                ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", status="open"))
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
                        "訂正",
                        "--did",
                        "訂正した",
                        "--result",
                        "確認済み",
                        "--reason",
                        "誤記修正",
                        "--resume",
                        "なし",
                        "--next",
                        "完了",
                        "--summary",
                        "要約",
                        "--at",
                        "2026-12-13T10:00+09:00",
                        "--format",
                        "json",
                    ],
                    cwd=ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(add_proc.returncode, 0, add_proc.stderr.decode())
                SCHEMAS.write_result_validator.validate(json.loads(add_proc.stdout.decode("utf-8")))
                add_outputs.append(add_proc.stdout)
                written_files.append((ws.root / ".spec/journal/TASK-001.md").read_bytes())

                lint_proc = subprocess.run(
                    [sys.executable, "-m", "bitz_sdd", "lint", "--format", "json"],
                    cwd=ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(lint_proc.returncode, 0, lint_proc.stderr.decode())
                SCHEMAS.lint_validator.validate(json.loads(lint_proc.stdout.decode("utf-8")))
                lint_outputs.append(lint_proc.stdout)
            finally:
                ws.cleanup()

        self.assertEqual(len(set(add_outputs)), 1)
        self.assertEqual(len(set(written_files)), 1)
        self.assertEqual(len(set(lint_outputs)), 1)


if __name__ == "__main__":
    unittest.main()
