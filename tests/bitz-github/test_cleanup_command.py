"""コマンド `cleanup-check` の結合試験（REQ-022 AC-01〜AC-10、規範 05）。

実際の Git と偽の `gh` を使い、実際の GitHub と通信しない。履歴の準備は、最初の1回だけ行って複写する。どの実行でも、
前後で `.git` と作業ツリーのすべてのファイルの内容と更新日時が変わらないことを確かめる。
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from unittest import mock
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import (  # noqa: E402
    CHILD_TIMEOUT, DEFAULT_PYCACHE, HEAD, OTHER_COMMIT, POLICY_FILE, REPOSITORY, SCRIPTS, SECRET, Result, ToolCase, failure, head, http,
    not_found, policy_file, repository, then,
)
from settings_replies import listed, message, page  # noqa: E402

sys.path.insert(0, str(SCRIPTS))

from bitz_github import cli  # noqa: E402

PRIVATE = "SECRET-FILE-NAME"
IDENTITY = {f"GIT_{role}_{field}": value for role in ("AUTHOR", "COMMITTER")
            for field, value in (("NAME", "Sandbox"), ("EMAIL", "sandbox@example.invalid"))}
STATUSES = {0: "safe", 1: "unsafe", 3: "unresolved", 4: "invalid"}
CLEAN = {"staged": 0, "unstaged": 0, "untracked": 0, "unmerged": 0, "inProgress": []}
KEYS = ["schemaVersion", "operation", "status", "repository", "source", "branch", "base", "confirmation", "evidence", "unmerged",
        "worktrees", "unsafe", "unresolved", "notices", "errors"]


def associated(commit: str, number: int = 1) -> str:
    return f"{REPOSITORY}/commits/{commit}/pulls?per_page=100&page={number}"


def pull(commit: str, number: int = 12, **changes: object) -> dict:
    """統合済みの PR。題名には、結果に写してはならない文字列を入れる。"""
    return {"number": number, "state": "closed", "title": SECRET, "merged_at": "2026-01-01T00:00:00Z",
            "head": {"ref": "x", "sha": commit, "repo": {"full_name": "owner/repo"}},
            "base": {"ref": "main", "sha": "0" * 40, "repo": {"full_name": "owner/repo"}}, **changes}


def snapshot(root: Path) -> dict[str, tuple]:
    """ディレクトリを含む、すべてのファイルの種類、更新日時、内容。`.git` の中も含む。"""
    found = {}
    for path in [root, *root.rglob("*")]:
        try:
            state = path.lstat()
        except PermissionError:  # 試験が権限を外したディレクトリの中
            continue
        content = path.read_bytes() if path.is_file() and not path.is_symlink() and os.access(path, os.R_OK) else b""
        found[str(path)] = (state.st_mode, state.st_mtime_ns, content)
    return found


class CleanupCase(ToolCase):
    """マージ、rebase、squash で統合したブランチなどがあり、既定のブランチの先頭まで取得したリポジトリで始める。"""

    template: Path
    commits: dict[str, str]

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        temporary = tempfile.TemporaryDirectory(prefix="bitz-github-cleanup-")
        cls.addClassCleanup(temporary.cleanup)
        cls.template = Path(temporary.name).resolve() / "template"
        cls.template.mkdir()
        clock = iter(range(1_000_000_000, 2_000_000_000, 60))  # コミットの新しい順が決まるように、日時を進める

        def git(*arguments: str) -> str:
            date = f"@{next(clock)} +0000"
            environment = {**IDENTITY, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date, "PATH": os.environ["PATH"],
                           "HOME": temporary.name, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
            return subprocess.run(["git", *arguments], cwd=cls.template, env=environment, capture_output=True, text=True,
                                  timeout=CHILD_TIMEOUT, check=True).stdout.strip()

        def commit(name: str) -> None:
            (cls.template / name).write_text(f"{name}\n", encoding="utf-8")
            git("add", "--", name)
            git("commit", "-q", "-m", name)

        git("init", "-q", "-b", "main")
        (cls.template / ".gitignore").write_text(".worktrees/\n*.log\n.env\nbuild/\n", encoding="utf-8")
        git("add", "--", ".gitignore")
        commit("tracked.txt")
        for name in ("merged", "rebased", "squashed", "open"):
            git("checkout", "-q", "-b", f"feat/{name}", "main")
            commit(f"{name}-1.txt")
            commit(f"{name}-2.txt")
        git("checkout", "-q", "main")
        commit("main-1.txt")
        git("merge", "-q", "--no-ff", "-m", "merge", "feat/merged")
        git("cherry-pick", "feat/rebased~2..feat/rebased")
        git("merge", "-q", "--squash", "feat/squashed")
        git("commit", "-q", "-m", "squash")
        git("branch", "feat/fresh")
        git("checkout", "-q", "-b", "feat/extended", "feat/rebased")
        commit("extended.txt")
        git("checkout", "-q", "main")
        git("remote", "add", "origin", "https://github.com/owner/repo.git")
        cls.commits = {ref.removeprefix("feat/"): commit for commit, ref in (
            line.split() for line in git("for-each-ref", "--format=%(objectname) %(refname:short)", "refs/heads/").splitlines())}
        cls.base = cls.commits["main"]

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(self.template, self.work, dirs_exist_ok=True)

    # ------------------------------------------------ 準備と実行

    def try_git(self, *arguments: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
        """失敗してもよい `git`（競合で止まる操作など）。サブモジュールとクローンが使えるように、もとの `PATH` で実行する。"""
        return subprocess.run([str(self.bin / "git"), "-c", "protocol.file.allow=always", *arguments], cwd=cwd or self.work, capture_output=True,
                              text=True, env=self.environment(**IDENTITY, GIT_EDITOR="true", PATH=os.environ["PATH"]), timeout=CHILD_TIMEOUT, check=False)

    def in_git(self, *arguments: str, cwd: Path | None = None) -> str:
        completed = self.try_git(*arguments, cwd=cwd)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return completed.stdout.strip()

    def commit(self, name: str, text: str = "x\n", cwd: Path | None = None) -> str:
        ((cwd or self.work) / name).write_text(text, encoding="utf-8")
        self.in_git("add", "--", name, cwd=cwd)
        self.in_git("commit", "-q", "-m", name, cwd=cwd)
        return self.in_git("rev-parse", "HEAD", cwd=cwd)

    def worktree(self, name: str = "merged", place: str = "wt", *options: str) -> Path:
        path = self.work / ".worktrees" / place
        self.git("worktree", "add", "-q", *options, str(path), f"feat/{name}")
        return path

    def wrap_git(self, cases: str) -> None:
        """実際の `git` の前に `sh` の `case` を挟む。`cases` は、引数の全体に当てる形と処理の並びとする。"""
        real = Path(shutil.which("git") or "").resolve()
        (self.bin / "git").unlink()
        (self.bin / "git").write_text(f'#!/bin/sh\ncase "$*" in {cases} esac\nexec "{real}" "$@"\n', encoding="utf-8")
        (self.bin / "git").chmod(0o755)

    def replies(self, base: str | None = None, **changes: dict) -> dict[str, dict]:
        """既定では、`rebased`、`squashed`、`merged` に統合済みの PR があり、ほかのブランチのコミットを含む PR はない。"""
        base = base or self.base
        found = {associated(commit): listed([pull(commit)] if name in ("merged", "rebased", "squashed") else [])
                 for name, commit in self.commits.items()}
        return {REPOSITORY: repository(), HEAD: head(commit=base),
                f"{REPOSITORY}/contents/{POLICY_FILE}?ref={base}": policy_file('schemaVersion = "1.0"\n'), **found, **changes}

    def run_in(self, directory: Path, *arguments: str, **environment: str) -> Result:
        return Result(subprocess.run([sys.executable, str(SCRIPTS / "github_setup.py"), "cleanup-check", *arguments], cwd=directory,
                                     env=self.environment(**environment), stdin=subprocess.DEVNULL, capture_output=True,
                                     timeout=CHILD_TIMEOUT, check=False))

    def cleanup(self, code: int, name: str = "feat/merged", *arguments: str, replies: dict | None = None, cwd: Path | None = None,
                changing: bool = False, **environment: str) -> dict:
        """実行して、終了コードと状態を確かめる。`changing` は、試験が途中で状態を変える場合に真とする。"""
        self.clear_calls()
        self.install_gh(self.replies() if replies is None else replies)
        directory = cwd or self.work
        places = [] if changing else [place for place in self.home.iterdir() if place.is_dir() and place != self.bin]
        before = [snapshot(place) for place in places]
        result = self.run_in(directory, name, "--repo", "owner/repo", "--format", "json", *arguments, **environment)
        self.assertEqual([snapshot(place) for place in places], before, "ファイルか更新日時が変わりました")
        detail = f"終了コード {result.code}\n{result.stdout}\n{result.stderr}"
        self.assertEqual((result.code, result.stderr), (code, ""), detail)
        for word in (SECRET, PRIVATE):
            self.assertNotIn(word, result.stdout)
        self.assert_planned_gets()
        document = result.document
        self.assertEqual((document["status"], list(document)), (STATUSES[code], KEYS), detail)
        self.assertIn("誰が作ったかは確かめていない", document["notices"][0])
        return document

    def assert_codes(self, document: dict, unsafe: tuple = (), unresolved: tuple = (), confirmations: tuple = ()) -> None:
        found = [[reason["code"] for reason in reasons]
                 for reasons in (document["unsafe"], document["unresolved"], document["confirmation"]["reasons"])]
        self.assertEqual(found, [list(unsafe), list(unresolved), list(confirmations)], document)
        self.assertIs(document["confirmation"]["required"], bool(confirmations))

    def only_worktree(self, document: dict) -> dict:
        worktree, = document["worktrees"]
        return worktree


class EvidenceTests(CleanupCase):
    def test_integrated_branches(self):
        """AC-02: マージ、rebase、squash で統合したブランチ。どの証拠によるかと、PR の番号を示す。"""
        for name, ancestor in (("merged", True), ("rebased", False), ("squashed", False)):
            with self.subTest(name=name):
                document = self.cleanup(0, f"feat/{name}")
                self.assert_codes(document)
                self.assertEqual(document["evidence"], {"ancestor": ancestor, "pullRequests": [12]})
                self.assertEqual(document["branch"], {"name": f"feat/{name}", "commit": self.commits[name]})
                self.assertEqual(document["base"], {"branch": "main", "commit": self.base})
                self.assertEqual((document["unmerged"], document["worktrees"], document["errors"]), (None, [], []))
        endpoints = self.endpoints()
        self.assertEqual((endpoints[-1], endpoints.count(HEAD), len(endpoints)), (HEAD, 2, 5))
        text = self.run_in(self.work, "feat/squashed", "--repo", "owner/repo").stdout.splitlines()
        self.assertTrue(text[0].startswith("状態: safe") and text[1].startswith("人の確認: "), text)

    def test_branches_without_a_pull_request(self):
        """AC-02、AC-03、規範 §3: PR のない統合。マージと、起点と同じ位置の新しいブランチは確認を求め、rebase と squash は統合していないとする。"""
        none = {associated(self.commits[name]): listed([]) for name in ("merged", "rebased", "squashed")}
        for name in ("merged", "fresh"):
            document = self.cleanup(0, f"feat/{name}", replies=self.replies(**none))
            self.assert_codes(document, (), (), ("NO-PULL-REQUEST",))
            self.assertEqual(document["evidence"], {"ancestor": True, "pullRequests": []})
        for name in ("rebased", "squashed", "open"):
            with self.subTest(name=name):
                document = self.cleanup(1, f"feat/{name}", replies=self.replies(**none))
                self.assert_codes(document, ("NOT-MERGED",))
                commits = [self.commits[name], self.git("rev-parse", f"feat/{name}~1").strip()]
                self.assertEqual(document["unmerged"], {"count": 2, "commits": commits})
                self.assertIn(f"2件ある: {'、'.join(commits)}", document["unsafe"][0]["message"])

    def test_commit_added_after_the_integration(self):
        """AC-03: 統合の後にコミットを足したブランチ。前の先頭の PR や、同じコミットを途中に含む PR を、証拠にしない。"""
        tip = self.commits["extended"]
        for pulls in ([], [pull(self.commits["rebased"])], [pull(OTHER_COMMIT)]):
            document = self.cleanup(1, "feat/extended", replies=self.replies(**{associated(tip): listed(pulls)}))
            self.assert_codes(document, ("NOT-MERGED",))
            self.assertEqual((document["evidence"], document["unmerged"]["count"]), ({"ancestor": False, "pullRequests": []}, 3))

    def test_pull_requests_that_are_not_evidence(self):
        """AC-02、AC-03: 既定でないブランチへ統合された PR、閉じただけの PR、別のリポジトリへの PR。フォークの同じコミットの PR は証拠とする。"""
        tip = self.commits["open"]
        base = pull(tip)["base"]
        for changes, proves in (
            ({"base": {**base, "ref": "release"}}, False), ({"merged_at": None}, False), ({"merged_at": None, "state": "open"}, False),
            ({"base": {**base, "repo": {"full_name": "fork/repo"}}}, False), ({"head": {"ref": "y", "sha": tip, "repo": {"full_name": "fork/repo"}}}, True),
            ({"head": {"ref": "y", "sha": tip, "repo": None}}, True), ({"base": {**base, "repo": {"full_name": "Owner/REPO"}}}, True),
        ):
            with self.subTest(changes=changes):
                document = self.cleanup(0 if proves else 1, "feat/open", replies=self.replies(**{associated(tip): listed([pull(tip, **changes)])}))
                self.assert_codes(document, () if proves else ("NOT-MERGED",))
                self.assertEqual(document["evidence"]["pullRequests"], [12] if proves else [])

    def test_unknown_commit(self):
        """規範 §2: GitHub にコミットがないと示されたら、PR もないと確かめられたものとする。ほかの422は、確かめられない。"""
        tip = self.commits["open"]
        for reply, code, codes in ((message(422, f"No commit found for SHA: {tip}"), 1, (("NOT-MERGED",),)),
                                   (message(422, "Validation Failed"), 3, ((), ("EVIDENCE-UNRESOLVED",)))):
            self.assert_codes(self.cleanup(code, "feat/open", replies=self.replies(**{associated(tip): reply})), *codes)

    def test_unread_pull_requests(self):
        """AC-09、規範 §3: 一覧を読めなければ、統合していないとはしない。履歴の証拠があれば、統合済みとし、確認を求める。"""
        for reply in (message(403), not_found(), message(500), failure(1), http(200, "{"), http(200, {}),
                      listed([{**pull(self.commits["open"], merged_at=None), "number": "1"}])):
            with self.subTest(reply=reply["stdout"][:60]):
                document = self.cleanup(3, "feat/open", replies=self.replies(**{associated(self.commits["open"]): reply}))
                self.assert_codes(document, (), ("EVIDENCE-UNRESOLVED",))
                self.assertEqual((document["evidence"], document["unmerged"]), ({"ancestor": False, "pullRequests": None}, None))
        document = self.cleanup(0, replies=self.replies(**{associated(self.commits["merged"]): message(403)}))
        self.assert_codes(document, (), (), ("NO-PULL-REQUEST",))
        self.assertIn("確かめられない（HTTP 403", document["confirmation"]["reasons"][0]["message"])

    def test_pages_of_pull_requests(self):
        """AC-09: 最後のページまで読む。途中で失敗しても、読めた範囲に証拠があれば、統合済みとする。"""
        tip = self.commits["open"]
        first, second = associated(tip), associated(tip, 2)
        self.assertEqual(second, page(first, 2))
        others = [pull(tip, number, merged_at=None) for number in range(1, 4)]
        for one, two, code in ((others, listed([pull(tip, 20)]), 0), (others, message(500), 3), (others, message(422, f"No commit found for SHA: {tip}"), 3),
                               ([*others, pull(tip, 20)], message(500), 0), (others, listed([]), 1)):
            document = self.cleanup(code, "feat/open", replies=self.replies(**{first: listed(one, more=True), second: two}))
            self.assertEqual(document["evidence"]["pullRequests"], {0: [20], 1: [], 3: None}[code])
        document = self.cleanup(3, "feat/open", replies=self.replies(**{first: listed(others, more=True), second: message(500)}))
        self.assertIn("2ページ目", document["unresolved"][0]["message"])

    def test_base_that_is_not_fetched(self):
        """AC-09: 起点のコミットが手元になければ、取得が要ることを示す。PR の証拠があれば、統合済みとする。"""
        document = self.cleanup(3, "feat/open", replies=self.replies(OTHER_COMMIT))
        self.assert_codes(document, (), ("EVIDENCE-UNRESOLVED",))
        for word in (OTHER_COMMIT, "取得が要る"):
            self.assertIn(word, document["unresolved"][0]["message"])
        self.assertEqual(document["evidence"], {"ancestor": None, "pullRequests": []})
        document = self.cleanup(0, "feat/squashed", replies=self.replies(OTHER_COMMIT))
        self.assertEqual(document["evidence"], {"ancestor": None, "pullRequests": [12]})

    def test_shallow_clone(self):
        """AC-09、規範 §3: 浅いクローンでは、祖先でないと出ても確かめられない。起点と等しければ、浅くても証拠とする。"""
        clone = self.home / "clone"
        self.in_git("clone", "-q", "--depth", "1", self.work.as_uri(), str(clone))
        self.in_git("fetch", "-q", "--depth", "1", "origin", "feat/merged:feat/merged", cwd=clone)
        self.assertEqual(self.try_git("merge-base", "--is-ancestor", "feat/merged", self.base, cwd=clone).returncode, 1)
        replies = self.replies(**{associated(self.commits["merged"]): listed([])})
        document = self.cleanup(3, cwd=clone, replies=replies)
        self.assert_codes(document, (), ("EVIDENCE-UNRESOLVED",))
        self.assertIn("浅く", document["unresolved"][0]["message"])
        self.in_git("branch", "feat/fresh", self.base, cwd=clone)
        self.assert_codes(self.cleanup(0, "feat/fresh", cwd=clone), (), (), ("NO-PULL-REQUEST",))

    def test_history_that_is_replaced(self):
        """規範 §2: 置き換えの参照と graft で、統合していないブランチが起点の祖先に見えても、統合済みとしない。"""
        tip, parent = self.commits["open"], self.in_git("rev-parse", "main~1")

        def looks_merged() -> bool:
            return self.try_git("merge-base", "--is-ancestor", "feat/open", "main").returncode == 0

        self.assertFalse(looks_merged())
        self.in_git("replace", "--graft", "main", parent, tip)
        self.assertTrue(looks_merged())
        self.assert_codes(self.cleanup(1, "feat/open"), ("NOT-MERGED",))
        self.in_git("replace", "-d", self.base)
        self.write(".git/info/grafts", f"{self.base} {parent} {tip}\n")
        self.assertTrue(looks_merged())
        document = self.cleanup(1, "feat/open")
        self.assert_codes(document, ("NOT-MERGED",))
        self.assertEqual(document["unmerged"]["count"], 2)

    def test_partial_clone_fetches_nothing(self):
        """AC-01: 部分クローンで、手元にない起点を調べても、取得しない。"""
        self.git("config", "uploadpack.allowFilter", "true")
        self.git("config", "uploadpack.allowAnySHA1InWant", "true")
        clone = self.home / "clone"
        self.in_git("clone", "-q", "--filter=blob:none", self.work.as_uri(), str(clone))
        self.in_git("branch", "feat/open", self.commits["open"], cwd=clone)
        newer = self.commit("newer.txt")
        before = snapshot(clone)
        self.assert_codes(self.cleanup(3, "feat/open", cwd=clone, replies=self.replies(newer)), (), ("EVIDENCE-UNRESOLVED",))
        self.assertEqual(snapshot(clone), before)
        self.in_git("cat-file", "-e", newer, cwd=clone)  # 対照: ふつうの `git` は、足りないコミットを取得する
        self.assertNotEqual(snapshot(clone), before)


class WorktreeTests(CleanupCase):
    def test_places(self):
        """AC-07: 使うワークツリーがない、メインの作業ツリー、追加のワークツリー、複数の場合。確認を実行した場所も示す。"""
        self.assertEqual(self.cleanup(0)["worktrees"], [])
        path = self.worktree()
        for directory, current in ((self.work, False), (path, True)):
            document = self.cleanup(0, cwd=directory)
            self.assert_codes(document, (), (), ("CURRENT-WORKTREE",) if current else ())  # 今いる場所を消さないように、確認を求める
            self.assertEqual(document["worktrees"], [
                {"path": str(path), "main": False, "current": current, "locked": False, "changes": CLEAN, "ignored": 0}])
        self.in_git("checkout", "-q", "--ignore-other-worktrees", "feat/merged")
        (self.work / "sub").mkdir()
        for directory, current in ((self.work, [True, False]), (self.work / "sub", [True, False]), (path, [False, True])):
            document = self.cleanup(0, cwd=directory)
            self.assert_codes(document, (), (), ("CURRENT-WORKTREE",) if current[1] else ())
            self.assertEqual([entry["path"] for entry in document["worktrees"]], [str(self.work), str(path)])
            self.assertEqual([entry["main"] for entry in document["worktrees"]], [True, False])
            self.assertEqual([entry["current"] for entry in document["worktrees"]], current)

    def test_worktrees_of_other_branches_are_not_used(self):
        """ほかのブランチを取り出したワークツリーと、切り離したワークツリーの変更は、対象のブランチの理由にしない。"""
        (self.worktree("open") / "new.txt").write_text("x", encoding="utf-8")
        self.in_git("worktree", "add", "-q", "--detach", str(self.work / ".worktrees/detached"), self.commits["merged"])
        self.write("new.txt", "x")
        document = self.cleanup(0)
        self.assert_codes(document)
        self.assertEqual(document["worktrees"], [])

    def test_each_kind_of_change(self):
        """AC-04: 索引、作業ツリー、追跡していないファイル。ファイルごとの件数だけを示し、名前を示さない。"""
        path = self.worktree()
        (path / PRIVATE).mkdir()
        for name in ("a", "b"):
            (path / PRIVATE / name).write_text("x", encoding="utf-8")
        for cwd in (self.work, path):
            document = self.cleanup(1, cwd=cwd)
            self.assert_codes(document, ("CHANGES",), (), ("CURRENT-WORKTREE",) if cwd == path else ())
            self.assertEqual(self.only_worktree(document)["changes"], {**CLEAN, "untracked": 2})
        self.assertIn(str(path), document["unsafe"][0]["message"])
        self.assertIn("追跡していないファイル 2", document["unsafe"][0]["message"])
        self.in_git("add", "--", f"{PRIVATE}/a", cwd=path)
        (path / "tracked.txt").write_text(PRIVATE, encoding="utf-8")
        document = self.cleanup(1)
        self.assertEqual(self.only_worktree(document)["changes"], {**CLEAN, "staged": 1, "unstaged": 1, "untracked": 1})
        text = self.run_in(self.work, "feat/merged", "--repo", "owner/repo")
        self.assertEqual((text.code, PRIVATE in text.stdout), (1, False))

    def test_changes_of_the_main_worktree(self):
        """AC-04、規範 §4: メインの作業ツリーでも、変更は調べる。無視されるファイルは、件数だけを示し、確認を求めない。"""
        self.git("checkout", "-q", "feat/merged")
        self.write(".env", "x")
        document = self.cleanup(0)
        self.assert_codes(document)
        self.assertEqual((self.only_worktree(document)["main"], self.only_worktree(document)["ignored"]), (True, 1))
        self.write("new.txt", "x")
        self.assert_codes(self.cleanup(1), ("CHANGES",))

    def test_ignored_files(self):
        """AC-05: 無視されるファイル。ディレクトリはまとめて1件とし、件数とパスを示して、人の確認を求める。"""
        path = self.worktree()
        (path / "build").mkdir()
        for name in (".env", "build/a", "build/b"):
            (path / name).write_text("x", encoding="utf-8")
        document = self.cleanup(0)
        self.assert_codes(document, (), (), ("IGNORED-FILES",))
        self.assertEqual((self.only_worktree(document)["ignored"], self.only_worktree(document)["changes"]), (2, CLEAN))
        for word in (str(path), "2件が失われる", "`.env`、`build/`"):
            self.assertIn(word, document["confirmation"]["reasons"][0]["message"])
        for index in range(12):
            (path / f"{index:02}.log").write_text("x", encoding="utf-8")
        text = self.cleanup(0)["confirmation"]["reasons"][0]["message"]
        self.assertIn("14件が失われる", text)
        self.assertIn("`.env`、`00.log`、", text)
        self.assertTrue(text.endswith("`08.log`、ほか4件"), text)

    def test_user_settings_do_not_hide_changes(self):
        """AC-04: 利用者とリポジトリの設定で、追跡していないファイルとサブモジュールの変更が隠れない。fsmonitor も起動しない。"""
        path = self.worktree()
        self.in_git("submodule", "--quiet", "add", str(self.template), "sub", cwd=path)
        self.in_git("commit", "-q", "-m", "sub", cwd=path)
        tip = self.in_git("rev-parse", "HEAD", cwd=path)
        marker, hook, settings = (self.home / name for name in ("ran", "hook", "gitconfig"))
        hook.write_text(f"#!/bin/sh\n: > '{marker}'\n", encoding="utf-8")
        hook.chmod(0o755)
        lines = "[status]\nshowUntrackedFiles = no\nshort = true\nbranch = true\nshowStash = true\n[diff]\nignoreSubmodules = all\n[color]\nui = always\n"
        settings.write_text(f"{lines}[core]\nfsmonitor = {hook}\nquotePath = true\n", encoding="utf-8")
        for name, value in (("status.showUntrackedFiles", "no"), ("diff.ignoreSubmodules", "all"), ("core.fsmonitor", str(hook))):
            self.git("config", name, value)
        replies = self.replies(**{associated(tip): listed([pull(tip)])})
        self.assert_codes(self.cleanup(0, replies=replies, GIT_CONFIG_GLOBAL=str(settings)), (), (), ("SUBMODULES",))
        (path / "sub/new.txt").write_text("x", encoding="utf-8")
        (path / "あ.txt").write_text("x", encoding="utf-8")
        document = self.cleanup(1, replies=replies, GIT_CONFIG_GLOBAL=str(settings))
        self.assert_codes(document, ("CHANGES",), (), ("SUBMODULES",))
        self.assertEqual(self.only_worktree(document)["changes"], {**CLEAN, "unstaged": 1, "untracked": 1})
        self.assertFalse(marker.exists())
        (path / "あ.txt").unlink()
        self.assertEqual(self.only_worktree(self.cleanup(1, replies=replies))["changes"], {**CLEAN, "unstaged": 1})

    def test_files_whose_changes_are_hidden(self):
        """AC-09: `assume-unchanged` と、実際にある `skip-worktree` のファイル。どちらでも、変更があることを見落とさない。"""
        path = self.worktree()
        for option in ("assume-unchanged", "skip-worktree"):
            with self.subTest(option=option):
                self.in_git("update-index", f"--{option}", "tracked.txt", cwd=path)
                (path / "tracked.txt").write_text("changed\n", encoding="utf-8")
                document = self.cleanup(3)
                self.assert_codes(document, (), ("HIDDEN-FILES",))
                self.assertIn("1件", document["unresolved"][0]["message"])
                self.in_git("update-index", f"--no-{option}", "tracked.txt", cwd=path)
                self.assert_codes(self.cleanup(1), ("CHANGES",))

    def test_sparse_checkout_is_not_hidden(self):
        """REQ-022 Verification: sparse checkout で取り出していないだけのファイルは、変更を見ない指定に数えない。"""
        path = self.worktree()
        (path / "far").mkdir()
        tip = self.commit("far/a.txt", cwd=path)
        self.in_git("sparse-checkout", "set", "--cone", "near", cwd=path)
        self.assertFalse((path / "far").exists())
        self.assertIn("S far/a.txt", self.in_git("ls-files", "-v", cwd=path))
        self.assert_codes(self.cleanup(0, replies=self.replies(**{associated(tip): listed([pull(tip)])})))

    def test_locked(self):
        path = self.worktree()
        for reason in ((), ("--reason", "x\nbranch refs/heads/feat/fresh")):
            self.git("worktree", "lock", *reason, str(path))
            document = self.cleanup(1)
            self.assert_codes(document, ("WORKTREE-LOCKED",))
            self.assertIs(self.only_worktree(document)["locked"], True)
            self.git("worktree", "unlock", str(path))

    def test_missing_place(self):
        """AC-09: 場所のないワークツリーを、使っていないとしない。登録も整理しない（実行の前後の比較で確かめる）。"""
        path = self.worktree()
        moved = path.with_name("moved")
        path.rename(moved)
        self.assertIn("prunable", self.git("worktree", "list", "--porcelain"))
        document = self.cleanup(3)
        self.assert_codes(document, (), ("WORKTREE-UNRESOLVED",))
        worktree = self.only_worktree(document)
        self.assertEqual((worktree["path"], worktree["changes"], worktree["ignored"]), (str(path), None, None))
        self.assertIn("場所がない", document["unresolved"][0]["message"])
        path.mkdir()  # 同じ場所に、別のものがある場合
        self.assert_codes(self.cleanup(3), (), ("WORKTREE-UNRESOLVED",))
        (path / ".git").write_text(f"gitdir: {self.work / '.git'}\n", encoding="utf-8")
        self.assertIn("別の管理用", self.cleanup(3)["unresolved"][0]["message"])
        self.git("worktree", "lock", str(path))
        self.assert_codes(self.cleanup(1), ("WORKTREE-LOCKED",), ("WORKTREE-UNRESOLVED",))

    def test_nested(self):
        """規範 §4: 中に、ほかのワークツリーの場所がある場合。名前の初めが同じだけの隣の場所では当てない。"""
        path = self.worktree()
        self.worktree("open", "wt-2")
        self.assert_codes(self.cleanup(0))
        inner = self.worktree("squashed", "wt/build/inner")
        document = self.cleanup(1)
        self.assert_codes(document, ("WORKTREE-NESTED",), (), ("IGNORED-FILES",))
        self.assertIn(str(inner), document["unsafe"][0]["message"])
        self.assertEqual(self.only_worktree(document)["path"], str(path))
        self.assert_codes(self.cleanup(0, "feat/squashed"))
        self.git("checkout", "-q", "feat/fresh")  # メインの作業ツリーの中のワークツリーは、理由にしない
        self.assert_codes(self.cleanup(0, "feat/fresh"), (), (), ("NO-PULL-REQUEST",))

    def test_unreadable_directory(self):
        """AC-10: `git status` が読めないディレクトリを飛ばして終了コード0で終わっても、すべてを確かめたとしない。"""
        hidden = self.worktree() / PRIVATE
        hidden.mkdir()
        (hidden / "x").write_text("x", encoding="utf-8")
        hidden.chmod(0)
        self.addCleanup(hidden.chmod, 0o755)
        if os.access(hidden, os.R_OK):
            self.skipTest("権限の制限を受けない利用者で実行している")
        self.assert_codes(self.cleanup(3, LC_ALL="ja_JP.UTF-8", LANGUAGE="ja"), (), ("WORKTREE-UNRESOLVED",))


class UnseenTests(CleanupCase):
    """規範 §4: `git status` が示さない場所。どの試験でも、`git status` が変更を示さないことを、対照として確かめる。"""

    def setUp(self) -> None:
        super().setUp()
        self.git("checkout", "-q", "-b", "feat/with-sub", "feat/merged")
        self.in_git("submodule", "--quiet", "add", str(self.template), "libs/sub")
        self.in_git("commit", "-q", "-m", "sub")
        self.tip = self.in_git("rev-parse", "HEAD")
        self.git("checkout", "-q", "main")
        self.path = self.worktree("with-sub")
        self.place = self.path / "libs/sub"
        self.answers = self.replies(**{associated(self.tip): listed([pull(self.tip)])})

    def check(self, code: int, *codes: tuple, name: str = "feat/with-sub", clean: bool = True, **environment: str) -> dict:
        if clean:
            self.assertEqual(self.try_git("status", "--porcelain", "--ignored", cwd=self.path).stdout, "")
        document = self.cleanup(code, name, replies=self.answers, **environment)
        self.assert_codes(document, *codes)
        return document

    def populate(self) -> None:
        self.in_git("submodule", "--quiet", "update", "--init", cwd=self.path)

    def forbid(self, place: Path, mode: int) -> None:
        self.addCleanup(lambda: place.exists() and place.chmod(0o755))
        place.chmod(mode)
        if os.access(place, os.R_OK | os.X_OK):
            self.skipTest("権限の制限を受けない利用者で実行している")

    def test_empty_place_of_a_submodule(self):
        """`git worktree add` の後のふつうの状態。空の場所だけなら、理由にも確認にもならない。場所がなくても、変更としてだけ扱う。"""
        self.assertEqual(list(self.place.iterdir()), [])
        self.check(0)
        self.place.rmdir()
        self.assertEqual(self.only_worktree(self.check(1, ("CHANGES",), clean=False))["changes"], {**CLEAN, "unstaged": 1})

    def test_files_in_the_place_of_a_submodule(self):
        """AC-04: 取り出していないサブモジュールの場所に置いたファイル。`git worktree remove` は、`--force` なしで消してしまう。"""
        (self.place / PRIVATE).write_text("x", encoding="utf-8")
        document = self.check(1, ("SUBMODULE-FILES",))
        self.assertIn("1件", document["unsafe"][0]["message"])
        self.in_git("worktree", "remove", str(self.path))  # 対照: 警告なしに消える
        self.assertFalse(self.path.exists())

    def test_place_of_a_submodule_that_is_not_a_directory(self):
        """規範 §2: サブモジュールの場所がファイルかリンクに替わっていれば、中身があるものとする。"""
        self.place.rmdir()
        self.place.write_text("x", encoding="utf-8")
        self.check(1, ("CHANGES", "SUBMODULE-FILES"), clean=False)
        self.place.unlink()
        self.place.symlink_to("missing")
        if self.try_git("status", "--porcelain", cwd=self.path).returncode == 0:
            self.check(1, ("CHANGES", "SUBMODULE-FILES"), clean=False)
        else:  # 新しい Git（2.56 で確かめた）は、リンクに替わったサブモジュールがあると `git status` が失敗する
            self.check(1, ("SUBMODULE-FILES",), ("WORKTREE-UNRESOLVED",), clean=False)

    def test_main_worktree(self):
        """規範 §4: メインの作業ツリーでも、サブモジュールの場所の中身は調べる。取り出したサブモジュールの確認は求めない。"""
        self.git("worktree", "remove", str(self.path))
        self.git("checkout", "-q", "feat/with-sub")
        self.path, self.place = self.work, self.work / "libs/sub"
        self.check(0)
        (self.place / ".git").unlink()
        self.check(1, ("SUBMODULE-FILES",))

    def test_submodule_whose_link_is_lost(self):
        """取り出したサブモジュールの `.git` だけがなくなるか、壊れた場合。コミットは `modules/` に残るので、確認も求める。"""
        self.populate()
        self.check(0, (), (), ("SUBMODULES",))
        (self.place / PRIVATE).write_text("x", encoding="utf-8")
        self.check(1, ("CHANGES",), (), ("SUBMODULES",), clean=False)
        link = self.place / ".git"
        for text in ("gitdir: /missing\n", ""):
            link.write_text(text, encoding="utf-8")
            self.check(3, (), ("WORKTREE-UNRESOLVED",), ("SUBMODULES",), clean=False)
        link.unlink()
        link.symlink_to("missing")  # Git は、取り出していないものとして扱い、中のファイルを示さない
        self.check(3, (), ("WORKTREE-UNRESOLVED",), ("SUBMODULES",), clean=False)
        link.unlink()
        self.check(1, ("SUBMODULE-FILES",), (), ("SUBMODULES",))

    def test_place_of_a_submodule_without_the_permission(self):
        """AC-09: 権限のない場所を、空ともサブモジュールともしない。空の場所でも、読めなければ同じとする。"""
        self.populate()
        (self.place / PRIVATE).write_text("x", encoding="utf-8")
        for mode in (0o000, 0o444):  # 権限が 111 なら、`git status` も警告を出すので、`git` の失敗としても見つかる
            with self.subTest(mode=oct(mode)):
                self.forbid(self.place, mode)
                document = self.check(3, (), ("WORKTREE-UNRESOLVED",), ("SUBMODULES",))
                self.assertIn("サブモジュールの場所が1件", document["unresolved"][0]["message"])
                self.place.chmod(0o755)
        self.in_git("submodule", "--quiet", "deinit", "-f", "libs/sub", cwd=self.path)
        self.assertEqual(list(self.place.iterdir()), [])
        self.forbid(self.place, 0o000)
        self.check(3, (), ("WORKTREE-UNRESOLVED",), ("SUBMODULES",))

    def test_unreadable_directory_in_a_submodule(self):
        """AC-10: サブモジュールの中の読めないディレクトリも、`git status` は終了コード0のまま飛ばす。"""
        self.populate()
        hidden = self.place / PRIVATE
        hidden.mkdir()
        (hidden / "x").write_text("x", encoding="utf-8")
        self.forbid(hidden, 0o000)
        self.check(3, (), ("WORKTREE-UNRESOLVED",), ("SUBMODULES",))

    def test_submodule_that_was_removed(self):
        """取り外した後も、送っていないコミットは管理用のディレクトリの `modules/` にだけ残り、ワークツリーと一緒に失われる。"""
        self.populate()
        lost = self.commit(PRIVATE, cwd=self.place)
        self.in_git("submodule", "--quiet", "update", cwd=self.path)
        self.in_git("submodule", "--quiet", "deinit", "-f", "libs/sub", cwd=self.path)
        self.check(0, (), (), ("SUBMODULES",))
        self.in_git("checkout", "-q", "feat/merged", cwd=self.path)
        self.assertEqual(self.in_git("ls-files", "libs", cwd=self.path), "")
        modules = self.work / ".git/worktrees/wt/modules"
        self.in_git(f"--git-dir={modules / 'libs/sub'}", "--work-tree=.", "cat-file", "-e", lost)
        self.check(0, (), (), ("SUBMODULES",), name="feat/merged")
        self.forbid(modules, 0o000)
        self.check(3, (), ("WORKTREE-UNRESOLVED",), name="feat/merged")

    def test_repository_in_a_tracked_directory(self):
        """追跡しているディレクトリの中の別のリポジトリ。サブモジュールの途中のディレクトリと、深いディレクトリも調べる。"""
        for name in ("d", "e/f/g"):
            (self.path / name).mkdir(parents=True)
            self.commit(f"{name}/a.txt", cwd=self.path)
        tip = self.in_git("rev-parse", "HEAD", cwd=self.path)
        self.answers = self.replies(**{associated(tip): listed([pull(tip)])})
        self.check(0)
        for count, name in enumerate(("d", "e/f", "libs"), 1):
            self.in_git("init", "-q", cwd=self.path / name)
            self.try_git("commit", "-q", "--allow-empty", "-m", PRIVATE, cwd=self.path / name)
            self.assertIn(f"{count}件", self.check(0, (), (), ("NESTED-REPOSITORY",))["confirmation"]["reasons"][0]["message"])
        self.forbid(self.path / "d", 0o000)
        document = self.cleanup(3, "feat/with-sub", replies=self.answers)
        self.assertTrue(any("追跡しているディレクトリが1件" in reason["message"] for reason in document["unresolved"]))

    def test_repository_in_the_main_worktree(self):
        """メインの作業ツリーは消せないので、中の別のリポジトリの確認は求めない。"""
        self.git("checkout", "-q", "--ignore-other-worktrees", "feat/with-sub")
        self.in_git("init", "-q", cwd=self.work / "libs")
        self.assertEqual(len(self.check(0)["worktrees"]), 2)

    def test_names_that_differ_only_in_case(self):
        """規範 03 §2: `core.ignoreCase` が真でも、大文字と小文字だけが違う、追跡していないファイルを数える。"""
        self.git("config", "core.ignoreCase", "true")
        (self.path / "TRACKED.txt").write_text("x", encoding="utf-8")
        if (self.path / "tracked.txt").read_text(encoding="utf-8") == "x":
            self.skipTest("大文字と小文字を区別しないファイルシステムで実行している")
        document = self.check(1, ("CHANGES",))
        self.assertEqual(self.only_worktree(document)["changes"], {**CLEAN, "untracked": 1})

    def test_submodule_ignored_by_gitmodules(self):
        """AC-04: `.gitmodules` の `ignore = all` は、`diff.ignoreSubmodules` より優先されるが、変更を隠さない。"""
        self.in_git("config", "-f", ".gitmodules", "submodule.libs/sub.ignore", "all", cwd=self.path)
        self.in_git("commit", "-q", "-m", "ignore", "--", ".gitmodules", cwd=self.path)
        self.tip = self.in_git("rev-parse", "HEAD", cwd=self.path)
        self.answers = self.replies(**{associated(self.tip): listed([pull(self.tip)])})
        self.populate()
        self.check(0, (), (), ("SUBMODULES",))
        (self.place / "tracked.txt").write_text("changed\n", encoding="utf-8")
        document = self.check(1, ("CHANGES",), (), ("SUBMODULES",))
        self.assertEqual(self.only_worktree(document)["changes"], {**CLEAN, "unstaged": 1})

    def test_unreadable_list_of_the_administrative_directories(self):
        """AC-09: 管理用のディレクトリの一覧を読めなければ、使うワークツリーがないとしない。"""
        for mode in (0o000, 0o111):
            with self.subTest(mode=oct(mode)):
                directory = self.work / ".git/worktrees"
                self.forbid(directory, mode)
                document = self.cleanup(3, "feat/squashed", replies=self.answers)
                self.assertEqual({reason["code"] for reason in document["unresolved"]}, {"WORKTREE-UNRESOLVED"})
                self.assertTrue(any("管理用のディレクトリの一覧" in reason["message"] for reason in document["unresolved"]))
                directory.chmod(0o755)


class OperationTests(CleanupCase):
    """AC-04、規範 §4: 途中の操作。一覧に現れないブランチも見つける。"""

    def assert_in_progress(self, name: str, operation: str, *, listed_in_git: bool, main: bool = False) -> None:
        self.assertEqual(f"branch refs/heads/{name}\n" in self.git("worktree", "list", "--porcelain"), listed_in_git)
        tip = self.git("rev-parse", f"refs/heads/{name}").strip()
        document = self.cleanup(1, name, replies=self.replies(**{associated(tip): listed([pull(tip)])}))
        self.assert_codes(document, ("CHANGES",))
        worktree = self.only_worktree(document)
        self.assertEqual((worktree["main"], worktree["changes"]["inProgress"]), (main, [operation]))

    def test_rebase(self):
        """途中のリベース。どちらの方式でも、追加のワークツリーでもメインの作業ツリーでも見つける。中断すれば、理由がなくなる。"""
        path = self.worktree("rebased")
        for cwd, main in ((path, False), (self.work, True)):
            if main:
                self.git("worktree", "remove", str(path))
                self.git("checkout", "-q", "feat/rebased")
            with self.subTest(main=main):
                self.assertNotEqual(self.try_git("rebase", "--force-rebase", "--exec", "false", "feat/rebased~2", cwd=cwd).returncode, 0)
                self.assert_in_progress("feat/rebased", "rebase", listed_in_git=False, main=main)
                self.in_git("rebase", "--abort", cwd=cwd)
        self.commit("main-1.txt", "conflict\n")
        self.assertNotEqual(self.try_git("rebase", "--apply", "main").returncode, 0)
        self.assertTrue((self.work / ".git/rebase-apply/head-name").is_file())
        tip = self.git("rev-parse", "refs/heads/feat/rebased").strip()
        document = self.cleanup(1, "feat/rebased", replies=self.replies(**{associated(tip): listed([pull(tip)])}))
        self.assertEqual(self.only_worktree(document)["changes"]["inProgress"], ["rebase"])
        self.in_git("rebase", "--abort")
        self.assertEqual(self.cleanup(0, "feat/rebased", replies=self.replies(**{associated(tip): listed([pull(tip)])}))["unsafe"], [])

    def test_rebase_that_updates_other_branches(self):
        """`--update-refs` のリベースで、終わりに書き換えられるほかのブランチも、使っているものとする。"""
        path = self.worktree("extended")
        stopped = self.try_git("rebase", "--update-refs", "--force-rebase", "--exec", "false", "feat/rebased~2", cwd=path)
        self.assertNotEqual(stopped.returncode, 0)
        self.assertIn("refs/heads/feat/rebased", (self.work / ".git/worktrees/wt/rebase-merge/update-refs").read_text(encoding="utf-8"))
        self.assert_in_progress("feat/rebased", "rebase", listed_in_git=False)
        self.assert_in_progress("feat/extended", "rebase", listed_in_git=False)
        self.assertEqual(self.cleanup(0)["worktrees"], [])

    def test_bisect(self):
        """二分探索の途中。コミットを取り出した後は、一覧にブランチが現れない。始めたばかりなら、現れる。"""
        path = self.worktree("extended")
        self.in_git("bisect", "start", cwd=path)
        self.assert_in_progress("feat/extended", "bisect", listed_in_git=True)
        self.in_git("bisect", "bad", cwd=path)
        self.in_git("bisect", "good", "HEAD~3", cwd=path)
        self.assert_in_progress("feat/extended", "bisect", listed_in_git=False)
        self.in_git("bisect", "reset", cwd=path)
        self.in_git("checkout", "-q", "feat/extended", "--ignore-other-worktrees")
        self.in_git("bisect", "start", "HEAD", "HEAD~3")
        self.in_git("checkout", "-q", "--detach", cwd=path)
        self.assert_in_progress("feat/extended", "bisect", listed_in_git=False, main=True)

    def test_sequence_and_merge(self):
        """チェリーピックの列の途中（`sequencer` だけが残る場合）と、変わったファイルのない途中のマージ。"""
        path = self.worktree("open")
        (path / "main-1.txt").write_text("conflict\n", encoding="utf-8")
        self.in_git("add", "--", "main-1.txt", cwd=path)
        self.in_git("commit", "-q", "-m", "conflict", cwd=path)
        added = self.in_git("log", "-1", "--format=%H", "main", "--", "main-1.txt")
        self.assertNotEqual(self.try_git("cherry-pick", added, self.commits["squashed"], cwd=path).returncode, 0)
        (path / "main-1.txt").write_text("resolved\n", encoding="utf-8")
        self.in_git("add", "--", "main-1.txt", cwd=path)
        self.in_git("commit", "-q", "-m", "resolved", cwd=path)
        self.assertFalse((self.work / ".git/worktrees/wt/CHERRY_PICK_HEAD").exists())
        self.assert_in_progress("feat/open", "cherry-pick", listed_in_git=True)
        self.in_git("cherry-pick", "--quit", cwd=path)
        self.in_git("merge", "-q", "--no-commit", "-s", "ours", "main", cwd=path)
        self.assert_in_progress("feat/open", "merge", listed_in_git=True)

    def test_unread_administrative_files(self):
        """AC-09、規範 §4: 管理用のファイルが、あるのに読めない場合と、場所と結び付けられない場合は、使っていないとしない。"""
        self.worktree("open")
        admin = self.work / ".git/worktrees/wt"
        for place in (self.work / ".git/BISECT_START", admin / "BISECT_START", admin / "rebase-apply/head-name"):
            with self.subTest(place=str(place.relative_to(self.work))):
                place.mkdir(parents=True)
                document = self.cleanup(3)
                self.assert_codes(document, (), ("WORKTREE-UNRESOLVED",))
                self.assertIn(place.name, document["unresolved"][0]["message"])
                place.rmdir()
        self.assert_codes(self.cleanup(0))
        gitdir, head_file = admin / "gitdir", admin / "HEAD"
        written = gitdir.read_text(encoding="utf-8")
        gitdir.unlink()
        self.assert_codes(self.cleanup(3), (), ("WORKTREE-UNRESOLVED",))
        gitdir.write_text(written, encoding="utf-8")
        head_file.write_text("broken\n", encoding="utf-8")
        self.assert_codes(self.cleanup(3), (), ("WORKTREE-UNRESOLVED",))


class ChangingTests(CleanupCase):
    def test_changes_while_reading(self):
        """規範 §5: 確認の間に、対象の先頭か起点が変わるか、終わりの値を読めない場合。"""
        for reply in (head(commit=OTHER_COMMIT), message(500)):
            document = self.cleanup(3, replies=self.replies(**{HEAD: then(head(commit=self.base), reply)}))
            self.assert_codes(document, (), ("STATE-CHANGED",))
            self.assertIn("起点", document["unresolved"][0]["message"])
        real = shutil.which("git")
        for command in (f"update-ref refs/heads/feat/merged {self.commits['open']}", "update-ref -d refs/heads/feat/merged"):
            self.wrap_git(f'*worktree*list*) "{real}" {command};;')
            document = self.cleanup(3, changing=True)
            self.assert_codes(document, (), ("STATE-CHANGED",))
            self.assertIn("対象のブランチの先頭", document["unresolved"][0]["message"])
            self.assertEqual(document["branch"]["commit"], self.commits["merged"])
            self.in_git("update-ref", "refs/heads/feat/merged", self.commits["merged"])


class StageTests(CleanupCase):
    """AC-06、AC-09、AC-10。"""

    def assert_error(self, document: dict, code: str) -> None:
        self.assertEqual([error["code"] for error in document["errors"]], [code])
        self.assertEqual((document["confirmation"], document["unsafe"], document["unresolved"]), ({"required": None, "reasons": []}, [], []))

    def test_default_branch(self):
        """AC-06: 既定のブランチ。大文字と小文字だけが違う名前でも同じとする。"""
        self.git("branch", "MAIN")
        replies = self.replies(**{associated(self.base): listed([pull(self.base)])})
        for name in ("main", "MAIN"):
            self.assert_codes(self.cleanup(1, name, replies=replies), ("BRANCH-DEFAULT",))

    def test_branch_that_does_not_exist(self):
        """AC-10、規範 §1: ブランチがないか、名前が正しくない。`main~1` のような式を、ブランチとして読まない。"""
        self.git("tag", "feat/tag", "main")
        for name in ("nope", "feat", "feat/merged~1", "feat/merged^{commit}", "main:tracked.txt", "a..b", "", "refs/heads/main", "feat/tag", "feat/*",
                     "Feat/Merged", self.base):
            with self.subTest(name=name):
                self.assert_error(self.cleanup(4, name), "BRANCH-NOT-FOUND")
        self.assertEqual(len(self.endpoints()), 3)

    def test_unread_branch(self):
        """AC-09、規範 §1: 参照が壊れているか、コミットがなければ、ブランチがないとはしない。"""
        for text in ("broken", OTHER_COMMIT):
            self.write(".git/refs/heads/feat/broken", f"{text}\n")
            document = self.cleanup(3, "feat/broken")
            self.assert_error(document, "GIT-UNRESOLVED")
            self.assertIsNone(document["branch"]["commit"])

    def test_outside_of_a_repository(self):
        outside = self.home / "outside"
        outside.mkdir()
        self.assert_error(self.cleanup(3, cwd=outside), "GIT-UNRESOLVED")
        self.remove("git")
        self.assert_error(self.cleanup(3), "GIT-UNRESOLVED")

    def test_bare_repository(self):
        """bare のリポジトリでも、証拠と、追加のワークツリーを調べられる。"""
        bare = self.home / "bare.git"
        self.in_git("clone", "-q", "--bare", str(self.work), str(bare))
        self.assert_codes(self.cleanup(0, cwd=bare))
        path = self.home / "from-bare"
        self.in_git("worktree", "add", "-q", str(path), "feat/merged", cwd=bare)
        (path / "new.txt").write_text("x", encoding="utf-8")
        for cwd in (bare, path):
            document = self.cleanup(1, cwd=cwd)
            self.assert_codes(document, ("CHANGES",), (), ("CURRENT-WORKTREE",) if cwd == path else ())
            self.assertEqual((self.only_worktree(document)["path"], self.only_worktree(document)["main"]), (str(path), False))

    def test_git_directory_in_another_place(self):
        """Git のディレクトリを別に置いたメインの作業ツリー。中で実行すれば調べられ、外からは確かめられないとする。"""
        self.in_git("init", "-q", f"--separate-git-dir={self.home / 'separate'}")
        path = self.worktree("open")
        self.git("checkout", "-q", "feat/merged")
        self.write("new.txt", "x")
        document = self.cleanup(1)
        self.assert_codes(document, ("CHANGES",))
        self.assertEqual((self.only_worktree(document)["path"], self.only_worktree(document)["main"]), (str(self.work), True))
        self.assert_codes(self.cleanup(3, cwd=path), (), ("WORKTREE-UNRESOLVED",))

    def test_each_git_failure(self):
        """AC-09: `git` のどれかが失敗しても、残りを確かめ、確かめられないものを示す。標準エラー出力は写さない。"""
        self.worktree("open")
        fail = f'echo "{SECRET}" >&2; exit 128;;'
        for pattern, name, code, codes in (
            ("*cat-file*", "feat/open", 3, ((), ("EVIDENCE-UNRESOLVED",))), ("*merge-base*", "feat/open", 3, ((), ("EVIDENCE-UNRESOLVED",))),
            ("*is-shallow*", "feat/open", 3, ((), ("EVIDENCE-UNRESOLVED",))), ("*rev-list*", "feat/open", 1, (("NOT-MERGED",),)),
            ("*worktree*list*", "feat/merged", 3, ((), ("WORKTREE-UNRESOLVED",))),
        ):
            with self.subTest(pattern=pattern):
                self.wrap_git(f"{pattern}) {fail}")
                self.assert_codes(self.cleanup(code, name), *codes)
        tip = self.commits["open"]
        merged = self.replies(**{associated(tip): listed([pull(tip)])})
        for pattern in ("*untracked-files=all*", "*untracked-files=normal*", "*git-path*", "*ls-files*-v*", "*ls-files*-s*"):
            with self.subTest(pattern=pattern):
                self.wrap_git(f"{pattern}) {fail}")
                self.assert_codes(self.cleanup(3, "feat/open", replies=merged), (), ("WORKTREE-UNRESOLVED",))
        for pattern in ("*check-ref-format*", "*for-each-ref*", "*rev-parse*--verify*", "*git-common-dir*"):
            with self.subTest(pattern=pattern):
                self.wrap_git(f"{pattern}) {fail}")
                self.assert_error(self.cleanup(3, "feat/open"), "GIT-UNRESOLVED")

    def test_errors_of_the_policy_and_the_target(self):
        """AC-10: 方針と対象の段で終わった場合は、確認をせず、その終了コードで終わる。"""
        pinned = f"{REPOSITORY}/contents/{POLICY_FILE}?ref={self.base}"
        for code, changes, error in ((4, {pinned: not_found()}, "POLICY-NOT-FOUND"), (4, {pinned: policy_file("x = 1\n")}, "POLICY-KEY-UNKNOWN"),
                                     (3, {REPOSITORY: message(403)}, "GITHUB-UNRESOLVED"), (3, {HEAD: message(409)}, "GITHUB-UNRESOLVED")):
            with self.subTest(error=error):
                document = self.cleanup(code, replies=self.replies(**changes))
                self.assertIn(error, [entry["code"] for entry in document["errors"]])
                self.assertIsNone(document["confirmation"]["required"])

    def test_argument_errors(self):
        """AC-10: 引数の誤りは、GitHub への要求を行わずに終了コード4で終わる。"""
        for arguments in ((), ("a", "b"), ("-x",), ("a", "--draft", "x"), ("a", "--repo", "x")):
            result = self.run_in(self.work, *arguments)
            self.assertEqual((result.code, result.stdout), (4, ""), arguments)
            self.assertIn("cleanup-check <ブランチの名前>", result.stderr)
        self.assertEqual(self.gh_calls(), [])

    def test_gh_disappears_on_the_way(self):
        """規範 §1: 途中で `gh` を起動できなくなれば、終了コード3とし、見つけていた理由も示さない。"""
        replies = self.replies()
        replies[associated(self.commits["open"])]["last"] = True
        document = self.cleanup(3, "feat/open", replies=replies)
        self.assert_error(document, "GH-UNAVAILABLE")
        self.assertEqual(document["branch"]["commit"], self.commits["open"])

    def test_unexpected_exception(self):
        """規範 §1: 読み取り、判定、組立てのどこで例外が起きても、終了コード0にも1にもせず、3で終わる。"""
        self.install_gh(self.replies())
        options = cli.arguments.Options("cleanup-check", "owner/repo", None, "json", "feat/merged")
        for owner, name in ((cli, "read_tip"), (cli.CleanupReader, "state"), (cli, "judge_cleanup"), (cli.cleanuprender, "_verdict_document")):
            with self.subTest(name=name), mock.patch.dict(os.environ, self.environment(), clear=True):
                spare = {"confirmation": {"required": None}}
                previous = os.getcwd()
                os.chdir(self.work)
                try:
                    with mock.patch.object(owner, name, side_effect=[RuntimeError(SECRET), spare]):
                        text, status = cli._execute(options)
                finally:
                    os.chdir(previous)
                self.assertEqual((status, [error["code"] for error in json.loads(text)["errors"]]), ("unresolved", ["INTERNAL"]))
                self.assertNotIn(SECRET, text)


class ProcessTests(CleanupCase):
    def test_nothing_is_written(self):
        """AC-01: 作業ツリーに置いた道具を、`--repo` なしで、メインの作業ツリーと追加のワークツリーから実行しても、何も変わらない。

        更新日時だけが変わったファイルがあると、ふつうの `git status` は索引を書き換える。
        """
        skill = self.work / "scripts"
        shutil.copytree(SCRIPTS, skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("add", "--", "scripts")
        self.git("commit", "-q", "-m", "tool")
        path, gone = self.worktree(), self.worktree("open", "gone")
        shutil.rmtree(gone)
        self.git("config", "core.untrackedCache", "true")
        for root in (self.work, path):
            os.utime(root / "tracked.txt", (1, 1))
        os.utime(self.work / ".git/worktrees/wt/gitdir", (1, 1))
        before = snapshot(self.work)
        for directory in (self.work, path):
            for name, code in (("feat/merged", 0), ("feat/open", 1)):
                self.clear_calls()
                self.install_gh(self.replies())
                completed = subprocess.run([sys.executable, str(skill / "github_setup.py"), "cleanup-check", name], cwd=directory,
                                           env=self.environment(**DEFAULT_PYCACHE), stdin=subprocess.DEVNULL, capture_output=True,
                                           timeout=CHILD_TIMEOUT, check=False)
                self.assertEqual((completed.returncode, completed.stderr), (code, b""), completed.stdout.decode())
                self.assert_planned_gets()
                self.assertEqual(len(self.gh_calls()), 5)
                self.assertEqual(snapshot(self.work), before)
        self.assertEqual(list(self.work.rglob("__pycache__")), [])
        self.git("-C", str(path), "status")  # 対照: ふつうの `git status` なら、索引が変わる
        self.assertNotEqual(snapshot(self.work), before)

    def test_output_is_deterministic_and_harmless(self):
        """規範 §6: 出力がハッシュの種によらず、無視されるファイルの名前の制御文字を無害な表記に替え、認証情報を写さない。"""
        path = self.worktree("open")
        self.git("remote", "set-url", "origin", "https://alice:hunter2@github.com/owner/repo")
        self.git("worktree", "lock", str(path))
        for name in ("x\x1b[2J\u202e.log", "b.log", "a.log", PRIVATE):
            (path / name).write_text("x", encoding="utf-8")
        self.worktree("squashed", "wt/build/inner")
        self.install_gh(self.replies())
        for output_format in ("json", "text"):
            results = [self.run_in(self.work, "feat/open", "--format", output_format, PYTHONHASHSEED=seed, GH_TOKEN="token-value")
                       for seed in ("0", "1", "4242")]
            self.assertEqual({(result.code, result.stderr) for result in results}, {(1, "")})
            self.assertEqual(len({result.stdout for result in results}), 1)
            text = results[0].stdout
            self.assertNotRegex(text.replace("\n", ""), "[\x00-\x1f\x7f-\x9f\u202e]")
            for word in (SECRET, PRIVATE, "alice", "hunter2", "token-value"):
                self.assertNotIn(word, text)
        self.assertIn("`x\\x1b[2J\\u202e.log`", text)


if __name__ == "__main__":
    unittest.main()
