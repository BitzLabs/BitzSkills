"""REQ-008 の語の求め方（ArchCheck と BranchCoverageCheck が共有する）。

REQ-008 の「本REQで使う語」の次の語を、標準ライブラリだけで求める。

- 設定: `load_config`（形の検査）と `check_listed_modules`（列挙したモジュールの実在）
- 検査の対象のファイル: `target_files`
- モジュールの名前: `module_name`
- 基準版: `resolve_base`（既定の値を持たない）
- 変えた行: `changed_lines`
- 関数の範囲: `function_ranges`
- 変えた行の分岐の論理行: `logical_lines`、`logical_line_of`
- import と import の辺: `collect_imports`、`import_edges`
- 循環: `strongly_connected_components`、`cycles`

2つの検査の入口（`main`）が想定外の例外を書く処理（`write_unexpected_error`）も、ここに1つ置く。

Git は子のプロセスとして固定の引数で起動し、シェルを介さない。利用者の Git の `diff.*` の設定と
`.gitattributes` の差分の属性に結果が左右されないように、差分の取り方を引数で固定する（`git_diff_argv`）。
"""

from __future__ import annotations

import ast
import bisect
from dataclasses import dataclass, field
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import tokenize
import traceback

CONFIG_SCHEMA_VERSION = "1.0"
PACKAGE_KEYS = {"name", "path", "pureCore", "cycleExceptions"}
GIT_TIMEOUT = 300

# 利用者の環境変数のうち、差分の出力を変えうるもの。Git を起動するときに除く。
_GIT_ENV_REMOVED = ("GIT_EXTERNAL_DIFF", "GIT_DIFF_OPTS", "GIT_DIFF_PATH_COUNTER", "GIT_DIFF_PATH_TOTAL")


class ConfigError(Exception):
    """設定がないか、読めないか、形に合わないか、パッケージのディレクトリがないか、列挙したモジュールがパッケージにない。"""


class GitError(Exception):
    """Git を使えないか、基準版を解決できないか、Git の出力を解釈できない。"""


class SourceError(Exception):
    """検査の対象のファイルを読めないか、構文解析できない。"""

    def __init__(self, path: str, reason: str):
        super().__init__(f"{path}: {reason}")
        self.path = path
        self.reason = reason


# ---------------------------------------------------------------- 想定外の例外


def write_unexpected_error(error: Exception, stderr) -> None:
    """想定外の例外の型と文、起きたファイルと行の番号を、traceback の形で書く（REQ-008 の AC-21、AC-22）。"""
    lines = ["エラー: 想定外の例外が起きました（終了コード2）\n", *traceback.format_exception(error)]
    print("".join(lines), end="", file=stderr)


# ---------------------------------------------------------------- 設定


@dataclass(frozen=True)
class PackageConfig:
    name: str
    path: str  # リポジトリのルートからの POSIX の相対パス
    pure_core: tuple[str, ...]
    cycle_exceptions: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Config:
    packages: tuple[PackageConfig, ...]


def _string_list(value, where: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) and item for item in value):
        raise ConfigError(f"{where} が空でない文字列の配列ではありません")
    if len(set(value)) != len(value):
        raise ConfigError(f"{where} に同じモジュールが重複しています")
    return value


def _is_module_name(name: str) -> bool:
    return all(part.isidentifier() for part in name.split("."))


def load_config(path: Path) -> Config:
    """設定を読み、形を確かめる。パッケージのディレクトリの実在は `check_package_directories` で確かめる。"""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ConfigError(f"設定がありません: {path}") from None
    except (OSError, UnicodeDecodeError) as error:
        raise ConfigError(f"設定を読めません: {path}: {error}") from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ConfigError(f"設定を JSON として読めません: {path}: {error}") from None
    if not isinstance(data, dict) or set(data) != {"schemaVersion", "packages"}:
        raise ConfigError("設定の最上位は、schemaVersion と packages だけを持つオブジェクトでなければなりません")
    if data["schemaVersion"] != CONFIG_SCHEMA_VERSION:
        raise ConfigError(f"設定の schemaVersion が {CONFIG_SCHEMA_VERSION} ではありません: {data['schemaVersion']!r}")
    packages = data["packages"]
    if not isinstance(packages, list) or not packages:
        raise ConfigError("設定の packages が空でない配列ではありません")
    result: list[PackageConfig] = []
    for index, package in enumerate(packages):
        where = f"packages[{index}]"
        if not isinstance(package, dict) or set(package) != PACKAGE_KEYS:
            raise ConfigError(f"{where} は {', '.join(sorted(PACKAGE_KEYS))} だけを持つオブジェクトでなければなりません")
        name = package["name"]
        if not isinstance(name, str) or not name.isidentifier():
            raise ConfigError(f"{where}.name が最上位のパッケージの名前ではありません: {name!r}")
        raw_path = package["path"]
        if not isinstance(raw_path, str) or not raw_path:
            raise ConfigError(f"{where}.path が空でない文字列ではありません")
        posix = PurePosixPath(raw_path)
        if posix.is_absolute() or ".." in posix.parts or "\\" in raw_path:
            raise ConfigError(f"{where}.path はリポジトリのルートからの相対パスで、.. を含めません: {raw_path!r}")
        normalized = posix.as_posix()
        if normalized == ".":
            raise ConfigError(f"{where}.path にリポジトリのルートは指定できません")
        pure_core = _string_list(package["pureCore"], f"{where}.pureCore")
        exceptions_value = package["cycleExceptions"]
        if not isinstance(exceptions_value, list):
            raise ConfigError(f"{where}.cycleExceptions が配列ではありません")
        exceptions = tuple(
            tuple(_string_list(item, f"{where}.cycleExceptions[{i}]")) for i, item in enumerate(exceptions_value))
        for i, exception in enumerate(exceptions):
            if not exception:
                raise ConfigError(f"{where}.cycleExceptions[{i}] が空の配列です")
        for module in [*pure_core, *(m for e in exceptions for m in e)]:
            if not _is_module_name(module) or not (module == name or module.startswith(name + ".")):
                raise ConfigError(f"{where} にパッケージ {name} にないモジュールを列挙しています: {module}")
        result.append(PackageConfig(name, normalized, tuple(pure_core), exceptions))
    names = [p.name for p in result]
    if len(set(names)) != len(names):
        raise ConfigError("設定に同じ名前のパッケージが重複しています")
    paths = [PurePosixPath(p.path) for p in result]
    for a in paths:
        for b in paths:
            if a is not b and (a == b or a in b.parents):
                raise ConfigError(f"設定のパッケージのディレクトリが重なっています: {a} と {b}")
    return Config(tuple(result))


def check_package_directories(root: Path, config: Config) -> None:
    for package in config.packages:
        directory = root / package.path
        if not directory.is_dir():
            raise ConfigError(f"パッケージ {package.name} のディレクトリがありません: {package.path}")


def check_listed_modules(package: PackageConfig, modules: set[str], *, cycle_exceptions: bool = True) -> None:
    """純粋核（と循環の例外）に列挙したモジュールが、パッケージの検査の対象のファイルにあることを確かめる。"""
    listed = list(package.pure_core)
    if cycle_exceptions:
        listed += [m for exception in package.cycle_exceptions for m in exception]
    missing = sorted({m for m in listed if m not in modules})
    if missing:
        raise ConfigError(f"パッケージ {package.name} にないモジュールを列挙しています: {', '.join(missing)}")


# ---------------------------------------------------------------- Git


def git_environment() -> dict[str, str]:
    environment = dict(os.environ)
    for name in _GIT_ENV_REMOVED:
        environment.pop(name, None)
    environment["GIT_TERMINAL_PROMPT"] = "0"
    return environment


def run_git(root: Path | None, args: list[str], *, cwd: Path | None = None) -> bytes:
    argv = ["git", "-c", "core.quotePath=false", "--literal-pathspecs"]
    if root is not None:
        argv += ["-C", str(root)]
    argv += args
    try:
        completed = subprocess.run(argv, cwd=cwd, env=git_environment(), capture_output=True,
                                   timeout=GIT_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GitError(f"Git を起動できません: {error}") from None
    if completed.returncode != 0:
        message = completed.stderr.decode("utf-8", "replace").strip()
        raise GitError(f"git {' '.join(args[:2])} が終了コード {completed.returncode} で終わりました: {message}")
    return completed.stdout


def git_root(cwd: Path) -> Path:
    """作業ディレクトリを含む Git の作業ツリーのルート。"""
    output = run_git(None, ["rev-parse", "--show-toplevel"], cwd=cwd)
    text = os.fsdecode(output.rstrip(b"\n"))
    if not text:
        raise GitError("Git の作業ツリーのルートを求められません")
    return Path(text)


def resolve_base(root: Path, base: str | None) -> str:
    """基準版をコミットの ID に解決する。指定がなければ GitError（既定の値を持たない）。"""
    if base is None or not base.strip():
        raise GitError("基準版（--base）を指定していません")
    try:
        output = run_git(root, ["rev-parse", "--verify", "--quiet", "--end-of-options", f"{base}^{{commit}}"])
    except GitError:
        raise GitError(f"基準版を解決できません: {base}") from None
    commit = output.decode("ascii", "replace").strip()
    if not re.fullmatch(r"[0-9a-f]{40,64}", commit):
        raise GitError(f"基準版を解決できません: {base}")
    return commit


# ---------------------------------------------------------------- 検査の対象のファイルとモジュールの名前


@dataclass(frozen=True)
class TargetFile:
    path: str  # リポジトリのルートからの POSIX の相対パス
    module: str
    is_init: bool
    tracked: bool


def module_name(package_name: str, relative: PurePosixPath) -> str:
    """パッケージのディレクトリからの相対パスをモジュールの名前に直す（`__init__.py` はパッケージの名前）。"""
    parts = list(relative.parts)
    last = parts.pop()
    if last != "__init__.py":
        parts.append(last[: -len(".py")])
    return ".".join([package_name, *parts])


def _ls_files(root: Path, args: list[str], package_path: str) -> list[str]:
    output = run_git(root, ["ls-files", "-z", *args, "--", package_path])
    return [os.fsdecode(item) for item in output.split(b"\0") if item]


def target_files(root: Path, package: PackageConfig) -> list[TargetFile]:
    """パッケージの検査の対象のファイル（追跡しているものと、追跡していないが除外されないもの）。"""
    tracked = set(_ls_files(root, ["--cached"], package.path))
    untracked = set(_ls_files(root, ["--others", "--exclude-standard"], package.path)) - tracked
    base = PurePosixPath(package.path)
    result: list[TargetFile] = []
    for path in sorted(tracked | untracked):
        posix = PurePosixPath(path)
        if posix.suffix != ".py" or "__pycache__" in posix.parts:
            continue
        try:
            relative = posix.relative_to(base)
        except ValueError:
            continue
        if not (root / path).is_file():  # 作業ツリーにないもの（削除したもの）を除く
            continue
        result.append(TargetFile(path, module_name(package.name, relative), posix.name == "__init__.py",
                                 path in tracked))
    return result


def read_source(root: Path, target: TargetFile) -> bytes:
    try:
        return (root / target.path).read_bytes()
    except OSError as error:
        raise SourceError(target.path, f"読めません: {error}") from None


def parse_source(path: str, source: bytes) -> ast.Module:
    try:
        return ast.parse(source, filename=path)
    except SyntaxError as error:
        raise SourceError(path, f"構文解析できません（{error.lineno} 行）: {error.msg}") from None
    except (ValueError, UnicodeDecodeError) as error:
        raise SourceError(path, f"構文解析できません: {error}") from None
    except (RecursionError, MemoryError) as error:  # 式の入れ子が深すぎるソース。文が空のことがあるので型も書く
        raise SourceError(path, f"構文解析できません: {type(error).__name__}: {error}") from None


def line_count(source: bytes) -> int:
    """Git と同じく改行（LF）で数えた行の数。内容が空なら0。"""
    if not source:
        return 0
    return source.count(b"\n") + (0 if source.endswith(b"\n") else 1)


# ---------------------------------------------------------------- 変えた行


def git_diff_argv(base_commit: str, package_path: str) -> list[str]:
    """変えた行を求める差分の引数。利用者の `diff.*` の設定と `.gitattributes` の差分の属性を引数で打ち消す。"""
    return [
        "-c", "diff.renames=true", "-c", "diff.relative=false",
        "diff", "--no-color", "--no-ext-diff", "--no-textconv", "--text", "--no-relative",
        "--diff-algorithm=myers", "--no-indent-heuristic", "--inter-hunk-context=0",
        "--find-renames=50%", "-l0", "--ignore-submodules=all",
        "--src-prefix=a/", "--dst-prefix=b/", "--unified=0",
        base_commit, "--", package_path,
    ]


_HUNK = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_UNQUOTE_ESCAPES = {ord("a"): 7, ord("b"): 8, ord("t"): 9, ord("n"): 10, ord("v"): 11, ord("f"): 12,
                    ord("r"): 13, ord('"'): 34, ord("\\"): 92}


def _unquote_c(text: bytes) -> bytes:
    """Git が引用符で囲んだパス（C の形の脱出）を元に戻す。"""
    if not (len(text) >= 2 and text.startswith(b'"') and text.endswith(b'"')):
        raise GitError(f"Git の差分のパスを解釈できません: {text!r}")
    body = text[1:-1]
    out = bytearray()
    index = 0
    while index < len(body):
        byte = body[index]
        if byte != 0x5C:
            out.append(byte)
            index += 1
            continue
        index += 1
        if index >= len(body):
            raise GitError(f"Git の差分のパスを解釈できません: {text!r}")
        escape = body[index]
        if escape in _UNQUOTE_ESCAPES:
            out.append(_UNQUOTE_ESCAPES[escape])
            index += 1
        elif 0x30 <= escape <= 0x37:
            digits = body[index:index + 3]
            if len(digits) != 3 or not all(0x30 <= d <= 0x37 for d in digits):
                raise GitError(f"Git の差分のパスを解釈できません: {text!r}")
            out.append(int(digits, 8))
            index += 3
        else:
            raise GitError(f"Git の差分のパスを解釈できません: {text!r}")
    return bytes(out)


def _new_path(line: bytes) -> str | None:
    """`+++ ` の行から作業ツリーの側のパスを取り出す（削除したファイルは None）。"""
    name = line[4:]
    if name == b"/dev/null":
        return None
    if name.startswith(b'"'):
        name = _unquote_c(name)
    elif name.endswith(b"\t"):  # パスに空白があると、Git は行の終わりにタブを足す
        name = name[:-1]
    if not name.startswith(b"b/"):
        raise GitError(f"Git の差分のパスを解釈できません: {line!r}")
    return os.fsdecode(name[2:])


@dataclass
class DiffHunk:
    new_start: int
    new_count: int


def parse_diff(output: bytes) -> dict[str, list[DiffHunk]]:
    """`--unified=0` の差分を、作業ツリーの側のパスごとの塊に分ける。塊の中身の行は数で読み飛ばす。"""
    result: dict[str, list[DiffHunk]] = {}
    lines = output.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    current: str | None = None
    in_file = False
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if line.startswith(b"diff --git "):
            current, in_file = None, True
            continue
        if not in_file:
            raise GitError(f"Git の差分を解釈できません: {line[:80]!r}")
        if line.startswith(b"+++ "):
            current = _new_path(line)
            continue
        match = _HUNK.match(line)
        if match is None:
            continue  # index、mode、rename、similarity、--- などの見出しの行
        old_count = 1 if match.group(2) is None else int(match.group(2))
        new_start = int(match.group(3))
        new_count = 1 if match.group(4) is None else int(match.group(4))
        if current is not None:
            result.setdefault(current, []).append(DiffHunk(new_start, new_count))
        removed = added = 0
        while removed < old_count or added < new_count or (index < len(lines) and lines[index].startswith(b"\\")):
            if index >= len(lines):
                raise GitError("Git の差分の塊が途中で終わっています")
            body = lines[index]
            index += 1
            if body.startswith(b"-"):
                removed += 1
            elif body.startswith(b"+"):
                added += 1
            elif body.startswith(b"\\"):
                continue
            else:
                raise GitError(f"Git の差分の塊を解釈できません: {body[:80]!r}")
        if removed != old_count or added != new_count:
            raise GitError("Git の差分の塊の行の数が見出しと合いません")
    return result


def hunk_changed_lines(hunk: DiffHunk, total_lines: int) -> set[int]:
    """塊から変えた行を求める。削除だけの塊は、削除した位置の直前と直後の行とする。"""
    if hunk.new_count > 0:
        return set(range(hunk.new_start, hunk.new_start + hunk.new_count))
    # 削除だけの塊: new_start は削除した位置の直前の行（先頭なら0）
    return {line for line in (hunk.new_start, hunk.new_start + 1) if 1 <= line <= total_lines}


def changed_lines(root: Path, base_commit: str, package: PackageConfig,
                  targets: list[TargetFile]) -> dict[str, set[int]]:
    """パッケージの検査の対象のファイルごとの変えた行（空の集合も含む）。ファイルを読めなければ SourceError。"""
    output = run_git(root, git_diff_argv(base_commit, package.path))
    hunks = parse_diff(output)
    result: dict[str, set[int]] = {}
    for target in targets:
        total = line_count(read_source(root, target)) if (root / target.path).is_file() else 0
        if not target.tracked:
            lines = set(range(1, total + 1))  # 追跡していないファイルは、改名の対応付けに使わず、すべての行
        else:
            lines = set()
            for hunk in hunks.get(target.path, []):
                lines |= hunk_changed_lines(hunk, total)
        result[target.path] = lines
    return result


# ---------------------------------------------------------------- 関数の範囲


@dataclass(frozen=True)
class FunctionRange:
    qualname: str
    lineno: int  # def（async def）の行
    start: int  # デコレーターの最初の行
    end: int  # 本体の最後の行
    node: ast.AST = field(compare=False, repr=False)


def function_ranges(tree: ast.Module) -> list[FunctionRange]:
    """すべての関数（入れ子とメソッドを含む）の範囲。"""
    result: list[FunctionRange] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualname = f"{prefix}{child.name}"
                start = min([child.lineno, *(d.lineno for d in child.decorator_list)])
                result.append(FunctionRange(qualname, child.lineno, start, child.end_lineno or child.lineno, child))
                visit(child, f"{qualname}.<locals>.")
            elif isinstance(child, ast.ClassDef):
                visit(child, f"{prefix}{child.name}.")
            else:
                visit(child, prefix)

    visit(tree, "")
    return result


# ---------------------------------------------------------------- 論理行（変えた行の分岐）


@dataclass(frozen=True)
class LogicalLine:
    """論理行。`start` から `end` までの行（両端を含む）。`header` は複合文の節のヘッダーか。"""

    start: int
    end: int
    header: bool

    def lines(self) -> set[int]:
        return set(range(self.start, self.end + 1))


_SKIPPED_TOKENS = {tokenize.ENCODING, tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT,
                   tokenize.DEDENT, tokenize.ENDMARKER}
_OPENING, _CLOSING = set("([{"), set(")]}")
_HEADER_KEYWORDS = {
    ast.If: ("if", "elif"), ast.For: ("for",), ast.AsyncFor: ("async",), ast.While: ("while",),
    ast.With: ("with",), ast.AsyncWith: ("async",), ast.Try: ("try",), ast.TryStar: ("try",),
    ast.Match: ("match",), ast.FunctionDef: ("def",), ast.AsyncFunctionDef: ("async",),
    ast.ClassDef: ("class",), ast.ExceptHandler: ("except",),
}


class _Tokens:
    """構文解析できたソースの字句（改行、注釈、字下げの字句を除く）。"""

    def __init__(self, path: str, source: bytes):
        try:
            self.tokens = [t for t in tokenize.tokenize(io.BytesIO(source).readline) if t.type not in _SKIPPED_TOKENS]
        except (tokenize.TokenError, SyntaxError, UnicodeDecodeError) as error:
            raise SourceError(path, f"字句に分けられません: {error}") from None
        self.path = path
        self.first_on_line: dict[int, int] = {}
        for index, token in enumerate(self.tokens):
            self.first_on_line.setdefault(token.start[0], index)
        self.start_lines = [token.start[0] for token in self.tokens]

    def keyword_at_line(self, line: int, keywords: tuple[str, ...]) -> int:
        """`line` の行の最初の字句（節の始まりの予約語）の位置。"""
        index = self.first_on_line.get(line)
        if index is None or self.tokens[index].string not in keywords:
            raise SourceError(self.path, f"{line} 行に {'/'.join(keywords)} の節の始まりがありません")
        return index

    def keyword_after_line(self, line: int, keyword: str) -> int:
        """`line` の行より後の最初の字句（`else`、`finally`、`case`）の位置。"""
        index = bisect.bisect_right(self.start_lines, line)
        if index < len(self.tokens):
            token = self.tokens[index]
            if token.type == tokenize.NAME and token.string == keyword:
                return index
        raise SourceError(self.path, f"{line} 行の後に {keyword} の節の始まりがありません")

    def header_end(self, start: int) -> int:
        """`start` の字句から始まるヘッダーを終える `:`（括弧と lambda の中のものを除く）の行。"""
        depth = 0
        lambdas: list[int] = []
        for token in self.tokens[start:]:
            if token.type == tokenize.NAME and token.string == "lambda":
                lambdas.append(depth)
            elif token.type == tokenize.OP:
                if token.string in _OPENING:
                    depth += 1
                elif token.string in _CLOSING:
                    depth -= 1
                elif token.string == ":":
                    if lambdas and lambdas[-1] == depth:
                        lambdas.pop()
                    elif depth == 0:
                        return token.start[0]
        raise SourceError(self.path, f"{self.tokens[start].start[0]} 行のヘッダーの終わりがありません")


def logical_lines(path: str, tree: ast.Module, source: bytes) -> list[LogicalLine]:
    """REQ-008 の「変えた行の分岐」の論理行をすべて求める。

    単純な文はその文のすべての行。複合文は、節（`if`、`elif`、`else`、`for`、`while`、`try`、`except`、
    `finally`、`with`、`match`、`case`、`def`、`class` など）ごとのヘッダーの行（節の始まりの字句から、
    ヘッダーを終える `:` の行まで）で、本体の行とほかの節のヘッダーの行は含めない。
    デコレーターは、それぞれ単純な文と同じく、その式のすべての行とする。
    """
    tokens = _Tokens(path, source)
    result: list[LogicalLine] = []

    def header_at(line: int, keywords: tuple[str, ...]) -> int:
        index = tokens.keyword_at_line(line, keywords)
        end = tokens.header_end(index)
        result.append(LogicalLine(line, end, True))
        return end

    def header_after(line: int, keyword: str) -> int:
        index = tokens.keyword_after_line(line, keyword)
        start = tokens.tokens[index].start[0]
        end = tokens.header_end(index)
        result.append(LogicalLine(start, end, True))
        return end

    def is_elif(node: ast.If) -> bool:
        index = tokens.first_on_line.get(node.lineno)
        return index is not None and tokens.tokens[index].string == "elif"

    def visit_body(statements: list[ast.stmt]) -> None:
        for statement in statements:
            visit(statement)

    def visit(node: ast.stmt) -> None:
        keywords = _HEADER_KEYWORDS.get(type(node))
        if keywords is None:
            result.append(LogicalLine(node.lineno, node.end_lineno or node.lineno, False))
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for decorator in node.decorator_list:
                result.append(LogicalLine(decorator.lineno, decorator.end_lineno or decorator.lineno, False))
        end = header_at(node.lineno, keywords)
        if isinstance(node, ast.Match):
            previous = end
            for case in node.cases:
                header_after(previous, "case")
                visit_body(case.body)
                previous = case.body[-1].end_lineno or previous
            return
        visit_body(node.body)
        last = node.body[-1].end_lineno
        if isinstance(node, (ast.Try, ast.TryStar)):
            for handler in node.handlers:
                header_at(handler.lineno, ("except",))
                visit_body(handler.body)
                last = handler.body[-1].end_lineno
        orelse = getattr(node, "orelse", [])
        if orelse:
            if isinstance(node, ast.If) and len(orelse) == 1 and isinstance(orelse[0], ast.If) and is_elif(orelse[0]):
                visit(orelse[0])
            else:
                header_after(last, "else")
                visit_body(orelse)
            last = orelse[-1].end_lineno
        if isinstance(node, (ast.Try, ast.TryStar)) and node.finalbody:
            header_after(last, "finally")
            visit_body(node.finalbody)

    visit_body(tree.body)
    return sorted(result, key=lambda item: (item.start, item.end, item.header))


def logical_line_of(lines: list[LogicalLine], lineno: int) -> set[int]:
    """分岐の起点の行 `lineno` が属する論理行。

    coverage は複数の行にわたる文の行を最初の行に直すので、起点の行は節のヘッダーの最初の行になる。
    ヘッダーに属さない行（ふつうは起こらない）は、その行を含む単純な文の行を合わせたものとし、
    どの文にも属さなければその行だけとする。
    """
    for line in lines:
        if line.header and line.start <= lineno <= line.end:
            return line.lines()
    simple = set()
    for line in lines:
        if not line.header and line.start <= lineno <= line.end:
            simple |= line.lines()
    return simple or {lineno}


# ---------------------------------------------------------------- import と import の辺


@dataclass(frozen=True)
class ImportStatement:
    lineno: int
    level: int  # 0 は絶対の形
    module: str | None  # `import a.b` では a.b、`from x import y` では x（相対の `from . import y` は None）
    names: tuple[str, ...]  # `from ... import` の名前（`import a.b` では空）
    is_from: bool


def _is_type_checking(test: ast.expr) -> bool:
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    return (isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
            and isinstance(test.value, ast.Name) and test.value.id == "typing")


def collect_imports(tree: ast.Module) -> list[ImportStatement]:
    """モジュールのすべての import（関数の中の遅延の import を含む）。

    条件が `TYPE_CHECKING` か `typing.TYPE_CHECKING` だけの `if` 文の本体の中のものは除く。`else` の枝と、
    ほかの形の条件の `if` 文の中のものは除かない。
    """
    result: list[ImportStatement] = []

    def visit(node: ast.AST) -> None:
        if isinstance(node, ast.If) and _is_type_checking(node.test):
            for child in node.orelse:
                visit(child)
            return
        if isinstance(node, ast.Import):
            for alias in node.names:
                result.append(ImportStatement(node.lineno, 0, alias.name, (), False))
        elif isinstance(node, ast.ImportFrom):
            result.append(ImportStatement(node.lineno, node.level, node.module,
                                          tuple(alias.name for alias in node.names), True))
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(tree)
    return sorted(result, key=lambda s: (s.lineno, s.level, s.module or "", s.names))


@dataclass(frozen=True)
class ImportEdge:
    source: str
    target: str
    lineno: int


def _in_package(name: str, package_name: str) -> bool:
    return name == package_name or name.startswith(package_name + ".")


def _absolute_from(statement: ImportStatement, source: str, source_is_init: bool) -> str | None:
    """`from ... import` の `...` を絶対の名前に直す。パッケージの外に出る相対の形は None。"""
    if statement.level == 0:
        return statement.module
    package_parts = source.split(".") if source_is_init else source.split(".")[:-1]
    up = statement.level - 1
    if up >= len(package_parts):
        return None
    base_parts = package_parts[: len(package_parts) - up]
    if statement.module:
        base_parts = [*base_parts, *statement.module.split(".")]
    return ".".join(base_parts)


def import_targets(statement: ImportStatement, source: str, source_is_init: bool,
                   modules: set[str]) -> list[str]:
    """import が名指ししたモジュールの名前（同じパッケージかは問わない）。"""
    if not statement.is_from:
        return [statement.module] if statement.module else []
    base = _absolute_from(statement, source, source_is_init)
    if base is None:
        return []
    targets: list[str] = []
    for name in statement.names:
        candidate = f"{base}.{name}"
        targets.append(candidate if name != "*" and candidate in modules else base)
    return targets


def import_edges(source: str, source_is_init: bool, statements: list[ImportStatement],
                 modules: set[str], package_name: str) -> list[ImportEdge]:
    """同じパッケージのモジュールへの import の辺。暗に実行する親のパッケージの `__init__.py` への辺は張らない。

    辺の先は名指ししたモジュールの名前で、作業ツリーにないモジュールでもそのまま返す（扱いは呼び出し側が決める）。
    """
    edges: list[ImportEdge] = []
    seen: set[tuple[str, int]] = set()
    for statement in statements:
        for target in import_targets(statement, source, source_is_init, modules):
            if _in_package(target, package_name) and (target, statement.lineno) not in seen:
                seen.add((target, statement.lineno))
                edges.append(ImportEdge(source, target, statement.lineno))
    return edges


# ---------------------------------------------------------------- 循環


def strongly_connected_components(graph: dict[str, set[str]]) -> list[list[str]]:
    """強連結成分（Tarjan の方法を反復で書いたもの）。各成分と成分の並びは名前の順。"""
    index_of: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    components: list[list[str]] = []
    counter = 0
    nodes = sorted(set(graph) | {t for targets in graph.values() for t in targets})
    for start in nodes:
        if start in index_of:
            continue
        work: list[tuple[str, list[str]]] = []
        index_of[start] = low[start] = counter
        counter += 1
        stack.append(start)
        on_stack.add(start)
        work.append((start, sorted(graph.get(start, ()))))
        while work:
            node, successors = work[-1]
            if successors:
                successor = successors.pop(0)
                if successor not in index_of:
                    index_of[successor] = low[successor] = counter
                    counter += 1
                    stack.append(successor)
                    on_stack.add(successor)
                    work.append((successor, sorted(graph.get(successor, ()))))
                elif successor in on_stack:
                    low[node] = min(low[node], index_of[successor])
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index_of[node]:
                component: list[str] = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                components.append(sorted(component))
    return sorted(components)


def cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    """2つ以上のモジュールからなる強連結成分。"""
    return [component for component in strongly_connected_components(graph) if len(component) >= 2]
