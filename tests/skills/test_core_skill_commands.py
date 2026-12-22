"""配布スキルの操作例を公開CLIで確認する。モデルの行動評価・Gate認定とは別の検査。"""

import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins/bitz-core/skills/bitz-core"
FIXTURE = ROOT / "fixtures/core/conformance/single/SINGLE-113/repo"
WRITE_PREVIEWS = (
    "bitz init --language ja --dry-run --format json",
    "bitz new task --title sample --dry-run --format json",
    "bitz edit TASK-001 --add-changes tests/save.py --dry-run --format json",
    "bitz status TASK-001 done --dry-run --format json",
)
INDEX = "bitz index --format json"
PLAN = "bitz verify REQ-001 --dry-run --format json"
SELECTED = "bitz verify REQ-001 --command default --format json"
FULL = "bitz verify REQ-001 --format json"


def snapshot(root):
    return {str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in root.rglob("*") if path.is_file()}


class CoreSkillCommandTests(unittest.TestCase):
    def test_published_single_workspace_examples_without_implicit_writes(self):
        examples = re.findall(r"`(bitz [^`]+)`", (SKILL / "references/operations.md").read_text())
        for example in (*WRITE_PREVIEWS, INDEX, PLAN, SELECTED):
            self.assertIn(example, examples)
            examples.remove(example)
        self.assertIn(FULL, examples)
        self.assertEqual(8, len(examples))
        with tempfile.TemporaryDirectory(prefix="bitz-skill-commands-") as directory:
            workspace = Path(directory) / "workspace"
            # このfixtureの登録コマンドは /bin/true {tests}、cwdはワークスペース内。
            # ネットワーク・資格情報・書込みを使わないコマンドだけをこの検査で起動する。
            shutil.copytree(FIXTURE, workspace)
            subprocess.run(["git", "init", "-b", "skill-test"], cwd=workspace, check=True, capture_output=True)
            for path in sorted(snapshot(workspace)):
                if not path.startswith(".git/"):
                    subprocess.run(["git", "add", "--", path], cwd=workspace, check=True, capture_output=True)
            before = snapshot(workspace)
            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            for example in examples:
                with self.subTest(command=example):
                    process = subprocess.run([sys.executable, "-m", "bitz.cli", *shlex.split(example)[1:]],
                                             cwd=workspace, env=env, capture_output=True, text=True, timeout=20)
                    self.assertIn(process.returncode, (0, 1, 2, 3), process.stderr)
                    result = json.loads(process.stdout)
                    self.assertEqual(shlex.split(example)[1], result["operation"])
                    self.assertEqual("1.0", result["schemaVersion"])
                    self.assertEqual({"passed": 0, "passed_with_warnings": 0, "failed": 1,
                                      "blocked": 2, "error": 3}[result["status"]], process.returncode)
                    if result["operation"] == "context":
                        self.assertTrue(result["resolution"]["complete"])
                    if result["operation"] == "verify":
                        self.assertEqual("passed", result["status"], result["diagnostics"])
                        self.assertTrue(result["targetResults"])
                        self.assertTrue(result["commands"])
                        self.assertTrue(all(command["argv"][0] == "/bin/true" for command in result["commands"]))
            self.assertEqual(before, snapshot(workspace))

    def run_example(self, workspace, example, expected_exit=0):
        process = subprocess.run(
            [sys.executable, "-m", "bitz.cli", *shlex.split(example)[1:]],
            cwd=workspace, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(expected_exit, process.returncode, process.stderr or process.stdout)
        return json.loads(process.stdout)

    def test_write_previews_and_index(self):
        with tempfile.TemporaryDirectory(prefix="bitz-skill-write-") as directory:
            workspace = Path(directory)
            subprocess.run(["git", "init", "-b", "skill-test"], cwd=workspace, check=True, capture_output=True)
            for example in WRITE_PREVIEWS:
                with self.subTest(command=example):
                    before = snapshot(workspace)
                    preview = self.run_example(workspace, example)
                    self.assertEqual(shlex.split(example)[1], preview["operation"])
                    self.assertTrue(preview["dryRun"])
                    self.assertEqual([], preview["writtenPaths"])
                    self.assertEqual(1, len(preview["diff"]))
                    self.assertEqual(before, snapshot(workspace))
                    # 隔離した場所で、次の下見に必要な設定と TASK だけを保存する。
                    if preview["operation"] in ("init", "new"):
                        saved = self.run_example(workspace, example.replace(" --dry-run", ""))
                        self.assertFalse(saved["dryRun"])
                        self.assertEqual(preview["diff"], saved["diff"])
                        self.assertEqual([preview["diff"][0]["path"]], saved["writtenPaths"])
            before = snapshot(workspace)
            index = self.run_example(workspace, INDEX)
            self.assertEqual("1.1", index["schemaVersion"])
            self.assertEqual("index", index["operation"])
            self.assertEqual(["TASK-001"], [doc["id"] for doc in index["documents"]])
            self.assertEqual("open", index["documents"][0]["status"])
            self.assertEqual(before, snapshot(workspace))

    def test_verify_preview_selected_and_full(self):
        with tempfile.TemporaryDirectory(prefix="bitz-skill-verify-") as directory:
            workspace = Path(directory) / "workspace"
            shutil.copytree(FIXTURE, workspace)
            subprocess.run(["git", "init", "-b", "skill-test"], cwd=workspace, check=True, capture_output=True)
            # 起動の有無は CLI の報告に加え、独立した実行履歴でも確かめる。
            marker = workspace / "started"
            (workspace / "record.py").write_text(
                "import sys\nwith open('started', 'a') as f:\n    print(sys.argv[1], file=f)\n"
            )
            config = workspace / ".spec/bitz.yaml"
            commands = {
                name: {"argv": [sys.executable, "record.py", name, "{tests}"], "cwd": "."}
                for name in ("default", "other")
            }
            config.write_text(json.dumps({"schemaVersion": "1.0", "language": "ja", "earsAi": "1.0",
                                          "verify": {"commands": commands}}))
            tech = workspace / ".spec/technical/TECH-002.md"
            tech.write_text(tech.read_text().replace("command: default", "command: other"))
            subprocess.run(["git", "add", "--", ".spec", "tests", "record.py"],
                           cwd=workspace, check=True, capture_output=True)
            before = snapshot(workspace)
            plan = self.run_example(workspace, PLAN, 5)
            self.assertEqual(("verify-plan", "planned"), (plan["operation"], plan["status"]))
            self.assertEqual([], plan["commands"])
            self.assertEqual(["not_started", "not_started"], [b["execution"] for b in plan["bindings"]])
            self.assertEqual(before, snapshot(workspace))
            selected = self.run_example(workspace, SELECTED, 5)
            self.assertEqual(("verify-selected", "selected_passed"), (selected["operation"], selected["status"]))
            self.assertEqual(["default"], selected["requestedCommands"])
            self.assertEqual(["default"], marker.read_text().splitlines())
            marker.write_text("")
            full = self.run_example(workspace, FULL)
            self.assertEqual(("verify", "passed"), (full["operation"], full["status"]))
            self.assertCountEqual(["default", "other"], marker.read_text().splitlines())


if __name__ == "__main__":
    unittest.main()
