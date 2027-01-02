"""bitz-sdd の受入れの fixture の道具の試験（plugins/bitz-sdd/spec/03_fixtureの形式.md §7）。

わざと壊した入力を渡し、実行（run_fixtures.py）、監査（validate_fixtures.py）、独立の計算（plan_reference.py）が、誤りを見逃さないことを確かめる。
`bitz_sdd` を import せず、実際の CLI も起動しない。実行の試験では、決めた結果を返す偽の CLI を使う。
"""

from __future__ import annotations

import contextlib
import copy
import io
import json
import shlex
import sys
import tempfile
import types
import unittest
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from unittest import mock

_HERE = Path(__file__).resolve().parent
for _entry in (str(_HERE.parent), str(_HERE.parents[1] / "core")):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

import plan_reference
import run_fixtures
import validate_fixtures
from conformance import harness

FIXTURE_ID = "TOOL-TEST-001"
TEST_TOOL_VERSION = "0.22.3"
ERROR = {"code": "NOTE-SCHEMA", "severity": "error", "path": ".spec/notes/NOTE-001.md", "line": None}
WARNING = {"code": "NOTE-SIZE", "severity": "warning", "path": ".spec/notes/NOTE-002.md", "line": None}
RESULT = {
    "schemaVersion": "1.0",
    "tool": "bitz-sdd",
    "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER,
    "operation": "lint",
    "status": "failed",
    "diagnostics": [ERROR, WARNING],
}
MANIFEST = {
    "schemaVersion": "1.0",
    "id": FIXTURE_ID,
    "description": "道具の試験のための fixture",
    "covers": ["NOTE-SCHEMA"],
    "git": True,
    "args": ["lint", "--format", "json"],
    "steps": [
        {"overlay": "base", "symlinks": [{"path": "link", "target": "kept.txt"}], "commitDate": "2026-01-01T00:00:00+00:00"},
        {"overlay": "work"},
    ],
}
EXPECTED = {"exitCode": 1, "stdout": "json", "result": RESULT}
FILES = {"base/.spec/bitz.yaml": 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n', "base/kept.txt": "a\n", "work/untracked.txt": "b\n"}
# 書くコマンドの fixture。JOURNAL へ追記し、verify の記録を作る。
JOURNAL = ".spec/journal/TASK-001.md"
JOURNAL_FILES = {"base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"], f"base/{JOURNAL}": "前\n"}
JOURNAL_RESULT = {
    "schemaVersion": "1.0",
    "tool": "bitz-sdd",
    "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER,
    "operation": "journal-add",
    "status": "passed",
    "written": [{"path": JOURNAL, "change": "appended"}],
    "task": "TASK-001",
    "at": "2026-12-13T10:00Z",
    "diagnostics": [],
}
JOURNAL_EXPECTED = {"exitCode": 0, "stdout": "json", "result": JOURNAL_RESULT, "files": [{"path": JOURNAL, "change": "modified", "text": "前\n\n後\n"}]}
JOURNAL_MANIFEST = {
    **MANIFEST,
    "covers": [],
    "args": ["journal", "add", "TASK-001", "--status", "進行中", "--did", "後", "--at", "2026-12-13T10:00Z", "--format", "json"],
    "steps": [{"overlay": "base", "commitDate": "2026-01-01T00:00:00+00:00"}],
}
RECORD_PATH = ".spec/extensions/bitz-sdd/TASK-001/observations/verify-{{commit:1}}.json"
RECORD_RESULT = {
    **{key: JOURNAL_RESULT[key] for key in ("schemaVersion", "tool", "toolVersion", "status", "diagnostics")},
    "operation": "record-verify",
    "written": [{"path": RECORD_PATH, "change": "created"}],
    "commit": "{{commit:1}}",
    "records": [{"task": "TASK-001", "path": RECORD_PATH, "status": "passed", "exitCode": 0, "inChanges": False}],
}
RECORD_WANTED = {
    "status": "passed",
    "exitCode": 0,
    "subjectCommit": "{{commit:1}}",
    "argv": ["bitz", "verify", "TASK-001", "--format", "json"],
    "rawResult": {"status": "passed", "commands": [{"status": "passed"}]},
}
RECORD_EXPECTED = {"exitCode": 0, "stdout": "json", "result": RECORD_RESULT, "files": [{"path": RECORD_PATH, "change": "created", "record": RECORD_WANTED}]}
RECORD_MANIFEST = {**JOURNAL_MANIFEST, "args": ["record", "verify", "TASK-001", "--format", "json"]}
# 正しい記録（09_write_commands §3.5）。所要時間など、期待値に書かない値も持つ。
RECORD = {
    "operation": "verify",
    "status": "passed",
    "exitCode": 0,
    "source": "stdout",
    "sha256": "0" * 64,
    "subjectCommit": "{{commit:1}}",
    "role": "current_gate",
    "roleReason": "bitz-sdd record verify が subjectCommit の作業ツリーで実行した結果",
    "argv": ["bitz", "verify", "TASK-001", "--format", "json"],
    "cwd": ".",
    "rawResult": {"operation": "verify", "status": "passed", "commands": [{"status": "passed", "durationMs": 12, "stdoutExcerpt": "通過"}]},
    "stderr": "",
}
# 段階の通過を記録する fixture。段1で PLAN を draft で置き、段2で active にし、段2のコミットで P1 の通過を記録する。
PLAN = ".spec/plans/PLAN-001.md"
PLAN_TEXT = "---\nid: PLAN-001\ntitle: 計画\nstatus: active\nphases:\n  - id: P1\n    title: 段階\n    exit:\n      - check: clean\n      - manual: 見る\n"
PASSED_TEXT = """\
    passed:
      commit: "{{commit:2}}"
      at: "2026-02-01"
      by: "hide"
      manual:
        - condition: "見る"
          result: "見た"
"""
PLAN_END = "---\n\n# PLAN-001 計画\n"
PASS_FILES = {
    "base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
    f"base/{PLAN}": (PLAN_TEXT + PLAN_END).replace("active", "draft"),
    f"work/{PLAN}": PLAN_TEXT + PLAN_END,
}
PASS_MANIFEST = {
    **MANIFEST,
    "covers": [],
    "args": ["plan", "pass", "PLAN-001", "P1", "--by", "hide", "--commit", "{{commit:2}}", "--confirm", "1=見た", "--at", "2026-02-01", "--format", "json"],
    "steps": [{"overlay": name, "commitDate": f"2026-01-0{day}T00:00:00+00:00"} for day, name in enumerate(("base", "work"), start=1)],
}
PASS_RESULT = {
    **{key: JOURNAL_RESULT[key] for key in ("schemaVersion", "tool", "toolVersion", "status", "diagnostics")},
    "operation": "plan-pass",
    "written": [{"path": PLAN, "change": "modified"}],
    "commit": "{{commit:2}}",
    "plan": {"id": "PLAN-001", "path": PLAN, "status": "active"},
    "phase": {
        "id": "P1",
        "title": "段階",
        "tasks": [],
        # 記録したので、manual の条件は書いた通過の記録で評価し直して passed（10 §7）
        "conditions": [{"kind": "check", "blocking": True, "result": "passed"}, {"kind": "manual", "blocking": True, "result": "passed"}],
    },
    "ready": True,
    "since": {"commit": "{{commit:2}}", "reason": "activated"},
    "exitHistory": [{"commit": "{{commit:2}}", "exit": [{"check": "clean"}, {"manual": "見る"}]}],
    "reviewConditions": [],
    "confirmations": [
        {"number": 1, "kind": "manual", "condition": "見る", "task": None, "decision": None, "paths": [], "causes": [], "risk": None, "result": "見た"},
    ],
    "changeCommands": [],
}
PASS_EXPECTED = {"exitCode": 0, "stdout": "json", "result": PASS_RESULT, "files": [{"path": PLAN, "change": "modified", "text": PLAN_TEXT + PASSED_TEXT + PLAN_END}]}
MISSING = {"code": "EXT-CONFIRM-MISSING", "severity": "error", "path": PLAN, "line": None}
INVALID = {**MISSING, "code": "EXT-CONFIRM-INVALID"}
# 1つ目の引数のファイルに書いた操作を行い、決めた標準出力、標準エラー出力、終了コードを返す。
FAKE_CLI = """\
import json, os, subprocess, sys
from pathlib import Path
plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if sys.argv[2:] == ["--version"]:
    sys.stdout.write(plan.get("version_stdout", "bitz-sdd 0.22.3\\n"))
    sys.stderr.write(plan.get("version_stderr", ""))
    sys.exit(plan.get("version_exit", 0))
exec(plan["action"])
sys.stdout.write(plan["stdout"])
sys.stderr.write(plan["stderr"])
sys.exit(plan["exit"])
"""


def changed(value: Any, *path: Any, to: Any) -> Any:
    """入れ子の値の1か所だけを変えた写し。to が ... なら、そのキーを消す。"""
    value = copy.deepcopy(value)
    target = value
    for key in path[:-1]:
        target = target[key]
    if to is ...:
        del target[path[-1]]
    else:
        target[path[-1]] = copy.deepcopy(to)
    return value


# 記録しなかった plan pass の結果の元。manual の条件は unknown のまま（10 §4）
UNRECORDED_RESULT = changed({**PASS_RESULT, "written": []}, "phase", "conditions", 1, "result", to="unknown")


def with_messages(result: dict) -> dict:
    """CLI が返す形（診断に message がある）にする。"""
    return {**result, "diagnostics": [{**diagnostic, "message": "文言"} for diagnostic in result["diagnostics"]]}


def with_reasons(result: dict) -> dict:
    """plan pass の結果を、CLI が返す形（診断に message、条件に reasons がある）にする。"""
    result = with_messages(copy.deepcopy(result))
    for condition in result["phase"]["conditions"]:
        condition["reasons"] = ["文言"]
    return result


def write_fixture(parent: Path, manifest: Any = MANIFEST, expected: Any = EXPECTED, files: dict[str, str] = FILES, *, name: str = FIXTURE_ID) -> Path:
    directory = parent / name
    for relative, content in {**files, "manifest.json": json.dumps(manifest), "expected.json": json.dumps(expected)}.items():
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return directory


class TemporaryDirectoryCase(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-sdd-tools-")
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)

    def call_main(self, main: Callable[[list[str]], int], *argv: str) -> tuple[int, list[str]]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(list(argv))
        return code, out.getvalue().splitlines()


class RunTest(TemporaryDirectoryCase):
    """run_fixtures.py（03 §3、§4）。"""

    def cli(
        self,
        *,
        result: Any = RESULT,
        stdout: str | None = None,
        stderr: str = "",
        exit_code: int = 1,
        action: str = "",
        version_stdout: str = f"bitz-sdd {TEST_TOOL_VERSION}\n",
        version_stderr: str = "",
        version_exit: int = 0,
    ) -> str:
        """偽の CLI の argv。result（message と実版番号を補う）か stdout を返し、action を実行する。"""
        directory = Path(tempfile.mkdtemp(dir=self.tmp))
        if stdout is None:
            actual_result = with_messages(result)
            if actual_result.get("toolVersion") == validate_fixtures.TOOL_VERSION_PLACEHOLDER:
                actual_result = {**actual_result, "toolVersion": TEST_TOOL_VERSION}
            text = json.dumps(actual_result)
        else:
            text = stdout
        (directory / "cli.py").write_text(FAKE_CLI, encoding="utf-8")
        (directory / "plan.json").write_text(
            json.dumps(
                {
                    "action": action,
                    "stdout": text,
                    "stderr": stderr,
                    "exit": exit_code,
                    "version_stdout": version_stdout,
                    "version_stderr": version_stderr,
                    "version_exit": version_exit,
                }
            ),
            encoding="utf-8",
        )
        return shlex.join([sys.executable, str(directory / "cli.py"), str(directory / "plan.json")])

    def run_one(self, directory: Path, cli: str) -> list[str]:
        return run_fixtures.run_one(directory, cli, "no-core")[1]

    def assert_detected(self, directory: Path, cli: str, wanted: str) -> None:
        problems = self.run_one(directory, cli)
        self.assertEqual(1, len(problems), problems)
        self.assertIn(wanted, problems[0])

    def test_correct_results_match(self) -> None:
        self.assertEqual([], self.run_one(write_fixture(self.tmp), self.cli()))
        empty = write_fixture(self.tmp / "empty", expected={"exitCode": 4, "stdout": "empty", "stderr": "nonempty"})
        self.assertEqual([], self.run_one(empty, self.cli(stdout="", stderr="理由\n", exit_code=4)))
        text = write_fixture(self.tmp / "text", expected={"exitCode": 0, "stdout": "text"})
        self.assertEqual([], self.run_one(text, self.cli(stdout="読む形\n", exit_code=0)))
        outside = write_fixture(self.tmp / "outside", manifest={**MANIFEST, "git": False, "steps": [{"overlay": "base"}]})
        self.assertEqual([], self.run_one(outside, self.cli()))

    def test_wrong_json_results(self) -> None:
        directory = write_fixture(self.tmp)
        mismatch = "結果が一致しない"
        cases = {
            "終了コード": (self.cli(exit_code=0), "終了コード: 期待 1、実際 0"),
            "状態": (self.cli(result=changed(RESULT, "status", to="passed")), mismatch),
            "診断の不足": (self.cli(result=changed(RESULT, "diagnostics", to=[ERROR])), mismatch),
            "診断の過剰": (self.cli(result=changed(RESULT, "diagnostics", to=[ERROR, WARNING, {**WARNING, "path": ".spec/notes/NOTE-003.md"}])), mismatch),
            "診断の重複": (self.cli(result=changed(RESULT, "diagnostics", to=[ERROR, ERROR, WARNING])), mismatch),
            "診断の順": (self.cli(result=changed(RESULT, "diagnostics", to=[WARNING, ERROR])), mismatch),
            "診断の行": (self.cli(result=changed(RESULT, "diagnostics", 0, "line", to=3)), mismatch),
            # message は比べないので、欠けていることはスキーマだけが見つける
            "スキーマの違反": (
                self.cli(stdout=json.dumps(changed({**with_messages(RESULT), "toolVersion": TEST_TOOL_VERSION}, "diagnostics", 0, "message", to=...))),
                "スキーマに合わない",
            ),
            "JSON でない": (self.cli(stdout="文"), "標準出力を JSON として読めない"),
            "空の標準出力": (self.cli(stdout=""), "標準出力を JSON として読めない"),
        }
        for name, (cli, wanted) in cases.items():
            with self.subTest(name):
                self.assert_detected(directory, cli, wanted)

    def test_wrong_text_and_empty_results(self) -> None:
        empty = write_fixture(self.tmp / "empty", expected={"exitCode": 4, "stdout": "empty", "stderr": "nonempty"})
        text = write_fixture(self.tmp / "text", expected={"exitCode": 0, "stdout": "text"})
        self.assert_detected(empty, self.cli(stdout="", exit_code=4), "標準エラー出力が空である")
        self.assertIn("標準出力が空でない", self.run_one(empty, self.cli(stdout="{}", stderr="理由\n", exit_code=4))[0])
        self.assert_detected(text, self.cli(stdout="\n", exit_code=0), "標準出力が空である")

    def test_plan_reasons_are_not_compared_but_results_are(self) -> None:
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / "PLAN-STATUS-VERIFY-001")
        actual = with_messages(copy.deepcopy(expected["result"]))
        actual["toolVersion"] = TEST_TOOL_VERSION
        conditions = [condition for phase in actual["phases"] for condition in phase["conditions"]]
        for condition in conditions:
            condition["reasons"] = ["文言"]
        self.assertEqual([], run_fixtures.compare(expected, 0, json.dumps(actual).encode(), b"", tool_version=TEST_TOOL_VERSION))
        conditions[0]["result"] = "stale" if conditions[0]["result"] != "stale" else "failed"
        self.assertIn("結果が一致しない", "\n".join(run_fixtures.compare(expected, 0, json.dumps(actual).encode(), b"", tool_version=TEST_TOOL_VERSION)))

    def test_writes_are_detected(self) -> None:
        directory = write_fixture(self.tmp)
        work, index, home = "作業ツリー", "Git の状態かインデックス", "HOME"
        cases = {
            "追跡したファイルの変更": ('Path("kept.txt").write_text("c\\n")', [index, work]),
            "ファイルの作成": ('Path("new.txt").write_text("c\\n")', [index, work]),
            "未追跡のファイルの変更": ('Path("untracked.txt").write_text("c\\n")', [work]),
            "ディレクトリの作成": ('Path("empty").mkdir()', [work]),
            "ファイルの削除": ('Path("untracked.txt").unlink()', [index, work]),
            "実行の権限の変更": ('Path("untracked.txt").chmod(0o755)', [work]),
            "リンクの先の変更": ('Path("link").unlink(); os.symlink("untracked.txt", "link")', [index, work]),
            "インデックスの変更": ('subprocess.run(["git", "add", "--", "untracked.txt"], check=True)', [index]),
            "HOME のファイルの作成": ('Path(os.environ["HOME"], "cache").write_text("c")', [home]),
        }
        for name, (action, wanted) in cases.items():
            with self.subTest(name):
                problems = self.run_one(directory, self.cli(action=action))
                self.assertEqual(len(wanted), len(problems), problems)
                for place in wanted:
                    self.assertTrue(any(problem.startswith(f"CLI が{place}を書き換えた") for problem in problems), problems)
        outside = write_fixture(self.tmp / "outside", manifest={**MANIFEST, "git": False, "steps": [{"overlay": "base"}]})
        self.assert_detected(outside, self.cli(action='Path("new.txt").write_text("c")'), "CLI が作業ツリーを書き換えた")

    def write_action(self, writes: dict[str, str], more: str = "") -> str:
        """ファイルを書く操作。中身とパスの {{commit:1}} は、実行の時点の HEAD に置き換える。"""
        return f"""
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
for path, content in {writes!r}.items():
    path = Path(path.replace("{{{{commit:1}}}}", commit))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.replace("{{{{commit:1}}}}", commit).encode("utf-8"))
plan["stdout"] = plan["stdout"].replace("{{{{commit:1}}}}", commit)
{more}
"""

    def test_symlink_replaces_an_emptied_directory(self) -> None:
        """前の段で空にしたディレクトリはリンクに替え、空でないディレクトリは消さずに失敗する。"""
        steps = [{"overlay": "base"}, {"delete": ["docs/a.md"]}, {"symlinks": [{"path": "docs", "target": "website"}]}]
        files = {**FILES, "base/docs/a.md": "a\n"}
        for name, more in (("empty", {}), ("not-empty", {"base/docs/b.md": "b\n"})):
            (tmp := self.tmp / name).mkdir()
            directory = write_fixture(tmp / "fixture", files=files | more)
            with self.subTest(name):
                if more:
                    with self.assertRaises(OSError):
                        run_fixtures.prepare(directory, {**MANIFEST, "steps": steps}, tmp)
                    self.assertEqual("b\n", (tmp / "work/docs/b.md").read_text(encoding="utf-8"))
                else:
                    self.assertEqual("website", (run_fixtures.prepare(directory, {**MANIFEST, "steps": steps}, tmp) / "docs").readlink().as_posix())

    def test_delete_removes_an_emptied_directory(self) -> None:
        """delete は並びの順に消し、空になったディレクトリも消す。空でないディレクトリは消さずに失敗する（03 §2）。"""
        files = {**FILES, "base/docs/a.md": "a\n"}
        for name, more, paths in (
            ("empty", {}, ["docs/a.md", "docs"]),
            ("not-empty", {"base/docs/b.md": "b\n"}, ["docs/a.md", "docs"]),
            ("wrong-order", {}, ["docs", "docs/a.md"]),
        ):
            (tmp := self.tmp / name).mkdir()
            steps = [{"overlay": "base", "commitDate": "2026-01-01T00:00:00+00:00"}, {"delete": paths, "commitDate": "2026-01-02T00:00:00+00:00"}]
            directory = write_fixture(tmp / "fixture", files=files | more)
            with self.subTest(name):
                if name == "empty":
                    work = run_fixtures.prepare(directory, {**MANIFEST, "steps": steps}, tmp)
                    self.assertFalse((work / "docs").exists())
                    self.assertEqual(b"", run_fixtures.git(work, "ls-files", "--", "docs"))
                else:
                    with self.assertRaises(OSError):
                        run_fixtures.prepare(directory, {**MANIFEST, "steps": steps}, tmp)
                    kept = "b.md" if more else "a.md"
                    self.assertTrue((tmp / "work/docs" / kept).is_file())

    def test_delete_does_not_follow_a_symlink_to_a_directory(self) -> None:
        """ディレクトリを指すシンボリックリンクは、リンクだけを消す。"""
        steps = [{"overlay": "base", "symlinks": [{"path": "link", "target": "docs"}]}, {"delete": ["link"]}]
        directory = write_fixture(self.tmp / "fixture", files={**FILES, "base/docs/a.md": "a\n"})
        work = run_fixtures.prepare(directory, {**MANIFEST, "steps": steps}, self.tmp)
        self.assertFalse((work / "link").is_symlink())
        self.assertTrue((work / "docs/a.md").is_file())

    def test_delete_removes_a_submodule_entry(self) -> None:
        """.git のリンクとディレクトリを消してコミットか stage すると、モード 160000 の項目がインデックスから消え、前のコミットには残る。"""
        store = {"base/store/HEAD": "1" * 40 + "\n", "base/store/objects/keep": "k\n", "base/store/refs/keep": "k\n"}
        directory = write_fixture(self.tmp / "fixture", files={**FILES, **store})
        for name, end in (("commit", {"commitDate": "2026-01-02T00:00:00+00:00"}), ("stage", {"stage": True})):
            (tmp := self.tmp / name).mkdir()
            steps = [
                {"overlay": "base", "symlinks": [{"path": "sub/.git", "target": "../store"}], "commitDate": "2026-01-01T00:00:00+00:00"},
                {"delete": ["sub/.git", "sub"], **end},
            ]
            commits: dict[int, str] = {}
            with self.subTest(name):
                work = run_fixtures.prepare(directory, {**MANIFEST, "steps": steps}, tmp, commits)
                self.assertTrue(run_fixtures.git(work, "ls-tree", commits[1], "sub").startswith(b"160000 commit "))
                self.assertEqual(b"", run_fixtures.git(work, "ls-files", "--stage", "--", "sub"))
                self.assertFalse((work / "sub").exists())

    def test_expected_writes(self) -> None:
        """files のとおりの変更だけを認める（03 §3 の6、§4.1）。"""
        directory = write_fixture(self.tmp, JOURNAL_MANIFEST, JOURNAL_EXPECTED, JOURNAL_FILES)
        right = "前\n\n後\n"

        def cli(writes: dict[str, str], more: str = "") -> str:
            return self.cli(result=JOURNAL_RESULT, exit_code=0, action=self.write_action(writes, more))

        self.assertEqual([], self.run_one(directory, cli({JOURNAL: right})))
        work, index = "CLI が作業ツリーを書き換えた", "CLI がGit の状態かインデックスを書き換えた"
        cases = {
            "書かない": (cli({}), ["が変わっていない"]),
            "1バイトの違い": (cli({JOURNAL: "前\n\n後 \n"}), ["の中身が違う"]),
            "末尾の改行の欠け": (cli({JOURNAL: "前\n\n後"}), ["の中身が違う"]),
            "CRLF": (cli({JOURNAL: "前\n\n後\r\n"}), ["の中身が違う"]),
            "BOM": (cli({JOURNAL: "\ufeff" + right}), ["の中身が違う"]),
            "余分なファイル": (cli({JOURNAL: right, ".spec/journal/TASK-002.md": "x"}), [index, work]),
            "余分なディレクトリ": (cli({JOURNAL: right}, 'Path(".spec/plans").mkdir()'), [work]),
            "ファイルを消した": (cli({}, f'Path("{JOURNAL}").unlink()'), ["がない", index]),
            "ステージした": (cli({JOURNAL: right}, f'subprocess.run(["git", "add", "--", "{JOURNAL}"], check=True)'), [index]),
            "コミットした": (
                cli({JOURNAL: right}, f'subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid", "commit", "-qm", "x", "{JOURNAL}"], check=True)'),
                [index],
            ),
            "実行の権限を付けた": (cli({JOURNAL: right}, f'Path("{JOURNAL}").chmod(0o755)'), ["通常のファイルでない"]),
            "リンクに替えた": (cli({"other": right}, f'Path("{JOURNAL}").unlink(); os.symlink("../../other", "{JOURNAL}")'), ["通常のファイルでない", index, work]),
        }
        for name, (argv, wanted) in cases.items():
            with self.subTest(name):
                problems = self.run_one(directory, argv)
                self.assertEqual(len(wanted), len(problems), problems)
                for problem, text in zip(problems, wanted, strict=True):
                    self.assertIn(text, problem)
        with self.subTest("modified を created と取り違えた期待値"):
            wrong = write_fixture(self.tmp / "created", JOURNAL_MANIFEST, changed(JOURNAL_EXPECTED, "files", 0, "change", to="created"), JOURNAL_FILES)
            self.assert_detected(wrong, cli({JOURNAL: right}), "の変更が created でない")
        with self.subTest("created を modified と取り違えた期待値"):
            files = {"base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"]}
            created = write_fixture(self.tmp / "new", JOURNAL_MANIFEST, changed(JOURNAL_EXPECTED, "files", 0, "change", to="created"), files)
            self.assertEqual([], self.run_one(created, cli({JOURNAL: right})))
            wrong = write_fixture(self.tmp / "modified", JOURNAL_MANIFEST, JOURNAL_EXPECTED, files)
            self.assert_detected(wrong, cli({JOURNAL: right}), "の変更が modified でない")
        with self.subTest("files を書かなければ、書いたことを検出する"):
            without = write_fixture(self.tmp / "without", JOURNAL_MANIFEST, changed(JOURNAL_EXPECTED, "files", to=...), JOURNAL_FILES)
            self.assertEqual(2, len(self.run_one(without, cli({JOURNAL: right}))))

    def test_plan_pass(self) -> None:
        """args の {{commit:N}} の置き換え（03 §2）と、plan-pass の結果の比べ方（同 §4）。"""
        directory = write_fixture(self.tmp, PASS_MANIFEST, PASS_EXPECTED, PASS_FILES)
        commit = 'subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()'

        def cli(result: dict = PASS_RESULT, *, reasons: bool = True, exit_code: int = 0) -> str:
            body = with_reasons(result) if reasons else with_messages(result)
            if body.get("toolVersion") == validate_fixtures.TOOL_VERSION_PLACEHOLDER:
                body["toolVersion"] = TEST_TOOL_VERSION
            action = f"""
commit = {commit}
path = Path({PLAN!r})
path.write_bytes({PASS_EXPECTED["files"][0]["text"]!r}.replace("{{{{commit:2}}}}", commit).encode("utf-8"))
plan["stdout"] = plan["stdout"].replace("{{{{commit:2}}}}", commit)
# 渡された引数が、置き換えたものでなければ、読めない結果を返す
if sys.argv[2:] != [arg.replace("{{{{commit:2}}}}", commit) for arg in {PASS_MANIFEST["args"]!r}]:
    plan["stdout"] = "引数が違う"
"""
            return self.cli(stdout=json.dumps(body), exit_code=exit_code, action=action)

        self.assertEqual([], self.run_one(directory, cli()))
        mismatch = "結果が一致しない"
        self.assert_detected(directory, cli(changed(PASS_RESULT, "phase", "conditions", 0, "result", to="failed")), mismatch)
        self.assert_detected(directory, cli(changed(PASS_RESULT, "confirmations", 0, "result", to="読んだ")), mismatch)
        self.assert_detected(directory, cli(changed(PASS_RESULT, "since", "reason", to="previous-phase")), mismatch)
        with self.subTest("比べない reasons の欠けは、スキーマだけが見つける"):
            problems = self.run_one(directory, cli(reasons=False))
            self.assertTrue(problems and all("スキーマに合わない" in problem for problem in problems), problems)
        with self.subTest("コミットのない段を指す args"):
            broken = write_fixture(self.tmp / "broken", changed(PASS_MANIFEST, "args", 7, to="{{commit:3}}"), PASS_EXPECTED, PASS_FILES)
            self.assert_detected(broken, cli(), "{{commit:3}} の段のコミットがない")

    def test_status_of_expected_writes(self) -> None:
        """インデックスと作業ツリーの前の状態によらず、期待する変更だけを説明できるとする（03 §3 の6）。"""

        def state(status: str, index: str = "x") -> dict:
            return {"status": status, "index": index}

        paths = {"a", "日 本"}
        quoted = '"\\346\\227\\245 \\346\\234\\254"'
        for before, after, wanted in [
            ("", "?? a\n", True),
            ("", " M a\n", True),
            ("M  a\n", "MM a\n", True),
            ("?? a\n", "?? a\n", True),
            (" D a\n", "", True),
            ("", f"?? {quoted}\n", True),
            ("", "?? b\n", False),
            ("", " D a\n", False),
            ("", "M  a\n", False),
            ("M  a\n", " M a\n", False),
            (" M b\n", "", False),
        ]:
            with self.subTest(before=before, after=after):
                self.assertEqual(wanted, run_fixtures.explained_status(state(before), state(after), paths))
        self.assertFalse(run_fixtures.explained_status(state(""), state("", "y"), paths))

    def test_verify_records(self) -> None:
        """record の比べ方（03 §4.1 の record の1〜3）。"""
        directory = write_fixture(self.tmp, RECORD_MANIFEST, RECORD_EXPECTED, JOURNAL_FILES)

        def text(record: Any) -> str:
            return json.dumps(record, ensure_ascii=False, indent=2) + "\n"

        def cli(content: str) -> str:
            return self.cli(result=RECORD_RESULT, exit_code=0, action=self.write_action({RECORD_PATH: content}))

        self.assertEqual([], self.run_one(directory, cli(text(RECORD))))
        reordered = {key: RECORD[key] for key in sorted(RECORD)}
        command = RECORD["rawResult"]["commands"][0]
        cases = {
            "書いたキーの値": (text(changed(RECORD, "argv", 2, to="TASK-002")), "記録.argv[2]: 期待"),
            "終了コードの型": (text(changed(RECORD, "exitCode", to=False)), "記録.exitCode: 期待"),
            "書かなくても比べる source": (text(changed(RECORD, "source", to="verify.json")), "記録.source: 期待"),
            "書かなくても比べる roleReason": (text(changed(RECORD, "roleReason", to="今の検証")), "記録.roleReason: 期待"),
            "書かなくても比べる cwd": (text(changed(RECORD, "cwd", to="/work")), "記録.cwd: 期待"),
            "rawResult の入れ子の値": (text(changed(RECORD, "rawResult", "commands", 0, "status", to="failed")), "記録.rawResult.commands[0].status: 期待"),
            "rawResult の入れ子のキーの欠け": (text(changed(RECORD, "rawResult", "commands", 0, "status", to=...)), "記録.rawResult.commands[0].status がない"),
            "rawResult の配列の件数": (text(changed(RECORD, "rawResult", "commands", to=[command, command])), "記録.rawResult.commands: 期待"),
            "キーの順": (text(reordered), "キーの順が違う"),
            "スキーマ": (text(changed(RECORD, "sha256", to="0")), "スキーマに合わない"),
            "字下げ": (json.dumps(RECORD, ensure_ascii=False, indent=4) + "\n", "整形が違う"),
            "ASCII への置き換え": (json.dumps(RECORD, indent=2) + "\n", "整形が違う"),
            "末尾の改行の欠け": (text(RECORD)[:-1], "整形が違う"),
            "末尾の改行が2つ": (text(RECORD) + "\n", "整形が違う"),
            "キーの重複": (text(RECORD).replace('  "cwd": ".",\n', '  "cwd": ".",\n  "cwd": ".",\n'), "整形が違う"),
            "BOM": ("\ufeff" + text(RECORD), "JSON として読めない"),
            "オブジェクトでない": ("[]\n", "オブジェクトでない"),
        }
        for name, (content, wanted) in cases.items():
            with self.subTest(name):
                problems = self.run_one(directory, cli(content))
                self.assertIn(wanted, "\n".join(problems))
                self.assertTrue(all(problem.startswith("files の .spec/extensions/") for problem in problems), problems)
                self.assertEqual(2 if name == "終了コードの型" else 1, len(problems), problems)

    def test_write_results_match_their_schema(self) -> None:
        for operation, result in (("journal-add", JOURNAL_RESULT), ("record-verify", RECORD_RESULT)):
            result = json.loads(json.dumps(result).replace("{{commit:1}}", "0" * 40))
            actual = {**result, "toolVersion": TEST_TOOL_VERSION}
            expected = {"exitCode": 0, "stdout": "json", "result": result}
            self.assertEqual([], run_fixtures.compare(expected, 0, json.dumps(actual).encode(), b"", tool_version=TEST_TOOL_VERSION))
            broken = changed(actual, "written", 0, "change", to="modified")
            problems = run_fixtures.compare({**expected, "result": broken}, 0, json.dumps(broken).encode(), b"", tool_version=TEST_TOOL_VERSION)
            self.assertTrue(problems and all("スキーマに合わない" in problem for problem in problems), (operation, problems))

    def test_failed_start_is_a_mismatch(self) -> None:
        self.assert_detected(write_fixture(self.tmp), str(self.tmp / "no-such-cli"), "CLI を起動できない")
        broken = write_fixture(self.tmp / "broken", manifest=changed(MANIFEST, "steps", 1, to={"delete": ["no-such-file"]}))
        self.assert_detected(broken, self.cli(), "準備または実行に失敗した")

    def test_prepared_steps_and_environment(self) -> None:
        """段の操作、コミットの ID の差し込み、起動の環境（03 §2、§3）。"""
        steps = [
            {"overlay": "base", "generate": [{"path": "big.bin", "bytes": 5}], "commitDate": "2026-01-01T09:00:00+09:00"},
            {"overlay": "work", "symlinks": [{"path": "link", "target": "{{commit:1}}"}], "delete": ["big.bin"], "stage": True},
            {"overlay": "last"},
        ]
        files = {**FILES, "work/{{commit:1}}.txt": "{{commit:1}}\n", "last/kept.txt": "c\n"}
        path = "{{commit:1}}.txt"
        expected = changed(EXPECTED, "result", "diagnostics", to=[{**ERROR, "path": path}])
        directory = write_fixture(self.tmp, {**MANIFEST, "steps": steps}, expected, files)
        seen = self.tmp / "seen.json"
        action = f"""
def git(*args): return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout
commit = git("rev-parse", "HEAD").strip()
plan["stdout"] = plan["stdout"].replace("COMMIT", commit)
Path({str(seen)!r}).write_text(json.dumps({{
    "commit": git("log", "-1", "--format=%an <%ae>|%cn <%ce>|%aI|%cI|%s").strip(),
    "status": sorted(git("status", "--porcelain=v1").replace(commit, "COMMIT").splitlines()),
    "content": Path(commit + ".txt").read_text() == commit + "\\n" and os.readlink("link") == commit,
    "env": {{key: os.environ.get(key) for key in ("TZ", "LANG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM", "BITZ_SDD_CORE", "PYTHONHASHSEED")}},
}}))
"""
        cli = self.cli(result=changed(RESULT, "diagnostics", to=[{**ERROR, "path": "COMMIT.txt"}]), action=action)
        self.assertEqual([], run_fixtures.run_one(directory, cli, "the-core", "7")[1])
        identity = "bitz-sdd-fixture <fixture@example.invalid>"
        date = "2026-01-01T09:00:00+09:00"
        self.assertEqual(
            {
                "commit": f"{identity}|{identity}|{date}|{date}|step 1",
                "status": sorted([" M kept.txt", "A  COMMIT.txt", "A  link", "A  untracked.txt", "D  big.bin"]),
                "content": True,
                "env": {
                    "TZ": "UTC",
                    "LANG": "C.UTF-8",
                    "GIT_CONFIG_GLOBAL": "/dev/null",
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "BITZ_SDD_CORE": "the-core",
                    "PYTHONHASHSEED": "7",
                },
            },
            json.loads(seen.read_text(encoding="utf-8")),
        )

    def test_exit_codes(self) -> None:
        write_fixture(self.tmp / "fixtures")
        with mock.patch.object(run_fixtures, "FIXTURES", self.tmp / "fixtures"):
            code, lines = self.call_main(run_fixtures.main, "--cli", self.cli())
            self.assertEqual((0, "1 件中 1 件が一致した"), (code, lines[-1]))
            code, lines = self.call_main(run_fixtures.main, "--cli", self.cli(exit_code=0))
            self.assertEqual((1, f"不一致 {FIXTURE_ID}", "1 件中 0 件が一致した"), (code, lines[0], lines[-1]))
            self.assertEqual(1, self.call_main(run_fixtures.main, "--only", "NO-SUCH-001")[0])


class AuditTest(TemporaryDirectoryCase):
    """validate_fixtures.py（03 §5）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def audit(self, directory: Path) -> tuple[list[str], set[str], set[str]]:
        return validate_fixtures.audit_fixture(directory, *self.schemas)

    def assert_detected(self, wanted: str, *, count: int = 1, **fixture: Any) -> None:
        problems = self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), **fixture))[0]
        self.assertEqual(count, len(problems), problems)
        self.assertIn(wanted, "\n".join(problems))

    def test_correct_fixture_has_no_problem(self) -> None:
        self.assertEqual(([], {"NOTE-SCHEMA"}, set()), self.audit(write_fixture(self.tmp)))

    def test_wrong_manifest(self) -> None:
        """§5 の1（manifest.json と段）。"""
        step = {"overlay": "work"}
        cases = {
            "ID とディレクトリ名の違い": (("id",), "OTHER-001", "id がディレクトリ名と一致しない"),
            "未知のキー": (("note",), "x", "未知のキーがある"),
            "covers の重複": (("covers",), ["NOTE-SCHEMA", "NOTE-SCHEMA"], "covers に重複がある"),
            "args の --now": (("args",), ["lint", "--now", "2026-01-01"], "args に --now がある"),
            "args の差し込みの段": (("args",), ["lint", "--base", "{{commit:2}}"], "使える段"),
            "args の差し込みの形": (("args",), ["lint", "--base", "{{commit:x}}"], "形が誤っている"),
            "workspace が外": (("workspace",), "../x", "workspace が相対パスでない"),
            "段がない": (("steps",), [], "steps が1件以上の配列でない"),
            "段の未知のキー": (("steps", 1), step | {"move": []}, "未知のキーがある"),
            "delete のパスが外": (("steps", 1), step | {"delete": ["../x"]}, "delete の要素が相対パスでない"),
            "delete のパスが .git の中": (("steps", 1), step | {"delete": [".git/config"]}, "delete の要素が相対パスでない"),
            "generate の大きさが0": (("steps", 1), step | {"generate": [{"path": "x", "bytes": 0}]}, "bytes が正の整数でない"),
            "symlinks の形": (("steps", 1), step | {"symlinks": [{"path": "x"}]}, "symlinks の要素の形が誤っている"),
            "時差のない日時": (("steps", 1), step | {"commitDate": "2026-01-01T00:00:00"}, "commitDate が時差を含む ISO 8601 でない"),
            "stage と commitDate": (("steps", 1), step | {"stage": True, "commitDate": "2026-01-02T00:00:00Z"}, "stage と commitDate を一緒に使っている"),
            "自分の段のコミット": (("steps", 0, "symlinks", 0, "target"), "{{commit:1}}", "使える段"),
            "コミットしない段の差し込み": (("steps", 1), step | {"delete": ["{{commit:2}}"]}, "使える段"),
            "差し込みの形": (("steps", 1), step | {"delete": ["{{commit:x}}"]}, "形が誤っている"),
        }
        for name, (path, value, wanted) in cases.items():
            with self.subTest(name):
                self.assert_detected(wanted, manifest=changed(MANIFEST, *path, to=value))
        with self.subTest("必須のキーがない（値の形の問題も出る）"):
            self.assert_detected("必須のキーがない: ['git']", count=2, manifest=changed(MANIFEST, "git", to=...))
        with self.subTest("overlay のディレクトリがない（使わなくなった work も問題になる）"):
            self.assert_detected("overlay のディレクトリ none がない", count=2, manifest=changed(MANIFEST, "steps", 1, "overlay", to="none"))
        with self.subTest("git: false の commitDate"):
            self.assert_detected("git: false で commitDate を使っている", manifest={**MANIFEST, "git": False})
        with self.subTest("stage の段の後の commitDate"):
            steps = [{"overlay": "work", "stage": True}, MANIFEST["steps"][0]]
            self.assert_detected("stage の段の後に commitDate の段がある", manifest={**MANIFEST, "steps": steps})
        with self.subTest("ID の形"):
            self.assert_detected("fixture の ID の形でない", manifest={**MANIFEST, "id": "tool-1"}, name="tool-1")
        with self.subTest("ファイルの中の差し込み"):
            self.assert_detected("使える段", files={**FILES, "work/untracked.txt": "{{commit:2}}\n"})
        with self.subTest("使わないディレクトリ"):
            self.assert_detected("どの段の overlay でもない", files={**FILES, "other/x": ""})

    def test_wrong_expected(self) -> None:
        """§5 の1（expected.json）。"""
        cases = {
            "未知のキー": (("note",), "x", "未知のキーがある"),
            "result がない": (("result",), ..., "result がない"),
            "message を書いた": (("result", "diagnostics", 0, "message"), "文言", "message を書いている"),
            "スキーマに合わない": (("result", "extra"), 1, "スキーマに合わない"),
            "重大度": (("result", "diagnostics", 1, "severity"), "info", "severity が warning でない"),
            "並び": (("result", "diagnostics"), [WARNING, ERROR], "診断の並びが"),
            "状態": (("result", "status"), "passed_with_warnings", "status が診断から決まる failed でない"),
            "終了コード": (("exitCode",), 0, "終了コードが status failed の 1 でない"),
            "版": (("result", "toolVersion"), "0.0.1", "toolVersion が"),
            "差し込みの段": (("result", "diagnostics", 1, "path"), "{{commit:2}}", "使える段"),
        }
        for name, (path, value, wanted) in cases.items():
            with self.subTest(name):
                problems = self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), expected=changed(EXPECTED, *path, to=value)))[0]
                self.assertTrue(any(wanted in problem for problem in problems), problems)
        with self.subTest("reasons を書いた"):
            source = run_fixtures.FIXTURES / "PLAN-STATUS-VERIFY-001"
            manifest, expected = run_fixtures.load_fixture(source)
            problems: list[str] = []
            validators, _, severity = self.schemas
            validate_fixtures.check_expected(source.name, manifest, expected, problems, validators, severity)
            self.assertEqual([], problems)
            broken = changed(expected, "result", "phases", 0, "conditions", 0, "reasons", to=[])
            validate_fixtures.check_expected(source.name, manifest, broken, problems, validators, severity)
            self.assertEqual(1, len(problems), problems)
            self.assertIn("reasons を書いている", problems[0])

    def test_subject_of_record_separation(self) -> None:
        """01 §6.1: 分離の検査の5つのコードだけ、並びとまとめで subject も見る。ほかのコードの検査は変わらない。"""
        place = {"severity": "warning", "path": ".spec/technical/TECH-001.md", "line": 12}
        ref = {"code": "RECORD-REF", **place}
        first, second = ref | {"subject": "ADR-001"}, ref | {"subject": "NOTE-001"}
        unread = {"code": "RECORD-NORMATIVE-UNREAD", "severity": "warning", "path": ".spec/extensions/bitz-sdd.yaml", "line": None}
        forbid = {"code": "GLOSSARY-FORBID-TERM", **place}

        def found(*diagnostics: dict) -> list[str]:
            expected = {"exitCode": 0, "stdout": "json", "result": {**RESULT, "status": "passed_with_warnings", "diagnostics": list(diagnostics)}}
            manifest = {**MANIFEST, "covers": []}
            return self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), manifest, expected))[0]

        for name, diagnostics in {
            "1行に subject の違う2件": (first, second),
            "5つのコードのどれでも、subject の違う2件": tuple(
                {**place, "code": code, "subject": subject}
                for code in ("RECORD-MARKER-INVALID", "RECORD-MARKER-UNUSED", "RECORD-PATH", "RECORD-REF")
                for subject in ("ADR-001", "docs/a")
            ),
            "行が null の2件": (unread | {"subject": "missing/a"}, unread | {"subject": "missing/b"}),
            "コードの順が subject の順より先": (ref | {"code": "RECORD-PATH", "subject": "tests/a.py"}, first),
            "行の順が subject の順より先": (second, first | {"line": 13}),
        }.items():
            with self.subTest(name):
                self.assertEqual([], found(*diagnostics))
        cases = {
            "同じ subject の重なり": ((first, first), "診断が2件以上ある"),
            "行が null の同じ subject の重なり": ((unread | {"subject": "a"},) * 2, "診断が2件以上ある"),
            "subject の並び": ((second, first), "診断の並びが"),
            "行が null の subject の並び": ((unread | {"subject": "b"}, unread | {"subject": "a"}), "診断の並びが"),
            "subject がない": ((ref,), "スキーマに合わない"),
            "行を持たないコードの行": ((unread | {"subject": "a", "line": 1},), "RECORD-NORMATIVE-UNREAD の line が null でない"),
            "ほかのコードの同じ行の2件": ((forbid, forbid), "診断が2件以上ある"),
        }
        for name, (diagnostics, wanted) in cases.items():
            with self.subTest(name):
                problems = found(*diagnostics)
                self.assertEqual(1, len(problems), problems)
                self.assertIn(wanted, problems[0])
        with self.subTest("ほかのコードは、subject が違っても同じ診断とし、subject を持つこと自体も誤りとする"):
            problems = found(forbid | {"subject": "a"}, forbid | {"subject": "b"})
            self.assertTrue(any("診断が2件以上ある" in problem for problem in problems), problems)
            self.assertTrue(any("スキーマに合わない" in problem for problem in problems), problems)

    def test_wrong_writes(self) -> None:
        """§5 の1（files、written との対応、{{commit:N}} の仮の値、--at）。"""
        journal = {"manifest": JOURNAL_MANIFEST, "expected": JOURNAL_EXPECTED}
        record = {"manifest": RECORD_MANIFEST, "expected": RECORD_EXPECTED}
        for name, fixture in {"JOURNAL": journal, "記録": record}.items():
            with self.subTest(f"正しい{name}"):
                problems = self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), files=JOURNAL_FILES, **fixture))[0]
                self.assertEqual([], problems)
        item = JOURNAL_EXPECTED["files"][0]
        place = RECORD_EXPECTED["files"][0]
        later = RECORD_PATH.replace("{{commit:1}}", "{{commit:2}}")
        nested = [{**item, "path": f"proj/{JOURNAL}"}]
        cases = {
            "files が配列でない": (journal, ("files",), {}, "files が配列でない"),
            "未知のキー": (journal, ("files", 0, "mode"), "x", "未知のキーがある"),
            "パスが外": (journal, ("files", 0, "path"), "../x", "path が相対パスでない"),
            "change の語彙": (journal, ("files", 0, "change"), "appended", "change が created か modified でない"),
            "text も record もない": (journal, ("files", 0, "text"), ..., "どちらか1つだけを書いていない"),
            "text と record の両方": (record, ("files", 0, "text"), "x", "どちらか1つだけを書いていない"),
            "text が文字列でない": (journal, ("files", 0, "text"), 1, "text が文字列でない"),
            "record の必須のキー": (record, ("files", 0, "record", "argv"), ..., "record に必須のキー"),
            "record の未知のキー": (record, ("files", 0, "record", "note"), "x", "record に必須のキー"),
            "files の順": (journal, ("files",), [item, {"path": ".spec/a", "change": "created", "text": ""}], "files がパスの順でない"),
            "files の重複": (journal, ("files",), [item, item], "files がパスの順でない"),
            "files がない": (journal, ("files",), ..., "written の各パスに対応する files がない"),
            "written との change の違い": (journal, ("files", 0, "change"), "created", "written の各パスに対応する files がない"),
            "written とのパスの違い": (journal, ("files", 0, "path"), ".spec/journal/TASK-002.md", "written の各パスに対応する files がない"),
            "接頭辞が / で終わらない": (journal, ("files", 0, "path"), f"x{JOURNAL}", "written の各パスに対応する files がない"),
            "書いたのが別の TASK の JOURNAL": (journal, ("result", "task"), "TASK-002", "written が task の JOURNAL でない"),
            "終了コード": (journal, ("exitCode",), 1, "終了コードが status passed の 0 でない"),
            "files の差し込みの段": (record, ("files", 0, "record", "subjectCommit"), "{{commit:2}}", "使える段"),
            "記録のパスとコミットの違い": (record, ("result", "records", 0, "path"), later.replace("{{commit:2}}", "0" * 40), "records のパスが"),
            "40桁にならない差し込み": (record, ("result", "commit"), "{{commit:1}}0", "スキーマに合わない"),
        }
        for name, (fixture, path, value, wanted) in cases.items():
            with self.subTest(name):
                broken = {**fixture, "expected": changed(fixture["expected"], *path, to=value)}
                problems = self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), files=JOURNAL_FILES, **broken))[0]
                self.assertTrue(any(wanted in problem for problem in problems), problems)
        with self.subTest("下位のワークスペースの接頭辞は認める"):
            expected = changed(JOURNAL_EXPECTED, "files", to=nested)
            self.assertEqual([], self.audit(write_fixture(self.tmp / "nested", JOURNAL_MANIFEST, expected, JOURNAL_FILES))[0])
        with self.subTest("接頭辞がすべてに共通でない"):
            pair = [place, {**place, "path": RECORD_PATH.replace("TASK-001", "TASK-002")}]
            result = {
                **RECORD_RESULT,
                "written": [{"path": p["path"], "change": "created"} for p in pair],
                "records": [{**RECORD_RESULT["records"][0], "task": f"TASK-00{i}", "path": p["path"]} for i, p in enumerate(pair, start=1)],
            }
            both = {**RECORD_EXPECTED, "result": result, "files": pair}
            self.assertEqual([], self.audit(write_fixture(self.tmp / "both", RECORD_MANIFEST, both, JOURNAL_FILES))[0])
            split = {**both, "files": [pair[0], {**pair[1], "path": "proj/" + pair[1]["path"]}]}
            self.assert_detected("written の各パスに対応する files がない", manifest=RECORD_MANIFEST, expected=split, files=JOURNAL_FILES)
        with self.subTest("--at がない"):
            args = [arg for arg in JOURNAL_MANIFEST["args"] if arg not in ("--at", "2026-12-13T10:00Z")]
            manifest = {**JOURNAL_MANIFEST, "args": args}
            self.assert_detected("journal add の args に --at がない", manifest=manifest, expected=JOURNAL_EXPECTED, files=JOURNAL_FILES)
            refused = {"exitCode": 4, "stdout": "empty"}
            self.assertEqual([], self.audit(write_fixture(self.tmp / "refused", manifest, refused, JOURNAL_FILES))[0])

    def test_record_verify_status_and_local_path(self) -> None:
        """record verify の状態と EXT-RECORD-LOCAL-PATH（09 §3.5、§3.5.1）。"""
        warning = {"code": "EXT-RECORD-LOCAL-PATH", "severity": "warning", "path": RECORD_PATH, "line": None}
        warned = changed(changed(RECORD_EXPECTED, "result", "status", to="passed_with_warnings"), "result", "diagnostics", to=[warning])
        manifest = {**RECORD_MANIFEST, "covers": ["EXT-RECORD-LOCAL-PATH"]}

        def problems(expected: dict) -> list[str]:
            return self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), manifest, expected, JOURNAL_FILES))[0]

        self.assertEqual([], problems(warned))
        failed_record = changed(changed(warned, "result", "records", 0, "status", to="failed"), "result", "records", 0, "exitCode", to=1)
        failed = changed(changed(failed_record, "result", "status", to="failed"), "exitCode", to=1)
        self.assertEqual([], problems(failed), "failed の記録と警告は両方あってよい")
        cases = {
            "警告のパスが書いた記録でない": (changed(warned, "result", "diagnostics", 0, "path", to=".spec/tasks/TASK-001.md"), "EXT-RECORD-LOCAL-PATH のパスが"),
            "警告があるのに passed": (changed(warned, "result", "status", to="passed"), "から決まる passed_with_warnings でない"),
            "警告がないのに passed_with_warnings": (changed(warned, "result", "diagnostics", to=[]), "から決まる passed でない"),
            "failed の記録があるのに passed_with_warnings": (changed(failed, "result", "status", to="passed_with_warnings"), "から決まる failed でない"),
            "failed の結果に error の診断がある": (changed(failed, "result", "diagnostics", 0, to={**warning, "code": "EXT-VERIFY-UNUSABLE", "severity": "error"}), "スキーマに合わない"),
        }
        for name, (expected, wanted) in cases.items():
            with self.subTest(name):
                found = problems(expected)
                self.assertTrue(any(wanted in problem for problem in found), found)

    def test_wrong_pass_results(self) -> None:
        """plan pass の期待値（§5 の1と、10_plan_pass §4〜§7）。"""

        def problems(manifest: Any = PASS_MANIFEST, expected: Any = PASS_EXPECTED) -> list[str]:
            return self.audit(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), manifest, expected, PASS_FILES))[0]

        self.assertEqual([], problems())
        manual = PASS_RESULT["confirmations"][0]
        check = {**manual, "kind": "check-change", "condition": None, "paths": ["a", "b"]}
        left = {**manual, "kind": "task-change", "condition": None, "task": "TASK-002", "causes": [{"cause": "left", "ids": []}]}
        lowered = {**left, "causes": [{"cause": "risk-lowered", "ids": []}, {"cause": "joined", "ids": ["PLAN-001/P2"]}], "risk": {"from": "Q1", "to": None}}

        def items(*values: dict) -> list[dict]:
            return [{**value, "number": number} for number, value in enumerate(values, start=1)]

        def with_commands(expected: dict) -> dict:
            """check-change の項目があれば、スキーマが求める changeCommands を補う。"""
            paths = next((item["paths"] for item in expected["result"]["confirmations"] if item["kind"] == "check-change"), None)
            return expected if paths is None else changed(expected, "result", "changeCommands", to=[["git", "log", "--", *paths]])

        cases = {
            "スキーマに合わない kind の値": (("confirmations", 0, "paths"), ["a"], "スキーマに合わない"),
            "終了コード": (("status",), "failed", "終了コードが status failed の 1 でない"),
            "written との change の違い": (("written", 0, "change"), "created", "スキーマに合わない"),
            "written のパス": (("plan", "path"), ".spec/plans/PLAN-001-b.md", "written が対象の PLAN でない"),
            "reasons を書いた": (("phase", "conditions", 0, "reasons"), [], "reasons を書いている"),
            "条件が failed なのに ready": (("phase", "conditions", 0, "result"), "failed", "ready が、Core の check と"),
            "記録したのに manual が unknown": (("phase", "conditions", 1, "result"), "unknown", "manual の条件の結果が passed でない"),
            "番号": (("confirmations", 0, "number"), 2, "1からの連番でない"),
            "kind の順": (("confirmations",), items(check, manual), "kind の並びか件数"),
            "check-change が2件": (("confirmations",), items(manual, check, check), "kind の並びか件数"),
            "TASK の順": (("confirmations",), items(manual, left, {**left, "task": "TASK-001"}), "task-change が TASK の ID の順でない"),
            "causes の順": (("confirmations",), items(manual, lowered), "causes の並び"),
            "paths の順": (("confirmations",), items(manual, {**check, "paths": ["b", "a"]}), "paths がコードポイントの順でない"),
            "差し込みの段": (("commit",), "{{commit:3}}", "使える段"),
        }
        for name, (path, value, wanted) in cases.items():
            with self.subTest(name):
                found = problems(expected=with_commands(changed(PASS_EXPECTED, "result", *path, to=value)))
                self.assertTrue(any(wanted in problem for problem in found), found)
        with self.subTest("files の change"):
            found = problems(expected=changed(PASS_EXPECTED, "files", 0, "change", to="created"))
            self.assertTrue(any("written の各パスに対応する files がない" in problem for problem in found), found)
        with self.subTest("形は正しい since の書き誤りは、独立の計算が見つける"):
            (found,) = problems(expected=changed(PASS_EXPECTED, "result", "since", "commit", to="{{commit:1}}"))
            self.assertIn("独立の計算と食い違う", found)
        failed = {"exitCode": 1, "stdout": "json", "result": {**UNRECORDED_RESULT, "status": "failed"}}
        with self.subTest("書かない理由がない failed は、スキーマに合わない"):
            found = problems(expected=failed)
            self.assertTrue(found and all("スキーマに合わない" in problem for problem in found), found)
        unmatched = "EXT-CONFIRM-MISSING の有無が合わない"
        with self.subTest("確認がそろっているのに EXT-CONFIRM-MISSING がある"):
            found = problems(expected=changed(failed, "result", "diagnostics", to=[MISSING]))
            self.assertTrue(any(unmatched in problem for problem in found), found)
        unanswered = changed(failed, "result", "confirmations", 0, "result", to=None)
        with self.subTest("確認が足りないのに EXT-CONFIRM-MISSING がない"):
            broken = changed(changed(unanswered, "result", "ready", to=False), "result", "phase", "conditions", 0, "result", to="failed")
            found = problems(expected=broken)
            self.assertTrue(any(unmatched in problem for problem in found), found)
        with self.subTest("EXT-CONFIRM-INVALID と併存する"):
            found = problems(expected=changed(unanswered, "result", "diagnostics", to=[INVALID, MISSING]))
            self.assertTrue(any(unmatched in problem for problem in found), found)
        with self.subTest("changeCommands のパス"):
            listed = with_commands(changed(PASS_EXPECTED, "result", "confirmations", to=items(manual, check)))
            for command in (["git", "log", "--", "a"], ["git", "log", "--", "b", "a"], ["git", "log", "a", "b"]):
                found = problems(expected=changed(listed, "result", "changeCommands", to=[listed["result"]["changeCommands"][0], command]))
                self.assertEqual(1, sum("changeCommands のパスが" in problem for problem in found), found)
        with self.subTest("check-change があるのに changeCommands がない"):
            found = problems(expected=changed(PASS_EXPECTED, "result", "confirmations", to=items(manual, check)))
            self.assertTrue(any("スキーマに合わない" in problem for problem in found), found)
        args = PASS_MANIFEST["args"]
        view = {**PASS_MANIFEST, "args": [*args[:4], "--format", "json"]}
        ready = {"exitCode": 0, "stdout": "json", "result": changed({**UNRECORDED_RESULT, "status": "ready"}, "confirmations", 0, "result", to=None)}
        self.assertEqual([], problems(view, ready))
        with self.subTest("--by があるのに ready"):
            found = problems(expected=ready)
            self.assertTrue(any("status が下見の ready である" in problem for problem in found), found)
        with self.subTest("記録していない（下見）のに manual が passed"):
            found = problems(view, changed(ready, "result", "phase", "conditions", 1, "result", to="passed"))
            self.assertTrue(any("manual の条件の結果が unknown でない" in problem for problem in found), found)
        with self.subTest("書いていない failed なのに manual が passed"):
            found = problems(expected=changed(changed(failed, "result", "diagnostics", to=[INVALID]), "result", "phase", "conditions", 1, "result", to="passed"))
            self.assertTrue(any("manual の条件の結果が unknown でない" in problem for problem in found), found)
        with self.subTest("下見なのに failed で、result がある"):
            found = problems(view, changed(failed, "result", "diagnostics", to=[INVALID]))
            self.assertTrue(any("下見の status が" in problem for problem in found) and any("確認を受け付けていない" in problem for problem in found), found)
        with self.subTest("--at がない"):
            without = {**PASS_MANIFEST, "args": [arg for arg in args if arg not in ("--at", "2026-02-01")]}
            (found,) = problems(without)
            self.assertIn("--by のある plan pass の args に --at がない", found)
            self.assertEqual([], problems(without, {"exitCode": 4, "stdout": "empty"}))

    def test_wrong_next_results(self) -> None:
        """plan status と plan next の期待値（§5 の1と、08_plan_status §1、§8）。独立の計算の前の、形の検査だけを見る。"""
        validators, _, severity = self.schemas

        def problems(name: str, *path: Any, to: Any = None) -> list[str]:
            manifest, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / name)
            found: list[str] = []
            validate_fixtures.check_expected(name, manifest, changed(expected, *path, to=to) if path else expected, found, validators, severity)
            return found

        waiting, mixed, failed = "PLAN-NEXT-017", "PLAN-NEXT-018", "PLAN-STATUS-CORE-FAILED-001"
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / mixed)
        others, ready = expected["result"]["otherTasks"], expected["result"]["nextTasks"]
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / waiting)
        requires = expected["result"]["otherTasks"][0]["requires"]
        schema = "スキーマに合わない"
        cases = {
            "failed の終了コード": (failed, ("exitCode",), 0, "終了コードが status failed の 1 でない"),
            "Core の check の失敗で passed": (failed, ("result", "status"), "passed", schema),
            "passed の終了コード": (mixed, ("exitCode",), 1, "終了コードが status passed の 0 でない"),
            "plan が null": (failed, ("result", "plan"), None, "plan の failed で plan が null である"),
            "otherTasks の順": (mixed, ("result", "otherTasks"), others[::-1], "otherTasks が id、パスの順でない"),
            "nextTasks との重複": (mixed, ("result", "nextTasks"), [{key: others[0][key] for key in ("id", "path")}, *ready], "両方にある"),
            "requires の順": (waiting, ("result", "otherTasks", 0, "requires"), requires[::-1], "requires が ID の順でない"),
            "理由と reason": (waiting, ("result", "nextTasksReason"), "tasks-closed", "nextTasksReason の tasks-closed と合わない"),
            "no-tasks なのに段階の TASK がある": (waiting, ("result", "nextTasksReason"), "no-tasks", "nextTasksReason の no-tasks と合わない"),
            "tasks-done なのに結び付けられない TASK がある": ("PLAN-NEXT-016", ("result", "nextTasksReason"), "tasks-done", "nextTasksReason の tasks-done と合わない"),
            "active の PLAN の plan-not-active": ("PLAN-NEXT-011", ("result", "nextTasksReason"), "plan-not-active", "PLAN の status と合わない"),
            "active でない PLAN の no-tasks": ("PLAN-NEXT-003", ("result", "nextTasksReason"), "no-tasks", "PLAN の status と合わない"),
            "理由がない": (waiting, ("result", "nextTasksReason"), None, schema),
        }
        for name, (fixture, path, value, wanted) in cases.items():
            with self.subTest(name):
                self.assertEqual([], problems(fixture))
                found = problems(fixture, *path, to=value)
                self.assertTrue(any(wanted in problem for problem in found), found)

    def test_unknown_covered_code(self) -> None:
        """§5 の2。"""
        self.assert_detected("covers の NO-SUCH-CODE が診断コードの一覧にない", manifest={**MANIFEST, "covers": ["NO-SUCH-CODE"]})

    def test_missing_positive_and_negative(self) -> None:
        """§5 の3と4。陰性の例になるのは、covers に持ち、結果に現れないコードである。"""
        directory = write_fixture(self.tmp, {**MANIFEST, "covers": ["NOTE-SCHEMA", "NOTE-SECTIONS"]})
        self.assertEqual(([], {"NOTE-SCHEMA"}, {"NOTE-SECTIONS"}), self.audit(directory))
        codes = ["NOTE-SCHEMA", "EXT-WORKSPACE-MISSING"]
        both = dict.fromkeys(codes, 1)
        self.assertEqual([], validate_fixtures.audit_coverage(codes, both, {"NOTE-SCHEMA": 1, "EXT-WORKSPACE-MISSING": 0}))
        (problem,) = validate_fixtures.audit_coverage(codes, {**both, "NOTE-SCHEMA": 0}, both)
        self.assertIn("NOTE-SCHEMA: 陽性の例", problem)
        (problem,) = validate_fixtures.audit_coverage(codes, both, {**both, "NOTE-SCHEMA": 0})
        self.assertIn("NOTE-SCHEMA: 陰性の例", problem)

    def test_empty_output_needs_exit_code_4(self) -> None:
        """§5 の5。"""
        self.assert_detected("stdout が empty なのに終了コードが4でない", expected={"exitCode": 1, "stdout": "empty"})

    def test_expected_result_that_differs_from_the_reference(self) -> None:
        """§5 の6。形としては正しい期待値の書き誤りを、独立の計算が見つける。"""
        diagnostics = [{"code": "PLAN-CHECK-CHANGED", "severity": "warning", "path": ".spec/plans/PLAN-001.md", "line": None}]
        result = {**RESULT, "status": "passed_with_warnings", "diagnostics": diagnostics}
        manifest = {**MANIFEST, "covers": ["PLAN-CHECK-CHANGED"]}
        self.assert_detected("独立の計算と食い違う", manifest=manifest, expected={"exitCode": 0, "stdout": "json", "result": result})

    def test_exit_codes(self) -> None:
        write_fixture(self.tmp / "fixtures")
        validators, _, severity = self.schemas
        for codes, wanted in ((["EXT-WORKSPACE-MISSING"], 2), (["NOTE-SCHEMA"], 1)):
            schemas = (validators, codes, {code: severity[code] for code in codes})
            with mock.patch.object(validate_fixtures, "FIXTURES", self.tmp / "fixtures"), mock.patch.object(validate_fixtures, "load_schemas", lambda: schemas):
                code, lines = self.call_main(validate_fixtures.main)
            self.assertEqual((1, f"問題: {wanted} 件"), (code, lines[-1 - wanted]))
        write_fixture(self.tmp / "fixtures", {**MANIFEST, "covers": []})
        with mock.patch.object(validate_fixtures, "FIXTURES", self.tmp / "fixtures"), mock.patch.object(validate_fixtures, "load_schemas", lambda: (validators, [], {})):
            code, lines = self.call_main(validate_fixtures.main)
        self.assertEqual((0, "問題: 0 件"), (code, lines[-1]))


# 文書のつながり（11_links）の fixture。links と graph の結果、graph の text の形、lint の suggestions。
GRAPH_TEXT = 'graph LR\n  REQ_001["REQ-001<br/>要求"]\n  TASK_001["TASK-001"]\n  TASK_001 -->|addresses| REQ_001\n  style REQ_001 stroke-width:4px\n'
GRAPH_TEXT_MANIFEST = {**MANIFEST, "covers": [], "args": ["graph", "REQ-001", "--format", "text"]}
GRAPH_TEXT_EXPECTED = {"exitCode": 0, "stdout": "text", "text": GRAPH_TEXT}
SUGGESTED = {
    **ERROR,
    "code": "LINK-BROKEN",
    "line": 3,
    "suggestions": [{"target": "NOTE-002.md", "path": "NOTE-002-x.md"}, {"target": "../REQ-001.md", "path": "../requirements/REQ-001.md"}],
}
SUGGESTED_RESULT = {**RESULT, "diagnostics": [SUGGESTED]}
# 偽の Core。index の結果を1つ目の引数のファイルから返し、ほかのコマンドは失敗する。
FAKE_CORE = """\
import json, sys
from pathlib import Path
if sys.argv[2:3] != ["index"]:
    sys.exit(9)
sys.stdout.write(Path(sys.argv[1]).read_text(encoding="utf-8"))
"""
INDEX = {
    "schemaVersion": "1.1",
    "operation": "index",
    "scope": "workspace",
    "status": "passed",
    "workspaces": [{"id": "root", "path": "."}],
    "diagnostics": [],
    "documents": [],
    "documentCount": 0,
}


class ConnectionRunTest(TemporaryDirectoryCase):
    """run_fixtures.py の、links と graph の結果（03 §4）、graph の text（同 §4）、lint の suggestions の比べ方と、--core-status の索引の確認。"""

    def compare(self, expected: dict, result: dict, exit_code: int | None = None) -> list[str]:
        code = expected["exitCode"] if exit_code is None else exit_code
        actual = with_messages(result)
        if actual.get("toolVersion") == validate_fixtures.TOOL_VERSION_PLACEHOLDER:
            actual = {**actual, "toolVersion": TEST_TOOL_VERSION}
        return run_fixtures.compare(expected, code, json.dumps(actual).encode(), b"", tool_version=TEST_TOOL_VERSION)

    def test_links_and_graph_results(self) -> None:
        for name in ("LINKS-008", "GRAPH-003", "EXT-DOCUMENT-UNAVAILABLE-003"):
            _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / name)
            result = expected["result"]
            with self.subTest(name):
                self.assertEqual([], self.compare(expected, result))
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / "LINKS-001")
        result = expected["result"]
        relations = result["incoming"]["relations"]
        cases = {
            "関係の順": (changed(result, "incoming", "relations", to=relations[::-1]), "結果が一致しない"),
            "関係の欠け": (changed(result, "incoming", "relations", to=relations[1:]), "結果が一致しない"),
            "言及の行": (changed(result, "incoming", "mentions", 0, "lines", to=[5, 6]), "結果が一致しない"),
            "スキーマ（journal は出る関係にない）": (changed(result, "outgoing", "relations", to=[{"relation": "journal", "value": "TASK-001", "id": "TASK-001", "path": None}]), "スキーマに合わない"),
            "スキーマ（error の document）": (changed(result, "status", to="error"), "スキーマに合わない"),
        }
        for name, (actual, wanted) in cases.items():
            with self.subTest(name):
                self.assertIn(wanted, "\n".join(self.compare(expected, actual)))
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / "GRAPH-001")
        result = expected["result"]
        with self.subTest("graph の passed の mermaid が null"):
            self.assertIn("スキーマに合わない", "\n".join(self.compare(expected, changed(result, "mermaid", to=None))))
        with self.subTest("graph の辺の順"):
            self.assertIn("結果が一致しない", "\n".join(self.compare(expected, changed(result, "edges", to=result["edges"][::-1]))))

    def test_graph_text(self) -> None:
        def problems(stdout: str) -> list[str]:
            return run_fixtures.compare(GRAPH_TEXT_EXPECTED, 0, stdout.encode("utf-8"), b"")

        self.assertEqual([], problems(GRAPH_TEXT))
        for name, stdout in {
            "1字の違い": GRAPH_TEXT.replace("要求", "要件"),
            "最後の LF の欠け": GRAPH_TEXT[:-1],
            "余分な LF": GRAPH_TEXT + "\n",
            "CRLF": GRAPH_TEXT.replace("\n", "\r\n"),
            "前置き": "図:\n" + GRAPH_TEXT,
        }.items():
            with self.subTest(name):
                (problem,) = problems(stdout)
                self.assertIn("標準出力が text と一致しない", problem)
        self.assertIn("標準出力が空である", problems("")[0])
        with self.subTest("text のない text の形は、空でないことだけを見る"):
            self.assertEqual([], run_fixtures.compare({"exitCode": 0, "stdout": "text"}, 0, b"other\n", b""))
        with self.subTest("実行でも比べる"):
            directory = write_fixture(self.tmp, GRAPH_TEXT_MANIFEST, GRAPH_TEXT_EXPECTED)
            cli = RunTest.cli(self, stdout=GRAPH_TEXT, exit_code=0)
            self.assertEqual([], run_fixtures.run_one(directory, cli, "no-core")[1])
            cli = RunTest.cli(self, stdout=GRAPH_TEXT.replace("addresses", "requires"), exit_code=0)
            self.assertIn("標準出力が text と一致しない", "\n".join(run_fixtures.run_one(directory, cli, "no-core")[1]))

    def test_suggestions_are_compared(self) -> None:
        expected = {"exitCode": 1, "stdout": "json", "result": SUGGESTED_RESULT}
        self.assertEqual([], self.compare(expected, SUGGESTED_RESULT))
        suggestions = SUGGESTED["suggestions"]
        cases = {
            "suggestions の欠け": changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=...),
            "候補の順": changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=suggestions[::-1]),
            "候補の過剰": changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=[*suggestions, {"target": "a.md", "path": "b.md"}]),
            "候補の不足": changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=suggestions[:1]),
            "候補のパス": changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", 1, "path", to="../requirements/REQ-001.md#x"),
        }
        for name, actual in cases.items():
            with self.subTest(name):
                self.assertIn("結果が一致しない", "\n".join(self.compare(expected, actual)))
        with self.subTest("候補のない診断に suggestions を書くこと"):
            plain = {"exitCode": 1, "stdout": "json", "result": RESULT}
            actual = changed(RESULT, "diagnostics", 0, "suggestions", to=suggestions)
            self.assertIn("スキーマに合わない", "\n".join(self.compare(plain, actual)))
        with self.subTest("空の suggestions"):
            self.assertIn("スキーマに合わない", "\n".join(self.compare(expected, changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=[]))))

    def test_index_status(self) -> None:
        """11_links §2.1 の1と2。"""
        self.assertEqual(True, run_fixtures.index_status(INDEX)[0])
        self.assertEqual(True, run_fixtures.index_status({**INDEX, "status": "passed_with_warnings"})[0])
        for name, broken in {
            "failed": {**INDEX, "status": "failed", "documents": None, "documentCount": None},
            "件数": {**INDEX, "documentCount": 1},
            "範囲": {**INDEX, "scope": "all-workspaces"},
            "ワークスペースが2件": {**INDEX, "workspaces": [*INDEX["workspaces"], {"id": "m", "path": "m"}]},
            "版": {**INDEX, "schemaVersion": "1.0"},
            "operation": {**INDEX, "operation": "check"},
            "documents が配列でない": {**INDEX, "documents": {}},
            "読めない": {},
        }.items():
            with self.subTest(name):
                self.assertEqual(False, run_fixtures.index_status(broken)[0])

    def test_core_status_of_connection_fixtures(self) -> None:
        """--core-status は、links と graph の fixture で Core の index を実行し、EXT-CORE-INDEX-FAILED の期待と照らす。"""
        files = {"work/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"]}
        links = {**MANIFEST, "covers": [], "args": ["links", "NOTE-001", "--format", "json"], "steps": [{"overlay": "work"}]}
        document = {"id": "NOTE-001", "kind": "note", "path": ".spec/notes/NOTE-001.md", "title": None}
        empty = {"relations": [], "links": [], "mentions": []}
        passed = {**RESULT, "operation": "links", "status": "passed", "document": document, "outgoing": empty, "incoming": empty, "diagnostics": []}
        failed = {**passed, "status": "failed", "diagnostics": [{"code": "EXT-CORE-INDEX-FAILED", "severity": "error", "path": None, "line": None}]}
        directory = Path(tempfile.mkdtemp(dir=self.tmp))
        (directory / "core.py").write_text(FAKE_CORE, encoding="utf-8")

        def status(result: dict | None, index: dict, args: list[str] = links["args"]) -> str:
            expected = {"exitCode": 0, "stdout": "text"} if result is None else {"exitCode": 0, "stdout": "json", "result": result}
            fixture = write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), {**links, "args": args}, expected, files)
            (directory / "index.json").write_text(json.dumps(index), encoding="utf-8")
            return run_fixtures.core_status_one(fixture, shlex.join([sys.executable, str(directory / "core.py"), str(directory / "index.json")]))[1]

        self.assertTrue(status(passed, INDEX).startswith("OK"))
        self.assertTrue(status(failed, {**INDEX, "status": "failed", "documents": None, "documentCount": None}).startswith("OK"))
        self.assertTrue(status(passed, {**INDEX, "documentCount": 2}).startswith("MISMATCH"))
        self.assertTrue(status(failed, INDEX).startswith("MISMATCH"))
        graph = {**passed, "operation": "graph"}
        self.assertTrue(status(graph, {**INDEX, "status": "blocked"}, ["graph", "NOTE-001", "--format", "json"]).startswith("MISMATCH"))
        self.assertTrue(status(None, {**INDEX, "status": "blocked"}, ["graph", "NOTE-001"]).startswith("対象外"))


class ConnectionAuditTest(TemporaryDirectoryCase):
    """validate_fixtures.py の、links と graph の期待値（03 §4、§5 の1、3〜5、11_links §1、§4〜§6）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def problems(self, name: str, *path: Any, to: Any = None, manifest: dict | None = None) -> list[str]:
        """既存の fixture の期待値の1か所を変えたときの、期待値の検査の問題。"""
        original, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / name)
        validators, _, severity = self.schemas
        found: list[str] = []
        validate_fixtures.check_expected(name, manifest or original, changed(expected, *path, to=to) if path else expected, found, validators, severity)
        return found

    def assert_cases(self, cases: dict) -> None:
        for name, (fixture, path, value, wanted) in cases.items():
            with self.subTest(name):
                self.assertEqual([], self.problems(fixture))
                found = self.problems(fixture, *path, to=value)
                self.assertTrue(any(wanted in problem for problem in found), found)

    def test_wrong_links_results(self) -> None:
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / "LINKS-008")
        out, inc = expected["result"]["outgoing"], expected["result"]["incoming"]
        _, other = run_fixtures.load_fixture(run_fixtures.FIXTURES / "LINKS-001")
        relations = other["result"]["incoming"]["relations"]
        _, task = run_fixtures.load_fixture(run_fixtures.FIXTURES / "LINKS-002")
        outgoing = task["result"]["outgoing"]["relations"]
        failed = "EXT-CORE-INDEX-FAILED-001"
        schema = "スキーマに合わない"
        index_failed = {"code": "EXT-CORE-INDEX-FAILED", "severity": "error", "path": None, "line": None}
        self.assert_cases({
            "passed の終了コード": ("LINKS-008", ("exitCode",), 1, "終了コードが status passed の 0 でない"),
            "failed の終了コード": (failed, ("exitCode",), 0, "終了コードが status failed の 1 でない"),
            "索引の失敗で passed": (failed, ("result", "status"), "passed", schema),
            "診断のない failed": (failed, ("result", "diagnostics"), [], schema),
            "links が返さない診断": ("LINKS-008", ("result", "diagnostics"), [{**index_failed, "code": "NOTE-SIZE", "severity": "warning", "path": ".spec/notes/NOTE-001-本文.md"}], "links と graph が返さない診断"),
            "警告だけで failed": ("LINKS-008", ("result", "status"), "failed", schema),
            "document の kind": ("LINKS-008", ("result", "document", "kind"), "requirement", "document の kind"),
            "出る関係の順": ("LINKS-002", ("result", "outgoing", "relations"), outgoing[::-1], "outgoing.relations が relation、value の順でない"),
            "出る関係の id": ("LINKS-002", ("result", "outgoing", "relations", 0, "id"), "REQ-002", "outgoing.relations の id"),
            "入る関係の順": ("LINKS-001", ("result", "incoming", "relations"), relations[::-1], "incoming.relations が relation、value、path の順でない"),
            "入る関係の重複": ("LINKS-001", ("result", "incoming", "relations"), [relations[0], *relations], "incoming.relations が relation、value、path の順でないか、重複がある"),
            "入る関係の kind": ("LINKS-001", ("result", "incoming", "relations", 0, "kind"), "note", "incoming.relations の kind"),
            "入る関係の value": ("LINKS-001", ("result", "incoming", "relations", 0, "value"), "REQ-002:AC-01", "incoming.relations の value"),
            "入る関係が自分から": ("LINKS-001", ("result", "incoming", "relations", 0, "path"), ".spec/requirements/REQ-001.md", "対象の文書自身がある"),
            "journal の関係の kind": ("LINKS-002", ("result", "incoming", "relations", 1, "kind"), "task", "journal の関係が、JOURNAL からのものでない"),
            "JOURNAL のパス": ("LINKS-002", ("result", "incoming", "relations", 1, "path"), ".spec/journal/TASK-002.md", "TASK の ID の JOURNAL のファイルでない"),
            "出るリンクの順": ("LINKS-008", ("result", "outgoing", "links"), out["links"][::-1], "outgoing.links が line の順でない"),
            "入るリンクの順": ("LINKS-008", ("result", "incoming", "links"), inc["links"][::-1], "incoming.links が path、line の順でない"),
            "出る言及の順": ("LINKS-008", ("result", "outgoing", "mentions"), out["mentions"][::-1], "outgoing.mentions が id の順でない"),
            "自分の ID の言及": ("LINKS-008", ("result", "outgoing", "mentions", 0, "id"), "NOTE-001", "outgoing.mentions に自分の ID がある"),
            "言及の行の順": ("LINKS-008", ("result", "outgoing", "mentions", 2, "lines"), [26, 19], "lines が昇順でない"),
            "入る言及の順": ("LINKS-008", ("result", "incoming", "mentions"), inc["mentions"][::-1], "incoming.mentions が path の順でない"),
            "入る言及が同じ ID": ("LINKS-011", ("result", "incoming", "mentions", 0, "id"), "TASK-001", "incoming.mentions に、対象と同じ ID"),
            "error の document": ("EXT-DOCUMENT-UNAVAILABLE-001", ("result", "document"), task["result"]["document"], schema),
            "文書がないと2つの混在": ("EXT-DOCUMENT-UNAVAILABLE-001", ("result", "diagnostics", 0, "path"), None, "EXT-DOCUMENT-UNAVAILABLE のパス"),
            "1件の文書のパス": ("EXT-DOCUMENT-UNAVAILABLE-002", ("result", "diagnostics", 0, "path"), ".spec/tasks/TASK-009.md", "EXT-DOCUMENT-UNAVAILABLE のパス"),
            "doctor の失敗にほかの診断": ("EXT-CORE-UNAVAILABLE-007", ("result", "diagnostics"), [index_failed, {**index_failed, "code": "EXT-CORE-UNAVAILABLE"}], "診断が1件でない"),
        } | {})
        with self.subTest("EXT-INPUT-CHANGED の警告だけなら passed のまま"):
            warning = [{**index_failed, "code": "EXT-INPUT-CHANGED", "severity": "warning", "path": ".spec/requirements/REQ-001.md"}]
            self.assertEqual([], self.problems("LINKS-008", "result", "diagnostics", to=warning))

    def test_wrong_graph_results(self) -> None:
        _, expected = run_fixtures.load_fixture(run_fixtures.FIXTURES / "GRAPH-002")
        result = expected["result"]
        nodes, edges = result["nodes"], result["edges"]
        mermaid = result["mermaid"]
        _, escaped = run_fixtures.load_fixture(run_fixtures.FIXTURES / "GRAPH-003")
        self.assert_cases({
            "節点の順": ("GRAPH-002", ("result", "nodes"), nodes[::-1], "nodes が距離、ID の順でない"),
            "同じ節点": ("GRAPH-002", ("result", "nodes"), [*nodes, nodes[-1]], "nodes が距離、ID の順でない"),
            "対象でない距離0": ("GRAPH-002", ("result", "root"), "NOTE-001", "距離0の節点が、対象の ID の1つだけでない"),
            "節点の kind": ("GRAPH-002", ("result", "nodes", 1, "kind"), "task", "kind が、ID の接頭辞で決まる kind でない"),
            "path のない題": ("GRAPH-002", ("result", "nodes", 8, "title"), "題", "path が null なのに title が null でない"),
            "辺の順": ("GRAPH-002", ("result", "edges"), edges[::-1], "edges が from、to、relation の順でない"),
            "辺の重複（スキーマの uniqueItems）": ("GRAPH-002", ("result", "edges"), [edges[0], *edges], "スキーマに合わない"),
            "図の外への辺": ("GRAPH-001", ("result", "edges", 0, "to"), "ADR-001", "端が、図の節点でない"),
            "mermaid の1字": ("GRAPH-002", ("result", "mermaid"), mermaid.replace("保存", "保管", 1), "mermaid が、root、nodes、edges から決まる文字列でない"),
            "mermaid の最後の LF": ("GRAPH-002", ("result", "mermaid"), mermaid[:-1], "mermaid が"),
            "置き換えない題": ("GRAPH-003", ("result", "mermaid"), escaped["result"]["mermaid"].replace("#38;", "&"), "mermaid が"),
            "制御文字を置き換えない題": ("GRAPH-003", ("result", "mermaid"), escaped["result"]["mermaid"].replace("\ufffd", "\t", 1), "mermaid が"),
            "続けて置き換えた題": ("GRAPH-003", ("result", "mermaid"), escaped["result"]["mermaid"].replace("#38;", "#35;38;"), "mermaid が"),
            "graph の終了コード": ("GRAPH-001", ("exitCode",), 3, "終了コードが status passed の 0 でない"),
        })
        with self.subTest("距離1の節点との辺のない距離2の節点"):
            found = self.problems("GRAPH-002", "result", "edges", to=[e for e in edges if e["to"] != "PLAN-002"])
            self.assertTrue(any("距離 2 の節点 PLAN-002 に、距離 1 の節点との辺がない" in p for p in found), found)
        with self.subTest("最短でない距離"):
            far = sorted([{**node, "distance": 3} if node["id"] == "ADR-001" else node for node in nodes], key=lambda node: (node["distance"], node["id"]))
            found = self.problems("GRAPH-002", "result", to={**result, "depth": 3, "nodes": far})
            self.assertTrue(any("辺 TECH-001 → ADR-001 の両端の距離が2以上違う" in p for p in found), found)
            self.assertTrue(any("距離 3 の節点 ADR-001 に、距離 2 の節点との辺がない" in p for p in found), found)
        with self.subTest("深さを超える距離"):
            found = self.problems("GRAPH-002", "result", "depth", to=1)
            self.assertTrue(any("距離が --depth を超える節点がある" in p for p in found), found)
        with self.subTest("path が null の節点は、文書がないか2つ以上あるかを結果から決めない"):
            swapped = escaped["result"]["mermaid"].replace("（文書がない）", "（文書が2つ以上ある）")
            self.assertEqual([], self.problems("GRAPH-003", "result", "mermaid", to=swapped))

    def test_graph_text(self) -> None:
        def audit(manifest: dict, expected: dict) -> list[str]:
            return validate_fixtures.audit_fixture(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), manifest, expected), *self.schemas)[0]

        self.assertEqual([], audit(GRAPH_TEXT_MANIFEST, GRAPH_TEXT_EXPECTED))
        self.assertEqual([], audit({**GRAPH_TEXT_MANIFEST, "args": ["graph", "REQ-001"]}, GRAPH_TEXT_EXPECTED))
        misuse = "text を、stdout が text の graph の text の形でない fixture に書いている"
        cases = {
            "lint の fixture": ({**MANIFEST, "covers": []}, GRAPH_TEXT_EXPECTED, misuse),
            "links の fixture": ({**GRAPH_TEXT_MANIFEST, "args": ["links", "REQ-001", "--format", "text"]}, GRAPH_TEXT_EXPECTED, misuse),
            "graph の JSON の形": ({**GRAPH_TEXT_MANIFEST, "args": ["graph", "REQ-001", "--format", "json"]}, GRAPH_TEXT_EXPECTED, misuse),
            "文字列でない": (GRAPH_TEXT_MANIFEST, {**GRAPH_TEXT_EXPECTED, "text": ["graph LR"]}, "text が文字列でない"),
            "最後の LF の欠け": (GRAPH_TEXT_MANIFEST, {**GRAPH_TEXT_EXPECTED, "text": GRAPH_TEXT[:-1]}, "mermaid の文字列の形"),
            "style の行の欠け": (GRAPH_TEXT_MANIFEST, {**GRAPH_TEXT_EXPECTED, "text": GRAPH_TEXT.replace("  style REQ_001 stroke-width:4px\n", "")}, "mermaid の文字列の形"),
            "辺の後の節点": (GRAPH_TEXT_MANIFEST, {**GRAPH_TEXT_EXPECTED, "text": GRAPH_TEXT.replace('  TASK_001["TASK-001"]\n  TASK_001 -->|addresses| REQ_001\n', '  TASK_001 -->|addresses| REQ_001\n  TASK_001["TASK-001"]\n')}, "mermaid の文字列の形"),
            "見出しの行": (GRAPH_TEXT_MANIFEST, {**GRAPH_TEXT_EXPECTED, "text": GRAPH_TEXT.replace("graph LR", "graph TD")}, "mermaid の文字列の形"),
        }
        for name, (manifest, expected, wanted) in cases.items():
            with self.subTest(name):
                found = audit(manifest, expected)
                self.assertEqual(1, len(found), found)
                self.assertIn(wanted, found[0])

    def test_empty_output_of_graph_text(self) -> None:
        """§5 の5 の例外: graph の text の形の error は、標準出力へ何も書かず、終了コード3になる（11_links §5）。"""

        def audit(manifest: dict, expected: dict) -> list[str]:
            return validate_fixtures.audit_fixture(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), manifest, expected), *self.schemas)[0]

        error = {"exitCode": 3, "stdout": "empty", "stderr": "nonempty"}
        self.assertEqual([], audit(GRAPH_TEXT_MANIFEST, error))
        self.assertEqual([], audit({**GRAPH_TEXT_MANIFEST, "args": ["graph", "REQ-001"]}, error))
        empty = "stdout が empty なのに終了コードが4でない"
        cases = {
            "診断を確かめない": (GRAPH_TEXT_MANIFEST, {"exitCode": 3, "stdout": "empty"}, "標準エラー出力（診断）を確かめていない"),
            "graph の JSON の形": ({**GRAPH_TEXT_MANIFEST, "args": ["graph", "REQ-001", "--format", "json"]}, error, empty),
            "links の text の形": ({**GRAPH_TEXT_MANIFEST, "args": ["links", "REQ-001"]}, error, empty),
            "lint": ({**MANIFEST, "covers": []}, error, empty),
            "graph の failed": (GRAPH_TEXT_MANIFEST, {**error, "exitCode": 1}, empty),
        }
        for name, (manifest, expected, wanted) in cases.items():
            with self.subTest(name):
                found = audit(manifest, expected)
                self.assertEqual(1, len(found), found)
                self.assertIn(wanted, found[0])

    def test_wrong_suggestions(self) -> None:
        def audit(result: dict) -> list[str]:
            expected = {"exitCode": 1, "stdout": "json", "result": result}
            return validate_fixtures.audit_fixture(write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), {**MANIFEST, "covers": ["LINK-BROKEN"]}, expected), *self.schemas)[0]

        self.assertEqual([], audit(SUGGESTED_RESULT))
        suggestions = SUGGESTED["suggestions"]
        cases = {
            "同じ target": (changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=[suggestions[0], suggestions[0]]), "同じ target が2つ以上ある"),
            "./ で始まる": (changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", 0, "path", to="./NOTE-002-x.md"), "./ で始まる"),
            "LINK-BROKEN でない": (changed(SUGGESTED_RESULT, "diagnostics", 0, "code", to="NOTE-SCHEMA"), "スキーマに合わない"),
            "空": (changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", to=[]), "スキーマに合わない"),
            "キーの欠け": (changed(SUGGESTED_RESULT, "diagnostics", 0, "suggestions", 0, "target", to=...), "スキーマに合わない"),
        }
        for name, (result, wanted) in cases.items():
            with self.subTest(name):
                self.assertIn(wanted, "\n".join(audit(result)))

    def test_codes_that_fixtures_cannot_make(self) -> None:
        """陽性の例を作れないコード（POSITIVE_EXEMPT）は、陽性の例を求めず、陰性の例は求める（§5 の3と4）。"""
        self.assertEqual({"EXT-CORE-INDEX-UNAVAILABLE", "EXT-INPUT-CHANGED"}, validate_fixtures.POSITIVE_EXEMPT)
        codes = ["EXT-INPUT-CHANGED", "EXT-DOCUMENT-UNAVAILABLE"]
        both = dict.fromkeys(codes, 1)
        self.assertEqual([], validate_fixtures.audit_coverage(codes, {**both, "EXT-INPUT-CHANGED": 0}, both))
        (problem,) = validate_fixtures.audit_coverage(codes, both, {**both, "EXT-INPUT-CHANGED": 0})
        self.assertIn("EXT-INPUT-CHANGED: 陰性の例", problem)
        (problem,) = validate_fixtures.audit_coverage(codes, {**both, "EXT-DOCUMENT-UNAVAILABLE": 0}, both)
        self.assertIn("EXT-DOCUMENT-UNAVAILABLE: 陽性の例", problem)


# 規則を1か所ずつ壊した計算。(08_plan_status の節。ほかの規範はその番号も書く, 壊し方, plan_reference.py の元の式, 壊した式, 食い違う fixture)
# fixture は、見分けるものの1つだけを書く。壊しても結果が変わりえない式（Core の check が先に失敗する場合など）は入れない。
MUTATIONS = [
    ("1", "Core の check が通過しなくても passed とする", '"status": PASSED if core else FAILED,', '"status": PASSED,', "PLAN-STATUS-CORE-FAILED-001"),
    ("1", "対象の PLAN がなくても、Core の check が通過しなければ failed とする", 'stopped = {"status": "error",', 'stopped = {"status": "error" if core else FAILED,', "PLAN-NEXT-019"),
    ("2.1", "不正な TASK も段階の TASK とする", 'kind == "tasks" and valid_task(d) and d.get("x-plan") == plan_id and d.get("x-phase") == phase_id]\n        return sorted', 'kind == "tasks" and d.get("x-plan") == plan_id and d.get("x-phase") == phase_id]\n        return sorted', "PLAN-NEXT-001"),
    ("2.1", "段階に結び付けられない TASK を無視する", '[UNKNOWN] * len(self.unbound_tasks(self.docs, plan_id, plan, phase["id"]))', '[]', "PLAN-STATUS-TASKS-001"),
    ("2.1", "段階に結び付けられない TASK を、いつもすべての段階へ加える", 'if not points or data["x-phase"] == phase_id:', 'if True:', "PLAN-STATUS-UNBOUND-001"),
    ("2.1", "結び付けられない TASK を、フィールドの誤りだけとする", 'if valid_task(data) and points:', 'if valid_task(data):', "PLAN-STATUS-GATE-009"),
    ("2.2", "記録のコミットの版の範囲を見ない", 'self.widen(self.related_paths(task, self.docs) + self.related_paths(before[0][0], docs))', 'self.widen(self.related_paths(task, self.docs))', "PLAN-STATUS-RANGE-001"),
    ("2.2", "今の版の範囲を見ない", 'self.widen(self.related_paths(task, self.docs) + self.related_paths(before[0][0], docs))', 'self.widen(self.related_paths(before[0][0], docs))', "PLAN-STATUS-RANGE-001"),
    ("2.2", "記録のコミットに TASK がなくても、今の範囲だけで判定する", 'if len(before) != 1:\n            return None\n        own', 'if len(before) != 1:\n            before = [(task, path)]\n        own', "PLAN-STATUS-RANGE-001"),
    ("2.2", "記録のコミットでの TASK 自身の位置を除かない", 'for f in changed if f not in own for p', 'for f in changed if f != path for p', "PLAN-STATUS-RANGE-002"),
    ("2.2", "今の TASK 自身の位置を除かない", 'for f in changed if f not in own for p', 'for f in changed if f != own[1] for p', "PLAN-STATUS-RANGE-002"),
    ("2.2", "TASK の changes を見ない", 'return list(task.get("changes") or []) + self.scope_documents(task, docs)', 'return self.scope_documents(task, docs)', "PLAN-STATUS-RANGE-002"),
    ("2.2", "範囲の文書を見ない", 'return list(task.get("changes") or []) + self.scope_documents(task, docs)', 'return list(task.get("changes") or [])', "PLAN-STATUS-RANGE-001"),
    ("2.2", "範囲の文書自身のパスを見ない", '                    found.append(path)\n                    found += data.get("implements")', '                    found += data.get("implements")', "PLAN-STATUS-SCOPE-001"),
    ("2.2", "範囲の文書の implements を見ない", 'found += data.get("implements") or []', 'pass', "PLAN-STATUS-STALE-005"),
    ("2.2", "addresses の集合の変更を見ない", "if set(current) != set(previous):", "if False:", "PLAN-STATUS-RANGE-001"),
    ("2.2", "範囲の文書の tests を見ない", 'found += [test["path"] for test in data.get("tests") or []]\n        return found', 'pass\n        return found', "PLAN-STATUS-PROTECT-012"),
    ("2.2", "規範文の ID から持ち主の文書を求めない", 'data.get("id") == value.split(":")[0]', 'data.get("id") == value', "PLAN-STATUS-RANGE-001"),
    ("2.2", "当たりうるパスがなくても新しいとする", 'if all(self.cannot_hit(p, own, commit) for p in related):', 'if False:', "PLAN-STATUS-SCOPE-004"),
    ("2.2", "当たりうるパスの有無を今の版だけで見る", 'if all(self.cannot_hit(p, own, commit) for p in related):', 'if all(self.cannot_hit(p, own, commit) for p in self.widen(self.related_paths(task, self.docs))[0]):', "PLAN-STATUS-RANGE-001"),
    ("2.2", "PLAN の置き場を当たりうるとする", 'under(p, ".spec/plans")\n            or under(p, ".spec/journal")', 'under(p, ".spec/journal")', "PLAN-STATUS-SCOPE-001"),
    ("2.2", "JOURNAL の置き場を当たりうるとする", 'under(p, ".spec/plans")\n            or under(p, ".spec/journal")', 'under(p, ".spec/plans")', "PLAN-STATUS-SCOPE-001"),
    ("2.2", "記録の置き場を当たりうるとする", '            or record_dir\n', '', "PLAN-STATUS-STALE-003"),
    ("2.2", "TASK 自身の文書を当たりうるとする", '            or any(under(p, document) for document in own)\n', '', "PLAN-STATUS-SCOPE-004"),
    ("2.2", "TASK 自身の文書の、記録のコミットでの位置を当たりうるとする", 'any(under(p, document) for document in own)', 'under(p, own[0])', "PLAN-STATUS-SCOPE-004"),
    ("2.2", "TASK 自身の文書の配下を当たりうるとする", 'any(under(p, document) for document in own)', 'p in own', "PLAN-STATUS-SCOPE-003"),
    ("2.2", "入れ子のワークスペースの配下を当たりうるとする", '            or any(under(p, nested) for nested in self.nested[commit])\n', '', "PLAN-STATUS-SCOPE-003"),
    ("2.2", "入れ子のワークスペースを含む親も当たらないとする", 'any(under(p, nested) for nested in self.nested[commit])', 'any(under(p, nested) or under(nested, p) for nested in self.nested[commit])', "PLAN-STATUS-SCOPE-004"),
    ("2.3", "ステージした変更を見ない", 'self.git_silent(*diff_cfg, "diff", "--cached", *diff, commit, "--")', 'b""', "PLAN-STATUS-STALE-002"),
    ("2.3", "作業ツリーの変更を見ない", 'self.git_silent(*diff_cfg, "diff", *diff, "--")', 'b""', "PLAN-REGRESSION-001"),
    ("2.3", "未追跡のファイルを見ない", 'self.git_silent("ls-files", "--others", "--exclude-standard", "--full-name", "-z")', 'b""', "PLAN-STATUS-STALE-001"),
    ("2.3", "無視したファイルも見る", '"--others", "--exclude-standard", ', '"--others", ', "PLAN-STATUS-STALE-001"),
    ("2.3", "名前の変更の元を見ない", 'diff = ("--name-only", "-z", "--no-renames"', 'diff = ("--name-only", "-z", "--find-renames"', "PLAN-STATUS-STALE-002"),
    ("2.3", "ワークスペースの外のパスを、位置を直さずに使う", 'inside = {name[len(self.prefix) :] for name in names if name.startswith(self.prefix)}', 'inside = names', "PLAN-STATUS-PROTECT-004"),
    ("2.3", "PLAN と JOURNAL の変更を除かない", 'directories = (".spec/plans", ".spec/journal", *self.nested[commit])', 'directories = tuple(self.nested[commit])', "PLAN-STATUS-STALE-003"),
    ("2.3", "PLAN の変更を除かない", 'directories = (".spec/plans", ".spec/journal", *self.nested[commit])', 'directories = (".spec/journal", *self.nested[commit])', "PLAN-STATUS-STALE-003"),
    ("2.3", "JOURNAL の変更を除かない", 'directories = (".spec/plans", ".spec/journal", *self.nested[commit])', 'directories = (".spec/plans", *self.nested[commit])', "PLAN-STATUS-STALE-003"),
    ("2.3", "記録の置き場の変更を除かない", ' or bool(re.match(r"\\.spec/extensions/[^/]+/", name))', '', "PLAN-STATUS-STALE-003"),
    ("2.3", "入れ子のワークスペースの変更を除かない", 'directories = (".spec/plans", ".spec/journal", *self.nested[commit])', 'directories = (".spec/plans", ".spec/journal")', "PLAN-STATUS-SCOPE-004"),
    ("2.3", "入れ子のワークスペースを、どちらかにあれば除く", 'in_tree & in_work', 'in_tree | in_work', "PLAN-STATUS-SCOPE-003"),
    ("2.3", "入れ子のワークスペースを作業ツリーだけで決める", 'in_tree & in_work', 'in_work', "PLAN-STATUS-SCOPE-003"),
    ("2.3", "入れ子のワークスペースを記録のコミットだけで決める", 'in_tree & in_work', 'in_tree', "PLAN-STATUS-SCOPE-003"),
    ("2.3", "記録のコミットを解決できないとき、古くないとする", '        if changed is None:\n            return None\n        commit = ', '        if changed is None:\n            return False\n        commit = ', "PLAN-STATUS-EVIDENCE-002"),
    ("2.2", "記録のコミットに TASK が2つ以上あっても判定する", 'if len(before) != 1:\n            return None\n        own', 'if not before:\n            return None\n        own', "PLAN-STATUS-RANGE-001"),
    ("2.2", "末尾の / のない記録の置き場を当たりうるとする", 'record_dir = re.match(r"\\.spec/extensions/[^/]+/", path) or (', 'record_dir = re.match(r"\\.spec/extensions/[^/]+/", path) or None and (', "PLAN-STATUS-SCOPE-005"),
    ("2.2", "末尾の / のない記録の置き場を、.yaml でも置き場とみなす", 'and not path.endswith(".yaml") and not', 'and not', "PLAN-STATUS-SCOPE-005"),
    ("2.2", "末尾の / のない記録の置き場を、ファイルがあっても置き場とみなす", 'and not path.endswith(".yaml") and not (self.root / path).is_file()', 'and not path.endswith(".yaml")', "PLAN-STATUS-SCOPE-005"),
    ("2.4", "変えたパスが親のときに当てない", ' or p.startswith(f + "/")', '', "PLAN-STATUS-LINK-003"),
    ("2.4", "変えたパスが配下のときに当てない", ' or f.startswith(p + "/")', '', "PLAN-STATUS-PROTECT-004"),
    ("2.4", "パスを区切りで比べない", 'f.startswith(p + "/")', 'f.startswith(p)', "PLAN-STATUS-STALE-001"),
    ("2.4", "先がワークスペースのルートでも重ならないとする", 'p == "." or f == p', 'f == p', "PLAN-STATUS-LINK-003"),
    ("2.4", "関係するパスの実の位置を見ない", 'related, unresolved = self.widen(self.related_paths(task, self.docs) + self.related_paths(before[0][0], docs))', 'related, unresolved = self.related_paths(task, self.docs) + self.related_paths(before[0][0], docs), False', "PLAN-STATUS-LINK-003"),
    ("2.4", "外か循環のリンクがあっても古くないとする", 'return None if unresolved and not hit else hit', 'return hit', "PLAN-STATUS-LINK-003"),
    ("2.4", "外か循環のリンクがあれば、当たりがあっても判定しない", 'return None if unresolved and not hit else hit', 'return None if unresolved else hit', "PLAN-STATUS-LINK-003"),
    ("2.4", "途中のリンクの位置を見ない", 'return [*links, os.path.relpath(current, root)], True', 'return [os.path.relpath(current, root)], True', "PLAN-STATUS-LINK-003"),
    ("2.4", "保護するパスの実の位置を見ない", 'return self.widen(found + self.protected_at([], settings))[0]', 'return found + self.protected_at([], settings)', "PLAN-STATUS-LINK-002"),
    ("2.4", "検査の変更の範囲の実の位置を見ない", '        scope = self.widen(scope)[0]\n', '', "PLAN-STATUS-LINK-002"),
    ("3", "記録の BOM を認める", '        if raw.startswith(b"\\xef\\xbb\\xbf"):\n            return None\n        try:', '        raw = raw.removeprefix(b"\\xef\\xbb\\xbf")\n        try:', "PLAN-STATUS-VERIFY-004"),
    ("3", "記録のキーの重複を認める", ', object_pairs_hook=unique_keys', '', "PLAN-STATUS-REVIEW-001"),
    ("3", "記録のスキーマを見ない", 'return value if isinstance(value, dict) and validators()[schema].is_valid(value) else None', 'return value if isinstance(value, dict) else None', "PLAN-STATUS-VERIFY-002"),
    ("3", "記録のシンボリックリンクをたどる", 'return current if current.is_file() and not current.is_symlink() else None', 'return current if current.is_file() else None', "PLAN-STATUS-EVIDENCE-001"),
    ("3", "記録の置き場のシンボリックリンクをたどる", 'if current.is_symlink() or not current.is_dir():', 'if not current.is_dir():', "PLAN-STATUS-EVIDENCE-001"),
    ("3.1", "operation を見ない", 'value["operation"] != "verify" or ', '', "PLAN-STATUS-VERIFY-002"),
    ("3.1", "argv を見ない", ' or task_id not in value["argv"]', '', "PLAN-STATUS-VERIFY-002"),
    ("3.1", "exitCode を見ない", ' and value["exitCode"] != 0', ' and False', "PLAN-STATUS-VERIFY-004"),
    ("3.1", "rawResult の operation を見ない", 'raw.get("operation") != "verify" or ', '', "PLAN-STATUS-VERIFY-002"),
    ("3.1", "rawResult の status を見ない", ' or raw.get("status") != value["status"]', '', "PLAN-STATUS-VERIFY-002"),
    ("3.1", "revision のキーを見ない", 'set(revision) == {"commit", "dirty"}', '{"commit", "dirty"} <= set(revision)', "PLAN-STATUS-VERIFY-002"),
    ("3.1", "revision.commit を見ない", ' and revision["commit"] == commit', '', "PLAN-STATUS-VERIFY-002"),
    ("3.1", "role の違う記録を壊れたとする", '                continue\n            outdated = self.outdated(task, path, match.group(1))', '                broken |= value["role"] != "current_gate"\n                continue\n            outdated = self.outdated(task, path, match.group(1))', "PLAN-STATUS-VERIFY-004"),
    ("3.1", "role を見ない", 'value["role"] != "current_gate" or ', '', "PLAN-STATUS-VERIFY-004"),
    ("3.1", "dirty の記録も使う", ' or value["rawResult"]["revision"]["dirty"]', '', "PLAN-STATUS-VERIFY-004"),
    ("3.1", "subjectCommit を見ない", 'value["subjectCommit"] != commit or ', '', "PLAN-STATUS-VERIFY-005"),
    ("3.2", "証拠のパスを畳まない", 'position = posixpath.normpath(source)', 'position = source', "PLAN-STATUS-EVIDENCE-001"),
    ("3.2", "証拠のハッシュ値を見ない", 'file is None or hashlib.sha256(file.read_bytes()).hexdigest() != item["sha256"]', 'file is None', "PLAN-STATUS-EVIDENCE-001"),
    ("3.2", "証拠の古さを見ない", '"古い" if outdated else "集まっている"', '"集まっている"', "PLAN-STATUS-EVIDENCE-002"),
    ("3.2", "判定できない証拠を集まっているとする", '"判定できない" if outdated is None else ', '', "PLAN-STATUS-EVIDENCE-002"),
    ("3.2", "証拠の絶対パスを認める", ' or source.startswith("/") or ', ' or ', "PLAN-STATUS-EVIDENCE-003"),
    ("3.2", "証拠のスキームを認める", 're.match(r"[A-Za-z][A-Za-z0-9+.-]*:", source) or ', '', "PLAN-STATUS-EVIDENCE-003"),
    ("3.2", "証拠のコロンを、いつもスキームとみなす", 're.match(r"[A-Za-z][A-Za-z0-9+.-]*:", source)', '":" in source', "PLAN-STATUS-EVIDENCE-003"),
    ("3.2", "revalidated を評価しない", 'self.outdated_revalidated(task, path, item) if "revalidated" in item else self.outdated(task, path, item["subjectCommit"])', 'self.outdated(task, path, item["subjectCommit"])', "PLAN-STATUS-REVALIDATED-001"),
    ("3.2", "revalidated.checkedPaths の網羅を見ない", 'checked_ok = bool(hit_c0_c1) and hit_c0_c1 <= set(revalidated["checkedPaths"])', 'checked_ok = bool(hit_c0_c1)', "PLAN-STATUS-REVALIDATED-002"),
    ("3.2", "revalidated.checkedPaths をディレクトリ包含で許す", 'checked_ok = bool(hit_c0_c1) and hit_c0_c1 <= set(revalidated["checkedPaths"])', 'checked_ok = bool(hit_c0_c1) and all(any(overlaps(f, c) for c in revalidated["checkedPaths"]) for f in hit_c0_c1)', "PLAN-STATUS-REVALIDATED-003"),
    ("3.2", "revalidated で C0 が C1 の祖先か見ない", 'ancestor_ok = c0 != c1 and self.try_git("merge-base", "--is-ancestor", c0, c1) is not None', 'ancestor_ok = c0 != c1', "PLAN-STATUS-REVALIDATED-004"),
    ("3.2", "revalidated で C0..C1 の addresses 一致を見ない", 'addr_c0_c1_ok = addr0 == addr1', 'addr_c0_c1_ok = True', "PLAN-STATUS-REVALIDATED-005"),
    ("3.2", "revalidated で C1 以降の変更を見ない", 'if hit_after or addr1 != addr_now:', 'if addr1 != addr_now:', "PLAN-STATUS-REVALIDATED-006"),
    ("3.2", "revalidated で C0 の版の関係するパスを見ない", '+ self.related_paths(before0[0][0], docs0)\n            + self.related_paths(before1[0][0], docs1)', '+ self.related_paths(before1[0][0], docs1)', "PLAN-STATUS-REVALIDATED-007"),
    ("4", "最後の段階を今の段階とする", 'return next((phase["id"] for phase in plan["phases"] if "passed" not in phase), None)', 'return next((phase["id"] for phase in reversed(plan["phases"]) if "passed" not in phase), None)', "PLAN-STATUS-GATE-002"),
    ("4", "今の段階がないとき、最後の段階とする", 'if "passed" not in phase), None)\n\n\n# ----', 'if "passed" not in phase), plan["phases"][-1]["id"])\n\n\n# ----', "EXT-PLAN-UNAVAILABLE-006"),
    ("4", "review も止める条件とする", 'met = all(entry["result"] == PASSED for entry in conditions if entry["blocking"])', 'met = any(entry["blocking"] for entry in conditions) and all(entry["result"] == PASSED for entry in conditions)', "PLAN-STATUS-REVIEW-001"),
    ("4.1", "条件の変更の確認を行わない", 'met and not self.needs_confirmation(plan_id, plan, phase)', 'met', "PLAN-STATUS-GATE-004"),
    ("4.1", "Q0 と Q1 だけの段階の例外を認めない", 'return not ids or any(risk', 'return True or any(risk', "PLAN-STATUS-GATE-002"),
    ("4.1", "TASK が0件でも例外とする", 'return not ids or any(risk', 'return any(risk', "PLAN-STATUS-EXIT-001"),
    ("4.1", "基準版のその段階の TASK を見ない", 'ids |= members(docs, before, phase["id"])', 'pass', "PLAN-STATUS-GATE-009"),
    ("4.1", "消えた段階の TASK を見ない", 'ids |= members(docs, before, phase_id)', 'pass', "PLAN-STATUS-GATE-014"),
    ("4.1", "基準版の帯を見ない", 'for version in (self.docs, docs) for kind', 'for version in (self.docs,) for kind', "PLAN-STATUS-GATE-004"),
    ("4.1", "今の帯を見ない", 'for version in (self.docs, docs) for kind', 'for version in (docs,) for kind', "PLAN-STATUS-GATE-005"),
    ("4.1", "今の版の結び付けられない TASK を見ない", 'bound + self.unbound_tasks(version, plan_id, source, phase_id)}', 'bound + (self.unbound_tasks(version, plan_id, source, phase_id) if version is not self.docs else [])}', "PLAN-STATUS-GATE-038"),
    ("4.1", "基準版の結び付けられない TASK を見ない", 'bound + self.unbound_tasks(version, plan_id, source, phase_id)}', 'bound + (self.unbound_tasks(version, plan_id, source, phase_id) if version is self.docs else [])}', "PLAN-STATUS-GATE-009"),
    ("4.1", "exit の変更を判定できない段階を通す", 'if changed is None or not self.core:\n            return True', 'if changed is None:\n            return False\n        if not self.core:\n            return True', "PLAN-STATUS-GATE-021"),
    ("4.1", "Core の文書を読めなくても例外を認める", 'if changed is None or not self.core:\n            return True', 'if changed is None:\n            return True', "PLAN-STATUS-GATE-033"),
    ("4.1", "通過の記録がある段階も止める", 'if "passed" in phase or changed is False:', 'if changed is False:', "PLAN-STATUS-EXIT-001"),
    ("5", "まとめで stale を failed より先にする", 'for r in (FAILED, STALE, UNKNOWN) if', 'for r in (STALE, FAILED, UNKNOWN) if', "PLAN-STATUS-EVIDENCE-002"),
    ("5", "まとめで unknown を stale より先にする", 'for r in (FAILED, STALE, UNKNOWN) if', 'for r in (FAILED, UNKNOWN, STALE) if', "PLAN-STATUS-EVIDENCE-002"),
    ("5", "まとめで unknown を failed より先にする", 'for r in (FAILED, STALE, UNKNOWN) if', 'for r in (UNKNOWN, FAILED, STALE) if', "PLAN-STATUS-TASKS-001"),
    ("5", "段階の TASK が0件でも通す", 'return merge(results) if results else UNKNOWN', 'return merge(results)', "PLAN-STATUS-GATE-042"),
    ("5", "取りやめた TASK を完了とする", 'PASSED if task["status"] == "done" else FAILED', 'PASSED if task["status"] in ("done", "cancelled") else FAILED', "PLAN-STATUS-TASKS-001"),
    ("5", "tasks の ids の指定の状態を見ない", 'PASSED if found[0][0]["status"] == value["status"] else FAILED)', 'PASSED if found[0][0]["status"] == "done" else FAILED)', "PLAN-STATUS-TASKS-001"),
    ("5", "spec の文書がないことを failed とする", 'return UNKNOWN if len(found) != 1 else PASSED', 'return FAILED if not found else UNKNOWN if len(found) > 1 else PASSED', "PLAN-STATUS-SPEC-001"),
    ("5", "phase の条件で、PLAN の重複を認める", 'if len(usable) == 1 else []', 'if usable else []', "PLAN-STATUS-PHASE-001"),
    ("5", "phase の条件で、値を使えない PLAN も読む", 'if name == value["plan"] and ok]', 'if name == value["plan"] and data and "phases" in data]', "PLAN-STATUS-PHASE-001"),
    ("5", "phase の条件で、段階がないことを failed とする", 'return UNKNOWN if not target else PASSED if "passed" in target[0] else FAILED', 'return PASSED if target and "passed" in target[0] else FAILED', "PLAN-STATUS-PHASE-001"),
    ("5", "manual の条件の文を見ない", 'any(entry["condition"] == value for entry in answers)', 'bool(answers)', "PLAN-STATUS-MANUAL-001"),
    ("5", "check: clean をいつも通す", '{"check": check, "lint": lint, "review": PASSED}', '{"check": PASSED, "lint": lint, "review": PASSED}', "PLAN-STATUS-CORE-FAILED-002"),
    ("5", "lint: clean をいつも通す", '{"check": check, "lint": lint, "review": PASSED}', '{"check": check, "lint": PASSED, "review": PASSED}', "PLAN-STATUS-CORE-FAILED-002"),
    ("5", "lint: clean が警告でも落ちる", 'any(d["severity"] == "error" for d in diagnostics if d["code"] not in CONFIRM_RULES)', 'bool(diagnostics)', "PLAN-STATUS-EXIT-001"),
    ("5", "基準版を使えないときの check を failed とする", 'PASSED if core else UNKNOWN if not base_usable else FAILED', 'PASSED if core else FAILED', "PLAN-STATUS-CORE-FAILED-002"),
    ("5.1", "新しい失敗があっても、通過があれば通す", 'if False in fresh:', 'if fresh and True not in fresh:', "PLAN-STATUS-VERIFY-001"),
    ("5.1", "古い記録が1件でもあれば stale とする", '        if fresh:\n', '        if fresh and not old:\n', "PLAN-STATUS-VERIFY-004"),
    ("5.1", "壊れた記録をないものとする", 'return UNKNOWN if broken else PASSED', 'return PASSED', "PLAN-STATUS-VERIFY-004"),
    ("5.1", "壊れた記録を古い記録より先に見る", 'return STALE if old else UNKNOWN', 'return STALE if old and not broken else UNKNOWN', "PLAN-STATUS-VERIFY-004"),
    ("5.1", "壊れた記録を失敗より先に見る", 'if False in fresh:', 'if False in fresh and not broken:', "PLAN-STATUS-VERIFY-004"),
    ("5.1", "警告付きの通過を失敗とする", 'fresh.append(value["status"] in ("passed", "passed_with_warnings"))', 'fresh.append(value["status"] == "passed")', "PLAN-STATUS-VERIFY-001"),
    ("5.1", "古さを判定できない記録を新しいとする", 'elif outdated is False:', 'else:', "PLAN-STATUS-SCOPE-004"),
    ("5.2", "帯のない TASK を Q0 とする", '        if band is None:\n            return UNKNOWN\n', '        band = band or "Q0"\n', "PLAN-STATUS-QUALITY-001"),
    ("5.2", "Q0 で check と lint を見ない", 'results = [] if in_lint else [check, lint]', 'results = []', "PLAN-STATUS-UNBOUND-001"),
    ("5.2", "Q0 でも verify を見る", '        if band == "Q0":\n            return merge(results)\n', '', "PLAN-STATUS-QUALITY-001"),
    ("5.2", "Q1 でも品質計画とレビューを見る", 'if band == "Q1":', 'if False:', "PLAN-STATUS-QUALITY-001"),
    ("5.2", "Q2 で verify を見ない", '        results.append(self.verify(task, path))\n        if band == "Q1":\n            return merge(results)\n', '        if band == "Q1":\n            return merge([*results, self.verify(task, path)])\n', "PLAN-STATUS-QUALITY-001"),
    ("5.2", "planningStatus を見ない", 'plan["planningStatus"] == "proposed" and ', '', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "品質計画の帯を見ない", ' and not lower(plan["risk"]["band"])', '', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "レビューの帯を見ない", 'results.append(UNKNOWN if lower(review["riskBand"]) else PASSED)', 'results.append(PASSED)', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "レビューの帯を独立性より先に見る", 'if not independence["independent"] or independence["implementationRunId"] == independence["reviewRunId"]:', 'if (not independence["independent"] or independence["implementationRunId"] == independence["reviewRunId"]) and not lower(review["riskBand"]):', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "レビューの独立性を見ない", 'if not independence["independent"] or independence["implementationRunId"] == independence["reviewRunId"]:', 'if False:', "PLAN-REGRESSION-001"),
    ("5.2", "帯が null の品質計画とレビューを通す", 'return value is None or BANDS', 'return value is not None and BANDS', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "帯が等しくても低いとする", 'BANDS.index(value) < BANDS.index(band)', 'BANDS.index(value) <= BANDS.index(band)', "PLAN-STATUS-EVIDENCE-001"),
    ("5.2", "required の証拠が0件でも通す", '        if not required:\n            return UNKNOWN\n', '', "PLAN-STATUS-QUALITY-001"),
    ("5.2", "required でない証拠も求める", 'for item in plan["evidencePlan"] if item["priority"] == "required"}', 'for item in plan["evidencePlan"]}', "PLAN-STATUS-EVIDENCE-001"),
    ("5.2", "集まっていない証拠を unknown とする", 'if name in judged), FAILED))', 'if name in judged), UNKNOWN))', "PLAN-STATUS-EVIDENCE-001"),
    ("5.2", "古い証拠を、集まっている証拠より先に見る", '(("集まっている", PASSED), ("古い", STALE),', '(("古い", STALE), ("集まっている", PASSED),', "PLAN-STATUS-EVIDENCE-002"),
    ("5.3", "レビューの決定で人の確認を求めない", '(review is not None and review["decision"] in ("not_ready", "unknown")) or ', '', "PLAN-STATUS-HUMAN-001"),
    ("5.3", "決定が unknown のレビューで人の確認を求めない", 'in ("not_ready", "unknown")) or', 'in ("not_ready",)) or', "PLAN-STATUS-HUMAN-001"),
    ("5.3", "検査の変更で人の確認を求めない", ' or bool(self.check_changes(task))\n        if not in_lint', '\n        if not in_lint', "PLAN-STATUS-HUMAN-001"),
    ("5.3", "通過の記録があっても人の確認を求める", 'if not in_lint and needs_human and not passed:', 'if not in_lint and needs_human:', "PLAN-STATUS-HUMAN-001"),
    ("6.1", ".spec/bitz.yaml を保護しない", 'found = [".spec/bitz.yaml", ".github/workflows/"]', 'found = [".github/workflows/"]', "PLAN-STATUS-PROTECT-001"),
    ("6.1", ".github/workflows/ を保護しない", 'found = [".spec/bitz.yaml", ".github/workflows/"]', 'found = [".spec/bitz.yaml"]', "PLAN-STATUS-PROTECT-004"),
    ("6.1", "承認していない文書の試験も保護する", ' and data.get("status") == "approved":', ':', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "TECH の試験を保護しない", 'kind in ("requirements", "technical") and data.get("status")', 'kind == "requirements" and data.get("status")', "PLAN-STATUS-PROTECT-001"),
    ("6.1", "REQ の試験を保護しない", 'kind in ("requirements", "technical") and data.get("status")', 'kind == "technical" and data.get("status")', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "保護するパスを今の版だけで決める", '[self.docs] + ([self.documents_at(self.base)] if self.base else [])', '[self.docs]', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "保護するパスを基準版だけで決める", '[self.docs] + ([self.documents_at(self.base)] if self.base else [])', '([self.documents_at(self.base)] if self.base else [])', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "今の版の設定を見ない", 'settings.append((self.root / CONFIG).read_bytes())', 'pass', "PLAN-STATUS-PROTECT-008"),
    ("6.1", "基準版の設定を見ない", 'settings += self.settings_at(self.base)', 'pass', "PLAN-STATUS-PROTECT-007"),
    ("6.1", "スキーマに合わない設定も使う", 'if isinstance(config, dict) and validators()["config.schema.json"].is_valid(config):', 'if isinstance(config, dict):', "PLAN-STATUS-PROTECT-008"),
    ("6.1", ".spec/extensions 自身の変更を見ない", ' or name in (".spec", ".spec/extensions")', '', "PLAN-STATUS-PROTECT-009"),
    ("6.1", ".spec/extensions/ の直下の YAML を保護しない", 'direct = re.fullmatch(r"\\.spec/extensions/[^/]+\\.yaml", name) or name in', 'direct = name in', "PLAN-STATUS-PROTECT-007"),
    ("6.2", "--base を使わない", 'self.resolve(base or "HEAD") if base_usable', 'self.resolve("HEAD") if base_usable', "PLAN-STATUS-HUMAN-001"),
    ("6.2", "保護するパスに当たるかを見ない", 'if self.is_protected(name) and any(overlaps', 'if any(overlaps', "PLAN-REGRESSION-001"),
    ("6.2", "TASK の範囲に当たるかを見ない", 'if self.is_protected(name) and any(overlaps(name, path) for path in scope)]', 'if self.is_protected(name)]', "PLAN-STATUS-PROTECT-009"),
    ("6.2", "今の版の範囲を見ない", 'scope = self.related_paths(task, self.docs)\n', 'scope = []\n', "PLAN-STATUS-PROTECT-011"),
    ("6.2", "今の版の範囲を changes だけとする", 'scope = self.related_paths(task, self.docs)\n', 'scope = list(task.get("changes") or [])\n', "PLAN-STATUS-PROTECT-012"),
    ("6.2", "基準版の範囲を見ない", '        if len(before) == 1:\n            scope += self.related_paths(before[0], docs)\n', '', "PLAN-STATUS-LINK-002"),
    ("6.2", "基準版の範囲を changes だけとする", 'scope += self.related_paths(before[0], docs)', 'scope += before[0].get("changes") or []', "PLAN-STATUS-PROTECT-012"),
    ("6.2", "基準版の TASK の範囲を今の文書で求める", 'scope += self.related_paths(before[0], docs)', 'scope += self.related_paths(before[0], self.docs)', "PLAN-STATUS-PROTECT-012"),
    ("6.2", "基準版に2つある TASK の範囲も見る", '        if len(before) == 1:\n            scope += self.related_paths(before[0], docs)\n', '        for old in before:\n            scope += self.related_paths(old, docs)\n', "PLAN-STATUS-PROTECT-011"),
    ("6.2", "対象でない段階の exit の変更も見る", 'if "passed" not in phase and phase["id"] != current:\n            return False', 'if False:\n            return False', "PLAN-STATUS-EXIT-001"),
    ("6.2", "通過の記録がある段階の exit の変更を見ない", 'if "passed" not in phase and phase["id"] != current:\n            return False', 'if phase["id"] != current:\n            return False', "PLAN-CHECK-CHANGED-008"),
    ("6.2", "基準版を使えないとき、exit の変更がないとする", 'if not self.base_usable:\n            return None', 'if not self.base_usable:\n            return False', "PLAN-STATUS-CORE-FAILED-002"),
    ("6.2", "基準版が空で Core の文書を読めないとき、判定できないとする", 'if self.base is None:\n            return False', 'if self.base is None:\n            return False if self.core else None', "PLAN-STATUS-GATE-046"),
    ("6.2", "1（同じ段階の exit の変更）を見ない", 'if any(old["id"] == phase["id"] and old["exit"] != phase["exit"] for old in before["phases"]):', 'if False:', "PLAN-STATUS-GATE-002"),
    ("6.2", "2（段階が消えたこと）を見ない", 'if gone and phase["id"] ==', 'if False and phase["id"] ==', "PLAN-STATUS-GATE-014"),
    ("6.2", "2で、今の段階がないときに最後の段階を見ない", '(current or plan["phases"][-1]["id"])', 'current', "PLAN-CHECK-CHANGED-008"),
    ("6.2", "2で、足した段階も変更とする", 'gone = {old["id"] for old in before["phases"]} - {new["id"] for new in plan["phases"]}', 'gone = {old["id"] for old in before["phases"]} ^ {new["id"] for new in plan["phases"]}', "PLAN-CHECK-CHANGED-008"),
    ("6.2", "2を、すべての対象の段階に当てる", 'if gone and phase["id"] == (current or plan["phases"][-1]["id"]):', 'if gone:', "PLAN-STATUS-GATE-045"),
    ("6.2", "3（TASK に当たる exit の変更）を見ない", 'return any(self.moved_from_other_exit(task, plan_id, phase) for task in tasks)', 'return False', "PLAN-CHECK-CHANGED-010"),
    ("6.2", "3で、段階に結び付けられない TASK を見ない", ' + self.unbound_tasks(self.docs, plan_id, plan, phase["id"])\n        return any(', '\n        return any(', "PLAN-STATUS-GATE-038"),
    ("6.2", "3で、基準版の拡張のフィールドの誤りがある TASK を属さないとする", 'if kind == "tasks" and data.get("id") == task["id"]]\n        if len(before) != 1:\n            return False', 'if kind == "tasks" and data.get("id") == task["id"]]\n        if len(before) != 1 or not valid_task(before[0]):\n            return False', "PLAN-STATUS-GATE-042"),
    ("6.2", "3で、同じ PLAN の別の段階を見ない", '(old_plan, old_phase) == (plan_id, phase["id"])', 'old_plan == plan_id', "PLAN-STATUS-GATE-042"),
    ("6.2", "3で、別の PLAN を見ない", '(old_plan, old_phase) == (plan_id, phase["id"])', '(old_plan != plan_id or old_phase == phase["id"])', "PLAN-CHECK-CHANGED-010"),
    ("6.2", "3で、exit が同じでも当てる", 'old["id"] == old_phase and old["exit"] != phase["exit"]', 'old["id"] == old_phase', "PLAN-CHECK-CHANGED-010"),
    ("6.2", "値を使えない基準版の PLAN も比べる", 'return found[0] if len(found) == 1 and usable_plan(found[0]) else None', 'return found[0] if len(found) == 1 and found[0] and "phases" in found[0] else None', "PLAN-CHECK-CHANGED-002"),
    ("6.2", "基準版に2つある PLAN の最初を比べる", 'return found[0] if len(found) == 1 and usable_plan(found[0]) else None', 'return found[0] if found and usable_plan(found[0]) else None', "PLAN-CHECK-CHANGED-002"),
    ("6.2", "Core の文書を読めないとき、3をなしとする", '        if not self.core:\n            return None\n        # 3.', '        if not self.core:\n            return False\n        # 3.', "PLAN-STATUS-GATE-045"),
    ("6.2", "Core の文書を読めないとき、1と2も見ない", '        before = self.base_plan(plan_id)\n        if before is not None:\n            # 1.', '        if not self.core:\n            return None\n        before = self.base_plan(plan_id)\n        if before is not None:\n            # 1.', "PLAN-STATUS-GATE-033"),
    ("7", "active でない PLAN にも PLAN-REGRESSION を出す", 'if active and "passed" in phase:\n                    judged', 'if "passed" in phase:\n                    judged', "PLAN-CHECK-CHANGED-016"),
    ("7", "PLAN-CHECK-CHANGED を、今の版が active の PLAN だけに出す", 'watched = active or (before is not None and before["status"] == "active")', 'watched = active', "PLAN-CHECK-CHANGED-015"),
    ("7", "PLAN-CHECK-CHANGED を、どの状態の PLAN にも出す", 'watched = active or (before is not None and before["status"] == "active")', 'watched = True', "PLAN-CHECK-CHANGED-017"),
    ("7", "PLAN-REGRESSION を、通過の記録がない段階にも出す", 'if active and "passed" in phase:\n                    judged', 'if active:\n                    judged', "PLAN-REGRESSION-002"),
    ("7", "PLAN-REGRESSION で stale を見ない", 'in_lint=True) in (FAILED, STALE)', 'in_lint=True) in (FAILED,)', "PLAN-REGRESSION-001"),
    ("7", "PLAN-REGRESSION を unknown でも出す", 'in_lint=True) in (FAILED, STALE)', 'in_lint=True) != PASSED', "PLAN-REGRESSION-002"),
    ("7", "PLAN-REGRESSION で manual の条件も見る", '("tasks", "spec", "verify", "quality", "phase")]\n                    if any(self.condition(plan_id, plan, phase, item, in_lint=True) in (FAILED, STALE)', '("tasks", "spec", "verify", "quality", "phase", "manual")]\n                    if any(self.condition(plan_id, plan, phase, item, in_lint=True) in (FAILED, STALE) or "manual" in item and self.condition(plan_id, plan, phase, item) != PASSED', "PLAN-STATUS-MANUAL-001"),
    ("7", "PLAN-CHECK-CHANGED を、通過の記録がある段階に出さない", 'if watched and ("passed" in phase or phase["id"] == current_phase(plan)):', 'if watched and phase["id"] == current_phase(plan):', "PLAN-CHECK-CHANGED-008"),
    ("7", "PLAN-CHECK-CHANGED を、今の段階に出さない", 'if watched and ("passed" in phase or phase["id"] == current_phase(plan)):', 'if watched and "passed" in phase:', "PLAN-STATUS-GATE-002"),
    ("7", "PLAN-CHECK-CHANGED を、対象でない段階にも出す", 'if watched and ("passed" in phase or phase["id"] == current_phase(plan)):', 'if watched:', "PLAN-CHECK-CHANGED-002"),
    ("7", "PLAN-CHECK-CHANGED で検査の変更を見ない", 'if changed or self.exit_changed(plan_id, plan, phase):', 'if self.exit_changed(plan_id, plan, phase):', "PLAN-STATUS-PROTECT-009"),
    ("7", "PLAN-CHECK-CHANGED で exit の変更を見ない", 'if changed or self.exit_changed(plan_id, plan, phase):', 'if changed:', "PLAN-STATUS-GATE-002"),
    ("7", "PLAN-CHECK-CHANGED を、exit の変更を判定できないときも出す", 'if changed or self.exit_changed(plan_id, plan, phase):', 'if changed or self.exit_changed(plan_id, plan, phase) is not False:', "PLAN-STATUS-CORE-FAILED-002"),
    ("8.1", "検査の変更を判定できないとき、空の配列とする", ' for name in self.check_changes(task)] if self.base_usable else None', ' for name in self.check_changes(task)]', "PLAN-STATUS-CORE-FAILED-002"),
    ("8.1", "解決済みの指摘も数える", 'sum(not finding["resolved"] for finding in value["findings"])', 'len(value["findings"])', "PLAN-STATUS-REVIEW-001"),
    ("8.1", "PLAN の重複を見ない", 'if len(files) != 1 or not files[0][3]:', 'if not files or not files[0][3]:', "EXT-PLAN-UNAVAILABLE-003"),
    ("8.2", "active でない PLAN の着手できる TASK を出す", 'if plan["status"] != "active" or current is None:', 'if current is None:', "PLAN-STATUS-SPEC-001"),
    ("8.2", "open でない TASK も着手できるとする", 'if task["status"] == "open" and not self.waiting(task)]', 'if not self.waiting(task)]', "PLAN-STATUS-DISPLAY-001"),
    ("8.2", "requires の TASK を見ない", 'if task["status"] == "open" and not self.waiting(task)]', 'if task["status"] == "open"]', "PLAN-NEXT-001"),
    ("8.2", "requires の取りやめた TASK を済んだとする", 'if status != "done":', 'if status not in ("done", "cancelled"):', "PLAN-NEXT-001"),
    ("8.2", "requires の TASK でない ID も見る", 'for name in sorted({v for v in (task.get("relations") or {}).get("requires") or [] if TASK_ID.fullmatch(v)}):', 'for name in sorted({v for v in (task.get("relations") or {}).get("requires") or []}):', "PLAN-NEXT-001"),
    ("8.2", "requires を書いた順に並べる", 'for name in sorted({v for v in (task.get("relations") or {}).get("requires") or [] if TASK_ID.fullmatch(v)}):', 'for name in [v for v in (task.get("relations") or {}).get("requires") or [] if TASK_ID.fullmatch(v)]:', "PLAN-NEXT-017"),
    ("8.2", "requires を数の順に並べる", 'for name in sorted({v for v in (task.get("relations") or {}).get("requires") or [] if TASK_ID.fullmatch(v)}):', 'for name in sorted({v for v in (task.get("relations") or {}).get("requires") or [] if TASK_ID.fullmatch(v)}, key=lambda v: int(v[5:])):', "PLAN-NEXT-017"),
    ("8.2", "requires の状態をいつも open とする", 'found.append({"id": name, "status": status})', 'found.append({"id": name, "status": "open"})', "PLAN-NEXT-017"),
    ("8.2", "nextTasks が空でなくても理由を返す", '        if self.next_tasks(plan_id, plan):\n            return None\n', '', "PLAN-NEXT-018"),
    ("8.2", "理由で、PLAN の status を Core の check より先に見る", '        if not self.core:\n            return "core-check-failed"\n        if plan["status"] != "active":\n            return "plan-not-active"\n', '        if plan["status"] != "active":\n            return "plan-not-active"\n        if not self.core:\n            return "core-check-failed"\n', "PLAN-NEXT-008"),
    ("8.2", "理由で、段階の通過を Core の check より先に見る", '        if not self.core:\n            return "core-check-failed"\n', '        if current is None:\n            return "all-phases-passed"\n        if not self.core:\n            return "core-check-failed"\n', "PLAN-NEXT-009"),
    ("8.2", "理由で、段階の通過を PLAN の status より先に見る", '        if plan["status"] != "active":\n            return "plan-not-active"\n', '        if current is None:\n            return "all-phases-passed"\n        if plan["status"] != "active":\n            return "plan-not-active"\n', "PLAN-NEXT-010"),
    ("8.2", "no-tasks を、結び付けられない TASK もない場合だけとする", '        if not statuses:\n', '        if not statuses and not self.unbound_with_paths(plan_id, plan, current):\n', "PLAN-NEXT-012"),
    ("8.2", "tasks-done で、結び付けられない TASK を見ない", ' and not self.unbound_with_paths(plan_id, plan, current):\n            return "tasks-done"', ':\n            return "tasks-done"', "PLAN-NEXT-016"),
    ("8.2", "tasks-done で、ほかの段階の結び付けられない TASK も見る", ' and not self.unbound_with_paths(plan_id, plan, current):\n            return "tasks-done"', ' and all(valid_task(data) for kind, data, _ in self.docs if kind == "tasks"):\n            return "tasks-done"', "PLAN-NEXT-013"),
    ("8.2", "取りやめた TASK があっても tasks-done とする", 'if set(statuses) == {"done"}', 'if "open" not in statuses', "PLAN-NEXT-014"),
    ("8.2", "tasks-closed で、結び付けられない open の TASK を待つものとする", 'return "tasks-closed" if "open" not in statuses else', 'return "tasks-closed" if "open" not in statuses + [task["status"] for task, _ in self.unbound_with_paths(plan_id, plan, current)] else', "PLAN-NEXT-015"),
    ("8.2", "active でない PLAN でも otherTasks を並べる", 'if not self.core or plan["status"] != "active" or current is None:', 'if not self.core or current is None:', "PLAN-NEXT-003"),
    ("8.2", "otherTasks に、結び付けられない TASK を並べない", 'for task, path in self.unbound_with_paths(plan_id, plan, current):\n            reason', 'for task, path in []:\n            reason', "PLAN-NEXT-012"),
    ("8.2", "otherTasks に、ほかの段階の結び付けられない TASK も並べる", 'for task, path in self.unbound_with_paths(plan_id, plan, current):\n            reason', 'for task, path in self.unbound_with_paths(plan_id, plan, current) + [(d, p) for kind, d, p in self.docs if kind == "tasks" and not valid_task(d) and d.get("x-phase") == plan["phases"][-1]["id"] != current]:\n            reason', "PLAN-NEXT-018"),
    ("8.2", "結び付けられない TASK で、PLAN にない段階を、フィールドの誤りより先に見る", 'reason = "phase-unknown" if valid_task(task) else "invalid-extension"', 'reason = "invalid-extension" if task.get("x-phase") in [phase["id"] for phase in plan["phases"]] else "phase-unknown"', "PLAN-NEXT-018"),
    ("8.2", "結び付けられない TASK で、status を先に見る", 'reason = "phase-unknown" if valid_task(task) else "invalid-extension"', 'reason = task["status"] if task["status"] != "open" else "phase-unknown" if valid_task(task) else "invalid-extension"', "PLAN-NEXT-018"),
    ("8.2", "otherTasks に、着手できる TASK も並べる", '            if path not in ready:\n', '            if True:\n', "PLAN-NEXT-018"),
    ("8.2", "nextTasks が空のときだけ otherTasks を並べる", '            if path not in ready:\n', '            if not ready:\n', "PLAN-NEXT-018"),
    ("8.2", "otherTasks に、done の TASK を並べない", '            if path not in ready:\n', '            if path not in ready and task["status"] != "done":\n', "PLAN-NEXT-013"),
    ("8.2", "requires-open でない TASK にも requires を並べる", '"requires": [] if closed else self.waiting(task)', '"requires": self.waiting(task)', "PLAN-NEXT-018"),
    ("8.2", "結び付けられない TASK にも requires を並べる", '"reason": reason, "requires": []', '"reason": reason, "requires": self.waiting(task)', "PLAN-NEXT-018"),
    ("8.2", "otherTasks をパスの順に並べる", 'key=lambda entry: (entry["id"], entry["path"]))', 'key=lambda entry: entry["path"])', "PLAN-NEXT-018"),
    ("8.2", "otherTasks を ID の数の順に並べる", 'key=lambda entry: (entry["id"], entry["path"]))', 'key=lambda entry: int(entry["id"][5:]))', "PLAN-NEXT-017"),
    ("8.3", "訂正をそのまま表示する", 'if state in (None, "訂正", "再確認") else state', 'if state in (None, "再確認") else state', "PLAN-STATUS-DISPLAY-001"),
    ("8.3", "再確認をそのまま表示する", 'if state in (None, "訂正", "再確認") else state', 'if state in (None, "訂正") else state', "PLAN-STATUS-DISPLAY-002"),
    ("8.3", "再確認を状態を持つ記録として数えない", '("進行中", "停止", "完了待ち", "訂正", "再確認")', '("進行中", "停止", "完了待ち", "訂正")', "PLAN-STATUS-DISPLAY-002"),
    ("8.3", "最初の記録の状態を表示する", '                    state = match.group(1).strip()\n', '                    state = state or match.group(1).strip()\n', "PLAN-STATUS-DISPLAY-001"),
    ("8.3", "語彙にない状態も数える", ' and match.group(1).strip() in ("進行中", "停止", "完了待ち", "訂正", "再確認"):', ':', "PLAN-STATUS-DISPLAY-001"),
    ("8.3", "完了した TASK に JOURNAL の状態を表示する", '        if task["status"] != "open":\n            return {"done": "完了", "cancelled": "取りやめ"}[task["status"]]\n', '', "PLAN-STATUS-DISPLAY-001"),
    ("07 §2", "PLAN-PASS-BY の違反で PLAN を使えなくする", 'if any(error.schema.get("x-diagnostic") != "PLAN-PASS-BY" for error in errors):', 'if any(True for _ in errors):', "EXT-PLAN-UNAVAILABLE-006"),
    ("07 §2", "段階の ID の重複を認める", 'return len(set(names)) == len(names) and all(', 'return all(', "PLAN-STATUS-PHASE-002"),
    ("07 §2", "通過の日付の実在を見ない", ' and all(real_date(p["passed"]["at"]) for p in data["phases"] if "passed" in p)', '', "PLAN-STATUS-PHASE-002"),
    ("01 §4.3", "今の版の Core の文書の BOM を除かない", 'data = frontmatter(path.read_bytes(), strip_bom=True)', 'data = frontmatter(path.read_bytes(), strip_bom=False)', "PLAN-STATUS-RANGE-004"),
    ("01 §4.3", "コミットの版の Core の文書の BOM を除かない", 'frontmatter(self.blob(blob), strip_bom=True)', 'frontmatter(self.blob(blob), strip_bom=False)', "PLAN-STATUS-RANGE-004"),
    ("10 §3.1", "始まりの版を、active でない最初の版とする", 'if version["status"] == "active")', "if True)", "PLAN-PASS-EXIT-002"),
    ("10 §3.1", "draft に戻した版も、後の版とする", 'if v["status"] != "draft" and not self.descends(self.activated, c)]', "if not self.descends(self.activated, c)]", "PLAN-PASS-EXIT-002"),
    ("10 §3.1", "後の版を active の版だけとする", 'if v["status"] != "draft" and not self.descends(self.activated, c)]', 'if v["status"] == "active" and not self.descends(self.activated, c)]', "PLAN-PASS-EXIT-003"),
    ("10 §3.1", "最初の段階の通過を、後の段階の始まりとする", 'previous = self.plan["phases"][index - 1]', 'previous = self.plan["phases"][0]', "PLAN-PASS-START-004"),
    ("10 §3.1", "いつも active になったコミットから見る", '        if index:\n            previous', '        if False:\n            previous', "PLAN-PASS-START-001"),
    ("10 §3.1", "passed.commit の書き換えを見ない", "all(value == commit for _, value in recorded) and ", "", "PLAN-PASS-START-006"),
    ("10 §3.1", "字句に合わない passed.commit も解決して始まりとする", "known = COMMIT_ID.fullmatch(commit) and self.evaluation.resolve(commit) == commit and", "known = self.evaluation.resolve(commit) and", "PLAN-PASS-START-007"),
    ("10 §3.2", "条件を、始まりと今の版だけで比べる", 'for commit, version in self.later:\n            for phase', 'for commit, version in (self.later[0], self.later[-1]):\n            for phase', "PLAN-PASS-EXIT-001"),
    ("10 §3.2", "条件の履歴を、段階の始まりから見る", 'for commit, version in self.later:\n            for phase', 'for commit, version in [(c, v) for c, v in self.later if not self.descends(self.since, c)]:\n            for phase', "PLAN-PASS-EXIT-004"),
    ("10 §3.2", "ほかの段階の条件も見る", 'if phase["id"] == self.phase["id"] and (not found', "if (not found", "PLAN-PASS-EXIT-011"),
    ("10 §3.2", "消えた段階を、始まりの前の版でも数える", "versions += [version for commit, version in self.later if not self.descends(self.since, commit)]", "versions += [version for _, version in self.later]", "PLAN-PASS-EXIT-008"),
    ("10 §3.2", "消えた段階を、始まりの版でだけ見る", "versions += [version for commit, version in self.later if not self.descends(self.since, commit)]", "pass", "PLAN-PASS-EXIT-006"),
    ("10 §3.2", "消えた段階を、始まりの版で見ない", "versions = [at_start or self.later[0][1]]", "versions = []", "PLAN-PASS-EXIT-009"),
    ("10 §3.2", "始まりの版の PLAN を読めなければ、active になった版を代わりに見ない", 'versions = [at_start or self.later[0][1]]', 'versions = [at_start] if at_start else []', "PLAN-PASS-EXIT-016"),
    ("10 §3.2", "消えた段階を文字列の順に並べる", "return sorted(gone, key=lambda name: int(name[1:]))", "return sorted(gone)", "PLAN-PASS-EXIT-007"),
    ("10 §3.2", "置き換えた PLAN を、後の段階でも繰り返す", "if self.parent is None or repeated:", "if self.parent is None:", "PLAN-PASS-EXIT-014"),
    ("10 §3.2", "置き換えた PLAN を、前の段階を X 自身で通過した場合に繰り返す", "(self.since == self.activated or self.descends(self.since, self.activated))", "self.descends(self.since, self.activated)", "PLAN-PASS-EXIT-018"),
    ("10 §3.2", "置き換えた PLAN を、始まりが X からのときだけ見る", "if self.parent is None or repeated:", "if self.parent is None or not self.from_activated:", "PLAN-PASS-EXIT-013"),
    ("10 §3.2", "active でなかった PLAN も置き換えたとする", 'if usable_plan(data) and data["status"] == "active" and name not in here', "if usable_plan(data) and name not in here", "PLAN-PASS-EXIT-012"),
    ("10 §3.2", "残っている PLAN も置き換えたとする", 'data["status"] == "active" and name not in here}', 'data["status"] == "active"}', "PLAN-PASS-EXIT-012"),
    ("10 §3.3", "間のコミットを見ず、始まりとの差だけを見る", 'names = b"".join(self.diff("--root", "-c", "--no-commit-id", commit) for commit in between)', 'names = b""', "PLAN-PASS-CHECK-001"),
    ("10 §3.3", "active にしたコミット自身を見ない（親との差も見ない）", "start = self.parent if at_x else self.since", "between, start = between[: len(between) - at_x], self.since", "PLAN-PASS-CHECK-002"),
    ("10 §3.3", "前の段階を X 自身で通過した場合に、X 自身の変更を繰り返す", "        at_x = self.from_activated\n", "        at_x = self.since == self.activated\n", "PLAN-PASS-START-005"),
    ("10 §3.3", "親のないコミットの木を見ない", 'self.diff("--root", "-c",', 'self.diff("-c",', "PLAN-PASS-EXIT-015"),
    ("10 §3.3", "使った記録のコミットを見ない", "used = sorted(self.used_commits())", "used = []", "PLAN-PASS-CHECK-004"),
    ("10 §3.3", "通過した記録だけを使った記録とする", "for commit in self.evaluation.verify_records(task, path)[1]}", "for commit in self.evaluation.verify_records(task, path)[1] if self.evaluation.verify(task, path) == PASSED}", "PLAN-PASS-CHECK-008"),
    ("10 §3.3", "verify の ids の TASK の記録を見ない", "for task, path in self.tasks + others for commit", "for task, path in self.tasks for commit", "PLAN-PASS-CHECK-007"),
    ("10 §3.3", "tasks の ids の TASK の記録も見る", 'for item in self.phase["exit"] if "verify" in item for i in item["verify"].get("ids") or []]', 'for item in self.phase["exit"] for value in item.values() if isinstance(value, dict) for i in value.get("ids") or []]', "PLAN-PASS-CHECK-006"),
    ("10 §3.3", "レビューの証拠のコミットを見ない", 'for item in review["collectedEvidence"] if review else []:\n                if self', 'for item in []:\n                if self', "PLAN-PASS-CHECK-005"),
    ("10 §3.3", "集まっていない証拠のコミットも見る", 'if self.evaluation.evidence(task, path, item) == "集まっている":', "if True:", "PLAN-PASS-CHECK-006"),
    ("10 §3.3", "名前の変更の元を見ない", 'options = ("-r", "--name-only", "--no-renames",', 'options = ("-r", "--name-only", "--find-renames",', "PLAN-PASS-CHECK-021"),
    ("10 §3.3", "ワークスペースの外のパスを除かない", '{os.fsdecode(name)[len(prefix) :] for name in names.split(b"\\0") if name and os.fsdecode(name).startswith(prefix)}', '{os.fsdecode(name).removeprefix(prefix) for name in names.split(b"\\0") if name}', "PLAN-PASS-VIEW-010"),
    ("10 §3.3", "保護するパスを、対象のコミットの版で見ない", "protected_paths((self.head, *before))", "protected_paths((*before,))", "PLAN-PASS-CHECK-016"),
    ("10 §3.3", "保護するパスを、対象のコミットの版だけで見る", "protected_paths((self.head, *before))", "protected_paths((self.head,))", "PLAN-PASS-CHECK-015"),
    ("10 §3.3", "active のコミットの親の版を見ない", "before.add(self.parent)", "pass", "PLAN-PASS-CHECK-017"),
    ("10 §3.3", "使った記録のコミットの版を見ない", "{self.since, *used, *between}", "{self.since, *between}", "PLAN-PASS-CHECK-018"),
    ("10 §3.3", "途中の版だけで保護されたパスを見ない", "{self.since, *used, *between}", "{self.since, *used}", "PLAN-PASS-CHECK-019"),
    ("10 §3.3", "保護するパスに当たるかを見ない", "found = {name for name in changed if self.evaluation.is_protected(name, protected)}", "found = changed", "PLAN-PASS-VIEW-001"),
    ("10 §3.3", "tests の値の変更を見ない", "return sorted(found.union(*(self.rebound_documents(commit) for commit in before)))", "return sorted(found)", "PLAN-PASS-CHECK-009"),
    ("10 §3.3", "tests の値を、始まりの版とだけ比べる", "self.rebound_documents(commit) for commit in before)", "self.rebound_documents(commit) for commit in (self.since,))", "PLAN-PASS-CHECK-014"),
    ("10 §3.3", "TECH の tests を見ない", 'if kind in ("requirements", "technical") and isinstance(data.get("id"), str):', 'if kind == "requirements" and isinstance(data.get("id"), str):', "PLAN-PASS-CHECK-009"),
    ("10 §3.3", "draft どうしの tests の変更も数える", 'if "approved" in (a.get("status"), b.get("status")) and ', "if ", "PLAN-PASS-CHECK-010"),
    ("10 §3.3", "今の版が approved の文書だけを見る", 'if "approved" in (a.get("status"), b.get("status")) and ', 'if b.get("status") == "approved" and ', "PLAN-PASS-CHECK-013"),
    ("10 §3.3", "前の版が approved の文書だけを見る", 'if "approved" in (a.get("status"), b.get("status")) and ', 'if a.get("status") == "approved" and ', "PLAN-PASS-CHECK-013"),
    ("10 §3.3", "新しい文書の tests も数える", "for name in old.keys() & new.keys() if len(old[name]) == len(new[name]) == 1]", "for name in old.keys() & new.keys() if len(old[name]) == len(new[name]) == 1] + [({}, new[name][0][1], *new[name][0]) for name in new.keys() - old.keys()]", "PLAN-PASS-CHECK-010"),
    ("10 §3.3", "比べた版でのパスを並べない", "for path in (before, after) if", "for path in (after,) if", "PLAN-PASS-CHECK-024"),
    ("10 §3.4", "TASK の版を、今の版だけとする", "for commit in [*versions, self.head]:", "for commit in [self.head]:", "PLAN-PASS-TASK-001"),
    ("10 §3.4", "TASK の版を、始まりと今の版だけとする", "for commit in [*versions, self.head]:", "for commit in [self.activated, self.head]:", "PLAN-PASS-TASK-004"),
    ("10 §3.4", "TASK の版を、段階の始まりから見る", "for commit in [*versions, self.head]:", "for commit in [*(c for c in versions if not self.descends(self.since, c)), self.head]:", "PLAN-PASS-TASK-007"),
    ("10 §3.4", "PLAN だけを変えたコミットの版を見ない", '".spec/tasks", ".spec/plans")', '".spec/tasks")', "PLAN-PASS-TASK-009"),
    ("10 §3.4", "active になったコミットの版を見ない", 'versions = [self.activated]\n', 'versions = []\n', "PLAN-PASS-TASK-001"),
    ("10 §3.4", "draft に戻した版の TASK も見る", 'if plan is not None and plan["status"] != "draft":', "if plan is not None:", "PLAN-PASS-TASK-006"),
    ("10 §3.4", "PLAN を使えない版の TASK も見る", 'if plan is not None and plan["status"] != "draft":', 'if plan is None or plan["status"] != "draft":', "PLAN-PASS-TASK-006"),
    ("10 §3.4", "別の PLAN の段階を見ない", "for plan_id, phase_id in homes[name] - {here})", "for plan_id, phase_id in homes[name] - {here} if plan_id == self.plan_id)", "PLAN-PASS-TASK-001"),
    ("10 §3.4", "段階の ID の形でない x-phase も属していたとする", " and PHASE_ID.fullmatch(phase_id):", ":", "PLAN-PASS-TASK-001"),
    ("10 §3.4", "拡張のフィールドに誤りのある版の TASK を属さないとする", 'if kind != "tasks" or not isinstance(name, str)', 'if kind != "tasks" or not valid_task(data) or not isinstance(name, str)', "PLAN-PASS-TASK-001"),
    ("10 §3.4", "外れた TASK を見ない", "elif here in homes[name]:", "elif False:", "PLAN-PASS-TASK-002"),
    ("10 §3.4", "別の段階にだけ属していた TASK も外れたとする", "elif here in homes[name]:", "else:", "PLAN-PASS-TASK-002"),
    ("10 §3.4", "帯を、最も低い値と比べる", "highest = max(bands.get(name, set()), default=None)", "highest = min(bands.get(name, set()), default=None)", "PLAN-PASS-TASK-004"),
    ("10 §3.4", "帯を消した TASK を見ない", "(now[name] is None or now[name] < highest)", "(now[name] is not None and now[name] < highest)", "PLAN-PASS-TASK-004"),
    ("10 §3.4", "帯が同じでも下げたとする", "or now[name] < highest)", "or now[name] <= highest)", "PLAN-PASS-VIEW-001"),
    ("10 §3.4", "x-risk-downgrade があれば数えない", 'now = {task["id"]: task.get("x-risk") for task, _ in self.tasks}', 'now = {task["id"]: "Q3" if "x-risk-downgrade" in task else task.get("x-risk") for task, _ in self.tasks}', "PLAN-PASS-TASK-004"),
    ("10 §4", "manual の条件も待つ", 'if c["blocking"] and c["kind"] != "manual")\n        items', 'if c["blocking"])\n        items', "PLAN-PASS-VIEW-002"),
    ("10 §4", "review も止める条件とする", "ready = self.evaluation.core and all(", 'ready = self.evaluation.core and any(c["blocking"] for c in evaluated["conditions"]) and all(', "PLAN-PASS-VIEW-003"),
    ("10 §4", "Core の check の失敗で止めない", "ready = self.evaluation.core and all(", "ready = all(", "PLAN-PASS-VIEW-006"),
    ("10 §4", "quality の人の確認を待つ", "check=check, lint=lint, confirmed=True)", "check=check, lint=lint)", "PLAN-PASS-REVIEW-002"),
    ("10 §4", "EXT-CONFIRM-INVALID で lint: clean を落とす", 'if d["code"] not in CONFIRM_RULES) else', 'if d["code"] != "EXT-CONFIRM-MISSING") else', "EXT-CONFIRM-INVALID-006"),
    ("10 §4", "EXT-CONFIRM-MISSING で lint: clean を落とす", 'if d["code"] not in CONFIRM_RULES) else', 'if d["code"] != "EXT-CONFIRM-INVALID") else', "EXT-CONFIRM-MISSING-003"),
    ("10 §5", "同じ文の manual を2件にする", 'dict.fromkeys(item["manual"] for item in self.phase["exit"] if "manual" in item)', '[item["manual"] for item in self.phase["exit"] if "manual" in item]', "PLAN-PASS-VIEW-002"),
    ("10 §5", "decision が unknown のレビューの確認を求めない", 'if review and review["decision"] in ("not_ready", "unknown"):\n                    add', 'if review and review["decision"] == "not_ready":\n                    add', "PLAN-PASS-REVIEW-001"),
    ("10 §5", "decision が ready_with_conditions でも確認を求める", 'if review and review["decision"] in ("not_ready", "unknown"):\n                    add', 'if review and review["decision"] != "ready":\n                    add', "PLAN-PASS-REVIEW-001"),
    ("10 §5", "Q2 と Q3 の TASK のレビューだけを見る", '        if self.evaluation.core:\n            for task, _ in self.tasks:\n                review', '        if self.evaluation.core:\n            for task, _ in [entry for entry in self.tasks if entry[0].get("x-risk") in ("Q2", "Q3")]:\n                review', "PLAN-PASS-REVIEW-001"),
    ("10 §5", "Core の文書を読めなければ、exit-change も並べない", '        if causes:\n            add("exit-change"', '        if causes and self.evaluation.core:\n            add("exit-change"', "PLAN-PASS-VIEW-005"),
    ("10 §5", "Core の文書を読めなくても、検査と TASK の変更を並べる", '        if self.evaluation.core:\n            for item in self.task_changes():', '        if True:\n            for item in self.task_changes():', "PLAN-PASS-VIEW-005"),
    ("10 §5", "条件の履歴が1項目でも確認を求める", "if len(self.exit_history()) > 1 else []", "if self.exit_history() else []", "PLAN-PASS-VIEW-001"),
    ("10 §5", "task-change を exit-change より前に並べる", '        if causes:\n            add("exit-change", causes=causes)\n        if self.evaluation.core:\n            for item in self.task_changes():\n                add("task-change", **item)\n', '        if self.evaluation.core:\n            for item in self.task_changes():\n                add("task-change", **item)\n        if causes:\n            add("exit-change", causes=causes)\n', "PLAN-PASS-RECORD-010"),
    ("10 §6", "--commit を見ない", 'invalid = option(args, "--commit") != self.head or ', "invalid = ", "EXT-CONFIRM-INVALID-001"),
    ("10 §6", "ない番号を無視する", ' or bool({int(number) for number in answers} - {item["number"] for item in items})\n', '\n', "EXT-CONFIRM-INVALID-003"),
    ("10 §6", "受け付けないときも result を示す", '            if not invalid:\n                for item in items:', '            if True:\n                for item in items:', "EXT-CONFIRM-INVALID-001"),
    ("10 §6", "確認が足りなくても書く", 'complete = not invalid and all(item["result"] is not None for item in items)', "complete = not invalid", "PLAN-PASS-RECORD-003"),
    ("10 §6", "ready が偽でも書く", '"passed" if ready and recording and complete else', '"passed" if recording and complete else', "PLAN-PASS-RECORD-005"),
    ("10 §6", "確認の文の前後の空白を除かない", 'answers.get(str(item["number"]), "").strip() or None', 'answers.get(str(item["number"])) or None', "PLAN-PASS-RECORD-012"),
    ("10 §6", "文を2つ目の = で切る", 'dict(value.split("=", 1) for flag', 'dict(value.split("=")[:2] for flag', "PLAN-PASS-RECORD-012"),
    ("10 §6", "確認が足りなくても診断を出さない", 'missing = recording and not invalid and any(', 'missing = False and any(', "EXT-CONFIRM-MISSING-001"),
    ("10 §6", "下見でも EXT-CONFIRM-MISSING を出す", 'missing = recording and not invalid and any(', 'missing = not invalid and any(', "PLAN-PASS-VIEW-002"),
    ("10 §6", "EXT-CONFIRM-INVALID と EXT-CONFIRM-MISSING を両方出す", 'missing = recording and not invalid and any(', 'missing = recording and any(', "EXT-CONFIRM-MISSING-004"),
    ("10 §6", "ready が偽なら EXT-CONFIRM-MISSING を出さない", 'missing = recording and not invalid and any(', 'missing = ready and recording and not invalid and any(', "EXT-CONFIRM-MISSING-002"),
    ("10 §7", "記録しても manual の条件を評価し直さない", '        if status == "passed":\n            # 記録したなら', '        if False:\n            # 記録したなら', "PLAN-PASS-RECORD-002"),
    ("10 §7", "下見でも manual の条件を評価し直す", '        if status == "passed":\n            # 記録したなら', '        if status in ("passed", "ready"):\n            # 記録したなら', "PLAN-PASS-VIEW-002"),
    ("10 §7", "確認が足りず書かなくても、受け付けた確認で評価し直す", '        if status == "passed":\n            # 記録したなら', '        if recording and not invalid:\n            # 記録したなら', "EXT-CONFIRM-MISSING-002"),
    ("10 §7", "ready が偽で書かなくても、確認がそろえば評価し直す", '        if status == "passed":\n            # 記録したなら', '        if recording and complete:\n            # 記録したなら', "PLAN-PASS-RECORD-005"),
    ("10 §7", "ready_with_conditions でないレビューの条件も並べる", 'if review and review["decision"] == "ready_with_conditions" for item', "if review for item", "PLAN-PASS-REVIEW-001"),
    ("10 §7", "検査の変更がなくても changeCommands を返す", '        if not paths:\n            return []\n        span', '        span', "PLAN-PASS-VIEW-002"),
    ("10 §7", "log で X 自身を見ない", 'span = [self.head, "--not", f"{self.activated}^@"] if self.from_activated else', 'span = [f"{self.activated}..{self.head}"] if self.from_activated else', "PLAN-PASS-COMMAND-001"),
    ("10 §7", "log をいつも X から見る", 'span = [self.head, "--not", f"{self.activated}^@"] if self.from_activated else', 'span = [self.head, "--not", f"{self.activated}^@"] if True else', "PLAN-PASS-COMMAND-002"),
    ("10 §7", "X の第1親でなく X と比べる", 'start = self.parent if self.from_activated else self.since\n        compared', 'start = self.since\n        compared', "PLAN-PASS-COMMAND-001"),
    ("10 §7", "始まりとの diff を並べない", 'for commit in [start, *sorted(self.used_commits())]:', 'for commit in sorted(self.used_commits() - {start}):', "PLAN-PASS-COMMAND-002"),
    ("10 §7", "使った記録のコミットとの diff を並べない", 'for commit in [start, *sorted(self.used_commits())]:', 'for commit in [start]:', "PLAN-PASS-COMMAND-001"),
    ("10 §7", "使った記録のコミットを、履歴の順に並べる", 'for commit in [start, *sorted(self.used_commits())]:', 'for commit in [start, *(c for c in self.commits(self.head) if c in self.used_commits())]:', "PLAN-PASS-COMMAND-001"),
    ("10 §7", "始まりと使った記録のコミットを、まとめて並べる", 'for commit in [start, *sorted(self.used_commits())]:', 'for commit in sorted({start, *self.used_commits()} - {None}):', "PLAN-PASS-COMMAND-001"),
    ("10 §7", "前に挙げたコミットを省かない", 'if commit not in (None, self.head, *compared):', 'if commit not in (None, self.head):', "PLAN-PASS-COMMAND-002"),
    ("10 §7", "対象のコミットと同じ記録のコミットを省かない", 'if commit not in (None, self.head, *compared):', 'if commit not in (None, *compared):', "PLAN-PASS-COMMAND-001"),
    ("10 §7", "X に親がなくても diff を並べる", 'if commit not in (None, self.head, *compared):', 'if commit not in (self.head, *compared):', "PLAN-PASS-COMMAND-003"),
    ("10 §7", "<共通> の --text を省く", '"--ignore-submodules=none", "--text", ', '"--ignore-submodules=none", ', "PLAN-PASS-COMMAND-001"),
    ("10 §9", "取りやめた TASK も選ぶ", 'if task["status"] != "cancelled" and evaluation.verify(task, path) != PASSED)', "if evaluation.verify(task, path) != PASSED)", "RECORD-VERIFY-013"),
    ("10 §9", "既に通過した TASK も選ぶ", 'if task["status"] != "cancelled" and evaluation.verify(task, path) != PASSED)', 'if task["status"] != "cancelled")', "RECORD-VERIFY-013"),
    ("10 §9", "記録のない TASK だけを選ぶ", "and evaluation.verify(task, path) != PASSED)", "and evaluation.verify(task, path) == UNKNOWN)", "RECORD-VERIFY-013"),
    ("10 §9", "quality から Q0 と帯のない TASK も選ぶ", 'if kind == "verify" or task.get("x-risk") in BANDS[1:]]', "]", "RECORD-VERIFY-014"),
    ("10 §9", "quality の条件を見ない", 'if kind not in ("verify", "quality"):', 'if kind != "verify":', "RECORD-VERIFY-014"),
    ("10 §9", "verify の ids を見ない", '        if "ids" in value:\n            found = [evaluation', '        if "ids" in value:\n            continue\n            found = [evaluation', "RECORD-VERIFY-015"),
    ("10 §9", "--all-phases を見ない", 'all_phases="--all-phases" in args', 'all_phases=False', "RECORD-VERIFY-021"),
    ("10 §9", "--all-phases がなくても、通過済みの段階を見る", 'all_phases="--all-phases" in args', 'all_phases=True', "RECORD-VERIFY-013"),
    ("10 §9", "--all-phases で、今の段階より後の段階も見る", 'else plan["phases"][: names.index(current) + 1]', 'else plan["phases"]', "RECORD-VERIFY-021"),
    ("10 §9", "--all-phases で、今の段階を見ない", '[: names.index(current) + 1]', '[: names.index(current)]', "RECORD-VERIFY-021"),
    ("10 §9", "--all-phases で、今の段階がなければ0件とする", 'phases = plan["phases"] if current is None else', 'phases = [] if current is None else', "RECORD-VERIFY-022"),
]


class ReferenceTest(unittest.TestCase):
    """plan_reference.py（03 §5.1）。fixture が、どの規則も見分けることを確かめる。"""

    @classmethod
    def setUpClass(cls) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-sdd-mutations-")
        cls.addClassCleanup(temporary.cleanup)
        names = sorted({mutation[4] for mutation in MUTATIONS})

        def prepare(name: str) -> tuple[Path, dict, dict]:
            directory, tmp = run_fixtures.FIXTURES / name, Path(temporary.name, name)
            tmp.mkdir()
            return run_fixtures.prepare_expected(directory, *run_fixtures.load_fixture(directory), tmp)

        with ThreadPoolExecutor(max_workers=6) as pool:
            cls.prepared = dict(zip(names, pool.map(prepare, names), strict=True))

    def test_unbroken_rules_agree(self) -> None:
        for name, (work, manifest, expected) in self.prepared.items():
            with self.subTest(name):
                self.assertTrue(plan_reference.applies(expected))
                self.assertEqual([], plan_reference.compare(plan_reference.compute(work, manifest, expected), expected))

    def test_change_commands_show_every_path(self) -> None:
        """期待値の changeCommands（10 §7）が実際の Git で動き、check-change のどのパスも、どれかのコマンドが中身を見せる。"""
        seen = 0
        for name, (work, manifest, expected) in self.prepared.items():
            commands = (expected.get("result") or {}).get("changeCommands")
            if not commands:
                continue
            (paths,) = [item["paths"] for item in expected["result"]["confirmations"] if item["kind"] == "check-change"]
            root = plan_reference.workspace_root(work, manifest)
            with self.subTest(name):
                for path in paths:
                    self.assertTrue(any(harness.git(root, *command[1 : -len(paths)], path) for command in commands), path)
                seen += 1
        self.assertGreater(seen, 10)

    def test_each_broken_rule_disagrees(self) -> None:
        source = Path(plan_reference.__file__).read_text(encoding="utf-8")
        for section, name, original, broken, fixture in MUTATIONS:
            with self.subTest(f"{section} {name}"):
                self.assertEqual(1, source.count(original), f"plan_reference.py に元の式がちょうど1つない: {original!r}")
                module = types.ModuleType("broken_plan_reference")
                module.__file__ = plan_reference.__file__
                exec(compile(source.replace(original, broken), module.__name__, "exec"), module.__dict__)
                module.validators = plan_reference.validators  # スキーマの読み込みを使い回す
                work, manifest, expected = self.prepared[fixture]
                self.assertTrue(module.compare(module.compute(work, manifest, expected), expected), f"{fixture} が見分けない")


class DocBuildToolsTest(TemporaryDirectoryCase):
    """doc-build 用の run_fixtures / validate_fixtures の拡張（13 §1.2・§3・§6）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def test_generated_markdown_and_deleted_files(self) -> None:
        marker = run_fixtures.doc_generated_marker()
        manifest = {
            **MANIFEST,
            "covers": [],
            "args": ["doc", "build", "--format", "json"],
            "steps": [{"overlay": "base", "commitDate": "2026-01-01T00:00:00+00:00"}],
        }
        result = {
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER,
            "operation": "doc-build",
            "status": "passed",
            "checkOnly": False,
            "outputDir": "docs",
            "written": ["README.md"],
            "unchanged": [],
            "deleted": ["old/obsolete.md"],
            "diagnostics": [],
        }
        manifest_text = json.dumps({"schemaVersion": "1.0", "generator": "bitz-sdd", "files": ["README.md"]}, ensure_ascii=False, indent=2) + "\n"
        expected = {
            "exitCode": 0,
            "stdout": "json",
            "result": result,
            "files": [
                {"path": "docs/.bitz-doc-manifest.json", "change": "modified", "text": manifest_text},
                {"path": "docs/README.md", "change": "created"},
                {"path": "docs/old/obsolete.md", "change": "deleted"},
            ],
        }
        files = {
            "base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
            "base/docs/.bitz-doc-manifest.json": json.dumps({"schemaVersion": "1.0", "generator": "bitz-sdd", "files": ["old/obsolete.md"]}, indent=2) + "\n",
            "base/docs/old/obsolete.md": f"{marker}\n\n# old\n",
        }
        directory = write_fixture(self.tmp, manifest, expected, files)
        # 監査が通る
        self.assertEqual([], validate_fixtures.audit_fixture(directory, *self.schemas)[0])

        def fake_cli(readme_bytes: bytes, *, delete_old: bool = True, rmdir_old: bool = True) -> str:
            cli_dir = Path(tempfile.mkdtemp(dir=self.tmp))
            action = f"""
Path("docs/README.md").write_bytes({readme_bytes!r})
Path("docs/.bitz-doc-manifest.json").write_text({manifest_text!r}, encoding="utf-8")
if {delete_old!r}:
    Path("docs/old/obsolete.md").unlink()
if {rmdir_old!r}:
    Path("docs/old").rmdir()
"""
            (cli_dir / "cli.py").write_text(FAKE_CLI, encoding="utf-8")
            (cli_dir / "plan.json").write_text(
                json.dumps({"action": action, "stdout": json.dumps({**result, "toolVersion": TEST_TOOL_VERSION}), "stderr": "", "exit": 0}),
                encoding="utf-8",
            )
            return shlex.join([sys.executable, str(cli_dir / "cli.py"), str(cli_dir / "plan.json")])

        self.assertEqual([], run_fixtures.run_one(directory, fake_cli(f"{marker}\n\n# ok\n".encode("utf-8")), "no-core")[1])
        # マーカー欠落・CRLF・末尾改行欠け・削除漏れをそれぞれ検出する
        self.assertTrue(any("先頭生成マーカー" in p for p in run_fixtures.run_one(directory, fake_cli(b"# no marker\n"), "no-core")[1]))
        self.assertTrue(any("改行が LF でない" in p for p in run_fixtures.run_one(directory, fake_cli(f"{marker}\r\n".encode("utf-8")), "no-core")[1]))
        self.assertTrue(any("末尾に改行がない" in p for p in run_fixtures.run_one(directory, fake_cli(marker.encode("utf-8")), "no-core")[1]))
        self.assertTrue(any("消えていない" in p for p in run_fixtures.run_one(directory, fake_cli(f"{marker}\n".encode("utf-8"), delete_old=False, rmdir_old=False), "no-core")[1]))

    def test_validate_doc_build_invariants(self) -> None:
        manifest = {
            **MANIFEST,
            "covers": ["DOC-BUILD-STALE"],
            "args": ["doc", "build", "--check", "--format", "json"],
            "steps": [{"overlay": "base"}],
        }
        stale_result = {
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER,
            "operation": "doc-build",
            "status": "failed",
            "checkOnly": True,
            "outputDir": "docs",
            "written": ["README.md"],
            "unchanged": [],
            "deleted": [],
            "diagnostics": [{"code": "DOC-BUILD-STALE", "severity": "error", "path": "docs/README.md", "line": None}],
        }
        base_expected = {"exitCode": 1, "stdout": "json", "result": stale_result}
        files = {"base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"]}
        self.assertEqual([], validate_fixtures.audit_fixture(write_fixture(self.tmp / "ok", manifest, base_expected, files), *self.schemas)[0])
        # checkOnly 不一致、files 非空、STALE パス不一致を検出する
        bad_check = changed(base_expected, "result", "checkOnly", to=False)
        self.assertTrue(any("checkOnly" in p for p in validate_fixtures.audit_fixture(write_fixture(self.tmp / "bad1", manifest, bad_check, files), *self.schemas)[0]))
        bad_files = {**base_expected, "files": [{"path": "docs/README.md", "change": "created"}]}
        self.assertTrue(any("files が空でない" in p for p in validate_fixtures.audit_fixture(write_fixture(self.tmp / "bad2", manifest, bad_files, files), *self.schemas)[0]))
        bad_stale = changed(base_expected, "result", "diagnostics", 0, "path", to="docs/other.md")
        self.assertTrue(any("DOC-BUILD-STALE のパス一覧" in p for p in validate_fixtures.audit_fixture(write_fixture(self.tmp / "bad3", manifest, bad_stale, files), *self.schemas)[0]))

    def test_multi_workspace_doc_build_prefixes_and_errors(self) -> None:
        """複合ワークスペースのメンバー配下実行・入れ子複合ワークスペース・0.15.0 の error 停止条件（13 §7）。"""
        marker = run_fixtures.doc_generated_marker()
        result = {
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER,
            "operation": "doc-build",
            "status": "passed",
            "checkOnly": False,
            "outputDir": "docs",
            "written": ["README.md", "platform/README.md", "web/README.md"],
            "unchanged": [],
            "deleted": [],
            "diagnostics": [],
        }
        manifest_text = json.dumps({"schemaVersion": "1.0", "generator": "bitz-sdd", "files": result["written"]}, ensure_ascii=False, indent=2) + "\n"
        # 1. メンバー配下（workspace: "apps/web"）から実行して複合ワークスペースルート docs/ へ出力
        member_manifest = {
            **MANIFEST,
            "covers": [],
            "workspace": "apps/web",
            "args": ["doc", "build", "--format", "json"],
            "steps": [{"overlay": "base", "commitDate": "2026-01-01T00:00:00+00:00"}],
        }
        member_expected = {
            "exitCode": 0,
            "stdout": "json",
            "result": result,
            "files": [
                {"path": "docs/.bitz-doc-manifest.json", "change": "created", "text": manifest_text},
                {"path": "docs/README.md", "change": "created"},
                {"path": "docs/platform/README.md", "change": "created"},
                {"path": "docs/web/README.md", "change": "created"},
            ],
        }
        member_files = {
            "base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
            "base/apps/web/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
        }
        member_dir = write_fixture(self.tmp / "member", member_manifest, member_expected, member_files)
        self.assertEqual([], validate_fixtures.audit_fixture(member_dir, *self.schemas)[0])
        cli_dir = Path(tempfile.mkdtemp(dir=self.tmp))
        md_body = f"{marker}\n\n# ok\n"
        action = f"""
root = Path.cwd().parents[1]
for rel in {result["written"]!r}:
    p = root / "docs" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text({md_body!r}, encoding="utf-8")
(root / "docs" / ".bitz-doc-manifest.json").write_text({manifest_text!r}, encoding="utf-8")
"""
        (cli_dir / "cli.py").write_text(FAKE_CLI, encoding="utf-8")
        (cli_dir / "plan.json").write_text(
            json.dumps({"action": action, "stdout": json.dumps({**result, "toolVersion": TEST_TOOL_VERSION}), "stderr": "", "exit": 0}),
            encoding="utf-8",
        )
        cli_argv = shlex.join([sys.executable, str(cli_dir / "cli.py"), str(cli_dir / "plan.json")])
        self.assertEqual([], run_fixtures.run_one(member_dir, cli_argv, "no-core")[1])

        # 2. 入れ子複合ワークスペース（workspace: "nested/apps/sub"）から入れ子ルート nested/docs/ へ出力
        nested_manifest = {**member_manifest, "workspace": "nested/apps/sub"}
        nested_expected = {
            **member_expected,
            "files": [{**item, "path": f"nested/{item['path']}"} for item in member_expected["files"]],
        }
        nested_files = {
            "base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
            "base/nested/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
            "base/nested/apps/sub/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"],
        }
        nested_dir = write_fixture(self.tmp / "nested", nested_manifest, nested_expected, nested_files)
        self.assertEqual([], validate_fixtures.audit_fixture(nested_dir, *self.schemas)[0])
        self.assertEqual([], run_fixtures.run_one(nested_dir, cli_argv, "no-core")[1])

        # 3. doc build で旧 EXT-MULTI-UNSUPPORTED（error）は 0.15.0 で拒否する
        multi_err = {
            "exitCode": 3,
            "stdout": "json",
            "result": {
                **result,
                "status": "error",
                "outputDir": None,
                "written": [],
                "diagnostics": [{"code": "EXT-MULTI-UNSUPPORTED", "severity": "error", "path": ".spec/bitz.yaml", "line": None}],
            },
        }
        err_manifest = {**member_manifest, "workspace": ".", "covers": ["EXT-MULTI-UNSUPPORTED"]}
        problems = validate_fixtures.audit_fixture(write_fixture(self.tmp / "old-multi", err_manifest, multi_err, member_files), *self.schemas)[0]
        self.assertTrue(any("error 停止コード1件でない" in p for p in problems), problems)

        # 4. DOC-BUILD-CONFLICT で outputDir が null だと検出する
        bad_conflict = {
            "exitCode": 1,
            "stdout": "json",
            "result": {
                **result,
                "status": "failed",
                "outputDir": None,
                "written": [],
                "diagnostics": [{"code": "DOC-BUILD-CONFLICT", "severity": "error", "path": "apps/web", "line": None}],
            },
        }
        conflict_manifest = {**member_manifest, "workspace": ".", "covers": ["DOC-BUILD-CONFLICT"]}
        problems = validate_fixtures.audit_fixture(write_fixture(self.tmp / "bad-conflict", conflict_manifest, bad_conflict, member_files), *self.schemas)[0]
        self.assertTrue(any("outputDir が文字列でない" in p for p in problems), problems)


SCOPE_EXCLUDED = {"journal": [], "plans": [], "records": [], "taskDocuments": [], "generated": []}
SCOPE_ERROR = {
    "schemaVersion": "1.0", "tool": "bitz-sdd", "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER, "operation": "scope", "status": "error", "base": None,
    "requested": [], "compared": [], "waiting": [], "added": [], "outside": [], "outsideWorkspace": [], "inside": [], "excluded": SCOPE_EXCLUDED,
    "diagnostics": [{"code": "EXT-BASE-UNAVAILABLE", "severity": "warning", "path": None, "line": None}],
}  # fmt: skip
SCOPE_RESULT = {
    **SCOPE_ERROR,
    "status": "failed",
    "base": "{{commit:1}}",
    "requested": ["TASK-001", "TASK-003"],
    "compared": [{"id": "TASK-001", "path": ".spec/tasks/TASK-001.md"}, {"id": "TASK-003", "path": ".spec/tasks/TASK-003.md"}],
    "waiting": [{"id": "TASK-002", "path": ".spec/tasks/TASK-002.md", "requires": ["TASK-001", "TASK-003"]}],
    "added": [{"id": "TASK-002", "new": True, "changes": ["a/", "b/"]}],
    "outside": ["b.txt", "c.txt"],
    "inside": [{"path": "src/a.txt", "tasks": ["TASK-001", "TASK-003"]}],
    "excluded": {
        **SCOPE_EXCLUDED,
        "journal": [".spec/journal/TASK-001.md"],
        "records": [
            {"path": ".spec/extensions/bitz-sdd/TASK-001/a.json", "task": "TASK-001", "compared": True},
            {"path": ".spec/extensions/bitz-sdd/a.json", "task": None, "compared": False},
        ],
        "taskDocuments": [".spec/tasks/TASK-001.md"],
    },
    "diagnostics": [],
}
SCOPE_EXPECTED = {"exitCode": 1, "stdout": "json", "result": SCOPE_RESULT}
SCOPE_ERROR_EXPECTED = {"exitCode": 3, "stdout": "json", "result": SCOPE_ERROR}
SCOPE_MANIFEST = {**MANIFEST, "covers": [], "args": ["scope", "TASK-003", "TASK-001", "--base", "{{commit:1}}", "--format", "json"]}


class ScopeToolsTest(TemporaryDirectoryCase):
    """scope の結果の比べ方（03 §4）、監査（14_scope §1、§3.2、§5、§6）、--core-status。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def audit(self, expected: dict, args: list[str] = SCOPE_MANIFEST["args"]) -> list[str]:
        directory = write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), {**SCOPE_MANIFEST, "args": args}, expected)
        return validate_fixtures.audit_fixture(directory, *self.schemas)[0]

    def test_results_are_compared(self) -> None:
        result = {**SCOPE_RESULT, "base": "0" * 40, "toolVersion": TEST_TOOL_VERSION}
        expected = {**SCOPE_EXPECTED, "result": {**SCOPE_RESULT, "base": "0" * 40}}

        def problems(actual: dict) -> str:
            return "\n".join(run_fixtures.compare(expected, 1, json.dumps(with_messages(actual)).encode(), b"", tool_version=TEST_TOOL_VERSION))

        self.assertEqual("", problems(result))
        self.assertIn("結果が一致しない", problems(changed(result, "outside", to=["c.txt", "b.txt"])))
        self.assertIn("結果が一致しない", problems(changed(result, "excluded", "records", 0, "compared", to=False)))
        self.assertIn("スキーマに合わない", problems(changed(result, "excluded", "generated", to=...)))
        self.assertIn("スキーマに合わない", problems(changed(result, "status", to="passed")))

    def test_correct_expectations_have_no_problem(self) -> None:
        without_ids = ["scope", "--base", "{{commit:1}}", "--format", "json"]
        self.assertEqual([], self.audit(SCOPE_EXPECTED))
        self.assertEqual([], self.audit(SCOPE_ERROR_EXPECTED, without_ids))
        both = [{"code": "DOC-CONFIG-SCHEMA", "severity": "error", "path": "a", "line": None}, {"code": "DOC-MANIFEST-INVALID", "severity": "error", "path": "b", "line": None}]
        self.assertEqual([], self.audit(changed(SCOPE_ERROR_EXPECTED, "result", "diagnostics", to=both), without_ids))

    def test_record_paths_with_a_newline(self) -> None:
        """改行を含む記録のパスも、分類と task を正しく決める（14 §5 の3、§6）。"""
        def problems(path: str, task: str | None) -> list[str]:
            records = [{"path": path, "task": task, "compared": task == "TASK-001"}]
            return self.audit(changed(SCOPE_EXPECTED, "result", "excluded", "records", to=records))

        self.assertEqual([], problems(".spec/extensions/x/a\nb", None))
        self.assertEqual([], problems(".spec/extensions/x/TASK-001/a\nb", "TASK-001"))
        self.assertEqual([], problems(".spec/extensions/x/TASK-001\n/a", None))
        self.assertIn("task か compared が", "\n".join(problems(".spec/extensions/x/TASK-001/a\nb", None)))
        self.assertIn("の分類が outside でない", "\n".join(self.audit(changed(SCOPE_EXPECTED, "result", "outside", to=[".spec/extensions/x/a\nb"]))))

    def test_wrong_expectations(self) -> None:
        records = SCOPE_RESULT["excluded"]["records"]
        cases: dict[str, tuple[tuple, Any, str]] = {
            "終了コード": (("exitCode",), 0, "終了コードが status failed の 1 でない"),
            "スキーマ": (("result", "base"), None, "result がスキーマに合わない"),
            "配列の並び": (("result", "outside"), ["c.txt", "b.txt"], "outside がコードポイントの順でない"),
            "tasks の並び": (("result", "inside", 0, "tasks"), ["TASK-003", "TASK-001"], "tasks がコードポイントの順でない"),
            "requires の並び": (("result", "waiting", 0, "requires"), ["TASK-003", "TASK-001"], "requires がコードポイントの順でない"),
            "changes の並び": (("result", "added", 0, "changes"), ["b/", "a/"], "changes がコードポイントの順でない"),
            "記録の並び": (("result", "excluded", "records"), records[::-1], "excluded.records がコードポイントの順でない"),
            "requested": (("result", "requested"), ["TASK-001"], "requested が args の TASK の ID と一致しない"),
            "指定した TASK と compared": (("result", "compared"), SCOPE_RESULT["compared"][:1], "指定した TASK と compared が一致しない"),
            "compared と waiting": (("result", "waiting", 0, "id"), "TASK-001", "compared と waiting の両方にある"),
            "added の TASK": (("result", "added", 0, "id"), "TASK-009", "added に、compared にも waiting にもない"),
            "inside の TASK": (("result", "inside", 0, "tasks"), ["TASK-002"], "inside の tasks に、比べる TASK でないものがある"),
            "分類の重なり": (("result", "excluded", "generated"), ["b.txt"], "2つ以上の分類に入る"),
            "分類の違い（記録を outside に）": (("result", "outside"), [".spec/extensions/x/a", "b.txt"], ".spec/extensions/x/a の分類が outside でない"),
            "分類の違い（ほかのファイルを journal に）": (("result", "excluded", "journal"), [".spec/journal2/a"], ".spec/journal2/a の分類が journal でない"),
            "記録の task": (("result", "excluded", "records", 0), {**records[0], "task": None, "compared": False}, "task か compared が"),
            "記録の compared": (("result", "excluded", "records", 0, "compared"), False, "task か compared が"),
            "版": (("result", "toolVersion"), "0.16.0", f"toolVersion が {validate_fixtures.TOOL_VERSION_PLACEHOLDER} でない"),
        }
        for name, (path, value, wanted) in cases.items():
            with self.subTest(name):
                self.assertIn(wanted, "\n".join(self.audit(changed(SCOPE_EXPECTED, *path, to=value))))

    def test_diagnostics_of_different_steps(self) -> None:
        args = ["scope", "--base", "x", "--format", "json"]
        for other in ("EXT-CORE-CHECK-FAILED", "EXT-TARGET-UNAVAILABLE", "EXT-GIT-UNAVAILABLE", "LINK-BROKEN"):
            diagnostics = sorted([*SCOPE_ERROR["diagnostics"], {"code": other, "severity": "error", "path": None, "line": None}], key=validate_fixtures.sort_key)
            with self.subTest(other):
                self.assertIn("1つの手順で返るものでない", "\n".join(self.audit(changed(SCOPE_ERROR_EXPECTED, "result", "diagnostics", to=diagnostics), args)))

    def test_core_status_does_not_pass_the_base(self) -> None:
        """--core-status は、--base を渡さずに check --full を実行し、EXT-CORE-CHECK-FAILED の期待と照らす（14 §1 の1）。"""
        core = self.tmp / "core.py"
        status_file = self.tmp / "status"
        core.write_text(
            "import json, sys\nfrom pathlib import Path\n"
            'assert sys.argv[2:] == ["check", "--full", "--format", "json"], sys.argv\n'
            'print(json.dumps({"status": Path(sys.argv[1]).read_text(), "diagnostics": []}))\n',
            encoding="utf-8",
        )
        args = ["scope", "--base", "{{commit:1}}", "--format", "json"]
        failed = changed(SCOPE_ERROR_EXPECTED, "result", "diagnostics", to=[{"code": "EXT-CORE-CHECK-FAILED", "severity": "error", "path": None, "line": None}])
        target = changed(failed, "result", "diagnostics", 0, "code", to="EXT-TARGET-UNAVAILABLE")
        for status, expected, wanted in (
            ("passed", SCOPE_ERROR_EXPECTED, "OK"), ("failed", SCOPE_ERROR_EXPECTED, "MISMATCH"),
            ("failed", failed, "OK"), ("passed", failed, "MISMATCH"), ("passed", target, "OK"),
        ):  # fmt: skip
            status_file.write_text(status, encoding="utf-8")
            directory = write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), {**SCOPE_MANIFEST, "args": args}, expected)
            with self.subTest(status=status, wanted=wanted):
                line = run_fixtures.core_status_one(directory, shlex.join([sys.executable, str(core), str(status_file)]))[1]
                self.assertTrue(line.startswith(wanted), line)


IDS_BRANCH = {"kind": "branch", "name": run_fixtures.INITIAL_BRANCH, "worktree": None}
IDS_FILES = {"kind": "worktree-files", "name": run_fixtures.INITIAL_BRANCH, "worktree": "."}
IDS_HEAD = {"kind": "worktree-head", "name": run_fixtures.INITIAL_BRANCH, "worktree": "."}
IDS_PATH = ".spec/tasks/sub/TASK-099-a.md"
IDS_COMMON = {"schemaVersion": "1.0", "tool": "bitz-sdd", "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER, "status": "passed"}
IDS_SEEN = {"places": {"refs": 1, "worktreeHeads": 1, "worktreeFiles": 1}, "unseen": [], "diagnostics": []}
IDS_ERROR = {"status": "error", "places": None, "diagnostics": [{"code": "EXT-GIT-UNAVAILABLE", "severity": "error", "path": None, "line": None}]}
IDS_NEXT = {
    **IDS_COMMON,
    "operation": "ids-next",
    "kind": "TASK",
    "ids": ["TASK-100", "TASK-101"],
    "max": {"number": 99, "found": [{"id": "TASK-099", "place": place, "path": IDS_PATH} for place in (IDS_BRANCH, IDS_FILES, IDS_HEAD)]},
    **IDS_SEEN,
}
IDS_CHECK = {
    **IDS_COMMON,
    "operation": "ids-check",
    "base": ["{{commit:1}}"],
    "added": [{"id": "PLAN-001", "paths": [".spec/plans/PLAN-001.md"]}, {"id": "TASK-002", "paths": [".spec/tasks/TASK-002.md", ".spec/tasks/a/TASK-002.md"]}],
    "overlaps": [],
    **IDS_SEEN,
}
IDS_NEXT_EXPECTED = {"exitCode": 0, "stdout": "json", "result": IDS_NEXT}
IDS_CHECK_EXPECTED = {"exitCode": 0, "stdout": "json", "result": IDS_CHECK}
IDS_NEXT_ERROR = {"exitCode": 3, "stdout": "json", "result": {**IDS_NEXT, **IDS_ERROR, "ids": [], "max": None}}
IDS_CHECK_ERROR = {"exitCode": 3, "stdout": "json", "result": {**IDS_CHECK, **IDS_ERROR, "base": [], "added": []}}
IDS_NEXT_ARGS = ["ids", "next", "TASK", "--count", "2", "--format", "json"]
IDS_CHECK_ARGS = ["ids", "check", "--base", "{{commit:1}}", "--format", "json"]


class IdsToolsTest(TemporaryDirectoryCase):
    """ids の結果の比べ方と最初のブランチの名前（run_fixtures.py）、監査（validate_fixtures.py、17_ids §1〜§3、§5、§6）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def audit(self, expected: dict, args: list[str], **manifest: Any) -> str:
        directory = write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), {**MANIFEST, "covers": [], "args": args, **manifest}, expected)
        return "\n".join(validate_fixtures.audit_fixture(directory, *self.schemas)[0])

    def test_results_are_compared(self) -> None:
        for result, path in ((IDS_NEXT, ("max", "found")), ({**IDS_CHECK, "base": ["0" * 40]}, ("added",))):
            expected = {"exitCode": 0, "stdout": "json", "result": result}
            actual_base = {**result, "toolVersion": TEST_TOOL_VERSION}

            def problems(actual: dict, expected: dict = expected) -> str:
                return "\n".join(run_fixtures.compare(expected, 0, json.dumps(with_messages(actual)).encode(), b"", tool_version=TEST_TOOL_VERSION))

            with self.subTest(result["operation"]):
                self.assertEqual("", problems(actual_base))
                items = actual_base[path[0]] if len(path) == 1 else actual_base[path[0]][path[1]]
                self.assertIn("結果が一致しない", problems(changed(actual_base, *path, to=items[::-1])))
                self.assertIn("スキーマに合わない", problems(changed(actual_base, "places", to=None)))
                self.assertIn("スキーマに合わない", problems(changed(actual_base, "unseen", to=...)))

    def test_correct_expectations_have_no_problem(self) -> None:
        self.assertEqual("", self.audit(IDS_NEXT_EXPECTED, IDS_NEXT_ARGS))
        self.assertEqual("", self.audit(IDS_CHECK_EXPECTED, IDS_CHECK_ARGS))
        self.assertEqual("", self.audit(IDS_NEXT_ERROR, IDS_NEXT_ARGS))
        self.assertEqual("", self.audit(IDS_CHECK_ERROR, IDS_CHECK_ARGS))
        empty = changed(changed(IDS_NEXT_EXPECTED, "result", "max", to=None), "result", "ids", to=["TASK-001"])
        self.assertEqual("", self.audit(empty, ["ids", "next", "TASK", "--format", "json"]))
        without_commits = changed(changed(empty, "result", "places", "refs", to=0), "result", "places", "worktreeHeads", to=0)
        self.assertEqual("", self.audit(without_commits, ["ids", "next", "TASK", "--format", "json"], steps=[{"overlay": "base"}, {"overlay": "work"}]))

    def test_wrong_next_expectations(self) -> None:
        found = IDS_NEXT["max"]["found"]
        cases: dict[str, tuple[tuple, Any, str]] = {
            "終了コード": (("exitCode",), 1, "終了コードが status passed の 0 でない"),
            "種別": (("result", "kind"), "REQ", "kind が args の種別と一致しない"),
            "個数": (("result", "ids"), ["TASK-100"], "2 個の連続した番号でない"),
            "0の埋め方": (("result", "ids"), ["TASK-0100", "TASK-0101"], "2 個の連続した番号でない"),
            "最大の番号の次でない": (("result", "ids"), ["TASK-101", "TASK-102"], "2 個の連続した番号でない"),
            "場所の数": (("result", "places", "refs"), 2, "places が、1本の履歴の場所の数"),
            "見られないワークツリー": (("result", "unseen"), [{"name": "x", "worktree": "x"}], "unseen がある"),
            "並び": (("result", "max", "found"), found[::-1], "max.found が id・place・path の順でない"),
            "ブランチの名前": (("result", "max", "found", 0, "place", "name"), "other", "1本の履歴の場所でない"),
            "ワークツリーの場所": (("result", "max", "found", 1, "place", "worktree"), "../x", "1本の履歴の場所でない"),
            "置き場": (("result", "max", "found", 0, "path"), "docs/TASK-099.md", "の文書のパスでない"),
            "番号": (("result", "max", "found", 0), {**found[0], "id": "TASK-098", "path": ".spec/tasks/TASK-098.md"}, "番号 99 の文書でない"),
            "ブランチと HEAD の違い": (("result", "max", "found"), found[:2], "branch と worktree-head の文書が一致しない"),
            "版": (("result", "toolVersion"), "0.21.0", f"toolVersion が {validate_fixtures.TOOL_VERSION_PLACEHOLDER} でない"),
        }
        for name, (path, value, wanted) in cases.items():
            with self.subTest(name):
                self.assertIn(wanted, self.audit(changed(IDS_NEXT_EXPECTED, *path, to=value), IDS_NEXT_ARGS))

    def test_wrong_check_expectations(self) -> None:
        added = IDS_CHECK["added"]
        overlap = {"id": "TASK-002", "paths": added[1]["paths"], "found": [{"place": IDS_BRANCH, "path": ".spec/tasks/TASK-002.md", "same": True}]}
        cases: dict[str, tuple[tuple, Any, str]] = {
            "終了コード": (("exitCode",), 1, "終了コードが status passed の 0 でない"),
            "基準版が2つ": (("result", "base"), ["1" * 40, "{{commit:1}}"], "base が、1本の履歴の1つのコミット"),
            "加えた ID の並び": (("result", "added"), added[::-1], "added がコードポイントの順でない"),
            "パスの並び": (("result", "added", 1, "paths"), added[1]["paths"][::-1], "TASK-002 の paths がコードポイントの順でない"),
            "直下だけの種別": (("result", "added", 0, "paths"), [".spec/plans/a/PLAN-001.md"], "PLAN-001 の文書のパスでない"),
            "名前の形": (("result", "added", 1, "paths"), [".spec/tasks/TASK-002x.md"], "TASK-002 の文書のパスでない"),
        }
        for name, (path, value, wanted) in cases.items():
            with self.subTest(name):
                self.assertIn(wanted, self.audit(changed(IDS_CHECK_EXPECTED, *path, to=value), IDS_CHECK_ARGS))
        failed = {**IDS_CHECK_EXPECTED, "exitCode": 1, "result": {**IDS_CHECK, "status": "failed", "overlaps": [overlap]}}
        self.assertIn("1本の履歴なのに overlaps がある", self.audit(failed, IDS_CHECK_ARGS))

    def test_wrong_errors(self) -> None:
        base = {"code": "EXT-BASE-UNAVAILABLE", "severity": "warning", "path": None, "line": None}
        self.assertEqual("", self.audit(changed(IDS_CHECK_ERROR, "result", "diagnostics", to=[base]), IDS_CHECK_ARGS))
        self.assertIn("ids-next が返す診断でない", self.audit(changed(IDS_NEXT_ERROR, "result", "diagnostics", to=[base]), IDS_NEXT_ARGS))
        core = {**base, "code": "EXT-CORE-UNAVAILABLE", "severity": "error"}
        self.assertIn("ids-check が返す診断でない", self.audit(changed(IDS_CHECK_ERROR, "result", "diagnostics", to=[core]), IDS_CHECK_ARGS))
        self.assertIn("path が null でない", self.audit(changed(IDS_NEXT_ERROR, "result", "diagnostics", 0, "path", to=".spec"), IDS_NEXT_ARGS))

    def test_the_initial_branch_is_fixed(self) -> None:
        """最初のブランチの名前は、Git の既定でなく INITIAL_BRANCH で決まる。"""
        for branch in (run_fixtures.INITIAL_BRANCH, "other"):
            tmp = Path(tempfile.mkdtemp(dir=self.tmp))
            directory = write_fixture(tmp, MANIFEST, EXPECTED)
            with self.subTest(branch), mock.patch.object(run_fixtures, "INITIAL_BRANCH", branch):
                work = run_fixtures.prepare(directory, MANIFEST, Path(tempfile.mkdtemp(dir=self.tmp)))
                self.assertEqual(f"refs/heads/{branch}\n", harness.git(work, "symbolic-ref", "HEAD").decode())


class TaskDoneToolsTest(TemporaryDirectoryCase):
    """task-done の結果の比べ方（run_fixtures.py）と監査（validate_fixtures.py、16_task_done §1〜§5）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def base_fixture(self) -> tuple[dict, dict, dict]:
        manifest = {
            **MANIFEST,
            "covers": [],
            "args": ["task", "done", "TASK-001", "--format", "json"],
            "steps": [{"overlay": "base", "commitDate": "2026-01-01T00:00:00+00:00"}],
        }
        result = {
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": validate_fixtures.TOOL_VERSION_PLACEHOLDER,
            "operation": "task-done",
            "status": "passed",
            "dryRun": False,
            "tasks": [
                {
                    "id": "TASK-001",
                    "status": "passed",
                    "changed": True,
                    "writtenPaths": [".spec/tasks/TASK-001.md"],
                    "coreDiagnostics": [],
                }
            ],
            "docBuild": {
                "status": "skipped",
                "reason": "not-configured",
                "outputDir": None,
                "written": [],
                "unchanged": [],
                "deleted": [],
            },
            "lint": {"status": "passed", "onlyNewWarnings": False},
            "diagnostics": [],
        }
        expected = {
            "exitCode": 0,
            "stdout": "json",
            "result": result,
            "files": [{"path": ".spec/tasks/TASK-001.md", "change": "modified", "text": "status: done\n"}],
        }
        files = {"base/.spec/bitz.yaml": FILES["base/.spec/bitz.yaml"], "base/.spec/tasks/TASK-001.md": "status: open\n"}
        return manifest, expected, files

    def audit(self, manifest: dict, expected: dict, files: dict[str, str]) -> list[str]:
        directory = write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), manifest, expected, files)
        return validate_fixtures.audit_fixture(directory, *self.schemas)[0]

    def test_compare_strips_wording_and_partially_matches_core_diagnostics(self) -> None:
        _, expected, _ = self.base_fixture()
        actual = copy.deepcopy(expected["result"])
        actual["toolVersion"] = TEST_TOOL_VERSION
        actual["tasks"][0]["message"] = "TASK-001 の状態を done に更新しました"
        self.assertEqual([], run_fixtures.compare(expected, 0, json.dumps(actual).encode(), b"", tool_version=TEST_TOOL_VERSION))

        failed_expected = {
            "exitCode": 1,
            "stdout": "json",
            "result": {
                **expected["result"],
                "status": "failed",
                "tasks": [
                    {
                        "id": "TASK-001",
                        "status": "failed",
                        "changed": False,
                        "writtenPaths": [],
                        "coreDiagnostics": [{"code": "SPEC-STATE-TRANSITION-001", "severity": "error", "resultStatus": "failed"}],
                    }
                ],
                "docBuild": None,
                "lint": None,
            },
        }
        failed_actual = copy.deepcopy(failed_expected["result"])
        failed_actual["toolVersion"] = TEST_TOOL_VERSION
        failed_actual["tasks"][0]["message"] = "遷移できません"
        failed_actual["tasks"][0]["coreDiagnostics"][0] |= {
            "summary": "禁止された状態遷移です",
            "suggestedAction": "状態を確認してください",
            "source": {"kind": "file", "workspaceId": "root", "path": ".spec/tasks/TASK-001.md"},
            "specRefs": ["TECH-018"],
        }
        self.assertEqual([], run_fixtures.compare(failed_expected, 1, json.dumps(failed_actual).encode(), b"", tool_version=TEST_TOOL_VERSION))
        wrong_code = changed(failed_actual, "tasks", 0, "coreDiagnostics", 0, "code", to="SPEC-OTHER-001")
        self.assertIn("tasks[0].coreDiagnostics[0].code", "\n".join(run_fixtures.compare(failed_expected, 1, json.dumps(wrong_code).encode(), b"", tool_version=TEST_TOOL_VERSION)))
        wrong_len = changed(failed_actual, "tasks", 0, "coreDiagnostics", to=[])
        self.assertIn("件数が一致しない", "\n".join(run_fixtures.compare(failed_expected, 1, json.dumps(wrong_len).encode(), b"", tool_version=TEST_TOOL_VERSION)))

    def test_validate_task_done_invariants(self) -> None:
        manifest, expected, files = self.base_fixture()
        self.assertEqual([], self.audit(manifest, expected, files))
        cases: dict[str, tuple[dict, dict, str]] = {
            "終了コード": (manifest, changed(expected, "exitCode", to=1), "終了コードが status passed の 0 でない"),
            "dryRun 不一致": (manifest, changed(expected, "result", "dryRun", to=True), "dryRun が --dry-run の有無と一致しない"),
            "tasks[].message を書いた": (manifest, changed(expected, "result", "tasks", 0, "message", to="文言"), "tasks[] に message を書いている"),
            "coreDiagnostics[].summary を書いた": (
                manifest,
                changed(expected, "result", "tasks", 0, "coreDiagnostics", to=[{"code": "X", "summary": "文言"}]),
                "自然文 summary を書いている",
            ),
            "tasks の順が args と不一致": (
                {**manifest, "args": ["task", "done", "TASK-002", "--format", "json"]},
                expected,
                "tasks の ID の並びが args の指定順",
            ),
            "changed と writtenPaths の不一致": (manifest, changed(expected, "result", "tasks", 0, "changed", to=False), "changed が writtenPaths の有無と一致しない"),
            "lint.onlyNewWarnings 不一致": (
                {**manifest, "args": ["task", "done", "TASK-001", "--only-new-warnings", "--format", "json"]},
                expected,
                "lint.onlyNewWarnings が --only-new-warnings の有無と一致しない",
            ),
            "status 集約の不一致": (manifest, changed(expected, "result", "status", to="passed_with_warnings"), "status が工程結果と診断から決まる passed でない"),
            "files が writtenPaths と不一致": (manifest, changed(expected, "files", to=[]), "files が tasks[].writtenPaths および docBuild の変更と対応しない"),
            "--no-doc-build で reason 不一致": (
                {**manifest, "args": ["task", "done", "TASK-001", "--no-doc-build", "--format", "json"]},
                expected,
                "--no-doc-build 指定時は docBuild が skipped / no-doc-build でなければならない",
            ),
            "--no-doc-build 未指定なのに reason が no-doc-build": (
                manifest,
                changed(expected, "result", "docBuild", "reason", to="no-doc-build"),
                "--no-doc-build 未指定なのに docBuild.reason が no-doc-build である",
            ),
            "全 TASK 通過なのに docBuild が null": (
                manifest,
                changed(changed(expected, "result", "docBuild", to=None), "result", "lint", to=None),
                "全 TASK が通過したのに docBuild が null である",
            ),
            "docBuild skipped なのに lint が null": (
                manifest,
                changed(expected, "result", "lint", to=None),
                "docBuild が skipped なのに lint が null である",
            ),
        }
        for name, (m, e, wanted) in cases.items():
            with self.subTest(name):
                found = self.audit(m, e, files)
                self.assertTrue(any(wanted in p for p in found), found)


class ToolVersionPlaceholderTest(TemporaryDirectoryCase):
    """REQ-041: toolVersion プレースホルダの監査・抽出・差し込み・照合（03 §3・§4・§5 の1・§7）。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schemas = validate_fixtures.load_schemas()

    def test_validate_accepts_placeholder_and_passes_schema(self) -> None:
        """REQ-041:AC-01: {{toolVersion}} を受理し、仮 semver 置換でスキーマ適合を確かめる。"""
        directory = write_fixture(self.tmp, MANIFEST, EXPECTED)
        self.assertEqual([], validate_fixtures.audit_fixture(directory, *self.schemas)[0])

    def test_validate_rejects_literal_version_and_invalid_strings(self) -> None:
        """REQ-041:AC-01: 直書きの版番号・別文字列・欠落を監査エラーとして検出する。"""
        cases: dict[str, Any] = {
            "直書き版 0.22.3": "0.22.3",
            "直書き版 1.0.0": "1.0.0",
            "別プレースホルダ": "{{version}}",
            "別文字列": "latest",
            "空文字列": "",
            "欠落": ...,
        }
        for name, value in cases.items():
            with self.subTest(name):
                directory = write_fixture(Path(tempfile.mkdtemp(dir=self.tmp)), expected=changed(EXPECTED, "result", "toolVersion", to=value))
                problems = validate_fixtures.audit_fixture(directory, *self.schemas)[0]
                self.assertTrue(any(f"toolVersion が {validate_fixtures.TOOL_VERSION_PLACEHOLDER} でない" in p for p in problems), problems)

    def test_parse_cli_version_valid_and_invalid_formats(self) -> None:
        """REQ-041:AC-02: bitz-sdd <semver> の厳密形式のみを受理し、不正形式を ValueError とする。"""
        for stdout, wanted in (
            ("bitz-sdd 0.22.3\n", "0.22.3"),
            ("bitz-sdd 0.0.0\r\n", "0.0.0"),
            ("bitz-sdd 12.34.56", "12.34.56"),
        ):
            with self.subTest(stdout=stdout):
                self.assertEqual(wanted, run_fixtures.parse_cli_version(stdout))
        for bad in (
            "",
            "\n",
            "0.22.3\n",
            "other-cli 0.22.3\n",
            "bitz-sdd 01.2.3\n",
            "bitz-sdd 0.22.3-rc1\n",
            "bitz-sdd 0.22\n",
            "bitz-sdd 0.22.3.4\n",
            "bitz-sdd 0.22.3 extra\n",
            "bitz-sdd 0.22.3\nextra\n",
            "bitz-sdd 0.22.3\n\n",
            " bitz-sdd 0.22.3\n",
            "bitz-sdd  0.22.3\n",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    run_fixtures.parse_cli_version(bad)

    def test_fetch_cli_version_errors(self) -> None:
        """REQ-041:AC-02: 非 0 終了・不正出力・実行不能コマンドで RuntimeError を送出する。"""
        with self.subTest("非 0 終了"):
            cli = RunTest.cli(self, version_stdout="", version_stderr="boom\n", version_exit=2)
            with self.assertRaises(RuntimeError) as ctx:
                run_fixtures.fetch_cli_version(cli)
            self.assertIn("終了コード 2", str(ctx.exception))
        with self.subTest("不正出力"):
            cli = RunTest.cli(self, version_stdout="bitz-sdd invalid\n", version_exit=0)
            with self.assertRaises(RuntimeError) as ctx:
                run_fixtures.fetch_cli_version(cli)
            self.assertIn("形式が不正", str(ctx.exception))
        with self.subTest("実行不能"):
            with self.assertRaises(RuntimeError) as ctx:
                run_fixtures.fetch_cli_version(str(self.tmp / "no-such-cli"))
            self.assertIn("CLI を起動できない", str(ctx.exception))

    def test_main_fails_on_invalid_cli_version_and_fetches_once(self) -> None:
        """REQ-041:AC-02: main() は --version 失敗で終了コード 1 とし、通常実行時は 1 回だけ版を取得する。"""
        fixtures_dir = self.tmp / "fixtures"
        write_fixture(fixtures_dir, name="TOOL-TEST-001", manifest={**MANIFEST, "id": "TOOL-TEST-001"})
        write_fixture(fixtures_dir, name="TOOL-TEST-002", manifest={**MANIFEST, "id": "TOOL-TEST-002"})
        with mock.patch.object(run_fixtures, "FIXTURES", fixtures_dir):
            bad_cli = RunTest.cli(self, version_stdout="broken\n", version_exit=0)
            code, lines = self.call_main(run_fixtures.main, "--cli", bad_cli)
            self.assertEqual(1, code)
            self.assertTrue(any("CLI の版を取得できない" in line for line in lines), lines)

            good_cli = RunTest.cli(self)
            with mock.patch.object(run_fixtures, "fetch_cli_version", wraps=run_fixtures.fetch_cli_version) as spy:
                code, lines = self.call_main(run_fixtures.main, "--cli", good_cli)
            self.assertEqual(0, code, lines)
            self.assertEqual(1, spy.call_count)
            self.assertEqual("2 件中 2 件が一致した", lines[-1])

    def test_core_status_does_not_invoke_cli_version(self) -> None:
        """REQ-041:AC-02: --core-status 時は --cli --version を呼ばない。"""
        fixtures_dir = self.tmp / "fixtures"
        write_fixture(fixtures_dir, expected={"exitCode": 0, "stdout": "text"})
        with mock.patch.object(run_fixtures, "FIXTURES", fixtures_dir), mock.patch.object(
            run_fixtures, "fetch_cli_version", side_effect=AssertionError("fetch_cli_version must not be called")
        ):
            code, lines = self.call_main(run_fixtures.main, "--core-status", "--cli", str(self.tmp / "no-such-cli"))
        self.assertEqual(0, code, lines)
        self.assertIn("対象外", "\n".join(lines))

    def test_run_tool_version_match_and_mismatch(self) -> None:
        """REQ-041:AC-03: 取得した版と実出力 toolVersion の一致で通過し、不一致を失敗として検出する。"""
        directory = write_fixture(self.tmp)
        matching_cli = RunTest.cli(self, result={**RESULT, "toolVersion": "1.2.3"}, version_stdout="bitz-sdd 1.2.3\n")
        self.assertEqual([], run_fixtures.run_one(directory, matching_cli, "no-core")[1])

        mismatching_cli = RunTest.cli(self, result={**RESULT, "toolVersion": "1.2.4"}, version_stdout="bitz-sdd 1.2.3\n")
        problems = run_fixtures.run_one(directory, mismatching_cli, "no-core")[1]
        self.assertEqual(1, len(problems), problems)
        self.assertIn("結果が一致しない", problems[0])
        self.assertIn("1.2.3", problems[0])
        self.assertIn("1.2.4", problems[0])

    def test_substitute_tool_version_does_not_mutate_input(self) -> None:
        """REQ-041:AC-03/AC-04: substitute_tool_version は入力を破壊せず、非プレースホルダや非 JSON 期待値も安全に扱う。"""
        original = copy.deepcopy(EXPECTED)
        substituted = run_fixtures.substitute_tool_version(original, "2.3.4")
        self.assertEqual(validate_fixtures.TOOL_VERSION_PLACEHOLDER, original["result"]["toolVersion"])
        self.assertEqual("2.3.4", substituted["result"]["toolVersion"])

        text_expected = {"exitCode": 0, "stdout": "text"}
        self.assertEqual(text_expected, run_fixtures.substitute_tool_version(text_expected, "2.3.4"))


if __name__ == "__main__":
    unittest.main()
