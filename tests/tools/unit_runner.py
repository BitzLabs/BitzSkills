"""unit の層の試験ファイルを、プロセスの起動とソケットの接続と名前の解決を遮断して実行する（REQ-007 の UnitRunner）。

`uv run --project plugins/bitz-core python tests/tools/unit_runner.py <試験ファイル>...` のように実行する。
`--project plugins/bitz-sdd` でも同じように動く。標準ライブラリだけを使う。

- 遮断の期間は、最初の試験ファイルを読み込む前から、すべての試験ファイルを実行し終えるまでとする。
  試験ファイルの読み込み、モジュールとクラスの準備と後始末、各試験の準備と実行と後始末が入る（REQ-007 の Intent）。
- 遮断した関数は、何もせずに `UnitIsolationError`（`RuntimeError` の派生で、`OSError` の派生でない）を送出し、
  遮断に当たったことを記録する。試験が例外を捕まえても、記録は残る（AC-01〜04）。
- 試験の区間（`startTest` から `stopTest` まで）で遮断に当たった試験は、結果によらず失敗に数える（AC-03）。
  区間の外（読み込み、`setUpModule`、`setUpClass`、`tearDownClass`、`tearDownModule`）で当たったら、
  その試験ファイルをエラーに数える（AC-04）。
- それ以外は unittest の結果に従い、skip と expectedFailure を成功に、unexpectedSuccess を失敗に数える。
- 1件0.5秒、合計5秒を超えたら、標準エラー出力に警告を書く。警告だけでは終了コードを変えない（AC-05〜07）。
"""

from __future__ import annotations

import contextlib
import importlib.util
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import traceback
import unittest

try:  # POSIX だけにある
    import pty
except ImportError:  # pragma: no cover - 対象環境（Linux と macOS）では常にある
    pty = None  # type: ignore[assignment]

try:  # POSIX だけにある
    import _posixsubprocess
except ImportError:  # pragma: no cover - 対象環境（Linux と macOS）では常にある
    _posixsubprocess = None  # type: ignore[assignment]


SLOW_TEST_SECONDS = 0.5
SLOW_TOTAL_SECONDS = 5.0

_SEPARATOR_THICK = "=" * 70
_SEPARATOR_THIN = "-" * 70

_OS_PROCESS_FUNCTIONS = (
    "system",
    "execl",
    "execle",
    "execlp",
    "execlpe",
    "execv",
    "execve",
    "execvp",
    "execvpe",
    "spawnl",
    "spawnle",
    "spawnlp",
    "spawnlpe",
    "spawnv",
    "spawnve",
    "spawnvp",
    "spawnvpe",
    "posix_spawn",
    "posix_spawnp",
    "fork",
    "forkpty",
)
_SOCKET_METHODS = ("connect", "connect_ex", "sendto")
_SOCKET_FUNCTIONS = (
    "create_connection",
    "getaddrinfo",
    "gethostbyname",
    "gethostbyname_ex",
    "gethostbyaddr",
    "getnameinfo",
)


class UnitIsolationError(RuntimeError):
    """unit の層で、遮断した呼び出し（プロセスの起動、ソケットの接続、名前の解決）をしたことを表す。

    `OSError` の派生にしない。`except OSError` で捕まえて別の経路へ進む試験が、遮断に気付かずに通るのを防ぐ。
    """


def _targets() -> list[tuple[object, str, str]]:
    """遮断の対象を、（属性を持つもの、属性の名前、出力に示す名前）の並びで返す。環境に無い属性は飛ばす。"""

    targets: list[tuple[object, str, str]] = [(subprocess.Popen, "__init__", "subprocess.Popen")]
    for name in _OS_PROCESS_FUNCTIONS:
        if hasattr(os, name):
            targets.append((os, name, f"os.{name}"))
    if pty is not None and hasattr(pty, "spawn"):
        targets.append((pty, "spawn", "pty.spawn"))
    if _posixsubprocess is not None and hasattr(_posixsubprocess, "fork_exec"):
        targets.append((_posixsubprocess, "fork_exec", "_posixsubprocess.fork_exec"))
    for name in _SOCKET_METHODS:
        if hasattr(socket.socket, name):
            targets.append((socket.socket, name, f"socket.socket.{name}"))
    for name in _SOCKET_FUNCTIONS:
        if hasattr(socket, name):
            targets.append((socket, name, f"socket.{name}"))
    return targets


def _make_blocked(label: str, on_hit):
    def blocked(*args, **kwargs):
        on_hit(label)
        raise UnitIsolationError(
            f"UnitRunner が {label} の呼び出しを遮断しました"
            "（unit の層では、プロセスの起動、ソケットの接続、名前の解決を使えません）"
        )

    blocked.__name__ = label.rsplit(".", 1)[-1]
    blocked.__qualname__ = f"blocked[{label}]"
    return blocked


@contextlib.contextmanager
def isolation(on_hit):
    """遮断を取り付け、抜けるときに例外の経路でも必ず取り外す。

    `on_hit` は、遮断した呼び出しの名前（例: `os.system`）を受け取る。
    クラスが自分では持たず継承していた属性（`socket.socket.connect` など）は、取り外すときに消して継承へ戻す。
    """

    saved: list[tuple[object, str, bool, object]] = []
    try:
        for owner, attr, label in _targets():
            namespace = vars(owner)
            had_own = attr in namespace
            original = namespace.get(attr)
            saved.append((owner, attr, had_own, original))
            setattr(owner, attr, _make_blocked(label, on_hit))
        yield
    finally:
        for owner, attr, had_own, original in reversed(saved):
            if had_own:
                setattr(owner, attr, original)
            else:
                with contextlib.suppress(AttributeError):
                    delattr(owner, attr)


class _HitLog:
    """遮断に当たった呼び出しを、いまの区間の入れ物へ記録する。"""

    def __init__(self) -> None:
        self.current: list[str] | None = None
        self.orphan: list[str] = []

    def record(self, label: str) -> None:
        bucket = self.current if self.current is not None else self.orphan
        bucket.append(label)


class _TestRecord:
    def __init__(self, test_id: str) -> None:
        self.test_id = test_id
        self.hits: list[str] = []
        self.outcomes: list[str] = []
        self.details: list[tuple[str, str]] = []
        self.started = 0.0
        self.duration = 0.0

    def status(self) -> str:
        if self.hits:
            return "blocked"
        if "error" in self.outcomes:
            return "error"
        if "failure" in self.outcomes:
            return "failure"
        if "unexpected_success" in self.outcomes:
            return "unexpected_success"
        if "skip" in self.outcomes:
            return "skip"
        if "expected_failure" in self.outcomes:
            return "expected_failure"
        return "success"


class _FileResult(unittest.TestResult):
    """1つの試験ファイルの結果。startTest から stopTest までを1件の試験の区間とする。"""

    def __init__(self, log: _HitLog, fixture_hits: list[str]) -> None:
        super().__init__()
        self._log = log
        self._fixture_hits = fixture_hits
        self._current: _TestRecord | None = None
        self.records: list[_TestRecord] = []
        self.fixture_errors: list[tuple[str, str]] = []

    def startTest(self, test) -> None:
        super().startTest(test)
        record = _TestRecord(test.id())
        self.records.append(record)
        self._current = record
        self._log.current = record.hits
        record.started = time.perf_counter()

    def stopTest(self, test) -> None:
        record = self._current
        if record is not None:
            record.duration = time.perf_counter() - record.started
            if record.duration > SLOW_TEST_SECONDS:
                print(
                    f"警告: {SLOW_TEST_SECONDS}秒を超えた試験: {record.test_id} {record.duration:.3f}秒",
                    file=sys.stderr,
                    flush=True,
                )
        self._current = None
        self._log.current = self._fixture_hits
        super().stopTest(test)

    def _note(self, outcome: str, text: str | None = None, label: str | None = None) -> None:
        if self._current is None:
            return
        self._current.outcomes.append(outcome)
        if text is not None:
            self._current.details.append((label or self._current.test_id, text))

    def addError(self, test, err) -> None:
        super().addError(test, err)
        text = self.errors[-1][1]
        if self._current is None:
            # setUpClass、setUpModule などの準備と後始末の例外（unittest の _ErrorHolder）
            self.fixture_errors.append((str(test), text))
        else:
            self._note("error", text)

    def addFailure(self, test, err) -> None:
        super().addFailure(test, err)
        text = self.failures[-1][1]
        if self._current is None:
            self.fixture_errors.append((str(test), text))
        else:
            self._note("failure", text)

    def addSubTest(self, test, subtest, err) -> None:
        super().addSubTest(test, subtest, err)
        if err is None:
            return
        if issubclass(err[0], test.failureException):
            self._note("failure", self.failures[-1][1], str(subtest))
        else:
            self._note("error", self.errors[-1][1], str(subtest))

    def addSuccess(self, test) -> None:
        super().addSuccess(test)
        self._note("success")

    def addSkip(self, test, reason) -> None:
        super().addSkip(test, reason)
        self._note("skip")

    def addExpectedFailure(self, test, err) -> None:
        super().addExpectedFailure(test, err)
        self._note("expected_failure")

    def addUnexpectedSuccess(self, test) -> None:
        super().addUnexpectedSuccess(test)
        self._note("unexpected_success")


class _FileOutcome:
    def __init__(self, path: str) -> None:
        self.path = path
        self.input_errors: list[str] = []  # AC-10、AC-11（標準エラー出力に書く）
        self.load_hits: list[str] = []
        self.fixture_hits: list[str] = []
        self.fixture_errors: list[tuple[str, str]] = []
        self.records: list[_TestRecord] = []
        self.duration = 0.0

    def has_file_error(self) -> bool:
        return bool(self.input_errors or self.load_hits or self.fixture_hits or self.fixture_errors)


def _module_name(index: int, path: Path) -> str:
    """試験の ID に出るモジュールの名前。ファイル名の語幹とし、既に使われているか標準ライブラリの名前なら、番号を付けて一意にする。"""

    stem = re.sub(r"\W", "_", path.stem)
    if stem and not stem[0].isdigit() and stem not in sys.modules and stem not in sys.stdlib_module_names:
        return stem
    return f"_unit_runner_{index}_{stem}"


def _load_module(path: Path, index: int):
    name = _module_name(index, path)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Python のモジュールとして読み込めません: {path}")
    module = importlib.util.module_from_spec(spec)
    # setUpModule と tearDownModule は、unittest が sys.modules からモジュールを引いて呼ぶので登録する
    sys.modules[name] = module
    directory = str(path.parent)
    sys.path.insert(0, directory)
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    finally:
        with contextlib.suppress(ValueError):
            sys.path.remove(directory)
    return module


def _run_file(arg: str, index: int, log: _HitLog) -> _FileOutcome:
    outcome = _FileOutcome(arg)
    path = Path(arg)
    if not path.exists():
        outcome.input_errors.append("ファイルが存在しません")
        return outcome
    if not path.is_file():
        outcome.input_errors.append("ファイルではありません")
        return outcome
    absolute = Path(os.path.abspath(path))

    log.current = outcome.load_hits
    loader = unittest.TestLoader()
    try:
        module = _load_module(absolute, index)
        suite = loader.loadTestsFromModule(module)
    except (Exception, SystemExit):
        reason = "".join(traceback.format_exception(*sys.exc_info())).rstrip()
        outcome.input_errors.append(f"読み込みで例外が起きました\n{reason}")
        return outcome
    finally:
        log.current = None
    if loader.errors:
        reasons = "\n".join(text.rstrip() for text in loader.errors)
        outcome.input_errors.append(f"読み込みで例外が起きました\n{reasons}")
        return outcome
    if suite.countTestCases() == 0:
        outcome.input_errors.append("試験が1件も見つかりません")
        return outcome

    result = _FileResult(log, outcome.fixture_hits)
    log.current = outcome.fixture_hits
    started = time.perf_counter()
    try:
        suite.run(result)
    except SystemExit:
        # 試験の区間の中の SystemExit は unittest が試験のエラーにするので、ここへ来るのは区間の外
        # （setUpModule、setUpClass、tearDownClass、tearDownModule）の SystemExit である。
        # そのファイルのエラーに数え、残りのファイルの実行と報告を続ける。KeyboardInterrupt は捕まえない。
        reason = "".join(traceback.format_exception(*sys.exc_info())).rstrip()
        result.fixture_errors.append(("モジュールとクラスの準備と後始末で SystemExit が送出された", reason))
    finally:
        outcome.duration = time.perf_counter() - started
        log.current = None
    outcome.records = result.records
    outcome.fixture_errors = result.fixture_errors
    return outcome


def _unique(labels: list[str]) -> str:
    return ", ".join(dict.fromkeys(labels))


def _write_block(out, heading: str, lines: list[str]) -> None:
    print(_SEPARATOR_THICK, file=out)
    print(heading, file=out)
    if lines:
        print(_SEPARATOR_THIN, file=out)
        for line in lines:
            print(line, file=out)
    print(file=out)


def _report(outcomes: list[_FileOutcome], orphan_hits: list[str]) -> int:
    out = sys.stdout
    err = sys.stderr

    for outcome in outcomes:
        for problem in outcome.input_errors:
            print(f"エラー: {outcome.path}: {problem}", file=err)

    tests_run = 0
    failures = errors = skipped = expected_failures = 0
    blocked_tests = blocked_files = 0
    file_errors = 0
    total = 0.0
    for outcome in outcomes:
        total += outcome.duration
        if outcome.has_file_error():
            file_errors += 1
        if outcome.load_hits:
            blocked_files += 1
            _write_block(
                out,
                f"ERROR: {outcome.path}（試験ファイルの読み込みで遮断に当たった: {_unique(outcome.load_hits)}）",
                [],
            )
        if outcome.fixture_hits:
            if not outcome.load_hits:
                blocked_files += 1
            _write_block(
                out,
                f"ERROR: {outcome.path}（モジュールとクラスの準備と後始末で遮断に当たった: "
                f"{_unique(outcome.fixture_hits)}）",
                [],
            )
        for label, text in outcome.fixture_errors:
            _write_block(out, f"ERROR: {outcome.path}: {label}", [text.rstrip()])
        for record in outcome.records:
            tests_run += 1
            status = record.status()
            if status == "blocked":
                blocked_tests += 1
                failures += 1
                lines = [text.rstrip() for _, text in record.details]
                _write_block(
                    out,
                    f"FAIL: {record.test_id}（遮断に当たった: {_unique(record.hits)}。"
                    "結果によらず失敗に数える）",
                    lines,
                )
            elif status == "error":
                errors += 1
                for label, text in record.details:
                    _write_block(out, f"ERROR: {label}", [text.rstrip()])
            elif status == "failure":
                failures += 1
                for label, text in record.details:
                    _write_block(out, f"FAIL: {label}", [text.rstrip()])
            elif status == "unexpected_success":
                failures += 1
                _write_block(out, f"UNEXPECTED SUCCESS: {record.test_id}", [])
            elif status == "skip":
                skipped += 1
            elif status == "expected_failure":
                expected_failures += 1

    if orphan_hits:
        # 試験ファイルの外で遮断に当たった（通常は起きない）。見逃さないようにエラーに数える。
        file_errors += 1
        _write_block(out, f"ERROR: 試験ファイルの外で遮断に当たった: {_unique(orphan_hits)}", [])

    if total > SLOW_TOTAL_SECONDS:
        print(
            f"警告: 実行の時間の合計が{SLOW_TOTAL_SECONDS:g}秒を超えた: {total:.3f}秒",
            file=err,
            flush=True,
        )

    print(f"遮断に当たった試験: {blocked_tests}件、試験ファイル: {blocked_files}件", file=out)
    print(_SEPARATOR_THIN, file=out)
    print(f"Ran {tests_run} test{'s' if tests_run != 1 else ''} in {total:.3f}s", file=out)
    print(file=out)

    unsuccessful = failures + errors + file_errors
    details: list[str] = []
    if failures:
        details.append(f"failures={failures}")
    if errors:
        details.append(f"errors={errors}")
    if file_errors:
        details.append(f"file errors={file_errors}")
    if skipped:
        details.append(f"skipped={skipped}")
    if expected_failures:
        details.append(f"expected failures={expected_failures}")
    head = "FAILED" if unsuccessful else "OK"
    print(f"{head} ({', '.join(details)})" if details else head, file=out, flush=True)
    return 1 if unsuccessful else 0


def _reconfigure_streams() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            with contextlib.suppress(Exception):
                reconfigure(errors="backslashreplace")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print("エラー: 試験ファイルを1つも指定していません。使い方: unit_runner.py <試験ファイル>...", file=sys.stderr)
        return 1
    log = _HitLog()
    outcomes: list[_FileOutcome] = []
    with isolation(log.record):
        for index, arg in enumerate(args):
            outcomes.append(_run_file(arg, index, log))
    log.current = None
    return _report(outcomes, log.orphan)


if __name__ == "__main__":
    _reconfigure_streams()
    sys.exit(main())
