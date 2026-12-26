# TASK-060 構造・依存・分岐カバレッジ確認記録（`arch-and-branch`）

## 1. 依存の向きと循環の直接確認（代わりの確認）

`plugins/bitz-quality/scripts/` は `tests/tools/arch-config.json`（`bitz`・`bitz_sdd` 対象）の外にあるため、`quality-plan` の構造基準に従い直接読取りと AST 解析で確認した。

- `plugins/bitz-quality/scripts/quality_core.py` の全 import（AST 抽出結果）:
  - `['__future__:annotations', 'copy', 'hashlib', 'json', 're', 'typing:Any']`
- 確認結果:
  - 標準ライブラリのみを使用し、`quality_doc.py`・`validate_quality.py`・外部パッケージ・ファイル/環境/時刻/プロセス/ネットワーク I/O への依存は一切ない。
  - 依存の向きは外殻 `quality_doc.py` → 純粋核 `quality_core.py` および `validate_quality.py` の一方向のみで、循環参照はない。

## 2. 純粋核 `quality_core.py` の分岐カバレッジ計測

実行コマンド:
```text
UV_OFFLINE=1 uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-quality/scripts --data-file=../../.venv/coverage/w4.coverage tests/tools/unit_runner.py tests/skills/test_quality_doc_core.py
UV_OFFLINE=1 uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage report -m --show-missing --include="*/quality_core.py" --data-file=../../.venv/coverage/w4.coverage
```

実測出力:
```text
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 15 tests in 0.005s

OK
Name                                           Stmts   Miss Branch BrPart  Cover   Missing
------------------------------------------------------------------------------------------
plugins/bitz-quality/scripts/quality_core.py     311      0    184      1    99%   616->615
------------------------------------------------------------------------------------------
TOTAL                                            311      0    184      1    99%
```

## 3. 通っていない分岐の説明

| 箇所 | 分類 | 説明 |
|---|---|---|
| `quality_core.py:616->615` | 到達不能（防御分岐） | `update_review_evidence()` 内で既存の `collectedEvidence` 配列を走査する `if isinstance(item, dict) and isinstance(item.get("evidenceId"), str):` の偽分岐。スキーマ適合文書および外殻経由の通常経路では `collectedEvidence` の全要素が `evidenceId` 文字列を持つ dict であるため到達しない防御コード。 |
