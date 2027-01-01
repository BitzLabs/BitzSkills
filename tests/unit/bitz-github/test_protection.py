"""ルールセットと従来のブランチ保護の合成の単体試験（REQ-017 AC-05、AC-06、AC-16、AC-17、規範 02 §3.2〜§3.5）。

合成する項目ごとに、2つの仕組みの状態と期待値から、規範の表が定める結果を確かめる。
"""

import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import api, checkrender, protection  # noqa: E402
from bitz_github.compare import Snapshot, compare  # noqa: E402
from bitz_github.reading import Listing, Reading, listing, read_page  # noqa: E402

UPGRADE = "Upgrade to GitHub Pro or make this repository public to enable this feature."
REPOSITORY = {"merge": Reading(True), "squash": Reading(True), "rebase": Reading(True)}
ALL_METHODS = ["merge", "squash", "rebase"]


def reply(status: int, body: object) -> api.RawReply:
    return api.RawReply(api.DONE, int(status >= 400), f"HTTP/2.0 {status} X\r\n\r\n{json.dumps(body)}".encode())


def rule(kind: str, identifier: int = 1, **parameters: object) -> dict:
    return {"type": kind, "ruleset_id": identifier, "ruleset_source_type": "Repository", "parameters": parameters}


def pull_request(count: int = 0, **parameters: object) -> dict:
    return rule("pull_request", required_approving_review_count=count, **parameters)


def status_checks(*names: str, strict: bool = False, apps: dict | None = None) -> dict:
    checks = [{"context": name, **({"integration_id": apps[name]} if apps and name in apps else {})} for name in names]
    return rule("required_status_checks", required_status_checks=checks, strict_required_status_checks_policy=strict)


def actor(kind: str, number: object = None) -> dict:
    return {"actor_type": kind, "actor_id": number, "bypass_mode": "always"}


def read_rules(status: int, body: object) -> Listing:
    return listing([read_page(reply(status, body))], protection.parse_rule)


def rulesets(*rules: dict, actors: list | None = None, partial: str | None = None) -> protection.Protection:
    """ルールを読んだルールセットの仕組み。`partial` を渡せば、続きのページを読めなかったものとする。"""
    bypass = {number: protection.ruleset_bypass(reply(200, {"bypass_actors": actors or []}))
              for number in {value["ruleset_id"] for value in rules}}
    return protection.rulesets(Listing(tuple(rules), partial), bypass)


def flags(**changes: bool) -> dict:
    """従来の保護の応答。既定では、管理者にも適用し、強制プッシュと削除を許す（ほかの保護もない）。"""
    values = {"enforce_admins": True, "allow_force_pushes": True, "allow_deletions": True,
              "required_linear_history": False, "required_signatures": False, "required_conversation_resolution": False,
              "lock_branch": False, "block_creations": False, **changes}
    return {name: {"enabled": value} for name, value in values.items()}


def reviews(count: int = 0, **changes: object) -> dict:
    return {"required_pull_request_reviews": {"required_approving_review_count": count,
                                               "require_code_owner_reviews": False, **changes}}


def classic_checks(*names: str, strict: bool = False, apps: dict | None = None) -> dict:
    return {"required_status_checks": {
        "strict": strict, "contexts": list(names),
        "checks": [{"context": name, "app_id": (apps or {}).get(name)} for name in names]}}


def classic(*parts: dict, **changes: bool) -> protection.Protection:
    body = flags(**changes)
    for part in parts:
        body |= part
    return protection.classic(reply(200, body))


NO_RULES = rulesets()
NO_CLASSIC = protection.classic(reply(404, {"message": "Branch not protected"}))
UNAVAILABLE_RULES = protection.rulesets(read_rules(403, {"message": UPGRADE}), {})
UNAVAILABLE_CLASSIC = protection.classic(reply(403, {"message": UPGRADE}))
UNREAD_RULES = protection.rulesets(read_rules(500, {}), {})
UNREAD_CLASSIC = protection.classic(reply(404, {"message": "Not Found"}))

M, X, U, N = "match", "mismatch", "unresolved", "unavailable"

# 項目 -> 場合の並び。1つの場合は、（説明、ルールセット、従来の保護、期待値、結果、実際の値）
CASES = {
    "merge.requirePullRequest": [
        ("ルールセットだけ", rulesets(pull_request()), NO_CLASSIC, True, M, True),
        ("ルールセットだけ、期待は偽", rulesets(pull_request()), NO_CLASSIC, False, X, True),
        ("従来の保護だけ", NO_RULES, classic(reviews()), True, M, True),
        ("両方", rulesets(pull_request()), classic(reviews()), True, M, True),
        ("どちらもない", NO_RULES, NO_CLASSIC, True, X, False),
        ("どちらもない、期待は偽", NO_RULES, NO_CLASSIC, False, M, False),
        ("保護はあるが PR を求めない", rulesets(rule("deletion")), classic(), True, X, False),
        ("従来の保護を読めず、読めた範囲で真", rulesets(pull_request()), UNREAD_CLASSIC, True, M, True),
        ("従来の保護を読めず、読めた範囲で真、期待は偽", rulesets(pull_request()), UNREAD_CLASSIC, False, X, True),
        ("従来の保護を読めず、読めた範囲で偽", NO_RULES, UNREAD_CLASSIC, False, U, None),
        ("従来の保護を読めず、読めた範囲で偽、期待は真", NO_RULES, UNREAD_CLASSIC, True, U, None),
        ("ルールセットを読めず、読めた範囲で真", UNREAD_RULES, classic(reviews()), True, M, True),
        ("ルールセットを読めず、読めた範囲で偽", UNREAD_RULES, NO_CLASSIC, False, U, None),
        ("ルールの続きを読めず、読めたページで真", rulesets(pull_request(), partial="x"), NO_CLASSIC, True, M, True),
        ("ルールの続きを読めず、読めたページで偽", rulesets(rule("deletion"), partial="x"), NO_CLASSIC, False, U, None),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, True, U, None),
    ],
    "merge.requiredApprovals": [
        ("ルールセットだけ", rulesets(pull_request(2)), NO_CLASSIC, 2, M, 2),
        ("従来の保護だけ", NO_RULES, classic(reviews(1)), 1, M, 1),
        ("両方の大きい方（ルールセット）", rulesets(pull_request(2)), classic(reviews(1)), 2, M, 2),
        ("両方の大きい方（従来の保護）", rulesets(pull_request(1)), classic(reviews(3)), 1, X, 3),
        ("組織とリポジトリのルールセットの大きい方", rulesets(pull_request(1), {**pull_request(2), "ruleset_id": 2}),
         NO_CLASSIC, 2, M, 2),
        ("PR が必須でない", rulesets(rule("deletion")), classic(), 0, M, 0),
        ("PR が必須でない、期待は1", NO_RULES, NO_CLASSIC, 1, X, 0),
        ("従来の保護を読めず、期待値を超える", rulesets(pull_request(1)), UNREAD_CLASSIC, 0, X, 1),
        ("従来の保護を読めず、期待値と等しい", rulesets(pull_request(1)), UNREAD_CLASSIC, 1, U, None),
        ("従来の保護を読めず、期待値より小さい", rulesets(pull_request(1)), UNREAD_CLASSIC, 2, U, None),
        ("従来の保護を読めず、0と0", NO_RULES, UNREAD_CLASSIC, 0, U, None),
        ("ルールセットを読めず、期待値を超える", UNREAD_RULES, classic(reviews(2)), 1, X, 2),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, 0, U, None),
    ],
    "merge.requiredChecks": [
        ("ルールセットだけ", rulesets(status_checks("a", "b")), NO_CLASSIC, ["a", "b"], M, ["a", "b"]),
        ("従来の保護だけ", NO_RULES, classic(classic_checks("a")), ["a"], M, ["a"]),
        ("両方の和集合", rulesets(status_checks("b")), classic(classic_checks("a")), ["a", "b"], M, ["a", "b"]),
        ("方針にない名前があっても一致", rulesets(status_checks("z", "a")), NO_CLASSIC, ["a"], M, ["a", "z"]),
        ("足りない", rulesets(status_checks("a")), classic(classic_checks("c")), ["a", "b"], X, ["a", "c"]),
        ("大文字と小文字は区別する", rulesets(status_checks("A")), NO_CLASSIC, ["a"], X, ["A"]),
        ("どちらもない", NO_RULES, NO_CLASSIC, ["a"], X, []),
        ("期待が空", NO_RULES, NO_CLASSIC, [], M, []),
        ("従来の保護を読めず、読めた範囲にすべてある", rulesets(status_checks("a", "b")), UNREAD_CLASSIC, ["a"], M, ["a", "b"]),
        ("従来の保護を読めず、足りない", rulesets(status_checks("a")), UNREAD_CLASSIC, ["a", "b"], U, None),
        ("ルールセットを読めず、読めた範囲にすべてある", UNREAD_RULES, classic(classic_checks("a")), ["a"], M, ["a"]),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, ["a"], U, None),
    ],
    "merge.requireUpToDate": [
        ("ルールセットだけ", rulesets(status_checks("a", strict=True)), NO_CLASSIC, True, M, True),
        ("従来の保護だけ", NO_RULES, classic(classic_checks("a", strict=True)), True, M, True),
        ("片方だけが求める", rulesets(status_checks("a")), classic(classic_checks("b", strict=True)), False, X, True),
        ("どちらも求めない", rulesets(status_checks("a")), classic(classic_checks("b")), False, M, False),
        ("求めるが、必須のチェックがない（従来の保護）", NO_RULES, classic(classic_checks(strict=True)), False, M, False),
        ("必須のチェックがあるのは、求めない側の仕組みだけ", rulesets(status_checks("a")), classic(classic_checks(strict=True)),
         False, M, False),
        ("求めるが、必須のチェックがない（ルールセット）", rulesets(status_checks(strict=True)), NO_CLASSIC, True, X, False),
        ("求めるルールに必須のチェックがなく、別のルールにある", rulesets(status_checks(strict=True), status_checks("a")), NO_CLASSIC,
         True, X, False),
        ("従来の保護を読めず、読めた範囲で真", rulesets(status_checks("a", strict=True)), UNREAD_CLASSIC, True, M, True),
        ("従来の保護を読めず、読めた範囲で真、期待は偽", rulesets(status_checks("a", strict=True)), UNREAD_CLASSIC, False, X, True),
        ("従来の保護を読めず、読めた範囲で偽", rulesets(status_checks("a")), UNREAD_CLASSIC, False, U, None),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, False, U, None),
    ],
    "branch.bypassActors": [
        ("ルールセットだけ", rulesets(rule("deletion"), actors=[actor("RepositoryRole", 5), actor("OrganizationAdmin", 1)]),
         NO_CLASSIC, ["OrganizationAdmin", "RepositoryRole:5"], M, ["OrganizationAdmin", "RepositoryRole:5"]),
        ("迂回できる者がいない", rulesets(rule("deletion")), NO_CLASSIC, [], M, []),
        ("従来の保護で管理者に適用しない", NO_RULES, classic(enforce_admins=False), ["RepositoryRole:5"], M, ["RepositoryRole:5"]),
        ("従来の保護で管理者にも適用する", NO_RULES, classic(), [], M, []),
        ("従来の保護の PR を迂回できる者", NO_RULES,
         classic(reviews(bypass_pull_request_allowances={"users": [{"id": 7}], "teams": [{"id": 8}], "apps": [{"id": 9}]})),
         ["Integration:9", "Team:8", "User:7"], M, ["Integration:9", "Team:8", "User:7"]),
        ("両方の和集合", rulesets(rule("deletion"), actors=[actor("Team", 3)]), classic(enforce_admins=False),
         ["Team:3"], X, ["RepositoryRole:5", "Team:3"]),
        ("足りない", rulesets(rule("deletion"), actors=[actor("Team", 3)]), NO_CLASSIC, ["Team:3", "Team:4"], X, ["Team:3"]),
        ("表記にできない種類", rulesets(rule("deletion"), actors=[actor("EnterpriseTeam", 3)]), NO_CLASSIC, [], X, ["EnterpriseTeam"]),
        ("どちらもない", NO_RULES, NO_CLASSIC, [], X, []),
        ("どちらもない、期待がある", NO_RULES, NO_CLASSIC, ["DeployKey"], X, []),
        ("従来の保護を読めず、方針にない者がいる", rulesets(rule("deletion"), actors=[actor("DeployKey")]), UNREAD_CLASSIC,
         [], X, ["DeployKey"]),
        ("従来の保護を読めず、方針と等しい", rulesets(rule("deletion"), actors=[actor("DeployKey")]), UNREAD_CLASSIC,
         ["DeployKey"], U, None),
        ("従来の保護を読めず、いない", rulesets(rule("deletion")), UNREAD_CLASSIC, [], U, None),
        ("ルールセットを読めず、従来の保護がない", UNREAD_RULES, NO_CLASSIC, [], U, None),
        ("ルールセットを読めず、方針にない者がいる", UNREAD_RULES, classic(enforce_admins=False), [], X, ["RepositoryRole:5"]),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, [], U, None),
    ],
    "merge.methods": [
        ("制限がない", NO_RULES, NO_CLASSIC, ALL_METHODS, M, ALL_METHODS),
        ("ルールの一覧に含まれる方法だけ", rulesets(pull_request(allowed_merge_methods=["rebase", "merge"])), NO_CLASSIC,
         ["merge", "rebase"], M, ["merge", "rebase"]),
        ("2つのルールの両方に含まれる方法だけ", rulesets(
            pull_request(allowed_merge_methods=["merge", "squash"]), pull_request(allowed_merge_methods=["squash", "rebase"])),
         NO_CLASSIC, ["squash"], M, ["squash"]),
        ("直線の履歴（ルール）", rulesets(rule("required_linear_history")), NO_CLASSIC, ["squash", "rebase"], M, ["squash", "rebase"]),
        ("直線の履歴（従来の保護）", NO_RULES, classic(required_linear_history=True), ["merge"], X, ["squash", "rebase"]),
        ("マージキュー", rulesets(rule("merge_queue", merge_method="SQUASH")), NO_CLASSIC, ["squash"], M, ["squash"]),
        ("どの方法も許されない", rulesets(rule("merge_queue", merge_method="MERGE")), classic(required_linear_history=True),
         ["merge"], X, []),
        ("両方が利用不可なら、リポジトリの設定だけで決まる", UNAVAILABLE_RULES, UNAVAILABLE_CLASSIC, ALL_METHODS, M, ALL_METHODS),
        ("従来の保護を読めず、許されない方法が期待値にある", rulesets(rule("required_linear_history")), UNREAD_CLASSIC,
         ["merge", "squash"], X, ["squash", "rebase"]),
        ("従来の保護を読めず、許されない方法が期待値にない", rulesets(rule("required_linear_history")), UNREAD_CLASSIC,
         ["squash", "rebase"], U, None),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, ALL_METHODS, U, None),
    ],
}
# 強制プッシュと削除は、ルールと従来の保護の項目の名前だけが違う
for _key, _rule_name, _flag in (("branch.allowForcePush", "non_fast_forward", "allow_force_pushes"),
                                ("branch.allowDeletion", "deletion", "allow_deletions")):
    CASES[_key] = [
        ("ルールセットだけ", rulesets(rule(_rule_name)), NO_CLASSIC, False, M, False),
        ("従来の保護だけ", NO_RULES, classic(**{_flag: False}), False, M, False),
        ("両方", rulesets(rule(_rule_name)), classic(**{_flag: False}), True, X, False),
        ("保護はあるが、どちらも許す", rulesets(rule("creation")), classic(), True, M, True),
        ("どちらもない", NO_RULES, NO_CLASSIC, True, M, True),
        ("どちらもない、期待は偽", NO_RULES, NO_CLASSIC, False, X, True),
        ("従来の保護を読めず、読めた範囲で偽", rulesets(rule(_rule_name)), UNREAD_CLASSIC, False, M, False),
        ("従来の保護を読めず、読めた範囲で偽、期待は真", rulesets(rule(_rule_name)), UNREAD_CLASSIC, True, X, False),
        ("従来の保護を読めず、読めた範囲で真", NO_RULES, UNREAD_CLASSIC, True, U, None),
        ("ルールセットを読めず、読めた範囲で偽", UNREAD_RULES, classic(**{_flag: False}), False, M, False),
        ("ルールセットを読めず、読めた範囲で真", UNREAD_RULES, classic(), True, U, None),
        ("両方を読めない", UNREAD_RULES, UNREAD_CLASSIC, False, U, None),
    ]
BRANCH_KEYS = tuple(key for key in CASES if key != "merge.methods")


def judge(key: str, expected: object, rules: protection.Protection, old: protection.Protection, **values: Reading):
    snapshot = Snapshot(values={**REPOSITORY, **values}, rulesets=rules, classic=old)
    return next(item for item in compare({key: expected}, snapshot) if item.key == key)


class CompositionTests(unittest.TestCase):
    def test_every_composed_item(self):
        """AC-05、AC-16、AC-17: 規範 §3.3 の2つの表のとおりに、結果と実際の値が決まる。"""
        self.assertEqual(len(CASES), 8)
        for key, cases in CASES.items():
            for name, rules, old, expected, result, actual in cases:
                with self.subTest(key=key, case=name):
                    item = judge(key, expected, rules, old)
                    self.assertEqual((item.result, item.actual, item.expected), (result, actual, expected))
                    partly_unread = bool(rules.gaps or old.gaps)
                    if result == U:
                        self.assertTrue(item.reason)
                    elif partly_unread:
                        self.assertIn("一部を読めない", item.reason)
                    elif result == M:
                        self.assertIsNone(item.reason)

    def test_unavailable_on_both_sides(self):
        """AC-06: ルールセットと従来の保護の両方が利用不可なら、統合の方法のほかの項目を、期待値によらず利用不可とする。"""
        for key in BRANCH_KEYS:
            for expected in {str(case[3]): case[3] for case in CASES[key]}.values():
                with self.subTest(key=key, expected=expected):
                    item = judge(key, expected, UNAVAILABLE_RULES, UNAVAILABLE_CLASSIC)
                    self.assertEqual((item.result, item.actual), (N, None))
                    self.assertIn("契約か種類", item.reason)

    def test_unavailable_on_one_side_means_no_restriction_there(self):
        """規範 §3.2: 利用不可の仕組みは、制限も保護もないものとして合成する。設定がない場合と同じ結果になる。"""
        for key, cases in CASES.items():
            for name, rules, old, expected, result, actual in cases:
                with self.subTest(key=key, case=name):
                    if rules is NO_RULES:
                        item = judge(key, expected, UNAVAILABLE_RULES, old)
                    elif old is NO_CLASSIC:
                        item = judge(key, expected, rules, UNAVAILABLE_CLASSIC)
                    else:
                        continue
                    self.assertEqual((item.result, item.actual), (result, actual))

    def test_unavailable_and_unread_is_unresolved(self):
        """AC-06、AC-16: 片方が利用不可でも、もう片方を読めなければ、利用不可とはしない。"""
        expected = {"branch.allowForcePush": False, "branch.allowDeletion": False, "branch.bypassActors": [],
                    "merge.requirePullRequest": True, "merge.requireUpToDate": True, "merge.requiredApprovals": 1,
                    "merge.requiredChecks": ["a"]}
        self.assertEqual(set(expected), set(BRANCH_KEYS))
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertEqual(judge(key, value, UNAVAILABLE_RULES, UNREAD_CLASSIC).result, U)
                self.assertEqual(judge(key, value, UNREAD_RULES, UNAVAILABLE_CLASSIC).result, U)

    def test_no_protection_explains_the_missing_bypass_actors(self):
        """規範 §3.4: ルールも保護もなければ、期待値によらず不一致とし、その理由を示す。"""
        self.assertIn("保護がない", judge("branch.bypassActors", [], NO_RULES, NO_CLASSIC).reason)

    def test_missing_required_checks_are_named(self):
        item = judge("merge.requiredChecks", ["b", "a", "c"], rulesets(status_checks("a")), NO_CLASSIC)
        self.assertIn("b、c", item.reason)


class RepositoryMethodTests(unittest.TestCase):
    """AC-17: リポジトリの設定による統合の方法。"""

    def test_repository_settings_limit_the_methods(self):
        off = {"squash": Reading(False)}
        self.assertEqual(judge("merge.methods", ["merge", "rebase"], NO_RULES, NO_CLASSIC, **off).result, M)
        item = judge("merge.methods", ALL_METHODS, UNAVAILABLE_RULES, UNAVAILABLE_CLASSIC, **off)
        self.assertEqual((item.result, item.actual), (X, ["merge", "rebase"]))
        item = judge("merge.methods", ["rebase"], rulesets(rule("required_linear_history")), NO_CLASSIC, **off)
        self.assertEqual((item.result, item.actual), (M, ["rebase"]))

    def test_unread_repository_settings(self):
        """規範 §3.3: リポジトリの設定を読めなければ、3つの方法から始める。"""
        unread = {name: Reading(reason="省かれた") for name in ALL_METHODS}
        self.assertEqual(judge("merge.methods", ALL_METHODS, NO_RULES, NO_CLASSIC, **unread).result, U)
        item = judge("merge.methods", ["merge"], rulesets(rule("required_linear_history")), NO_CLASSIC, **unread)
        self.assertEqual((item.result, item.actual), (X, ["squash", "rebase"]))
        self.assertIn("省かれた", item.reason)


class ReadingTests(unittest.TestCase):
    """AC-05、AC-16: 応答の形が違う部分は、影響する項目だけを読めないものとする。"""

    def assert_unread(self, key: str, expected: object, rules: protection.Protection, old: protection.Protection) -> None:
        item = judge(key, expected, rules, old)
        self.assertEqual((item.result, item.actual), (U, None), key)

    def test_rule_without_a_needed_value(self):
        broken = rulesets(rule("pull_request"))
        self.assert_unread("merge.requiredApprovals", 0, broken, NO_CLASSIC)
        self.assertEqual(judge("merge.requirePullRequest", True, broken, NO_CLASSIC).result, M)
        self.assertEqual(judge("branch.allowDeletion", True, broken, NO_CLASSIC).result, M)
        no_strict = rulesets(rule("required_status_checks", required_status_checks=[{"context": "a"}]))
        self.assert_unread("merge.requireUpToDate", False, no_strict, NO_CLASSIC)
        self.assertEqual(judge("merge.requiredChecks", ["a"], no_strict, NO_CLASSIC).result, M)
        for checks in (None, "a", [{"context": 1}], [{"context": "b", "integration_id": "x"}]):
            with self.subTest(checks=checks):
                part = rulesets(rule("required_status_checks", required_status_checks=checks,
                                     strict_required_status_checks_policy=False))
                self.assert_unread("merge.requiredChecks", ["a"], part, NO_CLASSIC)
                self.assert_unread("merge.requireUpToDate", False, part, NO_CLASSIC)
        for value in (None, 5, "FAST"):
            with self.subTest(merge_method=value):
                self.assert_unread("merge.methods", ALL_METHODS, rulesets(rule("merge_queue", merge_method=value)), NO_CLASSIC)
        for value in ("merge", [1], ["merge", None]):
            with self.subTest(allowed_merge_methods=value):
                self.assert_unread("merge.methods", ["merge"], rulesets(pull_request(allowed_merge_methods=value)), NO_CLASSIC)

    def test_absent_allowed_methods_do_not_limit(self):
        for changes in ({}, {"allowed_merge_methods": None}):
            self.assertEqual(judge("merge.methods", ALL_METHODS, rulesets(pull_request(**changes)), NO_CLASSIC).result, M)

    def test_rule_of_an_unknown_shape(self):
        rules = protection.rulesets(read_rules(200, [rule("deletion"), {"ruleset_id": 1}, 3]), {})
        self.assertEqual(judge("branch.allowDeletion", False, rules, NO_CLASSIC).result, M)
        self.assert_unread("branch.allowForcePush", True, rules, NO_CLASSIC)

    def test_bypass_actors_of_one_ruleset_are_unread(self):
        """規範 §3.4: どれかの `bypass_actors` を読めなければ、この項目だけでルールセットを読めない仕組みとする。"""
        rules = Listing((rule("deletion", 1), rule("creation", 2)))
        known = protection.ruleset_bypass(reply(200, {"bypass_actors": [actor("Team", 3)]}))
        for unread in (reply(200, {"id": 2}), reply(404, {"message": "Not Found"}), reply(403, {"message": UPGRADE}),
                       reply(200, {"bypass_actors": None}), reply(200, {"bypass_actors": [{"actor_type": "Team"}]}),
                       reply(200, {"bypass_actors": [actor("User", 0)]}), reply(200, {"bypass_actors": [7]}),
                       reply(200, [])):
            with self.subTest(reply=unread):
                part = protection.rulesets(rules, {1: known, 2: protection.ruleset_bypass(unread)})
                self.assert_unread("branch.bypassActors", ["Team:3"], part, NO_CLASSIC)
                self.assertEqual(judge("branch.bypassActors", [], part, NO_CLASSIC).result, X)
                self.assertEqual(judge("branch.allowDeletion", False, part, NO_CLASSIC).reason, None)
        self.assert_unread("branch.bypassActors", ["Team:3"], protection.rulesets(rules, {1: known}), NO_CLASSIC)

    def test_rule_without_the_ruleset_number(self):
        rules = protection.rulesets(Listing(({"type": "deletion"},)), {})
        self.assert_unread("branch.bypassActors", [], rules, NO_CLASSIC)
        self.assertEqual(judge("branch.allowDeletion", False, rules, NO_CLASSIC).result, M)

    def test_ruleset_numbers_are_read_once(self):
        self.assertEqual(protection.ruleset_ids(Listing((rule("a", 9), rule("b", 2), rule("c", 9), {"type": "d"}))), [2, 9])

    def test_actor_notation(self):
        """規範 §3.4: `OrganizationAdmin` と `DeployKey` には番号を付けず、`bypass_mode` によらず数える。"""
        actors = [actor("OrganizationAdmin", 1), {"actor_type": "DeployKey"}, actor("Integration", 15368),
                  {**actor("User", 4), "bypass_mode": "pull_request"}, actor("EnterpriseOwner")]
        item = judge("branch.bypassActors", [], rulesets(rule("deletion"), actors=actors), NO_CLASSIC)
        self.assertEqual(item.actual, ["DeployKey", "EnterpriseOwner", "Integration:15368", "OrganizationAdmin", "User:4"])

    def test_classic_protection_without_a_needed_value(self):
        cases = {
            "branch.allowForcePush": ("allow_force_pushes", True), "branch.allowDeletion": ("allow_deletions", True),
            "branch.bypassActors": ("enforce_admins", []), "merge.methods": ("required_linear_history", ALL_METHODS),
        }
        for key, (name, expected) in cases.items():
            for value in (None, {}, {"enabled": "true"}, True):
                with self.subTest(key=key, value=value):
                    part = classic({name: value})
                    self.assert_unread(key, expected, NO_RULES, part)
                    self.assertEqual(judge("merge.requirePullRequest", False, NO_RULES, part).result, M)

    def test_names_of_classic_protections(self):
        """AC-10、規範 §4: 有効な保護の名前だけを残す。強制プッシュと削除は、禁じている場合を有効とする。"""
        self.assertEqual(classic().names, frozenset(("enforce_admins",)))
        self.assertEqual(classic({"restrictions": {"users": []}}, enforce_admins=False).names, frozenset(("restrictions",)))
        flipped = {name: True for name in ("required_linear_history", "required_signatures", "required_conversation_resolution",
                                           "lock_branch", "block_creations")}
        everything = classic(reviews(), classic_checks("a"), allow_force_pushes=False, allow_deletions=False, **flipped)
        self.assertEqual(everything.names, {*flipped, "enforce_admins", "allow_force_pushes", "allow_deletions",
                                            "required_pull_request_reviews", "required_status_checks"})

    def test_broken_classic_reviews_and_checks(self):
        broken = classic({"required_pull_request_reviews": {"bypass_pull_request_allowances": {"users": [{"id": "x"}]}}})
        self.assertEqual(judge("merge.requirePullRequest", True, NO_RULES, broken).result, M)
        self.assert_unread("merge.requiredApprovals", 0, NO_RULES, broken)
        self.assert_unread("branch.bypassActors", [], NO_RULES, broken)
        checks = classic({"required_status_checks": {"contexts": ["a"]}})
        self.assertEqual(judge("merge.requiredChecks", ["a"], NO_RULES, checks).result, M)
        self.assert_unread("merge.requiredChecks", ["b"], NO_RULES, checks)
        self.assert_unread("merge.requireUpToDate", False, NO_RULES, checks)
        self.assertEqual(judge("merge.requiredChecks", ["b"], NO_RULES, classic(
            {"required_status_checks": {"strict": False, "checks": []}})).result, X)

    def test_unknown_parameters_are_effective(self):
        """規範 04 §8: 有効でないと分かる値のほかは、知らない名前と形の指定も、すべて有効とする。"""
        for value, effective in (
            (True, True), (3, True), (-1, True), (0.5, True), ("x", True), ("false", True), ([1], True), ([None], True), ({"a": 1}, True),
            ({"enabled": True}, True), ({"enabled": None}, True), ({"enabled": 0}, True), ({"a": False}, True),
            (False, False), (None, False), (0, False), (0.0, False), ("", False), ([], False), ({}, False), ({"enabled": False}, False),
            ({"enabled": False, "a": 1}, False),
        ):
            with self.subTest(value=value):
                self.assertEqual(rulesets(pull_request(later=value)).conditions, frozenset(("pull_request.later",) if effective else ()))

    def test_review_conditions_for_the_merge_check(self):
        """規範 04 §8: 別に読む指定は示さない。CODEOWNERS と最後のプッシュの承認を示す。`check` の結果は変えない。"""
        rules = rulesets(pull_request(
            3, allowed_merge_methods=["merge"], dismiss_stale_reviews_on_push=True, dismissal_restriction={"enabled": True},
            require_code_owner_review=True, require_last_push_approval=False), rule("merge_queue", merge_method="MERGE", other=True))
        self.assertEqual(rules.conditions, {"pull_request.require_code_owner_review"})
        old = classic(reviews(require_code_owner_reviews=True, require_last_push_approval=True))
        self.assertEqual(old.conditions, {"require_code_owner_reviews", "require_last_push_approval"})
        self.assertEqual(classic(reviews(require_last_push_approval=False)).conditions, frozenset())
        self.assertEqual(protection.combine([rules, old]).conditions, rules.conditions | old.conditions)
        for broken in (reviews(require_code_owner_reviews=None), reviews(require_last_push_approval="x")):
            part = classic(broken)
            self.assertTrue(part.reasons(protection.CONDITIONS))
            self.assertEqual(part.reasons(protection.PULL_REQUEST, protection.APPROVALS, protection.NAMES), [])
            self.assertEqual(checkrender.unlisted_notes(Snapshot(labels=Listing(), rulesets=NO_RULES, classic=part)), [])

    def test_only_exact_replies_mean_absent_or_unavailable(self):
        """規範 §2: 設定がないことと利用不可は、状態コードと文面が等しい場合だけ認める。"""
        self.assertEqual(NO_CLASSIC, protection.Protection())
        self.assertFalse(UNAVAILABLE_CLASSIC.available)
        self.assertFalse(UNAVAILABLE_RULES.available)
        for status, message in ((404, "Not Found"), (404, "Branch not protected."), (403, "Branch not protected"),
                                (403, UPGRADE.rstrip(".")), (403, UPGRADE + " "), (403, "Must have admin rights."),
                                (404, UPGRADE), (403, None), (402, UPGRADE), (200, "x")):
            with self.subTest(status=status, message=message):
                old = protection.classic(reply(status, {"message": message} if status != 200 else [message]))
                self.assertTrue(old.available)
                self.assertTrue(old.gaps)
                rules = protection.rulesets(read_rules(status, {"message": message}), {})
                self.assertTrue(rules.available)
                self.assertTrue(rules.gaps)
        for raw in (api.RawReply(api.TIMEOUT), api.RawReply(api.DONE, 1), reply(403, "x")):
            self.assertTrue(protection.classic(raw).gaps)


class ProtectionNotesTests(unittest.TestCase):
    def test_failure_causes_are_safe_for_both_sources(self):
        for status, message, cause in (
            (403, "Resource not accessible by integration", "権限不足"),
            (403, "API rate limit exceeded for SECRET.", "レート制限"),
            (403, "You have exceeded a secondary rate limit. SECRET", "レート制限"),
            (403, {"message": "SECRET"}, "権限が足りないか"),
            (403, UPGRADE + "SECRET", "権限が足りないか"),
            (429, "SECRET", "レート制限"),
            (404, "Branch not protected SECRET", "存在を確認できない"),
            (502, "SECRET", "GitHub の側の誤り"),
        ):
            with self.subTest(status=status, message=message):
                raw = reply(status, {"message": message, "extra": "SECRET"})
                rules = protection.rulesets(listing([read_page(raw, protection=True)], protection.parse_rule), {})
                old = protection.classic(raw)
                notes = checkrender.unlisted_notes(Snapshot(labels=Listing(), rulesets=rules, classic=old))
                self.assertEqual(len(notes), 2)
                for note, source in zip(notes, ("ルールセット", "従来のブランチ保護")):
                    self.assertIn(source, note)
                    self.assertIn(f"HTTP {status}", note)
                    self.assertIn(cause, note)
                    self.assertNotIn("SECRET", note)

    def test_unavailable_detail_does_not_clear_the_bypass_gap(self):
        detail = protection.ruleset_bypass(reply(403, {"message": UPGRADE}))
        rules = protection.rulesets(Listing((rule("deletion"),)), {1: detail})
        item = judge("branch.bypassActors", [], rules, NO_CLASSIC)
        self.assertEqual(item.result, U)
        self.assertIn("利用不可", item.reason)
        self.assertIn("削除禁止", item.reason)

    def test_rate_headers(self):
        for header, limited in (("X-RateLimit-Remaining: 0", True), ("retry-after: 60", True),
                                ("X-RateLimit-Remaining: 01", False), ("X-Other: 0", False)):
            raw = api.RawReply(api.DONE, 1, f"HTTP/2 403\r\n{header}\r\nX-Secret: SECRET\r\n\r\n".encode())
            reason = protection.ruleset_bypass(raw).reason
            self.assertEqual("レート制限" in reason, limited)
            self.assertNotIn("SECRET", reason)

    def test_partial_rules_keep_only_confirmed_constraints(self):
        first = read_page(reply(200, [pull_request(2), status_checks("SECRET", strict=True),
                                      rule("deletion"), rule("non_fast_forward"), rule("required_linear_history")]))
        last = read_page(reply(403, {"message": UPGRADE}), protection=True)
        rules = protection.rulesets(listing([first, last], protection.parse_rule), {})
        item = judge("merge.requirePullRequest", True, rules, NO_CLASSIC)
        self.assertEqual(item.result, M)
        for fact in ("2ページ目", "利用不可", "一部を取得できない", "PR 必須", "承認 2件以上", "必須のチェック 1件",
                     "最新化必須", "削除禁止", "強制プッシュ禁止", "統合方法に制限あり", "従来のブランチ保護: 保護なし"):
            self.assertIn(fact, item.reason)
        self.assertNotIn("SECRET", item.reason)

    def test_classic_facts_and_unavailable_are_not_absence(self):
        item = judge("merge.requiredApprovals", 2, UNREAD_RULES, classic(reviews(2)))
        self.assertEqual(item.result, U)
        self.assertIn("従来のブランチ保護: PR 必須、承認 2件以上", item.reason)
        item = judge("merge.requiredApprovals", 0, UNAVAILABLE_RULES, UNREAD_CLASSIC)
        self.assertIn("ルールセット: 利用不可", item.reason)
        self.assertNotIn("保護なし", item.reason)


if __name__ == "__main__":
    unittest.main()
