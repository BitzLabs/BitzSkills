# TASK-066 受入れ fixture 実行・監査結果

## 1. 受入れ fixture の監査（`plan_reference.py` 照合含む）
- コマンド: `uv run fixtures/bitz-sdd/validate_fixtures.py`
- 終了コード: `0`
- 結果: `fixture: 1125 件`、`問題: 0 件`

## 2. fixture 道具の単体試験（`MUTATIONS` 含む）
- コマンド: `uv run fixtures/run_fixture_tests.py --target bitz-sdd`
- 終了コード: `0`
- 結果: `Ran 54 tests`、`OK`

## 3. 受入れ fixture 全件実行（既定および `--hash-seed 12345`）
- コマンド 1: `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6`
  - 終了コード: `0`
  - 結果: `1125 件中 1125 件が一致した`
- コマンド 2: `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 12345`
  - 終了コード: `0`
  - 結果: `1125 件中 1125 件が一致した`
