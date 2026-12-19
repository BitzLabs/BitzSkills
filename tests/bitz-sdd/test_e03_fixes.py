"""bitz-sdd 0.12.0 の、実地の利用で見つけた使いにくさの改良（REQ-005、提案40 §3.4 の発見3・6・7・8）の単体試験。

fixture で比べない `reasons`、`message`、text の形と、手元のパスの求め方の細部を確かめる。期待値は規範から決める
（08_plan_status §5.1、§7、§8.1.2、§8.2、09_write_commands §3.5.1、10_plan_pass §9）。
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import test_plan_pass as pp
import test_plan_status as ps
import test_write_commands as wc
from bitz_sdd import cli, localpath
from bitz_sdd.schemas import Schemas

from sddtestlib import BITZ_YAML, codes, make_fake_core, run_cli

SCHEMAS = Schemas.load()


def codes_of(result: dict[str, Any]) -> list[str]:
    return [item["code"] for item in result["diagnostics"]]
LOCAL = "EXT-RECORD-LOCAL-PATH"
COMMAND = "bitz-sdd record verify --plan PLAN-001 --all-phases"


# 10_plan_pass §9: 記録した後の manual の条件（発見3、AC-01）


class ManualAfterTheRecord(pp.PassCase):
    MANUALS = "      - manual: 動作を見た\n      - manual: 記録を読んだ\n      - manual: 動作を見た\n"

    def prepare(self) -> str:
        self.commit(PLAN=pp.plan_text(status="draft"), T1=pp.task_text())
        return self.commit(PLAN=pp.plan_text(pp.phase_text("P1", pp.DONE + self.MANUALS)))

    def manual_rows(self, phase: dict[str, Any]) -> list[dict[str, Any]]:
        return [row for row in phase["conditions"] if row["kind"] == "manual"]

    def test_recorded_manual_conditions_are_passed_without_reasons(self) -> None:
        self.prepare()
        preview = self.view()
        self.assertEqual([row["result"] for row in self.manual_rows(preview["phase"])], ["unknown"] * 3)
        self.assertTrue(all(row["reasons"] for row in self.manual_rows(preview["phase"])))

        result = self.record("1=見た", "2=読んだ")
        self.assertEqual(result["status"], "passed")
        rows = self.manual_rows(result["phase"])
        self.assertEqual([(row["result"], row["reasons"], row["blocking"]) for row in rows], [("passed", [], True)] * 3)
        # ほかの条件は、記録の前の評価のまま
        self.assertEqual(result["phase"]["conditions"][0], preview["phase"]["conditions"][0])

        # 記録をコミットした後の plan status の manual の結果と同じ
        self.commit()
        code, out, err = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.core)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(self.manual_rows(json.loads(out)["phases"][0]), rows)

    def test_text_shows_the_same_results(self) -> None:
        head = self.prepare()
        argv = ["plan", "pass", "PLAN-001", "P1", "--by", "hide", "--commit", head, "--at", pp.AT, "--confirm", "1=見た", "--confirm", "2=読んだ"]
        code, out, _ = run_cli(argv, self.ws.root, self.core)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("条件 manual: passed"), 3, out)
        self.assertNotIn("条件 manual: unknown", out)
        self.assertNotIn("人の確認を待つ", out)


# 08_plan_status §5.1: 新しい記録があるときの reasons（発見6、AC-02）


class ReasonsWithAFreshRecord(ps.PlanCase):
    QUALITY = "      - quality: {scope: phase}\n"

    def setUp(self) -> None:
        super().setUp()
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text(ps.VERIFY + self.QUALITY))
        self.ws.write(".spec/tasks/TASK-001.md", ps.task_text())
        self.first = self.commit()
        self.ws.write(ps.record_path(self.first), json.dumps(ps.observation(self.first)))
        self.ws.write("src/a.py", "2\n")
        self.second = self.commit()

    def conditions(self) -> list[tuple[str, list[str]]]:
        return [(row["result"], row["reasons"]) for row in self.status()["phases"][0]["conditions"]]

    def add_undecided_records(self) -> list[str]:
        """古い記録（setUp）に加えて、古さを判定できない記録と、受け付けない記録を置き、それらのパスを返す。"""
        unknown = "c" * 40  # 記録のコミットがないので、古さを判定できない
        self.ws.write(ps.record_path(unknown), json.dumps(ps.observation(unknown)))
        dirty = ps.observation("d" * 40)
        dirty["rawResult"]["revision"]["dirty"] = True  # 作業ツリーに変更があるまま実行したので、受け付けない
        self.ws.write(ps.record_path("d" * 40), json.dumps(dirty))
        return [ps.record_path(self.first), ps.record_path(unknown), ps.record_path("d" * 40)]

    def test_control_without_a_fresh_record(self) -> None:
        paths = self.add_undecided_records()
        for result, reasons in self.conditions():
            self.assertEqual(result, "stale")
            for path in paths:
                self.assertTrue(any(path in reason for reason in reasons), (path, reasons))

    def test_fresh_pass_hides_the_reasons_of_undecided_records(self) -> None:
        self.add_undecided_records()
        self.ws.write(ps.record_path(self.second), json.dumps(ps.observation(self.second)))
        self.assertEqual(self.conditions(), [("passed", []), ("passed", [])])

    def test_fresh_failure_keeps_its_own_reason_only(self) -> None:
        paths = self.add_undecided_records()
        self.ws.write(ps.record_path(self.second), json.dumps(ps.observation(self.second, status="failed", exitCode=1)))
        for result, reasons in self.conditions():
            self.assertEqual(result, "failed")
            self.assertEqual(len(reasons), 1, reasons)
            self.assertIn(ps.record_path(self.second), reasons[0])
            self.assertIn("通過していない", reasons[0])
            self.assertFalse(any(path in reason for path in paths for reason in reasons))

    def test_invalid_records_are_still_written(self) -> None:
        self.add_undecided_records()
        self.ws.write(ps.record_path(self.second), json.dumps(ps.observation(self.second)))
        broken = ps.record_path("b" * 40)
        self.ws.write(broken, "{")
        for result, reasons in self.conditions():
            self.assertEqual(result, "unknown")
            self.assertEqual(len(reasons), 1, reasons)
            self.assertIn(broken, reasons[0])

    def test_nested_roots_only_from_the_fresh_record(self) -> None:
        (self.ws.root / ps.record_path(self.first)).unlink()
        self.ws.write("src/入れ子/.spec/bitz.yaml", BITZ_YAML)
        third = self.commit()
        self.ws.write(ps.record_path(third), json.dumps(ps.observation(third)))
        self.ws.write("src/a.py", "3\n")
        fourth = self.commit()
        self.ws.write("src/入れ子/a.py", "x")
        # 対照: 新しい記録がなければ、古い記録から求めた入れ子のルートの理由も書く
        for result, reasons in self.conditions():
            self.assertEqual(result, "stale")
            self.assertTrue(any(ps.record_path(third) in reason and "src/入れ子" in reason for reason in reasons), reasons)
        self.ws.write(ps.record_path(fourth), json.dumps(ps.observation(fourth)))
        for result, reasons in self.conditions():
            self.assertEqual(result, "passed")
            self.assertEqual(len(reasons), 1, reasons)
            self.assertIn(ps.record_path(fourth), reasons[0])
            self.assertIn("src/入れ子", reasons[0])


# 08_plan_status §7: PLAN-REGRESSION の message（発見8、AC-03）


class RegressionMessage(ps.PlanCase):
    def regression(self) -> str:
        _, out, _ = run_cli(["lint", "--format", "json"], self.ws.root, self.fake)
        found = [item["message"] for item in json.loads(out)["diagnostics"] if item["code"] == "PLAN-REGRESSION"]
        self.assertEqual(len(found), 1, out)
        return found[0]

    def stale_verify(self, exit_lines: str) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text(exit_lines, passed=True))
        self.ws.write(".spec/tasks/TASK-001.md", ps.task_text())
        first = self.commit()
        self.ws.write(ps.record_path(first), json.dumps(ps.observation(first)))
        self.ws.write("src/a.py", f"{first}\n")  # 呼ぶたびに中身を変える
        self.commit()

    def test_stale_verify_tells_the_command(self) -> None:
        for name, exit_lines in (("scope", ps.VERIFY), ("ids", "      - verify: {ids: [TASK-001]}\n"), ("quality", "      - quality: {scope: phase}\n")):
            with self.subTest(name=name):
                self.stale_verify(exit_lines)
                message = self.regression()
                kind = "quality" if name == "quality" else "verify"
                self.assertIn(f"P1 の {kind} が stale", message)
                self.assertIn(COMMAND, message)
                self.assertIn("コミットしてから", message)
                self.assertIn("ワークスペースのルート", message)
                self.assertNotIn("証拠を集め直", message)

    def test_conditions_and_results_of_each_phase(self) -> None:
        self.stale_verify("      - tasks: done\n" + ps.VERIFY)
        message = self.regression()
        self.assertIn("P1 の tasks が failed、verify が stale", message)
        self.assertIn(COMMAND, message)

    def test_two_phases(self) -> None:
        passed = f"    passed: {{commit: {'a' * 40}, at: '2026-01-01', by: hide}}\n"
        self.ws.write(
            ".spec/plans/PLAN-001.md",
            "---\nid: PLAN-001\ntitle: 計画\nstatus: active\nphases:\n"
            f"  - id: P1\n    title: 一\n    exit:\n      - tasks: done\n{passed}"
            f"  - id: P2\n    title: 二\n    exit:\n      - tasks: done\n{ps.VERIFY}{passed}"
            "  - id: P3\n    title: 三\n    exit:\n      - tasks: done\n"
            "---\n\n# PLAN-001 計画\n",
        )
        self.ws.write(".spec/tasks/TASK-001.md", ps.task_text())
        self.ws.write(".spec/tasks/TASK-002.md", ps.task_text("TASK-002").replace("x-phase: P1", "x-phase: P2").replace("status: open", "status: done"))
        first = self.commit()
        self.ws.write(ps.record_path(first, "TASK-002"), json.dumps(ps.observation(first, "TASK-002")))
        self.ws.write("src/a.py", "2\n")
        self.commit()
        message = self.regression()
        self.assertIn("P1 の tasks が failed。P2 の verify が stale。", message)
        self.assertNotIn("P3", message)  # 通過の記録がない段階は見ない
        self.assertIn(COMMAND, message)

    def test_failed_tasks_only_do_not_tell_the_command(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text("      - tasks: done\n", passed=True))
        self.ws.write(".spec/tasks/TASK-001.md", ps.task_text())
        self.commit()
        message = self.regression()
        self.assertIn("P1 の tasks が failed", message)
        self.assertNotIn("record verify", message)

    def test_stale_verify_is_told_even_if_the_condition_failed(self) -> None:
        """§5.1 を当てた TASK のどれかが stale なら、条件の結果が failed でも書く。"""
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text(ps.VERIFY, passed=True))
        self.ws.write(".spec/tasks/TASK-001.md", ps.task_text())
        self.ws.write(".spec/tasks/TASK-002.md", ps.task_text("TASK-002"))
        first = self.commit()
        self.ws.write(ps.record_path(first), json.dumps(ps.observation(first)))
        self.ws.write("src/a.py", "2\n")
        second = self.commit()
        self.ws.write(ps.record_path(second, "TASK-002"), json.dumps(ps.observation(second, "TASK-002", status="failed", exitCode=1)))
        message = self.regression()
        self.assertIn("P1 の verify が failed", message)
        self.assertIn(COMMAND, message)

    def test_stale_evidence_only_tells_to_collect_it_again(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text("      - quality: {scope: phase}\n", passed=True))
        path = ".spec/tasks/TASK-001.md"
        task = ps.task_text(extra="relations: {addresses: [REQ-001:AC-01, REQ-001:AC-02]}\n").replace("x-risk: Q1", "x-risk: Q2")
        self.ws.write(path, task)
        first = self.commit()
        self.ws.write(ps.record_path(first), json.dumps(ps.observation(first)))
        base = ".spec/extensions/bitz-quality/TASK-001"
        self.ws.write(f"{base}/plan.json", json.dumps(ps.quality_plan(("E1", "required"))))
        evidence = {"evidenceId": "E1", "source": "src/a.py", "sha256": hashlib.sha256(b"1\n").hexdigest(), "subjectCommit": first}
        self.ws.write(f"{base}/review.json", json.dumps(ps.quality_review([evidence])))
        self.ws.write(path, task.replace("REQ-001:AC-01, REQ-001:AC-02", "REQ-001:AC-01"))
        second = self.commit()
        # verify は採り直したので新しく、品質の証拠だけが古い
        self.ws.write(ps.record_path(second), json.dumps(ps.observation(second)))
        message = self.regression()
        self.assertIn("P1 の quality が stale", message)
        self.assertNotIn("record verify", message)
        self.assertIn("証拠を集め直", message)
        # verify も古ければ、両方を書く
        (self.ws.root / ps.record_path(second)).unlink()
        message = self.regression()
        self.assertIn(COMMAND, message)
        self.assertIn("証拠を集め直", message)


# 08_plan_status §8.1.2、§8.2: すべての段階を通過した active の PLAN の案内（発見8、AC-04）


class DoneGuidance(ps.PlanCase):
    def write_plan(self, *, status: str = "active", passed: bool = True, regression: bool = False) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text("      - tasks: done\n", status=status, passed=passed))
        task = ps.task_text()
        self.ws.write(".spec/tasks/TASK-001.md", task if regression else task.replace("status: open", "status: done"))

    def texts(self) -> tuple[str, str, dict[str, Any]]:
        _, status_text, _ = run_cli(["plan", "status", "PLAN-001"], self.ws.root, self.fake)
        _, next_text, _ = run_cli(["plan", "next", "PLAN-001"], self.ws.root, self.fake)
        _, out, _ = run_cli(["plan", "next", "PLAN-001", "--format", "json"], self.ws.root, self.fake)
        return status_text, next_text, json.loads(out)

    def test_all_phases_passed(self) -> None:
        self.write_plan()
        status_text, next_text, result = self.texts()
        self.assertEqual(result["nextTasksReason"], "all-phases-passed")
        for text in (status_text, next_text):
            self.assertIn("status を done にする", text)
            self.assertNotIn("回帰", text)
        self.assertIn("すべての段階の通過を記録した", status_text)

    def test_regression_is_fixed_first(self) -> None:
        self.write_plan(regression=True)
        status_text, next_text, result = self.texts()
        self.assertEqual(result["nextTasksReason"], "all-phases-passed")
        for text in (status_text, next_text):
            self.assertIn("PLAN-REGRESSION", text)
            fix = text.index("回帰（診断の PLAN-REGRESSION）")
            self.assertLess(fix, text.index("それから、人が PLAN の status を done にする"), text)

    def test_core_check_failure(self) -> None:
        self.write_plan()
        make_fake_core(self.ws.tmp, check={"status": "blocked"})
        status_text, next_text, result = self.texts()
        self.assertEqual(result["nextTasksReason"], "core-check-failed")
        for text in (status_text, next_text):
            check = text.index("Core の check --full の診断を直す（--base を指定していれば、解決できるリビジョンかも確かめる）")
            again = text.index("直したら bitz-sdd plan status PLAN-001 を実行し直し、PLAN-REGRESSION がないこと")
            self.assertLess(check, again, text)
            self.assertLess(again, text.index("確かめてから、人が PLAN の status を done にする"), text)
            self.assertNotIn("それから、", text)

    def test_core_check_failure_and_regression(self) -> None:
        """Core の文書を使わない phase の条件の回帰は、Core の check が失敗していても出る。案内は check、回帰、done の順。"""
        self.ws.write(".spec/plans/PLAN-001.md", ps.plan_text("      - phase: {plan: PLAN-002, phase: P1}\n", passed=True))
        self.ws.write(".spec/plans/PLAN-002.md", ps.plan_text("      - tasks: done\n", plan_id="PLAN-002"))
        self.ws.write(".spec/tasks/TASK-001.md", ps.task_text(plan_id="PLAN-002"))
        make_fake_core(self.ws.tmp, check={"status": "blocked"})
        status_text, next_text, result = self.texts()
        self.assertEqual(result["nextTasksReason"], "core-check-failed")
        self.assertIn("PLAN-REGRESSION", codes_of(result))
        for text in (status_text, next_text):
            check = text.index("Core の check --full の診断を直す（--base")
            fix = text.index("回帰（診断の PLAN-REGRESSION）を、診断の案内")
            done = text.index("を実行し直し、PLAN-REGRESSION がないこと（あれば先に直す）を確かめてから、人が PLAN の status を done にする")
            self.assertLess(check, fix, text)
            self.assertLess(fix, done, text)

    def test_core_check_failure_with_a_current_phase(self) -> None:
        self.write_plan(passed=False)
        make_fake_core(self.ws.tmp, check={"status": "blocked"})
        status_text, next_text, result = self.texts()
        self.assertEqual(result["nextTasksReason"], "core-check-failed")
        for text in (status_text, next_text):
            self.assertNotIn("done にする", text)

    def test_plans_that_are_not_active(self) -> None:
        for status in ("done", "draft"):
            with self.subTest(status=status):
                self.write_plan(status=status)
                status_text, next_text, result = self.texts()
                self.assertEqual(result["nextTasksReason"], "plan-not-active")
                self.assertNotIn("done にする", status_text)
                self.assertNotIn("人が PLAN の status を done", next_text)

    def test_current_phase_remains(self) -> None:
        self.write_plan(passed=False)
        status_text, next_text, _ = self.texts()
        for text in (status_text, next_text):
            self.assertNotIn("done にする", text)


# 09_write_commands §3.5.1: 記録の中の手元の絶対パス（発見7、AC-05）


class LocalPathRules(unittest.TestCase):
    """手元のパスの求め方（Git を使わない部分）。"""

    def setUp(self) -> None:
        import shutil
        import tempfile

        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="bitz-sdd-unit-")))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def keys(self, environment: dict[str, str], lexical: str = "/w/ws", resolved: str = "/r/ws") -> dict[str, set[str]]:
        return localpath.local_paths(lexical, resolved, environment)

    def test_home_values(self) -> None:
        real = self.tmp / "real"
        real.mkdir()
        (self.tmp / "link").symlink_to(real)
        (self.tmp / "loop").symlink_to(self.tmp / "loop")
        roots = {"/w/ws": {"root"}, "/r/ws": {"root"}}
        cases = {
            "相対": ("home/u", {}),
            "空": ("", {}),
            "/ だけ": ("/", {}),
            "/ が並ぶ": ("///", {}),
            "存在しない": ("/存在しない/u", {"/存在しない/u": {"home"}}),
            "末尾の /": (f"{real}//", {str(real): {"home"}}),
            "リンク": (str(self.tmp / "link"), {str(self.tmp / "link"): {"home"}, str(real): {"home"}}),
            "末尾の / のあるリンク": (f"{self.tmp / 'link'}/", {str(self.tmp / "link"): {"home"}, str(real): {"home"}}),
            "ループ": (str(self.tmp / "loop"), {str(self.tmp / "loop"): {"home"}}),
            "途中に .. がある": (f"{real}/../real", {f"{real}/../real": {"home"}, str(real): {"home"}}),
            "UTF-8 で読めない": ("/home/\udcff", {}),
        }
        for name, (value, expected) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(self.keys({"HOME": value}), {**roots, **expected})
        self.assertEqual(self.keys({}), roots)

    def test_roots(self) -> None:
        self.assertEqual(self.keys({}, "/a/ws/", "/a/ws"), {"/a/ws": {"root"}})  # 重複は1つ
        self.assertEqual(self.keys({}, "/", "/"), {})
        self.assertEqual(self.keys({}, "/a/\udcff", "/b"), {"/b": {"root"}})
        self.assertEqual(self.keys({"HOME": "/a/ws"}, "/a/ws", "/a/ws"), {"/a/ws": {"root", "home"}})

    def test_json_spelling(self) -> None:
        found = self.keys({"HOME": '/h/a"b\\c\td'}, "/w/ws", "/w/ws")
        self.assertIn('/h/a\\"b\\\\c\\td', found)
        self.assertNotIn('/h/a"b\\c\td', found)
        self.assertIn("/日本", self.keys({"HOME": "/日本"}))  # ensure_ascii を使わない

    def test_matching(self) -> None:
        paths = self.keys({"HOME": "/h/u"}, "/w/ws", "/w/ws")
        data = json.dumps({"stderr": "/w/ws2 と /h/u/x"}, ensure_ascii=False, indent=2).encode("utf-8")
        self.assertEqual(localpath.matched_kinds(data, paths), ["root", "home"])
        self.assertEqual(localpath.matched_kinds(b'{"stderr": "/w/w"}', paths), [])

    def test_lexical_root(self) -> None:
        real = self.tmp / "real"
        (real / "ws" / "src").mkdir(parents=True)
        alias = self.tmp / "alias"
        alias.symlink_to(real)
        root = real / "ws"
        for start, expected in (
            (alias / "ws", alias / "ws"),
            (alias / "ws" / "src", alias / "ws"),  # 親へ探した分だけ、字句の上でも上がる
            (Path(f"{alias}/ws/src/.."), alias / "ws"),
            (Path(f"{alias}//ws/./src"), alias / "ws"),
            (root, root),
        ):
            with self.subTest(start=str(start)):
                self.assertEqual(localpath.lexical_root(start, root), str(expected))
        # 途中のシンボリックリンクで、上がった先がルートでなくなる候補は使わない
        (self.tmp / "lnk").symlink_to(root / "src")
        (alias / "ws" / "src" / "deep").mkdir()
        for start in (self.tmp / "lnk", self.tmp / "lnk" / "deep"):
            with self.subTest(start=str(start)):
                self.assertIsNone(localpath.lexical_root(start, root))
        self.assertEqual(localpath.local_paths(None, str(root), {}), {str(root): {"root"}})

    def test_message_does_not_contain_paths(self) -> None:
        message = localpath.local_path_message("TASK-001", ["root", "home"], "failed")
        for part in ("ワークスペースのルート", "HOME", "JOURNAL", "採り直す", "消し"):
            self.assertIn(part, message)
        self.assertNotIn("/", message)


class LocalPathRecords(wc.RecordCase):
    """record verify の EXT-RECORD-LOCAL-PATH（実際のリポジトリと偽の Core）。"""

    def setUp(self) -> None:
        super().setUp()
        self.real_tmp = Path(os.path.realpath(self.ws.tmp))
        self.real_root = self.real_tmp / "ws"
        self.alias = self.ws.tmp / "alias"
        self.alias.symlink_to(self.real_tmp)

    def verify(
        self, environment: dict[str, str], *, cwd: Path | None | str = "root", workspace: str | None = None, code: int = 0, text: bool = False
    ) -> Any:
        """cwd が None なら、OS が返す現在のディレクトリから探す。既定はワークスペースのルートである。"""
        argv = ["record", "verify", "TASK-001", *(["--workspace", workspace] if workspace else [])]
        out, err = io.StringIO(), io.StringIO()
        found = cli.run(
            [*argv, *([] if text else ["--format", "json"])],
            cwd=self.ws.root if cwd == "root" else cwd,
            environment={"BITZ_SDD_CORE": self.core, **environment},
            stdout=out,
            stderr=err,
        )
        self.assertEqual(found, code, out.getvalue() + err.getvalue())
        (self.ws.root / self.position()).unlink()  # 次の実行のために、作業ツリーをきれいに戻す
        if text:
            return out.getvalue()
        result = json.loads(out.getvalue())
        self.assertEqual([error.message for error in SCHEMAS.write_result_validator.iter_errors(result)], [])
        return result

    def prints(self, text: str, status: str = "passed") -> None:
        self.core_returns("TASK-001", self.core_result("TASK-001", status), 1 if status == "failed" else 0, stderr=text.encode("utf-8"))

    def test_lexical_and_resolved_roots(self) -> None:
        lexical = f"{self.alias}/ws"
        for printed, expected in ((lexical, True), (str(self.real_root), True), (f"{self.alias}/w", False)):
            with self.subTest(printed=printed):
                self.prints(f"{printed}\n")
                result = self.verify({}, cwd=self.ws.tmp, workspace="alias/ws/src/..")
                self.assertEqual([code for code, _, _ in codes(result)], [LOCAL] if expected else [])
                self.assertEqual(result["status"], "passed_with_warnings" if expected else "passed")

    def test_link_on_the_way_is_not_a_root(self) -> None:
        """`lnk -> ws/tests` で `--workspace lnk` なら、字句の上で上がった先（lnk の親）はルートでないので使わない。"""
        (self.ws.tmp / "lnk").symlink_to(self.real_root / "tests")
        for printed, expected in ((str(self.ws.tmp), False), (str(self.real_tmp), False), (str(self.real_root), True)):
            with self.subTest(printed=printed):
                self.prints(f"{printed}\n")
                result = self.verify({}, cwd=self.ws.tmp, workspace="lnk")
                self.assertEqual([code for code, _, _ in codes(result)], [LOCAL] if expected else [])

    def test_pwd_is_not_used(self) -> None:
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(self.alias / "ws")
        self.prints(f"{self.alias}/ws\n")
        with mock.patch.dict(os.environ, {"PWD": f"{self.alias}/ws"}):
            result = self.verify({"PWD": f"{self.alias}/ws"}, cwd=None)
            self.assertEqual(codes(result), [])
            self.prints(f"{self.real_root}\n")
            self.assertEqual([code for code, _, _ in codes(self.verify({"PWD": f"{self.alias}/ws"}, cwd=None))], [LOCAL])

    def test_home(self) -> None:
        home = self.real_tmp / 'a"b\\c'
        home.mkdir()
        (self.real_tmp / "homelink").symlink_to(home)
        for value, printed, expected in (
            (str(home), str(home), True),
            (f"{home}/", f"{home}x", True),  # 部分文字列として当たる
            (str(self.real_tmp / "homelink"), str(home), True),
            ("relative", "relative", False),
            ("/", "/usr", False),
            (str(self.real_tmp / "なし"), str(self.real_tmp / "なし"), True),
        ):
            with self.subTest(value=value):
                self.prints(f"{printed}\n")
                result = self.verify({"HOME": value})
                self.assertEqual([code for code, _, _ in codes(result)], [LOCAL] if expected else [])

    def test_one_diagnostic_per_record_and_the_message(self) -> None:
        self.core_returns("TASK-001", self.core_result("TASK-001", "failed"), 1, stderr=f"{self.real_root}\n{self.real_root}/x\n".encode("utf-8"))
        out, err = io.StringIO(), io.StringIO()
        code = cli.run(
            ["record", "verify", "TASK-001", "--format", "json"],
            cwd=self.ws.root,
            environment={"BITZ_SDD_CORE": self.core, "HOME": str(self.real_root)},
            stdout=out,
            stderr=err,
        )
        self.assertEqual(code, 1, out.getvalue() + err.getvalue())
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(codes(result), [(LOCAL, self.position(), None)])
        message = result["diagnostics"][0]["message"]
        self.assertIn("ワークスペースのルートとホームディレクトリ", message)
        self.assertIn("JOURNAL", message)
        self.assertNotIn(str(self.real_tmp), message)
        self.assertNotIn(str(self.ws.tmp), message)
        # 記録の中身は変えない
        data = (self.ws.root / self.position()).read_bytes()
        value = json.loads(data)
        self.assertEqual(value["stderr"], f"{self.real_root}\n{self.real_root}/x\n")
        self.assertEqual(data, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))

    def test_text_format(self) -> None:
        self.prints(f"{self.real_root}\n")
        out = self.verify({}, text=True)
        self.assertIn("bitz-sdd record verify: passed_with_warnings", out)
        self.assertIn(LOCAL, out)
        self.assertNotIn(f"{self.real_root}\n", out.split("診断:")[1])


if __name__ == "__main__":
    unittest.main()
