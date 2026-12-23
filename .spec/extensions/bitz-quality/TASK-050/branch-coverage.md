# TASK-050 分岐カバレッジの記録（branch-coverage）

- 対象のコミット: `d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2`（PR #565）
- 基準版: `6cb108fdb1506b9d9e6393a42b41718f8e11adef`（検分のときの `origin/main`）
- レビューの実行 ID: `review-050-3`（1回目は `b9edcc8f4`、2回目は `f50ea7883` が対象）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した
- データのファイルは使い捨ての置き場に作り、記録の後に消した。下のコマンドでは `<データのファイル>` と書く

## データの採取

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=<データのファイル> tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py
```

終了コード: 0

```text
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 211 tests in 0.219s

OK
```

## 検査

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base 6cb108fdb1506b9d9e6393a42b41718f8e11adef --config tests/tools/arch-config-github.json --data <データのファイル>
```

終了コード: 0

```text
bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 8 / 全体 8
bitz_github.gitoutput（plugins/bitz-github/skills/github-setup/scripts/bitz_github/gitoutput.py）: 通った 12 / 全体 12
bitz_github.naming（plugins/bitz-github/skills/github-setup/scripts/bitz_github/naming.py）: 通った 22 / 全体 22
bitz_github.startrender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/startrender.py）: 通った 14 / 全体 14
bitz_github.startrules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/startrules.py）: 通った 40 / 全体 40
bitz_github.target（plugins/bitz-github/skills/github-setup/scripts/bitz_github/target.py）: 通った 2 / 全体 2
BranchCoverageCheck: 変えた行の分岐 通った 98 / 全体 98、割合 100.00%（基準版 6cb108fdb150）
```

## 通っていない分岐の説明

通っていない分岐は0件なので、説明の対象はない。
