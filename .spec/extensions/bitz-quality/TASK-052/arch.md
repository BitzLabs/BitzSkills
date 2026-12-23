# TASK-052 依存の向きと循環の検査の記録（arch）

- 対象のコミット: `ca7590b373499054202a8e9296cb1daa9e626241`（PR #568）
- 基準版: `9108c2c606f1196bc08fa1bbfd3bee2343f0eda6`（検分のときの `origin/main`）
- レビューの実行 ID: `review-052-3`（1回目は `review-052-1`、対象 `7217e4259f2de96300523ad004845f91382ea866`。2回目は `review-052-2`、対象 `146d9ee62b82b350242691c5f22e240ac9b4e97e`）。変更のない作業ツリーで実行した

## コマンド

```text
uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 9108c2c606f1196bc08fa1bbfd3bee2343f0eda6 --config tests/tools/arch-config-github.json
```

終了コード: 0（CPython 3.14.6）

## 標準出力の全文

```text
ArchCheck: 違反 0 件、警告 0 件（基準版 9108c2c606f1）
```

終了コード0は、違反が0件であることを示す（異常なら2になる）。純粋核の一覧にない外殻は、`cli`、`collect`、`cleanupstate`、`ghclient`、`gitremote`、`gitstate`、`mergestate`、`worktreefiles` の8つである。
