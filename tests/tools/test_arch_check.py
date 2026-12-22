"""ArchCheck（`tests/tools/arch_check.py`）の試験（REQ-008 の AC-01〜12、AC-21）。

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
from test_changed_lines import EXPLODED, GitSandbox, explode, replace_git_output, unreadable  # noqa: E402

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
        """何も求められない異常（設定、作業ツリー、構文解析）: 理由を標準エラー出力に書き、標準出力は空で、終了コード2。"""
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertIn("エラー:", stderr)
        for fragment in fragments:
            self.assertIn(fragment, stderr)
        self.assertEqual(stdout, "")

    def assert_error_with_report(self, result, *fragments: str) -> None:
        """基準版と ruff の異常（F1）: 求められる違反（a と b の循環）を標準出力に書き、理由を標準エラー出力に書いて、
        終了コード2。集計の行は異常を示し、正常の集計の行の形をとらない。"""
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertIn("エラー:", stderr)
        for fragment in fragments:
            self.assertIn(fragment, stderr)
        self.assertNotEqual(stdout, "", f"求められる違反が標準出力にありません。stderr:\n{stderr}")
        self.assertEqual(stdout.splitlines()[0], "循環: pkg.a, pkg.b")
        self.assertRegex(stdout.splitlines()[-1],
                         r"^ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きと循環の違反 1 件")
        self.assertNotIn("ArchCheck: 違反", stdout)
        self.assertEqual(len(stdout.splitlines()), 2)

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

    def test_argument_errors(self):
        """AC-11: 引数の形が正しくない（設定がない、知らない引数、値のない引数）。"""
        common = ["--base", self.base, "--config", "arch-config.json"]
        cases = {
            "no config": (["--base", self.base], "--config"),
            "unknown option": ([*common, "--unknown"], "--unknown"),
            "extra argument": ([*common, "extra"], "extra"),
            "no value": (["--config", "arch-config.json", "--base"], "--base"),
        }
        for name, (argv, fragment) in cases.items():
            with self.subTest(case=name):
                stdout, stderr = io.StringIO(), io.StringIO()
                code = arch_check.main(argv, cwd=self.sandbox.root, stdout=stdout, stderr=stderr)
                self.assert_error((code, stdout.getvalue(), stderr.getvalue()), "エラー: 引数が正しくありません", fragment)

    def test_uninterpretable_git_output(self):
        """AC-11: Git が終了コード0で終わっても、出力を解釈できなければ終了コード2。"""
        with replace_git_output("--show-toplevel", b"\n"):
            self.assert_error(self.run_check(self.base), "エラー: Git: Git の作業ツリーのルートを求められません")
        with replace_git_output("--verify", b"garbage\n"):
            self.assert_error_with_report(self.run_check(self.base), "エラー: Git: 基準版を解決できません")
        with replace_git_output("diff", b"garbage\n"):
            self.assert_error_with_report(self.run_check(self.base), "エラー: Git: Git の差分を解釈できません")

    def test_unreadable_file(self):
        """AC-12: 検査の対象のファイルを読めなければ（一覧を求めた後に消えた場合で確かめる）、ファイルと理由を書いて2。"""
        self.write("src/pkg/gone.py", "X = 1\n")
        real = arch_check.cl.read_source

        def vanish(root, target):
            if target.path == "src/pkg/gone.py":
                (root / target.path).unlink()
            return real(root, target)

        with mock.patch.object(arch_check.cl, "read_source", side_effect=vanish):
            code, stdout, stderr = self.run_check(self.base)
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertIn("エラー: 検査の対象のファイル src/pkg/gone.py: 読めません: ", stderr)
        self.assertNotIn("想定外の例外", stderr)
        self.assertEqual(len(stdout.splitlines()), 1, stdout)
        self.assertTrue(stdout.startswith("ArchCheck: 異常があります（終了コード2。"), stdout)

    def test_file_unreadable_when_finding_changed_lines(self):
        """AC-12: 構文解析の後、変えた行を求めるときに読めなくなっても、違反を報告し、ファイルと理由を書いて2。"""
        with unreadable("src/pkg/b.py", after=1):
            result = self.run_check(self.base)
        self.assert_error_with_report(result, "エラー: 検査の対象のファイル src/pkg/b.py: 読めません: ")
        self.assertNotIn("想定外の例外", result[2])

    def test_base_and_git_errors(self):
        """AC-11: 基準版を指定していない、空、解決できない、Git の作業ツリーの外。"""
        self.assert_error_with_report(self.run_check(None), "--base")
        self.assert_error_with_report(self.run_check(""), "指定していません")
        self.assert_error_with_report(self.run_check("no-such-revision"), "基準版を解決できません: no-such-revision")
        # Git の作業ツリーのルートを求められなければ、検査の対象のファイルが決まらないので、何も報告しない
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
            "not utf-8": (self.fake_ruff("sys.stdout.buffer.write(b'[\\xff]')\nsys.exit(0)\n"),
                          "UTF-8 として解釈できません"),
            "version not utf-8": ([sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'ruff \\xff')"],
                                  "UTF-8 として解釈できません"),
            "crash with stderr not utf-8": (self.fake_ruff("sys.stderr.buffer.write(b'\\xff')\nsys.exit(2)\n"),
                                            "異常終了しました（終了コード 2）"),
            "code not a string": (self.fake_ruff(
                "print(json.dumps([{'code': [], 'message': 'x', 'filename': sys.argv[-1],"
                " 'location': {'row': 1, 'column': 1}}]))\nsys.exit(1)\n"), "ruff の指摘を解釈できません"),
            "not list": (self.fake_ruff("print('{}')\nsys.exit(0)\n"), "配列ではありません"),
            "exit one without findings": (self.fake_ruff("print('[]')\nsys.exit(1)\n"), "指摘がありません"),
            "exit zero with findings": (self.fake_ruff(
                "print(json.dumps([{'code': 'PLR0913', 'message': 'Too many parameters in function definition"
                " (6 > 5)', 'filename': sys.argv[-1], 'location': {'row': 1, 'column': 5}}]))\nsys.exit(0)\n"),
                "終了コード0で終わりましたが、指摘があります"),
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
                self.assert_error_with_report(self.run_check(self.base, ruff_command=command), "ruff", fragment)

    def test_ruff_version_is_checked_even_without_changed_lines(self):
        """AC-11: 変えた行がなくても ruff の版を確かめる。"""
        self.sandbox.commit("src")
        self.assert_error_with_report(
            self.run_check("HEAD", ruff_command=[sys.executable, "-c", "print('ruff 0.18.0')"]), "0.17.8 ではありません")

    def test_unparsable_files(self):
        """AC-12: 検査の対象のファイルを構文解析できなければ、ファイルと理由を書いて終了コード2。

        そのファイルの辺が欠けると循環とその例外の当たり外れが決まらないので、循環（a と b）は報告せず、
        集計の行に循環を検査していないことを書く。
        """
        cases = {
            "src/pkg/broken.py": "def broken(:\n",
            "src/pkg/sub/untracked.py": "x = = 1\n",
            "src/pkg/latin.py": b"x = '\xff'\n",
            "src/pkg/nul.py": b"x = 1\0\n",
            "src/pkg/deep.py": b"x = " + b"-" * 200000 + b"1\n",  # 構文解析器の上限（SyntaxError でない例外）
        }
        for path, content in cases.items():
            with self.subTest(path=path):
                target = self.sandbox.root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
                code, stdout, stderr = self.run_check(self.base)
                self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
                self.assertIn(f"エラー: 検査の対象のファイル {path}: 構文解析できません", stderr)
                self.assertEqual(stdout.splitlines(), [
                    "ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きの違反 0 件、"
                    f"警告 0 件。循環（循環の例外と古くなった例外を含む）と、変えた関数の複雑度と引数の数は検査していません（基準版 {self.base[:12]}）"])
                target.unlink()
        # 検査の対象でないファイル（*.pyi、除外したファイル）は構文解析しない
        self.write("src/pkg/stub.pyi", "def broken(:\n")
        self.write(".gitignore", "ignored.py\n")
        self.write("src/pkg/ignored.py", "def broken(:\n")
        self.assert_result(self.run_check(self.base), 1, violations=1)  # a と b の循環だけ


class ErrorWithViolationsTests(ArchCheckCase):
    """F1: 異常（AC-11）と違反が重なっても、求められる違反と報告（AC-01〜05）を標準出力に書いてから終了コード2で終わる。

    基準版と ruff によらない純粋核の依存の向きと循環は報告し、変えた関数の複雑度と引数の数（AC-06、AC-07）は
    検査しない。何も求められない異常（AC-10、Git の作業ツリーの外、AC-12）では、標準出力は空のまま。
    """

    pure_core = ["pkg", "pkg.core"]
    cycle_exceptions = [["pkg.d", "pkg.e"], ["pkg.x", "pkg.y"]]

    def setUp(self):
        super().setUp()
        self.write("src/pkg/core.py", "import subprocess\nfrom . import shell\n")
        self.write("src/pkg/shell.py", "X = 1\n")
        self.write("src/pkg/a.py", "from . import b\n")
        self.write("src/pkg/b.py", "from . import a\n")
        self.write("src/pkg/d.py", "from . import e\n")
        self.write("src/pkg/e.py", "from . import d\n")
        self.write("src/pkg/x.py", "X = 1\n")
        self.write("src/pkg/y.py", "Y = 1\n")
        self.base = self.commit()
        # 変えた関数の複雑度の警告に当たる変更（異常がなければ警告になる）
        self.write("src/pkg/shell.py", "X = 1\n\n\n" + complex_function("big", 12))
        self.expected_stdout = [
            "純粋核の違反: pkg.core（src/pkg/core.py:1）が、I/O のモジュール subprocess を import しています",
            "純粋核の違反: pkg.core（src/pkg/core.py:2）が、純粋核に列挙していない pkg.shell を import しています",
            "循環: pkg.a, pkg.b",
            "循環（例外に当たり、違反に数えない）: pkg.d, pkg.e",
        ]
        self.stale = "警告: パッケージ pkg の循環の例外 [pkg.x, pkg.y] に当たる循環がありません"

    def assert_reported_with_error(self, result, *fragments: str, base: str | None) -> None:
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertNotEqual(stdout, "", f"求められる違反が標準出力にありません。stderr:\n{stderr}")
        lines = stdout.splitlines()
        self.assertEqual(lines[:-1], self.expected_stdout)
        base_text = f"（基準版 {base[:12]}）" if base else ""
        self.assertEqual(lines[-1], "ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きと循環の"
                                    f"違反 3 件、警告 1 件。変えた関数の複雑度と引数の数は検査していません{base_text}")
        errors = [line for line in stderr.splitlines() if line.startswith("エラー: ")]
        self.assertTrue(errors, stderr)
        for fragment in fragments:
            self.assertIn(fragment, stderr)
        self.assertEqual(self.warnings(stderr), [self.stale])  # 複雑度の警告は書かない

    def test_without_errors_for_comparison(self):
        """比べる元: 異常がなければ、同じ違反と、複雑度の警告を書いて終了コード1。"""
        _, stdout, stderr = result = self.run_check(self.base)
        self.assert_result(result, 1, violations=3)
        self.assertEqual(stdout.splitlines()[:-1], self.expected_stdout)
        self.assertEqual(len(self.warnings(stderr)), 2)
        self.assertNotIn("エラー:", stderr)

    def test_base_errors(self):
        """AC-11 の基準版: 指定していない、解決できない。"""
        self.assert_reported_with_error(self.run_check(None), "エラー: Git: 基準版（--base）を指定していません",
                                        base=None)
        self.assert_reported_with_error(self.run_check("no-such-revision"),
                                        "エラー: Git: 基準版を解決できません: no-such-revision", base=None)

    def test_ruff_errors(self):
        """AC-11 の ruff: 版が違う、異常終了した。基準版は解決できたので集計の行に書く。"""
        crash = [sys.executable, "-c", ("import sys\nif sys.argv[1:] == ['--version']:\n    print('ruff 0.17.8')\n"
                                        "else:\n    sys.exit(2)\n")]
        self.assert_reported_with_error(self.run_check(self.base, ruff_command=crash),
                                        "エラー: ruff: ruff が異常終了しました（終了コード 2）", base=self.base)
        wrong = [sys.executable, "-c", "print('ruff 0.17.7')"]
        self.assert_reported_with_error(self.run_check(self.base, ruff_command=wrong),
                                        "エラー: ruff: ruff の版が 0.17.8 ではありません: 0.17.7", base=self.base)

    def test_several_errors(self):
        """基準版と ruff の異常が同時に当たっても、違反を報告し、理由を少なくとも1つ書いて終了コード2。"""
        wrong = [sys.executable, "-c", "print('ruff 0.17.7')"]
        self.assert_reported_with_error(self.run_check("no-such-revision", ruff_command=wrong),
                                        "基準版を解決できません", base=None)

    def test_errors_without_report_keep_stdout_empty(self):
        """何も求められない異常: 設定の不正。違反があっても標準出力は空。"""
        (self.sandbox.root / "broken.json").write_text("{", encoding="utf-8")
        for name, result in (
            ("broken config", self.run_check(self.base, config="broken.json")),
            ("config and base", self.run_check("no-such-revision", config="broken.json")),
        ):
            with self.subTest(case=name):
                code, stdout, stderr = result
                self.assertEqual((code, stdout), (2, ""), stderr)
                self.assertIn("エラー: 設定: 設定を JSON として読めません", stderr)

    def test_unparsable_file_reports_pure_core_violations(self):
        """AC-12: 構文解析できないファイルがあっても、純粋核の違反（AC-01、AC-02）は報告する。循環、例外に当たる
        循環、古くなった例外の警告（AC-03〜05）と複雑度の警告は書かず、集計の行にそれを示して終了コード2。"""
        self.write("src/pkg/broken.py", "def broken(:\n")
        code, stdout, stderr = self.run_check(self.base)
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertEqual(stdout.splitlines(), [
            *self.expected_stdout[:2],
            "ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きの違反 2 件、警告 0 件。"
            f"循環（循環の例外と古くなった例外を含む）と、変えた関数の複雑度と引数の数は検査していません（基準版 {self.base[:12]}）"])
        self.assertNotIn("循環:", stdout)
        self.assertNotIn("循環（例外に当たり", stdout)
        self.assertIn("エラー: 検査の対象のファイル src/pkg/broken.py: 構文解析できません", stderr)
        self.assertEqual(self.warnings(stderr), [])  # 古くなった例外の警告も複雑度の警告も書かない

    def test_diff_errors(self):
        """F8、AC-11 の差分: 基準版との差分を Git で求められなければ、違反と報告を書いてから終了コード2。

        基準版と ruff の版の確かめは通った後の異常なので、集計の行に基準版を書く。
        """
        def broken_diff(*_args, **_kwargs):
            raise arch_check.cl.GitError("差分を求められません（試験の模擬）")

        with mock.patch.object(arch_check.cl, "changed_lines", side_effect=broken_diff) as patched:
            result = self.run_check(self.base)
        self.assertTrue(patched.called, "差分を求める呼び出しがありません")
        self.assert_reported_with_error(result, "エラー: Git: 差分を求められません（試験の模擬）", base=self.base)

    def test_unparsable_file_keeps_cycles_of_other_packages(self):
        """F7、AC-12: 循環のグラフはパッケージごとに閉じているので、構文解析できないファイルのパッケージの循環だけを
        検査せず、ほかのパッケージの循環、例外に当たる循環、古くなった例外の警告は書く。"""
        self.write("src/other/__init__.py", "")
        self.write("src/other/p.py", "from . import q\n")
        self.write("src/other/q.py", "from . import p\n")
        self.write("src/other/r.py", "from . import s\n")
        self.write("src/other/s.py", "from . import r\n")
        self.write("src/other/u.py", "U = 1\n")
        self.write("src/other/v.py", "V = 1\n")
        config = json.loads((self.sandbox.root / "arch-config.json").read_text(encoding="utf-8"))
        config["packages"].append({"name": "other", "path": "src/other", "pureCore": [],
                                   "cycleExceptions": [["other.r", "other.s"], ["other.u", "other.v"]]})
        (self.sandbox.root / "arch-config.json").write_text(json.dumps(config), encoding="utf-8")
        base = self.commit()
        _, stdout, stderr = result = self.run_check(base)  # 比べる元: 異常がなければ両方の循環を書く
        self.assert_result(result, 1, violations=4)
        self.assertIn("循環: other.p, other.q", stdout)
        self.write("src/pkg/broken.py", "def broken(:\n")
        code, stdout, stderr = self.run_check(base)
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertEqual(stdout.splitlines(), [
            *self.expected_stdout[:2],
            "循環: other.p, other.q",
            "循環（例外に当たり、違反に数えない）: other.r, other.s",
            "ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きと、ほかのパッケージの"
            "循環の違反 3 件、警告 1 件。パッケージ pkg の循環（循環の例外と古くなった例外を含む）と、"
            f"変えた関数の複雑度と引数の数は検査していません（基準版 {base[:12]}）"])
        self.assertIn("エラー: 検査の対象のファイル src/pkg/broken.py: 構文解析できません", stderr)
        self.assertEqual(self.warnings(stderr),
                         ["警告: パッケージ other の循環の例外 [other.u, other.v] に当たる循環がありません"])

    def test_unparsable_pure_core_module_has_no_violations(self):
        """AC-12: 構文解析できないファイル自身が純粋核のモジュールなら、その違反は求められないので書かない。"""
        self.write("src/pkg/core.py", "import subprocess\nfrom . import shell\ndef broken(:\n")
        code, stdout, stderr = self.run_check(self.base)
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertEqual(len(stdout.splitlines()), 1, stdout)
        self.assertIn("純粋核の依存の向きの違反 0 件", stdout)
        self.assertIn("エラー: 検査の対象のファイル src/pkg/core.py: 構文解析できません", stderr)


class UnexpectedErrorTests(ArchCheckCase):
    """AC-21: 想定外の例外は、型と文、起きたファイルと行の番号を標準エラー出力に書き、違反があっても終了コード2。"""

    def setUp(self):
        super().setUp()
        self.write("src/pkg/a.py", "from . import b\n")
        self.write("src/pkg/b.py", "from . import a\n")  # 違反（循環）
        self.base = self.commit()
        self.write("src/pkg/b.py", "from . import a\n\n\n" + complex_function("big", 12))  # ruff の指摘に当たる変更

    def assert_unexpected(self, result) -> None:
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertRegex(stderr, EXPLODED)
        for line in [*stdout.splitlines(), *stderr.splitlines()]:
            self.assertFalse(line.startswith("ArchCheck:"), line)

    def test_without_exceptions_for_comparison(self):
        """比べる元: 例外がなければ、違反1件で終了コード1。"""
        self.assert_result(self.run_check(self.base), 1, violations=1)

    def test_exception_at_each_stage(self):
        """引数の解析器の組立て、設定、検査の対象のファイル、循環、差分、ruff の指摘、集計のどこで起きても同じ。"""
        cases = [(arch_check, "_Parser"), (arch_check.cl, "load_config"), (arch_check.cl, "target_files"),
                 (arch_check, "check_ruff_version"), (arch_check.cl, "cycles"), (arch_check.cl, "changed_lines"),
                 (arch_check, "interpret_findings"), (arch_check, "complexity_warnings"),
                 (arch_check, "summary_line")]
        for module, name in cases:
            with self.subTest(function=name), mock.patch.object(module, name, side_effect=explode) as patched:
                result = self.run_check(self.base)
                self.assertTrue(patched.called)
                self.assert_unexpected(result)

    def test_exception_while_handling_an_error(self):
        """異常の理由を作る途中で起きた例外も、想定外の例外として扱う。"""
        with mock.patch.object(arch_check, "error_text", side_effect=explode):
            self.assert_unexpected(self.run_check(self.base, config="missing.json"))
            self.assert_unexpected(self.run_check("no-such-revision"))

    def test_interrupt_is_not_caught(self):
        """利用者の中断は捕まえず、`main` の外へ出す。"""
        for module, name in ((arch_check.cl, "load_config"), (arch_check, "summary_line")):
            with (self.subTest(function=name), mock.patch.object(module, name, side_effect=KeyboardInterrupt),
                  self.assertRaises(KeyboardInterrupt)):
                self.run_check(self.base)


class ViolationOrderTests(ArchCheckCase):
    """F6: 純粋核の違反の行は、モジュール、行の番号、import の対象の順に並べる（辺と I/O の別によらない）。"""

    pure_core = ["pkg", "pkg.alpha", "pkg.core"]

    def test_order(self):
        self.write("src/pkg/alpha.py", "from . import zeta\n")
        self.write("src/pkg/zeta.py", "")
        self.write("src/pkg/beta.py", "")
        self.write("src/pkg/core.py", "import tempfile\nfrom . import zeta, beta\nimport subprocess, pkg.zeta\n")
        self.commit()
        _, stdout, _ = result = self.run_check()
        self.assert_result(result, 1, violations=6)
        self.assertEqual([line for line in stdout.splitlines() if line.startswith("純粋核の違反")], [
            "純粋核の違反: pkg.alpha（src/pkg/alpha.py:1）が、純粋核に列挙していない pkg.zeta を import しています",
            "純粋核の違反: pkg.core（src/pkg/core.py:1）が、I/O のモジュール tempfile を import しています",
            "純粋核の違反: pkg.core（src/pkg/core.py:2）が、純粋核に列挙していない pkg.beta を import しています",
            "純粋核の違反: pkg.core（src/pkg/core.py:2）が、純粋核に列挙していない pkg.zeta を import しています",
            "純粋核の違反: pkg.core（src/pkg/core.py:3）が、純粋核に列挙していない pkg.zeta を import しています",
            "純粋核の違反: pkg.core（src/pkg/core.py:3）が、I/O のモジュール subprocess を import しています",
        ])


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
        completed = self.run_cli("--config", "arch-config.json")  # 基準版がなくても循環は報告する（F1）
        self.assertEqual(completed.returncode, 2)
        self.assertIn("--base", completed.stderr)
        self.assertIn("循環: pkg.a, pkg.b", completed.stdout)
        self.assertIn("ArchCheck: 異常があります", completed.stdout)
        completed = self.run_cli("--base", base)  # 設定を指定しなければ、何も求められない
        self.assertEqual(completed.returncode, 2)
        self.assertIn("--config", completed.stderr)
        self.assertEqual(completed.stdout, "")

    def test_help_exits_zero(self):
        """AC-21 の外: `--help` は使い方を書いて終了コード0。"""
        completed = self.run_cli("--help")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--base", completed.stdout)
        self.assertEqual(completed.stderr, "")

    def test_unexpected_exception_exits_two(self):
        """AC-21: 差し替えずに起こせる想定外の例外（作業ディレクトリが消えている）で、プロセスの終了コードが2。"""
        gone = self.sandbox.home / "gone"
        gone.mkdir()
        script = ("import os, runpy, sys\nos.rmdir(os.getcwd())\n"
                  "path = sys.argv[1]\nsys.argv = sys.argv[1:]\nrunpy.run_path(path, run_name='__main__')\n")
        completed = subprocess.run([sys.executable, "-c", script, str(ARCH_CHECK), "--base", "HEAD",
                                    "--config", "arch-config.json"], cwd=gone, env=dict(os.environ),
                                   capture_output=True, text=True, timeout=CHILD_TIMEOUT, check=False)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertEqual(completed.stdout, "")
        self.assertRegex(completed.stderr, r'File ".*arch_check\.py", line \d+')
        self.assertIn("\nFileNotFoundError: ", completed.stderr)


if __name__ == "__main__":
    unittest.main()
