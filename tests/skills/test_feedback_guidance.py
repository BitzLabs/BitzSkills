"""気付きの書き方（REQ-039 の AC-01、AC-02、提案52 §4.2）の試験。

- 文は、守りの要点が同じ項目にそろうことを見る。文を抜いた写しと、逆にした写しで失敗することも確かめる。
- 資料の例は、一時のワークスペースで `bitz-sdd journal add` により書き、`bitz-sdd lint` を通ることを確かめる。ネットワークを使わない。
"""

import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "plugins/bitz-sdd/skills"
GUIDE = SKILLS / "sdd-implement/references/extension-cli.md"
CORE_LAUNCHER = "import sys\nfrom bitz.cli import main\nsys.exit(main())\n"
TRACK = SKILLS / "sdd-track/SKILL.md"
HEADING = "### 気付きを残す\n"
FORMAT = "- 気付き: [<良い、困った、迷ったのどれか>] <対象と版>｜<場面>｜<代わりにしたこと。なければこの欄を省く>"
NOTE = re.compile(r"- 気付き: \[(?:良い|困った|迷った)\] [^｜\n]+ \d+\.\d+\.\d+[^｜\n]*｜[^｜\n]+(?:｜[^｜\n]+)?")

# (名前, 1つの項目にそろう要点, 逆にする置き換え)
DUTIES = (
    ("起きた時に2行目以降へ書く", ("起きた時に", "`--did` の値の2行目以降", "1件を1行で書く"), ("1行で書く", "1行で書かない")),
    ("書かないもの", ("**書かないもの**: 秘密、個人の情報、直していない安全の弱点。", "内容を記録に残さず", "利用者に直接知らせる。"), ("記録に残さず", "記録に残し")),
    ("1行目と、分からない版", ("1行目には、その時に行ったことを書く。", "「気付きを書き足した」", "「版は不明」と書く。"), ("不明」と書く", "不明」と書かない")),
    ("字下げした行も拾う", ("字下げ", "行も拾う。"), ("行も拾う", "行は拾わない")),
    ("完了したTASKの後", ("完了したTASKの後", "進行中か次のTASKの記録か、段階のまとめに書き、", "元のTASKのID", "`訂正` の記録に書かない。"), ("記録に書かない", "記録に書く")),
    ("TASKのない作業", ("TASKのない作業", "導入先のIssueか、利用者が選んだ場所に書く。", "文面を示して承認を得る。"), ("承認を得る", "承認を求めない")),
)


def guide_section(text):
    """「着手と再開」（経過の記録の節）の中の、気付きの項。"""
    chapter = text.split("\n## 着手と再開\n", 1)[1].split("\n## ", 1)[0]
    return chapter.split(HEADING, 1)[1].split("\n### ", 1)[0] if HEADING in chapter else ""


def problems(guide, track):
    section = guide_section(guide)
    items = re.split(r"\n\n|\n(?=- )", section)
    found = [name for name, points, _ in DUTIES if not any(all(point in item for point in points) for item in items)]
    if FORMAT not in section:
        found.append("書式")
    if not example_command(section):
        found.append("例")
    if not any("気付き" in line and "../sdd-implement/references/extension-cli.md#気付きを残す" in line and "書かないもの" in line for line in track.splitlines()):
        found.append("sdd-track の入口")
    return found


def example_command(section):
    blocks = [block for block in re.findall(r"```text\n(.*?)```", section, re.DOTALL) if block.startswith("bitz-sdd journal add ")]
    return blocks[0] if len(blocks) == 1 else None


class GuidanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guide = GUIDE.read_text(encoding="utf-8")
        cls.track = TRACK.read_text(encoding="utf-8")

    def test_ac01_and_ac02_guidance(self):
        self.assertEqual(problems(self.guide, self.track), [])

    def test_removed_or_reversed_guidance_is_detected(self):
        section = guide_section(self.guide)
        for name, points, (old, new) in DUTIES:
            item = next(item for item in re.split(r"\n\n|\n(?=- )", section) if all(point in item for point in points))
            for label, broken in (("抜く", ""), ("逆", item.replace(old, new))):
                self.assertNotEqual(broken, item)
                with self.subTest(name=name, change=label):
                    self.assertEqual(problems(self.guide.replace(item, broken), self.track), [name])
        self.assertEqual(problems(self.guide.replace(FORMAT, ""), self.track), ["書式"])
        self.assertEqual(problems(self.guide.replace(HEADING, "## 気付き\n"), self.track)[-2:], ["書式", "例"])
        self.assertEqual(problems(self.guide, self.track.replace("#気付きを残す", "")), ["sdd-track の入口"])

    def test_example_can_be_recorded_and_linted(self):
        command = shlex.split(example_command(guide_section(self.guide)))
        notes = [line for argument in command for line in argument.splitlines() if line.startswith("- 気付き:")]
        self.assertGreaterEqual(len(notes), 2)
        for note in notes:
            self.assertRegex(note, rf"\A{NOTE.pattern}\Z")
        environment = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "BITZ_"))}
        environment.update(PYTHONPATH=os.pathsep.join(str(ROOT / path) for path in ("plugins/bitz-core/src", "plugins/bitz-sdd/src")),
                           PYTHONDONTWRITEBYTECODE="1",
                           GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        with tempfile.TemporaryDirectory(prefix="bitz-feedback-") as temporary:
            launcher, root = Path(temporary) / "core.py", Path(temporary) / "workspace"
            launcher.write_text(CORE_LAUNCHER, encoding="utf-8")
            root.mkdir()
            core = (sys.executable, str(launcher))
            environment["BITZ_SDD_CORE"] = " ".join(core)  # 空白で区切った引数の列として読まれる

            def run(*args):
                return subprocess.run(args, cwd=root, env=environment, capture_output=True, text=True, timeout=120)

            self.assertEqual(run("git", "init", "-q").returncode, 0)
            self.assertEqual(run(*core, "init", "--language", "ja").returncode, 0)
            (root / ".spec/tasks").mkdir(exist_ok=True)
            (root / ".spec/tasks/TASK-012.md").write_text(
                "---\nid: TASK-012\ntitle: 例\nstatus: open\nrelations:\n  addresses: []\nchanges: []\n---\n\n# TASK-012 例\n\n## Objective\n\n例。\n\n"
                "## Completion Criteria\n\n- 例。\n", encoding="utf-8")
            self.assertEqual(run("git", "add", ".spec").returncode, 0)
            self.assertEqual(run("git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "x").returncode, 0)
            self.assertEqual(command[0], "bitz-sdd")
            added = run(sys.executable, "-m", "bitz_sdd", *command[1:])
            self.assertEqual(added.returncode, 0, added.stdout + added.stderr)
            journal = (root / ".spec/journal/TASK-012.md").read_text(encoding="utf-8")
            self.assertEqual([line.strip() for line in journal.splitlines() if line.strip().startswith("- 気付き:")], notes)
            linted = run(sys.executable, "-m", "bitz_sdd", "lint", "--format", "json")
            self.assertEqual(linted.returncode, 0, linted.stdout + linted.stderr)


if __name__ == "__main__":
    unittest.main()
