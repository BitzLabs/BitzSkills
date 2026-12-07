"""`bitz-sdd` の入口（spec/01_共通契約.md §3）。"""

from __future__ import annotations

import json
import os
import re
import sys
import traceback
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, TextIO

from bitz_sdd import __version__
from bitz_sdd.schemas import Schemas, default_schemas

EXIT_ARGUMENT_ERROR = 4
EXIT_EXECUTION_ERROR = 3
FORMATS = ("json", "text")
DAYS_RE = re.compile(r"[1-9][0-9]{0,8}")  # 01 §3 の ^[1-9][0-9]{0,8}$（全体に一致させる）

# コマンドごとのオプション（値を取るか）
OPTIONS: dict[str, dict[str, bool]] = {
    "lint": {"--workspace": True, "--base": True, "--format": True},
    "report": {
        "--stale": False,
        "--overdue": False,
        "--workspace": True,
        "--note-days": True,
        "--task-days": True,
        "--now": False,
        "--format": True,
    },
}

USAGE = """\
使い方:
  bitz-sdd lint [--workspace <パス>] [--base <リビジョン>] [--format json|text]
  bitz-sdd report --stale [--workspace <パス>] [--note-days <日数>] [--task-days <日数>] [--now] [--format json|text]
  bitz-sdd report --overdue [--workspace <パス>] [--now] [--format json|text]
  bitz-sdd --version
  bitz-sdd --help

コマンド:
  lint            SDD の拡張の文書（note、JOURNAL、spike、MS、PLAN）と、ADR の承認の前の確認、TASK のリスクの帯、
                  ADR と TASK の大きさを検査する
  report --stale  open のまま長く進んでいない note と TASK の一覧を出す（lint の外。終了コードを非0にしない）
  report --overdue 目標の時期を過ぎても終わっていない MS の一覧を出す（lint の外。終了コードを非0にしない）

オプション:
  --workspace <パス>    ワークスペースを探し始めるパス（既定は現在のディレクトリ）
  --base <リビジョン>   基準版（既定は HEAD）
  --note-days <日数>    report --stale の note の閾値（1〜999999999）
  --task-days <日数>    report --stale の TASK の閾値（1〜999999999）
  --now                 report の基準の時点を、HEAD のコミットの日時ではなく実行した時点にする
  --format json|text    結果の形（既定は text）

終了コード: 0 通過、1 error の診断がある、3 実行の誤り、4 引数の誤り
環境変数 BITZ_SDD_CORE: Core の実行体（空白で区切った argv。既定は PATH の bitz）
"""


class ArgumentError(Exception):
    pass


@dataclass
class Arguments:
    command: str
    options: dict[str, Any] = field(default_factory=dict)

    @property
    def format(self) -> str:
        return self.options.get("--format", "text")


def parse_arguments(argv: Sequence[str]) -> Arguments:
    """引数を解釈する。誤りは ArgumentError（ワークスペースの決定より先に判定する。01 §3）。"""
    if not argv:
        raise ArgumentError("コマンドを指定していない")
    if list(argv) == ["--version"]:
        return Arguments(command="--version")
    if list(argv) == ["--help"]:
        return Arguments(command="--help")
    command = argv[0]
    if command not in OPTIONS:
        raise ArgumentError(f"未知のコマンド: {command}")
    allowed = OPTIONS[command]
    options: dict[str, Any] = {}
    index = 1
    while index < len(argv):
        token = argv[index]
        if token not in allowed:
            raise ArgumentError(f"{command} の未知のオプションか引数: {token}")
        if token in options:
            raise ArgumentError(f"同じオプションを2回以上指定した: {token}")
        if allowed[token]:
            if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
                raise ArgumentError(f"オプションの値がない: {token}")
            options[token] = argv[index + 1]
            index += 2
        else:
            options[token] = True
            index += 1
    if "--format" in options and options["--format"] not in FORMATS:
        raise ArgumentError(f"--format の値は json か text である: {options['--format']}")
    if command == "report":
        if ("--stale" in options) == ("--overdue" in options):
            raise ArgumentError("report には --stale か --overdue のどちらか1つが要る")
        if "--overdue" in options:
            for name in ("--note-days", "--task-days"):
                if name in options:
                    raise ArgumentError(f"report --overdue に {name} は指定できない")
        for name in ("--note-days", "--task-days"):
            if name in options and not DAYS_RE.fullmatch(options[name]):
                raise ArgumentError(f"{name} の値は 1〜999999999 の整数（先頭に0を付けない）である: {options[name]}")
    return Arguments(command=command, options=options)


def _write(stream: TextIO, text: str) -> None:
    buffer = getattr(stream, "buffer", None)
    if buffer is not None:
        buffer.write(text.encode("utf-8", "backslashreplace"))
        buffer.flush()
    else:
        stream.write(text)
        stream.flush()


def _json(result: dict[str, Any]) -> str:
    return json.dumps(result, ensure_ascii=False, indent=2) + "\n"


def _diagnostic_lines(result: dict[str, Any]) -> list[str]:
    lines = []
    for item in result["diagnostics"]:
        where = item["path"] if item["path"] is not None else "(パスなし)"
        if item["line"] is not None:
            where = f"{where}:{item['line']}"
        lines.append(f"  {item['severity']} {item['code']} {where}: {item['message']}")
    return lines


def lint_text(result: dict[str, Any]) -> str:
    counts = {severity: 0 for severity in ("error", "warning", "info")}
    for item in result["diagnostics"]:
        counts[item["severity"]] += 1
    lines = [f"bitz-sdd lint: {result['status']}"]
    lines += _diagnostic_lines(result)
    lines.append(f"診断: error {counts['error']} 件、warning {counts['warning']} 件、info {counts['info']} 件")
    return "\n".join(lines) + "\n"


def report_text(result: dict[str, Any]) -> str:
    lines = [f"bitz-sdd report --stale: {result['status']}"]
    if result["reference"] is not None:
        lines.append(f"基準の時点: {result['reference']['at']}（{result['reference']['kind']}）")
    if result["noteDays"] is not None:
        lines.append(f"閾値: note {result['noteDays']} 日、TASK {result['taskDays']} 日")
    if result["items"]:
        lines.append("open のまま長く進んでいない note と TASK:")
        for item in result["items"]:
            journal = f"、JOURNAL の最後の記録 {item['lastJournalAt']}" if item["lastJournalAt"] is not None else ""
            lines.append(f"  {item['days']} 日 {item['id']} {item['path']}（最後の変更 {item['lastChangedAt']}{journal}）")
    elif result["status"] == "passed":
        lines.append("閾値を超えて放置した note と TASK はない")
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def overdue_text(result: dict[str, Any]) -> str:
    lines = [f"bitz-sdd report --overdue: {result['status']}"]
    if result["reference"] is not None:
        lines.append(f"基準の時点: {result['reference']['at']}（{result['reference']['kind']}）")
    if result["items"]:
        lines.append("目標の時期を過ぎても終わっていない MS:")
        for item in result["items"]:
            lines.append(
                f"  {item['daysOverdue']} 日超過 {item['id']} {item['path']}（{item['status']}、目標 {item['target']}、期間の終わり {item['periodEnd']}）"
            )
    elif result["status"] == "passed":
        lines.append("目標の時期を過ぎた MS はない")
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def run(
    argv: Sequence[str],
    *,
    cwd: Path | None = None,
    environment: Mapping[str, str] | None = None,
    schemas: Schemas | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    out = stdout if stdout is not None else sys.stdout
    err = stderr if stderr is not None else sys.stderr
    try:
        arguments = parse_arguments(argv)
    except ArgumentError as error:
        _write(err, f"bitz-sdd: 引数の誤り: {error}\n{USAGE}")
        return EXIT_ARGUMENT_ERROR
    if arguments.command == "--version":
        _write(out, f"bitz-sdd {__version__}\n")
        return 0
    if arguments.command == "--help":
        _write(out, USAGE)
        return 0

    base_directory = cwd if cwd is not None else Path(os.getcwd())
    workspace_option = arguments.options.get("--workspace")
    start = base_directory / workspace_option if workspace_option is not None else base_directory
    env = environment if environment is not None else os.environ
    try:
        loaded = schemas if schemas is not None else default_schemas()
        if arguments.command == "lint":
            from bitz_sdd.lint import run_lint

            outcome = run_lint(start, arguments.options.get("--base"), loaded, env)
            text = _json(outcome.result) if arguments.format == "json" else lint_text(outcome.result)
        elif "--overdue" in arguments.options:
            from bitz_sdd.overdue import run_overdue

            outcome = run_overdue(start, bool(arguments.options.get("--now")), loaded)
            text = _json(outcome.result) if arguments.format == "json" else overdue_text(outcome.result)
        else:
            from bitz_sdd.report import run_report

            note_days = arguments.options.get("--note-days")
            task_days = arguments.options.get("--task-days")
            outcome = run_report(
                start,
                int(note_days) if note_days is not None else None,
                bool(arguments.options.get("--now")),
                loaded,
                task_days_option=int(task_days) if task_days is not None else None,
            )
            text = _json(outcome.result) if arguments.format == "json" else report_text(outcome.result)
    except Exception:  # 想定しない失敗は実行の誤りとする
        _write(err, "bitz-sdd: 実行の誤り:\n" + traceback.format_exc())
        return EXIT_EXECUTION_ERROR
    _write(out, text)
    return outcome.exit_code


def main(argv: Sequence[str] | None = None) -> int:
    return run(sys.argv[1:] if argv is None else argv)
