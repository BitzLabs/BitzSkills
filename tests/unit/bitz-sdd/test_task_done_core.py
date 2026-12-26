"""`bitz_sdd.task_done_core` 純粋核の単体試験（unit 層・UnitRunner 対応。REQ-030 AC-02〜AC-07）。"""

from __future__ import annotations

import unittest

from bitz_sdd import __version__
from bitz_sdd.task_done_core import (
    FS_DIR,
    FS_FILE,
    FS_MISSING,
    FS_OTHER,
    FS_SYMLINK,
    REASON_NO_DOC_BUILD,
    REASON_NOT_CONFIGURED,
    STATUS_BLOCKED,
    STATUS_ERROR,
    STATUS_FAILED,
    STATUS_NOT_RUN,
    STATUS_PASSED,
    STATUS_PASSED_WITH_WARNINGS,
    STATUS_SKIPPED,
    DocBuildPathsState,
    DocBuildSummary,
    LintSummary,
    TaskDoneInput,
    TaskStepResult,
    build_task_done_result,
    decide_doc_build,
    is_valid_base_revision,
    merge_diagnostics,
    pad_not_run_tasks,
    parse_core_status_response,
    resolve_overall_status,
)


class BaseRevisionValidationTest(unittest.TestCase):
    def test_valid_revisions(self) -> None:
        for rev in ("HEAD", "origin/main", "abc1234", "v1.0.0", "HEAD~1", "main@{1}"):
            with self.subTest(rev=rev):
                self.assertTrue(is_valid_base_revision(rev))

    def test_invalid_revisions(self) -> None:
        invalid = [
            "",
            "   ",
            "\t",
            "\n",
            "HEAD\n",
            "HEAD\x00",
            "HEAD\x1f",
            "HEAD\x7f",
            "HEAD\u2028",
            "HEAD\u2029",
            "HEAD\ud800",
            "HEAD\udfff",
        ]
        for rev in invalid:
            with self.subTest(rev=repr(rev)):
                self.assertFalse(is_valid_base_revision(rev))


class ParseCoreStatusResponseTest(unittest.TestCase):
    def test_unavailable_cases(self) -> None:
        cases = [
            None,
            {"operation": "check", "status": "passed"},
            {"operation": "status", "status": "unknown"},
            {"operation": "status"},
            {},
        ]
        for payload in cases:
            with self.subTest(payload=payload):
                step, unavailable = parse_core_status_response("TASK-001", payload, dry_run=True)
                self.assertTrue(unavailable)
                self.assertEqual(step.id, "TASK-001")
                self.assertEqual(step.status, STATUS_ERROR)
                self.assertFalse(step.changed)
                self.assertEqual(step.written_paths, ())
                self.assertIsNone(step.message)
                self.assertEqual(step.core_diagnostics, ())

    def test_dry_run_and_non_passing_clear_written_paths(self) -> None:
        payload = {
            "operation": "status",
            "status": "passed",
            "writtenPaths": [".spec/tasks/TASK-001.md"],
            "message": "ok",
            "diagnostics": [{"code": "W1", "severity": "warning"}],
        }
        step, unavailable = parse_core_status_response("TASK-001", payload, dry_run=True)
        self.assertFalse(unavailable)
        self.assertEqual(step.status, STATUS_PASSED)
        self.assertFalse(step.changed)
        self.assertEqual(step.written_paths, ())
        self.assertEqual(step.message, "ok")
        self.assertEqual(step.core_diagnostics, ({"code": "W1", "severity": "warning"},))

        for non_passing in (STATUS_FAILED, STATUS_BLOCKED, STATUS_ERROR):
            with self.subTest(status=non_passing):
                p = dict(payload, status=non_passing)
                s, unavail = parse_core_status_response("TASK-001", p, dry_run=False)
                self.assertFalse(unavail)
                self.assertEqual(s.status, non_passing)
                self.assertFalse(s.changed)
                self.assertEqual(s.written_paths, ())

    def test_apply_passing_extracts_unique_written_paths_and_sanitizes_fields(self) -> None:
        payload = {
            "operation": "status",
            "status": "passed_with_warnings",
            "writtenPaths": [".spec/tasks/TASK-001.md", 123, ".spec/tasks/TASK-001.md", ".spec/tasks/TASK-002.md"],
            "message": 42,
            "diagnostics": [{"code": "C1"}, "not-a-dict"],
        }
        step, unavailable = parse_core_status_response("TASK-001", payload, dry_run=False)
        self.assertFalse(unavailable)
        self.assertEqual(step.status, STATUS_PASSED_WITH_WARNINGS)
        self.assertTrue(step.changed)
        self.assertEqual(step.written_paths, (".spec/tasks/TASK-001.md", ".spec/tasks/TASK-002.md"))
        self.assertIsNone(step.message)
        self.assertEqual(step.core_diagnostics, ({"code": "C1"},))

    def test_apply_passing_with_non_list_written_paths_and_diagnostics(self) -> None:
        payload = {
            "operation": "status",
            "status": "passed",
            "writtenPaths": "not-a-list",
            "diagnostics": "not-a-list",
        }
        step, unavailable = parse_core_status_response("TASK-001", payload, dry_run=False)
        self.assertFalse(unavailable)
        self.assertFalse(step.changed)
        self.assertEqual(step.written_paths, ())
        self.assertEqual(step.core_diagnostics, ())


class PadNotRunTasksTest(unittest.TestCase):
    def test_pad_remaining_tasks(self) -> None:
        done = [TaskStepResult(id="TASK-001", status=STATUS_ERROR)]
        padded = pad_not_run_tasks(done, ["TASK-001", "TASK-002", "TASK-003"])
        self.assertEqual([t.id for t in padded], ["TASK-001", "TASK-002", "TASK-003"])
        self.assertEqual([t.status for t in padded], [STATUS_ERROR, STATUS_NOT_RUN, STATUS_NOT_RUN])

    def test_pad_when_all_executed(self) -> None:
        done = [TaskStepResult(id="TASK-001", status=STATUS_PASSED)]
        padded = pad_not_run_tasks(done, ["TASK-001"])
        self.assertEqual(len(padded), 1)
        self.assertEqual(padded[0].status, STATUS_PASSED)


class DecideDocBuildTest(unittest.TestCase):
    PLANNED = "planned"

    def test_no_doc_build_always_skipped(self) -> None:
        paths = DocBuildPathsState(FS_DIR, FS_FILE, FS_DIR, FS_FILE)
        for dry_run in (False, True):
            dec = decide_doc_build(paths, no_doc_build=True, dry_run=dry_run, planned_status=self.PLANNED)
            self.assertFalse(dec.should_run)
            self.assertEqual(dec.status, STATUS_SKIPPED)
            self.assertEqual(dec.reason, REASON_NO_DOC_BUILD)

    def test_not_configured_when_all_absent_or_plain_docs_dir(self) -> None:
        cases = [
            DocBuildPathsState(FS_MISSING, FS_MISSING, FS_MISSING, FS_MISSING),
            DocBuildPathsState(FS_DIR, FS_MISSING, FS_DIR, FS_MISSING),
            # .spec/extensions 単体が symlink でも配下に bitz-doc.yaml が不在なら skipped
            DocBuildPathsState(FS_SYMLINK, FS_MISSING, FS_MISSING, FS_MISSING),
            DocBuildPathsState(FS_SYMLINK, FS_MISSING, FS_DIR, FS_MISSING),
            DocBuildPathsState(FS_OTHER, FS_MISSING, FS_OTHER, FS_MISSING),
        ]
        for paths in cases:
            for dry_run in (False, True):
                with self.subTest(paths=paths, dry_run=dry_run):
                    dec = decide_doc_build(paths, no_doc_build=False, dry_run=dry_run, planned_status=self.PLANNED)
                    self.assertFalse(dec.should_run)
                    self.assertEqual(dec.status, STATUS_SKIPPED)
                    self.assertEqual(dec.reason, REASON_NOT_CONFIGURED)

    def test_target_cases_run_or_planned(self) -> None:
        target_cases = [
            DocBuildPathsState(FS_DIR, FS_FILE, FS_MISSING, FS_MISSING),
            DocBuildPathsState(FS_DIR, FS_SYMLINK, FS_MISSING, FS_MISSING),
            DocBuildPathsState(FS_SYMLINK, FS_FILE, FS_MISSING, FS_MISSING),
            DocBuildPathsState(FS_SYMLINK, FS_SYMLINK, FS_MISSING, FS_MISSING),
            DocBuildPathsState(FS_MISSING, FS_MISSING, FS_SYMLINK, FS_MISSING),
            DocBuildPathsState(FS_MISSING, FS_MISSING, FS_FILE, FS_MISSING),
            DocBuildPathsState(FS_MISSING, FS_MISSING, FS_DIR, FS_FILE),
            DocBuildPathsState(FS_MISSING, FS_MISSING, FS_DIR, FS_SYMLINK),
        ]
        for paths in target_cases:
            with self.subTest(paths=paths):
                dec_apply = decide_doc_build(paths, no_doc_build=False, dry_run=False, planned_status=self.PLANNED)
                self.assertTrue(dec_apply.should_run)
                self.assertIsNone(dec_apply.status)
                self.assertIsNone(dec_apply.reason)

                dec_dry = decide_doc_build(paths, no_doc_build=False, dry_run=True, planned_status=self.PLANNED)
                self.assertFalse(dec_dry.should_run)
                self.assertEqual(dec_dry.status, self.PLANNED)
                self.assertIsNone(dec_dry.reason)


class MergeDiagnosticsTest(unittest.TestCase):
    def test_sort_order_and_deduplication_with_suggestions(self) -> None:
        g1 = [
            {
                "code": "LINK-BROKEN",
                "severity": "error",
                "path": ".spec/notes/NOTE-001.md",
                "line": 10,
                "message": "m1",
                "suggestions": [{"target": "a.md", "path": "x/a.md"}],
            },
            {
                "code": "EXT-CORE-UNAVAILABLE",
                "severity": "error",
                "path": None,
                "line": None,
                "message": "m2",
            },
            {
                "code": "ADR-SIZE",
                "severity": "warning",
                "path": ".spec/decisions/ADR-001.md",
                "line": None,
                "message": "m3",
            },
        ]
        g2 = [
            {
                "code": "LINK-BROKEN",
                "severity": "error",
                "path": ".spec/notes/NOTE-001.md",
                "line": 10,
                "message": "m1-dup",
                "suggestions": [
                    {"target": "a.md", "path": "other/a.md"},
                    {"target": "b.md", "path": "x/b.md"},
                ],
            },
            {
                "code": "LINK-BROKEN",
                "severity": "error",
                "path": ".spec/notes/NOTE-001.md",
                "line": 2,
                "message": "m4",
            },
            {
                "code": "ADR-SIZE",
                "severity": "warning",
                "path": ".spec/decisions/ADR-001.md",
                "line": None,
                "message": "m3-dup",
            },
        ]
        merged = merge_diagnostics((g1, g2))
        self.assertEqual(
            [(d["path"], d["line"], d["code"]) for d in merged],
            [
                (None, None, "EXT-CORE-UNAVAILABLE"),
                (".spec/decisions/ADR-001.md", None, "ADR-SIZE"),
                (".spec/notes/NOTE-001.md", 2, "LINK-BROKEN"),
                (".spec/notes/NOTE-001.md", 10, "LINK-BROKEN"),
            ],
        )
        self.assertEqual(
            merged[-1]["suggestions"],
            [{"target": "a.md", "path": "x/a.md"}, {"target": "b.md", "path": "x/b.md"}],
        )
        # suggestions がない項目にはキーを付けない
        self.assertNotIn("suggestions", merged[0])
        self.assertNotIn("suggestions", merged[2])

    def test_dedup_adds_suggestions_when_first_had_none(self) -> None:
        g1 = [{"code": "LINK-BROKEN", "severity": "error", "path": "a.md", "line": 1, "message": "m"}]
        g2 = [
            {
                "code": "LINK-BROKEN",
                "severity": "error",
                "path": "a.md",
                "line": 1,
                "message": "m",
                "suggestions": [{"target": "t", "path": "p"}],
            }
        ]
        merged = merge_diagnostics((g1, g2))
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["suggestions"], [{"target": "t", "path": "p"}])


class OverallStatusAndResultTest(unittest.TestCase):
    def test_status_precedence_error_over_failed_over_warning_over_passed(self) -> None:
        # 1. initial_error
        self.assertEqual(resolve_overall_status(TaskDoneInput(dry_run=False, initial_error=True), []), STATUS_ERROR)
        # 2. task error
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(dry_run=False, tasks=(TaskStepResult(id="TASK-001", status=STATUS_ERROR),)),
                [],
            ),
            STATUS_ERROR,
        )
        # 3. doc_build error
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(
                    dry_run=False,
                    tasks=(TaskStepResult(id="TASK-001", status=STATUS_PASSED),),
                    doc_build=DocBuildSummary(status=STATUS_ERROR),
                ),
                [],
            ),
            STATUS_ERROR,
        )
        # 4. lint error
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(
                    dry_run=False,
                    tasks=(TaskStepResult(id="TASK-001", status=STATUS_PASSED),),
                    doc_build=DocBuildSummary(status=STATUS_SKIPPED, reason=REASON_NOT_CONFIGURED),
                    lint=LintSummary(status=STATUS_ERROR, only_new_warnings=False),
                ),
                [],
            ),
            STATUS_ERROR,
        )
        # 5. task failed / blocked
        for st in (STATUS_FAILED, STATUS_BLOCKED):
            self.assertEqual(
                resolve_overall_status(
                    TaskDoneInput(dry_run=False, tasks=(TaskStepResult(id="TASK-001", status=st),)),
                    [],
                ),
                STATUS_FAILED,
            )
        # 6. doc_build failed / lint failed
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(dry_run=False, doc_build=DocBuildSummary(status=STATUS_FAILED)),
                [],
            ),
            STATUS_FAILED,
        )
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(dry_run=False, lint=LintSummary(status=STATUS_FAILED, only_new_warnings=False)),
                [],
            ),
            STATUS_FAILED,
        )
        # 7. diagnostic error
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(dry_run=False),
                [{"code": "DOC-BUILD-CONFLICT", "severity": "error", "path": "docs", "line": None, "message": "x"}],
            ),
            STATUS_FAILED,
        )
        # 8. passed_with_warnings (step or diagnostic)
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(
                    dry_run=False,
                    tasks=(TaskStepResult(id="TASK-001", status=STATUS_PASSED_WITH_WARNINGS),),
                ),
                [],
            ),
            STATUS_PASSED_WITH_WARNINGS,
        )
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(dry_run=False),
                [{"code": "ADR-SIZE", "severity": "warning", "path": "a.md", "line": None, "message": "x"}],
            ),
            STATUS_PASSED_WITH_WARNINGS,
        )
        # 9. info only -> passed
        self.assertEqual(
            resolve_overall_status(
                TaskDoneInput(dry_run=False),
                [{"code": "DOC-ORPHAN", "severity": "info", "path": "a.md", "line": None, "message": "x"}],
            ),
            STATUS_PASSED,
        )

    def test_build_task_done_result_shape_and_exit_codes(self) -> None:
        result, exit_code = build_task_done_result(
            TaskDoneInput(
                dry_run=True,
                tasks=(TaskStepResult(id="TASK-001", status=STATUS_PASSED, changed=False),),
                doc_build=DocBuildSummary(status="planned", reason=None),
                lint=LintSummary(status=STATUS_PASSED, only_new_warnings=True),
                diagnostic_groups=(),
            )
        )
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["schemaVersion"], "1.0")
        self.assertEqual(result["tool"], "bitz-sdd")
        self.assertEqual(result["toolVersion"], __version__)
        self.assertEqual(result["operation"], "task-done")
        self.assertEqual(result["status"], STATUS_PASSED)
        self.assertTrue(result["dryRun"])
        self.assertEqual(result["docBuild"]["status"], "planned")
        self.assertTrue(result["lint"]["onlyNewWarnings"])
        self.assertEqual(result["diagnostics"], [])

        err_result, err_code = build_task_done_result(TaskDoneInput(dry_run=False, initial_error=True))
        self.assertEqual(err_code, 3)
        self.assertEqual(err_result["status"], STATUS_ERROR)
        self.assertIsNone(err_result["docBuild"])
        self.assertIsNone(err_result["lint"])


if __name__ == "__main__":
    unittest.main()
