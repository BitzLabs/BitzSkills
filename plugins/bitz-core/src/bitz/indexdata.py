"""文書索引の各文書の変換と documents 配列のバイト数の管理。"""

import json

from .document import DocEntry
from .multirelate import parse_qualified


class IndexLimit(Exception):
    """documents の JSON 配列が 64 MiB を超える。"""


def append_document(documents: list[dict], document: dict, size: int) -> int:
    """空配列の 2 バイトから始め、上限内なら追記して新しいサイズを返す。"""
    encoded = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    size += len(encoded) + (1 if documents else 0)
    if size > 64 * 1024 * 1024:
        raise IndexLimit
    documents.append(document)
    return size


def _target(ref: str, owner: str) -> dict:
    workspace, local = parse_qualified(ref) or (owner, ref)
    return {"workspaceId": workspace, "target": local}


def _target_key(target: dict) -> tuple[str, str]:
    return target["workspaceId"], target["target"]


def document(entry: DocEntry, workspace_id: str) -> dict:
    """カタログの検査を通った所有者相対の文書を索引の形式に変換する。"""
    fm = entry.frontmatter
    assert fm is not None
    relations = [
        {"type": kind, **_target(ref, workspace_id)}
        for kind, refs in fm.get("relations", {}).items()
        for ref in refs
    ]
    relations.sort(key=lambda r: (r["type"], _target_key(r)))
    tests = []
    for test in fm.get("tests", []):
        covers = [_target(ref, workspace_id) for ref in test.get("covers", [])]
        tests.append({
            "path": test["path"],
            "command": test.get("command") or fm.get("verify"),
            "covers": sorted(covers, key=_target_key),
        })
    tests.sort(key=lambda t: (t["path"], t["command"] or "", list(map(_target_key, t["covers"]))))
    return {
        "workspaceId": workspace_id,
        "id": entry.doc_id,
        "path": entry.path,
        "title": entry.title,
        "status": entry.status,
        "extensions": {key: value for key, value in fm.items() if key.startswith("x-")},
        "statements": entry.statements,
        "relations": relations,
        "implements": sorted(fm.get("implements", [])),
        "changes": sorted(fm.get("changes", [])),
        "tests": tests,
    }
