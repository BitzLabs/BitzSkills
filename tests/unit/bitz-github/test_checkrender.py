"""コマンド `check` の結果の組立てと表示の単体試験（REQ-017 AC-02〜AC-04、AC-08、AC-10〜AC-12、AC-20、規範 02 §1、§4〜§6）。"""

import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import checkrender, compare  # noqa: E402
from bitz_github.checkrender import CheckOutcome, render, status_of_counts  # noqa: E402
from bitz_github.compare import Snapshot  # noqa: E402
from bitz_github.problem import EXIT_CODES, Problem  # noqa: E402
from bitz_github.protection import ALL_ASPECTS, BYPASS, Gap, Protection  # noqa: E402
from bitz_github.reading import Listing, Reading  # noqa: E402
from bitz_github.render import DEFAULT_BRANCH_SOURCE, Source  # noqa: E402

COMMIT = "a" * 40
DRAFT = Source("draft", "draft.toml")
NO_PROTECTION = Protection()
EMPTY = {"schemaVersion": "1.0"}
# 規範 01 §4 の表で「比較」が「する」のキーの順。報告の項目は必須のチェックの直後に置く
KEYS = [
    "branch.allowForcePush", "branch.allowDeletion", "branch.bypassActors", "branch.deleteAfterMerge", "merge.methods",
    "merge.requirePullRequest", "merge.requireUpToDate", "merge.requiredApprovals", "merge.requiredChecks",
    "merge.requiredChecks.reported", "actions.defaultPermissions", "actions.canApprovePullRequests",
    "actions.allowedActions", "security.secretScanning", "security.pushProtection", "security.dependencyAlerts",
    "security.privateVulnerabilityReporting", "files.required", "issue.labels.bug", "issue.labels.enhancement",
    "issue.labels.documentation", "issue.labels.question", "issue.labels.needsTriage", "issue.labels.needsInfo",
    "issue.labels.accepted", "issue.labels.duplicate", "issue.labels.wontfix",
]


def snapshot(values: dict | None = None, **changes: object) -> Snapshot:
    information = {"description": Reading("説明"), "visibility": Reading("public"),
                   "forkPullRequestApproval": Reading("first_time_contributors")}
    parts = {"labels": Listing(), "rulesets": NO_PROTECTION, "classic": NO_PROTECTION, **changes}
    return Snapshot({**information, **(values or {})}, **parts)


def outcome(policy: dict, found: Snapshot | None, source: Source = DRAFT, **changes: object) -> CheckOutcome:
    return CheckOutcome("o/r", source, "main", COMMIT, policy, found, **changes)


def document(policy: dict, found: Snapshot | None, **changes: object) -> dict:
    return json.loads(render(outcome(policy, found, **changes), "json"))


class StatusTests(unittest.TestCase):
    def test_status_and_exit_code(self):
        """AC-11: 不一致か利用不可があれば1、どちらもなく確認不能があれば3、どれもなければ0とする。"""
        for mismatch in (0, 1):
            for unavailable in (0, 2):
                for unresolved in (0, 3):
                    for match in (0, 4):
                        with self.subTest(mismatch=mismatch, unavailable=unavailable, unresolved=unresolved, match=match):
                            status = status_of_counts({"match": match, "mismatch": mismatch, "unavailable": unavailable,
                                                       "unresolved": unresolved, "notApplicable": 1})
                            expected = 1 if mismatch or unavailable else 3 if unresolved else 0
                            self.assertEqual(EXIT_CODES[status], expected)

    def test_errors_decide_the_status(self):
        for code, status in (("POLICY-NOT-FOUND", "invalid"), ("TARGET-UNDECIDED", "invalid"),
                             ("GITHUB-UNRESOLVED", "unresolved"), ("GH-UNAVAILABLE", "unresolved"), ("INTERNAL", "unresolved")):
            found = document({}, None, problems=(Problem(code, None, "理由"),))
            self.assertEqual((found["status"], found["items"]), (status, []))
            self.assertEqual(found["counts"], dict.fromkeys(
                ["match", "mismatch", "unavailable", "unresolved", "notApplicable"], 0))


class DocumentTests(unittest.TestCase):
    def test_keys_and_order(self):
        """規範 §5: キーの並び、値がない場合の `null` と空の配列、末尾の改行。"""
        text = render(outcome(EMPTY, snapshot()), "json")
        self.assertTrue(text.endswith("}\n") and not text.endswith("\n\n"))
        found = json.loads(text)
        self.assertEqual(list(found), ["schemaVersion", "operation", "status", "repository", "source", "checked", "counts",
                                       "items", "unlisted", "unlistedNotes", "information", "errors"])
        self.assertEqual((found["schemaVersion"], found["operation"], found["status"], found["repository"]),
                         ("1.0", "check", "matched", "o/r"))
        self.assertEqual(found["source"], {"kind": "draft", "path": "draft.toml", "branch": None, "commit": None})
        self.assertEqual(found["checked"], {"branch": "main", "commit": COMMIT})
        self.assertEqual((found["unlisted"], found["unlistedNotes"], found["errors"]), ([], [], []))

    def test_every_item_has_one_result(self):
        """AC-02、AC-04: すべての項目に結果が1つずつあり、期待値がなければ、値も理由も `null` の対象外とする。"""
        found = document(EMPTY, snapshot())
        self.assertEqual([item["key"] for item in found["items"]], KEYS)
        for item in found["items"]:
            self.assertEqual(list(item), ["key", "result", "expected", "actual", "reason"])
            self.assertEqual(list(item.values())[1:], ["not-applicable", None, None, None])
        self.assertEqual(found["counts"], {"match": 0, "mismatch": 0, "unavailable": 0, "unresolved": 0,
                                           "notApplicable": len(KEYS)})

    def test_empty_required_checks(self):
        """AC-04、規範 §3: 必須のチェックが空なら期待値がないものとし、報告の項目と合わせて対象外とする。"""
        found = document({**EMPTY, "merge": {"requiredChecks": []}}, snapshot())
        results = {item["key"]: item["result"] for item in found["items"]}
        self.assertEqual((results["merge.requiredChecks"], results["merge.requiredChecks.reported"]),
                         ("not-applicable", "not-applicable"))

    def test_results_continue_after_unresolved_items(self):
        """AC-03、AC-08: 確認不能の項目があっても、残りの項目の結果と、期待値と実際の値を示す。"""
        policy = {**EMPTY, "branch": {"deleteAfterMerge": True}, "actions": {"defaultPermissions": "read"},
                  "security": {"secretScanning": True}}
        found = document(policy, snapshot({
            "branch.deleteAfterMerge": Reading(False), "actions.defaultPermissions": Reading("read"),
            "security.secretScanning": Reading(reason="HTTP 403")}))
        items = {item.pop("key"): item for item in found["items"]}
        self.assertEqual(items["branch.deleteAfterMerge"],
                         {"result": "mismatch", "expected": True, "actual": False, "reason": None})
        self.assertEqual(items["security.secretScanning"],
                         {"result": "unresolved", "expected": True, "actual": None, "reason": "HTTP 403"})
        self.assertEqual(items["actions.defaultPermissions"],
                         {"result": "match", "expected": "read", "actual": "read", "reason": None})
        self.assertEqual(found["status"], "mismatched")
        self.assertEqual(found["counts"], {"match": 1, "mismatch": 1, "unavailable": 0, "unresolved": 1,
                                           "notApplicable": len(KEYS) - 3})

    def test_values_are_ordered(self):
        """規範 §5: 集合の値はコードポイントの順、統合の方法は `merge`、`squash`、`rebase` の順に並べる。"""
        methods = {name: Reading(True) for name in ("merge", "squash", "rebase")}
        policy = {**EMPTY, "merge": {"methods": ["rebase", "merge", "squash"], "requiredChecks": ["b", "あ", "A"]}}
        found = document(policy, snapshot(methods))
        items = {item["key"]: item for item in found["items"]}
        self.assertEqual(items["merge.methods"]["expected"], ["merge", "squash", "rebase"])
        self.assertEqual(items["merge.methods"]["actual"], ["merge", "squash", "rebase"])
        self.assertEqual(items["merge.requiredChecks"]["expected"], ["A", "b", "あ"])


class UnlistedTests(unittest.TestCase):
    """AC-10: 方針にない設定。"""

    RULES = Protection(present=True, names=frozenset(
        ("pull_request", "required_status_checks", "non_fast_forward", "deletion", "required_linear_history", "merge_queue",
         "creation", "workflows")), checks=frozenset((("test", 1), ("extra", None))))
    CLASSIC = Protection(present=True, names=frozenset(
        ("required_pull_request_reviews", "required_status_checks", "allow_force_pushes", "allow_deletions",
         "required_linear_history", "enforce_admins", "required_signatures", "restrictions")),
        checks=frozenset((("extra", 2), ("old", None))))

    def kinds(self, policy: dict, found: Snapshot) -> dict[str, list[str]]:
        listed: dict[str, list[str]] = {}
        entries = document({**EMPTY, **policy}, found)["unlisted"]
        self.assertEqual(entries, sorted(entries, key=lambda entry: (entry["kind"], entry["name"])))
        for entry in entries:
            self.assertEqual(list(entry), ["kind", "name"])
            listed.setdefault(entry["kind"], []).append(entry["name"])
        return listed

    def test_everything_is_listed_without_expectations(self):
        found = snapshot(labels=Listing(("bug", "Bug2", "bug")), rulesets=self.RULES, classic=self.CLASSIC)
        self.assertEqual(self.kinds({}, found), {
            "label": ["Bug2", "bug"], "required-check": ["extra", "old", "test"], "rule": sorted(self.RULES.names),
            "classic-protection": sorted(self.CLASSIC.names)})

    def test_settings_compared_with_the_policy_are_not_listed(self):
        found = snapshot(labels=Listing(("BUG", "other")), rulesets=self.RULES, classic=self.CLASSIC)
        listed = self.kinds({"issue": {"labels": {"bug": "bug"}}, "branch": {"allowForcePush": False, "bypassActors": []},
                             "merge": {"requiredChecks": ["test"], "requiredApprovals": 1}}, found)
        self.assertEqual(listed["label"], ["other"])
        self.assertEqual(listed["required-check"], ["extra", "old"])
        self.assertEqual(listed["rule"], ["creation", "deletion", "merge_queue", "required_linear_history", "workflows"])
        self.assertEqual(listed["classic-protection"],
                         ["allow_deletions", "required_linear_history", "required_signatures", "restrictions"])

    def test_one_expectation_is_enough_for_a_rule(self):
        """規範 §4: 使う種類は、対応する項目のすべてに期待値がない場合だけ示す。"""
        for name, policies in {
            "pull_request": ({"requirePullRequest": True}, {"requiredApprovals": 0}, {"methods": ["merge"]}),
            "required_status_checks": ({"requireUpToDate": True}, {"requiredChecks": ["test"]}),
            "merge_queue": ({"methods": ["merge"]},), "required_linear_history": ({"methods": ["merge"]},),
        }.items():
            for merge in policies:
                with self.subTest(name=name, merge=merge):
                    self.assertNotIn(name, self.kinds({"merge": merge}, snapshot(rulesets=self.RULES))["rule"])

    def test_unlisted_settings_do_not_change_the_status(self):
        found = document(EMPTY, snapshot(labels=Listing(("x",)), rulesets=self.RULES, classic=self.CLASSIC))
        self.assertTrue(found["unlisted"])
        self.assertEqual(found["status"], "matched")

    def test_notes_when_not_everything_was_read(self):
        """規範 §4: 読めないために全部を示せなければ、その理由を示す。迂回できる者だけの不足は、影響しない。"""
        found = snapshot(
            labels=Listing(("a",), "2ページ目: HTTP 500"), rulesets=Protection(gaps=(Gap("ルールの理由"),)),
            classic=Protection(gaps=(Gap("従来の理由"), Gap("従来の理由"), Gap("迂回の理由", frozenset((BYPASS,))))))
        shown = document(EMPTY, found)
        self.assertEqual(shown["unlistedNotes"], ["ラベルの一覧: 2ページ目: HTTP 500", "ルールの理由", "従来の理由"])
        self.assertEqual(shown["status"], "matched")
        self.assertIn(BYPASS, ALL_ASPECTS)


class InformationTests(unittest.TestCase):
    def test_information(self):
        """AC-20: 説明、公開範囲、フォークの承認を、値か確かめられない理由とともに示す。結果には数えない。"""
        found = document(EMPTY, snapshot({"description": Reading(), "visibility": Reading(reason="HTTP 500")}))
        self.assertEqual(found["information"], [
            {"key": "description", "value": None, "reason": None},
            {"key": "visibility", "value": None, "reason": "HTTP 500"},
            {"key": "forkPullRequestApproval", "value": "first_time_contributors", "reason": None}])
        self.assertEqual(found["status"], "matched")


class TextTests(unittest.TestCase):
    POLICY = {**EMPTY, "branch": {"deleteAfterMerge": True, "allowDeletion": False}, "actions": {"defaultPermissions": "read"},
              "security": {"secretScanning": True}}

    def test_order_of_the_text(self):
        """規範 §6: 草案の明示、対象、出所、状態と件数、不一致、利用不可、確認不能、一致、方針にない設定、情報の順。"""
        found = snapshot({"branch.deleteAfterMerge": Reading(False), "actions.defaultPermissions": Reading("read"),
                          "security.secretScanning": Reading(reason="HTTP 403")}, labels=Listing(("x",)),
                         rulesets=Protection(available=False), classic=Protection(available=False))
        text = render(outcome(self.POLICY, found), "text")
        self.assertTrue(text.startswith("草案と比べた"))
        places = [text.index(part) for part in (
            "対象のリポジトリ: o/r", "方針の出所: 草案（draft.toml）", COMMIT, "状態: mismatched",
            "不一致 1、利用不可 1、確認不能 1、一致 1、対象外 23", "[不一致] branch.deleteAfterMerge", "[利用不可] branch.allowDeletion",
            "[確認不能] security.secretScanning", "[一致] actions.defaultPermissions", "方針にない設定", "ラベル: x", "参考の情報",
            "description: \"説明\"")]
        self.assertEqual(places, sorted(places))
        self.assertIn("期待値 true、実際の値 false", text)
        self.assertIn("理由: HTTP 403", text)
        self.assertNotIn("issue.labels.bug", text)  # 対象外は件数だけとする

    def test_nothing_compared_is_said_clearly(self):
        text = render(outcome(EMPTY, snapshot()), "text")
        self.assertIn("比べた項目はない", text)
        self.assertNotIn("比べた項目はない", render(outcome(self.POLICY, snapshot()), "text"))

    def test_default_branch_policy_is_not_called_a_draft(self):
        source = Source("default-branch", DEFAULT_BRANCH_SOURCE.path, "main", COMMIT)
        text = render(outcome(EMPTY, snapshot(), source=source), "text")
        self.assertNotIn("草案", text)
        self.assertEqual(text.count(COMMIT), 1)

    def test_errors(self):
        text = render(CheckOutcome(None, DEFAULT_BRANCH_SOURCE, problems=(Problem("INTERNAL", None, "理由"),)), "text")
        self.assertIn("状態: unresolved", text)
        self.assertIn("INTERNAL: 理由", text)
        self.assertNotIn("件数", text)

    def test_text_from_github_is_made_harmless(self):
        """AC-12: GitHub から得た文字列の制御文字を、無害な表記に替える。JSON の値は変わらない。"""
        bad = "x\x1b[2J\u202e\n偽の行"
        found = snapshot({"description": Reading(bad), "forkPullRequestApproval": Reading(reason="省かれた")},
                         labels=Listing((bad,)), rulesets=Protection(
                             present=True, names=frozenset((bad,)), checks=frozenset(((bad, None),)), bypass=frozenset((bad,))))
        policy = {**EMPTY, "branch": {"bypassActors": []}}
        text = render(outcome(policy, found), "text")
        self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
        self.assertFalse(any(line.startswith("偽の行") for line in text.splitlines()))
        self.assertIn("ラベル: x\\x1b[2J\\u202e\\x0a偽の行", text)
        self.assertIn("forkPullRequestApproval: 確かめられない（省かれた）", text)
        raw = render(outcome(policy, found), "json")
        self.assertNotRegex(raw.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
        self.assertIn(bad, [entry["name"] for entry in json.loads(raw)["unlisted"]])


class TableTests(unittest.TestCase):
    def test_tables_refer_to_real_items(self):
        for table in (checkrender._RULE_ITEMS, checkrender._CLASSIC_ITEMS):
            for keys in table.values():
                self.assertLessEqual(set(keys), set(compare.ITEM_KEYS))


if __name__ == "__main__":
    unittest.main()
