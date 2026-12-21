"""ArchCheck（`tests/tools/arch_check.py`）の試験（REQ-008 の AC-01〜12）。

小さな合成のパッケージと Git の履歴を試験の一時ディレクトリに作り、ArchCheck を実行して、違反の報告、
循環とその例外、古くなった例外、変えた関数の複雑度と引数の数の警告、終了コードを確かめる。
Git と ruff を子のプロセスとして起動するので、unit の層（`tests/unit/`）に置かない。ruff 0.17.8 が要る。

`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_arch_check.py`
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import arch_check  # noqa: E402
from test_changed_lines import GitSandbox  # noqa: E402

ARCH_CHECK = TOOLS / "arch_check.py"
CHILD_TIMEOUT = 300


def complex_function(name: str, complexity: int, decorator: str | None = None) -> str:
    """循環的複雑度が `complexity` の関数（`if` を1つ足すごとに1増える）。"""
    lines = [f"@{decorator}\n"] if decorator else []
    lines.append(f"def {name}(x):\n")
    for index in range(1, complexity):
        lines.append(f"    if x == {index}:\n        return {index}\n")
    lines.append("    return 0\n")
    return "".join(lines)


def args_function(name: str, names: list[str], suffix: str = "") -> str:
    return f"def {name}({', '.join(names)}):{suffix}\n    return None\n"


class ArchCheckCase(unittest.TestCase):
    """合成のパッケージ `pkg`（`src/pkg`）と設定を持つ Git のリポジトリで ArchCheck を実行する。"""

    pure_core: list[str] = []
    cycle_exceptions: list[list[str]] = []

    def setUp(self):
        self.sandbox = GitSandbox(self)
        self.write("src/pkg/__init__.py", "__version__ = '1'\n")
        self.write_config()

    def write(self, path: str, text: str) -> None:
        self.sandbox.write(path, text)

    def write_config(self, pure_core=None, cycle_exceptions=None, **overrides) -> None:
        package = {"name": "pkg", "path": "src/pkg",
                   "pureCore": self.pure_core if pure_core is None else pure_core,
                   "cycleExceptions": self.cycle_exceptions if cycle_exceptions is None else cycle_exceptions}
        package.update(overrides)
        (self.sandbox.root / "arch-config.json").write_text(
            json.dumps({"schemaVersion": "1.0", "packages": [package]}), encoding="utf-8")

    def commit(self) -> str:
        return self.sandbox.commit("src", "arch-config.json")

    def run_check(self, base: str | None = "HEAD", *, config: str = "arch-config.json",
                  ruff_command: list[str] | None = None, cwd: Path | None = None) -> tuple[int, str, str]:
        argv = ["--config", config]
        if base is not None:
            argv += ["--base", base]
        stdout, stderr = io.StringIO(), io.StringIO()
        code = arch_check.main(argv, cwd=self.sandbox.root if cwd is None else cwd, ruff_command=ruff_command,
                               stdout=stdout, stderr=stderr)
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_result(self, result, code: int, violations: int | None = None) -> None:
        actual, stdout, stderr = result
        self.assertEqual(actual, code, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        if violations is not None:
            self.assertIn(f"ArchCheck: 違反 {violations} 件", stdout)

    def warnings(self, stderr: str) -> list[str]:
        return [line for line in stderr.splitlines() if line.startswith("警告:")]


class PureCoreTests(ArchCheckCase):
    """AC-01、AC-02、AC-08: 純粋核の依存の向きの違反と終了コード1。"""

    pure_core = ["pkg", "pkg.core", "pkg.helper"]

    def test_unlisted_same_package_imports_are_reported_with_module_and_line(self):
        """AC-01、AC-08: 相対と絶対の形、遅延の import のどれでも、列挙していないモジュールへの import は違反。"""
        self.write("src/pkg/shell.py", "def run():\n    return 1\n")
        self.write("src/pkg/helper.py", "X = 1\n")
        self.write("src/pkg/core.py", """\
            from . import shell
            from pkg.shell import run
            import pkg.shell as alias
            from . import helper
            from pkg import __version__
            import json
            import ruamel.yaml


            def lazy():
                from .shell import run as again
                return again
            """)
        self.commit()
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=4)
        violations = [line for line in stdout.splitlines() if line.startswith("純粋核の違反")]
        self.assertEqual(len(violations), 4)
        for line in (1, 2, 3, 11):
            self.assertTrue(any(f"pkg.core（src/pkg/core.py:{line}）" in v and "pkg.shell" in v for v in violations),
                            f"{line} 行の違反がありません: {violations}")
        self.assertFalse(any(":4）" in v or ":5）" in v or ":6）" in v or ":7）" in v for v in violations))

    def test_import_of_the_package_init_depends_on_the_listing(self):
        """AC-01: `from pkg import __version__` は `pkg` への辺で、`pkg` を列挙しなければ違反。"""
        self.write("src/pkg/core.py", "from pkg import __version__\n")
        self.write("src/pkg/helper.py", "")
        self.commit()
        self.assert_result(self.run_check(), 0, violations=0)
        self.write_config(pure_core=["pkg.core", "pkg.helper"])
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=1)
        self.assertIn("pkg.core（src/pkg/core.py:1）が、純粋核に列挙していない pkg を import", stdout)

    def test_io_modules_are_reported(self):
        """AC-02: `subprocess`、`socket`、`shutil`、`tempfile` の import は、どの形でも違反。TYPE_CHECKING の本体は除く。"""
        self.write("src/pkg/helper.py", "")
        self.write("src/pkg/core.py", """\
            import subprocess
            import socket as sock
            from shutil import rmtree
            import os, tempfile
            from typing import TYPE_CHECKING
            import pathlib
            if TYPE_CHECKING:
                import subprocess as typed
            else:
                import shutil


            def lazy():
                from tempfile import mkdtemp
                return mkdtemp
            """)
        self.write("src/pkg/shell.py", "import subprocess\nimport socket\n")  # 純粋核でないモジュールは違反にしない
        self.commit()
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=6)
        expected = {1: "subprocess", 2: "socket", 3: "shutil", 4: "tempfile", 10: "shutil", 14: "tempfile"}
        for line, module in expected.items():
            self.assertIn(f"pkg.core（src/pkg/core.py:{line}）が、I/O のモジュール {module} を import", stdout)
        self.assertNotIn("src/pkg/core.py:8", stdout)
        self.assertNotIn("pkg.shell（", stdout)

    def test_import_of_a_module_missing_from_the_working_tree_is_a_violation(self):
        """AC-01（TASK-028 の設計）: 作業ツリーにない同じパッケージのモジュールを名指す import も違反にする。"""
        self.write("src/pkg/helper.py", "")
        self.write("src/pkg/core.py", "from pkg.gone import thing\n")
        self.commit()
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=1)
        self.assertIn("pkg.gone（作業ツリーにないモジュール）", stdout)

    def test_clean_pure_core_exits_zero(self):
        """AC-09: 違反がなければ終了コード0。"""
        self.write("src/pkg/helper.py", "import json\n")
        self.write("src/pkg/core.py", "from . import helper\nimport re\n")
        self.write("src/pkg/shell.py", "from . import core\nimport subprocess\n")
        self.commit()
        self.assert_result(self.run_check(), 0, violations=0)


class CycleTests(ArchCheckCase):
    """AC-03〜05: 循環、例外、古くなった例外。"""

    def write_cycle(self) -> None:
        self.write("src/pkg/a.py", "from . import b\n")
        self.write("src/pkg/b.py", "def f():\n    import pkg.c\n")
        self.write("src/pkg/c.py", "from pkg.a import thing\n")  # thing はモジュールでない: pkg.a へ
        self.write("src/pkg/d.py", "from . import e\n")
        self.write("src/pkg/e.py", "import pkg.d as d\n")
        self.write("src/pkg/f.py", "from . import a\nimport pkg.f\n")  # 循環に入らない辺と自己の辺

    def test_cycles_are_violations(self):
        """AC-03、AC-08: 例外に当たらない循環は、1つの循環を1件の違反として報告する。"""
        self.write_cycle()
        self.commit()
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=2)
        self.assertIn("循環: pkg.a, pkg.b, pkg.c\n", stdout)
        self.assertIn("循環: pkg.d, pkg.e\n", stdout)
        self.assertNotIn("pkg.f", stdout)

    def test_implicit_parent_init_and_type_checking_do_not_make_cycles(self):
        """import の辺: 暗に実行する親の `__init__.py` への辺と、TYPE_CHECKING の本体の import は辺にしない。"""
        self.write("src/pkg/sub/__init__.py", "from .parser import parse\nfrom .scanner import scan\n")
        self.write("src/pkg/sub/parser.py", "from . import lexer\nfrom .scanner import scan\nimport pkg.sub.lexer\n")
        self.write("src/pkg/sub/lexer.py", "X = 1\n")
        self.write("src/pkg/sub/scanner.py", "def scan():\n    return 1\n")
        self.write("src/pkg/a.py", "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from . import b\n")
        self.write("src/pkg/b.py", "from . import a\n")
        self.commit()
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 0, violations=0)
        self.assertNotIn("循環", stdout)

    def test_type_checking_with_a_compound_condition_makes_a_cycle(self):
        """import の辺: 複合の条件の `if` と `else` の枝の import は辺にする。"""
        self.write("src/pkg/a.py", "from typing import TYPE_CHECKING\nif TYPE_CHECKING and True:\n    from . import b\n")
        self.write("src/pkg/b.py", "import typing\nif typing.TYPE_CHECKING:\n    pass\nelse:\n    from . import a\n")
        self.commit()
        code, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=1)
        self.assertIn("循環: pkg.a, pkg.b\n", stdout)

    def test_matching_exception_is_reported_and_not_counted(self):
        """AC-04、AC-09: 例外の集合が循環の集合と一致すれば、報告して違反に数えない（並びは問わない）。"""
        self.write_cycle()
        self.write_config(cycle_exceptions=[["pkg.c", "pkg.a", "pkg.b"], ["pkg.e", "pkg.d"]])
        self.commit()
        code, stdout, stderr = result = self.run_check()
        self.assert_result(result, 0, violations=0)
        self.assertIn("循環（例外に当たり、違反に数えない）: pkg.a, pkg.b, pkg.c\n", stdout)
        self.assertIn("循環（例外に当たり、違反に数えない）: pkg.d, pkg.e\n", stdout)
        self.assertEqual(self.warnings(stderr), [])

    def test_stale_exceptions_are_warnings(self):
        """AC-05: どの循環とも一致しない例外は警告。部分集合や上位集合は一致しない。警告だけなら終了コード0。"""
        self.write_cycle()
        self.write_config(cycle_exceptions=[["pkg.a", "pkg.b"], ["pkg.d", "pkg.e"]])
        self.commit()
        code, stdout, stderr = result = self.run_check()
        self.assert_result(result, 1, violations=1)
        self.assertIn("循環: pkg.a, pkg.b, pkg.c\n", stdout)
        self.assertEqual(self.warnings(stderr),
                         ["警告: パッケージ pkg の循環の例外 [pkg.a, pkg.b] に当たる循環がありません"])
        # 循環をなくすと、残った例外は古くなる。違反がなければ終了コード0
        self.write("src/pkg/c.py", "X = 1\n")
        self.write("src/pkg/e.py", "X = 1\n")
        self.write_config(cycle_exceptions=[["pkg.a", "pkg.b", "pkg.c"], ["pkg.d", "pkg.e"]])
        code, stdout, stderr = result = self.run_check()
        self.assert_result(result, 0, violations=0)
        self.assertEqual(len(self.warnings(stderr)), 2)
        self.assertNotIn("循環", stdout)


class ComplexityTests(ArchCheckCase):
    """AC-06、AC-07、AC-09: 変えた行を含む関数の複雑度と引数の数の警告。警告だけでは終了コード0。"""

    def build(self) -> str:
        functions = [
            complex_function("c10", 10), complex_function("c11", 11), complex_function("c15", 15),
            complex_function("c16", 16), complex_function("unchanged11", 11),
            complex_function("last11", 11) + "    pass\n",
            complex_function("decorated11", 11, decorator="staticmethod"),
            args_function("a5", ["a", "b", "c", "d", "e"]),
            args_function("a6", ["a", "b", "c", "d", "e", "f"]),
            args_function("a6dummy", ["a", "b", "c", "d", "e", "_unused"]),
            args_function("a6noqa", ["a", "b", "c", "d", "e", "f"], "  # noqa: PLR0913, C901"),
            args_function("a7unchanged", ["a", "b", "c", "d", "e", "f", "g"]),
        ]
        return "\n\n".join(functions)

    def test_thresholds_and_changed_functions(self):
        source = self.build()
        self.write("src/pkg/m.py", source)
        self.write("src/other.py", complex_function("outside", 20))  # パッケージの外
        base = self.commit()
        changed = source
        for name in ("c10", "c11", "c15", "c16"):
            changed = changed.replace(f"def {name}(x):\n    if x == 1:\n        return 1\n",
                                      f"def {name}(x):\n    if x == 1:\n        return -1\n")
        changed = changed.replace("    return 0\n    pass\n", "    return 0\n")  # last11 の最後の行を削除
        changed = changed.replace("@staticmethod\n", "@classmethod\n")  # デコレーターの行だけを変える
        for name in ("a5", "a6", "a6dummy", "a6noqa"):
            changed = changed.replace(f"def {name}(", f"def {name}(  ")  # def の行を変える
        self.write("src/pkg/m.py", changed)
        self.write("src/other.py", complex_function("outside", 21))
        code, stdout, stderr = result = self.run_check(base)
        self.assert_result(result, 0, violations=0)
        warnings = self.warnings(stderr)
        text = "\n".join(warnings)
        self.assertEqual(len(warnings), 7, text)
        self.assertNotIn(" c10 ", text)
        self.assertIn(" c11 の循環的複雑度が 11 で、10 を超えています\n", text + "\n")
        self.assertIn(" c15 の循環的複雑度が 15 で、10 を超えています\n", text + "\n")
        self.assertIn(" c16 の循環的複雑度が 16 で、10 を超えています。15 を超えているので、関数の分割を検討してください", text)
        self.assertIn(" last11 の循環的複雑度が 11 ", text)
        self.assertIn(" decorated11 の循環的複雑度が 11 ", text)
        self.assertNotIn("unchanged11", text)
        self.assertNotIn(" a5 ", text)
        self.assertIn(" a6 の引数の数が 6 です", text)
        self.assertNotIn("a6dummy", text)  # ruff の既定の dummy-variable-rgx に当たる引数は数えない
        self.assertIn(" a6noqa の引数の数が 6 です", text)  # 注記 noqa に従わない
        self.assertNotIn("a7unchanged", text)
        self.assertNotIn("outside", text)
        for warning in warnings:
            self.assertRegex(warning, r"^警告: src/pkg/m\.py:\d+ ")
        self.assertEqual(stdout.count("\n"), 1)  # 警告は標準出力に書かない

    def test_untracked_file_counts_every_function_as_changed(self):
        base = self.commit()
        self.write("src/pkg/new.py", complex_function("fresh", 12) + "\n\n" + args_function("wide", list("abcdef")))
        code, _, stderr = result = self.run_check(base)
        self.assert_result(result, 0, violations=0)
        warnings = self.warnings(stderr)
        self.assertEqual(len(warnings), 2, warnings)
        self.assertIn("src/pkg/new.py:1 fresh の循環的複雑度が 12", warnings[0])
        self.assertIn("wide の引数の数が 6 です", warnings[1])

    def test_nested_and_method_functions(self):
        source = ("class K:\n    def method(self, a, b, c, d, e):\n        return 1\n\n\n"
                  "def outer():\n    def inner(a, b, c, d, e, f):\n        return 1\n    return inner\n")
        self.write("src/pkg/m.py", source)
        base = self.commit()
        self.write("src/pkg/m.py", source.replace("        return 1\n    return inner", "        return 2\n    return inner"))
        code, _, stderr = result = self.run_check(base)
        self.assert_result(result, 0, violations=0)
        self.assertEqual(self.warnings(stderr),
                         ["警告: src/pkg/m.py:7 outer.<locals>.inner の引数の数が 6 です（6 以上）"])

    def test_warnings_with_violations_exit_one(self):
        """AC-08: 警告があっても、違反が1件以上なら終了コード1。"""
        self.write("src/pkg/a.py", "from . import b\n")
        self.write("src/pkg/b.py", "from . import a\n")
        base = self.commit()
        self.write("src/pkg/b.py", "from . import a\n\n\n" + complex_function("big", 12))
        code, stdout, stderr = result = self.run_check(base)
        self.assert_result(result, 1, violations=1)
        self.assertEqual(len(self.warnings(stderr)), 1)


class ErrorTests(ArchCheckCase):
    """AC-10〜12: 終了コード2と、標準エラー出力の理由。"""

    pure_core = ["pkg"]

    def setUp(self):
        super().setUp()
        self.write("src/pkg/a.py", "from . import b\n")
        self.write("src/pkg/b.py", "from . import a\n")  # 違反があっても、異常なら終了コード2
        self.base = self.commit()
        self.write("src/pkg/b.py", "from . import a\nX = 1\n")  # ruff を起動する変えた行

    def assert_error(self, result, *fragments: str) -> None:
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertIn("エラー:", stderr)
        for fragment in fragments:
            self.assertIn(fragment, stderr)
        self.assertEqual(stdout, "")

    def fake_ruff(self, body: str) -> list[str]:
        self.fakes = getattr(self, "fakes", 0) + 1
        path = self.sandbox.home / f"fake_ruff_{self.fakes}.py"
        path.write_text(textwrap.dedent("""\
            import json
            import sys
            if sys.argv[1:] == ["--version"]:
                print(VERSION)
                sys.exit(0)
            """).replace("VERSION", repr("ruff 0.17.8")) + textwrap.dedent(body), encoding="utf-8")
        return [sys.executable, str(path)]

    def test_config_errors(self):
        """AC-10: 設定がない、読めない、形に合わない、パッケージのディレクトリがない、パッケージにないモジュールを列挙。"""
        self.assert_error(self.run_check(self.base, config="missing.json"), "設定がありません")
        (self.sandbox.root / "broken.json").write_text("{", encoding="utf-8")
        self.assert_error(self.run_check(self.base, config="broken.json"), "JSON として読めません")
        (self.sandbox.root / "binary.json").write_bytes(b"\xff\xfe\x00")
        self.assert_error(self.run_check(self.base, config="binary.json"), "設定を読めません")
        (self.sandbox.root / "shape.json").write_text(json.dumps({"schemaVersion": "1.0", "packages": {}}), "utf-8")
        self.assert_error(self.run_check(self.base, config="shape.json"), "packages")
        self.write_config(path="src/missing")
        self.assert_error(self.run_check(self.base), "ディレクトリがありません", "src/missing")
        self.write_config(pure_core=["pkg", "pkg.nothere"])
        self.assert_error(self.run_check(self.base), "pkg.nothere")
        self.write_config(cycle_exceptions=[["pkg.a", "pkg.ghost"]])
        self.assert_error(self.run_check(self.base), "pkg.ghost")
        self.write_config(pure_core=["other.mod"])
        self.assert_error(self.run_check(self.base), "other.mod")

    def test_base_and_git_errors(self):
        """AC-11: 基準版を指定していない、空、解決できない、Git の作業ツリーの外。"""
        self.assert_error(self.run_check(None), "--base")
        self.assert_error(self.run_check(""), "指定していません")
        self.assert_error(self.run_check("no-such-revision"), "基準版を解決できません: no-such-revision")
        outside = tempfile.TemporaryDirectory(prefix="bitz-arch-outside-")
        self.addCleanup(outside.cleanup)
        config = str(self.sandbox.root / "arch-config.json")
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(Path(outside.name).parent)}):
            self.assert_error(self.run_check(self.base, config=config, cwd=Path(outside.name)), "Git")
        with mock.patch.dict(os.environ, {"PATH": str(self.sandbox.home / "no-bin")}):
            self.assert_error(self.run_check(self.base), "Git を起動できません")

    def test_ruff_errors(self):
        """AC-11: ruff を起動できない、版が違う、異常終了した、出力を解釈できない。"""
        cases = {
            "missing executable": ([str(self.sandbox.home / "no-such-ruff")], "ruff を起動できません"),
            "missing module": ([sys.executable, "-m", "no_such_ruff_module"], "ruff を起動できません"),
            "wrong version": ([sys.executable, "-c", "print('ruff 0.17.7')"], "0.17.8 ではありません: 0.17.7"),
            "garbled version": ([sys.executable, "-c", "print('hello')"], "版の出力を解釈できません"),
            "crash": (self.fake_ruff("sys.stderr.write('panic')\nsys.exit(2)\n"), "異常終了しました（終了コード 2）"),
            "signal": (self.fake_ruff("import os, signal\nos.kill(os.getpid(), signal.SIGKILL)\n"), "異常終了しました"),
            "not json": (self.fake_ruff("print('nope')\nsys.exit(1)\n"), "JSON として解釈できません"),
            "not list": (self.fake_ruff("print('{}')\nsys.exit(0)\n"), "配列ではありません"),
            "exit one without findings": (self.fake_ruff("print('[]')\nsys.exit(1)\n"), "指摘がありません"),
            "unknown code": (self.fake_ruff(
                "print(json.dumps([{'code': 'E501', 'message': 'x', 'filename': sys.argv[-1],"
                " 'location': {'row': 1, 'column': 1}}]))\nsys.exit(1)\n"), "解釈できません: E501"),
            "missing fields": (self.fake_ruff("print(json.dumps([{'code': 'C901'}]))\nsys.exit(1)\n"),
                               "解釈できません"),
            "unknown function": (self.fake_ruff(
                "print(json.dumps([{'code': 'PLR0913', 'message': 'Too many parameters in function definition"
                " (6 > 5)', 'filename': sys.argv[-1], 'location': {'row': 1, 'column': 1}}]))\nsys.exit(1)\n"),
                "関数に対応付けられません"),
            "unknown file": (self.fake_ruff(
                "print(json.dumps([{'code': 'C901', 'message': '`f` is too complex (11 > 10)',"
                " 'filename': '/elsewhere.py', 'location': {'row': 1, 'column': 1}}]))\nsys.exit(1)\n"),
                "検査の対象でないファイル"),
        }
        for name, (command, fragment) in cases.items():
            with self.subTest(case=name):
                self.assert_error(self.run_check(self.base, ruff_command=command), "ruff", fragment)

    def test_ruff_version_is_checked_even_without_changed_lines(self):
        """AC-11: 変えた行がなくても ruff の版を確かめる。"""
        self.sandbox.commit("src")
        self.assert_error(self.run_check("HEAD", ruff_command=[sys.executable, "-c", "print('ruff 0.18.0')"]),
                          "0.17.8 ではありません")

    def test_unparsable_files(self):
        """AC-12: 検査の対象のファイルを構文解析できなければ、ファイルと理由を書いて終了コード2。"""
        cases = {
            "src/pkg/broken.py": "def broken(:\n",
            "src/pkg/sub/untracked.py": "x = = 1\n",
            "src/pkg/latin.py": b"x = '\xff'\n",
            "src/pkg/nul.py": b"x = 1\0\n",
        }
        for path, content in cases.items():
            with self.subTest(path=path):
                target = self.sandbox.root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
                self.assert_error(self.run_check(self.base), path, "構文解析できません")
                target.unlink()
        # 検査の対象でないファイル（*.pyi、除外したファイル）は構文解析しない
        self.write("src/pkg/stub.pyi", "def broken(:\n")
        self.write(".gitignore", "ignored.py\n")
        self.write("src/pkg/ignored.py", "def broken(:\n")
        self.assert_result(self.run_check(self.base), 1, violations=1)  # a と b の循環だけ


class CommandLineTests(ArchCheckCase):
    """実行の形（`python tests/tools/arch_check.py --base <基準版> --config <設定>`）での終了コード。"""

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(ARCH_CHECK), *args], cwd=self.sandbox.root, env=dict(os.environ),
                              capture_output=True, text=True, timeout=CHILD_TIMEOUT, check=False)

    def test_exit_codes(self):
        self.write("src/pkg/a.py", "from . import b\n")
        self.write("src/pkg/b.py", "X = 1\n")
        base = self.commit()
        completed = self.run_cli("--base", base, "--config", "arch-config.json")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.write("src/pkg/b.py", "from . import a\n")
        completed = self.run_cli("--base", base, "--config", "arch-config.json")
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertIn("循環: pkg.a, pkg.b", completed.stdout)
        completed = self.run_cli("--config", "arch-config.json")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("--base", completed.stderr)
        self.assertEqual(completed.stdout, "")


if __name__ == "__main__":
    unittest.main()
