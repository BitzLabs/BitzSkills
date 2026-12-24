"""PR で `bitz-sdd scope` を実行するジョブ `task-scope` と、`scope_report.py` の試験（REQ-027 の AC-09〜AC-13）。

読み替えと文面の組み立ては、関数を直接呼んで確かめる。ジョブの手順は、`.github/workflows/ci.yml` から `run` のシェルを取り出し、
合成の Git の履歴に当てて `bash -e` で実行する。`scope` は、決めた出力と終了コードを返す偽の `uv` に替える。最後の1件だけは、
本物の `uv` と `scope` で実行する。GitHub のランナーがログから命令を読む動作は、`runner_commands` でまねる。

子のプロセスを起動するので、unit の層（`tests/unit/`）に置かない。
`uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_scope_report.py`
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, NamedTuple

from ruamel.yaml import YAML

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tests/tools/scope_report.py"
CI_WORKFLOW = ROOT / ".github/workflows/ci.yml"
SCHEMA = ROOT / "plugins/bitz-sdd/schemas/scope-result.schema.json"
CHILD_TIMEOUT = 120
SUMMARY_LIMIT = 1024 * 1024  # GitHub の、1つの手順の要約の上限

JOB = "task-scope"
CORE_COMMAND = "run --project plugins/bitz-core bitz --version"
SCOPE_COMMAND = "run --project plugins/bitz-sdd bitz-sdd scope --base {base} --format json"

_spec = importlib.util.spec_from_file_location("scope_report", TOOL)
assert _spec is not None and _spec.loader is not None
scope_report = importlib.util.module_from_spec(_spec)
sys.modules["scope_report"] = scope_report  # dataclass が、モジュールを名前で引く
_spec.loader.exec_module(scope_report)

BASE = "0123456789" * 4
EMPTY_EXCLUDED: dict[str, list[Any]] = {"journal": [], "plans": [], "records": [], "taskDocuments": [], "generated": []}

# パス、`changes` の項目、理由の文に入れる、悪い文字列
HOSTILE = [
    "::error::owned",
    "  ::error file=a::owned",
    "\u3000::warning::owned",
    "\x0b::notice::owned",
    "a\n::error::owned",
    "a\r::error::owned",
    "a\r\n::add-mask::owned",
    "a\u2028::error::owned",
    "a\u2029::error::owned",
    "a\x85::error::owned",
    "::::error::owned",
    "a ##[error]owned",
    "###[error]owned",
    "##[stop-commands]owned",
    "::stop-commands::owned",
    "a`<script>alert(1)</script>`",
    "`",
    "``` \n# 見出し\n```",
    "`" * 100 + "<img src=x>",
    "</code></details><script>",
    "<!-- ",
    "| a | b |",
    "[text](https://example.invalid)",
    "![image](https://example.invalid/a.png)",
    "https://example.invalid/ www.example.invalid",
    "@octocat #1 GH-1 org/repo#1",
    "# 見出し",
    "- [ ] 項目",
    "**太字** _斜体_ ~~取消~~ $x$ &lt;",
    "\u202eexe.txt",
    "\u2066a\u2069",
    "a\u200bb\ufeff",
    "\x1b[31mred\x1b[0m",
    "\udc80",
    "a\\u0060",
    " 両端の空白 ",
    "%0A::error::owned",
]
# 示すときに残ってはいけない文字（双方向の制御、行の区切り、制御、書式、サロゲート、U+0020 のほかの空白）
HIDDEN = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\xa0\u2000-\u200f\u2028-\u202f\u205f-\u206f\u3000\ufeff\ud800-\udfff]")


def scope_result(status: str = "passed", **changes: Any) -> dict[str, Any]:
    """`scope` の結果。変えるキーだけを指定する。`excluded` は、指定した種類だけを替える。"""
    result: dict[str, Any] = {
        "schemaVersion": "1.0", "tool": "bitz-sdd", "toolVersion": "0.16.0", "operation": "scope", "status": status,
        "base": BASE, "requested": [], "compared": [{"id": "TASK-001", "path": ".spec/tasks/TASK-001.md"}], "waiting": [],
        "added": [], "outside": [], "outsideWorkspace": [], "inside": [], "diagnostics": [],
    }
    excluded = {**EMPTY_EXCLUDED, **changes.pop("excluded", {})}
    return {**result, **changes, "excluded": excluded}


def error_result(*messages: str, path: str | None = None, line: int | None = None) -> dict[str, Any]:
    diagnostics = [{"code": "EXT-BASE-UNAVAILABLE", "severity": "warning", "path": path, "line": line, "message": message}
                   for message in messages]
    return scope_result("error", base=None, compared=[], diagnostics=diagnostics)


def encode(result: Any) -> bytes:
    return json.dumps(result).encode("ascii")


def hostile_result() -> dict[str, Any]:
    """信頼できない文字列が現れるすべての場所に、悪い文字列を入れた結果。"""
    paths = [text for text in HOSTILE if not text.startswith("/")]
    return scope_result(
        "failed", outside=paths, outsideWorkspace=paths,
        compared=[{"id": f"TASK-{100 + index}", "path": path} for index, path in enumerate(paths)],
        waiting=[{"id": f"TASK-{200 + index}", "path": path, "requires": ["TASK-100"]} for index, path in enumerate(paths)],
        added=[{"id": "TASK-100", "new": True, "changes": paths}],
        inside=[{"path": path, "tasks": ["TASK-100", "TASK-101"]} for path in paths],
        excluded={"journal": paths, "plans": paths, "taskDocuments": paths, "generated": paths,
                  "records": [{"path": path, "task": None, "compared": False} for path in paths]
                  + [{"path": path, "task": "TASK-100", "compared": True} for path in paths]})


def report(exit_code: int, raw: bytes, errors: bytes = b"") -> tuple[str, str, str]:
    """要約、ログ、命令の文面。"""
    judgement = scope_report.judge(exit_code, raw)
    lines, sections = scope_report.report_parts(judgement)
    raw_lines = scope_report._raw_lines("標準エラー出力", errors) + scope_report._raw_lines("標準出力", raw)
    return (scope_report.summary_text(lines, sections), scope_report.log_text(lines, sections, raw_lines, "token"),
            scope_report.command_line(judgement))


def runner_commands(log: str, *, honor_stop: bool = True) -> list[tuple[str, str]]:
    """ランナーがログから読む命令の `(名前, データ)`。

    ランナーは、行の先頭の空白を除いてから `::名前 属性::データ` を、行のどこでも `##[名前]データ` を探す。
    `honor_stop` を偽にすると、`::stop-commands::` を無視し、文字列そのものが無害かを見られる。
    """
    commands: list[tuple[str, str]] = []
    token: str | None = None
    for line in re.split(r"\r\n|\r|\n", log):
        found = re.match(r"::([^ :]*)[^:]*(?::[^:]+)*::(.*)", line.lstrip()) or re.search(r"##\[([^\] ]*)[^\]]*\](.*)", line)
        if not found:
            continue
        name, data = found.group(1), found.group(2)
        if token is not None:
            token = None if name == token else token
        elif name == "stop-commands" and honor_stop:
            token = data
        else:
            commands.append((name, data))
    return commands


def without_code_spans(text: str) -> str:
    """要約から、1行の中で閉じるコードスパンを除いた残り。"""
    return re.sub(r"`[^`\n]+`", "", text)


class JudgeTests(unittest.TestCase):
    """AC-10、AC-11: 終了コードと結果の読み替え。"""

    def test_finished_comparison(self) -> None:
        outside, workspace = {"outside": ["a.txt"]}, {"outsideWorkspace": ["b.txt"]}
        for exit_code, result in ((0, scope_result()), (1, scope_result("failed", **outside)),
                                  (1, scope_result("failed", **workspace)), (1, scope_result("failed", **outside, **workspace))):
            with self.subTest(exit_code=exit_code, result=result):
                self.assertEqual(scope_report.judge(exit_code, encode(result)), scope_report.Judgement(None, result))

    def test_every_other_pair_fails(self) -> None:
        """終了コードと状態の組は、2つだけが正しい。"""
        results = {"passed": scope_result(), "failed": scope_result("failed", outside=["a.txt"]), "error": error_result("理由")}
        for exit_code in (-9, 0, 1, 2, 3, 4, 127, 255):
            for status, result in results.items():
                if (exit_code, status) in ((0, "passed"), (1, "failed")):
                    continue
                with self.subTest(exit_code=exit_code, status=status):
                    reason = scope_report.judge(exit_code, encode(result)).reason
                    self.assertIn(f"終了コード {exit_code} ", f"{reason} ")

    def test_unreadable_results(self) -> None:
        valid = scope_result("failed", outside=["a.txt"])
        record = {"path": "a", "task": None, "compared": False}
        cases: dict[str, bytes] = {
            "空": b"", "空白だけ": b" \n", "途中まで": encode(valid)[:-1], "後に続く文字": encode(valid) + b"x", "UTF-8 でない": b'"\xff"',
            "深い入れ子": b"[" * 200_000, "オブジェクトでない": b"[]", "null": b"null", "空のオブジェクト": b"{}",
            "加わったキー": encode({**valid, "unknown": []}),
            **{f"{key} がない": encode({name: value for name, value in valid.items() if name != key}) for key in valid},
        }
        changed: dict[str, list[Any]] = {
            "schemaVersion": ["2.0"], "tool": ["bitz"], "operation": ["lint"], "status": ["error", "ok", []],
            "base": [None, "HEAD", BASE + "\n", BASE.upper().replace("0", "A")],
            "compared": [["TASK-001"], [{"id": "TASK-1", "path": "a"}], [{"id": "TASK-001\n", "path": "a"}],
                         [{"id": "TASK-００１", "path": "a"}], [{"id": "TASK-001", "path": "/a"}], [{"id": "TASK-001"}]],
            "waiting": [[{"id": "TASK-001", "path": "a", "requires": []}]],
            "added": [[{"id": "TASK-001", "new": False, "changes": []}], [{"id": "TASK-001", "new": 1, "changes": ["a"]}],
                      [{"id": "TASK-001", "new": True, "changes": [1]}]],
            "outside": [[], [1], [""], ["/a"], "a.txt", {"a": 1}, None], "outsideWorkspace": [None, [None]],
            "inside": [[{"path": "a", "tasks": []}], [{"path": "a", "tasks": ["a"]}], ["a"]],
            "excluded": [[], {}, {**EMPTY_EXCLUDED, "other": []}, {**EMPTY_EXCLUDED, "journal": [1]},
                         {**EMPTY_EXCLUDED, "records": [{**record, "compared": True}]},
                         {**EMPTY_EXCLUDED, "records": [{**record, "task": "x"}]}],
            "diagnostics": [None, error_result("理由")["diagnostics"]],
        }
        cases |= {f"{key}: {value!r}": encode({**valid, key: value}) for key, values in changed.items() for value in values}
        for name, raw in cases.items():
            for exit_code in (0, 1):
                with self.subTest(case=name, exit_code=exit_code):
                    judgement = scope_report.judge(exit_code, raw)
                    self.assertIn("の結果を読めない", str(judgement.reason))
                    self.assertIsNone(judgement.result)

    def test_status_must_match_the_lists(self) -> None:
        for name, result in {
            "passed で範囲の外がある": scope_result(outside=["a"]), "passed でワークスペースの外がある": scope_result(outsideWorkspace=["a"]),
            "failed で範囲の外がない": scope_result("failed"), "error で診断がない": error_result(),
            "error で一覧がある": {**error_result("理由"), "outside": ["a"]},
            "error で比べないファイルがある": {**error_result("理由"), "excluded": {**EMPTY_EXCLUDED, "journal": ["a"]}},
            "error で基準版がある": {**error_result("理由"), "base": BASE},
        }.items():
            with self.subTest(case=name), self.assertRaises(scope_report.ResultError):
                scope_report.parse_result(encode(result))

    def test_shape_follows_the_schema_and_the_fixtures(self) -> None:
        """形の確かめ方が、結果のスキーマのキーと同じで、受入れの fixture の期待値のすべてを読める。"""
        self.assertEqual(set(scope_report.SHAPE), set(json.loads(SCHEMA.read_text(encoding="utf-8"))["required"]))
        statuses = set()
        for path in sorted((ROOT / "fixtures/bitz-sdd/cases").glob("*/expected.json")):
            expected = json.loads(path.read_text(encoding="utf-8"))
            result = expected.get("result")
            if not isinstance(result, dict) or result.get("operation") != "scope":
                continue
            if result["base"] is not None:
                result["base"] = BASE  # 期待値は、実行のたびに決まるコミットの置き場を書く
            for entry in result["diagnostics"]:
                entry.setdefault("message", "理由")  # 期待値は、文を持たない
            with self.subTest(case=path.parent.name):
                judgement = scope_report.judge(expected["exitCode"], encode(result))
                self.assertEqual((judgement.reason is None, judgement.result), (expected["exitCode"] in (0, 1), result))
            statuses.add(result["status"])
        self.assertEqual(statuses, {"passed", "failed", "error"})


class TextTests(unittest.TestCase):
    """AC-09、AC-12、AC-13: 要約とログの文面。"""

    maxDiff = None

    def test_summary_shows_every_list(self) -> None:
        result = scope_result(
            "failed", outside=["a.txt"], outsideWorkspace=["b.txt"],
            compared=[{"id": "TASK-001", "path": "t1.md"}, {"id": "TASK-002", "path": "t2.md"}],
            waiting=[{"id": "TASK-003", "path": "t3.md", "requires": ["TASK-001", "TASK-002"]}],
            added=[{"id": "TASK-001", "new": False, "changes": ["src/", ""]}, {"id": "TASK-003", "new": True, "changes": []}],
            inside=[{"path": "src/a", "tasks": ["TASK-001"]}, {"path": "src/b", "tasks": ["TASK-001", "TASK-002"]}],
            excluded={"journal": ["j.md"], "records": [
                {"path": "r1", "task": "TASK-009", "compared": False}, {"path": "r2", "task": None, "compared": False},
                {"path": "r3", "task": "TASK-001", "compared": True}]})
        summary, log, command = report(1, encode(result))
        self.assertEqual(summary, f"""\
### TASK の変更範囲との比較（REQ-027）

- 結果: 範囲の外のファイル 1 件、ワークスペースの外のファイル 1 件
- 基準版: {BASE}
- 範囲の外のファイルは、このジョブの失敗にしない。PR の本文に、ファイルと理由を書く

#### 範囲の外のファイル（1 件）

- `a.txt`

#### ワークスペースの外のファイル（リポジトリのルートからのパス）（1 件）

- `b.txt`

#### 比べた TASK（2 件）

- TASK-001 `t1.md`（範囲に入ったファイル: 2 件）
- TASK-002 `t2.md`（範囲に入ったファイル: 1 件）

#### 待っている TASK（比べていない）（1 件）

- TASK-003 `t3.md`（待っている相手: TASK-001、TASK-002）

#### 変更範囲に加えた項目（3 件）

- TASK-001（基準版にある TASK）: `src/`
- TASK-001（基準版にある TASK）: （空の文字列）
- TASK-003（基準版にない TASK）: 項目なし

#### 比べる TASK のものでない記録（2 件）

- `r1`（TASK-009）
- `r2`（TASK の ID なし）

#### TASK-001 の範囲に入ったファイル（2 件）

- `src/a`
- `src/b`

#### TASK-002 の範囲に入ったファイル（1 件）

- `src/b`

#### ほかの比べないファイル（2 件）

- ほか 2 件を示していない。すべての一覧は、このジョブのログにある

""")
        self.assertIn('|   - JOURNAL: "j.md"\n', log)
        self.assertIn('|   - 比べた TASK の記録: "r3"\n', log)
        self.assertEqual(command, "::warning title=TASK の変更範囲との比較::範囲の外のファイルが 1 件、ワークスペースの外のファイルが 1 件ある。"
                                  "一覧は、ジョブの要約とログで見る\n")

    def test_no_compared_task(self) -> None:
        for exit_code, result in ((0, scope_result(compared=[])), (1, scope_result("failed", compared=[], outside=["a"]))):
            with self.subTest(exit_code=exit_code):
                for text in report(exit_code, encode(result))[:2]:
                    self.assertIn("比べる TASK がない。比べないファイルを除くすべての変えたファイルを、範囲の外とする\n", text)
        self.assertNotIn("比べる TASK がない", report(0, encode(scope_result()))[0])

    def test_failure_does_not_look_like_a_pass(self) -> None:
        summary, log, command = report(3, encode(error_result("読めない", path="a.md", line=3)), b"trace\n")
        for text in (summary, log):
            self.assertIn("結果: 比べられなかった。範囲の外のファイルがないことを表さない\n", text)
            self.assertIn("終了コード 3 で終わった", text)
            self.assertNotIn("範囲の外のファイル（0 件）", text)
            self.assertIn("`bitz-sdd scope` の出力は、このジョブのログにある\n", text)
        self.assertIn("- EXT-BASE-UNAVAILABLE（warning） `a.md`（3 行目）: `読めない`\n", summary)
        self.assertIn('|   - EXT-BASE-UNAVAILABLE（warning） "a.md"（3 行目）: "読めない"\n', log)
        self.assertIn("|   trace\n", log)
        self.assertTrue(command.startswith("::error title=TASK の変更範囲との比較::`bitz-sdd scope` が終了コード 3 で終わった"))

    def test_item_limit(self) -> None:
        """AC-12: 件数の上限で切ると、示していない件数を要約に、すべてをログに示す。"""
        limit = scope_report.SECTION_ITEMS
        for count, rest in ((limit, 0), (limit + 1, 1), (limit + 30, 30)):
            with self.subTest(count=count):
                paths = [f"src/{index:04d}.txt" for index in range(count)]
                summary, log, _ = report(1, encode(scope_result("failed", outside=paths)))
                self.assertIn(f"#### 範囲の外のファイル（{count} 件）\n", summary)
                self.assertEqual([path for path in paths if f"- `{path}`\n" in summary], paths[:limit])
                self.assertEqual(re.findall(r"- ほか (\d+) 件を示していない", summary), [str(rest)] if rest else [])
                self.assertEqual([path for path in paths if f'|   - "{path}"\n' in log], paths)

    def test_size_limits(self) -> None:
        """AC-12: 長い文字列と多くの一覧でも要約の上限を超えず、示した数と示していない数の和が、全体の数になる。"""
        long_path = "\x01" * 4000
        many = [f"{index:04d}{long_path}" for index in range(60)]
        tasks = [f"TASK-{index:04d}" for index in range(3000)]
        huge = scope_result(
            "failed", outside=many, outsideWorkspace=many, compared=[{"id": task, "path": many[0]} for task in tasks[:100]],
            waiting=[{"id": "TASK-9999", "path": many[1], "requires": tasks}],
            added=[{"id": "TASK-9999", "new": True, "changes": ["x" * 200_000, *many]}],
            inside=[{"path": path, "tasks": tasks[:10]} for path in many])
        wide = scope_result("failed", outside=["a"], inside=[{"path": "a", "tasks": tasks}, {"path": "b" * 200, "tasks": tasks}])
        for name, result in {"長い": huge, "多い": wide}.items():
            with self.subTest(case=name):
                summary, log, _ = report(1, encode(result))
                self.assertLess(len(summary.encode("utf-8")), SUMMARY_LIMIT)
                _, sections = scope_report.report_parts(scope_report.judge(1, encode(result)))
                total = sum(len(section.items) for section in sections)
                body = summary.split("\n#### ", 1)[1]
                shown = len(re.findall(r"^- (?!ほか |なし)", body, re.MULTILINE))
                rest = sum(map(int, re.findall(r"^- ほか (\d+) 件", body, re.MULTILINE)))
                dropped = re.findall(r"^大きさの上限のため、ほか (\d+) 個の一覧（延べ (\d+) 件）を示していない。", body, re.MULTILINE)
                self.assertEqual(len(dropped), 1)
                self.assertEqual(shown + rest + int(dropped[0][1]), total)
                self.assertEqual(body.count("#### ") + 1 + int(dropped[0][0]), len(sections))
                self.assertEqual(log.count("\n|   - "), total)

    def test_hostile_strings_in_the_summary(self) -> None:
        """AC-13: 信頼できない文字列は、1行の中で閉じる1つのコードスパンに入る。"""
        failure = error_result(*HOSTILE, path="`a`\n# b")
        for exit_code, result in ((1, hostile_result()), (3, failure)):
            summary = report(exit_code, encode(result))[0]
            with self.subTest(exit_code=exit_code):
                self.assertIsNone(HIDDEN.search(summary))
                rest = without_code_spans(summary)
                for mark in ("`", "<", ">", "[", "]", "|", "@", "://", "www.", "*", "_", "~", "$", "&", "\\", "owned", "octocat"):
                    self.assertNotIn(mark, rest)
                self.assertEqual({line[:2] for line in summary.splitlines() if line}, {"##", "- "})
                self.assertEqual({line for line in summary.splitlines() if re.match(r"#+ .*見出し", line)}, set())
        for text in HOSTILE:
            with self.subTest(text=text):
                self.assertRegex(scope_report.code_span(text), r"\A`[^`\s](?:[^`\n]*[^`\s])?`\Z")
        self.assertEqual(scope_report.code_span(" a`b\n "), r"`\u0020a\u0060b\u000a\u0020`")
        self.assertEqual(scope_report.code_span("  "), r"`\u0020\u0020`")

    def test_visible_keeps_strings_distinguishable(self) -> None:
        self.assertEqual(scope_report.visible("日本語 é/a_b-c.txt"), "日本語 é/a_b-c.txt")
        self.assertEqual(scope_report.visible("\n\\u000a\U000e0001\u202e\udc80"), r"\u000a\\u000a\U000e0001\u202e\udc80")
        self.assertEqual(len({scope_report.visible(text) for text in HOSTILE}), len(HOSTILE))
        for character in "\u034f\u115f\u2800\u3164\ufe0f\U000e0100":  # 印字できるとされるが、見えない文字
            self.assertEqual(scope_report.visible(f"a{character}b"), f"a{scope_report._escape(character)}b")
        self.assertEqual(scope_report.visible("か\u3099ガ範囲"), "か\u3099ガ範囲")  # 濁点の結合文字は替えない

    def test_hostile_strings_in_the_log(self) -> None:
        """AC-13: 命令を止める印があってもなくても、ログの文字列は命令にならない。どちらの守りも、もう片方に頼らない。"""
        errors = "\n".join(HOSTILE).encode("utf-8", "surrogateescape") + b"\xff\n"
        raw_output = "\n".join(HOSTILE).encode("utf-8", "surrogateescape")
        for name, (exit_code, raw) in {"範囲の外": (1, encode(hostile_result())), "比べられない": (3, encode(error_result(*HOSTILE))),
                                       "読めない": (0, raw_output)}.items():
            with self.subTest(case=name):
                _, log, command = report(exit_code, raw, errors)
                self.assertIsNone(HIDDEN.search(log))
                self.assertEqual(runner_commands(log), [])
                self.assertEqual(runner_commands(log, honor_stop=False), [("stop-commands", "token"), ("token", "")])
                lines = log.splitlines()
                self.assertEqual((lines[0], lines[-1]), ("::stop-commands::token", "::token::"))
                self.assertEqual({line[:2] for line in lines[1:-1]}, {"| "})
                for mark in ("::", "##["):
                    self.assertNotIn(mark, "\n".join(lines[1:-1]))
                self.assertEqual(runner_commands(log + command), [("error" if exit_code != 1 else "warning", command.split("::", 2)[2][:-1])])
                self.assertNotIn("owned", command)

    def test_runner_model_finds_the_hostile_commands(self) -> None:
        """この試験のランナーのまねが、無害にしていない文字列を命令とみなす。"""
        expected = {"error", "warning", "notice", "add-mask", "stop-commands"}
        raw = "\n".join(HOSTILE)
        self.assertEqual({name for name, _ in runner_commands(raw, honor_stop=False)} & expected, expected)
        self.assertEqual(runner_commands("a\n::stop-commands::t\n::error::x\n##[error]y\n::t::\n::error::z"), [("error", "z")])


class StepRun(NamedTuple):
    code: int
    log: str
    summary: str
    commands: list[str]  # 偽の uv が受けた引数。`scope` には、BITZ_SDD_CORE の値を続ける
    base: str
    root: Path


# `scope` の実行では、決めたファイルの内容を出し、決めた終了コードで終わる
FAKE_UV = """\
#!/bin/sh
case "$*" in
  *" bitz-sdd scope "*)
    printf '%s\\n' "$* CORE=$BITZ_SDD_CORE" >> "$FAKE_LOG"
    cat "$FAKE_STDOUT"
    cat "$FAKE_STDERR" >&2
    exit "$FAKE_EXIT" ;;
esac
printf '%s\\n' "$*" >> "$FAKE_LOG"
exit "$FAKE_CORE_EXIT"
"""


def job_step() -> dict[str, Any]:
    return load_jobs()[JOB]["steps"][-1]


def load_jobs() -> dict[str, Any]:
    return YAML(typ="safe", pure=True).load(CI_WORKFLOW.read_text(encoding="utf-8"))["jobs"]


class StepCase(unittest.TestCase):
    """ジョブの手順のシェルを、合成のリポジトリのマージコミットに当てて実行する。"""

    maxDiff = None

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-task-scope-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.root = self.home / "repo"
        self.environment = {key: value for key, value in os.environ.items()
                            if not key.startswith(("GIT_", "COVERAGE_")) and key not in ("VIRTUAL_ENV", "PYTHONPATH")}
        self.environment |= {
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Sandbox", "GIT_AUTHOR_EMAIL": "sandbox@example.invalid",
            "GIT_COMMITTER_NAME": "Sandbox", "GIT_COMMITTER_EMAIL": "sandbox@example.invalid",
            "RUNNER_TEMP": str(self.home), "GITHUB_STEP_SUMMARY": str(self.home / "summary.md"), "PYTHONDONTWRITEBYTECODE": "1",
        }
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")

    def git(self, *args: str) -> str:
        return subprocess.run(["git", *args], cwd=self.root, env=self.environment, capture_output=True, text=True,
                              timeout=CHILD_TIMEOUT, check=True).stdout.strip()

    def commit(self, files: dict[str, str]) -> str:
        for path, text in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8")
        self.git("add", "--", *files)
        self.git("commit", "-q", "-m", "変更")
        return self.git("rev-parse", "HEAD")

    def merge_history(self, base: dict[str, str], feature: dict[str, str], side: dict[str, str]) -> str:
        """`base` から分かれた PR の枝と `main` を統合したコミットをチェックアウトし、1番目の親（`main` の先端）を返す。"""
        self.commit(base)
        self.git("checkout", "-q", "-b", "feature")
        self.commit(feature)
        self.git("checkout", "-q", "main")
        parent = self.commit(side)
        self.git("checkout", "-q", "--detach")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "feature")
        return parent

    def execute(self) -> subprocess.CompletedProcess[bytes]:
        script = self.home / "step.sh"
        script.write_text(job_step()["run"], encoding="utf-8")
        return subprocess.run(["bash", "-e", str(script)], cwd=self.root, env=self.environment, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, timeout=CHILD_TIMEOUT, check=False)

    def summary(self) -> str:
        path = self.home / "summary.md"
        return path.read_text(encoding="utf-8") if path.exists() else ""


class FakeScopeStepTests(StepCase):
    """AC-09〜AC-13: 決めた出力と終了コードの `scope` に対する、手順の全体の動作。"""

    def setUp(self) -> None:
        super().setUp()
        (self.root / "tests").symlink_to(ROOT / "tests")
        self.base = self.merge_history({"a.txt": "0\n"}, {"b.txt": "1\n"}, {"c.txt": "2\n"})
        directory = self.home / "bin"
        directory.mkdir()
        (directory / "uv").write_text(FAKE_UV, encoding="utf-8")
        (directory / "uv").chmod(0o755)
        self.environment["PATH"] = f"{directory}{os.pathsep}{self.environment['PATH']}"

    def run_step(self, exit_code: int, output: bytes, errors: bytes = b"", *, core_exit: int = 0) -> StepRun:
        files = {"FAKE_STDOUT": output, "FAKE_STDERR": errors, "FAKE_LOG": b""}
        for name, content in files.items():
            (self.home / name).write_bytes(content)
        self.environment |= {**{name: str(self.home / name) for name in files},
                             "FAKE_EXIT": str(exit_code), "FAKE_CORE_EXIT": str(core_exit)}
        (self.home / "summary.md").write_bytes(b"")
        completed = self.execute()
        commands = (self.home / "FAKE_LOG").read_text(encoding="utf-8").splitlines()
        return StepRun(completed.returncode, completed.stdout.decode("utf-8"), self.summary(), commands, self.base, self.root)

    def assert_scope_called_once(self, run: StepRun) -> None:
        core = f"{run.root}/plugins/bitz-core/.venv/bin/bitz"
        self.assertEqual(run.commands, [CORE_COMMAND, f"{SCOPE_COMMAND.format(base=run.base)} CORE={core}"], run.log)

    def test_job_result(self) -> None:
        """AC-10、AC-11: 終了コードと結果の組ごとの、ジョブの終了コードと命令。"""
        passed, outside = encode(scope_result()), encode(scope_result("failed", outside=["a", "b"]))
        workspace = encode(scope_result("failed", outsideWorkspace=["a"]))
        failure = encode(error_result("理由"))
        cases: dict[str, tuple[int, bytes, int, list[str], str]] = {
            "範囲の外がない": (0, passed, 0, [], "範囲の外のファイル 0 件"),
            "範囲の外がある": (1, outside, 0, ["warning"], "範囲の外のファイル 2 件、ワークスペースの外のファイル 0 件"),
            "ワークスペースの外だけがある": (1, workspace, 0, ["warning"], "範囲の外のファイル 0 件、ワークスペースの外のファイル 1 件"),
            "比べられない": (3, failure, 1, ["error"], "終了コード 3 で終わった"),
            "引数の誤り": (4, b"", 1, ["error"], "終了コード 4 で終わった"),
            "ほかの終了コード": (2, passed, 1, ["error"], "終了コード 2 で終わった"),
            "強制終了": (137, outside, 1, ["error"], "終了コード 137 で終わった"),
            "終了コード1で出力がない": (1, b"", 1, ["error"], "結果を読めない（終了コード 1）: 標準出力が空である"),
            "終了コード0で出力がない": (0, b"", 1, ["error"], "結果を読めない（終了コード 0）: 標準出力が空である"),
            "壊れた JSON": (1, outside[:-5], 1, ["error"], "結果を読めない（終了コード 1）: 標準出力を JSON として読めない"),
            "0 と failed": (0, outside, 1, ["error"], "終了コード 0 と、結果の状態 `failed` が合わない"),
            "1 と passed": (1, passed, 1, ["error"], "終了コード 1 と、結果の状態 `passed` が合わない"),
            "1 と error": (1, failure, 1, ["error"], "終了コード 1 と、結果の状態 `error` が合わない"),
        }
        for name, (exit_code, output, expected, commands, text) in cases.items():
            with self.subTest(case=name):
                run = self.run_step(exit_code, output)
                self.assertEqual((run.code, [command for command, _ in runner_commands(run.log)]), (expected, commands), run.log)
                self.assertIn(text, run.summary)
                self.assertIn(text, run.log)
                self.assert_scope_called_once(run)

    def test_reasons_are_shown(self) -> None:
        """AC-11: `scope` の標準エラー出力と、読めなかった標準出力をログに示す。"""
        run = self.run_step(4, b"broken output\n", "bitz-sdd: 引数の誤り\n".encode())
        self.assertIn("|   broken output\n", run.log)
        self.assertIn("|   bitz-sdd: 引数の誤り\n", run.log)
        self.assertIn("|   note\n", self.run_step(0, encode(scope_result()), b"note\n").log)

    def test_hostile_strings(self) -> None:
        """AC-13: 手順の全体の出力から読める命令は、道具が書く注意か失敗だけである。止める印は、実行のたびに変わる。"""
        errors = "\n".join(HOSTILE).encode("utf-8", "surrogateescape")
        tokens = []
        for exit_code, output, name in ((1, encode(hostile_result()), "warning"), (3, encode(error_result(*HOSTILE)), "error"),
                                        (0, errors, "error")):
            with self.subTest(exit_code=exit_code):
                run = self.run_step(exit_code, output, errors)
                self.assertEqual([command for command, _ in runner_commands(run.log)], [name], run.log)
                stop, resume, last = runner_commands(run.log, honor_stop=False)
                self.assertEqual((stop[0], resume, last[0]), ("stop-commands", (stop[1], ""), name))
                self.assertRegex(stop[1], r"\A[0-9a-f]{32}\Z")
                tokens.append(stop[1])
                self.assertIsNone(HIDDEN.search(run.log + run.summary))
                self.assertNotIn("owned", without_code_spans(run.summary))
        self.assertEqual(len(set(tokens)), 3)

    def test_truncated_list_is_complete_in_the_log(self) -> None:
        """AC-12。"""
        paths = [f"src/{index:04d}" for index in range(300)]
        run = self.run_step(1, encode(scope_result("failed", outside=paths)))
        self.assertIn("- ほか 250 件を示していない。すべての一覧は、このジョブのログにある\n", run.summary)
        self.assertEqual(re.findall(r'"(src/\d{4})"', run.log), paths)

    def test_environment_errors_fail(self) -> None:
        """基準版を決められないか、Core を用意できなければ、`scope` を実行せずに失敗する。要約を書けない場合も失敗する。"""
        run = self.run_step(0, encode(scope_result()), core_exit=2)
        self.assertEqual((run.code, run.commands, run.summary), (2, [CORE_COMMAND], ""))
        summary, self.environment["GITHUB_STEP_SUMMARY"] = self.environment["GITHUB_STEP_SUMMARY"], str(self.home / "none/summary.md")
        run = self.run_step(0, encode(scope_result()))
        self.assertEqual((run.code, [name for name, _ in runner_commands(run.log)]), (1, ["error"]))
        self.environment["GITHUB_STEP_SUMMARY"] = summary
        self.git("checkout", "-q", "--orphan", "single")
        self.git("commit", "-q", "-m", "親のないコミット")
        run = self.run_step(0, encode(scope_result()))
        self.assertEqual((run.code, run.commands, run.summary), (1, [], ""))
        self.assertIn(("error", "基準版 HEAD^1 をコミットへ解決できません"), runner_commands(run.log))


class MissingOutputTests(unittest.TestCase):
    def test_unreadable_output_files_fail(self) -> None:
        """AC-11: `scope` の出力のファイルを読めなければ、結果がどうでも失敗する。"""
        with tempfile.TemporaryDirectory(prefix="scope-report-") as temporary:
            home = Path(temporary)
            (home / "there").write_bytes(encode(scope_result()))
            for output, errors in (("none", "there"), ("there", "none")):
                with self.subTest(output=output):
                    run = subprocess.run(
                        [sys.executable, str(TOOL), "--exit-code", "0", "--stdout", str(home / output),
                         "--stderr", str(home / errors), "--github-summary", str(home / "summary.md")], check=False, capture_output=True, text=True, encoding="utf-8")
                    self.assertEqual((run.returncode, [name for name, _ in runner_commands(run.stdout)]), (1, ["error"]))


class RealScopeStepTests(StepCase):
    """本物の `uv`、Core、`scope` を使う、手順の全体の動作。"""

    def test_real_scope(self) -> None:
        def task(number: int, status: str, changes: str, requires: str = "[]") -> str:
            return (f'---\nid: "TASK-{number:03d}"\ntitle: "作業"\nstatus: "{status}"\nrelations:\n  requires: {requires}\n'
                    f"changes: {changes}\n---\n\n# TASK-{number:03d} 作業\n\n## Objective\n\n直す。\n\n"
                    "## Completion Criteria\n\n- 直している\n")

        # 道具とプラグインは、このリポジトリのものを使う。合成のリポジトリでは無視させ、変えたファイルに数えない
        for name in ("plugins", "tests"):
            (self.root / name).symlink_to(ROOT / name)
        evil = "src/`<b>`\n::error::owned ##[error]x"
        parent = self.merge_history(
            {".gitignore": "/plugins\n/tests\n", ".spec/bitz.yaml": 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n',
             ".spec/tasks/TASK-001.md": task(1, "open", '["lib/"]')},
            {".spec/tasks/TASK-001.md": task(1, "open", '["lib/", "doc/"]'),
             ".spec/tasks/TASK-002.md": task(2, "open", '["new/"]', "[TASK-001]"),
             ".spec/extensions/x/TASK-009/r.json": "{}\n", "lib/a.txt": "1\n", evil: "1\n"},
            {"main-only.txt": "2\n"})
        completed = self.execute()
        log, summary = completed.stdout.decode("utf-8"), self.summary()
        self.assertEqual(completed.returncode, 0, log)
        self.assertEqual([name for name, _ in runner_commands(log)], ["warning"], log)
        for text in (f"- 基準版: {parent}\n", "- `src/\\u0060<b>\\u0060\\u000a::error::owned ##[error]x`\n",
                     "- TASK-001 `.spec/tasks/TASK-001.md`（範囲に入ったファイル: 1 件）\n",
                     "- TASK-002 `.spec/tasks/TASK-002.md`（待っている相手: TASK-001）\n",
                     "- TASK-001（基準版にある TASK）: `doc/`\n", "- TASK-002（基準版にない TASK）: `new/`\n",
                     "- `.spec/extensions/x/TASK-009/r.json`（TASK-009）\n",
                     "#### TASK-001 の範囲に入ったファイル（1 件）\n\n- `lib/a.txt`\n"):
            self.assertIn(text, summary, log)
        # 統合先だけの変更は、変えたファイルにならない
        self.assertNotIn("main-only.txt", summary + log)


class JobWiringTests(unittest.TestCase):
    """ジョブ `task-scope` の配線。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.jobs = load_jobs()
        cls.job = cls.jobs[JOB]

    def test_job_shape(self) -> None:
        """PR だけで、`changes` の判定を待たずに動く。権限を広げず、ほかのジョブと同じ版の action だけを使う。"""
        self.assertEqual(set(self.job), {"name", "if", "runs-on", "timeout-minutes", "steps"})
        self.assertEqual((self.job["name"], self.job["if"]), ("TASKの変更範囲との比較", "github.event_name == 'pull_request'"))
        core = self.jobs["core-unit"]
        self.assertEqual(self.job["runs-on"], core["runs-on"])
        self.assertEqual(self.job["steps"][:2], core["steps"][:2])  # checkout（全履歴）と setup-uv
        self.assertEqual([set(step) for step in self.job["steps"][2:]], [{"name", "run"}])
        workflow = YAML(typ="safe", pure=True).load(CI_WORKFLOW.read_text(encoding="utf-8"))
        self.assertEqual(workflow["permissions"], {"contents": "read"})

    def test_step_shows_output_only_through_the_tool(self) -> None:
        """AC-13: `scope` の出力はファイルに受け、`scope_report.py` だけが示す。式をシェルに埋め込まない。"""
        script = job_step()["run"]
        self.assertNotIn("${{", script)
        self.assertEqual(script.count("bitz-sdd scope "), 1)
        self.assertIn('--format json > "$RUNNER_TEMP/scope.json" 2> "$RUNNER_TEMP/scope-stderr.txt" || code=$?\n', script)
        self.assertEqual(script.count("scope.json"), 2)
        self.assertEqual(script.count("scope-stderr.txt"), 2)

    def test_required_checks_do_not_depend_on_this_job(self) -> None:
        """必須のチェックに影響しない。どのジョブも待たず、方針ファイルの必須のチェックの名前にもない。"""
        for name, job in self.jobs.items():
            self.assertNotIn(JOB, job.get("needs", []), name)
            self.assertNotIn(f"needs.{JOB}", str(job), name)
        policy = (ROOT / ".github/bitz-github.toml").read_text(encoding="utf-8")
        self.assertIn(f'"{self.jobs["unit"]["name"]}"', policy)
        self.assertNotIn(self.job["name"], policy)


if __name__ == "__main__":
    unittest.main()
