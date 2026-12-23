"""作業を始める前の確認の判定と表示の単体試験（REQ-020 AC-02〜AC-11、規範 03 §1、§3〜§7）。"""

from dataclasses import replace
import json
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github import startrender, startrules  # noqa: E402
from bitz_github.gitoutput import Changes  # noqa: E402
from bitz_github.naming import NameRules, Reason  # noqa: E402
from bitz_github.problem import EXIT_CODES, Problem  # noqa: E402
from bitz_github.reading import Listing, Reading  # noqa: E402
from bitz_github.render import DEFAULT_BRANCH_SOURCE, Source  # noqa: E402
from bitz_github.startrender import NOTICES, StartOutcome, render  # noqa: E402
from bitz_github.startrules import LocalState, Placement, Question, Verdict, judge  # noqa: E402
from bitz_github.target import Remote  # noqa: E402

HEAD, OLD, OLDER = "a" * 40, "b" * 40, "c" * 40
UNREAD = Reading(reason="理由")
FINE = Placement(Reading(), Reading(True))
QUESTION = Question("feat/x", "Owner/Repo", "main", HEAD, NameRules(("feat/",), "kebab"), "when-needed", ".worktrees")
STATE = LocalState(Reading(True), Listing(("main",)), Reading((Remote("origin", "git@github.com:owner/repo.git"),)),
                   Reading({"origin": HEAD}), Reading(Changes()), None, Reading(0))
GITHUB = Listing(("main", "other"))
DIRTY = Reading(Changes(untracked=1))


def decide(question: Question = QUESTION, github: Listing = GITHUB, **state: object) -> Verdict:
    return judge(question, github, replace(STATE, **state))


class JudgeCase(unittest.TestCase):
    def assert_verdict(self, verdict: Verdict, blocked: tuple = (), unresolved: tuple = (), start: object = "current") -> None:
        self.assertEqual([reason.code for reason in verdict.blocked], list(blocked), verdict)
        self.assertEqual([reason.code for reason in verdict.unresolved], list(unresolved), verdict)
        self.assertEqual(verdict.start_in, start, verdict)
        self.assertEqual(verdict.status, "blocked" if blocked else "unresolved" if unresolved else "ready")


class NameTests(JudgeCase):
    def test_ready(self):
        self.assert_verdict(decide())

    def test_clashes_in_both_places(self):
        """AC-03: 手元と GitHub の両方を調べ、どこにあるかを分けて示す。"""
        verdict = decide(github=Listing(("Feat/X", "feat/x/y")), branches=Listing(("feat/x",)))
        self.assert_verdict(verdict, ("NAME-CONFLICT", "NAME-EXISTS", "NAME-EXISTS"))
        self.assertEqual(sorted("GitHub" in reason.message for reason in verdict.blocked), [False, True, True])

    def test_invalid_name_is_not_compared(self):
        """規範 §3: `NAME-INVALID` なら、衝突を調べない。読めない一覧も、確かめられない理由にしない。"""
        for question, valid in ((QUESTION, False), (replace(QUESTION, name="HEAD", rules=NameRules()), True)):
            verdict = judge(question, Listing((question.name,), "途中"),
                            replace(STATE, valid_name=Reading(valid), branches=Listing(reason="理由")))
            self.assert_verdict(verdict, ("NAME-INVALID",))

    def test_unread_branches(self):
        """AC-09、規範 §3: 一覧を最後まで読めず、読めた範囲に当たるものがなければ、確かめられないとする。"""
        self.assert_verdict(decide(github=Listing(("main",), "2ページ目")), (), ("NAME-UNRESOLVED",))
        self.assert_verdict(decide(github=Listing(("feat/x",), "2ページ目")), ("NAME-EXISTS",))
        self.assert_verdict(decide(github=Listing(("feat",), "2ページ目")), ("NAME-CONFLICT",))
        self.assert_verdict(decide(branches=Listing(reason="理由")), (), ("NAME-UNRESOLVED",))
        self.assert_verdict(decide(github=Listing((), "x"), branches=Listing(reason="理由")), (), ("NAME-UNRESOLVED", "NAME-UNRESOLVED"))
        # 手元で当たっても、GitHub を読めないことは変わらない
        self.assert_verdict(decide(github=Listing((), "x"), branches=Listing(("feat/x",))), ("NAME-EXISTS",), ("NAME-UNRESOLVED",))

    def test_unread_validity(self):
        """AC-09: 名前の正しさを確かめられなくても、残りの規則と衝突を調べる。"""
        verdict = decide(replace(QUESTION, name="feat/X"), Listing(("feat/x",)), valid_name=UNREAD)
        self.assert_verdict(verdict, ("NAME-EXISTS", "NAME-STYLE"), ("NAME-UNRESOLVED",))


class BaseTests(JudgeCase):
    """AC-04、規範 §4。"""

    REMOTES = Reading((Remote("z", "https://github.com/OWNER/repo"), Remote("fork", "https://github.com/me/repo"),
                       Remote("a", "ssh://git@github.com/owner/repo.git"), Remote("local", "/srv/x")))

    def test_one_of_several_remotes_is_enough(self):
        verdict = decide(remotes=self.REMOTES, tracked=Reading({"z": HEAD, "a": OLD}))
        self.assert_verdict(verdict)
        self.assertEqual([(base.remote, base.commit) for base in verdict.bases], [("a", OLD), ("z", HEAD)])

    def test_outdated(self):
        """AC-04: 両方のコミットの ID と、取得が要るリモートを示す。フォークのリモートは数えない。"""
        verdict = decide(remotes=self.REMOTES, tracked=Reading({"z": OLDER, "a": OLD, "fork": HEAD}))
        self.assert_verdict(verdict, ("BASE-OUTDATED",))
        for part in (HEAD, OLD, OLDER, "`git fetch a`", "`git fetch z`"):
            self.assertIn(part, verdict.blocked[0].message)
        self.assertNotIn("fork", verdict.blocked[0].message)

    def test_missing(self):
        verdict = decide(tracked=Reading({}))
        self.assert_verdict(verdict, ("BASE-MISSING",))
        self.assertIn("`git fetch origin`", verdict.blocked[0].message)
        self.assertIn(HEAD, verdict.blocked[0].message)
        self.assertEqual([(base.remote, base.commit) for base in verdict.bases], [("origin", None)])
        for remotes in ((), (Remote("fork", "https://github.com/me/repo"),), (Remote("x", "git@work:other/repo"),)):
            verdict = decide(remotes=Reading(remotes), tracked=Reading({}))
            self.assert_verdict(verdict, ("BASE-MISSING",))
            self.assertIn("Owner/Repo", verdict.blocked[0].message)

    def test_unread(self):
        """AC-09: リモートか参照を読めなければ、確かめられないとする。"""
        for state in ({"remotes": UNREAD}, {"tracked": UNREAD}, {"remotes": Reading((Remote("x", None),))}):
            with self.subTest(state=state):
                self.assert_verdict(decide(**state), (), ("BASE-UNRESOLVED",))
        found = decide(remotes=Reading((Remote("x", None), Remote("origin", "https://github.com/owner/repo"))))
        self.assert_verdict(found)

    def test_alias_remotes(self):
        """規範 §4: 別名のリモートは、起点が先頭と等しければ確かめられたとし、等しくなければ確かめられないとする。"""
        alias, target = Remote("work", "git@github-work:OWNER/repo.git"), Remote("origin", "https://github.com/owner/repo")
        unknown = Remote("nourl", None)
        cases = (
            # リモート、手元の起点、始められない理由、確かめられない理由
            ((alias,), {"work": HEAD}, (), ()), ((alias,), {"work": OLD}, (), ("BASE-UNRESOLVED",)),
            ((alias,), {}, (), ("BASE-UNRESOLVED",)),
            ((alias, target), {"work": HEAD, "origin": OLD}, (), ()), ((alias, target), {"work": OLD, "origin": HEAD}, (), ()),
            ((alias, target), {"work": OLD, "origin": OLDER}, ("BASE-OUTDATED",), ()),
            ((alias, target), {"origin": OLDER}, ("BASE-OUTDATED",), ()),
            ((alias, target), {"work": OLD}, (), ("BASE-UNRESOLVED",)), ((alias, target), {}, (), ("BASE-UNRESOLVED",)),
            ((unknown, target), {"origin": HEAD}, (), ()), ((unknown, target), {"origin": OLD}, ("BASE-OUTDATED",), ()),
            ((unknown, target), {}, (), ("BASE-UNRESOLVED",)), ((unknown, alias), {"work": OLD}, (), ("BASE-UNRESOLVED",)),
        )
        for remotes, tracked, blocked, unresolved in cases:
            with self.subTest(remotes=[remote.name for remote in remotes], tracked=tracked):
                verdict = decide(remotes=Reading(remotes), tracked=Reading(tracked))
                self.assert_verdict(verdict, blocked, unresolved)
                shown = {base.remote: base.commit for base in verdict.bases}
                self.assertEqual(shown, {remote.name: tracked.get(remote.name) for remote in remotes if remote.url is not None})
                for reason in verdict.unresolved:
                    self.assertIn("取得が要るかもしれない" if alias not in remotes else "が要るかもしれない", reason.message)
                    self.assertIn(HEAD, reason.message)
        outdated = decide(remotes=Reading((alias, target)), tracked=Reading({"work": OLD, "origin": OLDER})).blocked[0].message
        self.assertNotIn(OLD, outdated)  # 対象を指すと分かるリモートだけを、古いと示す
        self.assertNotIn("git fetch work", outdated)

    def test_remote_named_like_a_url_is_not_shown(self):
        name = "https://alice:pw@github.com/owner/repo"
        verdict = decide(remotes=Reading((Remote(name, "https://github.com/owner/repo"),)), tracked=Reading({name: OLD}))
        self.assertNotIn("alice", verdict.blocked[0].message)
        self.assertIn("取得", verdict.blocked[0].message)


class StartPlaceTests(JudgeCase):
    """AC-05〜AC-08、規範 §5: `worktree.use` の3つの値と、変更の有無と、読めない場合の組合せ。"""

    def test_combinations(self):
        clean = Reading(Changes())
        cases = (
            # use、変更、始める場所、始められない理由、確かめられない理由
            ("when-needed", clean, "current", (), ()), ("when-needed", DIRTY, "worktree", (), ()),
            ("when-needed", UNREAD, None, (), ("CHANGES-UNRESOLVED",)),
            ("always", clean, "worktree", (), ()), ("always", DIRTY, "worktree", (), ()),
            ("always", UNREAD, "worktree", (), ("CHANGES-UNRESOLVED",)),
            ("never", clean, "current", (), ()), ("never", DIRTY, "worktree", ("WORKTREE-NOT-ALLOWED",), ()),
            ("never", UNREAD, None, (), ("CHANGES-UNRESOLVED",)),
        )
        for use, changes, start, blocked, unresolved in cases:
            with self.subTest(use=use, changes=changes):
                question = replace(QUESTION, use=use)
                self.assert_verdict(decide(question, changes=changes, placement=FINE), blocked, unresolved, start)
                # 読むかどうかの判断も、同じ組合せで決まる
                place = startrules.start_place(use, changes)
                self.assertEqual(place, start)
                self.assertEqual(startrules.needs_placement(use, place), start == "worktree" and use != "never")

    def test_every_kind_of_change_needs_a_worktree(self):
        """AC-05: 索引、作業ツリー、追跡していないファイル、競合、途中の操作のどれか1つでも、変更とする。"""
        for changes in (Changes(staged=1), Changes(unstaged=1), Changes(untracked=1), Changes(unmerged=1),
                        Changes(in_progress=("merge",))):
            verdict = decide(changes=Reading(changes), placement=FINE)
            self.assert_verdict(verdict, start="worktree")
            self.assertEqual(verdict.changes, changes)

    def test_placement(self):
        """AC-08、AC-09: 置き場所の理由。まだないディレクトリは、問題にしない。"""
        cases = (
            (Placement(Reading("`.worktrees` がディレクトリでない"), Reading(True)), ("WORKTREE-DIRECTORY",), ()),
            (Placement(Reading(), Reading(False)), ("WORKTREE-NOT-IGNORED",), ()),
            (Placement(Reading("x"), Reading(False)), ("WORKTREE-DIRECTORY", "WORKTREE-NOT-IGNORED"), ()),
            (Placement(Reading(), UNREAD), (), ("WORKTREE-UNRESOLVED",)), (Placement(UNREAD, Reading(True)), (), ("WORKTREE-UNRESOLVED",)),
            (Placement(UNREAD, UNREAD), (), ("WORKTREE-UNRESOLVED",)), (None, (), ("WORKTREE-UNRESOLVED",)),
        )
        for placement, blocked, unresolved in cases:
            with self.subTest(placement=placement):
                verdict = decide(replace(QUESTION, directory="a/b"), changes=DIRTY, placement=placement)
                self.assert_verdict(verdict, blocked, unresolved, "worktree")
                self.assertIn("a/b", (verdict.blocked + verdict.unresolved)[0].message)

    def test_placement_is_ignored_when_it_is_not_used(self):
        self.assert_verdict(decide(placement=Placement(Reading("x"), Reading(False))))


class StatusTests(JudgeCase):
    def test_exit_codes(self):
        """AC-10: 始められない理由があれば1、なくて確かめられない理由があれば3、どちらもなければ0とする。"""
        reason = (Reason("X", "x"),)
        for blocked, unresolved, code in (((), (), 0), (reason, (), 1), ((), reason, 3), (reason, reason, 1)):
            self.assertEqual(EXIT_CODES[Verdict("current", (), None, blocked, unresolved).status], code)

    def test_every_check_continues(self):
        """規範 §1: 理由が見つかっても残りを続け、`code`、`message` の順に並べる。"""
        verdict = decide(replace(QUESTION, name="docs/X", use="always"), Listing(("docs", "DOCS/x")),
                         branches=Listing(reason="理由"), tracked=Reading({"origin": OLD}), changes=UNREAD,
                         placement=Placement(Reading(), Reading(False)))
        self.assert_verdict(verdict, ("BASE-OUTDATED", "NAME-CONFLICT", "NAME-EXISTS", "NAME-PREFIX", "NAME-STYLE",
                                      "WORKTREE-NOT-IGNORED"), ("CHANGES-UNRESOLVED", "NAME-UNRESOLVED"), "worktree")

    def test_nothing_read_is_never_ready(self):
        """AC-10: 読まなかった状態を、始めてよいとしない。"""
        verdict = judge(QUESTION, Listing((), "x"), LocalState())
        self.assertEqual(verdict.status, "unresolved")
        self.assertEqual({reason.code for reason in verdict.unresolved},
                         {"NAME-UNRESOLVED", "BASE-UNRESOLVED", "CHANGES-UNRESOLVED"})


class HiddenTests(JudgeCase):
    def test_hidden_files_are_only_noticed(self):
        """規範 §6: 変更を見ない指定の件数は `notices` に示し、結果を変えない。"""
        self.assertEqual(decide().notices, ())
        for hidden, part in ((Reading(3), "3件"), (UNREAD, "確かめられない")):
            verdict = decide(hidden=hidden)
            self.assert_verdict(verdict)
            notice, = verdict.notices
            self.assertIn(part, notice)
            for output_format in ("json", "text"):
                outcome = StartOutcome("feat/x", "o/r", DEFAULT_BRANCH_SOURCE, verdict=verdict)
                self.assertIn(notice, render(outcome, output_format))
                self.assertIn(NOTICES[0], render(outcome, output_format))


class RenderTests(unittest.TestCase):
    SOURCE = Source("default-branch", ".github/bitz-github.toml", "main", HEAD)

    def outcome(self, **changes: object) -> StartOutcome:
        verdict = decide(changes=Reading(Changes(1, 2, 3, 4, ("merge", "revert"))), placement=Placement(Reading(), Reading(False)),
                         github=Listing((), "HTTP 500"))
        return replace(StartOutcome("feat/x", "Owner/Repo", self.SOURCE, "main", HEAD, "when-needed", ".worktrees", verdict), **changes)

    def test_json(self):
        """規範 §6: キーの並びと値。"""
        text = render(self.outcome(), "json")
        self.assertTrue(text.endswith("}\n") and not text.endswith("\n\n"))
        found = json.loads(text)
        self.assertEqual(list(found), ["schemaVersion", "operation", "status", "repository", "source", "branch", "base", "startIn",
                                       "worktree", "changes", "blocked", "unresolved", "notices", "errors"])
        self.assertEqual([list(found[name]) for name in ("base", "worktree", "changes")], [
            ["branch", "commit", "local"], ["use", "directory"], ["staged", "unstaged", "untracked", "unmerged", "inProgress"]])
        blocked, unresolved = found.pop("blocked"), found.pop("unresolved")
        self.assertEqual([list(reason) for reason in blocked + unresolved], [["code", "message"]] * 2)
        self.assertEqual((blocked[0]["code"], unresolved[0]["code"]), ("WORKTREE-NOT-IGNORED", "NAME-UNRESOLVED"))
        self.assertEqual(found, {
            "schemaVersion": "1.0", "operation": "start-check", "status": "blocked", "repository": "Owner/Repo",
            "source": {"kind": "default-branch", "path": ".github/bitz-github.toml", "branch": "main", "commit": HEAD},
            "branch": "feat/x", "base": {"branch": "main", "commit": HEAD, "local": [{"remote": "origin", "commit": HEAD}]},
            "startIn": "worktree", "worktree": {"use": "when-needed", "directory": ".worktrees"},
            "changes": {"staged": 1, "unstaged": 2, "untracked": 3, "unmerged": 4, "inProgress": ["merge", "revert"]},
            "notices": list(NOTICES), "errors": []})

    def test_notices_are_always_shown(self):
        """AC-11: 同時に進む作業と番号の重なりは確かめていないことを、結果によらず示す。"""
        self.assertEqual(len(NOTICES), 2)
        self.assertIn("同時に進んでいる", NOTICES[0])
        self.assertIn("番号", NOTICES[1])
        failed = self.outcome(verdict=None, problems=(Problem("INTERNAL", None, "x"),))
        ready = self.outcome(verdict=decide())
        for outcome in (self.outcome(), failed, ready):
            self.assertEqual(json.loads(render(outcome, "json"))["notices"], list(NOTICES))
            for notice in NOTICES:
                self.assertIn(notice, render(outcome, "text"))

    def test_errors(self):
        """規範 §1、§6: 方針か対象の段で終わったら、確認をせず、値は `null` か空の配列にする。"""
        for code, status in (("POLICY-NOT-FOUND", "invalid"), ("GH-UNAVAILABLE", "unresolved"), ("INTERNAL", "unresolved")):
            outcome = StartOutcome("feat/x", None, DEFAULT_BRANCH_SOURCE, problems=(Problem(code, None, "理由"),))
            found = json.loads(render(outcome, "json"))
            self.assertEqual((found["status"], found["errors"][0]["code"]), (status, code))
            self.assertEqual((found["startIn"], found["changes"], found["blocked"], found["unresolved"]), (None, None, [], []))
            self.assertEqual(found["base"], {"branch": None, "commit": None, "local": []})
            self.assertEqual(found["worktree"], {"use": None, "directory": None})
            self.assertIn(f"{code}: 理由", render(outcome, "text"))

    def test_text_order(self):
        """規範 §7: 状態、候補の名前、始める場所、直すこと、確かめられないこと、確かめていないことの順。"""
        text = render(self.outcome(), "text")
        places = [text.index(part) for part in (
            "状態: blocked", "候補の名前: feat/x", "始める場所: 別のワークツリー", "置き場所: .worktrees", "手元の起点: origin",
            "競合 4、途中の操作 merge、revert", "WORKTREE-NOT-IGNORED", "NAME-UNRESOLVED", NOTICES[0])]
        self.assertEqual(places, sorted(places))
        self.assertNotIn("git worktree add", text)

    def test_text_variants(self):
        ready = render(self.outcome(verdict=decide()), "text")
        self.assertIn("始める場所: 今の作業ツリー", ready)
        self.assertIn("コミットしていない変更: なし", ready)
        self.assertNotIn("置き場所", ready)
        unread = render(self.outcome(verdict=decide(changes=UNREAD, tracked=Reading({}))), "text")
        self.assertIn("始める場所: 決められない", unread)
        self.assertIn("コミットしていない変更: 確かめられない", unread)
        self.assertIn("手元の起点: origin なし", unread)
        self.assertNotIn("途中の操作", render(self.outcome(verdict=decide(changes=DIRTY, placement=FINE)), "text"))

    def test_text_is_harmless(self):
        """規範 §6: 引数、GitHub、手元の名前の制御文字を無害な表記に替える。URL の形のリモートの名前は示さない。"""
        name = "feat/\x1b[2J\u202e"
        remote = "https://alice:pw@example.org"
        verdict = decide(replace(QUESTION, name=name), Listing((name + "/x",)), remotes=Reading((
            Remote(remote, "https://github.com/owner/repo"),)), tracked=Reading({remote: OLD}))
        outcome = self.outcome(name=name, verdict=verdict)
        for output_format in ("text", "json"):
            text = render(outcome, output_format)
            self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
            self.assertNotIn("alice", text)
        self.assertIn("feat/\\x1b[2J\\u202e", render(outcome, "text"))
        self.assertEqual(json.loads(render(outcome, "json"))["branch"], name)
        self.assertEqual(startrender.as_document(outcome)["base"]["local"][0]["remote"], "名前が URL の形のリモート")


if __name__ == "__main__":
    unittest.main()
