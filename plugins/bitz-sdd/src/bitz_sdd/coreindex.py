"""Core 1.1 の文書索引の読み方（spec/11_links.md §2.1）。

`<Core> index --format json` の公開の結果だけを使い、Core を import しない。結果は保存しない。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd.core import run_core
from bitz_sdd.schemas import Schemas

AVAILABLE = "available"  # 通った
FAILED = "failed"  # EXT-CORE-INDEX-FAILED（Core の文書はないものとして先へ進む）
UNAVAILABLE = "unavailable"  # EXT-CORE-INDEX-UNAVAILABLE（状態 error）


@dataclass(frozen=True)
class IndexWorkspace:
    """索引の workspaces[] の1要素（13_doc_build §7.2 の3）。"""

    id: str
    path: str


@dataclass(frozen=True)
class IndexDocument:
    """索引の Core の文書のうち、拡張が使う項目（§2.1 の3、13_doc_build §1.2 の4・§7.2 の3）。"""

    id: str
    path: str
    title: str
    status: str
    extensions: dict[str, Any]
    relations: tuple[tuple[str, str], ...]  # 同じワークスペースの関係の（type、target）。並びは索引のとおり
    statements: tuple[dict[str, Any], ...] = ()
    implements: tuple[str, ...] = ()
    tests: tuple[dict[str, Any], ...] = ()
    changes: tuple[str, ...] = ()
    workspace_id: str = ""
    all_relations: tuple[tuple[str, str, str], ...] = ()  # 全ワークスペースの関係の（type、workspaceId、target）


@dataclass
class CoreIndex:
    state: str
    reason: str = ""  # 診断の文に使う理由
    documents: list[IndexDocument] = field(default_factory=list)
    workspace_id: str = ""
    workspaces: list[IndexWorkspace] = field(default_factory=list)


def _strings(item: dict[str, Any], keys: tuple[str, ...]) -> bool:
    return all(isinstance(item.get(key), str) for key in keys)


def _document(
    schemas: Schemas,
    item: Any,
    workspace_id: str,
    *,
    detailed: bool = False,
    keep_all_relations: bool = False,
) -> IndexDocument | None:
    """要素の形（§2.1 の3、13_doc_build §1.2 の4・§7.2 の3）に合えば、拡張が使う項目を返す。合わなければ None。"""
    if not isinstance(item, dict) or not _strings(item, ("id", "path", "title", "status")):
        return None
    if not schemas.core_id_re.fullmatch(item["id"]):
        return None
    extensions, relations = item.get("extensions"), item.get("relations")
    if not isinstance(extensions, dict) or not isinstance(relations, list):
        return None
    used: list[tuple[str, str]] = []
    all_rels: list[tuple[str, str, str]] = []
    for relation in relations:
        if not isinstance(relation, dict) or not _strings(relation, ("type", "workspaceId", "target")):
            return None
        if keep_all_relations:
            all_rels.append((relation["type"], relation["workspaceId"], relation["target"]))
        if relation["workspaceId"] == workspace_id:  # 別のワークスペースへの参照は単一では使わない（§2.1 の4）
            used.append((relation["type"], relation["target"]))
            if not keep_all_relations:
                all_rels.append((relation["type"], workspace_id, relation["target"]))
    if not detailed:
        return IndexDocument(
            item["id"],
            item["path"],
            item["title"],
            item["status"],
            extensions,
            tuple(used),
            workspace_id=workspace_id,
            all_relations=tuple(all_rels),
        )
    statements = item.get("statements")
    implements = item.get("implements")
    tests = item.get("tests")
    changes = item.get("changes")
    if (
        not isinstance(statements, list)
        or not isinstance(implements, list)
        or not isinstance(tests, list)
        or not isinstance(changes, list)
    ):
        return None
    if not all(isinstance(s, dict) for s in statements):
        return None
    if not all(isinstance(p, str) for p in implements):
        return None
    if not all(isinstance(t, dict) for t in tests):
        return None
    if not all(isinstance(c, str) for c in changes):
        return None
    return IndexDocument(
        item["id"],
        item["path"],
        item["title"],
        item["status"],
        extensions,
        tuple(used),
        tuple(statements),
        tuple(implements),
        tuple(tests),
        tuple(changes),
        workspace_id=workspace_id,
        all_relations=tuple(all_rels),
    )


def read_index(schemas: Schemas, argv: list[str], root: Path, *, detailed: bool = False) -> CoreIndex:
    """`index` を、ワークスペースのルートを作業ディレクトリとして起動し、§2.1 の順に確かめる。終了コードは見ない。"""
    output = run_core(argv + [schemas.core_index_operation, "--format", "json"], root)
    if output is None:
        return CoreIndex(UNAVAILABLE, "Core の index を起動できない")
    try:
        data = json.loads(output.stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return CoreIndex(UNAVAILABLE, "Core の index の標準出力を JSON として読めない")
    if not isinstance(data, dict):
        return CoreIndex(UNAVAILABLE, "Core の index の結果が JSON のオブジェクトでない")
    if data.get("operation") != schemas.core_index_operation or data.get("schemaVersion") != schemas.core_index_schema_version:
        return CoreIndex(
            UNAVAILABLE,
            f"Core の結果が文書索引（operation が {schemas.core_index_operation}、schemaVersion が {schemas.core_index_schema_version}）でない",
        )

    status = data.get("status")
    documents, workspaces = data.get("documents"), data.get("workspaces")
    if (
        status not in schemas.core_index_passing_statuses
        or not isinstance(documents, list)
        or data.get("scope") != schemas.core_index_scope
        or not isinstance(workspaces, list)
        or len(workspaces) != 1
        or data.get("documentCount") != len(documents)
        or isinstance(data.get("documentCount"), bool)
    ):
        return CoreIndex(FAILED, f"Core の index の状態は {status!r} である")
    workspace = workspaces[0]
    if not isinstance(workspace, dict) or not isinstance(workspace.get("id"), str):
        return CoreIndex(UNAVAILABLE, "Core の index の workspaces の要素の形が誤っている")
    found: list[IndexDocument] = []
    for item in documents:
        document = _document(schemas, item, workspace["id"], detailed=detailed)
        if document is None:
            return CoreIndex(UNAVAILABLE, "Core の index の documents の要素の形が誤っている")
        found.append(document)
    return CoreIndex(AVAILABLE, documents=found, workspace_id=workspace["id"])


def read_all_workspaces_index(schemas: Schemas, argv: list[str], root: Path) -> CoreIndex:
    """`index --all-workspaces` を複合ワークスペースルートで起動し、13_doc_build §7.2 の3に従って検証する。終了コードは見ない。"""
    output = run_core(argv + [schemas.core_index_operation, "--all-workspaces", "--format", "json"], root)
    if output is None:
        return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces を起動できない")
    try:
        data = json.loads(output.stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces の標準出力を JSON として読めない")
    if not isinstance(data, dict):
        return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces の結果が JSON のオブジェクトでない")
    if data.get("operation") != schemas.core_index_operation or data.get("schemaVersion") != schemas.core_index_schema_version:
        return CoreIndex(
            UNAVAILABLE,
            f"Core の結果が文書索引（operation が {schemas.core_index_operation}、schemaVersion が {schemas.core_index_schema_version}）でない",
        )

    status = data.get("status")
    documents, workspaces = data.get("documents"), data.get("workspaces")
    if (
        status not in schemas.core_index_passing_statuses
        or not isinstance(documents, list)
        or data.get("scope") != schemas.doc_all_workspaces_scope
        or not isinstance(workspaces, list)
        or len(workspaces) < 2
        or data.get("documentCount") != len(documents)
        or isinstance(data.get("documentCount"), bool)
    ):
        return CoreIndex(FAILED, f"Core の index --all-workspaces の状態は {status!r} である")

    parsed_workspaces: list[IndexWorkspace] = []
    seen_ws_ids: set[str] = set()
    seen_ws_paths: set[str] = set()
    for idx, ws in enumerate(workspaces):
        if not isinstance(ws, dict) or not _strings(ws, ("id", "path")):
            return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces の workspaces の要素の形が誤っている")
        ws_id, ws_path = ws["id"], ws["path"]
        if not schemas.doc_workspace_id_re.fullmatch(ws_id) or ws_id in seen_ws_ids:
            return CoreIndex(UNAVAILABLE, f"Core の index --all-workspaces の workspace id が不正または重複している: {ws_id}")
        if ws_path in seen_ws_paths:
            return CoreIndex(UNAVAILABLE, f"Core の index --all-workspaces の workspace path が重複している: {ws_path}")
        if idx == 0:
            if ws_path != ".":
                return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces の先頭 workspace の path が '.' でない")
        else:
            if not schemas.doc_relative_path_validator.is_valid(ws_path):
                return CoreIndex(UNAVAILABLE, f"Core の index --all-workspaces のメンバー path が安全な相対パスでない: {ws_path}")
        seen_ws_ids.add(ws_id)
        seen_ws_paths.add(ws_path)
        parsed_workspaces.append(IndexWorkspace(id=ws_id, path=ws_path))

    found: list[IndexDocument] = []
    for item in documents:
        if not isinstance(item, dict) or not isinstance(item.get("workspaceId"), str):
            return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces の documents に workspaceId がない")
        doc_ws_id = item["workspaceId"]
        if doc_ws_id not in seen_ws_ids:
            return CoreIndex(UNAVAILABLE, f"Core の index --all-workspaces の documents に未登録の workspaceId がある: {doc_ws_id}")
        document = _document(schemas, item, doc_ws_id, detailed=True, keep_all_relations=True)
        if document is None:
            return CoreIndex(UNAVAILABLE, "Core の index --all-workspaces の documents の要素の形が誤っている")
        found.append(document)

    ordered_workspaces = [parsed_workspaces[0], *sorted(parsed_workspaces[1:], key=lambda w: w.id)]
    return CoreIndex(
        AVAILABLE,
        documents=found,
        workspace_id=ordered_workspaces[0].id,
        workspaces=ordered_workspaces,
    )
