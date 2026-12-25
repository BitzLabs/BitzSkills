# TASK-064 BranchCoverageCheck 結果

- データ採取:
  1. `uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-core/src/bitz --data-file=.venv/coverage/unit.coverage tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py`（340 tests OK, exit 0）
  2. `uv run --project plugins/bitz-sdd --with coverage==7.18.0 python -m coverage run --branch --append --source=plugins/bitz-sdd/src/bitz_sdd --data-file=.venv/coverage/unit.coverage tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py`（78 tests OK, exit 0）
- 検査コマンド: `uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base origin/main --config tests/tools/arch-config.json --data .venv/coverage/unit.coverage`
- 終了コード: `0`
- 基準版: `10b580a6cd06`（`origin/main`）
- 結果:
  - `bitz_sdd.task_done_core（plugins/bitz-sdd/src/bitz_sdd/task_done_core.py）: 通った 52 / 全体 52`
  - `BranchCoverageCheck: 変えた行の分岐 通った 52 / 全体 52、割合 100.00%`
- 未到達分岐: なし（0 件）。
