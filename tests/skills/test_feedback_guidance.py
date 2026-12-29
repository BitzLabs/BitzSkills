"""気付きの書き方・集め方・作り手への送り方（REQ-039 の AC-01〜AC-04、提案52 §4.2）の試験。

- 守りの項目は、全文の一致で見る。文を抜いた写し、逆にした写し、例外を足した写しで失敗することも確かめる。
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
CONVERGE = SKILLS / "sdd-converge/SKILL.md"
HEADING = "### 気付きを残す\n"
TRIAGE_HEADING = "### 気付きを集めて仕分ける\n"
SEND_HEADING = "### 気付きを作り手に送る\n"
FORMAT = "- 気付き: [<良い、困った、迷ったのどれか>] <対象と版>｜<場面>｜<代わりにしたこと。なければこの欄を省く>"
NOTE = re.compile(r"- 気付き: \[(?:良い|困った|迷った)\] [^｜\n]+ \d+\.\d+\.\d+[^｜\n]*｜[^｜\n]+(?:｜[^｜\n]+)?")

INTRODUCTION = "スキルとCLIを使って、良かった点、困った点、迷った点があれば、起きた時に `--did` の値の2行目以降へ、1件を1行で書く。なければ書かない。"
# 守りの項目の全文。弱める文と例外の文も見つけるため、語でなく全文で見る。資料を変える時は、守りが残ることを読んで確かめ、ここも変える
ITEMS = (
    "- 1行目には、その時に行ったことを書く。気付きだけを後から加える時は「気付きを書き足した」と書く。版が分からなければ「版は不明」と書く。",
    "- 状態は、TASKの今の状態をそのまま書く。気付きだけを加えて、進捗を変えない。`停止` なら、理由と再開の条件も書く。まだ着手していないTASKには書かない。",
    "- 起きた事実だけを書く。推測と、次に行うことは分ける。記録は後から直せない。行は字下げして書かれるので、探す時は字下げした行も拾う。",
    "- **書かないもの**: 秘密、個人の情報、手元の絶対パス、直していない安全の弱点。弱点は、記録のどの欄にも内容を残さず、利用者に直接知らせる。弱点か迷えば、弱点として扱う。JOURNALはリポジトリと一緒に公開されうる。",
    "- 完了したTASKの後の気付きは、進行中のTASKの記録、次のTASKに着手した時の記録、段階のまとめ（PLANの本文に置く）のどれかに書き、場面に元のTASKのIDを入れる。`訂正` の記録に書かない。どれもできなければ、次の項と同じに扱う。",
    "- TASKのない作業の気付きは、導入先のIssueか、利用者が選んだ場所に書く。Issueに書く前に、文面の全文を示して承認を得る。",
)
ENTRY = ("- 気付き（使って良かった点、困った点、迷った点）の追記は、[気付きを残す](../sdd-implement/references/extension-cli.md#気付きを残す)の書式と、"
         "書かないものに従う。")

PASS_STEP_ENTRY = "   あわせて、下の「気付きを集めて仕分ける」に従い、その段階の気付きを集めて仕分け案と直すものの行き先を人へ示す。"
TRIAGE_INTRO = "段階の通過を下見する時は、その段階の気付きを漏れなく集め、仕分けの案と直すものの行き先を利用者へ示す。"
TRIAGE_ITEMS = (
    "- **集める範囲**: その段階に属するすべてのTASK（`plan status` の出力か、`.spec/tasks/` でその `x-plan` と `x-phase` を持つTASK）のJOURNAL（字下げされた `- 気付き:` 行を含む）と、PLANの本文の `## 段階のまとめ` 配下の該当する段階の節（`### <段階のID>`）を読む。0件なら、探した範囲を示して0件であることを伝える。",
    "- **段階のまとめの書き方**: 完了したTASKの後の気付きや、段階の途中で出たTASKに属さない気付きは、段階の途中でもPLAN本文の末尾に置く `## 段階のまとめ` の `### <段階のID>` へ `- 気付き:` の書式で書き足してよい。見出しがまだなければ作る。",
    "- **仕分け案の提示**: 同じ趣旨の気付きをまとめ、1件ごとに「直す（改善の作業にする）」「続ける（良かった点として維持する）」「見送る（今は直さない、または対処済み）」の案と、「直す」ものの行き先（新しいTASK、別のPLAN、導入先のIssue、または作り手への送付など）を理由とともに利用者へ示す。",
    "- **判断の主体**: 仕分けと行き先の確定は利用者が決める。エージェントは利用者の確認なしに仕分けを確定せず、Issueの作成や作り手への送信を行わない。利用者が確定した仕分けの結果は、`## 段階のまとめ` の該当する段階の節か、プロジェクトが決めた記録先へ残す。作り手へ送る時は下の「気付きを作り手に送る」に従う。",
)
SEND_INTRO = "気付きをスキルとCLIの作り手（BitzSkillsリポジトリ、`https://github.com/BitzLabs/BitzSkills`）へ送る時は、GitHubのIssueを使う。"
SEND_ITEMS = (
    "- **送る前の承認**: **公開のIssueになること**と、**送る文面の全文**を利用者に示し、明示的な承認を得る。承認を得るまでIssueを作らない。",
    "- **除くもの**: 秘密、個人の情報、導入先の名前、コード、パス（手元の絶対パスと導入先固有のパス）、内部の用語を文面から除く。残っていないかを全文で確かめてから利用者へ示す。",
    "- **直していない安全の弱点**: 公開のIssueには書かず、リポジトリのSecurityのページから非公開で報告する。弱点か迷えば、弱点として扱う。",
)
CONVERGE_ENTRIES = (
    "段階の下見・通過だけなら、対象のPLANと段階を確かめ、[拡張のCLI](../sdd-implement/references/extension-cli.md)の「段階を通過させる」と[気付きを集めて仕分ける](../sdd-implement/references/extension-cli.md#気付きを集めて仕分ける)に従って返す。",
    "TASKに `x-plan` がある場合は、[拡張のCLI](../sdd-implement/references/extension-cli.md)の「段階を通過させる」に従い、条件の結果と確認が要る項目、および[気付きを集めて仕分ける](../sdd-implement/references/extension-cli.md#気付きを集めて仕分ける)に沿ったその段階の気付きの仕分け案と直すものの行き先を人へ示す。",
)


def guide_section(text):
    """「着手と再開」（経過の記録の節）の中の、気付きの項。"""
    chapter = text.split("\n## 着手と再開\n", 1)[1].split("\n## ", 1)[0]
    return chapter.split(HEADING, 1)[1].split("\n### ", 1)[0] if HEADING in chapter else ""


def pass_chapter(text):
    """「段階を通過させる」の節全体。"""
    return text.split("\n## 段階を通過させる\n", 1)[1].split("\n## ", 1)[0]


def sub_section(chapter, heading):
    return chapter.split(heading, 1)[1].split("\n### ", 1)[0] if heading in chapter else ""


def triage_and_send_problems(guide, converge):
    chapter = pass_chapter(guide)
    triage = sub_section(chapter, TRIAGE_HEADING)
    send = sub_section(chapter, SEND_HEADING)
    found = []
    if PASS_STEP_ENTRY not in chapter.split("\n### ", 1)[0].splitlines():
        found.append("下見の入口")
    if [line for line in triage.splitlines() if line.strip()] != [TRIAGE_INTRO, *TRIAGE_ITEMS]:
        found.append("気付きを集めて仕分ける")
    if [line for line in send.splitlines() if line.strip()] != [SEND_INTRO, *SEND_ITEMS]:
        found.append("気付きを作り手に送る")
    if [line for line in converge.splitlines() if "気付き" in line] != list(CONVERGE_ENTRIES):
        found.append("sdd-converge の入口")
    return found


def problems(guide, track):
    section = guide_section(guide)
    command = example_command(section)
    outside = section.replace(f"```text\n{command}```", "") if command else section
    found = [] if [line for line in outside.splitlines() if line.strip() and not line.startswith("```") and line != FORMAT] == [INTRODUCTION, *ITEMS] else ["項目"]
    if FORMAT not in section:
        found.append("書式")
    if command is None:
        found.append("例")
    if [line for line in track.splitlines() if "気付き" in line] != [ENTRY]:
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
        cls.converge = CONVERGE.read_text(encoding="utf-8")

    def test_ac01_and_ac02_guidance(self):
        self.assertEqual(problems(self.guide, self.track), [])

    def test_ac03_and_ac04_guidance(self):
        self.assertEqual(triage_and_send_problems(self.guide, self.converge), [])

    def test_ac03_and_ac04_removed_reversed_or_weakened_is_detected(self):
        for item in (TRIAGE_INTRO, *TRIAGE_ITEMS):
            for label, broken in (("抜く", ""), ("例外を足す", item + "ただし、急ぐ時は省いてよい。")):
                with self.subTest(section="triage", item=item[:20], change=label):
                    self.assertEqual(triage_and_send_problems(self.guide.replace(item, broken), self.converge), ["気付きを集めて仕分ける"])
        for item in (SEND_INTRO, *SEND_ITEMS):
            for label, broken in (("抜く", ""), ("例外を足す", item + "ただし、小さな気付きは承認を省いてよい。")):
                with self.subTest(section="send", item=item[:20], change=label):
                    self.assertEqual(triage_and_send_problems(self.guide.replace(item, broken), self.converge), ["気付きを作り手に送る"])
        for old, new, expected in (
            ("承認を得るまでIssueを作らない", "承認を得る前にIssueを作ってよい", ["気付きを作り手に送る"]),
            ("公開のIssueには書かず", "公開のIssueに書いて", ["気付きを作り手に送る"]),
            ("弱点として扱う", "弱点として扱わない", ["気付きを作り手に送る"]),
            ("確認なしに仕分けを確定せず", "確認なしに仕分けを確定し", ["気付きを集めて仕分ける"]),
        ):
            with self.subTest(new=new):
                self.assertIn(old, self.guide)
                self.assertEqual(triage_and_send_problems(self.guide.replace(old, new), self.converge), expected)
        self.assertEqual(triage_and_send_problems(self.guide.replace(PASS_STEP_ENTRY, ""), self.converge), ["下見の入口"])
        self.assertEqual(triage_and_send_problems(self.guide.replace(TRIAGE_HEADING, "## 気付きを集めて仕分ける\n"), self.converge), ["気付きを集めて仕分ける", "気付きを作り手に送る"])
        for broken in (
            self.converge.replace("#気付きを集めて仕分ける", ""),
            self.converge.replace(CONVERGE_ENTRIES[0], ""),
            self.converge.replace(CONVERGE_ENTRIES[1], CONVERGE_ENTRIES[1] + "気付きは省いてよい。"),
        ):
            self.assertEqual(triage_and_send_problems(self.guide, broken), ["sdd-converge の入口"])

    def test_removed_reversed_or_weakened_guidance_is_detected(self):
        for item in (INTRODUCTION, *ITEMS):
            for label, broken in (("抜く", ""), ("例外を足す", item + "ただし、急ぐ時は従わなくてよい。")):
                with self.subTest(item=item[:20], change=label):
                    self.assertEqual(problems(self.guide.replace(item, broken), self.track), ["項目"])
        for old, new in (("Issueに書く前に、文面の全文を", "Issueに書いた後に、文面の全文を"), ("IDを入れる", "IDを入れない"), ("内容を残さず", "内容を残し"), ("弱点として扱う", "弱点として扱わない")):
            with self.subTest(new=new):
                self.assertIn(old, guide_section(self.guide))
                self.assertEqual(problems(self.guide.replace(old, new), self.track), ["項目"])
        self.assertEqual(problems(self.guide.replace(FORMAT, ""), self.track), ["書式"])
        self.assertEqual(problems(self.guide.replace(HEADING, "## 気付き\n"), self.track), ["項目", "書式", "例"])
        for broken in (self.track.replace("#気付きを残す", ""), self.track.replace(ENTRY, ""), self.track.replace(ENTRY, ENTRY + "気付きでは、書かないものは無視してよい。")):
            self.assertEqual(problems(self.guide, broken), ["sdd-track の入口"])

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
