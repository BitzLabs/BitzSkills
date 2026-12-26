"""対象のリポジトリの候補の決定の単体試験（REQ-016 AC-10〜AC-12、規範 §3.1）。"""

from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[3] / "plugins/bitz-github/skills/github-setup/scripts"
sys.path.insert(0, str(SCRIPTS))

from bitz_github.target import (  # noqa: E402
    Remote, candidates, choose, fork_undecided, is_alias_of, is_repository_name, points_to, repository_of_url,
)


def remotes(*urls: str | None) -> list[Remote]:
    """`urls` を順に、`r0`、`r1`、… という名前のリモートにする。"""
    return [Remote(f"r{index}", url) for index, url in enumerate(urls)]


class RepositoryNameTests(unittest.TestCase):
    def test_names(self):
        for name in ("a/b", "octo_corp/r", "A-1/x_y.z-0", "a/.github", "a/..."):
            with self.subTest(name=name):
                self.assertTrue(is_repository_name(name))
        for name in ("a", "a/", "/a", "a/b/c", "a.b/c", "a/.", "a/..", "a/b\n", " a/b", "a/b?x", "é/b"):
            with self.subTest(name=name):
                self.assertFalse(is_repository_name(name))


class RemoteUrlTests(unittest.TestCase):
    def test_github_urls(self):
        for url in (
            "https://github.com/Owner/repo", "https://github.com/Owner/repo.git", "https://github.com/Owner/repo/",
            "https://github.com/Owner/repo.git/", "https://user@github.com/Owner/repo",
            "https://user:pass@github.com/Owner/repo.git", "https://user:p%40ss@github.com/Owner/repo",
            "git@github.com:Owner/repo", "git@github.com:Owner/repo.git", "git@github.com:Owner/repo/",
            "ssh://git@github.com/Owner/repo", "ssh://git@github.com/Owner/repo.git",
            "https://GitHub.com/Owner/repo", "git@GITHUB.COM:Owner/repo", "ssh://git@Github.Com/Owner/repo",
        ):
            with self.subTest(url=url):
                self.assertEqual(repository_of_url(url), "Owner/repo")

    def test_owner_with_an_underscore(self):
        for url in ("https://github.com/octo_corp/r", "git@github.com:octo_corp/r.git", "ssh://git@github.com/octo_corp/r"):
            with self.subTest(url=url):
                self.assertEqual(repository_of_url(url), "octo_corp/r")

    def test_repository_names_with_dots(self):
        self.assertEqual(repository_of_url("https://github.com/o/site.github.io"), "o/site.github.io")
        self.assertEqual(repository_of_url("https://github.com/o/a.git.git"), "o/a.git")

    def test_urls_that_are_surely_not_github_are_ignored(self):
        """規範 §3.1: `https`、`http`、`git`、`ftp`、`ftps` のほかのホスト、`file` の URL、ローカルのパスだけを除く。"""
        for url in (
            "https://gitlab.com/o/r", "https://alice:pw@gitlab.com:8443/o/r", "http://example.org/o/r",
            "git://example.org/o/r", "ftp://example.org/r", "ftps://example.org/r", "https://gitlab.com", "https://[::1]:80/r",
            "https://github.com.example.org/o/r", "https://example.org/github.com/o/r", "https://example.org/@github.com/o/r",
            "https://notgithub.com/o/r", "https://api.github.com/o/r", "https://github.com-work/o/r",
            "file:///srv/r.git", "file://github.com/o/r", "/srv/git/r.git", "/srv/a:b/r", "../github.com/r",
            "./github.com:o/r", "r", "sub/dir",
        ):
            with self.subTest(url=url):
                self.assertIsNone(repository_of_url(url))
                self.assertEqual(choose(remotes("https://github.com/Owner/repo", url)), "Owner/repo")

    def test_unreadable_urls(self):
        """AC-12、規範 §3.1: GitHub でないと確実に分からない URL は、候補の数によらず対象を決めさせない。URL は示さない。"""
        for url in (
            # 形に合わないが、ホストが GitHub
            "https://github.com:443/o/r", "https://alice:hunter2@github.com:443/o/r", "https://www.github.com/o/r",
            "https://WWW.GitHub.com/o/r.git", "https://ssh.github.com/o/r", "http://github.com/o/r", "http://GitHub.COM/o/r",
            "git://github.com/o/r", "https://github.com./o/r", "https://github.com/o", "https://github.com",
            "https://github.com/o/..", "https://github.com/o//r", "https://github.com/o/r/tree/main",
            "https://github.com/o/r?x", "https://github.com/o/r\n", "https://github.com/a.b/r",
            # SSH の形。別名があるので、ホストによらない
            "git@github.com-work:org/app.git", "git@github-work:o/r", "github-work:o/r", "work:r", "git@gitlab.com:o/r",
            "git@www.github.com:o/r", "alice@github.com:o/r", "github.com:o/r", "git@github.com:/o/r",
            "[git@github.com:22]:o/r", "[github.com]:o/r", "a@b@github.com:o/r", "git@host:github.com/r", "C:\\repo",
            "ssh://git@github.com:22/o/r", "ssh://git@ssh.github.com:443/o/r", "ssh://alice@github.com/o/r",
            "ssh://github.com/o/r", "ssh://git@github-work/o/r", "ssh://git@gitlab.com/o/r", "ssh://github.com@example.org/o/r",
            "git+ssh://git@github.com/o/r", "ssh+git://git@example.org/o/r",
            # 知らないスキームとリモートヘルパー
            "ext::ssh -i key git@github.com %S /o/r", "https::https://gitlab.com/o/r", "foo://gitlab.com/o/r",
            "persistent-https://gitlab.com/o/r", "HTTPS://gitlab.com/o/r", "file:/srv/r", "gh:o/r",
            # ホストを決められない
            "https://", "https:///o/r", "https:/gitlab.com/o/r", "https://github.com?x", "https://example.org#@github.com/o/r",
            "https://alice:hun#ter2@github.com/o/r", "https://alice:hun/ter2@github.com/o/r",
            "https://example.org\\@github.com/o/r", "https://github%2ecom/o/r", "https://\uff47ithub.com/o/r",
            "https://exa mple.org/o/r",
        ):
            for others, shown in (((), "候補は0件"), (("https://github.com/Owner/repo",), "Owner/repo"),
                                  (("git@github.com:a/b", "git@github.com:c/d"), "a/b、c/d")):
                with self.subTest(url=url, others=others):
                    self.assertIsNone(repository_of_url(url))
                    problem = choose([Remote("odd", url), *remotes(*others)])
                    self.assertEqual((problem.code, problem.key), ("TARGET-UNDECIDED", None))
                    for part in ("`odd`", shown, "--repo"):
                        self.assertIn(part, problem.message)
                    for part in ("alice", "hun", "://", "@", "r0"):
                        self.assertNotIn(part, problem.message)


class AliasTests(unittest.TestCase):
    """規範 03 §4 の別名のリモート。"""

    def test_ssh_urls_with_the_same_path(self):
        for url in ("git@github-work:owner/repo", "git@github-work:OWNER/Repo.git", "work:owner/repo.git", "alice@github.com:owner/repo",
                    "[git@host:22]:owner/repo", "ssh://git@github-work/owner/repo.git", "ssh://git@ssh.github.com:443/owner/repo.git",
                    "ssh://host/owner/repo", "git@gitlab.com:owner/repo"):
            with self.subTest(url=url):
                self.assertTrue(is_alias_of(url, "Owner/Repo"))
                self.assertFalse(points_to(url, "Owner/Repo"))

    def test_other_urls(self):
        """形に合う URL、違うパス、SSH でない URL、ローカルのパスは、別名のリモートでない。"""
        for url in ("git@github.com:owner/repo.git", "ssh://git@github.com/owner/repo", "https://github.com/owner/repo",
                    "git@work:owner/repo2", "git@work:x/owner/repo", "git@work:/srv/owner/repo", "git@work:repo", "git@work:owner/repo.git.git",
                    "ssh://git@work/x/owner/repo", "ssh://git@work", "http://github.com/owner/repo", "https://work:443/owner/repo",
                    "ext::owner/repo", "foo://host/owner/repo", "./work:owner/repo", "/srv/owner/repo", "owner/repo", None):
            with self.subTest(url=url):
                self.assertFalse(is_alias_of(url, "owner/repo"))
        self.assertTrue(points_to("git@github.com:OWNER/repo.git", "owner/Repo"))
        self.assertFalse(points_to("https://github.com/owner/repo2", "owner/repo"))
        self.assertFalse(points_to(None, "owner/repo"))


class ChoiceTests(unittest.TestCase):
    def test_one_repository_is_chosen(self):
        """AC-11: 候補がちょうど1つなら、それを選ぶ。同じリポジトリを指すリモートはまとめる。"""
        found = remotes("git@github.com:Owner/Repo.git", "https://github.com/owner/repo", "/local/path")
        self.assertEqual(candidates(found), ["Owner/Repo"])
        self.assertEqual(choose(found), "Owner/Repo")

    def test_no_candidate(self):
        """AC-12: 候補が0なら、`--repo` を求める。"""
        problem = choose(remotes("https://gitlab.com/o/r"))
        self.assertEqual((problem.code, problem.key), ("TARGET-UNDECIDED", None))
        self.assertIn("--repo", problem.message)
        self.assertEqual(choose([]), problem)

    def test_remote_without_a_url(self):
        """AC-12: 取得用の URL を得られないリモートがあれば、候補が1つでも選ばず、リモートの名前をすべて示す。"""
        problem = choose([Remote("z", None), Remote("origin", "https://github.com/o/r"), Remote("a", None)])
        self.assertEqual(problem.code, "TARGET-UNDECIDED")
        for part in ("`a`、`z`", "o/r"):
            self.assertIn(part, problem.message)
        self.assertNotIn("origin", problem.message)

    def test_remote_named_like_a_url_is_not_shown(self):
        """規範 §3.1: リモートの名前が URL でも、利用者名とパスワードを出さない。"""
        for name in ("https://alice:hunter2@github.com/o/r", "alice@github.com:o/r"):
            with self.subTest(name=name):
                self.assertNotIn("alice", choose([Remote(name, None)]).message)

    def test_two_candidates_are_listed_without_credentials(self):
        """AC-12: 候補が2つ以上なら、推測で選ばず、候補をすべて示す。"""
        urls = ["https://alice:hunter2@github.com/z/repo", "git@github.com:a/repo"]
        self.assertEqual(candidates(remotes(*urls)), candidates(remotes(*urls[::-1])))
        problem = choose(remotes(*urls))
        self.assertEqual(problem.code, "TARGET-UNDECIDED")
        for part in ("a/repo", "z/repo", "--repo"):
            self.assertIn(part, problem.message)
        self.assertNotIn("alice", problem.message)
        self.assertNotIn("hunter2", problem.message)

    def test_fork_is_not_chosen(self):
        """AC-12: フォークなら、候補として示し、`--repo` を求める。"""
        problem = fork_undecided("me/fork")
        self.assertEqual((problem.code, problem.key), ("TARGET-UNDECIDED", None))
        self.assertIn("me/fork", problem.message)
        self.assertIn("--repo", problem.message)


if __name__ == "__main__":
    unittest.main()
