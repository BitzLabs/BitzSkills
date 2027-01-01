"""公開済みの名義と、次のコミット・送信する履歴の名義を実 Git で照合する。"""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "plugins/bitz-github/skills/github-pr/scripts/check_identity.py"


class GitHubIdentityTests(unittest.TestCase):
    def setUp(self):
        probes = ROOT / ".venv"
        probes.mkdir(exist_ok=True)
        repo = tempfile.TemporaryDirectory(dir=probes, prefix="probe-identity-")
        self.addCleanup(repo.cleanup)
        self.repo = Path(repo.name)
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.repo),
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        self.git("init", "-q")
        self.git("config", "user.name", "ExampleWriter")
        self.git("config", "user.email", "writer@example.invalid")
        self.git("commit", "--allow-empty", "-m", "first")
        self.git("config", "user.name", "ExampleEditor")
        self.git("config", "user.email", "editor@example.invalid")
        self.env.update(GIT_AUTHOR_NAME="ExampleWriter", GIT_AUTHOR_EMAIL="writer@example.invalid")
        self.git("commit", "--allow-empty", "-m", "second")
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args, **env):
        return subprocess.check_output(
            ["git", *args], cwd=self.repo, env=self.env | env, text=True
        ).strip()

    def check_identity(self, *args, **env):
        self.assertTrue(SCRIPT.is_file(), SCRIPT)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--base", self.base, *args],
            cwd=self.repo, env=self.env | env, capture_output=True, text=True,
        )
        self.assertNotRegex(result.stdout + result.stderr, r"Example(Writer|Editor|Hidden)|@")
        return result.returncode

    def test_effective_pairs_are_role_specific(self):
        self.assertEqual(self.check_identity(), 0)
        self.assertEqual(self.check_identity(GIT_AUTHOR_NAME="ExampleEditor",
                                             GIT_AUTHOR_EMAIL="editor@example.invalid"), 1)
        self.assertEqual(self.check_identity(GIT_COMMITTER_EMAIL="writer@example.invalid"), 1)

    def test_outgoing_uses_recorded_identities(self):
        self.git("commit", "--allow-empty", "-m", "third")
        self.assertEqual(self.check_identity("--outgoing", GIT_AUTHOR_NAME="ExampleHidden"), 0)

    def test_intermediate_author(self):
        self.git("commit", "--allow-empty", "-m", "hidden", GIT_AUTHOR_NAME="ExampleHidden")
        self.git("commit", "--allow-empty", "-m", "last")
        self.assertEqual(self.check_identity("--outgoing"), 1)

    def test_outgoing_committer(self):
        self.git("commit", "--allow-empty", "-m", "hidden",
                 GIT_COMMITTER_EMAIL="hidden@example.invalid")
        self.assertEqual(self.check_identity("--outgoing"), 1)

    def test_coauthor(self):
        self.git("commit", "--allow-empty", "-m", "third",
                 "-m", "Co-authored-by: ExampleHidden <hidden@example.invalid>")
        self.assertEqual(self.check_identity("--outgoing"), 1)

    def test_folded_coauthor_with_space_before_colon(self):
        self.git("commit", "--allow-empty", "-m", "third", "-m",
                 "Co-authored-by : ExampleHidden\n <hidden@example.invalid>")
        self.assertEqual(self.check_identity("--outgoing"), 1)

    def test_coauthor_followed_by_prose(self):
        self.git("commit", "--allow-empty", "-m", "third", "-m",
                 "Co-authored-by: ExampleHidden <hidden@example.invalid>", "-m", "more prose")
        self.assertEqual(self.check_identity("--outgoing"), 1)

    def test_folded_coauthor_before_prose_must_match_email(self):
        def record(email):
            self.git("commit", "--allow-empty", "-m", "subject", "-m",
                     f"Co-authored-by: ExampleHidden\n <{email}>", "-m", "more prose")

        record("public@example.invalid")
        self.base = self.git("rev-parse", "HEAD")
        record("hidden@example.invalid")
        self.assertEqual(self.check_identity("--outgoing"), 1)

    def test_missing_base(self):
        self.base = "0" * len(self.base)
        self.assertNotEqual(self.check_identity(), 0)
        self.assertNotEqual(self.check_identity("--outgoing"), 0)


if __name__ == "__main__":
    unittest.main()
