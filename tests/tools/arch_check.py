"""ArchCheck: 純粋核の依存の向き、import の循環、変えた関数の複雑度を検査する（REQ-008 の AC-01〜12、AC-21）。

`uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base <基準版> --config tests/tools/arch-config.json`

- 違反（純粋核の依存の向き、例外に当たらない循環）と、例外に当たる循環は標準出力に書く
- 警告（古くなった循環の例外、変えた関数の複雑度と引数の数）と異常の理由は標準エラー出力に書く
- 終了コード: 違反が0件なら0、1件以上なら1、引数・設定・Git・ruff・構文解析の異常か想定外の例外なら2
- 異常があっても、求められる違反は標準出力に書いてから終了コード2で終わる。基準版を指定していないか
  解決できない、基準版との差分を Git で求められない、ruff の異常では、純粋核の依存の向きと循環（基準版と
  ruff によらない）を報告し、変えた関数の複雑度と引数の数は検査しない。最後の集計の行は「異常があります」で
  始め、正常の集計の行（`ArchCheck: 違反 …`）と見分けられるようにする
- 検査の対象のファイルを読めないか構文解析できない場合は、ほかのモジュールの純粋核の依存の向きの違反
  （そのモジュール自身の import とモジュールの名前の集合だけで決まる）を報告し、そのファイルのパッケージの
  循環、例外に当たる循環、古くなった例外の警告は書かない（そのファイルの辺が欠けると、循環とその例外の
  当たり外れが決まらないため）。循環のグラフはパッケージごとに閉じているので、ほかのパッケージの循環は報告する。
  読めないファイル自身が純粋核のモジュールでも、その違反は求められないので書かない
- 設定の異常、Git の作業ツリーのルートか検査の対象のファイルを求められない場合は、標準出力に何も書かない
- 想定外の例外（AC-21）では、例外の型と文、起きたファイルと行の番号を標準エラー出力に書く。集計の行は書かず、
  違反の報告はそろわないことがある。`--help` の `SystemExit` と利用者の中断（`KeyboardInterrupt`）は捕まえない

基準版は既定の値を持たない。作業ディレクトリを含む Git の作業ツリーのルートを、設定のパスの基準にする。
REQ-008 の語の求め方は `changed_lines.py` に置く（BranchCoverageCheck と共有する）。
"""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tokenize

sys.path.insert(0, str(Path(__file__).resolve().parent))

import changed_lines as cl  # noqa: E402

RUFF_VERSION = "0.17.8"
MAX_COMPLEXITY = 10
SPLIT_COMPLEXITY = 15
MAX_ARGS = 5
IO_MODULES = ("subprocess", "socket", "shutil", "tempfile")
RUFF_TIMEOUT = 600
EXIT_OK, EXIT_VIOLATION, EXIT_ERROR = 0, 1, 2

_C901 = re.compile(r"^`(?P<name>[^`]+)` is too complex \((?P<value>\d+) > (?P<limit>\d+)\)$")
_PLR0913 = re.compile(r"^Too many parameters in function definition \((?P<value>\d+) > (?P<limit>\d+)\)$")


class RuffError(Exception):
    """ruff を起動できないか、版が違うか、異常終了したか、出力を解釈できない。"""


class _ArgumentError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):  # 終了コード2で終わることを、呼び出し側で扱えるようにする
        raise _ArgumentError(message)


@dataclass
class Module:
    package: cl.PackageConfig
    target: cl.TargetFile
    tree: ast.Module
    source: bytes


@dataclass(frozen=True)
class Finding:
    path: str
    qualname: str
    lineno: int
    code: str
    value: int


def default_ruff_command() -> list[str]:
    return [sys.executable, "-m", "ruff"]


def _run_ruff(command: list[str], args: list[str], root: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run([*command, *args], cwd=root, capture_output=True,
                              timeout=RUFF_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuffError(f"ruff を起動できません: {error}") from None


def _decode_output(output: bytes) -> str:
    """ruff の標準出力を UTF-8 として読む。読めなければ、解釈できない出力とする。"""
    try:
        return output.decode("utf-8")
    except UnicodeDecodeError as error:
        raise RuffError(f"ruff の出力を UTF-8 として解釈できません: {error}") from None


def check_ruff_version(command: list[str], root: Path) -> None:
    completed = _run_ruff(command, ["--version"], root)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).decode("utf-8", "replace").strip()
        raise RuffError(f"ruff を起動できません（終了コード {completed.returncode}）: {detail}")
    output = _decode_output(completed.stdout)
    match = re.fullmatch(r"ruff (\S+)\s*", output)
    if match is None:
        raise RuffError(f"ruff の版の出力を解釈できません: {output.strip()!r}")
    if match.group(1) != RUFF_VERSION:
        raise RuffError(f"ruff の版が {RUFF_VERSION} ではありません: {match.group(1)}")


def ruff_argv(paths: list[str]) -> list[str]:
    return [
        "check", "--isolated", "--ignore-noqa", "--no-cache", "--no-fix",
        "--select", "C901,PLR0913",
        "--config", f"lint.mccabe.max-complexity={MAX_COMPLEXITY}",
        "--config", f"lint.pylint.max-args={MAX_ARGS}",
        "--target-version", f"py3{sys.version_info.minor}",
        "--output-format", "json",
        "--", *paths,
    ]


def run_ruff(command: list[str], root: Path, paths: list[str]) -> list[dict]:
    completed = _run_ruff(command, ruff_argv(paths), root)
    if completed.returncode not in (0, 1):
        detail = completed.stderr.decode("utf-8", "replace").strip()
        raise RuffError(f"ruff が異常終了しました（終了コード {completed.returncode}）: {detail}")
    try:
        data = json.loads(_decode_output(completed.stdout))
    except json.JSONDecodeError as error:
        raise RuffError(f"ruff の出力を JSON として解釈できません: {error}") from None
    if not isinstance(data, list):
        raise RuffError("ruff の出力が配列ではありません")
    if completed.returncode == 1 and not data:
        raise RuffError("ruff が終了コード1で終わりましたが、指摘がありません")
    if completed.returncode == 0 and data:
        raise RuffError("ruff が終了コード0で終わりましたが、指摘があります")
    return data


def _name_rows(source: bytes, functions: list[cl.FunctionRange]) -> dict[int, list[cl.FunctionRange]]:
    """関数の名前の字句がある行ごとの関数（ruff は名前の位置を報告する）。"""
    # 構文解析できたソースなので、宣言した符号化で読める
    encoding, _ = tokenize.detect_encoding(io.BytesIO(source).readline)
    text = source.decode(encoding).removeprefix("\ufeff")
    tokens = [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.NAME]
    rows: dict[int, list[cl.FunctionRange]] = {}
    for function in functions:
        for position, token in enumerate(tokens):
            if token.start[0] >= function.lineno and token.string == "def":
                if position + 1 < len(tokens):
                    name_token = tokens[position + 1]
                    rows.setdefault(name_token.start[0], []).append(function)
                break
    return rows


def interpret_findings(data: list[dict], root: Path, modules: dict[str, Module]) -> list[Finding]:
    """ruff の指摘を、検査の対象のファイルの関数に対応付ける。対応付けられない指摘は解釈できない出力とする。"""
    by_absolute = {str((root / path).resolve()): path for path in modules}
    name_rows: dict[str, dict[int, list[cl.FunctionRange]]] = {}
    findings: list[Finding] = []
    for entry in data:
        try:
            code = entry["code"]
            message = entry["message"]
            filename = entry["filename"]
            row = entry["location"]["row"]
        except (KeyError, TypeError):
            raise RuffError(f"ruff の指摘を解釈できません: {entry!r}") from None
        if not isinstance(row, int) or not all(isinstance(text, str) for text in (code, message, filename)):
            raise RuffError(f"ruff の指摘を解釈できません: {entry!r}")
        pattern = {"C901": _C901, "PLR0913": _PLR0913}.get(code)
        match = pattern.fullmatch(message) if pattern else None
        if match is None:
            raise RuffError(f"ruff の指摘を解釈できません: {code} {message!r}")
        path = by_absolute.get(str((root / filename).resolve()))  # 相対のパスは ruff の作業ディレクトリ（root）から
        if path is None:
            raise RuffError(f"ruff が検査の対象でないファイルを報告しました: {filename}")
        module = modules[path]
        if path not in name_rows:
            name_rows[path] = _name_rows(module.source, cl.function_ranges(module.tree))
        candidates = name_rows[path].get(row, [])
        if code == "C901":
            candidates = [f for f in candidates if f.qualname.rsplit(".", 1)[-1] == match.group("name")]
        if len(candidates) != 1:
            raise RuffError(f"ruff の指摘を関数に対応付けられません: {path}:{row} {code}")
        function = candidates[0]
        findings.append(Finding(path, function.qualname, function.lineno, code, int(match.group("value"))))
    return findings


def _changed(function: cl.FunctionRange, lines: set[int]) -> bool:
    return any(function.start <= line <= function.end for line in lines)


@dataclass
class Report:
    violations: list[str]
    exempted: list[str]
    warnings: list[str]


def check_package(package: cl.PackageConfig, modules: dict[str, Module], names: set[str], *,
                  check_cycles: bool = True) -> Report:
    """純粋核の依存の向き（AC-01、AC-02）と循環（AC-03〜05）。

    `names` は検査の対象のファイルのすべてのモジュールの名前（構文解析できないものを含む。`modules` は
    構文解析できたものだけ）。`check_cycles` が偽なら、循環と古くなった例外は求めない（グラフが欠けるため）。
    純粋核の違反は、モジュール、行の番号、import の対象の順に並べる（出力を決定的にする）。循環はその後に書く。
    """
    report = Report([], [], [])
    graph: dict[str, set[str]] = {name: set() for name in names}
    pure_core = set(package.pure_core)
    pure_violations: list[tuple[str, int, str, str]] = []  # (モジュール, 行の番号, 対象, 文)
    for module in sorted(modules.values(), key=lambda m: m.target.module):
        source = module.target.module
        statements = cl.collect_imports(module.tree)
        edges = cl.import_edges(source, module.target.is_init, statements, names, package.name)
        for edge in edges:
            if edge.target in names and edge.target != source:
                graph[source].add(edge.target)
        if source not in pure_core:
            continue
        for edge in edges:
            if edge.target not in pure_core:
                state = "" if edge.target in names else "（作業ツリーにないモジュール）"
                text = (f"純粋核の違反: {source}（{module.target.path}:{edge.lineno}）が、純粋核に列挙していない "
                        f"{edge.target}{state} を import しています")
                pure_violations.append((source, edge.lineno, edge.target, text))
        for statement in statements:
            if statement.level != 0 or not statement.module:
                continue
            top = statement.module.split(".")[0]
            if top in IO_MODULES:
                text = (f"純粋核の違反: {source}（{module.target.path}:{statement.lineno}）が、I/O のモジュール "
                        f"{statement.module} を import しています")
                pure_violations.append((source, statement.lineno, statement.module, text))
    report.violations += [text for *_, text in sorted(pure_violations)]
    if not check_cycles:
        return report
    exceptions = {frozenset(e): e for e in package.cycle_exceptions}
    matched: set[frozenset[str]] = set()
    for component in cl.cycles(graph):
        key = frozenset(component)
        if key in exceptions:
            matched.add(key)
            report.exempted.append(f"循環（例外に当たり、違反に数えない）: {', '.join(component)}")
        else:
            report.violations.append(f"循環: {', '.join(component)}")
    for key, exception in exceptions.items():
        if key not in matched:
            report.warnings.append(
                f"警告: パッケージ {package.name} の循環の例外 [{', '.join(exception)}] に当たる循環がありません")
    return report


def complexity_warnings(findings: list[Finding], changed: dict[str, set[int]],
                        modules: dict[str, Module]) -> list[str]:
    """変えた行を含む関数の複雑度（AC-06）と引数の数（AC-07）の警告。"""
    warnings: list[str] = []
    functions = {path: cl.function_ranges(m.tree) for path, m in modules.items()}
    for finding in sorted(findings, key=lambda f: (f.path, f.lineno, f.qualname, f.code)):
        function = next(f for f in functions[finding.path]
                        if f.qualname == finding.qualname and f.lineno == finding.lineno)
        if not _changed(function, changed.get(finding.path, set())):
            continue
        where = f"{finding.path}:{finding.lineno} {finding.qualname}"
        if finding.code == "C901" and finding.value > MAX_COMPLEXITY:
            text = f"警告: {where} の循環的複雑度が {finding.value} で、{MAX_COMPLEXITY} を超えています"
            if finding.value > SPLIT_COMPLEXITY:
                text += f"。{SPLIT_COMPLEXITY} を超えているので、関数の分割を検討してください"
            warnings.append(text)
        elif finding.code == "PLR0913" and finding.value > MAX_ARGS:
            warnings.append(f"警告: {where} の引数の数が {finding.value} です（{MAX_ARGS + 1} 以上）")
    return warnings


def error_text(error: Exception) -> str:
    """異常の理由の行（標準エラー出力に書く）。"""
    if isinstance(error, cl.ConfigError):
        return f"エラー: 設定: {error}"
    if isinstance(error, cl.GitError):
        return f"エラー: Git: {error}"
    if isinstance(error, RuffError):
        return f"エラー: ruff: {error}"
    if isinstance(error, cl.SourceError):
        return f"エラー: 検査の対象のファイル {error.path}: {error.reason}"
    raise TypeError(error)


def summary_line(violations: int, warnings: int, base_commit: str | None, errors: bool,
                 cycles_unchecked: list[str] | None = None, packages: int = 1) -> str:
    """最後の集計の行。異常があれば、正常の集計の行と見分けられる文にし、検査していないものを示す。

    `cycles_unchecked` は、構文解析できないファイルがあって循環を検査していないパッケージの名前。
    `packages` は設定のパッケージの数（すべてのパッケージの循環を検査していないかを見分ける）。
    """
    base_text = f"（基準版 {base_commit[:12]}）" if base_commit is not None else ""
    if not errors:
        return f"ArchCheck: 違反 {violations} 件、警告 {warnings} 件{base_text}"
    prefix = "ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。"
    unchecked = sorted(cycles_unchecked or [])
    if not unchecked:
        return (f"{prefix}純粋核の依存の向きと循環の違反 {violations} 件、警告 {warnings} 件。"
                f"変えた関数の複雑度と引数の数は検査していません{base_text}")
    if len(unchecked) >= packages:
        return (f"{prefix}純粋核の依存の向きの違反 {violations} 件、警告 {warnings} 件。"
                f"循環（循環の例外と古くなった例外を含む）と、変えた関数の複雑度と引数の数は検査していません{base_text}")
    return (f"{prefix}純粋核の依存の向きと、ほかのパッケージの循環の違反 {violations} 件、警告 {warnings} 件。"
            f"パッケージ {', '.join(unchecked)} の循環（循環の例外と古くなった例外を含む）と、"
            f"変えた関数の複雑度と引数の数は検査していません{base_text}")


def run(base: str | None, config_path: Path, *, cwd: Path, ruff_command: list[str],
        stdout, stderr) -> int:
    """検査する。設定・作業ツリーの異常は例外のまま返し（標準出力に何も書かない）、構文解析・基準版・差分・
    ruff の異常は理由を集めて、求められる違反を報告してから終了コード2で終わる。"""
    config = cl.load_config(config_path if config_path.is_absolute() else cwd / config_path)
    root = cl.git_root(cwd)
    cl.check_package_directories(root, config)
    errors: list[str] = []
    packages: list[tuple[cl.PackageConfig, dict[str, Module], set[str]]] = []
    cycles_unchecked: list[str] = []  # 構文解析できないファイルがあり、循環を検査しないパッケージ（F7）
    for package in config.packages:
        targets = cl.target_files(root, package)
        names = {t.module for t in targets}
        cl.check_listed_modules(package, names)
        modules: dict[str, Module] = {}
        for target in targets:
            try:
                source = cl.read_source(root, target)
                modules[target.path] = Module(package, target, cl.parse_source(target.path, source), source)
            except cl.SourceError as error:  # AC-12: ほかのモジュールの純粋核の違反は報告する
                errors.append(error_text(error))
                if package.name not in cycles_unchecked:
                    cycles_unchecked.append(package.name)
        packages.append((package, modules, names))

    base_commit: str | None = None
    try:
        base_commit = cl.resolve_base(root, base)
    except cl.GitError as error:
        errors.append(error_text(error))
    try:
        check_ruff_version(ruff_command, root)
    except RuffError as error:
        errors.append(error_text(error))

    violations: list[str] = []
    exempted: list[str] = []
    warnings: list[str] = []
    all_modules: dict[str, Module] = {}
    for package, modules, names in packages:
        report = check_package(package, modules, names, check_cycles=package.name not in cycles_unchecked)
        violations += report.violations
        exempted += report.exempted
        warnings += report.warnings
        all_modules.update(modules)

    if not errors:  # 変えた関数の複雑度と引数の数は、基準版と ruff が使えるときだけ求める（AC-06、AC-07）
        try:
            changed: dict[str, set[int]] = {}
            for package, modules, _ in packages:
                changed.update(cl.changed_lines(root, base_commit, package, [m.target for m in modules.values()]))
            paths = sorted(path for path, lines in changed.items() if lines)
            if paths:
                findings = interpret_findings(run_ruff(ruff_command, root, paths), root, all_modules)
                warnings += complexity_warnings(findings, changed, all_modules)
        except (cl.GitError, RuffError, cl.SourceError) as error:
            errors.append(error_text(error))

    for line in [*violations, *exempted]:
        print(line, file=stdout)
    for line in [*warnings, *errors]:
        print(line, file=stderr)
    print(summary_line(len(violations), len(warnings), base_commit, bool(errors), cycles_unchecked,
                       len(config.packages)), file=stdout)
    if errors:
        return EXIT_ERROR
    return EXIT_VIOLATION if violations else EXIT_OK


def _parse_and_run(argv: list[str] | None, *, cwd: Path | None, ruff_command: list[str] | None,
                   stdout, stderr) -> int:
    """引数を読んで検査する。異常は理由を書いて終了コード2を返し、想定外の例外はそのまま外へ出す。"""
    parser = _Parser(description="純粋核の依存の向き、import の循環、変えた関数の複雑度を検査する（REQ-008）。")
    # 基準版がなくても純粋核の依存の向きと循環は報告するので、--base の有無は run で確かめる（AC-11）
    parser.add_argument("--base", help="基準版（Git のリビジョン）。必須で、既定の値はない")
    parser.add_argument("--config", required=True, type=Path, help="設定のパス")
    try:
        args = parser.parse_args(argv)
        return run(args.base, args.config, cwd=Path.cwd() if cwd is None else cwd,
                   ruff_command=default_ruff_command() if ruff_command is None else ruff_command,
                   stdout=stdout, stderr=stderr)
    except _ArgumentError as error:
        print(f"エラー: 引数が正しくありません（設定 --config と基準版 --base は必須です）: {error}", file=stderr)
    except (cl.ConfigError, cl.GitError, RuffError, cl.SourceError) as error:
        print(error_text(error), file=stderr)
    return EXIT_ERROR


def main(argv: list[str] | None = None, *, cwd: Path | None = None, ruff_command: list[str] | None = None,
         stdout=None, stderr=None) -> int:
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    try:
        return _parse_and_run(argv, cwd=cwd, ruff_command=ruff_command, stdout=stdout, stderr=stderr)
    except Exception as error:  # AC-21: 違反（終了コード1）と区別する。SystemExit と KeyboardInterrupt は捕まえない
        cl.write_unexpected_error(error, stderr)
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
