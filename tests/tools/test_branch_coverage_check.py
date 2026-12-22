"""BranchCoverageCheck（`tests/tools/branch_coverage_check.py`）の試験（REQ-008 の AC-13〜20、AC-22）。

小さな合成のパッケージと Git の履歴を試験の一時ディレクトリに作り、coverage 7.18.0 で実際に記録したデータを
読ませて、変えた行の分岐の数と割合、通っていない分岐の位置、閾値と異常の終了コードを確かめる。
Git と coverage を子のプロセスとして起動するので、unit の層（`tests/unit/`）に置かない。coverage 7.18.0 が要る。

`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_branch_coverage_check.py`
"""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import branch_coverage_check as bcc  # noqa: E402
from test_changed_lines import EXPLODED, GitSandbox, explode, replace_git_output, unreadable  # noqa: E402

BRANCH_COVERAGE_CHECK = TOOLS / "branch_coverage_check.py"
CHILD_TIMEOUT = 300
CORE = "src/pkg/core.py"

GRADE = """\
    def grade(x):
        if x == 1:
            return "a"
        elif x == 2:
            return "b"
        elif x == 3:
            return "c"
        return "d"
    """

KIND = """\
    def kind(v):
        match v:
            case 1:
                return "one"
            case [a, b] if a:
                return "pair"
            case _:
                return "other"
    """


class BranchCoverageCase(unittest.TestCase):
    """合成のパッケージ `pkg`（`src/pkg`）と設定を持つ Git のリポジトリで BranchCoverageCheck を実行する。"""

    pure_core: list[str] = ["pkg", "pkg.core"]

    def setUp(self):
        self.sandbox = GitSandbox(self)
        self.write("src/pkg/__init__.py", "")
        self.write_config()

    def write(self, path: str, text: str) -> None:
        self.sandbox.write(path, text)

    def write_config(self, pure_core=None, **overrides) -> None:
        package = {"name": "pkg", "path": "src/pkg",
                   "pureCore": self.pure_core if pure_core is None else pure_core, "cycleExceptions": []}
        package.update(overrides)
        (self.sandbox.root / "arch-config.json").write_text(
            json.dumps({"schemaVersion": "1.0", "packages": [package]}), encoding="utf-8")

    def commit(self) -> str:
        return self.sandbox.commit("src", "arch-config.json")

    def record(self, body: str, *, name: str = "data.coverage", branch: bool = True,
               source: str | None = None) -> Path:
        """`body` を coverage 7.18.0 の下で実行して、データを記録する（パッケージは `src` から import する）。"""
        script = self.sandbox.home / f"run-{name}.py"
        script.write_text(f"import sys\nsys.path.insert(0, {str(self.sandbox.root / 'src')!r})\n"
                          + textwrap.dedent(body), encoding="utf-8")
        data = self.sandbox.home / name
        argv = [sys.executable, "-m", "coverage", "run", f"--data-file={data}"]
        if branch:
            argv.append("--branch")
        if source is not None:
            argv.append(f"--source={source}")
        environment = {k: v for k, v in os.environ.items() if not k.startswith("COVERAGE_")}
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        completed = subprocess.run([*argv, str(script)], cwd=self.sandbox.root, env=environment,
                                   capture_output=True, text=True, timeout=CHILD_TIMEOUT, check=False)
        if completed.returncode != 0:
            raise AssertionError(f"coverage run: {completed.stdout}\n{completed.stderr}")
        self.assertTrue(data.is_file())
        return data

    def run_check(self, base: str | None, data: Path | str | None, threshold: str | None = None, *,
                  config: str = "arch-config.json", cwd: Path | None = None) -> tuple[int, str, str]:
        argv = ["--config", config]
        if base is not None:
            argv += ["--base", base]
        if data is not None:
            argv += ["--data", str(data)]
        if threshold is not None:
            argv.append(f"--threshold={threshold}")  # `-inf` などを引数の名前と取り違えないように
        stdout, stderr = io.StringIO(), io.StringIO()
        code = bcc.main(argv, cwd=self.sandbox.root if cwd is None else cwd, stdout=stdout, stderr=stderr)
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_report(self, result, code: int, passed: int, total: int, percent: str, missing: list[str]) -> str:
        """報告（AC-13）: 通った数、全体の数、割合、通っていない分岐の位置。標準エラー出力は空。"""
        actual, stdout, stderr = result
        self.assertEqual(actual, code, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertEqual(stderr, "")
        self.assertIn(f"BranchCoverageCheck: 変えた行の分岐 通った {passed} / 全体 {total}、割合 {percent}", stdout)
        reported = [line.removeprefix("通っていない分岐: ") for line in stdout.splitlines()
                    if line.startswith("通っていない分岐: ")]
        self.assertEqual(reported, missing)
        return stdout

    def assert_no_branches(self, result) -> None:
        """AC-16: 分岐がないことを報告し、終了コード0。"""
        actual, stdout, stderr = result
        self.assertEqual(actual, 0, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertIn("BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません", stdout)
        self.assertNotIn("通っていない分岐", stdout)
        self.assertEqual(stderr, "")

    def assert_error(self, result, *fragments: str) -> None:
        """AC-17、AC-19、AC-20 の設定: 理由を標準エラー出力に書き、終了コード2。報告を求められないので、標準出力は空。"""
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertEqual(stdout, "")
        self.assertTrue(stderr.startswith("エラー: "), stderr)
        for fragment in fragments:
            self.assertIn(fragment, stderr)

    def assert_error_with_report(self, result, summary: str, *fragments: str) -> str:
        """F1（AC-18、AC-20 の閾値）: 求められる報告を標準出力に書き、理由を標準エラー出力に書いて、終了コード2。

        集計の行は異常を示す文で始め、正常の集計の行の形（`BranchCoverageCheck: 変えた行の分岐`）をとらない。
        """
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertNotEqual(stdout, "", f"求められる報告が標準出力にありません。stderr:\n{stderr}")
        last = stdout.splitlines()[-1]
        self.assertTrue(last.startswith("BranchCoverageCheck: 異常があります（終了コード2。理由は標準エラー出力。"
                                        "閾値とは比べていません）。"), last)
        self.assertIn(summary, last)
        self.assertNotIn("BranchCoverageCheck: 変えた行の分岐", stdout)
        self.assertNotIn("BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません", stdout)
        self.assertNotIn("を下回っています", stdout)
        self.assertTrue(stderr.startswith("エラー: "), stderr)
        for fragment in fragments:
            self.assertIn(fragment, stderr)
        return stdout


class ReportTests(BranchCoverageCase):
    """AC-13: 純粋核のモジュールの変えた行の分岐について、通った数、全体の数、割合、通っていない分岐の位置。"""

    def setUp(self):
        super().setUp()
        self.write(CORE, """\
            def classify(x):
                return "neg"


            def other(y):
                if y:
                    return 1
                return 0
            """)
        self.base = self.commit()
        self.write(CORE, """\
            def classify(x):
                if x > 0:
                    return "pos"
                return "neg"


            def other(y):
                if y:
                    return 1
                return 0
            """)

    def test_counts_ratio_and_missing_positions(self):
        """変えた行（2、3行）の分岐 2->3 と 2->4 だけを数え、変えていない other の分岐（8行）は数えない。"""
        data = self.record("import pkg.core\npkg.core.classify(1)\n")
        stdout = self.assert_report(self.run_check(self.base, data), 0, 1, 2, "50.00%", [f"{CORE}:2->4"])
        self.assertIn(f"pkg.core（{CORE}）: 通った 1 / 全体 2", stdout)
        self.assertIn(f"（基準版 {self.base[:12]}）", stdout)
        self.assertNotIn(":8->", stdout)

    def test_denominator_counts_branches_that_never_ran(self):
        """分母はデータに残る組ではなく、解析が数える組。一度も通らなかった分岐も全体に数える。"""
        data = self.record("import pkg.core\n")
        self.assert_report(self.run_check(self.base, data, "1"), 1, 0, 2, "0.00%", [f"{CORE}:2->3", f"{CORE}:2->4"])

    def test_module_measured_but_never_imported_counts_as_not_taken(self):
        """`--source` で測った、import していないモジュールは、データに含まれ、分岐はすべて通っていない。"""
        data = self.record("pass\n", source="src/pkg")
        self.assert_report(self.run_check(self.base, data), 0, 0, 2, "0.00%", [f"{CORE}:2->3", f"{CORE}:2->4"])

    def test_function_exit_and_several_modules(self):
        """行先が関数の出口の分岐は `exit` と書く。追跡していない純粋核のモジュールはすべての行が変えた行。"""
        self.write_config(pure_core=["pkg", "pkg.core", "pkg.extra"])
        self.write("src/pkg/extra.py", """\
            def tail(x):
                if x:
                    return 1
            """)
        self.write("src/pkg/shell.py", """\
            def shell(x):
                if x:
                    return 1
            """)
        data = self.record("import pkg.core, pkg.extra, pkg.shell\n"
                           "pkg.core.classify(-1)\npkg.extra.tail(1)\npkg.shell.shell(1)\n")
        stdout = self.assert_report(self.run_check(self.base, data), 0, 2, 4, "50.00%",
                                    [f"{CORE}:2->3", "src/pkg/extra.py:2->exit"])
        self.assertIn("pkg.extra（src/pkg/extra.py）: 通った 1 / 全体 2", stdout)
        self.assertNotIn("shell", stdout)  # 純粋核でないモジュールは数えない
        modules = [line.split("（")[0] for line in stdout.splitlines() if "（src/pkg/" in line and "通った" in line]
        self.assertEqual(modules, ["pkg.core", "pkg.extra"])


class ThresholdTests(BranchCoverageCase):
    """AC-14、AC-15: 割合を丸める前の値が閾値を下回れば1、閾値がないか閾値以上なら0。"""

    def setUp(self):
        super().setUp()
        self.write(CORE, 'def grade(x):\n    return "d"\n')
        self.base = self.commit()
        self.write(CORE, GRADE)

    def test_threshold_exactly_met_and_just_missed(self):
        """3/6 = 50%: 閾値50はちょうどで0、50.000001は下回って1。"""
        data = self.record("import pkg.core\npkg.core.grade(1)\npkg.core.grade(2)\n")
        missing = [f"{CORE}:4->6", f"{CORE}:6->7", f"{CORE}:6->8"]
        self.assert_report(self.run_check(self.base, data), 0, 3, 6, "50.00%", missing)
        for threshold in ("50", "50.0", "0", "49.999999"):
            with self.subTest(threshold=threshold):
                self.assert_report(self.run_check(self.base, data, threshold), 0, 3, 6, "50.00%", missing)
        for threshold in ("50.000001", "100"):
            with self.subTest(threshold=threshold):
                stdout = self.assert_report(self.run_check(self.base, data, threshold), 1, 3, 6, "50.00%", missing)
                self.assertIn(f"割合が閾値 {threshold}% を下回っています", stdout)

    def test_comparison_uses_the_unrounded_ratio(self):
        """4/6 = 66.666…%: 表示は 66.67% でも、閾値 66.67 と 66.66666666666667 は下回るので1。"""
        data = self.record("import pkg.core\npkg.core.grade(1)\npkg.core.grade(3)\n")
        missing = [f"{CORE}:4->5", f"{CORE}:6->8"]
        for threshold in ("66.66", "66.666666666666666"):
            with self.subTest(threshold=threshold):
                self.assert_report(self.run_check(self.base, data, threshold), 0, 4, 6, "66.67%", missing)
        for threshold in ("66.67", "66.66666666666667"):
            with self.subTest(threshold=threshold):
                self.assert_report(self.run_check(self.base, data, threshold), 1, 4, 6, "66.67%", missing)

    def test_full_coverage_meets_threshold_100(self):
        data = self.record("import pkg.core\nfor x in (1, 2, 3, 4):\n    pkg.core.grade(x)\n")
        self.assert_report(self.run_check(self.base, data, "100"), 0, 6, 6, "100.00%", [])


class NoBranchTests(BranchCoverageCase):
    """AC-16: 純粋核のモジュールの変えた行に分岐がなければ、閾値があっても0。"""

    def setUp(self):
        super().setUp()
        self.write(CORE, """\
            def classify(x):
                if x > 0:
                    return "pos"
                return "neg"
            """)
        self.write("src/pkg/shell.py", "def shell(x):\n    if x:\n        return 1\n")
        self.base = self.commit()
        self.data_body = "import pkg.core, pkg.shell\n"

    def test_no_changed_lines(self):
        data = self.record(self.data_body)
        self.assert_no_branches(self.run_check(self.base, data, "100"))

    def test_changed_simple_statement(self):
        self.write(CORE, self.sandbox.root.joinpath(CORE).read_text("utf-8").replace('"neg"', '"negative"'))
        data = self.record(self.data_body)
        self.assert_no_branches(self.run_check(self.base, data, "100"))

    def test_changed_body_line_is_not_the_header(self):
        """本体の行（3行）だけを変えても、`if` のヘッダー（2行）の分岐は変えた行の分岐でない。"""
        self.write(CORE, self.sandbox.root.joinpath(CORE).read_text("utf-8").replace('"pos"', '"positive"'))
        data = self.record(self.data_body)
        self.assert_no_branches(self.run_check(self.base, data, "100"))

    def test_changed_branches_outside_pure_core(self):
        self.write("src/pkg/shell.py", "def shell(x):\n    if x > 1:\n        return 1\n")
        data = self.record(self.data_body)
        self.assert_no_branches(self.run_check(self.base, data, "100"))


class LogicalLineTests(BranchCoverageCase):
    """変えた行の分岐: 起点の行が属する論理行（複合文では節ごとのヘッダーの行）に変えた行を含むもの。"""

    def check_change(self, before: str, after: str, calls: str, passed: int, total: int, missing: list[str]):
        self.write(CORE, before)
        base = self.commit()
        self.write(CORE, after)
        data = self.record(f"import pkg.core\n{calls}")
        percent = f"{passed * 100 / total:.2f}%"
        return self.assert_report(self.run_check(base, data), 0, passed, total, percent, missing)

    def test_elif_header(self):
        """`elif` の行（4行）だけを変えると、その節の分岐だけを数え、`if` と次の `elif` の分岐は数えない。"""
        after = GRADE.replace("elif x == 2:", "elif x == 2 or x == 22:")
        stdout = self.check_change(GRADE, after, "pkg.core.grade(2)\n", 1, 2, [f"{CORE}:4->6"])
        self.assertNotIn(":2->", stdout)
        self.assertNotIn(":6->", stdout)

    def test_case_header(self):
        """`case` の行（5行）だけを変えると、その節の分岐だけを数える。"""
        after = KIND.replace("case [a, b] if a:", "case [a, b] if b:")
        stdout = self.check_change(KIND, after, "pkg.core.kind([1, 2])\n", 1, 2, [f"{CORE}:5->7"])
        self.assertNotIn(":3->", stdout)

    def test_case_header_over_several_lines(self):
        """複数の行にわたる `case` のパターンの2行目（6行）を変えると、その節（5行から）の分岐を数える。"""
        before = KIND.replace("case [a, b] if a:", "case [a,\n              b] if a:")
        after = before.replace("b] if a:", "b] if b:")
        self.check_change(before, after, "pkg.core.kind([0, 2])\n", 1, 2, [f"{CORE}:5->8"])

    def test_condition_over_several_lines(self):
        """複数の行にわたる条件の2行目（3行）だけを変えると、`if`（2行から）の分岐を数える。"""
        before = """\
            def both(a, b):
                if (a and
                        b):
                    return 1
                return 0
            """
        after = before.replace("        b):", "        not b):")
        self.check_change(before, after, "pkg.core.both(True, False)\n", 1, 2, [f"{CORE}:2->5"])

    def test_colon_on_its_own_line_and_elif_continuation(self):
        """ヘッダーを終える `:` だけの行（4行）と、`elif` の条件の続きの行（9行）を変えた場合。

        `while`（2行から4行）と `elif`（8行から9行）の分岐を数え、変えていない `if`（6行）の分岐は数えない。
        """
        before = """\
            def loop(a, b):
                while (a and
                       b
                ):
                    a = False
                if a:
                    return 1
                elif (b or
                      a):
                    return 2
                return 0
            """
        after = before.replace("    ):\n", "    ) :\n").replace("      a):", "      not a):")
        stdout = self.check_change(before, after, "pkg.core.loop(True, True)\n", 3, 4, [f"{CORE}:8->11"])
        self.assertNotIn(":6->", stdout)

    def test_lambda_in_header(self):
        """ヘッダーの中の lambda の `:` でヘッダーを終えない。条件の続きの行（3行）を変えると `for` の分岐を数える。"""
        before = """\
            def pick(xs):
                for x in filter(lambda v: v > 0,
                                xs):
                    return x
                return None
            """
        after = before.replace("xs):", "xs ):")
        self.check_change(before, after, "pkg.core.pick([1])\n", 1, 2, [f"{CORE}:2->5"])


class ErrorTests(BranchCoverageCase):
    """AC-17〜20: 異常の理由を標準エラー出力に書き、終了コード2。"""

    def setUp(self):
        super().setUp()
        self.write(CORE, "def classify(x):\n    return 0\n")
        self.write("src/pkg/other.py", "def other(x):\n    if x:\n        return 1\n")
        self.base = self.commit()
        self.write(CORE, "def classify(x):\n    if x:\n        return 1\n    return 0\n")
        self.data = self.record("import pkg.core, pkg.other\npkg.core.classify(1)\n")

    def copy_data(self, name: str, *statements: str) -> Path:
        copied = self.sandbox.home / name
        shutil.copyfile(self.data, copied)
        connection = sqlite3.connect(copied)
        with connection:
            for statement in statements:
                connection.execute(statement)
        connection.close()
        return copied

    def test_valid_data_passes(self):
        self.assert_report(self.run_check(self.base, self.data), 0, 1, 2, "50.00%", [f"{CORE}:2->4"])

    def test_data_errors(self):
        """AC-17: データがない、読めない、分岐を記録していない、7.18.0 以外の版で記録した。"""
        home = self.sandbox.home
        (home / "garbage.coverage").write_bytes(b"not a database\n" * 100)
        empty_db = home / "empty.coverage"
        sqlite3.connect(empty_db).close()
        connection = sqlite3.connect(home / "other-table.coverage")
        connection.execute("create table other (x)")
        connection.commit()
        connection.close()
        (home / "directory.coverage").mkdir()
        cases = {
            "missing": (home / "missing.coverage", "データがありません"),
            "directory": (home / "directory.coverage", "ファイルではありません"),
            "garbage": (home / "garbage.coverage", "データを読めません"),
            "empty file": (self.empty_file(), "データを読めません"),
            "empty database": (empty_db, "データを読めません"),
            "no meta table": (home / "other-table.coverage", "データを読めません"),
            "statements only": (self.record("import pkg.core\npkg.core.classify(1)\n", name="lines.coverage",
                                            branch=False), "分岐を記録していません"),
            "has_arcs missing": (self.copy_data("no-arcs-key.coverage", "delete from meta where key = 'has_arcs'"),
                                 "分岐を記録していません"),
            "other version": (self.copy_data("old.coverage", "update meta set value = '7.17.0' where key = 'version'"),
                              "版が 7.18.0 ではありません: 7.17.0"),
            "no version": (self.copy_data("no-version.coverage", "delete from meta where key = 'version'"),
                           "版が 7.18.0 ではありません"),
        }
        for name, (data, fragment) in cases.items():
            with self.subTest(case=name):
                self.assert_error(self.run_check(self.base, data, "0"), "エラー: データ: ", fragment)

    def empty_file(self) -> Path:
        path = self.sandbox.home / "empty-file.coverage"
        path.write_bytes(b"")
        return path

    def test_data_errors_without_changed_lines(self):
        """AC-17: 変えた行がなくても、データの異常は2。"""
        self.sandbox.commit("src")
        self.assert_error(self.run_check("HEAD", self.sandbox.home / "missing.coverage"), "データがありません")
        lines = self.record("import pkg.core\n", name="lines.coverage", branch=False)
        self.assert_error(self.run_check("HEAD", lines), "分岐を記録していません")

    def test_coverage_tool_version(self):
        """coverage を 7.18.0 に固定する。読み込んだ coverage の版が違えば2。"""
        import coverage
        with mock.patch.object(coverage, "__version__", "7.19.0"):
            self.assert_error(self.run_check(self.base, self.data), "coverage の版が 7.18.0 ではありません: 7.19.0")

    def test_coverage_cannot_be_imported(self):
        """AC-17: 実行中の coverage を読み込めなければ2。"""
        with mock.patch.dict(sys.modules, {"coverage": None}):
            self.assert_error(self.run_check(self.base, self.data), "エラー: coverage: coverage を読み込めません")

    def test_module_not_in_data(self):
        """AC-18: 変えた行がある純粋核のモジュールがデータに含まれなければ、そのモジュールと理由を書いて2。"""
        data = self.record("import pkg.other\n", name="other.coverage")
        stdout = self.assert_error_with_report(
            self.run_check(self.base, data), "求められなかったモジュール（pkg.core）を除く、純粋核のモジュールの変えた行に分岐がありません",
            "pkg.core", CORE, "データに含まれません")
        self.assertEqual(len(stdout.splitlines()), 1)

    def test_module_not_in_data_without_changes_is_not_an_error(self):
        """AC-18 は変えた行がある純粋核のモジュールだけ。変えていないものと純粋核でないものは問わない。"""
        self.sandbox.commit("src")
        self.write("src/pkg/other.py", "def other(x):\n    if x > 1:\n        return 1\n")
        data = self.record("pass\n", name="nothing.coverage")
        self.assert_no_branches(self.run_check("HEAD", data, "100"))

    def test_unparsable_module(self):
        """AC-18: 変えた行がある純粋核のモジュールを構文解析できなければ、そのモジュールと理由を書いて2。"""
        cases = {"syntax": b"def classify(x:\n", "encoding": b"x = '\xff'\n", "nul": b"x = 1\0\n",
                 "deep": b"x = " + b"-" * 200000 + b"1\n"}  # deep は構文解析器の上限（SyntaxError でない例外）
        for name, content in cases.items():
            with self.subTest(case=name):
                (self.sandbox.root / CORE).write_bytes(content)
                self.assert_error_with_report(self.run_check(self.base, self.data), "（pkg.core）を除く",
                                              "pkg.core", CORE, "構文解析できません")
        # 純粋核でないモジュールは構文解析しない
        self.write(CORE, "def classify(x):\n    return 0\n")
        self.write("src/pkg/other.py", "def other(:\n")
        self.assert_no_branches(self.run_check(self.base, self.data, "100"))

    def test_unreadable_module(self):
        """AC-18: 変えた行を求めた後に読めなくなったら、ほかのモジュールの報告を続け、モジュールと理由を書いて2。"""
        with unreadable(CORE, after=1):
            result = self.run_check(self.base, self.data)
        self.assert_error_with_report(result, "（pkg.core）を除く", f"エラー: モジュール pkg.core（{CORE}）: 読めません: ")
        self.assertNotIn("想定外の例外", result[2])

    def test_file_unreadable_when_finding_changed_lines(self):
        """AC-18: 変えた行を求めるときに読めなければ、追跡の有無によらず、モジュールの名前と理由を書いて2。標準出力は空。"""
        self.write_config(pure_core=["pkg", "pkg.core", "pkg.fresh"])
        self.write("src/pkg/fresh.py", "def fresh(x):\n    if x:\n        return 1\n")
        for module, path in (("pkg.core", CORE), ("pkg.fresh", "src/pkg/fresh.py")):
            with self.subTest(module=module), unreadable(path):
                result = self.run_check(self.base, self.data, "abc")
                self.assert_error(result, "エラー: 閾値: ", f"エラー: モジュール {module}（{path}）: 読めません: ")
                self.assertNotIn("想定外の例外", result[2])

    def test_module_coverage_cannot_analyze(self):
        """AC-18: coverage で解析できなければ（coverage が読む前に壊れたか消えた場合で確かめる）、モジュールと理由を書いて2。"""
        real = bcc.module_branches
        changes = {"broken": lambda path: path.write_text("def classify(x:\n", encoding="utf-8"), "gone": Path.unlink}
        for name, change in changes.items():
            def analyze(data, root, target, *rest, change=change):
                change(root / target.path)
                return real(data, root, target, *rest)

            with self.subTest(case=name), mock.patch.object(bcc, "module_branches", side_effect=analyze):
                self.write(CORE, "def classify(x):\n    if x:\n        return 1\n    return 0\n")
                result = self.run_check(self.base, self.data)
                self.assert_error_with_report(result, "（pkg.core）を除く",
                                              f"エラー: モジュール pkg.core（{CORE}）: coverage で解析できません: ")
                self.assertNotIn("想定外の例外", result[2])

    def test_argument_errors(self):
        """AC-19: 引数の形が正しくない（知らない引数、余分な引数、値のない引数）。"""
        common = ["--base", self.base, "--config", "arch-config.json", "--data", str(self.data)]
        cases = {
            "unknown option": ([*common, "--unknown"], "--unknown"),
            "extra argument": ([*common, "extra"], "extra"),
            "no value": ([*common, "--threshold"], "--threshold"),
        }
        for name, (argv, fragment) in cases.items():
            with self.subTest(case=name):
                stdout, stderr = io.StringIO(), io.StringIO()
                code = bcc.main(argv, cwd=self.sandbox.root, stdout=stdout, stderr=stderr)
                self.assert_error((code, stdout.getvalue(), stderr.getvalue()), "エラー: 引数が正しくありません", fragment)

    def test_uninterpretable_git_output(self):
        """AC-19: Git が終了コード0で終わっても、出力を解釈できなければ終了コード2。"""
        for argument, output, fragment in (
            ("--show-toplevel", b"\n", "エラー: Git: Git の作業ツリーのルートを求められません"),
            ("--verify", b"garbage\n", "エラー: Git: 基準版を解決できません"),
            ("diff", b"garbage\n", "エラー: Git: Git の差分を解釈できません"),
        ):
            with self.subTest(argument=argument), replace_git_output(argument, output):
                self.assert_error(self.run_check(self.base, self.data), fragment)

    def test_base_and_git_errors(self):
        """AC-19: 基準版を指定していない、空、解決できない、Git を使えない。"""
        self.assert_error(self.run_check(None, self.data), "--base")
        self.assert_error(self.run_check("", self.data), "指定していません")
        self.assert_error(self.run_check("no-such-revision", self.data), "基準版を解決できません: no-such-revision")
        outside = tempfile.TemporaryDirectory(prefix="bitz-bcc-outside-")
        self.addCleanup(outside.cleanup)
        config = str(self.sandbox.root / "arch-config.json")
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(Path(outside.name).parent)}):
            self.assert_error(self.run_check(self.base, self.data, config=config, cwd=Path(outside.name)), "Git")
        with mock.patch.dict(os.environ, {"PATH": str(self.sandbox.home / "no-bin")}):
            self.assert_error(self.run_check(self.base, self.data), "Git を起動できません")

    def test_config_errors(self):
        """AC-20: 設定がない、読めない、形に合わない、パッケージのディレクトリがない、純粋核にないモジュール。"""
        self.assert_error(self.run_check(self.base, self.data, config="missing.json"), "設定がありません")
        (self.sandbox.root / "broken.json").write_text("{", encoding="utf-8")
        self.assert_error(self.run_check(self.base, self.data, config="broken.json"), "JSON として読めません")
        (self.sandbox.root / "binary.json").write_bytes(b"\xff\xfe\x00")
        self.assert_error(self.run_check(self.base, self.data, config="binary.json"), "設定を読めません")
        (self.sandbox.root / "shape.json").write_text(json.dumps({"schemaVersion": "1.0", "packages": {}}), "utf-8")
        self.assert_error(self.run_check(self.base, self.data, config="shape.json"), "packages")
        self.write_config(path="src/missing")
        self.assert_error(self.run_check(self.base, self.data), "ディレクトリがありません", "src/missing")
        self.write_config(pure_core=["pkg", "pkg.nothere"])
        self.assert_error(self.run_check(self.base, self.data), "pkg.nothere")
        self.write_config(pure_core=["other.mod"])
        self.assert_error(self.run_check(self.base, self.data), "other.mod")
        self.assert_error(self.run_check(self.base, None), "--data")

    def test_cycle_exceptions_are_not_checked_for_existence(self):
        """AC-20 が問うのは純粋核の設定だけ。循環の例外にパッケージにないモジュールがあっても BranchCoverageCheck は進む。"""
        self.write_config(cycleExceptions=[["pkg.a", "pkg.ghost"]])
        self.assert_report(self.run_check(self.base, self.data), 0, 1, 2, "50.00%", [f"{CORE}:2->4"])

    def test_threshold_errors(self):
        """AC-20: 閾値が0以上100以下の数でない。報告（AC-13）は閾値によらないので書く（F1）。"""
        for threshold in ("-1", "-0.0001", "100.0001", "101", "abc", "", " ", "nan", "NaN", "inf", "-inf", "1e3",
                          "50%", "0x10"):
            with self.subTest(threshold=threshold):
                self.assert_error_with_report(self.run_check(self.base, self.data, threshold),
                                              "純粋核のモジュールの変えた行の分岐 通った 1 / 全体 2、割合 50.00%",
                                              "エラー: 閾値: ")
        for threshold in ("0", "100", "1e1", "100.000"):
            with self.subTest(threshold=threshold):
                code, _, stderr = self.run_check(self.base, self.data, threshold)
                self.assertIn(code, (0, 1))
                self.assertEqual(stderr, "")


class ErrorWithReportTests(BranchCoverageCase):
    """F1: 異常（AC-18、AC-20 の閾値）と報告が重なっても、求められる報告（AC-13）を標準出力に書いてから終了コード2。

    何も求められない異常（AC-17、AC-19、AC-20 の設定）では、標準出力は空のまま。
    """

    pure_core = ["pkg", "pkg.core", "pkg.extra"]

    def setUp(self):
        super().setUp()
        self.write(CORE, "def classify(x):\n    return 0\n")
        self.write("src/pkg/extra.py", "def tail(x):\n    return 0\n")
        self.base = self.commit()
        self.write(CORE, "def classify(x):\n    if x:\n        return 1\n    return 0\n")
        self.write("src/pkg/extra.py", "def tail(x):\n    if x:\n        return 1\n    return 0\n")
        self.both = self.record("import pkg.core, pkg.extra\npkg.core.classify(1)\npkg.extra.tail(0)\n")

    def test_without_errors_for_comparison(self):
        """比べる元: 異常がなければ、2つのモジュールの報告と閾値の比較（終了コード1）。"""
        stdout = self.assert_report(self.run_check(self.base, self.both, "60"), 1, 2, 4, "50.00%",
                                    [f"{CORE}:2->4", "src/pkg/extra.py:2->3"])
        self.assertIn("割合が閾値 60% を下回っています", stdout)

    def test_module_missing_from_data_reports_the_others(self):
        """AC-18: データにないモジュール（pkg.extra）を除いて、pkg.core の報告を書く。閾値とは比べない。"""
        data = self.record("import pkg.core\npkg.core.classify(1)\n", name="core-only.coverage")
        _, stdout, _ = result = self.run_check(self.base, data, "100")
        self.assert_error_with_report(
            result, "求められなかったモジュール（pkg.extra）を除く、純粋核のモジュールの変えた行の分岐 通った 1 / 全体 2、割合 50.00%",
            "エラー: モジュール pkg.extra（src/pkg/extra.py）: コードの分岐カバレッジのデータに含まれません")
        self.assertEqual(stdout.splitlines()[:-1], [f"pkg.core（{CORE}）: 通った 1 / 全体 2",
                                                    f"通っていない分岐: {CORE}:2->4"])
        self.assertNotIn("extra", stdout.split("求められなかった")[0])

    def test_unparsable_module_reports_the_others(self):
        """AC-18: 構文解析できないモジュール（pkg.core）を除いて、pkg.extra の報告を書く。"""
        (self.sandbox.root / CORE).write_bytes(b"def classify(x:\n")
        _, stdout, _ = result = self.run_check(self.base, self.both)
        self.assert_error_with_report(
            result, "求められなかったモジュール（pkg.core）を除く、純粋核のモジュールの変えた行の分岐 通った 1 / 全体 2",
            "エラー: モジュール pkg.core（src/pkg/core.py）: 構文解析できません")
        self.assertEqual(stdout.splitlines()[:-1], ["pkg.extra（src/pkg/extra.py）: 通った 1 / 全体 2",
                                                    "通っていない分岐: src/pkg/extra.py:2->3"])

    def test_several_module_errors_and_threshold(self):
        """AC-18 が2つのモジュールに当たり、閾値も不正: 理由をすべて書き、報告は分岐がないことだけ。"""
        data = self.record("pass\n", name="nothing.coverage")
        _, stdout, _ = result = self.run_check(self.base, data, "abc")
        self.assert_error_with_report(
            result, "求められなかったモジュール（pkg.core, pkg.extra）を除く、純粋核のモジュールの変えた行に分岐がありません",
            "エラー: 閾値: ", "モジュール pkg.core", "モジュール pkg.extra")
        self.assertEqual(len(stdout.splitlines()), 1)

    def test_threshold_error_reports_everything(self):
        """AC-20 の閾値: 報告はすべて書き、閾値とは比べない。"""
        _, stdout, _ = result = self.run_check(self.base, self.both, "101")
        self.assert_error_with_report(result, "。純粋核のモジュールの変えた行の分岐 通った 2 / 全体 4、割合 50.00%",
                                      "エラー: 閾値: 閾値が0以上100以下ではありません: 101")
        self.assertEqual(stdout.splitlines()[:-1], [
            f"pkg.core（{CORE}）: 通った 1 / 全体 2", "pkg.extra（src/pkg/extra.py）: 通った 1 / 全体 2",
            f"通っていない分岐: {CORE}:2->4", "通っていない分岐: src/pkg/extra.py:2->3"])

    def test_errors_without_report_keep_stdout_empty(self):
        """設定の不正、データの異常、基準版を解決できない: 閾値も不正でも、標準出力は空。"""
        (self.sandbox.root / "broken.json").write_text("{", encoding="utf-8")
        cases = {
            "config": (self.run_check(self.base, self.both, "abc", config="broken.json"), "エラー: 設定: "),
            "data": (self.run_check(self.base, self.sandbox.home / "missing.coverage", "abc"), "エラー: データ: "),
            "base": (self.run_check("no-such-revision", self.both, "abc"), "エラー: Git: 基準版を解決できません"),
        }
        for name, (result, fragment) in cases.items():
            with self.subTest(case=name):
                self.assert_error(result, fragment)
                self.assertIn("エラー: 閾値: ", result[2])


class UnexpectedErrorTests(BranchCoverageCase):
    """AC-22: 想定外の例外は、型と文、起きたファイルと行の番号を標準エラー出力に書き、閾値割れでも終了コード2。"""

    def setUp(self):
        super().setUp()
        self.write(CORE, "def classify(x):\n    return 0\n")
        self.base = self.commit()
        self.write(CORE, "def classify(x):\n    if x:\n        return 1\n    return 0\n")
        self.data = self.record("import pkg.core\npkg.core.classify(1)\n")

    def assert_unexpected(self, result) -> None:
        code, stdout, stderr = result
        self.assertEqual(code, 2, f"stdout:\n{stdout}\nstderr:\n{stderr}")
        self.assertRegex(stderr, EXPLODED)
        for line in [*stdout.splitlines(), *stderr.splitlines()]:
            self.assertFalse(line.startswith("BranchCoverageCheck:"), line)

    def test_without_exceptions_for_comparison(self):
        """比べる元: 例外がなければ、閾値を下回って終了コード1。"""
        self.assert_report(self.run_check(self.base, self.data, "100"), 1, 1, 2, "50.00%", [f"{CORE}:2->4"])

    def test_exception_at_each_stage(self):
        """引数の解析器の組立て、閾値、設定、データ、差分、論理行、分岐の解析、集計のどこで起きても同じ。"""
        cases = [(bcc, "_Parser"), (bcc, "parse_threshold"), (bcc.cl, "load_config"), (bcc, "load_data"),
                 (bcc.cl, "changed_lines"), (bcc.cl, "logical_lines"), (bcc, "branch_arcs"),
                 (bcc, "percent_text"), (bcc, "summary_line")]
        for module, name in cases:
            with self.subTest(function=name), mock.patch.object(module, name, side_effect=explode) as patched:
                result = self.run_check(self.base, self.data, "100")
                self.assertTrue(patched.called)
                self.assert_unexpected(result)

    def test_collected_errors_are_written_too(self):
        """それまでに見つけた異常（閾値）の理由も、想定外の例外とあわせて1回だけ書く。"""
        for module, name in ((bcc.cl, "load_config"), (bcc, "summary_line")):
            with self.subTest(function=name), mock.patch.object(module, name, side_effect=explode):
                result = self.run_check(self.base, self.data, "abc")
                self.assert_unexpected(result)
                self.assertEqual(result[2].count("エラー: 閾値: 閾値が数ではありません"), 1, result[2])

    def test_exception_while_handling_an_error(self):
        """異常の理由を作る途中で起きた例外も、想定外の例外として扱う。"""
        with mock.patch.object(bcc, "error_text", side_effect=explode):
            self.assert_unexpected(self.run_check(self.base, self.data, config="missing.json"))

    def test_interrupt_is_not_caught(self):
        """利用者の中断は捕まえず、`main` の外へ出す。"""
        for module, name in ((bcc.cl, "load_config"), (bcc, "summary_line")):
            with (self.subTest(function=name), mock.patch.object(module, name, side_effect=KeyboardInterrupt),
                  self.assertRaises(KeyboardInterrupt)):
                self.run_check(self.base, self.data)


class CommandLineTests(BranchCoverageCase):
    """実行の形（`python tests/tools/branch_coverage_check.py --base ... --config ... --data ...`）での終了コード。"""

    def run_cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(BRANCH_COVERAGE_CHECK), *args], cwd=self.sandbox.root,
                              env=dict(os.environ), capture_output=True, text=True, timeout=CHILD_TIMEOUT,
                              check=False)

    def test_exit_codes(self):
        self.write(CORE, "def classify(x):\n    return 0\n")
        base = self.commit()
        self.write(CORE, "def classify(x):\n    if x:\n        return 1\n    return 0\n")
        data = str(self.record("import pkg.core\npkg.core.classify(1)\n"))
        common = ["--base", base, "--config", "arch-config.json", "--data", data]
        completed = self.run_cli(*common, "--threshold", "50")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("通った 1 / 全体 2、割合 50.00%", completed.stdout)
        self.assertEqual(completed.stderr, "")
        completed = self.run_cli(*common, "--threshold", "50.5")
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertIn(f"通っていない分岐: {CORE}:2->4", completed.stdout)
        completed = self.run_cli("--config", "arch-config.json", "--data", data)
        self.assertEqual(completed.returncode, 2)
        self.assertIn("--base", completed.stderr)
        self.assertEqual(completed.stdout, "")

    def test_help_exits_zero(self):
        """AC-22 の外: `--help` は使い方を書いて終了コード0。"""
        completed = self.run_cli("--help")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--threshold", completed.stdout)
        self.assertEqual(completed.stderr, "")

    def test_unexpected_exception_exits_two(self):
        """AC-22: 差し替えずに起こせる想定外の例外（作業ディレクトリが消えている）で、プロセスの終了コードが2。"""
        gone = self.sandbox.home / "gone"
        gone.mkdir()
        script = ("import os, runpy, sys\nos.rmdir(os.getcwd())\n"
                  "path = sys.argv[1]\nsys.argv = sys.argv[1:]\nrunpy.run_path(path, run_name='__main__')\n")
        completed = subprocess.run([sys.executable, "-c", script, str(BRANCH_COVERAGE_CHECK), "--base", "HEAD",
                                    "--config", "arch-config.json", "--data", "data.coverage"], cwd=gone,
                                   env=dict(os.environ), capture_output=True, text=True, timeout=CHILD_TIMEOUT,
                                   check=False)
        self.assertEqual(completed.returncode, 2, completed.stderr)
        self.assertEqual(completed.stdout, "")
        self.assertRegex(completed.stderr, r'File ".*branch_coverage_check\.py", line \d+')
        self.assertIn("\nFileNotFoundError: ", completed.stderr)


if __name__ == "__main__":
    unittest.main()
