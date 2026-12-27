"""組合せのタグの版の検査（REQ-037 AC-06）の試験。

- `RulesTests` は純粋核（`skills_release_rules.py`）を、値だけで確かめる（unit）。
- `CheckTests` は外殻（`skills_release_check.py`）を、一時の Git リポジトリで確かめる（integration）。ネットワークを使わない。
- `WiringTests` は CI の配線を確かめる。
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ruamel.yaml import YAML

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import skills_release_check as shell  # noqa: E402
import skills_release_rules as rules  # noqa: E402

V = rules.PluginVersions


class RulesTests(unittest.TestCase):
    def missed(self, plugins, changed):
        return [item.name for item in rules.missed_bumps(plugins, changed)]

    def test_changed_plugin_needs_larger_version(self):
        changed = ["plugins/a/README.md"]
        for after, expected in (("1.0.0", ["a"]), ("0.9.9", ["a"]), ("1.0.1", []), ("1.0.10", []), ("2.0.0", [])):
            with self.subTest(after=after):
                self.assertEqual(self.missed([V("a", "1.0.0", after)], changed), expected)

    def test_versions_are_compared_as_numbers(self):
        self.assertEqual(self.missed([V("a", "0.9.0", "0.10.0")], ["plugins/a/x"]), [])
        self.assertEqual(self.missed([V("a", "0.10.0", "0.9.0")], ["plugins/a/x"]), ["a"])

    def test_unchanged_and_new_plugins_are_not_missed(self):
        self.assertEqual(self.missed([V("a", "1.0.0", "1.0.0"), V("b", None, "0.1.0")], ["plugins/b/x", "plugins/ab/x"]), [])

    def test_quality_schema_change_needs_sdd_bump(self):
        plugins = [V("bitz-quality", "0.1.0", "0.1.1"), V("bitz-sdd", "0.2.0", "0.2.0")]
        self.assertEqual(self.missed(plugins, ["plugins/bitz-quality/schemas/a.json"]), ["bitz-sdd"])
        self.assertEqual(self.missed(plugins, ["plugins/bitz-quality/README.md"]), [])

    def test_invalid_version_is_an_error(self):
        for bad in ("1.0", "v1.0.0", "1.0.0-rc1", "01.0.0", ""):
            for pair in ((bad, "1.0.0"), ("1.0.0", bad)):
                with self.subTest(pair=pair), self.assertRaises(rules.ReleaseCheckError):
                    rules.missed_bumps([V("a", *pair)], [])

    def test_definition_must_point_one_set_tag(self):
        def made(*refs):
            return {"plugins": [{"source": {"ref": ref}} for ref in refs]}
        self.assertEqual(rules.definition_tag(made("skills-v0.1.0", "skills-v0.1.0")), "skills-v0.1.0")
        for bad in (None, {}, {"plugins": []}, {"plugins": ["x"]}, {"plugins": [{"source": "./plugins/a"}]}, made(None),
                    {"plugins": [{"source": {"ref": "skills-v0.1.0", "sha": "0" * 40}}]},
                    made("main"), made("v1.1.0"), made("skills-v0.1"), made("skills-v0.1.0", "skills-v0.1.1")):
            with self.subTest(bad=bad), self.assertRaises(rules.ReleaseCheckError):
                rules.definition_tag(bad)

    def test_rules_do_not_import_io(self):
        tree = ast.parse((TOOLS / "skills_release_rules.py").read_text(encoding="utf-8"))
        names = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        names |= {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
        self.assertEqual(names, {"__future__", "collections.abc", "dataclasses", "re"})


class CheckTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="bitz-release-check-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q", "-b", "main")
        self.plugin("bitz-sdd", "0.1.0")
        self.plugin("bitz-quality", "0.1.0")
        self.write("plugins/bitz-quality/schemas/a.json", "{}")
        self.commit()

    def git(self, *args):
        environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        environment.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
                           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
        return subprocess.run(["git", *args], cwd=self.root, env=environment, check=True, capture_output=True, text=True, timeout=60).stdout.strip()

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def plugin(self, name, version):
        self.write(f"plugins/{name}/plugin.json", json.dumps({"name": name, "version": version}))

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def tag(self, name):
        self.git("tag", "-a", name, "-m", name)

    def define(self, tag):
        self.write(shell.DEFINITION, json.dumps({"plugins": [{"name": "bitz-sdd", "source": {"source": "git-subdir", "ref": tag}}]}))

    def published(self):
        """最初のタグを付け、定義を置いた後の `main` を基準版として返す。"""
        self.tag("skills-v0.1.0")
        self.define("skills-v0.1.0")
        return self.commit()

    def run_tool(self, *args):
        result = subprocess.run([sys.executable, str(TOOLS / "skills_release_check.py"), "--root", str(self.root), *args],
                                capture_output=True, text=True, timeout=60)
        return result.returncode, json.loads(result.stdout)

    def missed(self, output):
        return [item["plugin"] for item in output["missed"]]

    def test_without_definition_is_not_compared(self):
        self.write("plugins/bitz-sdd/README.md", "x")
        base = self.git("rev-parse", "HEAD")
        self.commit()
        code, output = self.run_tool("--base", base)
        self.assertEqual((code, output["status"]), (0, "skipped"))

    def test_missed_and_fixed_bump_before_tagging(self):
        base = self.published()
        self.write("plugins/bitz-sdd/README.md", "x")
        self.commit()
        code, output = self.run_tool("--base", base)
        self.assertEqual((code, output["status"], self.missed(output)), (1, "failed", ["bitz-sdd"]))
        self.assertEqual(output["missed"][0]["changed"], ["plugins/bitz-sdd/README.md"])
        self.plugin("bitz-sdd", "0.1.1")
        self.commit()
        code, output = self.run_tool("--base", base)
        self.assertEqual((code, output["status"], output["from"]["tag"]), (0, "checked", "skills-v0.1.0"))

    def test_removed_and_renamed_files_are_changes(self):
        base = self.published()
        (self.root / "plugins/bitz-quality/schemas/a.json").rename(self.root / "plugins/bitz-quality/schemas/b.json")
        self.plugin("bitz-quality", "0.1.1")
        self.commit()
        code, output = self.run_tool("--base", base)
        self.assertEqual((code, self.missed(output)), (1, ["bitz-sdd"]))

    def test_changes_outside_plugins_do_not_matter(self):
        base = self.published()
        self.write("README.md", "x")
        self.commit()
        self.assertEqual(self.run_tool("--base", base)[0], 0)

    def test_definition_change_uses_the_old_definition_and_the_new_tag(self):
        base = self.published()
        self.write("plugins/bitz-sdd/README.md", "x")
        self.commit()
        self.tag("skills-v0.1.1")
        self.define("skills-v0.1.1")
        self.plugin("bitz-sdd", "0.1.1")  # タグの後に版を上げても、タグの中の上げ忘れは残る
        self.commit()
        code, output = self.run_tool("--base", base, "--definition-change")
        self.assertEqual((code, self.missed(output), output["from"]["tag"], output["to"]["revision"]),
                         (1, ["bitz-sdd"], "skills-v0.1.0", "skills-v0.1.1"))

    def test_definition_change_passes_and_unchanged_definition_is_skipped(self):
        base = self.published()
        self.write("plugins/bitz-sdd/README.md", "x")
        self.commit()
        self.assertEqual(self.run_tool("--base", base, "--definition-change")[1]["status"], "skipped")
        self.plugin("bitz-sdd", "0.1.1")
        self.commit()
        self.tag("skills-v0.1.1")
        self.define("skills-v0.1.1")
        self.commit()
        code, output = self.run_tool("--base", base, "--definition-change")
        self.assertEqual((code, output["status"]), (0, "checked"))

    def test_first_definition_is_skipped_but_its_tag_must_exist(self):
        base = self.git("rev-parse", "HEAD")
        self.define("skills-v0.1.0")
        self.commit()
        self.assertEqual(self.run_tool("--base", base, "--definition-change")[0], 2)
        self.tag("skills-v0.1.0")
        code, output = self.run_tool("--base", base, "--definition-change")
        self.assertEqual((code, output["status"]), (0, "skipped"))

    def test_explicit_tag_compares_without_a_definition(self):
        self.tag("skills-v0.1.0")
        base = self.git("rev-parse", "HEAD")
        self.write("plugins/bitz-sdd/README.md", "x")
        self.commit()
        code, output = self.run_tool("--base", base, "--tag", "skills-v0.1.0")
        self.assertEqual((code, self.missed(output)), (1, ["bitz-sdd"]))

    def test_cannot_compare_is_not_success(self):
        base = self.published()
        self.git("tag", "-d", "skills-v0.1.0")
        self.git("branch", "skills-v0.1.0")  # 同じ名前のブランチを、タグの代わりにしない
        cases = {
            "タグがない": ("--base", base),
            "基準版がない": ("--base", "no-such"),
            "タグの形でない": ("--base", base, "--tag", "main"),
        }
        for name, args in cases.items():
            with self.subTest(name):
                code, output = self.run_tool(*args)
                self.assertEqual((code, output["status"]), (2, "error"))

    def test_broken_or_removed_definition_is_not_success(self):
        base = self.published()
        (self.root / shell.DEFINITION).unlink()
        self.commit()
        self.assertEqual(self.run_tool("--base", base, "--definition-change")[0], 2)
        self.write(shell.DEFINITION, "{")
        broken = self.commit()
        self.assertEqual(self.run_tool("--base", broken)[0], 2)
        self.assertEqual(self.run_tool("--base", base, "--definition-change")[0], 2)

    def test_missing_version_is_not_success(self):
        base = self.published()
        self.write("plugins/bitz-sdd/plugin.json", "{}")
        self.commit()
        self.assertEqual(self.run_tool("--base", base)[0], 2)
        (self.root / "plugins/bitz-sdd/plugin.json").unlink()
        self.write("plugins/bitz-sdd/README.md", "x")
        self.commit()
        self.assertEqual(self.run_tool("--base", base)[0], 2)


class WiringTests(unittest.TestCase):
    def test_ci_runs_the_check_for_definition_changes(self):
        workflow = YAML(typ="safe").load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
        job = workflow["jobs"]["skill-eval-audit"]
        steps = [step for step in job["steps"] if "skills_release_check.py" in step.get("run", "")]
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["run"], "python3 tests/tools/skills_release_check.py --base 'HEAD^1' --definition-change")
        self.assertEqual(steps[0]["if"], "github.event_name == 'pull_request'")
        self.assertNotIn("continue-on-error", steps[0])
        checkout = next(step for step in job["steps"] if step.get("uses", "").startswith("actions/checkout@"))
        self.assertEqual(checkout["with"]["fetch-depth"], 0)


if __name__ == "__main__":
    unittest.main()
