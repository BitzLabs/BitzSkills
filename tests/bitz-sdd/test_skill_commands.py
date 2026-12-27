"""スキルの本文と参照に書いた `bitz-sdd` のコマンドが、今の CLI の引数として正しいことを確かめる。実行はしない。"""

from __future__ import annotations

import re
import shlex
import shutil
import tempfile
import unittest
from pathlib import Path

from ruamel.yaml import YAML

from bitz_sdd.cli import Arguments, parse_arguments
from bitz_sdd.schemas import Schemas

SKILLS = Path(__file__).resolve().parents[2] / "plugins" / "bitz-sdd" / "skills"
REFERENCE = SKILLS / "sdd-implement" / "references" / "extension-cli.md"
# 文の中の `bitz-sdd …` と、コードブロックの中の bitz-sdd で始まる行（字下げとプロンプトは除く）
# 単一引用符の中の値は、改行を含んでよい（気付きの書き方の例）
COMMAND_RE = re.compile(r"`(bitz-sdd [^`]+)`|^[ \t]*(?:\$ )?(bitz-sdd (?:'[^']*'|\\.|[^'\\\n])+)$", re.MULTILINE)
CODE_RE = re.compile(r"`((?:EXT|NOTE|JOURNAL|PLAN|MS|TASK|ADR|SPIKE|LINK|DOC)-[A-Z][A-Z-]+)`")
# 参照に書く置き場所の名前と、引数として正しい値
VALUES = {
    "<TASK-ID>": "TASK-001",
    "<PLAN-ID>": "PLAN-001",
    "<段階のID>": "P1",
    "<下見のコミットのID>": "0" * 40,
}


def commands() -> list[tuple[str, str]]:
    return [
        (path.relative_to(SKILLS).as_posix(), match.group(1) or match.group(2))
        for path in sorted(SKILLS.rglob("*.md"))
        for match in COMMAND_RE.finditer(path.read_text(encoding="utf-8"))
    ]


def parse(command: str) -> Arguments:
    for name, value in VALUES.items():
        command = command.replace(name, value)
    return parse_arguments(shlex.split(command)[1:])


class SkillCommands(unittest.TestCase):
    def test_arguments(self) -> None:
        for path, command in commands():
            with self.subTest(path=path, command=command):
                parse(command)

    def test_the_stages_are_connected(self) -> None:
        """計画、着手、記録、通過のそれぞれの場面のコマンドが、参照にある。"""
        text = " ".join(command for path, command in commands() if path == "sdd-implement/references/extension-cli.md")
        for name in ("lint", "plan new", "plan next", "plan status", "plan pass", "record verify", "journal add"):
            with self.subTest(name=name):
                self.assertIn(f"bitz-sdd {name} ", text)

    def test_every_skill_points_to_the_reference(self) -> None:
        skills = {path.parent.name: path for path in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(set(skills), {"sdd-plan", "sdd-implement", "sdd-track", "sdd-converge"})
        for name, skill in skills.items():
            with self.subTest(name=name):
                text = skill.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                header, body = text.removeprefix("---\n").split("\n---\n", 1)
                metadata = YAML(typ="safe").load(header)
                self.assertEqual(metadata["name"], name)
                self.assertTrue(metadata["description"].strip())
                targets = re.findall(r"\]\(([^)#]*extension-cli\.md)(?:#[^)]+)?\)", body)
                self.assertTrue(targets)
                for target in targets:
                    self.assertEqual((skill.parent / target).resolve(), REFERENCE)

    def test_standalone_operations_without_track(self) -> None:
        """旧評価の3本だけを並べても、単独の照会・記録の手順へ直接たどり着ける。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            names = ("sdd-plan", "sdd-implement", "sdd-converge")
            for name in names:
                shutil.copytree(SKILLS / name, root / name)
            reference = root / REFERENCE.relative_to(SKILLS)
            section = "単独の照会と記録"
            self.assertIn(f"## {section}", reference.read_text(encoding="utf-8").splitlines())
            for name in names:
                with self.subTest(name=name):
                    skill = root / name / "SKILL.md"
                    links = re.findall(r"\]\(([^)#\s]+\.md)(?:#([^)]+))?\)", skill.read_text(encoding="utf-8"))
                    destinations = [((skill.parent / target).resolve(), anchor) for target, anchor in links]
                    self.assertIn((reference, section), destinations)
                    for path, _ in destinations:
                        self.assertTrue(path.is_relative_to(root) and path.is_file(), path)

    def test_recording_a_pass_always_names_the_previewed_commit(self) -> None:
        """通過を記録する例は、下見のコミットを必ず伴う。確認の項目がない場合の形も示す。"""
        records = [command for _, command in commands() if "--by" in command]
        self.assertTrue(all("--commit" in command for command in records))
        self.assertEqual({"--confirm" in command for command in records}, {True, False})

    def test_passes_are_not_made_up(self) -> None:
        """人の判断を守る文が、消えずにある。文面を改めるときは、意味が残ることを確かめて、ここも直す。"""
        text = REFERENCE.read_text(encoding="utf-8")
        for part in (
            "段階の通過は「次へ進む」という人の判断である",
            "人が結果と自分の名前を示した場合だけ、示されたとおりの文で記録する",
            "どの項目かを示さない「進めてよい」「全部OK」、以前の別の項目への確認、AIのレビューの判定、資料の記述から、`--by` と `--confirm` を作らない",
        ):
            with self.subTest(part=part):
                self.assertIn(part, text)

    def test_free_text_is_in_single_quotes(self) -> None:
        """二重引用符では、値の中のバッククォートと $ をシェルが実行する。"""
        for path, command in commands():
            with self.subTest(path=path, command=command):
                self.assertNotIn('"', command)

    def test_diagnostic_codes_exist(self) -> None:
        known = set(Schemas.load().severity_by_code)
        found = {code for path in SKILLS.rglob("*.md") for code in CODE_RE.findall(path.read_text(encoding="utf-8"))}
        found -= {"TASK-ID", "PLAN-ID"}
        self.assertIn("EXT-TREE-DIRTY", found)
        self.assertEqual(found - known, set())

    def test_links_and_named_sections_exist(self) -> None:
        headings = [line.lstrip("# ") for line in REFERENCE.read_text(encoding="utf-8").splitlines() if line.startswith("#")]
        for path in SKILLS.rglob("*.md"):
            for target, anchor, section in re.findall(
                r"\]\(([^)#\s]*\.md)(?:#([^)]+))?\)(?:の「([^」]+)」)?", path.read_text(encoding="utf-8")
            ):
                if target.startswith("https://"):  # 外の文書は、開ける URL で示す（REQ-037 AC-04）
                    continue
                with self.subTest(path=path.name, target=target, anchor=anchor, section=section):
                    self.assertFalse(Path(target).is_absolute())
                    file = (path.parent / target).resolve()
                    self.assertTrue(file.is_file())
                    if anchor:
                        self.assertRegex(file.read_text(encoding="utf-8"), rf"(?m)^###? {re.escape(anchor)}$")
                    if section and file == REFERENCE:
                        self.assertIn(section, headings)


if __name__ == "__main__":
    unittest.main()
