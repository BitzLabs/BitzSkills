---
id: "TASK-050"
title: "方針にブランチの名前とワークツリーのキーを加え、開始の前の確認を作る"
status: "done"
relations:
  addresses:
    - REQ-020:AC-01
    - REQ-020:AC-02
    - REQ-020:AC-03
    - REQ-020:AC-04
    - REQ-020:AC-05
    - REQ-020:AC-06
    - REQ-020:AC-07
    - REQ-020:AC-08
    - REQ-020:AC-09
    - REQ-020:AC-10
    - REQ-020:AC-11
changes:
  - "plugins/bitz-github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - "tests/tools/arch-config-github.json"
  - ".spec/requirements/REQ-020.md"
  - ".spec/extensions/bitz-sdd/TASK-050/"
  - ".spec/extensions/bitz-quality/TASK-050/"
x-plan: PLAN-015
x-phase: P2
x-risk: Q2
---

# TASK-050 方針にブランチの名前とワークツリーのキーを加え、開始の前の確認を作る

## Objective

方針の規範に `branch.nameStyle`、`worktree.use`、`worktree.directory` を加え、StartCheck を作る（REQ-020、ADR-111）。このリポジトリの方針ファイルには、まだ書かない（TASK-053）。

構造メモ:

- 責務: 名前の判定は、候補の名前、方針、今あるブランチの一覧から、合わない規則を返す。状態の判定は、手元の起点、起点、作業ツリーの状態から、結果を返す。
- 境界: 名前の規則、衝突、結果と終了コード、表示の組立てを純粋核とする。`git` と `gh` の起動を外殻とする。`git` は、参照と索引を書き換えない引数で起動する。
- 試験の層: AC-02、AC-03、AC-05〜AC-08、AC-10、AC-11 の判定は `unit`、AC-01〜AC-09 の結合は実際の Git と `gh` の代役を使う `integration` で確かめる。

## Completion Criteria

- 規範、JSON Schema、検証、スキルに同梱したキーの一覧が、加えた3つのキーで一致している
- 加えたキーのない今の方針ファイルを、これまでどおり読める
- 対象のリポジトリを指すリモートが複数ある場合と、フォークで作業する場合の、手元の起点の決め方が規範にある
- 置き場所のパスの基準（追加のワークツリーから実行した場合）と、まだないディレクトリの扱いが規範にある
- AC-01〜AC-11 を REQ-020 の `tests` に登録し、`record verify` が通過している
- 規範の各文に試験があり、期待値は規範から決めている
- 依存の向きと分岐カバレッジの検査を専用の設定で実行し、通っていない分岐を1つずつ説明している
- 代役が受け取った GitHub への要求がすべて GET で、Git の参照、索引、作業ツリーが変わらないことを試験で確かめている
- 品質の計画、証拠のファイル、作業者と別の担当による独立品質レビューが記録してある
