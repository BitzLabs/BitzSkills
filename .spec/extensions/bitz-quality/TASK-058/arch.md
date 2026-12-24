# 依存の向きと循環の検査（TASK-058）

- 日付: 2026-12-24。対象のコミット: `49d7b28ec6159091c7a1317947138524776cd462`（作業ツリーの変更なし）
- 実行した者: 司令塔（実装の担当の報告とは別に、自分で実行した）
- 環境: Linux（WSL2）、Git 2.43.0、導入済みの `bitz` 1.1.0、このブランチの `bitz-sdd` 0.16.0
- コマンド: `uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base origin/main --config tests/tools/arch-config.json`
- 結果: 終了コード0。違反0件（循環を含む）、警告6件。純粋核に `bitz_sdd.scope_rules` を加えた設定で実行した

警告の6件は、新しいモジュールにはない。

| 場所 | 警告 | 扱い |
|---|---|---|
| `cli.py` の `parse_arguments` | 複雑度30 | 前からあり、`scope` の分岐を1つ足した。`cli.py` の分割は、この TASK の範囲の外とする |
| `cli.py` の `run` | 複雑度19、引数6個 | 同じ |
| `basever.py` の `load_base` | 複雑度12 | 基準版の解決を切り出して、小さくなった関数。前からの超過 |
| `doc_config.py` の `load_doc_config`、`parse_doc_config` | 複雑度11ずつ | 1つの関数を2つに分けた結果 |
