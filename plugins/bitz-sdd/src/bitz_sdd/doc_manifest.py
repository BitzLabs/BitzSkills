"""生成物の管理マニフェスト（`<outputDir>/.bitz-doc-manifest.json`）の内容の読み方（spec/13_doc_build.md §3）。"""

from __future__ import annotations

import json

from bitz_sdd.schemas import Schemas


class ManifestInvalid(Exception):
    """管理マニフェストが、§3 の条件に合わない。"""


def parse_manifest(data: bytes, schemas: Schemas) -> set[str]:
    """管理マニフェストの `files`（`<outputDir>` からの相対パス）。UTF-8 の JSON でないか、スキーマに合わなければ ManifestInvalid。"""
    try:
        value = json.loads(data.decode("utf-8"))
    except ValueError as error:  # UnicodeDecodeError を含む
        raise ManifestInvalid(f"管理マニフェストを UTF-8 JSON として読めない: {error}") from error
    errors = sorted(
        schemas.doc_manifest_validator.iter_errors(value),
        key=lambda e: ([str(part) for part in e.absolute_path], e.message),
    )
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "(トップレベル)"
        raise ManifestInvalid(f"管理マニフェストがスキーマに合わない: {where}: {first.message}")
    return set(value["files"])
