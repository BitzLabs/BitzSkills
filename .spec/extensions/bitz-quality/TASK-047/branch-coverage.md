# TASK-047 分岐カバレッジの記録（branch-coverage）

- 対象のコミット: `17d8c9a7326960a3f352f413ce7916da35bd6c03`（PR #557）
- 基準版: `a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc`（検分のときの `origin/main`）
- レビューの実行 ID: `review-047-2`（1回目は `review-047-1`、対象 `11a87944ded006743d3715227f3498359b91add5`）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した
- データのファイルは使い捨ての置き場に作り、記録の後に消した。下のコマンドでは `<データのファイル>` と書く

## データの採取

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=<データのファイル> tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py
```

終了コード: 0

```text
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 158 tests in 0.158s

OK
```

## 検査

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc --config tests/tools/arch-config-github.json --data <データのファイル>
```

終了コード: 0

```text
bitz_github.api（plugins/bitz-github/skills/github-setup/scripts/bitz_github/api.py）: 通った 12 / 全体 12
bitz_github.checkrender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/checkrender.py）: 通った 22 / 全体 22
bitz_github.compare（plugins/bitz-github/skills/github-setup/scripts/bitz_github/compare.py）: 通った 48 / 全体 48
bitz_github.policy（plugins/bitz-github/skills/github-setup/scripts/bitz_github/policy.py）: 通った 8 / 全体 8
bitz_github.protection（plugins/bitz-github/skills/github-setup/scripts/bitz_github/protection.py）: 通った 52 / 全体 52
bitz_github.reading（plugins/bitz-github/skills/github-setup/scripts/bitz_github/reading.py）: 通った 40 / 全体 40
bitz_github.render（plugins/bitz-github/skills/github-setup/scripts/bitz_github/render.py）: 通った 8 / 全体 8
bitz_github.reports（plugins/bitz-github/skills/github-setup/scripts/bitz_github/reports.py）: 通った 8 / 全体 8
bitz_github.settings（plugins/bitz-github/skills/github-setup/scripts/bitz_github/settings.py）: 通った 18 / 全体 18
BranchCoverageCheck: 変えた行の分岐 通った 216 / 全体 216、割合 100.00%（基準版 a8d0b94dea43）
```

## 通っていない分岐の説明

通っていない分岐は0件なので、説明の対象はない。
