"""必須のチェックの報告の判定の単体試験（REQ-017 AC-09、AC-14、AC-15、規範 02 §3.6）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import compare, reports  # noqa: E402
from bitz_github.compare import Snapshot  # noqa: E402
from bitz_github.protection import CHECKS, FORCE_PUSH, Gap, Protection  # noqa: E402
from bitz_github.reading import Listing  # noqa: E402
from bitz_github.reports import CommitReports, Evidence  # noqa: E402

COMMIT = "0123456789abcdef0123456789abcdef01234567"
KEY = "merge.requiredChecks.reported"
NOTHING = Protection()


def commit(*checks: tuple, statuses: tuple = (), checks_reason: str | None = None,
           statuses_reason: str | None = None) -> CommitReports:
    return CommitReports(Listing(checks, checks_reason), Listing(statuses, statuses_reason))


def judge(names: list[str], *commits: CommitReports, pulls: Listing | None = None, rules: Protection = NOTHING,
          old: Protection = NOTHING) -> compare.Item:
    listed = Listing((COMMIT,) * len(commits)) if pulls is None else pulls
    snapshot = Snapshot(rulesets=rules, classic=old, evidence=Evidence(listed, commits))
    return next(item for item in compare.compare({KEY: names}, snapshot) if item.key == KEY)


def required(*checks: tuple) -> Protection:
    return Protection(present=True, checks=frozenset(checks))


class ReportTests(unittest.TestCase):
    def assert_item(self, item: compare.Item, result: str, actual: object, *parts: str) -> None:
        self.assertEqual((item.result, item.actual), (result, actual), item)
        for part in parts:
            self.assertIn(part, item.reason)
        if not parts:
            self.assertIsNone(item.reason)

    def test_names_without_a_designated_app(self) -> None:
        """AC-09: 指定がなければ、チェックの名前かステータスの名前が等しければ報告とする。必須になっていなくてもよい。"""
        self.assert_item(judge(["b", "a"], commit(("a", 1), statuses=("b",))), "match", ["a", "b"])
        self.assert_item(judge(["a"], commit(("a", None))), "match", ["a"])
        self.assert_item(judge(["a"], commit(("A", 1), ("ab", 1))), "mismatch", [], "a")

    def test_reports_are_collected_over_the_pull_requests(self):
        self.assert_item(judge(["a", "b"], commit(("a", 1)), commit(("b", 1))), "match", ["a", "b"])

    def test_missing_name_is_shown(self):
        """AC-15: 読めない場合に当たらず、報告がない名前があれば不一致とし、その名前を示す。"""
        item = judge(["a", "b", "c"], commit(("b", 1)), commit())
        self.assert_item(item, "mismatch", ["b"], "報告がない: a、c")

    def test_designated_app(self):
        """AC-09: 指定があれば、提供元も等しい報告だけを数える。負の数と省略は、指定がない（読み取りで `None` になる）。"""
        for rules, old in ((required(("a", 5)), NOTHING), (NOTHING, required(("a", 5))),
                           (required(("a", None)), required(("a", 5)))):
            with self.subTest(rules=rules, old=old):
                self.assert_item(judge(["a"], commit(("a", 5)), rules=rules, old=old), "match", ["a"])
                self.assert_item(judge(["a"], commit(("a", 6)), rules=rules, old=old), "mismatch", [], "a")
        self.assert_item(judge(["a"], commit(("a", 6)), rules=required(("a", None), ("b", 5))), "match", ["a"])

    def test_every_designated_app_must_report(self):
        rules, old = required(("a", 5)), required(("a", 6))
        self.assert_item(judge(["a"], commit(("a", 5)), rules=rules, old=old), "mismatch", [], "a")
        self.assert_item(judge(["a"], commit(("a", 5)), commit(("a", 6)), rules=rules, old=old), "match", ["a"])

    def test_report_whose_app_is_unknown(self):
        """AC-14、規範 §3.6 の4: 指定があるのに、名前の等しいステータスだけなら、提供元を確かめられない。"""
        rules = required(("a", 5))
        for found in (commit(statuses=("a",)), commit(("a", None)), commit(("a", 6), statuses=("a",))):
            with self.subTest(found=found):
                self.assert_item(judge(["a"], found, rules=rules), "unresolved", None, "提供元", "a")
        self.assert_item(judge(["a"], commit(("a", 5), statuses=("a",)), rules=rules), "match", ["a"])
        # 報告のない名前がほかにあっても、提供元を確かめられない名前があれば、確認不能とする
        self.assert_item(judge(["a", "b"], commit(statuses=("a",)), rules=rules), "unresolved", None, "b")

    def test_unknown_designation_comes_first(self):
        """AC-14、規範 §3.6 の5: 提供元の指定を確かめられなければ、報告がすべてあっても確認不能とする。"""
        gap = Protection(gaps=(Gap("HTTP 500"),))
        for rules, old in ((gap, NOTHING), (NOTHING, gap), (required(("a", 1)), gap)):
            self.assert_item(judge(["a"], commit(("a", 1)), rules=rules, old=old), "unresolved", None, "提供元の指定", "HTTP 500")
        partial = Protection(gaps=(Gap("x", frozenset((CHECKS,))),))
        self.assert_item(judge(["a"], commit(("a", 1)), rules=partial), "unresolved", None, "x")
        # 必須のチェックに関係しない部分を読めないことは、指定の有無に影響しない
        other = Protection(gaps=(Gap("x", frozenset((FORCE_PUSH,))),))
        self.assert_item(judge(["a"], commit(("a", 1)), rules=other), "match", ["a"])

    def test_no_pull_request(self):
        """AC-14: 調べる PR が0件なら、不一致とせず確認不能とする。"""
        self.assert_item(judge(["a"], pulls=Listing()), "unresolved", None, "PR がない")

    def test_incomplete_lists(self):
        """AC-14: PR、チェック、ステータスのどれかを最後まで読めず、報告がない名前があれば、確認不能とする。"""
        for item, part in (
            (judge(["a"], pulls=Listing(reason="HTTP 500")), "PR の一覧"),
            (judge(["a"], commit(("b", 1)), pulls=Listing((COMMIT,), "形")), "PR の一覧"),
            (judge(["a"], commit(checks_reason="2ページ目")), "チェックの一覧"),
            (judge(["a"], commit(statuses_reason="2ページ目")), "ステータスの一覧"),
            (judge(["a", "b"], commit(("b", 1)), commit(checks_reason="x")), "チェックの一覧"),
        ):
            with self.subTest(part=part):
                self.assert_item(item, "unresolved", None, part, "a")

    def test_incomplete_lists_do_not_hide_found_reports(self):
        """AC-09: 読めた範囲にすべての報告があれば一致とし、一部を読めないことを書く。"""
        item = judge(["a"], commit(("a", 1), checks_reason="2ページ目: HTTP 500"))
        self.assert_item(item, "match", ["a"], "一部を読めない", "HTTP 500")

    def test_expected_names_are_sorted(self):
        policy = {"merge": {"requiredChecks": ["b", "a"]}}
        self.assertEqual(compare.expectations(policy), {"merge.requiredChecks": ["a", "b"], KEY: ["a", "b"]})


class ParsingTests(unittest.TestCase):
    def test_pull_request(self):
        self.assertEqual(reports.parse_pull({"head": {"sha": COMMIT}}), COMMIT)
        for value in ({}, {"head": None}, {"head": {"sha": "main"}}, {"head": {"sha": None}}, 1):
            self.assertIsNone(reports.parse_pull(value))

    def test_check_run(self):
        self.assertEqual(reports.parse_check_run({"name": "a", "app": {"id": 5}}), ("a", 5))
        for app in (None, {}, {"id": "5"}, 3):
            self.assertEqual(reports.parse_check_run({"name": "a", "app": app}), ("a", None))
        for value in ({"name": 1, "app": {"id": 5}}, {}, "a"):
            self.assertIsNone(reports.parse_check_run(value))

    def test_search_can_stop_when_every_name_is_found(self):
        needed = {"a": frozenset((5,)), "b": frozenset()}
        self.assertEqual(reports.unreported(needed, [commit(("a", 6), ("b", 1))]), ["a"])
        self.assertEqual(reports.unreported(needed, [commit(("a", 6), ("b", 1)), commit(("a", 5))]), [])


if __name__ == "__main__":
    unittest.main()
