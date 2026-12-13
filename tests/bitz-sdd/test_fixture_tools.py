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

import plan_reference
import run_fixtures
import validate_fixtures

FIXTURE_ID = "TOOL-TEST-001"
ERROR = {"code": "NOTE-SCHEMA", "severity": "error", "path": ".spec/notes/NOTE-001.md", "line": None}
WARNING = {"code": "NOTE-SIZE", "severity": "warning", "path": ".spec/notes/NOTE-002.md", "line": None}
RESULT = {
    "schemaVersion": "1.0",
    "tool": "bitz-sdd",
    "toolVersion": validate_fixtures.TOOL_VERSION,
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
    "toolVersion": validate_fixtures.TOOL_VERSION,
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
# 1つ目の引数のファイルに書いた操作を行い、決めた標準出力、標準エラー出力、終了コードを返す。
FAKE_CLI = """\
import json, os, subprocess, sys
from pathlib import Path
plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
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


def with_messages(result: dict) -> dict:
    """CLI が返す形（診断に message がある）にする。"""
    return {**result, "diagnostics": [{**diagnostic, "message": "文言"} for diagnostic in result["diagnostics"]]}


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

    def cli(self, *, result: Any = RESULT, stdout: str | None = None, stderr: str = "", exit_code: int = 1, action: str = "") -> str:
        """偽の CLI の argv。result（message を補う）か stdout を返し、action を実行する。"""
        directory = Path(tempfile.mkdtemp(dir=self.tmp))
        text = json.dumps(with_messages(result)) if stdout is None else stdout
        (directory / "cli.py").write_text(FAKE_CLI, encoding="utf-8")
        (directory / "plan.json").write_text(json.dumps({"action": action, "stdout": text, "stderr": stderr, "exit": exit_code}), encoding="utf-8")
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
            "スキーマの違反": (self.cli(stdout=json.dumps(changed(with_messages(RESULT), "diagnostics", 0, "message", to=...))), "スキーマに合わない"),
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
        conditions = [condition for phase in actual["phases"] for condition in phase["conditions"]]
        for condition in conditions:
            condition["reasons"] = ["文言"]
        self.assertEqual([], run_fixtures.compare(expected, 0, json.dumps(actual).encode(), b""))
        conditions[0]["result"] = "stale" if conditions[0]["result"] != "stale" else "failed"
        self.assertIn("結果が一致しない", "\n".join(run_fixtures.compare(expected, 0, json.dumps(actual).encode(), b"")))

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
            expected = {"exitCode": 0, "stdout": "json", "result": result}
            self.assertEqual([], run_fixtures.compare(expected, 0, json.dumps(result).encode(), b""))
            broken = changed(result, "written", 0, "change", to="modified")
            problems = run_fixtures.compare({**expected, "result": broken}, 0, json.dumps(broken).encode(), b"")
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
            "args の差し込み": (("args",), ["lint", "--base", "{{commit:1}}"], "args の {{commit:N}} は置き換えない"),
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


# 規則を1か所ずつ壊した計算。(08_plan_status の節。ほかの規範はその番号も書く, 壊し方, plan_reference.py の元の式, 壊した式, 食い違う fixture)
# fixture は、見分けるものの1つだけを書く。壊しても結果が変わりえない式（Core の check が先に失敗する場合など）は入れない。
MUTATIONS = [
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
    ("2.2", "範囲の文書の implements を見ない", 'found += data.get("implements") or []', 'pass', "PLAN-STATUS-RANGE-001"),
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
    ("2.3", "ステージした変更を見ない", 'self.git("diff", "--cached", *diff, commit, "--")', 'b""', "PLAN-STATUS-STALE-002"),
    ("2.3", "作業ツリーの変更を見ない", '                + self.git("diff", *diff, "--")\n', '', "PLAN-REGRESSION-001"),
    ("2.3", "未追跡のファイルを見ない", '                + self.git("ls-files", "--others", "--exclude-standard", "--full-name", "-z")\n', '', "PLAN-STATUS-STALE-001"),
    ("2.3", "無視したファイルも見る", '"--others", "--exclude-standard", ', '"--others", ', "PLAN-STATUS-STALE-001"),
    ("2.3", "名前の変更の元を見ない", '"--no-renames"', '"--find-renames"', "PLAN-STATUS-STALE-002"),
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
    ("2.4", "保護するパスの実の位置を見ない", 'return self.widen(found)[0]', 'return found', "PLAN-STATUS-LINK-002"),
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
    ("5", "manual の条件の文を見ない", 'any(entry["condition"] == value for entry in confirmed)', 'bool(confirmed)', "PLAN-STATUS-MANUAL-001"),
    ("5", "check: clean をいつも通す", '{"check": check, "lint": lint, "review": PASSED}', '{"check": PASSED, "lint": lint, "review": PASSED}', "PLAN-STATUS-CORE-FAILED-002"),
    ("5", "lint: clean をいつも通す", '{"check": check, "lint": lint, "review": PASSED}', '{"check": check, "lint": PASSED, "review": PASSED}', "PLAN-STATUS-CORE-FAILED-002"),
    ("5", "lint: clean が警告でも落ちる", 'any(d["severity"] == "error" for d in diagnostics)', 'bool(diagnostics)', "PLAN-STATUS-EXIT-001"),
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
    ("5.2", "レビューの帯を独立性より先に見る", 'elif not review["independence"]["independent"]:', 'elif not review["independence"]["independent"] and not lower(review["riskBand"]):', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "レビューの独立性を見ない", 'elif not review["independence"]["independent"]:', 'elif False:', "PLAN-REGRESSION-001"),
    ("5.2", "帯が null の品質計画とレビューを通す", 'return value is None or BANDS', 'return value is not None and BANDS', "PLAN-STATUS-QUALITY-003"),
    ("5.2", "帯が等しくても低いとする", 'BANDS.index(value) < BANDS.index(band)', 'BANDS.index(value) <= BANDS.index(band)', "PLAN-STATUS-EVIDENCE-001"),
    ("5.2", "required の証拠が0件でも通す", '        if not required:\n            return UNKNOWN\n', '', "PLAN-STATUS-QUALITY-001"),
    ("5.2", "required でない証拠も求める", 'for item in plan["evidencePlan"] if item["priority"] == "required"}', 'for item in plan["evidencePlan"]}', "PLAN-STATUS-EVIDENCE-001"),
    ("5.2", "集まっていない証拠を unknown とする", 'if name in judged), FAILED))', 'if name in judged), UNKNOWN))', "PLAN-STATUS-EVIDENCE-001"),
    ("5.2", "古い証拠を、集まっている証拠より先に見る", '(("集まっている", PASSED), ("古い", STALE),', '(("古い", STALE), ("集まっている", PASSED),', "PLAN-STATUS-EVIDENCE-002"),
    ("5.3", "レビューの決定で人の確認を求めない", '(review is not None and review["decision"] in ("not_ready", "unknown")) or ', '', "PLAN-STATUS-HUMAN-001"),
    ("5.3", "決定が unknown のレビューで人の確認を求めない", 'in ("not_ready", "unknown")', 'in ("not_ready",)', "PLAN-STATUS-HUMAN-001"),
    ("5.3", "検査の変更で人の確認を求めない", ' or bool(self.check_changes(task))\n        if not in_lint', '\n        if not in_lint', "PLAN-STATUS-HUMAN-001"),
    ("5.3", "通過の記録があっても人の確認を求める", 'if not in_lint and needs_human and not passed:', 'if not in_lint and needs_human:', "PLAN-STATUS-HUMAN-001"),
    ("6.1", ".spec/bitz.yaml を保護しない", 'found = [".spec/bitz.yaml", ".github/workflows/"]', 'found = [".github/workflows/"]', "PLAN-STATUS-PROTECT-001"),
    ("6.1", ".github/workflows/ を保護しない", 'found = [".spec/bitz.yaml", ".github/workflows/"]', 'found = [".spec/bitz.yaml"]', "PLAN-STATUS-PROTECT-004"),
    ("6.1", "承認していない文書の試験も保護する", ' and data.get("status") == "approved":', ':', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "TECH の試験を保護しない", 'kind in ("requirements", "technical") and', 'kind == "requirements" and', "PLAN-STATUS-PROTECT-001"),
    ("6.1", "REQ の試験を保護しない", 'kind in ("requirements", "technical") and', 'kind == "technical" and', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "保護するパスを今の版だけで決める", '[self.docs] + ([self.documents_at(self.base)] if self.base else [])', '[self.docs]', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "保護するパスを基準版だけで決める", '[self.docs] + ([self.documents_at(self.base)] if self.base else [])', '([self.documents_at(self.base)] if self.base else [])', "PLAN-STATUS-PROTECT-006"),
    ("6.1", "今の版の設定を見ない", 'settings.append((self.root / CONFIG).read_bytes())', 'pass', "PLAN-STATUS-PROTECT-008"),
    ("6.1", "基準版の設定を見ない", 'settings += [self.blob(blob) for _, blob in self.tree(self.base, CONFIG)]', 'pass', "PLAN-STATUS-PROTECT-007"),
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
    ("7", "active でない PLAN にも警告を出す", 'if not usable or plan["status"] != "active":', 'if not usable:', "PLAN-REGRESSION-002"),
    ("7", "PLAN-REGRESSION を、通過の記録がない段階にも出す", '                if "passed" in phase:\n                    judged', '                if True:\n                    judged', "PLAN-REGRESSION-002"),
    ("7", "PLAN-REGRESSION で stale を見ない", 'in_lint=True) in (FAILED, STALE)', 'in_lint=True) in (FAILED,)', "PLAN-REGRESSION-001"),
    ("7", "PLAN-REGRESSION を unknown でも出す", 'in_lint=True) in (FAILED, STALE)', 'in_lint=True) != PASSED', "PLAN-REGRESSION-002"),
    ("7", "PLAN-REGRESSION で manual の条件も見る", '("tasks", "spec", "verify", "quality", "phase")]\n                    if any(self.condition(plan_id, plan, phase, item, in_lint=True) in (FAILED, STALE)', '("tasks", "spec", "verify", "quality", "phase", "manual")]\n                    if any(self.condition(plan_id, plan, phase, item, in_lint=True) in (FAILED, STALE) or "manual" in item and self.condition(plan_id, plan, phase, item) != PASSED', "PLAN-STATUS-MANUAL-001"),
    ("7", "PLAN-CHECK-CHANGED を、通過の記録がある段階に出さない", 'if "passed" in phase or phase["id"] == current_phase(plan):', 'if phase["id"] == current_phase(plan):', "PLAN-CHECK-CHANGED-008"),
    ("7", "PLAN-CHECK-CHANGED を、今の段階に出さない", 'if "passed" in phase or phase["id"] == current_phase(plan):', 'if "passed" in phase:', "PLAN-STATUS-GATE-002"),
    ("7", "PLAN-CHECK-CHANGED を、対象でない段階にも出す", 'if "passed" in phase or phase["id"] == current_phase(plan):', 'if True:', "PLAN-CHECK-CHANGED-002"),
    ("7", "PLAN-CHECK-CHANGED で検査の変更を見ない", 'if changed or self.exit_changed(plan_id, plan, phase):', 'if self.exit_changed(plan_id, plan, phase):', "PLAN-STATUS-PROTECT-009"),
    ("7", "PLAN-CHECK-CHANGED で exit の変更を見ない", 'if changed or self.exit_changed(plan_id, plan, phase):', 'if changed:', "PLAN-STATUS-GATE-002"),
    ("7", "PLAN-CHECK-CHANGED を、exit の変更を判定できないときも出す", 'if changed or self.exit_changed(plan_id, plan, phase):', 'if changed or self.exit_changed(plan_id, plan, phase) is not False:', "PLAN-STATUS-CORE-FAILED-002"),
    ("8.1", "検査の変更を判定できないとき、空の配列とする", ' for name in self.check_changes(task)] if self.base_usable else None', ' for name in self.check_changes(task)]', "PLAN-STATUS-CORE-FAILED-002"),
    ("8.1", "解決済みの指摘も数える", 'sum(not finding["resolved"] for finding in value["findings"])', 'len(value["findings"])', "PLAN-STATUS-REVIEW-001"),
    ("8.1", "PLAN の重複を見ない", 'if len(files) != 1 or not files[0][3]:', 'if not files or not files[0][3]:', "EXT-PLAN-UNAVAILABLE-003"),
    ("8.2", "active でない PLAN の着手できる TASK を出す", 'if plan["status"] != "active" or current is None:', 'if current is None:', "PLAN-STATUS-SPEC-001"),
    ("8.2", "open でない TASK も着手できるとする", 'if task["status"] == "open" and all(', 'if all(', "PLAN-STATUS-DISPLAY-001"),
    ("8.2", "requires の TASK を見ない", 'if task["status"] == "open" and all(len(docs) == 1 and docs[0][0]["status"] == "done" for docs in required):', 'if task["status"] == "open":', "PLAN-NEXT-001"),
    ("8.2", "requires の取りやめた TASK を済んだとする", 'docs[0][0]["status"] == "done" for docs', 'docs[0][0]["status"] != "open" for docs', "PLAN-NEXT-001"),
    ("8.2", "requires の TASK でない ID も見る", ' if TASK_ID.fullmatch(v)]', ']', "PLAN-NEXT-001"),
    ("8.3", "訂正をそのまま表示する", 'if state in (None, "訂正") else state', 'if state is None else state', "PLAN-STATUS-DISPLAY-001"),
    ("8.3", "最初の記録の状態を表示する", '                    state = match.group(1).strip()\n', '                    state = state or match.group(1).strip()\n', "PLAN-STATUS-DISPLAY-001"),
    ("8.3", "語彙にない状態も数える", ' and match.group(1).strip() in ("進行中", "停止", "完了待ち", "訂正"):', ':', "PLAN-STATUS-DISPLAY-001"),
    ("8.3", "完了した TASK に JOURNAL の状態を表示する", '        if task["status"] != "open":\n            return {"done": "完了", "cancelled": "取りやめ"}[task["status"]]\n', '', "PLAN-STATUS-DISPLAY-001"),
    ("07 §2", "PLAN-PASS-BY の違反で PLAN を使えなくする", 'if any(error.schema.get("x-diagnostic") != "PLAN-PASS-BY" for error in errors):', 'if any(True for _ in errors):', "EXT-PLAN-UNAVAILABLE-006"),
    ("07 §2", "段階の ID の重複を認める", 'return len(set(names)) == len(names) and all(', 'return all(', "PLAN-STATUS-PHASE-002"),
    ("07 §2", "通過の日付の実在を見ない", ' and all(real_date(p["passed"]["at"]) for p in data["phases"] if "passed" in p)', '', "PLAN-STATUS-PHASE-002"),
    ("01 §4.3", "今の版の Core の文書の BOM を除かない", 'data = frontmatter(path.read_bytes(), strip_bom=True)', 'data = frontmatter(path.read_bytes(), strip_bom=False)', "PLAN-STATUS-RANGE-004"),
    ("01 §4.3", "コミットの版の Core の文書の BOM を除かない", 'frontmatter(self.blob(blob), strip_bom=True)', 'frontmatter(self.blob(blob), strip_bom=False)', "PLAN-STATUS-RANGE-004"),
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
            manifest, expected = run_fixtures.load_fixture(directory)
            return run_fixtures.prepare(directory, manifest, tmp), manifest, expected

        with ThreadPoolExecutor(max_workers=6) as pool:
            cls.prepared = dict(zip(names, pool.map(prepare, names), strict=True))

    def test_unbroken_rules_agree(self) -> None:
        for name, (work, manifest, expected) in self.prepared.items():
            with self.subTest(name):
                self.assertTrue(plan_reference.applies(expected))
                self.assertEqual([], plan_reference.compare(plan_reference.compute(work, manifest, expected), expected))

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


if __name__ == "__main__":
    unittest.main()
