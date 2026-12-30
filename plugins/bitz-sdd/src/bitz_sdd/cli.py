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
from bitz_sdd.pass_record import visible
from bitz_sdd.plans import is_pass_date
from bitz_sdd.schemas import Schemas, default_schemas
from bitz_sdd.task_done_core import is_valid_base_revision
from bitz_sdd.writer import CREATED

EXIT_ARGUMENT_ERROR = 4
EXIT_EXECUTION_ERROR = 3
FORMATS = ("json", "text")
DAYS_RE = re.compile(r"[1-9][0-9]{0,8}")  # 01 §3 の ^[1-9][0-9]{0,8}$（全体に一致させる）

# オプションの取る値の種類
FLAG = "flag"  # 値を取らない
VALUE = "value"  # 値を取る。`--` で始まる値は、値の欠けとする
TEXT = "text"  # 自由な文。`--` で始まっていても、次の引数をそのまま値とする

# 書くコマンドの、自由な文を取るオプションと、2回以上指定できるオプション（09_write_commands §2、10_plan_pass §1）
TITLE, PHASE, SINGLE_PHASE, SERVES = "--title", "--phase", "--single-phase", "--serves"
PLAN_OPTION, ALL_PHASES = "--plan", "--all-phases"
BY, COMMIT, CONFIRM, AT = "--by", "--commit", "--confirm", "--at"
REPEATABLE = (PHASE, SERVES, CONFIRM)

# コマンドごとのオプション（値を取るか）。書くコマンドは _write_options で決める
OPTIONS: dict[str, dict[str, bool]] = {
    "lint": {"--workspace": True, "--base": True, "--only-new-warnings": False, "--format": True},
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
# links と graph のオプション（値を取るか。11_links §1）
DEPTH = "--depth"
CONNECTION_OPTIONS: dict[str, dict[str, bool]] = {
    "links": {"--workspace": True, "--format": True},
    "graph": {"--workspace": True, "--format": True, DEPTH: True},
}
GRAPH = "graph"
SCOPE = "scope"
BASE = "--base"
SCOPE_OPTIONS: dict[str, bool] = {"--workspace": True, BASE: True, "--format": True}  # 14_scope §1
IDS = "ids"
IDS_NEXT, IDS_CHECK = "next", "check"
COUNT = "--count"
IDS_OPTIONS: dict[str, dict[str, bool]] = {  # 17_ids §1
    IDS_NEXT: {COUNT: True, "--workspace": True, "--format": True},
    IDS_CHECK: {BASE: True, "--workspace": True, "--format": True},
}
PLAN_COMMANDS = ("status", "next")
RECORD_VERIFY = ("record", "verify")
JOURNAL_ADD = ("journal", "add")
PLAN_NEW = ("plan", "new")
PLAN_PASS = ("plan", "pass")
WRITE_COMMANDS = (RECORD_VERIFY, JOURNAL_ADD, PLAN_NEW, PLAN_PASS)
DOC_BUILD = ("doc", "build")
DOC_BUILD_OPTIONS: dict[str, bool] = {
    "--workspace": True,
    "--check": False,
    "--format": True,
}
TASK = "task"
TASK_DONE_OPTIONS: dict[str, bool] = {
    "--workspace": True,
    BASE: True,
    "--only-new-warnings": False,
    "--dry-run": False,
    "--no-doc-build": False,
    "--format": True,
}

USAGE = """\
使い方:
  bitz-sdd lint [--workspace <パス>] [--base <リビジョン>] [--only-new-warnings] [--format json|text]
  bitz-sdd report --stale [--workspace <パス>] [--note-days <日数>] [--task-days <日数>] [--now] [--format json|text]
  bitz-sdd report --overdue [--workspace <パス>] [--now] [--format json|text]
  bitz-sdd plan status <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
  bitz-sdd plan next <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
  bitz-sdd plan pass <PLAN-ID> <段階の ID> [--workspace <パス>] [--format json|text]
  bitz-sdd plan pass <PLAN-ID> <段階の ID> --by <名前> --commit <コミットの ID> [--confirm <番号>=<文>]... [--at <日>]
                     [--workspace <パス>] [--format json|text]
  bitz-sdd record verify (<TASK-ID>... | --plan <PLAN-ID> [--all-phases]) [--workspace <パス>] [--timeout <秒>] [--format json|text]
  bitz-sdd journal add <TASK-ID> --status <状態> [--did <文>] [--result <文>] [--reason <文>] [--resume <文>]
                       [--next <文>] [--summary <文>] [--at <日時>] [--workspace <パス>] [--format json|text]
  bitz-sdd plan new --title <題> (--single-phase | --phase <題>...) [--serves <MS-ID>]... [--workspace <パス>] [--format json|text]
  bitz-sdd links <ID> [--workspace <パス>] [--format json|text]
  bitz-sdd graph <ID> [--depth <深さ>] [--workspace <パス>] [--format json|text]
  bitz-sdd doc build [--workspace <パス>] [--check] [--format json|text]
  bitz-sdd scope [<TASK-ID>...] --base <リビジョン> [--workspace <パス>] [--format json|text]
  bitz-sdd task done <TASK-ID>... [--base <リビジョン>] [--only-new-warnings] [--dry-run] [--no-doc-build]
                     [--workspace <パス>] [--format json|text]
  bitz-sdd ids next <種別> [--count <個数>] [--workspace <パス>] [--format json|text]
  bitz-sdd ids check --base <リビジョン> [--workspace <パス>] [--format json|text]
  bitz-sdd --version
  bitz-sdd --help

コマンド:
  lint            SDD の拡張の文書（note、JOURNAL、spike、MS、PLAN）と、ADR の承認の前の確認、TASK のリスクの帯、
                  PLAN の通過の後の回帰と検査の変更、ADR と TASK の大きさを検査する
  report --stale  open のまま長く進んでいない note と TASK の一覧を出す（lint の外。終了コードを非0にしない）
  report --overdue 目標の時期を過ぎても終わっていない MS の一覧を出す（lint の外。終了コードを非0にしない）
  plan status     PLAN の段階ごとに、通過の条件を評価して表示する（verify は実行せず、記録を読む。通過できない段階があっても、
                  終了コードを非0にしない。Core の check が失敗していれば、評価が欠けているので1にする）
  plan next       PLAN の今の段階の、着手できる TASK を出す。なければ、理由と次に行うことを示す（終了コードは plan status と同じ）
  record verify   TASK ごとに Core の verify を実行し、結果を verify の記録として .spec/extensions/bitz-sdd/ に書く
                  （作業ツリーに変更があれば実行しない。記録はコミットする）。--plan なら、PLAN の今の段階で、新しい通過の記録が
                  足りない TASK を選ぶ。--all-phases も付ければ、通過を記録した前の段階からも選ぶ
  plan pass       PLAN の今の段階の通過を記録する。--by がなければ下見で、条件の評価と、人の確認が要る項目を番号付きで示すだけで
                  書かない。確かめた人が、--by と、下見で示したコミットと、番号ごとの結果の文を付けて実行すると、PLAN に書く
                  （エージェントは、人の判断なしに --by を付けない。記録はコミットし、マージコミットで統合する）
  journal add     TASK の経過の記録（JOURNAL）を1件、.spec/journal/<TASK-ID>.md の末尾へ書く
  plan new        PLAN のひな形を、次の番号で .spec/plans/ に書く
  links           文書（REQ、TECH、ADR、TASK、NOTE、MS、PLAN の ID）から出るつながりと、入るつながりを、型のある関係、
                  本文のリンク、本文での言及に分けて示す（ファイルを書かない）
  graph           文書から --depth までの型のある関係を、Mermaid の図にする。text の形では図の文字列だけを書き、
                  診断は標準エラー出力へ書く（ファイルを書かない）
                  links と graph は Core 1.1 以上の文書索引（bitz index）を使い、Core の check と拡張の lint は行わない
  doc build       単一・複合ワークスペースの仕様文書から GFM ドキュメントを決定論的に生成する。--check を付けると
                  ファイルを一切変更せずに鮮度・衝突を検査する（差分・衝突があれば終了コード1）
  scope           基準版から変えたファイルを TASK の変更範囲（changes）と比べ、範囲の外のファイルを示す（あれば終了コード1。
                  ファイルを書かない）。TASK の ID を指定しなければ、進行中の TASK と比べる。--base は必須で、PR の枝では
                  統合先の先端との merge base を渡す
  task done       1件以上の TASK の状態を Core の bitz status で done へ変更し、必要に応じて doc build でドキュメントを
                  再生成したうえ、最終確認（lint）までをまとめて実行する（Core 1.1 以上の bitz status が要る）
  ids next        ほかのブランチ、追跡参照、ワークツリー（コミットしていないファイルを含む）も見て、種別（REQ、TECH、ADR、TASK、
                  PLAN、MS、NOTE）の空き番号を示す。番号は予約しない（ファイルを書かず、Core を呼ばない）
  ids check       基準版の後に加えた文書の番号が、ほかのブランチ、追跡参照、ワークツリーの別の文書と重なっていないかを調べる
                  （重なりがあれば終了コード1。ファイルを書かず、Core を呼ばない）。--base は必須で、統合先の先端
                  （origin/main など）を渡す。HEAD との merge base を基準版とする。git fetch は先に行う

オプション:
  --workspace <パス>    ワークスペースを探し始めるパス（既定は現在のディレクトリ）
  --base <リビジョン>   基準版（既定は HEAD。scope と ids check では必須）
  --only-new-warnings   lint で基準版から増えた警告だけを表示する（error・info・常に残す警告は保持）
  --note-days <日数>    report --stale の note の閾値（1〜999999999）
  --task-days <日数>    report --stale の TASK の閾値（1〜999999999）
  --now                 report の基準の時点を、HEAD のコミットの日時ではなく実行した時点にする
  --timeout <秒>        record verify で Core の verify に渡す制限時間（1〜3600）
  --depth <深さ>        graph でたどる関係の数（1〜9。既定は1）
  --count <個数>        ids next で示す空き番号の数（1〜999。既定は1）
  --check               doc build でファイルを変更せずに鮮度・衝突だけを検査する
  --dry-run             task done でファイルを変更せず、事前検証・doc build 予定判定・最終確認（lint）だけを行う
  --no-doc-build        task done で doc build をスキップする
  --format json|text    結果の形（既定は text）

record verify のオプション:
  --plan <PLAN-ID>      TASK の ID の代わりに、PLAN の今の段階から対象を選ぶ
  --all-phases          --plan と一緒に使い、最初の段階から今の段階まで（今の段階がなければ、すべての段階）から選ぶ

plan pass のオプション（--by と --confirm の値は、-- で始まっていてもそのまま値とする）:
  --by <名前>           通過を判断した人の名前。付けると記録する
  --commit <ID>         下見で示された対象のコミットの ID（省略しない形）。--by があれば必須
  --confirm <番号>=<文> 番号の項目を確かめた結果の文（項目の数だけ指定する）
  --at <日>             通過した日（YYYY-MM-DD。既定は実行した日）

journal add のオプション（値は、-- で始まっていてもそのまま値とする。--status と --at を除く）:
  --status <状態>       状態（進行中、停止、完了待ち、訂正、再確認）。必須
  --did <文>            行ったこと（訂正のほかは必須）
  --result <文>         検証と結果
  --reason <文>         止まった理由（停止なら必須。訂正では訂正の理由）
  --resume <文>         再開の条件（停止なら必須）
  --next <文>           次に行うこと
  --summary <文>        要約
  --at <日時>           記録の日時（YYYY-MM-DDTHH:MM[:SS](Z|±HH:MM)。既定は実行した時点）

plan new のオプション（--title と --phase の値は、-- で始まっていてもそのまま値とする）:
  --title <題>          PLAN の題。必須
  --single-phase        段階を1つだけにする
  --phase <題>          段階の題（段階の数だけ指定する。--single-phase と一緒に使えない）
  --serves <MS-ID>      仕える MS（2つ以上指定できる）

終了コード: 0 通過（書くコマンドでは、書いた。plan pass の下見では、準備ができている）、1 error の診断がある（plan status と plan next では、
            Core の check が失敗した。record verify では、失敗の記録を書いた。plan pass では、条件か確認が足りず、書いていない。
            links と graph では、Core の索引が通過していないので、Core の文書を含まない欠けた結果である。
            scope では、範囲の外のファイルか、ワークスペースの外のファイルがある。ids check では、番号の重なりがある）、
            3 実行の誤り（書くコマンドでは、書いていない）、4 引数の誤り
環境変数 BITZ_SDD_CORE: Core の実行体（POSIX 規則の引用符・エスケープ解釈で分割した argv。シェルを介さず起動する。既定は PATH の bitz）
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
    phase_id: str = ""  # plan pass の段階
    confirms: dict[int, str] = field(default_factory=dict)  # plan pass の番号と、整えた文
    document_id: str = ""  # links と graph の ID
    depth: int = 0  # graph の深さ
    ids_command: str = ""  # ids の next か check
    kind: str = ""  # ids next の種別
    count: int = 0  # ids next の個数

    @property
    def format(self) -> str:
        return self.options.get("--format", "text")


def _write_options(command: tuple[str, str], schemas: Schemas) -> dict[str, str]:
    """書くコマンドのオプションと、取る値の種類（09_write_commands §2）。"""
    options = {"--workspace": VALUE, "--format": VALUE}
    if command == RECORD_VERIFY:
        return {**options, "--timeout": VALUE, PLAN_OPTION: VALUE, ALL_PHASES: FLAG}
    if command == PLAN_PASS:
        return {**options, BY: TEXT, COMMIT: VALUE, CONFIRM: TEXT, AT: VALUE}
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
        elif command == PLAN_PASS:
            _plan_pass_arguments(parsed, positions, schemas)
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
        plan_id = options.get(PLAN_OPTION)
        if bool(positions) == (plan_id is not None):
            raise ArgumentError(f"record verify には、1つ以上の TASK の ID か、{PLAN_OPTION} の、どちらか一方が要る")
        if plan_id is not None and not schemas.plan_id_re.fullmatch(plan_id):
            raise ArgumentError(f"PLAN の ID の形でない: {plan_id}")
        if plan_id is None and ALL_PHASES in options:
            raise ArgumentError(f"{ALL_PHASES} は、{PLAN_OPTION} と一緒に使う")
        parsed.plan_id = plan_id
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


def _plan_pass_arguments(parsed: Arguments, positions: list[str], schemas: Schemas) -> None:
    """plan pass の引数（10_plan_pass §1）。"""
    options = parsed.options
    if len(positions) != 2 or not schemas.plan_id_re.fullmatch(positions[0]) or not schemas.phase_id_re.fullmatch(positions[1]):
        raise ArgumentError("plan pass には、PLAN の ID（PLAN-001 など）と段階の ID（P1 など）が、この順に1つずつ要る")
    parsed.plan_id, parsed.phase_id = positions
    if BY not in options:
        given = [option for option in (COMMIT, CONFIRM, AT) if option in options]
        if given:
            raise ArgumentError(f"{given[0]} は、{BY} と一緒に使う")
        return
    if COMMIT not in options:
        raise ArgumentError(f"{BY} には {COMMIT} が要る（下見で示されたコミットの ID を渡す）")
    if not schemas.pass_commit_re.fullmatch(options[COMMIT]):
        raise ArgumentError(f"{COMMIT} の値は、省略しないコミットの ID（40桁か64桁の小文字の16進数）である: {options[COMMIT]}")
    if AT in options and not is_pass_date(schemas, options[AT]):
        raise ArgumentError(f"{AT} の値が、実在する日の YYYY-MM-DD でない: {options[AT]}")
    options[BY] = _checked_line(BY, options[BY])
    for value in options.get(CONFIRM, []):
        match = schemas.confirm_re.match(value)
        if match is None:
            raise ArgumentError(f"{CONFIRM} の値は、番号と = で始める（例: 1=確かめた）: {value}")
        number = int(match.group(1))
        if number in parsed.confirms:
            raise ArgumentError(f"{CONFIRM} に同じ番号が2つ以上ある: {number}")
        parsed.confirms[number] = _checked_line(f"{CONFIRM} {number}", value[match.end() :])


def _checked_line(option: str, value: str) -> str:
    try:
        return write_values.single_line(value)
    except write_values.ValueInvalid as error:
        raise ArgumentError(f"{option}: {error}") from error


def _split_arguments(command: str, argv: Sequence[str], allowed: Mapping[str, bool]) -> tuple[dict[str, str], list[str]]:
    """値を取るオプションと、位置の引数に分ける（links、graph、scope、ids）。"""
    options: dict[str, str] = {}
    positions: list[str] = []
    index = 0
    while index < len(argv):
        token = argv[index]
        index += 1
        if not token.startswith("-"):
            positions.append(token)
            continue
        if token not in allowed:
            raise ArgumentError(f"{command} の未知のオプション: {token}")
        if token in options:
            raise ArgumentError(f"同じオプションを2回以上指定した: {token}")
        if index >= len(argv) or argv[index].startswith("--"):
            raise ArgumentError(f"オプションの値がない: {token}")
        options[token] = argv[index]
        index += 1
    if options.get("--format", FORMATS[0]) not in FORMATS:
        raise ArgumentError(f"--format の値は json か text である: {options['--format']}")
    return options, positions


def _parse_connection(command: str, argv: Sequence[str], schemas: Schemas) -> Arguments:
    """links と graph の引数（コマンドの後。11_links §1）。"""
    options, positions = _split_arguments(command, argv, CONNECTION_OPTIONS[command])
    if len(positions) != 1:
        raise ArgumentError(f"{command} には文書の ID がちょうど1つ要る")
    if not schemas.document_id_re.fullmatch(positions[0]):
        raise ArgumentError(f"文書の ID（REQ、TECH、ADR、TASK、NOTE、MS、PLAN の ID。規範文の ID は使えない）の形でない: {positions[0]}")
    depth = options.get(DEPTH)
    if depth is not None and not schemas.depth_re.fullmatch(depth):
        raise ArgumentError(f"{DEPTH} の値は 1〜9 の整数である: {depth}")
    return Arguments(
        command=command,
        options=options,
        document_id=positions[0],
        depth=int(depth) if depth is not None else schemas.default_depth,
    )


def _parse_scope(argv: Sequence[str], schemas: Schemas) -> Arguments:
    """scope の引数（コマンドの後。14_scope §1）。"""
    options, positions = _split_arguments(SCOPE, argv, SCOPE_OPTIONS)
    if BASE not in options:
        raise ArgumentError(f"{SCOPE} には {BASE} が要る（PR の枝では、統合先の先端との merge base を渡す）")
    for task_id in positions:
        if not schemas.task_id_re.fullmatch(task_id):
            raise ArgumentError(f"TASK の ID の形でない: {task_id}")
    if len(set(positions)) != len(positions):
        raise ArgumentError("同じ TASK の ID を2つ以上指定した")
    return Arguments(command=SCOPE, options=options, task_ids=positions)


def _parse_ids(argv: Sequence[str], schemas: Schemas) -> Arguments:
    """ids の引数（`ids` の後。17_ids §1）。"""
    if not argv or argv[0] not in IDS_OPTIONS:
        raise ArgumentError(f"{IDS} には {IDS_NEXT} か {IDS_CHECK} が要る")
    sub = argv[0]
    options, positions = _split_arguments(f"{IDS} {sub}", argv[1:], IDS_OPTIONS[sub])
    if sub == IDS_CHECK:
        if positions:
            raise ArgumentError(f"{IDS} {sub} は位置の引数を取らない: {positions[0]}")
        if BASE not in options:
            raise ArgumentError(f"{IDS} {sub} には {BASE} が要る（統合先の先端を渡す）")
        return Arguments(command=IDS, options=options, ids_command=sub)
    kinds = "、".join(schemas.ids_kinds)
    if len(positions) != 1:
        raise ArgumentError(f"{IDS} {sub} には種別（{kinds}）がちょうど1つ要る")
    if positions[0] not in schemas.ids_kinds:
        raise ArgumentError(f"種別は {kinds} のどれかである: {positions[0]}")
    count = options.get(COUNT)
    if count is not None and not schemas.ids_count_re.fullmatch(count):
        raise ArgumentError(f"{COUNT} の値は 1〜999 の整数（先頭に0を付けない）である: {count}")
    number = int(count) if count is not None else schemas.ids_default_count
    return Arguments(command=IDS, options=options, ids_command=sub, kind=positions[0], count=number)


def _parse_doc_build(argv: Sequence[str]) -> Arguments:
    """doc build の引数（`doc` の後。13_doc_build §1.1）。"""
    if not argv or argv[0] != DOC_BUILD[1]:
        raise ArgumentError("doc には build が要る")
    options: dict[str, Any] = {}
    index = 1
    while index < len(argv):
        token = argv[index]
        if not token.startswith("-"):
            raise ArgumentError(f"doc build は位置引数を取らない: {token}")
        if token not in DOC_BUILD_OPTIONS:
            raise ArgumentError(f"doc build の未知のオプション: {token}")
        if token in options:
            raise ArgumentError(f"同じオプションを2回以上指定した: {token}")
        if DOC_BUILD_OPTIONS[token]:
            if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
                raise ArgumentError(f"オプションの値がない: {token}")
            options[token] = argv[index + 1]
            index += 2
        else:
            options[token] = True
            index += 1
    if options.get("--format", FORMATS[0]) not in FORMATS:
        raise ArgumentError(f"--format の値は json か text である: {options['--format']}")
    return Arguments(command=DOC_BUILD[0], options=options)


def _split_task_done_tokens(argv: Sequence[str], sub: str) -> tuple[dict[str, Any], list[str]]:
    options: dict[str, Any] = {}
    positions: list[str] = []
    index = 1
    while index < len(argv):
        token = argv[index]
        if not token.startswith("-"):
            positions.append(token)
            index += 1
            continue
        if token not in TASK_DONE_OPTIONS:
            raise ArgumentError(f"task {sub} の未知のオプション: {token}")
        if token in options:
            raise ArgumentError(f"同じオプションを2回以上指定した: {token}")
        if TASK_DONE_OPTIONS[token]:
            if index + 1 >= len(argv) or argv[index + 1].startswith("--"):
                raise ArgumentError(f"オプションの値がない: {token}")
            options[token] = argv[index + 1]
            index += 2
        else:
            options[token] = True
            index += 1
    return options, positions


def _parse_task_done(argv: Sequence[str], schemas: Schemas) -> Arguments:
    """task done の引数（`task` の後。16_task_done §1）。"""
    sub = schemas.task_done_status
    if not argv or argv[0] != sub:
        raise ArgumentError(f"task には {sub} が要る")
    options, positions = _split_task_done_tokens(argv, sub)
    if options.get("--format", FORMATS[0]) not in FORMATS:
        raise ArgumentError(f"--format の値は json か text である: {options['--format']}")
    if BASE in options and not is_valid_base_revision(options[BASE]):
        raise ArgumentError(f"{BASE} の値が不正である（空・空白のみ・制御文字・行区切り文字・孤立サロゲートは指定できない）")
    if not positions:
        raise ArgumentError(f"task {sub} には TASK の ID が1件以上要る")
    for task_id in positions:
        if not schemas.task_id_re.fullmatch(task_id):
            raise ArgumentError(f"TASK の ID の形でない: {task_id}")
    if len(set(positions)) != len(positions):
        raise ArgumentError("同じ TASK の ID を2つ以上指定した")
    return Arguments(command=TASK, options=options, task_ids=positions)


def parse_arguments(argv: Sequence[str], schemas: Schemas | None = None) -> Arguments:
    """引数を解釈する。誤りは ArgumentError（ワークスペースの決定より先に判定する。01 §3）。"""
    if not argv:
        raise ArgumentError("コマンドを指定していない")
    if list(argv) == ["--version"]:
        return Arguments(command="--version")
    if list(argv) == ["--help"]:
        return Arguments(command="--help")
    command = argv[0]
    if command == DOC_BUILD[0]:
        return _parse_doc_build(argv[1:])
    if command == TASK:
        return _parse_task_done(argv[1:], schemas if schemas is not None else default_schemas())
    if command in CONNECTION_OPTIONS:
        return _parse_connection(command, argv[1:], schemas if schemas is not None else default_schemas())
    if command == SCOPE:
        return _parse_scope(argv[1:], schemas if schemas is not None else default_schemas())
    if command == IDS:
        return _parse_ids(argv[1:], schemas if schemas is not None else default_schemas())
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
            raise ArgumentError("plan には status、next、new、pass のどれかが要る")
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
        for suggestion in item.get("suggestions", []):  # 正しいパスの候補（11_links §6）
            lines.append(f"    候補: {visible(suggestion['target'])} → {visible(suggestion['path'])}")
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


def _condition_lines(phase: dict[str, Any]) -> list[str]:
    """段階の TASK と、条件の結果。"""
    lines = [f"  TASK {task['id']}: {task['display']}" for task in phase["tasks"]]
    for condition in phase["conditions"]:
        note = "" if condition["blocking"] else "（止めない）"
        lines.append(f"  条件 {condition['kind']}: {condition['result']}{note}")
        lines += [f"    {reason}" for reason in condition["reasons"]]
        for row in condition.get("review", []):
            decision = row["decision"] if row["decision"] is not None else "レビューなし"
            lines.append(f"    {row['task']}: {decision}、未解決の指摘 {row['unresolvedFindings']} 件")
    return lines


def plan_text(result: dict[str, Any], schemas: Schemas) -> str:
    from bitz_sdd.plan_next_text import all_phases_passed, done_lines, next_lines

    lines = [f"bitz-sdd {result['operation'].replace('-', ' ')}: {result['status']}"]
    if result["plan"] is not None:
        lines.append(f"{result['plan']['id']}（{result['plan']['status']}） {result['plan']['path']}")
        lines.append(f"今の段階: {result['currentPhase'] if result['currentPhase'] is not None else 'なし（すべて通過を記録した）'}")
    for phase in result.get("phases", []):
        state = "通過を記録した" if phase["passed"] else "通過できる" if phase["passable"] else "通過できない"
        lines.append(f"段階 {phase['id']} {visible(phase['title'])}: {state}")
        lines += _condition_lines(phase)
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
        if "nextTasksReason" in result:
            lines += next_lines(result, schemas)
        else:
            if result["status"] == "failed":
                lines.append("Core の check --full が通過していないので、TASK と Core の文書を使う評価が欠けている。先に Core の診断を直す")
            if all_phases_passed(result, schemas):  # 08 §8.1.2
                lines.append("すべての段階の通過を記録した。次に行うこと:")
                lines += [f"  {step}" for step in done_lines(result)]
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def write_text(result: dict[str, Any], all_phases: bool = False) -> str:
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
        if result["records"]:
            lines.append("記録には試験の出力の抜粋が入る。中身を確かめてからコミットし、PR はマージコミットで統合する")
        else:
            place = "最初の段階から今の段階まで" if all_phases else "今の段階"
            lines.append(f"{place}に、新しい通過の記録が足りない TASK はない（何も実行していない）")
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def plan_pass_text(outcome: Any) -> str:
    from bitz_sdd.plan_pass_text import pass_text

    result = outcome.result
    lines = pass_text(result, _condition_lines(result["phase"]) if result["phase"] is not None else [])
    if result["written"]:
        lines.append(f"書いた: {result['written'][0]['path']}。コミットし、記録を含む PR はマージコミットで統合する")
    if result["diagnostics"]:
        lines.append("診断:")
        lines += _diagnostic_lines(result)
    return "\n".join(lines) + "\n"


def scope_text(result: dict[str, Any]) -> str:
    from bitz_sdd.scope_text import scope_lines

    lines = scope_lines(result)
    if result["diagnostics"]:
        lines.append("診断:")
        lines += [visible(line) for line in _diagnostic_lines(result)]
    return "\n".join(lines) + "\n"


def ids_text(result: dict[str, Any], schemas: Schemas) -> str:
    from bitz_sdd.ids_text import ids_lines

    lines = ids_lines(result, schemas.ids_text_place_limit)
    if result["diagnostics"]:
        lines.append("診断:")
        lines += [visible(line) for line in _diagnostic_lines(result)]
    return "\n".join(lines) + "\n"


def _run_ids(arguments: Arguments, start: Path, schemas: Schemas) -> Any:
    from bitz_sdd.ids import run_ids_check, run_ids_next

    if arguments.ids_command == IDS_NEXT:
        return run_ids_next(start, arguments.kind, arguments.count, schemas)
    return run_ids_check(start, arguments.options[BASE], schemas)


def _run_write(arguments: Arguments, start: Path, schemas: Schemas, environment: Mapping[str, str]) -> Any:
    if arguments.write_command == RECORD_VERIFY:
        from bitz_sdd.record_verify import run_record_verify

        return run_record_verify(
            start,
            arguments.task_ids,
            arguments.options.get("--timeout"),
            schemas,
            environment,
            arguments.plan_id,
            ALL_PHASES in arguments.options,
        )
    if arguments.write_command == PLAN_PASS:
        from bitz_sdd.plan_pass import Confirmation, run_plan_pass

        options = arguments.options
        confirmation = None
        if BY in options:
            confirmation = Confirmation(options[BY], options[COMMIT], arguments.confirms, options.get(AT))
        return run_plan_pass(start, str(arguments.plan_id), arguments.phase_id, confirmation, schemas, environment)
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
    error_text = ""  # 標準エラー出力へ書く文（graph の text の形の診断。11_links §5）
    try:
        loaded = schemas if schemas is not None else default_schemas()
        if arguments.command in CONNECTION_OPTIONS:
            from bitz_sdd.doclinks import links_text, run_graph, run_links

            if arguments.command == GRAPH:
                outcome = run_graph(start, arguments.document_id, arguments.depth, loaded, env)
                if arguments.format == "json":
                    text = _json(outcome.result)
                else:
                    text = outcome.result["mermaid"] or ""
                    if outcome.result["diagnostics"]:
                        error_text = "\n".join([f"bitz-sdd graph: {outcome.result['status']}", *_diagnostic_lines(outcome.result)]) + "\n"
            else:
                outcome = run_links(start, arguments.document_id, loaded, env)
                text = _json(outcome.result) if arguments.format == "json" else links_text(outcome) + "".join(
                    f"{line}\n" for line in (["診断:", *_diagnostic_lines(outcome.result)] if outcome.result["diagnostics"] else [])
                )
        elif arguments.command == DOC_BUILD[0]:
            from bitz_sdd.doc_build import doc_build_text, run_doc_build

            outcome = run_doc_build(start, "--check" in arguments.options, loaded, env)
            text = _json(outcome.result) if arguments.format == "json" else doc_build_text(outcome.result)
        elif arguments.command == SCOPE:
            from bitz_sdd.scope import run_scope

            outcome = run_scope(start, arguments.task_ids, arguments.options[BASE], loaded, env)
            text = _json(outcome.result) if arguments.format == "json" else scope_text(outcome.result)
        elif arguments.command == IDS:
            outcome = _run_ids(arguments, start, loaded)
            text = _json(outcome.result) if arguments.format == "json" else ids_text(outcome.result, loaded)
        elif arguments.command == TASK:
            from bitz_sdd.task_done import TaskDoneOptions, run_task_done, task_done_text

            outcome = run_task_done(
                start,
                arguments.task_ids,
                TaskDoneOptions(
                    base=arguments.options.get(BASE),
                    only_new_warnings="--only-new-warnings" in arguments.options,
                    dry_run="--dry-run" in arguments.options,
                    no_doc_build="--no-doc-build" in arguments.options,
                ),
                loaded,
                env,
            )
            text = _json(outcome.result) if arguments.format == "json" else task_done_text(outcome.result)
        elif arguments.command == "lint":
            from bitz_sdd.lint import run_lint

            outcome = run_lint(
                start,
                arguments.options.get("--base"),
                loaded,
                env,
                only_new_warnings="--only-new-warnings" in arguments.options,
            )
            text = _json(outcome.result) if arguments.format == "json" else lint_text(outcome.result)
        elif arguments.write_command is not None:
            outcome = _run_write(arguments, start, loaded, env)
            if arguments.format == "json":
                text = _json(outcome.result)
            elif arguments.write_command == PLAN_PASS:
                text = plan_pass_text(outcome)
            else:
                text = write_text(outcome.result, ALL_PHASES in arguments.options)
        elif arguments.plan_id is not None:
            from bitz_sdd.plan_status import run_plan

            outcome = run_plan(
                start, arguments.plan_id, arguments.plan_command == "next", arguments.options.get("--base"), loaded, env
            )
            text = _json(outcome.result) if arguments.format == "json" else plan_text(outcome.result, loaded)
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
    if text:
        _write(out, text)
    if error_text:
        _write(err, error_text)
    return outcome.exit_code


def main(argv: Sequence[str] | None = None) -> int:
    return run(sys.argv[1:] if argv is None else argv)
