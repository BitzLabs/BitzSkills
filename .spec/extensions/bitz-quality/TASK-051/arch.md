# TASK-051 依存の向きと循環の検査の記録（arch）

- 対象のコミット: `e1e6b6f4a5fc8329785cf7873cf522bd64ee5683`（PR #566）
- 基準版: `bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f`（検分のときの `origin/main`）
- レビューの実行 ID: `review-051-2`（1回目は `review-051-1`、対象 `db68f728edd05302a94341495a45e1bca3c33eb6`）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した

## コマンド

```text
uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f --config tests/tools/arch-config-github.json
```

終了コード: 0

## 標準出力の全文

```text
ArchCheck: 違反 0 件、警告 0 件（基準版 bcf390c2ccf6）
```

終了コード0は、違反が0件であることを示す（異常なら2になる）。純粋核の一覧にない外殻は、`cli`、`collect`、`ghclient`、`gitremote`、`gitstate`、`mergestate` の6つである。
