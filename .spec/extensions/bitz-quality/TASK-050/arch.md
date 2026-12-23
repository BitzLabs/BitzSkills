# TASK-050 依存の向きと循環の検査の記録（arch）

- 対象のコミット: `d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2`（PR #565）
- 基準版: `6cb108fdb1506b9d9e6393a42b41718f8e11adef`（検分のときの `origin/main`）
- レビューの実行 ID: `review-050-3`（1回目は `b9edcc8f4`、2回目は `f50ea7883` が対象）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した

## コマンド

```text
uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 6cb108fdb1506b9d9e6393a42b41718f8e11adef --config tests/tools/arch-config-github.json
```

終了コード: 0

## 標準出力の全文

```text
ArchCheck: 違反 0 件、警告 0 件（基準版 6cb108fdb150）
```

終了コード0は、違反が0件であることを示す（異常なら2になる）。純粋核の一覧にない外殻は、`cli`、`collect`、`ghclient`、`gitremote`、`gitstate` の5つである。
