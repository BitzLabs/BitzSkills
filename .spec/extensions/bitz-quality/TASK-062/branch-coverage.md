# TASK-062 BranchCoverageCheck 結果（`branch-coverage`）

```text
$ UV_OFFLINE=1 uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base 4932882d3188451a5ac712b6c310f501128b4b22 --config tests/tools/arch-config.json --data ../../.venv/coverage/w6.coverage
bitz_sdd.lint_diff（plugins/bitz-sdd/src/bitz_sdd/lint_diff.py）: 通った 18 / 全体 18
BranchCoverageCheck: 変えた行の分岐 通った 18 / 全体 18、割合 100.00%（基準版 4932882d3188）
```

- 終了コード: `0`
- 未通過の分岐: `0` 件（`18 / 18 = 100.00%`）
