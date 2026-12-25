"""スキーマファイルの場所を解決する。

公開結果とフロントマターのスキーマは契約の正本であり、schemas/core/に置く（ADR-050・ADR-113）。
fixture自身の形式を定めるマニフェストと副作用のスキーマは、fixtureのルートのディレクトリに置く。
"""
from pathlib import Path

CONTRACT = Path(__file__).resolve().parents[3] / "schemas/core"
CONTRACT_NAMES = frozenset({"result", "frontmatter"})


def schema_path(root, name):
    if name in CONTRACT_NAMES:
        return CONTRACT / f"{name}.schema.json"
    return Path(root) / f"{name}.schema.json"
