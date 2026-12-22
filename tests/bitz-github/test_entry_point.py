"""入口 `github_setup.py` の、Python の版の確認の試験（規範 §5）。

古い Python がない環境でも確かめられるように、構文は `ast` で、動作は `sys.version_info` を差し替えて確かめる。
"""

import ast
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import CHILD_TIMEOUT, SCRIPTS, ToolCase  # noqa: E402

ENTRY = SCRIPTS / "github_setup.py"
# 版を差し替えてから、入口をスクリプトとして実行する
OLD_PYTHON = """\
import runpy, sys
version = tuple(int(part) for part in sys.argv[1].split("."))
sys.argv = [sys.argv[2], "policy", "--format", "json"]
sys.version_info = version + (0, "final", 0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class SyntaxTests(unittest.TestCase):
    def test_entry_point_is_parsable_by_old_python(self):
        """`feature_version` が見分けない新しい書き方（f-string、注釈、`:=`、`match`）も使っていない。"""
        tree = ast.parse(ENTRY.read_text(encoding="utf-8"), feature_version=(3, 7))
        for node in ast.walk(tree):
            self.assertNotIsInstance(node, (ast.JoinedStr, ast.AnnAssign, ast.NamedExpr, ast.Match, ast.AsyncFunctionDef))
            if isinstance(node, ast.arg):
                self.assertIsNone(node.annotation)
            if isinstance(node, ast.FunctionDef):
                self.assertIsNone(node.returns)
                self.assertEqual(node.args.posonlyargs, [])

    def test_package_is_imported_only_after_the_version_check(self):
        tree = ast.parse(ENTRY.read_text(encoding="utf-8"))
        top = [name.name for node in tree.body if isinstance(node, ast.Import) for name in node.names]
        self.assertEqual(top, ["sys", "os"])
        self.assertEqual([node for node in tree.body if isinstance(node, ast.ImportFrom)], [])


class VersionTests(ToolCase):
    def test_unexpected_exception_is_not_a_mismatch(self):
        """REQ-017 AC-19: 道具を読み込めない場合なども、不一致の終了コード1にせず、3で終わる。"""
        shutil.copytree(SCRIPTS, self.work / "scripts")
        for source in ("raise RuntimeError('SECRET')\n", "def (\n"):
            (self.work / "scripts/bitz_github/compare.py").write_text(source, encoding="utf-8")
            result = self.run_tool("check", "--repo", "owner/repo", script=self.work / "scripts/github_setup.py")
            self.assertEqual((result.code, result.stdout), (3, ""))
            self.assertIn("想定外の例外", result.stderr)
            self.assertNotIn("SECRET", result.stderr)

    def test_boundary(self):
        # `__main__` として実行しないので、道具は動かない
        version_error = runpy.run_path(str(ENTRY), run_name="entry")["version_error"]
        for version in ((3, 12), (3, 12, 0, "final", 0), (3, 13, 1), (4, 0)):
            self.assertIsNone(version_error(version), version)
        for version in ((3, 11, 9, "final", 0), (3, 7, 0), (2, 7, 18)):
            message = version_error(version)
            self.assertIn("3.12", message)
            self.assertIn("%d.%d" % version[:2], message)

    def test_old_python_stops_before_importing_the_package(self):
        """終了コード3とし、標準出力には何も書かない。パッケージのない場所に置くので、先に import すれば失敗する。"""
        shutil.copy(ENTRY, self.work / "github_setup.py")
        for version in ("3.11", "3.8"):
            with self.subTest(version=version):
                completed = subprocess.run([sys.executable, "-c", OLD_PYTHON, version, str(self.work / "github_setup.py")],
                                           cwd=self.work, env=self.environment(), stdin=subprocess.DEVNULL,
                                           capture_output=True, timeout=CHILD_TIMEOUT, check=False)
                self.assertEqual((completed.returncode, completed.stdout), (3, b""), completed.stderr)
                message = completed.stderr.decode("utf-8")
                self.assertIn("Python 3.12 以上", message)
                self.assertEqual(len(message.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
