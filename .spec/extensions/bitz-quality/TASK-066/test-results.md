# TASK-066 単体・結合・スキル試験の結果

実行環境: `plugins/bitz-sdd`・`plugins/bitz-core`（Python 3.14、`UV_OFFLINE=1`）

## 1. unit 層（`UnitRunner`）
- コマンド: `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py`
- 終了コード: `0`
- 結果: `遮断に当たった試験: 0件、試験ファイル: 0件` / `Ran 93 tests in 0.025s` / `OK`
- 対象: `tests/unit/bitz-sdd/test_evidence_revalidation.py`（新規 15 件含む 93 件）

## 2. integration 層（`tests/bitz-sdd`）
- コマンド: `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'`
- 終了コード: `0`
- 結果: `Ran 464 tests in 68.803s` / `OK`
- 対象: `tests/bitz-sdd/test_evidence_revalidation.py`（新規 12 件含む 464 件）

## 3. スキル・契約・補助コマンド試験（`tests/skills`）
- コマンド: `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'`
- 終了コード: `0`
- 結果: `Ran 403 tests in 48.040s` / `OK`
- 対象: `test_quality_contracts.py`・`test_quality_doc_core.py`・`test_quality_doc_cli.py` の `revalidated` / `revalidate-evidence` 試験を含む 403 件
