"""スキルの評価の道具が集めるスキルを、評価の対象のプラグインに限ることの試験（ADR-110 の Consequences、TASK-047）。"""

from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "evals/skills"))

import cli as eval_cli  # noqa: E402

SEVEN_SKILLS = {"bitz-core", "quality-plan", "quality-review", "sdd-converge", "sdd-implement", "sdd-plan", "sdd-track"}


class EvaluatedPluginTests(unittest.TestCase):
    def test_skills_of_other_plugins_are_not_collected(self):
        """合成のリポジトリで、評価の対象のプラグインのスキルだけを、名前の順に集める。"""
        with tempfile.TemporaryDirectory(prefix="bitz-evaluated-") as temporary:
            root = Path(temporary)
            for plugin, skill in (("bitz-sdd", "sdd-b"), ("bitz-sdd", "sdd-a"), ("bitz-core", "core"), ("bitz-quality", "quality"),
                                  ("bitz-github", "github-setup"), ("another", "sdd-a"), ("bitz-sdd-extra", "extra")):
                directory = root / "plugins" / plugin / "skills" / skill
                directory.mkdir(parents=True)
                (directory / "SKILL.md").write_text(f"---\nname: {skill}\n---\n", encoding="utf-8")
            (root / "plugins/bitz-core/skills/no-entry").mkdir()
            found = eval_cli._discover_product_skills(root)
            self.assertEqual(list(found), ["core", "quality", "sdd-a", "sdd-b"])
            self.assertEqual(found["sdd-a"], root / "plugins/bitz-sdd/skills/sdd-a")

    def test_repository_without_plugins(self):
        with tempfile.TemporaryDirectory(prefix="bitz-evaluated-") as temporary:
            self.assertEqual(eval_cli._discover_product_skills(Path(temporary)), {})

    def test_the_repository_still_has_the_same_seven_skills(self):
        """`github-setup` を置いた後も、集まるスキルは同じ7つである。"""
        self.assertTrue((REPO / "plugins/bitz-github/skills/github-setup").is_dir())
        self.assertEqual(set(eval_cli._discover_product_skills(REPO)), SEVEN_SKILLS)


if __name__ == "__main__":
    unittest.main()
