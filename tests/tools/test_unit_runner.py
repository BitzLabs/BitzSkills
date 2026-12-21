"""UnitRunner（`tests/tools/unit_runner.py`）の試験（REQ-007 の AC-01〜11、AC-15）。

合成の試験ファイルを一時ディレクトリに書き、UnitRunner を子のプロセスとして起動して、終了コード、
標準出力、標準エラー出力を確かめる。遮断が効かなかったときに外部の作用が起きたかは、一時ディレクトリの
印のファイルと、親の試験が 127.0.0.1 に開いたソケットで確かめる。ネットワークの外へ出る呼び出しはしない。

UnitRunner を子のプロセスとして起動するので、この試験は unit の層（`tests/unit/`）に置かない。
`uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py` で実行する。
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
import unittest

RUNNER = Path(__file__).resolve().parent / "unit_runner.py"
CHILD_TIMEOUT = 120

# AC-01 の呼び出し: 合成の試験のメソッド名の末尾 -> UnitRunner が出力に示す遮断した関数の名前
PROCESS_CALLS = {
    "subprocess_run": "subprocess.Popen",
    "subprocess_popen": "subprocess.Popen",
    "os_system": "os.system",
    "early_bound_system": "os.system",
    "os_execl": "os.execl",
    "os_execle": "os.execle",
    "os_execlp": "os.execlp",
    "os_execlpe": "os.execlpe",
    "os_execv": "os.execv",
    "os_execve": "os.execve",
    "os_execvp": "os.execvp",
    "os_execvpe": "os.execvpe",
    "os_spawnl": "os.spawnl",
    "os_spawnle": "os.spawnle",
    "os_spawnlp": "os.spawnlp",
    "os_spawnlpe": "os.spawnlpe",
    "os_spawnv": "os.spawnv",
    "os_spawnve": "os.spawnve",
    "os_spawnvp": "os.spawnvp",
    "os_spawnvpe": "os.spawnvpe",
    "os_posix_spawn": "os.posix_spawn",
    "os_posix_spawnp": "os.posix_spawnp",
    "os_fork": "os.fork",
    "os_forkpty": "os.forkpty",
    "pty_spawn": "pty.spawn",
    "posixsubprocess_fork_exec": "_posixsubprocess.fork_exec",
}

# AC-02 の呼び出し
SOCKET_CALLS = {
    "connect": "socket.socket.connect",
    "connect_ex": "socket.socket.connect_ex",
    "create_connection": "socket.create_connection",
    "sendto": "socket.socket.sendto",
    "getaddrinfo": "socket.getaddrinfo",
    "gethostbyname": "socket.gethostbyname",
    "gethostbyname_ex": "socket.gethostbyname_ex",
    "gethostbyaddr": "socket.gethostbyaddr",
    "getnameinfo": "socket.getnameinfo",
}

# 合成の試験が共通に使う部分。遮断の例外を捕まえて、その型を RESULTS に1行ずつ記録する。
_COMMON = '''
import json
import os
import sys
import unittest

MARK = __MARK__
RESULTS = __RESULTS__
PY = sys.executable


def marker_code(name):
    return "open(%r, 'w').close()" % os.path.join(MARK, name)


def record(call, exc):
    entry = {"call": call}
    if exc is None:
        entry.update(type=None, oserror=False, mro=[])
    else:
        entry.update(
            type=type(exc).__name__,
            oserror=isinstance(exc, OSError),
            mro=[cls.__name__ for cls in type(exc).__mro__],
        )
    with open(RESULTS, "a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry) + "\\n")


def attempt(call, function):
    try:
        function()
    except BaseException as exc:  # 遮断の例外を含め、何でも捕まえて記録する
        record(call, exc)
    else:
        record(call, None)
'''

_PROCESS_BODY = '''
import pty
import shlex
import subprocess
import _posixsubprocess
from os import system as early_system  # 読み込みの間の早い束縛も、遮断した関数を掴む


def run_child(function):
    """fork の子のプロセスでは印を作ってすぐに終わる（遮断が効かなかったときに、試験を二重に走らせない）。"""
    pid = function()
    if isinstance(pid, tuple):
        pid = pid[0]
    if pid == 0:
        try:
            open(os.path.join(MARK, CURRENT[0]), "w").close()
        finally:
            os._exit(0)
    os.waitpid(pid, 0)


CURRENT = [""]


def cmd(name):
    return [PY, "-c", marker_code(name)]


CALLS = {
    "subprocess_run": lambda n: subprocess.run(cmd(n), check=False),
    "subprocess_popen": lambda n: subprocess.Popen(cmd(n)).wait(),
    "os_system": lambda n: os.system(shlex.join(cmd(n))),
    "early_bound_system": lambda n: early_system(shlex.join(cmd(n))),
    "os_execl": lambda n: os.execl(PY, *cmd(n)),
    "os_execle": lambda n: os.execle(PY, *cmd(n), dict(os.environ)),
    "os_execlp": lambda n: os.execlp(PY, *cmd(n)),
    "os_execlpe": lambda n: os.execlpe(PY, *cmd(n), dict(os.environ)),
    "os_execv": lambda n: os.execv(PY, cmd(n)),
    "os_execve": lambda n: os.execve(PY, cmd(n), dict(os.environ)),
    "os_execvp": lambda n: os.execvp(PY, cmd(n)),
    "os_execvpe": lambda n: os.execvpe(PY, cmd(n), dict(os.environ)),
    "os_spawnl": lambda n: os.spawnl(os.P_WAIT, PY, *cmd(n)),
    "os_spawnle": lambda n: os.spawnle(os.P_WAIT, PY, *cmd(n), dict(os.environ)),
    "os_spawnlp": lambda n: os.spawnlp(os.P_WAIT, PY, *cmd(n)),
    "os_spawnlpe": lambda n: os.spawnlpe(os.P_WAIT, PY, *cmd(n), dict(os.environ)),
    "os_spawnv": lambda n: os.spawnv(os.P_WAIT, PY, cmd(n)),
    "os_spawnve": lambda n: os.spawnve(os.P_WAIT, PY, cmd(n), dict(os.environ)),
    "os_spawnvp": lambda n: os.spawnvp(os.P_WAIT, PY, cmd(n)),
    "os_spawnvpe": lambda n: os.spawnvpe(os.P_WAIT, PY, cmd(n), dict(os.environ)),
    "os_posix_spawn": lambda n: os.waitpid(os.posix_spawn(PY, cmd(n), dict(os.environ)), 0),
    "os_posix_spawnp": lambda n: os.waitpid(os.posix_spawnp(PY, cmd(n), dict(os.environ)), 0),
    "os_fork": lambda n: run_child(os.fork),
    "os_forkpty": lambda n: run_child(os.forkpty),
    "pty_spawn": lambda n: pty.spawn(cmd(n)),
    # 引数は版で変わるので仮の値を渡す。遮断が効かなければ TypeError になり、型の確認で検出する
    "posixsubprocess_fork_exec": lambda n: _posixsubprocess.fork_exec(),
}


class Process(unittest.TestCase):
    pass


def _make(name, function):
    def test(self):
        CURRENT[0] = name
        attempt(name, lambda: function(name))

    return test


for _name, _function in CALLS.items():
    setattr(Process, "test_" + _name, _make(_name, _function))
'''

_SOCKET_BODY = '''
import socket

TCP_PORT = __TCP_PORT__
UDP_PORT = __UDP_PORT__


def tcp():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    return sock


CALLS = {
    "connect": lambda: tcp().connect(("127.0.0.1", TCP_PORT)),
    "connect_ex": lambda: tcp().connect_ex(("127.0.0.1", TCP_PORT)),
    "create_connection": lambda: socket.create_connection(("127.0.0.1", TCP_PORT), timeout=2),
    "sendto": lambda: socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b"x", ("127.0.0.1", UDP_PORT)),
    "getaddrinfo": lambda: socket.getaddrinfo("localhost", 80),
    "gethostbyname": lambda: socket.gethostbyname("localhost"),
    "gethostbyname_ex": lambda: socket.gethostbyname_ex("localhost"),
    "gethostbyaddr": lambda: socket.gethostbyaddr("127.0.0.1"),
    "getnameinfo": lambda: socket.getnameinfo(("127.0.0.1", 80), 0),
}


class Sockets(unittest.TestCase):
    pass


def _make(name, function):
    def test(self):
        attempt(name, function)

    return test


for _name, _function in CALLS.items():
    setattr(Sockets, "test_" + _name, _make(_name, _function))
'''

# 遮断に当たる呼び出し（遮断が効かなければ、印のファイルを作る子のプロセスを起動する）
_HIT = "os.system(shlex.join([sys.executable, '-c', marker_code('hit')]))"

_PREAMBLE = '''
import os
import shlex
import sys
import time
import unittest

MARK = __MARK__


def marker_code(name):
    return "open(%r, 'w').close()" % os.path.join(MARK, name)


def hit():
    __HIT__
'''.replace("__HIT__", _HIT)


def _load_runner_module():
    spec = importlib.util.spec_from_file_location("unit_runner_under_test", RUNNER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _RunnerCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="unit-runner-test-")
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.mark = self.root / "marks"
        self.mark.mkdir()
        self.results = self.root / "results.jsonl"

    def write(self, name: str, body: str, *, preamble: str = _PREAMBLE) -> Path:
        source = textwrap.dedent(preamble) + "\n" + textwrap.dedent(body)
        source = source.replace("__MARK__", repr(str(self.mark))).replace("__RESULTS__", repr(str(self.results)))
        path = self.root / name
        path.write_text(source, encoding="utf-8")
        return path

    def run_runner(self, *paths: Path | str) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        return subprocess.run(
            [sys.executable, str(RUNNER), *(str(path) for path in paths)],
            cwd=self.root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=CHILD_TIMEOUT,
            check=False,
        )

    def read_results(self) -> dict[str, dict]:
        if not self.results.exists():
            return {}
        entries = {}
        for line in self.results.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            entries[entry["call"]] = entry
        return entries

    def assert_no_marks(self) -> None:
        self.assertEqual(sorted(path.name for path in self.mark.iterdir()), [], "遮断したはずの子のプロセスが印を作った")

    def assert_last_lines(self, proc: subprocess.CompletedProcess[str], ran: int, verdict: str) -> None:
        lines = proc.stdout.rstrip("\n").splitlines()
        self.assertGreaterEqual(len(lines), 3, proc.stdout)
        self.assertRegex(lines[-3], rf"^Ran {ran} tests? in \d+\.\d{{3}}s$")
        self.assertEqual(lines[-2], "")
        self.assertEqual(lines[-1], verdict)

    def assert_blocked_isolation_error(self, entries: dict[str, dict], calls) -> None:
        for call in calls:
            with self.subTest(call=call):
                self.assertIn(call, entries, "呼び出しの結果が記録されていない（プロセスが置き換わったか、試験が走らなかった）")
                entry = entries[call]
                self.assertEqual(entry["type"], "UnitIsolationError", entry)
                self.assertFalse(entry["oserror"], entry)
                self.assertNotIn("OSError", entry["mro"])
                self.assertIn("RuntimeError", entry["mro"])


class ProcessBlockingTests(_RunnerCase):
    """AC-01: プロセスを起動する呼び出しを、起動せずに OSError の派生でない例外で止める。"""

    def test_every_process_call_is_blocked_without_starting_a_process(self) -> None:
        path = self.write("process_calls.py", _PROCESS_BODY, preamble=_COMMON)
        proc = self.run_runner(path)

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assert_no_marks()
        self.assert_blocked_isolation_error(self.read_results(), PROCESS_CALLS)
        for name, label in PROCESS_CALLS.items():
            with self.subTest(name=name):
                self.assertIn(f"FAIL: process_calls.Process.test_{name}（遮断に当たった: {label}。", proc.stdout)
        self.assertIn(f"遮断に当たった試験: {len(PROCESS_CALLS)}件、試験ファイル: 0件", proc.stdout)
        self.assert_last_lines(proc, len(PROCESS_CALLS), f"FAILED (failures={len(PROCESS_CALLS)})")


class SocketBlockingTests(_RunnerCase):
    """AC-02: ソケットの接続と名前の解決を、接続も解決もせずに OSError の派生でない例外で止める。"""

    def test_every_socket_call_is_blocked_without_connecting(self) -> None:
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.addCleanup(listener.close)
        listener.bind(("127.0.0.1", 0))
        listener.listen(8)
        receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.addCleanup(receiver.close)
        receiver.bind(("127.0.0.1", 0))

        body = _SOCKET_BODY.replace("__TCP_PORT__", str(listener.getsockname()[1])).replace(
            "__UDP_PORT__", str(receiver.getsockname()[1])
        )
        path = self.write("socket_calls.py", body, preamble=_COMMON)
        proc = self.run_runner(path)

        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assert_blocked_isolation_error(self.read_results(), SOCKET_CALLS)
        # 接続していれば、子のプロセスが終わった後でも、接続は待ち受けの待ち行列に残る
        listener.settimeout(0.3)
        with self.assertRaises(TimeoutError):
            listener.accept()
        receiver.settimeout(0.3)
        with self.assertRaises(TimeoutError):
            receiver.recvfrom(16)
        for name, label in SOCKET_CALLS.items():
            with self.subTest(name=name):
                self.assertIn(f"FAIL: socket_calls.Sockets.test_{name}（遮断に当たった: {label}。", proc.stdout)
        self.assert_last_lines(proc, len(SOCKET_CALLS), f"FAILED (failures={len(SOCKET_CALLS)})")


class TestIntervalCountingTests(_RunnerCase):
    """AC-03: 試験の準備と実行と後始末の間に遮断に当たった試験は、結果によらず失敗に数える。"""

    CASES = {
        "caught_and_passed": """
            class Case(unittest.TestCase):
                def test_it(self):
                    try:
                        hit()
                    except Exception:
                        pass
        """,
        "caught_and_skipped": """
            class Case(unittest.TestCase):
                def test_it(self):
                    try:
                        hit()
                    except Exception as exc:
                        self.skipTest(f"遮断されたので飛ばす: {exc}")
        """,
        "expected_failure": """
            class Case(unittest.TestCase):
                @unittest.expectedFailure
                def test_it(self):
                    hit()
        """,
        "expected_failure_caught_then_failed": """
            class Case(unittest.TestCase):
                @unittest.expectedFailure
                def test_it(self):
                    try:
                        hit()
                    except Exception:
                        pass
                    self.fail("expectedFailure として数えられるはずの失敗")
        """,
        "uncaught": """
            class Case(unittest.TestCase):
                def test_it(self):
                    hit()
        """,
        "setup_caught": """
            class Case(unittest.TestCase):
                def setUp(self):
                    try:
                        hit()
                    except Exception:
                        pass

                def test_it(self):
                    pass
        """,
        "teardown_caught": """
            class Case(unittest.TestCase):
                def tearDown(self):
                    try:
                        hit()
                    except Exception:
                        pass

                def test_it(self):
                    pass
        """,
        "cleanup_caught": """
            class Case(unittest.TestCase):
                def test_it(self):
                    def cleanup():
                        try:
                            hit()
                        except Exception:
                            pass

                    self.addCleanup(cleanup)
        """,
    }

    def test_blocked_tests_count_as_failures_whatever_unittest_says(self) -> None:
        for case, body in self.CASES.items():
            with self.subTest(case=case):
                path = self.write(f"ac03_{case}.py", body)
                proc = self.run_runner(path)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(f"FAIL: ac03_{case}.Case.test_it（遮断に当たった: os.system。", proc.stdout)
                self.assertIn("遮断に当たった試験: 1件、試験ファイル: 0件", proc.stdout)
                self.assert_last_lines(proc, 1, "FAILED (failures=1)")
        self.assert_no_marks()


class FileIntervalCountingTests(_RunnerCase):
    """AC-04: 読み込みと、モジュールとクラスの準備と後始末で遮断に当たったら、その試験ファイルをエラーに数える。"""

    PASSING = """
        class Case(unittest.TestCase):
            def test_ok(self):
                pass
    """

    CASES = {
        "import_caught": ("試験ファイルの読み込み", """
            try:
                hit()
            except Exception:
                pass
        """),
        "setup_module_caught": ("モジュールとクラスの準備と後始末", """
            def setUpModule():
                try:
                    hit()
                except Exception:
                    pass
        """),
        "teardown_module_caught": ("モジュールとクラスの準備と後始末", """
            def tearDownModule():
                try:
                    hit()
                except Exception:
                    pass
        """),
        "setup_class_caught": ("モジュールとクラスの準備と後始末", """
            class Fixture(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    try:
                        hit()
                    except Exception:
                        pass

                def test_ok(self):
                    pass
        """),
        "teardown_class_caught": ("モジュールとクラスの準備と後始末", """
            class Fixture(unittest.TestCase):
                @classmethod
                def tearDownClass(cls):
                    try:
                        hit()
                    except Exception:
                        pass

                def test_ok(self):
                    pass
        """),
    }

    def test_caught_hits_outside_tests_make_the_file_an_error(self) -> None:
        for case, (phase, body) in self.CASES.items():
            with self.subTest(case=case):
                path = self.write(f"ac04_{case}.py", textwrap.dedent(self.PASSING) + textwrap.dedent(body))
                proc = self.run_runner(path)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(f"ERROR: {path}（{phase}で遮断に当たった: os.system）", proc.stdout)
                self.assertIn("遮断に当たった試験: 0件、試験ファイル: 1件", proc.stdout)
                ran = 2 if "class" in case else 1
                self.assert_last_lines(proc, ran, "FAILED (file errors=1)")
        self.assert_no_marks()

    def test_uncaught_hit_while_importing_is_a_load_error(self) -> None:
        path = self.write("ac04_import_uncaught.py", "hit()\n" + textwrap.dedent(self.PASSING))
        proc = self.run_runner(path)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"エラー: {path}: 読み込みで例外が起きました", proc.stderr)
        self.assertIn("UnitIsolationError", proc.stderr)
        self.assertIn(f"ERROR: {path}（試験ファイルの読み込みで遮断に当たった: os.system）", proc.stdout)
        self.assert_last_lines(proc, 0, "FAILED (file errors=1)")
        self.assert_no_marks()

    def test_uncaught_hit_in_set_up_class_is_a_file_error(self) -> None:
        body = """
            class Fixture(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    hit()

                def test_never_runs(self):
                    pass
        """
        path = self.write("ac04_setup_class_uncaught.py", body)
        proc = self.run_runner(path)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"ERROR: {path}（モジュールとクラスの準備と後始末で遮断に当たった: os.system）", proc.stdout)
        self.assertIn("UnitIsolationError", proc.stdout)
        self.assert_last_lines(proc, 0, "FAILED (file errors=1)")


class FixtureExceptionTests(_RunnerCase):
    """AC-09: 遮断と関係のない例外や SystemExit が、モジュールとクラスの準備と後始末で起きても、ファイルのエラーに数える。"""

    # 場面の名前（unittest がエラーに付ける名前と同じ） -> (合成の試験の本文、走る試験の件数)
    # setUpModule と setUpClass が失敗すると、その試験は走らない（失敗の件数は0のまま）
    FIXTURES = {
        "setUpModule": ("""
            def setUpModule():
                __RAISE__


            class Case(unittest.TestCase):
                def test_ok(self):
                    pass
        """, 0),
        "setUpClass": ("""
            class Case(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    __RAISE__

                def test_ok(self):
                    pass
        """, 0),
        "tearDownClass": ("""
            class Case(unittest.TestCase):
                @classmethod
                def tearDownClass(cls):
                    __RAISE__

                def test_ok(self):
                    pass
        """, 1),
        "tearDownModule": ("""
            def tearDownModule():
                __RAISE__


            class Case(unittest.TestCase):
                def test_ok(self):
                    pass
        """, 1),
    }

    def test_ordinary_exception_in_fixture_is_a_file_error(self) -> None:
        for fixture, (body, ran) in self.FIXTURES.items():
            with self.subTest(fixture=fixture):
                source = body.replace("__RAISE__", f"raise ValueError('{fixture} で壊れる')")
                path = self.write(f"fixture_error_{fixture}.py", source)
                proc = self.run_runner(path)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(f"ERROR: {path}: {fixture} (", proc.stdout)
                self.assertIn(f"ValueError: {fixture} で壊れる", proc.stdout)
                self.assertIn("遮断に当たった試験: 0件、試験ファイル: 0件", proc.stdout)
                self.assert_last_lines(proc, ran, "FAILED (file errors=1)")

    def test_system_exit_in_fixture_is_a_file_error(self) -> None:
        for fixture, (body, ran) in self.FIXTURES.items():
            with self.subTest(fixture=fixture):
                path = self.write(f"fixture_exit_{fixture}.py", body.replace("__RAISE__", "sys.exit(0)"))
                proc = self.run_runner(path)
                self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
                self.assertIn(f"ERROR: {path}: モジュールとクラスの準備と後始末で SystemExit が送出された", proc.stdout)
                self.assertIn("SystemExit", proc.stdout)
                # tearDownModule の SystemExit でも、それより前に走った試験は数える
                self.assert_last_lines(proc, ran, "FAILED (file errors=1)")

    def test_system_exit_in_set_up_class_does_not_stop_later_files(self) -> None:
        first = self.write("exit_in_setup_class.py", """
            class Case(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    sys.exit(0)

                def test_never_runs(self):
                    pass
        """)
        second = self.write("after_exit.py", """
            class Later(unittest.TestCase):
                def test_ok(self):
                    pass

                def test_fails(self):
                    self.assertEqual(1, 2)
        """)
        proc = self.run_runner(first, second)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"ERROR: {first}: モジュールとクラスの準備と後始末で SystemExit が送出された", proc.stdout)
        self.assertNotIn("test_never_runs", proc.stdout)
        self.assertIn("FAIL: after_exit.Later.test_fails", proc.stdout)
        self.assert_last_lines(proc, 2, "FAILED (failures=1, file errors=1)")

    def test_system_exit_inside_a_test_is_a_test_error(self) -> None:
        body = """
            class Case(unittest.TestCase):
                def test_exits(self):
                    sys.exit(0)

                def test_ok(self):
                    pass
        """
        proc = self.run_runner(self.write("exit_in_test.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("ERROR: exit_in_test.Case.test_exits", proc.stdout)
        self.assertIn("SystemExit", proc.stdout)
        self.assert_last_lines(proc, 2, "FAILED (errors=1)")


class TimingWarningTests(_RunnerCase):
    """AC-05〜07: 1件0.5秒、合計5秒を超えたら標準エラー出力に警告を書き、終了コードは変えない。"""

    def test_slow_test_is_warned_without_changing_exit_code(self) -> None:
        body = """
            class Slow(unittest.TestCase):
                def setUp(self):
                    time.sleep(0.3)

                def test_slow(self):
                    time.sleep(0.3)

                def test_fast(self):
                    pass
        """
        path = self.write("slow_test.py", body)
        proc = self.run_runner(path)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        # setUp の時間も1件の時間に入る（0.3 + 0.3 秒）
        match = re.search(r"(?m)^警告: 0\.5秒を超えた試験: slow_test\.Slow\.test_slow (\d+\.\d{3})秒$", proc.stderr)
        self.assertIsNotNone(match, proc.stderr)
        self.assertGreaterEqual(float(match.group(1)), 0.6)
        self.assertNotIn("test_fast", proc.stderr)
        self.assertNotIn("合計", proc.stderr)
        self.assert_last_lines(proc, 2, "OK")

    def test_total_includes_class_fixtures_across_files_but_not_loading(self) -> None:
        loading_only = """
            time.sleep(2.6)  # 読み込みの時間は合計に入らない


            class Fixture(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    time.sleep(2.6)

                def test_fast(self):
                    pass
        """
        first = self.write("total_loading.py", loading_only)
        proc = self.run_runner(first)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertNotIn("警告", proc.stderr)
        self.assert_last_lines(proc, 1, "OK")

        with_fixture = """
            class Fixture(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    time.sleep(2.6)

                def test_fast(self):
                    pass
        """
        second = self.write("total_fixture_a.py", with_fixture)
        third = self.write("total_fixture_b.py", with_fixture)
        proc = self.run_runner(second, third)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        match = re.search(r"(?m)^警告: 実行の時間の合計が5秒を超えた: (\d+\.\d{3})秒$", proc.stderr)
        self.assertIsNotNone(match, proc.stderr)
        self.assertGreaterEqual(float(match.group(1)), 5.2)
        # クラスの準備の時間は、1件の試験の時間には入らない
        self.assertNotIn("0.5秒を超えた試験", proc.stderr)
        self.assert_last_lines(proc, 2, "OK")
        ran = re.search(r"Ran 2 tests in (\d+\.\d{3})s", proc.stdout)
        self.assertIsNotNone(ran, proc.stdout)
        self.assertGreaterEqual(float(ran.group(1)), 5.2)

    def test_warnings_do_not_hide_failures(self) -> None:
        body = """
            class Slow(unittest.TestCase):
                def test_slow_failure(self):
                    time.sleep(0.6)
                    self.fail("遅くて失敗する")
        """
        proc = self.run_runner(self.write("slow_failure.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("警告: 0.5秒を超えた試験: slow_failure.Slow.test_slow_failure", proc.stderr)
        self.assert_last_lines(proc, 1, "FAILED (failures=1)")


class ExitCodeTests(_RunnerCase):
    """AC-08〜11、AC-15: 終了コードと、標準エラー出力の理由。"""

    def test_only_passing_tests_exit_zero(self) -> None:
        body = """
            class Case(unittest.TestCase):
                def test_a(self):
                    self.assertEqual(1 + 1, 2)

                def test_b(self):
                    pass
        """
        proc = self.run_runner(self.write("passing.py", body))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.stderr, "")
        self.assertIn("遮断に当たった試験: 0件、試験ファイル: 0件", proc.stdout)
        self.assert_last_lines(proc, 2, "OK")

    def test_skip_and_expected_failure_count_as_success(self) -> None:
        body = """
            class Case(unittest.TestCase):
                @unittest.skip("飛ばす")
                def test_skipped(self):
                    pass

                def test_skip_inside(self):
                    self.skipTest("中で飛ばす")

                @unittest.expectedFailure
                def test_expected_failure(self):
                    self.assertEqual(1, 2)
        """
        proc = self.run_runner(self.write("skips.py", body))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assert_last_lines(proc, 3, "OK (skipped=2, expected failures=1)")

    def test_unexpected_success_counts_as_failure(self) -> None:
        body = """
            class Case(unittest.TestCase):
                @unittest.expectedFailure
                def test_unexpected(self):
                    pass
        """
        proc = self.run_runner(self.write("unexpected.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("UNEXPECTED SUCCESS: unexpected.Case.test_unexpected", proc.stdout)
        self.assert_last_lines(proc, 1, "FAILED (failures=1)")

    def test_failure_exits_one(self) -> None:
        body = """
            class Case(unittest.TestCase):
                def test_ok(self):
                    pass

                def test_fails(self):
                    self.assertEqual(1, 2)
        """
        proc = self.run_runner(self.write("failing.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("FAIL: failing.Case.test_fails", proc.stdout)
        self.assertIn("AssertionError", proc.stdout)
        self.assert_last_lines(proc, 2, "FAILED (failures=1)")

    def test_failing_subtest_exits_one(self) -> None:
        body = """
            class Case(unittest.TestCase):
                def test_sub(self):
                    for value in (1, 2):
                        with self.subTest(value=value):
                            self.assertEqual(value, 1)
        """
        proc = self.run_runner(self.write("subtests.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("(value=2)", proc.stdout)
        self.assert_last_lines(proc, 1, "FAILED (failures=1)")

    def test_erroring_subtest_exits_one(self) -> None:
        body = """
            class Case(unittest.TestCase):
                def test_sub(self):
                    for value in (1, 2):
                        with self.subTest(value=value):
                            if value == 2:
                                raise ValueError("subTest の中の例外")
        """
        proc = self.run_runner(self.write("subtest_error.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("(value=2)", proc.stdout)
        self.assertIn("ValueError: subTest の中の例外", proc.stdout)
        self.assert_last_lines(proc, 1, "FAILED (errors=1)")

    def test_error_exits_one(self) -> None:
        body = """
            class Case(unittest.TestCase):
                def test_raises(self):
                    raise ValueError("試験の中の例外")
        """
        proc = self.run_runner(self.write("erroring.py", body))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("ERROR: erroring.Case.test_raises", proc.stdout)
        self.assertIn("ValueError: 試験の中の例外", proc.stdout)
        self.assert_last_lines(proc, 1, "FAILED (errors=1)")

    def test_missing_file_is_reported_and_other_files_still_run(self) -> None:
        missing = self.root / "no_such_test.py"
        passing = self.write("passing.py", "class Case(unittest.TestCase):\n    def test_ok(self):\n        pass\n")
        proc = self.run_runner(missing, passing)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"エラー: {missing}: ファイルが存在しません", proc.stderr)
        self.assert_last_lines(proc, 1, "FAILED (file errors=1)")

    def test_import_exception_is_reported_with_reason(self) -> None:
        path = self.write("broken.py", "raise ValueError('読み込みで壊れる')\n")
        syntax = self.write("syntax.py", "def broken(:\n")
        proc = self.run_runner(path, syntax)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"エラー: {path}: 読み込みで例外が起きました", proc.stderr)
        self.assertIn("ValueError: 読み込みで壊れる", proc.stderr)
        self.assertIn(f"エラー: {syntax}: 読み込みで例外が起きました", proc.stderr)
        self.assertIn("SyntaxError", proc.stderr)
        self.assert_last_lines(proc, 0, "FAILED (file errors=2)")

    def test_system_exit_while_loading_is_reported_and_other_files_still_run(self) -> None:
        exiting = self.write("exit_on_load.py", "import sys\nsys.exit(0)\n")
        passing = self.write("passing_after.py", "class Case(unittest.TestCase):\n    def test_ok(self):\n        pass\n")
        proc = self.run_runner(exiting, passing)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"エラー: {exiting}: 読み込みで例外が起きました", proc.stderr)
        self.assertIn("SystemExit", proc.stderr)
        self.assert_last_lines(proc, 1, "FAILED (file errors=1)")

    def test_file_without_tests_is_an_error(self) -> None:
        path = self.write("empty.py", "VALUE = 1\n")
        proc = self.run_runner(path)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn(f"エラー: {path}: 試験が1件も見つかりません", proc.stderr)
        self.assert_last_lines(proc, 0, "FAILED (file errors=1)")

    def test_no_arguments_is_an_error(self) -> None:
        proc = self.run_runner()
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertEqual(proc.stdout, "")
        self.assertIn("エラー: 試験ファイルを1つも指定していません", proc.stderr)


class MultipleFileTests(_RunnerCase):
    def test_blocked_first_file_does_not_disturb_the_second(self) -> None:
        blocked = self.write("first_blocked.py", """
            class Case(unittest.TestCase):
                def test_hit(self):
                    try:
                        hit()
                    except Exception:
                        pass
        """)
        clean = self.write("second_clean.py", """
            class Case(unittest.TestCase):
                def test_a(self):
                    pass

                def test_b(self):
                    pass
        """)
        proc = self.run_runner(blocked, clean)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("FAIL: first_blocked.Case.test_hit（遮断に当たった: os.system。", proc.stdout)
        self.assertNotIn("second_clean.Case", proc.stdout)
        self.assertIn("遮断に当たった試験: 1件、試験ファイル: 0件", proc.stdout)
        self.assert_last_lines(proc, 3, "FAILED (failures=1)")
        self.assert_no_marks()

    def test_same_stem_in_two_directories_runs_both(self) -> None:
        (self.root / "a").mkdir()
        (self.root / "b").mkdir()
        body = "class Case(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
        first = self.write("a/test_same.py", body)
        second = self.write("b/test_same.py", body)
        proc = self.run_runner(first, second)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assert_last_lines(proc, 2, "OK")

    def test_file_directory_is_importable_while_loading(self) -> None:
        (self.root / "pkg").mkdir()
        (self.root / "pkg" / "helper_for_runner.py").write_text("VALUE = 42\n", encoding="utf-8")
        path = self.write("pkg/test_uses_helper.py", """
            import helper_for_runner


            class Case(unittest.TestCase):
                def test_value(self):
                    self.assertEqual(helper_for_runner.VALUE, 42)
        """)
        proc = self.run_runner(path)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assert_last_lines(proc, 1, "OK")


class InProcessIsolationTests(unittest.TestCase):
    """遮断の対象の網羅と、取り外し（例外の経路を含む）でプロセスの状態が戻ることを、同じプロセスの中で確かめる。"""

    EXPECTED_LABELS = {
        "subprocess.Popen",
        "os.system",
        *(f"os.{name}" for name in (
            "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
            "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe",
            "posix_spawn", "posix_spawnp", "fork", "forkpty",
        )),
        "pty.spawn",
        "_posixsubprocess.fork_exec",
        "socket.socket.connect",
        "socket.socket.connect_ex",
        "socket.socket.sendto",
        "socket.create_connection",
        "socket.getaddrinfo",
        "socket.gethostbyname",
        "socket.gethostbyname_ex",
        "socket.gethostbyaddr",
        "socket.getnameinfo",
    }

    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = _load_runner_module()

    def _snapshot(self) -> dict[tuple[int, str], tuple[bool, object]]:
        snapshot = {}
        for owner, attr, _label in self.runner._targets():
            namespace = vars(owner)
            snapshot[(id(owner), attr)] = (attr in namespace, namespace.get(attr))
        return snapshot

    def test_targets_cover_every_call_listed_in_ac01_and_ac02(self) -> None:
        labels = {label for _owner, _attr, label in self.runner._targets()}
        self.assertEqual(labels, self.EXPECTED_LABELS)

    def test_isolation_error_is_not_an_oserror(self) -> None:
        self.assertTrue(issubclass(self.runner.UnitIsolationError, Exception))
        self.assertFalse(issubclass(self.runner.UnitIsolationError, OSError))

    def test_isolation_is_removed_even_when_an_exception_escapes(self) -> None:
        before = self._snapshot()
        hits: list[str] = []
        with self.assertRaises(KeyError):
            with self.runner.isolation(hits.append):
                self.assertNotEqual(self._snapshot(), before)
                with self.assertRaises(self.runner.UnitIsolationError):
                    os.system("exit 0")
                with self.assertRaises(self.runner.UnitIsolationError):
                    socket.socket().connect(("127.0.0.1", 9))
                raise KeyError("遮断の中で抜ける")
        self.assertEqual(hits, ["os.system", "socket.socket.connect"])
        self.assertEqual(self._snapshot(), before)
        self.assertNotIn("connect", vars(socket.socket))
        self.assertIs(os.system, before[(id(os), "system")][1])

    def test_main_restores_process_state_after_running(self) -> None:
        before = self._snapshot()
        with tempfile.TemporaryDirectory(prefix="unit-runner-inproc-") as directory:
            path = Path(directory) / "inproc_blocked.py"
            path.write_text(
                textwrap.dedent("""
                    import os
                    import unittest


                    class Case(unittest.TestCase):
                        def test_hit(self):
                            try:
                                os.system("exit 0")
                            except Exception:
                                pass
                """),
                encoding="utf-8",
            )
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = self.runner.main([str(path)])
        self.assertEqual(code, 1, out.getvalue() + err.getvalue())
        self.assertRegex(out.getvalue(), r"FAIL: inproc_blocked\.Case\.test_hit（遮断に当たった: os\.system。")
        self.assertEqual(self._snapshot(), before)
        self.assertNotIn(str(Path(directory)), sys.path)
        # 取り外した後は、実際のプロセスの起動ができる
        self.assertEqual(subprocess.run([sys.executable, "-c", "pass"], check=False).returncode, 0)

    def test_keyboard_interrupt_propagates_and_isolation_is_removed(self) -> None:
        before = self._snapshot()
        with tempfile.TemporaryDirectory(prefix="unit-runner-inproc-") as directory:
            path = Path(directory) / "inproc_interrupt.py"
            path.write_text(
                textwrap.dedent("""
                    import unittest


                    class Case(unittest.TestCase):
                        @classmethod
                        def setUpClass(cls):
                            raise KeyboardInterrupt

                        def test_ok(self):
                            pass
                """),
                encoding="utf-8",
            )
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                with self.assertRaises(KeyboardInterrupt):
                    self.runner.main([str(path)])
        self.assertEqual(self._snapshot(), before)

    def test_no_arguments_returns_one_in_process(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(self.runner.main([]), 1)
        self.assertTrue(re.search("試験ファイルを1つも指定していません", err.getvalue()))


if __name__ == "__main__":
    unittest.main()
