"""`bitz-sdd doc build` / `--check` と章立てマニフェスト検査の単体試験（spec/13_doc_build.md、REQ-010）。

REQ-010:AC-01〜AC-06、および TASK-020 引き継ぎ条件（build→--check→build 連続実行、
PYTHONHASHSEED 変更でのバイト列完全一致、EARS-AI 6列テーブル＋<details>原文・ミニ辞書・
GFM/Mermaid エスケープ、EXT-INPUT-CHANGED・EXT-CORE-INDEX-UNAVAILABLE）を検証する。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path
from typing import Any

from bitz_sdd.schemas import Schemas

from sddtestlib import PLUGIN, TempWorkspace, codes, lint_json, note_text, run_cli
from test_glossary import make_lint_index_core
from test_links import DOCTOR_OK, core_entry, core_file, index_result, snapshot


def detailed_entry(
    doc_id: str,
    path: str,
    *,
    title: str = "題",
    status: str = "approved",
    extensions: dict[str, Any] | None = None,
    relations: list[tuple[str, str, str]] | None = None,
    statements: list[dict[str, Any]] | None = None,
    implements: list[str] | None = None,
    tests: list[dict[str, Any]] | None = None,
    changes: list[str] | None = None,
) -> dict[str, Any]:
    return {
        **core_entry(doc_id, path, title=title, status=status, extensions=extensions, relations=relations),
        "statements": statements if statements is not None else [],
        "implements": implements if implements is not None else [],
        "tests": tests if tests is not None else [],
        "changes": changes if changes is not None else [],
    }


def make_statement(
    stmt_id: str,
    doc_id: str,
    path: str,
    line: int,
    *,
    actor: str = "BitzSdd",
    act_kind: str = "WHEN",
    act_text: str | None = "入力を受けた場合",
    modality: str = "MUST",
    reason: str | None = None,
    op_kind: str = "THEN",
    op_text: str = "結果を返す",
    extensions: list[Any] | None = None,
    unknown_extensions: list[Any] | None = None,
    raw: str | None = None,
) -> dict[str, Any]:
    activation: dict[str, Any] = {"kind": act_kind}
    if act_text is not None:
        activation["text"] = act_text
    return {
        "schemaVersion": "1.0",
        "id": stmt_id,
        "documentId": doc_id,
        "localId": stmt_id.split(":", 1)[1],
        "source": {"path": path, "line": line, "column": 3},
        "actor": actor,
        "activation": activation,
        "modality": modality,
        "reason": reason,
        "operation": {"kind": op_kind, "text": op_text},
        "extensions": extensions if extensions is not None else [],
        "unknownExtensions": unknown_extensions if unknown_extensions is not None else [],
        "untrustedText": True,
        "raw": raw or f"- [{stmt_id}] [ACTOR:{actor}] [{act_kind}] {act_text or ''} [{modality}] [{op_kind}] {op_text}",
    }


class DocBuildCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.schemas = Schemas.load()

    def build_core(
        self,
        entries: list[dict[str, Any]],
        *,
        check: dict[str, Any] | None = None,
        index_overrides: dict[str, Any] | None = None,
    ) -> str:
        payload = json.dumps(index_result(entries, **(index_overrides or {})), ensure_ascii=False).encode("utf-8")
        return make_lint_index_core(self.ws.tmp, check=check, index_stdout=payload)

    def run_doc_build(
        self,
        fake_core: str,
        *,
        check_only: bool = False,
        fmt: str = "json",
        extra_args: list[str] | None = None,
    ) -> tuple[int, str, str]:
        args = ["doc", "build"]
        if check_only:
            args.append("--check")
        if fmt:
            args.extend(["--format", fmt])
        if extra_args:
            args.extend(extra_args)
        return run_cli(args, self.ws.root, fake_core)

    def setup_rich_workspace(self) -> str:
        """全ビュー・EARS-AI・用語集・エスケープ要素を含むワークスペースを構築する。"""
        req_path = ".spec/requirements/REQ-001.md"
        req_text = (
            "---\n"
            "id: REQ-001\n"
            'title: "認証|パイプと[括弧]の要求"\n'
            "status: approved\n"
            "---\n"
            "# REQ-001 認証|パイプと[括弧]の要求\n\n"
            "## Intent\n\n"
            "仕様モデルを使って `AuthToken` を安全に発行する。\n\n"
            "## Acceptance Criteria\n\n"
            "以下の規範文を満たすこと。\n"
            "- [REQ-001:AC-01] [ACTOR:AuthSvc] [WHEN] ユーザが|認証を要求した場合 [MUST] [THEN] トークンを返す\n"
            "- [REQ-001:AC-02] [ACTOR:AuthSvc] [ALWAYS] [SHOULD] [CONSTRAINT] 監査ログを残す\n"
            "補足テキストはそのまま残る。\n"
        )
        self.ws.write(req_path, req_text)

        tech_path = ".spec/technical/TECH-001.md"
        tech_text = (
            "---\n"
            "id: TECH-001\n"
            'title: "トークン実装設計"\n'
            "status: approved\n"
            "relations:\n"
            "  refines: [REQ-001:AC-01]\n"
            "---\n"
            "# TECH-001 トークン実装設計\n\n"
            "## Contract\n\n"
            "```python\n"
            "# フェンス内の 仕様モデル や AuthToken はミニ辞書対象外\n"
            "```\n"
            "インラインの `仕様モデル` は ja 対象外だが `AuthToken` は identifiers 対象。\n"
            "- [TECH-001:CT-01] [ACTOR:AuthSvc] [IF_ERROR] 署名検証に失敗した場合 [MUST] [THEN] 拒否する\n"
        )
        self.ws.write(tech_path, tech_text)

        adr_old_path = ".spec/decisions/ADR-002.md"
        self.ws.write(adr_old_path, core_file("ADR-002", status="accepted", title="旧方式"))
        adr_new_path = ".spec/decisions/ADR-001.md"
        self.ws.write(adr_new_path, core_file("ADR-001", status="accepted", title="新方式"))

        task_path = ".spec/tasks/TASK-001.md"
        self.ws.write(
            task_path,
            "---\n"
            "id: TASK-001\n"
            'title: "認証を実装する"\n'
            "status: open\n"
            "x-plan: PLAN-001\n"
            "x-phase: P1\n"
            "relations:\n"
            "  addresses: [REQ-001:AC-01]\n"
            "---\n"
            "# TASK-001 認証を実装する\n\n"
            "- [OPEN] トークンの有効期限を決める\n",
        )

        self.ws.write(
            ".spec/notes/NOTE-001.md",
            note_text("NOTE-001", extra_body="\n- [OPEN] 方式の比較を続ける\n"),
        )
        self.ws.write(
            ".spec/plans/MS-001.md",
            '---\nid: MS-001\ntitle: "マイルストーン1"\nstatus: active\ntarget: "2027-Q1"\n---\n# MS-001 マイルストーン1\n',
        )
        self.ws.write(
            ".spec/plans/PLAN-001.md",
            '---\nid: PLAN-001\ntitle: "計画1"\nstatus: active\nrelations:\n  serves: [MS-001]\nphases:\n'
            '  - id: P1\n    title: "段階1"\n    exit:\n      - tasks: done\n---\n# PLAN-001 計画1\n',
        )

        # 用語集（order あり / なし の並び順検証用）
        self.ws.write(
            ".spec/glossary/z-last.yaml",
            'schemaVersion: "1.0"\n'
            "domain: 補遺ドメイン\n"
            "terms:\n"
            "  - id: TERM-AUTH-001\n"
            "    ja: 認証トークン\n"
            "    en: Auth Token\n"
            "    identifiers: [AuthToken]\n"
            "    definition: 認証に使う|トークン\n"
            "    definedBy: [REQ-001]\n"
            "    forbid: [トークン君]\n",
        )
        self.ws.write(
            ".spec/glossary/a-first.yaml",
            'schemaVersion: "1.0"\n'
            "domain: 基盤ドメイン\n"
            'order: "1"\n'
            "terms:\n"
            "  - id: TERM-CORE-001\n"
            "    ja: 仕様モデル\n"
            "    en: Spec Model\n"
            "    definition: 仕様の構造表現\n"
            "    definedBy: [REQ-001]\n",
        )

        # 付録と章立てマニフェスト
        self.ws.write("guides/manual.md", "# 手書きガイド\n")
        self.ws.write(
            ".spec/extensions/bitz-doc.yaml",
            'schemaVersion: "1.0"\n'
            "outputDir: docs\n"
            "title: サンプル仕様書\n"
            "summary: テスト用の仕様書一式\n"
            "chapters:\n"
            "  - id: ch-core\n"
            "    title: コア仕様\n"
            "    docs: [REQ-001, TECH-001]\n"
            "appendices:\n"
            "  - title: 利用ガイド\n"
            "    source: guides/manual.md\n",
        )

        # 手書き資料（安全共存確認用）
        self.ws.write("docs/handwritten.md", "# 手書き資料（触ってはならない）\n")

        req_stmts = [
            make_statement(
                "REQ-001:AC-01",
                "REQ-001",
                req_path,
                15,
                actor="AuthSvc",
                act_kind="WHEN",
                act_text="ユーザが|認証を要求した場合",
                modality="MUST",
                op_kind="THEN",
                op_text="トークンを返す",
                extensions=[{"kind": "TIMEOUT", "text": "5s"}],
                raw="- [REQ-001:AC-01] [ACTOR:AuthSvc] [WHEN] ユーザが|認証を要求した場合 [MUST] [THEN] トークンを返す",
            ),
            make_statement(
                "REQ-001:AC-02",
                "REQ-001",
                req_path,
                16,
                actor="AuthSvc",
                act_kind="ALWAYS",
                act_text=None,
                modality="SHOULD",
                reason="運用監査のため",
                op_kind="CONSTRAINT",
                op_text="監査ログを残す",
                unknown_extensions=["[CUSTOM] 付記"],
                raw="- [REQ-001:AC-02] [ACTOR:AuthSvc] [ALWAYS] [SHOULD] [CONSTRAINT] 監査ログを残す",
            ),
        ]
        tech_stmts = [
            make_statement(
                "TECH-001:CT-01",
                "TECH-001",
                tech_path,
                16,
                actor="AuthSvc",
                act_kind="IF_ERROR",
                act_text="署名検証に失敗した場合",
                modality="MUST",
                op_kind="THEN",
                op_text="拒否する",
                raw="- [TECH-001:CT-01] [ACTOR:AuthSvc] [IF_ERROR] 署名検証に失敗した場合 [MUST] [THEN] 拒否する",
            )
        ]

        entries = [
            detailed_entry(
                "REQ-001",
                req_path,
                title="認証|パイプと[括弧]の要求",
                status="approved",
                statements=req_stmts,
                tests=[
                    {
                        "path": "tests/test_auth.py",
                        "command": "default",
                        "covers": [{"workspaceId": "root", "target": "REQ-001:AC-01"}],
                    }
                ],
            ),
            detailed_entry(
                "TECH-001",
                tech_path,
                title="トークン実装設計",
                status="approved",
                relations=[("refines", "root", "REQ-001:AC-01")],
                statements=tech_stmts,
                implements=["src/auth/token.py"],
            ),
            detailed_entry(
                "ADR-001",
                adr_new_path,
                title="新方式",
                status="accepted",
                relations=[("supersedes", "root", "ADR-002")],
            ),
            detailed_entry("ADR-002", adr_old_path, title="旧方式", status="accepted"),
            detailed_entry(
                "TASK-001",
                task_path,
                title="認証を実装する",
                status="open",
                extensions={"x-plan": "PLAN-001", "x-phase": "P1"},
                relations=[("addresses", "root", "REQ-001:AC-01")],
            ),
        ]
        return self.build_core(entries)


class DocBuildAcceptanceCriteria(DocBuildCase):
    """REQ-010:AC-01〜AC-06 の検証。"""

    def test_ac01_views_ears_table_glossary_and_escaping(self) -> None:
        """AC-01 + TASK-020引き継ぎ#3: 全ビュー生成、EARS-AI 6列テーブル＋<details>原文、用語集とミニ辞書、GFM/Mermaidエスケープ。"""
        fake_core = self.setup_rich_workspace()
        code, out, err = self.run_doc_build(fake_core)
        self.assertEqual(code, 0, err)
        result = json.loads(out)
        self.schemas.doc_build_result_validator.validate(result)
        self.assertEqual(result["status"], "passed")
        self.assertFalse(result["checkOnly"])
        self.assertEqual(result["outputDir"], "docs")
        # ADR-001 が章未分類なので info 診断 DOC-CONFIG-UNCLASSIFIED が出る
        self.assertEqual(codes(result), [("DOC-CONFIG-UNCLASSIFIED", ".spec/extensions/bitz-doc.yaml", None)])

        # 管理マニフェスト検証
        manifest_path = self.ws.root / "docs" / ".bitz-doc-manifest.json"
        self.assertTrue(manifest_path.is_file())
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.schemas.doc_manifest_validator.validate(manifest)
        self.assertEqual(manifest["files"], sorted(result["written"]))
        self.assertNotIn(".bitz-doc-manifest.json", manifest["files"])

        # 手書き資料がそのまま残っている
        self.assertEqual(
            (self.ws.root / "docs" / "handwritten.md").read_text(encoding="utf-8"),
            "# 手書き資料（触ってはならない）\n",
        )

        # 全生成ファイルが先頭生成マーカー・LF・末尾改行を持つ
        marker = self.schemas.doc_generated_marker
        for rel in manifest["files"]:
            raw = (self.ws.root / "docs" / rel).read_bytes()
            self.assertNotIn(b"\r", raw, rel)
            self.assertTrue(raw.endswith(b"\n"), rel)
            text = raw.decode("utf-8")
            self.assertEqual(text.split("\n", 1)[0], marker, rel)

        # 表紙・章ページ・付録リンク・Mermaidエスケープ（[ ] → #91; #93;）
        readme = (self.ws.root / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("# サンプル仕様書", readme)
        self.assertIn("[利用ガイド](../guides/manual.md)", readme)
        self.assertIn("[用語集](glossary.md)", readme)
        self.assertIn("#91;括弧#93;", readme)
        self.assertTrue((self.ws.root / "docs" / "book" / "ch-core.md").is_file())
        self.assertTrue((self.ws.root / "docs" / "book" / "unclassified.md").is_file())

        # 置換済み ADR-002 は archive/ へ振り分けられ CAUTION バナーを持つ
        adr002 = (self.ws.root / "docs" / "archive" / "ADR-002.md").read_text(encoding="utf-8")
        self.assertIn("> [!CAUTION]", adr002)

        # REQ-001 の EARS-AI 6列テーブル＋<details>原文＋GFMパイプエスケープ＋規範文以外の行保持
        req_doc = (self.ws.root / "docs" / "specs" / "REQ-001.md").read_text(encoding="utf-8")
        self.assertIn("| ID | 実行主体 | 発動条件 | 強度 | 振る舞い・制約 | テスト |", req_doc)
        self.assertIn("ユーザが\\|認証を要求した場合", req_doc)
        self.assertIn("`tests/test_auth.py`", req_doc)
        self.assertIn("SHOULD（推奨）（理由: 運用監査のため）", req_doc)
        self.assertIn("[TIMEOUT] 5s", req_doc)
        self.assertIn("[CUSTOM] 付記", req_doc)
        self.assertIn("⚠️ 未テスト", req_doc)
        self.assertIn("<details>\n<summary>EARS-AI 原文</summary>", req_doc)
        self.assertIn("以下の規範文を満たすこと。", req_doc)
        self.assertIn("補足テキストはそのまま残る。", req_doc)

        # ミニ辞書: REQ-001 は ja「仕様モデル」と identifier「AuthToken」の両方に一致
        self.assertIn("<summary>この仕様で登場する用語</summary>", req_doc)
        self.assertIn("`TERM-CORE-001`", req_doc)
        self.assertIn("`TERM-AUTH-001`", req_doc)
        # TECH-001 はインラインの `仕様モデル` が ja 除外され、`AuthToken` は identifiers 一致する
        tech_doc = (self.ws.root / "docs" / "specs" / "TECH-001.md").read_text(encoding="utf-8")
        self.assertIn("`TERM-AUTH-001`", tech_doc)
        self.assertNotIn("`TERM-CORE-001`", tech_doc)

        # glossary.md: order: "1" の基盤ドメインが order 省略の補遺ドメインより先、パイプエスケープ・逆引き表・禁止語一覧
        glossary = (self.ws.root / "docs" / "glossary.md").read_text(encoding="utf-8")
        self.assertLess(glossary.index("## 基盤ドメイン"), glossary.index("## 補遺ドメイン"))
        self.assertIn("認証に使う\\|トークン", glossary)
        self.assertIn("## 識別子逆引き表", glossary)
        self.assertIn("`AuthToken`", glossary)
        self.assertIn("## 禁止語一覧", glossary)
        self.assertIn("トークン君", glossary)

        # traceability / roadmap / review-dashboard
        trace = (self.ws.root / "docs" / "traceability.md").read_text(encoding="utf-8")
        self.assertIn("`REQ-001:AC-01`", trace)
        self.assertIn("✅ `tests/test_auth.py`", trace)
        self.assertIn("`src/auth/token.py`", trace)
        roadmap = (self.ws.root / "docs" / "roadmap.md").read_text(encoding="utf-8")
        self.assertIn("MS-001", roadmap)
        self.assertIn("PLAN-001", roadmap)
        self.assertIn("TASK-001", roadmap)
        review = (self.ws.root / "docs" / "review-dashboard.md").read_text(encoding="utf-8")
        self.assertIn("`TECH-001:CT-01`", review)
        self.assertIn("NOTE-001", review)
        self.assertIn("[OPEN] トークンの有効期限を決める", review)

    def test_ac02_conflict_stops_atomically_without_touching_unmanaged(self) -> None:
        """AC-02: 未管理ファイル・マーカー欠如との衝突時に一切書込み・削除せず停止する。"""
        fake_core = self.setup_rich_workspace()
        # docs/README.md が管理マニフェスト未登録の手書きファイルとして存在する
        self.ws.write("docs/README.md", "# 既存の手書き README\n")
        before = snapshot(self.ws.root)

        code, out, _ = self.run_doc_build(fake_core)
        self.assertEqual(code, 1)
        result = json.loads(out)
        self.schemas.doc_build_result_validator.validate(result)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["written"], [])
        self.assertEqual(result["unchanged"], [])
        self.assertEqual(result["deleted"], [])
        self.assertIn(("DOC-BUILD-CONFLICT", "docs/README.md", None), codes(result))
        # 一切変更されていないこと
        self.assertEqual(snapshot(self.ws.root), before)

    def test_ac03_build_then_check_then_rebuild_lifecycle(self) -> None:
        """AC-03 + TASK-020引き継ぎ#1: doc build → doc build --check（完全一致）→ doc build（unchangedのみ）。"""
        fake_core = self.setup_rich_workspace()

        # 1. 初回 doc build
        code1, out1, err1 = self.run_doc_build(fake_core)
        self.assertEqual(code1, 0, err1)
        res1 = json.loads(out1)
        self.assertEqual(res1["status"], "passed")
        self.assertTrue(len(res1["written"]) > 0)
        self.assertEqual(res1["unchanged"], [])
        self.assertEqual(res1["deleted"], [])
        after_first = snapshot(self.ws.root)

        # 2. doc build --check（完全一致・終了コード 0・ファイル変更なし）
        code2, out2, err2 = self.run_doc_build(fake_core, check_only=True)
        self.assertEqual(code2, 0, err2)
        res2 = json.loads(out2)
        self.schemas.doc_build_result_validator.validate(res2)
        self.assertEqual(res2["status"], "passed")
        self.assertTrue(res2["checkOnly"])
        self.assertEqual(res2["written"], [])
        self.assertEqual(res2["deleted"], [])
        self.assertEqual(res2["unchanged"], res1["written"])
        self.assertEqual(snapshot(self.ws.root), after_first)

        # 3. 2回目 doc build（unchanged のみ）
        code3, out3, err3 = self.run_doc_build(fake_core)
        self.assertEqual(code3, 0, err3)
        res3 = json.loads(out3)
        self.assertEqual(res3["status"], "passed")
        self.assertEqual(res3["written"], [])
        self.assertEqual(res3["deleted"], [])
        self.assertEqual(res3["unchanged"], res1["written"])
        self.assertEqual(snapshot(self.ws.root), after_first)

        # 4. 生成物の一つを変更（マーカーは残す）→ --check はファイルを変えず DOC-BUILD-STALE で終了コード 1
        readme_path = self.ws.root / "docs" / "README.md"
        readme_path.write_text(f"{self.schemas.doc_generated_marker}\n\n# 古い内容\n", encoding="utf-8")
        before_stale_check = snapshot(self.ws.root)
        code4, out4, _ = self.run_doc_build(fake_core, check_only=True)
        self.assertEqual(code4, 1)
        res4 = json.loads(out4)
        self.assertEqual(res4["status"], "failed")
        self.assertEqual(res4["written"], ["README.md"])
        self.assertIn(("DOC-BUILD-STALE", "docs/README.md", None), codes(res4))
        self.assertEqual(snapshot(self.ws.root), before_stale_check)

    def test_ac04_doc_config_lint_and_build_errors(self) -> None:
        """AC-04: 章立てマニフェストの異常（スキーマ・欠損参照・欠損付録）を lint と doc build で error 診断する。"""
        req_path = ".spec/requirements/REQ-001.md"
        self.ws.write(req_path, core_file("REQ-001", status="approved"))
        fake_core = self.build_core([detailed_entry("REQ-001", req_path)])

        # 欠損文書 ID と欠損付録パス
        self.ws.write(
            ".spec/extensions/bitz-doc.yaml",
            'schemaVersion: "1.0"\n'
            "chapters:\n"
            "  - id: ch1\n"
            "    title: 第1章\n"
            "    docs: [REQ-999]\n"
            "appendices:\n"
            "  - title: 存在しない付録\n"
            "    source: docs/missing.md\n",
        )
        l_code, l_res = lint_json(self.ws.root, fake_core)
        self.assertEqual(l_code, 1)
        l_codes = {code for code, _, _ in codes(l_res)}
        self.assertIn("DOC-CONFIG-REF-MISSING", l_codes)
        self.assertIn("DOC-CONFIG-APPENDIX-MISSING", l_codes)
        self.assertIn("DOC-CONFIG-UNCLASSIFIED", l_codes)

        b_code, b_out, _ = self.run_doc_build(fake_core)
        self.assertEqual(b_code, 1)
        b_res = json.loads(b_out)
        self.assertIsNone(b_res["outputDir"])
        b_codes = {code for code, _, _ in codes(b_res)}
        self.assertIn("DOC-CONFIG-REF-MISSING", b_codes)
        self.assertIn("DOC-CONFIG-APPENDIX-MISSING", b_codes)

        # 禁止 outputDir（.spec/out）
        self.ws.write(".spec/extensions/bitz-doc.yaml", 'schemaVersion: "1.0"\noutputDir: .spec/out\n')
        l_code2, l_res2 = lint_json(self.ws.root, fake_core)
        self.assertEqual(l_code2, 1)
        self.assertIn(("DOC-CONFIG-SCHEMA", ".spec/extensions/bitz-doc.yaml", None), codes(l_res2))

    def test_ac05_core_failures_input_changed_and_index_unavailable(self) -> None:
        """AC-05 + TASK-020引き継ぎ#4: 単一ワークスペースの check 失敗、EXT-CORE-INDEX-UNAVAILABLE、EXT-CORE-INDEX-FAILED、EXT-INPUT-CHANGED。"""
        req_path = ".spec/requirements/REQ-001.md"
        self.ws.write(req_path, core_file("REQ-001", status="approved"))
        before = snapshot(self.ws.root)

        # 1. Core check --full 失敗
        core_check_fail = self.build_core(
            [detailed_entry("REQ-001", req_path)],
            check={"status": "failed"},
        )
        code, out, _ = self.run_doc_build(core_check_fail)
        self.assertEqual(code, 1)
        res = json.loads(out)
        self.assertEqual(codes(res), [("EXT-CORE-CHECK-FAILED", None, None)])
        self.assertIsNone(res["outputDir"])
        self.assertEqual(snapshot(self.ws.root), before)

        # 2. EXT-CORE-INDEX-UNAVAILABLE（Core 1.0 相当で index コマンドなし）
        core_no_index = make_lint_index_core(self.ws.tmp, index_stdout=None)
        code, out, _ = self.run_doc_build(core_no_index)
        self.assertEqual(code, 3)
        res = json.loads(out)
        self.assertEqual(res["status"], "error")
        self.assertEqual(codes(res), [("EXT-CORE-INDEX-UNAVAILABLE", None, None)])
        self.assertEqual(snapshot(self.ws.root), before)

        # 3. EXT-CORE-INDEX-UNAVAILABLE（documents 要素に statements が欠落）
        missing_stmt_entry = core_entry("REQ-001", req_path)
        del missing_stmt_entry["statements"]
        bad_payload = json.dumps(index_result([missing_stmt_entry]), ensure_ascii=False).encode("utf-8")
        core_bad_index = make_lint_index_core(self.ws.tmp, index_stdout=bad_payload)
        code, out, _ = self.run_doc_build(core_bad_index)
        self.assertEqual(code, 3)
        res = json.loads(out)
        self.assertEqual(codes(res), [("EXT-CORE-INDEX-UNAVAILABLE", None, None)])

        # 4. EXT-INPUT-CHANGED（索引の status は approved だが、実ファイルが draft に変わった）
        self.ws.write(req_path, core_file("REQ-001", status="draft"))
        before_changed = snapshot(self.ws.root)
        core_stale_index = self.build_core([detailed_entry("REQ-001", req_path, status="approved")])
        code, out, _ = self.run_doc_build(core_stale_index)
        self.assertEqual(code, 1)
        res = json.loads(out)
        self.assertEqual(res["status"], "failed")
        self.assertEqual(res["outputDir"], "docs")
        self.assertEqual(res["written"], [])
        self.assertEqual(codes(res), [("EXT-INPUT-CHANGED", req_path, None)])
        self.assertEqual(snapshot(self.ws.root), before_changed)

        # 5. EXT-CORE-INDEX-FAILED（index の status が failed）
        core_index_failed = self.build_core(
            [detailed_entry("REQ-001", req_path)],
            index_overrides={"status": "failed", "documents": None, "documentCount": None},
        )
        code, out, _ = self.run_doc_build(core_index_failed)
        self.assertEqual(code, 1)
        res = json.loads(out)
        self.assertEqual(res["status"], "failed")
        self.assertIsNone(res["outputDir"])
        self.assertEqual(codes(res), [("EXT-CORE-INDEX-FAILED", None, None)])
        self.assertEqual(snapshot(self.ws.root), before_changed)

    def test_ac06_determinism_across_pythonhashseed(self) -> None:
        """AC-06 + TASK-020引き継ぎ#2: PYTHONHASHSEED=1 と 42 で全 GFM・マニフェスト・結果 JSON が完全一致する。"""
        fake_core = self.setup_rich_workspace()
        outputs: list[tuple[dict[str, Any], dict[str, bytes]]] = []

        for seed in ("1", "42"):
            # 出力先を毎回新しいサブディレクトリに切り替える
            out_dir = f"docs-seed-{seed}"
            self.ws.write(
                ".spec/extensions/bitz-doc.yaml",
                'schemaVersion: "1.0"\n'
                f"outputDir: {out_dir}\n"
                "title: サンプル仕様書\n"
                "chapters:\n"
                "  - id: ch-core\n"
                "    title: コア仕様\n"
                "    docs: [REQ-001, TECH-001]\n"
                "appendices:\n"
                "  - title: 利用ガイド\n"
                "    source: guides/manual.md\n",
            )
            env = {
                **os.environ,
                "PYTHONHASHSEED": seed,
                "BITZ_SDD_CORE": fake_core,
                "PYTHONPATH": str(PLUGIN / "src"),
            }
            done = subprocess.run(
                [sys.executable, "-m", "bitz_sdd", "doc", "build", "--format", "json"],
                cwd=self.ws.root,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            res = json.loads(done.stdout)
            res_normalized = {**res, "outputDir": "<OUT>"}
            out_root = self.ws.root / out_dir
            files_bytes = {
                p.relative_to(out_root).as_posix(): p.read_bytes()
                for p in sorted(out_root.rglob("*"))
                if p.is_file()
            }
            outputs.append((res_normalized, files_bytes))

        self.assertEqual(outputs[0][0], outputs[1][0])
        self.assertEqual(sorted(outputs[0][1]), sorted(outputs[1][1]))
        for rel, content in outputs[0][1].items():
            self.assertEqual(content, outputs[1][1][rel], f"PYTHONHASHSEED 間で不一致: {rel}")


if __name__ == "__main__":
    unittest.main()
