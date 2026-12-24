"""リポジトリ自身の設計書・詳細設計 26 原文書の 27 ベースライン TECH 移管・
5 章収録・用語集 193 語 definedBy 昇格・隔離 doc build 検証試験（REQ-019 AC-01〜AC-05）。

構造メモ（ADR-108）に従い、フロントマター・本文突合・相対 Markdown リンク解決・
bitz-doc.yaml 章構成・用語集 definedBy 昇格・GLOSSARY-FORBID-TERM 診断照合を
純粋なデータ検査関数として分離し、子プロセス起動（`bitz` / `bitz-sdd`）と
隔離コピー作成を外殻の試験メソッド側へ置く。

子のプロセスを起動するため、unit の層（`tests/unit/`）には置かない。
"""

from __future__ import annotations

import bisect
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
from urllib.parse import unquote

from ruamel.yaml import YAML

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import ci_changes  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TECH_DIR = ROOT / ".spec/technical"
GLOSSARY_DIR = ROOT / ".spec/glossary"
DOC_CONFIG_PATH = ROOT / ".spec/extensions/bitz-doc.yaml"
CHILD_TIMEOUT = 120

# 移管対象 26 原文書（1対1 の 25 文書 + 2 分割の 04_適合fixture仕様.md）
ONE_TO_ONE_SPECS: tuple[tuple[str, str], ...] = (
    ("TECH-002", "docs/02.設計書/01_システム構成.md"),
    ("TECH-003", "docs/02.設計書/02_品質属性と安全境界.md"),
    ("TECH-004", "docs/02.設計書/03_SDDフロー.md"),
    ("TECH-005", "docs/02.設計書/04_運用手順.md"),
    ("TECH-006", "docs/02.設計書/05_ユースケース.md"),
    ("TECH-007", "docs/03.詳細設計/00_共通契約/01_結果・診断・終了コード.md"),
    ("TECH-008", "docs/03.詳細設計/00_共通契約/02_安全な入出力・互換性.md"),
    ("TECH-009", "docs/03.詳細設計/00_共通契約/03_コンテキストのハッシュ値の正規化仕様.md"),
    ("TECH-012", "docs/03.詳細設計/00_共通契約/05_診断レジストリ.md"),
    ("TECH-013", "docs/03.詳細設計/00_共通契約/06_Core実行環境・CLI基盤契約.md"),
    ("TECH-014", "docs/03.詳細設計/01_EARS-AI/01_EARS-AI言語・意味中間表現仕様.md"),
    ("TECH-015", "docs/03.詳細設計/01_EARS-AI/02_EARS-AI適合性・移行仕様.md"),
    ("TECH-016", "docs/03.詳細設計/01_EARS-AI/03_EARS-AI例・アンチパターン.md"),
    ("TECH-017", "docs/03.詳細設計/02_仕様文書モデル/01_ワークスペース・設定仕様.md"),
    ("TECH-018", "docs/03.詳細設計/02_仕様文書モデル/02_文書・フロントマター・状態仕様.md"),
    ("TECH-019", "docs/03.詳細設計/02_仕様文書モデル/03_文書種別・本文テンプレート.md"),
    ("TECH-020", "docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md"),
    ("TECH-021", "docs/03.詳細設計/02_仕様文書モデル/05_複合ワークスペース仕様.md"),
    ("TECH-022", "docs/03.詳細設計/03_操作仕様/01_context.md"),
    ("TECH-023", "docs/03.詳細設計/03_操作仕様/02_check.md"),
    ("TECH-024", "docs/03.詳細設計/03_操作仕様/03_verify.md"),
    ("TECH-025", "docs/03.詳細設計/03_操作仕様/04_doctor.md"),
    ("TECH-026", "docs/03.詳細設計/03_操作仕様/05_書込み操作.md"),
    ("TECH-027", "docs/03.詳細設計/03_操作仕様/06_verifyの補助操作.md"),
    ("TECH-028", "docs/03.詳細設計/03_操作仕様/07_index.md"),
)

SPLIT_SOURCE_PATH = "docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md"
SPLIT_TECH_IDS: tuple[str, str] = ("TECH-010", "TECH-011")

ALL_BASELINE_TECH_IDS: tuple[str, ...] = tuple(f"TECH-{n:03d}" for n in range(2, 29))
ALL_SOURCE_PATHS: tuple[str, ...] = tuple(
    sorted({rel for _, rel in ONE_TO_ONE_SPECS} | {SPLIT_SOURCE_PATH})
)

# bitz-doc.yaml へ追加する 5 章の期待構成（REQ-019 AC-03）
EXPECTED_ADDED_CHAPTERS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("core-architecture", ("TECH-002", "TECH-003", "TECH-004", "TECH-005", "TECH-006")),
    (
        "core-common-contract",
        ("TECH-007", "TECH-008", "TECH-009", "TECH-010", "TECH-011", "TECH-012", "TECH-013"),
    ),
    ("core-ears-ai", ("TECH-014", "TECH-015", "TECH-016")),
    ("core-spec-model", ("TECH-017", "TECH-018", "TECH-019", "TECH-020", "TECH-021")),
    (
        "core-operations",
        ("TECH-022", "TECH-023", "TECH-024", "TECH-025", "TECH-026", "TECH-027", "TECH-028"),
    ),
)

# 用語集 definedBy 昇格の期待値（REQ-019 AC-04 + REQ-024 AC-04 で ADR-108 の 5 語を追加昇格）
ALLOWED_DEFINED_BY_TECH_IDS = frozenset(f"TECH-{n:03d}" for n in range(2, 26))
ALLOWED_DEFINED_BY_ADR_IDS = frozenset({"ADR-108"})
ALLOWED_DEFINED_BY_IDS = ALLOWED_DEFINED_BY_TECH_IDS | ALLOWED_DEFINED_BY_ADR_IDS
EXPECTED_USED_DEFINED_BY_TECH_IDS = frozenset(
    {
        "TECH-002",
        "TECH-003",
        "TECH-004",
        "TECH-005",
        "TECH-007",
        "TECH-008",
        "TECH-009",
        "TECH-010",
        "TECH-012",
        "TECH-013",
        "TECH-014",
        "TECH-015",
        "TECH-017",
        "TECH-018",
        "TECH-019",
        "TECH-020",
        "TECH-021",
        "TECH-022",
        "TECH-023",
        "TECH-024",
        "TECH-025",
    }
)
EXPECTED_UNPROMOTED_TERM_IDS = frozenset(
    {
        "TERM-CONF-003",
        "TERM-CONF-006",
        "TERM-CONF-012",
        "TERM-CONF-013",
        "TERM-CONF-014",
        "TERM-CONF-015",
        "TERM-CONF-017",
        "TERM-CONF-018",
    }
)

# 用語集系 6 診断（GLOSSARY-FORBID-TERM を除く）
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

# 定義元文書自身の英語初出括弧 9 件（definedBy 昇格により自動除外される）
ENGLISH_IN_PARENS_EXCLUDED: tuple[tuple[str, str, str], ...] = (
    ("TECH-004", "簡易フロー", "Small Flow"),
    ("TECH-004", "完全フロー", "Full Flow"),
    ("TECH-010", "正規化器", "normalizer"),
    ("TECH-014", "字句解析器", "Lexer"),
    ("TECH-014", "走査器", "Scanner"),
    ("TECH-014", "構文解析器", "Parser"),
    ("TECH-014", "直列化器", "Serializer"),
    ("TECH-024", "テスト割当て", "binding"),
    ("TECH-025", "対応機能", "Capability"),
)

# 27 TECH 内に残る既知許容 GLOSSARY-FORBID-TERM（14 件・6 語、MS-002 送り）
EXPECTED_KNOWN_TECH_FORBID_HITS: frozenset[tuple[str, str]] = frozenset(
    {
        (".spec/technical/TECH-003.md", "強い依存"),
        (".spec/technical/TECH-006.md", "強い依存"),
        (".spec/technical/TECH-011.md", "関係の型"),
        (".spec/technical/TECH-011.md", "修飾形式"),
        (".spec/technical/TECH-021.md", "修飾形式"),
        (".spec/technical/TECH-021.md", "Core操作"),
        (".spec/technical/TECH-023.md", "Git基準版"),
        (".spec/technical/TECH-023.md", "強い依存"),
        (".spec/technical/TECH-023.md", "共通結果"),
        (".spec/technical/TECH-025.md", "共通結果"),
    }
)
EXPECTED_KNOWN_TECH_FORBID_COUNTS: dict[str, int] = {
    "強い依存": 4,
    "修飾形式": 5,
    "共通結果": 2,
    "Core操作": 1,
    "関係の型": 1,
    "Git基準版": 1,
}

# 旧 README / 旧用語集への残存禁止パス
FORBIDDEN_LEGACY_LINK_TARGETS = frozenset(
    {
        "docs/03.詳細設計/README.md",
        "docs/03.詳細設計/03_操作仕様/README.md",
        "docs/用語集.md",
    }
)

# REQ-015 / REQ-018 / REQ-019 共存対象の手書き資産 6 項目
HANDWRITTEN_DIRS = (
    "docs/01.検討資料",
    "docs/02.設計書",
    "docs/03.詳細設計",
    "docs/04.提案資料",
)
HANDWRITTEN_FILES = (
    "docs/表記規則.md",
    "docs/用語集.md",
)

_BACKTICK_RUN = re.compile(r"`+")
_FENCE_OPEN_RE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
_LINK_RE = re.compile(r"!?\[(?:[^\[\]\n`]|`[^`\n]*`)*\]\(([^)\s]+)\)")
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
_FORBID_MSG_RE = re.compile(r"禁止語「([^」]+)」が含まれている")


# ---------------------------------------------------------------------------
# 純粋なデータ検査ヘルパー（I/O や子プロセス起動を行わない）
# ---------------------------------------------------------------------------


def inline_code_spans(line: str) -> list[tuple[int, int]]:
    """インラインコードの範囲 `(start, end)` を返す。"""
    runs = [(m.start(), m.end()) for m in _BACKTICK_RUN.finditer(line)]
    by_width: dict[int, list[int]] = {}
    for pos, (start, end) in enumerate(runs):
        by_width.setdefault(end - start, []).append(pos)
    spans: list[tuple[int, int]] = []
    idx = 0
    while idx < len(runs):
        start, end = runs[idx]
        cands = by_width[end - start]
        found = bisect.bisect_right(cands, idx)
        if found < len(cands):
            closing = cands[found]
            spans.append((start, runs[closing][1]))
            idx = closing + 1
        else:
            idx += 1
    return spans


def parse_frontmatter_and_body(text: str) -> tuple[dict[str, Any], list[str]]:
    """Markdown 文書からフロントマター dict と本文行一覧を返す。"""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise ValueError("フロントマター開始行 `---` がありません")
    close_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx] == "---":
            close_idx = idx
            break
    if close_idx is None:
        raise ValueError("フロントマター終了行 `---` がありません")
    yaml = YAML(typ="safe", pure=True)
    fm = yaml.load("\n".join(lines[1:close_idx]))
    if not isinstance(fm, dict):
        raise ValueError("フロントマターがマッピングではありません")
    body = lines[close_idx + 1 :]
    while body and body[0] == "":
        body = body[1:]
    return fm, body


def normalize_links_in_lines(lines: list[str]) -> list[str]:
    """コードフェンス・インラインコード外の相対リンク URL のみを `<REL_LINK>` へ正規化する。"""
    normalized: list[str] = []
    closing_fence: re.Pattern[str] | None = None

    for line in lines:
        if closing_fence is None:
            m_open = _FENCE_OPEN_RE.match(line)
            if m_open:
                run = m_open.group(1)
                closing_fence = re.compile(rf"^[ ]{{0,3}}{re.escape(run[0])}{{{len(run)},}}[ \t]*$")
                normalized.append(line)
                continue
        else:
            normalized.append(line)
            if closing_fence.match(line):
                closing_fence = None
            continue

        spans = inline_code_spans(line)
        replacements: list[tuple[int, int, str]] = []
        for match in _LINK_RE.finditer(line):
            start = match.start()
            if any(s <= start < e for s, e in spans):
                continue
            target = match.group(1)
            if _SCHEME_RE.match(target) or target.startswith(("/", "#")):
                continue
            replacements.append((match.start(1), match.end(1), "<REL_LINK>"))

        if not replacements:
            normalized.append(line)
        else:
            pieces: list[str] = []
            cursor = 0
            for s, e, rep in replacements:
                pieces.append(line[cursor:s])
                pieces.append(rep)
                cursor = e
            pieces.append(line[cursor:])
            normalized.append("".join(pieces))
    return normalized


def strip_split_notice_blocks(lines: list[str]) -> list[str]:
    """`TECH-010` / `TECH-011` の分割案内引用ブロック（`> 分割案内: ...` と直後の空行）を除去する。"""
    result: list[str] = []
    idx = 0
    while idx < len(lines):
        if lines[idx].startswith("> 分割案内: "):
            idx += 1
            if idx < len(lines) and lines[idx] == "":
                idx += 1
            continue
        result.append(lines[idx])
        idx += 1
    return result


def validate_baseline_body_parity(
    tech_texts: dict[str, str],
    source_texts: dict[str, str],
) -> list[str]:
    """27 ベースライン TECH のメタデータ・`approved`・H1・原文本文一致を検査する。"""
    errors: list[str] = []
    expected_techs = set(ALL_BASELINE_TECH_IDS)
    actual_techs = set(tech_texts)
    if actual_techs != expected_techs:
        errors.append(
            f"TECH ファイル集合不一致: missing={sorted(expected_techs - actual_techs)}, "
            f"extra={sorted(actual_techs - expected_techs)}"
        )
        return errors

    parsed: dict[str, tuple[dict[str, Any], list[str]]] = {}
    for tid in ALL_BASELINE_TECH_IDS:
        try:
            fm, body = parse_frontmatter_and_body(tech_texts[tid])
        except ValueError as exc:
            errors.append(f"{tid}: {exc}")
            continue
        parsed[tid] = (fm, body)

        if fm.get("id") != tid:
            errors.append(f"{tid}: frontmatter.id={fm.get('id')!r}")
        if fm.get("status") != "approved":
            errors.append(f"{tid}: frontmatter.status={fm.get('status')!r} (expected 'approved')")
        title = fm.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"{tid}: frontmatter.title が不正: {title!r}")
        else:
            expected_h1 = f"# {tid} {title}"
            if not body or body[0] != expected_h1:
                actual_h1 = body[0] if body else None
                errors.append(f"{tid}: H1 不一致: actual={actual_h1!r}, expected={expected_h1!r}")

        related = (fm.get("relations") or {}).get("related", [])
        if "REQ-019" not in related:
            errors.append(f"{tid}: relations.related に REQ-019 がありません")
        if tid == "TECH-010" and "TECH-011" not in related:
            errors.append("TECH-010: relations.related に TECH-011 がありません")
        if tid == "TECH-011" and "TECH-010" not in related:
            errors.append("TECH-011: relations.related に TECH-010 がありません")

    # 1 対 1 の 25 文書を原文と完全突合
    for tid, src_rel in ONE_TO_ONE_SPECS:
        if tid not in parsed:
            continue
        _, tech_body = parsed[tid]
        src_lines = source_texts[src_rel].splitlines()
        tech_content = tech_body[2:] if len(tech_body) >= 2 and tech_body[1] == "" else tech_body[1:]
        src_content = src_lines[2:] if len(src_lines) >= 2 and src_lines[1] == "" else src_lines[1:]
        norm_tech = normalize_links_in_lines(tech_content)
        norm_src = normalize_links_in_lines(src_content)
        if norm_tech != norm_src:
            errors.append(
                f"{tid} ({src_rel}): 原文と本文が一致しません "
                f"(tech_lines={len(norm_tech)}, src_lines={len(norm_src)})"
            )

    # 2 分割（TECH-010 §1〜§5・§8 + TECH-011 §6〜§7）を 04_適合fixture仕様.md 原文と完全突合
    if "TECH-010" in parsed and "TECH-011" in parsed:
        _, body10 = parsed["TECH-010"]
        _, body11 = parsed["TECH-011"]
        c10 = body10[2:] if len(body10) >= 2 and body10[1] == "" else body10[1:]
        c11 = body11[2:] if len(body11) >= 2 and body11[1] == "" else body11[1:]

        if not any(line.startswith("> 分割案内:") and "TECH-011.md" in line for line in c10):
            errors.append("TECH-010: TECH-011 への分割案内がありません")
        if not any(line.startswith("> 分割案内:") and "TECH-010.md" in line for line in c11):
            errors.append("TECH-011: TECH-010 への分割案内がありません")

        stripped10 = strip_split_notice_blocks(c10)
        stripped11 = strip_split_notice_blocks(c11)
        try:
            sec8_idx = stripped10.index("## 8. 性能fixture")
        except ValueError:
            errors.append("TECH-010: `## 8. 性能fixture` が見つかりません")
        else:
            recombined = [*stripped10[:sec8_idx], *stripped11, "", *stripped10[sec8_idx:]]
            src_lines = source_texts[SPLIT_SOURCE_PATH].splitlines()
            src_content = src_lines[2:]
            norm_recombined = normalize_links_in_lines(recombined)
            norm_src = normalize_links_in_lines(src_content)
            if norm_recombined != norm_src:
                errors.append(
                    f"TECH-010 + TECH-011 ({SPLIT_SOURCE_PATH}): 分割再結合結果が原文と一致しません "
                    f"(recombined={len(norm_recombined)}, src={len(norm_src)})"
                )

    return errors


def extract_relative_links(text: str) -> list[tuple[int, str]]:
    """フロントマター後の本文から、コードフェンス・インラインコード外の相対リンクを抽出する。"""
    lines = text.splitlines()
    start_idx = 0
    if lines and lines[0] == "---":
        for idx in range(1, len(lines)):
            if lines[idx] == "---":
                start_idx = idx + 1
                break

    links: list[tuple[int, str]] = []
    closing_fence: re.Pattern[str] | None = None
    for offset, line in enumerate(lines[start_idx:], start=start_idx + 1):
        if closing_fence is None:
            m_open = _FENCE_OPEN_RE.match(line)
            if m_open:
                run = m_open.group(1)
                closing_fence = re.compile(rf"^[ ]{{0,3}}{re.escape(run[0])}{{{len(run)},}}[ \t]*$")
                continue
        else:
            if closing_fence.match(line):
                closing_fence = None
            continue

        spans = inline_code_spans(line)
        for match in _LINK_RE.finditer(line):
            start = match.start()
            if any(s <= start < e for s, e in spans):
                continue
            target = match.group(1)
            if _SCHEME_RE.match(target) or target.startswith(("/", "#")):
                continue
            links.append((offset, target))
    return links


def collapse_relative_target(base_parts: tuple[str, ...], raw_target: str) -> str | None:
    """相対リンクを基準ディレクトリ（ルートからの要素タプル）から解決した POSIX 相対パスを返す。"""
    cut = len(raw_target)
    for marker in ("#", "?"):
        pos = raw_target.find(marker)
        if pos != -1:
            cut = min(cut, pos)
    path_part = raw_target[:cut]
    if not path_part:
        return None
    decoded = unquote(path_part, errors="strict")
    parts = list(base_parts)
    for comp in decoded.split("/"):
        if comp in ("", "."):
            continue
        if comp == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(comp)
    return "/".join(parts)


def validate_doc_config_chapters(config: dict[str, Any]) -> list[str]:
    """bitz-doc.yaml の `sdd-extension` 章（REQ-019）と新設 5 章（TECH-002〜TECH-028）を検査する。"""
    errors: list[str] = []
    chapters = config.get("chapters")
    if not isinstance(chapters, list):
        return ["chapters が配列ではありません"]

    chapters_by_id: dict[str, dict[str, Any]] = {}
    all_doc_ids: list[str] = []
    for chap in chapters:
        cid = chap.get("id")
        if cid in chapters_by_id:
            errors.append(f"章 ID が重複しています: {cid!r}")
        chapters_by_id[cid] = chap
        all_doc_ids.extend(chap.get("docs", []))

    seen: set[str] = set()
    duplicates: list[str] = []
    for doc_id in all_doc_ids:
        if doc_id in seen:
            duplicates.append(doc_id)
        seen.add(doc_id)
    if duplicates:
        errors.append(f"章をまたいで文書 ID が重複しています: {duplicates}")

    sdd_ext = chapters_by_id.get("sdd-extension")
    if sdd_ext is None:
        errors.append("sdd-extension 章がありません")
    elif "REQ-019" not in sdd_ext.get("docs", []):
        errors.append("sdd-extension 章に REQ-019 が収録されていません")

    collected_techs: list[str] = []
    for cid, expected_docs in EXPECTED_ADDED_CHAPTERS:
        chap = chapters_by_id.get(cid)
        if chap is None:
            errors.append(f"章 {cid!r} がありません")
            continue
        actual_docs = tuple(chap.get("docs", []))
        if actual_docs != expected_docs:
            errors.append(f"章 {cid!r} の docs 不一致: actual={actual_docs}, expected={expected_docs}")
        collected_techs.extend(actual_docs)

    if tuple(collected_techs) != ALL_BASELINE_TECH_IDS:
        errors.append("5 章収録 TECH 一覧が TECH-002〜TECH-028 と一致しません")

    return errors


def validate_glossary_defined_by(parsed_files: dict[str, Any]) -> list[str]:
    """用語集 206 語の definedBy 昇格（TECH 193 語 + ADR-108 5 語 = 198 語）・未昇格 8 語・notes 保持を検査する。"""
    errors: list[str] = []
    total_terms = 0
    promoted_ids: set[str] = set()
    tech_promoted_ids: set[str] = set()
    unpromoted_ids: set[str] = set()
    used_tech_ids: set[str] = set()

    for filename, data in sorted(parsed_files.items()):
        for term in data.get("terms", []):
            total_terms += 1
            tid = term.get("id")
            defined_by = term.get("definedBy")
            notes = str(term.get("notes", ""))

            if defined_by:
                if not isinstance(defined_by, list):
                    errors.append(f"{filename}/{tid}: definedBy が配列ではありません")
                    continue
                if len(defined_by) != len(set(defined_by)):
                    errors.append(f"{filename}/{tid}: definedBy に重複があります: {defined_by}")
                has_tech = False
                for ref in defined_by:
                    if ref not in ALLOWED_DEFINED_BY_IDS:
                        errors.append(f"{filename}/{tid}: 想定外の definedBy 値 {ref!r}")
                    if ref in ALLOWED_DEFINED_BY_TECH_IDS:
                        used_tech_ids.add(ref)
                        has_tech = True
                    if ref not in notes:
                        errors.append(f"{filename}/{tid}: notes に定義元 {ref!r} の参照がありません")
                if "定義元:" not in notes:
                    errors.append(f"{filename}/{tid}: 昇格済み語の notes に `定義元:` がありません")
                promoted_ids.add(tid)
                if has_tech:
                    tech_promoted_ids.add(tid)
            else:
                if "定義元（未移管）:" not in notes:
                    errors.append(f"{filename}/{tid}: 未昇格語の notes に `定義元（未移管）:` がありません")
                unpromoted_ids.add(tid)

    if total_terms != 206:
        errors.append(f"総用語数が 206 ではありません: {total_terms}")
    if len(tech_promoted_ids) != 193:
        errors.append(f"TECH definedBy 昇格語数が 193 ではありません: {len(tech_promoted_ids)}")
    if len(promoted_ids) != 198:
        errors.append(f"definedBy 昇格語数が 198 ではありません: {len(promoted_ids)}")
    if unpromoted_ids != EXPECTED_UNPROMOTED_TERM_IDS:
        errors.append(
            f"未移管 8 語の集合不一致: missing={sorted(EXPECTED_UNPROMOTED_TERM_IDS - unpromoted_ids)}, "
            f"extra={sorted(unpromoted_ids - EXPECTED_UNPROMOTED_TERM_IDS)}"
        )
    if used_tech_ids != EXPECTED_USED_DEFINED_BY_TECH_IDS:
        errors.append(
            f"definedBy 参照先 TECH 集合不一致: missing={sorted(EXPECTED_USED_DEFINED_BY_TECH_IDS - used_tech_ids)}, "
            f"extra={sorted(used_tech_ids - EXPECTED_USED_DEFINED_BY_TECH_IDS)}"
        )

    return errors


def validate_tech_forbid_diagnostics(diagnostics: list[dict[str, Any]]) -> list[str]:
    """27 TECH に対する GLOSSARY-FORBID-TERM が既知許容 14 件・6 語のみで、英語初出括弧 9 件が 0 件であることを検査する。"""
    errors: list[str] = []
    baseline_paths = {f".spec/technical/{tid}.md" for tid in ALL_BASELINE_TECH_IDS}
    excluded_words = {en for _, _, en in ENGLISH_IN_PARENS_EXCLUDED}

    tech_forbids = [
        d
        for d in diagnostics
        if d.get("code") == "GLOSSARY-FORBID-TERM" and d.get("path") in baseline_paths
    ]

    actual_counts: dict[str, int] = {}
    actual_pairs: set[tuple[str, str]] = set()
    for diag in tech_forbids:
        path = str(diag.get("path"))
        msg = str(diag.get("message", ""))
        m = _FORBID_MSG_RE.search(msg)
        if not m:
            errors.append(f"GLOSSARY-FORBID-TERM メッセージから語を抽出できません: {diag}")
            continue
        word = m.group(1)
        if word in excluded_words:
            errors.append(f"定義元英語初出括弧 {word!r} が誤検出されました: {diag}")
        actual_counts[word] = actual_counts.get(word, 0) + 1
        actual_pairs.add((path, word))

    if len(tech_forbids) != 14:
        errors.append(f"27 TECH の GLOSSARY-FORBID-TERM 件数が 14 ではありません: {len(tech_forbids)}")
    if actual_counts != EXPECTED_KNOWN_TECH_FORBID_COUNTS:
        errors.append(
            f"既知許容警告の語別件数不一致: actual={actual_counts}, expected={EXPECTED_KNOWN_TECH_FORBID_COUNTS}"
        )
    if actual_pairs != EXPECTED_KNOWN_TECH_FORBID_HITS:
        errors.append(
            f"既知許容警告の文書・語組不一致: missing={sorted(EXPECTED_KNOWN_TECH_FORBID_HITS - actual_pairs)}, "
            f"extra={sorted(actual_pairs - EXPECTED_KNOWN_TECH_FORBID_HITS)}"
        )
    return errors


def validate_generated_glossary_defined_by_links(glossary_md: str) -> list[str]:
    """生成された docs/glossary.md に昇格済み全 TECH（21 文書）への定義元リンクがあることを検査する。"""
    errors: list[str] = []
    for tid in sorted(EXPECTED_USED_DEFINED_BY_TECH_IDS):
        expected_link = f"[{tid}](specs/{tid}.md)"
        if expected_link not in glossary_md:
            errors.append(f"docs/glossary.md に定義元リンク {expected_link!r} がありません")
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
    """共存対象の手書き資産 6 項目の全通常ファイルの POSIX 相対パスと SHA-256 を採取する。"""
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


class SelfTechBaselineSpecTests(unittest.TestCase):
    """REQ-019 AC-01〜AC-05: 27 ベースライン TECH 移管・リンク双方解決・5 章収録・193 語昇格・安全生成。"""

    def test_ac01_baseline_27_tech_parity_approved_no_statements_and_check_clean(self) -> None:
        """AC-01: 27 TECH の存在・approved・規範文 0 件・旧 26 原文書本文完全突合・bitz check clean。"""
        tech_texts: dict[str, str] = {}
        for tid in ALL_BASELINE_TECH_IDS:
            path = TECH_DIR / f"{tid}.md"
            self.assertTrue(
                path.is_file() and not path.is_symlink(),
                f"ベースライン TECH が通常ファイルとして存在しません: {path}",
            )
            tech_texts[tid] = path.read_text(encoding="utf-8")

        source_texts: dict[str, str] = {}
        for rel in ALL_SOURCE_PATHS:
            path = ROOT / rel
            self.assertTrue(
                path.is_file() and not path.is_symlink(),
                f"旧原文書が存在しません: {rel}",
            )
            source_texts[rel] = path.read_text(encoding="utf-8")

        self.assertEqual(validate_baseline_body_parity(tech_texts, source_texts), [])

        index_res = _run_bitz(["index", "--format", "json"], cwd=ROOT)
        self.assertEqual(index_res.returncode, 0, index_res.stderr)
        index_payload = json.loads(index_res.stdout)
        docs_by_id = {d.get("id"): d for d in index_payload.get("documents", [])}
        for tid in ALL_BASELINE_TECH_IDS:
            self.assertIn(tid, docs_by_id, f"bitz index に {tid} がありません")
            self.assertEqual(
                docs_by_id[tid].get("statements"),
                [],
                f"{tid} に規範文が検出されました（EARS-AI 誤爆）: {docs_by_id[tid].get('statements')}",
            )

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

    def test_ac02_relative_links_resolve_in_spec_and_docs_and_lint_clean(self) -> None:
        """AC-02: 全相対リンクの `.spec/technical/` と `docs/specs/` 双方解決・旧 README/用語集 0 件・LINK-BROKEN 0 件。"""
        planned_docs_specs = {f"docs/specs/{tid}.md" for tid in (*ALL_BASELINE_TECH_IDS, "TECH-001")}
        total_links = 0
        saw_schemas_dir_link = False

        for tid in ALL_BASELINE_TECH_IDS:
            text = (TECH_DIR / f"{tid}.md").read_text(encoding="utf-8")
            for lineno, raw_target in extract_relative_links(text):
                total_links += 1

                # 1. `.spec/technical/` 基準での解決
                spec_resolved = collapse_relative_target((".spec", "technical"), raw_target)
                self.assertIsNotNone(
                    spec_resolved,
                    f"{tid}:L{lineno} のリンク {raw_target!r} が .spec/technical/ からリポジトリ外へ出ています",
                )
                assert spec_resolved is not None
                self.assertNotIn(
                    spec_resolved,
                    FORBIDDEN_LEGACY_LINK_TARGETS,
                    f"{tid}:L{lineno} に旧 README/用語集リンクが残っています: {raw_target!r}",
                )
                self.assertTrue(
                    (ROOT / spec_resolved).exists(),
                    f"{tid}:L{lineno} のリンク {raw_target!r} -> {spec_resolved} が実在しません",
                )
                if spec_resolved == "docs/03.詳細設計/schemas":
                    saw_schemas_dir_link = True

                # 2. `docs/specs/` 基準での解決（生成後の docs/specs/TECH-XXX.md は存在予定位置として判定）
                docs_resolved = collapse_relative_target(("docs", "specs"), raw_target)
                self.assertIsNotNone(
                    docs_resolved,
                    f"{tid}:L{lineno} のリンク {raw_target!r} が docs/specs/ からリポジトリ外へ出ています",
                )
                assert docs_resolved is not None
                self.assertNotIn(
                    docs_resolved,
                    FORBIDDEN_LEGACY_LINK_TARGETS,
                    f"{tid}:L{lineno} に旧 README/用語集リンクが残っています: {raw_target!r}",
                )
                self.assertTrue(
                    docs_resolved in planned_docs_specs or (ROOT / docs_resolved).exists(),
                    f"{tid}:L{lineno} のリンク {raw_target!r} -> {docs_resolved} が docs/specs/ 基準で解決しません",
                )

        self.assertGreaterEqual(total_links, 300, f"抽出リンク数が想定より少なすぎます: {total_links}")
        self.assertTrue(saw_schemas_dir_link, "ディレクトリリンク docs/03.詳細設計/schemas/ の検証が通っていません")

        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            lint_res.returncode,
            0,
            f"bitz-sdd lint failed ({lint_res.returncode})\nstdout:\n{lint_res.stdout}\nstderr:\n{lint_res.stderr}",
        )
        lint_payload = json.loads(lint_res.stdout)
        broken_links = [d for d in lint_payload.get("diagnostics", []) if d.get("code") == "LINK-BROKEN"]
        self.assertEqual(broken_links, [], f"LINK-BROKEN 診断があります: {broken_links}")

    def test_ac03_bitz_doc_yaml_chapters_and_lint_config_clean(self) -> None:
        """AC-03: bitz-doc.yaml の sdd-extension(REQ-019) と 5 章(TECH-002〜028) 収録・lint clean。"""
        config = YAML(typ="safe", pure=True).load(DOC_CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(validate_doc_config_chapters(config), [])

        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            lint_res.returncode,
            0,
            f"bitz-sdd lint failed ({lint_res.returncode})\nstdout:\n{lint_res.stdout}\nstderr:\n{lint_res.stderr}",
        )
        lint_payload = json.loads(lint_res.stdout)
        diags = lint_payload.get("diagnostics", [])
        ext_core_diags = [d for d in diags if str(d.get("code", "")).startswith("EXT-CORE-")]
        doc_config_bad = [
            d
            for d in diags
            if str(d.get("code", "")).startswith("DOC-CONFIG-")
            and (d.get("severity") == "error" or d.get("code") == "DOC-CONFIG-UNCLASSIFIED")
        ]
        self.assertEqual(ext_core_diags, [], f"EXT-CORE-* 診断があります: {ext_core_diags}")
        self.assertEqual(doc_config_bad, [], f"DOC-CONFIG-* 違反があります: {doc_config_bad}")

    def test_ac04_glossary_defined_by_193_terms_and_forbid_exclusion(self) -> None:
        """AC-04: 193 語 definedBy 昇格・13 語未設定・英語初出括弧 9 件非発火・既知警告 14 件のみ。"""
        yaml = YAML(typ="safe", pure=True)
        parsed_files = {
            entry.name: yaml.load(entry.read_text(encoding="utf-8"))
            for entry in sorted(GLOSSARY_DIR.glob("*.yaml"))
        }
        self.assertEqual(validate_glossary_defined_by(parsed_files), [])

        # 定義元文書自身に英語初出括弧 9 件が実際に存在することを確認（除外検証の形骸化防止）
        for tid, ja, en in ENGLISH_IN_PARENS_EXCLUDED:
            text = (TECH_DIR / f"{tid}.md").read_text(encoding="utf-8")
            expected_paren = f"{ja}（{en}）"
            self.assertIn(
                expected_paren,
                text,
                f"定義元文書 {tid} に英語初出括弧 {expected_paren!r} が見つかりません",
            )

        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            lint_res.returncode,
            0,
            f"bitz-sdd lint failed ({lint_res.returncode})\nstdout:\n{lint_res.stdout}\nstderr:\n{lint_res.stderr}",
        )
        lint_payload = json.loads(lint_res.stdout)
        diags = lint_payload.get("diagnostics", [])
        bad_glossary = [d for d in diags if str(d.get("code", "")) in FORBIDDEN_GLOSSARY_DIAG_CODES]
        self.assertEqual(bad_glossary, [], f"用語集系エラー・警告があります: {bad_glossary}")
        self.assertEqual(validate_tech_forbid_diagnostics(diags), [])

    def test_ac05_isolated_doc_build_check_and_handwritten_assets_preserved(self) -> None:
        """AC-05: 隔離コピーで doc build → --check 通過、5 章・27 個別・glossary 定義元リンク生成、手書き 6 項目無変更。"""
        root_manifest_before = (
            hashlib.sha256((ROOT / "docs/.bitz-doc-manifest.json").read_bytes()).hexdigest()
            if (ROOT / "docs/.bitz-doc-manifest.json").is_file()
            else None
        )
        root_book_before = sorted(
            p.name for p in (ROOT / "docs/book").glob("*.md")
        ) if (ROOT / "docs/book").is_dir() else []

        with tempfile.TemporaryDirectory(prefix="bitz-tech-baseline-build-") as temporary:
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

            manifest = json.loads((isolated / "docs/.bitz-doc-manifest.json").read_text(encoding="utf-8"))
            manifest_files = set(manifest.get("files", []))

            # 5 章ページ・27 個別ページ・glossary.md の生成とマニフェスト登録
            expected_generated = [
                "glossary.md",
                *(f"book/{cid}.md" for cid, _ in EXPECTED_ADDED_CHAPTERS),
                *(f"specs/{tid}.md" for tid in ALL_BASELINE_TECH_IDS),
            ]
            for rel in expected_generated:
                self.assertIn(rel, manifest_files, f"マニフェストに {rel} がありません")
                self.assertTrue((isolated / "docs" / rel).is_file(), f"生成物 {rel} が存在しません")

            # unclassified.md の不在
            self.assertNotIn("book/unclassified.md", manifest_files)
            self.assertFalse((isolated / "docs/book/unclassified.md").exists())

            # 生成された docs/specs/TECH-002.md〜TECH-028.md 上でも全相対リンクが実在パスへ解決する
            for tid in ALL_BASELINE_TECH_IDS:
                gen_text = (isolated / "docs/specs" / f"{tid}.md").read_text(encoding="utf-8")
                for lineno, raw_target in extract_relative_links(gen_text):
                    resolved = collapse_relative_target(("docs", "specs"), raw_target)
                    self.assertIsNotNone(
                        resolved,
                        f"生成物 docs/specs/{tid}.md:L{lineno} のリンク {raw_target!r} がルート外です",
                    )
                    assert resolved is not None
                    self.assertTrue(
                        (isolated / resolved).exists(),
                        f"生成物 docs/specs/{tid}.md:L{lineno} のリンク {raw_target!r} -> {resolved} が実在しません",
                    )

            # docs/glossary.md の定義元双方向リンク検証
            glossary_md = (isolated / "docs/glossary.md").read_text(encoding="utf-8")
            self.assertEqual(validate_generated_glossary_defined_by_links(glossary_md), [])

            # 共存対象手書き資産 6 項目がマニフェスト外かつ SHA-256 不変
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

        # リポジトリ本体の docs/ が変更されていないことを確認
        root_manifest_after = (
            hashlib.sha256((ROOT / "docs/.bitz-doc-manifest.json").read_bytes()).hexdigest()
            if (ROOT / "docs/.bitz-doc-manifest.json").is_file()
            else None
        )
        root_book_after = sorted(
            p.name for p in (ROOT / "docs/book").glob("*.md")
        ) if (ROOT / "docs/book").is_dir() else []
        self.assertEqual(root_manifest_after, root_manifest_before)
        self.assertEqual(root_book_after, root_book_before)


if __name__ == "__main__":
    unittest.main()
