"""コマンド `policy` の結合試験（REQ-016 AC-01〜AC-05、AC-08〜AC-12、規範 §2、§3、§5）。

偽の `gh` と実際の `git` を使い、実際の GitHub と通信しない。
"""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import github_harness as harness  # noqa: E402
from github_harness import (  # noqa: E402
    COMMIT, CONTENTS, HEAD, OTHER_COMMIT, POLICY, POLICY_FILE, REPOSITORY, SCRIPTS, SECRET, ToolCase, failure, head,
    http, not_found, policy_file, policy_text, repository, routes,
)

REPO = ("--repo", "owner/repo")


class DefaultBranchTests(ToolCase):
    """AC-01、AC-02: 既定のブランチの版だけを読む。"""

    def test_target_branch_and_commit_are_shown(self):
        """AC-01: 対象のリポジトリ（応答の `full_name`）、既定のブランチの名前、読んだコミットの ID を示す。"""
        self.install_gh({"repos/OWNER/repo": repository("Owner/Repo", branch="release/1"),
                         "repos/Owner/Repo/git/ref/heads/release/1": head("release/1"),
                         f"repos/Owner/Repo/contents/{POLICY_FILE}?ref={COMMIT}": policy_file(policy_text("default"))})
        document = self.assert_result(self.run_json("--repo", "OWNER/repo"), 0)
        self.assertEqual(document["repository"], "Owner/Repo")
        self.assertEqual(document["source"], {"kind": "default-branch", "path": POLICY_FILE, "branch": "release/1",
                                              "commit": COMMIT})
        text = self.run_tool("policy", "--repo", "OWNER/repo")
        self.assertEqual((text.code, text.stderr), (0, ""))
        for part in ("Owner/Repo", "release/1", COMMIT, 'merge.requiredChecks = ["default"]', 'automation.merge = "ask"'):
            self.assertIn(part, text.stdout)

    def test_only_the_default_branch_version_is_used(self):
        """AC-02: 作業ツリー、索引、手元の既定のブランチ、ほかのブランチに違う方針があっても、使わない。"""
        self.init_repository("https://github.com/owner/repo.git")
        self.write(POLICY_FILE, policy_text("local-main"))
        self.git("add", "--", POLICY_FILE)
        self.git("commit", "-q", "-m", "local")
        self.git("checkout", "-q", "-b", "feature")
        self.write(POLICY_FILE, policy_text("local-feature"))
        self.git("commit", "-q", "-m", "feature", "--", POLICY_FILE)
        self.write(POLICY_FILE, policy_text("index"))
        self.git("add", "--", POLICY_FILE)
        self.write(POLICY_FILE, policy_text("worktree"))
        # ブランチの名前か、版を指定しない取得なら、違う方針が返る
        self.install_gh({**routes(), CONTENTS: policy_file(policy_text("unpinned")),
                         f"{CONTENTS}?ref=main": policy_file(policy_text("by-name")),
                         f"{CONTENTS}?ref=feature": policy_file(policy_text("remote-feature")),
                         f"{CONTENTS}?ref={OTHER_COMMIT}": policy_file(policy_text("other-commit"))})
        for arguments in ((), REPO):
            with self.subTest(arguments=arguments):
                document = self.assert_result(self.run_json(*arguments), 0)
                self.assertEqual(document["policy"]["merge"], {"requiredChecks": ["default"]})

    def test_requests_are_pinned_read_only_gets(self):
        """AC-02、規範 §3.2: 3つの要求がどれも github.com への GET で、方針はコミットの ID を指定して取得する。"""
        self.install_gh(routes())
        self.assert_result(self.run_json(*REPO), 0)
        self.assertEqual(self.endpoints(), [REPOSITORY, HEAD, POLICY])
        for call in self.gh_calls():
            argv = call["argv"]
            self.assertEqual(argv[0], "api")
            self.assertEqual(argv[argv.index("--method") + 1], "GET")
            self.assertEqual(argv[argv.index("--hostname") + 1], "github.com")
            self.assertTrue(any(value.startswith("X-GitHub-Api-Version: ") for value in argv))
            # GET のほかのメソッドと、本文を送る（`gh` が POST に変える）オプションを使わない
            self.assertEqual(sum(value in ("--method", "-X") or value.startswith(("--method=", "-X")) for value in argv), 1)
            self.assertFalse({"-f", "-F", "--field", "--raw-field", "--input"} & set(argv))

    def test_policy_errors_in_the_default_branch(self):
        """AC-05: 既定のブランチの版の誤りを、読んだ版とともに示す。"""
        text = 'schemaVersion = "1.0"\nextra = 1\n[merge]\nmethods = ["merge", 1]\n'
        self.install_gh(routes(policy=policy_file(text)))
        result = self.run_json(*REPO)
        document = self.assert_result(result, 4, "POLICY-KEY-UNKNOWN", "POLICY-TYPE")
        self.assertEqual(result.codes, [("POLICY-KEY-UNKNOWN", "extra"), ("POLICY-TYPE", "merge.methods[1]")])
        self.assertEqual((document["repository"], document["source"]["commit"]), ("owner/repo", COMMIT))

    def test_policy_content_errors_in_the_default_branch(self):
        """AC-05、規範 §5.2: 内容を読めない場合と、通常のファイルでない場合。"""
        cases = {
            "POLICY-TOML": policy_file("[merge\n"),
            "POLICY-ENCODING": policy_file("\ufeff" + policy_text("bom")),
            "POLICY-TOO-LARGE": policy_file(policy_text("large") + "#" * 16 * 1024),
            "POLICY-NOT-FILE": http(200, []),
        }
        for code, reply in cases.items():
            with self.subTest(code=code):
                self.install_gh(routes(policy=reply))
                self.assert_result(self.run_json(*REPO), 4, code)


class MissingOrUnresolvedTests(ToolCase):
    """AC-04 と AC-08 の区別。"""

    def test_no_policy_is_confirmed_at_the_pinned_commit(self):
        """AC-04: リポジトリと先頭のコミットを読めたうえで、その ID を指定した取得が404なら、方針がないとする。"""
        self.init_repository()
        self.write(POLICY_FILE, policy_text("worktree"))
        self.install_gh({**routes(policy=not_found()), f"{CONTENTS}?ref=main": policy_file(policy_text("by-name"))})
        document = self.assert_result(self.run_json(*REPO), 4, "POLICY-NOT-FOUND")
        self.assertEqual(document["repository"], "owner/repo")
        self.assertEqual(document["source"], {"kind": "default-branch", "path": POLICY_FILE, "branch": "main",
                                              "commit": COMMIT})

    def test_other_failures_are_not_reported_as_a_missing_policy(self):
        """AC-08: ほかの404、認証と権限の不足、通信の失敗、解釈できない応答は、確かめられないとする。"""
        failures = {
            "401": http(401, {"message": SECRET}), "403": http(403, {"message": SECRET}),
            "429": http(429, {"message": SECRET}), "500": http(500, SECRET), "503": http(503, SECRET),
            "409": http(409, {"message": "Git Repository is empty."}),
            "通信の失敗": failure(1, f"error connecting to api.github.com {SECRET}"),
            "認証情報がない": failure(4), "壊れた JSON": http(200, "{" + SECRET), "空の本文": http(200, ""),
            "形の違う JSON": http(200, {"message": SECRET}), "途中の失敗": http(200, "{}", exit_code=1),
        }
        stages = {
            "repository": (None, None, None, 1), "head": ("owner/repo", "main", None, 2),
            "policy": ("owner/repo", "main", COMMIT, 3),
        }
        for stage, (name, branch, commit, count) in stages.items():
            replies = failures if stage == "policy" else {**failures, "404": not_found()}
            for reason, reply in replies.items():
                with self.subTest(stage=stage, reason=reason):
                    (self.bin / "gh.log").unlink(missing_ok=True)
                    self.install_gh(routes(**{stage: reply}))
                    document = self.assert_result(self.run_json(*REPO), 3, "GITHUB-UNRESOLVED")
                    self.assertEqual(document["repository"], name)
                    self.assertEqual((document["source"]["branch"], document["source"]["commit"]), (branch, commit))
                    self.assertEqual(len(self.endpoints()), count)
                    if reason.isdigit():
                        self.assertIn(f"HTTP {reason}", document["errors"][0]["message"])

    def test_gh_is_not_available(self):
        """AC-08: `gh` が `PATH` にないか、実行できない。"""
        (self.bin / "gh").chmod(0o644)
        self.assert_result(self.run_json(*REPO), 3, "GH-UNAVAILABLE")
        self.remove("gh")
        self.assert_result(self.run_json(*REPO), 3, "GH-UNAVAILABLE")

    def test_draft_does_not_hide_an_unresolved_target(self):
        """AC-08: 正しい草案があっても、対象のリポジトリを確かめられなければ、終了コード3とする。"""
        self.write("draft.toml", policy_text("draft"))
        self.install_gh({REPOSITORY: not_found()})
        document = self.assert_result(self.run_json(*REPO, "--draft", "draft.toml"), 3, "GITHUB-UNRESOLVED")
        self.assertEqual(document["source"]["kind"], "draft")


class DraftTests(ToolCase):
    """AC-03、AC-09: 草案。"""

    def test_draft_is_used_instead_of_the_default_branch(self):
        """AC-03: 草案を読み、対象のリポジトリと、草案を使ったことを示す。既定のブランチの版は取得しない。"""
        path = self.write("sub/draft.toml", policy_text("draft"))
        self.install_gh(routes())
        for written in ("sub/draft.toml", "./sub/../sub/draft.toml", str(path)):
            with self.subTest(path=written):
                document = self.assert_result(self.run_json(*REPO, "--draft", written), 0)
                self.assertEqual(document["repository"], "owner/repo")
                self.assertEqual(document["source"], {"kind": "draft", "path": written, "branch": None, "commit": None})
                self.assertEqual(document["policy"]["merge"], {"requiredChecks": ["draft"]})
        self.assertEqual(set(self.endpoints()), {REPOSITORY})
        self.assertIn("草案", self.run_tool("policy", *REPO, "--draft", "sub/draft.toml").stdout)

    def test_symbolic_link_to_a_regular_file_is_read(self):
        """AC-03、規範 §5: シンボリックリンクは、たどった先が通常のファイルなら読む。"""
        self.write("sub/draft.toml", policy_text("linked"))
        (self.work / "link.toml").symlink_to("sub/draft.toml")
        self.install_gh(routes())
        document = self.assert_result(self.run_json(*REPO, "--draft", "link.toml"), 0)
        self.assertEqual((document["source"]["path"], document["policy"]["merge"]),
                         ("link.toml", {"requiredChecks": ["linked"]}))

    def test_unreadable_draft_is_not_replaced(self):
        """AC-09: 草案を読めなければ、理由を示し、既定のブランチの版で代えない。"""
        self.install_gh(routes())
        (self.work / "directory").mkdir()
        os.mkfifo(self.work / "pipe")
        (self.work / "dangling").symlink_to("missing")
        for path in ("missing.toml", "directory", "pipe", "dangling", ""):
            with self.subTest(path=path):
                document = self.assert_result(self.run_json(*REPO, f"--draft={path}"), 4, "DRAFT-UNREADABLE")
                self.assertEqual((document["repository"], document["source"]["path"]), (None, path))
        self.assertEqual(self.endpoints(), [])

    @unittest.skipIf(os.geteuid() == 0, "root は権限のないファイルも読める")
    def test_draft_without_permission(self):
        self.write("draft.toml", policy_text("draft")).chmod(0)
        document = self.assert_result(self.run_json(*REPO, "--draft", "draft.toml"), 4, "DRAFT-UNREADABLE")
        self.assertIn("権限", document["errors"][0]["message"])

    def test_draft_errors_come_before_gh_and_the_target(self):
        """AC-05、規範 §2: 草案の誤りは、`gh` も `git` もない環境でも終了コード4とする。"""
        self.remove("gh")
        self.remove("git")
        cases = {"POLICY-KEY-MISSING": "", "POLICY-TOML": "=", "POLICY-ENCODING": b"\xff",
                 "POLICY-TOO-LARGE": "#" * (16 * 1024 + 1),
                 "POLICY-MERGE-METHOD": 'schemaVersion = "1.0"\nmerge = {methods = ["merge"], defaultMethod = "squash"}\n'}
        for code, content in cases.items():
            with self.subTest(code=code):
                self.write("draft.toml", content)
                self.assert_result(self.run_json("--draft", "draft.toml"), 4, code)
        self.write("draft.toml", policy_text("draft"))
        self.assert_result(self.run_json(*REPO, "--draft", "draft.toml"), 3, "GH-UNAVAILABLE")

    def test_size_limit(self):
        """規範 §1: 草案も既定のブランチの版も、16 KiB ちょうどは読み、1バイト超えれば誤りとする。"""
        exact = policy_text("x").ljust(16 * 1024, "#")
        for text, code, errors in ((exact, 0, ()), (exact + "#", 4, ("POLICY-TOO-LARGE",))):
            with self.subTest(size=len(text)):
                self.write("draft.toml", text)
                self.install_gh(routes(policy=policy_file(text)))
                self.assert_result(self.run_json(*REPO, "--draft", "draft.toml"), code, *errors)
                self.assert_result(self.run_json(*REPO), code, *errors)


class TargetTests(ToolCase):
    """AC-10〜AC-12: 対象のリポジトリ。"""

    def assert_undecided(self, *candidates: str) -> None:
        document = self.assert_result(self.run_json(), 4, "TARGET-UNDECIDED")
        self.assertIsNone(document["repository"])
        message = document["errors"][0]["message"]
        self.assertIn("--repo", message)
        for name in candidates:
            self.assertIn(name, message)

    def test_repo_argument_ignores_the_remotes(self):
        """AC-10: 引数で指定されたリポジトリだけを対象とし、リモートを読まない。フォークでもよい。"""
        self.init_repository("https://github.com/other/one", "https://github.com/other/two")
        self.install_gh(routes(repository=repository(fork=True)))
        self.assertEqual(self.assert_result(self.run_json(*REPO), 0)["repository"], "owner/repo")
        self.remove("git")
        self.assert_result(self.run_json(*REPO), 0)
        self.assertEqual(set(self.endpoints()), {REPOSITORY, HEAD, POLICY})

    def test_single_remote_repository(self):
        """AC-11: リモートが指す GitHub のリポジトリが1つなら、それを対象とする。GitHub でないリモートは数えない。"""
        self.init_repository("git@github.com:owner/repo.git", "/srv/git/mirror.git", "https://gitlab.com/x/y",
                             "http://example.org/x/y", "file:///srv/z")
        self.install_gh(routes())
        self.assertEqual(self.assert_result(self.run_json(), 0)["repository"], "owner/repo")

    def test_two_remotes_of_the_same_repository(self):
        """AC-11: 大文字と小文字（ホストの名前を含む）、URL の形だけが違う2つのリモートは、同じリポジトリとする。"""
        self.init_repository("https://GitHub.com/owner/repo.git", "ssh://git@github.com/OWNER/Repo")
        self.install_gh(routes())
        self.assertEqual(self.assert_result(self.run_json(), 0)["repository"], "owner/repo")

    def test_fetch_url_after_git_configuration(self):
        """規範 §3.1: 取得用の URL を読む。`insteadOf` の置き換えに従い、送信用の URL は数えない。"""
        self.init_repository("gh:owner/repo")
        self.git("config", "url.https://github.com/.insteadOf", "gh:")
        self.git("remote", "set-url", "--push", "remote0", "https://github.com/me/repo")
        self.install_gh(routes())
        self.assert_result(self.run_json(), 0)

    def test_no_github_remote(self):
        """AC-12: 候補が0。リモートがない、GitHub でない、作業ツリーでない、`git` を起動できない。"""
        self.assert_undecided()  # Git のリポジトリの外
        self.init_repository()
        self.assert_undecided()
        self.git("remote", "add", "origin", "https://gitlab.com/owner/repo")
        self.assert_undecided()
        self.git("remote", "add", "github", "https://github.com/owner/repo")
        self.remove("git")
        self.assert_undecided()
        self.assertEqual(self.endpoints(), [])

    def test_bare_repository_is_not_a_worktree(self):
        """AC-12: 作業ツリーのないリポジトリのリモートは読まない。"""
        self.git("init", "-q", "--bare")
        self.git("remote", "add", "origin", "https://github.com/owner/repo")
        self.assert_undecided()

    def test_two_different_repositories(self):
        """AC-12: 候補が2つ以上なら、候補をすべて示し、`gh` を呼ばない。"""
        self.init_repository("https://github.com/owner/repo", "https://github.com/upstream/repo")
        self.install_gh(routes())
        self.assert_undecided("owner/repo", "upstream/repo")
        self.assertEqual(self.endpoints(), [])

    def assert_unreadable(self, name: str) -> None:
        """読めないリモート `name` と候補を示し、URL を示さず、`gh` を呼ばない。"""
        self.assert_undecided(f"`{name}`", "owner/repo")
        self.assertNotIn("alice", self.run_json().stdout)
        self.assertEqual(self.endpoints(), [])

    def test_unreadable_github_remote(self):
        """AC-12、規範 §3.1: 形に合わない GitHub の URL のリモートがあれば、候補が1つでも対象を決めない。"""
        self.init_repository("https://github.com/owner/repo")
        self.install_gh(routes())
        for url in ("https://alice:hunter2@github.com:443/other/repo", "ssh://git@ssh.github.com:443/other/repo",
                    "alice@github.com:other/repo", "http://github.com/other/repo", "git://github.com/other/repo",
                    "https://www.github.com/other/repo", "git@github.com-work:org/app.git", "git@github-work:org/app",
                    "github-work:org/app", "git@git.example.org:org/app", "ssh://git@git.example.org/org/app",
                    "ext::ssh git@github.com %S org/app"):
            with self.subTest(url=url):
                self.git("remote", "add", "odd", url)
                self.assert_unreadable("odd")
                self.git("remote", "remove", "odd")
        self.assert_result(self.run_json(), 0)

    def test_url_rewritten_to_an_ssh_alias(self):
        """AC-12、規範 §3.1: `insteadOf` で SSH の別名に替わるリモートは、替わった後の URL で判定する。"""
        self.init_repository("https://github.com/owner/repo", "https://github.com/org/app")
        self.git("config", "url.git@github-work:org/.insteadOf", "https://github.com/org/")
        self.install_gh(routes())
        self.assert_unreadable("remote1")

    def test_remote_without_a_url(self):
        """AC-12、規範 §3.1: 取得用の URL の設定がないリモートも、読めないリモートとする。"""
        self.init_repository("https://github.com/owner/repo")
        self.git("config", "remote.nourl.fetch", "+refs/heads/*:refs/remotes/nourl/*")
        self.install_gh(routes())
        self.assert_unreadable("nourl")

    def test_git_fails_to_give_a_url_or_the_list(self):
        """AC-12、規範 §3.1: `get-url` の失敗は読めないリモート、一覧の失敗は候補が0の場合と同じとする。"""
        self.init_repository("https://github.com/owner/repo", "https://github.com/other/repo")
        self.install_gh(routes())
        git = (self.bin / "git").resolve()
        self.remove("git")
        for pattern, check in (('"remote get-url -- remote1"', lambda: self.assert_unreadable("remote1")),
                               ('"remote"', lambda: self.assert_undecided("候補は0件"))):
            with self.subTest(pattern=pattern):
                (self.bin / "git").write_text(
                    f'#!/bin/sh\ncase "$*" in {pattern}) echo "https://alice@x" >&2; exit 2;; esac\nexec "{git}" "$@"\n',
                    encoding="utf-8")
                (self.bin / "git").chmod(0o755)
                check()

    def test_fork(self):
        """AC-12: ただ1つの候補がフォークなら、`--repo` を求める。"""
        self.init_repository("https://github.com/owner/repo")
        self.install_gh(routes(repository=repository(fork=True)))
        self.assert_undecided("owner/repo")
        self.assertEqual(self.endpoints(), [REPOSITORY])

    def test_fork_cannot_be_confirmed(self):
        """AC-08: フォークかどうかを確かめられなければ、終了コード3とする。"""
        self.init_repository("https://github.com/owner/repo")
        self.install_gh(routes(repository=http(200, {"full_name": "owner/repo", "default_branch": "main"})))
        self.assert_result(self.run_json(), 3, "GITHUB-UNRESOLVED")
        self.install_gh(routes(repository=failure(1)))
        self.assert_result(self.run_json(), 3, "GITHUB-UNRESOLVED")


class ArgumentTests(ToolCase):
    """規範 §5: 引数の誤り。"""

    def test_argument_errors_go_to_stderr_only(self):
        self.install_gh(routes())
        for arguments in ((), ("policy", "--repo", "x"), ("policy", *REPO, *REPO), ("policy", "--form", "json"),
                          ("policy", "--format", "xml"), ("policy", "--draft", "missing.toml", "--nope"),
                          ("policy", "--help"), ("--help", "--help"), ("-h",)):
            with self.subTest(arguments=arguments):
                result = self.run_tool(*arguments)
                self.assertEqual((result.code, result.stdout), (4, ""))
                self.assertIn("エラー: ", result.stderr)
                self.assertIn("使い方: ", result.stderr)
        self.assertEqual(self.endpoints(), [])


    def test_help(self):
        """規範 §5: `--help` は使い方を標準出力に書き、終了コード0で終わる。`git` と `gh` を起動しない。"""
        self.remove("git")
        result = self.run_tool("--help")
        self.assertEqual((result.code, result.stderr), (0, ""))
        for part in ("使い方: ", "policy", "--repo", "--draft", "--format", "--help"):
            self.assertIn(part, result.stdout)
        self.assertEqual(self.gh_calls(), [])


class DisclosureTests(ToolCase):
    """規範 §3.1、§5.3: 認証情報と、外から得た文面を出力しない。"""

    def assert_silent(self, *arguments: str, words: tuple[str, ...], **environment: str) -> None:
        for output_format in ("json", "text"):
            result = self.run_tool("policy", "--format", output_format, *arguments, **environment)
            for word in words:
                self.assertNotIn(word, result.stdout + result.stderr)

    def test_credentials_in_remote_urls(self):
        words = ("alice", "hunter2")
        self.init_repository("https://alice:hunter2@github.com/owner/repo")
        self.install_gh(routes())
        self.assertEqual(self.assert_result(self.run_json(), 0)["repository"], "owner/repo")
        self.assert_silent(words=words)
        self.assertNotIn("hunter2", json.dumps([call["argv"] for call in self.gh_calls()]))
        self.install_gh({REPOSITORY: not_found()})
        self.assert_silent(words=words)
        self.git("remote", "add", "other", "https://alice:hunter2@github.com/other/repo")
        self.assert_silent(words=words)
        result = self.run_tool("policy", "--repo", "https://alice:hunter2@github.com/owner/repo")
        self.assertEqual(result.code, 4)
        self.assertNotIn("hunter2", result.stdout + result.stderr)

    def test_environment_and_gh_messages(self):
        """`gh` の標準エラー出力と、認証情報の環境変数を写さない。詳細出力の環境変数を `gh` に渡さない。"""
        for reply in (not_found(), failure(1), failure(4), http(200, SECRET)):
            self.install_gh({REPOSITORY: reply})
            self.assert_silent(*REPO, words=(SECRET, "token-value"), GH_TOKEN="token-value", GH_DEBUG="api", DEBUG="1",
                               GH_FORCE_TTY="100", CLICOLOR_FORCE="1", GH_PAGER="cat")
        for call in self.gh_calls():
            self.assertEqual(call["environment"].get("GH_TOKEN"), "token-value")  # 認証は `gh` に任せる
            self.assertFalse({"GH_DEBUG", "DEBUG", "GH_FORCE_TTY", "CLICOLOR_FORCE", "GH_PAGER"} & set(call["environment"]))

    def test_control_characters_are_made_visible(self):
        """GitHub、方針ファイル、引数から得た制御文字を、テキストの出力で `\\x1b` のような表記にする。"""
        self.install_gh({REPOSITORY: repository(branch="b\x1b[2J"),
                         "repos/owner/repo/git/ref/heads/b%1B%5B2J": head("b\x1b[2J"),
                         POLICY: policy_file('schemaVersion = "1.0"\n"k\\u001b]0;t\\u0007" = 1\n')})
        text = self.run_tool("policy", *REPO)
        self.assertEqual(text.code, 4)
        self.assertNotRegex(text.stdout.replace("\n", ""), "[\x00-\x1f\x7f-\x9f]")
        self.assertIn("b\\x1b[2J", text.stdout)
        self.assertIn("k\\x1b]0;t\\x07", text.stdout)
        self.assertNotIn("\x1b", self.run_json(*REPO).stdout)
        draft = self.run_tool("policy", *REPO, "--draft", "a\x1b[31m.toml")
        self.assertNotIn("\x1b", draft.stdout)
        self.assertIn("a\\x1b[31m.toml", draft.stdout)


class ProcessTests(ToolCase):
    """実行の副作用と決定性。"""

    def snapshot(self, root: Path) -> dict[str, tuple[int, int, bytes]]:
        return {str(path.relative_to(root)): (path.stat().st_mode, path.stat().st_mtime_ns,
                                              path.read_bytes() if path.is_file() else b"")
                for path in sorted(root.rglob("*"))}

    def test_nothing_is_written(self):
        """作業ツリー、Git の状態、スキルのディレクトリのどれも変わらず、`__pycache__` もできない。"""
        skill = self.home / "skill"
        shutil.copytree(SCRIPTS, skill, ignore=shutil.ignore_patterns("__pycache__"))
        self.init_repository("https://github.com/owner/repo")
        self.write("tracked.txt", "1\n")
        self.git("add", "--", "tracked.txt")
        self.git("commit", "-q", "-m", "one")
        self.write("tracked.txt", "2\n")
        self.write("untracked.toml", policy_text("draft"))
        self.install_gh(routes())
        before = {root: self.snapshot(root) for root in (self.work, skill)}
        for arguments, code in (((), 0), (("--draft", "untracked.toml"), 0), (("--draft", "missing"), 4)):
            with self.subTest(arguments=arguments):
                result = self.run_tool("policy", *arguments, script=skill / "github_setup.py", **harness.DEFAULT_PYCACHE)
                self.assertEqual(result.code, code, result.stderr)
                for root, content in before.items():
                    self.assertEqual(self.snapshot(root), content)
        self.assertEqual(list(skill.rglob("__pycache__")), [])

    def test_output_does_not_depend_on_the_hash_seed(self):
        self.init_repository("https://github.com/z/r", "https://github.com/a/r", "https://github.com/m/r")
        self.write("bad.toml", "zz = 1\naa = 1\n[merge]\nmethods = [1, 'x', 'x']\nq = 1\n[issue.labels]\nbug=''\nx=1\n")
        self.install_gh(routes())
        for arguments, code in (((), 4), (REPO, 0), (("--draft", "bad.toml"), 4)):
            with self.subTest(arguments=arguments):
                results = [self.run_json(*arguments, PYTHONHASHSEED=seed) for seed in ("0", "1", "12345")]
                self.assertEqual({result.code for result in results}, {code})
                self.assertEqual(len({result.stdout for result in results}), 1)

    def test_output_is_utf8_in_any_locale(self):
        self.install_gh(routes(policy=policy_file(policy_text("試験"))))
        for environment in ({"LC_ALL": "C"}, {"PYTHONIOENCODING": "ascii"}, {"PYTHONUTF8": "0", "LC_ALL": "POSIX"}):
            with self.subTest(environment=environment):
                self.assertIn('["試験"]', self.run_tool("policy", *REPO, **environment).stdout)
                self.assertEqual(self.assert_result(self.run_json(*REPO, **environment), 0)["policy"]["merge"],
                                 {"requiredChecks": ["試験"]})

    def test_unwritable_stdout_is_not_a_success(self):
        """標準出力に書けなければ、正しい方針でも使い方の表示でも、終了コード3とする。例外の文面を出さない。"""
        self.install_gh(routes())
        for arguments in (("policy", *REPO), ("--help",)):
            with self.subTest(arguments=arguments):
                reader, writer = os.pipe()
                os.close(reader)
                try:
                    completed = subprocess.run([sys.executable, str(SCRIPTS / "github_setup.py"), *arguments],
                                               cwd=self.work, env=self.environment(), stdin=subprocess.DEVNULL,
                                               stdout=writer, stderr=subprocess.PIPE, timeout=harness.CHILD_TIMEOUT)
                finally:
                    os.close(writer)
                self.assertEqual((completed.returncode, completed.stderr), (3, b""))

    def test_module_in_the_working_directory_is_not_imported(self):
        """作業ツリーに置かれた同名のモジュールを読み込まない。"""
        for name in ("json.py", "tomllib.py", "bitz_github.py"):
            self.write(name, "raise SystemExit(77)\n")
        self.install_gh(routes())
        self.assert_result(self.run_json(*REPO), 0)


if __name__ == "__main__":
    unittest.main()
