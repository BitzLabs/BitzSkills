"""GitHub の API の要求のパスと、応答の解釈の単体試験（REQ-016 AC-02、AC-04、AC-08、規範 §3.2、§5.3）。"""

import base64
import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import api  # noqa: E402
from bitz_github.api import RawReply  # noqa: E402
from bitz_github.problem import Problem  # noqa: E402

COMMIT = "0123456789abcdef0123456789abcdef01234567"
SECRET = "SECRET-IN-BODY"


def reply(status: int, body: object, *, exit_code: int | None = None, separator: str = "\r\n") -> RawReply:
    text = body if isinstance(body, str) else json.dumps(body)
    head = separator.join([f"HTTP/2.0 {status} Reason", "Content-Type: application/json", "", ""])
    code = exit_code if exit_code is not None else int(status >= 400)
    return RawReply(api.DONE, code, (head + text).encode())


def repository(**changes: object) -> dict:
    return {"full_name": "Owner/Repo", "default_branch": "main", "fork": False, "extra": 1, **changes}


def reference(branch: str = "main", **changes: object) -> dict:
    return {"ref": f"refs/heads/{branch}", "object": {"type": "commit", "sha": COMMIT, **changes}}


def file_body(content: bytes, /, **changes: object) -> dict:
    return {"type": "file", "encoding": "base64", "size": len(content),
            "content": base64.encodebytes(content).decode(), **changes}


READERS = {
    "repository": lambda raw: api.read_repository(raw, "owner/repo"),
    "head": lambda raw: api.read_head_commit(raw, "main"),
    "policy": api.read_policy_content,
}


class ApiCase(unittest.TestCase):
    def assert_unresolved(self, result: object, *parts: str, code: str = "GITHUB-UNRESOLVED") -> None:
        self.assertIsInstance(result, Problem, result)
        self.assertEqual((result.code, result.key), (code, None))
        self.assertNotIn(SECRET, result.message)
        for part in parts:
            self.assertIn(part, result.message)


class EndpointTests(unittest.TestCase):
    def test_policy_is_requested_by_commit(self):
        """AC-02: 方針ファイルは、コミットの ID を指定して取得する。"""
        self.assertEqual(api.repository_endpoint("o/r"), "repos/o/r")
        self.assertEqual(api.policy_endpoint("o/r", COMMIT),
                         f"repos/o/r/contents/.github/bitz-github.toml?ref={COMMIT}")

    def test_branch_name_is_escaped(self):
        """ブランチの名前の記号が、要求のパスと `gh api` の置き換え（`{owner}` など）を変えない。"""
        self.assertEqual(api.branch_endpoint("o/r", "release/1.0"), "repos/o/r/git/ref/heads/release/1.0")
        self.assertEqual(api.branch_endpoint("o/r", "a?b#c%{owner}&開発"),
                         "repos/o/r/git/ref/heads/a%3Fb%23c%25%7Bowner%7D%26%E9%96%8B%E7%99%BA")


class CommonReplyTests(ApiCase):
    """AC-08: どの要求でも、応答を確かめられない場合。"""

    def for_each_reader(self, raw: RawReply, *parts: str, code: str = "GITHUB-UNRESOLVED", skip: str = "") -> None:
        for name, read in READERS.items():
            if name != skip:
                with self.subTest(reader=name, raw=raw):
                    self.assert_unresolved(read(raw), *parts, code=code)

    def test_gh_cannot_be_started(self):
        self.for_each_reader(RawReply(api.UNAVAILABLE), "`gh`", code="GH-UNAVAILABLE")

    def test_timeout(self):
        self.for_each_reader(RawReply(api.TIMEOUT), "制限時間")

    def test_error_statuses(self):
        for status in (400, 401, 403, 409, 422, 429, 451, 500, 502, 503):
            self.for_each_reader(reply(status, {"message": SECRET}), f"HTTP {status}")
        self.for_each_reader(reply(204, ""), "HTTP 204")
        self.for_each_reader(reply(404, {"message": SECRET}), "HTTP 404", skip="policy")

    def test_no_http_reply(self):
        self.for_each_reader(RawReply(api.DONE, 1, b""), "終了コード 1")
        self.for_each_reader(RawReply(api.DONE, 4, b""), "認証")
        self.for_each_reader(RawReply(api.DONE, 0, SECRET.encode()), "HTTP の応答を得られない")

    def test_broken_bodies(self):
        for body in ("", "{", SECRET, "[" * 100000, "\ud83d".encode("utf-8", "surrogatepass").decode("latin-1")):
            self.for_each_reader(reply(200, body), "解釈できない")
        self.for_each_reader(RawReply(api.DONE, 0, b"HTTP/1.1 200 OK\r\n\r\n\xff\xfe"), "解釈できない")
        for value in (None, 1, "text", {}, {"object": 1}):
            self.for_each_reader(reply(200, value), "解釈できない")
        self.for_each_reader(reply(200, [repository()]), "解釈できない", skip="policy")

    def test_failure_after_a_successful_status(self):
        self.for_each_reader(reply(200, repository(), exit_code=1), "途中で")


class RepositoryReplyTests(ApiCase):
    def test_repository(self):
        for separator in ("\r\n", "\n"):
            self.assertEqual(api.read_repository(reply(200, repository(), separator=separator), "owner/repo"),
                             api.Repository("Owner/Repo", "main", False))
        self.assertTrue(api.read_repository(reply(200, repository(fork=True)), "owner/repo").fork)

    def test_fields_of_a_wrong_shape(self):
        """AC-08: フォークかどうかなど、必要な値を読めなければ、確かめられないとする。"""
        for changes in ({"full_name": None}, {"full_name": "x"}, {"full_name": "a/b/../c"}, {"default_branch": None},
                        {"default_branch": ""}, {"fork": None}, {"fork": "false"}, {"fork": 0}):
            with self.subTest(changes=changes):
                self.assert_unresolved(api.read_repository(reply(200, repository(**changes)), "owner/repo"), "owner/repo")


class HeadCommitReplyTests(ApiCase):
    def test_commit(self):
        self.assertEqual(api.read_head_commit(reply(200, reference()), "main"), COMMIT)
        self.assertEqual(api.read_head_commit(reply(200, reference("a/b", sha="0" * 64)), "a/b"), "0" * 64)

    def test_other_references_are_not_accepted(self):
        for body in (reference("main2"), reference(type="tag"), reference(sha="main"), reference(sha=COMMIT[:7]),
                     reference(sha=COMMIT + "\n"), reference(sha=None), {"ref": "refs/heads/main"}, [reference()]):
            with self.subTest(body=body):
                self.assert_unresolved(api.read_head_commit(reply(200, body), "main"), "解釈できない")


class PolicyReplyTests(ApiCase):
    def test_content(self):
        for content in (b"", b'schemaVersion = "1.0"\n' * 20, b"\x00\xff"):
            self.assertEqual(api.read_policy_content(reply(200, file_body(content))), content)

    def test_only_404_means_that_there_is_no_policy(self):
        """AC-04: コミットを指定した取得が404の場合だけ、方針がないとする。"""
        problem = api.read_policy_content(reply(404, {"message": SECRET}))
        self.assertEqual((problem.code, problem.key), ("POLICY-NOT-FOUND", None))
        self.assertNotIn(SECRET, problem.message)

    def test_not_a_regular_file(self):
        for body in ([], [file_body(b"")], {"type": "symlink", "target": "x"}, {"type": "submodule"}, {"type": "dir"}):
            with self.subTest(body=body):
                self.assertEqual(api.read_policy_content(reply(200, body)).code, "POLICY-NOT-FILE")

    def test_too_large_file_is_reported_even_without_content(self):
        """1 MB を超えるファイルの応答には、内容が入らない。"""
        body = file_body(b"", size=2_000_000, encoding="none")
        self.assertEqual(api.read_policy_content(reply(200, body)).code, "POLICY-TOO-LARGE")
        content = b"#" * (16 * 1024)
        self.assertEqual(api.read_policy_content(reply(200, file_body(content))), content)
        self.assertEqual(api.read_policy_content(reply(200, file_body(content + b"#"))).code, "POLICY-TOO-LARGE")

    def test_inconsistent_content(self):
        for changes in ({"size": 3}, {"size": None}, {"size": True}, {"content": None}, {"content": "@@@@"},
                        {"content": "YQ"}, {"encoding": "utf-8"}, {"type": None}):
            with self.subTest(changes=changes):
                self.assert_unresolved(api.read_policy_content(reply(200, file_body(b"a", **changes))), "解釈できない")


if __name__ == "__main__":
    unittest.main()
