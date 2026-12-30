"""引数（spec/01_共通契約.md §3）、Core の呼び出し（§4）、結果の並びとまとめ（§6）の単体試験。"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bitz_sdd import cli, core
from bitz_sdd.diagnostics import Collector, lint_status
from bitz_sdd.schemas import Schemas

from sddtestlib import TempWorkspace, codes, lint_json, make_fake_core, note_text, run_cli
from test_plan_pass import PassCase, phase_text, plan_text, task_text
from test_plan_status import observation, record_path

SCHEMAS = Schemas.load()


PASS = ["plan", "pass", "PLAN-001", "P1"]
COMMIT = "a" * 40
RECORD = [*PASS, "--by", "hide", "--commit", COMMIT]


class Arguments(unittest.TestCase):
    ERRORS = {
        "コマンドなし": [],
        "未知のコマンド": ["links"],
        "未知のオプション": ["lint", "--unknown"],
        "位置の引数": ["lint", "extra"],
        "値の欠け": ["lint", "--base"],
        "値の位置にオプション": ["lint", "--workspace", "--format", "json"],
        "2回の指定": ["lint", "--format", "json", "--format", "json"],
        "等号の形": ["lint", "--format=json"],
        "format の値": ["lint", "--format", "yaml"],
        "report に --stale がない": ["report"],
        "report に --base": ["report", "--stale", "--base", "HEAD"],
        "lint に --note-days": ["lint", "--note-days", "5"],
        "lint に --stale": ["lint", "--stale"],
        "lint に --now": ["lint", "--now"],
        "--note-days 0": ["report", "--stale", "--note-days", "0"],
        "--note-days 先頭の0": ["report", "--stale", "--note-days", "05"],
        "--note-days 10桁": ["report", "--stale", "--note-days", "1000000000"],
        "--note-days 負": ["report", "--stale", "--note-days", "-1"],
        "--note-days 末尾の改行": ["report", "--stale", "--note-days", "5\n"],
        "--note-days 全角の数字": ["report", "--stale", "--note-days", "５"],
        "lint に --task-days": ["lint", "--task-days", "5"],
        "--task-days 0": ["report", "--stale", "--task-days", "0"],
        "--task-days 先頭の0": ["report", "--stale", "--task-days", "07"],
        "--task-days 10桁": ["report", "--stale", "--task-days", "1000000000"],
        "--task-days の2回の指定": ["report", "--stale", "--task-days", "5", "--task-days", "5"],
        "--task-days の値の欠け": ["report", "--stale", "--task-days"],
        "書き込むコマンド": ["journal", "add"],
        "--stale と --overdue の両方": ["report", "--stale", "--overdue"],
        "--overdue に --note-days": ["report", "--overdue", "--note-days", "5"],
        "--overdue に --task-days": ["report", "--overdue", "--task-days", "5"],
        "--overdue に --base": ["report", "--overdue", "--base", "HEAD"],
        "lint に --overdue": ["lint", "--overdue"],
        "--overdue の2回の指定": ["report", "--overdue", "--overdue"],
        "plan だけ": ["plan"],
        "plan の未知のコマンド": ["plan", "record", "PLAN-001"],
        "plan pass の段階の ID がない": ["plan", "pass", "PLAN-001"],
        "plan pass の逆の順": ["plan", "pass", "P1", "PLAN-001"],
        "plan pass の余分な引数": ["plan", "pass", "PLAN-001", "P1", "P2"],
        "plan pass の段階の ID の形": ["plan", "pass", "PLAN-001", "P01"],
        "plan pass に --base": ["plan", "pass", "PLAN-001", "P1", "--base", "HEAD"],
        "--by のない --commit": [*PASS, "--commit", COMMIT],
        "--by のない --confirm": [*PASS, "--confirm", "1=a"],
        "--by のない --at": [*PASS, "--at", "2026-12-13"],
        "--commit のない --by": [*PASS, "--by", "hide"],
        "--commit の省略": [*PASS, "--by", "hide", "--commit", "HEAD"],
        "--commit の大文字": [*PASS, "--by", "hide", "--commit", "A" * 40],
        "--commit の末尾の改行": [*PASS, "--by", "hide", "--commit", COMMIT + "\n"],
        "--confirm の番号なし": [*RECORD, "--confirm", "a"],
        "--confirm の0": [*RECORD, "--confirm", "0=a"],
        "--confirm の7桁": [*RECORD, "--confirm", "1000000=a"],
        "--confirm の空の文": [*RECORD, "--confirm", "1= "],
        "--confirm の改行": [*RECORD, "--confirm", "1=a\nb"],
        "--confirm の同じ番号": [*RECORD, "--confirm", "1=a", "--confirm", "1=b"],
        "--confirm の UTF-8 で表せない文字": [*RECORD, "--confirm", "1=\udc80"],
        "--by の制御文字": [*PASS, "--by", "a\x7fb", "--commit", COMMIT],
        "--by が空白": [*PASS, "--by", "\u3000", "--commit", COMMIT],
        "--at の実在しない日": [*RECORD, "--at", "2026-02-29"],
        "--at の日時": [*RECORD, "--at", "2026-12-13T10:00Z"],
        "record verify の対象がない": ["record", "verify"],
        "record verify の --plan と TASK": ["record", "verify", "TASK-001", "--plan", "PLAN-001"],
        "record verify の --plan の形": ["record", "verify", "--plan", "PLAN-1"],
        "record verify の --all-phases だけ": ["record", "verify", "--all-phases"],
        "record verify の TASK に --all-phases": ["record", "verify", "TASK-001", "--all-phases"],
        "record verify の2回の --all-phases": ["record", "verify", "--plan", "PLAN-001", "--all-phases", "--all-phases"],
        "plan status に --all-phases": ["plan", "status", "PLAN-001", "--all-phases"],
        "record verify の --plan の値の欠け": ["record", "verify", "--plan", "--timeout", "1"],
        "plan のコマンドより前のオプション": ["plan", "--format", "json", "status", "PLAN-001"],
        "PLAN の ID がない": ["plan", "status"],
        "PLAN の ID が2つ": ["plan", "next", "PLAN-001", "PLAN-001"],
        "PLAN の ID の桁": ["plan", "status", "PLAN-01"],
        "PLAN の ID の全角の数字": ["plan", "status", "PLAN-００１"],
        "PLAN の ID の末尾の改行": ["plan", "status", "PLAN-001\n"],
        "PLAN の ID が空": ["plan", "status", ""],
        "PLAN のファイル名": ["plan", "status", "PLAN-001.md"],
        "plan に --stale": ["plan", "status", "PLAN-001", "--stale"],
        "plan に --now": ["plan", "status", "PLAN-001", "--now"],
        "plan に --task-days": ["plan", "next", "PLAN-001", "--task-days", "1"],
        "plan に --run-verify": ["plan", "status", "PLAN-001", "--run-verify"],
        "plan の --base の値の欠け": ["plan", "status", "PLAN-001", "--base"],
        "plan の --format の値": ["plan", "status", "PLAN-001", "--format", "yaml"],
        "--version とほかの引数": ["--version", "lint"],
        "--help とほかの引数": ["lint", "--help"],
        "短い形": ["-h"],
    }

    def test_errors(self) -> None:
        for name, argv in self.ERRORS.items():
            with self.subTest(name=name):
                with self.assertRaises(cli.ArgumentError):
                    cli.parse_arguments(argv)

    def test_valid(self) -> None:
        self.assertEqual(cli.parse_arguments(["--version"]).command, "--version")
        self.assertEqual(cli.parse_arguments(["--help"]).command, "--help")
        parsed = cli.parse_arguments(["report", "--now", "--note-days", "999999999", "--stale", "--workspace", "w", "--task-days", "1"])
        self.assertEqual(
            parsed.options, {"--now": True, "--note-days": "999999999", "--stale": True, "--workspace": "w", "--task-days": "1"}
        )
        self.assertEqual(parsed.format, "text")
        self.assertEqual(cli.parse_arguments(["lint", "--base", "HEAD~1", "--format", "json"]).format, "json")
        self.assertEqual(
            cli.parse_arguments(["report", "--now", "--overdue", "--workspace", "w"]).options,
            {"--now": True, "--overdue": True, "--workspace": "w"},
        )
        for command in ("status", "next"):
            for argv in (["--base", "HEAD~1", "PLAN-0012", "--format", "json"], ["PLAN-0012", "--format", "json", "--base", "HEAD~1"]):
                parsed = cli.parse_arguments(["plan", command, *argv])
                self.assertEqual((parsed.plan_command, parsed.plan_id), (command, "PLAN-0012"))
                self.assertEqual(parsed.options, {"--base": "HEAD~1", "--format": "json"})

    def test_write_commands(self) -> None:
        """自由な文の値は、-- で始まっていても、オプションの名前と同じでも、そのまま値とする（09_write_commands §2）。"""
        parsed = cli.parse_arguments(
            ["journal", "add", "--did", "--next", "TASK-001", "--next", " --format\r\n続き ", "--status", "進行中", "--format", "json"]
        )
        self.assertEqual((parsed.write_command, parsed.task_ids, parsed.format), (cli.JOURNAL_ADD, ["TASK-001"], "json"))
        self.assertEqual(parsed.items, {"状態": "進行中", "行ったこと": "--next", "次に行うこと": "--format\n続き"})
        parsed = cli.parse_arguments(["plan", "new", "--phase", "--phase", "--phase", "二", "--title", "--serves", "--serves", "MS-002"])
        self.assertEqual((parsed.title, parsed.phases, parsed.serves), ("--serves", ["--phase", "二"], ["MS-002"]))
        parsed = cli.parse_arguments(["record", "verify", "TASK-002", "--timeout", "3600", "TASK-001"])
        self.assertEqual((parsed.task_ids, parsed.options), (["TASK-002", "TASK-001"], {"--timeout": "3600"}))

    def test_plan_pass(self) -> None:
        """--by と --confirm の値は、-- で始まっていても値とし、最初の = より後の全部を文とする（10_plan_pass §1）。"""
        self.assertEqual(cli.parse_arguments(PASS).options, {})
        parsed = cli.parse_arguments(
            ["plan", "pass", "--confirm", "2=--at", "--by", "--commit", "PLAN-001", "--commit", "b" * 64, "P10", "--confirm", "999999= a=b　"]
        )
        self.assertEqual((parsed.write_command, parsed.plan_id, parsed.phase_id), (cli.PLAN_PASS, "PLAN-001", "P10"))
        self.assertEqual((parsed.options["--by"], parsed.options["--commit"]), ("--commit", "b" * 64))
        self.assertEqual(parsed.confirms, {2: "--at", 999999: "a=b"})
        self.assertEqual(cli.parse_arguments([*RECORD, "--at", "2028-02-29"]).options["--at"], "2028-02-29")
        for options in ([], ["--all-phases"]):
            parsed = cli.parse_arguments(["record", "verify", *options, "--plan", "PLAN-001"])
            self.assertEqual((parsed.plan_id, cli.ALL_PHASES in parsed.options), ("PLAN-001", bool(options)))

    def test_help_names_every_option(self) -> None:
        for command in cli.WRITE_COMMANDS:
            self.assertIn(f"bitz-sdd {' '.join(command)}", cli.USAGE)
            for option in cli._write_options(command, SCHEMAS):
                self.assertIn(option, cli.USAGE)

    def test_help_describes_core_quoting_and_no_shell(self) -> None:
        """--help の BITZ_SDD_CORE 説明が POSIX 引用符解釈とシェル不使用を示す（REQ-042:AC-04）。"""
        out = io.StringIO()
        self.assertEqual(cli.run(["--help"], stdout=out, stderr=io.StringIO()), 0)
        help_text = out.getvalue()
        self.assertIn("BITZ_SDD_CORE", help_text)
        self.assertIn("POSIX", help_text)
        self.assertIn("引用符", help_text)
        self.assertIn("シェルを介さず", help_text)

    def test_argument_error_writes_nothing_to_stdout_before_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out, err = io.StringIO(), io.StringIO()
            code = cli.run(["lint", "--workspace", "no-such", "--format", "yaml"], cwd=Path(tmp), environment={}, stdout=out, stderr=err)
            self.assertEqual(code, 4)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("引数の誤り", err.getvalue())

    def test_version(self) -> None:
        out = io.StringIO()
        self.assertEqual(cli.run(["--version"], stdout=out, stderr=io.StringIO()), 0)
        self.assertEqual(out.getvalue(), "bitz-sdd 0.23.0\n")


class CancelledVerify(PassCase):
    def test_cancelled_task_never_satisfies_verify(self) -> None:
        """取りやめた TASK は記録の有無によらず、段階の対象でも ID 指定でも、検証条件を満たさない。"""
        conditions = "      - verify: {scope: phase}\n      - verify: {ids: [TASK-001]}\n"
        head = self.commit(PLAN=plan_text(phase_text("P1", conditions)), T1=task_text(status="open"))
        self.commit(T1=task_text(status="cancelled"))
        for recorded in (False, True):
            with self.subTest(recorded=recorded):
                if recorded:
                    self.ws.write(record_path(head), json.dumps(observation(head)))
                    self.commit()
                code, out, err = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.core)
                self.assertEqual(code, 0, out + err)
                phase = json.loads(out)["phases"][0]
                self.assertFalse(phase["passable"])
                view = self.view(code=1)
                self.assertFalse(view["ready"])
                for result in (phase, view["phase"]):
                    self.assertEqual([item["result"] for item in result["conditions"]], ["failed", "failed"])
                    for item in result["conditions"]:
                        reason = " ".join(item["reasons"])
                        self.assertIn("TASK-001", reason)
                        self.assertIn("x-plan と x-phase", reason)
                        self.assertIn("verify.ids", reason)


class CoreInvocation(unittest.TestCase):
    def test_core_argv(self) -> None:
        self.assertEqual(core.core_argv({}), ["bitz"])
        self.assertEqual(core.core_argv({"BITZ_SDD_CORE": ""}), ["bitz"])
        self.assertEqual(core.core_argv({"BITZ_SDD_CORE": " \t\n"}), ["bitz"])
        self.assertEqual(core.core_argv({"BITZ_SDD_CORE": " uv  run --project p\tbitz "}), ["uv", "run", "--project", "p", "bitz"])
        self.assertEqual(core.core_argv({"BITZ_SDD_CORE": '"/path/with space/bitz" --flag'}), ["/path/with space/bitz", "--flag"])
        self.assertIsNone(core.core_argv({"BITZ_SDD_CORE": '"/unclosed'}))
        self.assertIsNone(core.core_argv({"BITZ_SDD_CORE": '"" --flag'}))

    def _make_executable_fake_core(self, script: Path, record: Path) -> Path:
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text(
            f"#!{sys.executable}\n"
            "import json, os, sys\n"
            f"record = {str(record)!r}\n"
            'with open(record, "a", encoding="utf-8") as stream:\n'
            '    stream.write(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd()}) + "\\n")\n'
            'command = next((a for a in sys.argv[1:] if a in ("doctor", "check")), None)\n'
            'if command == "doctor":\n'
            '    print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))\n'
            'elif command == "check":\n'
            '    print(json.dumps({"status": "passed"}))\n'
            "else:\n"
            "    sys.exit(4)\n",
            encoding="utf-8",
        )
        script.chmod(0o755)
        return script

    def test_quoted_path_with_spaces_launches_core(self) -> None:
        """空白を含むディレクトリ配下の実行可能スクリプトを引用符指定でシェルを介さず起動できる（REQ-042:AC-02）。"""
        for label, quote in (("double", '"'), ("single", "'")):
            with self.subTest(quote=label):
                record = self.ws.tmp / f"record_{label}.jsonl"
                script = self._make_executable_fake_core(self.ws.tmp / "dir with space" / f"fake core {label}", record)
                core_env = f'{quote}{script}{quote} "arg with space" ";echo" "|cat" "$(id)"'
                code, result = lint_json(self.ws.root, core_env)
                self.assertEqual((code, result["status"]), (0, "passed"))
                calls = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(calls), 2)
                self.assertEqual(calls[0]["argv"][:5], ["arg with space", ";echo", "|cat", "$(id)", "doctor"])
                self.assertEqual(calls[1]["argv"][:5], ["arg with space", ";echo", "|cat", "$(id)", "check"])
                self.assertTrue(all(Path(call["cwd"]).resolve() == self.ws.root.resolve() for call in calls))

    def test_invalid_core_argv_reports_unavailable_without_crashing(self) -> None:
        """未閉鎖引用符・末尾バックスラッシュ・先頭空要素で例外終了せず EXT-CORE-UNAVAILABLE（終了コード 3）になる（REQ-042:AC-03）。"""
        for invalid in ('"/path/unclosed', "'unclosed", "bitz \\", '""', "''", '"" --flag'):
            with self.subTest(invalid=invalid):
                code, result = lint_json(self.ws.root, invalid)
                self.assertEqual((code, result["status"]), (3, "error"))
                self.assertEqual(codes(result), [("EXT-CORE-UNAVAILABLE", None, None)])

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.ws.write(".spec/notes/NOTE-001.md", note_text())

    def tearDown(self) -> None:
        self.ws.cleanup()

    def test_doctor_and_check_arguments_without_shell(self) -> None:
        record = self.ws.tmp / "record.jsonl"
        fake = make_fake_core(self.ws.tmp, record=record)
        # シェルの記号は解釈されず、そのまま argv になる
        code, result = lint_json(self.ws.root, fake + " ;echo", extra=["--base", "HEAD"])
        calls = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(
            [call["argv"] for call in calls],
            [
                [";echo", "doctor", "--plugin", "bitz-sdd", "--plugin-version", "0.23.0", "--require-core-api", "^1.0", "--format", "json"],
                [";echo", "check", "--full", "--format", "json", "--base", "HEAD"],
            ],
        )
        self.assertTrue(all(Path(call["cwd"]).resolve() == self.ws.root.resolve() for call in calls))

    def test_doctor_plugin_check_must_pass(self) -> None:
        for name, doctor in {
            "plugin が failed": {"checks": [{"name": "plugin", "status": "failed"}]},
            "plugin の項目がない": {"checks": [{"name": "core", "status": "passed"}]},
            "checks がない": {"status": "passed"},
            "2つの plugin の片方が失敗": {"checks": [{"name": "plugin", "status": "passed"}, {"name": "plugin", "status": "failed"}]},
        }.items():
            with self.subTest(name=name):
                fake = make_fake_core(self.ws.tmp, doctor=doctor)
                code, result = lint_json(self.ws.root, fake)
                self.assertEqual((code, result["status"]), (3, "error"))
                self.assertEqual(codes(result), [("EXT-CORE-UNAVAILABLE", None, None)])

    def test_missing_core_executable(self) -> None:
        code, result = lint_json(self.ws.root, str(self.ws.tmp / "no-such-core"))
        self.assertEqual(codes(result), [("EXT-CORE-UNAVAILABLE", None, None)])

    def test_check_status(self) -> None:
        for status, failed in (("passed", False), ("passed_with_warnings", False), ("failed", True), ("blocked", True)):
            with self.subTest(status=status):
                fake = make_fake_core(self.ws.tmp, check={"status": status})
                code, result = lint_json(self.ws.root, fake)
                present = ("EXT-CORE-CHECK-FAILED", None, None) in codes(result)
                self.assertEqual(present, failed)
                # Core の文書を読む規則（DOC-ORPHAN）は、check が通過状態の場合だけ行う
                self.assertEqual(("DOC-ORPHAN", ".spec/notes/NOTE-001.md", None) in codes(result), not failed)


class SortingAndMerging(unittest.TestCase):
    def test_order_and_merge(self) -> None:
        collector = Collector(SCHEMAS)
        collector.add("NOTE-SIZE", "b.md", "x")
        collector.add("LINK-BROKEN", "a.md", "x", 10)
        collector.add("LINK-BROKEN", "a.md", "x", 9)
        collector.add("NOTE-FACT-EVIDENCE", "a.md", "x", 9)
        collector.add("NOTE-SCHEMA", "a.md", "x")
        collector.add("NOTE-SCHEMA", "a.md", "別の文言")
        collector.add("EXT-CORE-CHECK-FAILED", None, "x")
        collector.add("EXT-BASE-UNAVAILABLE", None, "x")
        collector.add("NOTE-SIZE", "B.md", "x")
        collector.add("NOTE-SIZE", "あ.md", "x")
        collector.add("NOTE-SIZE", "a-b.md", "x")
        self.assertEqual(
            [(d.code, d.path, d.line) for d in collector.sorted()],
            [
                ("EXT-BASE-UNAVAILABLE", None, None),
                ("EXT-CORE-CHECK-FAILED", None, None),
                ("NOTE-SIZE", "B.md", None),
                # コードポイントの順では "-"（U+002D）が "."（U+002E）より先である
                ("NOTE-SIZE", "a-b.md", None),
                ("NOTE-SCHEMA", "a.md", None),
                ("LINK-BROKEN", "a.md", 9),
                ("NOTE-FACT-EVIDENCE", "a.md", 9),
                ("LINK-BROKEN", "a.md", 10),
                ("NOTE-SIZE", "b.md", None),
                ("NOTE-SIZE", "あ.md", None),
            ],
        )

    def test_status(self) -> None:
        collector = Collector(SCHEMAS)
        self.assertEqual(lint_status(collector), "passed")
        collector.add("DOC-ORPHAN", "a", "x")
        self.assertEqual(lint_status(collector), "passed")
        collector.add("NOTE-SIZE", "a", "x")
        self.assertEqual(lint_status(collector), "passed_with_warnings")
        collector.add("NOTE-SCHEMA", "a", "x")
        self.assertEqual(lint_status(collector), "failed")

    def test_unknown_code_is_rejected(self) -> None:
        with self.assertRaises(KeyError):
            Collector(SCHEMAS).add("NOTE-UNKNOWN", None, "x")


class HashSeedIndependence(unittest.TestCase):
    """集合や辞書の列挙の順に結果を依存させない（01 §10）。PYTHONHASHSEED を変えて、別のプロセスで比べる。"""

    def test_results_do_not_depend_on_hash_seed(self) -> None:
        ws = TempWorkspace()
        try:
            fake = make_fake_core(ws.tmp)
            ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_frontmatter="relations:\n  follows: [NOTE-002, NOTE-009]\n  related: [NOTE-008, ADR-009]\n"))
            ws.write(".spec/notes/NOTE-002.md", note_text("NOTE-002", extra_frontmatter="relations:\n  follows: [NOTE-003]\n"))
            ws.write(".spec/notes/NOTE-003.md", note_text("NOTE-003", extra_frontmatter="relations:\n  follows: [NOTE-001]\n"))
            ws.write(".spec/notes/NOTE-004-a.md", note_text("NOTE-004", status="concluded", extra_body="- [FACT] 根拠なし\n[x](missing.md)\n"))
            ws.write(".spec/notes/NOTE-004-b.md", note_text("NOTE-004", question=""))
            ws.write(".spec/notes/NOTE-005.md", "---\nid: [\n---\n")
            ws.write(".spec/notes/NOTE-004/a.png", b"x")
            ws.write(".spec/notes/NOTE-004/b.exe", b"x")
            ws.write(".spec/notes/NOTE-007/c.txt", b"x")
            ws.write(".spec/notes/README.md", "x")
            ws.write(".spec/decisions/ADR-001.md", "---\nid: ADR-001\nstatus: accepted\nx-derived-from: [NOTE-004, NOTE-006]\n---\n\n# ADR-001\n")
            ws.write(".spec/tasks/TASK-001.md", "---\nid: TASK-001\n---\n" + "x\n" * 100)
            ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nunknown: 1\n')
            ws.write(".spec/journal/TASK-001.md", "# TASK-001 経過の記録\n\n## 2026-01-02T00:00Z\n- 状態: 進行中\n\n## 2026-01-01T00:00Z\n- 状態: 停止\n[x](missing.md)\n")
            ws.write(".spec/journal/TASK-002.md", "メモ\n")
            ws.write(".spec/journal/note.txt", "x")
            ws.write("sandbox/b/x", "x")
            ws.write("sandbox/a/x", "x")
            ws.write(".spec/decisions/ADR-002.md", "---\nid: ADR-002\nstatus: proposed\n---\n\n[s](../../sandbox/a/x)\n")
            ws.write(".spec/plans/MS-002.md", "---\nid: MS-002\ntitle: b\nstatus: planned\nrelations:\n  after: [MS-001, MS-009]\n---\n\n# MS-002 b\n")
            ws.write(".spec/plans/MS-001.md", "---\nid: MS-001\ntitle: a\nstatus: done\nrelations:\n  after: [MS-002]\n---\n\n# MS-001 a\n")
            ws.write(
                ".spec/plans/PLAN-001.md",
                "---\nid: PLAN-001\ntitle: p\nstatus: done\nrelations:\n  serves: [MS-001, MS-008]\n  related: [NOTE-077, MS-077]\n"
                "phases:\n  - id: P1\n    title: t\n    exit:\n      - tasks: {ids: [TASK-077], status: done}\n"
                "  - id: P2\n    title: t\n    exit:\n      - lint: clean\n    passed: {commit: abc, at: '2027-01-01'}\n---\n\n# PLAN-001 p\n",
            )
            ws.write(".spec/plans/readme.md", "x")
            ws.write(".spec/tasks/TASK-004.md", "---\nid: TASK-004\nstatus: open\nx-plan: PLAN-001\nx-phase: P9\nchanges: [src/a.py]\n---\n")
            ws.write(".spec/tasks/TASK-005.md", "---\nid: TASK-005\nstatus: open\nx-plan: PLAN-001\n---\n")
            outputs = []
            for seed in ("0", "1", "12345", "random"):
                env = dict(os.environ)
                env.update({"PYTHONHASHSEED": seed, "BITZ_SDD_CORE": fake, "GIT_CEILING_DIRECTORIES": str(ws.tmp)})
                result = subprocess.run(
                    [sys.executable, "-m", "bitz_sdd", "lint", "--format", "json"],
                    cwd=ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 1, result.stderr.decode())
                outputs.append(result.stdout)
            self.assertEqual(len(set(outputs)), 1)
            found = {d["code"] for d in json.loads(outputs[0])["diagnostics"]}
            for expected in (
                "NOTE-FOLLOWS-CYCLE",
                "NOTE-REF-MISSING",
                "EXT-RELATED-MISSING",
                "EXT-ID-DUPLICATE",
                "NOTE-QUESTION",
                "EXT-YAML-INVALID",
                "NOTE-ATTACH-TYPE",
                "NOTE-ATTACH-UNUSED",
                "NOTE-ATTACH-ORPHAN",
                "NOTE-FILE-UNKNOWN",
                "NOTE-FACT-EVIDENCE",
                "LINK-BROKEN",
                "NOTE-CONCLUDED",
                "ADR-ACCEPT-TAGS",
                "TASK-SIZE",
                "EXT-SCHEMA",
                "JOURNAL-FORMAT",
                "JOURNAL-ENTRY",
                "JOURNAL-ORDER",
                "JOURNAL-TASK",
                "JOURNAL-FILE-UNKNOWN",
                "SPIKE-NOTE",
                "SPIKE-REF",
                "MS-AFTER-MISSING",
                "MS-ORDER-CYCLE",
                "PLAN-SERVES-MISSING",
                "PLAN-EXIT-REF",
                "PLAN-PASS-ORDER",
                "PLAN-PASS-BY",
                "PLAN-DONE",
                "PLANS-FILE-UNKNOWN",
                "PLAN-PHASE-UNKNOWN",
                "PLAN-RISK",
                "TASK-EXT-INVALID",
            ):
                self.assertIn(expected, found)
        finally:
            ws.cleanup()

    def test_core_argv_quoting_does_not_depend_on_hash_seed(self) -> None:
        """引用符付き BITZ_SDD_CORE の起動と構文誤り報告が PYTHONHASHSEED に依存しない（REQ-042:AC-04）。"""
        ws = TempWorkspace()
        try:
            script = ws.tmp / "dir with space" / "fake core"
            script.parent.mkdir(parents=True, exist_ok=True)
            script.write_text(
                f"#!{sys.executable}\n"
                "import json, sys\n"
                'command = next((a for a in sys.argv[1:] if a in ("doctor", "check")), None)\n'
                'if command == "doctor":\n'
                '    print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))\n'
                'elif command == "check":\n'
                '    print(json.dumps({"status": "passed"}))\n'
                "else:\n"
                "    sys.exit(4)\n",
                encoding="utf-8",
            )
            script.chmod(0o755)
            for label, core_env, expected_code in (
                ("quoted-space-path", f'"{script}" "arg with space"', 0),
                ("unclosed-quote", '"/unclosed', 3),
            ):
                with self.subTest(case=label):
                    outputs = []
                    for seed in ("0", "1", "12345", "random"):
                        env = dict(os.environ)
                        env.update({"PYTHONHASHSEED": seed, "BITZ_SDD_CORE": core_env, "GIT_CEILING_DIRECTORIES": str(ws.tmp)})
                        result = subprocess.run(
                            [sys.executable, "-m", "bitz_sdd", "lint", "--format", "json"],
                            cwd=ws.root,
                            env=env,
                            capture_output=True,
                            check=False,
                        )
                        self.assertEqual(result.returncode, expected_code, result.stderr.decode())
                        outputs.append(result.stdout)
                    self.assertEqual(len(set(outputs)), 1)
        finally:
            ws.cleanup()


if __name__ == "__main__":
    unittest.main()
