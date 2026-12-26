# TASK-050 分岐カバレッジの記録（branch-coverage）

- 対象のコミット: `cd62cf916025ac71e919d10c5aeb624d2991f013`（PR #571）。道具と試験は `main` の `19566b196f395b2f296c5b5ced0d80535d9b5278`（PR #568 の統合）と同じである
- 基準版: `6cb108fdb1506b9d9e6393a42b41718f8e11adef`（この TASK の作業の前のコミット。前の判定と同じ）。`origin/main` を基準にすると、道具の変更が0件になるためである。このため、後の TASK で変わった分も対象に入る
- レビューの実行 ID: `review-050-4`（前の判定の対象は `d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2`）。変更のない作業ツリーで、CPython 3.14.6 を使って実行した
- データのファイルは使い捨ての置き場に作り、記録の後に消した。下のコマンドでは `<データのファイル>` と書く

## データの採取

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=<データのファイル> tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py
```

終了コード: 0

```text
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 340 tests in 0.529s

OK
```

## 検査

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base 6cb108fdb1506b9d9e6393a42b41718f8e11adef --config tests/tools/arch-config-github.json --data <データのファイル>
```

終了コード: 0

```text
bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 10 / 全体 10
bitz_github.cleanuprender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprender.py）: 通った 6 / 全体 6
bitz_github.cleanuprules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprules.py）: 通った 56 / 全体 56
bitz_github.closing（plugins/bitz-github/skills/github-setup/scripts/bitz_github/closing.py）: 通った 26 / 全体 26
bitz_github.evidence（plugins/bitz-github/skills/github-setup/scripts/bitz_github/evidence.py）: 通った 12 / 全体 12
bitz_github.gitoutput（plugins/bitz-github/skills/github-setup/scripts/bitz_github/gitoutput.py）: 通った 30 / 全体 30
bitz_github.mergechecks（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergechecks.py）: 通った 26 / 全体 26
bitz_github.mergerender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerender.py）: 通った 8 / 全体 8
bitz_github.mergereviews（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergereviews.py）: 通った 24 / 全体 24
bitz_github.mergerules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py）: 通った 78 / 全体 78
bitz_github.naming（plugins/bitz-github/skills/github-setup/scripts/bitz_github/naming.py）: 通った 22 / 全体 22
bitz_github.protection（plugins/bitz-github/skills/github-setup/scripts/bitz_github/protection.py）: 通った 4 / 全体 4
bitz_github.pulls（plugins/bitz-github/skills/github-setup/scripts/bitz_github/pulls.py）: 通った 30 / 全体 30
bitz_github.startrender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/startrender.py）: 通った 6 / 全体 6
bitz_github.startrules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/startrules.py）: 通った 40 / 全体 40
bitz_github.target（plugins/bitz-github/skills/github-setup/scripts/bitz_github/target.py）: 通った 2 / 全体 2
bitz_github.worktreeuse（plugins/bitz-github/skills/github-setup/scripts/bitz_github/worktreeuse.py）: 通った 6 / 全体 6
BranchCoverageCheck: 変えた行の分岐 通った 386 / 全体 386、割合 100.00%（基準版 6cb108fdb150）
```

## 通っていない分岐の説明

通っていない分岐は0件なので、説明の対象はない。
