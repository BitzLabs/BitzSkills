"""BranchCoverageCheck: 純粋核で変えた行のコードの分岐カバレッジを測る（REQ-008 の AC-13〜20、AC-22）。

`uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base <基準版> --config tests/tools/arch-config.json --data <データのファイル> [--threshold <0〜100>]`

- 純粋核のモジュールの変えた行の分岐について、試験で通った数、全体の数、割合、通っていない分岐の位置を
  標準出力に書く（AC-13）。異常の理由は標準エラー出力に書く
- 終了コード: 割合を丸める前の値が閾値を下回れば1、閾値がないか閾値以上なら0、変えた行に分岐がなければ0、
  引数・データ・Git・設定・閾値・構文解析の異常か想定外の例外なら2
- 異常があっても、求められる報告は標準出力に書いてから終了コード2で終わる。閾値の異常では、報告をすべて書き、
  閾値とは比べない。変えた行がある純粋核のモジュールがデータにないか解析できない場合（AC-18）は、
  ほかのモジュールの報告を書き、集計の行にはそのモジュールを除いたことを書く。異常があるときの集計の行は
  「異常があります」で始め、正常の集計の行（`BranchCoverageCheck: 変えた行の分岐 …`）と見分けられるようにする
- 設定、Git（基準版を含む）、データ、coverage の異常と、変えた行を求めるときに純粋核のモジュールのファイルを
  読めない場合（AC-18）は、変えた行の分岐を求められないので、標準出力に何も書かない
- 想定外の例外（AC-22）では、それまでに集めた異常の理由と、例外の型と文、起きたファイルと行の番号を標準エラー出力に
  書く。集計の行は書かず、報告はそろわないことがある。`--help` の `SystemExit` と利用者の中断（`KeyboardInterrupt`）は
  捕まえない

変えた行の分岐は、coverage 7.18.0 の解析が分岐として数える組（報告の分岐の総数と、通っていない分岐に入るもの）の
うち、起点の行が属する論理行に変えた行を含むもの。分母は、データに残る実行済みの組ではなく、作業ツリーのソースの
解析が数える組から求める。データの分岐の記録の有無と coverage の版は、データのファイルの `meta` の表で判定する。
coverage の設定のファイルは読まない（`config_file=False`。作業ディレクトリの設定で数え方が変わらないように）。

基準版は既定の値を持たない。作業ディレクトリを含む Git の作業ツリーのルートを、設定のパスの基準にする。
設定、検査の対象のファイル、変えた行、論理行の求め方は `changed_lines.py` に置く（ArchCheck と共有する）。
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import os
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

import changed_lines as cl  # noqa: E402

COVERAGE_VERSION = "7.18.0"
EXIT_OK, EXIT_BELOW, EXIT_ERROR = 0, 1, 2


class DataError(Exception):
    """コードの分岐カバレッジのデータがないか、読めないか、分岐を記録していないか、版が違う（AC-17）。"""


class CoverageToolError(Exception):
    """coverage を読み込めないか、版が 7.18.0 でない。"""


class ThresholdError(Exception):
    """閾値が0以上100以下の数でない（AC-20）。"""


class ModuleError(Exception):
    """純粋核のモジュールのファイルを読めないか、変えた行があるのにデータに含まれないか、解析できない（AC-18）。"""

    def __init__(self, module: str, path: str, reason: str):
        super().__init__(f"{module}（{path}）: {reason}")
        self.module = module
        self.path = path
        self.reason = reason


class _ArgumentError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str):  # 終了コード2で終わることを、呼び出し側で扱えるようにする
        raise _ArgumentError(message)


# ---------------------------------------------------------------- 閾値


def parse_threshold(text: str | None) -> Fraction | None:
    """閾値（百分率）を丸めずに読む。0以上100以下の有限の数でなければ ThresholdError。"""
    if text is None:
        return None
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ThresholdError(f"閾値が数ではありません: {text!r}") from None
    if not value.is_finite() or not text.strip():
        raise ThresholdError(f"閾値が有限の数ではありません: {text!r}")
    fraction = Fraction(value)
    if not 0 <= fraction <= 100:
        raise ThresholdError(f"閾値が0以上100以下ではありません: {text}")
    return fraction


# ---------------------------------------------------------------- データ


def read_meta(path: Path) -> dict[str, str]:
    """データのファイルの `meta` の表を、読み取り専用で読む。"""
    if not path.exists():
        raise DataError(f"コードの分岐カバレッジのデータがありません: {path}")
    if not path.is_file():
        raise DataError(f"コードの分岐カバレッジのデータがファイルではありません: {path}")
    try:
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    except sqlite3.Error as error:
        raise DataError(f"コードの分岐カバレッジのデータを読めません: {path}: {error}") from None
    try:
        rows = connection.execute("select key, value from meta").fetchall()
    except sqlite3.Error as error:
        raise DataError(f"コードの分岐カバレッジのデータを読めません（coverage のデータではありません）: {path}: {error}"
                        ) from None
    finally:
        connection.close()
    return {str(key): str(value) for key, value in rows}


def check_meta(path: Path, meta: dict[str, str]) -> None:
    version = meta.get("version")
    if version != COVERAGE_VERSION:
        raise DataError(f"コードの分岐カバレッジのデータを記録した coverage の版が {COVERAGE_VERSION} ではありません: "
                        f"{version if version is not None else '（記録がありません）'}: {path}")
    if meta.get("has_arcs") != "1":
        raise DataError(f"コードの分岐カバレッジのデータが分岐を記録していません（coverage run --branch で記録します）: "
                        f"{path}")


def import_coverage():
    try:
        import coverage
        from coverage.exceptions import CoverageException
    except ImportError as error:
        raise CoverageToolError(f"coverage を読み込めません: {error}") from None
    if coverage.__version__ != COVERAGE_VERSION:
        raise CoverageToolError(f"coverage の版が {COVERAGE_VERSION} ではありません: {coverage.__version__}")
    return coverage, CoverageException


@dataclass
class CoverageData:
    coverage: object
    measured: dict[str, str]  # 実際のパス（realpath）からデータの中のファイルの名前
    exception: type[Exception]  # coverage の例外の基底


def load_data(path: Path) -> CoverageData:
    """データを読み、分岐の記録と版を確かめる（AC-17）。"""
    meta = read_meta(path)
    check_meta(path, meta)
    coverage, coverage_exception = import_coverage()
    absolute = str(path.resolve())
    try:
        cov = coverage.Coverage(data_file=absolute, config_file=False)
        cov.load()
        data = cov.get_data()
        if os.path.realpath(data.data_filename()) != os.path.realpath(absolute):
            raise DataError(f"coverage が別のデータのファイルを読みました: {data.data_filename()}")
        if not data.has_arcs():
            raise DataError(f"コードの分岐カバレッジのデータが分岐を記録していません: {path}")
        measured = {os.path.realpath(name): name for name in data.measured_files()}
    except (coverage_exception, sqlite3.Error, OSError) as error:
        raise DataError(f"コードの分岐カバレッジのデータを読めません: {path}: {error}") from None
    return CoverageData(cov, measured, coverage_exception)


# ---------------------------------------------------------------- 変えた行の分岐


@dataclass(frozen=True)
class Branch:
    path: str
    source: int  # 起点の行
    target: int  # 行先の行（負の数は関数やモジュールの出口）
    taken: bool

    def location(self) -> str:
        target = "exit" if self.target < 0 else str(self.target)
        return f"{self.path}:{self.source}->{target}"


def branch_arcs(analysis) -> list[tuple[int, int, bool]]:
    """coverage の解析が分岐として数える組と、通ったか。

    分岐の総数（`exit_counts` が2以上の行の出口の数）と通っていない分岐（`missing_branch_arcs`）は、
    coverage の報告と同じものを使う。組は作業ツリーのソースの解析から求め、データに残る組には限らない。
    """
    missing = analysis.missing_branch_arcs()
    result: list[tuple[int, int, bool]] = []
    for source in sorted(analysis._branch_lines()):
        targets = sorted(target for start, target in analysis.arc_possibilities_set
                         if start == source and target not in analysis.excluded)
        if len(targets) != analysis.exit_counts[source]:
            raise ValueError(f"{source} 行の分岐の数が coverage の解析と合いません")
        not_taken = set(missing.get(source, []))
        result += [(source, target, target not in not_taken) for target in targets]
    return result


def module_branches(data: CoverageData, root: Path, target: cl.TargetFile, changed: set[int],
                    lines: list[cl.LogicalLine]) -> list[Branch]:
    """モジュールの変えた行の分岐（起点の行が属する論理行に変えた行を含むもの）。"""
    real = os.path.realpath(root / target.path)
    name = data.measured.get(real)
    if name is None:
        raise ModuleError(target.module, target.path, "コードの分岐カバレッジのデータに含まれません")
    try:
        analysis = data.coverage._analyze(name)
        arcs = branch_arcs(analysis)
    except (data.exception, SyntaxError, ValueError, OSError) as error:  # 構文解析できないソースなど
        raise ModuleError(target.module, target.path, f"coverage で解析できません: {error}") from None
    result: list[Branch] = []
    for source, destination, taken in arcs:
        if cl.logical_line_of(lines, source) & changed:
            result.append(Branch(target.path, source, destination, taken))
    return result


# ---------------------------------------------------------------- 実行


def percent_text(passed: int, total: int) -> str:
    return f"{float(Fraction(passed * 100, total)):.2f}%"


def error_text(error: Exception) -> str:
    """異常の理由の行（標準エラー出力に書く）。"""
    if isinstance(error, ThresholdError):
        return f"エラー: 閾値: {error}"
    if isinstance(error, cl.ConfigError):
        return f"エラー: 設定: {error}"
    if isinstance(error, cl.GitError):
        return f"エラー: Git: {error}"
    if isinstance(error, DataError):
        return f"エラー: データ: {error}"
    if isinstance(error, CoverageToolError):
        return f"エラー: coverage: {error}"
    if isinstance(error, ModuleError):
        return f"エラー: モジュール {error.module}（{error.path}）: {error.reason}"
    if isinstance(error, cl.SourceError):
        return f"エラー: 検査の対象のファイル {error.path}: {error.reason}"
    raise TypeError(error)


_FATAL = (ThresholdError, cl.ConfigError, cl.GitError, DataError, CoverageToolError, ModuleError, cl.SourceError)


def summary_line(passed: int, total: int, base_commit: str, errors: bool, skipped: list[str]) -> str:
    """最後の集計の行。異常があれば、正常の集計の行と見分けられる文にする。"""
    base_text = f"（基準版 {base_commit[:12]}）"
    if not errors:
        if total == 0:
            return f"BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません{base_text}"
        return (f"BranchCoverageCheck: 変えた行の分岐 通った {passed} / 全体 {total}、割合 {percent_text(passed, total)}"
                f"{base_text}")
    scope = "純粋核のモジュールの変えた行"
    if skipped:
        scope = f"求められなかったモジュール（{', '.join(skipped)}）を除く、{scope}"
    if total == 0:
        result = "に分岐がありません"
    else:
        result = f"の分岐 通った {passed} / 全体 {total}、割合 {percent_text(passed, total)}"
    return (f"BranchCoverageCheck: 異常があります（終了コード2。理由は標準エラー出力。閾値とは比べていません）。"
            f"{scope}{result}{base_text}")


def run(base: str | None, config_path: Path, data_path: Path, threshold_text: str | None, *, cwd: Path,
        stdout, stderr, errors: list[str]) -> int:
    """検査する。設定・Git・データ・coverage の異常と、変えた行を求めるときに読めないファイルは例外のまま返し
    （標準出力に何も書かない）、閾値の異常とほかのモジュールの異常（AC-18）は理由を `errors` に集めて、
    求められる報告を書いてから終了コード2で終わる。"""
    threshold: Fraction | None = None
    try:
        threshold = parse_threshold(threshold_text)
    except ThresholdError as error:
        errors.append(error_text(error))
    config = cl.load_config(config_path if config_path.is_absolute() else cwd / config_path)
    root = cl.git_root(cwd)
    base_commit = cl.resolve_base(root, base)
    cl.check_package_directories(root, config)
    data = load_data(data_path if data_path.is_absolute() else cwd / data_path)

    branches: list[Branch] = []
    modules: list[tuple[cl.TargetFile, int, int]] = []
    skipped: list[str] = []
    for package in config.packages:
        targets = cl.target_files(root, package)
        cl.check_listed_modules(package, {t.module for t in targets}, cycle_exceptions=False)
        pure_core = set(package.pure_core)
        pure_targets = [t for t in targets if t.module in pure_core]
        try:
            changed = cl.changed_lines(root, base_commit, package, pure_targets)
        except cl.SourceError as error:  # AC-18: 変えた行が決まらないので、ほかのモジュールも報告しない
            module = next(t.module for t in pure_targets if t.path == error.path)
            raise ModuleError(module, error.path, error.reason) from None
        for target in sorted(pure_targets, key=lambda t: t.module):
            lines = changed[target.path]
            if not lines:
                continue
            try:
                try:
                    source = cl.read_source(root, target)
                    tree = cl.parse_source(target.path, source)
                    logical = cl.logical_lines(target.path, tree, source)
                except cl.SourceError as error:
                    raise ModuleError(target.module, target.path, error.reason) from None
                found = module_branches(data, root, target, lines, logical)
            except ModuleError as error:  # AC-18: ほかのモジュールの報告は続ける
                errors.append(error_text(error))
                skipped.append(target.module)
                continue
            branches += found
            modules.append((target, sum(1 for b in found if b.taken), len(found)))

    total = len(branches)
    passed = sum(1 for branch in branches if branch.taken)
    for target, module_passed, module_total in modules:
        if module_total:
            print(f"{target.module}（{target.path}）: 通った {module_passed} / 全体 {module_total}", file=stdout)
    for branch in sorted(branches, key=lambda b: (b.path, b.source, b.target)):
        if not branch.taken:
            print(f"通っていない分岐: {branch.location()}", file=stdout)
    print(summary_line(passed, total, base_commit, bool(errors), skipped), file=stdout)
    if errors:
        for line in errors:
            print(line, file=stderr)
        return EXIT_ERROR
    if total and threshold is not None and Fraction(passed * 100, total) < threshold:
        print(f"割合が閾値 {threshold_text}% を下回っています", file=stdout)
        return EXIT_BELOW
    return EXIT_OK


def _parse_and_run(argv: list[str] | None, *, cwd: Path | None, stdout, stderr, errors: list[str]) -> int:
    """引数を読んで検査する。異常は理由を書いて終了コード2を返し、想定外の例外はそのまま外へ出す。"""
    parser = _Parser(description="純粋核で変えた行のコードの分岐カバレッジを測る（REQ-008）。")
    parser.add_argument("--base", required=True, help="基準版（Git のリビジョン）。既定の値はない")
    parser.add_argument("--config", required=True, type=Path, help="設定のパス")
    parser.add_argument("--data", required=True, type=Path, help="coverage 7.18.0 で分岐を記録したデータのファイル")
    parser.add_argument("--threshold", help="閾値（百分率。0以上100以下）")
    try:
        args = parser.parse_args(argv)
        return run(args.base, args.config, args.data, args.threshold, cwd=Path.cwd() if cwd is None else cwd,
                   stdout=stdout, stderr=stderr, errors=errors)
    except _ArgumentError as error:
        errors.append(f"エラー: 引数が正しくありません（基準版 --base、設定 --config、データ --data は必須です）: {error}")
    except _FATAL as error:
        errors.append(error_text(error))
    for line in errors:
        print(line, file=stderr)
    return EXIT_ERROR


def main(argv: list[str] | None = None, *, cwd: Path | None = None, stdout=None, stderr=None) -> int:
    stdout = sys.stdout if stdout is None else stdout
    stderr = sys.stderr if stderr is None else stderr
    errors: list[str] = []
    try:
        return _parse_and_run(argv, cwd=cwd, stdout=stdout, stderr=stderr, errors=errors)
    except Exception as error:  # AC-22: 閾値割れ（終了コード1）と区別する。SystemExit と KeyboardInterrupt は捕まえない
        for line in errors:
            print(line, file=stderr)
        cl.write_unexpected_error(error, stderr)
    return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
