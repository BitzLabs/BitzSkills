"""`bitz-sdd lint --only-new-warnings` の結合試験（integration 層。REQ-029 AC-01〜AC-06）。"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from bitz_sdd import cli
from bitz_sdd.schemas import Schemas

from sddtestlib import SCHEMA_DIR, TempWorkspace, codes, lint_json, make_fake_core, note_text, run_cli
from test_glossary import make_lint_index_core
from test_links import core_entry, core_file, index_result

SCHEMAS = Schemas.load()
LINT_RESULT_VALIDATOR = Draft202012Validator(json.loads((SCHEMA_DIR / "lint-result.schema.json").read_text(encoding="utf-8")))


def _glossary_yaml(terms_yaml: str, domain: str = "共通") -> str:
    return f'schemaVersion: "1.0"\ndomain: {domain}\nterms:\n{terms_yaml}'


def _adr_file(doc_id: str, *, status: str = "accepted", lines: int = 5, supersedes: list[str] | None = None) -> str:
    rel = ""
    if supersedes:
        items = ", ".join(supersedes)
        rel = f"relations:\n  supersedes: [{items}]\n"
    body = "\n".join(f"行 {i}" for i in range(1, lines + 1))
    return (
        f"---\nid: {doc_id}\ntitle: 決定 {doc_id}\nstatus: {status}\n{rel}---\n\n"
        f"# {doc_id} 決定\n\n## Decision\n\n- [DECISION] 方針を決める\n- [RATIONALE] 理由を記す\n\n{body}\n"
    )


class LintDiffArguments(unittest.TestCase):
    def test_valid_and_help(self) -> None:
        parsed = cli.parse_arguments(["lint", "--only-new-warnings", "--format", "json"])
        self.assertEqual(parsed.command, "lint")
        self.assertTrue(parsed.options.get("--only-new-warnings"))
        self.assertIn("--only-new-warnings", cli.USAGE)

    def test_argument_errors(self) -> None:
        invalid_cases = {
            "2回指定": ["lint", "--only-new-warnings", "--only-new-warnings"],
            "report に指定": ["report", "--stale", "--only-new-warnings"],
            "plan status に指定": ["plan", "status", "PLAN-001", "--only-new-warnings"],
            "scope に指定": ["scope", "--base", "HEAD", "--only-new-warnings"],
            "doc build に指定": ["doc", "build", "--only-new-warnings"],
            "links に指定": ["links", "REQ-001", "--only-new-warnings"],
            "graph に指定": ["graph", "REQ-001", "--only-new-warnings"],
        }
        for name, argv in invalid_cases.items():
            with self.subTest(name=name):
                out, err = io.StringIO(), io.StringIO()
                code = cli.run(argv, environment={}, stdout=out, stderr=err)
                self.assertEqual(code, 4)
                self.assertEqual(out.getvalue(), "")
                self.assertNotEqual(err.getvalue(), "")


class LintDiffIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()

    def tearDown(self) -> None:
        self.ws.cleanup()

    def _index_core(self, entries: list[dict[str, Any]], *, check_status: str = "passed") -> str:
        payload = json.dumps(index_result(entries), ensure_ascii=False).encode("utf-8")
        return make_lint_index_core(self.ws.tmp, index_stdout=payload, check={"status": check_status})

    def test_ac01_ac02_ac04_no_new_warnings_vs_default(self) -> None:
        """AC-01 / AC-02 / AC-04: 既存在警告が増えなければ --only-new-warnings で passed・0 件、なしなら全件。"""
        self.ws.git("init", "-q")
        self.ws.write(
            ".spec/glossary/common.yaml",
            _glossary_yaml(
                '  - id: TERM-A-001\n    ja: 正式名\n    definition: 定義\n    forbid: ["旧称"]\n'
            ),
        )
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved") + "\n旧称を使う。\n")
        self.ws.write(".spec/decisions/ADR-001.md", _adr_file("ADR-001", lines=130))
        self.ws.commit_all("base")

        fake = self._index_core(
            [
                core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved"),
                core_entry("ADR-001", ".spec/decisions/ADR-001.md", status="accepted"),
            ]
        )

        # AC-01: オプションなしは既存在警告を全件返す
        code_full, res_full = lint_json(self.ws.root, fake)
        self.assertEqual((code_full, res_full["status"]), (0, "passed_with_warnings"))
        self.assertIn(("ADR-SIZE", ".spec/decisions/ADR-001.md", None), codes(res_full))
        self.assertTrue(any(c[0] == "GLOSSARY-FORBID-TERM" for c in codes(res_full)))

        # AC-02 / AC-04: --only-new-warnings で 0 件・passed
        code_diff, res_diff = lint_json(self.ws.root, fake, extra=["--only-new-warnings"])
        self.assertEqual((code_diff, res_diff["status"]), (0, "passed"))
        self.assertEqual(res_diff["diagnostics"], [])
        LINT_RESULT_VALIDATOR.validate(res_diff)

    def test_ac03_line_shift_ja_rename_size_change_and_additions(self) -> None:
        """AC-03: 行ずれ・ja 変更・既存サイズ超過の行数変動は相殺され、新規追加と用語集禁止語追加は検出される。"""
        self.ws.git("init", "-q")
        self.ws.write(
            ".spec/glossary/common.yaml",
            _glossary_yaml(
                '  - id: TERM-A-001\n    ja: 正式名A\n    definition: 定義\n    forbid: ["旧称A"]\n'
            ),
        )
        req_base = core_file("REQ-001", status="approved") + "\n旧称Aがある行。\n別の既存語がある行。\n"
        self.ws.write(".spec/requirements/REQ-001.md", req_base)
        self.ws.write(".spec/decisions/ADR-001.md", _adr_file("ADR-001", lines=130))
        self.ws.commit_all("base")

        # 変更:
        # 1) REQ-001 に空行を 2 行入れて行ずれさせ、さらに新しい「旧称A」行を追加
        # 2) 用語集で TERM-A-001 の ja を変更し、さらに新しい禁止語「別の既存語」を追加
        # 3) ADR-001 の行数を 130→140 に変更（既存超過なので相殺）、ADR-002 を新規超過として追加
        self.ws.write(
            ".spec/glossary/common.yaml",
            _glossary_yaml(
                '  - id: TERM-A-001\n    ja: 新正式名A\n    definition: 定義\n    forbid: ["旧称A"]\n'
                '  - id: TERM-B-001\n    ja: 正式名B\n    definition: 定義\n    forbid: ["別の既存語"]\n'
            ),
        )
        req_work = core_file("REQ-001", status="approved") + "\n\n\n旧称Aがある行。\n別の既存語がある行。\n追加の旧称A。\n"
        self.ws.write(".spec/requirements/REQ-001.md", req_work)
        self.ws.write(".spec/decisions/ADR-001.md", _adr_file("ADR-001", lines=140))
        self.ws.write(".spec/decisions/ADR-002.md", _adr_file("ADR-002", lines=130))

        fake = self._index_core(
            [
                core_entry("REQ-001", ".spec/requirements/REQ-001.md", status="approved"),
                core_entry("ADR-001", ".spec/decisions/ADR-001.md", status="accepted"),
                core_entry("ADR-002", ".spec/decisions/ADR-002.md", status="accepted"),
            ]
        )
        code, result = lint_json(self.ws.root, fake, extra=["--only-new-warnings"])
        self.assertEqual((code, result["status"]), (0, "passed_with_warnings"))
        LINT_RESULT_VALIDATOR.validate(result)
        found = codes(result)
        # 既存の ADR-001 は相殺され、新規の ADR-002 だけ残る
        self.assertNotIn(("ADR-SIZE", ".spec/decisions/ADR-001.md", None), found)
        self.assertIn(("ADR-SIZE", ".spec/decisions/ADR-002.md", None), found)
        # REQ-001 の「旧称A」は先頭のずれた行が相殺され、末尾の追加行と「別の既存語」行の 2 件が残る
        forbid_lines = [line for c, path, line in found if c == "GLOSSARY-FORBID-TERM" and path == ".spec/requirements/REQ-001.md"]
        self.assertEqual(len(forbid_lines), 2)

    def test_superseded_defined_by_and_other_content_warnings(self) -> None:
        """基準版フロントマターの relations.supersedes による GLOSSARY-DEFINED-BY-SUPERSEDED とその他 11 種の相殺。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/decisions/ADR-001.md", _adr_file("ADR-001", status="accepted"))
        self.ws.write(".spec/decisions/ADR-002.md", _adr_file("ADR-002", status="accepted", supersedes=["ADR-001"]))
        self.ws.write(
            ".spec/glossary/common.yaml",
            _glossary_yaml(
                '  - id: TERM-A-001\n    ja: 用語A\n    definition: 定義\n    definedBy: [ADR-001]\n    related: [TERM-Z-999]\n'
            ),
        )
        self.ws.write(
            ".spec/notes/NOTE-001.md",
            note_text(
                "NOTE-001",
                extra_frontmatter="relations:\n  related: [NOTE-999]\n",
                extra_body="\n- [FACT] 根拠なし\n",
            ),
        )
        self.ws.write(".spec/tasks/TASK-001.md", "---\nid: TASK-001\ntitle: 作業\nstatus: open\n---\n\n# TASK-001 作業\n")
        self.ws.write(
            ".spec/journal/TASK-001.md",
            "# TASK-001 経過の記録\n\n## 2026-01-02T00:00Z\n- 状態: 進行中\n- 行ったこと: a\n\n"
            "## 2026-01-01T00:00Z\n- 状態: 進行中\n- 行ったこと: b\n",
        )
        self.ws.write(".spec/plans/MS-001.md", "---\nid: MS-001\ntitle: 先行\nstatus: planned\ntarget: 2027-Q2\n---\n\n# MS-001 先行\n")
        self.ws.write(
            ".spec/plans/MS-002.md",
            "---\nid: MS-002\ntitle: 後続\nstatus: planned\ntarget: 2027-Q1\nrelations:\n  after: [MS-001]\n---\n\n# MS-002 後続\n",
        )
        self.ws.commit_all("base")

        entries = [
            core_entry("ADR-001", ".spec/decisions/ADR-001.md", status="accepted"),
            core_entry(
                "ADR-002",
                ".spec/decisions/ADR-002.md",
                status="accepted",
                relations=[("supersedes", "root", "ADR-001")],
            ),
            core_entry("TASK-001", ".spec/tasks/TASK-001.md", status="open"),
        ]
        fake = self._index_core(entries)
        code_full, res_full = lint_json(self.ws.root, fake)
        self.assertEqual(code_full, 0, res_full["diagnostics"])
        full_codes = {c for c, _, _ in codes(res_full)}
        for expected in (
            "GLOSSARY-DEFINED-BY-SUPERSEDED",
            "GLOSSARY-RELATED-MISSING",
            "EXT-RELATED-MISSING",
            "NOTE-FACT-EVIDENCE",
            "JOURNAL-ORDER",
            "MS-ORDER-TARGET",
        ):
            self.assertIn(expected, full_codes)

        code_diff, res_diff = lint_json(self.ws.root, fake, extra=["--only-new-warnings"])
        self.assertEqual((code_diff, res_diff["status"]), (0, "passed"))
        # DOC-ORPHAN (info) は残るが、warning は 0 件
        self.assertEqual([d for d in res_diff["diagnostics"] if d["severity"] == "warning"], [])

    def test_always_keep_diagnostics_and_empty_base(self) -> None:
        """空の基準版（Git なし・コミット 0 件）では EXT-BASE-UNAVAILABLE なしで全件返し、FS 依存警告は常に残る。"""
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_body="\n- [FACT] 根拠なし\n"))
        self.ws.write(".spec/notes/memo.txt", "unknown\n")
        fake = make_fake_core(self.ws.tmp)

        # Git リポジトリ外（空の基準版）
        code, res = lint_json(self.ws.root, fake, extra=["--only-new-warnings"])
        self.assertEqual((code, res["status"]), (0, "passed_with_warnings"))
        found = codes(res)
        self.assertNotIn(("EXT-BASE-UNAVAILABLE", None, None), found)
        self.assertTrue(any(c == "NOTE-FACT-EVIDENCE" for c, _, _ in found))
        self.assertIn(("NOTE-FILE-UNKNOWN", ".spec/notes/memo.txt", None), found)

        # コミット 0 件の Git リポジトリ（空の基準版）
        self.ws.git("init", "-q")
        code2, res2 = lint_json(self.ws.root, fake, extra=["--only-new-warnings"])
        self.assertEqual((code2, res2["status"]), (0, "passed_with_warnings"))
        self.assertEqual(codes(res2), found)

        # コミット後は NOTE-FACT-EVIDENCE が相殺され、NOTE-FILE-UNKNOWN と DOC-ORPHAN は残る
        self.ws.commit_all("base")
        code3, res3 = lint_json(self.ws.root, fake, extra=["--only-new-warnings"])
        self.assertEqual((code3, res3["status"]), (0, "passed_with_warnings"))
        found3 = codes(res3)
        self.assertFalse(any(c == "NOTE-FACT-EVIDENCE" for c, _, _ in found3))
        self.assertIn(("NOTE-FILE-UNKNOWN", ".spec/notes/memo.txt", None), found3)
        self.assertIn(("DOC-ORPHAN", ".spec/notes/NOTE-001.md", None), found3)

    def test_ac05_base_unavailable_falls_back_safely(self) -> None:
        """AC-05: 基準版を解決できない場合は絞り込まず EXT-BASE-UNAVAILABLE を含む全件を返す。"""
        self.ws.git("init", "-q")
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_body="\n- [FACT] 根拠なし\n"))
        self.ws.commit_all("base")
        fake = make_fake_core(self.ws.tmp)

        code, res = lint_json(self.ws.root, fake, extra=["--base", "no-such-ref", "--only-new-warnings"])
        self.assertEqual((code, res["status"]), (0, "passed_with_warnings"))
        found = codes(res)
        self.assertIn(("EXT-BASE-UNAVAILABLE", None, None), found)
        self.assertTrue(any(c == "NOTE-FACT-EVIDENCE" for c, _, _ in found))

    def test_ac06_non_mutation_and_hash_seed_independence(self) -> None:
        """AC-06: ワークスペース・Git を変更せず、PYTHONHASHSEED によらず同一の出力を返す。"""
        self.ws.git("init", "-q")
        self.ws.write(
            ".spec/glossary/common.yaml",
            _glossary_yaml(
                '  - id: TERM-B-001\n    ja: 用語B\n    definition: 定義\n    forbid: ["旧B", "旧A"]\n'
                '  - id: TERM-A-001\n    ja: 用語A\n    definition: 定義\n    forbid: ["旧A", "旧C"]\n'
            ),
        )
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_body="\n旧B と 旧A がある行。\n"))
        self.ws.commit_all("base")
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001", extra_body="\n旧B と 旧A がある行。\n旧C がある新しい行。\n"))
        fake = self._index_core([])

        before_status = self.ws.git("status", "--porcelain=v1")
        before_head = self.ws.git("rev-parse", "HEAD")

        outputs: list[bytes] = []
        for seed in ("0", "1", "12345"):
            env = dict(os.environ)
            env.update({"PYTHONHASHSEED": seed, "BITZ_SDD_CORE": fake, "GIT_CEILING_DIRECTORIES": str(self.ws.tmp)})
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
