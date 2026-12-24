---
id: "TASK-052"
title: "作業ブランチとワークツリーを消す前の確認を作る"
status: "done"
relations:
  addresses:
    - REQ-022:AC-01
    - REQ-022:AC-02
    - REQ-022:AC-03
    - REQ-022:AC-04
    - REQ-022:AC-05
    - REQ-022:AC-06
    - REQ-022:AC-07
    - REQ-022:AC-08
    - REQ-022:AC-09
    - REQ-022:AC-10
  requires:
    - TASK-051
changes:
  - "plugins/bitz-github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - "tests/tools/arch-config-github.json"
  - ".spec/requirements/REQ-022.md"
  - ".spec/extensions/bitz-sdd/TASK-052/"
  - ".spec/extensions/bitz-quality/TASK-052/"
x-plan: PLAN-015
x-phase: P2
x-risk: Q2
---

# TASK-052 作業ブランチとワークツリーを消す前の確認を作る

## Objective

CleanupCheck を作る（REQ-022）。

構造メモ:

- 責務: 証拠の判定は、祖先の関係と PR の状態から、統合済みか、統合していないか、確かめられないかを返す。状態の判定は、ワークツリーの一覧と状態から、失う作業を返す。
- 境界: 証拠の合成、結果と終了コード、表示の組立てを純粋核とする。`git` と `gh` の起動を外殻とする。
- 試験の層: 証拠の合成と結果は `unit`、AC-01〜AC-10 の結合は、実際の Git と `gh` の代役を使う `integration` で確かめる。

## Completion Criteria

- REQ-022 の Verification に挙げた履歴とワークツリーの状態の試験がある
- 規範に、リベースと二分探索の途中のワークツリーを見つける方法がある
- 統合していない作業を `safe` とする経路がないことを、変異を入れた複製で確かめている
- 対象のブランチを使うワークツリーがない場合、メインの作業ツリーの場合、追加のワークツリーの場合の試験がある
- AC-01〜AC-10 を REQ-022 の `tests` に登録し、`record verify` が通過している
- 規範の各文に試験があり、期待値は規範から決めている
- 依存の向きと分岐カバレッジの検査を専用の設定で実行し、通っていない分岐を1つずつ説明している
- 代役が受け取った GitHub への要求がすべて GET で、Git の参照、索引、作業ツリーが変わらないことを試験で確かめている
- 品質の計画、証拠のファイル、作業者と別の担当による独立品質レビューが記録してある
