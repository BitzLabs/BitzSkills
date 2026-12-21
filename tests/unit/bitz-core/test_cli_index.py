"""文書索引の引数検査とJSON出力を、ワークスペースの探索と切り離して確かめる。"""

import contextlib
import io
import unittest
from unittest.mock import patch

from bitz import cli
from bitz.errors import CliArgError


class IndexCliTests(unittest.TestCase):
    def invoke(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["index", *args])
        return code, out.getvalue(), err.getvalue()

    def test_invalid_arguments_stop_before_selection(self):
        for args in (
            ["REQ-001"], ["--report"], ["--base", "main"], ["--format", "text"],
            ["--format=json"], ["--workspace"], ["--workspace", "bad\n"],
            ["--workspace", "api", "--all-workspaces"],
            ["--workspace", "api", "--workspace", "api"],
            ["--all-workspaces", "--all-workspaces"],
            ["--format", "json", "--format", "json"],
        ):
            with self.subTest(args=args), patch("bitz.index", create=True) as index:
                code, out, err = self.invoke(*args)
                self.assertEqual((code, out), (4, ""))
                self.assertRegex(err, r"^bitz: index: [^\n]+\n\Z")
                index.run.assert_not_called()

    def test_scope_and_compact_json(self):
        for args, workspace, all_workspaces in (
            ([], None, False),
            (["--workspace", "api", "--format", "json"], "api", False),
            (["--all-workspaces"], None, True),
        ):
            with self.subTest(args=args), patch("bitz.index", create=True) as index:
                index.run.return_value = ({"documents": [{"title": "要件 A"}], "documentCount": 1}, 0)
                self.assertEqual(self.invoke(*args), (0, '{"documents":[{"title":"要件 A"}],"documentCount":1}\n', ""))
                parsed, _, _ = index.run.call_args.args
                self.assertEqual(parsed.single.get("--workspace"), workspace)
                self.assertEqual("--all-workspaces" in parsed.flags, all_workspaces)

    def test_unknown_workspace_has_no_result(self):
        with patch("bitz.index", create=True) as index:
            index.run.side_effect = CliArgError("index", "未登録です")
            self.assertEqual(self.invoke("--workspace", "missing"), (4, "", "bitz: index: 未登録です\n"))

    def test_error_result_keeps_exit_code(self):
        with patch("bitz.index", create=True) as index:
            index.run.return_value = ({"documents": None, "documentCount": None}, 3)
            self.assertEqual(self.invoke(), (3, '{"documents":null,"documentCount":null}\n', ""))


if __name__ == "__main__":
    unittest.main()
