"""MS と PLAN（spec/06_ms.md、spec/07_plan.md）の、fixture に現れにくい部分の単体試験。"""

from __future__ import annotations

import random
import unittest
from datetime import UTC, date, datetime

from bitz_sdd import timepoint
from bitz_sdd.overdue import run_overdue
from bitz_sdd.plans import MS, PLAN, PlanDocument, evaluate
from bitz_sdd.schemas import Schemas
from bitz_sdd.task_rules import overlaps
from bitz_sdd.textdoc import read_document

from sddtestlib import TempWorkspace, codes, lint_json, make_fake_core

SCHEMAS = Schemas.load()
EPOCH = date(1970, 1, 1)
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def ms_text(ms_id: str = "MS-001", status: str = "planned", extra: str = "") -> str:
    return f"---\nid: {ms_id}\ntitle: 節目\nstatus: {status}\n{extra}---\n\n# {ms_id} 節目\n"


def plan_text(plan_id: str = "PLAN-001", status: str = "active", phases: str | None = None, extra: str = "") -> str:
    if phases is None:
        phases = "  - id: P1\n    title: 一\n    exit:\n      - tasks: done\n"
    return f"---\nid: {plan_id}\ntitle: 計画\nstatus: {status}\n{extra}phases:\n{phases}---\n\n# {plan_id} 計画\n"


def phase(phase_id: str, passed: str | None = None) -> str:
    text = f"  - id: {phase_id}\n    title: 段階\n    exit:\n      - lint: clean\n"
    if passed is not None:
        text += "    passed:\n" + "".join(f"      {line}\n" for line in passed.splitlines())
    return text


def task_text(task_id: str, status: str = "open", extra: str = "") -> str:
    return f"---\nid: {task_id}\nstatus: {status}\n{extra}---\n\n# {task_id} 作業\n"


def evaluated(kind: str, text: str, name: str) -> PlanDocument:
    document = PlanDocument(kind=kind, name=name, path=f".spec/plans/{name}", id=name.split(".")[0])
    document.document = read_document(text)
    evaluate(SCHEMAS, document)
    return document


class TargetPeriods(unittest.TestCase):
    def period(self, text: str) -> tuple[str, str] | None:
        result = timepoint.target_period(SCHEMAS, text)
        if result is None:
            return None
        start = date.fromordinal(EPOCH.toordinal() + result.start).isoformat()
        end = date.fromordinal(EPOCH.toordinal() + result.end).isoformat()
        self.assertEqual(end, result.end_text)
        return start, end

    def test_forms(self) -> None:
        cases = {
            "2027-03-15": ("2027-03-15", "2027-03-15"),
            "2027-02": ("2027-02-01", "2027-02-28"),
            "2024-02": ("2024-02-01", "2024-02-29"),
            "2100-02": ("2100-02-01", "2100-02-28"),
            "2000-02": ("2000-02-01", "2000-02-29"),
            "2027-Q1": ("2027-01-01", "2027-03-31"),
            "2027-Q2": ("2027-04-01", "2027-06-30"),
            "2027-Q3": ("2027-07-01", "2027-09-30"),
            "2027-Q4": ("2027-10-01", "2027-12-31"),
            "2027-H1": ("2027-01-01", "2027-06-30"),
            "2027-H2": ("2027-07-01", "2027-12-31"),
            "2027": ("2027-01-01", "2027-12-31"),
            "0001": ("0001-01-01", "0001-12-31"),
            "9999-12-31": ("9999-12-31", "9999-12-31"),
            "2024-02-29": ("2024-02-29", "2024-02-29"),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(self.period(text), expected)

    def test_out_of_range_and_wrong_forms(self) -> None:
        for text in (
            "0000",
            "0000-01-01",
            "2027-13",
            "2027-00",
            "2027-02-30",
            "2023-02-29",
            "2100-02-29",
            "2027-04-31",
            "2027-01-00",
            "2027-Q5",
            "2027-Q0",
            "2027-H3",
            "FY2027-Q1",
            "27-01",
            "2027-1",
            "2027-01-01T00:00Z",
            "2027\n",
            "２０２７",
        ):
            with self.subTest(text=text):
                self.assertIsNone(timepoint.target_period(SCHEMAS, text))

    def test_day_numbers_agree_with_the_calendar(self) -> None:
        generator = random.Random(2027)
        for _ in range(3000):
            year = generator.randint(1, 9999)
            month = generator.randint(1, 12)
            day = generator.randint(1, timepoint.days_in_month(year, month))
            expected = date(year, month, day).toordinal() - EPOCH.toordinal()
            self.assertEqual(timepoint.day_number(year, month, day), expected, (year, month, day))

    def test_valid_date_does_not_use_fromisoformat(self) -> None:
        import inspect

        from bitz_sdd import plans

        for module in (timepoint, plans):
            self.assertNotIn("fromisoformat(", inspect.getsource(module))


class Overlaps(unittest.TestCase):
    def test_overlap(self) -> None:
        cases = [
            ("src/auth/", "src/auth/", True),
            ("src/auth/login.py", "src/auth/", True),
            ("src/auth", "src/auth/", True),
            ("src", "src/auth/", True),
            ("src/", "src/auth/", True),
            ("src/auth/", "src", True),
            ("src2/", "src/", False),
            ("src/authz/", "src/auth/", False),
            ("src/auth.py", "src/auth/", False),
            ("SRC/auth/", "src/auth/", False),
            # 末尾の / は1つだけ除くので、"src//" は "src/" になり、"src" + "/" で始まる
            ("src//", "src/", True),
            ("a/b/c", "a/b", True),
            ("a/bc", "a/b", False),
        ]
        for first, second, expected in cases:
            with self.subTest(first=first, second=second):
                self.assertEqual(overlaps(first, second), expected)
                self.assertEqual(overlaps(second, first), expected)


class DiagnosticRouting(unittest.TestCase):
    """x-diagnostic による MS-TARGET-FORMAT と PLAN-PASS-BY の振り分けと、値を使えるか（06 §2、07 §2、§3.3）。"""

    def test_ms_target(self) -> None:
        for target, codes_expected, usable, has_period in (
            ("2027-Q1", [], True, True),
            ("FY2027", ["MS-TARGET-FORMAT"], True, False),
            ("2027-13", ["MS-TARGET-FORMAT"], True, False),
            ("[2027]", ["MS-TARGET-FORMAT"], True, False),
        ):
            with self.subTest(target=target):
                document = evaluated(MS, ms_text(extra=f"target: {target}\n"), "MS-001.md")
                self.assertEqual(sorted(document.violations), codes_expected)
                self.assertEqual(document.usable, usable)
                self.assertEqual(document.target is not None, has_period)

    def test_ms_target_and_schema(self) -> None:
        document = evaluated(MS, ms_text(status="later", extra="target: 2027-13\n"), "MS-001.md")
        self.assertEqual(sorted(document.violations), ["MS-SCHEMA", "MS-TARGET-FORMAT"])
        self.assertFalse(document.usable)

    def test_plan_passed_record(self) -> None:
        cases = {
            "正しい": (f"commit: {COMMIT}\nat: '2027-01-20'\nby: hide", []),
            "by の欠け": (f"commit: {COMMIT}\nat: '2027-01-20'", ["PLAN-PASS-BY"]),
            "by が空": (f"commit: {COMMIT}\nat: '2027-01-20'\nby: ''", ["PLAN-PASS-BY"]),
            "commit の大文字": (f"commit: {COMMIT.upper()}\nat: '2027-01-20'\nby: hide", ["PLAN-PASS-BY"]),
            "commit の桁": ("commit: abc\nat: '2027-01-20'\nby: hide", ["PLAN-PASS-BY"]),
            "commit の欠け": ("at: '2027-01-20'\nby: hide", ["PLAN-SCHEMA"]),
            "commit と by の欠け": ("at: '2027-01-20'", ["PLAN-PASS-BY", "PLAN-SCHEMA"]),
            "at の欠け": (f"commit: {COMMIT}\nby: hide", ["PLAN-SCHEMA"]),
            "at の形": (f"commit: {COMMIT}\nat: 2027/01/20\nby: hide", ["PLAN-SCHEMA"]),
            "実在しない at": (f"commit: {COMMIT}\nat: '2027-02-29'\nby: hide", ["PLAN-SCHEMA"]),
            "年0000の at": (f"commit: {COMMIT}\nat: '0000-01-01'\nby: hide", ["PLAN-SCHEMA"]),
            "閏日の at": (f"commit: {COMMIT}\nat: '2028-02-29'\nby: hide", []),
            "余分なキー": (f"commit: {COMMIT}\nat: '2027-01-20'\nby: hide\nwho: x", ["PLAN-SCHEMA"]),
        }
        for name, (passed, expected) in cases.items():
            with self.subTest(name=name):
                document = evaluated(PLAN, plan_text(phases=phase("P1", passed)), "PLAN-001.md")
                self.assertEqual(sorted(document.violations), expected)
                self.assertEqual(document.usable, "PLAN-SCHEMA" not in expected)

    def test_duplicate_phase_ids_make_the_plan_unusable(self) -> None:
        document = evaluated(PLAN, plan_text(phases=phase("P1") + phase("P2") + phase("P1")), "PLAN-001.md")
        self.assertEqual(sorted(document.violations), ["PLAN-SCHEMA"])
        self.assertFalse(document.usable)

    def test_h1_mismatch_keeps_the_plan_usable(self) -> None:
        document = evaluated(PLAN, plan_text().replace("# PLAN-001 計画", "# 別の見出し"), "PLAN-001.md")
        self.assertEqual(document.violations, {})
        self.assertTrue(document.usable)
        self.assertEqual(len(document.h1), 1)


class LintStageThree(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.fake = make_fake_core(self.ws.tmp)

    def tearDown(self) -> None:
        self.ws.cleanup()

    def found(self, prefix: str) -> list[tuple[str, str | None, int | None]]:
        _, result = lint_json(self.ws.root, self.fake)
        return [item for item in codes(result) if item[0].startswith(prefix)]

    def test_plan_order_boundaries(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(phases=phase("P1") + phase("P2") + phase("P3")))
        self.ws.write(".spec/plans/PLAN-002.md", plan_text("PLAN-002", phases=phase("P1") + phase("P2") + phase("P3")))
        risk = "x-risk: Q1\n"
        member = "x-plan: PLAN-001\nx-phase: {phase}\n" + risk
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001", extra=member.format(phase="P3")))
        self.ws.write(".spec/tasks/TASK-002.md", task_text("TASK-002", extra=member.format(phase="P2")))
        self.ws.write(".spec/tasks/TASK-003.md", task_text("TASK-003", extra=member.format(phase="P1")))
        self.ws.write(".spec/tasks/TASK-004.md", task_text("TASK-004", extra="x-plan: PLAN-002\nx-phase: P3\n" + risk))
        self.ws.write(".spec/tasks/TASK-005.md", task_text("TASK-005", extra=member.format(phase="P9")))
        requires = "relations:\n  requires: [{ids}]\n"
        self.ws.write(
            ".spec/tasks/TASK-010.md",
            task_text("TASK-010", extra=member.format(phase="P2") + requires.format(ids="TASK-001")),
        )
        self.ws.write(
            ".spec/tasks/TASK-011.md",
            task_text("TASK-011", extra=member.format(phase="P2") + requires.format(ids="TASK-002, TASK-003, TASK-004, TASK-005")),
        )
        self.ws.write(
            ".spec/tasks/TASK-012.md",
            task_text("TASK-012", status="done", extra=member.format(phase="P1") + requires.format(ids="TASK-002")),
        )
        order = self.found("PLAN-ORDER")
        self.assertEqual(order, [("PLAN-ORDER", ".spec/tasks/TASK-010.md", None), ("PLAN-ORDER", ".spec/tasks/TASK-012.md", None)])

    def test_risk_floor_takes_the_highest_overlapping_band(self) -> None:
        self.ws.write(
            ".spec/extensions/bitz-sdd.yaml",
            'schemaVersion: "1.0"\nriskFloors:\n'
            "  - {paths: [src/], band: Q1, aspect: function}\n"
            "  - {paths: [src/auth/], band: Q3, aspect: security}\n"
            "  - {paths: [docs/], band: Q2, aspect: operations}\n",
        )
        changes = "changes: [src/auth/login.py]\n"
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001", extra=changes + "x-risk: Q2\n"))
        self.ws.write(".spec/tasks/TASK-002.md", task_text("TASK-002", extra="changes: [src/main.py]\nx-risk: Q1\n"))
        self.ws.write(".spec/tasks/TASK-003.md", task_text("TASK-003", extra=changes))
        self.ws.write(
            ".spec/tasks/TASK-004.md",
            task_text(
                "TASK-004",
                extra=changes + "x-risk: Q0\nx-risk-downgrade:\n  reason: r\n  approvedBy: a\n  approvalReference: PR-1\n",
            ),
        )
        self.ws.write(".spec/tasks/TASK-005.md", task_text("TASK-005", extra=changes + "x-risk: Q0\nx-risk-downgrade:\n  reason: r\n"))
        self.assertEqual(
            self.found("TASK-RISK"),
            [
                ("TASK-RISK-FLOOR", ".spec/tasks/TASK-001.md", None),
                ("TASK-RISK-REQUIRED", ".spec/tasks/TASK-003.md", None),
                ("TASK-RISK-FLOOR", ".spec/tasks/TASK-005.md", None),
            ],
        )

    def test_risk_lowered_against_base(self) -> None:
        self.ws.git("init", "-q")
        for number, risk in (("1", "Q2"), ("2", "Q2"), ("3", "Q2"), ("4", "Q2"), ("5", "high"), ("6", "Q1")):
            self.ws.write(f".spec/tasks/TASK-00{number}.md", task_text(f"TASK-00{number}", extra=f"x-risk: {risk}\n"))
        self.ws.commit_all("base")
        self.ws.write(".spec/tasks/TASK-001.md", task_text("TASK-001", status="done", extra="x-risk: Q1\n"))
        self.ws.write(".spec/tasks/TASK-002.md", task_text("TASK-002"))
        self.ws.write(".spec/tasks/TASK-003.md", task_text("TASK-003", extra="x-risk: Q3\n"))
        self.ws.write(".spec/tasks/TASK-004.md", task_text("TASK-004", extra="x-risk: Q9\n"))
        self.ws.write(".spec/tasks/TASK-005.md", task_text("TASK-005", extra="x-risk: Q0\n"))
        self.ws.write(".spec/tasks/TASK-006.md", task_text("TASK-006", extra="x-risk: Q1\n"))
        self.assertEqual(
            self.found("TASK-RISK-LOWERED"),
            [("TASK-RISK-LOWERED", ".spec/tasks/TASK-001.md", None), ("TASK-RISK-LOWERED", ".spec/tasks/TASK-002.md", None)],
        )

    def test_ms_done_and_order_target(self) -> None:
        self.ws.write(".spec/plans/MS-001.md", ms_text("MS-001", extra="target: 2027-Q2\n"))
        self.ws.write(".spec/plans/MS-002.md", ms_text("MS-002", extra="target: 2027-03\nrelations:\n  after: [MS-001]\n"))
        self.ws.write(".spec/plans/MS-003.md", ms_text("MS-003", extra="target: 2027-04-01\nrelations:\n  after: [MS-001]\n"))
        self.ws.write(".spec/plans/MS-004.md", ms_text("MS-004", status="done"))
        passed = f"commit: {COMMIT}\nat: '2027-01-20'"  # by の欠けでも、通過の記録はある
        self.ws.write(
            ".spec/plans/PLAN-001.md",
            plan_text(status="done", phases=phase("P1", passed) + phase("P2", passed), extra="relations:\n  serves: [MS-004]\n"),
        )
        self.ws.write(
            ".spec/plans/PLAN-002.md",
            plan_text("PLAN-002", status="active", phases=phase("P1", passed) + phase("P2"), extra="relations:\n  serves: [MS-004]\n"),
        )
        self.ws.write(
            ".spec/plans/PLAN-003.md",
            plan_text("PLAN-003", status="active", phases=phase("P1") + phase("P2", passed)),
        )
        found = self.found("MS-") + self.found("PLAN-")
        self.assertIn(("MS-ORDER-TARGET", ".spec/plans/MS-002.md", None), found)
        self.assertNotIn(("MS-ORDER-TARGET", ".spec/plans/MS-003.md", None), found)
        self.assertIn(("MS-DONE", ".spec/plans/MS-004.md", None), found)
        self.assertIn(("PLAN-PASS-ORDER", ".spec/plans/PLAN-003.md", None), found)
        self.assertNotIn(("PLAN-DONE", ".spec/plans/PLAN-001.md", None), found)
        self.assertIn(("PLAN-PASS-BY", ".spec/plans/PLAN-001.md", None), found)
        # PLAN-002 を cancelled にすれば、仕える PLAN は PLAN-001 だけになり、MS-DONE にならない
        self.ws.write(
            ".spec/plans/PLAN-002.md",
            plan_text("PLAN-002", status="cancelled", phases=phase("P1", passed) + phase("P2"), extra="relations:\n  serves: [MS-004]\n"),
        )
        self.assertNotIn(("MS-DONE", ".spec/plans/MS-004.md", None), self.found("MS-"))


class Overdue(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.ws.git("init", "-q")

    def tearDown(self) -> None:
        self.ws.cleanup()

    def test_reference_day_is_the_utc_date(self) -> None:
        self.ws.write(".spec/plans/MS-001.md", ms_text("MS-001", extra="target: 2027-02-28\n"))
        self.ws.write(".spec/plans/MS-002.md", ms_text("MS-002", status="active", extra="target: 2027-03-01\n"))
        self.ws.write(".spec/plans/MS-003-b.md", ms_text("MS-003", extra="target: 2026-Q4\n"))
        self.ws.write(".spec/plans/MS-003-a.md", ms_text("MS-003", extra="target: 2026-12\n"))
        self.ws.write(".spec/plans/MS-004.md", ms_text("MS-004", status="done", extra="target: 2026\n"))
        self.ws.write(".spec/plans/MS-005.md", ms_text("MS-005", extra="target: 2027-13\n"))
        self.ws.write(".spec/plans/MS-006.md", ms_text("MS-006"))
        # HEAD は +09:00 の 2027-03-01 08:59:59、UTC では 2027-02-28 23:59:59 なので、基準の日は 2027-02-28
        self.ws.commit_all("a", "2027-03-01T08:59:59+09:00")
        result = run_overdue(self.ws.root, False, SCHEMAS).result
        self.assertTrue(SCHEMAS.overdue_validator.is_valid(result), list(SCHEMAS.overdue_validator.iter_errors(result)))
        self.assertEqual(
            [(item["id"], item["path"], item["periodEnd"], item["daysOverdue"]) for item in result["items"]],
            [
                ("MS-003", ".spec/plans/MS-003-a.md", "2026-12-31", 59),
                ("MS-003", ".spec/plans/MS-003-b.md", "2026-12-31", 59),
            ],
        )
        # 1秒後（UTC で 2027-03-01）には、MS-001 が1日超過になる
        now = datetime(2027, 3, 1, 0, 0, 0, tzinfo=UTC)
        result = run_overdue(self.ws.root, True, SCHEMAS, now=now).result
        self.assertEqual(result["reference"], {"kind": "now", "at": "2027-03-01T00:00:00Z"})
        self.assertEqual([(item["id"], item["daysOverdue"]) for item in result["items"]], [("MS-003", 60), ("MS-003", 60), ("MS-001", 1)])
        self.assertEqual(result["diagnostics"], [])


if __name__ == "__main__":
    unittest.main()
