"""`bitz-sdd lint` の `TASK-SIZE` 本文カウントの結合試験（integration 層。REQ-032 AC-01〜AC-06）。"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

from jsonschema import Draft202012Validator

from sddtestlib import SCHEMA_DIR, TempWorkspace, codes, lint_json, make_fake_core, note_text

LINT_RESULT_VALIDATOR = Draft202012Validator(json.loads((SCHEMA_DIR / "lint-result.schema.json").read_text(encoding="utf-8")))


def _task_doc(
    task_id: str,
    body: str,
    *,
    extra_frontmatter: str = "",
    bom: bool = False,
    closing_newline: bool = True,
) -> str:
    prefix = "\ufeff" if bom else ""
    sep = "\n" if closing_newline else ""
    return f"{prefix}---\nid: {task_id}\ntitle: 作業 {task_id}\nstatus: open\n{extra_frontmatter}---{sep}{body}"


def _long_addresses_yaml(count: int) -> str:
    lines = ["relations:", "  addresses:"]
    lines.extend(f"    - REQ-001:AC-{i:03d}" for i in range(1, count + 1))
    return "\n".join(lines) + "\n"


class TaskSizeIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.fake = make_fake_core(self.ws.tmp)

    def tearDown(self) -> None:
        self.ws.cleanup()

    def test_ac01_body_limit_exact_and_exceeded(self) -> None:
        """AC-01: 本文が 81 行または 3,001 字を超えた TASK のみ TASK-SIZE になり、ちょうど 80 行・3,000 字はならない。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "x\n" * 80))
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", "a" * 2999 + "\n"))
        self.ws.write(".spec/tasks/TASK-003.md", _task_doc("TASK-003", "x\n" * 81))
        self.ws.write(".spec/tasks/sub/TASK-004.md", _task_doc("TASK-004", "a" * 3000 + "\n", bom=True))

        code, result = lint_json(self.ws.root, self.fake)
        self.assertEqual((code, result["status"]), (0, "passed_with_warnings"))
        LINT_RESULT_VALIDATOR.validate(result)
        self.assertEqual(
            codes(result),
            [
                ("TASK-SIZE", ".spec/tasks/TASK-003.md", None),
                ("TASK-SIZE", ".spec/tasks/sub/TASK-004.md", None),
            ],
        )

    def test_ac02_large_frontmatter_with_short_body_no_warning(self) -> None:
        """AC-02: フロントマター込みの全体が 80 行・3,000 字を超えていても本文が目安以下なら TASK-SIZE にならない。"""
        extra = _long_addresses_yaml(120) + f'x-padding: "{"あ" * 1500}"\n'
        doc = _task_doc("TASK-001", "\n# TASK-001 作業\n\n簡潔な本文。\n", extra_frontmatter=extra)
        self.assertGreater(len(doc), 3000)
        self.assertGreater(doc.count("\n"), 80)
        self.ws.write(".spec/tasks/TASK-001.md", doc)

        code, result = lint_json(self.ws.root, self.fake)
        self.assertEqual((code, result["status"]), (0, "passed"))
        LINT_RESULT_VALIDATOR.validate(result)
        self.assertEqual(codes(result), [])

    def test_ac03_empty_body_returns_no_warning(self) -> None:
        """AC-03: 閉じ --- 直後に LF 1 つまたはファイル終端の空本文 TASK は 0 字・0 行扱いで警告にならない。"""
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "", extra_frontmatter=_long_addresses_yaml(90), closing_newline=True))
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", "", extra_frontmatter=_long_addresses_yaml(90), closing_newline=False))

        code, result = lint_json(self.ws.root, self.fake)
        self.assertEqual((code, result["status"]), (0, "passed"))
        LINT_RESULT_VALIDATOR.validate(result)
        self.assertEqual(codes(result), [])

    def test_ac04_note_size_and_adr_size_still_count_full_file(self) -> None:
        """AC-04: NOTE-SIZE と ADR-SIZE は従来どおりフロントマターを含むファイル全体で判定する。"""
        self.ws.write(
            ".spec/extensions/bitz-sdd.yaml",
            'schemaVersion: "1.0"\n'
            "sizeGuidelines:\n"
            "  note: {chars: 20000, lines: 20}\n"
            "  adr: {chars: 5000, lines: 12}\n"
            "  task: {chars: 3000, lines: 10}\n",
        )
        # NOTE: フロントマター込みで 21 行以上（本文だけなら 20 行以下）
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_frontmatter="x-tags:\n" + "".join(f"  - t{i}\n" for i in range(10))))
        # ADR: BOM 付き、フロントマター 12 行 + 本文 2 行 = 14 行（本文だけなら 2 行だが全体 14 行 > 12 行）
        adr_extra = "".join(f"  - item-{i}\n" for i in range(8))
        adr = f"\ufeff---\nid: ADR-001\ntitle: 決定\nstatus: proposed\nx-items:\n{adr_extra}---\n# ADR-001\n本文\n"
        self.ws.write(".spec/decisions/ADR-001.md", adr)
        # TASK: フロントマター 20 行 + 本文 10 行（全体は 30 行だが本文はちょうど 10 行なので TASK-SIZE にならない）
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "b\n" * 10, extra_frontmatter=_long_addresses_yaml(15)))

        code, result = lint_json(self.ws.root, self.fake)
        self.assertEqual((code, result["status"]), (0, "passed_with_warnings"))
        found = codes(result)
        self.assertIn(("NOTE-SIZE", ".spec/notes/NOTE-001.md", None), found)
        self.assertIn(("ADR-SIZE", ".spec/decisions/ADR-001.md", None), found)
        self.assertNotIn(("TASK-SIZE", ".spec/tasks/TASK-001.md", None), found)

    def test_size_guidelines_task_override(self) -> None:
        """sizeGuidelines.task の設定上書きが本文の字数・行数に対して適用される。"""
        self.ws.write(
            ".spec/extensions/bitz-sdd.yaml",
            'schemaVersion: "1.0"\n'
            "sizeGuidelines:\n"
            "  task: {chars: 20, lines: 5}\n",
        )
        # 本文 5 行・10 字（ちょうど目安）→ 警告なし
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "a\n" * 5, extra_frontmatter=_long_addresses_yaml(10)))
        # 本文 6 行・12 字（行数超過）→ 警告あり
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", "a\n" * 6))
        # 本文 1 行・21 字（字数超過）→ 警告あり
        self.ws.write(".spec/tasks/TASK-003.md", _task_doc("TASK-003", "a" * 20 + "\n"))

        code, result = lint_json(self.ws.root, self.fake)
        self.assertEqual((code, result["status"]), (0, "passed_with_warnings"))
        self.assertEqual(
            codes(result),
            [
                ("TASK-SIZE", ".spec/tasks/TASK-002.md", None),
                ("TASK-SIZE", ".spec/tasks/TASK-003.md", None),
            ],
        )

    def test_ac05_only_new_warnings_applies_body_count_to_baseline(self) -> None:
        """AC-05: --only-new-warnings の基準版スナップショットでも TASK-SIZE は本文だけで判定される。"""
        self.ws.git("init", "-q")
        # TASK-001: 基準版ではフロントマター 90 行 + 本文 5 行（全体 > 80 行だが本文 <= 80 行なので基準版では警告なし）
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "b\n" * 5, extra_frontmatter=_long_addresses_yaml(90)))
        # TASK-002: 基準版でも本文 81 行（既存在の TASK-SIZE あり）
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", "b\n" * 81))
        self.ws.commit_all("base")

        # 現行版: TASK-001 の本文を 81 行へ増やし、TASK-002 は 85 行へ増やす
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "b\n" * 81, extra_frontmatter=_long_addresses_yaml(90)))
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", "b\n" * 85))

        # 通常の lint では両方出る
        code_full, res_full = lint_json(self.ws.root, self.fake)
        self.assertEqual((code_full, res_full["status"]), (0, "passed_with_warnings"))
        self.assertEqual(
            codes(res_full),
            [
                ("TASK-SIZE", ".spec/tasks/TASK-001.md", None),
                ("TASK-SIZE", ".spec/tasks/TASK-002.md", None),
            ],
        )

        # --only-new-warnings では TASK-002 は相殺され、基準版で本文目安以下だった TASK-001 だけが新規警告として残る
        code_diff, res_diff = lint_json(self.ws.root, self.fake, extra=["--only-new-warnings"])
        self.assertEqual((code_diff, res_diff["status"]), (0, "passed_with_warnings"))
        LINT_RESULT_VALIDATOR.validate(res_diff)
        self.assertEqual(codes(res_diff), [("TASK-SIZE", ".spec/tasks/TASK-001.md", None)])

    def test_ac06_non_mutation_and_hash_seed_independence(self) -> None:
        """AC-06: ワークスペース・Git 状態を変更せず、PYTHONHASHSEED によらず同一の出力を返す。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "b\n" * 5, extra_frontmatter=_long_addresses_yaml(90)))
        self.ws.write(".spec/tasks/TASK-002.md", _task_doc("TASK-002", "b\n" * 81))
        self.ws.commit_all("base")
        self.ws.write(".spec/tasks/TASK-001.md", _task_doc("TASK-001", "b\n" * 82, extra_frontmatter=_long_addresses_yaml(90)))
        self.ws.write(".spec/tasks/TASK-003.md", _task_doc("TASK-003", "c" * 3001 + "\n"))

        before_status = self.ws.git("status", "--porcelain=v1")
        before_head = self.ws.git("rev-parse", "HEAD")

        outputs: list[bytes] = []
        for seed in ("0", "1", "12345"):
            env = dict(os.environ)
            env.update({"PYTHONHASHSEED": seed, "BITZ_SDD_CORE": self.fake, "GIT_CEILING_DIRECTORIES": str(self.ws.tmp)})
            proc = subprocess.run(
                [sys.executable, "-m", "bitz_sdd", "lint", "--only-new-warnings", "--format", "json"],
                cwd=self.ws.root,
                env=env,
                capture_output=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr.decode())
            LINT_RESULT_VALIDATOR.validate(json.loads(proc.stdout.decode("utf-8")))
            outputs.append(proc.stdout)

        self.assertEqual(len(set(outputs)), 1)
        self.assertEqual(self.ws.git("status", "--porcelain=v1"), before_status)
        self.assertEqual(self.ws.git("rev-parse", "HEAD"), before_head)


if __name__ == "__main__":
    unittest.main()
