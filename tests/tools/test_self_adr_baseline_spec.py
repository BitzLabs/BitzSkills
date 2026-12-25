"""リポジトリ自身の決定記録 ADR 111 件の .spec/decisions/ 正本移管・
decisions 章収録・用語集 ADR-108 definedBy 昇格・隔離 doc build 検証試験（REQ-024 AC-01〜AC-05）。

構造メモ（ADR-108）に従い、フロントマター・本文突合・2 行要約タグ・相対 Markdown リンク解決・
bitz-doc.yaml 章構成・用語集 ADR-108 昇格・既知許容警告（GLOSSARY-FORBID-TERM / ADR-SIZE）照合を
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
DECISIONS_DIR = ROOT / ".spec/decisions"
LEGACY_ADR_DIR = ROOT / "docs/02.設計書/10_決定記録"
GLOSSARY_DIR = ROOT / ".spec/glossary"
DOC_CONFIG_PATH = ROOT / ".spec/extensions/bitz-doc.yaml"
CHILD_TIMEOUT = 120

ALL_ADR_IDS: tuple[str, ...] = tuple(f"ADR-{n:03d}" for n in range(1, 112))
SUPERSEDED_ADR_IDS: tuple[str, ...] = (
    "ADR-002",
    "ADR-003",
    "ADR-004",
    "ADR-006",
    "ADR-007",
    "ADR-008",
    "ADR-015",
    "ADR-017",
    "ADR-030",
    "ADR-032",
    "ADR-038",
)
SUPERSEDED_ADR_SET = frozenset(SUPERSEDED_ADR_IDS)
ACCEPTED_ADR_IDS: tuple[str, ...] = tuple(
    aid for aid in ALL_ADR_IDS if aid not in SUPERSEDED_ADR_SET
)
ACCEPTED_ADR_SET = frozenset(ACCEPTED_ADR_IDS)

# EARS-AI 誤爆回避のため `- ` を `* ` に変更する 5 ADR・6 行
EARS_FALSE_POSITIVE_PREFIXES: dict[str, tuple[str, ...]] = {
    "ADR-029": ("- [ADR-036]",),
    "ADR-030": ("- [ADR-018]",),
    "ADR-060": ("- [ADR-097]",),
    "ADR-071": ("  - [ADR-042]",),
    "ADR-109": ("   - [ADR-107]",),
}
EXPECTED_EARS_FALSE_POSITIVE_COUNT = 6

# ADR-107 の H1 正規化
ADR_107_LEGACY_H1 = "# ADR-107 `.spec/`配下のみを変更するPRでCIを軽量整合検査へ切り替える"
ADR_107_NORMALIZED_H1 = "# ADR-107 .spec配下のみを変更するPRでCIを軽量整合検査へ切り替える"

# 移管済み旧 26 設計書・詳細設計パスと移管先の TECH（旧パスは ADR 内からの残存リンク禁止対象。
# 04_適合fixture仕様.md は TECH-010 と TECH-011 に分かれたが、リンクはすべて TECH-010 へ向ける。REQ-024 AC-02）
LEGACY_PATH_TO_TECH_ID: dict[str, str] = {
    "docs/02.設計書/01_システム構成.md": "TECH-002",
    "docs/02.設計書/02_品質属性と安全境界.md": "TECH-003",
    "docs/02.設計書/03_SDDフロー.md": "TECH-004",
    "docs/02.設計書/04_運用手順.md": "TECH-005",
    "docs/02.設計書/05_ユースケース.md": "TECH-006",
    "docs/03.詳細設計/00_共通契約/01_結果・診断・終了コード.md": "TECH-007",
    "docs/03.詳細設計/00_共通契約/02_安全な入出力・互換性.md": "TECH-008",
    "docs/03.詳細設計/00_共通契約/03_コンテキストのハッシュ値の正規化仕様.md": "TECH-009",
    "docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md": "TECH-010",
    "docs/03.詳細設計/00_共通契約/05_診断レジストリ.md": "TECH-012",
    "docs/03.詳細設計/00_共通契約/06_Core実行環境・CLI基盤契約.md": "TECH-013",
    "docs/03.詳細設計/01_EARS-AI/01_EARS-AI言語・意味中間表現仕様.md": "TECH-014",
    "docs/03.詳細設計/01_EARS-AI/02_EARS-AI適合性・移行仕様.md": "TECH-015",
    "docs/03.詳細設計/01_EARS-AI/03_EARS-AI例・アンチパターン.md": "TECH-016",
    "docs/03.詳細設計/02_仕様文書モデル/01_ワークスペース・設定仕様.md": "TECH-017",
    "docs/03.詳細設計/02_仕様文書モデル/02_文書・フロントマター・状態仕様.md": "TECH-018",
    "docs/03.詳細設計/02_仕様文書モデル/03_文書種別・本文テンプレート.md": "TECH-019",
    "docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md": "TECH-020",
    "docs/03.詳細設計/02_仕様文書モデル/05_複合ワークスペース仕様.md": "TECH-021",
    "docs/03.詳細設計/03_操作仕様/01_context.md": "TECH-022",
    "docs/03.詳細設計/03_操作仕様/02_check.md": "TECH-023",
    "docs/03.詳細設計/03_操作仕様/03_verify.md": "TECH-024",
    "docs/03.詳細設計/03_操作仕様/04_doctor.md": "TECH-025",
    "docs/03.詳細設計/03_操作仕様/05_書込み操作.md": "TECH-026",
    "docs/03.詳細設計/03_操作仕様/06_verifyの補助操作.md": "TECH-027",
    "docs/03.詳細設計/03_操作仕様/07_index.md": "TECH-028",
}
LEGACY_MIGRATED_TECH_PATHS = frozenset(LEGACY_PATH_TO_TECH_ID)
FORBIDDEN_LEGACY_LINK_TARGETS = LEGACY_MIGRATED_TECH_PATHS | frozenset(
    {
        "docs/03.詳細設計/README.md",
        "docs/03.詳細設計/03_操作仕様/README.md",
        "docs/02.設計書/10_決定記録/README.md",
        "docs/用語集.md",
    }
)

# 移管済みでない旧 README.md・用語集.md の読者向けの行き先（REQ-024 AC-02）
LEGACY_INDEX_TARGETS: dict[str, str] = {
    "docs/03.詳細設計/README.md": "../../docs/README.md",
    "docs/03.詳細設計/03_操作仕様/README.md": "../../docs/book/core-operations.md",
    "docs/02.設計書/10_決定記録/README.md": "../../docs/book/decisions.md",
    "docs/用語集.md": "../../docs/glossary.md",
}

# 旧 10_決定記録/ 112 ファイルの名前と内容を束ねた SHA-256（REQ-024 AC-01 の無変更。構成 5 で削除するまで固定する）
LEGACY_ADR_DIR_PARTS = ("docs", "02.設計書", "10_決定記録")
EXPECTED_LEGACY_ADR_DIGEST = "b2b129852193184cb8c319f7b426955ef37d0aa72408c7e797f53c9d27053b35"

# 新規 doc build 生成先を指す 9 リンク（異状態 ADR 間 8 件 + docs/book/decisions.md 1 件）
PLANNED_NEW_GENERATED_TARGETS = frozenset(
    {
        "docs/archive/ADR-007.md",
        "docs/archive/ADR-015.md",
        "docs/archive/ADR-030.md",
        "docs/specs/ADR-018.md",
        "docs/specs/ADR-026.md",
        "docs/specs/ADR-037.md",
        "docs/book/decisions.md",
    }
)
EXPECTED_NEW_GENERATED_LINK_COUNT = 9

# 04_適合fixture仕様.md への変換元 15 リンク（すべて ../../docs/specs/TECH-010.md へ変換）
EXPECTED_FIXTURE_SPEC_TECH010_COUNT = 15

# 既存 .spec/ 側（.spec/decisions/ を除く）に残存する旧 10_決定記録/ リンク件数（REQ-024 AC-02）
EXPECTED_EXISTING_SPEC_LEGACY_ADR_COUNTS: dict[str, int] = {
    "plans": 1,
    "requirements": 6,
    "technical": 88,
}

# 用語集 ADR-108 昇格対象 5 語・未昇格 8 語（REQ-024 AC-04）
ADR_108_PROMOTED_TERM_IDS = frozenset(
    {
        "TERM-FLOW-005",
        "TERM-FLOW-006",
        "TERM-FLOW-007",
        "TERM-FLOW-008",
        "TERM-FLOW-009",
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

# 111 ADR の既知許容警告: GLOSSARY-FORBID-TERM 23 件（accepted 15 ADR・14 語）
EXPECTED_KNOWN_ADR_FORBID_COUNTS: dict[str, int] = {
    "強い依存": 6,
    "binding": 3,
    "依存距離": 2,
    "通過status": 2,
    "Core操作": 1,
    "Full Flow": 1,
    "Git基準版": 1,
    "Parser": 1,
    "Small Flow": 1,
    "依存閉包": 1,
    "共通結果": 1,
    "明示report": 1,
    "統合検証": 1,
    "規範行": 1,
}
EXPECTED_KNOWN_ADR_FORBID_PAIRS: frozenset[tuple[str, str]] = frozenset(
    {
        (".spec/decisions/ADR-012.md", "強い依存"),
        (".spec/decisions/ADR-014.md", "強い依存"),
        (".spec/decisions/ADR-014.md", "依存距離"),
        (".spec/decisions/ADR-018.md", "Parser"),
        (".spec/decisions/ADR-022.md", "規範行"),
        (".spec/decisions/ADR-025.md", "Git基準版"),
        (".spec/decisions/ADR-026.md", "binding"),
        (".spec/decisions/ADR-028.md", "Small Flow"),
        (".spec/decisions/ADR-028.md", "Full Flow"),
        (".spec/decisions/ADR-031.md", "強い依存"),
        (".spec/decisions/ADR-031.md", "依存閉包"),
        (".spec/decisions/ADR-034.md", "強い依存"),
        (".spec/decisions/ADR-034.md", "通過status"),
        (".spec/decisions/ADR-035.md", "通過status"),
        (".spec/decisions/ADR-036.md", "強い依存"),
        (".spec/decisions/ADR-041.md", "明示report"),
        (".spec/decisions/ADR-048.md", "統合検証"),
        (".spec/decisions/ADR-060.md", "Core操作"),
        (".spec/decisions/ADR-101.md", "共通結果"),
    }
)
EXPECTED_KNOWN_ADR_FORBID_DOC_COUNT = 15

# 111 ADR の既知許容警告: ADR-SIZE 12 件（accepted 11 件・superseded 1 件）
EXPECTED_KNOWN_ADR_SIZE_PATHS = frozenset(
    {
        ".spec/decisions/ADR-016.md",
        ".spec/decisions/ADR-038.md",
        ".spec/decisions/ADR-042.md",
        ".spec/decisions/ADR-046.md",
        ".spec/decisions/ADR-048.md",
        ".spec/decisions/ADR-063.md",
        ".spec/decisions/ADR-064.md",
        ".spec/decisions/ADR-068.md",
        ".spec/decisions/ADR-071.md",
        ".spec/decisions/ADR-094.md",
        ".spec/decisions/ADR-107.md",
        ".spec/decisions/ADR-109.md",
    }
)

# REQ-015 / REQ-018 / REQ-019 / REQ-024 共存対象の手書き資産 6 項目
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
_LINK_RE = re.compile(r"(!?)\[((?:[^\[\]\n`]|`[^`\n]*`)*)\]\(([^)\s]+)\)")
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
            target = match.group(3)
            if _SCHEME_RE.match(target) or target.startswith(("/", "#")):
                continue
            links.append((offset, target))
    return links


def extract_and_strip_summary_tags(body: list[str]) -> tuple[list[str], tuple[str, str] | None, str | None]:
    """`## Decision` 直下の `- [DECISION]` / `- [RATIONALE]` 2 行要約を検証し、除去した本文行を返す。"""
    try:
        dec_idx = body.index("## Decision")
    except ValueError:
        return body, None, "`## Decision` 見出しがありません"

    if dec_idx + 4 >= len(body):
        return body, None, "`## Decision` 配下に 2 行要約タグが不足しています"
    if body[dec_idx + 1] != "":
        return body, None, "`## Decision` 直後に空行がありません"
    line_dec = body[dec_idx + 2]
    line_rat = body[dec_idx + 3]
    if not line_dec.startswith("- [DECISION] ") or not line_dec[len("- [DECISION] ") :].strip():
        return body, None, f"`- [DECISION]` 行が不正です: {line_dec!r}"
    if not line_rat.startswith("- [RATIONALE] ") or not line_rat[len("- [RATIONALE] ") :].strip():
        return body, None, f"`- [RATIONALE]` 行が不正です: {line_rat!r}"
    if body[dec_idx + 4] != "":
        return body, None, "2 行要約タグの直後に空行がありません"

    stripped = [*body[: dec_idx + 1], *body[dec_idx + 4 :]]
    return stripped, (line_dec, line_rat), None


def normalize_links_for_adr_parity(
    lines: list[str],
    *,
    broken_targets_in_source: frozenset[str] | None = None,
) -> list[str]:
    """コードフェンス・インラインコード外の相対リンクを本文突合用に正規化する。

    原文側で `broken_targets_in_source` に該当する切れリンクは、移管後の解除テキスト
    （`` `旧パス` `` または ``label（旧 `旧パス`）``。旧パスはルートからの相対パス）へ写像し、
    生存相対リンクは URL 部を `<REL_LINK>` へ揃える（行き先は `validate_adr_link_targets` が照合する）。
    """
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
            label = match.group(2)
            target = match.group(3)
            if _SCHEME_RE.match(target) or target.startswith(("/", "#")):
                continue
            if broken_targets_in_source is not None and target in broken_targets_in_source:
                old_path = collapse_relative_target(LEGACY_ADR_DIR_PARTS, target)
                if old_path is None:
                    raise ValueError(f"原文の切れリンクを解決できません: {target!r}")
                rep = f"`{old_path}`" if label == old_path.rsplit("/", 1)[-1] else f"{label}（旧 `{old_path}`）"
                replacements.append((match.start(), match.end(), rep))
            else:
                replacements.append((match.start(3), match.end(3), "<REL_LINK>"))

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


def validate_adr_baseline_parity(
    adr_texts: dict[str, str],
    source_texts: dict[str, str],
    broken_targets_by_adr: dict[str, frozenset[str]],
) -> list[str]:
    """111 ベースライン ADR のフロントマター・状態・2 行要約・誤爆 6 行・H1・原文突合を検査する。"""
    errors: list[str] = []
    expected_ids = set(ALL_ADR_IDS)
    if set(adr_texts) != expected_ids:
        return [
            f"ADR ファイル集合不一致: missing={sorted(expected_ids - set(adr_texts))}, "
            f"extra={sorted(set(adr_texts) - expected_ids)}"
        ]
    if set(source_texts) != expected_ids:
        return [
            f"原文 ADR ファイル集合不一致: missing={sorted(expected_ids - set(source_texts))}, "
            f"extra={sorted(set(source_texts) - expected_ids)}"
        ]

    ears_converted_count = 0
    for aid in ALL_ADR_IDS:
        try:
            adr_fm, adr_body = parse_frontmatter_and_body(adr_texts[aid])
            src_fm, src_body = parse_frontmatter_and_body(source_texts[aid])
        except ValueError as exc:
            errors.append(f"{aid}: {exc}")
            continue

        expected_status = "superseded" if aid in SUPERSEDED_ADR_SET else "accepted"
        if adr_fm.get("id") != aid or src_fm.get("id") != aid:
            errors.append(f"{aid}: frontmatter.id 不一致: adr={adr_fm.get('id')!r}, src={src_fm.get('id')!r}")
        if adr_fm.get("status") != expected_status:
            errors.append(
                f"{aid}: frontmatter.status={adr_fm.get('status')!r} (expected {expected_status!r})"
            )
        if adr_fm != src_fm:
            errors.append(f"{aid}: フロントマターが原文と一致しません: adr={adr_fm!r}, src={src_fm!r}")

        title = adr_fm.get("title")
        expected_h1 = f"# {aid} {title}"
        if not adr_body or adr_body[0] != expected_h1:
            errors.append(f"{aid}: H1 不一致: actual={adr_body[0] if adr_body else None!r}, expected={expected_h1!r}")

        stripped_adr_body, _, tag_err = extract_and_strip_summary_tags(adr_body)
        if tag_err is not None:
            errors.append(f"{aid}: {tag_err}")
            continue

        # 原文側へ許容変換（ADR-107 H1・誤爆 6 行の `- ` -> `* `）を適用して完全突合
        expected_src_body = list(src_body)
        if aid == "ADR-107":
            if expected_src_body and expected_src_body[0] == ADR_107_LEGACY_H1:
                expected_src_body[0] = ADR_107_NORMALIZED_H1
            else:
                errors.append(f"ADR-107: 原文 H1 が想定と異なります: {expected_src_body[:1]!r}")

        prefixes = EARS_FALSE_POSITIVE_PREFIXES.get(aid, ())
        if prefixes:
            for idx, line in enumerate(expected_src_body):
                if any(line.startswith(pref) for pref in prefixes):
                    dash_pos = line.index("- ")
                    expected_src_body[idx] = line[:dash_pos] + "* " + line[dash_pos + 2 :]
                    ears_converted_count += 1

        norm_adr = normalize_links_for_adr_parity(stripped_adr_body)
        norm_src = normalize_links_for_adr_parity(
            expected_src_body,
            broken_targets_in_source=broken_targets_by_adr.get(aid, frozenset()),
        )
        if norm_adr != norm_src:
            errors.append(
                f"{aid}: 原文との本文突合が一致しません "
                f"(adr_lines={len(norm_adr)}, src_lines={len(norm_src)})"
            )

    if ears_converted_count != EXPECTED_EARS_FALSE_POSITIVE_COUNT:
        errors.append(
            f"EARS-AI 誤爆回避行の変換件数が {EXPECTED_EARS_FALSE_POSITIVE_COUNT} ではありません: "
            f"{ears_converted_count}"
        )
    return errors


def expected_adr_link_target(aid: str, source_target: str) -> str | None:
    """旧 ADR の生存相対リンクから、REQ-024 AC-02 が定める移管後のリンク（アンカー保持）を求める。"""
    resolved = collapse_relative_target(LEGACY_ADR_DIR_PARTS, source_target)
    if resolved is None:
        return None
    _, marker, fragment = source_target.partition("#")
    anchor = marker + fragment
    adr = re.fullmatch(r"docs/02\.設計書/10_決定記録/(ADR-\d{3})_[^/]+\.md", resolved)
    if adr:
        ref = adr.group(1)
        if (ref in SUPERSEDED_ADR_SET) == (aid in SUPERSEDED_ADR_SET):
            return f"{ref}.md{anchor}"
        return f"../../docs/{'archive' if ref in SUPERSEDED_ADR_SET else 'specs'}/{ref}.md{anchor}"
    if resolved in LEGACY_PATH_TO_TECH_ID:
        return f"../../docs/specs/{LEGACY_PATH_TO_TECH_ID[resolved]}.md{anchor}"
    if resolved in LEGACY_INDEX_TARGETS:
        return LEGACY_INDEX_TARGETS[resolved] + anchor
    return f"../../{resolved}{anchor}"


def validate_adr_link_targets(
    adr_texts: dict[str, str],
    source_texts: dict[str, str],
    broken_targets_by_adr: dict[str, frozenset[str]],
) -> list[str]:
    """111 ADR の全相対リンクが、原文の同じ位置のリンクから導いた行き先とアンカーに一致することを検査する。"""
    errors: list[str] = []
    for aid in ALL_ADR_IDS:
        expected = [
            expected_adr_link_target(aid, target)
            for _, target in extract_relative_links(source_texts[aid])
            if target not in broken_targets_by_adr[aid]
        ]
        actual = extract_relative_links(adr_texts[aid])
        if len(actual) != len(expected):
            errors.append(f"{aid}: 相対リンク数が一致しません: actual={len(actual)}, expected={len(expected)}")
            continue
        for (lineno, target), want in zip(actual, expected):
            if target != want:
                errors.append(f"{aid}:L{lineno}: リンク先が一致しません: actual={target!r}, expected={want!r}")
    return errors


def digest_named_files(files: dict[str, bytes]) -> str:
    """ファイル名と内容の組を名前順に束ねた SHA-256 を返す。"""
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode() + b"\0" + hashlib.sha256(files[name]).digest())
    return digest.hexdigest()


def is_later_adr_id(doc_id: str) -> bool:
    """移管の後に正本へ直接加えた ADR（ADR-112 以降）の ID かを返す。"""
    match = re.fullmatch(r"ADR-(\d{3,})", doc_id)
    return match is not None and int(match.group(1)) > len(ALL_ADR_IDS)


def later_revision_line_numbers(text: str) -> frozenset[int]:
    """ADR-112 以降による部分改訂の記録（ADR-033 の Decision 3）の行番号（1 始まり）を返す。

    対象は、`Notes` の箇条書き 1 行と `Revision History` の表 1 行のうち、ADR-112 以降の ID を書いたものだけとする。
    ほかの節の行と、後継の ID のない行は対象にしない。元からある行を書き換えれば、元の行が欠けて突合で検出される。
    次の行が空行か同じ種類の行の場合だけを対象にする。ほかは、既存の項目、段落、表の途中への挿入だからである。
    """
    prefixes = {"## Notes": "- ", "## Revision History": "| "}
    prefix: str | None = None
    found: set[int] = set()
    lines = [*text.splitlines(), ""]
    for lineno, line in enumerate(lines[:-1], start=1):
        if line.startswith("## "):
            prefix = prefixes.get(line)
        elif prefix is not None and line.startswith(prefix) and (not lines[lineno] or lines[lineno].startswith(prefix)):
            if any(is_later_adr_id(ref) for ref in re.findall(r"ADR-\d+", line)):
                found.add(lineno)
    return frozenset(found)


def later_revision_ids(text: str) -> frozenset[str]:
    """部分改訂の記録の行に書かれた、ADR-112 以降の ID を返す。"""
    lines = text.splitlines()
    refs = (ref for lineno in later_revision_line_numbers(text) for ref in re.findall(r"ADR-\d+", lines[lineno - 1]))
    return frozenset(ref for ref in refs if is_later_adr_id(ref))


def strip_later_revisions(text: str) -> str:
    """後の部分改訂の記録の行を除く。記録のために新設した `Notes` は、空になれば見出しごと除く。"""
    removed = later_revision_line_numbers(text)
    if not removed:
        return text
    kept = "".join(
        line for lineno, line in enumerate(text.splitlines(keepends=True), start=1) if lineno not in removed
    )
    return re.sub(r"^## Notes\n\n+(?=## )", "", kept, flags=re.M)


def validate_doc_config_decisions(config: dict[str, Any]) -> list[str]:
    """bitz-doc.yaml の `sdd-extension` 章（REQ-024）と `decisions` 章（accepted 100 件）を検査する。"""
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
    elif "REQ-024" not in sdd_ext.get("docs", []):
        errors.append("sdd-extension 章に REQ-024 が収録されていません")

    decisions = chapters_by_id.get("decisions")
    if decisions is None:
        errors.append("decisions 章がありません")
    else:
        if decisions.get("title") != "設計判断記録（ADR）":
            errors.append(f"decisions 章の title が一致しません: {decisions.get('title')!r}")
        actual_docs = tuple(decisions.get("docs", []))
        later_docs = actual_docs[len(ACCEPTED_ADR_IDS) :]
        if (
            actual_docs[: len(ACCEPTED_ADR_IDS)] != ACCEPTED_ADR_IDS
            or not all(is_later_adr_id(doc_id) for doc_id in later_docs)
            or list(later_docs) != sorted(later_docs, key=lambda doc_id: int(doc_id[4:]) if is_later_adr_id(doc_id) else 0)
        ):
            errors.append(
                f"decisions 章の docs が accepted 100 件（ID 昇順）＋ADR-112 以降（ID 昇順）と一致しません: "
                f"len={len(actual_docs)}, missing={sorted(ACCEPTED_ADR_SET - set(actual_docs))}, "
                f"extra={sorted(set(actual_docs) - ACCEPTED_ADR_SET)}"
            )
        for sid in SUPERSEDED_ADR_IDS:
            if sid in actual_docs:
                errors.append(f"superseded ADR {sid} が decisions 章に含まれています")

    return errors


def validate_glossary_adr108_promotion(parsed_files: dict[str, Any]) -> list[str]:
    """用語集 206 語の 198 語昇格（ADR-108 5 語含む）・未昇格 8 語・notes 保持を検査する。"""
    errors: list[str] = []
    total_terms = 0
    promoted_ids: set[str] = set()
    unpromoted_ids: set[str] = set()
    adr108_ids: set[str] = set()

    for filename, data in sorted(parsed_files.items()):
        for term in data.get("terms", []):
            total_terms += 1
            tid = str(term.get("id"))
            defined_by = term.get("definedBy")
            notes = str(term.get("notes", ""))

            if defined_by:
                if not isinstance(defined_by, list):
                    errors.append(f"{filename}/{tid}: definedBy が配列ではありません")
                    continue
                promoted_ids.add(tid)
                if "ADR-108" in defined_by:
                    adr108_ids.add(tid)
                    if defined_by != ["ADR-108"]:
                        errors.append(f"{filename}/{tid}: ADR-108 昇格語の definedBy が想定外: {defined_by!r}")
                    if "定義元: ADR-108" not in notes:
                        errors.append(f"{filename}/{tid}: notes に `定義元: ADR-108` がありません: {notes!r}")
                    if "構造と試験の層の基準（未移管）" not in notes:
                        errors.append(
                            f"{filename}/{tid}: notes に `構造と試験の層の基準（未移管）` が保持されていません: {notes!r}"
                        )
            else:
                if "定義元（未移管）:" not in notes:
                    errors.append(f"{filename}/{tid}: 未昇格語の notes に `定義元（未移管）:` がありません")
                unpromoted_ids.add(tid)

    if total_terms != 206:
        errors.append(f"総用語数が 206 ではありません: {total_terms}")
    if len(promoted_ids) != 198:
        errors.append(f"definedBy 昇格語数が 198 ではありません: {len(promoted_ids)}")
    if adr108_ids != ADR_108_PROMOTED_TERM_IDS:
        errors.append(
            f"ADR-108 昇格 5 語が一致しません: missing={sorted(ADR_108_PROMOTED_TERM_IDS - adr108_ids)}, "
            f"extra={sorted(adr108_ids - ADR_108_PROMOTED_TERM_IDS)}"
        )
    if unpromoted_ids != EXPECTED_UNPROMOTED_TERM_IDS:
        errors.append(
            f"未昇格 8 語が一致しません: missing={sorted(EXPECTED_UNPROMOTED_TERM_IDS - unpromoted_ids)}, "
            f"extra={sorted(unpromoted_ids - EXPECTED_UNPROMOTED_TERM_IDS)}"
        )
    return errors


def validate_adr_known_warnings(diagnostics: list[dict[str, Any]]) -> list[str]:
    """111 ADR に対する GLOSSARY-FORBID-TERM（23 件・15 ADR・14 語）と ADR-SIZE（12 件）を照合する。"""
    errors: list[str] = []
    adr_paths = {f".spec/decisions/{aid}.md" for aid in ALL_ADR_IDS}

    adr_forbids = [
        d
        for d in diagnostics
        if d.get("code") == "GLOSSARY-FORBID-TERM" and d.get("path") in adr_paths
    ]
    actual_counts: dict[str, int] = {}
    actual_pairs: set[tuple[str, str]] = set()
    actual_docs: set[str] = set()
    for diag in adr_forbids:
        path = str(diag.get("path"))
        msg = str(diag.get("message", ""))
        match = _FORBID_MSG_RE.search(msg)
        if not match:
            errors.append(f"GLOSSARY-FORBID-TERM メッセージから語を抽出できません: {diag}")
            continue
        word = match.group(1)
        actual_counts[word] = actual_counts.get(word, 0) + 1
        actual_pairs.add((path, word))
        actual_docs.add(path)

    if len(adr_forbids) != 23:
        errors.append(f"111 ADR の GLOSSARY-FORBID-TERM 件数が 23 ではありません: {len(adr_forbids)}")
    if len(actual_docs) != EXPECTED_KNOWN_ADR_FORBID_DOC_COUNT:
        errors.append(
            f"111 ADR の GLOSSARY-FORBID-TERM 対象文書数が {EXPECTED_KNOWN_ADR_FORBID_DOC_COUNT} ではありません: "
            f"{len(actual_docs)}"
        )
    if actual_counts != EXPECTED_KNOWN_ADR_FORBID_COUNTS:
        errors.append(
            f"GLOSSARY-FORBID-TERM の語別件数不一致: actual={actual_counts}, expected={EXPECTED_KNOWN_ADR_FORBID_COUNTS}"
        )
    if actual_pairs != EXPECTED_KNOWN_ADR_FORBID_PAIRS:
        errors.append(
            f"GLOSSARY-FORBID-TERM の文書・語組不一致: "
            f"missing={sorted(EXPECTED_KNOWN_ADR_FORBID_PAIRS - actual_pairs)}, "
            f"extra={sorted(actual_pairs - EXPECTED_KNOWN_ADR_FORBID_PAIRS)}"
        )

    adr_sizes = [
        d
        for d in diagnostics
        if d.get("code") == "ADR-SIZE" and d.get("path") in adr_paths
    ]
    actual_size_paths = {str(d.get("path")) for d in adr_sizes}
    if len(adr_sizes) != 12 or actual_size_paths != EXPECTED_KNOWN_ADR_SIZE_PATHS:
        errors.append(
            f"ADR-SIZE（期待 12 件）不一致: count={len(adr_sizes)}, "
            f"missing={sorted(EXPECTED_KNOWN_ADR_SIZE_PATHS - actual_size_paths)}, "
            f"extra={sorted(actual_size_paths - EXPECTED_KNOWN_ADR_SIZE_PATHS)}"
        )

    return errors


def validate_generated_glossary_adr108_links(glossary_md: str, adr108_spec_md: str) -> list[str]:
    """docs/glossary.md と docs/specs/ADR-108.md 間の ADR-108 双方向リンクを検査する。"""
    errors: list[str] = []
    for term_id in sorted(ADR_108_PROMOTED_TERM_IDS):
        matched_line = next(
            (line for line in glossary_md.splitlines() if f"| `{term_id}` |" in line),
            None,
        )
        if matched_line is None:
            errors.append(f"docs/glossary.md に {term_id} の行がありません")
        elif "[ADR-108](specs/ADR-108.md)" not in matched_line:
            errors.append(f"docs/glossary.md の {term_id} 行に `[ADR-108](specs/ADR-108.md)` がありません")

        if f"| `{term_id}` |" not in adr108_spec_md:
            errors.append(f"docs/specs/ADR-108.md の登場用語表に {term_id} がありません")
    return errors


def count_existing_spec_legacy_adr_links(spec_texts: dict[str, str]) -> dict[str, int]:
    """`.spec/decisions/` を除く `.spec/` 配下の旧 `10_決定記録/` 相対リンク件数をサブディレクトリ別に数える。"""
    counts: dict[str, int] = {}
    for rel_path, text in sorted(spec_texts.items()):
        for _, target in extract_relative_links(text):
            if "10_決定記録" in target:
                subdir = rel_path.split("/")[1]
                counts[subdir] = counts.get(subdir, 0) + 1
    return counts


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


def _load_legacy_adrs() -> tuple[dict[str, str], dict[str, frozenset[str]]]:
    """旧 `docs/02.設計書/10_決定記録/ADR-*.md` 111 件の本文と、既存切れリンク URL 集合を採取する。"""
    source_texts: dict[str, str] = {}
    broken_by_adr: dict[str, frozenset[str]] = {}
    for path in sorted(LEGACY_ADR_DIR.glob("ADR-*.md")):
        aid = path.name.split("_", 1)[0]
        text = path.read_text(encoding="utf-8")
        source_texts[aid] = text
        broken: set[str] = set()
        for _, raw_target in extract_relative_links(text):
            resolved = collapse_relative_target(LEGACY_ADR_DIR_PARTS, raw_target)
            if resolved is None or not (ROOT / resolved).exists():
                broken.add(raw_target)
        broken_by_adr[aid] = frozenset(broken)
    return source_texts, broken_by_adr


def _verify_three_tier_links(workspace: Path, *, check_root_only: bool = False) -> tuple[int, int]:
    """`.spec/decisions/`・`docs/specs/`・`docs/archive/` の 3 階層で全相対リンクの実在解決を検証する。

    `check_root_only=True` のときは `workspace`（独立 `doc build` コミット前でも可）上で、
    新規生成先 9 リンク以外（独立 `doc build` コミット後は 9 リンクも含む全件）を検証する。
    戻り値は `(total_links, new_generated_link_count)`。
    """
    docs_built = (workspace / "docs/book/decisions.md").is_file()
    total_links = 0
    new_generated_links = 0

    for aid in ALL_ADR_IDS:
        is_superseded = aid in SUPERSEDED_ADR_SET
        spec_path = workspace / ".spec/decisions" / f"{aid}.md"
        text = spec_path.read_text(encoding="utf-8")

        if check_root_only:
            tiers: tuple[tuple[tuple[str, ...], str], ...] = (
                ((".spec", "decisions"), text),
            )
            if docs_built:
                pub_parts = ("docs", "archive") if is_superseded else ("docs", "specs")
                pub_text = (workspace.joinpath(*pub_parts, f"{aid}.md")).read_text(encoding="utf-8")
                tiers = (*tiers, (pub_parts, pub_text))
        else:
            pub_parts = ("docs", "archive") if is_superseded else ("docs", "specs")
            pub_text = (workspace.joinpath(*pub_parts, f"{aid}.md")).read_text(encoding="utf-8")
            tiers = (
                ((".spec", "decisions"), text),
                (pub_parts, pub_text),
            )

        later_lines = later_revision_line_numbers(text)
        for tier_idx, (base_parts, tier_text) in enumerate(tiers):
            for lineno, raw_target in extract_relative_links(tier_text):
                if tier_idx == 0 and lineno not in later_lines:
                    total_links += 1
                resolved = collapse_relative_target(base_parts, raw_target)
                if resolved is None:
                    raise AssertionError(
                        f"{'/'.join(base_parts)}/{aid}.md:L{lineno} のリンク {raw_target!r} がルート外です"
                    )
                if resolved in FORBIDDEN_LEGACY_LINK_TARGETS or resolved.startswith("docs/02.設計書/10_決定記録/"):
                    raise AssertionError(
                        f"{'/'.join(base_parts)}/{aid}.md:L{lineno} に旧移管済み/旧README/旧用語集リンクが残っています: "
                        f"{raw_target!r} -> {resolved}"
                    )
                is_planned_new = resolved in PLANNED_NEW_GENERATED_TARGETS
                if tier_idx == 0 and is_planned_new and lineno not in later_lines:
                    new_generated_links += 1
                if check_root_only and not docs_built and is_planned_new:
                    continue
                if not (workspace / resolved).exists():
                    raise AssertionError(
                        f"{'/'.join(base_parts)}/{aid}.md:L{lineno} のリンク {raw_target!r} -> {resolved} が実在しません"
                    )

    return total_links, new_generated_links


class SelfAdrBaselineSpecTests(unittest.TestCase):
    """REQ-024 AC-01〜AC-05: 111 ベースライン ADR 移管・3 階層リンク・decisions 章・ADR-108 昇格・安全生成。"""

    def test_ac01_baseline_111_adr_parity_tags_ears_clean_and_legacy_untouched(self) -> None:
        """AC-01: 111 ADR の存在・状態・2 行要約・原文突合・EARS-AI 誤爆 0・check/lint clean・旧 112 件保持。"""
        self.assertTrue(DECISIONS_DIR.is_dir() and not DECISIONS_DIR.is_symlink())
        # ADR-112 以降は正本の .spec/decisions/ へ直接加えるので、111 件のほかに許す
        actual_entries = sorted(p.name for p in DECISIONS_DIR.iterdir() if not is_later_adr_id(p.name.removesuffix(".md")))
        expected_entries = [f"{aid}.md" for aid in ALL_ADR_IDS]
        self.assertEqual(actual_entries, expected_entries)

        # 旧 docs/02.設計書/10_決定記録/（README.md + 111 ADR = 112 ファイル）が保持されていること
        legacy_files = sorted(
            p.name for p in LEGACY_ADR_DIR.iterdir() if p.is_file() and not p.is_symlink()
        )
        self.assertEqual(len(legacy_files), 112, f"旧 10_決定記録/ のファイル数が 112 ではありません: {len(legacy_files)}")
        self.assertIn("README.md", legacy_files)
        self.assertEqual(
            digest_named_files({name: (LEGACY_ADR_DIR / name).read_bytes() for name in legacy_files}),
            EXPECTED_LEGACY_ADR_DIGEST,
            "旧 10_決定記録/ の内容が変わっています（構成 5 までは変更も削除もしない。新しい ADR は .spec/decisions/ へ加える）",
        )

        adr_texts: dict[str, str] = {}
        for aid in ALL_ADR_IDS:
            path = DECISIONS_DIR / f"{aid}.md"
            self.assertTrue(path.is_file() and not path.is_symlink(), f"通常ファイルではありません: {path}")
            adr_texts[aid] = path.read_text(encoding="utf-8")

        # 移管の後に ADR-112 以降が加えた部分改訂の記録を除いて、移管した時の本文と突き合わせる
        for aid, text in adr_texts.items():
            missing = [ref for ref in sorted(later_revision_ids(text)) if not (DECISIONS_DIR / f"{ref}.md").is_file()]
            self.assertEqual(missing, [], f"{aid}: 部分改訂の記録にある後継の ADR が .spec/decisions/ にありません")
        adr_texts = {aid: strip_later_revisions(text) for aid, text in adr_texts.items()}
        source_texts, broken_by_adr = _load_legacy_adrs()
        # 55 件は延べ数。broken_by_adr は URL の集合なので、本文での出現回数を数える
        broken_occurrences = sum(
            1
            for aid, text in source_texts.items()
            for _, raw_target in extract_relative_links(text)
            if raw_target in broken_by_adr[aid]
        )
        self.assertEqual(broken_occurrences, 55)
        self.assertEqual(validate_adr_baseline_parity(adr_texts, source_texts, broken_by_adr), [])
        self.assertEqual(validate_adr_link_targets(adr_texts, source_texts, broken_by_adr), [])

        index_res = _run_bitz(["index", "--format", "json"], cwd=ROOT)
        self.assertEqual(index_res.returncode, 0, index_res.stderr)
        index_payload = json.loads(index_res.stdout)
        docs_by_id = {d.get("id"): d for d in index_payload.get("documents", [])}
        for aid in ALL_ADR_IDS:
            self.assertIn(aid, docs_by_id, f"bitz index に {aid} がありません")
            self.assertEqual(
                docs_by_id[aid].get("statements"),
                [],
                f"{aid} に規範文が検出されました（EARS-AI 誤爆）: {docs_by_id[aid].get('statements')}",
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

        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            lint_res.returncode,
            0,
            f"bitz-sdd lint failed ({lint_res.returncode})\nstdout:\n{lint_res.stdout}\nstderr:\n{lint_res.stderr}",
        )
        lint_payload = json.loads(lint_res.stdout)
        accept_tag_diags = [d for d in lint_payload.get("diagnostics", []) if d.get("code") == "ADR-ACCEPT-TAGS"]
        self.assertEqual(accept_tag_diags, [], f"ADR-ACCEPT-TAGS 診断があります: {accept_tag_diags}")

    def test_ac02_three_tier_relative_links_legacy_zero_and_existing_spec_95_links_unchanged(self) -> None:
        """AC-02: 3 階層相対リンク 0 切れ・TECH-010 15 件変換・旧リンク 0 件・既存 .spec/ 95 リンク不変。"""
        # 1. ROOT 上のリンク検証（独立 doc build コミット前は 9 リンク除外、コミット後は全件）
        total_links, new_gen_links = _verify_three_tier_links(ROOT, check_root_only=True)
        self.assertEqual(total_links, 447, f"生存相対リンク数が 447 ではありません: {total_links}")
        self.assertEqual(
            new_gen_links,
            EXPECTED_NEW_GENERATED_LINK_COUNT,
            f"新規生成先リンク数が {EXPECTED_NEW_GENERATED_LINK_COUNT} ではありません: {new_gen_links}",
        )

        # 2. 04_適合fixture仕様.md 全 15 件が ../../docs/specs/TECH-010.md へ変換されていることを検証
        tech010_links = 0
        adr053_tech010_links = 0
        for aid in ALL_ADR_IDS:
            text = strip_later_revisions((DECISIONS_DIR / f"{aid}.md").read_text(encoding="utf-8"))
            for _, raw_target in extract_relative_links(text):
                if raw_target.split("#", 1)[0] == "../../docs/specs/TECH-010.md":
                    tech010_links += 1
                    if aid == "ADR-053":
                        adr053_tech010_links += 1
        self.assertEqual(tech010_links, EXPECTED_FIXTURE_SPEC_TECH010_COUNT)
        self.assertGreaterEqual(adr053_tech010_links, 1, "ADR-053 の TECH-010.md リンクがありません")

        # 3. 隔離 doc build 出力上の 3 階層（.spec/decisions/・docs/specs/・docs/archive/）で 9 リンク含む全件解決を検証
        with tempfile.TemporaryDirectory(prefix="bitz-adr-links-build-") as temporary:
            isolated = _copy_isolated_workspace(Path(temporary) / "repo")
            build_res = _run_bitz_sdd(["doc", "build", "--format", "json"], cwd=isolated)
            self.assertEqual(
                build_res.returncode,
                0,
                f"doc build failed ({build_res.returncode})\nstdout:\n{build_res.stdout}\nstderr:\n{build_res.stderr}",
            )
            iso_total, iso_new = _verify_three_tier_links(isolated, check_root_only=False)
            self.assertEqual(iso_total, 447)
            self.assertEqual(iso_new, EXPECTED_NEW_GENERATED_LINK_COUNT)

        # 4. 既存 .spec/ 側 95 リンク（technical 88 / requirements 6 / plans 1）が無変更であること
        spec_texts: dict[str, str] = {}
        for path in sorted((ROOT / ".spec").rglob("*.md")):
            rel = path.relative_to(ROOT).as_posix()
            if rel.startswith(".spec/decisions/"):
                continue
            spec_texts[rel] = path.read_text(encoding="utf-8")
        actual_legacy_counts = count_existing_spec_legacy_adr_links(spec_texts)
        self.assertEqual(actual_legacy_counts, EXPECTED_EXISTING_SPEC_LEGACY_ADR_COUNTS)

        # 5. bitz-sdd lint で LINK-BROKEN 0 件
        lint_res = _run_bitz_sdd(["lint", "--format", "json"], cwd=ROOT)
        self.assertEqual(
            lint_res.returncode,
            0,
            f"bitz-sdd lint failed ({lint_res.returncode})\nstdout:\n{lint_res.stdout}\nstderr:\n{lint_res.stderr}",
        )
        lint_payload = json.loads(lint_res.stdout)
        broken_links = [d for d in lint_payload.get("diagnostics", []) if d.get("code") == "LINK-BROKEN"]
        self.assertEqual(broken_links, [], f"LINK-BROKEN 診断があります: {broken_links}")

    def test_ac03_bitz_doc_yaml_decisions_chapter_and_lint_config_clean(self) -> None:
        """AC-03: bitz-doc.yaml の sdd-extension(REQ-024) と decisions 章(accepted 100 件)・lint clean。"""
        config = YAML(typ="safe", pure=True).load(DOC_CONFIG_PATH.read_text(encoding="utf-8"))
        self.assertEqual(validate_doc_config_decisions(config), [])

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

    def test_ac04_glossary_adr108_promotion_and_known_warnings(self) -> None:
        """AC-04: 用語集 ADR-108 5 語昇格（198/206 語）・用語集 6 診断 0 件・既知警告 23 件＋12 件一致。"""
        yaml = YAML(typ="safe", pure=True)
        parsed_files = {
            entry.name: yaml.load(entry.read_text(encoding="utf-8"))
            for entry in sorted(GLOSSARY_DIR.glob("*.yaml"))
        }
        self.assertEqual(validate_glossary_adr108_promotion(parsed_files), [])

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
        self.assertEqual(validate_adr_known_warnings(diags), [])

    def test_ac05_isolated_doc_build_check_and_handwritten_assets_preserved(self) -> None:
        """AC-05: 隔離コピーで doc build → --check 通過、decisions/specs 100/archive 11/ADR-108 双方向リンク生成、手書き 6 項目不変。"""
        root_manifest_before = (
            hashlib.sha256((ROOT / "docs/.bitz-doc-manifest.json").read_bytes()).hexdigest()
            if (ROOT / "docs/.bitz-doc-manifest.json").is_file()
            else None
        )
        root_book_before = (
            sorted(p.name for p in (ROOT / "docs/book").glob("*.md"))
            if (ROOT / "docs/book").is_dir()
            else []
        )

        with tempfile.TemporaryDirectory(prefix="bitz-adr-baseline-build-") as temporary:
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

            # decisions 章・accepted 100 件 (specs/)・superseded 11 件 (archive/)・glossary.md の登録確認
            expected_generated = [
                "glossary.md",
                "book/decisions.md",
                *(f"specs/{aid}.md" for aid in ACCEPTED_ADR_IDS),
                *(f"archive/{aid}.md" for aid in SUPERSEDED_ADR_IDS),
            ]
            for rel in expected_generated:
                self.assertIn(rel, manifest_files, f"マニフェストに {rel} がありません")
                self.assertTrue((isolated / "docs" / rel).is_file(), f"生成物 {rel} が存在しません")

            # superseded 11 件が specs/ へ出ていないこと・unclassified.md 不在
            for sid in SUPERSEDED_ADR_IDS:
                self.assertNotIn(f"specs/{sid}.md", manifest_files)
                self.assertFalse((isolated / "docs/specs" / f"{sid}.md").exists())
            self.assertNotIn("book/unclassified.md", manifest_files)
            self.assertFalse((isolated / "docs/book/unclassified.md").exists())

            # docs/glossary.md と docs/specs/ADR-108.md の双方向リンク検証
            glossary_md = (isolated / "docs/glossary.md").read_text(encoding="utf-8")
            adr108_spec_md = (isolated / "docs/specs/ADR-108.md").read_text(encoding="utf-8")
            self.assertEqual(validate_generated_glossary_adr108_links(glossary_md, adr108_spec_md), [])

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
        root_book_after = (
            sorted(p.name for p in (ROOT / "docs/book").glob("*.md"))
            if (ROOT / "docs/book").is_dir()
            else []
        )
        self.assertEqual(root_manifest_after, root_manifest_before)
        self.assertEqual(root_book_after, root_book_before)


if __name__ == "__main__":
    unittest.main()
