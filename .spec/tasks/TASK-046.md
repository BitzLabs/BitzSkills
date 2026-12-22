---
id: "TASK-046"
title: "方針ファイルの規範を書き、既定のブランチの版の読み取りと検証を作る"
status: "done"
relations:
  addresses:
    - REQ-016:AC-01
    - REQ-016:AC-02
    - REQ-016:AC-03
    - REQ-016:AC-04
    - REQ-016:AC-05
    - REQ-016:AC-06
    - REQ-016:AC-07
    - REQ-016:AC-08
    - REQ-016:AC-09
    - REQ-016:AC-10
    - REQ-016:AC-11
    - REQ-016:AC-12
changes:
  - "plugins/bitz-github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - "tests/tools/arch-config-github.json"
  - ".github/workflows/ci.yml"
  - "tests/tools/test_repo_wiring.py"
  - ".spec/bitz.yaml"
  - "AGENTS.md"
  - ".spec/requirements/REQ-016.md"
  - ".spec/extensions/bitz-sdd/TASK-046/"
  - ".spec/extensions/bitz-quality/TASK-046/"
x-plan: PLAN-012
x-phase: P2
x-risk: Q2
---

# TASK-046 方針ファイルの規範を書き、既定のブランチの版の読み取りと検証を作る

## Objective

`plugins/bitz-github/` の骨組みと、方針ファイルの規範、JSON Schema、例を置き、PolicyReader を作る（REQ-016）。
あわせて、試験のコマンド、CI のジョブ、AGENTS.md の構成と検証コマンドの説明を加える。

構造メモ:

- 責務: 方針の検証は、TOML を読んだ値を受け取り、方針か誤りの一覧を返す。対象の決定は、引数とリモートの一覧から、対象のリポジトリか誤りを返す。方針の取得は、草案か GitHub から、方針の内容と出所を得る。
- 境界: 検証、省いた値の補い、誤りの組立てを純粋核とする。`gh` の起動、ファイルの読み取り、終了コードでの終了を外殻とする。純粋核は、内容と出所を値で受け取る。
- 試験の層: AC-05〜AC-07 は `unit`、AC-01〜AC-04、AC-08〜AC-12 は `gh` の代役を使う `integration` で確かめる。AC-02 と AC-10〜AC-12 は、選択の判定を `unit` でも確かめる。依存の向きは `arch` で確かめる。

## Completion Criteria

- 規範に、すべてのキーの型、値の範囲、必須かどうか、省いたときの意味がある
- 規範に、方針がないと確かめる条件がある。既定のブランチの先頭のコミットの ID を固定し、その ID で方針を読む
- 規範、JSON Schema、検証が受け付けるキーの一致を試験で確かめている
- 手元、既定でないブランチ、既定のブランチに違う方針を置いた試験で、既定のブランチの値だけが使われる
- 方針がない場合（終了コード4）と、有無を確かめられない場合（終了コード3）を見分ける試験がある
- AC-01〜AC-12 を REQ-016 の `tests` に登録し、`record verify` が通過している
- CI の専用のジョブで、`unit` と `integration` の試験、依存の向きの検査、分岐カバレッジの検査が動く。通っていない分岐を1つずつ説明している
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
