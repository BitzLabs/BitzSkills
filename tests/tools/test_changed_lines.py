"""REQ-008 の語の求め方（`tests/tools/changed_lines.py`）の試験。

ArchCheck（REQ-008 の AC-01〜12）が使う語（設定、検査の対象のファイル、モジュールの名前、基準版、変えた行、
関数の範囲、import、import の辺、循環）を、合成のパッケージと Git の履歴で確かめる。
Git を子のプロセスとして起動するので、unit の層（`tests/unit/`）に置かない。
Git の利用者の設定に左右されないように、GIT_CONFIG_GLOBAL を試験の一時ディレクトリのファイルにし、
GIT_CONFIG_NOSYSTEM を付け、ほかの GIT_* の環境変数を除いて実行する。

`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_changed_lines.py`
"""

from __future__ import annotations

import ast
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import changed_lines as cl  # noqa: E402


class GitSandbox:
    """試験の一時ディレクトリに作る Git のリポジトリ。利用者の Git の設定を読まない環境で Git を起動する。"""

    def __init__(self, testcase: unittest.TestCase):
        temporary = tempfile.TemporaryDirectory(prefix="bitz-arch-")
        testcase.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.root = self.home / "repo"
        self.root.mkdir()
        self.global_config = self.home / "global.gitconfig"
        self.global_config.write_text("", encoding="utf-8")
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment.update({
            "GIT_CONFIG_GLOBAL": str(self.global_config),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Sandbox", "GIT_AUTHOR_EMAIL": "sandbox@example.invalid",
            "GIT_COMMITTER_NAME": "Sandbox", "GIT_COMMITTER_EMAIL": "sandbox@example.invalid",
        })
        patcher = mock.patch.dict(os.environ, environment, clear=True)
        patcher.start()
        testcase.addCleanup(patcher.stop)
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str) -> str:
        completed = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=False)
        if completed.returncode != 0:
            raise AssertionError(f"git {' '.join(args)}: {completed.stderr}")
        return completed.stdout

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(textwrap.dedent(text), encoding="utf-8")

    def write_bytes(self, path: str, data: bytes) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def commit(self, *paths: str, message: str = "commit") -> str:
        if paths:
            self.git("add", "--", *paths)
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD").strip()


class ProbeError(Exception):
    """検査のどの異常の扱いにも当たらない、試験のための例外。"""


def explode(*_args, **_kwargs):
    """検査の途中の関数と差し替えて、想定外の例外を起こす。"""
    raise ProbeError("試験の想定外の例外")


# `explode` が例外を起こしたファイルと行の番号（docstring の次の行）と、例外の型と文。traceback の形
EXPLODED = re.compile(rf'File "{re.escape(explode.__code__.co_filename)}", line {explode.__code__.co_firstlineno + 2}, '
                      r"in explode\n(?:.*\n)*.*\bProbeError: 試験の想定外の例外\n")


def unreadable(path: str, *, after: int = 0):
    """`path` で終わるファイルの内容の読み込みを、`after` 回だけ通した後は権限の異常にする（root で実行しても読めない形）。"""
    real = Path.read_bytes
    reads = 0

    def read_bytes(self):
        nonlocal reads
        if self.as_posix().endswith(path):
            reads += 1
            if reads > after:
                raise PermissionError(13, "Permission denied", str(self))
        return real(self)

    return mock.patch.object(Path, "read_bytes", read_bytes)


def replace_git_output(subcommand: str, output: bytes):
    """`subcommand` を引数に含む Git の起動の出力だけを差し替える（ほかの起動はそのまま実行する）。"""
    real = cl.run_git

    def fake(root, args, **kwargs):
        return output if subcommand in args else real(root, args, **kwargs)

    return mock.patch.object(cl, "run_git", side_effect=fake)


def numbered(count: int, prefix: str = "line") -> str:
    return "".join(f"{prefix}_{index} = {index}\n" for index in range(1, count + 1))


PACKAGE = cl.PackageConfig("pkg", "src/pkg", (), ())


class ModuleNameTests(unittest.TestCase):
    """モジュールの名前: ドットで区切った完全な名前。`__init__.py` はそのパッケージの名前。"""

    def test_names(self):
        self.assertEqual(cl.module_name("pkg", PurePosixPath("__init__.py")), "pkg")
        self.assertEqual(cl.module_name("pkg", PurePosixPath("a.py")), "pkg.a")
        self.assertEqual(cl.module_name("pkg", PurePosixPath("sub/__init__.py")), "pkg.sub")
        self.assertEqual(cl.module_name("pkg", PurePosixPath("sub/deep/m.py")), "pkg.sub.deep.m")


class ConfigTests(unittest.TestCase):
    """設定の形（AC-10 の「形に合わない」と「パッケージにないモジュール」の名前の検査）。"""

    def write_config(self, data) -> Path:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-arch-config-")
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "config.json"
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
        return path

    @staticmethod
    def package(**overrides):
        value = {"name": "pkg", "path": "src/pkg", "pureCore": ["pkg.a"], "cycleExceptions": [["pkg.a", "pkg.b"]]}
        value.update(overrides)
        return value

    def test_valid_config(self):
        config = cl.load_config(self.write_config({"schemaVersion": "1.0", "packages": [self.package()]}))
        self.assertEqual(config.packages, (cl.PackageConfig("pkg", "src/pkg", ("pkg.a",), (("pkg.a", "pkg.b"),)),))

    def test_invalid_configs(self):
        cases = {
            "missing": None,
            "not json": "{",
            "not object": [],
            "extra top key": {"schemaVersion": "1.0", "packages": [self.package()], "extra": 1},
            "wrong version": {"schemaVersion": "2.0", "packages": [self.package()]},
            "no packages": {"schemaVersion": "1.0", "packages": []},
            "missing key": {"schemaVersion": "1.0", "packages": [{"name": "pkg", "path": "src/pkg", "pureCore": []}]},
            "bad name": {"schemaVersion": "1.0", "packages": [self.package(name="a.b")]},
            "absolute path": {"schemaVersion": "1.0", "packages": [self.package(path="/src/pkg")]},
            "parent path": {"schemaVersion": "1.0", "packages": [self.package(path="../pkg")]},
            "pure core not list": {"schemaVersion": "1.0", "packages": [self.package(pureCore="pkg.a")]},
            "pure core duplicate": {"schemaVersion": "1.0", "packages": [self.package(pureCore=["pkg.a", "pkg.a"])]},
            "exceptions not nested": {"schemaVersion": "1.0", "packages": [self.package(cycleExceptions=["pkg.a"])]},
            "empty exception": {"schemaVersion": "1.0", "packages": [self.package(cycleExceptions=[[]])]},
            "other package module": {"schemaVersion": "1.0", "packages": [self.package(pureCore=["other.a"])]},
            "prefix only": {"schemaVersion": "1.0", "packages": [self.package(pureCore=["pkgx.a"])]},
            "duplicate package": {"schemaVersion": "1.0", "packages": [self.package(), self.package(path="src/q")]},
            "nested paths": {"schemaVersion": "1.0",
                             "packages": [self.package(), self.package(name="q", path="src/pkg/q", pureCore=[],
                                                                      cycleExceptions=[])]},
        }
        for name, data in cases.items():
            with self.subTest(case=name):
                if data is None:
                    path = Path(tempfile.gettempdir()) / "bitz-arch-config-that-does-not-exist.json"
                else:
                    path = self.write_config(data)
                with self.assertRaises(cl.ConfigError):
                    cl.load_config(path)

    def test_other_package_module_names_the_module(self):
        path = self.write_config({"schemaVersion": "1.0", "packages": [self.package(pureCore=["other.mod"])]})
        with self.assertRaisesRegex(cl.ConfigError, "other.mod"):
            cl.load_config(path)

    def test_listed_modules_must_exist(self):
        package = cl.PackageConfig("pkg", "src/pkg", ("pkg.a", "pkg.gone"), (("pkg.a", "pkg.missing"),))
        with self.assertRaisesRegex(cl.ConfigError, r"pkg\.gone, pkg\.missing"):
            cl.check_listed_modules(package, {"pkg", "pkg.a"})
        cl.check_listed_modules(cl.PackageConfig("pkg", "src/pkg", ("pkg", "pkg.a"), ()), {"pkg", "pkg.a"})


class BaseTests(unittest.TestCase):
    """基準版: 実行のたびに指定し、既定の値を持たない。解決できなければ GitError。"""

    def test_resolve(self):
        sandbox = GitSandbox(self)
        sandbox.write("src/pkg/__init__.py", "")
        commit = sandbox.commit("src/pkg/__init__.py")
        self.assertEqual(cl.resolve_base(sandbox.root, "HEAD"), commit)
        self.assertEqual(cl.resolve_base(sandbox.root, commit[:10]), commit)
        for value in (None, "", "  "):
            with self.subTest(base=value), self.assertRaisesRegex(cl.GitError, "指定していません"):
                cl.resolve_base(sandbox.root, value)
        for value in ("no-such-rev", "HEAD~5", "--all"):
            with self.subTest(base=value), self.assertRaisesRegex(cl.GitError, "解決できません"):
                cl.resolve_base(sandbox.root, value)

    def test_git_root_outside_repository(self):
        temporary = tempfile.TemporaryDirectory(prefix="bitz-arch-nogit-")
        self.addCleanup(temporary.cleanup)
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment["GIT_CEILING_DIRECTORIES"] = str(Path(temporary.name).parent)
        with mock.patch.dict(os.environ, environment, clear=True), self.assertRaises(cl.GitError):
            cl.git_root(Path(temporary.name))


class TargetFileTests(unittest.TestCase):
    """検査の対象のファイル: 追跡しているものと、追跡していないが除外されない `*.py`。"""

    def test_target_files(self):
        sandbox = GitSandbox(self)
        sandbox.write(".gitignore", "ignored.py\n__pycache__/\n")
        for path in ("src/pkg/__init__.py", "src/pkg/a.py", "src/pkg/sub/__init__.py", "src/pkg/stub.pyi",
                     "src/pkg/data.txt", "src/pkg/deleted.py", "src/other.py"):
            sandbox.write(path, "x = 1\n")
        sandbox.commit(".gitignore", "src")
        (sandbox.root / "src/pkg/deleted.py").unlink()
        sandbox.write("src/pkg/new.py", "y = 1\n")
        sandbox.write("src/pkg/ignored.py", "z = 1\n")
        sandbox.write("src/pkg/__pycache__/a.py", "w = 1\n")
        sandbox.write_bytes("src/pkg/__pycache__/a.cpython-312.pyc", b"\0")
        targets = cl.target_files(sandbox.root, PACKAGE)
        self.assertEqual([(t.path, t.module, t.is_init, t.tracked) for t in targets], [
            ("src/pkg/__init__.py", "pkg", True, True),
            ("src/pkg/a.py", "pkg.a", False, True),
            ("src/pkg/new.py", "pkg.new", False, False),
            ("src/pkg/sub/__init__.py", "pkg.sub", True, True),
        ])

    def test_tracked_pycache_file_is_not_a_target(self):
        sandbox = GitSandbox(self)
        sandbox.write("src/pkg/__init__.py", "")
        sandbox.write("src/pkg/__pycache__/m.py", "x = 1\n")
        sandbox.commit("src")
        self.assertEqual([t.path for t in cl.target_files(sandbox.root, PACKAGE)], ["src/pkg/__init__.py"])


class ChangedLinesTests(unittest.TestCase):
    """変えた行: 基準版と作業ツリーの差分で、作業ツリーの側に加わった行（端の場合を含む）。"""

    def setUp(self):
        self.sandbox = GitSandbox(self)
        self.sandbox.write("src/pkg/__init__.py", "")

    def changed(self, base: str) -> dict[str, set[int]]:
        targets = cl.target_files(self.sandbox.root, PACKAGE)
        result = cl.changed_lines(self.sandbox.root, cl.resolve_base(self.sandbox.root, base), PACKAGE, targets)
        return {path: lines for path, lines in result.items() if lines}

    def test_added_and_replaced_lines_including_committed_staged_and_unstaged(self):
        self.sandbox.write("src/pkg/m.py", numbered(10))
        base = self.sandbox.commit("src")
        text = numbered(10).replace("line_2 = 2\n", "line_2 = 20\n")
        self.sandbox.write("src/pkg/m.py", text)
        self.sandbox.commit("src/pkg/m.py")  # コミット済みの変更も入る
        text = text.replace("line_5 = 5\n", "line_5 = 5\nadded = 1\n")
        self.sandbox.write("src/pkg/m.py", text)
        self.sandbox.git("add", "src/pkg/m.py")  # index にある変更
        text = text.replace("line_9 = 9\n", "line_9 = 90\n")
        self.sandbox.write("src/pkg/m.py", text)  # 作業ツリーだけの変更
        self.assertEqual(self.changed(base), {"src/pkg/m.py": {2, 6, 10}})

    def test_deletion_only_marks_the_lines_before_and_after(self):
        self.sandbox.write("src/pkg/m.py", numbered(10))
        base = self.sandbox.commit("src")
        lines = numbered(10).splitlines(keepends=True)
        cases = {
            "middle": (lines[:4] + lines[6:], {4, 5}),  # 5 と 6 を削除: 直前の4行目と直後の（新しい）5行目
            "start": (lines[2:], {1}),  # 先頭の2行を削除: 直後の行だけ
            "end": (lines[:8], {8}),  # 最後の2行を削除: 直前の行だけ
            "empty": ([], set()),  # 内容が空のファイルには変えた行がない
        }
        for name, (content, expected) in cases.items():
            with self.subTest(case=name):
                self.sandbox.write("src/pkg/m.py", "".join(content))
                self.assertEqual(self.changed(base).get("src/pkg/m.py", set()), expected)

    def test_deleting_the_last_line_of_a_function_marks_a_line_in_its_range(self):
        source = "def f(x):\n    y = x\n    return y\n\n\ndef g():\n    return 1\n"
        self.sandbox.write("src/pkg/m.py", source)
        base = self.sandbox.commit("src")
        changed_source = source.replace("    return y\n", "")
        self.sandbox.write("src/pkg/m.py", changed_source)
        lines = self.changed(base)["src/pkg/m.py"]
        functions = {f.qualname: f for f in cl.function_ranges(ast.parse(changed_source))}
        self.assertEqual(lines, {2, 3})
        self.assertTrue(any(functions["f"].start <= line <= functions["f"].end for line in lines))

    def test_rename_with_git_mv_marks_only_the_content_difference(self):
        self.sandbox.write("src/pkg/old.py", numbered(10))
        base = self.sandbox.commit("src")
        self.sandbox.git("mv", "src/pkg/old.py", "src/pkg/new.py")
        self.sandbox.write("src/pkg/new.py", numbered(10).replace("line_3 = 3\n", "line_3 = 30\n"))
        self.assertEqual(self.changed(base), {"src/pkg/new.py": {3}})

    def test_rename_below_fifty_percent_similarity_marks_every_line(self):
        self.sandbox.write("src/pkg/old.py", numbered(10))
        base = self.sandbox.commit("src")
        self.sandbox.git("mv", "src/pkg/old.py", "src/pkg/new.py")
        self.sandbox.write("src/pkg/new.py", numbered(4) + numbered(8, "other"))
        self.assertEqual(self.changed(base), {"src/pkg/new.py": set(range(1, 13))})

    def test_rename_with_spaces_quotes_and_non_ascii_in_the_path(self):
        self.sandbox.write("src/pkg/old.py", numbered(10))
        base = self.sandbox.commit("src")
        for name in ("new name.py", 'q"uote\\é.py', "tab\tname.py"):
            with self.subTest(name=name):
                current = [t.path for t in cl.target_files(self.sandbox.root, PACKAGE) if t.path != "src/pkg/__init__.py"]
                self.sandbox.git("mv", current[0], f"src/pkg/{name}")
                self.sandbox.write(f"src/pkg/{name}", numbered(10).replace("line_7 = 7\n", "line_7 = 70\n"))
                self.assertEqual(self.changed(base), {f"src/pkg/{name}": {7}})

    def test_move_from_outside_the_package_marks_every_line(self):
        self.sandbox.write("src/outside.py", numbered(6))
        base = self.sandbox.commit("src")
        self.sandbox.git("mv", "src/outside.py", "src/pkg/moved.py")
        self.assertEqual(self.changed(base), {"src/pkg/moved.py": set(range(1, 7))})

    def test_untracked_files_mark_every_line_and_are_not_paired(self):
        self.sandbox.write("src/pkg/old.py", numbered(5))
        base = self.sandbox.commit("src")
        (self.sandbox.root / "src/pkg/old.py").rename(self.sandbox.root / "src/pkg/renamed.py")  # git mv を使わない
        self.sandbox.write("src/pkg/fresh.py", numbered(3))
        self.sandbox.write("src/pkg/empty.py", "")
        self.assertEqual(self.changed(base), {"src/pkg/renamed.py": set(range(1, 6)),
                                              "src/pkg/fresh.py": {1, 2, 3}})

    def test_new_tracked_file_and_non_targets(self):
        base = self.sandbox.commit("src")
        self.sandbox.write("src/pkg/added.py", "a = 1\nb = 2")  # 最後に改行がない
        self.sandbox.write("src/pkg/stub.pyi", "c: int\n")
        self.sandbox.git("add", "src/pkg/added.py", "src/pkg/stub.pyi")
        self.assertEqual(self.changed(base), {"src/pkg/added.py": {1, 2}})

    def test_diff_is_limited_to_the_package_directory(self):
        self.sandbox.write("src/pkg/m.py", numbered(3))
        self.sandbox.write("src/elsewhere.py", numbered(3))
        base = self.sandbox.commit("src")
        self.sandbox.write("src/elsewhere.py", numbered(4))
        self.assertEqual(self.changed(base), {})

    def test_user_diff_settings_and_gitattributes_do_not_change_the_result(self):
        """利用者の `diff.*` の設定と `.gitattributes` の差分の属性によらない。"""
        old = "def a():\n    return 1\n\n\ndef b():\n    return 2\n\n\ndef c():\n    return 3\n" + numbered(20)
        self.sandbox.write("src/pkg/m.py", old)
        self.sandbox.write("src/pkg/r.py", numbered(10))
        base = self.sandbox.commit("src")
        new = ("def a():\n    return 1\n\n\ndef x():\n    return 9\n\n\ndef b():\n    return 2\n\n\n"
               "def c():\n    return 30\n" + numbered(20).replace("line_11 = 11\n", ""))
        self.sandbox.write("src/pkg/m.py", new)
        self.sandbox.git("mv", "src/pkg/r.py", "src/pkg/r2.py")
        self.sandbox.write("src/pkg/r2.py", numbered(10).replace("line_1 = 1\n", "line_1 = 100\n"))
        expected = self.changed(base)
        self.assertEqual(expected["src/pkg/r2.py"], {1})
        self.assertIn(14, expected["src/pkg/m.py"])
        external = self.sandbox.home / "external.sh"
        external.write_text("#!/bin/sh\necho EXTERNAL\n", encoding="utf-8")
        external.chmod(0o755)
        self.sandbox.global_config.write_text(textwrap.dedent(f"""\
            [diff]
                algorithm = patience
                noprefix = true
                mnemonicPrefix = true
                renames = copies
                renameLimit = 1
                relative = true
                indentHeuristic = true
                interHunkContext = 10
                context = 7
                external = {external}
            [diff "weird"]
                textconv = sed -e 1,3d
                binary = true
            [color]
                ui = always
                diff = always
            [core]
                quotePath = true
            """), encoding="utf-8")
        for attributes in ("*.py diff=weird\n", "*.py -diff\n", "*.py binary\n"):
            with self.subTest(attributes=attributes):
                self.sandbox.write("src/pkg/.gitattributes", attributes)
                self.assertEqual(self.changed(base), expected)
        with mock.patch.dict(os.environ, {"GIT_EXTERNAL_DIFF": str(external), "GIT_DIFF_OPTS": "--unified=5"}):
            self.assertEqual(self.changed(base), expected)


    def test_unreadable_file_is_a_source_error(self):
        """ファイルを読めなければ、追跡の有無によらず、ファイルと理由を持つ SourceError。"""
        self.sandbox.write("src/pkg/tracked.py", "a = 1\n")
        base = self.sandbox.commit("src")
        self.sandbox.write("src/pkg/tracked.py", "a = 2\n")
        self.sandbox.write("src/pkg/untracked.py", "b = 1\n")
        for path in ("src/pkg/tracked.py", "src/pkg/untracked.py"):
            with self.subTest(path=path), unreadable(path), self.assertRaises(cl.SourceError) as caught:
                self.changed(base)
            self.assertEqual(caught.exception.path, path)
            self.assertTrue(caught.exception.reason.startswith("読めません: "), caught.exception.reason)


class ParseDiffTests(unittest.TestCase):
    """差分の塊の中身が見出しに似ていても、見出しとして読まない。"""

    def test_content_lines_that_look_like_headers(self):
        output = (b"diff --git a/p/m.py b/p/m.py\nindex 1..2 100644\n--- a/p/m.py\n+++ b/p/m.py\n"
                  b"@@ -0,0 +1,3 @@\n+++ b/p/fake.py\n+diff --git a/x b/x\n+@@ -1 +1 @@\n"
                  b"@@ -5 +7,0 @@\n-gone\n\\ No newline at end of file\n")
        self.assertEqual({path: [(h.new_start, h.new_count) for h in hunks]
                          for path, hunks in cl.parse_diff(output).items()},
                         {"p/m.py": [(1, 3), (7, 0)]})

    def test_malformed_output_is_an_error(self):
        for output in (b"garbage\n", b"diff --git a/m b/m\n+++ b/m\n@@ -0,0 +1,2 @@\n+one\n",
                       b'diff --git a/m b/m\n+++ "b/unterminated\n'):
            with self.subTest(output=output), self.assertRaises(cl.GitError):
                cl.parse_diff(output)

    def test_hunk_changed_lines(self):
        self.assertEqual(cl.hunk_changed_lines(cl.DiffHunk(3, 2), 10), {3, 4})
        self.assertEqual(cl.hunk_changed_lines(cl.DiffHunk(4, 0), 10), {4, 5})
        self.assertEqual(cl.hunk_changed_lines(cl.DiffHunk(0, 0), 10), {1})
        self.assertEqual(cl.hunk_changed_lines(cl.DiffHunk(10, 0), 10), {10})
        self.assertEqual(cl.hunk_changed_lines(cl.DiffHunk(0, 0), 0), set())


class UnexpectedErrorTests(unittest.TestCase):
    """AC-21、AC-22 の書き方: 例外の型と文、起きたファイルと行の番号。"""

    @staticmethod
    def written(function) -> str:
        stderr = io.StringIO()
        try:
            function()
        except Exception as error:
            cl.write_unexpected_error(error, stderr)
        return stderr.getvalue()

    def test_type_text_file_and_line(self):
        text = self.written(explode)
        self.assertTrue(text.startswith("エラー: 想定外の例外が起きました"), text)
        self.assertRegex(text, EXPLODED)
        self.assertTrue(text.endswith("\n"))

    def test_exception_whose_text_cannot_be_made(self):
        """文を作れない例外でも、型とファイルを書き、別の例外を起こさない。"""
        class Unprintable(Exception):
            def __str__(self):
                raise RuntimeError("文を作れません")

        def fail():
            raise Unprintable

        text = self.written(fail)
        self.assertIn("Unprintable", text)
        self.assertIn(f'File "{fail.__code__.co_filename}", line {fail.__code__.co_firstlineno + 1}, in fail', text)


class SourceReadTests(unittest.TestCase):
    """検査の対象のファイルを読めないか構文解析できなければ、ファイルと理由を持つ SourceError。"""

    def test_parser_limits(self):
        """`ast.parse` の RecursionError と MemoryError も、構文解析できないものとして扱う（文が空でも型を書く）。"""
        for error in (RecursionError("maximum recursion depth exceeded"), MemoryError()):
            with (self.subTest(error=type(error).__name__), mock.patch.object(cl.ast, "parse", side_effect=error),
                  self.assertRaises(cl.SourceError) as caught):
                cl.parse_source("src/pkg/deep.py", b"x = 1\n")
            self.assertEqual(caught.exception.path, "src/pkg/deep.py")
            self.assertIn(f"構文解析できません: {type(error).__name__}", caught.exception.reason)

    def test_unreadable_source(self):
        with tempfile.TemporaryDirectory(prefix="bitz-arch-") as directory:
            target = cl.TargetFile("src/pkg/gone.py", "pkg.gone", False, True)
            with self.assertRaises(cl.SourceError) as caught:
                cl.read_source(Path(directory), target)
        self.assertEqual(caught.exception.path, "src/pkg/gone.py")
        self.assertTrue(caught.exception.reason.startswith("読めません: "), caught.exception.reason)


class FunctionRangeTests(unittest.TestCase):
    """関数の範囲: デコレーターの行から本体の最後の行まで。入れ子の関数の行は外側の範囲にも入る。"""

    def test_ranges(self):
        source = textwrap.dedent("""\
            import functools


            @functools.cache
            @functools.wraps(
                print,
            )
            def decorated(x):
                def inner():
                    return x
                return inner


            class C:
                async def method(self):
                    return 1
            """)
        ranges = {f.qualname: (f.lineno, f.start, f.end) for f in cl.function_ranges(ast.parse(source))}
        self.assertEqual(ranges, {
            "decorated": (8, 4, 11),
            "decorated.<locals>.inner": (9, 9, 10),
            "C.method": (15, 15, 16),
        })


def edges_of(source: str, module: str, is_init: bool, modules: set[str], package: str = "pkg") -> set[tuple[str, int]]:
    statements = cl.collect_imports(ast.parse(textwrap.dedent(source)))
    return {(edge.target, edge.lineno) for edge in cl.import_edges(module, is_init, statements, modules, package)}


class ImportTests(unittest.TestCase):
    """import と import の辺の規則。"""

    MODULES = {"pkg", "pkg.a", "pkg.b", "pkg.sub", "pkg.sub.m", "pkg.sub.m.f", "pkg.sub.n"}

    def test_relative_and_absolute_forms_name_the_same_module(self):
        source = """\
            from . import a
            from .a import thing
            from pkg import b
            from pkg.a import thing
            import pkg.b
            import pkg.b as alias
            from .sub import m
            from .sub.m import f
            from .sub.m import g
            import pkg.sub.n
            """
        self.assertEqual(edges_of(source, "pkg.x", False, self.MODULES), {
            ("pkg.a", 1), ("pkg.a", 2), ("pkg.b", 3), ("pkg.a", 4), ("pkg.b", 5), ("pkg.b", 6),
            ("pkg.sub.m", 7), ("pkg.sub.m.f", 8), ("pkg.sub.m", 9), ("pkg.sub.n", 10),
        })

    def test_from_package_import_non_module_goes_to_the_package(self):
        source = """\
            from pkg import __version__
            from . import helper
            from .sub import not_a_module
            from . import *
            """
        self.assertEqual(edges_of(source, "pkg.a", False, self.MODULES),
                         {("pkg", 1), ("pkg", 2), ("pkg.sub", 3), ("pkg", 4)})

    def test_relative_base_depends_on_init(self):
        # pkg/sub/__init__.py の `from . import m` は pkg.sub.m、pkg/sub/n.py の `from .. import a` は pkg.a
        self.assertEqual(edges_of("from . import m\n", "pkg.sub", True, self.MODULES), {("pkg.sub.m", 1)})
        self.assertEqual(edges_of("from .. import a\n", "pkg.sub.n", False, self.MODULES), {("pkg.a", 1)})
        self.assertEqual(edges_of("from .. import a\n", "pkg.sub", True, self.MODULES), {("pkg.a", 1)})
        # 最上位のパッケージの外に出る相対の形は辺にしない
        self.assertEqual(edges_of("from .. import a\n", "pkg.a", False, self.MODULES), set())

    def test_implicit_parent_init_is_not_an_edge(self):
        source = "import pkg.sub.m\nfrom pkg.sub.m import f\n"
        self.assertEqual(edges_of(source, "pkg.a", False, self.MODULES), {("pkg.sub.m", 1), ("pkg.sub.m.f", 2)})

    def test_other_packages_and_standard_library_are_not_edges(self):
        source = "import json\nimport pkgx.a\nfrom other import a\nimport subprocess\n"
        self.assertEqual(edges_of(source, "pkg.a", False, self.MODULES), set())

    def test_missing_modules_are_named_as_written(self):
        self.assertEqual(edges_of("import pkg.gone\nfrom pkg.gone import x\n", "pkg.a", False, self.MODULES),
                         {("pkg.gone", 1), ("pkg.gone", 2)})

    def test_type_checking(self):
        source = """\
            import typing
            from typing import TYPE_CHECKING
            if TYPE_CHECKING:
                from . import a
            if typing.TYPE_CHECKING:
                import pkg.b
                try:
                    from .sub import n
                except ImportError:
                    pass
            else:
                from .sub import m
            if TYPE_CHECKING and True:
                from . import b
            if not TYPE_CHECKING:
                import pkg.sub.n
            if TYPE_CHECKING:
                pass
            elif True:
                from pkg import a
            if other.TYPE_CHECKING:
                import pkg.sub.m.f

            def lazy():
                import pkg.a
                if TYPE_CHECKING:
                    import pkg.b
            """
        self.assertEqual(edges_of(source, "pkg.x", False, self.MODULES), {
            ("pkg.sub.m", 12), ("pkg.b", 14), ("pkg.sub.n", 16), ("pkg.a", 20), ("pkg.sub.m.f", 22), ("pkg.a", 25),
        })


class LogicalLineTests(unittest.TestCase):
    """変えた行の分岐の論理行: 単純な文はそのすべての行、複合文は節ごとのヘッダーの行（本体とほかの節を含めない）。"""

    SOURCE = """\
        import os


        @decorator(
            1)
        async def f(a, b=lambda: 0) -> dict[str,
                                            int]:
            x = {"k": 1,
                 "v": 2}
            if a: return 1
            elif (b and
                  a):
                pass
            else:
                pass
            for i in a:
                pass
            else:
                pass
            while lambda: a:
                break
            try:
                pass
            except (ValueError,
                    TypeError) as error:
                pass
            else:
                pass
            finally:
                pass
            async with a as c, b:
                pass
            match a:
                case {"k": 1}:
                    pass
                case [p,
                      q] if p:
                    pass
            class C:
                y: int = 1
        """

    @staticmethod
    def logical(source: str) -> list[cl.LogicalLine]:
        data = textwrap.dedent(source).encode("utf-8")
        return cl.logical_lines("m.py", ast.parse(data), data)

    def test_clauses_and_statements(self):
        expected = [
            (1, 1, False), (4, 5, False), (6, 7, True), (8, 9, False), (10, 10, False), (10, 10, True),
            (11, 12, True), (13, 13, False), (14, 14, True), (15, 15, False), (16, 16, True), (17, 17, False),
            (18, 18, True), (19, 19, False), (20, 20, True), (21, 21, False), (22, 22, True), (23, 23, False),
            (24, 25, True), (26, 26, False), (27, 27, True), (28, 28, False), (29, 29, True), (30, 30, False),
            (31, 31, True), (32, 32, False), (33, 33, True), (34, 34, True), (35, 35, False), (36, 37, True),
            (38, 38, False), (39, 39, True), (40, 40, False),
        ]
        self.assertEqual([(x.start, x.end, x.header) for x in self.logical(self.SOURCE)], expected)

    def test_else_if_is_not_elif_and_try_finally(self):
        source = """\
            if a:
                pass
            else:
                if b:
                    pass
            try:
                pass
            finally:
                pass
            """
        expected = [(1, 1, True), (2, 2, False), (3, 3, True), (4, 4, True), (5, 5, False), (6, 6, True),
                    (7, 7, False), (8, 8, True), (9, 9, False)]
        self.assertEqual([(x.start, x.end, x.header) for x in self.logical(source)], expected)

    def test_logical_line_of(self):
        lines = self.logical(self.SOURCE)
        self.assertEqual(cl.logical_line_of(lines, 11), {11, 12})
        self.assertEqual(cl.logical_line_of(lines, 12), {11, 12})
        self.assertEqual(cl.logical_line_of(lines, 10), {10})  # 同じ行の本体でなく、ヘッダー
        self.assertEqual(cl.logical_line_of(lines, 36), {36, 37})
        self.assertEqual(cl.logical_line_of(lines, 6), {6, 7})  # デコレーターの行を含めない
        self.assertEqual(cl.logical_line_of(lines, 8), {8, 9})  # ヘッダーでない行は単純な文
        self.assertEqual(cl.logical_line_of(lines, 2), {2})  # どの文にも属さない行


class CycleTests(unittest.TestCase):
    """循環: 2つ以上のモジュールからなる強連結成分。1つの循環を1件と数える。"""

    def test_cycles(self):
        graph = {
            "p.a": {"p.b"}, "p.b": {"p.c"}, "p.c": {"p.a", "p.d"},
            "p.d": {"p.d"},  # 自己の辺だけは循環にしない
            "p.e": {"p.f"}, "p.f": {"p.e"},
            "p.g": {"p.a"},
        }
        self.assertEqual(cl.cycles(graph), [["p.a", "p.b", "p.c"], ["p.e", "p.f"]])

    def test_deterministic_and_deep(self):
        chain = {f"p.m{index:04d}": {f"p.m{index + 1:04d}"} for index in range(3000)}
        chain["p.m3000"] = {"p.m0000"}
        self.assertEqual(len(cl.cycles(chain)), 1)
        self.assertEqual(len(cl.cycles(chain)[0]), 3001)
        reversed_graph = dict(reversed(list(chain.items())))
        self.assertEqual(cl.cycles(reversed_graph), cl.cycles(chain))


if __name__ == "__main__":
    unittest.main()
