"""統合の前の確認の、状態、方法、内容、保護の判定と表示の単体試験（REQ-021 AC-03〜AC-28、規範 04 §1、§3、§6〜§10）。"""

from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.compare import Snapshot, repository_methods  # noqa: E402
from bitz_github.findings import Findings, Reason, listed, ordered_reasons  # noqa: E402
from bitz_github.mergechecks import ChecksResult, NamedStates, Report  # noqa: E402
from bitz_github.mergerender import MergeOutcome, render  # noqa: E402
from bitz_github.mergereviews import ReviewsResult  # noqa: E402
from bitz_github.mergerules import MergeQuestion, MergeState, MergeVerdict, MethodsResult, judge_merge  # noqa: E402
from bitz_github.problem import EXIT_CODES, Problem  # noqa: E402
from bitz_github.protection import (  # noqa: E402
    ALL_ASPECTS, BYPASS, MERGE_METHODS, STRICT, UNAVAILABLE, Gap, Protection, rulesets,
)
from bitz_github.pulls import Commit, PullRequest, Review  # noqa: E402
from bitz_github.reading import Listing, Reading  # noqa: E402
from bitz_github.render import DEFAULT_BRANCH_SOURCE, Source  # noqa: E402

HEAD, BASE, OTHER = "a" * 40, "b" * 40, "c" * 40
METHODS = frozenset(("merge", "squash", "rebase"))
RULES = Protection(present=True, pull_request=True, checks=frozenset((("test", None),)), strict=True,
                   names=frozenset(("pull_request", "required_status_checks", "deletion", "non_fast_forward")))
PULL = PullRequest("open", False, "main", HEAD, "owner/repo", "author", "題名", "本文", 1, 1, 0, 0, True, "clean", True)
POLICY = {"merge": {"methods": ["merge", "rebase"], "defaultMethod": "rebase", "requiredChecks": ["test"]},
          "automation": {"merge": "auto", "closeIssue": "ask"}, "verify": {"commands": [["make", "./scripts/check.sh"], ["tool", "a/b"]]}}
QUESTION = MergeQuestion(5, "Owner/Repo", "main", BASE, None, POLICY)
STATE = MergeState(PULL, Reading(PULL), Reading(BASE), Reading(0), Listing((Commit(1, "msg"),)), Listing((("x.py",),)), Listing(), {},
                   Listing((Report("test", "success", 1),)), Listing(), RULES, Protection(), Protection())
UNREAD = Reading(reason="理由")
WHOLE_GAP = Protection(gaps=(Gap("HTTP 404"),))


def policy(**changes: dict) -> dict:
    return {**POLICY, **{name: {**POLICY.get(name, {}), **values} for name, values in changes.items()}}


def without(table: str, *names: str) -> dict:
    return {**POLICY, table: {name: value for name, value in POLICY[table].items() if name not in names}}


class JudgeCase(unittest.TestCase):
    def judge(self, question: MergeQuestion = QUESTION, pull: dict | None = None, last: dict | None = None, **state: object) -> MergeVerdict:
        """`pull` は始めと終わりの両方、`last` は終わりだけの PR の値を変える。"""
        first = replace(PULL, **(pull or {}))
        return judge_merge(question, replace(STATE, pull=first, last_pull=Reading(replace(first, **(last or {}))), **state))

    def assert_verdict(self, verdict: MergeVerdict, blocked: tuple = (), unresolved: tuple = (), approvals: tuple = ()) -> None:
        found = tuple([reason.code for reason in reasons] for reasons in (verdict.blocked, verdict.unresolved, verdict.approvals))
        self.assertEqual(found, (sorted(blocked), sorted(unresolved), sorted(approvals)), verdict)
        self.assertEqual(verdict.status, "blocked" if blocked else "unresolved" if unresolved else "ready")


class StateTests(JudgeCase):
    def test_ready_without_any_approval(self):
        """AC-27: 条件をすべて満たし、すべて確かめられ、方針が `auto` の場合だけ、理由が1つもない。"""
        verdict = self.judge()
        self.assert_verdict(verdict)
        self.assertEqual((verdict.behind.value, verdict.fork), (0, False))

    def test_state_of_the_pull_request(self):
        """AC-03: 開いていない、下書き、統合先が既定のブランチでない。"""
        for changes, code in (({"state": "closed"}, "PR-NOT-OPEN"), ({"draft": True}, "PR-DRAFT"), ({"base": "release"}, "PR-BASE")):
            verdict = self.judge(pull=changes)
            self.assert_verdict(verdict, (code,))
        self.assertIn("`release`", self.judge(pull={"base": "release"}).blocked[0].message)
        self.assert_verdict(self.judge(pull={"base": "Main"}), ("PR-BASE",))

    def test_expected_head(self):
        """AC-04: 両方の ID と、承認の取り直しが要ることを示す。"""
        self.assert_verdict(self.judge(replace(QUESTION, expect_head=HEAD)))
        verdict = self.judge(replace(QUESTION, expect_head=OTHER))
        self.assert_verdict(verdict, ("HEAD-CHANGED",))
        for part in (HEAD, OTHER, "承認を取り直す"):
            self.assertIn(part, verdict.blocked[0].message)

    def test_behind(self):
        """AC-08: 方針か GitHub が最新の取り込みを求める場合だけ、遅れを止める理由とする。"""
        asking = replace(QUESTION, policy=policy(merge={"requireUpToDate": True}))
        loose = replace(RULES, strict=False)
        for question, rules, blocked in ((QUESTION, RULES, True), (asking, loose, True), (QUESTION, loose, False),
                                         (replace(QUESTION, policy=policy(merge={"requireUpToDate": False})), RULES, True)):
            verdict = self.judge(question, behind=Reading(3), rulesets=rules)
            self.assert_verdict(verdict, ("BEHIND",) if blocked else ())
            self.assertEqual(verdict.behind, Reading(3))
        self.assertIn("3コミット", self.judge(behind=Reading(3)).blocked[0].message)

    def test_unread_behind(self):
        """AC-25: 遅れを読めない場合は、最新の取り込みが求められているか、分からないときだけ理由にする。"""
        loose = replace(RULES, strict=False)
        verdict = self.judge(behind=UNREAD)
        self.assert_verdict(verdict, (), ("BASE-UNRESOLVED",))
        self.assertEqual(verdict.behind, UNREAD)
        self.assert_verdict(self.judge(behind=UNREAD, rulesets=loose))
        unknown = replace(loose, gaps=(Gap("x", frozenset((STRICT,))),))
        self.assert_verdict(self.judge(behind=UNREAD, rulesets=unknown), (), ("BASE-UNRESOLVED", "PROTECTION-UNRESOLVED"))

    def test_every_mergeable_state(self):
        """AC-09、AC-25、AC-28、規範 §3.1: `mergeable_state` のすべての値と、`mergeable` の3つの値。"""
        for label, blocked, unresolved in (
            ("clean", (), ()), ("has_hooks", (), ()), ("blocked", (), ("GITHUB-BLOCKED",)),
            ("behind", (), ("GITHUB-BLOCKED",)), ("dirty", ("CONFLICT",), ()), ("draft", ("PR-DRAFT",), ()),
            ("unknown", (), ("MERGEABLE-UNRESOLVED",)), ("later-value", (), ("MERGEABLE-UNRESOLVED",)), (None, (), ("MERGEABLE-UNRESOLVED",)),
        ):
            with self.subTest(label=label):
                self.assert_verdict(self.judge(last={"mergeable_state": label}), blocked, unresolved)
        self.assert_verdict(self.judge(last={"mergeable": False}), ("CONFLICT",))
        self.assert_verdict(self.judge(last={"mergeable": False, "mergeable_state": "dirty"}), ("CONFLICT",))
        for label in ("clean", "unknown"):
            self.assert_verdict(self.judge(last={"mergeable": None, "mergeable_state": label}), (), ("MERGEABLE-UNRESOLVED",))

    def test_unstable(self):
        """規範 §4: `unstable` なのに、`OPTIONAL-CHECKS` に当たるものが見つからなければ、人の承認が要る。"""
        unstable = {"mergeable_state": "unstable"}
        self.assert_verdict(self.judge(last=unstable), (), (), ("GITHUB-UNSTABLE",))
        extra = Listing((Report("test", "success"), Report("x", "failure")))
        self.assert_verdict(self.judge(last=unstable, runs=extra), (), (), ("OPTIONAL-CHECKS",))
        skipped = Listing((Report("test", "skipped"), Report("x", "skipped")))
        self.assert_verdict(self.judge(last=unstable, runs=skipped), (), (), ("GITHUB-UNSTABLE", "SKIPPED-CHECKS"))
        self.assert_verdict(self.judge(pull=unstable, last={"mergeable_state": "clean"}))

    def test_the_last_value_is_used(self):
        """規範 §2: `mergeable`、`mergeable_state`、`rebaseable` は、終わりに読んだ値を使う。"""
        computing = {"mergeable": None, "mergeable_state": "unknown", "rebaseable": None}
        self.assert_verdict(self.judge(pull=computing, last={"mergeable": True, "mergeable_state": "clean", "rebaseable": True}))
        self.assert_verdict(self.judge(last=computing), (), ("MERGEABLE-UNRESOLVED", "METHOD-UNRESOLVED"))

    def test_github_stops_for_an_unknown_reason(self):
        """AC-28: ほかに `blocked` の理由があれば、`GITHUB-BLOCKED` を加えない。確かめられない理由だけなら加える。"""
        self.assert_verdict(self.judge(pull={"draft": True}, last={"mergeable_state": "blocked"}), ("PR-DRAFT",))
        self.assert_verdict(self.judge(last={"mergeable_state": "blocked"}, files=Listing(reason="x")), (),
                            ("FILES-UNRESOLVED", "GITHUB-BLOCKED"))

    def test_changes_while_reading(self):
        """AC-26: 始めと終わりで違うものを示し、確認のやり直しを求める。"""
        for changes, part in (({"head": OTHER}, "先頭のコミット"), ({"base": "other"}, "統合先"), ({"state": "closed"}, "状態"),
                              ({"draft": True}, "下書き")):
            verdict = self.judge(last=changes)
            self.assert_verdict(verdict, (), ("STATE-CHANGED",))
            self.assertIn(part, verdict.unresolved[0].message)
            self.assertIn("やり直す", verdict.unresolved[0].message)
        self.assertIn("既定のブランチの先頭", self.judge(last_base=Reading(OTHER)).unresolved[0].message)
        self.assert_verdict(self.judge(last_base=UNREAD), (), ("STATE-CHANGED",))
        self.assert_verdict(self.judge(last={"title": "別", "commits": 9}))
        verdict = judge_merge(QUESTION, replace(STATE, last_pull=UNREAD))
        self.assert_verdict(verdict, (), ("MERGEABLE-UNRESOLVED", "METHOD-UNRESOLVED", "STATE-CHANGED"))

    def test_nothing_read_is_never_ready(self):
        """AC-27: 読まなかった状態を、条件を満たすとしない。"""
        verdict = judge_merge(replace(QUESTION, policy={"automation": {"merge": "auto", "closeIssue": "auto"}}), MergeState(PULL))
        self.assertEqual(verdict.status, "unresolved")
        self.assertTrue({"STATE-CHANGED", "MERGEABLE-UNRESOLVED", "CHECKS-UNRESOLVED", "REVIEWS-UNRESOLVED", "COMMITS-UNRESOLVED",
                         "FILES-UNRESOLVED"} <= {reason.code for reason in verdict.unresolved})


class MethodTests(JudgeCase):
    """AC-13〜AC-16、規範 §6。"""

    def assert_methods(self, verdict: MergeVerdict, available: tuple | None, recommended: str | None, **reasons: tuple) -> None:
        self.assertEqual(verdict.methods, MethodsResult(available, recommended))
        self.assert_verdict(verdict, **reasons)

    def question(self, methods: list | None, default: str | None) -> MergeQuestion:
        found = without("merge", "methods", "defaultMethod")
        written = {name: value for name, value in (("methods", methods), ("defaultMethod", default)) if value is not None}
        return replace(QUESTION, policy={**found, "merge": {**found["merge"], **written}})

    def test_combinations_of_the_policy_and_github(self):
        cases = (
            # 方針の方法、方針の既定、GitHub が許す方法、使える方法、すすめる方法、承認
            (["merge", "rebase"], "rebase", METHODS, ("merge", "rebase"), "rebase", ()),
            (["merge", "rebase"], None, METHODS, ("merge", "rebase"), None, ("METHOD-UNDECIDED",)),
            (["merge", "rebase"], "rebase", {"merge", "squash"}, ("merge",), "merge", ()),
            (["squash", "merge"], None, {"squash"}, ("squash",), "squash", ()),
            (None, None, METHODS, ("merge", "squash", "rebase"), None, ("METHOD-UNDECIDED",)), (None, None, {"rebase"}, ("rebase",), "rebase", ()),
            (["squash", "merge", "rebase"], "rebase", {"squash", "merge"}, ("merge", "squash"), None, ("METHOD-UNDECIDED",)),
        )
        for methods, default, allowed, available, recommended, approvals in cases:
            with self.subTest(methods=methods, default=default, allowed=allowed):
                verdict = self.judge(self.question(methods, default), methods=Protection(methods=frozenset(allowed)))
                self.assert_methods(verdict, available, recommended, approvals=approvals)

    def test_merge_commit(self):
        """AC-13: マージコミットがあれば、`merge` のほかを除く。"""
        merged = Listing((Commit(1, "a"), Commit(2, "b")))
        self.assert_methods(self.judge(commits=merged), ("merge",), "merge")
        verdict = self.judge(self.question(["rebase", "squash"], "rebase"), commits=merged)
        self.assert_methods(verdict, (), None, blocked=("METHOD-NONE",))

    def test_rebaseable(self):
        """AC-14: `rebaseable` が偽なら `rebase` を除く。`null` なら、`rebase` が残っている場合だけ、確かめられないとする。"""
        self.assert_methods(self.judge(last={"rebaseable": False}), ("merge",), "merge")
        self.assert_methods(self.judge(last={"rebaseable": None}), None, None, unresolved=("METHOD-UNRESOLVED",))
        self.assert_methods(self.judge(self.question(["merge", "squash"], "merge"), last={"rebaseable": None}), ("merge", "squash"), "merge")
        self.assert_methods(self.judge(self.question(["rebase"], "rebase"), last={"rebaseable": False}), (), None, blocked=("METHOD-NONE",))

    def test_unread_settings(self):
        """規範 §6: 一部を読めなくても、読めた範囲で使える方法が1つもなければ `METHOD-NONE` とする。"""
        gap = (Gap("x", frozenset((MERGE_METHODS,))),)
        self.assert_methods(self.judge(methods=Protection(gaps=gap)), None, None, unresolved=("METHOD-UNRESOLVED",))
        verdict = self.judge(methods=Protection(methods=frozenset(("squash",)), gaps=gap))
        self.assert_methods(verdict, (), None, blocked=("METHOD-NONE",))

    def test_method_sources(self):
        """個別に読めた許可は示すが、候補全体は確定しない。"""
        settings = repository_methods(Snapshot({"merge": Reading(True), "squash": Reading(False), "rebase": UNREAD}))
        verdict = self.judge(methods=settings, classic=UNAVAILABLE)
        self.assert_methods(verdict, None, None, unresolved=("METHOD-UNRESOLVED",))
        message = verdict.unresolved[0].message
        for text in ("統合候補は未確定", "merge: 許可（方針、リポジトリの設定、ルールセット）",
                     "squash: 除外（方針、リポジトリの設定）", "rebase: 許可（方針、ルールセット、PR にマージコミットなし、PR の rebaseable が真）",
                     "次に確認（リポジトリの設定の制限）"):
            self.assertIn(text, message)
        self.assertNotIn("従来のブランチ保護", message)

    def test_linear_history_and_partial_commits(self):
        """線形履歴と既知のマージコミットにより、一覧の残りによらず全て除外。"""
        linear = Protection(present=True, names=frozenset(("required_linear_history",)), methods=METHODS - {"merge"})
        verdict = self.judge(self.question(None, None), classic=linear, commits=Listing((Commit(2, "a"),), "欠落"))
        self.assert_methods(verdict, (), None, blocked=("METHOD-NONE",), unresolved=("COMMITS-UNRESOLVED",))
        message = verdict.blocked[0].message
        for text in ("merge: 除外（従来のブランチ保護の線形履歴必須）", "squash: 除外（PR にマージコミットあり）",
                     "rebase: 除外（PR にマージコミットあり）"):
            self.assertIn(text, message)
        self.assertNotIn("候補は未確定", message)

    def test_unconfirmed_conditions(self):
        settings = repository_methods(Snapshot({name: Reading(True) for name in METHODS}))
        verdict = self.judge(classic=WHOLE_GAP, methods=settings, last={"rebaseable": None})
        self.assertEqual(verdict.methods, MethodsResult())
        message = next(r.message for r in verdict.unresolved if "統合候補は未確定" in r.message)
        self.assertIn("merge: 許可（方針、リポジトリの設定、ルールセット）", message)
        self.assertIn("次に確認（従来のブランチ保護の線形履歴の要否）", message)
        self.assertIn("次に確認（従来のブランチ保護の制限、PR の rebaseable）", message)

    def test_unread_commits(self):
        """AC-25: コミットを最後まで読めなければ、マージコミットがないとしない。`merge` だけなら、結果は変わらない。"""
        partial = Listing((Commit(1, "a"),), "読めた1件が")
        verdict = self.judge(commits=partial)
        self.assert_methods(verdict, None, None, unresolved=("COMMITS-UNRESOLVED",))
        self.assertIn("次に確認（PR のマージコミットの有無）", verdict.unresolved[0].message)
        self.assert_methods(self.judge(self.question(["merge"], "merge"), commits=partial), ("merge",), "merge", unresolved=("COMMITS-UNRESOLVED",))


class ContentTests(JudgeCase):
    def test_closing_keywords(self):
        """AC-17: 題名、本文、すべてのコミットメッセージを調べ、`closeIssue` の値で扱いを変える。"""
        for found in ({"pull": {"title": "fix #1"}}, {"pull": {"body": "closes owner/repo#1"}}, {"last": {"body": "closes #1"}},
                      {"commits": Listing((Commit(1, "x"), Commit(1, "y\n\nResolves: #1")))}):
            for value, blocked, approvals in (("ask", (), ("CLOSES",)), ("deny", ("CLOSES-DENIED",), ()), ("auto", (), ())):
                with self.subTest(found=found, value=value):
                    verdict = self.judge(replace(QUESTION, policy=policy(automation={"closeIssue": value})), **found)
                    self.assert_verdict(verdict, blocked, (), approvals)
                    self.assertEqual(verdict.closes, ("Owner/Repo#1",))
        self.assert_verdict(self.judge(replace(QUESTION, policy=policy(automation={"closeIssue": "deny"}))))

    def test_sensitive_files(self):
        """AC-18、規範 §7: 場所と名前が合うもの。変える前の名前も調べ、検証コマンドの引数は先頭の `./` を除いて比べる。"""
        for name in (".github/bitz-github.toml", ".github/workflows/ci.yml", ".github/workflows/deep/x", ".github/actions/a/action.yml",
                     "CODEOWNERS", ".github/CODEOWNERS", "docs/CODEOWNERS", "scripts/check.sh", "a/b"):
            for names in ((name,), ("new", name), (name, "old")):
                verdict = self.judge(files=Listing((names, ("x",))))
                self.assert_verdict(verdict, (), (), ("SENSITIVE-FILES",))
                self.assertEqual(verdict.sensitive_files, (name,))
        for name in (".github/workflows", ".github/workflowsx/a", "x/.github/workflows/a", "src/CODEOWNERS", "codeowners", "check.sh", "a/b/c",
                     ".github/bitz-github.toml.bak", "scripts/check.sh2"):
            self.assert_verdict(self.judge(files=Listing(((name,),))))
        self.assert_verdict(self.judge(replace(QUESTION, policy=without("verify", "commands")), files=Listing((("a/b",),))))

    def test_unread_files_and_commits(self):
        """AC-25: 読めた範囲の影響の大きいファイルは示し、残りは確かめられないとする。"""
        verdict = self.judge(files=Listing((("CODEOWNERS",),), "途中"))
        self.assert_verdict(verdict, (), ("FILES-UNRESOLVED",), ("SENSITIVE-FILES",))

    def test_fork(self):
        """AC-19: 先頭のリポジトリがないか、対象と違えば、フォークとする。大文字と小文字は区別しない。"""
        for source, fork in (("me/repo", True), (None, True), ("OWNER/repo", False)):
            verdict = self.judge(pull={"head_repository": source})
            self.assert_verdict(verdict, (), (), ("FORK",) if fork else ())
            self.assertEqual(verdict.fork, fork)


class ProtectionTests(JudgeCase):
    def test_policy(self):
        """AC-23、AC-24: `merge` の値。`auto` だけでは、承認を求めない。"""
        for value, blocked, approvals in (("ask", (), ("POLICY-ASK",)), ("deny", ("POLICY-DENIED",), ()), ("auto", (), ())):
            self.assert_verdict(self.judge(replace(QUESTION, policy=policy(automation={"merge": value}))), blocked, (), approvals)

    def test_weak_protection(self):
        """AC-20: PR と必須のチェックの両方を求めていると確かめられなければ、人の承認が要る。2つの仕組みを合わせて見る。"""
        only_pull = replace(RULES, checks=frozenset())
        only_checks = replace(RULES, pull_request=False)
        for rules, old, needed in ((RULES, Protection(), False), (Protection(), RULES, False), (only_pull, only_checks, False),
                                   (only_pull, Protection(), True), (only_checks, Protection(), True), (Protection(), Protection(), True),
                                   (UNAVAILABLE, UNAVAILABLE, True), (UNAVAILABLE, RULES, False), (RULES, UNAVAILABLE, False)):
            with self.subTest(rules=rules, old=old):
                self.assert_verdict(self.judge(rulesets=rules, classic=old), (), (), ("PROTECTION",) if needed else ())
        self.assertIn("契約か種類", self.judge(rulesets=UNAVAILABLE, classic=UNAVAILABLE).approvals[0].message)

    def test_extra_approval_for_unattributed_changes(self):
        name = "require_extra_approval_for_unattributed_changes"
        for enabled in (True, False):
            parameters = {"required_approving_review_count": 0, name: enabled, "required_reviewers": True}
            rules = rulesets(Listing(({"type": "pull_request", "parameters": parameters},)), {})
            verdict = self.judge(rulesets=replace(rules, checks=RULES.checks))
            self.assert_verdict(verdict, approvals=("UNHANDLED-RULES",))
            message = verdict.approvals[0].message
            self.assertIn("pull_request.required_reviewers", message)
            self.assertEqual(f"pull_request.{name}" in message, enabled)
            self.assertEqual("帰属不明の変更があるか、ある場合は追加承認を得ているか" in message, enabled)

    def test_unhandled_rules(self):
        """AC-22、規範 §8: 扱わない条件の名前を示す。扱う条件と、効いていないものは示さない。"""
        rules = replace(RULES, names=RULES.names | {"merge_queue", "required_signatures", "creation", "required_linear_history"},
                        conditions=frozenset(("pull_request.required_reviewers",)))
        verdict = self.judge(rulesets=rules)
        self.assert_verdict(verdict, (), (), ("UNHANDLED-RULES",))
        self.assertIn("`creation`、`merge_queue`、`pull_request.required_reviewers`、`required_signatures`", verdict.approvals[0].message)
        for name in ("required_signatures", "required_conversation_resolution", "lock_branch", "restrictions"):
            self.assert_verdict(self.judge(classic=Protection(names=frozenset((name,)))), (), (), ("UNHANDLED-RULES",))
        for name in ("enforce_admins", "block_creations", "allow_deletions", "required_pull_request_reviews"):
            self.assert_verdict(self.judge(classic=Protection(names=frozenset((name,)))))

    def test_unread_protection(self):
        """AC-20、AC-25: 保護を読めなければ、必須のチェックなども確かめられない。迂回できる者だけの不足は除く。"""
        for state in ({"classic": WHOLE_GAP}, {"rulesets": WHOLE_GAP}):
            verdict = self.judge(**state)
            self.assertTrue({"PROTECTION-UNRESOLVED", "CHECKS-UNRESOLVED", "REVIEWS-UNRESOLVED", "METHOD-UNRESOLVED"}
                            <= {reason.code for reason in verdict.unresolved})
            self.assertEqual(verdict.status, "unresolved")
        self.assertEqual([reason.code for reason in self.judge(rulesets=WHOLE_GAP).approvals], ["PROTECTION"])
        self.assert_verdict(self.judge(rulesets=replace(RULES, gaps=(Gap("x", frozenset((BYPASS,))),))))
        for aspect in ALL_ASPECTS - {BYPASS}:
            verdict = self.judge(classic=Protection(gaps=(Gap("x", frozenset((aspect,))),)))
            self.assertIn("PROTECTION-UNRESOLVED", [reason.code for reason in verdict.unresolved], aspect)


class WholeTests(JudgeCase):
    def test_failed_check_keeps_protection_diagnostics(self):
        verdict = self.judge(runs=Listing((Report("test", "failure"),)), classic=WHOLE_GAP)
        self.assertEqual(EXIT_CODES[verdict.status], 1)
        self.assertIn("CHECK-FAILED", {reason.code for reason in verdict.blocked})
        message = next(reason.message for reason in verdict.unresolved if reason.code == "PROTECTION-UNRESOLVED")
        for part in ("HTTP 404", "ルールセット", "PR 必須", "必須のチェック 1件"):
            self.assertIn(part, message)

    def test_every_section_is_included(self):
        """AC-27: 理由が見つかっても、残りの確認を続ける。止める理由が、確かめられない理由より優先する。"""
        verdict = self.judge(
            replace(QUESTION, expect_head=OTHER, policy=policy(automation={"merge": "ask"}, merge={"requiredApprovals": 1})),
            pull={"draft": True, "title": "fix #1", "head_repository": None, "review_comments": 1}, last={"mergeable": False},
            behind=Reading(1), runs=Listing((Report("test", "failure"), Report("x", "pending"))), files=Listing((("CODEOWNERS",),), "途中"),
            reviews=Listing((Review("w", "CHANGES_REQUESTED", HEAD, False),)), permissions={"w": Reading(True)}, classic=WHOLE_GAP)
        self.assertEqual({reason.code for reason in verdict.blocked}, {
            "PR-DRAFT", "HEAD-CHANGED", "BEHIND", "CONFLICT", "CHECK-FAILED", "APPROVALS", "CHANGES-REQUESTED"})
        self.assertEqual({reason.code for reason in verdict.approvals}, {
            "POLICY-ASK", "CLOSES", "FORK", "SENSITIVE-FILES", "OPTIONAL-CHECKS", "REVIEW-COMMENTS"})
        self.assertIn("FILES-UNRESOLVED", {reason.code for reason in verdict.unresolved})
        self.assertEqual(EXIT_CODES[verdict.status], 1)

    def test_exit_codes(self):
        for changes, code in (({}, 0), ({"files": Listing(reason="x")}, 3), ({"behind": Reading(1)}, 1),
                              ({"behind": Reading(1), "files": Listing(reason="x")}, 1)):
            self.assertEqual(EXIT_CODES[self.judge(**changes).status], code)

    def test_any_reason_requires_an_approval(self):
        """規範 §1、§9: 承認の理由が1つでもあれば、`ready` でも `required` を真とする。"""
        self.assertFalse(document(self.judge())["approval"]["required"])
        for state in ({"runs": Listing((Report("test", "skipped"),))}, {"runs": Listing((Report("test", "success"), Report("x", "failure")))},
                      {"pull": {"review_comments": 1}}, {"pull": {"comments": 1}}, {"pull": {"title": "fix #1"}}, {"pull": {"head_repository": None}},
                      {"files": Listing((("CODEOWNERS",),))}, {"rulesets": UNAVAILABLE}):
            verdict = self.judge(**state)
            found = document(verdict)
            with self.subTest(state=state):
                self.assertEqual((found["status"], found["approval"]["required"]), ("ready", True))
                self.assertTrue(found["approval"]["reasons"])

    def test_comments_that_increased_while_reading(self):
        """規範 §5: コメントの件数は、2つの種類のそれぞれで、始めと終わりの大きい方を使う。"""
        for first, last, total in (({}, {"comments": 1}, 1), ({}, {"review_comments": 2}, 2), ({"comments": 1}, {"comments": 0}, 1),
                                   ({"comments": 3, "review_comments": 1}, {"comments": 2, "review_comments": 5}, 8)):
            verdict = self.judge(pull=first, last=last)
            self.assert_verdict(verdict, (), (), ("REVIEW-COMMENTS",))
            self.assertEqual(verdict.reviews.comments, total)
        failed = judge_merge(QUESTION, replace(STATE, pull=replace(PULL, comments=2), last_pull=UNREAD))
        self.assertEqual(failed.reviews.comments, 2)

    def test_reasons_are_ordered_and_unique(self):
        reasons = (Reason("B", "2"), Reason("A", "2"), Reason("B", "1"), Reason("A", "2"))
        self.assertEqual(ordered_reasons(reasons), (Reason("A", "2"), Reason("B", "1"), Reason("B", "2")))
        self.assertEqual(listed([str(value) for value in range(7)]), "0、1、2、3、4、ほか2件")
        whole = Findings()
        part = Findings()
        part.block("A", "1")
        part.doubt("B", "1")
        part.ask("C", "1")
        whole.include(part)
        self.assertEqual(whole, part)


SOURCE = Source("default-branch", ".github/bitz-github.toml", "main", BASE)


def document(verdict: MergeVerdict | None, **changes: object) -> dict:
    return json.loads(render(MergeOutcome(5, "Owner/Repo", SOURCE, verdict, **changes), "json"))


VERDICT = MergeVerdict(
    PULL, Reading(2), True, MethodsResult(("merge", "rebase"), "rebase"),
    ChecksResult((NamedStates("test", ("failure", "success")),), (NamedStates("x", ("pending",)),)), ReviewsResult(1, 0, 3), ("Owner/Repo#1",),
    ("CODEOWNERS",), (Reason("BEHIND", "遅れ"),), (Reason("FILES-UNRESOLVED", "途中"),), (Reason("FORK", "フォーク"),))


class RenderTests(unittest.TestCase):
    KEYS = ["schemaVersion", "operation", "status", "repository", "source", "pullRequest", "approval", "methods", "checks", "reviews",
            "closes", "sensitiveFiles", "blocked", "unresolved", "notices", "errors"]

    def test_json(self):
        """規範 §9: キーの並びと値。"""
        text = render(MergeOutcome(5, "Owner/Repo", SOURCE, VERDICT), "json")
        self.assertTrue(text.endswith("}\n") and not text.endswith("\n\n"))
        found = json.loads(text)
        self.assertEqual(list(found), self.KEYS)
        self.assertEqual([list(found[name]) for name in ("pullRequest", "approval", "methods", "checks", "reviews")], [
            ["number", "head", "base", "baseCommit", "behindBy", "fork"], ["required", "reasons"], ["available", "recommended"],
            ["required", "other"], ["requiredApprovals", "validApprovals", "comments"]])
        notices = found.pop("notices")
        self.assertEqual(found, {
            "schemaVersion": "1.0", "operation": "merge-check", "status": "blocked", "repository": "Owner/Repo",
            "source": {"kind": "default-branch", "path": ".github/bitz-github.toml", "branch": "main", "commit": BASE},
            "pullRequest": {"number": 5, "head": HEAD, "base": "main", "baseCommit": BASE, "behindBy": 2, "fork": True},
            "approval": {"required": True, "reasons": [{"code": "FORK", "message": "フォーク"}]},
            "methods": {"available": ["merge", "rebase"], "recommended": "rebase"},
            "checks": {"required": [{"name": "test", "states": ["failure", "success"]}], "other": [{"name": "x", "states": ["pending"]}]},
            "reviews": {"requiredApprovals": 1, "validApprovals": 0, "comments": 3}, "closes": ["Owner/Repo#1"],
            "sensitiveFiles": ["CODEOWNERS"], "blocked": [{"code": "BEHIND", "message": "遅れ"}],
            "unresolved": [{"code": "FILES-UNRESOLVED", "message": "途中"}], "errors": []})
        self.assertEqual(len(notices), 4)

    def test_notices(self):
        """AC-12、規範 §9: いつも示すことと、コメントの件数。50件を超えるファイルは、超えた件数を示す。"""
        for verdict, count in ((VERDICT, "3件"), (replace(VERDICT, reviews=ReviewsResult()), "確かめられない"), (None, "確かめられない")):
            notices = document(verdict)["notices"]
            for part in ("指摘の有無", count, "画面で結び付けた Issue", "これから作られる", "呼ぶ先"):
                self.assertTrue(any(part in notice for notice in notices), part)
            failed = (Problem("INTERNAL", None, "x"),) if verdict is None else ()
            self.assertIn(notices[0], render(MergeOutcome(5, None, SOURCE, verdict, failed), "text"))
        files = tuple(f"f{index:02}" for index in range(53))
        for shown, hidden in ((50, None), (53, "3件")):
            found = document(replace(VERDICT, sensitive_files=files[:shown]))
            self.assertEqual(found["sensitiveFiles"], list(files[:50]))
            self.assertEqual(len(found["notices"]), 4 if hidden is None else 5)
            self.assertIn(hidden or "", found["notices"][-1])

    def test_values_that_were_not_read(self):
        """規範 §9: PR を読めなければ、承認の要否を `null` とし、ほかの値は `null` か空の配列とする。"""
        for code, status in (("PR-NOT-FOUND", "invalid"), ("GITHUB-UNRESOLVED", "unresolved"), ("INTERNAL", "unresolved")):
            found = document(None, problems=(Problem(code, None, "理由"),))
            self.assertEqual(list(found), self.KEYS)
            self.assertEqual((found["status"], found["errors"][0]["code"]), (status, code))
            self.assertEqual(found["pullRequest"], {"number": 5, "head": None, "base": None, "baseCommit": BASE, "behindBy": None, "fork": None})
            self.assertEqual(found["approval"], {"required": None, "reasons": []})
            self.assertEqual((found["methods"], found["checks"]), ({"available": None, "recommended": None}, {"required": [], "other": []}))
            self.assertEqual(set(found["reviews"].values()), {None})
        text = render(MergeOutcome(5, None, DEFAULT_BRANCH_SOURCE, problems=(Problem("PR-NOT-FOUND", None, "理由"),)), "text")
        self.assertIn("人の承認: 要るかを確かめられない", text)
        self.assertIn("PR-NOT-FOUND: 理由", text)

    def test_text_order(self):
        """規範 §10: `status` のすぐ後に承認の要否、PR と先頭のコミット、その後に理由。"""
        text = render(MergeOutcome(5, "Owner/Repo", SOURCE, VERDICT), "text")
        lines = text.splitlines()
        self.assertTrue(lines[0].startswith("状態: blocked"))
        self.assertTrue(lines[1].startswith("人の承認: 要る"))
        self.assertIn(f"PR: 5（先頭のコミット: {HEAD}）", lines[2])
        places = [text.index(part) for part in ("BEHIND: 遅れ", "FILES-UNRESOLVED: 途中", "FORK: フォーク", "既定のブランチからの遅れ: 2コミット",
                                                "merge、rebase（すすめる方法: rebase）",
                                                "閉じる Issue と PR: Owner/Repo#1", "確かめていないこと")]
        self.assertEqual(places, sorted(places))
        self.assertNotIn("gh pr merge", text)
        unread = replace(VERDICT, behind=Reading(reason="HTTP 500"))
        self.assertIn("既定のブランチからの遅れ: 確かめられない（HTTP 500）", render(MergeOutcome(5, None, SOURCE, unread), "text"))
        self.assertIsNone(document(unread)["pullRequest"]["behindBy"])

    def test_ready_text_says_whether_an_approval_is_needed(self):
        ready = replace(VERDICT, blocked=(), unresolved=(), closes=(), methods=MethodsResult((), None))
        text = render(MergeOutcome(5, None, SOURCE, ready), "text")
        self.assertIn("状態: ready", text.splitlines()[0])
        self.assertIn("承認なしに統合しない", text.splitlines()[1])
        self.assertIn("使える統合の方法: なし（すすめる方法: なし）", text)
        free = render(MergeOutcome(5, None, SOURCE, replace(ready, approvals=(), methods=MethodsResult())), "text")
        self.assertIn("要る理由がない", free.splitlines()[1])
        self.assertIn("使える統合の方法: 確かめられない", free)

    def test_harmless_text(self):
        """規範 §9: PR の題名と本文を示さない。GitHub から得た名前の制御文字を無害な表記に替える。"""
        bad = "x\x1b[2J\u202e\n偽の行"
        verdict = replace(VERDICT, pull=replace(PULL, title="SECRET-TITLE", body="SECRET-BODY", base=bad), sensitive_files=(bad,),
                          checks=ChecksResult((NamedStates(bad, (bad,)),)), blocked=(Reason("X", bad),), closes=(bad,))
        for output_format in ("json", "text"):
            text = render(MergeOutcome(5, None, SOURCE, verdict), output_format)
            self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
            self.assertNotIn("SECRET", text)
            self.assertFalse(any(line.startswith("偽の行") for line in text.splitlines()))


if __name__ == "__main__":
    unittest.main()
