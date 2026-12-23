"""片付けの前の確認の判定と、結果の組立ての単体試験（REQ-022 AC-02〜AC-10、規範 05 §1、§3〜§7）。"""

from dataclasses import replace
import itertools
import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.cleanuprender import CleanupOutcome, as_document, render  # noqa: E402
from bitz_github.cleanuprules import CleanupQuestion, CleanupState, Inside, UsedWorktree, judge_cleanup  # noqa: E402
from bitz_github.evidence import Evidence, ancestor_evidence, pull_evidence  # noqa: E402
from bitz_github.gitoutput import Changes  # noqa: E402
from bitz_github.problem import EXIT_CODES, Problem  # noqa: E402
from bitz_github.pulls import AssociatedPull  # noqa: E402
from bitz_github.reading import NOT_READ, Listing, Reading  # noqa: E402
from bitz_github.render import Source  # noqa: E402

TIP, BASE, OTHER = "a" * 40, "b" * 40, "c" * 40
QUESTION = CleanupQuestion("feat/x", TIP, "owner/repo", "main", BASE)
YES, NO, UNREAD = Reading(True), Reading(False), Reading(reason="読めない理由")
SOURCE = Source("default-branch", ".github/bitz-github.toml", "main", BASE)
MERGED = Evidence(NO, Reading((12,)))
WORKTREE = UsedWorktree("/work/wt", changes=Reading(Changes()), hidden=Reading(0), ignored=Reading(()), inside=Reading(Inside()), modules=Reading(False))
MAIN = replace(WORKTREE, path="/work", main=True)


def state(**changes: object) -> CleanupState:
    """統合済みで、使うワークツリーがなく、確認の間に変わらない状態。"""
    return CleanupState(**{"evidence": MERGED, "last_tip": Reading(TIP), "last_base": Reading(BASE), **changes})


class JudgeCase(unittest.TestCase):
    def judge(self, question: CleanupQuestion = QUESTION, **changes: object):
        return judge_cleanup(question, state(**changes))

    def assert_codes(self, verdict, unsafe: tuple = (), unresolved: tuple = (), confirmations: tuple = ()) -> None:
        found = [[reason.code for reason in reasons] for reasons in (verdict.unsafe, verdict.unresolved, verdict.confirmations)]
        self.assertEqual(found, [list(unsafe), list(unresolved), list(confirmations)], verdict)
        self.assertEqual(verdict.status, "unsafe" if unsafe else "unresolved" if unresolved else "safe")

    def message(self, reasons) -> str:
        reason, = reasons
        return reason.message


class EvidenceTests(JudgeCase):
    def test_every_combination(self):
        """AC-02、AC-03、AC-09、規範 §3: 履歴と PR の、ある、ない、確かめられない、のすべての組合せ。"""
        numbers = {"ある": Reading((3, 12)), "ない": Reading(()), "不明": UNREAD}
        histories = {"ある": YES, "ない": NO, "不明": UNREAD}
        expected = {
            ("ある", "ある"): ((), (), ()), ("ある", "ない"): ((), (), ("NO-PULL-REQUEST",)), ("ある", "不明"): ((), (), ("NO-PULL-REQUEST",)),
            ("ない", "ある"): ((), (), ()), ("ない", "ない"): (("NOT-MERGED",), (), ()), ("ない", "不明"): ((), ("EVIDENCE-UNRESOLVED",), ()),
            ("不明", "ある"): ((), (), ()), ("不明", "ない"): ((), ("EVIDENCE-UNRESOLVED",), ()),
            ("不明", "不明"): ((), ("EVIDENCE-UNRESOLVED", "EVIDENCE-UNRESOLVED"), ()),
        }
        self.assertEqual(set(expected), set(itertools.product(histories, numbers)))
        for (history, pulls), codes in expected.items():
            with self.subTest(history=history, pulls=pulls):
                evidence = Evidence(histories[history], numbers[pulls])
                verdict = self.judge(evidence=evidence, unmerged=Reading((TIP,)))
                self.assert_codes(verdict, *codes)
                self.assertEqual(evidence.merged, "ある" in (history, pulls))
                self.assertEqual(evidence.absent, (history, pulls) == ("ない", "ない"))
                self.assertEqual(verdict.unmerged, (TIP,) if evidence.absent else None)

    def test_unread_state_is_never_safe(self):
        """AC-10: 何も読んでいない状態を、統合済みとも、統合していないともしない。"""
        self.assert_codes(judge_cleanup(QUESTION, CleanupState()), (),
                          ("EVIDENCE-UNRESOLVED", "EVIDENCE-UNRESOLVED", "STATE-CHANGED", "STATE-CHANGED"))

    def test_reasons_are_shown(self):
        verdict = self.judge(evidence=Evidence(Reading(reason="起点がない。取得が要る"), Reading(())))
        self.assertIn("起点がない。取得が要る", self.message(verdict.unresolved))
        self.assertIn("読めない理由", self.message(self.judge(evidence=Evidence(YES, UNREAD)).confirmations))

    def test_history(self):
        """規範 §3: 起点が手元にない場合と、浅い履歴で祖先でないと出た場合は、確かめられない。祖先なら、浅くても証拠とする。"""
        for present, contained, shallow, expected in (
            (YES, YES, NO, True), (YES, YES, YES, True), (YES, YES, UNREAD, True), (YES, NO, NO, False), (YES, NO, YES, None),
            (YES, NO, UNREAD, None), (YES, UNREAD, NO, None), (NO, UNREAD, NO, None), (NO, NO, NO, None), (UNREAD, NO, NO, None),
        ):
            with self.subTest(present=present, contained=contained, shallow=shallow):
                found = ancestor_evidence(BASE, present, contained, shallow)
                self.assertEqual((found.value, found.reason is None), (expected, expected is not None))
        missing = ancestor_evidence(BASE, NO, UNREAD, NO).reason
        self.assertIn(BASE, missing)
        for reason in (missing, ancestor_evidence(BASE, YES, NO, YES).reason):
            self.assertIn("取得が要る", reason)

    def test_pull_requests(self):
        """AC-02、規範 §3: 統合済み、既定のブランチ、対象のリポジトリ、先頭のコミットの4つが、すべて合う PR だけを証拠とする。"""
        good = AssociatedPull(12, True, "main", "OWNER/Repo", TIP)
        for pull, proves in ((good, True), (replace(good, merged=False), False), (replace(good, base="release"), False),
                             (replace(good, base="Main"), False), (replace(good, base_repository="other/repo"), False),
                             (replace(good, head=OTHER), False)):
            with self.subTest(pull=pull):
                self.assertEqual(pull_evidence(Listing((pull,)), "owner/repo", "main", TIP), Reading((12,) if proves else ()))
                partial = pull_evidence(Listing((pull,), "2ページ目"), "owner/repo", "main", TIP)
                self.assertEqual(partial, Reading((12,)) if proves else Reading(reason="2ページ目"))
        several = Listing((good, replace(good, number=3), good, replace(good, number=1, merged=False)))
        self.assertEqual(pull_evidence(several, "owner/repo", "main", TIP), Reading((3, 12)))

    def test_commits_that_are_not_in_the_base(self):
        """AC-03、規範 §3: 件数と、新しい順に10件までの ID を示す。読めなくても、統合していないことは変えない。"""
        absent = Evidence(NO, Reading(()))
        commits = tuple(f"{index:040x}" for index in range(12))
        for count in (10, 11, 12):
            verdict = self.judge(evidence=absent, unmerged=Reading(commits[:count]))
            text = self.message(verdict.unsafe)
            self.assertIn(f"{count}件ある: {'、'.join(commits[:10])}", text)
            self.assertNotIn(f"、{commits[10]}", text)
            self.assertEqual("ほか" in text, count > 10)
            document = as_document(CleanupOutcome("feat/x", "owner/repo", SOURCE, TIP, verdict))
            self.assertEqual(document["unmerged"], {"count": count, "commits": list(commits[:10])})
        for unread in (UNREAD, None):
            verdict = self.judge(evidence=absent, unmerged=unread)
            self.assert_codes(verdict, ("NOT-MERGED",))
            self.assertIsNone(verdict.unmerged)
            self.assertIn("一覧は読めない", self.message(verdict.unsafe))


class WorktreeTests(JudgeCase):
    def test_clean_worktrees(self):
        """AC-07、AC-10: 変更のないワークツリーは、消してよいことを妨げない。場所の順に並べる。"""
        verdict = self.judge(worktrees=(replace(WORKTREE, path="/work/b"), MAIN, WORKTREE), places=("/work", "/work/b", "/work/wt"))
        self.assert_codes(verdict)
        self.assertEqual([worktree.path for worktree in verdict.worktrees], ["/work", "/work/b", "/work/wt"])

    def test_every_kind_of_change(self):
        """AC-04: 索引、作業ツリー、追跡していないファイル、競合、途中の操作のどれか1つでも、メインの作業ツリーでも、理由とする。"""
        operations = ("merge", "rebase", "cherry-pick", "revert", "sequencer", "bisect")
        cases = [(Changes(**{name: 2}), f"{text} 2") for name, text in (
            ("staged", "索引の変更"), ("unstaged", "作業ツリーの変更"), ("untracked", "追跡していないファイル"), ("unmerged", "競合"))]
        cases += [(Changes(in_progress=(name,)), f"途中の操作 {name}") for name in operations]
        for (changes, text), base in itertools.product(cases, (WORKTREE, MAIN)):
            with self.subTest(changes=changes, main=base.main):
                verdict = self.judge(worktrees=(replace(base, changes=Reading(changes)),))
                self.assert_codes(verdict, ("CHANGES",))
                self.assertIn(text, self.message(verdict.unsafe))
                self.assertIn(f"`{base.path}`", self.message(verdict.unsafe))

    def test_locked(self):
        for base in (WORKTREE, MAIN):
            self.assert_codes(self.judge(worktrees=(replace(base, locked=True),)), ("WORKTREE-LOCKED",))
        self.assert_codes(self.judge(worktrees=(replace(WORKTREE, locked=None),)))  # 分からない理由は、一覧の側で示す

    def test_nested(self):
        """規範 §4: 中に、ほかのワークツリーの場所がある場合。名前の初めが同じだけの場所と、メインの作業ツリーでは、当てない。"""
        for places, nested in ((("/work/wt/inner",), True), (("/work/wt/a/b", "/work/wt"), True), (("/work/wt2", "/work", "/work/wt"), False), ((), False)):
            with self.subTest(places=places):
                self.assert_codes(self.judge(worktrees=(WORKTREE,), places=places), ("WORKTREE-NESTED",) if nested else ())
        self.assert_codes(self.judge(worktrees=(MAIN,), places=("/work", "/work/wt")))
        self.assertIn("/work/wt/a", self.message(self.judge(worktrees=(WORKTREE,), places=("/work/wt/a",)).unsafe))
        self.assert_codes(self.judge(worktrees=(replace(WORKTREE, path="/"),), places=("/", "/a")), ("WORKTREE-NESTED",))

    def test_each_unread_part(self):
        """AC-09、AC-10: 状態のどれか1つを読めなければ、確かめられないとする。同じ理由は1件にまとめる。"""
        for name, base in itertools.product(("changes", "hidden", "ignored", "inside", "modules"), (WORKTREE, MAIN)):
            with self.subTest(name=name, main=base.main):
                verdict = self.judge(worktrees=(replace(base, **{name: UNREAD}),))
                self.assert_codes(verdict, (), ("WORKTREE-UNRESOLVED",))
                self.assertIn("読めない理由", self.message(verdict.unresolved))
        self.assert_codes(self.judge(worktrees=(UsedWorktree(None),)), (), ("WORKTREE-UNRESOLVED",))
        verdict = self.judge(doubts=("一覧を読めない",))
        self.assert_codes(verdict, (), ("WORKTREE-UNRESOLVED",))
        self.assertIn("一覧を読めない", self.message(verdict.unresolved))

    def test_hidden_files(self):
        """AC-09: 変更を見ない指定のファイルがあれば、変更の有無を確かめられない。"""
        for base in (WORKTREE, MAIN):
            verdict = self.judge(worktrees=(replace(base, hidden=Reading(3)),))
            self.assert_codes(verdict, (), ("HIDDEN-FILES",))
            self.assertIn("3件", self.message(verdict.unresolved))

    def test_ignored_files(self):
        """AC-05、規範 §4: 件数と、10件までのパスを示し、人の確認を求める。メインの作業ツリーでは求めない。"""
        names = tuple(f"build{index:02}/" for index in range(12))
        for count in (1, 10, 11):
            verdict = self.judge(worktrees=(replace(WORKTREE, ignored=Reading(names[:count])),))
            self.assert_codes(verdict, (), (), ("IGNORED-FILES",))
            text = self.message(verdict.confirmations)
            self.assertIn(f"{count}件が失われる", text)
            self.assertEqual([name in text for name in names], [index < min(count, 10) for index in range(12)])
            self.assertEqual("ほか1件" in text, count == 11)
        self.assert_codes(self.judge(worktrees=(replace(MAIN, ignored=Reading(names)),)))

    def test_submodules(self):
        """規範 §4: 取り出したサブモジュールか、`modules/` の中身のどちらかがあれば、確認を求める。メインの作業ツリーでは求めない。"""
        for populated, modules, parts in ((2, False, ("2件",)), (0, True, ("取り外したもの",)), (2, True, ("2件", "取り外したもの"))):
            verdict = self.judge(worktrees=(replace(WORKTREE, inside=Reading(Inside(populated=populated)), modules=Reading(modules)),))
            self.assert_codes(verdict, (), (), ("SUBMODULES",))
            for part in parts:
                self.assertIn(part, self.message(verdict.confirmations))
        self.assert_codes(self.judge(worktrees=(replace(MAIN, inside=Reading(Inside(populated=2, repositories=1)), modules=Reading(True)),)))

    def test_files_in_the_place_of_a_submodule(self):
        """AC-04、規範 §4: 取り出していないサブモジュールの場所の中身。メインの作業ツリーでも同じとする。"""
        for base in (WORKTREE, MAIN):
            verdict = self.judge(worktrees=(replace(base, inside=Reading(Inside(filled=3))),))
            self.assert_codes(verdict, ("SUBMODULE-FILES",))
            self.assertIn("3件", self.message(verdict.unsafe))

    def test_places_that_cannot_be_read(self):
        """AC-09、規範 §4: 一部の場所だけを読めない場合。ほかの場所で見つけたものも示す。"""
        for inside, text in ((Inside(unread_submodules=2), "サブモジュールの場所が2件"), (Inside(unread_directories=1), "ディレクトリが1件")):
            verdict = self.judge(worktrees=(replace(WORKTREE, inside=Reading(inside)),))
            self.assert_codes(verdict, (), ("WORKTREE-UNRESOLVED",))
            self.assertIn(text, self.message(verdict.unresolved))
        verdict = self.judge(worktrees=(replace(WORKTREE, inside=Reading(Inside(1, 1, 1, 1, 1))),))
        self.assert_codes(verdict, ("SUBMODULE-FILES",), ("WORKTREE-UNRESOLVED",) * 2, ("NESTED-REPOSITORY", "SUBMODULES"))

    def test_nested_repositories(self):
        verdict = self.judge(worktrees=(replace(WORKTREE, inside=Reading(Inside(repositories=2))),))
        self.assert_codes(verdict, (), (), ("NESTED-REPOSITORY",))
        self.assertIn("2件", self.message(verdict.confirmations))

    def test_current_worktree(self):
        """規範 §4: 確認を実行したワークツリーなら、確認を求める。メインの作業ツリーでは求めない。"""
        self.assert_codes(self.judge(worktrees=(replace(WORKTREE, current=True),)), (), (), ("CURRENT-WORKTREE",))
        self.assert_codes(self.judge(worktrees=(replace(MAIN, current=True),)))


class OtherConditionTests(JudgeCase):
    def test_default_branch(self):
        """AC-06、規範 §5: 大文字と小文字の違いを除いて、既定のブランチと同じ名前。"""
        for name, codes in (("main", ("BRANCH-DEFAULT",)), ("MAIN", ("BRANCH-DEFAULT",)), ("main2", ()), ("feat/main", ())):
            self.assert_codes(self.judge(replace(QUESTION, name=name)), codes)

    def test_changes_while_reading(self):
        """規範 §5: 先頭と起点の、始めと終わりの違い。終わりを読めない場合も同じとする。"""
        for changes, part in (({"last_tip": Reading(OTHER)}, "対象のブランチの先頭"), ({"last_base": Reading(OTHER)}, "起点"),
                              ({"last_tip": UNREAD}, "終わりの対象のブランチの先頭"), ({"last_base": UNREAD}, "終わりの起点")):
            verdict = self.judge(**changes)
            self.assert_codes(verdict, (), ("STATE-CHANGED",))
            self.assertIn(part, self.message(verdict.unresolved))
        both = self.judge(last_tip=Reading(OTHER), last_base=Reading(OTHER))
        self.assertIn("対象のブランチの先頭、起点", self.message(both.unresolved))

    def test_priority_of_the_reasons(self):
        """AC-10: 両方の理由があれば `unsafe`（1）。確かめられない理由だけなら3、どちらもなければ、確認が要っても0とする。"""
        changed = replace(WORKTREE, changes=Reading(Changes(staged=1)), hidden=UNREAD, ignored=Reading((".env",)))
        for worktree, status, code, required in (
            (changed, "unsafe", 1, True), (replace(changed, changes=Reading(Changes())), "unresolved", 3, True),
            (replace(changed, changes=Reading(Changes()), hidden=Reading(0)), "safe", 0, True), (WORKTREE, "safe", 0, False),
        ):
            document = as_document(CleanupOutcome("feat/x", "owner/repo", SOURCE, TIP, self.judge(worktrees=(worktree,))))
            self.assertEqual((document["status"], EXIT_CODES[document["status"]]), (status, code))
            self.assertIs(document["confirmation"]["required"], required)
        self.assertEqual([bool(document[name]) for name in ("unsafe", "unresolved")], [False, False])
        self.assertEqual(EXIT_CODES["invalid"], 4)

    def test_reasons_are_ordered_without_duplicates(self):
        """規範 §6: `code`、`message` の順に並べ、重複を除く。"""
        verdict = self.judge(worktrees=(replace(WORKTREE, path="/b", locked=True), replace(WORKTREE, path="/a", locked=True, changes=UNREAD, hidden=UNREAD)),
                             evidence=Evidence(NO, Reading(())), unmerged=Reading((TIP,)), doubts=("x", "x"))
        self.assert_codes(verdict, ("NOT-MERGED", "WORKTREE-LOCKED", "WORKTREE-LOCKED"), ("WORKTREE-UNRESOLVED", "WORKTREE-UNRESOLVED"))
        self.assertLess(verdict.unsafe[1].message, verdict.unsafe[2].message)


KEYS = ["schemaVersion", "operation", "status", "repository", "source", "branch", "base", "confirmation", "evidence", "unmerged",
        "worktrees", "unsafe", "unresolved", "notices", "errors"]


class RenderTests(JudgeCase):
    def outcome(self, **changes: object) -> CleanupOutcome:
        return CleanupOutcome("feat/x", "owner/repo", SOURCE, TIP, self.judge(**changes))

    def test_document(self):
        """AC-02、AC-07、AC-08、規範 §6: キーと並び、証拠、ワークツリー、確かめていないこと。"""
        changed = replace(WORKTREE, current=True, locked=True, ignored=Reading((".env", "build/")),
                          changes=Reading(Changes(1, 2, 3, 4, ("rebase", "bisect"))))
        document = as_document(self.outcome(evidence=Evidence(YES, Reading((3, 12))), worktrees=(MAIN, changed)))
        self.assertEqual(list(document), KEYS)
        self.assertEqual((document["schemaVersion"], document["operation"], document["repository"]), ("1.0", "cleanup-check", "owner/repo"))
        self.assertEqual(document["source"], {"kind": "default-branch", "path": ".github/bitz-github.toml", "branch": "main", "commit": BASE})
        self.assertEqual(document["branch"], {"name": "feat/x", "commit": TIP})
        self.assertEqual(document["base"], {"branch": "main", "commit": BASE})
        self.assertEqual(document["evidence"], {"ancestor": True, "pullRequests": [3, 12]})
        self.assertIsNone(document["unmerged"])
        self.assertEqual([list(entry) for entry in document["worktrees"]], [["path", "main", "current", "locked", "changes", "ignored"]] * 2)
        self.assertEqual(document["worktrees"][0], {"path": "/work", "main": True, "current": False, "locked": False, "ignored": 0, "changes": {
            "staged": 0, "unstaged": 0, "untracked": 0, "unmerged": 0, "inProgress": []}})
        self.assertEqual(document["worktrees"][1], {"path": "/work/wt", "main": False, "current": True, "locked": True, "ignored": 2, "changes": {
            "staged": 1, "unstaged": 2, "untracked": 3, "unmerged": 4, "inProgress": ["rebase", "bisect"]}})
        self.assertEqual(list(document["confirmation"]), ["required", "reasons"])
        for reason in (*document["unsafe"], *document["confirmation"]["reasons"]):
            self.assertEqual(list(reason), ["code", "message"])
        notices = "".join(document["notices"])
        for word in ("誰が作ったか", "リモートのブランチ", "stash", "ブランチに入れなかったコミット"):
            self.assertIn(word, notices)
        self.assertEqual((len(document["notices"]), document["errors"]), (4, []))

    def test_unread_values_are_null(self):
        document = as_document(self.outcome(evidence=Evidence(UNREAD, UNREAD), worktrees=(UsedWorktree(None, locked=None),)))
        self.assertEqual(document["evidence"], {"ancestor": None, "pullRequests": None})
        self.assertEqual(document["worktrees"], [{"path": None, "main": False, "current": False, "locked": None, "changes": None, "ignored": None}])
        self.assertEqual(as_document(self.outcome(evidence=Evidence(NO, Reading(())), unmerged=UNREAD))["evidence"],
                         {"ancestor": False, "pullRequests": []})

    def test_without_a_verdict(self):
        """規範 §1、§6: ブランチを読めなければ、人の確認の要否も分からないとする。"""
        for code, status in (("BRANCH-NOT-FOUND", "invalid"), ("GIT-UNRESOLVED", "unresolved")):
            outcome = CleanupOutcome("nope", "owner/repo", SOURCE, problems=(Problem(code, None, "理由"),))
            document = as_document(outcome)
            self.assertEqual(list(document), KEYS)
            self.assertEqual((document["status"], document["branch"]["commit"]), (status, None))
            self.assertEqual(document["confirmation"], {"required": None, "reasons": []})
            self.assertEqual(document["evidence"], {"ancestor": None, "pullRequests": None})
            self.assertEqual([document[name] for name in ("unmerged", "worktrees", "unsafe", "unresolved")], [None, [], [], []])
            self.assertEqual(len(document["notices"]), 4)
            self.assertEqual(document["errors"], [{"code": code, "key": None, "message": "理由"}])
            text = render(outcome, "text").splitlines()
            self.assertEqual(text[1], "人の確認: 要るかを確かめられない")
            self.assertIn(f"  {code}: 理由", text)

    def test_text(self):
        """規範 §1、§7: 人の確認の要否を、`status` のすぐ後に示す。続きも、決められた順に並べる。"""
        ignored = replace(WORKTREE, current=True, locked=True, hidden=Reading(1), ignored=Reading((".env",)), changes=Reading(Changes(untracked=1)))
        lines = render(self.outcome(worktrees=(ignored, replace(MAIN, changes=UNREAD, ignored=UNREAD))), "text").splitlines()
        self.assertTrue(lines[0].startswith("状態: unsafe"))
        self.assertTrue(lines[1].startswith("人の確認: 要る"))
        self.assertIn("feat/x", lines[2])
        self.assertIn(TIP, lines[2])
        self.assertEqual(lines[3], "統合の証拠: 履歴 ない、統合済みの PR 12")
        order = [next(index for index, line in enumerate(lines) if word in line) for word in (
            "WORKTREE-LOCKED", "HIDDEN-FILES", "IGNORED-FILES", "対象のブランチを使うワークツリー:", "確かめていないこと:")]
        self.assertEqual(order, sorted(order))
        self.assertIn("  ワークツリー `/work/wt`（確認を実行した場所、ロックされている、コミットしていない変更: 索引の変更 0、作業ツリーの変更 0、"
                      "追跡していないファイル 1、競合 0、無視されるファイル: 1件）", lines)
        self.assertIn("  メインの作業ツリー `/work`（コミットしていない変更: 確かめられない、無視されるファイル: 確かめられない）", lines)
        for word in ("git branch", "git worktree remove", "rm "):
            self.assertNotIn(word, "\n".join(lines))

    def test_text_of_a_safe_result(self):
        for changes, second, evidence in (
            ({}, "人の確認: この確認では、要る理由がない", "履歴 ない、統合済みの PR 12"),
            ({"evidence": Evidence(YES, UNREAD)}, "人の確認: 要る。確認なしに消さない", "履歴 ある、統合済みの PR 確かめられない"),
            ({"evidence": Evidence(UNREAD, Reading((1, 2)))}, "人の確認: この確認では、要る理由がない", "履歴 確かめられない、統合済みの PR 1、2"),
        ):
            lines = render(self.outcome(**changes), "text").splitlines()
            self.assertTrue(lines[0].startswith("状態: safe"))
            self.assertEqual((lines[1], lines[3]), (second, f"統合の証拠: {evidence}"))
            self.assertIn("  見つからない", lines)

    def test_harmless_output(self):
        """規範 §6、01 §5.3: 名前とパスの制御文字と、双方向の制御文字を、無害な表記に替える。"""
        bad = "x\x1b[2J\u202e\n"
        verdict = self.judge(worktrees=(replace(WORKTREE, path=f"/{bad}", ignored=Reading((bad,))),))
        outcome = CleanupOutcome(bad, "owner/repo", SOURCE, TIP, verdict)
        for output_format in ("json", "text"):
            output = render(outcome, output_format)
            self.assertTrue(output.endswith("\n") and not output.endswith("\n\n"))
            self.assertNotRegex(output.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
        self.assertEqual(json.loads(render(outcome, "json"))["worktrees"][0]["path"], f"/{bad}")
        self.assertIn("`x\\x1b[2J\\u202e\\x0a`", output)

    def test_no_reading_is_shown_as_a_value(self):
        self.assertIsNone(as_document(self.outcome(worktrees=(replace(WORKTREE, ignored=NOT_READ),)))["worktrees"][0]["ignored"])


if __name__ == "__main__":
    unittest.main()
