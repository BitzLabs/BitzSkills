"""`bitz-sdd report --stale`（spec/02_note.md §11）のうち、fixture に現れない部分の単体試験。"""

from __future__ import annotations

import unittest
from datetime import UTC, datetime

from bitz_sdd.report import normalize_git_time, run_report
from bitz_sdd.schemas import Schemas

from sddtestlib import TempWorkspace, note_text

SCHEMAS = Schemas.load()


class ReportStale(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.ws.git("init", "-q")

    def tearDown(self) -> None:
        self.ws.cleanup()

    def test_now_reference_and_day_boundaries(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001"))
        self.ws.commit_all("a", "2026-01-01T00:00:00+09:00")  # UTC では 2025-12-31T15:00:00Z
        self.ws.write(".spec/notes/NOTE-002-[x].md", note_text("NOTE-002"))  # パスの指定の記号を含む名前
        self.ws.commit_all("b", "2026-01-02T00:00:00+00:00")
        now = datetime(2026, 3, 2, 23, 59, 59, 999999, tzinfo=UTC)
        outcome = run_report(self.ws.root, 60, True, SCHEMAS, now=now)
        result = outcome.result
        self.assertEqual(outcome.exit_code, 0)
        self.assertEqual(result["reference"], {"kind": "now", "at": "2026-03-02T23:59:59Z"})
        # NOTE-001 は 61日と8時間59分59秒、NOTE-002 は 59日と23時間59分59秒（切り捨てて59日）
        self.assertEqual([(item["id"], item["days"]) for item in result["items"]], [("NOTE-001", 61)])
        self.assertEqual(result["items"][0]["lastChangedAt"], "2026-01-01T00:00:00+09:00")
        self.assertEqual(SCHEMAS.report_validator.is_valid({**result, "diagnostics": []}), True)
        outcome = run_report(self.ws.root, 59, True, SCHEMAS, now=now)
        self.assertEqual(
            [(item["id"], item["path"], item["days"]) for item in outcome.result["items"]],
            [("NOTE-001", ".spec/notes/NOTE-001.md", 61), ("NOTE-002", ".spec/notes/NOTE-002-[x].md", 59)],
        )

    def test_same_days_are_ordered_by_id_then_path(self) -> None:
        for name, note_id in (("NOTE-002-b.md", "NOTE-002"), ("NOTE-002-a.md", "NOTE-002"), ("NOTE-001.md", "NOTE-001")):
            self.ws.write(f".spec/notes/{name}", note_text(note_id))
        self.ws.commit_all("a", "2026-01-01T00:00:00+00:00")
        self.ws.commit_all("b", "2026-06-01T00:00:00+00:00")
        result = run_report(self.ws.root, None, False, SCHEMAS).result
        self.assertEqual(result["reference"], {"kind": "head", "at": "2026-06-01T00:00:00+00:00"})
        self.assertEqual(result["noteDays"], 60)
        self.assertEqual(
            [item["path"] for item in result["items"]],
            [".spec/notes/NOTE-001.md", ".spec/notes/NOTE-002-a.md", ".spec/notes/NOTE-002-b.md"],
        )

    def test_file_named_head_does_not_break_reference(self) -> None:
        # ワークスペースに HEAD という名前のファイルがあっても、リビジョンとして読む（独立検分の指摘）
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001"))
        self.ws.write("HEAD", "x\n")
        self.ws.commit_all("a", "2026-01-01T00:00:00+00:00")
        outcome = run_report(self.ws.root, None, False, SCHEMAS)
        self.assertEqual(outcome.exit_code, 0)
        self.assertEqual(outcome.result["reference"], {"kind": "head", "at": "2026-01-01T00:00:00+00:00"})

    def test_git_time_offset_is_normalized(self) -> None:
        # Git の版によって時差0が `Z` か `+00:00` になるので、`+00:00` に揃える（CI の Git 2.56 で実測）
        self.assertEqual(normalize_git_time("2026-01-01T00:00:00Z"), "2026-01-01T00:00:00+00:00")
        self.assertEqual(normalize_git_time("2026-01-01T00:00:00+00:00"), "2026-01-01T00:00:00+00:00")
        self.assertEqual(normalize_git_time("2026-03-02T09:00:00+09:00"), "2026-03-02T09:00:00+09:00")

    def test_now_without_commits_is_git_unavailable(self) -> None:
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001"))
        outcome = run_report(self.ws.root, None, True, SCHEMAS)
        self.assertEqual(outcome.exit_code, 3)
        self.assertEqual([d["code"] for d in outcome.result["diagnostics"]], ["EXT-GIT-UNAVAILABLE"])
        self.assertIsNone(outcome.result["reference"])
        self.assertEqual(outcome.result["noteDays"], 60)


if __name__ == "__main__":
    unittest.main()
