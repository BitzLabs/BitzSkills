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
class IndexDocument:
    """索引の Core の文書のうち、拡張が使う項目（§2.1 の3）。"""

    id: str
    path: str
    title: str
    status: str
    extensions: dict[str, Any]
    relations: tuple[tuple[str, str], ...]  # 同じワークスペースの関係の（type、target）。並びは索引のとおり


@dataclass
class CoreIndex:
    state: str
    reason: str = ""  # 診断の文に使う理由
    documents: list[IndexDocument] = field(default_factory=list)


def _strings(item: dict[str, Any], keys: tuple[str, ...]) -> bool:
    return all(isinstance(item.get(key), str) for key in keys)


def _document(schemas: Schemas, item: Any, workspace_id: str) -> IndexDocument | None:
    """要素の形（§2.1 の3）に合えば、拡張が使う項目を返す。合わなければ None。"""
    if not isinstance(item, dict) or not _strings(item, ("id", "path", "title", "status")):
        return None
    if not schemas.core_id_re.fullmatch(item["id"]):
        return None
    extensions, relations = item.get("extensions"), item.get("relations")
    if not isinstance(extensions, dict) or not isinstance(relations, list):
        return None
    used: list[tuple[str, str]] = []
    for relation in relations:
        if not isinstance(relation, dict) or not _strings(relation, ("type", "workspaceId", "target")):
            return None
        if relation["workspaceId"] == workspace_id:  # 別のワークスペースへの参照は使わない（§2.1 の4）
            used.append((relation["type"], relation["target"]))
    return IndexDocument(item["id"], item["path"], item["title"], item["status"], extensions, tuple(used))


def read_index(schemas: Schemas, argv: list[str], root: Path) -> CoreIndex:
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
        document = _document(schemas, item, workspace["id"])
        if document is None:
            return CoreIndex(UNAVAILABLE, "Core の index の documents の要素の形が誤っている")
        found.append(document)
    return CoreIndex(AVAILABLE, documents=found)
