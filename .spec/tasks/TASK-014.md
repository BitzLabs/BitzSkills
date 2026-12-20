---
id: "TASK-014"
title: "今のコードと試験を計測し、結果を提案44に書く"
status: "done"
changes: ["docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md"]
x-plan: PLAN-004
x-phase: P1
x-risk: Q0
---

# TASK-014 今のコードと試験を計測し、結果を提案44に書く

## Objective

PLAN-004 の P2 と P3 の要求を、実測にもとづいて決められるようにする。`plugins/bitz-core/src/bitz/` と `plugins/bitz-sdd/src/bitz_sdd/` と、
`tests/bitz-core/`、`tests/bitz-sdd/` を、作業ツリーを変えずに `.venv/probe-plan004/` で計測し、結果を提案44 に書く。計測するのは次のとおり。

- `ruff` の循環的複雑度（`C90`、閾値10と15）と引数の数（`PLR0913`、閾値5）に当たる関数の数と場所
- モジュールの import の向き（`ast` で求める）と、循環の有無
- subprocess とソケットを遮断し、試験ごとの時間を測る試作の実行器の下で、純粋な試験の候補（`tests/bitz-core/` の20ファイル、`tests/bitz-sdd/` の1ファイル）が通るかと、その時間
- 候補を `tests/unit/` の下へ移した場合に直す必要がある参照（CI、Gate B の認定、REQ の `tests` の登録、試験の中の相対パス）
- `coverage` の分岐カバレッジを、既存の実行器から測れるか

## Completion Criteria

- 提案44 に、計測のコマンド、対象のコミット、実際の出力の要約が書いてある
- 計測した事実と、推測した内容が分けて書いてある
- 作業ツリーに計測の生成物が残っていない
