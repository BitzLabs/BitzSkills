# TASK-062 受入れ fixture 実行結果（`conformance`）

```text
$ UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6
1098 件中 1098 件が一致した
exit code: 0

$ UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 12345
1098 件中 1098 件が一致した
exit code: 0
```

新規追加 8 件（`LINT-DIFF-001`〜`006`、`ARGS-189`、`ARGS-190`）を含む全 1098 件が、既定および `--hash-seed 12345` の双方で一致した。
