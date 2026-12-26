"""時間切れと想定外の例外の結合試験（REQ-016 AC-08、規範 §2、§3.2、§5.3）。

制限時間の値と例外を差し替えるので、コマンドを同じプロセスの中で実行する。
"""

import contextlib
import io
import json
import os
from pathlib import Path
import sys
from unittest import mock
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import SCRIPTS, SECRET, HEAD, REPOSITORY, POLICY, ToolCase, head, http, policy_file, repository, routes  # noqa: E402
from settings_replies import ACTIONS, settings_routes  # noqa: E402

sys.path.insert(0, str(SCRIPTS))

from bitz_github import api, cli, collect, compare, ghclient, gitremote, settings  # noqa: E402


class InProcessTests(ToolCase):
    def run_main(self, *arguments: str, command: str = "policy") -> tuple[int, dict]:
        buffer = io.BytesIO()
        stream = io.TextIOWrapper(buffer, encoding="utf-8")
        with mock.patch.dict(os.environ, self.environment(), clear=True), contextlib.redirect_stdout(stream):
            code = cli.main([command, "--format", "json", "--repo", "owner/repo", *arguments])
        text = buffer.getvalue().decode("utf-8")
        self.assertNotIn(SECRET, text)
        return code, json.loads(text)

    def test_request_timeout_is_30_seconds(self):
        """規範 §3.2: 1つの要求の制限時間は30秒とする。"""
        self.assertEqual(ghclient.TIMEOUT_SECONDS, 30)

    def test_slow_reply_is_unresolved(self):
        """AC-08: どの要求の時間切れも、確かめられないとする。方針がないとは示さない。"""
        slow = {"repository": repository(), "head": head(), "policy": policy_file("")}
        for stage, reply in slow.items():
            with self.subTest(stage=stage), mock.patch.object(ghclient, "TIMEOUT_SECONDS", 1):
                self.install_gh(routes(**{stage: {**reply, "sleep": 20}}))
                code, document = self.run_main()
                self.assertEqual((code, document["status"]), (3, "unresolved"))
                self.assertEqual([error["code"] for error in document["errors"]], ["GITHUB-UNRESOLVED"])
                self.assertIn("制限時間", document["errors"][0]["message"])
        self.assertEqual([call["argv"][-1] for call in self.gh_calls()],
                         [REPOSITORY, REPOSITORY, HEAD, REPOSITORY, HEAD, POLICY])

    def test_unexpected_exception_shows_the_type_and_place_only(self):
        """規範 §2、§5.3: 想定外の例外は終了コード3とし、型と起きた場所だけを示す。例外の文は示さない。"""
        self.install_gh(routes())
        for owner, name, known in ((ghclient, "get", None), (api, "read_head_commit", "owner/repo")):
            with self.subTest(name=name), mock.patch.object(owner, name, side_effect=RuntimeError(SECRET)):
                code, document = self.run_main()
                self.assertEqual((code, document["status"], document["policy"]), (3, "unresolved", None))
                self.assertEqual(document["repository"], known)
                error, = document["errors"]
                self.assertEqual((error["code"], error["key"]), ("INTERNAL", None))
                self.assertRegex(error["message"], r"RuntimeError（cli\.py:[0-9]+）")

    def test_unexpected_exception_in_the_check(self):
        """REQ-017 AC-19: 取得、比較、組立てのどこで例外が起きても、不一致の終了コード1にせず、3で終わる。例外の文は示さない。"""
        self.install_gh(settings_routes(**{ACTIONS: http(200, {"enabled": False})}))
        self.assertEqual(self.run_main(command="check")[0], 1)
        for owner, name in ((collect.Collector, "snapshot"), (settings, "classic_path"), (collect, "listing"),
                            (compare, "compare"), (compare, "expectations")):
            with self.subTest(name=name), mock.patch.object(owner, name, side_effect=[RuntimeError(SECRET)] * 9):
                code, document = self.run_main(command="check")
                self.assertEqual((code, document["status"], document["items"]), (3, "unresolved", []))
                self.assertEqual(document["counts"]["mismatch"], 0)
                error, = document["errors"]
                self.assertEqual((error["code"], error["key"]), ("INTERNAL", None))
                self.assertRegex(error["message"], r"RuntimeError（[a-z]+\.py:[0-9]+）")

    def test_slow_reply_leaves_the_other_items(self):
        """REQ-017 AC-07、AC-08: 1つの要求が時間切れになっても、残りの項目のチェックを続ける。"""
        self.install_gh(settings_routes(**{ACTIONS: {**http(200, {}), "sleep": 20}}))
        with mock.patch.object(ghclient, "TIMEOUT_SECONDS", 1):
            code, document = self.run_main(command="check")
        self.assertEqual(code, 3)
        results = {item["key"]: item for item in document["items"]}
        self.assertEqual(results["actions.allowedActions"]["result"], "unresolved")
        self.assertIn("制限時間", results["actions.allowedActions"]["reason"])
        self.assertEqual(document["counts"]["unresolved"], 1)

    def test_git_timeout_is_no_candidate(self):
        """AC-12: `git` が応答しなければ、候補が0の場合と同じとする。"""
        (self.bin / "git").unlink()
        (self.bin / "git").write_text(f"#!{sys.executable} -IS\nimport time\ntime.sleep(20)\n", encoding="utf-8")
        (self.bin / "git").chmod(0o755)
        with mock.patch.dict(os.environ, self.environment(), clear=True), \
                mock.patch.object(gitremote, "TIMEOUT_SECONDS", 1):
            self.assertEqual(gitremote.fetch_remotes(), [])

    def test_git_trace_variables_are_not_passed(self):
        environment = gitremote.child_environment({"GIT_TRACE": "1", "GIT_TRACE2_EVENT": "/x", "GIT_CURL_VERBOSE": "1",
                                                   "GIT_DIR": "/repo", "PATH": "/bin"})
        self.assertEqual(environment, {"GIT_DIR": "/repo", "PATH": "/bin", "GIT_OPTIONAL_LOCKS": "0"})


if __name__ == "__main__":
    unittest.main()
