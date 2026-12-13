"""スキルの本文と参照に書いた `bitz-sdd` のコマンドが、今の CLI の引数として正しいことを確かめる。実行はしない。"""

from __future__ import annotations

import re
import shlex
import unittest
from pathlib import Path

from bitz_sdd.cli import Arguments, parse_arguments

SKILLS = Path(__file__).resolve().parents[2] / "plugins" / "bitz-sdd" / "skills"
REFERENCE = SKILLS / "sdd-implement" / "references" / "extension-cli.md"
COMMAND_RE = re.compile(r"`(bitz-sdd [^`]+)`|^(bitz-sdd .+)$", re.MULTILINE)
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
        for name in ("sdd-plan", "sdd-implement", "sdd-converge"):
            with self.subTest(name=name):
                skill = SKILLS / name / "SKILL.md"
                targets = re.findall(r"\]\(([^)#]*extension-cli\.md)", skill.read_text(encoding="utf-8"))
                self.assertTrue(targets)
                self.assertTrue(all((skill.parent / target).resolve() == REFERENCE for target in targets))

    def test_recording_a_pass_always_names_what_a_person_confirmed(self) -> None:
        """通過を記録する例は、下見のコミットと、人が示した結果を必ず伴う。"""
        records = [command for _, command in commands() if "--by" in command]
        self.assertTrue(records)
        for command in records:
            for option in ("--commit", "--confirm"):
                self.assertIn(option, command)


if __name__ == "__main__":
    unittest.main()
