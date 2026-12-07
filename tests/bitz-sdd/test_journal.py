"""JOURNAL（spec/04_journal.md）と spike（spec/05_spike.md）の、fixture に現れにくい部分の単体試験。"""

from __future__ import annotations

import inspect
import random
import unittest
from datetime import UTC, datetime, timedelta, timezone

from bitz_sdd import journal as journal_module
from bitz_sdd import timepoint
from bitz_sdd.schemas import Schemas

from sddtestlib import TempWorkspace, codes, lint_json, make_fake_core, note_text

SCHEMAS = Schemas.load()
JOURNAL = ".spec/journal/TASK-001.md"
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def task_text(task_id: str = "TASK-001", status: str = "open") -> str:
    return f"---\nid: {task_id}\nstatus: {status}\n---\n\n# {task_id} 作業\n"


def record(stamp: str, status: str = "進行中", done: str = "作業した", extra: str = "") -> str:
    lines = f"## {stamp}\n- 状態: {status}\n"
    if done:
        lines += f"- 行ったこと: {done}\n"
    return lines + extra + "\n"


def journal_text(*records: str, task_id: str = "TASK-001") -> str:
    return f"# {task_id} 経過の記録\n\n" + "".join(records)


class Timestamps(unittest.TestCase):
    def test_valid_forms_and_range_edges(self) -> None:
        for text in (
            "0001-01-01T00:00Z",
            "9999-12-31T23:59:59Z",
            "2024-02-29T12:00+09:00",
            "2000-02-29T00:00:00-05:30",
            "2026-12-07T14:20+23:59",
            "2026-12-07T14:20-23:59",
            "2026-12-07T23:59:59+00:00",
        ):
            with self.subTest(text=text):
                self.assertIsNotNone(timepoint.parse(SCHEMAS, text))

    def test_invalid_forms_and_ranges(self) -> None:
        for text in (
            "2026-12-07T24:00Z",
            "2026-12-07T24:00:00+00:00",
            "2026-12-07T23:60Z",
            "2026-12-07T23:59:60Z",
            "2026-12-07T12:00+09:60",
            "2026-12-07T12:00+24:00",
            "2026-12-07T12:00-24:00",
            "2023-02-29T12:00Z",
            "2100-02-29T12:00Z",
            "2026-04-31T12:00Z",
            "2026-13-01T12:00Z",
            "2026-00-01T12:00Z",
            "2026-01-00T12:00Z",
            "0000-01-01T00:00Z",
            "2026-12-07T12:00",
            "2026-12-07T12:00z",
            "2026-12-07 12:00Z",
            "2026-12-07T12:00+0900",
            "2026-12-07T12Z",
            "2026-12-07T12:00:00.5Z",
            "2026-12-07T12:00Z\n",
            "２026-12-07T12:00Z",
            "+2026-12-07T12:00Z",
        ):
            with self.subTest(text=text):
                self.assertIsNone(timepoint.parse(SCHEMAS, text))

    def test_timepoints_outside_the_year_range(self) -> None:
        # datetime で UTC に直すと桁あふれになる時点も、整数の秒として求める
        late = timepoint.parse(SCHEMAS, "9999-12-31T23:59:59-23:59")
        early = timepoint.parse(SCHEMAS, "0001-01-01T00:00+23:59")
        last_second = timepoint.parse(SCHEMAS, "9999-12-31T23:59:59Z")
        first_second = timepoint.parse(SCHEMAS, "0001-01-01T00:00Z")
        assert late is not None and early is not None and last_second is not None and first_second is not None
        self.assertEqual(late - last_second, 23 * 3600 + 59 * 60)
        self.assertEqual(first_second - early, 23 * 3600 + 59 * 60)
        self.assertEqual(timepoint.parse(SCHEMAS, "1970-01-01T09:00+09:00"), 0)
        self.assertEqual(timepoint.parse(SCHEMAS, "1970-01-01T00:00Z"), 0)
        self.assertEqual(first_second, int((datetime(1, 1, 1, tzinfo=UTC) - EPOCH).total_seconds()))

    def test_agrees_with_datetime_inside_the_range(self) -> None:
        generator = random.Random(20261207)
        for _ in range(2000):
            year = generator.randint(2, 9998)
            month = generator.randint(1, 12)
            day = generator.randint(1, timepoint.days_in_month(year, month))
            hour, minute, second = generator.randint(0, 23), generator.randint(0, 59), generator.randint(0, 59)
            offset_minutes = generator.randint(-(23 * 60 + 59), 23 * 60 + 59)
            sign = "+" if offset_minutes >= 0 else "-"
            text = (
                f"{year:04d}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:{second:02d}"
                f"{sign}{abs(offset_minutes) // 60:02d}:{abs(offset_minutes) % 60:02d}"
            )
            expected = datetime(year, month, day, hour, minute, second, tzinfo=timezone(timedelta(minutes=offset_minutes)))
            self.assertEqual(timepoint.parse(SCHEMAS, text), int((expected - EPOCH).total_seconds()), text)

    def test_leap_years(self) -> None:
        for year, leap in ((1600, True), (1700, False), (1900, False), (2000, True), (2024, True), (2026, False)):
            self.assertEqual(timepoint.is_leap_year(year), leap, year)

    def test_does_not_use_fromisoformat(self) -> None:
        # Python の版で結果が変わる datetime.fromisoformat を、日時の判定に使わない（04 §4.3）
        from bitz_sdd import journal_rules, report, spike_rules

        for module in (timepoint, journal_module, report, journal_rules, spike_rules):
            self.assertNotIn("fromisoformat(", inspect.getsource(module))


def parse(text: str) -> journal_module.JournalText:
    return journal_module.parse_journal(SCHEMAS, text)


class RecordsAndItems(unittest.TestCase):
    def test_records_are_split_by_level_two_headings_outside_code(self) -> None:
        content = parse(
            "# TASK-001 経過の記録\n\n"
            "## 2026-01-01T00:00Z\n- 状態: 進行中\n```\n## コードの中\n```\n# 記録の中の H1\n### H3\n\n\n"
            "   ## 2026-01-02T00:00Z ##\n- 状態: 停止\n"
        )
        self.assertEqual([r.name for r in content.records], ["2026-01-01T00:00Z", "2026-01-02T00:00Z"])
        self.assertEqual(content.preamble_end, 2)
        # 記録の文字列は、末尾の空行を除く
        self.assertEqual(content.records[0].text, "## 2026-01-01T00:00Z\n- 状態: 進行中\n```\n## コードの中\n```\n# 記録の中の H1\n### H3")
        self.assertEqual(content.records[1].text, "   ## 2026-01-02T00:00Z ##\n- 状態: 停止")

    def test_record_text_keeps_trailing_spaces_inside_lines(self) -> None:
        a = parse("## 2026-01-01T00:00Z\n- 状態: 進行中\n \t\n\n")
        b = parse("## 2026-01-01T00:00Z\n- 状態: 進行中 \n")
        self.assertEqual(a.records[0].text, "## 2026-01-01T00:00Z\n- 状態: 進行中")
        self.assertNotEqual(a.records[0].text, b.records[0].text)

    def test_item_values_and_continuation_lines(self) -> None:
        content = parse(
            "## 2026-01-01T00:00Z\n"
            "- 状態：進行中\n"
            "- 行ったこと:一行目\n"
            "  二行目\n"
            "\n"
            "\t三行目\n"
            "  - 状態: 字下げした項目の行は続きの行\n"
            "自由な文で値が終わる\n"
            "  この行は値に入らない\n"
            "- 検証と結果: \n"
            "- 検証と結果: 2つ目は使わない\n"
            "- 次に行うこと:   前後の空白   \n"
            "```\n"
            "- 要約: コードの中は項目でない\n"
            "```\n"
            " - 止まった理由: 行頭に空白があれば項目でない\n"
        )
        record = content.records[0]
        self.assertEqual(
            record.items,
            {
                "状態": "進行中",
                "行ったこと": "一行目\n  二行目\n\n\t三行目\n  - 状態: 字下げした項目の行は続きの行",
                "次に行うこと": "前後の空白",
            },
        )
        self.assertEqual(record.status_lines, 1)

    def test_continuation_does_not_cross_the_record(self) -> None:
        content = parse("## 2026-01-01T00:00Z\n- 状態: 進行中\n- 行ったこと: a\n   ## 2026-01-02T00:00Z\n- 状態: 停止\n")
        self.assertEqual(content.records[0].items["行ったこと"], "a")
        self.assertEqual(content.records[1].items, {"状態": "停止"})

    def test_continuation_lines_inside_code_blocks(self) -> None:
        content = parse("## 2026-01-01T00:00Z\n- 状態: 進行中\n- 行ったこと: a\n  ```\n  - 状態: 停止\n  ```\n")
        self.assertEqual(content.records[0].items["行ったこと"], "a\n  ```\n  - 状態: 停止\n  ```")
        self.assertEqual(content.records[0].status_lines, 1)

    def test_status_lines_are_counted_even_when_empty(self) -> None:
        content = parse("## 2026-01-01T00:00Z\n- 状態:\n- 状態: 進行中\n")
        self.assertEqual(content.records[0].status_lines, 2)
        self.assertNotIn("状態", content.records[0].items)

    def test_format_problems(self) -> None:
        journal = journal_module.JournalFile(name="TASK-001.md", path=JOURNAL, task_id="TASK-001")
        cases = {
            "正しい": ("\n# TASK-001 経過の記録\n\n## 2026-01-01T00:00Z\n", []),
            "空": ("", [None]),
            "前書きがない": ("## 2026-01-01T00:00Z\n", [None]),
            "H1 の不一致": ("# TASK-002 経過の記録\n", [1]),
            "余分な行": ("# TASK-001 経過の記録\n\nメモ\n# 2つ目\n", [3, 4]),
            "記録の中の H1": ("# TASK-001 経過の記録\n## 2026-01-01T00:00Z\n# x\n", [3]),
            "コードの中の H1": ("# TASK-001 経過の記録\n## 2026-01-01T00:00Z\n```\n# x\n```\n", []),
            "日時でない見出し": ("# TASK-001 経過の記録\n## 2026-01-01T24:00Z\n## メモ\n", [2, 3]),
            "フロントマター": ("---\nid: x\n---\n# TASK-001 経過の記録\n", [1, 2]),
        }
        for name, (text, lines) in cases.items():
            with self.subTest(name=name):
                journal.content = parse(text)
                found = sorted({line for line, _ in journal_module.format_problems(SCHEMAS, journal)}, key=lambda v: (v is not None, v or 0))
                self.assertEqual(found, lines)


class LintWithGit(unittest.TestCase):
    """基準版と比べる規則（04 §6）と、spike の規則（05 §2）。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.fake = make_fake_core(self.ws.tmp)
        self.ws.git("init", "-q")

    def tearDown(self) -> None:
        self.ws.cleanup()

    def found(self, code: str) -> list[tuple[str, str | None, int | None]]:
        _, result = lint_json(self.ws.root, self.fake)
        return [item for item in codes(result) if item[0] == code]

    def test_append_only_comparisons(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", task_text())
        base = journal_text(record("2026-01-01T00:00Z"), record("2026-01-02T00:00Z"))
        self.ws.write(JOURNAL, base)
        self.ws.commit_all("base")
        unchanged = {
            "追記": base + record("2026-01-03T00:00Z"),
            "末尾の空行": base + "\n\n \t\n",
            "CRLF": base.replace("\n", "\r\n"),
            "前書きの変更": base.replace("経過の記録\n\n", "経過の記録\n\nメモ\n\n", 1),
        }
        changed = {
            "行末の空白": base.replace("作業した\n", "作業した \n", 1),
            "同じ時点の表し方の変更": base.replace("2026-01-01T00:00Z", "2026-01-01T09:00+09:00"),
            "記録の削除": journal_text(record("2026-01-01T00:00Z")),
            "前への挿入": journal_text(record("2025-12-31T00:00Z"), record("2026-01-01T00:00Z"), record("2026-01-02T00:00Z")),
            "見出しの水準を変えて記録を減らす": base.replace("## 2026-01-02", "### 2026-01-02"),
        }
        for name, text in unchanged.items():
            with self.subTest(name=name):
                self.ws.write(JOURNAL, text)
                self.assertEqual(self.found("JOURNAL-APPEND-ONLY"), [])
        for name, text in changed.items():
            with self.subTest(name=name):
                self.ws.write(JOURNAL, text)
                self.assertEqual(self.found("JOURNAL-APPEND-ONLY"), [("JOURNAL-APPEND-ONLY", JOURNAL, None)])
        (self.ws.root / JOURNAL).unlink()
        self.assertEqual(self.found("JOURNAL-APPEND-ONLY"), [("JOURNAL-APPEND-ONLY", JOURNAL, None)])
        # 今のファイルが読めなければ、記録の比較を行わない（削除ではない）
        self.ws.write(JOURNAL, b"\xef\xbb\xbf" + base.encode("utf-8"))
        self.assertEqual(self.found("JOURNAL-APPEND-ONLY"), [])

    def test_closed_boundaries(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", task_text(status="done"))
        base = journal_text(record("2026-01-01T00:00Z"), record("2026-01-02T00:00Z", status="完了待ち"))
        self.ws.write(JOURNAL, base)
        self.ws.commit_all("base")
        # 基準版の記録の件数より後の記録だけを見る
        self.ws.write(
            JOURNAL,
            base
            + record("2026-01-03T00:00Z", status="訂正", done="")
            + record("2026-01-04T00:00Z", status="進行中")
            + "## 2026-01-05T00:00Z\n- 状態:\n- 状態: 訂正\n\n"
            + "## 2026-01-06T00:00Z\n- 行ったこと: 状態なし\n",
        )
        lines = [line for _, _, line in self.found("JOURNAL-CLOSED")]
        base_lines = base.count("\n")
        self.assertEqual(lines, [base_lines + 4, base_lines + 8, base_lines + 12])

    def test_closed_without_base_journal_checks_all_records(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", task_text(status="cancelled"))
        self.ws.commit_all("base")
        self.ws.write(JOURNAL, journal_text(record("2026-01-01T00:00Z", status="訂正", done=""), record("2026-01-02T00:00Z")))
        self.assertEqual([line for _, _, line in self.found("JOURNAL-CLOSED")], [6])

    def test_closing_in_the_same_change_is_allowed(self) -> None:
        self.ws.write(".spec/tasks/TASK-001.md", task_text(status="open"))
        self.ws.commit_all("base")
        self.ws.write(".spec/tasks/TASK-001.md", task_text(status="done"))
        self.ws.write(JOURNAL, journal_text(record("2026-01-01T00:00Z", status="完了待ち")))
        self.assertEqual(self.found("JOURNAL-CLOSED"), [])

    def test_spike_ref_positions(self) -> None:
        adr_lines = [
            "[a](../../sandbox)",
            "[b](../../sandbox/x/y.md)",
            "![c](../../sandbox/%E3%81%82.png)",
            "[d](../../other/../sandbox/z.md#h)",
            "[e](../../sandbox2/x.md)",
            "[f](../../sandbox.md)",
            "[g](../../../ws/sandbox/x.md)",
            "[h](/sandbox/x.md)",
            "`[i](../../sandbox/x.md)`",
            "[j](../../sandbox/%FF.md)",
            "[k](./sub/../../../sandbox/)",
            "[l](../../Sandbox/x.md)",
        ]
        self.ws.write(".spec/decisions/ADR-001.md", "---\nid: ADR-001\nstatus: proposed\n---\n\n" + "\n".join(adr_lines) + "\n")
        self.ws.write(".spec/notes/NOTE-001.md", note_text(extra_body="[s](../../sandbox/x.md)\n"))
        refs = self.found("SPIKE-REF")
        self.assertEqual([line for _, _, line in refs], [6, 7, 8, 9, 16])
        self.assertTrue(all(path == ".spec/decisions/ADR-001.md" for _, path, _ in refs))

    def test_spike_leftover_and_note(self) -> None:
        spike = "spike: sandbox/検証\n"
        self.ws.write(
            ".spec/notes/NOTE-001.md",
            note_text("NOTE-001", status="abandoned", extra_frontmatter=spike + "abandoned_reason: 不要\n"),
        )
        self.ws.write("sandbox/検証/README.md", "x")
        self.ws.write("sandbox/孤立/README.md", "x")
        self.ws.write("sandbox/file.md", "x")
        self.assertEqual(self.found("SPIKE-LEFTOVER"), [("SPIKE-LEFTOVER", ".spec/notes/NOTE-001.md", None)])
        self.assertEqual(self.found("SPIKE-NOTE"), [("SPIKE-NOTE", "sandbox/孤立", None)])


if __name__ == "__main__":
    unittest.main()
