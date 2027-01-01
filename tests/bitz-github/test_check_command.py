"""コマンド `check` の結合試験（REQ-017 AC-01〜AC-12、AC-14〜AC-20、規範 02）。

偽の `gh` と実際の `git` を使い、実際の GitHub と通信しない。応答の用意は `settings_replies.py` にある。
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import (  # noqa: E402
    COMMIT, DEFAULT_PYCACHE, HEAD, POLICY as POLICY_ENDPOINT, REPOSITORY, SCRIPTS, SECRET, Result, ToolCase, failure, http, not_found,
    IDENTITY, policy_file,
)
from settings_replies import (  # noqa: E402
    ACTIONS, ALERTS, CLASSIC, CLASSIC_FAILURES, FORK, LABELS, POLICY, PULL_1, PULL_2, PULLS, REPORTING, RULES, RULESET,
    UPGRADE, WORKFLOW, check_runs, checks_endpoint, checks_rule, classic_body, classic_checks, classic_reviews,
    default_rules, file_endpoint, labels, listed, message, page, pull_request_rule, pulls, repository_body, rule, ruleset,
    settings_routes, statuses, statuses_endpoint,
)

REPO = ("--repo", "owner/repo")
COMPOSED = ("branch.allowForcePush", "branch.allowDeletion", "branch.bypassActors", "merge.requirePullRequest",
            "merge.requireUpToDate", "merge.requiredApprovals", "merge.requiredChecks")
REPORTED = "merge.requiredChecks.reported"
STATUSES = {0: "matched", 1: "mismatched", 3: "unresolved", 4: "invalid"}


class CheckCase(ToolCase):
    def check(self, *arguments: str, **environment: str) -> Result:
        return self.run_tool("check", "--format", "json", *(arguments or REPO), **environment)

    def run_check(self, code: int, routes: dict[str, dict], *arguments: str) -> dict:
        """`routes` の応答で実行し、終了コードと状態を確かめて、結果を返す。応答の文面が写っていないことも確かめる。"""
        self.clear_calls()
        self.install_gh(routes)
        result = self.check(*arguments)
        detail = f"終了コード {result.code}\n{result.stdout}\n{result.stderr}"
        self.assertEqual(result.code, code, detail)
        self.assertEqual(result.stderr, "", detail)
        self.assertNotIn(SECRET, result.stdout)
        self.assert_planned_gets()
        document = result.document
        self.assertEqual(document["status"], STATUSES[code], detail)
        return document

    @staticmethod
    def items(document: dict) -> dict[str, dict]:
        return {item["key"]: item for item in document["items"]}

    def assert_results(self, document: dict, **expected: str) -> dict[str, dict]:
        """`expected` の項目（`.` は `__` と書く）だけが、期待値のある項目の「一致」と違う結果である。"""
        items = self.items(document)
        wanted = {name.replace("__", "."): result for name, result in expected.items()}
        others = {key: item["result"] for key, item in items.items() if item["result"] not in ("match", "not-applicable")}
        self.assertEqual(others, wanted, document)
        return items


class DefaultBranchTests(CheckCase):
    def test_everything_matches(self):
        """AC-02〜AC-04、AC-11: 期待値のある項目がすべて一致し、終了コード0になる。期待値のない項目は対象外とする。"""
        document = self.run_check(0, settings_routes())
        self.assertEqual(document["counts"], {"match": 20, "mismatch": 0, "unavailable": 0, "unresolved": 0,
                                              "notApplicable": 7})
        self.assertEqual(document["repository"], "owner/repo")
        self.assertEqual(document["source"]["kind"], "default-branch")
        self.assertEqual(document["checked"], {"branch": "main", "commit": COMMIT})
        self.assertEqual((document["unlisted"], document["unlistedNotes"], document["errors"]), ([], [], []))
        items = self.items(document)
        self.assertEqual(items["merge.methods"]["actual"], ["merge", "rebase"])
        self.assertEqual(items[REPORTED]["actual"], ["lint", "test"])
        self.assertEqual(items["issue.labels.wontfix"], {
            "key": "issue.labels.wontfix", "result": "not-applicable", "expected": None, "actual": None, "reason": None})

    def test_no_expectation(self):
        """AC-04、規範 §1: 期待値が1つもなければ一致とし、テキストでは、比べた項目がないことを示す。"""
        routes = settings_routes('schemaVersion = "1.0"\n')
        document = self.run_check(0, routes)
        self.assertEqual({item["result"] for item in document["items"]}, {"not-applicable"})
        self.assertIn("比べた項目はない", self.run_tool("check", *REPO).stdout)
        # 期待値のない項目だけに使う要求は送らない
        self.assertEqual(set(self.endpoints()), {REPOSITORY, HEAD, POLICY_ENDPOINT, RULES, CLASSIC, LABELS, FORK})

    def test_mismatches_show_both_values(self):
        """AC-03、AC-11: 不一致の項目に、期待値と実際の値を示し、終了コード1で終わる。"""
        document = self.run_check(1, settings_routes(**{
            REPOSITORY: http(200, repository_body(delete_branch_on_merge=False)),
            WORKFLOW: http(200, {"default_workflow_permissions": "write", "can_approve_pull_request_reviews": True}),
            ACTIONS: http(200, {"enabled": False}), ALERTS: message(404, "Vulnerability alerts are disabled."),
            REPORTING: http(200, {"enabled": False}), LABELS: listed(labels("bug")), file_endpoint("LICENSE"): not_found()}))
        items = self.assert_results(
            document, branch__deleteAfterMerge="mismatch", actions__defaultPermissions="mismatch",
            actions__canApprovePullRequests="mismatch", actions__allowedActions="mismatch",
            security__dependencyAlerts="mismatch", security__privateVulnerabilityReporting="mismatch",
            files__required="mismatch", issue__labels__needsTriage="mismatch")
        self.assertEqual((items["actions.allowedActions"]["expected"], items["actions.allowedActions"]["actual"]),
                         ("all", "disabled"))
        self.assertEqual(items["files.required"]["actual"], [".github/pull_request_template.md"])
        self.assertIn("LICENSE", items["files.required"]["reason"])

    def test_branch_names_and_paths_are_escaped(self):
        branch = "release/1 #x"
        escaped = "release%2F1%20%23x"
        routes = {name.replace("/branches/main", f"/branches/{escaped}").replace("base=main", f"base={escaped}"): reply
                  for name, reply in settings_routes().items() if name != HEAD}
        routes[REPOSITORY] = http(200, repository_body(default_branch=branch))
        routes[f"{REPOSITORY}/git/ref/heads/release/1%20%23x"] = http(
            200, {"ref": f"refs/heads/{branch}", "object": {"type": "commit", "sha": COMMIT}})
        self.assertEqual(self.run_check(0, routes)["checked"]["branch"], branch)


class ProtectionTests(CheckCase):
    """AC-05、AC-06、AC-16、AC-17: ルールセットと従来のブランチ保護の合成。"""

    CLASSIC_ONLY = {RULES: listed([]), CLASSIC: http(200, {
        **classic_body(), **classic_reviews(), **classic_checks("test", "lint")})}

    def test_classic_protection_only(self):
        """AC-05: ルールセットがなく、従来の保護だけがある。ルールの統合の方法の制限はなくなる。"""
        document = self.run_check(1, settings_routes(**self.CLASSIC_ONLY))
        items = self.assert_results(document, merge__methods="mismatch")
        self.assertEqual(items["merge.methods"]["actual"], ["merge", "squash", "rebase"])
        self.assertEqual({key: items[key]["actual"] for key in COMPOSED}, {
            "branch.allowForcePush": False, "branch.allowDeletion": False, "branch.bypassActors": [],
            "merge.requirePullRequest": True, "merge.requireUpToDate": True, "merge.requiredApprovals": 0,
            "merge.requiredChecks": ["lint", "test"]})

    def test_both_mechanisms(self):
        """AC-05、AC-17: 大きい方の承認の数、名前と迂回できる者の和集合、両方が許す統合の方法を、実際の値とする。"""
        document = self.run_check(1, settings_routes(**{
            RULES: listed([pull_request_rule(1), checks_rule("test", strict=False)]),
            RULESET: ruleset({"actor_id": 9, "actor_type": "Team", "bypass_mode": "pull_request"}),
            CLASSIC: http(200, {**classic_body(enforce_admins=False, force=True, linear=True),
                                **classic_reviews(2, users=[{"id": 7, "login": SECRET}]), **classic_checks("lint")})}))
        items = self.items(document)
        self.assertEqual({key: items[key]["actual"] for key in (*COMPOSED, "merge.methods")}, {
            "branch.allowForcePush": True, "branch.allowDeletion": False,
            "branch.bypassActors": ["RepositoryRole:5", "Team:9", "User:7"], "merge.requirePullRequest": True,
            "merge.requireUpToDate": True, "merge.requiredApprovals": 2, "merge.requiredChecks": ["lint", "test"],
            "merge.methods": ["rebase"]})

    def test_organization_ruleset(self):
        """AC-05: 組織のルールセットも、リポジトリのものと同じく数える。迂回できる者は、ルールに現れた番号ごとに読む。"""
        organization = f"{REPOSITORY}/rulesets/99?includes_parents=true"
        document = self.run_check(1, settings_routes(**{
            RULES: listed([*default_rules()[:2], pull_request_rule(1, identifier=99, source="Organization"),
                           checks_rule("test", "lint", identifier=99, source="Organization")]),
            organization: ruleset({"actor_id": 1, "actor_type": "OrganizationAdmin", "bypass_mode": "always"})}))
        items = self.assert_results(document, merge__requiredApprovals="mismatch", branch__bypassActors="mismatch")
        self.assertEqual(items["merge.requiredApprovals"]["actual"], 1)
        self.assertEqual(items["branch.bypassActors"]["actual"], ["OrganizationAdmin"])
        self.assertIn(organization, self.endpoints())

    def test_no_protection(self):
        document = self.run_check(1, settings_routes(**{RULES: listed([])}))
        items = self.items(document)
        self.assertEqual({key for key in COMPOSED if items[key]["result"] == "mismatch"},
                         set(COMPOSED) - {"merge.requiredApprovals"})
        self.assertIn("保護がない", items["branch.bypassActors"]["reason"])
        self.assertEqual(items[REPORTED]["result"], "match")  # AC-09: 必須になっていなくても、報告があれば一致とする

    def test_unavailable_on_both_sides(self):
        """AC-06、AC-17: 無料の契約の非公開リポジトリでは、保護の項目を利用不可とし、統合の方法はリポジトリの設定だけで決める。"""
        body = repository_body(visibility="private", allow_squash_merge=False, security_and_analysis=None)
        document = self.run_check(1, settings_routes(**{
            REPOSITORY: http(200, body), RULES: message(403, UPGRADE), CLASSIC: message(403, UPGRADE)}))
        items = self.assert_results(
            document, **{key.replace(".", "__"): "unavailable" for key in COMPOSED},
            security__secretScanning="unresolved", security__pushProtection="unresolved")
        self.assertEqual(items["merge.methods"]["actual"], ["merge", "rebase"])
        self.assertEqual(items[REPORTED]["result"], "match")
        self.assertIsNone(items["branch.allowDeletion"]["actual"])
        self.assertTrue(items["branch.allowDeletion"]["reason"])

    def test_unavailable_on_one_side(self):
        expected = self.run_check(0, settings_routes())  # Branch not protected
        endpoints = self.endpoints()
        self.assertEqual(len(endpoints), 17)
        self.assertEqual(self.run_check(0, settings_routes(**{CLASSIC: message(403, UPGRADE)})), expected)
        self.assertEqual(self.endpoints(), endpoints)

    def test_classic_failure_explains_the_partial_match(self):
        """AC-16、ADR-122: PR 必須は一致しても、承認数は確定できない。報告の調査は行わない。"""
        for reply, cause in CLASSIC_FAILURES:
            with self.subTest(cause=cause):
                document = self.run_check(3, settings_routes(**{CLASSIC: reply}))
                items = self.items(document)
                self.assertEqual(items["merge.requirePullRequest"]["result"], "match")
                self.assertEqual(items["merge.requiredApprovals"]["result"], "unresolved")
                notes = " ".join(document["unlistedNotes"])
                for part in ("ルールセット", "PR 必須", "従来のブランチ保護", cause):
                    self.assertIn(part, notes)
                self.assertIn(cause, items["merge.requirePullRequest"]["reason"])
                self.assertIn(cause, items["merge.requiredApprovals"]["reason"])
                self.assertEqual(len(self.endpoints()), 14)
                self.assertEqual(self.endpoints()[-5:-2], [RULES, RULESET, CLASSIC])
                self.assertNotIn(PULLS, self.endpoints())

    def test_similar_messages_are_not_unavailable(self):
        """AC-06、AC-07: 似ているが違う文面の403と、文面の違う404は、利用不可とも、保護がないともしない。"""
        policy = 'schemaVersion = "1.0"\n[branch]\nallowDeletion = true\n[merge]\nrequirePullRequest = false\n'
        for reply in (message(403, UPGRADE.replace("Pro", "Team")), message(403, UPGRADE.lower()), message(403),
                      message(404, "Not Found"), message(404, "Branch not protected!")):
            for changes in ({RULES: reply, CLASSIC: reply}, {RULES: listed([]), CLASSIC: reply}, {RULES: reply}):
                with self.subTest(changes=list(changes), reply=reply["stdout"][-90:]):
                    document = self.run_check(3, settings_routes(policy, **changes))
                    self.assert_results(document, branch__allowDeletion="unresolved", merge__requirePullRequest="unresolved")

    def test_classic_protection_is_unread(self):
        """AC-07、AC-08、AC-16: 従来の保護を読めなくても、読めた範囲で決まる項目だけを一致か不一致とし、残りを続ける。"""
        for reply in (message(404, "Not Found"), message(403), failure(1), http(200, "{"), http(200, []), message(500)):
            with self.subTest(reply=reply["stdout"][:20]):
                document = self.run_check(3, settings_routes(**{CLASSIC: reply}))
                items = self.assert_results(document, merge__requiredApprovals="unresolved", branch__bypassActors="unresolved",
                                            merge__methods="unresolved", merge__requiredChecks__reported="unresolved")
                self.assertIn("一部を読めない", items["merge.requirePullRequest"]["reason"])
                self.assertTrue(document["unlistedNotes"])

    def test_rulesets_are_unread(self):
        """AC-16: ルールセットを読めない場合。承認の数は、従来の保護だけで期待値を超えれば不一致になる。"""
        document = self.run_check(1, settings_routes(**{**self.CLASSIC_ONLY, RULES: message(500), CLASSIC: http(
            200, {**classic_body(force=True), **classic_reviews(1), **classic_checks("test")})}))
        self.assert_results(document, merge__requiredApprovals="mismatch", branch__allowForcePush="unresolved",
                            branch__bypassActors="unresolved", merge__requiredChecks="unresolved", merge__methods="unresolved",
                            merge__requiredChecks__reported="unresolved")

    def test_both_are_unread(self):
        document = self.run_check(3, settings_routes(**{CLASSIC: message(500), RULES: message(500)}))
        self.assert_results(document, **{key.replace(".", "__"): "unresolved" for key in (*COMPOSED, "merge.methods", REPORTED)})

    def test_rules_on_the_second_page(self):
        """規範 §2: ルールの一覧を最後まで読む。応答が示す URL はたどらない。"""
        first, last = default_rules()[:2], default_rules()[2:]
        document = self.run_check(0, settings_routes(**{RULES: listed(first, more=True), page(RULES, 2): listed(last)}))
        self.assert_results(document)
        # 2ページ目を読めなければ、1ページ目のルールで決まる項目だけが決まる
        document = self.run_check(3, settings_routes(**{RULES: listed(first, more=True), page(RULES, 2): message(502)}))
        items = self.assert_results(document, **{key.replace(".", "__"): "unresolved" for key in (
            *(set(COMPOSED) - {"branch.allowDeletion", "branch.allowForcePush"}), "merge.methods", REPORTED)})
        for part in ("ルールセット", "2ページ目", "HTTP 502"):
            self.assertIn(part, items["branch.allowDeletion"]["reason"])
        self.assertEqual(len(self.endpoints()), 15)

    def test_bypass_actors_need_permission(self):
        """AC-07、AC-16、規範 §3.4: `bypass_actors` が省かれたら、迂回できる者だけを確認不能とする。"""
        for reply in (http(200, {"id": 11, "name": "main"}), not_found(), message(403, UPGRADE)):
            document = self.run_check(3, settings_routes(**{RULESET: reply}))
            self.assert_results(document, branch__bypassActors="unresolved")
            self.assertEqual(document["unlistedNotes"], [])

    def test_repository_settings_need_permission(self):
        """AC-07、AC-16: `allow_merge_commit` などと `delete_branch_on_merge` が省かれたら、確認不能とする。"""
        body = repository_body(allow_merge_commit=None, allow_squash_merge=None, allow_rebase_merge=None,
                               delete_branch_on_merge=None, security_and_analysis=None)
        document = self.run_check(3, settings_routes(**{REPOSITORY: http(200, body)}))
        self.assert_results(document, merge__methods="unresolved", branch__deleteAfterMerge="unresolved",
                            security__secretScanning="unresolved", security__pushProtection="unresolved")


class UnresolvedTests(CheckCase):
    """AC-07、AC-08: 合成しない項目を確かめられない場合。"""

    def test_each_failure_leaves_the_other_items(self):
        cases = {
            ACTIONS: ("actions.allowedActions",), WORKFLOW: ("actions.defaultPermissions", "actions.canApprovePullRequests"),
            ALERTS: ("security.dependencyAlerts",), REPORTING: ("security.privateVulnerabilityReporting",),
            LABELS: ("issue.labels.bug", "issue.labels.needsTriage"),
            file_endpoint("LICENSE"): ("files.required",),
        }
        bad = [message(403), failure(1), http(200, "{"), message(403, UPGRADE), http(200, {})]
        for endpoint, keys in cases.items():
            for reply in [*bad, *([not_found()] if endpoint != file_endpoint("LICENSE") else [])]:
                with self.subTest(endpoint=endpoint, reply=reply["stdout"][:20]):
                    document = self.run_check(3, settings_routes(**{endpoint: reply}))
                    self.assert_results(document, **{key.replace(".", "__"): "unresolved" for key in keys})

    def test_labels_on_several_pages(self):
        """AC-07、規範 §3.1: ラベルを最後のページまで読む。途中で失敗したら、読めた範囲にないラベルだけを確認不能とする。"""
        first = {LABELS: listed(labels("Bug", *(f"l{index}" for index in range(99))), more=True),
                 page(LABELS, 2): listed(labels("x"), more=True)}
        document = self.run_check(0, settings_routes(**first, **{page(LABELS, 3): listed(labels("NEEDS-triage"))}))
        self.assertEqual(self.items(document)["issue.labels.needsTriage"]["actual"], "NEEDS-triage")
        self.assertEqual([call for call in self.endpoints() if "/labels" in call],
                         [LABELS, page(LABELS, 2), page(LABELS, 3)])
        document = self.run_check(3, settings_routes(**first, **{page(LABELS, 3): message(500)}))
        items = self.assert_results(document, issue__labels__needsTriage="unresolved")
        self.assertEqual(items["issue.labels.bug"]["result"], "match")
        self.assertIn("3ページ目", items["issue.labels.bug"]["reason"])
        self.assertTrue(document["unlistedNotes"])

    def test_page_limit(self):
        """規範 §2: 50ページを読んでも続きがあれば、最後まで読めなかったものとする。51ページ目は読まない。"""
        routes = settings_routes(**{page(LABELS, number): listed(labels("bug"), more=True) for number in range(1, 51)})
        document = self.run_check(3, routes)
        items = self.assert_results(document, issue__labels__needsTriage="unresolved")
        self.assertIn("50ページ", items["issue.labels.needsTriage"]["reason"])
        self.assertEqual(sum("/labels" in endpoint for endpoint in self.endpoints()), 50)

    def test_missing_and_unread_files(self):
        """規範 §3.1: ないと確かめられたファイルがあれば、ほかを読めなくても不一致とする。"""
        other = file_endpoint(".github/pull_request_template.md")
        document = self.run_check(1, settings_routes(**{file_endpoint("LICENSE"): http(200, []), other: message(500)}))
        item = self.assert_results(document, files__required="mismatch")["files.required"]
        self.assertEqual(item["actual"], [])
        self.assertIn("LICENSE", item["reason"])
        self.assertIn("HTTP 500", item["reason"])

    def test_mismatch_wins_over_unresolved(self):
        """AC-11: 不一致と確認不能が両方あれば、終了コード1とする。"""
        document = self.run_check(1, settings_routes(**{ACTIONS: message(403), REPORTING: http(200, {"enabled": False})}))
        self.assert_results(document, actions__allowedActions="unresolved", security__privateVulnerabilityReporting="mismatch")

    def test_draft_without_the_head_commit(self):
        """AC-08: 草案で先頭のコミットを読めなければ、必須のファイルだけを確認不能とし、残りを続ける。"""
        self.write("draft.toml", POLICY)
        document = self.run_check(3, settings_routes(**{HEAD: message(409)}), *REPO, "--draft", "draft.toml")
        self.assert_results(document, files__required="unresolved")
        self.assertEqual(document["checked"], {"branch": "main", "commit": None})


class ReportedTests(CheckCase):
    """AC-09、AC-14、AC-15: 必須のチェックの報告。"""

    def test_checks_and_statuses_over_pull_requests(self):
        """AC-09: 結論によらず、チェックとステータスのどちらでも報告とする。そろったら、残りの PR を調べない。"""
        routes = settings_routes(**{
            PULLS: listed(pulls(PULL_1, PULL_2, "5" * 40), more=True), checks_endpoint(PULL_1): listed(check_runs("test")),
            checks_endpoint(PULL_2): listed(check_runs()), statuses_endpoint(PULL_2): listed(statuses("lint"))})
        document = self.run_check(0, routes)
        self.assertEqual(self.items(document)[REPORTED]["actual"], ["lint", "test"])
        self.assertFalse([endpoint for endpoint in self.endpoints() if "5" * 40 in endpoint or "pulls" in endpoint and
                          endpoint != PULLS])

    def test_missing_report(self):
        """AC-15: 報告のない名前を示して、不一致とする。"""
        document = self.run_check(1, settings_routes(**{checks_endpoint(PULL_1): listed(check_runs("test"))}))
        item = self.assert_results(document, merge__requiredChecks__reported="mismatch")[REPORTED]
        self.assertEqual((item["expected"], item["actual"]), (["lint", "test"], ["test"]))
        self.assertIn("lint", item["reason"])

    def test_reports_on_the_second_page(self):
        pages = {checks_endpoint(PULL_1): listed(check_runs("test"), more=True),
                 statuses_endpoint(PULL_1): listed(statuses("x"), more=True)}
        document = self.run_check(0, settings_routes(**pages, **{
            checks_endpoint(PULL_1, 2): listed(check_runs()), statuses_endpoint(PULL_1, 2): listed(statuses("lint"))}))
        self.assert_results(document)
        document = self.run_check(3, settings_routes(**pages, **{
            checks_endpoint(PULL_1, 2): message(500), statuses_endpoint(PULL_1, 2): listed(statuses())}))
        item = self.assert_results(document, merge__requiredChecks__reported="unresolved")[REPORTED]
        self.assertIn("2ページ目", item["reason"])

    def test_nothing_to_look_at(self):
        """AC-14: PR が0件か、一覧、チェック、ステータスを読めなければ、確認不能とする。"""
        for changes in ({PULLS: listed([])}, {PULLS: message(403)}, {PULLS: http(200, [{"head": None}])},
                        {checks_endpoint(PULL_1): message(500)},
                        {checks_endpoint(PULL_1): listed(check_runs("test")), statuses_endpoint(PULL_1): message(403)}):
            with self.subTest(changes=list(changes)):
                document = self.run_check(3, settings_routes(**changes))
                self.assert_results(document, merge__requiredChecks__reported="unresolved")

    def test_designated_app(self):
        """AC-09、AC-14、AC-15: 提供元の指定があれば、チェックの提供元も比べる。ステータスでは提供元を確かめられない。"""
        rules = [*default_rules()[:3], checks_rule("test", "lint", app=77)]
        cases = (
            (0, check_runs("test", "lint", app=77), statuses(), None),
            (1, check_runs("test", "lint", app=78), statuses(), "mismatch"),
            (3, check_runs("test", app=77), statuses("lint"), "unresolved"),
        )
        for code, runs, found, result in cases:
            for changes in ({RULES: listed(rules)},
                            {CLASSIC: http(200, {**classic_body(), **classic_reviews(), **classic_checks("test", "lint", app=77)})}):
                with self.subTest(code=code, changes=list(changes)):
                    document = self.run_check(code, settings_routes(**changes, **{
                        checks_endpoint(PULL_1): listed(runs), statuses_endpoint(PULL_1): listed(found)}))
                    self.assert_results(document, **({} if result is None else {"merge__requiredChecks__reported": result}))
        # 負の番号は、指定がないものとする
        document = self.run_check(0, settings_routes(**{RULES: listed([*default_rules()[:3], checks_rule("test", "lint", app=-1)])}))
        self.assert_results(document)


class ReferenceTests(CheckCase):
    """AC-10、AC-20: 方針にない設定と、表示だけの情報。"""

    def test_unlisted_settings(self):
        """AC-10: 項目と分けて示し、終了コードに影響しない。"""
        document = self.run_check(0, settings_routes(**{
            LABELS: listed(labels("bug", "needs-triage", "other")),
            RULES: listed([*default_rules()[:3], checks_rule("test", "lint", "extra"), rule("creation")]),
            CLASSIC: http(200, {**classic_body(), "required_signatures": {"enabled": True}, "restrictions": {"users": []}})}))
        self.assertEqual(document["unlisted"], [
            {"kind": "classic-protection", "name": "required_signatures"}, {"kind": "classic-protection", "name": "restrictions"},
            {"kind": "label", "name": "other"}, {"kind": "required-check", "name": "extra"}, {"kind": "rule", "name": "creation"}])

    def test_information(self):
        """AC-20: 値か、確かめられない理由を示す。項目の結果と終了コードに影響しない。"""
        document = self.run_check(0, settings_routes())
        self.assertEqual(document["information"], [
            {"key": "description", "value": "説明", "reason": None}, {"key": "visibility", "value": "public", "reason": None},
            {"key": "forkPullRequestApproval", "value": "first_time_contributors", "reason": None}])
        body = {**repository_body(visibility=None), "description": None}
        document = self.run_check(0, settings_routes(**{REPOSITORY: http(200, body), FORK: message(404)}))
        found = {entry["key"]: (entry["value"], entry["reason"]) for entry in document["information"]}
        self.assertEqual(found["description"], (None, None))
        self.assertIsNone(found["visibility"][0])
        self.assertTrue(found["visibility"][1])
        self.assertIn("HTTP 404", found["forkPullRequestApproval"][1])


class StageTests(CheckCase):
    """方針と対象の段階で終わる場合と、途中で続けられなくなった場合。"""

    def assert_nothing_compared(self, document: dict, *errors: str) -> None:
        self.assertEqual([error["code"] for error in document["errors"]], list(errors))
        self.assertEqual((document["items"], document["unlisted"], document["information"]), ([], [], []))

    def test_draft(self):
        """規範 §2: 草案では、先頭のコミットをここで読み、草案と比べたことを示す。既定のブランチの方針は読まない。"""
        self.write("draft.toml", POLICY.replace("requiredApprovals = 0", "requiredApprovals = 1"))
        document = self.run_check(1, settings_routes(), *REPO, "--draft", "draft.toml")
        self.assert_results(document, merge__requiredApprovals="mismatch")
        self.assertEqual(document["source"], {"kind": "draft", "path": "draft.toml", "branch": None, "commit": None})
        self.assertEqual(document["checked"], {"branch": "main", "commit": COMMIT})
        self.assertNotIn(POLICY_ENDPOINT, self.endpoints())
        text = self.run_tool("check", *REPO, "--draft", "draft.toml")
        self.assertEqual(text.code, 1)
        self.assertTrue(text.stdout.startswith("草案と比べた"))

    def test_policy_and_target_errors(self):
        """規範 §1: 01_policy の段で終わったら、設定を比べず、その終了コードで終わる。"""
        document = self.run_check(4, settings_routes(**{POLICY_ENDPOINT: not_found()}))
        self.assert_nothing_compared(document, "POLICY-NOT-FOUND")
        self.assertEqual(document["checked"], {"branch": "main", "commit": COMMIT})
        document = self.run_check(4, settings_routes(**{POLICY_ENDPOINT: policy_file("a = 1\n")}))
        self.assert_nothing_compared(document, "POLICY-KEY-UNKNOWN", "POLICY-KEY-MISSING")
        document = self.run_check(3, settings_routes(**{REPOSITORY: message(403)}))
        self.assert_nothing_compared(document, "GITHUB-UNRESOLVED")
        self.assertEqual((document["repository"], document["checked"]), (None, {"branch": None, "commit": None}))
        document = self.run_check(3, settings_routes(**{HEAD: message(409)}))
        self.assert_nothing_compared(document, "GITHUB-UNRESOLVED")
        self.init_repository("https://github.com/owner/repo", "https://github.com/other/repo")
        self.write("draft.toml", POLICY)
        self.assert_nothing_compared(self.run_check(4, settings_routes(), "--draft=missing"), "DRAFT-UNREADABLE")
        self.assert_nothing_compared(self.run_check(4, settings_routes(), "--draft=draft.toml"), "TARGET-UNDECIDED")

    def test_target_from_the_remote(self):
        self.init_repository("https://github.com/owner/repo")
        self.install_gh(settings_routes())
        result = self.run_tool("check", "--format", "json")
        self.assertEqual((result.code, result.document["repository"]), (0, "owner/repo"))
        self.git("remote", "add", "other", "https://github.com/other/repo")
        result = self.run_tool("check", "--format", "json")
        self.assertEqual((result.code, result.codes), (4, [("TARGET-UNDECIDED", None)]))

    def test_argument_errors(self):
        """AC-18: 理由と使い方を標準エラー出力に書き、GitHub への要求を行わずに終了コード4で終わる。"""
        self.install_gh(settings_routes())
        for arguments in (("--fix",), ("--repo", "x"), (*REPO, *REPO), ("--format", "yaml"), ("extra",), ("--draft",), ("--help",)):
            with self.subTest(arguments=arguments):
                result = self.run_tool("check", *arguments)
                self.assertEqual((result.code, result.stdout), (4, ""))
                self.assertIn("エラー: ", result.stderr)
                self.assertIn("github_setup.py check", result.stderr)
        self.assertEqual(self.gh_calls(), [])

    def test_gh_disappears_on_the_way(self):
        """AC-19、規範 §1: 途中で `gh` を起動できなくなったら、それまでの結果を示さず、終了コード3で終わる。"""
        self.write("draft.toml", POLICY)
        for arguments, last in ((REPO, POLICY_ENDPOINT), (REPO, LABELS), (REPO, checks_endpoint(PULL_1)),
                                ((*REPO, "--draft", "draft.toml"), REPOSITORY), ((*REPO, "--draft", "draft.toml"), HEAD)):
            with self.subTest(last=last, arguments=arguments):
                routes = settings_routes(**{WORKFLOW: http(200, {"default_workflow_permissions": "write"})})
                routes[last] = {**routes[last], "last": True}
                document = self.run_check(3, routes, *arguments)
                self.assert_nothing_compared(document, "GH-UNAVAILABLE")
                self.assertEqual(document["repository"], "owner/repo")
        self.remove("gh")
        self.assertEqual(self.check().codes, [("GH-UNAVAILABLE", None)])


class ProcessTests(CheckCase):
    """AC-01、AC-12: 副作用、決定性、表示の安全。"""

    def snapshot(self, root: Path) -> dict[str, tuple[int, int, bytes]]:
        return {str(path.relative_to(root)): (path.stat().st_mode, path.stat().st_mtime_ns,
                                              path.read_bytes() if path.is_file() else b"")
                for path in sorted(root.rglob("*"))}

    def test_no_maintenance_in_the_background(self):
        """試験のコミットは、Git の保守を起動しない。裏で続くと、「何も書かない」ことの試験が、時々失敗する。"""
        self.init_repository()
        self.write("a.txt", "a")
        self.git("add", "--", "a.txt")
        for environment, started in ((IDENTITY, False), ({**IDENTITY, "GIT_CONFIG_COUNT": "0"}, True)):
            completed = subprocess.run([str(self.bin / "git"), "commit", "-q", "--allow-empty", "-m", "a"], cwd=self.work, capture_output=True,
                                       text=True, env=self.environment(**environment, GIT_TRACE="1"), timeout=60, check=True)
            self.assertEqual("maintenance run --auto" in completed.stderr, started, completed.stderr)

    def test_only_gets_and_nothing_is_written(self):
        """AC-01: 要求はすべて GET で、作業ツリーに置いた道具を実行しても、ファイル、Git の状態、`__pycache__` が増えない。"""
        self.init_repository("https://github.com/owner/repo")
        skill = self.work / "skills/github-setup/scripts"
        shutil.copytree(SCRIPTS, skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("add", "--", "skills")
        self.git("commit", "-q", "-m", "one")
        self.write("draft.toml", POLICY)
        before = self.snapshot(self.work)
        for arguments, changes, code in (((), {}, 0), (("--draft", "draft.toml"), {ACTIONS: message(403)}, 3),
                                         ((), {RULES: listed([]), CLASSIC: http(200, classic_body(force=True))}, 1)):
            with self.subTest(arguments=arguments, code=code):
                self.clear_calls()
                self.install_gh(settings_routes(**changes))
                result = self.run_tool("check", *arguments, script=skill / "github_setup.py", **DEFAULT_PYCACHE)
                self.assertEqual((result.code, result.stderr), (code, ""))
                self.assert_planned_gets()
                self.assertGreater(len(self.gh_calls()), 10)
                self.assertEqual(self.snapshot(self.work), before)
        self.assertEqual(list(self.work.rglob("__pycache__")), [])

    def test_output_does_not_depend_on_the_hash_seed(self):
        actors = [{"actor_id": number, "actor_type": "Team"} for number in (3, 1, 2)]
        self.install_gh(settings_routes(**{
            RULES: listed([*default_rules(), rule("creation"), rule("update"), checks_rule("z", "y", "x")]),
            RULESET: ruleset(*actors), LABELS: listed(labels("c", "a", "b")),
            CLASSIC: http(200, {**classic_body(enforce_admins=False), **classic_checks("w", "v")}), WORKFLOW: message(403)}))
        for output_format in ("json", "text"):
            results = [self.run_tool("check", *REPO, "--format", output_format, PYTHONHASHSEED=seed)
                       for seed in ("0", "1", "4242")]
            self.assertEqual({result.code for result in results}, {1})
            self.assertEqual(len({result.stdout for result in results}), 1)

    def test_text_is_harmless_and_copies_no_message(self):
        """AC-12: 応答の制御文字を無害な表記に替え、応答の本文と認証情報を写さない。"""
        bad = "x\x1b[2J\u202e"
        self.install_gh(settings_routes(**{
            REPOSITORY: http(200, repository_body(description=bad)), LABELS: listed(labels(bad)), WORKFLOW: message(403),
            RULES: listed([*default_rules(), rule(bad)]), ALERTS: http(200, SECRET)}))
        for output_format in ("text", "json"):
            result = self.run_tool("check", *REPO, "--format", output_format, GH_TOKEN="token-value", GH_DEBUG="api")
            self.assertEqual(result.code, 1)
            self.assertNotRegex(result.stdout.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
            for word in (SECRET, "token-value"):
                self.assertNotIn(word, result.stdout + result.stderr)
        self.assertIn("ラベル: x\\x1b[2J\\u202e", self.run_tool("check", *REPO).stdout)

    def test_json_keys(self):
        self.install_gh(settings_routes())
        text = self.check().stdout
        self.assertTrue(text.endswith("}\n") and not text.endswith("\n\n"))
        self.assertEqual(list(json.loads(text)), [
            "schemaVersion", "operation", "status", "repository", "source", "checked", "counts", "items", "unlisted",
            "unlistedNotes", "information", "errors"])


if __name__ == "__main__":
    unittest.main()
