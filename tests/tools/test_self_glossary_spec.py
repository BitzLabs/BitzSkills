"""リポジトリ自身の用語集正本移管・参照切替・lint・doc build 検証試験（REQ-018 AC-01〜AC-05）。

構造メモ（ADR-108）に従い、YAML・用語集合・禁止語 85 語・文脈依存除外 12 語・
文書内容照合を純粋なデータ検査関数として分離し、子プロセス起動（`bitz` / `bitz-sdd`）と
隔離コピー作成を外殻の試験メソッド側へ置く。

子のプロセスを起動するため、unit の層（`tests/unit/`）には置かない。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import unittest

from ruamel.yaml import YAML

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import ci_changes  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY_DIR = ROOT / ".spec/glossary"
TECH_001_PATH = ROOT / ".spec/technical/TECH-001.md"
DOC_CONFIG_PATH = ROOT / ".spec/extensions/bitz-doc.yaml"
STYLE_GUIDE_PATH = ROOT / "docs/表記規則.md"
OLD_GLOSSARY_PATH = ROOT / "docs/用語集.md"
AGENTS_PATH = ROOT / "AGENTS.md"
CHILD_TIMEOUT = 120

# 所定 10 ドメインファイルの仕様: (ファイル名, order, domain, TERM 接頭辞, 語数)
EXPECTED_DOMAIN_FILES: tuple[tuple[str, str, str, str, int], ...] = (
    ("01-product.yaml", "1", "製品と構成", "PROD", 9),
    ("02-workspace.yaml", "2", "ワークスペースと設定", "WS", 27),
    ("03-spec-model.yaml", "3", "仕様文書モデル", "SPEC", 26),
    ("04-ears-ai.yaml", "4", "EARS-AI", "EARS", 18),
    ("05-relations.yaml", "5", "関係とトレース", "REL", 30),
    ("06-context.yaml", "6", "コンテキスト", "CTX", 20),
    ("07-operations.yaml", "7", "検査・検証・環境診断", "OPS", 24),
    ("08-results.yaml", "8", "結果と診断", "RES", 24),
    ("09-conformance.yaml", "9", "適合性と品質ゲート", "CONF", 18),
    ("10-flow.yaml", "10", "開発フロー", "FLOW", 10),
)

# REQ-018 の移管対象 206 語（旧「日本語名」列と完全一致）
EXPECTED_TERMS_JA = frozenset(
    {
        "Bitz AI-SDD",
        "Core",
        "`bitz`コマンド",
        "公開操作",
        "アダプター",
        "スキル",
        "プラグイン",
        "対応機能",
        "プロファイル",
        "ワークスペース",
        "単一ワークスペース",
        "複合ワークスペース",
        "ルートワークスペース",
        "複合ワークスペースのルート",
        "除外した範囲",
        "入れ子の複合ワークスペース",
        "メンバー",
        "カタログ",
        "作業ワークスペース",
        "起点ワークスペース",
        "所有ワークスペース",
        "到達ワークスペース",
        "ワークスペースのルート",
        "リポジトリのルート",
        "ローカルID",
        "修飾ID",
        "非修飾ID",
        "正規ID",
        "所有境界",
        "字句のパス",
        "基準のルート",
        "単独操作",
        "全体操作",
        "全体事前検査",
        "設定ファイル",
        "実効設定",
        "仕様文書",
        "文書種別",
        "要求（REQ）",
        "技術仕様（TECH）",
        "決定記録（ADR）",
        "タスク（TASK）",
        "文書ID",
        "規範文ID",
        "フロントマター",
        "本文",
        "文書の状態",
        "状態遷移",
        "適用可能性",
        "置換",
        "置換済み",
        "後継",
        "拡張フィールド",
        "実装対応",
        "テスト対応",
        "変更許可パス",
        "承認済み要求の保護",
        "途中のコミット",
        "意味フィールド",
        "基準版",
        "現在版",
        "ID解決",
        "EARS-AI",
        "規範文",
        "実行主体",
        "発動条件",
        "規範強度",
        "理由",
        "処理種別",
        "拡張タグ",
        "Coreタグ",
        "オペランド",
        "意味中間表現",
        "候補抽出",
        "走査器",
        "字句解析器",
        "構文解析器",
        "直列化器",
        "適合レベル",
        "正本言語",
        "関係",
        "関係型",
        "強い関係",
        "弱い関係",
        "参照元",
        "参照先",
        "エッジ",
        "型制約",
        "禁止された循環",
        "起点",
        "閉包",
        "上方向",
        "下方向",
        "下方向の出発点",
        "強い関係の閉包",
        "距離",
        "対象展開",
        "起点文書",
        "コンテキスト文書",
        "対象規範文",
        "隣接規範文",
        "具体化文書",
        "決定論的探索",
        "役割",
        "最小トレース",
        "カバレッジ",
        "対応済み、未対応",
        "テスト済み、未テスト",
        "カバレッジの不足",
        "軽量な索引",
        "コンテキスト",
        "コンテキスト一式",
        "完全解決",
        "目的",
        "詳細度",
        "提示形式",
        "展開指定",
        "制約台帳",
        "コンテキストのハッシュ値（略: ハッシュ値）",
        "ハッシュ値の材料",
        "正規JSON",
        "コンテキスト解決器",
        "古くなったコンテキスト一式",
        "取得後の仕様変更の検出",
        "作業境界",
        "提示内容のハッシュ値",
        "規範文の参照",
        "展開可能",
        "未信頼テキスト",
        "通過状態",
        "検査",
        "明示対象",
        "変更範囲の検査",
        "直接の逆参照",
        "全体検査",
        "変更集合",
        "完全検査",
        "影響候補",
        "TASK境界",
        "検証",
        "引数なしの検証",
        "検証対象",
        "検証証跡",
        "検証済み",
        "テスト割当て",
        "テストコマンド",
        "引数列テンプレート",
        "作業ディレクトリ",
        "実効タイムアウト",
        "終了種別",
        "環境診断",
        "検査項目",
        "縮退",
        "Git不在",
        "結果",
        "状態（結果の）",
        "非成功",
        "最悪値の集約",
        "終了コード",
        "引数不正",
        "全体結果",
        "単独結果",
        "診断",
        "診断コード",
        "予約済みコード",
        "重大度",
        "結果への効果",
        "発生元",
        "要約（診断の）",
        "推奨対処",
        "条件ID",
        "診断レジストリ",
        "継続単位",
        "継続判定の単位",
        "主診断",
        "依存遮断",
        "レポート",
        "要約行",
        "適合fixture",
        "matrix",
        "適合試験",
        "単体試験",
        "診断の網羅表",
        "監査",
        "harness",
        "準備手順",
        "準備の処理",
        "正規化器",
        "golden",
        "認定",
        "Gate A、Gate B、Gate C",
        "Step",
        "性能fixture",
        "比較タスク",
        "corpus",
        "target vector",
        "SDDフロー",
        "簡易フロー",
        "完全フロー",
        "スパイク",
        "純粋核",
        "外殻",
        "試験の層",
        "分岐カバレッジ",
        "構造メモ",
        "取止め",
    }
)

# REQ-018 の一意な禁止語 85 語（`統合検証` を含み、文脈依存 12 語を除く）
EXPECTED_FORBID_WORDS = frozenset(
    {
        "CLI引数不正",
        "Capability",
        "Core層",
        "Core操作",
        "Diagnostic台帳",
        "Full Flow",
        "Git root",
        "Git基準版",
        "Git差分保護",
        "Lexer",
        "Parser",
        "Scanner",
        "Serializer",
        "Shell層",
        "Small Flow",
        "base commit",
        "binding",
        "check item",
        "doctor check",
        "federation",
        "invocation error",
        "normalizer",
        "owner member",
        "stale検出",
        "strong依存",
        "test対応",
        "workspace単独操作",
        "workspace単独結果",
        "ケイパビリティ",
        "コンテキストダイジェスト",
        "コンテキストバンドル",
        "コーパス",
        "ゴールデン",
        "ダイジェスト",
        "ハーネス",
        "バンドル",
        "パーサー",
        "フィクスチャ",
        "マトリクス",
        "モノレポ連合",
        "依存距離",
        "依存閉包",
        "修飾なしのID",
        "修飾形式",
        "候補Scanner",
        "全体実行",
        "全体診断",
        "共通target展開",
        "共通事前検査",
        "共通結果",
        "到達距離",
        "単独構成",
        "句単位coverage",
        "合否matrix",
        "完全Context",
        "対比較task",
        "対象statement",
        "対象workspace",
        "対象句",
        "対象義務",
        "引数なしcheck",
        "強い依存",
        "強い依存閉包",
        "性能フィクスチャ",
        "明示report",
        "期待マトリクス",
        "正解値",
        "比較task",
        "派生遮断",
        "目的別Bundle",
        "結果外形",
        "統合検証",
        "要求レベル",
        "規範行",
        "診断台帳",
        "診断書",
        "起点所有文書",
        "軽量索引",
        "通過status",
        "適用区分",
        "選択workspace",
        "選択ワークスペース",
        "開発flow",
        "関係の型",
        "鮮度切れ",
    }
)

# 文脈依存の除外語群 12 語（`forbid` ではなく該当用語の `notes` に保持する）
EXCLUDED_CONTEXT_WORDS: dict[str, str] = {
    "コア": "Core",
    "連合": "複合ワークスペース",
    "無視": "除外した範囲",
    "ignore": "除外した範囲",
    "句": "規範文",
    "IR": "意味中間表現",
    "Digest": "コンテキストのハッシュ値（略: ハッシュ値）",
    "陳腐化": "古くなったコンテキスト一式",
    "バインディング": "テスト割当て",
    "部分検証": "監査",
    "ゲート": "Gate A、Gate B、Gate C",
    "取り止め": "取止め",
}

# REQ-018 AC-01 で 0 件を求める用語集系 6 診断（GLOSSARY-FORBID-TERM を除く）
FORBIDDEN_GLOSSARY_DIAG_CODES = frozenset(
    {
        "GLOSSARY-SCHEMA",
        "GLOSSARY-ID-DUPLICATE",
        "GLOSSARY-DEFINED-BY-MISSING",
        "GLOSSARY-DEFINED-BY-SUPERSEDED",
        "GLOSSARY-RELATED-MISSING",
        "GLOSSARY-FILE-UNKNOWN",
    }
)

# REQ-015 / REQ-018 共存対象の手書き資産（残存 3 項目。構成 5 で旧 3 項目は物理削除済み）
HANDWRITTEN_DIRS = (
    "docs/01.検討資料",
    "docs/04.提案資料",
)
HANDWRITTEN_FILES = ("docs/表記規則.md",)
REMOVED_LEGACY_PATHS = (
    "docs/02.設計書",
    "docs/03.詳細設計",
    "docs/用語集.md",
)


# ---------------------------------------------------------------------------
# 純粋なデータ検査ヘルパー（I/O や子プロセス起動を行わない）
# ---------------------------------------------------------------------------


def validate_glossary_payloads(parsed_files: dict[str, Any]) -> list[str]:
    """10 ドメインファイルのパース済みデータから AC-01 違反一覧を返す。"""
    errors: list[str] = []
    expected_names = [spec[0] for spec in EXPECTED_DOMAIN_FILES]
    actual_names = sorted(parsed_files)
    if actual_names != expected_names:
        errors.append(f"ファイル集合が一致しません: actual={actual_names}, expected={expected_names}")
        return errors

    seen_ids: set[str] = set()
    seen_jas: set[str] = set()
    all_forbids: set[str] = set()
    terms_by_ja: dict[str, dict[str, Any]] = {}

    for filename, exp_order, exp_domain, exp_prefix, exp_count in EXPECTED_DOMAIN_FILES:
        doc = parsed_files[filename]
        if not isinstance(doc, dict):
            errors.append(f"{filename}: トップレベルがマッピングではありません")
            continue
        if doc.get("schemaVersion") != "1.0":
            errors.append(f"{filename}: schemaVersion={doc.get('schemaVersion')!r}")
        if doc.get("order") != exp_order:
            errors.append(f"{filename}: order={doc.get('order')!r} (expected {exp_order!r})")
        if doc.get("domain") != exp_domain:
            errors.append(f"{filename}: domain={doc.get('domain')!r} (expected {exp_domain!r})")
        terms = doc.get("terms")
        if not isinstance(terms, list) or len(terms) != exp_count:
            actual_len = len(terms) if isinstance(terms, list) else None
            errors.append(f"{filename}: terms 件数={actual_len} (expected {exp_count})")
            continue

        id_pattern = re.compile(rf"^TERM-{re.escape(exp_prefix)}-[0-9]{{3,}}$")
        for term in terms:
            if not isinstance(term, dict):
                errors.append(f"{filename}: term がマッピングではありません")
                continue
            tid = term.get("id")
            ja = term.get("ja")
            if not isinstance(tid, str) or not id_pattern.match(tid):
                errors.append(f"{filename}: 不正な id={tid!r}")
            elif tid in seen_ids:
                errors.append(f"{filename}: 重複した id={tid!r}")
            else:
                seen_ids.add(tid)

            if not isinstance(ja, str) or not ja.strip():
                errors.append(f"{filename}: 不正な ja={ja!r}")
            elif ja in seen_jas:
                errors.append(f"{filename}: 重複した ja={ja!r}")
            else:
                seen_jas.add(ja)
                terms_by_ja[ja] = term

            defined_by = term.get("definedBy")
            notes = term.get("notes")
            if defined_by is None or defined_by == []:
                if not isinstance(notes, str) or "定義元（未移管）:" not in notes:
                    errors.append(f"{filename}/{tid}: notes に未移管定義元が保持されていません")
            else:
                if (
                    not isinstance(defined_by, list)
                    or not defined_by
                    or not all(isinstance(item, str) and item.strip() for item in defined_by)
                ):
                    errors.append(
                        f"{filename}/{tid}: definedBy が空でない文字列の配列ではありません: {defined_by!r}"
                    )
                if not isinstance(notes, str) or "定義元" not in notes:
                    errors.append(f"{filename}/{tid}: notes に定義元情報が保持されていません")

            forbid = term.get("forbid", [])
            if forbid is not None:
                if not isinstance(forbid, list):
                    errors.append(f"{filename}/{tid}: forbid が配列ではありません")
                else:
                    for word in forbid:
                        if word in EXCLUDED_CONTEXT_WORDS:
                            errors.append(f"{filename}/{tid}: 文脈依存除外語 {word!r} が forbid に混入しています")
                        all_forbids.add(word)

    if len(seen_ids) != 206:
        errors.append(f"総用語数が 206 ではありません: {len(seen_ids)}")
    if seen_jas != EXPECTED_TERMS_JA:
        missing = sorted(EXPECTED_TERMS_JA - seen_jas)
        extra = sorted(seen_jas - EXPECTED_TERMS_JA)
        errors.append(f"ja 集合が一致しません: missing={missing}, extra={extra}")
    if all_forbids != EXPECTED_FORBID_WORDS:
        missing = sorted(EXPECTED_FORBID_WORDS - all_forbids)
        extra = sorted(all_forbids - EXPECTED_FORBID_WORDS)
        errors.append(f"forbid 集合（期待 85 語）が一致しません: missing={missing}, extra={extra}")

    for word, target_ja in EXCLUDED_CONTEXT_WORDS.items():
        term = terms_by_ja.get(target_ja)
        if term is None:
            errors.append(f"除外語 {word!r} の該当用語 {target_ja!r} が見つかりません")
            continue
        notes = str(term.get("notes", ""))
        if word not in notes:
            errors.append(f"除外語 {word!r} が {target_ja!r} の notes に保持されていません")

    return errors


def validate_tech_001_text(text: str) -> list[str]:
    """TECH-001.md の主要 5 節と補助小表 4 節の存在を検査する。"""
    errors: list[str] = []
    required_headings = (
        "## 1. 補助対照表",
        "### 1.1 関係型の意味",
        "### 1.2 役割の値と説明語",
        "### 1.3 結果の状態の値と説明語",
        "### 1.4 簡易フローと完全フローの工程名",
        "## 2. 多義語の書き分け",
        "## 3. 訳語の決定",
        "## 4. 改訂履歴",
        "## 5. 識別子の改名",
    )
    for heading in required_headings:
        if heading not in text:
            errors.append(f"TECH-001.md に見出し {heading!r} がありません")
    return errors


def validate_style_guide_text(text: str) -> list[str]:
    """docs/表記規則.md の冒頭・§2 の 3/5/6・§3.3・§10 保持・§11 追加を検査する。"""
    errors: list[str] = []
    if "[用語集](用語集.md)" in text:
        errors.append("冒頭に旧相対リンク [用語集](用語集.md) が残っています")
    for token in (
        ".spec/glossary/*.yaml",
        "docs/glossary.md",
        "[TECH-001](../.spec/technical/TECH-001.md)",
        "`definedBy`",
        "`forbid`",
        ".spec/notes/",
        "## 10. 決定記録",
        "## 11. 用語集の使い方",
    ):
        if token not in text:
            errors.append(f"docs/表記規則.md に必須要素 {token!r} がありません")
    for stale_ref in (
        "用語集の「定義元」の列",
        "用語集の「備考」の列で「使わない:」",
        "用語集 §14.2",
        "用語集 §15の改訂履歴",
        "用語集 §13で英語のまま",
    ):
        if stale_ref in text:
            errors.append(f"docs/表記規則.md に旧用語集参照 {stale_ref!r} が残っています")
    # §10 決定記録の歴史記述が保持されていることを確認
    if "| 2026-09-27 | 説明文は日本語で書き" not in text:
        errors.append("docs/表記規則.md §10 の歴史記述（2026-09-27）が失われています")
    if "ほかの訳語は用語集 §13のとおり決定した" not in text:
        errors.append("docs/表記規則.md §10 の歴史記述（用語集 §13 の原文）が改変されています")
    return errors


def validate_agents_and_old_glossary_text(
    agents_text: str,
    *,
    old_glossary_exists: bool = False,
) -> list[str]:
    """AGENTS.md の参照切替と旧 docs/用語集.md の物理削除（不在）を検査する。"""
    errors: list[str] = []
    if "`docs/用語集.md`（用語の意味と日本語名の正本）" in agents_text:
        errors.append("AGENTS.md に旧正本表現が残っています")
    if "用語は`docs/用語集.md`に従う" in agents_text:
        errors.append("AGENTS.md の文書の作法に旧参照が残っています")
    for token in (".spec/glossary/*.yaml", "docs/glossary.md", ".spec/technical/TECH-001.md"):
        if token not in agents_text:
            errors.append(f"AGENTS.md に移管先参照 {token!r} がありません")

    if old_glossary_exists:
        errors.append("構成 5 で物理削除済みの旧 docs/用語集.md が残存しています")
    return errors


def validate_generated_glossary_markdown(markdown_text: str) -> list[str]:
    """doc build で生成された docs/glossary.md が 10 ドメイン見出しと全 206 語を含むことを検査する。"""
    errors: list[str] = []
    for _, _, domain, _, _ in EXPECTED_DOMAIN_FILES:
        heading = f"## {domain}"
        if heading not in markdown_text:
            errors.append(f"docs/glossary.md にドメイン見出し {heading!r} がありません")
    for ja in sorted(EXPECTED_TERMS_JA):
        if f"| {ja} |" not in markdown_text:
            errors.append(f"docs/glossary.md の表に用語 {ja!r} が見当たりません")
    return errors


# ---------------------------------------------------------------------------
# 外殻ヘルパー（プロセス起動・隔離コピー・SHA-256 採取）
# ---------------------------------------------------------------------------


def _resolve_core_env() -> tuple[str, list[str]]:
    """グローバル導入に依存せずリポジトリ内の Core 実行体を解決する。"""
    core_bin = ROOT / "plugins/bitz-core/.venv/bin/bitz"
    if core_bin.is_file() and not any(ch.isspace() for ch in str(core_bin)):
        return str(core_bin), []
    if any(ch.isspace() for ch in sys.executable):
        raise AssertionError(
            f"sys.executable に空白が含まれるため BITZ_SDD_CORE を組めません: {sys.executable!r}"
        )
    extra_pythonpath: list[str] = []
    if importlib.util.find_spec("bitz") is None:
        extra_pythonpath.append(str(ROOT / "plugins/bitz-core/src"))
    return f"{sys.executable} -m bitz.cli", extra_pythonpath


def _run_bitz(args: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    """グローバル導入に依存せずリポジトリ内の `bitz` を実行する。"""
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    core_bin = ROOT / "plugins/bitz-core/.venv/bin/bitz"
    if core_bin.is_file():
        command = [str(core_bin), *args]
    else:
        command = [sys.executable, "-m", "bitz.cli", *args]
        if importlib.util.find_spec("bitz") is None:
            existing = env.get("PYTHONPATH")
            paths = [str(ROOT / "plugins/bitz-core/src"), *([existing] if existing else [])]
            env["PYTHONPATH"] = os.pathsep.join(paths)
    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=CHILD_TIMEOUT,
        check=False,
    )


def _run_bitz_sdd(args: list[str], *, cwd: Path) -> subprocess.CompletedProcess[str]:
    """グローバル導入に依存せずリポジトリ内の `bitz-sdd` を実行する。"""
    core_cmd, extra_pythonpath = _resolve_core_env()
    env = dict(os.environ)
    env.pop("VIRTUAL_ENV", None)
    env["BITZ_SDD_CORE"] = core_cmd
    env["PYTHONDONTWRITEBYTECODE"] = "1"

    sdd_bin = ROOT / "plugins/bitz-sdd/.venv/bin/bitz-sdd"
    if sdd_bin.is_file():
        command = [str(sdd_bin), *args]
    elif (
        importlib.util.find_spec("ruamel.yaml") is not None
        and importlib.util.find_spec("jsonschema") is not None
    ):
        command = [sys.executable, "-m", "bitz_sdd", *args]
        extra_pythonpath.insert(0, str(ROOT / "plugins/bitz-sdd/src"))
    else:
        uv_bin = shutil.which("uv")
        if uv_bin is None:
            raise AssertionError("`plugins/bitz-sdd/.venv/bin/bitz-sdd` も `uv` も見つかりません")
        command = [uv_bin, "run", "--project", str(ROOT / "plugins/bitz-sdd"), "bitz-sdd", *args]

    if extra_pythonpath:
        existing = env.get("PYTHONPATH")
        paths = [*extra_pythonpath, *([existing] if existing else [])]
        env["PYTHONPATH"] = os.pathsep.join(paths)

    return subprocess.run(
        command,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=CHILD_TIMEOUT,
        check=False,
    )


def _copy_isolated_workspace(destination: Path) -> Path:
    """`.git/`・ルートおよび各プラグイン配下の `.venv/`・`.worktrees/` を除外して作業ツリーを複製する。"""
    root_resolved = ROOT.resolve()

    def ignore_entries(dirpath: str, names: list[str]) -> set[str]:
        rel = Path(dirpath).resolve().relative_to(root_resolved)
        ignored: set[str] = set()
        if rel == Path("."):
            for entry in (".git", ".venv", ".worktrees"):
                if entry in names:
                    ignored.add(entry)
        elif len(rel.parts) == 2 and rel.parts[0] == "plugins" and ".venv" in names:
            ignored.add(".venv")
        return ignored

    shutil.copytree(ROOT, destination, symlinks=True, ignore=ignore_entries)
    return destination


def _snapshot_handwritten_assets(workspace: Path) -> dict[str, str]:
    """共存対象の手書き資産（残存 3 項目）の全通常ファイルの POSIX 相対パスと SHA-256 を採取する。"""
    snapshot: dict[str, str] = {}
    for rel_dir in HANDWRITTEN_DIRS:
        dir_path = workspace / rel_dir
        if not dir_path.is_dir():
            raise AssertionError(f"共存対象ディレクトリが存在しません: {rel_dir}")
        found = 0
        for file_path in sorted(dir_path.rglob("*")):
            if file_path.is_file() and not file_path.is_symlink():
                rel = file_path.relative_to(workspace).as_posix()
                snapshot[rel] = hashlib.sha256(file_path.read_bytes()).hexdigest()
                found += 1
        if found == 0:
            raise AssertionError(f"共存対象ディレクトリに通常ファイルがありません: {rel_dir}")
    for rel_file in HANDWRITTEN_FILES:
        file_path = workspace / rel_file
        if not (file_path.is_file() and not file_path.is_symlink()):
            raise AssertionError(f"共存対象ファイルが存在しません: {rel_file}")
        snapshot[rel_file] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return snapshot


class SelfGlossarySpecTests(unittest.TestCase):
    """REQ-018 AC-01〜AC-05: 用語集正本移管・禁止語検出・TECH-001/表記規則統合・安全生成・参照切替。"""

    def test_ac01_glossary_ten_files_206_terms_forbid_and_lint(self) -> None:
        """AC-01: 10 ファイル・206 語・禁止語 85 語・除外 12 語・未移管定義元と `bitz-sdd lint` 通過。"""
        self.assertTrue(GLOSSARY_DIR.is_dir() and not GLOSSARY_DIR.is_symlink())
        yaml = YAML(typ="safe", pure=True)
        parsed_files: dict[str, Any] = {}
        for entry in sorted(GLOSSARY_DIR.iterdir(), key=lambda p: p.name):
            self.assertTrue(
                entry.is_file() and not entry.is_symlink(),
                f".spec/glossary/ 直下に通常ファイル以外があります: {entry.name}",
            )
            parsed_files[entry.name] = yaml.load(entry.read_text(encoding="utf-8"))

        self.assertEqual(validate_glossary_payloads(parsed_files), [])

        completed = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            completed.returncode,
            0,
            f"bitz-sdd lint failed ({completed.returncode})\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload.get("operation"), "lint")
        self.assertIn(payload.get("status"), ("passed", "passed_with_warnings"))

        diagnostics = payload.get("diagnostics", [])
        ext_core_diags = [d for d in diagnostics if str(d.get("code", "")).startswith("EXT-CORE-")]
        bad_glossary_diags = [
            d for d in diagnostics if str(d.get("code", "")) in FORBIDDEN_GLOSSARY_DIAG_CODES
        ]
        self.assertEqual(ext_core_diags, [], f"EXT-CORE-* 診断が出ています: {ext_core_diags}")
        self.assertEqual(
            bad_glossary_diags,
            [],
            f"用語集系エラー・警告が出ています: {bad_glossary_diags}",
        )

    def test_ac02_forbid_term_detected_on_isolated_spec_document(self) -> None:
        """AC-02: 隔離コピー上の現行仕様文書へ一意な禁止語 1 語を挿入すると `GLOSSARY-FORBID-TERM` を返す。"""
        with tempfile.TemporaryDirectory(prefix="bitz-glossary-forbid-") as temporary:
            isolated = _copy_isolated_workspace(Path(temporary) / "repo")
            target_rel = ".spec/requirements/REQ-018.md"
            target_path = isolated / target_rel
            original = target_path.read_text(encoding="utf-8")
            inserted_line_no = len(original.splitlines()) + 1
            target_path.write_text(
                original.rstrip("\n") + "\n- 検証用禁止語挿入テスト: 単独構成\n",
                encoding="utf-8",
            )

            completed = _run_bitz_sdd(["lint", "--format", "json"], cwd=isolated)
            self.assertEqual(
                completed.returncode,
                0,
                f"bitz-sdd lint failed ({completed.returncode})\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}",
            )
            payload = json.loads(completed.stdout)
            self.assertEqual(payload.get("status"), "passed_with_warnings")
            hits = [
                d
                for d in payload.get("diagnostics", [])
                if d.get("code") == "GLOSSARY-FORBID-TERM"
                and d.get("path") == target_rel
                and d.get("line") == inserted_line_no
            ]
            self.assertEqual(
                len(hits),
                1,
                f"挿入行 ({target_rel}:{inserted_line_no}) の GLOSSARY-FORBID-TERM が検出されません: "
                f"{payload.get('diagnostics', [])}",
            )
            self.assertEqual(hits[0].get("severity"), "warning")

    def test_ac03_tech_001_style_guide_doc_config_and_check_lint_clean(self) -> None:
        """AC-03: `TECH-001`・`表記規則.md` §11・`bitz-doc.yaml` 整合と `check --full` / `lint` 通過。"""
        self.assertTrue(TECH_001_PATH.is_file() and not TECH_001_PATH.is_symlink())
        self.assertEqual(validate_tech_001_text(TECH_001_PATH.read_text(encoding="utf-8")), [])

        index_res = _run_bitz(["index", "--format", "json"], cwd=ROOT)
        self.assertEqual(index_res.returncode, 0, index_res.stderr)
        index_payload = json.loads(index_res.stdout)
        tech_docs = [d for d in index_payload.get("documents", []) if d.get("id") == "TECH-001"]
        self.assertEqual(len(tech_docs), 1, "bitz index に TECH-001 がありません")
        self.assertEqual(tech_docs[0].get("statements"), [], "TECH-001 は規範文 0 件である必要があります")

        style_text = STYLE_GUIDE_PATH.read_text(encoding="utf-8")
        self.assertIn("## 11. 用語集の使い方", style_text)

        config = YAML(typ="safe", pure=True).load(DOC_CONFIG_PATH.read_text(encoding="utf-8"))
        chapters_by_id = {c["id"]: c for c in config.get("chapters", [])}
        self.assertIn("sdd-extension", chapters_by_id)
        self.assertIn("REQ-018", chapters_by_id["sdd-extension"].get("docs", []))
        self.assertIn("glossary-conventions", chapters_by_id)
        self.assertIn("TECH-001", chapters_by_id["glossary-conventions"].get("docs", []))

        check_res = _run_bitz(["check", "--full", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            check_res.returncode,
            0,
            f"bitz check --full failed ({check_res.returncode})\nstdout:\n{check_res.stdout}\nstderr:\n{check_res.stderr}",
        )
        check_payload = json.loads(check_res.stdout)
        self.assertIn(check_payload.get("status"), ("passed", "passed_with_warnings"))
        check_errors = [d for d in check_payload.get("diagnostics", []) if d.get("severity") == "error"]
        self.assertEqual(check_errors, [], f"bitz check --full に error があります: {check_errors}")

        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            lint_res.returncode,
            0,
            f"bitz-sdd lint failed ({lint_res.returncode})\nstdout:\n{lint_res.stdout}\nstderr:\n{lint_res.stderr}",
        )
        lint_payload = json.loads(lint_res.stdout)
        lint_diags = lint_payload.get("diagnostics", [])
        lint_errors = [d for d in lint_diags if d.get("severity") == "error"]
        unclassified = [d for d in lint_diags if d.get("code") == "DOC-CONFIG-UNCLASSIFIED"]
        self.assertEqual(lint_errors, [], f"bitz-sdd lint に error があります: {lint_errors}")
        self.assertEqual(unclassified, [], f"DOC-CONFIG-UNCLASSIFIED が残っています: {unclassified}")

    def test_ac04_isolated_doc_build_generates_glossary_and_preserves_handwritten_assets(self) -> None:
        """AC-04: 隔離コピーで `doc build` → `--check` が通り、`docs/glossary.md` 等生成・手書き 3 項目無変更・旧 3 項目不在。"""
        for rel in REMOVED_LEGACY_PATHS:
            target = ROOT / rel
            self.assertFalse(
                target.exists() or target.is_symlink(),
                f"構成 5 で物理削除済みの旧手書き資産が残存しています: {rel}",
            )

        root_glossary_existed = (ROOT / "docs/glossary.md").exists()
        root_manifest_before = (
            hashlib.sha256((ROOT / "docs/.bitz-doc-manifest.json").read_bytes()).hexdigest()
            if (ROOT / "docs/.bitz-doc-manifest.json").is_file()
            else None
        )

        with tempfile.TemporaryDirectory(prefix="bitz-glossary-build-") as temporary:
            isolated = _copy_isolated_workspace(Path(temporary) / "repo")
            self.assertFalse((isolated / ".git").exists())
            self.assertFalse((isolated / ".venv").exists())
            self.assertFalse((isolated / ".worktrees").exists())
            self.assertFalse((isolated / "plugins/bitz-core/.venv").exists())
            self.assertFalse((isolated / "plugins/bitz-sdd/.venv").exists())

            before_snapshot = _snapshot_handwritten_assets(isolated)

            build_res = _run_bitz_sdd(["doc", "build", "--format", "json"], cwd=isolated)
            self.assertEqual(
                build_res.returncode,
                0,
                f"doc build failed ({build_res.returncode})\nstdout:\n{build_res.stdout}\nstderr:\n{build_res.stderr}",
            )
            build_payload = json.loads(build_res.stdout)
            self.assertIn(build_payload.get("status"), ("passed", "passed_with_warnings"))
            self.assertFalse(build_payload.get("checkOnly"))
            self.assertEqual(build_payload.get("outputDir"), "docs")

            check_res = _run_bitz_sdd(["doc", "build", "--check", "--format", "json"], cwd=isolated)
            self.assertEqual(
                check_res.returncode,
                0,
                f"doc build --check failed ({check_res.returncode})\nstdout:\n{check_res.stdout}\nstderr:\n{check_res.stderr}",
            )
            check_payload = json.loads(check_res.stdout)
            self.assertIn(check_payload.get("status"), ("passed", "passed_with_warnings"))
            self.assertTrue(check_payload.get("checkOnly"))
            self.assertEqual(check_payload.get("written"), [])
            self.assertEqual(check_payload.get("deleted"), [])

            manifest_path = isolated / "docs/.bitz-doc-manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest_files = set(manifest.get("files", []))
            for required_rel in (
                "glossary.md",
                "specs/TECH-001.md",
                "book/glossary-conventions.md",
            ):
                self.assertIn(required_rel, manifest_files)
                self.assertTrue((isolated / "docs" / required_rel).is_file())

            self.assertNotIn("book/unclassified.md", manifest_files)
            self.assertFalse((isolated / "docs/book/unclassified.md").exists())

            glossary_md = (isolated / "docs/glossary.md").read_text(encoding="utf-8")
            self.assertEqual(validate_generated_glossary_markdown(glossary_md), [])

            handwritten_docs_prefixes = tuple(
                f"{Path(item).relative_to('docs').as_posix()}/" for item in HANDWRITTEN_DIRS
            )
            handwritten_docs_files = frozenset(
                Path(item).relative_to("docs").as_posix() for item in HANDWRITTEN_FILES
            )
            for rel in sorted(manifest_files):
                self.assertNotIn(rel, handwritten_docs_files)
                self.assertFalse(rel.startswith(handwritten_docs_prefixes))
                self.assertTrue(ci_changes.is_doc_build_managed_path(f"docs/{rel}"))

            after_snapshot = _snapshot_handwritten_assets(isolated)
            self.assertEqual(after_snapshot, before_snapshot)

        # リポジトリ本体の docs/ へ書き込んでいないことを確認
        self.assertEqual((ROOT / "docs/glossary.md").exists(), root_glossary_existed)
        root_manifest_after = (
            hashlib.sha256((ROOT / "docs/.bitz-doc-manifest.json").read_bytes()).hexdigest()
            if (ROOT / "docs/.bitz-doc-manifest.json").is_file()
            else None
        )
        self.assertEqual(root_manifest_after, root_manifest_before)

    def test_ac05_references_migrated_and_link_broken_zero(self) -> None:
        """AC-05: `AGENTS.md`・`表記規則.md`・旧 `docs/用語集.md` 不在と `LINK-BROKEN` 0 件。"""
        old_glossary_exists = OLD_GLOSSARY_PATH.exists() or OLD_GLOSSARY_PATH.is_symlink()
        self.assertFalse(
            old_glossary_exists,
            f"構成 5 で物理削除済みの旧 {OLD_GLOSSARY_PATH.relative_to(ROOT)} が残存しています",
        )
        self.assertEqual(validate_style_guide_text(STYLE_GUIDE_PATH.read_text(encoding="utf-8")), [])
        self.assertEqual(
            validate_agents_and_old_glossary_text(
                AGENTS_PATH.read_text(encoding="utf-8"),
                old_glossary_exists=old_glossary_exists,
            ),
            [],
        )

        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(lint_res.returncode, 0, lint_res.stderr)
        lint_payload = json.loads(lint_res.stdout)
        broken_links = [
            d for d in lint_payload.get("diagnostics", []) if d.get("code") == "LINK-BROKEN"
        ]
        self.assertEqual(broken_links, [], f"LINK-BROKEN 診断があります: {broken_links}")


if __name__ == "__main__":
    unittest.main()
