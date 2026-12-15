"""独立 Git で書込み CLI の代役を動かし、比較処理を検査する。"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from write import runner


STUB = """
import json, sys
from pathlib import Path

op = sys.argv[1]
assert sys.argv[-2:] == ["--format", "json"]
dry = "--dry-run" in sys.argv
target = Path(name)
original = target.read_text() if target.exists() else None
diff = []
written = []
if text is not None:
    diff.append(dict(path=name, before=original, after=text))
    if not dry:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode())
        written.append(name)
result = dict(operation=op, dryRun=dry, writtenPaths=written, diff=diff)
"""


class WriteRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = runner.audit.loads((runner.HERE / "vectors.json").read_text(encoding="utf-8"))
        cls.cases = {case["fixtureId"]: case for case in data}

    def execute(self, number, text=None, extra="", *, reject=False):
        case = self.cases[f"WRITE-{number:03}"]
        expected = case["expect"]
        name = expected.get("preview") or next(iter(expected["writtenPaths"]), ".spec/bitz.yaml")
        with TemporaryDirectory() as directory:
            binary = Path(directory) / "bitz"
            binary.write_text(f"#!{sys.executable}\nname={name!r}\ntext={text!r}\n"
                              + STUB + extra + "\nprint(json.dumps(result))\n"
                              + f"sys.exit({expected['exitCode']})\n", encoding="utf-8")
            binary.chmod(0o700)
            errors = runner.run_case(case, binary)
        if reject:
            self.assertTrue(errors)
        else:
            self.assertEqual(errors, [])

    def test_config_and_preview(self):
        config = self.cases["WRITE-002"]["setup"][".spec/bitz.yaml"]
        self.execute(1, config)
        self.execute(1, config.replace('"1.0"', "1.0"), reject=True)
        self.execute(1, config + "language: ja\n", reject=True)
        self.execute(3, config)
        self.execute(3, config, "if dry: result['diff'][0]['after'] += 'x'", reject=True)
        self.execute(3, config, "if dry: Path('empty').mkdir()", reject=True)
        self.execute(3, config, "if dry: result['diff'] = []", reject=True)

    def test_create(self):
        for number in range(4, 8):
            expected = self.cases[f"WRITE-{number:03}"]["expect"]
            text = "---\n" + "".join(f"{k}: {v}\n" for k, v in expected["fields"].items())
            text += "---\n\n# " + expected["h1"] + "\n"
            text += "".join(f"\n## {h}\n\n{v}\n" for h, v in expected["sections"])
            self.execute(number, text)
            self.execute(number, text.replace("## ", "### ", 1), reject=True)
            if number == 4:
                self.execute(8, text)
        self.execute(8, text, reject=True)

    def test_edit_and_protection(self):
        before = self.cases["WRITE-010"]["setup"][".spec/tasks/TASK-001.md"]
        text = before.replace("src/save.py]", "src/save.py, tests/z.py, tests/a.py]")
        self.execute(10, text)
        self.execute(10, text.replace("src/save.py", '"src/save.py"'), reject=True)
        self.execute(10, text.replace("tests/z.py", '"tests/z.py"'))
        self.execute(10, text.replace(" # 保持", ""), reject=True)
        self.execute(10, text.replace("'note'", "note"), reject=True)
        self.execute(10, text + "\n", reject=True)
        self.execute(10, text.replace("tests/z.py, tests/a.py", "tests/a.py, tests/z.py"), reject=True)
        self.execute(11, before.replace("src/save.py]", "src/save.py, tests/a.py]"))
        self.execute(11, before.replace("src/save.py]", '"src/save.py", tests/a.py]'), reject=True)
        self.execute(11, before, reject=True)

    def test_status_and_result(self):
        req = self.cases["WRITE-013"]["setup"][".spec/requirements/REQ-001.md"]
        self.execute(13, req.replace("status: draft", "status: approved"))
        task = self.cases["WRITE-015"]["setup"][".spec/tasks/TASK-001.md"]
        text = task.replace("status: open", "status: done")
        self.execute(14, text)
        self.execute(15, text)
        self.execute(15, text, "result['writtenPaths'] = []", reject=True)
        self.execute(15, text, "result['diff'][0]['before'] = None", reject=True)
        self.execute(15, text, "target.write_text('different')", reject=True)

    def test_rejection_has_no_side_effects(self):
        for number in (2, 9, 12, 16):
            self.execute(number)
        for extra in ("Path('.git/index').touch()", "Path('.git/HEAD').write_text('other')",
                      "Path('link').symlink_to('.spec')", "Path('temp').mkdir()",
                      "target.unlink()", "sys.exit(0)"):
            self.execute(2, extra=extra, reject=True)
