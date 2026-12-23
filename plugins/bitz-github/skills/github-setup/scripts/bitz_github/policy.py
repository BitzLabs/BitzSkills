"""方針ファイルの検証と、省いた値の補い（規範 §4）。

キーの規則は表 `FIELDS` に宣言し、規範の表と同じ順に並べる。キーは名前の組で扱う。`.` でつないだ文字列で照合すると、
引用符で囲んだキー（`"merge.methods"`）を、表の中のキーと取り違えるためである。
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
import copy
from dataclasses import dataclass
import re
import tomllib
import unicodedata

from bitz_github.problem import Problem, ordered

POLICY_PATH = ".github/bitz-github.toml"
MAX_BYTES = 16 * 1024

LABEL_NAMES = ("bug", "enhancement", "documentation", "question", "needsTriage", "needsInfo", "accepted",
               "duplicate", "wontfix")
OPERATIONS = ("push", "createPullRequest", "updateBranch", "rerunChecks", "merge", "createIssue", "label",
              "replyTemplate", "replyCustom", "closeIssue")
MERGE_METHODS = ("merge", "squash", "rebase")

KeyPath = tuple[str, ...]
# 値の検査。キーの表記と値を受け取り、誤りを順に返す
Check = Callable[[str, object], Iterator[Problem]]

_PREFIX = re.compile(r"[a-z0-9][a-z0-9._-]*/")
_BYPASS_ACTOR = re.compile(r"OrganizationAdmin|DeployKey|(?:RepositoryRole|Team|Integration|User):[1-9][0-9]*")
_LANGUAGE = re.compile(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*")
_TOML_POSITION = re.compile(r"\(at line ([0-9]+), column ([0-9]+)\)")


def _type_problem(key: str, expected: str) -> Problem:
    return Problem("POLICY-TYPE", key, f"{expected}でない")


def _value_problem(key: str, reason: str) -> Problem:
    return Problem("POLICY-VALUE", key, reason)


# ---------------------------------------------------------------- 値の規則


def _boolean(key: str, value: object) -> Iterator[Problem]:
    if type(value) is not bool:
        yield _type_problem(key, "真偽値")


def _integer(low: int, high: int) -> Check:
    def check(key: str, value: object) -> Iterator[Problem]:
        if type(value) is not int:  # bool は int の派生なので、isinstance で比べない
            yield _type_problem(key, "整数")
        elif not low <= value <= high:
            yield _value_problem(key, f"{low}〜{high}の範囲にない")

    return check


def _text(accepts: Callable[[str], object], reason: str) -> Check:
    """文字列の規則。`accepts` は制御文字のない文字列を受け取り、規則に合えば真を返す。"""

    def check(key: str, value: object) -> Iterator[Problem]:
        if not isinstance(value, str):
            yield _type_problem(key, "文字列")
        elif any(unicodedata.category(character) == "Cc" for character in value):
            yield _value_problem(key, "制御文字を含む")
        elif not accepts(value):
            yield _value_problem(key, reason)

    return check


def _choice(*values: str) -> Check:
    return _text(lambda value: value in values, f"{'、'.join(f'`{value}`' for value in values)} のどれでもない")


def _array(item: Check, *, minimum: int = 0, maximum: int | None = None, unique: bool = True) -> Check:
    """配列の規則。重複は、型の合う要素どうしで調べ、後に現れた要素の誤りとする。"""

    def check(key: str, value: object) -> Iterator[Problem]:
        if not isinstance(value, list):
            yield _type_problem(key, "配列")
            return
        if len(value) < minimum:
            yield _value_problem(key, f"要素が{minimum}件以上ない")
        if maximum is not None and len(value) > maximum:
            yield _value_problem(key, f"要素が{maximum}件を超えている")
        first: dict[object, int] = {}
        for index, element in enumerate(value):
            problems = list(item(f"{key}[{index}]", element))
            yield from problems
            if not unique or any(problem.code == "POLICY-TYPE" for problem in problems):
                continue
            earlier = first.setdefault(tuple(element) if isinstance(element, list) else element, index)
            if earlier != index:
                yield _value_problem(f"{key}[{index}]", f"`{key}[{earlier}]` と同じ値である")

    return check


def _command(key: str, value: object) -> Iterator[Problem]:
    yield from _array(_text(lambda _: True, ""), minimum=1, unique=False)(key, value)
    if isinstance(value, list) and value and value[0] == "":
        yield _value_problem(f"{key}[0]", "最初の要素が空である")


def _trimmed(maximum: int) -> Check:
    return _text(lambda value: 1 <= len(value) <= maximum and value == value.strip(),
                 f"前後に空白のない1〜{maximum}文字の文字列でない")


def _is_relative_path(value: str) -> bool:
    return "\\" not in value and not any(part in ("", ".", "..") for part in value.split("/"))


def _is_worktree_directory(value: str) -> bool:
    """`.git` は、大文字と小文字を区別しないファイルシステムでも Git のディレクトリを指さないように、大文字でも除く。"""
    return _is_relative_path(value) and ".git" not in value.lower().split("/")


# ---------------------------------------------------------------- キーの表


@dataclass(frozen=True)
class Field:
    """キーの1つ。`default` は省いたときに補う値で、`None` なら補わない（期待値がないことを保つ）。"""

    check: Check
    required: bool = False
    default: str | None = None


_AUTOMATION = Field(_choice("auto", "ask", "deny"), default="ask")

FIELDS: Mapping[KeyPath, Field] = {
    ("schemaVersion",): Field(_choice("1.0"), required=True),
    ("branch", "prefixes"): Field(
        _array(_text(_PREFIX.fullmatch, "`^[a-z0-9][a-z0-9._-]*/$` に合わない"), minimum=1)),
    ("branch", "nameStyle"): Field(_choice("kebab", "any"), default="any"),
    ("branch", "allowForcePush"): Field(_boolean),
    ("branch", "allowDeletion"): Field(_boolean),
    ("branch", "bypassActors"): Field(_array(_text(
        _BYPASS_ACTOR.fullmatch,
        "`OrganizationAdmin`、`DeployKey`、`RepositoryRole:<番号>`、`Team:<番号>`、`Integration:<番号>`、"
        "`User:<番号>` のどれでもない"))),
    ("branch", "deleteAfterMerge"): Field(_boolean),
    ("worktree", "use"): Field(_choice("when-needed", "always", "never"), default="when-needed"),
    ("worktree", "directory"): Field(_text(
        _is_worktree_directory,
        "メインの作業ツリーのルートからの相対パスでない（空、`.`、`..`、`.git` の成分とバックスラッシュを含められない）"),
        default=".worktrees"),
    ("merge", "methods"): Field(_array(_choice(*MERGE_METHODS), minimum=1)),
    ("merge", "defaultMethod"): Field(_choice(*MERGE_METHODS)),
    ("merge", "requirePullRequest"): Field(_boolean),
    ("merge", "requireUpToDate"): Field(_boolean),
    ("merge", "requiredApprovals"): Field(_integer(0, 10)),
    ("merge", "requiredChecks"): Field(_array(_trimmed(200))),
    ("verify", "commands"): Field(_array(_command)),
    ("actions", "defaultPermissions"): Field(_choice("read", "write")),
    ("actions", "canApprovePullRequests"): Field(_boolean),
    ("actions", "allowedActions"): Field(_choice("all", "local_only", "selected")),
    ("security", "secretScanning"): Field(_boolean),
    ("security", "pushProtection"): Field(_boolean),
    ("security", "dependencyAlerts"): Field(_boolean),
    ("security", "privateVulnerabilityReporting"): Field(_boolean),
    ("files", "required"): Field(_array(_text(
        _is_relative_path,
        "リポジトリのルートからの相対パスでない（空、`.`、`..` の成分とバックスラッシュを含められない）"), maximum=50)),
    ("issue", "language"): Field(
        _text(lambda value: value == "reporter" or _LANGUAGE.fullmatch(value), "`reporter` でも言語のタグでもない"),
        default="reporter"),
    ("issue", "needsInfoDays"): Field(_integer(1, 365)),
    **{("issue", "labels", name): Field(_trimmed(50)) for name in LABEL_NAMES},
    **{("automation", name): _AUTOMATION for name in OPERATIONS},
}
TABLES: tuple[KeyPath, ...] = tuple(dict.fromkeys(
    path[:length] for path in FIELDS for length in range(1, len(path))))


# 規範の順の、表とキーのすべて
_ORDER: tuple[KeyPath, ...] = tuple(dict.fromkeys(
    path[:length] for path in FIELDS for length in range(1, len(path) + 1)))


def dotted(path: KeyPath) -> str:
    return ".".join(path)


def lookup(document: Mapping[str, object], path: KeyPath) -> object | None:
    """`path` の値を返す。書かれていないか、途中が表でなければ `None` を返す（TOML の値は `None` にならない）。"""
    value: object = document
    for name in path:
        if not isinstance(value, dict) or name not in value:
            return None
        value = value[name]
    return value


# ---------------------------------------------------------------- 検証


def _check_table(document: Mapping[str, object], parent: KeyPath = ()) -> Iterator[Problem]:
    """書かれた表とキーを順に調べる。知らない表の中は調べない。"""
    for name, value in document.items():
        path = (*parent, name)
        if path in FIELDS:
            yield from FIELDS[path].check(dotted(path), value)
        elif path not in TABLES:
            yield Problem("POLICY-KEY-UNKNOWN", dotted(path), "規範にない表かキーである")
        elif isinstance(value, dict):
            yield from _check_table(value, path)
        else:
            yield _type_problem(dotted(path), "表")


def _check_required(document: Mapping[str, object]) -> Iterator[Problem]:
    for path, field in FIELDS.items():
        if field.required and lookup(document, path) is None:
            yield Problem("POLICY-KEY-MISSING", dotted(path), "必須のキーがない")


def _valid_value(document: Mapping[str, object], path: KeyPath) -> object | None:
    """それ自身の規則に合う値だけを返す。組合せの検査に使う。"""
    value = lookup(document, path)
    if value is None or any(FIELDS[path].check(dotted(path), value)):
        return None
    return value


def _check_merge_method(document: Mapping[str, object]) -> Iterator[Problem]:
    if lookup(document, ("merge", "defaultMethod")) is None:
        return
    if lookup(document, ("merge", "methods")) is None:
        yield Problem("POLICY-KEY-MISSING", "merge.methods", "`merge.defaultMethod` を書くなら、このキーも必要である")
        return
    default = _valid_value(document, ("merge", "defaultMethod"))
    methods = _valid_value(document, ("merge", "methods"))
    if default is not None and isinstance(methods, list) and default not in methods:
        yield Problem("POLICY-MERGE-METHOD", "merge.defaultMethod",
                      f"既定の方法 `{default}` が、許可する方法 `merge.methods` に含まれない")


def _check_labels(document: Mapping[str, object]) -> Iterator[Problem]:
    first: dict[str, str] = {}
    for name in LABEL_NAMES:
        value = _valid_value(document, ("issue", "labels", name))
        if not isinstance(value, str):
            continue
        earlier = first.setdefault(value.casefold(), name)
        if earlier != name:
            yield _value_problem(f"issue.labels.{name}",
                                 f"`issue.labels.{earlier}` と、大文字と小文字の違いを除いて同じ値である")


def check_document(document: Mapping[str, object]) -> list[Problem]:
    """TOML を読んだ値の誤りを、分かる限りすべて返す。"""
    return ordered([
        *_check_table(document),
        *_check_required(document),
        *_check_merge_method(document),
        *_check_labels(document),
    ])


def completed(document: Mapping[str, object]) -> dict[str, object]:
    """誤りのない方針に、省いた値を補う。設定の期待値を書くキーは補わない。キーは規範の順に並べる。"""
    result: dict[str, object] = {}
    for path in _ORDER:
        value = lookup(document, path)
        if path in FIELDS:
            value = FIELDS[path].default if value is None else copy.deepcopy(value)
        elif value is not None:
            value = {}  # 書かれた表は、中のキーがなくても残す
        if value is not None:
            _put(result, path, value)
    return result


def _put(result: dict[str, object], path: KeyPath, value: object) -> None:
    table = result
    for name in path[:-1]:
        table = table.setdefault(name, {})  # type: ignore[assignment]
    table[path[-1]] = value


# ---------------------------------------------------------------- 内容の読み取り


def _toml_problem(error: BaseException) -> Problem:
    """TOML の誤り。例外の文には方針の内容が入ることがあるので写さず、行と列だけを取り出す。"""
    position = _TOML_POSITION.search(str(error))
    where = f"（{position.group(1)}行{position.group(2)}列）" if position else ""
    return Problem("POLICY-TOML", None, f"TOML として読めない{where}")


def read_policy(content: bytes) -> dict[str, object] | list[Problem]:
    """方針ファイルの内容を検証し、省いた値を補った方針か、誤りの一覧を返す。"""
    if len(content) > MAX_BYTES:
        return [too_large()]
    if content.startswith(b"\xef\xbb\xbf"):
        return [Problem("POLICY-ENCODING", None, "先頭に BOM がある")]
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return [Problem("POLICY-ENCODING", None, "UTF-8 として読めない")]
    try:
        document = tomllib.loads(text)
    except (ValueError, RecursionError) as error:  # 桁の多すぎる整数は ValueError、深すぎる入れ子は RecursionError になる
        return [_toml_problem(error)]
    problems = check_document(document)
    return problems if problems else completed(document)


def too_large() -> Problem:
    return Problem("POLICY-TOO-LARGE", None, "16 KiB を超えている")


def policy_lines(policy: Mapping[str, object], parent: KeyPath = ()) -> Sequence[tuple[str, object]]:
    """方針の値を、`merge.methods` のようなキーの表記と値の組にする。"""
    lines: list[tuple[str, object]] = []
    for name, value in policy.items():
        if isinstance(value, dict):
            lines += policy_lines(value, (*parent, name))
        else:
            lines.append((dotted((*parent, name)), value))
    return lines
