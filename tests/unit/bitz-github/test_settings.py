"""合成しない項目と一覧の読み取りの単体試験（REQ-017 AC-03、AC-07、AC-20、規範 02 §2、§3.1）。"""

import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import api, compare, settings  # noqa: E402
from bitz_github.compare import Snapshot  # noqa: E402
from bitz_github.reading import (  # noqa: E402
    MAX_PAGES, Listing, Page, Reading, first_page_only, listing, next_page, read_fields, read_page, text_member,
)

UPGRADE = "Upgrade to GitHub Pro or make this repository public to enable this feature."
SECRET = "SECRET-IN-BODY"
FAILURES = (
    api.RawReply(api.TIMEOUT), api.RawReply(api.DONE, 1), api.RawReply(api.DONE, 4),
    api.RawReply(api.DONE, 0, b"HTTP/2.0 200 OK\r\n\r\n{"), api.RawReply(api.DONE, 1, b"HTTP/2.0 200 OK\r\n\r\n{}"),
)


def reply(status: int, body: object = None, link: str = "") -> api.RawReply:
    text = "" if body is None else json.dumps(body)
    head = f"HTTP/2.0 {status} X\r\nContent-Type: application/json\r\n{f'Link: {link}' + chr(13) + chr(10) if link else ''}\r\n"
    return api.RawReply(api.DONE, int(status >= 400), (head + text).encode())


def errors() -> list[api.RawReply]:
    """どの要求でも「読めない」とする応答。"""
    statuses = (401, 403, 404, 409, 422, 429, 500, 503)
    return [*FAILURES, *(reply(status, {"message": SECRET}) for status in statuses), reply(403, {"message": UPGRADE}),
            reply(200, []), reply(200, "x"), reply(200, None), reply(204)]


def source_of(key: str) -> settings.Source:
    source, = (source for source in settings.SOURCES if key in source.keys)
    return source


class FieldTests(unittest.TestCase):
    """要求ごとの、読む項目と応答の対応。"""

    def assert_unread(self, reading: Reading, message: object = "") -> None:
        self.assertIsNone(reading.value, message)
        self.assertTrue(reading.reason, message)
        self.assertNotIn(SECRET, reading.reason)

    def test_repository_fields(self):
        body = {
            "delete_branch_on_merge": True, "allow_merge_commit": True, "allow_squash_merge": False,
            "allow_rebase_merge": True, "description": "説明", "visibility": "public",
            "security_and_analysis": {"secret_scanning": {"status": "enabled"},
                                      "secret_scanning_push_protection": {"status": "disabled"}}}
        expected = {"branch.deleteAfterMerge": True, "security.secretScanning": True, "security.pushProtection": False,
                    "merge": True, "squash": False, "rebase": True, "description": "説明", "visibility": "public"}
        read = read_fields(reply(200, body), settings.REPOSITORY_FIELDS)
        self.assertEqual({name: reading.value for name, reading in read.items()}, expected)
        self.assertEqual({reading.reason for reading in read.values()}, {None})
        self.assertEqual(read_fields(reply(200, {"description": None}), settings.REPOSITORY_FIELDS)["description"], Reading())

    def test_omitted_repository_fields(self):
        """AC-07: 権限が足りないと、GitHub は項目を省く。省かれた項目だけを、読めないとする。"""
        read = read_fields(reply(200, {"visibility": "public"}), settings.REPOSITORY_FIELDS)
        self.assertEqual(read.pop("visibility"), Reading("public"))
        for name, reading in read.items():
            self.assert_unread(reading, name)
            self.assertIn("権限", reading.reason)

    def test_values_of_a_wrong_shape(self):
        cases = {"branch.deleteAfterMerge": {"delete_branch_on_merge": "true"},
                 "security.secretScanning": {"security_and_analysis": {"secret_scanning": {"status": SECRET}}},
                 "security.pushProtection": {"security_and_analysis": None}, "merge": {"allow_merge_commit": 1},
                 "visibility": {"visibility": None}, "description": {"description": 3}}
        for name, body in cases.items():
            with self.subTest(name=name):
                self.assert_unread(read_fields(reply(200, body), settings.REPOSITORY_FIELDS)[name])

    def test_each_source(self):
        """規範 §3.1 の表の、項目ごとの応答の読み方。"""
        cases = [
            ("actions.allowedActions", {"enabled": True, "allowed_actions": "selected"}, "selected"),
            ("actions.allowedActions", {"enabled": False}, "disabled"),
            ("actions.allowedActions", {"enabled": False, "allowed_actions": "all"}, "disabled"),
            ("actions.defaultPermissions", {"default_workflow_permissions": "read"}, "read"),
            ("actions.canApprovePullRequests", {"can_approve_pull_request_reviews": False}, False),
            ("security.privateVulnerabilityReporting", {"enabled": True}, True),
            ("forkPullRequestApproval", {"approval_policy": "all_external_contributors"}, "all_external_contributors"),
        ]
        for key, body, expected in cases:
            with self.subTest(key=key, body=body):
                self.assertEqual(source_of(key).read(reply(200, body))[key], Reading(expected))
        for key in {case[0] for case in cases}:
            for body in ({}, {"enabled": None, "allowed_actions": "all"}, {"enabled": True, "allowed_actions": 1}):
                if key == "security.privateVulnerabilityReporting" and body.get("enabled") is True:
                    continue
                with self.subTest(key=key, body=body):
                    self.assert_unread(source_of(key).read(reply(200, body))[key])

    def test_unreadable_replies_of_every_source(self):
        """AC-07: 権限の不足、通信の失敗、ほかの404、形の違いは、読めないとする。利用不可の文面も、保護の外では認めない。"""
        for source in settings.SOURCES:
            for raw in errors():
                if source.path == "/vulnerability-alerts" and raw == reply(204):
                    continue
                read = source.read(raw)
                self.assertEqual(tuple(read), source.keys)
                for key, reading in read.items():
                    with self.subTest(key=key, raw=raw):
                        self.assert_unread(reading)

    def test_vulnerability_alerts(self):
        """規範 §2: 204は有効、文面の等しい404だけが無効で、ほかの404は読めない。"""
        read = source_of("security.dependencyAlerts").read
        self.assertEqual(read(reply(204))["security.dependencyAlerts"], Reading(True))
        disabled = reply(404, {"message": "Vulnerability alerts are disabled."})
        self.assertEqual(read(disabled)["security.dependencyAlerts"], Reading(False))
        for raw in (reply(404, {"message": "Not Found"}), reply(404, {"message": "Vulnerability alerts are disabled"}),
                    reply(404), reply(403, {"message": "Vulnerability alerts are disabled."})):
            self.assert_unread(read(raw)["security.dependencyAlerts"])

    def test_files(self):
        """規範 §2: `type` が `file` なら、ある。404か、ほかの種類なら、ないと確かめられた。"""
        self.assertEqual(settings.read_file(reply(200, {"type": "file"})), Reading(True))
        for raw in (reply(404, {"message": "Not Found"}), reply(200, []), reply(200, {"type": "symlink"}),
                    reply(200, {"type": "submodule"})):
            self.assertEqual(settings.read_file(raw), Reading(False))
        for raw in (*FAILURES, reply(403, {}), reply(500, {}), reply(200, {}), reply(200, {"type": 1}), reply(200, "x")):
            self.assert_unread(settings.read_file(raw), raw)


class PathTests(unittest.TestCase):
    def test_request_paths(self):
        commit = "a" * 40
        self.assertEqual(settings.paged("/labels", 2), "/labels?per_page=100&page=2")
        self.assertEqual(settings.paged(settings.check_runs_path(commit), 1),
                         f"/commits/{commit}/check-runs?filter=latest&per_page=100&page=1")
        self.assertEqual(settings.statuses_path(commit), f"/commits/{commit}/status")
        self.assertEqual(settings.ruleset_path(7), "/rulesets/7?includes_parents=true")
        self.assertEqual(settings.pulls_path("main"),
                         "/pulls?state=all&base=main&sort=updated&direction=desc&per_page=10")

    def test_branches_and_files_are_escaped(self):
        self.assertEqual(settings.rules_path("release/1 &x"), "/rules/branches/release%2F1%20%26x")
        self.assertEqual(settings.classic_path("a/protection?"), "/branches/a%2Fprotection%3F/protection")
        self.assertIn("&base=a%26b%23&", settings.pulls_path("a&b#"))
        self.assertEqual(settings.file_path(".github/日本 {owner}#?.md", "c"),
                         "/contents/.github/%E6%97%A5%E6%9C%AC%20%7Bowner%7D%23%3F.md?ref=c")


class ListingTests(unittest.TestCase):
    """規範 §2: 一覧のページ送り。"""

    NEXT = '<https://api.github.com/x?page=2>; rel="next", <https://api.github.com/x?page=9>; rel="last"'

    def test_next_link(self):
        self.assertTrue(read_page(reply(200, [1], self.NEXT)).has_next)
        for link in ("", '<https://x?page=1>; rel="prev"', '<https://x?rel=next>; rel="last"'):
            self.assertFalse(read_page(reply(200, [1], link)).has_next, link)
        body = {"items": ['Link: <x>; rel="next"']}
        self.assertFalse(read_page(reply(200, body), "items").has_next)

    def test_pages_are_counted_up_to_the_limit(self):
        self.assertEqual(MAX_PAGES, 50)
        more, last = Page((1,), True), Page((1,))
        self.assertEqual(next_page([]), 1)
        self.assertEqual(next_page([more]), 2)
        self.assertEqual(next_page([more] * 49), 50)
        self.assertIsNone(next_page([more] * 50))
        self.assertIsNone(next_page([more, last]))
        self.assertIsNone(next_page([more, Page(reason="x")]))

    def test_listing(self):
        def parse(value: object) -> object:
            return value if isinstance(value, int) else None

        more = Page((1, 2), True)
        self.assertEqual(listing([more, Page((3,))], parse), Listing((1, 2, 3)))
        partial = listing([more, Page(reason="理由")], parse)
        self.assertEqual((partial.items, partial.reason), ((1, 2), "2ページ目: 理由"))
        limit = listing([more] * MAX_PAGES, parse)
        self.assertIn("続きがある", limit.reason)
        self.assertEqual(len(limit.items), 100)
        broken = listing([Page((1, "x", 2))], parse)
        self.assertEqual(broken.items, (1, 2))
        self.assertIn("形の違う", broken.reason)
        self.assertEqual(first_page_only(more, parse), Listing((1, 2)))
        self.assertEqual(listing([Page(reason="r", unavailable=True)], parse), Listing(reason="r", unavailable=True))

    def test_member_of_an_object(self):
        self.assertEqual(read_page(reply(200, {"statuses": [1]}), "statuses").elements, (1,))
        self.assertIsNone(read_page(reply(200, {"statuses": [1]}), "statuses").total)
        pages = [read_page(reply(200, {"statuses": [1], "total_count": total}), "statuses") for total in (5, 2)]
        self.assertEqual(listing(pages, lambda value: value), Listing((1, 1), total=2))  # 最後のページの件数を使う
        self.assertIsNone(read_page(reply(200, {"statuses": [], "total_count": "2"}), "statuses").total)
        for body in ({}, {"statuses": {}}, [1]):
            self.assertIsNotNone(read_page(reply(200, body), "statuses").reason)
        self.assertIsNotNone(read_page(reply(200, {"a": 1})).reason)

    def test_unreadable_pages(self):
        for raw in errors()[:-4]:
            with self.subTest(raw=raw):
                self.assertTrue(read_page(raw).reason)
        self.assertTrue(read_page(reply(403, {"message": UPGRADE})).unavailable)
        self.assertFalse(read_page(reply(403, {"message": SECRET})).unavailable)

    def test_text_member(self):
        parse = text_member("name")
        self.assertEqual([parse(value) for value in ({"name": "a"}, {"name": 1}, {}, "a")], ["a", None, None, None])


def judge(key: str, expected: object, snapshot: Snapshot) -> compare.Item:
    return next(item for item in compare.compare({key: expected}, snapshot) if item.key == key)


class SimpleItemTests(unittest.TestCase):
    """AC-03、AC-07: 合成しない項目の比べ方。"""

    KEYS = {
        "branch.deleteAfterMerge": (True, False), "actions.defaultPermissions": ("read", "write"),
        "actions.canApprovePullRequests": (False, True), "actions.allowedActions": ("all", "disabled"),
        "security.secretScanning": (True, False), "security.pushProtection": (False, True),
        "security.dependencyAlerts": (True, False), "security.privateVulnerabilityReporting": (True, False),
    }

    def test_equal_different_and_unread(self):
        for key, (expected, other) in self.KEYS.items():
            with self.subTest(key=key):
                item = judge(key, expected, Snapshot({key: Reading(expected)}))
                self.assertEqual((item.result, item.expected, item.actual, item.reason), ("match", expected, expected, None))
                item = judge(key, expected, Snapshot({key: Reading(other)}))
                self.assertEqual((item.result, item.expected, item.actual), ("mismatch", expected, other))
                item = judge(key, expected, Snapshot({key: Reading(reason="理由")}))
                self.assertEqual((item.result, item.expected, item.actual, item.reason), ("unresolved", expected, None, "理由"))

    def test_disabled_actions_never_match(self):
        for expected in ("all", "local_only", "selected"):
            item = judge("actions.allowedActions", expected, Snapshot({"actions.allowedActions": Reading("disabled")}))
            self.assertEqual((item.result, item.actual), ("mismatch", "disabled"))

    def test_nothing_read_never_matches(self):
        """読まなかったものを、一致や不一致にしない。"""
        expected = {key: values[0] for key, values in self.KEYS.items()} | {
            "branch.allowForcePush": True, "branch.allowDeletion": True, "branch.bypassActors": [],
            "merge.methods": ["merge", "squash", "rebase"], "merge.requirePullRequest": False, "merge.requireUpToDate": False,
            "merge.requiredApprovals": 0, "merge.requiredChecks": ["a"], "merge.requiredChecks.reported": ["a"],
            "files.required": ["a"], "issue.labels.bug": "bug"}
        results = {item.key: item.result for item in compare.compare(expected, Snapshot()) if item.key in expected}
        self.assertEqual(results, dict.fromkeys(results, "unresolved"))
        self.assertEqual(set(results), set(expected))

    def test_labels(self):
        """規範 §3.1: 大文字と小文字を区別しない。読めた範囲にあれば一致、なくて最後まで読めていなければ確認不能とする。"""
        key = "issue.labels.needsTriage"
        cases = [
            (Listing(("bug", "Needs-Triage")), "match", "Needs-Triage"), (Listing(("bug",)), "mismatch", None),
            (Listing(("needs-triage",), "途中"), "match", "needs-triage"), (Listing(("bug",), "途中"), "unresolved", None),
            (Listing(()), "mismatch", None),
        ]
        for labels, result, actual in cases:
            with self.subTest(labels=labels):
                item = judge(key, "needs-triage", Snapshot(labels=labels))
                self.assertEqual((item.result, item.actual), (result, actual))
                if labels.reason is not None:
                    self.assertIn("途中", item.reason)

    def test_required_files(self):
        """規範 §3.1: ないと確かめられたものがあれば不一致、なくて読めないものがあれば確認不能、すべてあれば一致とする。"""
        there, gone, unread = Reading(True), Reading(False), Reading(reason="HTTP 500")
        cases = [
            ({"b": there, "a": there}, "match", ["a", "b"], []), ({"a": there, "b": gone}, "mismatch", ["a"], ["b"]),
            ({"a": there, "b": unread}, "unresolved", None, ["b", "HTTP 500"]),
            ({"a": gone, "b": unread, "c": there}, "mismatch", ["c"], ["a", "HTTP 500"]), ({}, "match", [], []),
        ]
        for files, result, actual, parts in cases:
            with self.subTest(files=files):
                item = judge("files.required", sorted(files), Snapshot(files=files))
                self.assertEqual((item.result, item.expected, item.actual), (result, sorted(files), actual))
                self.assertEqual(item.reason is None, result == "match")
                for part in parts:
                    self.assertIn(part, item.reason)


if __name__ == "__main__":
    unittest.main()
