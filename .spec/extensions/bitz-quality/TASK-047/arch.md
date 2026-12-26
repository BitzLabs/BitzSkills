# TASK-047 依存の向きと循環の検査の記録（arch）

- 対象のコミット: `17d8c9a7326960a3f352f413ce7916da35bd6c03`（PR #557）
- 基準版: `a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc`（検分のときの `origin/main`）
- レビューの実行 ID: `review-047-2`（1回目は `review-047-1`、対象 `11a87944ded006743d3715227f3498359b91add5`）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した

## コマンド

```text
uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc --config tests/tools/arch-config-github.json
```

終了コード: 0

## 標準出力の全文

```text
ArchCheck: 違反 0 件、警告 0 件（基準版 a8d0b94dea43）
```

終了コード0は、違反が0件であることを示す（異常なら2になる）。純粋核の一覧にない外殻は、`cli`、`collect`、`ghclient`、`gitremote` の4つである。
