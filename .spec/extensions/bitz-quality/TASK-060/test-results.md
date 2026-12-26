# TASK-060 単体・結合・既存契約試験の実行結果（`test-results`）

## 1. UnitRunner（`unit` 層: `tests/skills/test_quality_doc_core.py`）

```text
$ UV_OFFLINE=1 uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/skills/test_quality_doc_core.py
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 15 tests in 0.001s

OK
```

## 2. `unit` + `integration` + 既存契約試験（`test_quality_doc_core.py`・`test_quality_doc_cli.py`・`test_quality_contracts.py`）

```text
$ UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest tests/skills/test_quality_doc_core.py tests/skills/test_quality_doc_cli.py tests/skills/test_quality_contracts.py
.................................................................
----------------------------------------------------------------------
Ran 65 tests in 0.643s

OK
```

## 3. `bitz check TASK-060`

```json
{"schemaVersion": "1.0", "operation": "check", "status": "passed", "scope": "selected", "workspace": {"id": "root", "path": "."}, "revision": {"base": "4a2b35646477d1192930f2b97e26104b87c6c488", "commit": "4a2b35646477d1192930f2b97e26104b87c6c488", "dirty": true}, "checkedDocumentCount": 2, "checkedStatementCount": 8, "durationMs": 862, "diagnostics": []}
```
