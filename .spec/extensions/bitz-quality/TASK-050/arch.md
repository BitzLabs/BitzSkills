# TASK-050 依存の向きと循環の検査の記録（arch）

- 対象のコミット: `cd62cf916025ac71e919d10c5aeb624d2991f013`（PR #571）。道具と試験は `main` の `19566b196f395b2f296c5b5ced0d80535d9b5278`（PR #568 の統合）と同じである
- 基準版: `6cb108fdb1506b9d9e6393a42b41718f8e11adef`（この TASK の作業の前のコミット。前の判定と同じ）。`origin/main` を基準にすると、道具の変更が0件になるためである。このため、後の TASK で変わった分も対象に入る
- レビューの実行 ID: `review-050-4`（前の判定の対象は `d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2`）。変更のない作業ツリーで、CPython 3.14.6 を使って実行した

## コマンド

```text
uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 6cb108fdb1506b9d9e6393a42b41718f8e11adef --config tests/tools/arch-config-github.json
```

終了コード: 0

## 標準出力の全文

```text
ArchCheck: 違反 0 件、警告 0 件（基準版 6cb108fdb150）
```

終了コード0は、違反が0件であることを示す（異常なら2になる）。純粋核の一覧にない外殻は、`cleanupstate`、`cli`、`collect`、`ghclient`、`gitremote`、`gitstate`、`mergestate`、`worktreefiles` の8つである。
