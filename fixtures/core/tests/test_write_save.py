"""書込み操作の競合と保存前の失敗を模擬 CLI で検査する。"""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from write import save_cases as save

STUB = r'''
import json, stat, sys, time
from pathlib import Path

op = sys.argv[1]
assert sys.argv[-2:] == ["--format", "json"]
report = dict(operation=op, dryRun=False, writtenPaths=[], diff=[])
tasks = Path(".spec/tasks")
if op == "new":
    title = sys.argv[4]
    left = title == "保存甲"
    # 2プロセスがともに起動済みになるまで片方だけで先に進めない。
    own, peer = (Path("a"), Path("b")) if left else (Path("b"), Path("a"))
    own.touch()
    deadline = time.monotonic() + 5
    while not peer.exists():
        assert time.monotonic() < deadline
        time.sleep(.005)
    peer.unlink()
    code = 2 if mode == "none" or mode == "busy" and left else 0
    if not code:
        tasks.mkdir(exist_ok=True)
        ident = "TASK-002" if left and mode != "duplicate" else "TASK-001"
        path = tasks / (ident + ".md")
        if mode == "wrong-title":
            title = "誤り"
        text = (f"---\nid: {ident}\ntitle: {title}\nstatus: open\n---\n\n"
                f"# {ident} {title}\n\n## Objective\n\n## Completion Criteria\n")
        path.write_bytes(text.encode())
        report["writtenPaths"] = [str(path)]
        report["diff"] = [dict(path=str(path), before=None, after=text)]
        if mode == "lie":
            report["diff"][0]["after"] += "x"
        if mode == "index":
            Path(".git/index").touch()
else:
    assert sys.argv[1:4] == ["status", "TASK-001", "done"]
    assert stat.S_IMODE(tasks.stat().st_mode) == 0o555
    target = tasks / "TASK-001.md"
    assert "status: open" in target.read_text()
    code = 2 if mode == "wrong-code" else 3
    if mode == "overwrite":
        target.write_text("changed")
    if mode == "chmod":
        target.chmod(0o400)
    if mode == "residue":
        Path(".spec/leftover").touch()
    if mode == "false-write":
        report["writtenPaths"] = [str(target)]
print(json.dumps(report))
sys.exit(code)
'''


class SaveCaseTests(unittest.TestCase):
    def invoke(self, identifier, mode):
        with TemporaryDirectory() as tmp:
            binary = Path(tmp) / "bitz"
            binary.write_text(f"#!{sys.executable}\nmode={mode!r}\n" + STUB, encoding="utf-8")
            binary.chmod(0o700)
            return save.run_case(identifier, binary)

    def test_validate(self):
        self.assertEqual(save.validate(), [])
        pair = save.CASES["WRITE-020"]
        with patch.dict(pair, invocations=(pair["invocations"][0],) * 2):
            self.assertTrue(save.validate())
        with patch.dict(pair, outcomes={(2, 2): ()}):
            self.assertTrue(save.validate())
        with patch.dict(save.CASES["WRITE-021"], parentMode=0o755):
            self.assertTrue(save.validate())

    def test_parallel(self):
        for mode in ("both", "busy"):
            with self.subTest(mode=mode):
                self.assertEqual(self.invoke("WRITE-020", mode), [])

    def test_bad_parallel_results(self):
        for mode in ("none", "duplicate", "wrong-title", "lie", "index"):
            with self.subTest(mode=mode):
                self.assertTrue(self.invoke("WRITE-020", mode))

    def test_permission_bypass_is_not_success(self):
        with patch.object(Path, "touch"), patch.object(Path, "unlink", autospec=True) as unlink:
            with self.assertRaisesRegex(ValueError, "再現できない"):
                save._check_denied(Path("unused"))
            unlink.assert_called_once()
        with patch.object(save, "_check_denied", side_effect=ValueError("再現できない")), \
                patch.object(save, "_invoke") as cli:
            self.assertTrue(self.invoke("WRITE-021", "normal"))
            cli.assert_not_called()

    def test_save_failure(self):
        errors = self.invoke("WRITE-021", "normal")
        if errors and "親の作成禁止を再現できない環境" in errors[0]:
            # 特権付き CI では環境エラーを確認した後、比較処理だけを模擬する。
            with patch.object(save, "_check_denied"):
                self.check_failure_results()
        else:
            self.assertEqual(errors, [])
            self.check_failure_results()

    def check_failure_results(self):
        self.assertEqual(self.invoke("WRITE-021", "normal"), [])
        for mode in ("wrong-code", "overwrite", "chmod", "residue", "false-write"):
            with self.subTest(mode=mode):
                self.assertTrue(self.invoke("WRITE-021", mode))
