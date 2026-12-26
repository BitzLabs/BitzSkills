"""PR、コミット、ファイル、レビューの応答の解釈の単体試験（REQ-021 AC-02、AC-25、規範 04 §2、REQ-022 AC-02、AC-09、規範 05 §2、§3）。"""

import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import api, pulls  # noqa: E402
from bitz_github.problem import Problem  # noqa: E402
from bitz_github.pulls import AssociatedPull, Commit, PullRequest, Review  # noqa: E402
from bitz_github.reading import Listing, Reading  # noqa: E402

HEAD = "a" * 40
SECRET = "SECRET"
DROP = object()


def reply(status: int, body: object) -> api.RawReply:
    return api.RawReply(api.DONE, int(status >= 400), f"HTTP/2.0 {status} X\r\n\r\n{json.dumps(body)}".encode())


def body(**changes: object) -> dict:
    found = {"number": 5, "state": "open", "draft": False, "title": "題名", "body": None, "user": {"login": "author"},
             "base": {"ref": "main", "sha": "b" * 40}, "head": {"ref": "x", "sha": HEAD, "repo": {"full_name": "owner/repo"}},
             "commits": 1, "changed_files": 2, "review_comments": 3, "comments": 4, "mergeable": True, "mergeable_state": "clean",
             "rebaseable": False, **changes}
    return {name: value for name, value in found.items() if value is not DROP}


class PullTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(pulls.read_pull(reply(200, body()), 5), PullRequest(
            "open", False, "main", HEAD, "owner/repo", "author", "題名", "", 1, 2, 3, 4, True, "clean", False))

    def test_values_being_computed(self):
        """規範 §2: `mergeable` などは、計算の途中では `null` になる。省かれるか形が違えば、分からない値とする。"""
        for value in (None, DROP, "x"):
            found = pulls.read_pull(reply(200, body(mergeable=value, rebaseable=value,
                                                    mergeable_state=value if value != "x" else 3)), 5)
            self.assertEqual((found.mergeable, found.mergeable_state, found.rebaseable), (None, None, None))

    def test_deleted_fork_and_deleted_user(self):
        found = pulls.read_pull(reply(200, body(head={"sha": HEAD, "repo": None}, user=None)), 5)
        self.assertEqual((found.head_repository, found.author), (None, None))

    def test_not_found(self):
        """規範 §1: 404だけを、PR がないとする。"""
        found = pulls.read_pull(reply(404, {"message": SECRET}), 5)
        self.assertEqual((found.code, SECRET in found.message), ("PR-NOT-FOUND", False))

    def test_unreadable(self):
        """AC-25: ほかの失敗と、必要な値の不足は、確かめられないとする。"""
        broken = [body(**{name: DROP}) for name in ("state", "draft", "title", "body", "base", "head", "commits", "changed_files",
                                                    "review_comments", "comments")]
        broken += [body(head={"sha": "main", "repo": None}), body(head={"sha": HEAD}), body(head={"sha": HEAD, "repo": {}}),
                   body(draft=None), body(commits=True), []]
        for raw in (api.RawReply(api.TIMEOUT), api.RawReply(api.DONE, 1), reply(403, {"message": SECRET}), reply(500, {}),
                    *(reply(200, value) for value in broken)):
            with self.subTest(raw=raw):
                found = pulls.read_pull(raw, 5)
                self.assertIsInstance(found, Problem)
                self.assertEqual(found.code, "GITHUB-UNRESOLVED")
                self.assertNotIn(SECRET, found.message)


class ElementTests(unittest.TestCase):
    def test_commit(self):
        self.assertEqual(pulls.parse_commit({"parents": [{}, {}], "commit": {"message": "x"}}), Commit(2, "x"))
        for value in ({"parents": None, "commit": {"message": "x"}}, {"parents": [], "commit": {}}, {}, 1):
            self.assertIsNone(pulls.parse_commit(value))

    def test_file(self):
        self.assertEqual(pulls.parse_file({"filename": "a"}), ("a",))
        self.assertEqual(pulls.parse_file({"filename": "a", "previous_filename": "b"}), ("a", "b"))
        for value in ({}, {"filename": 1}, {"filename": "a", "previous_filename": 1}, "a"):
            self.assertIsNone(pulls.parse_file(value))
        self.assertEqual(pulls.file_names([("a", "b"), ("c",)]), {"a", "b", "c"})

    def test_review(self):
        self.assertEqual(pulls.parse_review({"state": "approved", "user": {"login": "x"}, "commit_id": HEAD, "body": " \n"}),
                         Review("x", "APPROVED", HEAD, False))
        self.assertEqual(pulls.parse_review({"state": "COMMENTED", "user": None, "commit_id": None, "body": "x"}),
                         Review(None, "COMMENTED", None, True))
        for value in ({"user": {"login": "x"}}, 1):
            self.assertIsNone(pulls.parse_review(value))

    def test_permission(self):
        """規範 §5: `admin` か `write` を、書き込める権限とする。"""
        for name, expected in (("admin", True), ("write", True), ("read", False), ("none", False), ("maintain", False)):
            self.assertEqual(pulls.read_permission(reply(200, {"permission": name, "role_name": "x"})), Reading(expected))
        for raw in (reply(404, {}), reply(403, {}), reply(200, {}), api.RawReply(api.TIMEOUT)):
            self.assertTrue(pulls.read_permission(raw).reason)

    def test_behind(self):
        self.assertEqual(pulls.read_behind(reply(200, {"behind_by": 2, "ahead_by": 1})), Reading(2))
        for raw in (reply(404, {}), reply(200, {}), reply(200, {"behind_by": None})):
            self.assertTrue(pulls.read_behind(raw).reason)

    def test_counts(self):
        """AC-25、規範 §2: 一覧の件数が PR の示す件数と違えば、最後まで読めなかったものとする。"""
        items = Listing(("a", "b"))
        self.assertEqual(pulls.counted(items, 2), items)
        for expected in (1, 3):
            found = pulls.counted(items, expected)
            self.assertEqual(found.items, items.items)
            self.assertIn(f"{expected}件", found.reason)
        self.assertEqual(pulls.counted(Listing(("a",), "途中"), 9).reason, "途中")

    def test_total_counts_of_the_reply(self):
        """AC-25、規範 §2: 応答の示す全体の件数と違うか、件数が示されなければ、最後まで読めなかったものとする。"""
        items = Listing(("a", "b"), total=2)
        self.assertEqual(pulls.counted_by_reply(items), items)
        for total, part in ((3, "3件"), (1, "1件"), (None, "分からない")):
            found = pulls.counted_by_reply(Listing(("a", "b"), total=total))
            self.assertEqual(found.items, items.items)
            self.assertIn(part, found.reason)
        self.assertEqual(pulls.counted_by_reply(Listing((), "途中", total=5)).reason, "途中")

    def test_associated_pulls(self):
        """REQ-022 AC-02、AC-09: コミットを含む PR の要素。`merged_at` が `null` なら統合していない。形の違う要素は読まない。"""
        def element(**changes: object) -> dict:
            found = {"number": 7, "merged_at": "2026-01-01T00:00:00Z", "state": "closed", "head": {"ref": "x", "sha": HEAD, "repo": None},
                     "base": {"ref": "main", "repo": {"full_name": "owner/repo"}}, **changes}
            return {name: value for name, value in found.items() if value is not DROP}

        self.assertEqual(pulls.parse_associated(element()), AssociatedPull(7, True, "main", "owner/repo", HEAD))
        self.assertEqual(pulls.parse_associated(element(merged_at=None)), AssociatedPull(7, False, "main", "owner/repo", HEAD))
        broken = [element(**{name: value}) for name in ("number", "merged_at", "base", "head") for value in (DROP, True, [])]
        broken += [element(number=None), element(number="7"), element(head={"sha": None}), element(base={"ref": "main"}),
                   element(base={"ref": "main", "repo": None}), element(base={"ref": None, "repo": {"full_name": "owner/repo"}}), None, [], "x"]
        for value in broken:
            with self.subTest(value=value):
                self.assertIsNone(pulls.parse_associated(value))

    def test_unknown_commit(self):
        """REQ-022、規範 05 §2: 422で、`message` が決まった文面で始まる場合だけを、GitHub にコミットがないとする。"""
        unknown = {"message": f"No commit found for SHA: {HEAD}"}
        self.assertTrue(pulls.is_unknown_commit(reply(422, unknown)))
        for raw in (reply(404, unknown), reply(200, unknown), reply(422, {"message": "Validation Failed"}), reply(422, {"message": None}),
                    reply(422, {"message": f"x No commit found for SHA: {HEAD}"}), reply(422, []), api.RawReply(api.TIMEOUT), api.RawReply(api.DONE, 1)):
            self.assertFalse(pulls.is_unknown_commit(raw))

    def test_paths(self):
        self.assertEqual(pulls.pull_path(5), "/pulls/5")
        self.assertEqual(pulls.compare_path("a", "b"), "/compare/a...b")
        self.assertEqual(pulls.associated_path(HEAD), f"/commits/{HEAD}/pulls")
        self.assertEqual(pulls.permission_path("x[bot]/../y"), "/collaborators/x%5Bbot%5D%2F..%2Fy/permission")


if __name__ == "__main__":
    unittest.main()
