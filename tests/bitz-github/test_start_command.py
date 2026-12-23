"""コマンド `start-check` の結合試験（REQ-020 AC-01〜AC-11、規範 03）。

実際の Git と偽の `gh` を使い、実際の GitHub と通信しない。Git のリポジトリの準備は、最初の1回だけ行って複写する。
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
    CHILD_TIMEOUT, DEFAULT_PYCACHE, HEAD, POLICY_FILE, REPOSITORY, SCRIPTS, SECRET, Result, ToolCase, failure, head, http, not_found,
    policy_file, repository,
)
from settings_replies import listed, message, page  # noqa: E402

sys.path.insert(0, str(SCRIPTS))

from bitz_github import cli, gitremote, gitstate  # noqa: E402

BRANCHES = f"{REPOSITORY}/branches?per_page=100&page=1"
PRIVATE = "SECRET-FILE-NAME"
UPSTREAM = "https://github.com/owner/repo.git"
IDENTITY = {f"GIT_{role}_{field}": value for role in ("AUTHOR", "COMMITTER")
            for field, value in (("NAME", "Sandbox"), ("EMAIL", "sandbox@example.invalid"), ("DATE", "2026-01-01T00:00:00Z"))}
STATUSES = {0: "ready", 1: "blocked", 3: "unresolved", 4: "invalid"}


def policy(*lines: str) -> str:
    return "\n".join(('schemaVersion = "1.0"', 'branch.prefixes = ["feat/", "fix/"]', 'branch.nameStyle = "kebab"', *lines)) + "\n"


def names(*values: str) -> list[dict]:
    return [{"name": value, "commit": {"sha": "0" * 40}, "protected": False} for value in values]


class StartCase(ToolCase):
    """既定のブランチの先頭と手元の起点が等しく、変更がなく、置き場所が除外されたリポジトリで始める。"""

    template: Path
    commit: str
    older: str

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        temporary = tempfile.TemporaryDirectory(prefix="bitz-github-start-")
        cls.addClassCleanup(temporary.cleanup)
        cls.template = Path(temporary.name).resolve() / "template"
        cls.template.mkdir()

        def git(*arguments: str) -> str:
            environment = {**IDENTITY, "PATH": os.environ["PATH"], "HOME": temporary.name, "GIT_CONFIG_GLOBAL": os.devnull,
                           "GIT_CONFIG_NOSYSTEM": "1"}
            return subprocess.run(["git", *arguments], cwd=cls.template, env=environment, capture_output=True, text=True,
                                  timeout=CHILD_TIMEOUT, check=True).stdout.strip()

        git("init", "-q", "-b", "main")
        for name, text in {".gitignore": ".worktrees/\n*.log\n", "tracked.txt": "1\n", "other.txt": "1\n"}.items():
            (cls.template / name).write_text(text, encoding="utf-8")
        git("add", "--", ".gitignore", "tracked.txt", "other.txt")
        git("commit", "-q", "-m", "one")
        cls.older = git("rev-parse", "HEAD")
        (cls.template / "tracked.txt").write_text("2\n", encoding="utf-8")
        git("commit", "-q", "-m", "two", "--", "tracked.txt")
        cls.commit = git("rev-parse", "HEAD")
        git("remote", "add", "origin", UPSTREAM)
        git("update-ref", "refs/remotes/origin/main", cls.commit)

    def setUp(self) -> None:
        super().setUp()
        shutil.copytree(self.template, self.work, dirs_exist_ok=True)

    # ------------------------------------------------ 準備と実行

    def try_git(self, *arguments: str, cwd: Path | None = None, **environment: str) -> subprocess.CompletedProcess:
        """失敗してもよい `git`（競合で止まる操作など）。"""
        return subprocess.run([str(self.bin / "git"), *arguments], cwd=cwd or self.work, capture_output=True, text=True,
                              env=self.environment(**IDENTITY, GIT_EDITOR="true", **environment), timeout=CHILD_TIMEOUT, check=False)

    def replies(self, text: str | None = None, **changes: dict) -> dict[str, dict]:
        pinned = f"{REPOSITORY}/contents/{POLICY_FILE}?ref={self.commit}"
        return {REPOSITORY: repository(), HEAD: head(commit=self.commit), pinned: policy_file(text or policy()),
                BRANCHES: listed(names("main", "another")), **changes}

    def start(self, code: int, name: str = "feat/new", *arguments: str, replies: dict | None = None, cwd: Path | None = None,
              start_in: object = "current", noticed: str | None = None, **environment: str) -> dict:
        """実行して、終了コード、状態、始める場所を確かめる。応答とファイルの名前が写っていないことも確かめる。"""
        self.clear_calls()
        self.install_gh(self.replies() if replies is None else replies)
        result = self.run_in(cwd or self.work, name, "--format", "json", *arguments, **environment)
        detail = f"終了コード {result.code}\n{result.stdout}\n{result.stderr}"
        self.assertEqual((result.code, result.stderr), (code, ""), detail)
        for word in (SECRET, PRIVATE):
            self.assertNotIn(word, result.stdout)
        self.assert_planned_gets()
        document = result.document
        self.assertEqual((document["status"], document["startIn"]), (STATUSES[code], start_in), detail)
        self.assertEqual(len(document["notices"]), 2 if noticed is None else 3)
        self.assertIn(noticed or "", document["notices"][-1])
        return document

    def run_in(self, directory: Path, *arguments: str, **environment: str) -> Result:
        return Result(subprocess.run([sys.executable, str(SCRIPTS / "github_setup.py"), "start-check", *arguments], cwd=directory,
                                     env=self.environment(**environment), stdin=subprocess.DEVNULL, capture_output=True,
                                     timeout=CHILD_TIMEOUT, check=False))

    def codes(self, document: dict, kind: str = "blocked") -> list[str]:
        return [reason["code"] for reason in document[kind]]

    def counts(self, document: dict) -> tuple:
        return tuple(document["changes"].values())


class NameTests(StartCase):
    def test_ready(self):
        """AC-10: すべて確かめられ、理由がなければ、始めてよいとする。"""
        document = self.start(0)
        self.assertEqual((document["repository"], document["branch"]), ("owner/repo", "feat/new"))
        self.assertEqual(document["base"], {"branch": "main", "commit": self.commit,
                                            "local": [{"remote": "origin", "commit": self.commit}]})
        self.assertEqual(document["worktree"], {"use": "when-needed", "directory": ".worktrees"})
        self.assertEqual(self.counts(document), (0, 0, 0, 0, []))
        self.assertEqual((document["blocked"], document["unresolved"], document["errors"]), ([], [], []))
        text = self.run_in(self.work, "feat/new")
        self.assertEqual(text.code, 0)
        self.assertIn("状態: ready", text.stdout)

    def test_git_decides_the_validity(self):
        """AC-02: Git のブランチの名前として正しくないもの。衝突は調べないので、GitHub の一覧も読まない。"""
        for name in ("feat/a..b", "feat/a.lock", "feat/a b", "feat//a", "feat/.a", "feat/a~1", "feat/@{1}", "feat/\x01", "HEAD", ""):
            with self.subTest(name=name):
                self.assertIn("NAME-INVALID", self.codes(self.start(1, name)))
                self.assertNotIn(BRANCHES, self.endpoints())

    def test_name_rules(self):
        """AC-02: 既定のブランチと、方針の名前の規則。"""
        for name, codes in (("Main", ["NAME-DEFAULT", "NAME-PREFIX", "NAME-STYLE"]), ("docs/x", ["NAME-PREFIX"]),
                            ("feat/New_X", ["NAME-STYLE"])):
            self.assertEqual(self.codes(self.start(1, name)), codes)
        plain = self.replies('schemaVersion = "1.0"\n')
        self.start(0, "Any/New_X", replies=plain)  # 規則のない方針では、名前を制限しない

    def test_local_branches(self):
        """AC-03: 手元のブランチとの、大文字と小文字の違いを除いた一致と、親子の関係。詰めた参照も調べる。"""
        self.git("branch", "feat/Taken")
        self.git("branch", "fix/deep/child")
        for packed in (False, True):
            if packed:
                self.git("pack-refs", "--all")
            for name, code in (("feat/taken", "NAME-EXISTS"), ("feat/taken/x", "NAME-CONFLICT"), ("fix/deep", "NAME-CONFLICT")):
                with self.subTest(name=name, packed=packed):
                    replies = self.replies('schemaVersion = "1.0"\n')
                    reason, = self.start(1, name, replies=replies)["blocked"]
                    self.assertEqual(reason["code"], code)
                    self.assertIn("手元", reason["message"])

    def test_branches_that_appear_only_in_a_worktree(self):
        """AC-03、規範 §2: まだコミットのないブランチは、参照がなくても、ワークツリーの一覧にあれば手元のブランチとする。"""
        self.git("worktree", "add", "-q", "--detach", ".worktrees/unborn")
        self.try_git("checkout", "-q", "--orphan", "feat/Unborn", cwd=self.work / ".worktrees/unborn")
        self.assertNotIn("Unborn", self.git("for-each-ref"))
        self.assertEqual(self.codes(self.start(1, "feat/unborn")), ["NAME-EXISTS"])
        self.assertEqual(self.codes(self.start(1, "feat", replies=self.replies('schemaVersion = "1.0"\n'))), ["NAME-CONFLICT"])

    def test_github_branches_on_the_second_page(self):
        """AC-03、AC-09: GitHub の一覧を最後まで読む。途中で失敗したら、読めた範囲に当たるものがなければ確認不能とする。"""
        first = {BRANCHES: listed(names("main", *(f"x{index}" for index in range(99))), more=True)}
        document = self.start(1, replies=self.replies(**first, **{page(BRANCHES, 2): listed(names("Feat/NEW"))}))
        self.assertEqual(self.codes(document), ["NAME-EXISTS"])
        self.assertIn("GitHub", document["blocked"][0]["message"])
        self.start(0, replies=self.replies(**first, **{page(BRANCHES, 2): listed(names("feat/old"))}))
        for reply in (message(500), failure(1), http(200, "{")):
            document = self.start(3, replies=self.replies(**first, **{page(BRANCHES, 2): reply}))
            self.assertEqual(self.codes(document, "unresolved"), ["NAME-UNRESOLVED"])
            self.assertIn("2ページ目", document["unresolved"][0]["message"])
        document = self.start(1, "x7", replies=self.replies(**first, **{page(BRANCHES, 2): message(500)}))
        self.assertEqual((self.codes(document, "unresolved"), "NAME-EXISTS" in self.codes(document)), ([], True))
        self.assertEqual(self.codes(self.start(3, replies=self.replies(**{BRANCHES: message(403)})), "unresolved"), ["NAME-UNRESOLVED"])


class BaseTests(StartCase):
    """AC-04、規範 §4。"""

    def test_outdated_and_missing(self):
        self.git("update-ref", "refs/remotes/origin/main", self.older)
        document = self.start(1)
        self.assertEqual(self.codes(document), ["BASE-OUTDATED"])
        for part in (self.commit, self.older, "git fetch origin"):
            self.assertIn(part, document["blocked"][0]["message"])
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.git("update-ref", "refs/remotes/origin/main2", self.commit)
        self.git("update-ref", "refs/heads/origin/main", self.commit)
        document = self.start(1)
        self.assertEqual(self.codes(document), ["BASE-MISSING"])
        self.assertEqual(document["base"]["local"], [{"remote": "origin", "commit": None}])

    def test_several_remotes_of_the_same_repository(self):
        """規範 §4: 対象を指すリモートのどれか1つの手元の起点が、先頭と等しければよい。名前の順に示す。"""
        self.git("remote", "add", "a-copy", "git@github.com:OWNER/Repo")
        self.git("update-ref", "refs/remotes/a-copy/main", self.older)
        document = self.start(0, "feat/new", "--repo", "owner/repo")
        self.assertEqual(document["base"]["local"], [{"remote": "a-copy", "commit": self.older},
                                                     {"remote": "origin", "commit": self.commit}])

    def test_fork_with_the_upstream_repository(self):
        """規範 §4: フォークで作業する場合は、`--repo` で指定した統合先を指すリモートを使う。"""
        self.git("remote", "set-url", "origin", "https://github.com/me/repo")
        document = self.start(1, "feat/new", "--repo", "owner/repo")
        self.assertEqual((self.codes(document), document["base"]["local"]), (["BASE-MISSING"], []))
        self.git("remote", "add", "upstream", UPSTREAM)
        self.git("update-ref", "refs/remotes/upstream/main", self.older)
        self.assertIn("git fetch upstream", self.start(1, "feat/new", "--repo", "owner/repo")["blocked"][0]["message"])
        self.git("update-ref", "refs/remotes/upstream/main", self.commit)
        document = self.start(0, "feat/new", "--repo", "OWNER/repo", replies={
            **self.replies(), "repos/OWNER/repo": repository()})
        self.assertEqual(document["base"]["local"], [{"remote": "upstream", "commit": self.commit}])

    def test_only_the_exact_reference_is_the_base(self):
        """規範 §4: 名前が等しい参照だけを使う。`refs/remotes/origin/main` の下にある参照を、手元の起点と取り違えない。"""
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.git("update-ref", "refs/remotes/origin/main/deep", self.commit)
        self.git("update-ref", "refs/remotes/origin/other/main", self.commit)
        document = self.start(1)
        self.assertEqual((self.codes(document), document["base"]["local"]), (["BASE-MISSING"], [{"remote": "origin", "commit": None}]))

    def test_alias_remotes(self):
        """規範 §4: SSH の別名のリモート。先頭と等しい、古い、起点がない、通常のリモートとの併用、パスが違う場合。"""
        repo = ("feat/new", "--repo", "owner/repo")
        self.git("remote", "set-url", "origin", "git@github-work:Owner/Repo.git")
        self.assertEqual(self.start(0, *repo)["base"]["local"], [{"remote": "origin", "commit": self.commit}])
        self.git("update-ref", "refs/remotes/origin/main", self.older)
        document = self.start(3, *repo)
        self.assertEqual(self.codes(document, "unresolved"), ["BASE-UNRESOLVED"])
        self.assertIn("git fetch origin", document["unresolved"][0]["message"])
        self.git("remote", "add", "upstream", UPSTREAM)
        self.assertEqual(self.codes(self.start(3, *repo), "unresolved"), ["BASE-UNRESOLVED"])
        self.git("update-ref", "refs/remotes/upstream/main", self.older)
        self.assertEqual(self.codes(self.start(1, *repo)), ["BASE-OUTDATED"])
        self.git("update-ref", "refs/remotes/upstream/main", self.commit)
        self.start(0, *repo)
        self.git("remote", "remove", "upstream")
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        self.assertEqual(self.codes(self.start(3, *repo), "unresolved"), ["BASE-UNRESOLVED"])
        self.git("remote", "set-url", "origin", "ssh://git@github-work/owner/another")
        self.git("update-ref", "refs/remotes/origin/main", self.commit)
        document = self.start(1, *repo)
        self.assertEqual((self.codes(document), document["base"]["local"]), (["BASE-MISSING"], []))

    def test_remote_whose_url_is_unknown(self):
        """AC-09: 取得用の URL を得られないリモートしかなければ、起点を確かめられないとする。"""
        self.git("remote", "remove", "origin")
        self.git("config", "remote.nourl.fetch", "+refs/heads/*:refs/remotes/nourl/*")
        self.assertEqual(self.codes(self.start(3, "feat/new", "--repo", "owner/repo"), "unresolved"), ["BASE-UNRESOLVED"])

    def test_credentials_are_not_shown(self):
        name = "https://alice:hunter2@github.com/owner/repo"
        self.git("config", f"remote.{name}.url", name)
        self.git("remote", "set-url", "origin", "https://alice:hunter2@github.com/owner/repo")
        self.git("update-ref", "refs/remotes/origin/main", self.older)
        for output_format in ("json", "text"):
            self.install_gh(self.replies())
            result = self.run_in(self.work, "feat/new", "--repo", "owner/repo", "--format", output_format, GH_TOKEN="token-value")
            self.assertEqual(result.code, 1)
            for word in ("alice", "hunter2", "token-value"):
                self.assertNotIn(word, result.stdout + result.stderr)


class ChangesTests(StartCase):
    """AC-05、規範 §2、§5。"""

    def test_each_kind_of_change(self):
        """AC-05: 索引だけの変更、作業ツリーの変更、名前の変更、追跡していないファイルを、種類ごとに数える。無視するものは除く。"""
        self.write("ignored.log", "x")
        self.start(0)
        self.write(PRIVATE, "x")
        self.write(f"new/{PRIVATE}", "x")
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (0, 0, 2, 0, []))
        self.git("add", "--", PRIVATE)
        self.git("mv", "other.txt", f"{PRIVATE}-2")  # 名前の変更は、追加と削除の2件に数える
        self.write("tracked.txt", "3\n")
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (3, 1, 1, 0, []))
        text = self.run_in(self.work, "feat/new").stdout
        self.assertIn("索引の変更 3、作業ツリーの変更 1、追跡していないファイル 1、競合 0", text)
        self.assertNotIn(PRIVATE, text)

    def test_untracked_files_are_counted_one_by_one(self):
        """AC-05: ディレクトリの中の追跡していないファイルも、ディレクトリではなくファイルごとに数える。"""
        for name in ("new/a", "new/b", "new/deep/c", "d", "new/ignored.log"):
            self.write(name, "x")
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (0, 0, 4, 0, []))

    def test_index_only(self):
        """索引だけが変わり、作業ツリーのファイルは元のままの場合。"""
        self.write("tracked.txt", "3\n")
        self.git("add", "--", "tracked.txt")
        self.write("tracked.txt", "2\n")
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (1, 1, 0, 0, []))
        self.git("update-index", "--cacheinfo", f"100644,{self.git('hash-object', 'other.txt').strip()},tracked.txt")
        self.git("checkout-index", "-f", "tracked.txt")
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (1, 0, 0, 0, []))

    def test_user_settings_do_not_hide_changes(self):
        """AC-05: 利用者の設定で、追跡していないファイルとサブモジュールの変更が隠れない。"""
        settings = self.home / "gitconfig"
        settings.write_text("[status]\nshowUntrackedFiles = no\nshowStash = true\nshort = true\nbranch = true\n"
                            "relativePaths = false\n[diff]\nignoreSubmodules = all\n[color]\nui = always\n", encoding="utf-8")
        self.write("untracked.txt", "x")
        self.git("config", "status.showUntrackedFiles", "no")
        document = self.start(0, start_in="worktree", GIT_CONFIG_GLOBAL=str(settings))
        self.assertEqual(self.counts(document), (0, 0, 1, 0, []))

    def test_names_that_differ_only_in_case(self):
        """AC-05、規範 §2: `core.ignoreCase` が真でも、大文字と小文字だけが違う、追跡していないファイルを数える。"""
        self.git("config", "core.ignoreCase", "true")
        self.write("TRACKED.txt", "x")
        if (self.work / "tracked.txt").read_text(encoding="utf-8") == "x":
            self.skipTest("大文字と小文字を区別しないファイルシステムで実行している")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (0, 0, 1, 0, []))

    def test_excluded_place_that_differs_only_in_case(self):
        """規範 §2: 置き場所が除外されているかは、`core.ignoreCase` に従い、Git 自身と同じに判定する。"""
        self.write(".gitignore", ".WorkTrees/\n*.log\n")
        self.git("commit", "-q", "-m", "case", "--", ".gitignore")
        always = self.replies(policy('worktree.use = "always"'))
        for value, codes in (("true", []), ("false", ["WORKTREE-NOT-IGNORED"])):
            with self.subTest(value=value):
                self.git("config", "core.ignoreCase", value)
                self.assertEqual(self.codes(self.start(int(bool(codes)), replies=always, start_in="worktree")), codes)

    def test_untracked_file_inside_of_a_submodule(self):
        """規範 §2: 利用者の設定で隠していても、サブモジュールの中の追跡していないファイルを、サブモジュールの変更として数える。"""
        added = self.try_git("-c", "protocol.file.allow=always", "submodule", "--quiet", "add", str(self.template), "sub",
                             PATH=os.environ["PATH"])
        self.assertEqual(added.returncode, 0, added.stderr)
        self.git("commit", "-q", "-m", "sub")
        settings = self.home / "gitconfig"
        settings.write_text("[status]\nshowUntrackedFiles = no\n[diff]\nignoreSubmodules = all\n", encoding="utf-8")
        self.start(0, GIT_CONFIG_GLOBAL=str(settings))
        self.write("sub/untracked.txt", "x")
        document = self.start(0, start_in="worktree", GIT_CONFIG_GLOBAL=str(settings))
        self.assertEqual(self.counts(document), (0, 1, 0, 0, []))

    def test_change_inside_of_a_nested_submodule(self):
        """規範 §2: 利用者の設定で隠していても、サブモジュールの中のサブモジュールの変更を見落とさない。"""
        middle = self.home / "middle"
        shutil.copytree(self.template, middle)
        for place, source, name in ((middle, self.template, "inner"), (self.work, middle, "sub")):
            added = self.try_git("-c", "protocol.file.allow=always", "submodule", "--quiet", "add", str(source), name,
                                 cwd=place, PATH=os.environ["PATH"])
            self.assertEqual(added.returncode, 0, added.stderr)
            self.try_git("commit", "-q", "-m", name, cwd=place)
        filled = self.try_git("-c", "protocol.file.allow=always", "submodule", "--quiet", "update", "--init", "--recursive",
                              PATH=os.environ["PATH"])
        self.assertEqual(filled.returncode, 0, filled.stderr)
        settings = self.home / "gitconfig"
        settings.write_text("[diff]\nignoreSubmodules = all\n", encoding="utf-8")
        self.start(0, GIT_CONFIG_GLOBAL=str(settings))
        self.write("sub/inner/tracked.txt", "changed\n")
        document = self.start(0, start_in="worktree", GIT_CONFIG_GLOBAL=str(settings))
        self.assertEqual(self.counts(document), (0, 1, 0, 0, []))

    def test_partial_clone_fetches_nothing(self):
        """AC-01、規範 §2: 部分クローンで、名前の変更を調べるための内容の取得が起きない。"""
        source = self.home / "source"
        shutil.copytree(self.template, source)
        body = "".join(f"line {index}\n" for index in range(50))
        for name, text in (("old.txt", body), ("tracked.txt", "3\n")):
            (source / name).write_text(text, encoding="utf-8")
            self.try_git("add", "--", name, cwd=source)
        self.try_git("commit", "-q", "-m", "three", cwd=source)
        self.try_git("config", "uploadpack.allowFilter", "true", cwd=source)
        clone = self.home / "clone"
        made = self.try_git("clone", "-q", "--no-checkout", "--filter=blob:none", source.as_uri(), str(clone), PATH=os.environ["PATH"])
        self.assertEqual(made.returncode, 0, made.stderr)
        self.try_git("read-tree", "HEAD", cwd=clone)
        self.try_git("update-index", "--force-remove", "old.txt", cwd=clone)
        (clone / "new.txt").write_text(body + "more\n", encoding="utf-8")
        self.try_git("add", "--", "new.txt", cwd=clone)

        def objects() -> list[str]:
            return sorted(str(path) for path in (clone / ".git/objects").rglob("*"))

        before = objects()
        document = self.start(1, "feat/new", "--repo", "owner/repo", cwd=clone, start_in="worktree")
        self.assertEqual(document["changes"]["staged"], 2)
        self.assertEqual(objects(), before)
        self.try_git("status", cwd=clone, PATH=os.environ["PATH"])  # 対照: ふつうの `git status` は、内容を取得する
        self.assertNotEqual(objects(), before)

    def test_hidden_files_are_noticed(self):
        """規範 §2、§6: 変更を見ない指定のあるファイルの件数を示し、結果を変えない。取り出していないだけのファイルは数えない。"""
        self.git("update-index", "--assume-unchanged", "tracked.txt")
        self.git("update-index", "--skip-worktree", "other.txt")
        self.write("tracked.txt", "changed\n")
        self.write("other.txt", "changed\n")
        (self.work / "sub").mkdir()
        for directory in (self.work, self.work / "sub"):
            self.assertEqual(self.counts(self.start(0, cwd=directory, noticed="2件")), (0, 0, 0, 0, []))
        (self.work / "other.txt").unlink()
        self.start(0, noticed="1件")

    def test_sparse_checkout_is_not_noticed(self):
        self.write("far/a.txt", "x")
        self.git("add", "--", "far/a.txt")
        self.git("commit", "-q", "-m", "far")
        self.git("sparse-checkout", "set", "--cone", "near")
        self.assertFalse((self.work / "far").exists())
        self.assertIn("S far/a.txt", self.git("ls-files", "-v"))
        self.start(0)

    def stop_in(self, operation: str) -> None:
        """`feature` と `main` で同じ行を変え、`operation` を競合で止める。"""
        self.git("checkout", "-q", "-b", "side", self.older)
        self.write("tracked.txt", "side\n")
        self.git("commit", "-q", "-m", "side", "--", "tracked.txt")
        arguments = {"merge": ("merge", "main"), "rebase": ("rebase", "main"), "cherry-pick": ("cherry-pick", "main"),
                     "revert": ("revert", "--no-edit", "main")}[operation]
        self.assertNotEqual(self.try_git(*arguments).returncode, 0)

    def test_operations_in_progress(self):
        """AC-05: 途中のマージ、リベース、チェリーピック、打ち消し。競合の件数も示す。"""
        for operation in ("merge", "rebase", "cherry-pick", "revert"):
            with self.subTest(operation=operation):
                shutil.rmtree(self.work)
                shutil.copytree(self.template, self.work)
                self.stop_in(operation)
                document = self.start(0, start_in="worktree")
                self.assertIn(operation, document["changes"]["inProgress"])
                self.assertEqual(document["changes"]["unmerged"], 1)

    def test_sequence_after_a_resolved_commit(self):
        """AC-05、規範 §2: 複数のコミットのチェリーピックと打ち消しで、競合を `git commit` で解決した後も、途中の操作とする。"""
        self.write("tracked.txt", "3\n")
        self.git("commit", "-q", "-m", "three", "--", "tracked.txt")
        last, middle = self.git("rev-parse", "HEAD", "HEAD~1").split()
        for operation, commits in (("cherry-pick", (middle, last)), ("revert", (middle, self.older))):
            with self.subTest(operation=operation):
                self.git("checkout", "-q", "-f", "--detach", self.older if operation == "cherry-pick" else last)
                self.write("tracked.txt", "side\n")
                self.git("commit", "-q", "-m", "side", "--", "tracked.txt")
                self.assertNotEqual(self.try_git(operation, *commits).returncode, 0)
                self.write("tracked.txt", "resolved\n")
                self.git("add", "--", "tracked.txt")
                self.assertEqual(self.try_git("commit", "-q", "-m", "resolved").returncode, 0)
                for mark in ("CHERRY_PICK_HEAD", "REVERT_HEAD"):
                    self.assertFalse((self.work / ".git" / mark).exists())
                self.assertEqual(self.counts(self.start(0, start_in="worktree")), (0, 0, 0, 0, [operation]))
                (self.work / ".git/sequencer/todo").write_text("# unknown\n", encoding="utf-8")
                self.assertEqual(self.start(0, start_in="worktree")["changes"]["inProgress"], ["sequencer"])
                shutil.rmtree(self.work / ".git/sequencer")
                self.start(0)

    def test_operation_without_any_changed_file(self):
        """途中の操作だけがあり、変わったファイルがない場合も、変更とする。サブディレクトリからでも同じ。"""
        self.git("checkout", "-q", "-b", "side", self.older)
        self.try_git("commit", "-q", "--allow-empty", "-m", "empty")
        self.git("merge", "-q", "--no-commit", "-s", "ours", "main")
        (self.work / "sub").mkdir()
        for directory in (self.work, self.work / "sub"):
            self.assertEqual(self.counts(self.start(0, cwd=directory, start_in="worktree")), (0, 0, 0, 0, ["merge"]))

    def test_rebase_with_apply_backend_and_a_clean_stop(self):
        self.git("checkout", "-q", "-b", "side", self.older)
        self.write("other.txt", "side\n")
        self.git("commit", "-q", "-m", "side", "--", "other.txt")
        self.assertNotEqual(self.try_git("rebase", "--exec", "exit 1", "main").returncode, 0)
        self.assertEqual(self.counts(self.start(0, start_in="worktree")), (0, 0, 0, 0, ["rebase"]))
        self.try_git("rebase", "--abort")
        self.write("tracked.txt", "side\n")
        self.git("commit", "-q", "-m", "side 2", "--", "tracked.txt")
        self.assertNotEqual(self.try_git("rebase", "--apply", "main").returncode, 0)
        self.assertTrue((self.work / ".git/rebase-apply").is_dir())
        self.assertEqual(self.start(0, start_in="worktree")["changes"]["inProgress"], ["rebase"])

    def test_detached_head(self):
        self.git("checkout", "-q", "--detach", self.older)
        self.start(0)


class WorktreeTests(StartCase):
    """AC-06〜AC-08、規範 §5。"""

    def test_use_of_the_policy(self):
        """AC-06、AC-07: 常に使う方針なら、変更がなくても `worktree` とする。使わない方針で変更があれば、始められない。"""
        self.start(0, replies=self.replies(policy('worktree.use = "always"')), start_in="worktree")
        never = self.replies(policy('worktree.use = "never"'))
        self.start(0, replies=never)
        self.write("untracked.txt", "x")
        document = self.start(1, replies=never, start_in="worktree")
        self.assertEqual(self.codes(document), ["WORKTREE-NOT-ALLOWED"])
        self.assertIn("片付ける", document["blocked"][0]["message"])

    def test_directory_that_does_not_exist_yet(self):
        """AC-08: まだない置き場所でも、ディレクトリだけに当たる除外の規則に合う。除外されていなければ、始められない。"""
        for directory, codes in ((".worktrees", []), ("other/place", ["WORKTREE-NOT-IGNORED"]), ("logs/x.log", [])):
            with self.subTest(directory=directory):
                replies = self.replies(policy('worktree.use = "always"', f'worktree.directory = "{directory}"'))
                document = self.start(int(bool(codes)), replies=replies, start_in="worktree")
                self.assertEqual(self.codes(document), codes)
                self.assertEqual(document["worktree"], {"use": "always", "directory": directory})
                self.assertFalse((self.work / directory).exists())

    def test_existing_places(self):
        """AC-08、規範 §5: 置き場所か途中が、ファイルかシンボリックリンクなら、始められない。"""
        always = self.replies(policy('worktree.use = "always"', 'worktree.directory = ".worktrees/deep"'))
        (self.work / ".worktrees/deep").mkdir(parents=True)
        self.start(0, replies=always, start_in="worktree")
        shutil.rmtree(self.work / ".worktrees")
        outside = self.home / "outside"
        outside.mkdir()
        for prepare in (lambda: self.write(".worktrees/deep", "x"), lambda: self.write(".worktrees", "x"),
                        lambda: (self.work / ".worktrees").symlink_to(outside),
                        lambda: (self.work / ".worktrees").symlink_to("missing"),
                        lambda: ((self.work / ".worktrees").mkdir(), (self.work / ".worktrees/deep").symlink_to(outside))):
            prepare()
            with self.subTest(kind=sorted(path.name for path in self.work.glob(".worktrees*/*"))):
                document = self.start(1, replies=always, start_in="worktree")
                self.assertIn("WORKTREE-DIRECTORY", self.codes(document))
            if (self.work / ".worktrees").is_symlink() or (self.work / ".worktrees").is_file():
                (self.work / ".worktrees").unlink()
            else:
                shutil.rmtree(self.work / ".worktrees")
        self.assertEqual(list(outside.iterdir()), [])

    @unittest.skipIf(os.geteuid() == 0, "root は権限のないディレクトリも読める")
    def test_place_that_cannot_be_read(self):
        """AC-09: 置き場所の途中を読めなければ、置き場所を確かめられないとする。"""
        replies = self.replies(policy('worktree.use = "always"', 'worktree.directory = ".worktrees/closed/deep"'))
        closed = self.work / ".worktrees/closed"
        closed.mkdir(parents=True)
        closed.chmod(0)
        self.addCleanup(closed.chmod, 0o755)
        document = self.start(3, replies=replies, start_in="worktree")
        self.assertEqual(set(self.codes(document, "unresolved")), {"WORKTREE-UNRESOLVED"})

    def test_tracked_place_is_not_ignored(self):
        """AC-08: 除外の規則に合っていても、Git が追跡しているファイルがある場所は、除外されていない。"""
        self.write(".worktrees/kept.txt", "x")
        self.git("add", "-f", "--", ".worktrees/kept.txt")
        self.assertEqual(self.codes(self.start(1, start_in="worktree")), ["WORKTREE-NOT-IGNORED"])

    def test_from_an_additional_worktree(self):
        """規範 §5: 追加のワークツリーから実行しても、置き場所の基準はメインの作業ツリーのルートとする。変更は、今の作業ツリーを数える。"""
        self.git("worktree", "add", "-q", "-b", "fix/here", ".worktrees/here")
        here = self.work / ".worktrees/here"
        self.write("main-only.txt", "x")
        self.start(0, cwd=here)
        self.write(".worktrees/here/untracked.txt", "x")
        # 追加のワークツリーの除外の規則ではなく、メインの作業ツリーの規則を使う
        self.write(".worktrees/here/.gitignore", "")
        document = self.start(0, cwd=here, start_in="worktree")
        self.assertEqual(self.counts(document), (0, 1, 1, 0, []))
        self.write(".gitignore", "*.log\n")
        self.assertEqual(self.codes(self.start(1, cwd=here, start_in="worktree")), ["WORKTREE-NOT-IGNORED"])
        self.assertEqual(self.codes(self.start(1, "fix/here", cwd=here, start_in="worktree")), ["NAME-EXISTS", "WORKTREE-NOT-IGNORED"])

    def test_inside_of_a_submodule(self):
        """規範 §5: サブモジュールの中では、その作業ツリーのルートを基準にする。Git の一覧は、Git のディレクトリを示すことがある。"""
        parent = self.home / "parent"
        parent.mkdir()
        self.try_git("init", "-q", "-b", "main", cwd=parent)
        added = self.try_git("-c", "protocol.file.allow=always", "submodule", "--quiet", "add", str(self.work), "sub", cwd=parent,
                             PATH=os.environ["PATH"])  # `git submodule` はシェルの道具を使う
        self.assertEqual(added.returncode, 0, added.stderr)
        sub = parent / "sub"
        self.try_git("remote", "set-url", "origin", UPSTREAM, cwd=sub)
        always = self.replies(policy('worktree.use = "always"'))
        self.start(0, replies=always, cwd=sub, start_in="worktree")
        (sub / ".worktrees").symlink_to(self.home)
        self.assertIn("WORKTREE-DIRECTORY", self.codes(self.start(1, replies=always, cwd=sub, start_in="worktree")))

    def test_worktree_of_a_bare_repository(self):
        """規範 §5: メインの作業ツリーがなければ、置き場所を確かめられないとする。"""
        bare = self.home / "bare.git"
        self.git("clone", "-q", "--bare", str(self.work), str(bare))
        self.try_git("remote", "set-url", "origin", UPSTREAM, cwd=bare)
        self.try_git("update-ref", "refs/remotes/origin/main", self.commit, cwd=bare)
        self.try_git("worktree", "add", "-q", str(self.home / "linked"), "main", cwd=bare)
        self.start(0, cwd=self.home / "linked")
        always = self.replies(policy('worktree.use = "always"'))
        document = self.start(3, replies=always, cwd=self.home / "linked", start_in="worktree")
        self.assertEqual(self.codes(document, "unresolved"), ["WORKTREE-UNRESOLVED"])


class OutsideTests(StartCase):
    """AC-09、規範 §1: Git の作業ツリーでない場合と、Git の失敗。"""

    def test_outside_of_a_worktree(self):
        outside = self.home / "outside"
        outside.mkdir()
        document = self.start(3, "feat/new", "--repo", "owner/repo", cwd=outside, start_in=None, noticed="確かめられない")
        self.assertEqual(self.codes(document, "unresolved"), ["BASE-UNRESOLVED", "CHANGES-UNRESOLVED", "NAME-UNRESOLVED"])
        self.assertIn("変更を見ない指定", document["notices"][-1])
        self.assertEqual((document["changes"], document["base"]["local"]), (None, []))
        always = self.replies(policy('worktree.use = "always"'))
        document = self.start(3, "feat/new", "--repo", "owner/repo", replies=always, cwd=outside, start_in="worktree", noticed="確かめられない")
        self.assertIn("WORKTREE-UNRESOLVED", self.codes(document, "unresolved"))
        self.assertIn("CHANGES-UNRESOLVED", self.codes(document, "unresolved"))

    def test_bare_repository(self):
        """bare のリポジトリでは、名前の衝突は調べられ、起点と変更は確かめられない。"""
        self.git("clone", "-q", "--bare", str(self.work), str(self.home / "bare.git"))
        document = self.start(3, "feat/new", "--repo", "owner/repo", cwd=self.home / "bare.git", start_in=None,
                              noticed="確かめられない")
        self.assertEqual(self.codes(document, "unresolved"), ["BASE-UNRESOLVED", "CHANGES-UNRESOLVED"])

    def test_each_git_failure(self):
        """AC-09: `git` のどれかが失敗しても、残りを確かめ、確かめられない確認を示す。標準エラー出力は写さない。"""
        git = (self.bin / "git").resolve()
        self.remove("git")
        cases = (("*for-each-ref*refs/heads/", None, "NAME-UNRESOLVED", "current"), ("*check-ref-format*", None, "NAME-UNRESOLVED", "current"),
                 ("*worktree*list*", None, "NAME-UNRESOLVED", "current"),
                 ("*for-each-ref*refs/remotes/*", None, "BASE-UNRESOLVED", "current"), ("remote", None, "BASE-UNRESOLVED", "current"),
                 ("*porcelain=v2*", None, "CHANGES-UNRESOLVED", None), ("*git-path*", None, "CHANGES-UNRESOLVED", None),
                 ("*check-ignore*", "always", "WORKTREE-UNRESOLVED", "worktree"))
        for pattern, use, code, start_in in cases:
            with self.subTest(pattern=pattern):
                (self.bin / "git").write_text(
                    f'#!/bin/sh\ncase "$*" in {pattern}) echo "{SECRET}" >&2; exit 128;; esac\nexec "{git}" "$@"\n', encoding="utf-8")
                (self.bin / "git").chmod(0o755)
                replies = self.replies(policy(f'worktree.use = "{use}"') if use else None)
                document = self.start(3, "feat/new", "--repo", "owner/repo", replies=replies, start_in=start_in)
                self.assertEqual(self.codes(document, "unresolved"), [code])
        # 一覧は、名前の衝突と置き場所の両方に使う。変更を見ない指定を読めないことは、結果を変えない
        for pattern, code, expected, noticed in (("*worktree*list*", 3, ["NAME-UNRESOLVED", "WORKTREE-UNRESOLVED"], None),
                                                 ("*ls-files*", 0, [], "確かめられない")):
            (self.bin / "git").write_text(
                f'#!/bin/sh\ncase "$*" in {pattern}) echo "{SECRET}" >&2; exit 128;; esac\nexec "{git}" "$@"\n', encoding="utf-8")
            document = self.start(code, "feat/new", "--repo", "owner/repo", start_in="worktree", noticed=noticed,
                                  replies=self.replies(policy('worktree.use = "always"')))
            self.assertEqual(self.codes(document, "unresolved"), expected)

    def test_git_is_not_available(self):
        self.remove("git")
        document = self.start(3, "feat/new", "--repo", "owner/repo", start_in=None, noticed="確かめられない")
        self.assertEqual(set(self.codes(document, "unresolved")), {"BASE-UNRESOLVED", "CHANGES-UNRESOLVED", "NAME-UNRESOLVED"})


class StageTests(StartCase):
    """AC-10: 引数、方針、対象の誤りと、続けられなくなった場合。"""

    def test_errors_of_the_policy_and_the_target(self):
        pinned = f"{REPOSITORY}/contents/{POLICY_FILE}?ref={self.commit}"
        for code, changes, error in ((4, {pinned: not_found()}, "POLICY-NOT-FOUND"), (4, {pinned: policy_file("x = 1\n")}, "POLICY-KEY-UNKNOWN"),
                                     (3, {REPOSITORY: message(403)}, "GITHUB-UNRESOLVED"), (3, {HEAD: message(409)}, "GITHUB-UNRESOLVED"),
                                     (4, {REPOSITORY: repository(fork=True)}, "TARGET-UNDECIDED")):
            with self.subTest(error=error):
                document = self.start(code, replies=self.replies(**changes), start_in=None)
                self.assertIn(error, [entry["code"] for entry in document["errors"]])
                self.assertEqual((document["blocked"], document["unresolved"], document["changes"]), ([], [], None))

    def test_argument_errors(self):
        """AC-10: 引数の誤りは、GitHub への要求を行わずに終了コード4で終わる。"""
        for arguments in ((), ("a", "b"), ("-x",), ("a", "--draft", "x"), ("a", "--repo", "x")):
            result = self.run_in(self.work, *arguments)
            self.assertEqual((result.code, result.stdout), (4, ""), arguments)
            self.assertIn("start-check <ブランチの名前>", result.stderr)
        self.assertEqual(self.gh_calls(), [])

    def test_gh_disappears_on_the_way(self):
        """規範 §1: 途中で `gh` を起動できなくなれば、終了コード3とし、見つけていた理由も示さない。"""
        pinned = f"{REPOSITORY}/contents/{POLICY_FILE}?ref={self.commit}"
        self.git("update-ref", "refs/remotes/origin/main", self.older)
        replies = self.replies()
        replies[pinned]["last"] = True
        document = self.start(3, replies=replies, start_in=None)
        self.assertEqual([error["code"] for error in document["errors"]], ["GH-UNAVAILABLE"])
        self.assertEqual((document["blocked"], document["base"]["commit"]), ([], self.commit))

    def test_unexpected_exception(self):
        """規範 §1: 読み取り、判定、組立てのどこで例外が起きても、始められないことの終了コード1にせず、3で終わる。"""
        self.git("update-ref", "refs/remotes/origin/main", self.older)
        self.install_gh(self.replies())
        for owner, name in ((gitstate, "read_state"), (cli, "judge"), (cli.startrender, "_reasons_document")):
            with self.subTest(name=name), mock.patch.dict(os.environ, self.environment(), clear=True), \
                    mock.patch.object(owner, name, side_effect=[RuntimeError(SECRET), [], []]):
                previous = os.getcwd()
                os.chdir(self.work)
                try:
                    text, status = cli._execute(cli.arguments.Options("start-check", None, None, "json", "feat/new"))
                finally:
                    os.chdir(previous)
                self.assertEqual((status, [error["code"] for error in json.loads(text)["errors"]]), ("unresolved", ["INTERNAL"]))
                self.assertNotIn(SECRET, text)


class ReadOnlyTests(StartCase):
    """AC-01: GitHub、Git の参照と索引、作業ツリーを変えない。"""

    def snapshot(self, root: Path) -> dict[str, tuple[int, int, bytes]]:
        """ディレクトリを含む、すべてのファイルの種類、更新日時、内容。`.git` の中も含む。"""
        paths = [root, *sorted(root.rglob("*"))]
        return {str(path): (path.lstat().st_mode, path.lstat().st_mtime_ns,
                            path.read_bytes() if path.is_file() and not path.is_symlink() else b"") for path in paths}

    def test_nothing_is_written(self):
        """更新日時だけが変わったファイルがあると、ふつうの `git status` は索引を書き換える。道具は書き換えない。"""
        skill = self.work / "skills/scripts"
        shutil.copytree(SCRIPTS, skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.git("add", "--", "skills")
        self.git("commit", "-q", "-m", "tool", "--", "skills")
        self.git("worktree", "add", "-q", "-b", "fix/here", ".worktrees/here")
        self.write("untracked.txt", "x")
        marker = self.home / "fsmonitor-ran"
        hook = self.home / "fsmonitor"
        hook.write_text(f"#!/bin/sh\n: > '{marker}'\n", encoding="utf-8")
        hook.chmod(0o755)
        self.git("config", "core.fsmonitor", str(hook))
        self.git("config", "core.untrackedCache", "true")
        for path in (self.work / "tracked.txt", self.work / ".worktrees/here/tracked.txt"):
            os.utime(path, (1, 1))
        before = self.snapshot(self.work)
        self.assertGreater(len(before), 60)
        for directory in (self.work, self.work / ".worktrees/here"):
            for name, code in (("feat/new", 0), ("docs/X", 1)):
                self.clear_calls()
                self.install_gh(self.replies())
                completed = subprocess.run(
                    [sys.executable, str(skill / "github_setup.py"), "start-check", name], cwd=directory,
                    env=self.environment(**DEFAULT_PYCACHE), stdin=subprocess.DEVNULL, capture_output=True, timeout=CHILD_TIMEOUT, check=False)
                self.assertEqual((completed.returncode, completed.stderr), (code, b""), completed.stdout.decode())
                self.assert_planned_gets()
                self.assertEqual(len(self.gh_calls()), 4)
                self.assertEqual(self.snapshot(self.work), before)
        self.assertFalse(marker.exists())
        self.assertEqual(list(self.work.rglob("__pycache__")), [])
        self.git("status")  # 対照: ふつうの `git status` なら、索引が変わり、fsmonitor も起動する
        self.assertNotEqual(self.snapshot(self.work), before)
        self.assertTrue(marker.exists())

    def test_output_does_not_depend_on_the_hash_seed(self):
        for name in ("feat/new/b", "feat/new/a", "Feat/New/c"):
            self.git("update-ref", f"refs/heads/{name}", self.commit)
        self.git("remote", "add", "z", UPSTREAM)
        self.write("untracked.txt", "x")
        self.install_gh(self.replies(**{BRANCHES: listed(names("main", "feat", "FEAT/new"))}))
        results = [self.run_in(self.work, "feat/new", "--format", "json", PYTHONHASHSEED=seed) for seed in ("0", "1", "4242")]
        self.assertEqual({result.code for result in results}, {1})
        self.assertEqual(len({result.stdout for result in results}), 1)


class SharedCodeTests(unittest.TestCase):
    def test_reads_do_not_mix_missing_and_unreadable_remotes(self):
        """`policy` と `check` は、一覧を読めない場合をリモートがない場合と同じとし、`start-check` は見分ける。"""
        with mock.patch.object(gitremote, "output_of", return_value=None):
            self.assertIsNone(gitremote.read_remotes())
            self.assertEqual(gitremote.fetch_remotes(), [])


if __name__ == "__main__":
    unittest.main()
