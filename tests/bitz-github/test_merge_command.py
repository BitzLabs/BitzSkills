"""コマンド `merge-check` の結合試験（REQ-021 AC-01〜AC-28、規範 04）。

偽の `gh` を使い、実際の GitHub と通信しない。既定の応答は、すべての条件を満たす PR とする。試験ごとに、要求のパスを
指定して応答を置き換える。`then` は、1回目と2回目からで違う応答を返す。
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest import mock
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import (  # noqa: E402
    COMMIT, CONTENTS, DEFAULT_PYCACHE, HEAD, OTHER_COMMIT, POLICY as POLICY_ENDPOINT, REPOSITORY, SCRIPTS, SECRET, Result, ToolCase, failure,
    head, http, not_found, policy_file, then,
)
from settings_replies import (  # noqa: E402
    CLASSIC, CLASSIC_FAILURES, NOT_PROTECTED, RULES, UPGRADE, checks_endpoint, checks_rule, classic_body, classic_checks, classic_reviews,
    listed, message, page, pull_request_rule, repository_body, rule, statuses_endpoint,
)

sys.path.insert(0, str(SCRIPTS))

from bitz_github import cli  # noqa: E402

PR_HEAD, OLD_HEAD = "3" * 40, "4" * 40
PULL = f"{REPOSITORY}/pulls/12"
COMPARE = f"{REPOSITORY}/compare/{COMMIT}...{PR_HEAD}"
RUNS, STATUSES = checks_endpoint(PR_HEAD), statuses_endpoint(PR_HEAD)
STATUS_BY_CODE = {0: "ready", 1: "blocked", 3: "unresolved", 4: "invalid"}
POLICY = """\
schemaVersion = "1.0"
merge.methods = ["merge", "rebase"]
merge.defaultMethod = "rebase"
merge.requiredChecks = ["test"]
verify.commands = [["make", "./check.sh"]]
automation.merge = "auto"
"""


def listing_of(name: str, page: int = 1) -> str:
    return f"{PULL}/{name}?per_page=100&page={page}"


COMMITS, FILES, REVIEWS = listing_of("commits"), listing_of("files"), listing_of("reviews")


def pull(**changes: object) -> dict:
    """PR の応答。題名と本文には、結果に写してはならない文字列を入れる。"""
    return http(200, {
        "number": 12, "state": "open", "draft": False, "title": f"{SECRET} 題名", "body": f"{SECRET} 本文", "user": {"login": "author"},
        "base": {"ref": "main", "sha": COMMIT}, "head": {"ref": "feat/x", "sha": PR_HEAD, "repo": {"full_name": "owner/repo"}},
        "commits": 1, "changed_files": 1, "review_comments": 0, "comments": 0, "mergeable": True, "mergeable_state": "clean", "rebaseable": True,
        **changes})


def source(name: str | None, commit: str = PR_HEAD) -> dict:
    return {"ref": "feat/x", "sha": commit, "repo": None if name is None else {"full_name": name}}


def commits(count: int = 1, *, parents: int = 1, text: str = "") -> list[dict]:
    return [{"sha": f"{index:040x}", "parents": [{"sha": "0" * 40}] * parents, "commit": {"message": f"{SECRET} {text}"}}
            for index in range(count)]


def files(*names: str, previous: str | None = None) -> list[dict]:
    return [{"filename": name, "status": "modified", "patch": SECRET, **({"previous_filename": previous} if previous else {})}
            for name in names]


def runs(*entries: tuple, total: int | None = None) -> dict:
    """チェック。`entries` は（名前、結論、提供元）で、結論が `None` なら、終わっていないものとする。`total` は全体の件数。"""
    return {"total_count": len(entries) if total is None else total, "check_runs": [
        {"name": name, "status": "completed" if conclusion else "in_progress", "conclusion": conclusion, "output": {"title": SECRET},
         "app": None if app is None else {"id": app}} for name, conclusion, app in entries]}


def statuses(*entries: tuple, total: int | None = None) -> dict:
    """ステータス。全体の `state` は、1件もない場合も `pending` になる。"""
    return {"state": "pending", "total_count": len(entries) if total is None else total, "statuses": [{"context": name, "state": state, "description": SECRET} for name, state in entries]}


def review(login: str | None, state: str = "APPROVED", commit: str = PR_HEAD, body: str = "") -> dict:
    return {"user": None if login is None else {"login": login}, "state": state, "commit_id": commit, "body": body}


def permission(login: str) -> str:
    return f"{REPOSITORY}/collaborators/{login}/permission"


def merge_routes(policy: str = POLICY, **changes: dict) -> dict[str, dict]:
    protection = [rule("deletion"), pull_request_rule(), checks_rule("test")]
    return {
        REPOSITORY: http(200, repository_body()), HEAD: head(), POLICY_ENDPOINT: policy_file(policy), PULL: pull(),
        COMPARE: http(200, {"behind_by": 0, "ahead_by": 1, "status": "ahead"}), COMMITS: listed(commits()), FILES: listed(files("x.py")),
        REVIEWS: listed([]), RUNS: listed(runs(("test", "success", 1))), STATUSES: listed(statuses()), RULES: listed(protection),
        CLASSIC: NOT_PROTECTED, permission("writer"): http(200, {"permission": "write"}),
        permission("reader"): http(200, {"permission": "read"}), **changes}


class MergeCase(ToolCase):
    def run_merge(self, *arguments: str, **environment: str) -> Result:
        return self.run_tool("merge-check", "12", "--repo", "owner/repo", *arguments, **environment)

    def merge(self, code: int, policy: str = POLICY, *arguments: str, **changes: dict) -> dict:
        """実行して、終了コードと状態を確かめる。すべて GET で、題名、本文、メッセージ、応答の文面を写していないことも確かめる。"""
        self.clear_calls()
        self.install_gh(merge_routes(policy, **changes))
        result = self.run_merge("--format", "json", *arguments)
        detail = f"終了コード {result.code}\n{result.stdout}\n{result.stderr}"
        self.assertEqual((result.code, result.stderr), (code, ""), detail)
        self.assertNotIn(SECRET, result.stdout)
        self.assert_planned_gets()
        document = result.document
        self.assertEqual(document["status"], STATUS_BY_CODE[code], detail)
        return document

    def assert_codes(self, document: dict, blocked: tuple = (), unresolved: tuple = (), approvals: tuple = ()) -> None:
        found = [[reason["code"] for reason in reasons]
                 for reasons in (document["blocked"], document["unresolved"], document["approval"]["reasons"])]
        self.assertEqual(found, [sorted(blocked), sorted(unresolved), sorted(approvals)], document)
        self.assertEqual(document["approval"]["required"], bool(approvals))


class ReadyTests(MergeCase):
    def test_ready(self):
        """AC-02、AC-27: 条件をすべて満たす PR。先頭のコミットの ID を示す。要求は、決まった順に、終わりの2つを最後に送る。"""
        document = self.merge(0)
        self.assert_codes(document)
        self.assertEqual(document["pullRequest"], {"number": 12, "head": PR_HEAD, "base": "main", "baseCommit": COMMIT,
                                                   "behindBy": 0, "fork": False})
        self.assertEqual(document["methods"], {"available": ["merge", "rebase"], "recommended": "rebase"})
        self.assertEqual(document["checks"], {"required": [{"name": "test", "states": ["success"]}], "other": []})
        self.assertEqual(document["reviews"], {"requiredApprovals": 0, "validApprovals": 0, "comments": 0})
        endpoints = self.endpoints()
        self.assertEqual(endpoints[-2:], [PULL, HEAD])
        self.assertEqual((endpoints.count(PULL), endpoints.count(HEAD), len(endpoints)), (2, 2, 14))
        text = self.run_merge().stdout.splitlines()
        self.assertTrue(text[0].startswith("状態: ready") and text[1].startswith("人の承認: ") and PR_HEAD in text[2], text)

    def test_policy_asks_by_default(self):
        """AC-23、AC-24: 方針の `merge`。省けば `ask` で、`ready` でも人の承認が要る。"""
        plain = POLICY.replace('automation.merge = "auto"\n', "")
        self.assert_codes(self.merge(0, plain), approvals=("POLICY-ASK",))
        self.assert_codes(self.merge(1, POLICY.replace('"auto"', '"deny"')), ("POLICY-DENIED",))

    def test_policy_of_the_pull_request_is_not_used(self):
        """REQ-016 AC-02: PR のブランチで方針を書き換えても、既定のブランチの版で判定する。書き換えることは、承認の理由になる。"""
        loose = policy_file('schemaVersion = "1.0"\nautomation.merge = "auto"\nmerge.requiredChecks = []\n')
        strict = POLICY.replace('"auto"', '"deny"')
        document = self.merge(1, strict, **{f"{CONTENTS}?ref={PR_HEAD}": loose, CONTENTS: loose, f"{CONTENTS}?ref=feat/x": loose,
                                            FILES: listed(files(".github/bitz-github.toml"))})
        self.assert_codes(document, ("POLICY-DENIED",), (), ("SENSITIVE-FILES",))
        self.assertEqual(document["source"]["commit"], COMMIT)
        self.assertFalse([path for path in self.endpoints() if "/contents/" in path and path != POLICY_ENDPOINT])


class StateTests(MergeCase):
    def test_state_of_the_pull_request(self):
        """AC-03、AC-09、AC-28: PR の状態と、GitHub の示す値。"""
        for changes, blocked, unresolved in (
            ({"state": "closed"}, ("PR-NOT-OPEN",), ()), ({"draft": True, "mergeable_state": "draft"}, ("PR-DRAFT",), ()),
            ({"base": {"ref": "release"}}, ("PR-BASE",), ()), ({"mergeable": False, "mergeable_state": "dirty"}, ("CONFLICT",), ()),
            ({"mergeable_state": "blocked"}, (), ("GITHUB-BLOCKED",)), ({"mergeable_state": "has_hooks"}, (), ()),
        ):
            with self.subTest(changes=changes):
                code = 1 if blocked else 3 if unresolved else 0
                self.assert_codes(self.merge(code, **{PULL: pull(**changes)}), blocked, unresolved)

    def test_expected_head(self):
        """AC-04: 期待するコミットと同じなら進み、違えば両方の ID を示す。"""
        self.assert_codes(self.merge(0, POLICY, "--expect-head", PR_HEAD))
        document = self.merge(1, POLICY, "--expect-head", OLD_HEAD)
        self.assert_codes(document, ("HEAD-CHANGED",))
        self.assertIn(PR_HEAD, document["blocked"][0]["message"])
        self.assertIn(OLD_HEAD, document["blocked"][0]["message"])

    def test_behind(self):
        """AC-08、AC-25: 既定のブランチの今の先頭と比べる。読めなければ、確かめられないとする。"""
        document = self.merge(1, **{COMPARE: http(200, {"behind_by": 4})})
        self.assert_codes(document, ("BEHIND",))
        self.assertEqual(document["pullRequest"]["behindBy"], 4)
        document = self.merge(3, **{COMPARE: not_found()})
        self.assert_codes(document, (), ("BASE-UNRESOLVED",))
        self.assertIsNone(document["pullRequest"]["behindBy"])
        self.assertIn("既定のブランチからの遅れ: 確かめられない（HTTP 404", self.run_merge().stdout)

    def test_mergeable_is_computed_while_reading(self):
        """規範 §2: 始めは計算中でも、終わりに決まれば、その値を使う。終わりも計算中なら、確かめられない。"""
        computing = pull(mergeable=None, mergeable_state="unknown", rebaseable=None)
        self.assert_codes(self.merge(0, **{PULL: then(computing, pull())}))
        self.assert_codes(self.merge(3, **{PULL: computing}), (), ("MERGEABLE-UNRESOLVED", "METHOD-UNRESOLVED"))
        self.assert_codes(self.merge(1, **{PULL: then(computing, pull(mergeable=False, mergeable_state="dirty"))}), ("CONFLICT",))

    def test_changes_while_reading(self):
        """AC-26: 始めと終わりの間に、先頭、統合先、状態、下書き、既定のブランチの先頭が変わる場合と、終わりを読めない場合。"""
        for changes, part in (
            ({PULL: then(pull(), pull(head=source("owner/repo", OLD_HEAD)))}, "先頭のコミット"), ({PULL: then(pull(), pull(base={"ref": "x"}))}, "統合先"),
            ({PULL: then(pull(), pull(state="closed"))}, "状態"), ({PULL: then(pull(), pull(draft=True))}, "下書き"),
            ({HEAD: then(head(), head(commit=OTHER_COMMIT))}, "既定のブランチの先頭"), ({HEAD: then(head(), message(500))}, "既定のブランチの先頭"),
        ):
            with self.subTest(part=part):
                document = self.merge(3, **changes)
                self.assert_codes(document, (), ("STATE-CHANGED",))
                self.assertIn(part, document["unresolved"][0]["message"])
        self.assertEqual(document["pullRequest"]["head"], PR_HEAD)
        for reply in (not_found(), message(500), failure(1)):
            self.assert_codes(self.merge(3, **{PULL: then(pull(), reply)}), (),
                              ("MERGEABLE-UNRESOLVED", "METHOD-UNRESOLVED", "STATE-CHANGED"))


class ChecksTests(MergeCase):
    def test_only_the_head_commit_counts(self):
        """AC-02、AC-05: 前のコミットのチェックだけが合格している PR。先頭のコミットのチェックは終わっていない。"""
        document = self.merge(1, **{checks_endpoint(OLD_HEAD): listed(runs(("test", "success", 1))), RUNS: listed(runs(("test", None, 1)))})
        self.assert_codes(document, ("CHECK-PENDING",))
        self.assertFalse([path for path in self.endpoints() if OLD_HEAD in path])

    def test_reports(self):
        """AC-05〜AC-07、AC-21: 同じ名前の報告、必須でないもの、`skipped`、報告のない場合。"""
        for entries, found, blocked, approvals in (
            ((("test", "success", 1), ("test", "failure", 2)), (), ("CHECK-FAILED",), ()),
            ((("test", "success", 1),), (("test", "failure"),), ("CHECK-FAILED",), ()),
            ((), (("test", "success"),), (), ()), ((("test", "skipped", 1),), (), (), ("SKIPPED-CHECKS",)),
            ((("test", "success", 1), ("extra", "timed_out", 1)), (("late", "pending"),), (), ("OPTIONAL-CHECKS", "OPTIONAL-CHECKS")),
            ((("other", "success", 1),), (), ("CHECK-MISSING",), ()), ((), (), ("CHECK-MISSING",), ("NO-CI",)),
        ):
            with self.subTest(entries=entries, found=found):
                document = self.merge(int(bool(blocked)), **{RUNS: listed(runs(*entries)), STATUSES: listed(statuses(*found))})
                self.assert_codes(document, blocked, (), approvals)
        self.assertEqual(document["checks"]["required"], [{"name": "test", "states": []}])

    def test_designated_app(self):
        """AC-05、AC-25: GitHub が提供元を指定していれば、別のアプリの同じ名前の報告を数えない。ステータスでは確かめられない。"""
        rules = {RULES: listed([pull_request_rule(), checks_rule("test", app=77)])}
        for entries, found, blocked, unresolved, approvals in (
            ((("test", "success", 77),), (), (), (), ()), ((("test", "success", 78),), (), ("CHECK-MISSING",), (), ()),
            ((), (("test", "success"),), (), ("CHECKS-UNRESOLVED",), ()), ((("test", "success", None),), (), (), ("CHECKS-UNRESOLVED",), ()),
            ((("test", "success", 77), ("test", "failure", 78)), (), (), (), ("OPTIONAL-CHECKS",)),
        ):
            with self.subTest(entries=entries, found=found):
                code = 1 if blocked else 3 if unresolved else 0
                document = self.merge(code, **rules, **{RUNS: listed(runs(*entries)), STATUSES: listed(statuses(*found))})
                self.assert_codes(document, blocked, unresolved, approvals)

    def test_pages(self):
        """AC-25: チェックとステータスを最後のページまで読む。途中で失敗したら、報告がないとはしない。"""
        first = {RUNS: listed(runs(*((f"x{index}", "success", 1) for index in range(3)), total=4), more=True),
                 STATUSES: listed(statuses(("a", "success"), total=2), more=True), statuses_endpoint(PR_HEAD, 2): listed(statuses(("b", "error"), total=2))}
        document = self.merge(0, **first, **{checks_endpoint(PR_HEAD, 2): listed(runs(("test", "success", 1), total=4))})
        self.assert_codes(document, (), (), ("OPTIONAL-CHECKS",))
        document = self.merge(3, **first, **{checks_endpoint(PR_HEAD, 2): message(502)})
        self.assert_codes(document, (), ("CHECKS-UNRESOLVED",), ("OPTIONAL-CHECKS",))
        self.assertIn("2ページ目", document["unresolved"][0]["message"])


    def test_total_counts(self):
        """AC-25、規範 §2: 読めた件数が、応答の `total_count` と違えば、最後まで読めなかったものとする。"""
        for changes, part in (({RUNS: listed(runs(("test", "success", 1), total=2))}, "チェックの一覧"),
                              ({STATUSES: listed(statuses(total=1))}, "ステータスの一覧"),
                              ({STATUSES: listed({"statuses": []})}, "ステータスの一覧")):
            document = self.merge(3, **changes)
            self.assert_codes(document, (), ("CHECKS-UNRESOLVED",))
            self.assertIn(part, document["unresolved"][0]["message"])

    def test_unstable(self):
        """規範 §4: GitHub が `unstable` と示すのに、当たるチェックが見つからなければ、`ready` でも人の承認が要る。"""
        unstable = {PULL: pull(mergeable_state="unstable")}
        self.assert_codes(self.merge(0, **unstable), (), (), ("GITHUB-UNSTABLE",))
        document = self.merge(0, **unstable, **{RUNS: listed(runs(("test", "success", 1), ("x", "failure", 1)))})
        self.assert_codes(document, (), (), ("OPTIONAL-CHECKS",))


class ReviewsTests(MergeCase):
    NEEDS_ONE = POLICY + "merge.requiredApprovals = 1\n"

    def test_reviews(self):
        """AC-10、AC-11: 権限のない人の承認、前のコミットへの承認、取り消された承認、後のコメントと変更の要求。"""
        for reviews, blocked in (
            ([review("writer")], ()), ([review("reader")], ("APPROVALS",)), ([review("writer", commit=OLD_HEAD)], ("APPROVALS",)),
            ([review("writer", "DISMISSED")], ("APPROVALS",)), ([review("author")], ("APPROVALS",)), ([review(None)], ("APPROVALS",)),
            ([review("writer"), review("writer", "COMMENTED")], ()),
            ([review("writer"), review("writer", "CHANGES_REQUESTED")], ("APPROVALS", "CHANGES-REQUESTED")),
            ([review("writer"), review("reader", "CHANGES_REQUESTED")], ()),
        ):
            with self.subTest(reviews=reviews):
                document = self.merge(int(bool(blocked)), self.NEEDS_ONE, **{REVIEWS: listed(reviews)})
                self.assert_codes(document, blocked)
                self.assertEqual(document["reviews"]["requiredApprovals"], 1)

    def test_unread_permissions_and_pages(self):
        """AC-25: 権限かレビューを読めない場合。後のページのレビューが、前の承認を取り消すことがある。"""
        unread = {permission("ghost%5Bbot%5D"): message(403)}
        document = self.merge(3, self.NEEDS_ONE, **unread, **{REVIEWS: listed([review("ghost[bot]")])})
        self.assert_codes(document, (), ("REVIEWS-UNRESOLVED",))
        first = {REVIEWS: listed([review("writer")], more=True)}
        document = self.merge(1, self.NEEDS_ONE, **first, **{listing_of("reviews", 2): listed([review("writer", "CHANGES_REQUESTED")])})
        self.assert_codes(document, ("APPROVALS", "CHANGES-REQUESTED"))
        document = self.merge(3, self.NEEDS_ONE, **first, **{listing_of("reviews", 2): message(500)})
        self.assert_codes(document, (), ("REVIEWS-UNRESOLVED",))
        self.assertEqual(document["reviews"], {"requiredApprovals": 1, "validApprovals": None, "comments": None})

    def test_comments(self):
        """AC-12、規範 §5: 会話のコメントだけの PR、本文のある承認、読み取りの間に増えたコメント。本文は示さない。"""
        for changes, total in (
            ({PULL: pull(comments=1)}, 1), ({REVIEWS: listed([review("writer", body=SECRET)])}, 1), ({PULL: then(pull(), pull(comments=1))}, 1),
            ({PULL: then(pull(comments=2, review_comments=1), pull(comments=1, review_comments=3)),
              REVIEWS: listed([review("reader", "COMMENTED", body=SECRET), review("reader", "COMMENTED")])}, 6),
        ):
            with self.subTest(total=total, changes=list(changes)):
                document = self.merge(0, **changes)
                self.assert_codes(document, (), (), ("REVIEW-COMMENTS",))
                self.assertEqual(document["reviews"]["comments"], total)
                self.assertIn(f"{total}件", document["notices"][0])


class ContentTests(MergeCase):
    def test_methods(self):
        """AC-13〜AC-16: マージコミット、`rebaseable`、GitHub が許す方法。"""
        for changes, available, recommended, blocked, approvals in (
            ({COMMITS: listed(commits(parents=2))}, ["merge"], "merge", (), ()), ({PULL: pull(rebaseable=False)}, ["merge"], "merge", (), ()),
            ({RULES: listed([pull_request_rule(), checks_rule("test"), rule("required_linear_history")])}, ["rebase"], "rebase", (), ()),
            ({COMMITS: listed(commits(parents=2)), REPOSITORY: http(200, repository_body(allow_merge_commit=False))}, [], None, ("METHOD-NONE",), ()),
        ):
            with self.subTest(changes=list(changes)):
                document = self.merge(int(bool(blocked)), **changes)
                self.assert_codes(document, blocked, (), approvals)
                self.assertEqual(document["methods"], {"available": available, "recommended": recommended})
        undecided = self.merge(0, POLICY.replace('merge.defaultMethod = "rebase"\n', ""))
        self.assert_codes(undecided, (), (), ("METHOD-UNDECIDED",))
        body = repository_body(allow_merge_commit=None, allow_squash_merge=None, allow_rebase_merge=None)
        self.assert_codes(self.merge(3, **{REPOSITORY: http(200, body)}), (), ("METHOD-UNRESOLVED",) * 3)

    def test_linear_history_with_a_merge_commit(self):
        """AC-13〜AC-16: 線形履歴と PR の履歴で、それぞれ別の方法を除外する。"""
        rules = [pull_request_rule(), checks_rule("test"), rule("required_linear_history")]
        document = self.merge(1, **{RULES: listed(rules), COMMITS: listed(commits(parents=2))})
        self.assert_codes(document, blocked=("METHOD-NONE",))
        self.assertEqual(document["methods"], {"available": [], "recommended": None})
        reason = document["blocked"][0]["message"]
        self.assertRegex(reason, r"merge: 除外（[^）]*ルールセット[^）]*線形履歴")
        for method in ("squash", "rebase"):
            self.assertRegex(reason, rf"{method}: 除外（[^）]*マージコミット")

    def test_commits_on_several_pages(self):
        """AC-13、AC-17、AC-25: 2ページ目のマージコミットとキーワードを見つける。件数が違えば、打ち切られたものとする。"""
        changes = {PULL: pull(commits=101), COMMITS: listed(commits(100), more=True),
                   listing_of("commits", 2): listed(commits(1, parents=2, text="fixes #8"))}
        document = self.merge(0, **changes)
        self.assert_codes(document, (), (), ("CLOSES",))
        self.assertEqual((document["methods"]["available"], document["closes"]), (["merge"], ["owner/repo#8"]))
        self.assert_codes(self.merge(3, **{**changes, listing_of("commits", 2): message(500)}), (), ("COMMITS-UNRESOLVED",))

    def test_truncated_lists(self):
        """AC-25、規範 §2: GitHub が250件で打ち切ったコミットの一覧と、件数の違うファイルの一覧。"""
        pages = {listing_of("commits", number): listed(commits(100 if number < 3 else 50), more=number < 3) for number in (1, 2, 3)}
        document = self.merge(3, **pages, **{PULL: pull(commits=251, changed_files=3001)})
        self.assert_codes(document, (), ("COMMITS-UNRESOLVED", "FILES-UNRESOLVED"))
        self.assertIsNone(document["methods"]["available"])
        self.assertIn("250件が、PR の示す251件", document["unresolved"][0]["message"])

    def test_closing_issues(self):
        """AC-17: 題名、本文、コミットメッセージ。方針の `closeIssue` による扱い。"""
        changes = {PULL: pull(title=f"{SECRET} Fix #3", body="Closes : other/repo#4\nresolves [#5](https://github.com/a/b/pull/5) and #7"),
                   COMMITS: listed(commits(text="closes GH-6"))}
        closes = ["a/b#5", "other/repo#4", "owner/repo#3", "owner/repo#5", "owner/repo#6", "owner/repo#7"]
        for value, code, blocked, approvals in (("ask", 0, (), ("CLOSES",)), ("deny", 1, ("CLOSES-DENIED",), ()), ("auto", 0, (), ())):
            document = self.merge(code, POLICY + f'automation.closeIssue = "{value}"\n', **changes)
            self.assert_codes(document, blocked, (), approvals)
            self.assertEqual(document["closes"], closes)

    def test_sensitive_files(self):
        """AC-18: 2ページ目のファイル、変える前の名前、検証コマンドの引数。"""
        document = self.merge(0, **{PULL: pull(changed_files=3), FILES: listed(files("a", "check.sh"), more=True),
                                    listing_of("files", 2): listed(files("moved.yml", previous=".github/workflows/ci.yml"))})
        self.assert_codes(document, (), (), ("SENSITIVE-FILES",))
        self.assertEqual(document["sensitiveFiles"], [".github/workflows/ci.yml", "check.sh"])

    def test_forks(self):
        """AC-19: フォークと、消えたフォークからの PR。"""
        for name in ("someone/repo", None):
            document = self.merge(0, **{PULL: pull(head=source(name))})
            self.assert_codes(document, (), (), ("FORK",))
            self.assertTrue(document["pullRequest"]["fork"])


class ProtectionTests(MergeCase):
    def test_unavailable_protection(self):
        """AC-20: 無料の契約の非公開リポジトリでは、`ready` でも人の承認が要る。"""
        document = self.merge(0, **{RULES: message(403, UPGRADE), CLASSIC: message(403, UPGRADE)})
        self.assert_codes(document, (), (), ("PROTECTION",))

    def test_classic_unavailable_with_active_rules(self):
        expected = self.merge(0)  # Branch not protected
        endpoints = self.endpoints()
        self.assertEqual(self.merge(0, **{CLASSIC: message(403, UPGRADE)}), expected)
        self.assertEqual(self.endpoints(), endpoints)

    @staticmethod
    def protection_reason(document: dict) -> str:
        return next(reason["message"] for reason in document["unresolved"] if reason["code"] == "PROTECTION-UNRESOLVED")

    def test_classic_failure_with_active_rules(self):
        """AC-25、ADR-122: PR 必須を確認できても、従来の保護による追加の制約を否定できない。"""
        for reply, cause in CLASSIC_FAILURES:
            with self.subTest(cause=cause):
                document = self.merge(3, **{CLASSIC: reply})
                self.assert_codes(document, unresolved=("CHECKS-UNRESOLVED", "METHOD-UNRESOLVED",
                                                        "PROTECTION-UNRESOLVED", "REVIEWS-UNRESOLVED"))
                for part in ("ルールセット", "PR 必須", "従来のブランチ保護", cause):
                    self.assertIn(part, self.protection_reason(document))
                self.assertEqual(len(self.endpoints()), 14)
                self.assertEqual(self.endpoints()[-4:], [RULES, CLASSIC, PULL, HEAD])

    def test_classic_denied_with_extra_approval(self):
        """ADR-122、NOTE-023: 追加承認の確認を求めても従来の保護の不足は残る。"""
        rules = [pull_request_rule(require_extra_approval_for_unattributed_changes=True), checks_rule("test")]
        document = self.merge(3, **{CLASSIC: message(403, "Resource not accessible by integration"), RULES: listed(rules)})
        self.assert_codes(document, unresolved=("CHECKS-UNRESOLVED", "METHOD-UNRESOLVED",
                                                "PROTECTION-UNRESOLVED", "REVIEWS-UNRESOLVED"), approvals=("UNHANDLED-RULES",))
        self.assertEqual(set(document), {"schemaVersion", "operation", "status", "repository", "source", "pullRequest",
                                         "approval", "methods", "checks", "reviews", "closes", "sensitiveFiles",
                                         "blocked", "unresolved", "notices", "errors"})
        self.assertEqual(document["methods"], {"available": None, "recommended": None})
        reason = next(item["message"] for item in document["unresolved"] if item["code"] == "METHOD-UNRESOLVED")
        for method in ("merge", "rebase"):
            self.assertRegex(reason, rf"{method}: 許可（[^）]*方針[^）]*リポジトリ[^）]*ルールセット")
        self.assertRegex(reason, r"merge: [^。]*次に確認（[^）]*従来のブランチ保護[^）]*線形履歴")
        approval = document["approval"]["reasons"][0]["message"]
        for part in ("pull_request.require_extra_approval_for_unattributed_changes", "帰属不明の変更があるか", "追加承認を得ているか"):
            self.assertIn(part, approval)
        self.assertEqual(self.endpoints(), [REPOSITORY, HEAD, POLICY_ENDPOINT, PULL, REVIEWS, COMPARE, COMMITS, FILES,
                                            RUNS, STATUSES, RULES, CLASSIC, PULL, HEAD])

    def test_extra_approval_with_another_unhandled_rule(self):
        """AC-22: 無効なら承認不要。有効なら他の未対応の規則も示す。"""
        disabled = pull_request_rule(require_extra_approval_for_unattributed_changes=False)
        self.assert_codes(self.merge(0, **{RULES: listed([disabled, checks_rule("test")])}))
        enabled = pull_request_rule(require_extra_approval_for_unattributed_changes=True)
        document = self.merge(0, **{RULES: listed([enabled, checks_rule("test"), rule("creation")])})
        self.assert_codes(document, approvals=("UNHANDLED-RULES",))
        reason = document["approval"]["reasons"][0]["message"]
        for part in ("`creation`", "pull_request.require_extra_approval_for_unattributed_changes", "帰属不明", "追加承認"):
            self.assertIn(part, reason)

    def test_partial_rules(self):
        document = self.merge(3, **{RULES: listed([pull_request_rule()], more=True), page(RULES, 2): message(502)})
        self.assert_codes(document, unresolved=("CHECKS-UNRESOLVED", "METHOD-UNRESOLVED",
                                                "PROTECTION-UNRESOLVED", "REVIEWS-UNRESOLVED"), approvals=("PROTECTION",))
        for part in ("ルールセット", "PR 必須", "2ページ目", "HTTP 502", "保護なし"):
            self.assertIn(part, self.protection_reason(document))
        self.assertEqual(len(self.endpoints()), 15)
        self.assertEqual(self.endpoints()[-5:], [RULES, page(RULES, 2), CLASSIC, PULL, HEAD])

    def test_null_approval_count(self):
        rule_with_null = pull_request_rule()
        rule_with_null["parameters"]["required_approving_review_count"] = None
        document = self.merge(3, **{RULES: listed([rule_with_null, checks_rule("test")])})
        self.assert_codes(document, unresolved=("PROTECTION-UNRESOLVED", "REVIEWS-UNRESOLVED"))
        for part in ("ルールセット", "一部を取得できない", "required_approving_review_count"):
            self.assertIn(part, self.protection_reason(document))
        self.assertEqual(len(self.endpoints()), 14)

    def test_protection_that_needs_the_admin_permission(self):
        """AC-25: 管理者でなければ、従来の保護は文面の違う404になる。必須のチェックなどを、方針だけで決めない。"""
        for reply in (message(404, "Not Found"), message(403), message(500)):
            document = self.merge(3, **{CLASSIC: reply})
            self.assert_codes(document, (), ("CHECKS-UNRESOLVED", "METHOD-UNRESOLVED", "PROTECTION-UNRESOLVED", "REVIEWS-UNRESOLVED"))
        document = self.merge(3, **{RULES: message(500)})
        self.assertIn("PROTECTION-UNRESOLVED", [reason["code"] for reason in document["unresolved"]])
        self.assertEqual([reason["code"] for reason in document["approval"]["reasons"]], ["PROTECTION"])

    def test_classic_protection_and_unhandled_rules(self):
        """AC-20、AC-22: 従来の保護だけの場合と、扱わない条件。"""
        body = {**classic_body(), **classic_reviews(), **classic_checks("test")}
        self.assert_codes(self.merge(0, **{RULES: listed([]), CLASSIC: http(200, body)}))
        body["required_signatures"] = {"enabled": True}
        body["required_pull_request_reviews"]["require_code_owner_reviews"] = True
        document = self.merge(0, **{CLASSIC: http(200, body), RULES: listed([
            pull_request_rule(required_review_thread_resolution=True, required_reviewers=[], later={"enabled": True, "x": 1}, off={"enabled": False}), checks_rule("test"), rule("creation")])})
        self.assert_codes(document, (), (), ("UNHANDLED-RULES",))
        self.assertIn("`creation`、`pull_request.later`、`pull_request.required_review_thread_resolution`、`require_code_owner_reviews`、`required_signatures`",
                      document["approval"]["reasons"][0]["message"])


class StageTests(MergeCase):
    def test_errors_before_the_checks(self):
        """AC-27、規範 §1: PR が404なら終了コード4、ほかの失敗は3。方針と対象の誤りは、その終了コードで終わる。"""
        for changes, code, error in (
            ({PULL: not_found()}, 4, "PR-NOT-FOUND"), ({PULL: message(403)}, 3, "GITHUB-UNRESOLVED"), ({PULL: http(200, {})}, 3, "GITHUB-UNRESOLVED"),
            ({PULL: pull(comments=None)}, 3, "GITHUB-UNRESOLVED"),
            ({POLICY_ENDPOINT: not_found()}, 4, "POLICY-NOT-FOUND"), ({REPOSITORY: message(500)}, 3, "GITHUB-UNRESOLVED"),
        ):
            with self.subTest(error=error, code=code):
                document = self.merge(code, **changes)
                self.assertEqual([entry["code"] for entry in document["errors"]], [error])
                self.assertEqual((document["approval"], document["pullRequest"]["head"]), ({"required": None, "reasons": []}, None))
                self.assertEqual(len(document["notices"]), 4)

    def test_argument_errors(self):
        """AC-27: 引数の誤りは、GitHub への要求を行わずに終了コード4で終わる。"""
        for arguments in ((), ("0",), ("#1",), ("1", "2"), ("1", "--draft", "x"), ("1", "--expect-head", "abc")):
            result = self.run_tool("merge-check", *arguments)
            self.assertEqual((result.code, result.stdout), (4, ""), arguments)
            self.assertIn("merge-check <PR の番号>", result.stderr)
        self.assertEqual(self.gh_calls(), [])

    def test_gh_disappears_on_the_way(self):
        for last in (POLICY_ENDPOINT, FILES, CLASSIC):
            routes = merge_routes(**{RUNS: listed(runs(("test", "failure", 1)))})
            routes[last] = {**routes[last], "last": True}
            self.install_gh(routes)
            result = self.run_merge("--format", "json")
            self.assertEqual((result.code, result.codes), (3, [("GH-UNAVAILABLE", None)]))
            self.assertEqual(result.document["blocked"], [])

    def test_unexpected_exception(self):
        """規範 §1: 読み取り、判定、組立てのどこで例外が起きても、条件を満たさないことの終了コード1にせず、3で終わる。"""
        self.install_gh(merge_routes(**{RUNS: listed(runs(("test", "failure", 1)))}))
        options = cli.arguments.Options("merge-check", "owner/repo", None, "json", pull=12)
        for owner, name in ((cli.MergeReader, "state"), (cli, "judge_merge"), (cli.mergerender, "_reasons")):
            with self.subTest(name=name), mock.patch.dict("os.environ", self.environment(), clear=True), \
                    mock.patch.object(owner, name, side_effect=RuntimeError(SECRET)):
                text, status = cli._execute(options)
                self.assertEqual((status, [error["code"] for error in json.loads(text)["errors"]]), ("unresolved", ["INTERNAL"]))
                self.assertNotIn(SECRET, text)


class ProcessTests(MergeCase):
    def test_nothing_is_written(self):
        """AC-01: 作業ツリーに置いた道具を実行しても、ファイル、Git の状態、`__pycache__` が変わらない。要求はすべて GET である。"""
        self.init_repository("https://github.com/owner/repo")
        skill = self.work / "scripts"
        shutil.copytree(SCRIPTS, skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("add", "--", "scripts")
        self.git("commit", "-q", "-m", "one")

        def snapshot() -> dict:
            return {str(path): (path.lstat().st_mode, path.lstat().st_mtime_ns, path.read_bytes() if path.is_file() else b"")
                    for path in [self.work, *sorted(self.work.rglob("*"))]}

        before = snapshot()
        for changes, code in (({}, 0), ({PULL: pull(state="closed")}, 1)):
            self.clear_calls()
            self.install_gh(merge_routes(**changes))
            completed = subprocess.run([sys.executable, str(skill / "github_setup.py"), "merge-check", "12"], cwd=self.work,
                                       env=self.environment(**DEFAULT_PYCACHE), stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=False)
            self.assertEqual((completed.returncode, completed.stderr), (code, b""))
            self.assert_planned_gets()
            self.assertEqual(snapshot(), before)
        self.assertEqual(list(self.work.rglob("__pycache__")), [])

    def test_output_is_deterministic_and_harmless(self):
        """規範 §9: 出力がハッシュの種によらず、制御文字を無害な表記に替え、認証情報と応答の文面を写さない。"""
        bad = "x\x1b[2J\u202e"
        self.install_gh(merge_routes(**{
            RUNS: listed(runs(("test", "failure", 1), ("test", "cancelled", 2), (bad, "failure", 1), ("b", None, 1), ("a", None, 1))),
            FILES: listed(files(f".github/workflows/{bad}")), REVIEWS: listed([review("writer", "CHANGES_REQUESTED", body=SECRET)]),
            PULL: pull(body="fix #2 fix #1 fix z/y#3", head=source(None)), CLASSIC: message(404),
            RULES: listed([pull_request_rule(), checks_rule("test"), rule("creation"), rule("update"), rule(bad)])}))
        for output_format in ("json", "text"):
            results = [self.run_merge("--format", output_format, PYTHONHASHSEED=seed, GH_TOKEN="token-value") for seed in ("0", "1", "4242")]
            self.assertEqual({result.code for result in results}, {1})
            self.assertEqual(len({result.stdout for result in results}), 1)
            text = results[0].stdout
            self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
            for word in (SECRET, "token-value"):
                self.assertNotIn(word, text + results[0].stderr)
        self.assertIn(".github/workflows/x\\x1b[2J\\u202e", text)


if __name__ == "__main__":
    unittest.main()
