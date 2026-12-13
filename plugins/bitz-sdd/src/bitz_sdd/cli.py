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

from bitz_sdd import __version__, timepoint, write_values
from bitz_sdd.schemas import Schemas, default_schemas
from bitz_sdd.writer import CREATED

EXIT_ARGUMENT_ERROR = 4
EXIT_EXECUTION_ERROR = 3
FORMATS = ("json", "text")
DAYS_RE = re.compile(r"[1-9][0-9]{0,8}")  # 01 §3 の ^[1-9][0-9]{0,8}$（全体に一致させる）

# オプションの取る値の種類
FLAG = "flag"  # 値を取らない
VALUE = "value"  # 値を取る。`--` で始まる値は、値の欠けとする
TEXT = "text"  # 自由な文。`--` で始まっていても、次の引数をそのまま値とする

# 書くコマンドの、自由な文を取るオプションと、2回以上指定できるオプション（09_write_commands §2）
TITLE, PHASE, SINGLE_PHASE, SERVES = "--title", "--phase", "--single-phase", "--serves"
REPEATABLE = (PHASE, SERVES)

# コマンドごとのオプション（値を取るか）。書くコマンドは _write_options で決める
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
    "plan": {"--workspace": True, "--base": True, "--format": True},
}
PLAN_COMMANDS = ("status", "next")
RECORD_VERIFY = ("record", "verify")
JOURNAL_ADD = ("journal", "add")
PLAN_NEW = ("plan", "new")
WRITE_COMMANDS = (RECORD_VERIFY, JOURNAL_ADD, PLAN_NEW)

USAGE = """\
使い方:
  bitz-sdd lint [--workspace <パス>] [--base <リビジョン>] [--format json|text]
  bitz-sdd report --stale [--workspace <パス>] [--note-days <日数>] [--task-days <日数>] [--now] [--format json|text]
  bitz-sdd report --overdue [--workspace <パス>] [--now] [--format json|text]
  bitz-sdd plan status <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
  bitz-sdd plan next <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
  bitz-sdd record verify <TASK-ID>... [--workspace <パス>] [--timeout <秒>] [--format json|text]
  bitz-sdd journal add <TASK-ID> --status <状態> [--did <文>] [--result <文>] [--reason <文>] [--resume <文>]
                       [--next <文>] [--summary <文>] [--at <日時>] [--workspace <パス>] [--format json|text]
  bitz-sdd plan new --title <題> (--single-phase | --phase <題>...) [--serves <MS-ID>]... [--workspace <パス>] [--format json|text]
  bitz-sdd --version
  bitz-sdd --help

コマンド:
  lint            SDD の拡張の文書（note、JOURNAL、spike、MS、PLAN）と、ADR の承認の前の確認、TASK のリスクの帯、
                  PLAN の通過の後の回帰と検査の変更、ADR と TASK の大きさを検査する
  report --stale  open のまま長く進んでいない note と TASK の一覧を出す（lint の外。終了コードを非0にしない）
  report --overdue 目標の時期を過ぎても終わっていない MS の一覧を出す（lint の外。終了コードを非0にしない）
  plan status     PLAN の段階ごとに、通過の条件を評価して表示する（verify は実行せず、記録を読む。終了コードを非0にしない）
  plan next       PLAN の今の段階の、着手できる TASK を出す
  record verify   TASK ごとに Core の verify を実行し、結果を verify の記録として .spec/extensions/bitz-sdd/ に書く
                  （作業ツリーに変更があれば実行しない。記録はコミットする）
  journal add     TASK の経過の記録（JOURNAL）を1件、.spec/journal/<TASK-ID>.md の末尾へ書く
  plan new        PLAN のひな形を、次の番号で .spec/plans/ に書く

オプション:
  --workspace <パス>    ワークスペースを探し始めるパス（既定は現在のディレクトリ）
  --base <リビジョン>   基準版（既定は HEAD）
  --note-days <日数>    report --stale の note の閾値（1〜999999999）
  --task-days <日数>    report --stale の TASK の閾値（1〜999999999）
  --now                 report の基準の時点を、HEAD のコミットの日時ではなく実行した時点にする
  --timeout <秒>        record verify で Core の verify に渡す制限時間（1〜3600）
  --format json|text    結果の形（既定は text）

journal add のオプション（値は、-- で始まっていてもそのまま値とする。--status と --at を除く）:
  --status <状態>       状態（進行中、停止、完了待ち、訂正）。必須
  --did <文>            行ったこと（訂正のほかは必須）
  --result <文>         検証と結果
  --reason <文>         止まった理由（停止なら必須）
  --resume <文>         再開の条件（停止なら必須）
  --next <文>           次に行うこと
  --summary <文>        要約
  --at <日時>           記録の日時（YYYY-MM-DDTHH:MM[:SS](Z|±HH:MM)。既定は実行した時点）

plan new のオプション（--title と --phase の値は、-- で始まっていてもそのまま値とする）:
  --title <題>          PLAN の題。必須
  --single-phase        段階を1つだけにする
  --phase <題>          段階の題（段階の数だけ指定する。--single-phase と一緒に使えない）
  --serves <MS-ID>      仕える MS（2つ以上指定できる）

終了コード: 0 通過（書くコマンドでは、書いた）、1 error の診断がある（record verify では、失敗の記録を書いた）、
            3 実行の誤り（書くコマンドでは、書いていない）、4 引数の誤り
環境変数 BITZ_SDD_CORE: Core の実行体（空白で区切った argv。既定は PATH の bitz）
"""


class ArgumentError(Exception):
    pass


@dataclass
class Arguments:
    command: str
    options: dict[str, Any] = field(default_factory=dict)
    plan_command: str | None = None  # plan の status か next
    plan_id: str | None = None
    write_command: tuple[str, str] | None = None  # 書くコマンド（WRITE_COMMANDS のどれか）
    task_ids: list[str] = field(default_factory=list)
    items: dict[str, str] = field(default_factory=dict)  # journal add の項目の名前と、整えた値
    title: str = ""  # plan new の題
    phases: list[str] = field(default_factory=list)  # plan new の段階の題（--single-phase なら空）
    serves: list[str] = field(default_factory=list)

    @property
    def format(self) -> str:
        return self.options.get("--format", "text")


def _write_options(command: tuple[str, str], schemas: Schemas) -> dict[str, str]:
    """書くコマンドのオプションと、取る値の種類（09_write_commands §2）。"""
    options = {"--workspace": VALUE, "--format": VALUE}
    if command == RECORD_VERIFY:
        return {**options, "--timeout": VALUE}
    if command == PLAN_NEW:
        return {**options, TITLE: TEXT, PHASE: TEXT, SINGLE_PHASE: FLAG, SERVES: VALUE}
    items = {option: VALUE if name == schemas.journal_status_item else TEXT for option, name in schemas.journal_options}
    return {**options, **items, "--at": VALUE}


def _parse_write(command: tuple[str, str], argv: Sequence[str], schemas: Schemas) -> Arguments:
    """書くコマンドの引数（コマンドの2語の後）を解釈する。"""
    label = " ".join(command)
    allowed = _write_options(command, schemas)
    options: dict[str, Any] = {}
    positions: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        index += 1
        if not token.startswith("-"):
            positions.append(token)
            continue
        kind = allowed.get(token)
        if kind is None:
            raise ArgumentError(f"{label} の未知のオプション: {token}")
        if token in options and token not in REPEATABLE:
            raise ArgumentError(f"同じオプションを2回以上指定した: {token}")
        if kind == FLAG:
            options[token] = True
            continue
        if index >= len(argv) or (kind == VALUE and argv[index].startswith("--")):
            raise ArgumentError(f"オプションの値がない: {token}")
        if token in REPEATABLE:
            options.setdefault(token, []).append(argv[index])
        else:
            options[token] = argv[index]
        index += 1
    if options.get("--format", FORMATS[0]) not in FORMATS:
        raise ArgumentError(f"--format の値は json か text である: {options['--format']}")
    parsed = Arguments(command=command[0], options=options, write_command=command)
    try:
        if command == PLAN_NEW:
            _plan_new_arguments(parsed, positions, schemas)
        else:
            _task_arguments(parsed, positions, schemas)
    except write_values.ValueInvalid as error:
        raise ArgumentError(str(error)) from error
    return parsed


def _task_arguments(parsed: Arguments, positions: list[str], schemas: Schemas) -> None:
    """record verify と journal add の引数。"""
    options = parsed.options
    for task_id in positions:
        if not schemas.task_id_re.fullmatch(task_id):
            raise ArgumentError(f"TASK の ID の形でない: {task_id}")
    parsed.task_ids = positions
    if parsed.write_command == RECORD_VERIFY:
        if not positions:
            raise ArgumentError("record verify には TASK の ID が1つ以上要る")
        if len(set(positions)) != len(positions):
            raise ArgumentError("同じ TASK の ID を2つ以上指定した")
        timeout = options.get("--timeout")
        if timeout is not None and not (schemas.timeout_re.fullmatch(timeout) and int(timeout) <= schemas.timeout_max):
            raise ArgumentError(f"--timeout の値は 1〜{schemas.timeout_max} の整数（先頭に0を付けない）である: {timeout}")
        return
    if len(positions) != 1:
        raise ArgumentError("journal add には TASK の ID がちょうど1つ要る")
    status_option = next(option for option, name in schemas.journal_options if name == schemas.journal_status_item)
    if status_option not in options:
        raise ArgumentError(f"journal add には {status_option} が要る")
    at = options.get("--at")
    if at is not None and timepoint.parse(schemas, at) is None:
        raise ArgumentError(f"--at の値が日時の形（YYYY-MM-DDTHH:MM[:SS](Z|±HH:MM)）と範囲に合わない: {at}")
    parsed.items = write_values.journal_items(schemas, options)


def _plan_new_arguments(parsed: Arguments, positions: list[str], schemas: Schemas) -> None:
    options = parsed.options
    if positions:
        raise ArgumentError(f"plan new は位置の引数を取らない: {positions[0]}")
    if TITLE not in options:
        raise ArgumentError(f"plan new には {TITLE} が要る")
    if (SINGLE_PHASE in options) == (PHASE in options):
        raise ArgumentError(f"plan new には {SINGLE_PHASE} か {PHASE} のどちらか1つが要る")
    parsed.title = write_values.title(schemas.plan_title_validator, options[TITLE])
    parsed.phases = [write_values.title(schemas.phase_title_validator, phase) for phase in options.get(PHASE, [])]
    parsed.serves = options.get(SERVES, [])
    for ms_id in parsed.serves:
        if not schemas.ms_id_re.fullmatch(ms_id):
            raise ArgumentError(f"MS の ID の形でない: {ms_id}")
    if len(set(parsed.serves)) != len(parsed.serves):
        raise ArgumentError("同じ MS の ID を2つ以上指定した")


def parse_arguments(argv: Sequence[str], schemas: Schemas | None = None) -> Arguments:
    """引数を解釈する。誤りは ArgumentError（ワークスペースの決定より先に判定する。01 §3）。"""
    if not argv:
        raise ArgumentError("コマンドを指定していない")
    if list(argv) == ["--version"]:
        return Arguments(command="--version")
    if list(argv) == ["--help"]:
        return Arguments(command="--help")
    command = argv[0]
    for write_command in WRITE_COMMANDS:
        if tuple(argv[:2]) == write_command:
            return _parse_write(write_command, argv[2:], schemas if schemas is not None else default_schemas())
        if command == write_command[0] and command not in OPTIONS:
            raise ArgumentError(f"{command} には {write_command[1]} が要る")
    if command not in OPTIONS:
        raise ArgumentError(f"未知のコマンド: {command}")
    allowed = OPTIONS[command]
    options: dict[str, Any] = {}
    plan_command: str | None = None
    plan_ids: list[str] = []
    index = 1
    if command == "plan":
        if len(argv) < 2 or argv[1] not in PLAN_COMMANDS:
            raise ArgumentError("plan には status、next、new のどれかが要る")
        plan_command = argv[1]
        index = 2
    while index < len(argv):
        token = argv[index]
        if plan_command is not None and not token.startswith("-"):
            plan_ids.append(token)
            index += 1
            continue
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
    if plan_command is not None:
        if len(plan_ids) != 1:
            raise ArgumentError(f"plan {plan_command} には PLAN の ID がちょうど1つ要る")
        if not (schemas if schemas is not None else default_schemas()).plan_id_re.fullmatch(plan_ids[0]):
            raise ArgumentError(f"PLAN の ID の形でない: {plan_ids[0]}")
        return Arguments(command=command, options=options, plan_command=plan_command, plan_id=plan_ids[0])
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


def plan_text(result: dict[str, Any]) -> str:
    lines = [f"bitz-sdd {result['operation'].replace('-', ' ')}: {result['status']}"]
    if result["plan"] is not None:
        lines.append(f"{result['plan']['id']}（{result['plan']['status']}） {result['plan']['path']}")
        lines.append(f"今の段階: {result['currentPhase'] if result['currentPhase'] is not None else 'なし（すべて通過を記録した）'}")
    for phase in result.get("phases", []):
        state = "通過を記録した" if phase["passed"] else "通過できる" if phase["passable"] else "通過できない"
        lines.append(f"段階 {phase['id']} {phase['title']}: {state}")
        for task in phase["tasks"]:
            lines.append(f"  TASK {task['id']}: {task['display']}")
        for condition in phase["conditions"]:
            note = "" if condition["blocking"] else "（止めない）"
            lines.append(f"  条件 {condition['kind']}: {condition['result']}{note}")
            lines += [f"    {reason}" for reason in condition["reasons"]]
            for row in condition.get("review", []):
                decision = row["decision"] if row["decision"] is not None else "レビューなし"
                lines.append(f"    {row['task']}: {decision}、未解決の指摘 {row['unresolvedFindings']} 件")
        if phase["checkChanges"] is None:
            lines.append("  検査の変更を判定できない（基準版を使えない）")
        for change in phase["checkChanges"] or []:
            lines.append(f"  検査の変更 {change['task']}: {change['path']}")
        if phase["exitChanged"] is None:
            lines.append("  通過の条件（exit）が基準版から変わったかを判定できない")
        elif phase["exitChanged"]:
            lines.append("  通過の条件（exit）が基準版から変わった")
    if result["plan"] is not None:
        tasks = "、".join(task["id"] for task in result["nextTasks"])
        lines.append(f"着手できる TASK: {tasks if tasks else 'なし'}")
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def write_text(result: dict[str, Any]) -> str:
    """書くコマンドの、人が読む形。"""
    lines = [f"bitz-sdd {result['operation'].replace('-', ' ')}: {result['status']}"]
    for item in result.get("records", []):
        lines.append(f"  {item['task']}: {item['status']}（終了コード {item['exitCode']}）")
        if not item["inChanges"]:
            lines.append(f"    記録の置き場が {item['task']} の changes にないので、Core の check {item['task']} は記録を境界の外の変更とする")
    for item in result["written"]:
        lines.append(f"{'作った' if item['change'] == CREATED else '追記した'}: {item['path']}")
    if result["status"] == "error":
        lines.append("書いていない（理由は診断にある）")
    elif result["operation"] == "record-verify":
        lines.append("記録には試験の出力の抜粋が入る。中身を確かめてからコミットし、PR はマージコミットで統合する")
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def _run_write(arguments: Arguments, start: Path, schemas: Schemas, environment: Mapping[str, str]) -> Any:
    if arguments.write_command == RECORD_VERIFY:
        from bitz_sdd.record_verify import run_record_verify

        return run_record_verify(start, arguments.task_ids, arguments.options.get("--timeout"), schemas, environment)
    if arguments.write_command == JOURNAL_ADD:
        from bitz_sdd.journal_add import run_journal_add

        return run_journal_add(start, arguments.task_ids[0], arguments.items, arguments.options.get("--at"), schemas)
    from bitz_sdd.plan_new import run_plan_new

    return run_plan_new(start, arguments.title, arguments.phases, arguments.serves, schemas)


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
        arguments = parse_arguments(argv, schemas)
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
        elif arguments.write_command is not None:
            outcome = _run_write(arguments, start, loaded, env)
            text = _json(outcome.result) if arguments.format == "json" else write_text(outcome.result)
        elif arguments.plan_id is not None:
            from bitz_sdd.plan_status import run_plan

            outcome = run_plan(
                start, arguments.plan_id, arguments.plan_command == "next", arguments.options.get("--base"), loaded, env
            )
            text = _json(outcome.result) if arguments.format == "json" else plan_text(outcome.result)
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
