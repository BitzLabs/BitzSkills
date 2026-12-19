"""Git 基準版と現在版を区別した模擬 CLI で採番の判定を検査する。"""
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from write import base_cases


STUB = '''
import json
from pathlib import Path
import subprocess
import sys

assert sys.argv[1:] == ["new", "task", "--title", "保存", *base, "--format", "json"]
def git(*args):
    return subprocess.check_output(["git", *args]).decode().splitlines()

assert git("ls-tree", "--name-only", "HEAD:.spec/tasks") == [tracked]
assert git("ls-files", ".spec/tasks") == [".spec/tasks/" + tracked]
assert sorted(p.name for p in Path(".spec/tasks").iterdir()) == current
diff = []
written = []
if created:
    text = ("---\\nid: " + created + "\\ntitle: 保存\\nstatus: open\\n---\\n\\n# " + created
            + " 保存\\n\\n## Objective\\n\\n## Completion Criteria\\n")
    path = ".spec/tasks/" + created + ".md"
    Path(path).write_text(text)
    written.append(path)
    diff.append(dict(path=path, before=None, after=text))
'''


class BaseTests(unittest.TestCase):
    def execute(self, number, created, extra="", *, reject=False):
        tracked, current = {
            17: ("TASK-999.md", ["TASK-999.md"]),
            18: ("TASK-007.md", ["TASK-007.md", "TASK-009.md"]),
            19: ("TASK-009.md", ["TASK-008.md"]),
        }[number]
        base = [] if number == 17 else ["--base", "HEAD"]
        with TemporaryDirectory() as folder:
            cli = Path(folder) / "bitz"
            cli.write_text(f"#!{sys.executable}\n{tracked=!r}\n{current=!r}\n{base=!r}\n{created=!r}\n"
                           + STUB + extra + "\n"
                           + "print(json.dumps(dict(operation='new', dryRun=False, writtenPaths=written, diff=diff)))\n"
                           + "sys.exit(0 if created else 1)\n", encoding="utf-8")
            cli.chmod(0o700)
            errors = base_cases.run_case(f"WRITE-{number:03d}", cli)
        self.assertEqual(bool(errors), reject, errors)

    def test_matrix_integrity(self):
        self.assertEqual(base_cases.validate(), [])
        for key, fields in (("WRITE-017", {"created": 1}), ("WRITE-018", {"current": (7,)}),
                            ("WRITE-019", {"created": 9})):
            with patch.dict(base_cases.CASES, {key: replace(base_cases.CASES[key], **fields)}):
                self.assertTrue(base_cases.validate())
        with patch.dict(base_cases.CASES, {}, clear=True):
            self.assertTrue(base_cases.validate())

    def test_width_and_report(self):
        self.execute(17, "TASK-1000")
        self.execute(17, "TASK-000", reject=True)
        self.execute(17, "TASK-1000", "diff[0]['after'] += 'x'", reject=True)
        self.execute(17, "TASK-1000", "git('add', '--', '.spec')", reject=True)

    def test_untracked_maximum(self):
        self.execute(18, "TASK-010")
        self.execute(18, "TASK-008", reject=True)
        self.execute(18, "TASK-010", "Path('.spec/tasks/TASK-009.md').unlink()", reject=True)

    def test_deleted_id(self):
        self.execute(19, None)
        self.execute(19, "TASK-009", reject=True)
        self.execute(19, None, "Path('temp').touch()", reject=True)
        self.execute(19, None, "diff.append({})", reject=True)
