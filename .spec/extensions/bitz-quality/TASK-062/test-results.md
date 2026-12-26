# TASK-062 単体・結合試験結果（`test-results`）

## 1. `unit` 層（UnitRunner: `tests/unit/bitz-sdd/test_*.py`）

```text
$ UV_OFFLINE=1 uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 63 tests in 0.023s

OK
```

## 2. `integration` 層（`tests/bitz-sdd/test_*.py`）

```text
$ UV_OFFLINE=1 uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'
Ran 438 tests in 62.295s

OK
```

コマンド対象 3 ファイル（`test_lint_diff`・`test_cli`・`test_schema_constants`）の司令塔再実行:
```text
Ran 48 tests in 3.829s

OK
```
