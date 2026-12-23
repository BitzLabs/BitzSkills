# TASK-052 分岐カバレッジの記録（branch-coverage）

- 対象のコミット: `ca7590b373499054202a8e9296cb1daa9e626241`（PR #568）
- 基準版: `9108c2c606f1196bc08fa1bbfd3bee2343f0eda6`（検分のときの `origin/main`）
- レビューの実行 ID: `review-052-3`（1回目は `review-052-1`、対象 `7217e4259f2de96300523ad004845f91382ea866`。2回目は `review-052-2`、対象 `146d9ee62b82b350242691c5f22e240ac9b4e97e`）。変更のない作業ツリーで実行した
- データのファイルは使い捨ての置き場に作り、記録の後に消した。下のコマンドでは `<データのファイル>` と書く

## データの採取

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=<データのファイル> tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py
```

終了コード: 0（CPython 3.14.6）

```text
警告: 0.5秒を超えた試験: test_closing.LongTextTests.test_long_repetitions 0.650秒
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 340 tests in 0.778s

OK
```

## 検査

```text
uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base 9108c2c606f1196bc08fa1bbfd3bee2343f0eda6 --config tests/tools/arch-config-github.json --data <データのファイル>
```

終了コード: 0

```text
bitz_github.cleanuprender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprender.py）: 通った 6 / 全体 6
bitz_github.cleanuprules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprules.py）: 通った 56 / 全体 56
bitz_github.evidence（plugins/bitz-github/skills/github-setup/scripts/bitz_github/evidence.py）: 通った 12 / 全体 12
bitz_github.gitoutput（plugins/bitz-github/skills/github-setup/scripts/bitz_github/gitoutput.py）: 通った 24 / 全体 24
bitz_github.pulls（plugins/bitz-github/skills/github-setup/scripts/bitz_github/pulls.py）: 通った 6 / 全体 6
bitz_github.worktreeuse（plugins/bitz-github/skills/github-setup/scripts/bitz_github/worktreeuse.py）: 通った 6 / 全体 6
BranchCoverageCheck: 変えた行の分岐 通った 110 / 全体 110、割合 100.00%（基準版 9108c2c606f1）
```

## 通っていない分岐の説明

通っていない分岐は0件なので、説明の対象はない。対象は純粋核だけで、外殻の `cleanupstate`、`gitstate`、`worktreefiles` の分岐はこの割合に入らない。外殻は、変異を入れた複製と integration の試験で確かめた（`diff-review.md`）。
