"""Doc IR の構築と GFM レンダリング（spec/13_doc_build.md §4〜§5・§7.3〜§7.5）。"""

from __future__ import annotations

import posixpath
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from bitz_sdd.connections import DECISION_PREFIX, TASK_PREFIX, core_relations, id_prefix, kind_of, target_id
from bitz_sdd.coreindex import IndexDocument
from bitz_sdd.doc_config import DocConfig, superseded_qualified_ids
from bitz_sdd.doclinks import REPLACEMENT, node_name
from bitz_sdd.glossary_rules import GlossaryFile, GlossaryTerm, superseded_ids
from bitz_sdd.msplan_rules import exit_references
from bitz_sdd.notes import NoteFile
from bitz_sdd.plans import MS, PLAN, PlanDocument
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body, inline_code_spans, normalize_newlines

_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_BLOCKQUOTE_RE = re.compile(r"^\s*>")
_TABLE_RE = re.compile(r"^\s*\|")
_OPEN_TAG = "OPEN"
_REFINES = "refines"
_ADDRESSES = "addresses"
_COVERS_LABEL = "covers"
_MUST_MODALITY = "MUST"
_KIND_ORDER = ("REQ", "TECH", "ADR", "TASK", "NOTE", "MS", "PLAN")


@dataclass(frozen=True)
class DocItem:
    """ドキュメント生成に使う1文書の中間表現（Doc IR）。"""

    id: str
    kind: str
    prefix: str
    path: str
    title: str
    status: str
    summary: str
    body: Body
    frontmatter: dict[str, Any]
    relations: tuple[tuple[str, str], ...]
    archived: bool
    superseded: bool
    active_book: bool
    output_rel: str
    statements: tuple[dict[str, Any], ...] = ()
    implements: tuple[str, ...] = ()
    tests: tuple[dict[str, Any], ...] = ()
    changes: tuple[str, ...] = ()
    workspace_id: str = ""
    qualified_relations: tuple[tuple[str, str, str], ...] = ()


@dataclass
class DocIR:
    """1ワークスペース分の Doc IR（単一・複合共通）。"""

    schemas: Schemas
    config: DocConfig
    workspace_id: str
    items: list[DocItem]
    by_id: dict[str, DocItem]
    glossary_files: list[GlossaryFile]
    incoming_relations: dict[str, list[tuple[str, str, str]]] = field(default_factory=dict)
    tests_by_statement: dict[str, list[str]] = field(default_factory=dict)
    refines_by_target: dict[str, list[str]] = field(default_factory=dict)
    addresses_by_target: dict[str, list[str]] = field(default_factory=dict)
    is_multi: bool = False
    workspace_path: str = "."
    root_output_dir: str = ""
    global_by_key: dict[tuple[str, str], DocItem] = field(default_factory=dict)
    qualified_incoming: dict[tuple[str, str], list[tuple[str, str, str, str]]] = field(default_factory=dict)
    qualified_tests_by_statement: dict[tuple[str, str], list[str]] = field(default_factory=dict)
    qualified_refines_by_target: dict[tuple[str, str], list[tuple[str, str]]] = field(default_factory=dict)
    qualified_addresses_by_target: dict[tuple[str, str], list[tuple[str, str]]] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkspaceDocInput:
    """複合ワークスペースの1ワークスペース分の読込み済み入力。"""

    workspace_id: str
    workspace_path: str
    config: DocConfig
    core_entries: list[tuple[IndexDocument, Body, dict[str, Any]]]
    notes: list[NoteFile]
    plans: list[PlanDocument]
    glossary_files: list[GlossaryFile]


@dataclass
class MultiDocIR:
    """複合ワークスペース全体の Doc IR（13_doc_build §7.3〜§7.5）。"""

    schemas: Schemas
    root_output_dir: str
    root_config: DocConfig
    workspaces: list[DocIR]
    cross_edges: list[tuple[str, str, str]]


def escape_cell(text: str) -> str:
    """GFM テーブルセル内の `|` と改行をエスケープする（13_doc_build §5.3）。"""
    return normalize_newlines(text).replace("|", "\\|").replace("\n", "<br>")


def code_span(text: str) -> str:
    """インラインコードスパンで包む。"""
    max_run = 0
    current = 0
    for ch in text:
        if ch == "`":
            current += 1
            if current > max_run:
                max_run = current
        else:
            current = 0
    ticks = "`" * (max_run + 1)
    if text.startswith("`") or text.endswith("`") or (text and text.strip() == ""):
        return f"{ticks} {text} {ticks}"
    return f"{ticks}{text}{ticks}"


def cell_code(text: str) -> str:
    """テーブルセル内のインラインコードスパン。"""
    return escape_cell(code_span(text))


def escape_mermaid_label(schemas: Schemas, text: str) -> str:
    """Mermaid ラベル内の文字をエスケープする（13_doc_build §5.3、11_links §5）。"""
    escaped_chars = schemas.mermaid_escaped + "[]"
    pieces: list[str] = []
    for character in text:
        if character in escaped_chars:
            pieces.append(f"#{ord(character)};")
        elif unicodedata.category(character) == "Cc" or character in schemas.mermaid_replaced_separators:
            pieces.append(REPLACEMENT)
        else:
            pieces.append(character)
    return "".join(pieces)


def _fence_for(lines: list[str]) -> str:
    """内容と衝突しないバッククォートフェンスを返す。"""
    max_run = 2
    for line in lines:
        for match in re.finditer(r"`+", line):
            width = match.end() - match.start()
            if width > max_run:
                max_run = width
    return "`" * (max_run + 1)


def _rel_link(from_rel: str, to_rel: str) -> str:
    from_dir = posixpath.dirname(from_rel)
    return posixpath.relpath(to_rel, from_dir or ".")


def _first_paragraph(body: Body, indexes: range) -> str:
    """見出し・箇条書き・コードブロック・引用・表を除く最初の非空行の並びを1行にまとめる（§4.2）。"""
    heading_indexes = {heading.index for heading in body.headings}
    collected: list[str] = []
    for index in indexes:
        if body.in_code[index] or index in heading_indexes:
            if collected:
                break
            continue
        line = body.lines[index]
        if body.is_blank(line):
            if collected:
                break
            continue
        if _BULLET_RE.match(line) or _BLOCKQUOTE_RE.match(line) or _TABLE_RE.match(line):
            if collected:
                break
            continue
        collected.append(line.strip())
    return " ".join(collected).strip()


def extract_summary(schemas: Schemas, frontmatter: dict[str, Any], body: Body) -> str:
    """1行要約を取得する（13_doc_build §4.2）。"""
    x_summary = frontmatter.get("x-summary")
    if isinstance(x_summary, str):
        cleaned = " ".join(normalize_newlines(x_summary).split()).strip()
        if cleaned:
            return cleaned
    h2_by_name: dict[str, Any] = {}
    for heading in body.headings:
        if heading.level == 2 and heading.name not in h2_by_name:
            h2_by_name[heading.name] = heading
    for name in schemas.doc_summary_heading_priority:
        heading = h2_by_name.get(name)
        if heading is not None:
            paragraph = _first_paragraph(body, body.section_range(heading))
            if paragraph:
                return paragraph
    return _first_paragraph(body, range(len(body.lines)))


def _unique_pairs(pairs: list[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    seen: set[tuple[str, str]] = set()
    result: list[tuple[str, str]] = []
    for pair in pairs:
        if pair not in seen:
            seen.add(pair)
            result.append(pair)
    return tuple(result)


def _unique_triples(triples: list[tuple[str, str, str]]) -> tuple[tuple[str, str, str], ...]:
    seen: set[tuple[str, str, str]] = set()
    result: list[tuple[str, str, str]] = []
    for triple in triples:
        if triple not in seen:
            seen.add(triple)
            result.append(triple)
    return tuple(result)


def _qualified_core_relations(schemas: Schemas, item: IndexDocument, workspace_id: str) -> tuple[tuple[str, str, str], ...]:
    """Core 文書の関係（別ワークスペース参照を含む Core 5 語彙、ADR の x-derived-from、TASK の x-plan）。"""
    source_rels = item.all_relations if item.all_relations else tuple((k, workspace_id, v) for k, v in item.relations)
    triples: list[tuple[str, str, str]] = [
        (kind, target_ws, value) for kind, target_ws, value in source_rels if kind in schemas.core_relations
    ]
    prefix = id_prefix(item.id)
    if prefix == DECISION_PREFIX and schemas.derived_from_relation in item.extensions:
        value = item.extensions[schemas.derived_from_relation]
        if not any(True for _ in schemas.note_id_array_validator.iter_errors(value)):
            triples += [(schemas.derived_from_relation, workspace_id, element) for element in value]
    if prefix == TASK_PREFIX and schemas.plan_relation in item.extensions:
        value = item.extensions[schemas.plan_relation]
        if not any(True for _ in schemas.x_plan_validator.iter_errors(value)):
            triples.append((schemas.plan_relation, workspace_id, value))
    return _unique_triples(triples)


def _build_workspace_items(
    schemas: Schemas,
    workspace_id: str,
    core_entries: list[tuple[IndexDocument, Body, dict[str, Any]]],
    notes: list[NoteFile],
    plans: list[PlanDocument],
    superseded_keys: set[tuple[str, str]],
    output_prefix: str,
) -> list[DocItem]:
    """1ワークスペース分の DocItem 一覧を構築する。"""
    archive_statuses = set(schemas.doc_archive_statuses)
    items: list[DocItem] = []

    for index_doc, body, frontmatter in core_entries:
        prefix = id_prefix(index_doc.id)
        is_superseded = (workspace_id, index_doc.id) in superseded_keys
        is_archived = index_doc.status in archive_statuses or is_superseded
        is_active_book = schemas.doc_active_book_statuses.get(prefix) == index_doc.status and not is_superseded
        output_rel = f"{output_prefix}archive/{index_doc.id}.md" if is_archived else f"{output_prefix}specs/{index_doc.id}.md"
        relations = tuple(core_relations(schemas, index_doc))
        qualified_relations = _qualified_core_relations(schemas, index_doc, workspace_id)
        summary = extract_summary(schemas, frontmatter, body)
        items.append(
            DocItem(
                id=index_doc.id,
                kind=kind_of(schemas, index_doc.id),
                prefix=prefix,
                path=index_doc.path,
                title=index_doc.title,
                status=index_doc.status,
                summary=summary,
                body=body,
                frontmatter=frontmatter,
                relations=relations,
                archived=is_archived,
                superseded=is_superseded,
                active_book=is_active_book,
                output_rel=output_rel,
                statements=index_doc.statements,
                implements=index_doc.implements,
                tests=index_doc.tests,
                changes=index_doc.changes,
                workspace_id=workspace_id,
                qualified_relations=qualified_relations,
            )
        )

    for note in notes:
        if not note.usable or note.document is None:
            continue
        status = str(note.frontmatter["status"])
        title = str(note.frontmatter["title"])
        body = note.document.body(schemas)
        prefix = id_prefix(note.id)
        is_archived = status in archive_statuses
        output_rel = f"{output_prefix}archive/{note.id}.md" if is_archived else f"{output_prefix}specs/{note.id}.md"
        relations = _unique_pairs([(name, value) for name in schemas.note_relations for value in note.relation(name)])
        qualified_relations = tuple((name, workspace_id, value) for name, value in relations)
        items.append(
            DocItem(
                id=note.id,
                kind=kind_of(schemas, note.id),
                prefix=prefix,
                path=note.path,
                title=title,
                status=status,
                summary=extract_summary(schemas, note.frontmatter, body),
                body=body,
                frontmatter=note.frontmatter,
                relations=relations,
                archived=is_archived,
                superseded=False,
                active_book=False,
                output_rel=output_rel,
                workspace_id=workspace_id,
                qualified_relations=qualified_relations,
            )
        )

    for plan_doc in plans:
        if not plan_doc.usable or not plan_doc.readable:
            continue
        status = str(plan_doc.frontmatter["status"])
        title = str(plan_doc.frontmatter["title"])
        body = plan_doc.body(schemas)
        prefix = id_prefix(plan_doc.id)
        is_archived = status in archive_statuses
        output_rel = f"{output_prefix}archive/{plan_doc.id}.md" if is_archived else f"{output_prefix}specs/{plan_doc.id}.md"
        names = schemas.milestone_relations if plan_doc.kind == MS else schemas.plan_relations
        pairs = [(name, value) for name in names for value in plan_doc.relation(name)]
        if plan_doc.kind == PLAN:
            pairs += [(schemas.exit_relation, value) for value in exit_references(plan_doc)]
        unique_pairs = _unique_pairs(pairs)
        qualified_relations = tuple((name, workspace_id, value) for name, value in unique_pairs)
        items.append(
            DocItem(
                id=plan_doc.id,
                kind=kind_of(schemas, plan_doc.id),
                prefix=prefix,
                path=plan_doc.path,
                title=title,
                status=status,
                summary=extract_summary(schemas, plan_doc.frontmatter, body),
                body=body,
                frontmatter=plan_doc.frontmatter,
                relations=unique_pairs,
                archived=is_archived,
                superseded=False,
                active_book=False,
                output_rel=output_rel,
                workspace_id=workspace_id,
                qualified_relations=qualified_relations,
            )
        )

    items.sort(key=lambda item: (item.id, item.path))
    return items


def _build_global_indexes(
    schemas: Schemas,
    all_items: list[DocItem],
) -> tuple[
    dict[tuple[str, str], DocItem],
    dict[tuple[str, str], list[tuple[str, str, str, str]]],
    dict[tuple[str, str], list[str]],
    dict[tuple[str, str], list[tuple[str, str]]],
    dict[tuple[str, str], list[tuple[str, str]]],
]:
    """全ワークスペース横断の逆引き・テスト対応インデックスを (workspaceId, id) キーで構築する（§7.4）。"""
    global_by_key: dict[tuple[str, str], DocItem] = {}
    for item in all_items:
        global_by_key.setdefault((item.workspace_id, item.id), item)

    incoming: dict[tuple[str, str], set[tuple[str, str, str, str]]] = {}
    refines: dict[tuple[str, str], set[tuple[str, str]]] = {}
    addresses: dict[tuple[str, str], set[tuple[str, str]]] = {}
    for item in all_items:
        for rel_type, target_ws, raw_value in item.qualified_relations:
            tid = target_id(schemas, raw_value)
            if tid is not None and (target_ws, tid) != (item.workspace_id, item.id):
                incoming.setdefault((target_ws, tid), set()).add((rel_type, item.workspace_id, item.id, raw_value))
            if rel_type == _REFINES:
                refines.setdefault((target_ws, raw_value), set()).add((item.workspace_id, item.id))
                if tid is not None and tid != raw_value:
                    refines.setdefault((target_ws, tid), set()).add((item.workspace_id, item.id))
            if rel_type == _ADDRESSES:
                addresses.setdefault((target_ws, raw_value), set()).add((item.workspace_id, item.id))
                if tid is not None and tid != raw_value:
                    addresses.setdefault((target_ws, tid), set()).add((item.workspace_id, item.id))

    tests_map: dict[tuple[str, str], set[str]] = {}
    for item in all_items:
        for test in item.tests:
            test_path = test.get("path")
            covers = test.get("covers")
            if not isinstance(test_path, str) or not isinstance(covers, list):
                continue
            for cover in covers:
                if not isinstance(cover, dict):
                    continue
                cover_ws = cover.get("workspaceId")
                cover_target = cover.get("target")
                if isinstance(cover_ws, str) and isinstance(cover_target, str):
                    display = test_path if item.workspace_id == cover_ws else f"{item.workspace_id}::{test_path}"
                    tests_map.setdefault((cover_ws, cover_target), set()).add(display)

    return (
        global_by_key,
        {k: sorted(v) for k, v in incoming.items()},
        {k: sorted(v) for k, v in tests_map.items()},
        {k: sorted(v) for k, v in refines.items()},
        {k: sorted(v) for k, v in addresses.items()},
    )


def build_doc_ir(
    schemas: Schemas,
    config: DocConfig,
    workspace_id: str,
    core_entries: list[tuple[IndexDocument, Body, dict[str, Any]]],
    notes: list[NoteFile],
    plans: list[PlanDocument],
    glossary_files: list[GlossaryFile],
) -> DocIR:
    """単一ワークスペースの読込み済み文書群から決定論的な Doc IR を構築する。"""
    index_docs = [entry[0] for entry in core_entries]
    superseded = superseded_ids(schemas.doc_active_book_statuses, index_docs)
    superseded_keys = {(workspace_id, doc_id) for doc_id in superseded}
    items = _build_workspace_items(schemas, workspace_id, core_entries, notes, plans, superseded_keys, "")

    by_id: dict[str, DocItem] = {}
    for item in items:
        by_id.setdefault(item.id, item)

    global_by_key, q_incoming, q_tests, q_refines, q_addresses = _build_global_indexes(schemas, items)

    ordered_glossary = sorted(
        glossary_files,
        key=lambda gf: (0, gf.order, gf.name) if gf.order is not None else (1, 0, gf.name),
    )

    return DocIR(
        schemas=schemas,
        config=config,
        workspace_id=workspace_id,
        items=items,
        by_id=by_id,
        glossary_files=ordered_glossary,
        incoming_relations={
            doc_id: [(rel, src_id, raw) for rel, _src_ws, src_id, raw in entries]
            for (ws, doc_id), entries in q_incoming.items()
            if ws == workspace_id
        },
        tests_by_statement={stmt_id: paths for (ws, stmt_id), paths in q_tests.items() if ws == workspace_id},
        refines_by_target={
            target: [src_id for _src_ws, src_id in entries]
            for (ws, target), entries in q_refines.items()
            if ws == workspace_id
        },
        addresses_by_target={
            target: [src_id for _src_ws, src_id in entries]
            for (ws, target), entries in q_addresses.items()
            if ws == workspace_id
        },
        is_multi=False,
        workspace_path=".",
        root_output_dir=config.output_dir,
        global_by_key=global_by_key,
        qualified_incoming=q_incoming,
        qualified_tests_by_statement=q_tests,
        qualified_refines_by_target=q_refines,
        qualified_addresses_by_target=q_addresses,
    )


def build_multi_doc_ir(
    schemas: Schemas,
    root_output_dir: str,
    root_config: DocConfig,
    workspace_inputs: list[WorkspaceDocInput],
) -> MultiDocIR:
    """複合ワークスペースの全ワークスペース入力から決定論的な MultiDocIR を構築する（§7.3〜§7.5）。"""
    all_index_docs = [entry[0] for ws_input in workspace_inputs for entry in ws_input.core_entries]
    superseded_keys = superseded_qualified_ids(schemas.doc_active_book_statuses, all_index_docs)

    items_by_ws: list[tuple[WorkspaceDocInput, list[DocItem]]] = []
    all_items: list[DocItem] = []
    for ws_input in workspace_inputs:
        ws_items = _build_workspace_items(
            schemas,
            ws_input.workspace_id,
            ws_input.core_entries,
            ws_input.notes,
            ws_input.plans,
            superseded_keys,
            f"{ws_input.workspace_id}/",
        )
        items_by_ws.append((ws_input, ws_items))
        all_items.extend(ws_items)

    global_by_key, q_incoming, q_tests, q_refines, q_addresses = _build_global_indexes(schemas, all_items)

    ws_irs: list[DocIR] = []
    for ws_input, ws_items in items_by_ws:
        by_id: dict[str, DocItem] = {}
        for item in ws_items:
            by_id.setdefault(item.id, item)
        ordered_glossary = sorted(
            ws_input.glossary_files,
            key=lambda gf: (0, gf.order, gf.name) if gf.order is not None else (1, 0, gf.name),
        )
        ws_irs.append(
            DocIR(
                schemas=schemas,
                config=ws_input.config,
                workspace_id=ws_input.workspace_id,
                items=ws_items,
                by_id=by_id,
                glossary_files=ordered_glossary,
                is_multi=True,
                workspace_path=ws_input.workspace_path,
                root_output_dir=root_output_dir,
                global_by_key=global_by_key,
                qualified_incoming=q_incoming,
                qualified_tests_by_statement=q_tests,
                qualified_refines_by_target=q_refines,
                qualified_addresses_by_target=q_addresses,
            )
        )

    # 横断依存図のエッジ抽出（§7.3 の3）
    catalog_ids = {ws_input.workspace_id for ws_input in workspace_inputs}
    core_rel_set = set(schemas.core_relations)
    cross_edges_set: set[tuple[str, str, str]] = set()
    for ws_input in workspace_inputs:
        src_ws = ws_input.workspace_id
        for index_doc, _, _ in ws_input.core_entries:
            for rel_type, target_ws, _ in index_doc.all_relations:
                if rel_type in core_rel_set and target_ws != src_ws and target_ws in catalog_ids:
                    cross_edges_set.add((src_ws, rel_type, target_ws))
            for test in index_doc.tests:
                covers = test.get("covers")
                if not isinstance(covers, list):
                    continue
                for cover in covers:
                    if not isinstance(cover, dict):
                        continue
                    cws = cover.get("workspaceId")
                    if isinstance(cws, str) and cws != src_ws and cws in catalog_ids:
                        cross_edges_set.add((src_ws, _COVERS_LABEL, cws))

    return MultiDocIR(
        schemas=schemas,
        root_output_dir=root_output_dir,
        root_config=root_config,
        workspaces=ws_irs,
        cross_edges=sorted(cross_edges_set),
    )


def _wrap_page(schemas: Schemas, lines: list[str]) -> bytes:
    """先頭生成マーカーを付与し、LF・末尾改行ありの UTF-8 バイト列にする。"""
    output = [schemas.doc_generated_marker, "", *lines]
    text = normalize_newlines("\n".join(output)).rstrip("\n") + "\n"
    return text.encode("utf-8")


def _link_doc(ir: DocIR, from_rel: str, doc_id: str) -> str:
    target = ir.by_id.get(doc_id)
    if target is None:
        return cell_code(doc_id)
    return f"[{escape_cell(doc_id)}]({_rel_link(from_rel, target.output_rel)})"


def _link_qualified_doc(ir: DocIR, from_rel: str, target_ws: str, doc_id: str) -> str:
    """ワークスペース付き参照先のリンク。同一ワークスペースはローカル表記、別ワークスペースは `<ws>::<id>` 表記。"""
    label = doc_id if target_ws == ir.workspace_id else f"{target_ws}::{doc_id}"
    target = ir.global_by_key.get((target_ws, doc_id))
    if target is None:
        return cell_code(label)
    return f"[{escape_cell(label)}]({_rel_link(from_rel, target.output_rel)})"


def _ws_rel(ir: DocIR, page_rel: str) -> str:
    """`<outputDir>` 相対パスを返す（複合ワークスペースでは `<ws-id>/` 接頭辞を付ける）。"""
    return f"{ir.workspace_id}/{page_rel}" if ir.is_multi else page_rel


def _mermaid_block(schemas: Schemas, nodes: list[tuple[str, str]], edges: list[tuple[str, str, str]]) -> list[str]:
    """決定論的な Mermaid graph LR ブロックを生成する。"""
    lines = ["```mermaid", "graph LR"]
    for nid, label in nodes:
        lines.append(f'  {nid}["{escape_mermaid_label(schemas, label)}"]')
    for src, dst, rel in edges:
        lines.append(f"  {src} -->|{escape_mermaid_label(schemas, rel)}| {dst}")
    lines.append("```")
    return lines


def _format_extension_item(item: Any) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        kind = item.get("kind") or item.get("name") or ""
        text = item.get("text") or item.get("value") or ""
        if kind and text:
            return f"[{kind}] {text}"
        if kind:
            return f"[{kind}]"
        if text:
            return str(text)
    return str(item)


def _format_ears_table(ir: DocIR, statements: list[dict[str, Any]], raw_lines: list[str]) -> list[str]:
    """EARS-AI 6列テーブル＋<details>原文を生成する（13_doc_build §5.1）。"""
    schemas = ir.schemas
    lines = [
        "| ID | 実行主体 | 発動条件 | 強度 | 振る舞い・制約 | テスト |",
        "|---|---|---|---|---|---|",
    ]
    for stmt in statements:
        stmt_id = str(stmt.get("id", ""))
        actor = str(stmt.get("actor", ""))
        act = stmt.get("activation") or {}
        act_kind = str(act.get("kind", ""))
        act_label = schemas.doc_activation_labels.get(act_kind, act_kind)
        act_text = act.get("text")
        activation_cell = f"{act_label} {act_text}" if isinstance(act_text, str) and act_text else act_label

        modality = str(stmt.get("modality", ""))
        mod_label = schemas.doc_modality_labels.get(modality, modality)
        reason = stmt.get("reason")
        modality_cell = f"{mod_label}（理由: {reason}）" if isinstance(reason, str) and reason else mod_label

        op = stmt.get("operation") or {}
        op_kind = str(op.get("kind", ""))
        op_label = schemas.doc_operation_labels.get(op_kind, op_kind)
        op_text = str(op.get("text", ""))
        behavior = f"{op_label}: {op_text}" if op_text else op_label
        ext_parts: list[str] = []
        for ext in stmt.get("extensions") or []:
            ext_parts.append(_format_extension_item(ext))
        for ext in stmt.get("unknownExtensions") or []:
            ext_parts.append(_format_extension_item(ext))
        if ext_parts:
            behavior = f"{behavior} {' '.join(ext_parts)}"

        tests = ir.qualified_tests_by_statement.get((ir.workspace_id, stmt_id), [])
        tests_cell = ", ".join(cell_code(path) for path in tests) if tests else "⚠️ 未テスト"

        lines.append(
            f"| {cell_code(stmt_id)} | {cell_code(actor)} | {escape_cell(activation_cell)} "
            f"| {escape_cell(modality_cell)} | {escape_cell(behavior)} | {tests_cell} |"
        )

    fence = _fence_for(raw_lines)
    lines.extend(
        [
            "",
            "<details>",
            "<summary>EARS-AI 原文</summary>",
            "",
            f"{fence}text",
            *raw_lines,
            fence,
            "",
            "</details>",
        ]
    )
    return lines


def _render_body_with_ears(ir: DocIR, item: DocItem) -> list[str]:
    """元本文を出力しつつ、REQ/TECH の EARS-AI 節を 6 列テーブル＋<details> 原文へ置換する（§5.1）。"""
    body = item.body
    if item.prefix not in ("REQ", "TECH") or not item.statements:
        return list(body.lines)

    ears_sections = set(ir.schemas.doc_ears_section_names)
    stmt_by_line: dict[int, dict[str, Any]] = {}
    for stmt in item.statements:
        source = stmt.get("source")
        if isinstance(source, dict) and isinstance(source.get("line"), int):
            stmt_by_line[source["line"]] = stmt

    # 各 EARS-AI H2 節について、最初に現れる規範文行の添字 → (statements, raw_lines) と、スキップする行添字を集める
    insert_at: dict[int, tuple[list[dict[str, Any]], list[str]]] = {}
    skip_indexes: set[int] = set()
    for heading in body.headings:
        if heading.level != 2 or heading.name not in ears_sections:
            continue
        sec_range = body.section_range(heading)
        sec_stmts: list[dict[str, Any]] = []
        sec_raws: list[str] = []
        first_idx: int | None = None
        for idx in sec_range:
            line_no = body.line_number(idx)
            stmt = stmt_by_line.get(line_no)
            if stmt is not None:
                if first_idx is None:
                    first_idx = idx
                sec_stmts.append(stmt)
                raw = stmt.get("raw")
                sec_raws.append(raw if isinstance(raw, str) else body.lines[idx])
                skip_indexes.add(idx)
        if first_idx is not None:
            insert_at[first_idx] = (sec_stmts, sec_raws)

    if not insert_at:
        return list(body.lines)

    rendered: list[str] = []
    for idx, line in enumerate(body.lines):
        if idx in insert_at:
            stmts, raws = insert_at[idx]
            rendered.extend(_format_ears_table(ir, stmts, raws))
            continue
        if idx in skip_indexes:
            continue
        rendered.append(line)
    return rendered


def _mini_glossary(ir: DocIR, item: DocItem) -> list[str]:
    """各仕様ページ末尾のミニ辞書を生成する（13_doc_build §5.2）。"""
    if not ir.glossary_files:
        return []
    body = item.body
    no_fence_lines: list[str] = []
    no_code_lines: list[str] = []
    for idx, line in enumerate(body.lines):
        if body.in_code[idx]:
            continue
        no_fence_lines.append(line)
        spans = inline_code_spans(line)
        if not spans:
            no_code_lines.append(line)
        else:
            parts: list[str] = []
            cursor = 0
            for start, end in spans:
                if cursor < start:
                    parts.append(line[cursor:start])
                cursor = max(cursor, end)
            if cursor < len(line):
                parts.append(line[cursor:])
            no_code_lines.append("".join(parts))

    text_no_fence = "\n".join(no_fence_lines)
    text_no_code = "\n".join(no_code_lines)

    all_terms: dict[str, GlossaryTerm] = {}
    for gf in ir.glossary_files:
        for term in gf.terms:
            all_terms.setdefault(term.id, term)

    matched: list[GlossaryTerm] = []
    for term_id in sorted(all_terms):
        term = all_terms[term_id]
        if term.ja in text_no_code or any(ident in text_no_fence for ident in term.identifiers):
            matched.append(term)

    if not matched:
        return []

    lines = [
        "",
        "<details>",
        "<summary>この仕様で登場する用語</summary>",
        "",
        "| ID | 用語 | 識別子 | 定義 |",
        "|---|---|---|---|",
    ]
    for term in matched:
        idents = ", ".join(cell_code(ident) for ident in term.identifiers) if term.identifiers else "-"
        lines.append(
            f"| {cell_code(term.id)} | {escape_cell(term.ja)} | {idents} | {escape_cell(term.definition)} |"
        )
    lines.extend(["", "</details>"])
    return lines


def _render_spec_page(ir: DocIR, item: DocItem) -> bytes:
    """個別仕様ページ（`specs/<ID>.md` または `archive/<ID>.md`）を生成する（§4）。"""
    from_rel = item.output_rel
    lines: list[str] = []

    if item.archived:
        suffix = "・置換済み" if item.superseded else ""
        lines.extend(
            [
                "> [!CAUTION]",
                f"> この文書は履歴（状態: `{item.status}`{suffix}）です。",
                "",
            ]
        )
    elif item.status in ir.schemas.doc_review_pending_statuses:
        lines.extend(
            [
                "> [!WARNING]",
                f"> この文書は承認待ち（状態: `{item.status}`）です。",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "> [!NOTE]",
                f"> 状態: `{item.status}`",
                "",
            ]
        )

    lines.append(f"# {item.id}: {item.title}")
    lines.append("")
    lines.append("## メタ情報")
    lines.append("")
    lines.append("| 項目 | 値 |")
    lines.append("|---|---|")
    lines.append(f"| ID | {cell_code(item.id)} |")
    lines.append(f"| 種別 | {escape_cell(item.prefix)} |")
    lines.append(f"| 状態 | {cell_code(item.status)} |")
    lines.append(f"| 元パス | {cell_code(item.path)} |")

    outgoing_parts: list[str] = []
    for rel_type, target_ws, raw_value in sorted(set(item.qualified_relations)):
        tid = target_id(ir.schemas, raw_value)
        label = raw_value if target_ws == ir.workspace_id else f"{target_ws}::{raw_value}"
        target_doc = ir.global_by_key.get((target_ws, tid)) if tid is not None else None
        if target_doc is not None:
            link_text = f"[{escape_cell(label)}]({_rel_link(from_rel, target_doc.output_rel)})"
            outgoing_parts.append(f"{escape_cell(rel_type)}: {link_text}")
        else:
            outgoing_parts.append(f"{escape_cell(rel_type)}: {cell_code(label)}")
    lines.append(f"| 宣言関係 | {', '.join(outgoing_parts) if outgoing_parts else '-'} |")

    incoming_parts: list[str] = []
    for rel_type, src_ws, src_id, raw_value in ir.qualified_incoming.get((ir.workspace_id, item.id), []):
        src_link = _link_qualified_doc(ir, from_rel, src_ws, src_id)
        incoming_parts.append(f"{escape_cell(rel_type)} ← {src_link} ({cell_code(raw_value)})")
    lines.append(f"| 逆引き関係 | {', '.join(incoming_parts) if incoming_parts else '-'} |")
    lines.append("")

    body_lines = _render_body_with_ears(ir, item)
    if body_lines:
        lines.extend(body_lines)

    lines.extend(_mini_glossary(ir, item))
    return _wrap_page(ir.schemas, lines)


def _book_chapters(ir: DocIR) -> list[tuple[str, str, str | None, list[DocItem]]]:
    """生成対象の章一覧 `(chapter_id, title, summary, items)` を決定論的に返す（§4.1）。"""
    active_by_id = {item.id: item for item in ir.items if item.active_book}
    assigned: set[str] = set()
    result: list[tuple[str, str, str | None, list[DocItem]]] = []

    for chapter in ir.config.chapters:
        chapter_items: list[DocItem] = []
        for doc_id in chapter.docs:
            doc = active_by_id.get(doc_id)
            if doc is not None:
                chapter_items.append(doc)
                assigned.add(doc_id)
        if chapter_items:
            result.append((chapter.id, chapter.title, chapter.summary, chapter_items))

    unclassified_items = [active_by_id[doc_id] for doc_id in sorted(active_by_id) if doc_id not in assigned]
    if unclassified_items:
        result.append(
            (
                ir.schemas.doc_unclassified_chapter_id,
                ir.schemas.doc_unclassified_chapter_title,
                None,
                unclassified_items,
            )
        )
    return result


def _render_chapter_page(ir: DocIR, chapter_id: str, title: str, summary: str | None, items: list[DocItem]) -> bytes:
    """現行有効仕様ブックの章ページ（`book/<chapter-id>.md`）を生成する（§4・§7.5）。"""
    from_rel = _ws_rel(ir, f"book/{chapter_id}.md")
    lines = [f"# {title}", ""]
    if summary:
        lines.extend([summary, ""])
    lines.extend(
        [
            "## 仕様一覧",
            "",
            "| ID | 種別 | タイトル | 要約 |",
            "|---|---|---|---|",
        ]
    )
    for item in items:
        summary_cell = escape_cell(item.summary) if item.summary else "-"
        lines.append(
            f"| {_link_doc(ir, from_rel, item.id)} | {escape_cell(item.prefix)} "
            f"| {escape_cell(item.title)} | {summary_cell} |"
        )

    chapter_ids = {item.id for item in items}
    edges_set: set[tuple[str, str, str]] = set()
    for item in items:
        for rel_type, target_ws, raw_value in item.qualified_relations:
            if target_ws != ir.workspace_id:
                continue
            tid = target_id(ir.schemas, raw_value)
            if tid is not None and tid in chapter_ids and tid != item.id:
                edges_set.add((node_name(item.id), node_name(tid), rel_type))
    if edges_set:
        nodes = [(node_name(item.id), f"{item.id}: {item.title}") for item in items]
        lines.extend(["", "## 章内関係図", "", *_mermaid_block(ir.schemas, nodes, sorted(edges_set))])

    return _wrap_page(ir.schemas, lines)


def _render_readme(ir: DocIR, chapters: list[tuple[str, str, str | None, list[DocItem]]]) -> bytes:
    """表紙（`README.md` または `<ws-id>/README.md`）を生成する（§4・§7.5）。"""
    lines: list[str] = []
    if ir.is_multi:
        lines.extend(["[← 複合ワークスペース全体へ](../README.md)", ""])
    lines.extend([f"# {ir.config.title}", ""])
    if ir.config.summary:
        lines.extend([ir.config.summary, ""])

    lines.extend(["## 文書サマリ", ""])
    counts: dict[tuple[str, str], int] = {}
    for item in ir.items:
        key = (item.prefix, item.status)
        counts[key] = counts.get(key, 0) + 1
    if counts:
        kind_rank = {prefix: idx for idx, prefix in enumerate(_KIND_ORDER)}
        lines.extend(["| 種別 | 状態 | 件数 |", "|---|---|---|"])
        for prefix, status in sorted(counts, key=lambda pair: (kind_rank.get(pair[0], len(_KIND_ORDER)), pair[0], pair[1])):
            lines.append(f"| {escape_cell(prefix)} | {cell_code(status)} | {counts[(prefix, status)]} |")
    else:
        lines.append("対象文書はありません。")

    lines.extend(["", "## 章立て目次", ""])
    if chapters:
        for chapter_id, title, _, chapter_items in chapters:
            lines.append(f"- [{escape_cell(title)}](book/{chapter_id}.md)（{len(chapter_items)} 件）")
    else:
        lines.append("現行有効な仕様文書はありません。")

    lines.extend(
        [
            "",
            "## ビュー一覧",
            "",
            "- [トレーサビリティ表](traceability.md)",
            "- [ロードマップ](roadmap.md)",
            "- [レビューダッシュボード](review-dashboard.md)",
        ]
    )
    if ir.glossary_files:
        lines.append("- [用語集](glossary.md)")

    if ir.config.appendices:
        lines.extend(["", "## 付録", ""])
        for appendix in ir.config.appendices:
            if ir.is_multi:
                from_dir = f"{ir.root_output_dir}/{ir.workspace_id}"
                target_from_multi = appendix.source if ir.workspace_path == "." else f"{ir.workspace_path}/{appendix.source}"
                rel_path = posixpath.relpath(target_from_multi, from_dir)
            else:
                rel_path = posixpath.relpath(appendix.source, ir.config.output_dir)
            lines.append(f"- [{escape_cell(appendix.title)}]({rel_path})")

    # 全体関係図（自ワークスペース内の文書どうしのみ。§7.5）
    edges_set: set[tuple[str, str, str]] = set()
    used_ids: set[str] = set()
    for item in ir.items:
        for rel_type, target_ws, raw_value in item.qualified_relations:
            if target_ws != ir.workspace_id:
                continue
            tid = target_id(ir.schemas, raw_value)
            if tid is not None and tid in ir.by_id and tid != item.id:
                edges_set.add((node_name(item.id), node_name(tid), rel_type))
                used_ids.add(item.id)
                used_ids.add(tid)
    if edges_set:
        nodes = [(node_name(doc_id), f"{doc_id}: {ir.by_id[doc_id].title}") for doc_id in sorted(used_ids)]
        lines.extend(["", "## 全体関係図", "", *_mermaid_block(ir.schemas, nodes, sorted(edges_set))])

    return _wrap_page(ir.schemas, lines)


def _render_glossary(ir: DocIR) -> bytes:
    """用語集（`glossary.md`）を生成する（§4・§7.5）。"""
    from_rel = _ws_rel(ir, "glossary.md")
    lines = ["# 用語集", ""]

    ident_rows: list[tuple[str, str, str]] = []
    forbid_rows: list[tuple[str, str, str]] = []

    for gf in ir.glossary_files:
        lines.extend(
            [
                f"## {gf.domain}",
                "",
                "| ID | 日本語 | 英語 | 識別子 | 定義 | 定義元 |",
                "|---|---|---|---|---|---|",
            ]
        )
        for term in gf.terms:
            en_cell = escape_cell(term.en) if term.en else "-"
            idents_cell = ", ".join(cell_code(ident) for ident in term.identifiers) if term.identifiers else "-"
            def_by_cell = ", ".join(_link_doc(ir, from_rel, doc_id) for doc_id in term.defined_by) if term.defined_by else "-"
            lines.append(
                f"| {cell_code(term.id)} | {escape_cell(term.ja)} | {en_cell} "
                f"| {idents_cell} | {escape_cell(term.definition)} | {def_by_cell} |"
            )
            for ident in term.identifiers:
                ident_rows.append((ident, term.id, term.ja))
            for word in term.forbid:
                forbid_rows.append((word, term.ja, term.id))
        lines.append("")

    lines.extend(["## 識別子逆引き表", ""])
    if ident_rows:
        lines.extend(["| 識別子 | 用語 ID | 日本語 |", "|---|---|---|"])
        for ident, term_id, ja in sorted(set(ident_rows)):
            lines.append(f"| {cell_code(ident)} | {cell_code(term_id)} | {escape_cell(ja)} |")
    else:
        lines.append("登録された識別子はありません。")

    lines.extend(["", "## 禁止語一覧", ""])
    if forbid_rows:
        lines.extend(["| 禁止語 | 正式名 | 用語 ID |", "|---|---|---|"])
        for word, ja, term_id in sorted(set(forbid_rows)):
            lines.append(f"| {escape_cell(word)} | {escape_cell(ja)} | {cell_code(term_id)} |")
    else:
        lines.append("登録された禁止語はありません。")

    return _wrap_page(ir.schemas, lines)


def _render_traceability(ir: DocIR) -> bytes:
    """トレーサビリティ表（`traceability.md`）を生成する（§4・§7.4）。"""
    from_rel = _ws_rel(ir, "traceability.md")
    lines = ["# トレーサビリティ表", ""]

    rows: list[str] = []
    for item in ir.items:
        if not item.active_book or item.prefix not in ("REQ", "TECH"):
            continue
        for stmt in item.statements:
            stmt_id = str(stmt.get("id", ""))
            refiners = sorted(
                set(ir.qualified_refines_by_target.get((ir.workspace_id, stmt_id), []))
                | set(ir.qualified_refines_by_target.get((ir.workspace_id, item.id), []))
            )
            refiners_cell = (
                ", ".join(_link_qualified_doc(ir, from_rel, ref_ws, ref_id) for ref_ws, ref_id in refiners)
                if refiners
                else "-"
            )

            tasks = sorted(
                set(ir.qualified_addresses_by_target.get((ir.workspace_id, stmt_id), []))
                | set(ir.qualified_addresses_by_target.get((ir.workspace_id, item.id), []))
            )
            tasks_cell = (
                ", ".join(_link_qualified_doc(ir, from_rel, task_ws, task_id) for task_ws, task_id in tasks)
                if tasks
                else "-"
            )

            impl_set: set[str] = set(item.implements)
            for ref_ws, ref_id in refiners:
                ref_doc = ir.global_by_key.get((ref_ws, ref_id))
                if ref_doc is not None:
                    for impl_path in ref_doc.implements:
                        impl_set.add(impl_path if ref_ws == ir.workspace_id else f"{ref_ws}::{impl_path}")
            impl_cell = ", ".join(cell_code(path) for path in sorted(impl_set)) if impl_set else "-"

            tests = ir.qualified_tests_by_statement.get((ir.workspace_id, stmt_id), [])
            tests_cell = f"✅ {', '.join(cell_code(path) for path in tests)}" if tests else "⚠️ 未テスト"

            rows.append(
                f"| {cell_code(stmt_id)} | {_link_doc(ir, from_rel, item.id)} | {refiners_cell} "
                f"| {tasks_cell} | {impl_cell} | {tests_cell} |"
            )

    if rows:
        lines.extend(
            [
                "| 規範文 ID | 文書 | 具体化先 | 担当 TASK | 実装パス | テスト |",
                "|---|---|---|---|---|---|",
                *rows,
            ]
        )
    else:
        lines.append("現行有効な規範文はありません。")

    return _wrap_page(ir.schemas, lines)


def _render_roadmap(ir: DocIR) -> bytes:
    """ロードマップ（`roadmap.md`）を生成する（§4・§7.5）。"""
    from_rel = _ws_rel(ir, "roadmap.md")
    lines = ["# ロードマップ", ""]

    milestones = [item for item in ir.items if item.prefix == "MS"]
    plans = [item for item in ir.items if item.prefix == "PLAN"]
    tasks = [item for item in ir.items if item.prefix == "TASK"]

    # TASK を (x-plan, x-phase) ごとに整理
    tasks_by_plan_phase: dict[tuple[str, str], list[DocItem]] = {}
    for task in tasks:
        x_plan = task.frontmatter.get("x-plan")
        x_phase = task.frontmatter.get("x-phase")
        if isinstance(x_plan, str) and isinstance(x_phase, str):
            tasks_by_plan_phase.setdefault((x_plan, x_phase), []).append(task)

    # MS → PLAN → Phase → TASK の Mermaid 図
    nodes_map: dict[str, str] = {}
    edges_set: set[tuple[str, str, str]] = set()
    for ms in milestones:
        nodes_map[node_name(ms.id)] = f"{ms.id}: {ms.title}"
    for plan in plans:
        nodes_map[node_name(plan.id)] = f"{plan.id}: {plan.title}"
        for rel_type, target in plan.relations:
            if rel_type == "serves" and target in ir.by_id:
                edges_set.add((node_name(target), node_name(plan.id), "serves"))
        phases = plan.frontmatter.get("phases")
        if isinstance(phases, list):
            for phase in phases:
                if not isinstance(phase, dict) or not isinstance(phase.get("id"), str):
                    continue
                phase_id = phase["id"]
                phase_title = str(phase.get("title", phase_id))
                phase_node = f"{node_name(plan.id)}_{node_name(phase_id)}"
                nodes_map[phase_node] = f"{plan.id}/{phase_id}: {phase_title}"
                edges_set.add((node_name(plan.id), phase_node, "phase"))
                for task in tasks_by_plan_phase.get((plan.id, phase_id), []):
                    nodes_map[node_name(task.id)] = f"{task.id}: {task.title}"
                    edges_set.add((phase_node, node_name(task.id), "task"))

    lines.extend(["## ロードマップ図", ""])
    if nodes_map and edges_set:
        ordered_nodes = [(nid, nodes_map[nid]) for nid in sorted(nodes_map)]
        lines.extend(_mermaid_block(ir.schemas, ordered_nodes, sorted(edges_set)))
    else:
        lines.append("ロードマップの対象となる関係はありません。")

    lines.extend(["", "## マイルストーン一覧", ""])
    if milestones:
        lines.extend(["| ID | タイトル | 状態 | 目標 |", "|---|---|---|---|"])
        for ms in milestones:
            target = str(ms.frontmatter.get("target", "-"))
            lines.append(
                f"| {_link_doc(ir, from_rel, ms.id)} | {escape_cell(ms.title)} "
                f"| {cell_code(ms.status)} | {escape_cell(target)} |"
            )
    else:
        lines.append("マイルストーンはありません。")

    lines.extend(["", "## 計画と進捗", ""])
    if plans:
        for plan in plans:
            lines.extend([f"### {_link_doc(ir, from_rel, plan.id)}: {escape_cell(plan.title)} (`{plan.status}`)", ""])
            phases = plan.frontmatter.get("phases")
            if isinstance(phases, list) and phases:
                lines.extend(["| 段階 | タイトル | 通過 | 担当 TASK |", "|---|---|---|---|"])
                for phase in phases:
                    if not isinstance(phase, dict) or not isinstance(phase.get("id"), str):
                        continue
                    phase_id = phase["id"]
                    phase_title = str(phase.get("title", phase_id))
                    passed = "✅ 通過済" if isinstance(phase.get("passed"), dict) else "未通過"
                    phase_tasks = tasks_by_plan_phase.get((plan.id, phase_id), [])
                    tasks_cell = (
                        ", ".join(f"{_link_doc(ir, from_rel, t.id)} ({cell_code(t.status)})" for t in phase_tasks)
                        if phase_tasks
                        else "-"
                    )
                    lines.append(
                        f"| {cell_code(phase_id)} | {escape_cell(phase_title)} | {passed} | {tasks_cell} |"
                    )
            else:
                lines.append("段階の定義はありません。")
            lines.append("")
    else:
        lines.append("計画はありません。")

    return _wrap_page(ir.schemas, lines)


def _render_review_dashboard(ir: DocIR) -> bytes:
    """レビューダッシュボード（`review-dashboard.md`）を生成する（§4・§7.4）。"""
    from_rel = _ws_rel(ir, "review-dashboard.md")
    lines = ["# レビューダッシュボード", ""]

    pending_statuses = set(ir.schemas.doc_review_pending_statuses)
    pending = [item for item in ir.items if not item.archived and item.status in pending_statuses]
    lines.extend(["## 承認待ち文書", ""])
    if pending:
        lines.extend(["| ID | 種別 | 状態 | タイトル |", "|---|---|---|---|"])
        for item in pending:
            lines.append(
                f"| {_link_doc(ir, from_rel, item.id)} | {escape_cell(item.prefix)} "
                f"| {cell_code(item.status)} | {escape_cell(item.title)} |"
            )
    else:
        lines.append("承認待ちの文書はありません。")

    lines.extend(["", "## 未テスト MUST 規範文", ""])
    untested: list[tuple[DocItem, dict[str, Any]]] = []
    for item in ir.items:
        if not item.active_book or item.prefix not in ("REQ", "TECH"):
            continue
        for stmt in item.statements:
            stmt_id = str(stmt.get("id", ""))
            if stmt.get("modality") == _MUST_MODALITY and not ir.qualified_tests_by_statement.get((ir.workspace_id, stmt_id)):
                untested.append((item, stmt))
    if untested:
        lines.extend(["| 規範文 ID | 文書 | 実行主体 | 振る舞い・制約 |", "|---|---|---|---|"])
        for item, stmt in untested:
            stmt_id = str(stmt.get("id", ""))
            actor = str(stmt.get("actor", ""))
            op = stmt.get("operation") or {}
            op_kind = str(op.get("kind", ""))
            op_label = ir.schemas.doc_operation_labels.get(op_kind, op_kind)
            op_text = str(op.get("text", ""))
            behavior = f"{op_label}: {op_text}" if op_text else op_label
            lines.append(
                f"| {cell_code(stmt_id)} | {_link_doc(ir, from_rel, item.id)} "
                f"| {cell_code(actor)} | {escape_cell(behavior)} |"
            )
    else:
        lines.append("未テストの MUST 規範文はありません。")

    lines.extend(["", "## 未解決の問い・検討", ""])
    open_notes = [item for item in ir.items if item.prefix == "NOTE" and item.status == ir.schemas.open_task_status]
    if open_notes:
        lines.extend(["### open NOTE", "", "| ID | 状態 | タイトル |", "|---|---|---|"])
        for note in open_notes:
            lines.append(
                f"| {_link_doc(ir, from_rel, note.id)} | {cell_code(note.status)} | {escape_cell(note.title)} |"
            )
        lines.append("")

    open_tags: list[tuple[DocItem, int, str]] = []
    for item in ir.items:
        if item.archived:
            continue
        for idx, tag, _ in item.body.tag_lines():
            if tag == _OPEN_TAG:
                open_tags.append((item, item.body.line_number(idx), item.body.lines[idx].strip()))
    if open_tags:
        lines.extend(["### [OPEN] タグ一覧", "", "| 文書 | 行 | 内容 |", "|---|---|---|"])
        for item, line_no, text in open_tags:
            lines.append(f"| {_link_doc(ir, from_rel, item.id)} | {line_no} | {escape_cell(text)} |")
    elif not open_notes:
        lines.append("未解決の NOTE や [OPEN] タグはありません。")

    return _wrap_page(ir.schemas, lines)


def render_all(ir: DocIR) -> dict[str, bytes]:
    """1ワークスペース分の Doc IR から全 GFM ファイル（`<outputDir>` 相対パス → UTF-8 バイト列）を決定論的に生成する。"""
    files: dict[str, bytes] = {}
    chapters = _book_chapters(ir)

    files[_ws_rel(ir, "README.md")] = _render_readme(ir, chapters)
    for chapter_id, title, summary, chapter_items in chapters:
        files[_ws_rel(ir, f"book/{chapter_id}.md")] = _render_chapter_page(ir, chapter_id, title, summary, chapter_items)
    for item in ir.items:
        files[item.output_rel] = _render_spec_page(ir, item)
    if ir.glossary_files:
        files[_ws_rel(ir, "glossary.md")] = _render_glossary(ir)
    files[_ws_rel(ir, "traceability.md")] = _render_traceability(ir)
    files[_ws_rel(ir, "roadmap.md")] = _render_roadmap(ir)
    files[_ws_rel(ir, "review-dashboard.md")] = _render_review_dashboard(ir)

    return dict(sorted(files.items()))


def _render_multi_readme(multi_ir: MultiDocIR) -> bytes:
    """複合ワークスペース全体の表紙（`<outputDir>/README.md`）を生成する（13_doc_build §7.3）。"""
    lines = [f"# {multi_ir.root_config.title}", ""]
    if multi_ir.root_config.summary:
        lines.extend([multi_ir.root_config.summary, ""])

    lines.extend(
        [
            "## ワークスペース一覧",
            "",
            "| ワークスペース | 役割 | パス | タイトル | 文書数 |",
            "|---|---|---|---|---|",
        ]
    )
    for idx, ws_ir in enumerate(multi_ir.workspaces):
        role = "ルート" if idx == 0 else "メンバー"
        ws_link = f"[{escape_cell(ws_ir.workspace_id)}]({ws_ir.workspace_id}/README.md)"
        lines.append(
            f"| {ws_link} | {role} | {cell_code(ws_ir.workspace_path)} "
            f"| {escape_cell(ws_ir.config.title)} | {len(ws_ir.items)} |"
        )

    lines.extend(["", "## ワークスペース横断依存図", ""])
    if multi_ir.cross_edges:
        nodes = [
            (
                f"ws_{ws_ir.workspace_id.replace('-', '_')}",
                f"{ws_ir.workspace_id}（{'ルート' if idx == 0 else 'メンバー'}）",
            )
            for idx, ws_ir in enumerate(multi_ir.workspaces)
        ]
        mermaid_edges = [
            (
                f"ws_{src_ws.replace('-', '_')}",
                f"ws_{dst_ws.replace('-', '_')}",
                label,
            )
            for src_ws, label, dst_ws in multi_ir.cross_edges
        ]
        lines.extend(_mermaid_block(multi_ir.schemas, nodes, mermaid_edges))
    else:
        lines.append("横断参照はありません。")

    if multi_ir.root_config.appendices:
        lines.extend(["", "## 付録", ""])
        for appendix in multi_ir.root_config.appendices:
            rel_path = posixpath.relpath(appendix.source, multi_ir.root_output_dir)
            lines.append(f"- [{escape_cell(appendix.title)}]({rel_path})")

    return _wrap_page(multi_ir.schemas, lines)


def render_multi_all(multi_ir: MultiDocIR) -> dict[str, bytes]:
    """複合ワークスペース全体の全 GFM ファイル（`<outputDir>` 相対パス → UTF-8 バイト列）を決定論的に生成する。"""
    files: dict[str, bytes] = {"README.md": _render_multi_readme(multi_ir)}
    for ws_ir in multi_ir.workspaces:
        files.update(render_all(ws_ir))
    return dict(sorted(files.items()))
