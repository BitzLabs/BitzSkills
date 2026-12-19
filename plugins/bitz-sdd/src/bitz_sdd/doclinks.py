"""`bitz-sdd links` と `bitz-sdd graph`（spec/11_links.md §1、§4、§5）。ファイルを書かない。"""

from __future__ import annotations

import unicodedata
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd import __version__, core, links
from bitz_sdd.connections import JOURNAL_KIND, Collection, Doc, collect, kind_of, target_id
from bitz_sdd.coreindex import FAILED, UNAVAILABLE, read_index
from bitz_sdd.diagnostics import STATUS_EXIT, Collector
from bitz_sdd.pass_record import visible
from bitz_sdd.schemas import Schemas
from bitz_sdd.workspace import open_workspace

LINKS_OPERATION = "links"
GRAPH_OPERATION = "graph"
PASSED = "passed"
FAILED_STATUS = "failed"
ERROR = "error"
INDEX_REQUIRED = "links と graph には Core 1.1 以上の文書索引（bitz index）が要る"
# mermaid の書き方（§5）
REPLACEMENT = "\ufffd"


@dataclass
class Outcome:
    result: dict[str, Any]
    exit_code: int
    titles: dict[str, str | None] = field(default_factory=dict)  # パス → 題（links の text の形に使う）
    counts: dict[str, int] = field(default_factory=dict)  # ID → JOURNAL でない文書の数（同じく）


@dataclass
class Prepared:
    collection: Collection
    document: Doc
    index_failed: bool


def _prepare(
    start: Path, document_id: str, schemas: Schemas, environment: Mapping[str, str], collector: Collector, *, bodies: bool
) -> Prepared | None:
    """§1 の手順1〜3。状態が error なら、診断を加えて None を返す。"""
    workspace = open_workspace(start, collector)
    if workspace is None:
        return None
    argv = core.compatible_core(environment, workspace.root, collector)
    if argv is None:
        return None
    index = read_index(schemas, argv, workspace.root)
    if index.state == UNAVAILABLE:
        collector.add("EXT-CORE-INDEX-UNAVAILABLE", None, f"{index.reason}。{INDEX_REQUIRED}")
        return None
    index_failed = index.state == FAILED
    if index_failed:
        collector.add(
            "EXT-CORE-INDEX-FAILED",
            None,
            f"{index.reason}。Core の文書を含まない、欠けた結果である。理由は bitz index で見られる",
        )
    changed = Collector(schemas)  # 本文の読み方の診断（EXT-INPUT-CHANGED）は、文書が決まった後にだけ返す
    collection = collect(schemas, workspace.root, index.documents, changed, bodies=bodies)
    found = collection.by_id.get(document_id, [])
    if len(found) != 1:
        if not found:
            collector.add("EXT-DOCUMENT-UNAVAILABLE", None, f"{document_id} の文書がない")
        for duplicate in found:
            collector.add("EXT-DOCUMENT-UNAVAILABLE", duplicate.path, f"{document_id} の文書が2つ以上ある")
        return None
    collector.extend(changed.sorted())
    return Prepared(collection, found[0], index_failed)


def _status(prepared: Prepared | None) -> str:
    if prepared is None:
        return ERROR
    return FAILED_STATUS if prepared.index_failed else PASSED


def _header(operation: str, status: str) -> dict[str, Any]:
    return {"schemaVersion": "1.0", "tool": "bitz-sdd", "toolVersion": __version__, "operation": operation, "status": status}


# links（§4）


def _empty() -> dict[str, list[Any]]:
    return {"relations": [], "links": [], "mentions": []}


def _outgoing(collection: Collection, target: Doc) -> dict[str, list[Any]]:
    schemas = collection.schemas
    relations = []
    for relation, value in target.relations:
        identifier = target_id(schemas, value)
        if identifier is not None:
            relations.append({"relation": relation, "value": value, "id": identifier, "path": collection.path_of(identifier)})
    relations.sort(key=lambda item: (item["relation"], item["value"]))
    found_links = []
    for link, resolution in collection.body_links(target):
        other = collection.by_path.get(resolution.path)
        found_links.append(
            {
                "line": link.line_number,
                "target": link.target,
                "path": resolution.path,
                "id": other.id if other is not None else None,
                "exists": links.position_exists(collection.root, resolution.parts),
            }
        )
    found_links.sort(key=lambda item: item["line"])  # 同じ行の中では現れる順（安定な並べ替え）
    mentions = [
        {"id": identifier, "path": collection.path_of(identifier), "lines": lines}
        for identifier, lines in sorted(collection.mentions(target).items())
    ]
    return {"relations": relations, "links": found_links, "mentions": mentions}


def _incoming(collection: Collection, target: Doc) -> dict[str, list[Any]]:
    schemas = collection.schemas
    relations: list[dict[str, Any]] = []
    found_links: list[dict[str, Any]] = []
    mentions: list[dict[str, Any]] = []
    for source in collection.documents:
        if source is target:
            continue
        where = {"id": source.id, "kind": source.kind, "path": source.path}
        for relation, value in source.relations:
            if target_id(schemas, value) == target.id:
                relations.append({"relation": relation, "value": value, **where})
        for link, resolution in collection.body_links(source):
            if resolution.path == target.path:
                found_links.append({**where, "line": link.line_number, "target": link.target})
        lines = collection.mentions(source).get(target.id)
        if lines:
            mentions.append({**where, "lines": lines})
    relations.sort(key=lambda item: (item["relation"], item["value"], item["path"]))
    found_links.sort(key=lambda item: (item["path"], item["line"]))
    mentions.sort(key=lambda item: item["path"])
    return {"relations": relations, "links": found_links, "mentions": mentions}


def run_links(start: Path, document_id: str, schemas: Schemas, environment: Mapping[str, str]) -> Outcome:
    collector = Collector(schemas)
    prepared = _prepare(start, document_id, schemas, environment, collector, bodies=True)
    status = _status(prepared)
    result = _header(LINKS_OPERATION, status)
    titles: dict[str, str | None] = {}
    counts: dict[str, int] = {}
    if prepared is None:
        result |= {"document": None, "outgoing": _empty(), "incoming": _empty()}
    else:
        collection, target = prepared.collection, prepared.document
        result["document"] = {"id": target.id, "kind": target.kind, "path": target.path, "title": target.title}
        result["outgoing"] = _outgoing(collection, target)
        result["incoming"] = _incoming(collection, target)
        titles = {document.path: document.title for document in collection.documents}
        counts = {identifier: len(found) for identifier, found in collection.by_id.items()}
    result["diagnostics"] = collector.as_json()
    return Outcome(result, STATUS_EXIT[status], titles, counts)


# graph（§5）


def _distances(collection: Collection, root: str, depth: int) -> tuple[dict[str, int], list[tuple[str, str, str]]]:
    """向きによらない最短の距離（depth 以下）と、journal を除いた型のある関係の（from、to、relation）。"""
    schemas = collection.schemas
    edges: list[tuple[str, str, str]] = []
    neighbours: dict[str, set[str]] = {}
    for source in collection.documents:
        if source.journal:
            continue
        for relation, value in source.relations:
            identifier = target_id(schemas, value)
            if identifier is None or relation in schemas.graph_excluded_relations:
                continue
            edges.append((source.id, identifier, relation))
            neighbours.setdefault(source.id, set()).add(identifier)
            neighbours.setdefault(identifier, set()).add(source.id)
    distance = {root: 0}
    queue = deque([root])
    while queue:
        node = queue.popleft()
        if distance[node] >= depth:
            continue
        for neighbour in sorted(neighbours.get(node, ())):
            if neighbour not in distance:
                distance[neighbour] = distance[node] + 1
                queue.append(neighbour)
    return distance, edges


def mermaid_label(schemas: Schemas, title: str) -> str:
    """題の文字を §5 の2のとおりに替える（替えた後の `#` をもう一度替えない）。"""
    pieces = []
    for character in title:
        if character in schemas.mermaid_escaped:
            pieces.append(f"#{ord(character)};")
        elif unicodedata.category(character) == "Cc" or character in schemas.mermaid_replaced_separators:
            pieces.append(REPLACEMENT)
        else:
            pieces.append(character)
    return "".join(pieces)


def node_name(document_id: str) -> str:
    return document_id.replace("-", "_")


def mermaid(schemas: Schemas, collection: Collection, root: str, nodes: list[dict[str, Any]], edges: list[dict[str, str]]) -> str:
    lines = ["graph LR"]
    for node in nodes:
        identifier = node["id"]
        if node["title"] is not None:
            label = f"{identifier}<br/>{mermaid_label(schemas, node['title'])}"
        elif node["path"] is not None:
            label = identifier
        elif collection.by_id.get(identifier):
            label = f"{identifier}<br/>{schemas.duplicate_label}"
        else:
            label = f"{identifier}<br/>{schemas.missing_label}"
        lines.append(f'  {node_name(identifier)}["{label}"]')
    for edge in edges:
        lines.append(f"  {node_name(edge['from'])} -->|{edge['relation']}| {node_name(edge['to'])}")
    lines.append(f"  style {node_name(root)} stroke-width:4px")
    return "".join(f"{line}\n" for line in lines)


def run_graph(start: Path, document_id: str, depth: int, schemas: Schemas, environment: Mapping[str, str]) -> Outcome:
    collector = Collector(schemas)
    prepared = _prepare(start, document_id, schemas, environment, collector, bodies=False)
    status = _status(prepared)
    result = _header(GRAPH_OPERATION, status)
    if prepared is None:
        result |= {"root": None, "depth": depth, "nodes": [], "edges": [], "mermaid": None}
    else:
        collection = prepared.collection
        distance, relations = _distances(collection, document_id, depth)
        nodes = [
            {
                "id": identifier,
                "kind": kind_of(schemas, identifier),
                "path": collection.path_of(identifier),
                "title": collection.title_of(identifier),
                "distance": distance[identifier],
            }
            for identifier in sorted(distance, key=lambda item: (distance[item], item))
        ]
        unique = sorted({edge for edge in relations if edge[0] in distance and edge[1] in distance})
        edges = [{"from": source, "to": target, "relation": relation} for source, target, relation in unique]
        result |= {
            "root": document_id,
            "depth": depth,
            "nodes": nodes,
            "edges": edges,
            "mermaid": mermaid(schemas, collection, document_id, nodes, edges),
        }
    result["diagnostics"] = collector.as_json()
    return Outcome(result, STATUS_EXIT[status])


# text の形


@dataclass
class _Group:
    """text の形の、同じ文書の行をまとめたもの。"""

    label: str
    items: list[str] = field(default_factory=list)


def _grouped(pairs: list[tuple[str, str]]) -> list[str]:
    """（文書の見出し、項目）を、見出しの最初に現れた順にまとめる。"""
    groups: dict[str, _Group] = {}
    for label, item in pairs:
        groups.setdefault(label, _Group(label)).items.append(item)
    return [f"    {group.label}: {'、'.join(group.items)}" for group in groups.values()]


def _lines(numbers: list[int]) -> str:
    return "、".join(str(number) for number in numbers) + "行"


def links_text(outcome: Outcome) -> str:
    """links の人が読む形（契約にしない。§4）。

    出るものと入るものを、関係、リンク、言及に分け、文書ごとに ID、題、パスで示し、同じ文書の行をまとめる。
    参照先の文書がないのか2つ以上あるのかを区別し、題とパスの制御文字、U+2028、U+2029 は U+FFFD に替える。
    """
    result = outcome.result
    titles, counts = outcome.titles, outcome.counts

    def describe(identifier: str, path: str | None, kind: str | None = None) -> str:
        if path is None:
            return f"{identifier}（{'文書が2つ以上ある' if counts.get(identifier, 0) > 1 else '文書がない'}）"
        title = titles.get(path)
        text = f"{identifier} {visible(title)} {visible(path)}" if title is not None else f"{identifier} {visible(path)}"
        return f"{text}（経過の記録）" if kind == JOURNAL_KIND else text

    lines = [f"bitz-sdd links: {result['status']}"]
    document = result["document"]
    if document is not None:
        lines.append(f"対象: {describe(document['id'], document['path'])}（{document['kind']}）")
        out, into = result["outgoing"], result["incoming"]
        lines.append("出るもの:")
        lines.append(f"  関係 {len(out['relations'])} 本")
        lines += _grouped([(describe(item["id"], item["path"]), f"{item['relation']} {visible(item['value'])}") for item in out["relations"]])
        lines.append(f"  リンク {len(out['links'])} 件")
        pairs = []
        for item in out["links"]:
            if item["id"] is not None:
                label = describe(item["id"], item["path"])
            elif item["exists"]:
                label = f"{visible(item['path'])}（文書でない）"
            else:
                label = f"{visible(item['path'])}（参照先がない）"
            pairs.append((label, f"{item['line']}行 {visible(item['target'])}"))
        lines += _grouped(pairs)
        lines.append(f"  言及 {len(out['mentions'])} 件")
        lines += [f"    {describe(item['id'], item['path'])}: {_lines(item['lines'])}" for item in out["mentions"]]
        lines.append("入るもの:")
        lines.append(f"  関係 {len(into['relations'])} 本")
        lines += _grouped(
            [(describe(item["id"], item["path"], item["kind"]), f"{item['relation']} {visible(item['value'])}") for item in into["relations"]]
        )
        lines.append(f"  リンク {len(into['links'])} 件")
        lines += _grouped(
            [(describe(item["id"], item["path"], item["kind"]), f"{item['line']}行 {visible(item['target'])}") for item in into["links"]]
        )
        lines.append(f"  言及 {len(into['mentions'])} 件")
        lines += [f"    {describe(item['id'], item['path'], item['kind'])}: {_lines(item['lines'])}" for item in into["mentions"]]
    return "\n".join(lines) + "\n"
