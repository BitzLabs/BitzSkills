---
id: "TASK-051"
title: "PR を統合する前の確認を作る"
status: "done"
relations:
  addresses:
    - REQ-021:AC-01
    - REQ-021:AC-02
    - REQ-021:AC-03
    - REQ-021:AC-04
    - REQ-021:AC-05
    - REQ-021:AC-06
    - REQ-021:AC-07
    - REQ-021:AC-08
    - REQ-021:AC-09
    - REQ-021:AC-10
    - REQ-021:AC-11
    - REQ-021:AC-12
    - REQ-021:AC-13
    - REQ-021:AC-14
    - REQ-021:AC-15
    - REQ-021:AC-16
    - REQ-021:AC-17
    - REQ-021:AC-18
    - REQ-021:AC-19
    - REQ-021:AC-20
    - REQ-021:AC-21
    - REQ-021:AC-22
    - REQ-021:AC-23
    - REQ-021:AC-24
    - REQ-021:AC-25
    - REQ-021:AC-26
    - REQ-021:AC-27
    - REQ-021:AC-28
  requires:
    - TASK-050
changes:
  - "plugins/bitz-github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - "tests/tools/arch-config-github.json"
  - ".spec/requirements/REQ-021.md"
  - ".spec/extensions/bitz-sdd/TASK-051/"
  - ".spec/extensions/bitz-quality/TASK-051/"
x-plan: PLAN-015
x-phase: P2
x-risk: Q2
---

# TASK-051 PR を統合する前の確認を作る

## Objective

MergeCheck を作る（REQ-021）。ルールセットと従来のブランチ保護の読み取りは、`check` の部品を使う。

構造メモ:

- 責務: 取得は、PR、コミット、チェック、レビュー、変えたファイル、既定のブランチの先頭を読む。判定は、それらと方針から、止める理由、確かめられない理由、人の承認の要否と理由、使える方法を返す。
- 境界: 応答の解釈、閉じるキーワードの抽出、判定、表示の組立てを純粋核とする。`gh` の起動を外殻とし、GET の要求だけを作れる今の部品を使う。
- 試験の層: AC-03〜AC-24、AC-27、AC-28 の判定は `unit`、AC-01、AC-02、AC-25、AC-26 と応答の読み取りは、`gh` の代役を使う `integration` で確かめる。

## Completion Criteria

- 規範に、使う API、条件ごとの判定、`mergeable` を計算し終えていない場合の扱い、閉じるキーワードの形がある
- 前のコミットのチェックだけが合格し、先頭のコミットのチェックが終わっていない PR を `ready` としない試験がある
- 読み取りの途中で先頭のコミットが変わる試験がある
- 権限のない者の承認、前のコミットへの承認、取り消された承認を数えない試験がある
- 同じ名前の複数の報告と、提供元の違う報告の試験がある
- 開いている PR で、このリポジトリの設定のもとで GitHub が統合を止めていると示すかを、実装の早い段階で確かめている
- 規範に、扱わない条件の一覧と、統合を止めていることを示す GitHub の値がある
- コミットと変えたファイルの一覧が打ち切られた場合に、`ready` としない試験がある
- PR のブランチで書き換えた方針が使われないことを確かめている
- 保護の設定を読めない場合に、必須のチェックを方針だけで決めて `ready` としない試験がある
- AC-01〜AC-28 を REQ-021 の `tests` に登録し、`record verify` が通過している
- 規範の各文に試験があり、期待値は規範から決めている
- 依存の向きと分岐カバレッジの検査を専用の設定で実行し、通っていない分岐を1つずつ説明している
- 代役が受け取った GitHub への要求がすべて GET で、Git の参照、索引、作業ツリーが変わらないことを試験で確かめている
- 品質の計画、証拠のファイル、作業者と別の担当による独立品質レビューが記録してある
