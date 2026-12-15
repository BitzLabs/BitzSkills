# Core 1.0の比較タスク

本ディレクトリは、仕様の記述とレビューの効果を評価する。機械の性能fixtureとは別である。各比較タスクは、
通常のMarkdownによる基準条件と、Bitzによる条件を同等に持つ。参加者は比較タスクを完了するまで
`answer-key.json`を読んではならない。

ADR-058により、実測は任意の研究として扱い、Core 1.0のGate Cまたはリリースの条件にはしない。

手順の正本は`protocol.json`とする。条件はAB／BAの均衡した順序で割り当て、比較タスクのクリーンなコピーを使い、ネットワークと外部の
支援を禁止し、必須の4指標をすべて記録する。比較タスクは、完了条件が盲検のレビューを通過した場合だけ完了とする。
5件の比較タスクの定義、プロトコル、正解表、結果のスキーマはまとめてバージョン管理し、1つを変える場合はプロトコルの新しいバージョンを作る。

`tasks/*.json`は`task.schema.json`、`protocol.json`は`protocol.schema.json`、`answer-key.json`は
`answer-key.schema.json`、観測値は`result.schema.json`で検証する。

リポジトリのルートで`uv run fixtures/core/validate_benchmarks.py`を実行すると、固定した入力とスキーマおよび`taskId`・`answer-key.json`の整合を、性能のデータセットとあわせて検証する。
観測値のスキーマ（`result.schema.json`）は構造を検査する固定資産として保持している（ADR-058 により実測は任意の研究扱い）。
[性能fixtureの対象外](../performance/README.md#6-対象外)に挙げたCore 1.0の対象外の機能は、これらの比較タスクにも適用する。
