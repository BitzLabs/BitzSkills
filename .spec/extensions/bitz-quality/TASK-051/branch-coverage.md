# TASK-051 分岐カバレッジの記録（branch-coverage）

- 対象のコミット: `e1e6b6f4a5fc8329785cf7873cf522bd64ee5683`（PR #566）
- 基準版: `bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f`（検分のときの `origin/main`）
- レビューの実行 ID: `review-051-2`（1回目は `review-051-1`、対象 `db68f728edd05302a94341495a45e1bca3c33eb6`）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した
- データのファイルは使い捨ての置き場に作り、記録の後に消した。下のコマンドでは `<データのファイル>` と書く

## データの採取

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=<データのファイル> tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py
```

終了コード: 0

```text
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 297 tests in 1.768s

OK
```

## 検査

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f --config tests/tools/arch-config-github.json --data <データのファイル>
```

終了コード: 0

```text
bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 10 / 全体 10
bitz_github.closing（plugins/bitz-github/skills/github-setup/scripts/bitz_github/closing.py）: 通った 26 / 全体 26
bitz_github.mergechecks（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergechecks.py）: 通った 26 / 全体 26
bitz_github.mergerender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerender.py）: 通った 8 / 全体 8
bitz_github.mergereviews（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergereviews.py）: 通った 24 / 全体 24
bitz_github.mergerules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py）: 通った 78 / 全体 78
bitz_github.protection（plugins/bitz-github/skills/github-setup/scripts/bitz_github/protection.py）: 通った 4 / 全体 4
bitz_github.pulls（plugins/bitz-github/skills/github-setup/scripts/bitz_github/pulls.py）: 通った 24 / 全体 24
BranchCoverageCheck: 変えた行の分岐 通った 200 / 全体 200、割合 100.00%（基準版 bcf390c2ccf6）
```

## 通っていない分岐の説明

通っていない分岐は0件なので、説明の対象はない。
