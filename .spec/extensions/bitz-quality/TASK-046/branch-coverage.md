# TASK-046 分岐カバレッジの記録（branch-coverage）

- 対象のコミット: `2e4f3bec73447930296de69ac3537730ccc4b8dd`（PR #555）
- 基準版: `ae08481878bc6994e9ebe8d310f6da736f2a99ab`（検分のときの `origin/main`）
- 採った時点: 再レビュー（`review-046-2`）で実行した後、証拠のファイルに残すために採り直した。採り直したときの HEAD は `8e2761851ea038cba59b4a7a06b95e777145ca03` で、
  対象のコミットから `plugins/`、`tests/`、`.github/`、`.spec/bitz.yaml` が変わっていないことを `git diff --quiet` で確かめた。結果は再レビューのときと同じだった
- データのファイルは使い捨ての置き場に作り、記録の後に消した。下のコマンドでは `<データのファイル>` と書く

## データの採取

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=<データのファイル> tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py
```

終了コード: 0

```text
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 84 tests in 0.029s

OK
```

## 検査

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base ae08481878bc6994e9ebe8d310f6da736f2a99ab --config tests/tools/arch-config-github.json --data <データのファイル>
```

終了コード: 0

```text
bitz_github.api（plugins/bitz-github/skills/github-setup/scripts/bitz_github/api.py）: 通った 42 / 全体 42
bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 28 / 全体 28
bitz_github.policy（plugins/bitz-github/skills/github-setup/scripts/bitz_github/policy.py）: 通った 72 / 全体 72
bitz_github.problem（plugins/bitz-github/skills/github-setup/scripts/bitz_github/problem.py）: 通った 2 / 全体 2
bitz_github.render（plugins/bitz-github/skills/github-setup/scripts/bitz_github/render.py）: 通った 10 / 全体 10
bitz_github.target（plugins/bitz-github/skills/github-setup/scripts/bitz_github/target.py）: 通った 18 / 全体 18
BranchCoverageCheck: 変えた行の分岐 通った 172 / 全体 172、割合 100.00%（基準版 ae08481878bc）
```

## 通っていない分岐の説明

通っていない分岐は0件なので、説明の対象はない。
