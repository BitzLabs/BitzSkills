"""`bitz-sdd task done` の結合試験（integration 層。REQ-030 AC-01〜AC-07）。"""

from __future__ import annotations

import json
import os
import sys
import textwrap
import unittest
from pathlib import Path
from typing import Any

from bitz_sdd.schemas import Schemas

from sddtestlib import REPO, TempWorkspace, run_cli

REAL_CORE_SRC = REPO / "plugins" / "bitz-core" / "src"

REQ_001 = """\
---
id: REQ-001
title: 要件1
status: approved
---

# REQ-001 要件1

## Intent

要件1の目的。

## Acceptance Criteria

- [REQ-001:AC-01] [ACTOR:System] [ALWAYS] [MUST] [CONSTRAINT] 条件を満たす。

## Verification

単体試験で確かめる。
"""

BITZ_DOC_YAML = """\
schemaVersion: "1.0"
title: テスト仕様書
chapters:
  - id: ch-req
    title: 要件
    docs: [REQ-001]
"""


def task_md(task_id: str, status: str = "open") -> str:
    return (
        "---\n"
        f"id: {task_id}\n"
        f"title: タスク {task_id}\n"
        f"status: {status}\n"
        "relations:\n"
        "  addresses: [REQ-001:AC-01]\n"
        "---\n\n"
        f"# {task_id} タスク {task_id}\n\n"
        "## Objective\n\n目的。\n\n"
        "## Completion Criteria\n\n- 完了条件。\n"
    )


def make_real_core_wrapper(directory: Path) -> str:
    """実 Core（plugins/bitz-core）をサブプロセス実行するラッパースクリプトを返す。"""
    script = directory / "real_bitz.py"
    script.write_text(
        textwrap.dedent(
            f"""\
            import sys
            sys.path.insert(0, {str(REAL_CORE_SRC)!r})
            from bitz.cli import main
            sys.exit(main(sys.argv[1:]))
            """
        ),
        encoding="utf-8",
    )
    return f"{sys.executable} {script}"


def make_scripted_core(directory: Path, body: str, name: str = "fake_core.py") -> str:
    """任意の挙動を行う偽 Core スクリプトを作って `BITZ_SDD_CORE` 値を返す。"""
    script = directory / name
    script.write_text(textwrap.dedent(body), encoding="utf-8")
    return f"{sys.executable} {script}"


def snapshot_tree(root: Path) -> dict[str, bytes]:
    """`.git` を除くワークスペース内全ファイルのバイト列スナップショットを取る。"""
    snap: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if rel.parts and rel.parts[0] == ".git":
            continue
        if path.is_symlink():
            snap[rel.as_posix()] = f"symlink:{os.readlink(path)}".encode("utf-8")
        elif path.is_file():
            snap[rel.as_posix()] = path.read_bytes()
    return snap


class TaskDoneArgumentErrorTest(unittest.TestCase):
    """AC-01: 引数の誤りは標準出力を空・標準エラー出力非空・終了コード 4。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.core = make_real_core_wrapper(self.ws.tmp)

    def tearDown(self) -> None:
        self.ws.cleanup()

    def test_argument_errors(self) -> None:
        bad_argvs = [
            ["task"],
            ["task", "close", "TASK-001"],
            ["task", "done"],
            ["task", "done", "REQ-001"],
            ["task", "done", "TASK-01"],
            ["task", "done", "TASK-001", "TASK-001"],
            ["task", "done", "TASK-001", "--unknown"],
            ["task", "done", "TASK-001", "--base"],
            ["task", "done", "TASK-001", "--base", "--dry-run"],
            ["task", "done", "TASK-001", "--dry-run", "--dry-run"],
            ["task", "done", "TASK-001", "--no-doc-build", "--no-doc-build"],
            ["task", "done", "TASK-001", "--only-new-warnings", "--only-new-warnings"],
            ["task", "done", "TASK-001", "--format", "yaml"],
            ["task", "done", "TASK-001", "--base", ""],
            ["task", "done", "TASK-001", "--base", "   \t "],
            ["task", "done", "TASK-001", "--base", "HEAD\n"],
            ["task", "done", "TASK-001", "--base", "HEAD\x00"],
            ["task", "done", "TASK-001", "--base", "HEAD\u2028"],
            ["task", "done", "TASK-001", "--base", "HEAD\u2029"],
            ["task", "done", "TASK-001", "--base", "HEAD\ud800"],
            ["lint", "--dry-run"],
            ["lint", "--no-doc-build"],
            ["scope", "--base", "HEAD", "--only-new-warnings"],
        ]
        for argv in bad_argvs:
            with self.subTest(argv=argv):
                code, out, err = run_cli(argv, self.ws.root, self.core)
                self.assertEqual(code, 4)
                self.assertEqual(out, "")
                self.assertNotEqual(err, "")


class TaskDoneWorkspaceAndRealCoreTest(unittest.TestCase):
    """AC-01〜AC-07: 実ワークスペースと実 Core CLI 連携の結合試験。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.schemas = Schemas.load()
        self.core = make_real_core_wrapper(self.ws.tmp)
        self.ws.git("init", "-q")
        self.ws.write(".spec/requirements/REQ-001.md", REQ_001)
        self.ws.write(".spec/tasks/TASK-001.md", task_md("TASK-001", "open"))
        self.ws.write(".spec/tasks/TASK-002.md", task_md("TASK-002", "open"))

    def tearDown(self) -> None:
        self.ws.cleanup()

    def _run_json(self, argv: list[str], *, core_cmd: str | None = None, cwd: Path | None = None) -> tuple[int, dict[str, Any]]:
        code, out, err = run_cli(argv, cwd or self.ws.root, core_cmd or self.core, self.schemas)
        self.assertTrue(out, f"stdout is empty (code={code}, stderr={err})")
        data = json.loads(out)
        self.schemas.task_done_result_validator.validate(data)
        return code, data

    def test_workspace_missing_and_multi_workspace(self) -> None:
        empty_dir = self.ws.tmp / "empty"
        empty_dir.mkdir()
        code, data = self._run_json(["task", "done", "TASK-001", "--format", "json"], cwd=empty_dir)
        self.assertEqual(code, 3)
        self.assertEqual(data["status"], "error")
        self.assertEqual([d["code"] for d in data["diagnostics"]], ["EXT-WORKSPACE-MISSING"])
        self.assertEqual(data["tasks"], [])
        self.assertIsNone(data["docBuild"])
        self.assertIsNone(data["lint"])

        self.ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: root\nmultiWorkspace:\n  members: []\n',
        )
        code2, data2 = self._run_json(["task", "done", "TASK-001", "--format", "json"])
        self.assertEqual(code2, 3)
        self.assertEqual(data2["status"], "error")
        self.assertEqual([d["code"] for d in data2["diagnostics"]], ["EXT-MULTI-UNSUPPORTED"])

    def test_dry_run_does_not_modify_files_or_git_and_plans_or_skips_doc_build(self) -> None:
        self.ws.write(".spec/extensions/bitz-doc.yaml", BITZ_DOC_YAML)
        self.ws.commit_all("initial")
        before_files = snapshot_tree(self.ws.root)
        before_head = self.ws.git("rev-parse", "HEAD").strip()
        before_status = self.ws.git("status", "--porcelain=v1")

        code, data = self._run_json(["task", "done", "TASK-001", "--dry-run", "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "passed")
        self.assertTrue(data["dryRun"])
        self.assertEqual(data["tasks"][0]["changed"], False)
        self.assertEqual(data["tasks"][0]["writtenPaths"], [])
        self.assertEqual(data["docBuild"]["status"], "planned")
        self.assertIsNone(data["docBuild"]["reason"])
        self.assertEqual(data["lint"]["status"], "passed")
        self.assertEqual(snapshot_tree(self.ws.root), before_files)
        self.assertEqual(self.ws.git("rev-parse", "HEAD").strip(), before_head)
        self.assertEqual(self.ws.git("status", "--porcelain=v1"), before_status)

        code2, data2 = self._run_json(["task", "done", "TASK-001", "--dry-run", "--no-doc-build", "--format", "json"])
        self.assertEqual(code2, 0)
        self.assertEqual(data2["docBuild"]["status"], "skipped")
        self.assertEqual(data2["docBuild"]["reason"], "no-doc-build")

    def test_apply_multiple_tasks_preserves_order_and_updates_docs(self) -> None:
        self.ws.write(".spec/extensions/bitz-doc.yaml", BITZ_DOC_YAML)
        self.ws.commit_all("initial")

        code, data = self._run_json(["task", "done", "TASK-002", "TASK-001", "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "passed")
        self.assertEqual([t["id"] for t in data["tasks"]], ["TASK-002", "TASK-001"])
        self.assertTrue(all(t["changed"] for t in data["tasks"]))
        self.assertEqual(data["docBuild"]["status"], "passed")
        self.assertEqual(data["docBuild"]["outputDir"], "docs")
        self.assertTrue((self.ws.root / "docs" / ".bitz-doc-manifest.json").is_file())
        self.assertIn("status: done", (self.ws.root / ".spec/tasks/TASK-001.md").read_text(encoding="utf-8"))
        self.assertIn("status: done", (self.ws.root / ".spec/tasks/TASK-002.md").read_text(encoding="utf-8"))

    def test_atomic_precheck_failure_for_missing_task_and_done_to_done(self) -> None:
        self.ws.write(".spec/tasks/TASK-002.md", task_md("TASK-002", "done"))
        self.ws.commit_all("initial")
        before = snapshot_tree(self.ws.root)

        # 未存在 TASK が混ざる場合
        code1, data1 = self._run_json(["task", "done", "TASK-001", "TASK-999", "--format", "json"])
        self.assertEqual(code1, 1)
        self.assertEqual(data1["status"], "failed")
        self.assertEqual([t["status"] for t in data1["tasks"]], ["passed", "failed"])
        self.assertIsNone(data1["docBuild"])
        self.assertIsNone(data1["lint"])
        self.assertEqual(snapshot_tree(self.ws.root), before)

        # done -> done が混ざる場合
        code2, data2 = self._run_json(["task", "done", "TASK-001", "TASK-002", "--format", "json"])
        self.assertEqual(code2, 1)
        self.assertEqual(data2["status"], "failed")
        self.assertEqual([t["status"] for t in data2["tasks"]], ["passed", "failed"])
        self.assertIsNone(data2["docBuild"])
        self.assertIsNone(data2["lint"])
        self.assertEqual(snapshot_tree(self.ws.root), before)

    def test_doc_build_target_edge_cases_symlinks_and_regular_file(self) -> None:
        # 1. docs が通常ファイル -> doc build 対象になり DOC-BUILD-CONFLICT で failed、lint は非実行(null)
        self.ws.write("docs", "not a dir\n")
        self.ws.commit_all("docs-file")
        code, data = self._run_json(["task", "done", "TASK-001", "--format", "json"])
        self.assertEqual(code, 1)
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["docBuild"]["status"], "failed")
        self.assertIsNone(data["lint"])
        self.assertIn("DOC-BUILD-CONFLICT", [d["code"] for d in data["diagnostics"]])

    def test_docs_symlink_triggers_doc_build_conflict(self) -> None:
        target = self.ws.tmp / "external-docs"
        target.mkdir()
        (self.ws.root / "docs").symlink_to(target)
        self.ws.commit_all("docs-symlink")
        code, data = self._run_json(["task", "done", "TASK-001", "--format", "json"])
        self.assertEqual(code, 1)
        self.assertEqual(data["status"], "failed")
        self.assertEqual(data["docBuild"]["status"], "failed")
        self.assertIsNone(data["lint"])
        self.assertIn("DOC-BUILD-CONFLICT", [d["code"] for d in data["diagnostics"]])

    def test_extensions_symlink_with_and_without_bitz_doc_yaml(self) -> None:
        ext_target = self.ws.tmp / "ext-dir"
        ext_target.mkdir()
        (self.ws.root / ".spec" / "extensions").symlink_to(ext_target)
        self.ws.commit_all("ext-symlink-empty")

        # 配下に bitz-doc.yaml が不在なら skipped (not-configured)
        code, data = self._run_json(["task", "done", "TASK-001", "--format", "json"])
        self.assertEqual(code, 0)
        self.assertEqual(data["docBuild"]["status"], "skipped")
        self.assertEqual(data["docBuild"]["reason"], "not-configured")

        # 配下に bitz-doc.yaml がある場合は対象になり doc build が実行される（DOC-CONFIG-SCHEMA で failed・lint 非実行）
        (ext_target / "bitz-doc.yaml").write_text(BITZ_DOC_YAML, encoding="utf-8")
        code2, data2 = self._run_json(["task", "done", "TASK-002", "--format", "json"])
        self.assertEqual(code2, 1)
        self.assertEqual(data2["status"], "failed")
        self.assertEqual(data2["docBuild"]["status"], "failed")
        self.assertIsNone(data2["lint"])
        self.assertIn("DOC-CONFIG-SCHEMA", [d["code"] for d in data2["diagnostics"]])

    def test_base_and_only_new_warnings_propagation_and_text_output(self) -> None:
        long_adr = (
            "---\nid: ADR-001\ntitle: 長い決定\nstatus: accepted\n---\n\n# ADR-001 長い決定\n\n"
            "## Decision\n\n- [DECISION] 決めた\n- [RATIONALE] 理由\n\n"
            + ("本文の行。\n" * 130)
        )
        self.ws.write(".spec/decisions/ADR-001.md", long_adr)
        self.ws.commit_all("base-with-warning")
        base_sha = self.ws.git("rev-parse", "HEAD").strip()

        # --only-new-warnings なし -> ADR-SIZE で passed_with_warnings
        code1, data1 = self._run_json(["task", "done", "TASK-001", "--dry-run", "--base", base_sha, "--format", "json"])
        self.assertEqual(code1, 0)
        self.assertEqual(data1["status"], "passed_with_warnings")
        self.assertIn("ADR-SIZE", [d["code"] for d in data1["diagnostics"]])

        # --only-new-warnings あり -> 既存の ADR-SIZE が消えて passed
        code2, data2 = self._run_json(
            ["task", "done", "TASK-001", "--dry-run", "--base", base_sha, "--only-new-warnings", "--format", "json"]
        )
        self.assertEqual(code2, 0)
        self.assertEqual(data2["status"], "passed")
        self.assertTrue(data2["lint"]["onlyNewWarnings"])
        self.assertEqual(data2["diagnostics"], [])

        # text 出力も正常に返る
        t_code, t_out, t_err = run_cli(
            ["task", "done", "TASK-001", "--dry-run", "--base", base_sha, "--only-new-warnings", "--format", "text"],
            self.ws.root,
            self.core,
            self.schemas,
        )
        self.assertEqual(t_code, 0, t_err)
        self.assertIn("bitz-sdd task done --dry-run: passed", t_out)
        self.assertIn("TASK-001: passed", t_out)
        self.assertIn("lint: passed", t_out)


class TaskDoneFakeCoreProtocolTest(unittest.TestCase):
    """AC-02・AC-03・AC-04・AC-05: 偽 Core による異常系・途中失敗非ロールバック・警告非絞り込み。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.schemas = Schemas.load()
        self.ws.write(".spec/requirements/REQ-001.md", REQ_001)
        self.ws.write(".spec/tasks/TASK-001.md", task_md("TASK-001", "open"))
        self.ws.write(".spec/tasks/TASK-002.md", task_md("TASK-002", "open"))
        self.ws.write(".spec/tasks/TASK-003.md", task_md("TASK-003", "open"))

    def tearDown(self) -> None:
        self.ws.cleanup()

    def _run_json(self, argv: list[str], fake_core: str) -> tuple[int, dict[str, Any]]:
        code, out, err = run_cli(argv, self.ws.root, fake_core, self.schemas)
        self.assertTrue(out, f"stdout is empty (code={code}, stderr={err})")
        data = json.loads(out)
        self.schemas.task_done_result_validator.validate(data)
        return code, data

    def test_status_unsupported_and_invalid_json_return_ext_core_unavailable(self) -> None:
        # Core 1.0 で status 未対応（終了コード 4・空出力）
        fake_v1 = make_scripted_core(
            self.ws.tmp,
            """\
            import json, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            sys.exit(4)
            """,
            "fake_v1.py",
        )
        code, data = self._run_json(["task", "done", "TASK-001", "TASK-002", "--format", "json"], fake_v1)
        self.assertEqual(code, 3)
        self.assertEqual(data["status"], "error")
        self.assertEqual([t["status"] for t in data["tasks"]], ["error", "not_run"])
        self.assertEqual([d["code"] for d in data["diagnostics"]], ["EXT-CORE-UNAVAILABLE"])
        self.assertIsNone(data["docBuild"])
        self.assertIsNone(data["lint"])

        # 不正 JSON 応答
        fake_bad = make_scripted_core(
            self.ws.tmp,
            """\
            import json, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            print("{broken json")
            sys.exit(0)
            """,
            "fake_bad.py",
        )
        code2, data2 = self._run_json(["task", "done", "TASK-001", "--format", "json"], fake_bad)
        self.assertEqual(code2, 3)
        self.assertEqual(data2["status"], "error")
        self.assertEqual([d["code"] for d in data2["diagnostics"]], ["EXT-CORE-UNAVAILABLE"])

    def test_precheck_blocked_continues_remaining_and_error_stops_immediately(self) -> None:
        fake_blocked = make_scripted_core(
            self.ws.tmp,
            """\
            import json, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            task_id = sys.argv[2]
            st = "blocked" if task_id == "TASK-001" else "passed"
            print(json.dumps({"operation": "status", "status": st, "message": f"msg-{task_id}", "diagnostics": []}))
            sys.exit(2 if st == "blocked" else 0)
            """,
            "fake_blocked.py",
        )
        code, data = self._run_json(["task", "done", "TASK-001", "TASK-002", "--format", "json"], fake_blocked)
        self.assertEqual(code, 1)
        self.assertEqual(data["status"], "failed")
        self.assertEqual([t["status"] for t in data["tasks"]], ["blocked", "passed"])
        self.assertIsNone(data["docBuild"])
        self.assertIsNone(data["lint"])

        fake_err = make_scripted_core(
            self.ws.tmp,
            """\
            import json, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            task_id = sys.argv[2]
            st = "error" if task_id == "TASK-001" else "passed"
            print(json.dumps({"operation": "status", "status": st, "message": "io error", "diagnostics": []}))
            sys.exit(3 if st == "error" else 0)
            """,
            "fake_err.py",
        )
        code2, data2 = self._run_json(["task", "done", "TASK-001", "TASK-002", "--format", "json"], fake_err)
        self.assertEqual(code2, 3)
        self.assertEqual(data2["status"], "error")
        self.assertEqual([t["status"] for t in data2["tasks"]], ["error", "not_run"])
        self.assertEqual(data2["tasks"][0]["message"], "io error")

    def test_mid_apply_failure_does_not_rollback_first_task(self) -> None:
        # 事前検証は全件通過、本実行の 1 件目はファイルを書き換えて passed、2 件目は failed で即停止し 3 件目は not_run
        fake_mid = make_scripted_core(
            self.ws.tmp,
            """\
            import json, pathlib, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            task_id = sys.argv[2]
            dry_run = "--dry-run" in sys.argv
            if dry_run:
                print(json.dumps({"operation": "status", "status": "passed", "writtenPaths": [], "diagnostics": []}))
                sys.exit(0)
            if task_id == "TASK-001":
                p = pathlib.Path(".spec/tasks/TASK-001.md")
                p.write_text(p.read_text(encoding="utf-8").replace("status: open", "status: done"), encoding="utf-8")
                print(json.dumps({
                    "operation": "status",
                    "status": "passed",
                    "writtenPaths": [".spec/tasks/TASK-001.md"],
                    "diagnostics": [],
                }))
                sys.exit(0)
            print(json.dumps({"operation": "status", "status": "failed", "message": "conflict", "diagnostics": []}))
            sys.exit(1)
            """,
            "fake_mid.py",
        )
        code, data = self._run_json(["task", "done", "TASK-001", "TASK-002", "TASK-003", "--format", "json"], fake_mid)
        self.assertEqual(code, 1)
        self.assertEqual(data["status"], "failed")
        self.assertEqual([t["status"] for t in data["tasks"]], ["passed", "failed", "not_run"])
        self.assertTrue(data["tasks"][0]["changed"])
        self.assertEqual(data["tasks"][0]["writtenPaths"], [".spec/tasks/TASK-001.md"])
        self.assertIsNone(data["docBuild"])
        self.assertIsNone(data["lint"])
        # 1 件目の変更はロールバックされていないこと
        self.assertIn("status: done", (self.ws.root / ".spec/tasks/TASK-001.md").read_text(encoding="utf-8"))

    def test_mid_apply_unavailable_returns_error_and_ext_core_unavailable(self) -> None:
        fake_mid_unavail = make_scripted_core(
            self.ws.tmp,
            """\
            import json, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            if "--dry-run" in sys.argv:
                print(json.dumps({"operation": "status", "status": "passed", "writtenPaths": [], "diagnostics": []}))
                sys.exit(0)
            print("not json")
            sys.exit(3)
            """,
            "fake_mid_unavail.py",
        )
        code, data = self._run_json(["task", "done", "TASK-001", "TASK-002", "--format", "json"], fake_mid_unavail)
        self.assertEqual(code, 3)
        self.assertEqual(data["status"], "error")
        self.assertEqual([t["status"] for t in data["tasks"]], ["error", "not_run"])
        self.assertEqual([d["code"] for d in data["diagnostics"]], ["EXT-CORE-UNAVAILABLE"])

    def test_only_new_warnings_does_not_filter_status_warning(self) -> None:
        # bitz status が passed_with_warnings を返した場合、--only-new-warnings でもトップレベルは passed_with_warnings
        fake_warn = make_scripted_core(
            self.ws.tmp,
            """\
            import json, sys
            if sys.argv[1] == "doctor":
                print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                sys.exit(0)
            if sys.argv[1] == "check":
                print(json.dumps({"status": "passed", "diagnostics": []}))
                sys.exit(0)
            print(json.dumps({
                "operation": "status",
                "status": "passed_with_warnings",
                "writtenPaths": [] if "--dry-run" in sys.argv else [".spec/tasks/TASK-001.md"],
                "diagnostics": [{"code": "W-CORE", "severity": "warning", "summary": "warn"}],
            }))
            sys.exit(0)
            """,
            "fake_warn.py",
        )
        code, data = self._run_json(
            ["task", "done", "TASK-001", "--only-new-warnings", "--format", "json"],
            fake_warn,
        )
        self.assertEqual(code, 0)
        self.assertEqual(data["status"], "passed_with_warnings")
        self.assertEqual(data["tasks"][0]["status"], "passed_with_warnings")
        self.assertEqual(data["lint"]["status"], "passed")
        self.assertTrue(data["lint"]["onlyNewWarnings"])


if __name__ == "__main__":
    unittest.main()
