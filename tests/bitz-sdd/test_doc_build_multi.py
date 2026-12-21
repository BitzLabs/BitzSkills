"""複合ワークスペースの `bitz-sdd doc build` / `--check` の単体試験（spec/13_doc_build.md §7、REQ-011）。

REQ-011:AC-01〜AC-07、および TASK-023 レビュー引き継ぎ条件:
1. 複合ワークスペースでの doc build 直後の --check 完全一致（終了コード 0・ルート/メンバー両配下）
2. 全体表紙・横断相対リンク・逆引き・implements/tests[].covers 集約・同名ローカル ID 非誤結合・
   用語集ミニ辞書完全独立・付録相対リンクの GFM 本文アサーション
3. 複合ワークスペースでの EXT-CORE-INDEX-UNAVAILABLE・EXT-CORE-INDEX-FAILED・EXT-INPUT-CHANGED、
   および outputDir/メンバー包含衝突の既存マニフェスト読込み前優先停止と NFC 正規化
4. ルート/メンバー配下実行および PYTHONHASHSEED 変更での生成 GFM バイト列完全一致
を検証する。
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

from sddtestlib import PLUGIN, TempWorkspace, codes, note_text, run_cli
from test_doc_build import detailed_entry, make_statement
from test_glossary import make_lint_index_core
from test_links import DOCTOR_OK, core_file, index_result, snapshot


def multi_index_result(
    workspaces: list[dict[str, str]],
    documents: list[dict[str, Any]],
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """`bitz index --all-workspaces --format json` 形式のモック結果を作る。"""
    result: dict[str, Any] = {
        "schemaVersion": "1.1",
        "operation": "index",
        "status": "passed",
        "scope": "all-workspaces",
        "workspaces": workspaces,
        "documentCount": len(documents),
        "documents": documents,
        "diagnostics": [],
    }
    if overrides:
        result.update(overrides)
    return result


def ws_entry(
    workspace_id: str,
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
    """所有者 workspaceId 付きの索引文書エントリを作る。"""
    entry = detailed_entry(
        doc_id,
        path,
        title=title,
        status=status,
        extensions=extensions,
        relations=relations,
        statements=statements,
        implements=implements,
        tests=tests,
        changes=changes,
    )
    entry["workspaceId"] = workspace_id
    return entry


def make_routed_core(
    directory: Path,
    routes: dict[str, dict[str, Any]],
    *,
    record: Path | None = None,
) -> str:
    """実行 cwd（実パス文字列）ごとに異なる check/index 結果を返す偽 Core。"""
    routes_path = directory / "routed_core_map.json"
    routes_path.write_text(json.dumps(routes, ensure_ascii=False), encoding="utf-8")
    script = directory / "fake_routed_core.py"
    script.write_text(
        textwrap.dedent(
            f"""\
            import json, os, pathlib, sys
            routes = json.loads(pathlib.Path({str(routes_path)!r}).read_text(encoding="utf-8"))
            record = {str(record) if record else None!r}
            cwd_real = str(pathlib.Path(os.getcwd()).resolve())
            argv = sys.argv[1:]
            if record:
                with open(record, "a", encoding="utf-8") as stream:
                    stream.write(json.dumps({{"argv": argv, "cwd": cwd_real}}) + "\\n")
            if "doctor" in argv:
                print({json.dumps(json.dumps(DOCTOR_OK))})
                sys.exit(0)
            entry = routes.get(cwd_real, {{}})
            if "check" in argv:
                check_res = entry.get("check", {{"status": "passed"}})
                print(json.dumps(check_res, ensure_ascii=False))
                sys.exit(0)
            if "index" in argv and "index" in entry:
                print(json.dumps(entry["index"], ensure_ascii=False))
                sys.exit(0)
            print("unhandled command", file=sys.stderr)
            sys.exit(4)
            """
        ),
        encoding="utf-8",
    )
    return f"{sys.executable} {script}"


class MultiDocBuildCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.ws.git("init", "-q")
        self.schemas = Schemas.load()

    def build_multi_core(
        self,
        workspaces: list[dict[str, str]],
        documents: list[dict[str, Any]],
        *,
        check: dict[str, Any] | None = None,
        index_overrides: dict[str, Any] | None = None,
        record: Path | None = None,
    ) -> str:
        payload = json.dumps(
            multi_index_result(workspaces, documents, index_overrides),
            ensure_ascii=False,
        ).encode("utf-8")
        return make_lint_index_core(self.ws.tmp, check=check, index_stdout=payload, record=record)

    def run_doc_build(
        self,
        fake_core: str,
        *,
        check_only: bool = False,
        workspace_arg: str | None = None,
        cwd: Path | None = None,
        fmt: str = "json",
    ) -> tuple[int, str, str]:
        args = ["doc", "build"]
        if check_only:
            args.append("--check")
        if workspace_arg is not None:
            args.extend(["--workspace", workspace_arg])
        if fmt:
            args.extend(["--format", fmt])
        return run_cli(args, cwd or self.ws.root, fake_core)

    def setup_rich_multi_workspace(
        self,
        *,
        output_dir: str = "docs",
        record: Path | None = None,
    ) -> tuple[str, list[dict[str, str]], list[dict[str, Any]]]:
        """platform（ルート）・web-ui（メンバー）・api（メンバー）の3ワークスペース構成を構築する。

        同名ローカル ID（platform::REQ-001 と web-ui::REQ-001）、横断 refines / addresses / supersedes /
        related / tests[].covers、各ワークスペース独立用語集・付録・拡張文書を含む。
        """
        self.ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\n'
            "language: ja\n"
            'earsAi: "1.0"\n'
            "workspace:\n"
            "  id: platform\n"
            "multiWorkspace:\n"
            "  members:\n"
            "    - id: web-ui\n"
            "      path: apps/web\n"
            "    - id: api\n"
            "      path: services/api\n",
        )
        self.ws.write(
            "apps/web/.spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: web-ui\n',
        )
        self.ws.write(
            "services/api/.spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: api\n',
        )

        # ルート platform の文書
        p_req1 = ".spec/requirements/REQ-001.md"
        self.ws.write(
            p_req1,
            "---\n"
            "id: REQ-001\n"
            'title: "共通認証要求"\n'
            "status: approved\n"
            "---\n"
            "# REQ-001 共通認証要求\n\n"
            "## Intent\n\n"
            "共通語である 基盤トークン と `RootToken` を定義する。\n\n"
            "## Acceptance Criteria\n\n"
            "- [REQ-001:AC-01] [ACTOR:Auth] [WHEN] ログイン要求を受けた場合 [MUST] [THEN] セッションを発行する\n"
            "- [REQ-001:AC-02] [ACTOR:Auth] [ALWAYS] [MUST] [CONSTRAINT] 監査記録を残す\n",
        )
        p_req2 = ".spec/requirements/REQ-002.md"
        self.ws.write(p_req2, core_file("REQ-002", status="approved", title="旧共通認証要求"))
        p_task1 = ".spec/tasks/TASK-001.md"
        self.ws.write(p_task1, core_file("TASK-001", status="open", title="ルート統合タスク"))
        self.ws.write(".spec/notes/NOTE-001.md", note_text("NOTE-001"))

        # ルート用語集・付録・章立て
        self.ws.write(
            ".spec/glossary/root.yaml",
            'schemaVersion: "1.0"\n'
            "domain: 基盤ドメイン\n"
            "terms:\n"
            "  - id: TERM-ROOT-001\n"
            "    ja: 基盤トークン\n"
            "    identifiers: [RootToken]\n"
            "    definition: ルート専用の用語\n"
            "    definedBy: [REQ-001]\n",
        )
        self.ws.write("guides/root-guide.md", "# ルートガイド\n")
        self.ws.write(
            ".spec/extensions/bitz-doc.yaml",
            'schemaVersion: "1.0"\n'
            f"outputDir: {output_dir}\n"
            "title: プラットフォーム総合仕様書\n"
            "summary: 複合ワークスペース全体の仕様書\n"
            "chapters:\n"
            "  - id: ch-platform\n"
            "    title: プラットフォーム基礎\n"
            "    docs: [REQ-001]\n"
            "appendices:\n"
            "  - title: ルート利用ガイド\n"
            "    source: guides/root-guide.md\n",
        )

        # メンバー web-ui の文書（platform::REQ-001 と同名ローカル ID の REQ-001 を持つ）
        w_req1 = ".spec/requirements/REQ-001.md"
        self.ws.write(
            f"apps/web/{w_req1}",
            "---\n"
            "id: REQ-001\n"
            'title: "Web 独自要求"\n'
            "status: approved\n"
            "---\n"
            "# REQ-001 Web 独自要求\n\n"
            "## Intent\n\n"
            "本文に 基盤トークン や 画面セッション が出てくる。\n\n"
            "## Acceptance Criteria\n\n"
            "- [REQ-001:AC-01] [ACTOR:Web] [WHEN] 画面表示時 [MUST] [THEN] 描画する\n",
        )
        w_tech10 = ".spec/technical/TECH-010.md"
        self.ws.write(
            f"apps/web/{w_tech10}",
            "---\n"
            "id: TECH-010\n"
            'title: "Web ログイン実装"\n'
            "status: approved\n"
            "---\n"
            "# TECH-010 Web ログイン実装\n\n"
            "画面セッション を管理する。基盤トークン はルート用語だが継承しない。\n",
        )
        w_req2 = ".spec/requirements/REQ-002.md"
        self.ws.write(f"apps/web/{w_req2}", core_file("REQ-002", status="approved", title="新共通認証の後継"))
        w_task10 = ".spec/tasks/TASK-010.md"
        self.ws.write(f"apps/web/{w_task10}", core_file("TASK-010", status="open", title="Web ログイン作業"))

        # web-ui 独自の用語集・付録・章立て（メンバー側 outputDir は無視されること）
        self.ws.write(
            "apps/web/.spec/glossary/web.yaml",
            'schemaVersion: "1.0"\n'
            "domain: Web ドメイン\n"
            "terms:\n"
            "  - id: TERM-WEB-001\n"
            "    ja: 画面セッション\n"
            "    definition: Web 専用の用語\n"
            "    definedBy: [TECH-010]\n",
        )
        self.ws.write("apps/web/guides/web-guide.md", "# Web ガイド\n")
        self.ws.write(
            "apps/web/.spec/extensions/bitz-doc.yaml",
            'schemaVersion: "1.0"\n'
            "outputDir: ignored-member-out\n"
            "title: Web 仕様書\n"
            "chapters:\n"
            "  - id: ch-web\n"
            "    title: Web 章\n"
            "    docs: [REQ-001, REQ-002, TECH-010]\n"
            "appendices:\n"
            "  - title: Web ガイド\n"
            "    source: guides/web-guide.md\n",
        )

        # メンバー api の文書（用語集なし）
        a_tech1 = ".spec/technical/TECH-001.md"
        self.ws.write(
            f"services/api/{a_tech1}",
            "---\n"
            "id: TECH-001\n"
            'title: "API 設計"\n'
            "status: approved\n"
            "---\n"
            "# TECH-001 API 設計\n\n"
            "基盤トークン も 画面セッション も API には用語集がないのでミニ辞書を出さない。\n",
        )
        self.ws.write("apps/web/src/placeholder.txt", "ok\n")

        p_stmts = [
            make_statement(
                "REQ-001:AC-01",
                "REQ-001",
                p_req1,
                14,
                actor="Auth",
                act_kind="WHEN",
                act_text="ログイン要求を受けた場合",
                modality="MUST",
                op_kind="THEN",
                op_text="セッションを発行する",
            ),
            make_statement(
                "REQ-001:AC-02",
                "REQ-001",
                p_req1,
                15,
                actor="Auth",
                act_kind="ALWAYS",
                act_text=None,
                modality="MUST",
                op_kind="CONSTRAINT",
                op_text="監査記録を残す",
            ),
        ]
        w_stmts = [
            make_statement(
                "REQ-001:AC-01",
                "REQ-001",
                w_req1,
                14,
                actor="Web",
                act_kind="WHEN",
                act_text="画面表示時",
                modality="MUST",
                op_kind="THEN",
                op_text="描画する",
            )
        ]

        # workspaces は意図的に未ソート（web-ui を api より先）で渡し、カタログがルート先頭＋メンバー辞書順になることも検証
        workspaces = [
            {"id": "platform", "path": "."},
            {"id": "web-ui", "path": "apps/web"},
            {"id": "api", "path": "services/api"},
        ]
        documents = [
            ws_entry(
                "platform",
                "REQ-001",
                p_req1,
                title="共通認証要求",
                status="approved",
                statements=p_stmts,
                implements=["core/auth.py"],
            ),
            ws_entry("platform", "REQ-002", p_req2, title="旧共通認証要求", status="approved"),
            ws_entry(
                "platform",
                "TASK-001",
                p_task1,
                title="ルート統合タスク",
                status="open",
                relations=[("requires", "web-ui", "TASK-010")],
            ),
            ws_entry(
                "web-ui",
                "REQ-001",
                w_req1,
                title="Web 独自要求",
                status="approved",
                statements=w_stmts,
                implements=["src/web_only.ts"],
            ),
            ws_entry(
                "web-ui",
                "REQ-002",
                w_req2,
                title="新共通認証の後継",
                status="approved",
                relations=[("supersedes", "platform", "REQ-002")],
            ),
            ws_entry(
                "web-ui",
                "TECH-010",
                w_tech10,
                title="Web ログイン実装",
                status="approved",
                relations=[
                    ("refines", "platform", "REQ-001:AC-01"),
                    ("related", "platform", "REQ-002"),
                    ("related", "other", "REQ-999"),  # カタログ外の参照先 → コードスパン、横断図には含めない
                ],
                implements=["src/auth/login.ts"],
                tests=[
                    {
                        "path": "tests/auth/login.test.ts",
                        "command": "frontend",
                        "covers": [{"workspaceId": "platform", "target": "REQ-001:AC-01"}],
                    }
                ],
            ),
            ws_entry(
                "web-ui",
                "TASK-010",
                w_task10,
                title="Web ログイン作業",
                status="open",
                relations=[("addresses", "platform", "REQ-001:AC-01")],
            ),
            ws_entry(
                "api",
                "TECH-001",
                a_tech1,
                title="API 設計",
                status="approved",
                relations=[("requires", "platform", "REQ-001")],
            ),
        ]
        fake_core = self.build_multi_core(workspaces, documents, record=record)
        return fake_core, workspaces, documents


class MultiDocBuildAcceptanceCriteria(MultiDocBuildCase):
    """REQ-011:AC-01〜AC-07 および TASK-023 引き継ぎ条件の検証。"""

    def test_ac01_ac02_ac03_full_multi_build_gfm_xref_and_glossary_isolation(self) -> None:
        """AC-01/02/03 + TASK-023引き継ぎ(2): 全体表紙・横断リンク・逆引き・テスト/実装集約・同名ID分離・用語集独立・付録。"""
        record = self.ws.tmp / "core_calls.jsonl"
        fake_core, _, _ = self.setup_rich_multi_workspace(record=record)

        code, out, err = self.run_doc_build(fake_core)
        self.assertEqual(code, 0, err)
        result = json.loads(out)
        self.schemas.doc_build_result_validator.validate(result)
        self.assertEqual(result["status"], "passed")
        self.assertFalse(result["checkOnly"])
        self.assertEqual(result["outputDir"], "docs")
        # platform::REQ-002 は web-ui::REQ-002 に横断 supersedes されているため DOC-CONFIG-UNCLASSIFIED が出ない
        self.assertEqual(result["diagnostics"], [])

        # Core 呼び出しが multiRoot を cwd とし check --all-workspaces / index --all-workspaces を実行していること
        calls = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(Path(c["cwd"]).resolve() == self.ws.root.resolve() for c in calls))
        self.assertIn("doctor", calls[0]["argv"])
        self.assertEqual(calls[1]["argv"], ["check", "--all-workspaces", "--format", "json"])
        self.assertEqual(calls[2]["argv"], ["index", "--all-workspaces", "--format", "json"])

        # メンバー側の outputDir（ignored-member-out）には一切出力されない（AC-03）
        self.assertFalse((self.ws.root / "apps/web/ignored-member-out").exists())
        self.assertFalse((self.ws.root / "ignored-member-out").exists())

        # 管理マニフェスト検証
        manifest_path = self.ws.root / "docs" / ".bitz-doc-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.schemas.doc_manifest_validator.validate(manifest)
        self.assertEqual(manifest["files"], sorted(result["written"]))
        # 全生成ファイルが先頭生成マーカー・LF・末尾改行を持つ
        marker = self.schemas.doc_generated_marker
        for rel in manifest["files"]:
            raw = (self.ws.root / "docs" / rel).read_bytes()
            self.assertNotIn(b"\r", raw, rel)
            self.assertTrue(raw.endswith(b"\n"), rel)
            self.assertEqual(raw.decode("utf-8").split("\n", 1)[0], marker, rel)

        # --- 全体表紙 README.md（§7.3） ---
        top_readme = (self.ws.root / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("# プラットフォーム総合仕様書", top_readme)
        self.assertIn("複合ワークスペース全体の仕様書", top_readme)
        # ワークスペース一覧: ルート platform が先頭、続いて api、web-ui の辞書順
        self.assertIn("| [platform](platform/README.md) | ルート | `.` | プラットフォーム総合仕様書 | 4 |", top_readme)
        self.assertIn("| [api](api/README.md) | メンバー | `services/api` | 仕様書 | 1 |", top_readme)
        self.assertIn("| [web-ui](web-ui/README.md) | メンバー | `apps/web` | Web 仕様書 | 4 |", top_readme)
        self.assertLess(top_readme.index("| [platform]"), top_readme.index("| [api]"))
        self.assertLess(top_readme.index("| [api]"), top_readme.index("| [web-ui]"))

        # 横断依存 Mermaid 図: ws_<id の - を _>、役割ラベル、Core 5語彙＋covers、変換前 (src_ws, label, dst_ws) 順
        self.assertIn('  ws_platform["platform（ルート）"]', top_readme)
        self.assertIn('  ws_api["api（メンバー）"]', top_readme)
        self.assertIn('  ws_web_ui["web-ui（メンバー）"]', top_readme)
        self.assertNotIn("other", top_readme)  # カタログ外宛先は含めない
        expected_edges = [
            "  ws_api -->|requires| ws_platform",
            "  ws_platform -->|requires| ws_web_ui",
            "  ws_web_ui -->|addresses| ws_platform",
            "  ws_web_ui -->|covers| ws_platform",
            "  ws_web_ui -->|refines| ws_platform",
            "  ws_web_ui -->|related| ws_platform",
            "  ws_web_ui -->|supersedes| ws_platform",
        ]
        for edge in expected_edges:
            self.assertIn(edge, top_readme)
        positions = [top_readme.index(edge) for edge in expected_edges]
        self.assertEqual(positions, sorted(positions))
        # 全体表紙の付録リンク
        self.assertIn("- [ルート利用ガイド](../guides/root-guide.md)", top_readme)

        # --- 各ワークスペース表紙の戻りリンクと付録 POSIX 相対パス（§7.5） ---
        p_readme = (self.ws.root / "docs" / "platform" / "README.md").read_text(encoding="utf-8")
        self.assertTrue(
            p_readme.startswith(f"{marker}\n\n[← 複合ワークスペース全体へ](../README.md)\n\n# プラットフォーム総合仕様書\n")
        )
        self.assertIn("- [ルート利用ガイド](../../guides/root-guide.md)", p_readme)
        self.assertIn("- [用語集](glossary.md)", p_readme)
        # ワークスペース内全体関係図に他ワークスペースの文書が紛れ込まないこと
        self.assertNotIn("web-ui", p_readme)

        w_readme = (self.ws.root / "docs" / "web-ui" / "README.md").read_text(encoding="utf-8")
        self.assertTrue(
            w_readme.startswith(f"{marker}\n\n[← 複合ワークスペース全体へ](../README.md)\n\n# Web 仕様書\n")
        )
        self.assertIn("- [Web ガイド](../../apps/web/guides/web-guide.md)", w_readme)
        self.assertIn("- [用語集](glossary.md)", w_readme)
        # web-ui の全体関係図に同名 REQ-001 誤結合が起きないこと（web-ui 内の文書どうしの辺は 0 件なので全体関係図なし）
        self.assertNotIn("## 全体関係図", w_readme)

        a_readme = (self.ws.root / "docs" / "api" / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("glossary.md", a_readme)
        self.assertFalse((self.ws.root / "docs" / "api" / "glossary.md").exists())

        # --- 横断相対リンク・元パス・置換済み archive/ 振り分け（AC-02） ---
        # platform::REQ-002 は web-ui::REQ-002 に横断 supersedes されて archive/ へ
        self.assertTrue((self.ws.root / "docs" / "platform" / "archive" / "REQ-002.md").is_file())
        self.assertFalse((self.ws.root / "docs" / "platform" / "specs" / "REQ-002.md").exists())
        p_req2_text = (self.ws.root / "docs" / "platform" / "archive" / "REQ-002.md").read_text(encoding="utf-8")
        self.assertIn("> [!CAUTION]", p_req2_text)
        self.assertIn("置換済み", p_req2_text)

        # web-ui::TECH-010 の元パス（所有者相対）と宣言関係（specs/・archive/・存在しない参照先）
        w_tech10_text = (self.ws.root / "docs" / "web-ui" / "specs" / "TECH-010.md").read_text(encoding="utf-8")
        self.assertIn("| 元パス | `.spec/technical/TECH-010.md` |", w_tech10_text)
        self.assertIn("refines: [platform::REQ-001:AC-01](../../platform/specs/REQ-001.md)", w_tech10_text)
        self.assertIn("related: [platform::REQ-002](../../platform/archive/REQ-002.md)", w_tech10_text)
        self.assertIn("related: `other::REQ-999`", w_tech10_text)

        # platform::REQ-001 の逆引き関係（(rel_type, src_ws, src_id, target) 順）と EARS-AI 6列テーブルの横断テスト対応
        p_req1_text = (self.ws.root / "docs" / "platform" / "specs" / "REQ-001.md").read_text(encoding="utf-8")
        self.assertIn("| 元パス | `.spec/requirements/REQ-001.md` |", p_req1_text)
        incoming_expected = (
            "addresses ← [web-ui::TASK-010](../../web-ui/specs/TASK-010.md) (`REQ-001:AC-01`), "
            "refines ← [web-ui::TECH-010](../../web-ui/specs/TECH-010.md) (`REQ-001:AC-01`), "
            "requires ← [api::TECH-001](../../api/specs/TECH-001.md) (`REQ-001`)"
        )
        self.assertIn(f"| 逆引き関係 | {incoming_expected} |", p_req1_text)
        # AC-01 は web-ui 側のテストでカバー済み、AC-02 は未テスト
        self.assertIn("`web-ui::tests/auth/login.test.ts`", p_req1_text)
        self.assertIn("`REQ-001:AC-02`", p_req1_text)
        self.assertIn("⚠️ 未テスト", p_req1_text)

        # platform/traceability.md: 横断 refines・addresses・implements・tests[].covers 集約
        p_trace = (self.ws.root / "docs" / "platform" / "traceability.md").read_text(encoding="utf-8")
        self.assertIn(
            "| `REQ-001:AC-01` | [REQ-001](specs/REQ-001.md) "
            "| [web-ui::TECH-010](../web-ui/specs/TECH-010.md) "
            "| [web-ui::TASK-010](../web-ui/specs/TASK-010.md) "
            "| `core/auth.py`, `web-ui::src/auth/login.ts` "
            "| ✅ `web-ui::tests/auth/login.test.ts` |",
            p_trace,
        )
        # platform/review-dashboard.md: AC-01 はカバー済みなので未テスト MUST から外れ、AC-02 だけ残る
        p_review = (self.ws.root / "docs" / "platform" / "review-dashboard.md").read_text(encoding="utf-8")
        self.assertNotIn("`REQ-001:AC-01`", p_review)
        self.assertIn("`REQ-001:AC-02`", p_review)

        # web-ui::REQ-001 は同名 ID だが platform::REQ-001 の逆引き・テスト・実装が混入しないこと
        w_req1_text = (self.ws.root / "docs" / "web-ui" / "specs" / "REQ-001.md").read_text(encoding="utf-8")
        self.assertIn("| 逆引き関係 | - |", w_req1_text)
        self.assertNotIn("web-ui::tests/auth/login.test.ts", w_req1_text)
        w_trace = (self.ws.root / "docs" / "web-ui" / "traceability.md").read_text(encoding="utf-8")
        self.assertIn("`src/web_only.ts`", w_trace)
        self.assertNotIn("core/auth.py", w_trace)
        self.assertNotIn("web-ui::src/auth/login.ts", w_trace)

        # --- 用語集の完全独立（AC-03） ---
        self.assertIn("`TERM-ROOT-001`", p_req1_text)
        self.assertNotIn("`TERM-WEB-001`", p_req1_text)
        # web-ui::REQ-001 本文には「基盤トークン」「画面セッション」両方があるが、自ワークスペースの TERM-WEB-001 のみ出る
        self.assertIn("`TERM-WEB-001`", w_req1_text)
        self.assertNotIn("`TERM-ROOT-001`", w_req1_text)
        self.assertIn("`TERM-WEB-001`", w_tech10_text)
        self.assertNotIn("`TERM-ROOT-001`", w_tech10_text)
        # api には用語集がないためミニ辞書が出ない
        a_tech1_text = (self.ws.root / "docs" / "api" / "specs" / "TECH-001.md").read_text(encoding="utf-8")
        self.assertNotIn("この仕様で登場する用語", a_tech1_text)

    def test_ac01_no_cross_workspace_references_message(self) -> None:
        """AC-01: 横断参照が 0 件のときは Mermaid ブロックを出さず「横断参照はありません。」と記す。"""
        self.ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: platform\n'
            "multiWorkspace:\n  members:\n    - id: web\n      path: apps/web\n",
        )
        self.ws.write("apps/web/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: web\n')
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("apps/web/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        fake_core = self.build_multi_core(
            [{"id": "platform", "path": "."}, {"id": "web", "path": "apps/web"}],
            [
                ws_entry("platform", "REQ-001", ".spec/requirements/REQ-001.md"),
                ws_entry("web", "REQ-001", ".spec/requirements/REQ-001.md"),
            ],
        )
        code, _, err = self.run_doc_build(fake_core)
        self.assertEqual(code, 0, err)
        readme = (self.ws.root / "docs" / "README.md").read_text(encoding="utf-8")
        self.assertIn("## ワークスペース横断依存図\n\n横断参照はありません。", readme)
        self.assertNotIn("```mermaid", readme)

    def test_ac04_nested_multi_and_excluded_single_workspace_routing(self) -> None:
        """AC-04: exclude 配下の入れ子複合・独立単一・メンバー配下除外・経路上設定なし・不正除外フォールバック。"""
        self.ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: platform\n'
            "multiWorkspace:\n"
            "  members:\n"
            "    - id: web\n"
            "      path: apps/web\n"
            "  exclude:\n"
            "    - sandbox\n"
            "    - apps/web/samples\n",
        )
        self.ws.write("apps/web/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: web\n')
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("apps/web/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))

        # 入れ子複合ワークスペース
        self.ws.write(
            "sandbox/nested/.spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: nested-root\n'
            "multiWorkspace:\n  members:\n    - id: sub\n      path: services/sub\n",
        )
        self.ws.write("sandbox/nested/services/sub/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: sub\n')
        self.ws.write("sandbox/nested/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("sandbox/nested/services/sub/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))

        # 除外範囲内の独立単一ワークスペース（sandbox 内とメンバー配下除外内の両方）
        self.ws.write("sandbox/standalone/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n')
        self.ws.write("sandbox/standalone/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("apps/web/samples/demo/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n')
        self.ws.write("apps/web/samples/demo/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        self.ws.write("sandbox/empty-area/sub/file.txt", "x\n")

        outer_root = str(self.ws.root.resolve())
        nested_root = str((self.ws.root / "sandbox/nested").resolve())
        standalone_root = str((self.ws.root / "sandbox/standalone").resolve())
        demo_root = str((self.ws.root / "apps/web/samples/demo").resolve())

        record = self.ws.tmp / "nested_calls.jsonl"
        fake_core = make_routed_core(
            self.ws.tmp,
            {
                outer_root: {
                    "index": multi_index_result(
                        [{"id": "platform", "path": "."}, {"id": "web", "path": "apps/web"}],
                        [
                            ws_entry("platform", "REQ-001", ".spec/requirements/REQ-001.md"),
                            ws_entry("web", "REQ-001", ".spec/requirements/REQ-001.md"),
                        ],
                    )
                },
                nested_root: {
                    "index": multi_index_result(
                        [{"id": "nested-root", "path": "."}, {"id": "sub", "path": "services/sub"}],
                        [
                            ws_entry("nested-root", "REQ-001", ".spec/requirements/REQ-001.md"),
                            ws_entry("sub", "REQ-001", ".spec/requirements/REQ-001.md"),
                        ],
                    )
                },
                standalone_root: {
                    "index": index_result([detailed_entry("REQ-001", ".spec/requirements/REQ-001.md")])
                },
                demo_root: {
                    "index": index_result([detailed_entry("REQ-001", ".spec/requirements/REQ-001.md")])
                },
            },
            record=record,
        )

        # 1. 外側実行 → 外側 docs/ にのみ生成し、除外範囲の docs/ には書かない
        code, out, err = self.run_doc_build(fake_core)
        self.assertEqual(code, 0, err)
        self.assertTrue((self.ws.root / "docs/platform/README.md").is_file())
        self.assertFalse((self.ws.root / "sandbox/nested/docs").exists())
        self.assertFalse((self.ws.root / "sandbox/standalone/docs").exists())

        # 2. 入れ子複合ワークスペースのメンバー配下から実行 → sandbox/nested/docs/ に独立複合生成
        code2, out2, err2 = self.run_doc_build(fake_core, workspace_arg="sandbox/nested/services/sub")
        self.assertEqual(code2, 0, err2)
        res2 = json.loads(out2)
        self.assertIn("nested-root/README.md", res2["written"])
        self.assertIn("sub/README.md", res2["written"])
        self.assertTrue((self.ws.root / "sandbox/nested/docs/nested-root/README.md").is_file())

        # 3. 除外範囲内の独立単一ワークスペースから実行 → 単一構成として生成（<ws-id>/ 階層なし）
        code3, out3, err3 = self.run_doc_build(fake_core, workspace_arg="sandbox/standalone")
        self.assertEqual(code3, 0, err3)
        res3 = json.loads(out3)
        self.assertIn("specs/REQ-001.md", res3["written"])
        self.assertTrue((self.ws.root / "sandbox/standalone/docs/specs/REQ-001.md").is_file())

        # 4. メンバー配下除外（一方向条件で合法）内の独立単一ワークスペース
        code4, out4, err4 = self.run_doc_build(fake_core, workspace_arg="apps/web/samples/demo")
        self.assertEqual(code4, 0, err4)
        self.assertTrue((self.ws.root / "apps/web/samples/demo/docs/specs/REQ-001.md").is_file())

        # 5. 除外範囲内の経路上に .spec/bitz.yaml が 1 つもないディレクトリ → 外側複合ルートに解決
        record.write_text("", encoding="utf-8")
        code5, out5, err5 = self.run_doc_build(fake_core, workspace_arg="sandbox/empty-area/sub")
        self.assertEqual(code5, 0, err5)
        calls5 = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(calls5[0]["cwd"], outer_root)

        # 6. 外側 exclude に入れ子不正がある場合は除外を信用せず外側複合ルートに解決
        self.ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: platform\n'
            "multiWorkspace:\n  members:\n    - id: web\n      path: apps/web\n"
            "  exclude:\n    - sandbox\n    - sandbox/standalone\n",
        )
        record.write_text("", encoding="utf-8")
        code6, _, err6 = self.run_doc_build(fake_core, workspace_arg="sandbox/standalone")
        self.assertEqual(code6, 0, err6)
        calls6 = [json.loads(line) for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(calls6[0]["cwd"], outer_root)

    def test_ac05_check_exact_match_coexistence_conflict_and_member_overlap_priority(self) -> None:
        """AC-05 + TASK-023引き継ぎ(1)(3): --check 完全一致（ルート・メンバー）、安全共存、衝突、outputDir/メンバー重なり優先停止と NFC 正規化。"""
        fake_core, workspaces, documents = self.setup_rich_multi_workspace()
        # 手書き未管理ファイル（触ってはならない）
        self.ws.write("docs/handwritten.md", "# 手書き\n")

        # 1. 初回 doc build
        code1, out1, err1 = self.run_doc_build(fake_core)
        self.assertEqual(code1, 0, err1)
        res1 = json.loads(out1)
        self.assertTrue(len(res1["written"]) > 0)
        after_build = snapshot(self.ws.root)
        self.assertEqual((self.ws.root / "docs/handwritten.md").read_text(encoding="utf-8"), "# 手書き\n")

        # 2. 直後の --check 完全一致（ルート実行・メンバー配下実行の両方で exit 0・無変更）
        for ws_arg in (None, "apps/web/src"):
            code_chk, out_chk, err_chk = self.run_doc_build(fake_core, check_only=True, workspace_arg=ws_arg)
            self.assertEqual(code_chk, 0, err_chk)
            res_chk = json.loads(out_chk)
            self.schemas.doc_build_result_validator.validate(res_chk)
            self.assertEqual(res_chk["status"], "passed")
            self.assertTrue(res_chk["checkOnly"])
            self.assertEqual(res_chk["written"], [])
            self.assertEqual(res_chk["deleted"], [])
            self.assertEqual(res_chk["unchanged"], res1["written"])
            self.assertEqual(snapshot(self.ws.root), after_build)

        # 3. 差分ありでの --check は無変更で DOC-BUILD-STALE・exit 1
        target_file = self.ws.root / "docs/web-ui/README.md"
        target_file.write_text(f"{self.schemas.doc_generated_marker}\n\n# 古い内容\n", encoding="utf-8")
        before_stale = snapshot(self.ws.root)
        code_s, out_s, _ = self.run_doc_build(fake_core, check_only=True)
        self.assertEqual(code_s, 1)
        res_s = json.loads(out_s)
        self.assertEqual(res_s["written"], ["web-ui/README.md"])
        self.assertEqual(codes(res_s), [("DOC-BUILD-STALE", "docs/web-ui/README.md", None)])
        self.assertEqual(snapshot(self.ws.root), before_stale)

        # 4. マーカー欠落で衝突停止（無変更）
        target_file.write_text("# マーカー消去済み\n", encoding="utf-8")
        before_conf = snapshot(self.ws.root)
        code_c, out_c, _ = self.run_doc_build(fake_core)
        self.assertEqual(code_c, 1)
        res_c = json.loads(out_c)
        self.assertEqual(codes(res_c), [("DOC-BUILD-CONFLICT", "docs/web-ui/README.md", None)])
        self.assertEqual(snapshot(self.ws.root), before_conf)

        # 5. 管理マニフェスト不正 → DOC-MANIFEST-INVALID（無変更）
        (self.ws.root / "docs/.bitz-doc-manifest.json").write_text("{broken json", encoding="utf-8")
        before_bad_man = snapshot(self.ws.root)
        code_m, out_m, _ = self.run_doc_build(fake_core)
        self.assertEqual(code_m, 1)
        self.assertEqual(codes(json.loads(out_m)), [("DOC-MANIFEST-INVALID", "docs/.bitz-doc-manifest.json", None)])
        self.assertEqual(snapshot(self.ws.root), before_bad_man)

        # 6. outputDir とメンバー path の衝突は、既存管理マニフェスト読込みより前に優先して DOC-BUILD-CONFLICT で停止する
        #    さらに NFC 正規化（NFD "か\u3099" と NFC "が"）での一致・包含も検出する
        nfc_ws = TempWorkspace()
        self.addCleanup(nfc_ws.cleanup)
        nfc_ws.git("init", "-q")
        nfc_member = "apps/が"  # NFC
        nfd_output = "apps/か\u3099/sub"  # NFD でメンバー配下
        nfc_ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: platform\n'
            f"multiWorkspace:\n  members:\n    - id: web\n      path: {nfc_member}\n",
        )
        nfc_ws.write(f"{nfc_member}/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: web\n')
        nfc_ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        nfc_ws.write(f"{nfc_member}/.spec/requirements/REQ-001.md", core_file("REQ-001", status="approved"))
        nfc_ws.write(".spec/extensions/bitz-doc.yaml", f'schemaVersion: "1.0"\noutputDir: "{nfd_output}"\n')
        # あえて壊れた管理マニフェストを置いておき、DOC-MANIFEST-INVALID より先に DOC-BUILD-CONFLICT になることを実証する
        nfc_ws.write(f"{nfd_output}/.bitz-doc-manifest.json", "{invalid json")
        nfc_core = make_lint_index_core(
            nfc_ws.tmp,
            index_stdout=json.dumps(
                multi_index_result(
                    [{"id": "platform", "path": "."}, {"id": "web", "path": nfc_member}],
                    [
                        ws_entry("platform", "REQ-001", ".spec/requirements/REQ-001.md"),
                        ws_entry("web", "REQ-001", ".spec/requirements/REQ-001.md"),
                    ],
                ),
                ensure_ascii=False,
            ).encode("utf-8"),
        )
        before_nfc = snapshot(nfc_ws.root)
        code_nfc, out_nfc, _ = run_cli(["doc", "build", "--format", "json"], nfc_ws.root, nfc_core)
        self.assertEqual(code_nfc, 1)
        res_nfc = json.loads(out_nfc)
        self.assertEqual(codes(res_nfc), [("DOC-BUILD-CONFLICT", nfd_output, None)])
        self.assertEqual(snapshot(nfc_ws.root), before_nfc)

    def test_ac06_core_errors_input_changed_config_errors_and_empty_guard(self) -> None:
        """AC-06 + TASK-023引き継ぎ(3): check/index 異常、EXT-INPUT-CHANGED（ルート・メンバー）、マニフェスト複数エラー集約、DOC-BUILD-EMPTY。"""
        _, workspaces, documents = self.setup_rich_multi_workspace()
        before = snapshot(self.ws.root)

        # 1. check --all-workspaces 非通過 → EXT-CORE-CHECK-FAILED・outputDir null
        core_chk_fail = self.build_multi_core(workspaces, documents, check={"status": "failed"})
        code, out, _ = self.run_doc_build(core_chk_fail)
        self.assertEqual(code, 1)
        res = json.loads(out)
        self.assertIsNone(res["outputDir"])
        self.assertEqual(codes(res), [("EXT-CORE-CHECK-FAILED", None, None)])
        self.assertEqual(snapshot(self.ws.root), before)

        # 2. EXT-CORE-INDEX-UNAVAILABLE（index 未実装、workspaces[0].path != "."、不正 workspaceId）
        core_no_idx = make_lint_index_core(self.ws.tmp, index_stdout=None)
        code, out, _ = self.run_doc_build(core_no_idx)
        self.assertEqual(code, 3)
        self.assertEqual(codes(json.loads(out)), [("EXT-CORE-INDEX-UNAVAILABLE", None, None)])

        core_bad_root_path = self.build_multi_core(
            [{"id": "platform", "path": "sub"}, {"id": "web-ui", "path": "apps/web"}],
            documents,
        )
        code, out, _ = self.run_doc_build(core_bad_root_path)
        self.assertEqual(code, 3)
        self.assertEqual(codes(json.loads(out)), [("EXT-CORE-INDEX-UNAVAILABLE", None, None)])

        core_bad_ws_id = self.build_multi_core(
            [{"id": "PLATFORM", "path": "."}, {"id": "web-ui", "path": "apps/web"}],
            documents,
        )
        code, out, _ = self.run_doc_build(core_bad_ws_id)
        self.assertEqual(code, 3)
        self.assertEqual(codes(json.loads(out)), [("EXT-CORE-INDEX-UNAVAILABLE", None, None)])

        # 3. EXT-CORE-INDEX-FAILED（status=failed、scope 不一致、workspaces 1件のみ）
        for overrides in (
            {"status": "failed", "documents": None, "documentCount": None},
            {"scope": "workspace"},
            {"workspaces": [{"id": "platform", "path": "."}]},
        ):
            core_idx_fail = self.build_multi_core(workspaces, documents, index_overrides=overrides)
            code, out, _ = self.run_doc_build(core_idx_fail)
            self.assertEqual(code, 1)
            res = json.loads(out)
            self.assertIsNone(res["outputDir"])
            self.assertEqual(codes(res), [("EXT-CORE-INDEX-FAILED", None, None)])

        # 4. 複数ワークスペースのマニフェストエラーを全ワークスペース検査後に集約停止（outputDir: null）
        self.ws.write(
            ".spec/extensions/bitz-doc.yaml",
            'schemaVersion: "1.0"\nappendices:\n  - title: 欠損\n    source: missing-root.md\n',
        )
        self.ws.write(
            "apps/web/.spec/extensions/bitz-doc.yaml",
            'schemaVersion: "1.0"\nchapters:\n  - id: bad\n    title: 欠損\n    docs: [REQ-999]\n',
        )
        core_ok = self.build_multi_core(workspaces, documents)
        code, out, _ = self.run_doc_build(core_ok)
        self.assertEqual(code, 1)
        res = json.loads(out)
        self.assertIsNone(res["outputDir"])
        diag_codes = codes(res)
        self.assertIn(("DOC-CONFIG-APPENDIX-MISSING", ".spec/extensions/bitz-doc.yaml", None), diag_codes)
        self.assertIn(("DOC-CONFIG-REF-MISSING", "apps/web/.spec/extensions/bitz-doc.yaml", None), diag_codes)

        # 5. EXT-INPUT-CHANGED（ルートとメンバーの両方で変更を検出し、ルートは ./ なし・メンバーは <memberPath>/ 付きパスで報告）
        self.ws.write(".spec/extensions/bitz-doc.yaml", 'schemaVersion: "1.0"\noutputDir: docs\n')
        self.ws.write("apps/web/.spec/extensions/bitz-doc.yaml", 'schemaVersion: "1.0"\n')
        self.ws.write(".spec/requirements/REQ-001.md", core_file("REQ-001", status="draft"))
        self.ws.write("apps/web/.spec/technical/TECH-010.md", core_file("TECH-010", status="draft"))
        before_changed = snapshot(self.ws.root)
        code, out, _ = self.run_doc_build(core_ok)
        self.assertEqual(code, 1)
        res = json.loads(out)
        self.assertEqual(res["outputDir"], "docs")
        self.assertEqual(
            codes(res),
            [
                ("EXT-INPUT-CHANGED", ".spec/requirements/REQ-001.md", None),
                ("EXT-INPUT-CHANGED", "apps/web/.spec/technical/TECH-010.md", None),
            ],
        )
        self.assertEqual(snapshot(self.ws.root), before_changed)

        # 6. 全ワークスペース 0 件＋既存管理マニフェスト → DOC-BUILD-EMPTY で無変更停止
        empty_ws = TempWorkspace()
        self.addCleanup(empty_ws.cleanup)
        empty_ws.git("init", "-q")
        empty_ws.write(
            ".spec/bitz.yaml",
            'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: platform\n'
            "multiWorkspace:\n  members:\n    - id: web\n      path: apps/web\n",
        )
        empty_ws.write("apps/web/.spec/bitz.yaml", 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\nworkspace:\n  id: web\n')
        empty_ws.write("docs/.bitz-doc-manifest.json", json.dumps({"schemaVersion": "1.0", "generator": "bitz-sdd", "files": ["README.md"]}))
        empty_core = make_lint_index_core(
            empty_ws.tmp,
            index_stdout=json.dumps(
                multi_index_result([{"id": "platform", "path": "."}, {"id": "web", "path": "apps/web"}], []),
                ensure_ascii=False,
            ).encode("utf-8"),
        )
        before_empty = snapshot(empty_ws.root)
        code_e, out_e, _ = run_cli(["doc", "build", "--format", "json"], empty_ws.root, empty_core)
        self.assertEqual(code_e, 1)
        self.assertEqual(codes(json.loads(out_e)), [("DOC-BUILD-EMPTY", "docs/.bitz-doc-manifest.json", None)])
        self.assertEqual(snapshot(empty_ws.root), before_empty)

    def test_ac07_determinism_across_location_hashseed_and_other_commands_unsupported(self) -> None:
        """AC-07 + TASK-023引き継ぎ(4): ルート/メンバー配下・PYTHONHASHSEED 間でバイト列完全一致、他 7 系統コマンドは EXT-MULTI-UNSUPPORTED 維持。"""
        fake_core, _, _ = self.setup_rich_multi_workspace()
        runs: list[tuple[dict[str, Any], dict[str, bytes]]] = []

        # (outputDir, workspace_arg, PYTHONHASHSEED) を変えて 3 通り実行
        matrix = [
            ("out-root-s1", None, "1"),
            ("out-member-s1", "apps/web/src", "1"),
            ("out-member-s42", "apps/web/src", "42"),
        ]
        for out_dir, ws_arg, seed in matrix:
            self.ws.write(
                ".spec/extensions/bitz-doc.yaml",
                'schemaVersion: "1.0"\n'
                f"outputDir: {out_dir}\n"
                "title: プラットフォーム総合仕様書\n"
                "summary: 複合ワークスペース全体の仕様書\n"
                "chapters:\n"
                "  - id: ch-platform\n"
                "    title: プラットフォーム基礎\n"
                "    docs: [REQ-001]\n"
                "appendices:\n"
                "  - title: ルート利用ガイド\n"
                "    source: guides/root-guide.md\n",
            )
            cmd = [sys.executable, "-m", "bitz_sdd", "doc", "build", "--format", "json"]
            if ws_arg is not None:
                cmd.extend(["--workspace", ws_arg])
            env = {
                **os.environ,
                "PYTHONHASHSEED": seed,
                "BITZ_SDD_CORE": fake_core,
                "PYTHONPATH": str(PLUGIN / "src"),
            }
            done = subprocess.run(cmd, cwd=self.ws.root, env=env, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            res = json.loads(done.stdout)
            res_norm = {**res, "outputDir": "<OUT>"}
            out_root = self.ws.root / out_dir
            files_bytes = {
                p.relative_to(out_root).as_posix(): p.read_bytes()
                for p in sorted(out_root.rglob("*"))
                if p.is_file()
            }
            runs.append((res_norm, files_bytes))

        for idx in (1, 2):
            self.assertEqual(runs[0][0], runs[idx][0])
            self.assertEqual(sorted(runs[0][1]), sorted(runs[idx][1]))
            for rel, content in runs[0][1].items():
                self.assertEqual(content, runs[idx][1][rel], f"不一致: {rel} (run {idx})")

        # 既存 7 系統コマンドは複合ワークスペースで EXT-MULTI-UNSUPPORTED（終了コード 3）を維持する
        other_commands = [
            ["lint", "--format", "json"],
            ["report", "--stale", "--format", "json"],
            ["report", "--overdue", "--format", "json"],
            ["plan", "status", "PLAN-001", "--format", "json"],
            ["plan", "next", "PLAN-001", "--format", "json"],
            ["journal", "add", "TASK-001", "--status", "進行中", "--did", "テスト", "--format", "json"],
            ["record", "verify", "TASK-001", "--format", "json"],
            ["links", "REQ-001", "--format", "json"],
            ["graph", "REQ-001", "--format", "json"],
        ]
        for argv in other_commands:
            with self.subTest(argv=argv):
                code, out, err = run_cli(argv, self.ws.root, fake_core)
                self.assertEqual(code, 3, err)
                res = json.loads(out)
                self.assertEqual(res["status"], "error")
                self.assertEqual(codes(res), [("EXT-MULTI-UNSUPPORTED", ".spec/bitz.yaml", None)])


if __name__ == "__main__":
    unittest.main()
