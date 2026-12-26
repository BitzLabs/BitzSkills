"""統合の前の確認の、チェックとレビューの判定の単体試験（REQ-021 AC-05〜AC-07、AC-10〜AC-12、AC-21、AC-25、規範 04 §4、§5）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import mergechecks  # noqa: E402
from bitz_github.mergechecks import NamedStates, Report, judge_checks  # noqa: E402
from bitz_github.mergereviews import ReviewsResult, deciders, judge_reviews  # noqa: E402
from bitz_github.protection import APPROVALS, CHECKS, FORCE_PUSH, Gap, Protection  # noqa: E402
from bitz_github.pulls import PullRequest, Review  # noqa: E402
from bitz_github.reading import Listing, Reading  # noqa: E402

HEAD, OLD = "a" * 40, "b" * 40
NOTHING = Protection()


def codes(reasons: list) -> list[str]:
    return sorted(reason.code for reason in reasons)


def run(name: str, state: str = "success", app: int | None = 1) -> Report:
    return Report(name, state, app)


def status(name: str, state: str = "success") -> Report:
    return Report(name, state, is_status=True)


class ChecksCase(unittest.TestCase):
    def judge(self, *reports: Report, policy: tuple = ("test",), github: Protection = NOTHING, runs_reason: str | None = None,
              statuses_reason: str | None = None):
        return judge_checks(policy, github, Listing(tuple(report for report in reports if not report.is_status), runs_reason),
                            Listing(tuple(report for report in reports if report.is_status), statuses_reason))

    def assert_checks(self, judged: tuple, blocked: tuple = (), asked: tuple = (), doubted: tuple = ()) -> None:
        found = judged[0]
        self.assertEqual((codes(found.blocked), codes(found.approvals), codes(found.unresolved)),
                         (sorted(blocked), sorted(asked), sorted(doubted)), found)


class RequiredCheckTests(ChecksCase):
    def test_every_state(self):
        """AC-05、AC-07: 終わっていないもの、合格でないもの、`skipped` と `neutral`。ステータスは `success` だけを合格とする。"""
        cases = {"success": ((), ()), "skipped": ((), ("SKIPPED-CHECKS",)), "neutral": ((), ("SKIPPED-CHECKS",)),
                 "pending": (("CHECK-PENDING",), ()),
                 **{state: (("CHECK-FAILED",), ()) for state in ("failure", "cancelled", "timed_out", "action_required", "stale",
                                                                 "startup_failure", "later-value")}}
        for state, (blocked, asked) in cases.items():
            with self.subTest(state=state):
                self.assert_checks(self.judge(run("test", state)), blocked, asked)
        for state, blocked in {"success": (), "pending": ("CHECK-PENDING",), "failure": ("CHECK-FAILED",), "error": ("CHECK-FAILED",),
                               "skipped": ("CHECK-FAILED",), "neutral": ("CHECK-FAILED",)}.items():
            with self.subTest(status=state):
                self.assert_checks(self.judge(status("test", state)), blocked)

    def test_names_and_states_are_shown(self):
        judged = self.judge(run("test", "failure"), run("test", "cancelled"))
        self.assertIn("`test`（cancelled、failure）", judged[0].blocked[0].message)
        self.assertIn("`test`", self.judge()[0].blocked[0].message)

    def test_every_report_of_the_same_name_counts(self):
        """AC-05、規範 §4: 同じ名前の成功と失敗があれば、失敗を見落とさない。チェックとステータスの組でも同じ。"""
        for reports in ((run("test"), run("test", "failure")), (run("test", "failure"), run("test")), (run("test"), status("test", "error"))):
            self.assert_checks(self.judge(*reports), ("CHECK-FAILED",))
        self.assert_checks(self.judge(run("test"), run("test", "pending"), run("test", "skipped"), run("test", "failure")),
                           ("CHECK-FAILED", "CHECK-PENDING"), ("SKIPPED-CHECKS",))
        self.assertEqual(self.judge(run("test"), run("test", "failure"), run("test"))[1].required,
                         (NamedStates("test", ("failure", "success")),))

    def test_required_names_are_the_union(self):
        """規範 §4: 方針と GitHub の必須のチェックの和集合。大文字と小文字は区別する。"""
        github = Protection(checks=frozenset((("lint", None), ("test", None))))
        judged = self.judge(run("test"), run("Lint"), github=github)
        self.assert_checks(judged, ("CHECK-MISSING",))
        self.assertEqual(judged[1].required, (NamedStates("lint", ()), NamedStates("test", ("success",))))
        self.assert_checks(self.judge(run("test"), run("lint"), github=github))

    def test_missing(self):
        self.assert_checks(self.judge(run("other")), ("CHECK-MISSING",))
        self.assert_checks(self.judge(), ("CHECK-MISSING",), ("NO-CI",))


class DesignatedAppTests(ChecksCase):
    """規範 §4: 提供元の指定。"""

    ONE = Protection(checks=frozenset((("test", 5),)))
    TWO = Protection(checks=frozenset((("test", 5), ("test", 6), ("test", None))))

    def test_only_the_designated_app_reports(self):
        self.assert_checks(self.judge(run("test", app=5), github=self.ONE))
        self.assert_checks(self.judge(run("test", app=6), github=self.ONE), ("CHECK-MISSING",))
        # 別のアプリの同じ名前の報告は、必須でないものとして数える
        judged = self.judge(run("test", app=5), run("test", "failure", app=6), github=self.ONE)
        self.assert_checks(judged, (), ("OPTIONAL-CHECKS",))
        self.assertEqual((judged[1].required, judged[1].other), ((NamedStates("test", ("success",)),), (NamedStates("test", ("failure",)),)))
        self.assert_checks(self.judge(run("test", "failure", app=5), run("test", app=6), github=self.ONE), ("CHECK-FAILED",))

    def test_reports_without_an_app(self):
        """AC-25: 名前が等しいステータスか、`app` のないチェックだけなら、提供元を確かめられない。"""
        for reports in ((status("test"),), (run("test", app=None),), (status("test"), run("test", app=6))):
            self.assert_checks(self.judge(*reports, github=self.ONE), (), (), ("CHECKS-UNRESOLVED",))
        self.assert_checks(self.judge(run("test", app=5), status("test", "error"), github=self.ONE), (), ("OPTIONAL-CHECKS",))
        self.assert_checks(self.judge(run("test", app=None)))  # 指定がなければ、提供元を問わない

    def test_every_designation_needs_a_report(self):
        self.assert_checks(self.judge(run("test", app=5), run("test", app=6), github=self.TWO))
        judged = self.judge(run("test", app=5), github=self.TWO)
        self.assert_checks(judged, ("CHECK-MISSING",))
        self.assertIn("提供元 6", judged[0].blocked[0].message)
        self.assert_checks(self.judge(run("test", app=5), run("test", "failure", app=6), github=self.TWO), ("CHECK-FAILED",))


class OptionalCheckTests(ChecksCase):
    def test_classification(self):
        """AC-06、規範 §4: 必須でないもので、終わっていないか合格でないもの。合格（`skipped` を含む）は示さない。"""
        for report, asked in ((run("extra", "failure"), True), (run("extra", "pending"), True), (status("extra", "pending"), True),
                              (status("extra", "error"), True), (run("extra"), False), (run("extra", "skipped"), False),
                              (run("extra", "neutral"), False), (status("extra"), False)):
            with self.subTest(report=report):
                judged = self.judge(run("test"), report)
                self.assert_checks(judged, (), ("OPTIONAL-CHECKS",) if asked else ())
                self.assertEqual(judged[1].other, (NamedStates("extra", (report.state,)),) if asked else ())
                if asked:
                    self.assertIn(f"`extra`（{report.state}）", judged[0].approvals[0].message)

    def test_order(self):
        judged = self.judge(run("test"), run("z", "failure"), run("a", "pending"), run("z", "cancelled"), run("z"))
        self.assertEqual(judged[1].other, (NamedStates("a", ("pending",)), NamedStates("z", ("cancelled", "failure"))))

    def test_no_ci(self):
        """AC-21: 必須のチェックが1つもないか、先頭のコミットにチェックもステータスもない。"""
        self.assert_checks(self.judge(run("x"), policy=()), (), ("NO-CI",))
        self.assert_checks(self.judge(policy=()), (), ("NO-CI", "NO-CI"))
        self.assert_checks(self.judge(status("x"), policy=(), github=Protection(checks=frozenset((("x", None),)))))


class UnreadChecksTests(ChecksCase):
    """AC-25: チェック、ステータス、必須のチェックを読めない場合。"""

    def test_incomplete_lists(self):
        """規範 §4: 報告が見つからなくても、ないとしない。読めた範囲の失敗と、終わっていないものは示す。"""
        for unread in ({"runs_reason": "2ページ目"}, {"statuses_reason": "HTTP 500"}):
            with self.subTest(unread=unread):
                self.assert_checks(self.judge(**unread), (), (), ("CHECKS-UNRESOLVED",))
                self.assert_checks(self.judge(run("test"), **unread), (), (), ("CHECKS-UNRESOLVED",))
                self.assert_checks(self.judge(run("test", "failure"), run("x", "pending"), **unread), ("CHECK-FAILED",),
                                   ("OPTIONAL-CHECKS",), ("CHECKS-UNRESOLVED",))
        both = self.judge(runs_reason="a", statuses_reason="b")
        self.assertEqual([reason.message for reason in both[0].unresolved], ["チェックの一覧: a", "ステータスの一覧: b"])

    def test_unread_protection(self):
        """必須のチェックを方針だけで決めて、確かめられたとしない。"""
        gap = Protection(gaps=(Gap("HTTP 404", frozenset((CHECKS,))),))
        self.assert_checks(self.judge(run("test"), github=gap), (), (), ("CHECKS-UNRESOLVED",))
        self.assert_checks(self.judge(run("x"), policy=(), github=gap), (), (), ("CHECKS-UNRESOLVED",))
        other = Protection(gaps=(Gap("x", frozenset((FORCE_PUSH,))),))
        self.assert_checks(self.judge(run("test"), github=other))


class ParsingTests(unittest.TestCase):
    def test_run(self):
        base = {"name": "a", "status": "completed", "conclusion": "success", "app": {"id": 5}}
        self.assertEqual(mergechecks.parse_run(base), Report("a", "success", 5))
        self.assertEqual(mergechecks.parse_run({**base, "app": None}), Report("a", "success"))
        for state in ("queued", "in_progress", "waiting", "requested", "pending"):
            self.assertEqual(mergechecks.parse_run({**base, "status": state, "conclusion": None}), Report("a", "pending", 5))
        for broken in ({**base, "conclusion": None}, {**base, "name": 1}, {**base, "status": None}, {}, "a"):
            self.assertIsNone(mergechecks.parse_run(broken))

    def test_status(self):
        self.assertEqual(mergechecks.parse_status({"context": "a", "state": "error"}), Report("a", "error", is_status=True))
        for broken in ({"context": "a"}, {"context": 1, "state": "x"}, 1):
            self.assertIsNone(mergechecks.parse_status(broken))


def review(author: str | None, state: str = "APPROVED", commit: str | None = HEAD, body: bool = False) -> Review:
    return Review(author, state, commit, body)


WRITER, READER, UNKNOWN = Reading(True), Reading(False), Reading(reason="HTTP 403")


class ReviewTests(unittest.TestCase):
    def judge(self, *reviews: Review, policy: int = 1, github: Protection = NOTHING, reason: str | None = None, comments: int = 0, talk: int = 0,
              author: str | None = "author", **permissions: Reading):
        pull = PullRequest("open", False, "main", HEAD, "o/r", author, "", "", 1, 1, comments, talk)
        return judge_reviews(pull, policy, github, Listing(reviews, reason), {"w": WRITER, "w2": WRITER, "r": READER, **permissions})

    def assert_reviews(self, judged: tuple, blocked: tuple = (), doubted: tuple = (), valid: object = None) -> None:
        self.assertEqual((codes(judged[0].blocked), codes(judged[0].unresolved)), (sorted(blocked), sorted(doubted)), judged)
        if valid is not None:
            self.assertEqual(judged[1].valid, valid)

    def test_valid_approval(self):
        """AC-10: 書き込める権限のある人の、先頭のコミットへの承認だけを数える。"""
        self.assert_reviews(self.judge(review("w")), valid=1)
        for name, reviews in {
            "権限がない": (review("r"),), "前のコミット": (review("w", commit=OLD),), "コミットが分からない": (review("w", commit=None),),
            "作成者自身": (review("Author"),), "利用者が分からない": (review(None),), "コメントだけ": (review("w", "COMMENTED"),), "なし": (),
        }.items():
            with self.subTest(name=name):
                self.assert_reviews(self.judge(*reviews, author="author", Author=WRITER), ("APPROVALS",), valid=0)
        self.assertIn("0件で、求める1件", self.judge()[0].blocked[0].message)

    def test_last_decision_of_each_person(self):
        """AC-10、AC-11、規範 §5: `COMMENTED` と `PENDING` を除いた最後のレビュー。取り消しは、どちらでもない。"""
        cases = (
            (("APPROVED", "COMMENTED"), (), 1), (("APPROVED", "PENDING"), (), 1), (("CHANGES_REQUESTED", "APPROVED"), (), 1),
            (("APPROVED", "CHANGES_REQUESTED"), ("APPROVALS", "CHANGES-REQUESTED"), 0), (("APPROVED", "DISMISSED"), ("APPROVALS",), 0),
            (("CHANGES_REQUESTED", "DISMISSED"), ("APPROVALS",), 0), (("CHANGES_REQUESTED", "COMMENTED"), ("APPROVALS", "CHANGES-REQUESTED"), 0),
            (("DISMISSED", "APPROVED"), (), 1),
        )
        for states, blocked, valid in cases:
            with self.subTest(states=states):
                self.assert_reviews(self.judge(*(review("w", state) for state in states)), blocked, valid=valid)
        self.assert_reviews(self.judge(review("w"), review("w", commit=OLD)), ("APPROVALS",), valid=0)
        self.assert_reviews(self.judge(review("w"), review("w"), policy=2), ("APPROVALS",), valid=1)
        self.assert_reviews(self.judge(review("w"), review("w2"), policy=2), valid=2)

    def test_required_count_is_the_larger_one(self):
        """AC-10: 方針と GitHub の大きい方。どちらも0なら、承認がなくてもよい。"""
        self.assert_reviews(self.judge(policy=0), valid=0)
        for policy, github in ((0, 1), (1, 0), (1, 1)):
            judged = self.judge(policy=policy, github=Protection(approvals=github))
            self.assert_reviews(judged, ("APPROVALS",))
            self.assertEqual(judged[1].required, 1)
        self.assertEqual(self.judge(policy=2, github=Protection(approvals=1))[1].required, 2)

    def test_changes_requested(self):
        """AC-11: 書き込める権限のある人の要求だけ。前のコミットへの要求も残る。"""
        judged = self.judge(review("w", "CHANGES_REQUESTED", OLD), policy=0)
        self.assert_reviews(judged, ("CHANGES-REQUESTED",))
        self.assertIn("w が", judged[0].blocked[0].message)
        for person in ("r", "author", None):
            self.assert_reviews(self.judge(review(person, "CHANGES_REQUESTED"), policy=0, author="author"))

    def test_unread_permission_matters_only_when_it_changes_the_result(self):
        """AC-25、規範 §5: 権限を読めない人の権限によって、結果が変わる場合だけ、確かめられないとする。"""
        cases = (
            ((review("u"),), 1, (), ("REVIEWS-UNRESOLVED",)), ((review("u"), review("w")), 1, (), ()), ((review("u"),), 0, (), ()),
            ((review("u"),), 2, ("APPROVALS",), ()), ((review("u"), review("w")), 2, (), ("REVIEWS-UNRESOLVED",)),
            ((review("u", commit=OLD),), 1, ("APPROVALS",), ()),
            ((review("u", "CHANGES_REQUESTED"),), 0, (), ("REVIEWS-UNRESOLVED",)),
            ((review("u", "CHANGES_REQUESTED"), review("w", "CHANGES_REQUESTED")), 0, ("CHANGES-REQUESTED",), ()),
        )
        for reviews, policy, blocked, doubted in cases:
            with self.subTest(reviews=reviews, policy=policy):
                self.assert_reviews(self.judge(*reviews, policy=policy, u=UNKNOWN), blocked, doubted)
        self.assert_reviews(self.judge(review("nobody")), (), ("REVIEWS-UNRESOLVED",))  # 読まなかった権限を、あるとしない

    def test_unread_reviews_and_count(self):
        """AC-25: 後のレビューが判断を変えるので、読めた範囲の承認も要求も使わない。"""
        judged = self.judge(review("w"), review("w2", "CHANGES_REQUESTED"), reason="2ページ目", policy=0)
        self.assert_reviews(judged, (), ("REVIEWS-UNRESOLVED",))
        self.assertEqual(judged[1], ReviewsResult(0, None, None))
        gap = Protection(gaps=(Gap("HTTP 404", frozenset((APPROVALS,))),))
        judged = self.judge(review("w"), github=gap)
        self.assert_reviews(judged, (), ("REVIEWS-UNRESOLVED",), 1)
        self.assertIsNone(judged[1].required)
        self.assert_reviews(self.judge(github=gap), ("APPROVALS",), ("REVIEWS-UNRESOLVED",))

    def test_comments_need_an_approval(self):
        """AC-12、規範 §5: コードへのコメント、会話のコメント、`PENDING` のほかの本文のあるレビューの合計。1件以上なら、承認が要る。"""
        for state in ("COMMENTED", "APPROVED", "CHANGES_REQUESTED", "DISMISSED", "LATER_STATE"):
            for body, total in ((True, 1), (False, 0)):
                with self.subTest(state=state, body=body):
                    judged = self.judge(review("r", state, body=body), policy=0)
                    self.assertEqual((judged[1].comments, codes(judged[0].approvals)), (total, ["REVIEW-COMMENTS"] * total))
        written = review("r", "COMMENTED", body=True)
        for reviews, comments, talk, total in (((), 0, 0, 0), ((), 2, 0, 2), ((), 0, 1, 1), ((written, review("w", body=True)), 3, 4, 9),
                                               ((review("r", "PENDING", body=True),), 0, 0, 0), ((review(None, body=True),), 0, 0, 1)):
            judged = self.judge(*reviews, comments=comments, talk=talk, policy=0)
            self.assertEqual(judged[1].comments, total)
            self.assertEqual(codes(judged[0].approvals), ["REVIEW-COMMENTS"] if total else [])
            self.assertIn(f"{total}件" if total else "", "".join(reason.message for reason in judged[0].approvals))
        self.assertEqual(codes(self.judge(written, reason="途中", policy=0)[0].approvals), ["REVIEW-COMMENTS"])

    def test_people_whose_permission_is_read(self):
        """規範 §5: 判断が承認か変更の要求の人だけ、権限を読む。"""
        reviews = (review("z"), review("c", "COMMENTED"), review("d", "DISMISSED"), review("AUTHOR"), review(None), review("a", "CHANGES_REQUESTED"))
        self.assertEqual(deciders(Listing(reviews), "author"), ["a", "z"])
        self.assertEqual(deciders(Listing(reviews, "途中"), "author"), [])
        self.assertEqual(deciders(Listing(reviews), None), ["AUTHOR", "a", "z"])


if __name__ == "__main__":
    unittest.main()
