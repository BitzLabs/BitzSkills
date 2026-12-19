"""書くコマンド（spec/09_write_commands.md）の、fixture で作れない部分の単体試験（spec/03_fixtureの形式.md §7）。

期待値は規範から決める。Core は偽の実行体を使い、Git は実際のリポジトリを作って確かめる。利用者と機械の Git の設定によらないように、
設定を切って実行する。
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import signal
import stat
import sys
import textwrap
import time
import unicodedata
import unittest
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable
from unittest import mock

from bitz_sdd import journal_add, record_verify, timepoint, writer
from bitz_sdd.gittree import TreePaths
from bitz_sdd.schemas import Schemas
from bitz_sdd.writer import Target, WriteRefused

from sddtestlib import GIT_IDENTITY, TempWorkspace, codes, run_cli

SCHEMAS = Schemas.load()
MIB = 1 << 20
JOURNAL = ".spec/journal/TASK-001.md"
JOURNAL_PARTS = tuple(JOURNAL.split("/"))
AT = "2026-12-13T10:00+09:00"
ADD = ["journal", "add", "TASK-001", "--status", "進行中", "--did", "書いた"]
EXISTING = "# TASK-001 経過の記録\n\n## 2026-12-01T10:00+09:00\n- 状態: 進行中\n- 行ったこと: 始めた\n"


def task_text(task_id: str, *, status: str = "open", extra: str = "") -> str:
    return f"---\nid: {task_id}\nstatus: {status}\nrelations:\n  addresses: [REQ-001]\nchanges: [src/]\n{extra}---\n\n# {task_id}\n"


class WriteCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        patch = mock.patch.dict(os.environ, {**GIT_IDENTITY, "GIT_CEILING_DIRECTORIES": str(self.ws.tmp)})
        patch.start()
        self.addCleanup(patch.stop)
        self.core = self.make_core()

    def make_core(self) -> str:
        """`results/<TASK-ID>.*` に書いた結果を返す Core。`vanish` があれば、doctor の後に自分を消す。"""
        self.results = self.ws.tmp / "results"
        self.results.mkdir()
        self.log = self.ws.tmp / "log.jsonl"
        script = self.ws.tmp / "core"
        script.write_text(
            f"#!{sys.executable}\n"
            + textwrap.dedent(
                f"""\
                import json, os, sys
                results = {str(self.results)!r}
                arguments = sys.argv[1:]
                with open({str(self.log)!r}, "a", encoding="utf-8") as stream:
                    stream.write(json.dumps(arguments) + "\\n")
                if arguments[0] == "doctor":
                    if os.path.exists(os.path.join(results, "vanish")):
                        os.unlink(sys.argv[0])
                    print(json.dumps({{"checks": [{{"name": "plugin", "status": "passed"}}]}}))
                elif arguments[0] == "check":
                    print(json.dumps({{"status": "passed"}}))
                else:
                    def read(suffix):
                        with open(os.path.join(results, arguments[1] + suffix), "rb") as stream:
                            return stream.read()
                    if os.path.exists(os.path.join(results, arguments[1] + ".run")):
                        exec(read(".run"))
                    sys.stdout.buffer.write(read(".out"))
                    sys.stdout.flush()
                    sys.stderr.buffer.write(read(".err"))
                    sys.stderr.flush()
                    os._exit(int(read(".exit")))
                """
            ),
            encoding="utf-8",
        )
        script.chmod(0o755)
        return str(script)

    def calls(self) -> list[list[str]]:
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def run_json(self, argv: list[str], code: int) -> dict[str, Any]:
        found, out, err = run_cli([*argv, "--format", "json"], self.ws.root, self.core)
        self.assertEqual(found, code, out + err)
        result = json.loads(out)
        self.assertEqual([error.message for error in SCHEMAS.write_result_validator.iter_errors(result)], [])
        return result

    def files(self) -> dict[str, bytes | None]:
        """作業ツリーのファイルの中身と、ディレクトリ（None）。"""
        found: dict[str, bytes | None] = {}
        for path in sorted(self.ws.root.rglob("*")):
            relative = path.relative_to(self.ws.root)
            if relative.parts[0] != ".git":
                found[str(relative)] = path.read_bytes() if path.is_file() else None
        return found

    def refused(self, argv: list[str], path: str) -> str:
        """EXT-WRITE-REFUSED になり、作業ツリーが変わらないことを確かめて、message を返す。"""
        before = self.files()
        result = self.run_json(argv, 3)
        self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", path, None)])
        self.assertEqual(self.files(), before)
        return result["diagnostics"][0]["message"]

    def read_only(self, relative: str) -> None:
        path = self.ws.root / relative
        mode = stat.S_IMODE(path.stat().st_mode)
        path.chmod(0o555 if path.is_dir() else 0o444)
        self.addCleanup(path.chmod, mode)
        if os.access(path, os.W_OK):
            self.skipTest("権限の検査が効かない利用者で実行している")


class RecordCase(WriteCase):
    def setUp(self) -> None:
        super().setUp()
        self.ws.git("init", "-q")
        self.ws.write(".gitignore", "*.log\n")
        self.ws.write("src/a.py", "1\n")
        self.ws.write("tests/試験.py", "1\n")
        self.ws.write(".spec/requirements/REQ-001.md", "---\nid: REQ-001\nstatus: approved\ntests:\n  - path: tests/試験.py\n---\n\n# REQ-001\n")
        for task_id in ("TASK-001", "TASK-002", "TASK-003"):
            self.ws.write(f".spec/tasks/{task_id}.md", task_text(task_id))
        self.commit()

    def commit(self) -> str:
        self.ws.commit_all("c")
        self.head = self.ws.git("rev-parse", "HEAD").strip()
        for task_id in ("TASK-001", "TASK-002", "TASK-003"):
            self.core_returns(task_id, self.core_result(task_id))
        return self.head

    def core_result(self, task_id: str = "TASK-001", status: str = "passed", **changes: Any) -> dict[str, Any]:
        value: dict[str, Any] = {
            "schemaVersion": "1.0",
            "operation": "verify",
            "status": status,
            "revision": {"commit": self.head, "dirty": False},
            "commands": [{"name": "default", "status": status, "tests": ["tests/試験.py"]}],
        }
        value.update(changes)
        return value

    def core_returns(self, task_id: str, output: Any, code: int = 0, stderr: bytes = b"", run: str | None = None) -> None:
        data = output if isinstance(output, bytes) else json.dumps(output, ensure_ascii=False).encode("utf-8")
        (self.results / f"{task_id}.out").write_bytes(data)
        (self.results / f"{task_id}.err").write_bytes(stderr)
        (self.results / f"{task_id}.exit").write_text(str(code))
        (self.results / f"{task_id}.run").write_text(run or "", encoding="utf-8")

    def position(self, task_id: str = "TASK-001") -> str:
        return f".spec/extensions/bitz-sdd/{task_id}/observations/verify-{self.head}.json"

    def unusable(self, task_id: str = "TASK-002") -> str:
        """TASK-002 の結果を使えず、先に通過した TASK-001 の記録も書かず、TASK-003 を実行しないことを確かめる。"""
        self.log.unlink(missing_ok=True)
        before = self.files()
        result = self.run_json(["record", "verify", "TASK-003", "TASK-002", "TASK-001"], 3)
        self.assertEqual(codes(result), [("EXT-VERIFY-UNUSABLE", f".spec/tasks/{task_id}.md", None)])
        self.assertEqual(self.files(), before)
        self.assertNotIn("TASK-003", {call[1] for call in self.calls() if call[0] == "verify"})
        message = result["diagnostics"][0]["message"]
        if task_id == "TASK-002":
            self.assertIn("TASK-001 は passed", message)
        return message


class UnusableResults(RecordCase):
    """使えない結果（§3.4 の1〜5）。"""

    def test_unusable_results(self) -> None:
        good = self.core_result("TASK-002")
        text = json.dumps(good, ensure_ascii=False)
        other = "0" * 40
        failed = self.core_result("TASK-002", "failed")
        cases: dict[str, tuple[Any, int]] = {
            "空の出力": (b"", 0),
            "JSON でない": (b"Traceback", 1),
            "UTF-8 でない": (text.encode("utf-8") + b"\xff", 0),
            "オブジェクトでない": (b"[]", 0),
            "オブジェクトの後に続きがある": (text.encode("utf-8") + b"\n{}", 0),
            "キーの重複": (text.replace('"status": "passed"', '"status": "passed", "status": "passed"', 1).encode("utf-8"), 0),
            "入れ子の中のキーの重複": (text.replace('"dirty": false', '"dirty": false, "dirty": false').encode("utf-8"), 0),
            "JSON にない値": (text.replace('"1.0"', "NaN").encode("utf-8"), 0),
            "revision がない": ({key: value for key, value in good.items() if key != "revision"}, 0),
            "revision が null": ({**good, "revision": None}, 0),
            "別のコミット": ({**good, "revision": {"commit": other, "dirty": False}}, 0),
            "変更のある作業ツリー": ({**good, "revision": {"commit": self.head, "dirty": True}}, 0),
            "dirty が0": ({**good, "revision": {"commit": self.head, "dirty": 0}}, 0),
            "revision の余分なキー": ({**good, "revision": {"commit": self.head, "dirty": False, "base": None}}, 0),
            "通過なのに終了コード1": (good, 1),
            "失敗なのに終了コード0": (failed, 0),
            "警告のある通過なのに終了コード1": ({**good, "status": "passed_with_warnings"}, 1),
            "blocked": ({**good, "status": "blocked"}, 2),
            "error": ({**good, "status": "error"}, 3),
            "status がない": ({key: value for key, value in good.items() if key != "status"}, 0),
            "status が文字列でない": ({**good, "status": ["passed"]}, 0),
            "commands のない失敗": ({key: value for key, value in failed.items() if key != "commands"}, 1),
            "失敗した試験のない失敗": ({**failed, "commands": [{"status": "passed", "tests": []}]}, 1),
            "commands が配列でない失敗": ({**failed, "commands": {"status": "failed"}}, 1),
            "ほかの操作の結果": ({**good, "operation": "check"}, 0),
            "記録のスキーマに合わない": ({**good, "contextDigest": 1}, 0),
            "UTF-8 で書けない文字": (text.replace('"default"', '"\\ud800"').encode("utf-8"), 0),
            "JSON で書けない数": (text.replace('"default"', "1e999").encode("utf-8"), 0),
        }
        for name, (output, code) in cases.items():
            with self.subTest(name=name):
                self.core_returns("TASK-002", output, code)
                self.unusable()

    def test_verify_auxiliary_results_cannot_be_recorded(self) -> None:
        """ADR-101。現在の revision と成功・失敗の組が揃っていても操作名を確認する。"""
        for operation, status, code in (
            ("verify-plan", "planned", 5),
            ("verify-selected", "selected_passed", 5),
            ("verify-plan", "planned", 0),
            ("verify-selected", "selected_passed", 0),
            ("verify-plan", "passed", 5),
            ("verify-selected", "passed", 5),
            ("verify-plan", "passed", 0),
            ("verify-selected", "passed", 0),
            ("verify-selected", "failed", 1),
        ):
            with self.subTest(operation=operation, status=status, code=code):
                raw = self.core_result("TASK-002", operation=operation)
                raw["status"] = status
                if operation == "verify-plan":
                    raw["commands"] = []
                elif status == "failed":
                    raw["commands"][0]["status"] = "failed"
                self.core_returns("TASK-002", raw, code)
                self.unusable()
                self.assertEqual(self.calls()[-1], ["verify", "TASK-002", "--format", "json"])

    def test_signal(self) -> None:
        self.core_returns("TASK-002", self.core_result("TASK-002"), run="os.kill(os.getpid(), 9)")
        self.unusable()

    def test_core_that_cannot_be_started(self) -> None:
        (self.results / "vanish").touch()
        result = self.run_json(["record", "verify", "TASK-001"], 3)
        self.assertEqual(codes(result), [("EXT-VERIFY-UNUSABLE", ".spec/tasks/TASK-001.md", None)])
        self.assertIn("起動できない", result["diagnostics"][0]["message"])

    def test_record_size_limit(self) -> None:
        def record_with(padding: int) -> None:
            self.core_returns("TASK-001", self.core_result(padding="x" * padding))

        record_with(0)
        self.run_json(["record", "verify", "TASK-001"], 0)
        path = self.ws.root / self.position()
        room = MIB - path.stat().st_size
        path.unlink()
        record_with(room)
        self.run_json(["record", "verify", "TASK-001"], 0)
        self.assertEqual(path.stat().st_size, MIB)
        path.unlink()
        record_with(room + 1)
        self.assertIn("大きさ", self.unusable("TASK-001"))

    def test_message_tells_the_failure_before(self) -> None:
        """先に失敗した TASK の結果も、記録しないので message で知らせる。"""
        self.core_returns("TASK-001", self.core_result("TASK-001", "failed"), 1)
        self.core_returns("TASK-002", b"", 3, stderr=b"fatal: no such thing\n")
        result = self.run_json(["record", "verify", "TASK-001", "TASK-002"], 3)
        message = result["diagnostics"][0]["message"]
        self.assertIn("TASK-001 は failed", message)
        self.assertIn("no such thing", message)

    def test_changes_made_by_the_run(self) -> None:
        self.core_returns("TASK-002", self.core_result("TASK-002"), run="open('out.txt', 'w').close()")
        result = self.run_json(["record", "verify", "TASK-001", "TASK-002"], 3)
        message = result["diagnostics"][0]["message"]
        for part in ("out.txt", ".gitignore", "TASK-001 は passed"):
            self.assertIn(part, message)
        self.assertTrue((self.ws.root / "out.txt").exists())  # 元へ戻さない

    def test_own_failure_is_told_when_the_run_changed_files(self) -> None:
        self.core_returns("TASK-001", self.core_result("TASK-001", "failed"), 1, run="open('out.txt', 'w').close()")
        result = self.run_json(["record", "verify", "TASK-001"], 3)
        self.assertIn("この TASK の結果は failed", result["diagnostics"][0]["message"])

    def test_index_is_not_rewritten(self) -> None:
        index = self.ws.root / ".git/index"
        os.utime(self.ws.root / ".spec/bitz.yaml", (1, 1))  # 日時だけが変わると、Git はふつうインデックスを書き直す
        before = index.read_bytes()
        self.run_json(["record", "verify", "TASK-001"], 0)
        self.assertEqual(index.read_bytes(), before)


class Records(RecordCase):
    """書いた記録（§3.5）。"""

    def test_contents(self) -> None:
        raw = {"z": 1, "operation": "verify", **self.core_result("TASK-001"), "a": {"y": "字", "b": [1.5, None]}}
        output = json.dumps(raw, ensure_ascii=False, indent=1).encode("utf-8") + b"\n\n"
        self.core_returns("TASK-001", output, stderr="警告\n".encode("utf-8") + b"\xff\n")
        result = self.run_json(["record", "verify", "TASK-001", "--timeout", "60"], 0)
        data = (self.ws.root / self.position()).read_bytes()
        value = json.loads(data)
        self.assertEqual(
            list(value),
            ["operation", "status", "exitCode", "source", "sha256", "subjectCommit", "role", "roleReason", "argv", "cwd", "rawResult", "stderr"],
        )
        self.assertEqual(data, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
        self.assertEqual(value["sha256"], hashlib.sha256(output).hexdigest())
        self.assertEqual(json.dumps(value["rawResult"]), json.dumps(raw))  # キーの順も同じ
        self.assertEqual(value["stderr"], "警告\n\ufffd\n")
        self.assertEqual(value["argv"], ["bitz", "verify", "TASK-001", "--format", "json", "--timeout", "60"])
        self.assertEqual(self.calls()[-1], ["verify", "TASK-001", "--format", "json", "--timeout", "60"])
        self.assertNotIn(str(self.ws.tmp).encode("utf-8"), data)  # 機械ごとの絶対パスを残さない
        self.assertEqual(result["records"][0]["path"], self.position())
        self.assertEqual(stat.S_IMODE((self.ws.root / self.position()).stat().st_mode) & 0o111, 0)

    def test_record_is_used_by_plan_status_after_the_commit(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001", extra="x-plan: PLAN-001\nx-phase: P1\nx-risk: Q1\n"))
        self.ws.write(
            ".spec/plans/PLAN-001.md",
            "---\nid: PLAN-001\ntitle: 計画\nstatus: active\nphases:\n  - id: P1\n    title: 一\n    exit:\n      - verify: {scope: phase}\n---\n\n# PLAN-001 計画\n",
        )
        self.commit()

        def verify() -> str:
            code, out, err = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.core)
            self.assertEqual(code, 0, out + err)
            return json.loads(out)["phases"][0]["conditions"][0]["result"]

        self.assertEqual(verify(), "unknown")
        self.run_json(["record", "verify", "TASK-001"], 0)
        self.commit()
        self.assertEqual(verify(), "passed")
        self.core_returns("TASK-001", self.core_result("TASK-001", "failed"), 1)
        self.run_json(["record", "verify", "TASK-001"], 1)
        self.commit()
        self.assertEqual(verify(), "failed")

    def test_text_format(self) -> None:
        code, out, _ = run_cli(["record", "verify", "TASK-001"], self.ws.root, self.core)
        self.assertEqual(code, 0)
        self.assertIn(self.position(), out)
        self.assertIn("マージコミット", out)


class RecordWriting(RecordCase):
    def test_failure_of_the_second_record_restores_everything(self) -> None:
        real = os.write
        limits: list[int | None] = []

        def limited_write(descriptor: int, data: bytes) -> int:
            """1つ目の記録は全部書き、2つ目は途中まで書いたところで容量が尽きる。"""
            if not limits:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(descriptor, data[: limits.pop(0)])

        for kept in (None, ".spec/extensions/bitz-sdd/TASK-001/observations/memo.txt"):
            with self.subTest(kept=kept):
                if kept is not None:
                    self.ws.write(kept, "x")
                    self.commit()
                limits[:] = [None, 10]
                with mock.patch.object(writer.os, "write", limited_write):
                    self.refused(["record", "verify", "TASK-001", "TASK-002"], self.position("TASK-002"))
                self.assertEqual(limits, [])
                self.assertEqual((self.ws.root / ".spec/extensions").exists(), kept is not None)
                self.assertEqual(self.ws.git("status", "--porcelain"), "")

    def test_interruption_restores_everything(self) -> None:
        before = self.files()
        targets = [Target(("a", "b", "1"), b"x"), Target(("a", "c", "2"), b"y")]
        with mock.patch.object(writer.os, "fsync", side_effect=[None, KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                writer.write(self.ws.root, targets)
        self.assertEqual(self.files(), before)

    def test_record_made_by_another_process_is_not_overwritten(self) -> None:
        self.ws.write(".gitignore", "observations/\n")  # 作業ツリーの変更としては見えないようにする
        self.commit()
        other = self.ws.root / self.position("TASK-002")
        code = f"import pathlib; p = pathlib.Path({str(other)!r}); p.parent.mkdir(parents=True); p.write_text('x')"
        self.core_returns("TASK-002", self.core_result("TASK-002"), run=code)
        result = self.run_json(["record", "verify", "TASK-001", "TASK-002"], 3)
        self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", self.position("TASK-002"), None)])
        self.assertEqual(other.read_text(), "x")
        self.assertFalse((self.ws.root / ".spec/extensions/bitz-sdd/TASK-001").exists())

    def test_directory_without_permission(self) -> None:
        self.ws.write(".spec/extensions/bitz-sdd/TASK-001/memo.txt", "x")
        self.commit()
        self.read_only(".spec/extensions/bitz-sdd/TASK-001")
        self.refused(["record", "verify", "TASK-001"], ".spec/extensions/bitz-sdd/TASK-001/observations")
        self.assertNotIn("verify", [call[0] for call in self.calls()])  # 実行する前に確かめる


class CommitTree(RecordCase):
    """作業ツリーと、対象のコミットの木（§3.2、§3.4 の6）。"""

    def test_nfc_and_nfd_spellings(self) -> None:
        composed, decomposed = (unicodedata.normalize(form, "tests/がぎ/ぱ.py") for form in ("NFC", "NFD"))
        self.ws.write(decomposed, "1\n")
        self.commit()
        for spelling in (composed, decomposed):
            with self.subTest(spelling=ascii(spelling)):
                self.core_returns("TASK-001", self.core_result(commands=[{"status": "passed", "tests": [spelling]}]))
                self.run_json(["record", "verify", "TASK-001"], 0)
                (self.ws.root / self.position()).unlink()

    def test_contains(self) -> None:
        tree = TreePaths(self.ws.root, self.head)
        for path, expected in (
            ("tests/試験.py", True),
            ("tests", True),
            ("tests/", True),
            ("tests/試験", False),
            ("test", False),
            ("tests/試験.py/a", False),
            ("a.log", False),
        ):
            with self.subTest(path=path):
                self.assertEqual(tree.contains(path), expected)

    def submodule(self) -> Path:
        """`ignore = all` を書いたサブモジュール `lib` を加えてコミットする。"""
        inner = self.ws.root / "lib"
        inner.mkdir()
        git = self.ws.git
        git("-C", "lib", "init", "-q")
        (inner / "x.py").write_text("1")
        git("-C", "lib", "add", "--", "x.py")
        git("-C", "lib", "commit", "-q", "--no-verify", "-m", "c")
        self.ws.write(".gitmodules", '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n')
        # 新しい Git（2.56.1 で確認）の `git add` は、`ignore = all` のサブモジュールを、`--force` がなければ黙って飛ばす
        git("add", "--force", "--", "lib", ".gitmodules")
        self.commit()
        return inner

    def test_changes_in_a_submodule_are_dirty(self) -> None:
        inner = self.submodule()
        git = self.ws.git
        git("config", "diff.ignoreSubmodules", "all")
        git("config", "status.showUntrackedFiles", "no")
        git("-C", "lib", "config", "status.showUntrackedFiles", "no")  # 利用者の設定と同じく、中で動く Git に効く
        # サブモジュールの中の試験は、対象のコミットの木にあるとする
        self.core_returns("TASK-001", self.core_result(commands=[{"status": "passed", "tests": ["lib/x.py"]}]))
        self.run_json(["record", "verify", "TASK-001"], 0)
        (self.ws.root / self.position()).unlink()
        for name, change, restore in (
            ("変更", lambda: (inner / "x.py").write_text("2"), lambda: (inner / "x.py").write_text("1")),
            ("未追跡のファイル", lambda: (inner / "new.py").write_text("1"), lambda: (inner / "new.py").unlink()),
        ):
            with self.subTest(name=name):
                change()
                result = self.run_json(["record", "verify", "TASK-001"], 3)
                self.assertEqual(codes(result), [("EXT-TREE-DIRTY", None, None)])
                self.assertIn("lib", result["diagnostics"][0]["message"])
                restore()
        (inner / "x.py").write_text("2")
        git("-C", "lib", "commit", "-qam", "c")  # サブモジュールのコミットだけを進めた
        self.assertEqual(codes(self.run_json(["record", "verify", "TASK-001"], 3)), [("EXT-TREE-DIRTY", None, None)])

    def test_changed_paths(self) -> None:
        self.ws.git("mv", "src/a.py", "src/b.py")  # 名前の変更は、元のパスが続く項目に出る
        self.ws.write("R 新しい.txt", "x")
        self.assertEqual(record_verify.changed_paths(self.ws.root), ["src/b.py", "R 新しい.txt"])

    def test_unreadable_directory_is_not_clean(self) -> None:
        directory = self.ws.root / "隠れた"
        directory.mkdir()
        directory.chmod(0)
        self.addCleanup(directory.chmod, 0o755)
        if os.access(directory, os.R_OK):
            self.skipTest("権限の検査が効かない利用者で実行している")
        self.assertEqual(codes(self.run_json(["record", "verify", "TASK-001"], 3)), [("EXT-GIT-UNAVAILABLE", None, None)])


class Sha256Repository(WriteCase):
    def test_commit_of_64_digits(self) -> None:
        self.ws.git("init", "-q", "--object-format=sha256")
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001"))
        self.ws.commit_all("c")
        self.assertEqual(len(self.ws.git("rev-parse", "HEAD").strip()), 64)
        before = self.files()
        result = self.run_json(["record", "verify", "TASK-001"], 3)
        self.assertEqual(codes(result), [("EXT-GIT-UNAVAILABLE", None, None)])
        self.assertEqual(self.files(), before)


class Timestamps(WriteCase):
    """`--at` を省いた日時（§4.2）。"""

    def in_zone(self, zone: str) -> None:
        patch = mock.patch.dict(os.environ, {"TZ": zone})
        patch.start()
        time.tzset()
        self.addCleanup(time.tzset)
        self.addCleanup(patch.stop)

    def test_zones(self) -> None:
        now = datetime(2026, 12, 13, 1, 2, 3, 999_999, tzinfo=UTC)
        for zone, expected in (
            ("UTC0", "2026-12-13T01:02:03+00:00"),
            ("XXX-9", "2026-12-13T10:02:03+09:00"),
            ("XXX3:30", "2026-12-12T21:32:03-03:30"),
            ("XXX-5:45", "2026-12-13T06:47:03+05:45"),
            ("XXX-9:18:59", "2026-12-13T01:02:03+00:00"),  # 秒の端数のある時差
            ("XXX4:56:02", "2026-12-13T01:02:03+00:00"),
        ):
            with self.subTest(zone=zone):
                self.in_zone(zone)
                self.assertEqual(journal_add.current_timestamp(now), expected)
                self.assertIsNotNone(timepoint.parse(SCHEMAS, expected))

    def test_command_uses_the_time_of_the_run(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001"))
        self.in_zone("XXX-9")
        before = int(time.time())
        result = self.run_json(ADD, 0)
        self.assertRegex(result["at"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+09:00$")
        moment = timepoint.parse(SCHEMAS, result["at"])
        assert moment is not None
        self.assertTrue(before <= moment <= time.time())
        self.assertIn(f"## {result['at']}\n", (self.ws.root / JOURNAL).read_text(encoding="utf-8"))


class JournalWriting(WriteCase):
    def setUp(self) -> None:
        super().setUp()
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001"))
        self.argv = [*ADD, "--at", AT]

    def after_reading(self, action: Callable[[], Any]) -> Any:
        """今の JOURNAL を読んだ直後に、action を行う。"""
        real = journal_add.read_existing

        def read(*arguments: Any) -> bytes:
            data = real(*arguments)
            action()
            return data

        return mock.patch.object(journal_add, "read_existing", read)

    def test_another_process_appended_after_the_read(self) -> None:
        file = self.ws.write(JOURNAL, EXISTING)

        def append() -> None:
            with file.open("a", encoding="utf-8") as stream:
                stream.write("他の記録\n")

        with self.after_reading(append):
            result = self.run_json(self.argv, 3)
        self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", JOURNAL, None)])
        self.assertEqual(file.read_text(encoding="utf-8"), EXISTING + "他の記録\n")

    def test_failure_in_the_middle_of_an_append(self) -> None:
        file = self.ws.write(JOURNAL, EXISTING)
        real = os.write
        for other in (b"", "別のプロセスの記録\n".encode("utf-8")):
            with self.subTest(other=bool(other)):
                file.write_text(EXISTING, encoding="utf-8")
                written: list[bytes] = []

                def fail(descriptor: int, data: bytes) -> int:
                    if not written:
                        written.append(data[:7])
                        return real(descriptor, data[:7])
                    if other:
                        with file.open("ab") as stream:
                            stream.write(other)
                    raise OSError(errno.ENOSPC, "No space left on device")

                with mock.patch.object(writer.os, "write", fail):
                    result = self.run_json(self.argv, 3)
                self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", JOURNAL, None)])
                # 別のプロセスも書いていれば、その分を消さないように、切り詰めない
                expected = EXISTING.encode("utf-8") + (written[0] + other if other else b"")
                self.assertEqual(file.read_bytes(), expected)

    def test_another_process_appended_to_the_new_file(self) -> None:
        """作ったばかりのファイルに別のプロセスが足しても、上書きせず、戻すときも消さない。"""
        file = self.ws.root / JOURNAL
        other = "別のプロセスの長い長い記録".encode("utf-8")
        real_fstat, real_write = os.fstat, os.write

        def append() -> None:
            with file.open("ab") as stream:
                stream.write(other)

        def before_size(descriptor: int) -> os.stat_result:
            append()
            return real_fstat(descriptor)

        def before_write(descriptor: int, data: bytes) -> int:
            append()
            return real_write(descriptor, data)

        def after_write(descriptor: int) -> None:
            append()
            raise OSError(errno.ENOSPC, "No space left on device")

        with mock.patch.object(writer.os, "fstat", before_size):
            self.run_json(self.argv, 3)
        self.assertEqual(file.read_bytes(), other)
        file.unlink()
        with mock.patch.object(writer.os, "write", before_write):
            self.run_json(self.argv, 0)
        self.assertTrue(file.read_bytes().startswith(other + b"# TASK-001"))
        file.unlink()
        with mock.patch.object(writer.os, "fsync", after_write):
            result = self.run_json(self.argv, 3)
        self.assertTrue(file.read_bytes().endswith(other))
        self.assertIn(f"書きかけを除けなかった。中身を確かめて直す: {JOURNAL}", result["diagnostics"][0]["message"])

    def test_file_replaced_by_another_process_is_not_restored(self) -> None:
        """書いた後にファイルを別のものへ替えられたら、戻すときに触らない。"""
        file = self.ws.root / JOURNAL
        for existing in (False, True):
            with self.subTest(existing=existing):
                if existing:
                    self.ws.write(JOURNAL, EXISTING)

                sizes: list[int] = []

                def replace(descriptor: int) -> None:
                    size = file.stat().st_size
                    sizes.append(size)
                    file.rename(self.ws.tmp / "moved")
                    file.write_bytes(b"x" * size)  # 大きさは同じにする
                    raise OSError(errno.EIO, "I/O error")

                with mock.patch.object(writer.os, "fsync", replace):
                    self.run_json(self.argv, 3)
                self.assertEqual(file.read_bytes(), b"x" * sizes[0])

    def test_signals_wait_until_the_write_ends(self) -> None:
        for number, expected in ((signal.SIGINT, KeyboardInterrupt), (signal.SIGTERM, SystemExit)):
            with self.subTest(signal=number):
                real = os.fsync

                def interrupted(descriptor: int) -> None:
                    os.kill(os.getpid(), number)
                    real(descriptor)

                previous = signal.signal(number, signal.default_int_handler if number == signal.SIGINT else lambda *_: sys.exit(1))
                try:
                    with mock.patch.object(writer.os, "fsync", interrupted), self.assertRaises(expected):
                        writer.write(self.ws.root, [writer.Target(("新しい", "a"), b"a"), writer.Target(("新しい", "b"), b"b")])
                finally:
                    signal.signal(number, previous)
                self.assertEqual((self.ws.root / "新しい/b").read_bytes(), b"b")  # すべて書き終えてから受け取る
                (self.ws.root / "新しい/a").unlink()
                (self.ws.root / "新しい/b").unlink()

    def test_failure_while_creating(self) -> None:
        with mock.patch.object(writer.os, "fsync", side_effect=OSError(errno.ENOSPC, "No space left on device")):
            self.refused(self.argv, JOURNAL)
        self.assertFalse((self.ws.root / ".spec/journal").exists())

    def test_places_replaced_by_links_after_the_check(self) -> None:
        """確かめた後に、途中の要素かファイルをシンボリックリンクに替えられても、その先へ書かない。"""
        outside = self.ws.tmp / "outside"
        outside.mkdir()
        (outside / "TASK-001.md").write_text(EXISTING, encoding="utf-8")
        directory, file = self.ws.root / ".spec/journal", self.ws.root / JOURNAL

        def link_directory() -> None:
            directory.rename(self.ws.tmp / "moved")
            directory.symlink_to(outside)

        def link_file() -> None:
            file.unlink()
            file.symlink_to(outside / "TASK-001.md")

        for name, path, action in (("ファイル", JOURNAL, link_file), ("ディレクトリ", ".spec/journal", link_directory)):
            with self.subTest(name=name):
                file.unlink(missing_ok=True)
                self.ws.write(JOURNAL, EXISTING)
                with self.after_reading(action):
                    result = self.run_json(self.argv, 3)
                self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", path, None)])
                self.assertEqual((outside / "TASK-001.md").read_text(encoding="utf-8"), EXISTING)

    def test_without_permission(self) -> None:
        if os.geteuid() == 0:
            self.skipTest("権限の検査が効かない利用者で実行している")
        self.ws.write(".spec/journal/README", "x")
        with self.subTest(name="作れないディレクトリ"):
            self.read_only(".spec/journal")
            self.refused(self.argv, JOURNAL)
        (self.ws.root / ".spec/journal").chmod(0o755)
        self.ws.write(JOURNAL, EXISTING)
        with self.subTest(name="書けないファイル"):
            self.read_only(JOURNAL)
            self.refused(self.argv, JOURNAL)
        with self.subTest(name="読めないファイル"):
            (self.ws.root / JOURNAL).chmod(0o200)
            result = self.run_json(self.argv, 3)
            self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", JOURNAL, None)])
        with self.subTest(name="調べられないディレクトリ"):
            (self.ws.root / ".spec/journal").chmod(0o000)
            try:
                result = self.run_json(self.argv, 3)
            finally:
                (self.ws.root / ".spec/journal").chmod(0o755)
            self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", JOURNAL, None)])

    def test_parent_that_cannot_be_written(self) -> None:
        self.read_only(".spec")
        self.refused(self.argv, ".spec/journal")

    def test_size_limit_after_the_append(self) -> None:
        self.ws.write(JOURNAL, EXISTING)
        self.run_json(self.argv, 0)
        added = (self.ws.root / JOURNAL).stat().st_size - len(EXISTING.encode("utf-8"))
        for excess in (0, 1):
            with self.subTest(excess=excess):
                length = MIB - added + excess - len(EXISTING.encode("utf-8"))
                self.ws.write(JOURNAL, EXISTING + "x" * (length - 1) + "\n")
                if excess:
                    self.refused(self.argv, JOURNAL)
                else:
                    self.run_json(self.argv, 0)
                    self.assertEqual((self.ws.root / JOURNAL).stat().st_size, MIB)

    def test_closed_task_when_the_base_cannot_be_read(self) -> None:
        """HEAD の参照が壊れていて基準版を読めなければ、今の TASK の状態で決める（§4.3）。"""
        self.ws.git("init", "-q")
        self.ws.commit_all("c")
        self.ws.write(".git/HEAD", "ref: refs/heads/壊れた\n")
        self.ws.write(".git/refs/heads/壊れた", "0" * 39 + "1\n")
        for status, closed in (("done", True), ("cancelled", True), ("open", False)):
            with self.subTest(status=status):
                self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001", status=status))
                if closed:
                    self.refused(self.argv, JOURNAL)
                    self.run_json(["journal", "add", "TASK-001", "--status", "訂正", "--did", "直す", "--at", AT], 0)
                    (self.ws.root / JOURNAL).unlink()
                else:
                    self.run_json(self.argv, 0)

    def test_earlier_record_is_written_with_a_warning(self) -> None:
        self.ws.write(JOURNAL, EXISTING)
        result = self.run_json([*ADD, "--at", "2026-11-30T10:00+09:00"], 0)
        self.assertEqual(result["status"], "passed_with_warnings")
        self.assertEqual(codes(result), [("JOURNAL-ORDER", JOURNAL, 7)])
        self.assertIn("2026-11-30", (self.ws.root / JOURNAL).read_text(encoding="utf-8"))

    def test_written_values_are_read_back(self) -> None:
        """書いた値の形（§4.2）。空行は空に、2行目以降は空白を2つ足す。"""
        for value, lines, written in (
            ("a\n \t\n  b", ["- 行ったこと: a", "", "    b"], "a\n\n    b"),
            ("```sh\nmake\n```\n続き", ["- 行ったこと:", "  ```sh", "  make", "  ```", "  続き"], "```sh\n  make\n  ```\n  続き"),
            ("```make test``` を実行した", ["- 行ったこと: ```make test``` を実行した"], "```make test``` を実行した"),
            ("~~~\n```", ["- 行ったこと: ~~~", "  ```"], "~~~\n  ```"),
        ):
            with self.subTest(value=value):
                self.assertEqual(journal_add.item_lines(SCHEMAS, "行ったこと", value), (lines, written))


class LintAfterWriting(WriteCase):
    """書いた文書に、lint が診断を出さない。"""

    def test_lint(self) -> None:
        self.ws.git("init", "-q")
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001"))
        self.ws.write(".spec/plans/MS-001.md", "---\nid: MS-001\ntitle: 目標\nstatus: planned\n---\n\n# MS-001 目標\n")
        self.ws.commit_all("c")
        self.run_json([*ADD, "--at", AT], 0)
        self.run_json(
            ["journal", "add", "TASK-001", "--status", "停止", "--did", "```sh\nmake\n```", "--reason", "分からない"]
            + ["--resume", "[自分](TASK-001.md)", "--at", AT],
            0,
        )
        self.run_json(["plan", "new", "--title", '題: "a" \\b # c', "--phase", "- 一", "--phase", "{二}", "--serves", "MS-001"], 0)
        self.run_json(["plan", "new", "--title", "[自分](PLAN-002.md)", "--single-phase"], 0)
        written = {JOURNAL, ".spec/plans/PLAN-001.md", ".spec/plans/PLAN-002.md"}
        self.assertLessEqual(written, self.files().keys())
        for _ in range(2):
            code, out, err = run_cli(["lint", "--format", "json"], self.ws.root, self.core)
            self.assertIn(code, (0, 1), err)
            found = [item for item in codes(json.loads(out)) if item[1] is None or item[1] in written]
            self.assertEqual(found, [])
            self.ws.commit_all("c")  # 書いたものを基準版にしても出ない

    def test_unlistable_plans_directory_is_an_execution_error(self) -> None:
        directory = self.ws.root / ".spec/plans"
        directory.mkdir()
        directory.chmod(0o300)
        self.addCleanup(directory.chmod, 0o755)
        if os.access(directory, os.R_OK):
            self.skipTest("権限の検査が効かない利用者で実行している")
        code, out, err = run_cli(["plan", "new", "--title", "題", "--single-phase", "--format", "json"], self.ws.root, self.core)
        self.assertEqual((code, out), (3, ""))
        self.assertIn("実行の誤り", err)


class Writer(WriteCase):
    def test_check_reports_the_first_element(self) -> None:
        root = self.ws.root
        (root / "dangling").symlink_to("none")
        (root / "file").write_text("x")
        (root / "dir").mkdir()
        os.mkfifo(root / "pipe")
        for position, append, path in (
            (("dangling", "a", "b"), False, "dangling"),
            (("file", "a"), False, "file"),
            (("file",), False, "file"),
            (("dir",), False, "dir"),
            (("dir",), True, "dir"),
            (("dangling",), True, "dangling"),
            (("pipe",), True, "pipe"),
            (("dir", "x" * 300, "a"), False, "dir/" + "x" * 300),
        ):
            with self.subTest(position=position, append=append):
                with self.assertRaises(WriteRefused) as caught:
                    writer.check(root, position, append=append)
                self.assertEqual(caught.exception.path, path)
        writer.check(root, ("dir", "new", "file"))
        writer.check(root, ("file",), append=True)

    def test_directories_of_others_are_kept(self) -> None:
        """自分が作ったディレクトリでも、別のプロセスが中に何かを作っていれば消さない。"""
        root = self.ws.root

        def interfere(_: int) -> None:
            (root / "a" / "other").write_text("x")
            raise OSError(errno.EIO, "I/O error")

        with mock.patch.object(writer.os, "fsync", interfere), self.assertRaises(WriteRefused):
            writer.write(root, [Target(("a", "b", "c"), b"x")])
        self.assertEqual(sorted(str(path.relative_to(root)) for path in (root / "a").rglob("*")), ["a/other"])

    def test_descriptors_are_closed(self) -> None:
        if not Path("/dev/fd").is_dir():
            self.skipTest("/dev/fd がない")
        before = len(os.listdir("/dev/fd"))
        writer.write(self.ws.root, [Target(("a", str(number), "f"), b"x") for number in range(5)])
        with self.assertRaises(WriteRefused):
            writer.write(self.ws.root, [Target(("b", "f"), b"x"), Target(("a", "1", "f"), b"x")])
        with self.assertRaises(WriteRefused):
            writer.check(self.ws.root, ("a", "1", "f", "g"))
        self.assertEqual(len(os.listdir("/dev/fd")), before)


if __name__ == "__main__":
    unittest.main()
