"""CLI共通の引数列の解析（`Core実行環境・CLI基盤契約 §5〜§7`、各操作仕様 §2）。

操作ごとの処理、ワークスペースの探索、ファイルの読取りより前に、引数列だけを検査する。ここで検出した
違反はすべて :class:`~bitz.errors.CliArgError`（終了コード4）として送出する。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import lex
from .errors import CliArgError
from .lex import DOCUMENT_ID_ALL

OPERATIONS = ("context", "check", "verify", "doctor", "index")

_TIMEOUT_RE = re.compile(r"^[1-9][0-9]{0,3}$")
_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")

# `doctor`のプラグインの要求の字句（ADR-061 Decision 1）。`$`は末尾の改行に一致するため、
# 検査には`fullmatch`だけを使う。数字は`\d`（Unicodeの数字を含む）ではなく`[0-9]`で書く。
_PLUGIN_ID_RE = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
_PLUGIN_ID_MAX_LENGTH = 64
_NUMERIC_ID = r"(?:0|[1-9][0-9]*)"
_SEMVER_RE = re.compile(
    rf"{_NUMERIC_ID}\.{_NUMERIC_ID}\.{_NUMERIC_ID}"
    rf"(?:-(?:{_NUMERIC_ID}|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(?:\.(?:{_NUMERIC_ID}|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*)?"
    r"(?:\+[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*)?"
)
_API_COMPARATOR_RE = re.compile(rf"(>=|>|<=|<|=|\^)?({_NUMERIC_ID})\.({_NUMERIC_ID})")
_CAPABILITY_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9]*\.v[1-9][0-9]*")


@dataclass
class ParsedArgs:
    operation: str
    positionals: list[str] = field(default_factory=list)
    flags: set[str] = field(default_factory=set)
    single: dict[str, str] = field(default_factory=dict)
    repeat: dict[str, list[str]] = field(default_factory=dict)


def _tokenize(op: str, rest: list[str], flags: set[str], single: set[str], repeat: set[str]) -> ParsedArgs:
    positionals: list[str] = []
    seen_flags: set[str] = set()
    single_values: dict[str, str] = {}
    repeat_values: dict[str, list[str]] = {}
    i = 0
    n = len(rest)
    while i < n:
        tok = rest[i]
        if tok.startswith("--"):
            name = tok
            if "=" in name:
                raise CliArgError(op, f"未知のオプション形式です: {name}")
            if name in flags:
                if name in seen_flags:
                    raise CliArgError(op, f"{name}が重複しています")
                seen_flags.add(name)
                i += 1
                continue
            if name in single:
                if name in single_values:
                    raise CliArgError(op, f"{name}が重複しています")
                if i + 1 >= n:
                    raise CliArgError(op, f"{name}に値がありません")
                value = rest[i + 1]
                if value == "":
                    raise CliArgError(op, f"{name}の値が空です")
                single_values[name] = value
                i += 2
                continue
            if name in repeat:
                if i + 1 >= n:
                    raise CliArgError(op, f"{name}に値がありません")
                value = rest[i + 1]
                if value == "":
                    raise CliArgError(op, f"{name}の値が空です")
                bucket = repeat_values.setdefault(name, [])
                if value not in bucket:
                    bucket.append(value)
                i += 2
                continue
            raise CliArgError(op, f"未知のオプションです: {name}")
        if tok == "":
            raise CliArgError(op, "空文字列の位置引数は許可されません")
        positionals.append(tok)
        i += 1
    return ParsedArgs(
        operation=op,
        positionals=positionals,
        flags=seen_flags,
        single=single_values,
        repeat=repeat_values,
    )


def _check_format(op: str, parsed: ParsedArgs, allowed: tuple[str, ...], default: str) -> str:
    value = parsed.single.get("--format", default)
    if value not in allowed:
        raise CliArgError(op, f"--formatの値が不正です: {value}")
    return value


def _check_workspace_value(op: str, value: str) -> None:
    if not lex.WORKSPACE_ID_RE.match(value):
        raise CliArgError(op, f"--workspaceの値が不正です: {value}")


def is_valid_plugin_id(value: str) -> bool:
    return len(value) <= _PLUGIN_ID_MAX_LENGTH and _PLUGIN_ID_RE.fullmatch(value) is not None


def is_valid_semver(value: str) -> bool:
    return _SEMVER_RE.fullmatch(value) is not None


DecimalKey = tuple[int, str]
ApiVersionKey = tuple[DecimalKey, DecimalKey]


def decimal_key(digits: str) -> DecimalKey:
    """先頭に`0`を含まない十進の非負整数（`0`は可）の大小を、`int`へ変換せずに比べるためのキー。

    CPythonは4300桁を超える文字列を`int`へ変換すると`ValueError`を送出するため、桁数と文字列の組で比べる。
    """
    return (len(digits), digits)


def api_version_key(major: str, minor: str) -> ApiVersionKey:
    return (decimal_key(major), decimal_key(minor))


def _increment_decimal(digits: str) -> str:
    """十進の非負整数の文字列に1を足す（桁数の上限なし）。"""
    out = list(digits)
    i = len(out) - 1
    while i >= 0:
        if out[i] != "9":
            out[i] = chr(ord(out[i]) + 1)
            return "".join(out)
        out[i] = "0"
        i -= 1
    return "1" + "".join(out)


def parse_core_api_range(value: str) -> list[tuple[str, ApiVersionKey]] | None:
    """`--require-core-api`の範囲を(演算子, バージョンのキー)の列へ分解する。字句の不一致は`None`。

    `^M.N`は`>=M.N`と`<(M+1).0`の2件へ展開する。比較子は空白1文字で区切る。バージョンのキーは
    :func:`api_version_key`で作り、桁数の上限なしに(MAJOR, MINOR)の数値の大小で比べられる。
    """
    comparators: list[tuple[str, ApiVersionKey]] = []
    for token in value.split(" "):
        m = _API_COMPARATOR_RE.fullmatch(token)
        if m is None:
            return None
        op = m.group(1) or "="
        major, minor = m.group(2), m.group(3)
        if op == "^":
            comparators.append((">=", api_version_key(major, minor)))
            comparators.append(("<", api_version_key(_increment_decimal(major), "0")))
        else:
            comparators.append((op, api_version_key(major, minor)))
    return comparators


def is_valid_capability_name(value: str) -> bool:
    return _CAPABILITY_RE.fullmatch(value) is not None


def parse_doctor(rest: list[str]) -> ParsedArgs:
    op = "doctor"
    parsed = _tokenize(
        op,
        rest,
        flags={"--all-workspaces"},
        single={"--format", "--workspace", "--plugin", "--plugin-version", "--require-core-api"},
        repeat={"--require-capability"},
    )
    if parsed.positionals:
        raise CliArgError(op, "doctorは位置引数を受け付けません")
    if "--workspace" in parsed.single and "--all-workspaces" in parsed.flags:
        raise CliArgError(op, "--workspaceと--all-workspacesは排他です")
    if "--workspace" in parsed.single:
        _check_workspace_value(op, parsed.single["--workspace"])
    _check_format(op, parsed, ("text", "json"), "text")
    plugin = parsed.single.get("--plugin")
    if plugin is not None and not is_valid_plugin_id(plugin):
        raise CliArgError(op, f"--pluginの値が不正です: {plugin}")
    plugin_version = parsed.single.get("--plugin-version")
    if plugin_version is not None and not is_valid_semver(plugin_version):
        raise CliArgError(op, f"--plugin-versionの値が不正です: {plugin_version}")
    core_api = parsed.single.get("--require-core-api")
    if core_api is not None and parse_core_api_range(core_api) is None:
        raise CliArgError(op, f"--require-core-apiの値が不正です: {core_api}")
    for capability in parsed.repeat.get("--require-capability", []):
        if not is_valid_capability_name(capability):
            raise CliArgError(op, f"--require-capabilityの値が不正です: {capability}")
    return parsed


def parse_index(rest: list[str]) -> ParsedArgs:
    op = "index"
    parsed = _tokenize(
        op,
        rest,
        flags={"--all-workspaces"},
        single={"--workspace", "--format"},
        repeat=set(),
    )
    if parsed.positionals:
        raise CliArgError(op, "indexは位置引数を受け付けません")
    if "--workspace" in parsed.single:
        if "--all-workspaces" in parsed.flags:
            raise CliArgError(op, "--workspaceと--all-workspacesは排他です")
        workspace = parsed.single["--workspace"]
        if not lex.WORKSPACE_ID_RE.fullmatch(workspace):
            raise CliArgError(op, f"--workspaceの値が不正です: {workspace}")
    _check_format(op, parsed, ("json",), "json")
    return parsed


def parse_check(rest: list[str]) -> ParsedArgs:
    op = "check"
    parsed = _tokenize(
        op,
        rest,
        flags={"--full", "--report", "--all-workspaces"},
        single={"--base", "--workspace", "--format"},
        repeat=set(),
    )
    explicit_targets = bool(parsed.positionals)
    for t in parsed.positionals:
        if not lex.is_valid_target(t, DOCUMENT_ID_ALL, allow_path=True):
            raise CliArgError(op, f"明示対象の構文が不正です: {t}")
    if explicit_targets and "--full" in parsed.flags:
        raise CliArgError(op, "明示対象と--fullは排他です")
    if "--all-workspaces" in parsed.flags and (
        explicit_targets or "--full" in parsed.flags or "--workspace" in parsed.single
    ):
        raise CliArgError(op, "--all-workspacesは明示対象・--full・--workspaceと排他です")
    if "--workspace" in parsed.single:
        _check_workspace_value(op, parsed.single["--workspace"])
    _check_format(op, parsed, ("text", "json"), "text")
    return parsed


def parse_verify(rest: list[str]) -> ParsedArgs:
    op = "verify"
    parsed = _tokenize(
        op,
        rest,
        flags={"--report", "--all-workspaces", "--dry-run"},
        single={"--workspace", "--timeout", "--format"},
        repeat={"--command"},
    )
    if "--report" in parsed.flags and ("--dry-run" in parsed.flags or "--command" in parsed.repeat):
        raise CliArgError(op, "--reportは--dry-run・--commandと併用できません")
    if "--command" in parsed.repeat:
        names = parsed.repeat["--command"]
        for name in names:
            if not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name):
                raise CliArgError(op, f"--commandの値が不正です: {name}")
        names.sort()  # 重複は _tokenize で取り除く。
    explicit_targets = bool(parsed.positionals)
    verify_kinds = frozenset({"REQ", "TECH", "TASK"})
    for t in parsed.positionals:
        if not lex.is_valid_target(t, verify_kinds, allow_path=True):
            raise CliArgError(op, f"明示対象の構文が不正です: {t}")
    if "--all-workspaces" in parsed.flags and (
        explicit_targets or "--workspace" in parsed.single
    ):
        raise CliArgError(op, "--all-workspacesは明示対象・--workspaceと排他です")
    if "--workspace" in parsed.single:
        _check_workspace_value(op, parsed.single["--workspace"])
    if "--timeout" in parsed.single:
        v = parsed.single["--timeout"]
        if not _TIMEOUT_RE.match(v) or not (1 <= int(v) <= 3600):
            raise CliArgError(op, f"--timeoutの値が不正です: {v}")
    _check_format(op, parsed, ("text", "json"), "text")
    return parsed


def parse_context(rest: list[str]) -> ParsedArgs:
    op = "context"
    parsed = _tokenize(
        op,
        rest,
        flags=set(),
        single={"--purpose", "--format", "--detail", "--expect-digest", "--workspace"},
        repeat={"--expand"},
    )
    if not parsed.positionals:
        raise CliArgError(op, "起点を1件以上指定してください")
    for t in parsed.positionals:
        if not lex.is_valid_target(t, DOCUMENT_ID_ALL, allow_path=False):
            raise CliArgError(op, f"起点の構文が不正です: {t}")
    purpose = parsed.single.get("--purpose", "interpret")
    if purpose not in ("interpret", "implement", "verify"):
        raise CliArgError(op, f"--purposeの値が不正です: {purpose}")
    if purpose != "interpret":
        for t in parsed.positionals:
            if lex.is_document_id(t, frozenset({"ADR"})) or lex.is_statement_id(t, frozenset({"ADR"})):
                raise CliArgError(op, f"ADR起点に目的{purpose}は指定できません: {t}")
    detail = parsed.single.get("--detail", "standard")
    if detail not in ("compact", "standard", "full"):
        raise CliArgError(op, f"--detailの値が不正です: {detail}")
    _check_format(op, parsed, ("markdown", "json"), "markdown")
    if "--expect-digest" in parsed.single:
        v = parsed.single["--expect-digest"]
        if not _DIGEST_RE.match(v):
            raise CliArgError(op, f"--expect-digestの値が不正です: {v}")
    if "--workspace" in parsed.single:
        _check_workspace_value(op, parsed.single["--workspace"])
    for v in parsed.repeat.get("--expand", []):
        if not lex.is_document_id(v, DOCUMENT_ID_ALL):
            raise CliArgError(op, f"--expandの値が不正です: {v}")
    return parsed


@dataclass(frozen=True)
class InfoRequest:
    """操作を始めずに情報だけを書いて終わる起動（Core実行環境・CLI基盤契約 §5.1、ADR-075）。

    ``kind``は``"help"``か``"version"``。``operation``は操作の``--help``のときだけ操作の名前を持つ。
    """

    kind: str
    operation: str | None = None


def detect_info_request(argv: list[str]) -> InfoRequest | None:
    """`--help`と`--version`の起動を、ほかのどの引数の検査よりも前に判定する。

    - 最初の要素が`--help`なら、後に続く要素を見ずに全体の`--help`とする。
    - 最初の要素が公開の操作の名前で、2番目以降のいずれかの要素が`--help`と完全に一致すれば、その操作の`--help`とする。
      ほかの引数不正（未知のオプション、値の不足、重複、空文字列、`--name=value`）より優先し、`--help`の反復も許す。
      `--help=1`のような完全に一致しない要素は対象にしない。
    - 引数列が`--version`の1要素だけなら`--version`とする。ほかの要素を伴えば対象にしない。

    どれにも当たらなければ``None``を返し、呼び出し側は今までどおり:func:`parse_argv`で検査する。
    """
    if not argv:
        return None
    first = argv[0]
    if first == "--help":
        return InfoRequest("help")
    if first in OPERATIONS and "--help" in argv[1:]:
        return InfoRequest("help", first)
    if first == "--version" and len(argv) == 1:
        return InfoRequest("version")
    return None


def parse_argv(argv: list[str]) -> ParsedArgs:
    if not argv:
        raise CliArgError("(no-operation)", "操作を指定してください")
    op = argv[0]
    if op not in OPERATIONS:
        raise CliArgError("(no-operation)", f"未知の操作です: {op}")
    rest = argv[1:]
    if op == "doctor":
        return parse_doctor(rest)
    if op == "check":
        return parse_check(rest)
    if op == "verify":
        return parse_verify(rest)
    if op == "index":
        return parse_index(rest)
    return parse_context(rest)
