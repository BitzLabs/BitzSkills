"""ビルドのフック: 記録の形の正本である `bitz-quality` のスキーマを、写しをリポジトリに置かずに配布物へ入れる。

spec/08_plan_status.md §3 による。pyproject.toml の force-include に `../bitz-quality/schemas` を書くと、sdist を展開した場所には
その隣のディレクトリがないので、sdist から wheel を作る経路で失敗する。そこで、sdist には `quality_schemas/` として入れ、wheel には
`bitz_sdd/quality_schemas/` として入れる。wheel を作るときの元は、sdist を展開した場所では同梱した `quality_schemas/`、リポジトリでは
隣の `bitz-quality/schemas/` である。編集可能な導入には入れず、実行時にリポジトリのファイルを読む（`bitz_sdd/schemas.py`）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from hatchling.builders.hooks.plugin.interface import BuildHookInterface

BUNDLED = "quality_schemas"


class QualitySchemasHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict[str, Any]) -> None:
        if version == "editable":
            return
        root = Path(self.root)
        # PKG-INFO は sdist にだけある。リポジトリに古い写しが紛れていても、そこから作らない
        source = root / BUNDLED if (root / "PKG-INFO").is_file() else root.parent / "bitz-quality" / "schemas"
        target = BUNDLED if self.target_name == "sdist" else f"bitz_sdd/{BUNDLED}"
        rules = json.loads((root / "schemas" / "plan-status.schema.json").read_text(encoding="utf-8"))["$defs"]["rules"]
        for name in sorted(rules["const"]["qualitySchemas"].values()):
            file = source / name
            if not file.is_file():
                raise FileNotFoundError(f"bitz-quality のスキーマがない: {file}")
            build_data["force_include"][str(file)] = f"{target}/{name}"
