---
id: "TASK-058"
title: "bitz-sdd に scope を実装する"
status: "done"
relations:
  addresses:
    - REQ-027:AC-01
    - REQ-027:AC-02
    - REQ-027:AC-03
    - REQ-027:AC-04
    - REQ-027:AC-05
    - REQ-027:AC-06
    - REQ-027:AC-07
    - REQ-027:AC-08
  requires:
    - TASK-057
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-027.md"
  - ".spec/extensions/bitz-sdd/TASK-058/"
  - ".spec/extensions/bitz-quality/TASK-058/"
x-plan: PLAN-018
x-phase: P2
x-risk: Q2
---

# TASK-058 bitz-sdd に scope を実装する

## Objective

TASK-057 の規範と fixture に従い、`bitz-sdd scope` を実装し、版を 0.16.0 にする。スキーマを `schemas.py` に登録する。README に使い方を加え、試験を REQ-027 の `tests` に登録する。
fixture に誤りが見つかれば、実装に合わせて直さず、規範に戻って司令塔が判断し、`fixture-author` が別のコミットで直す。

## 構造メモ

- 責務: 新しいモジュールは、変えたファイルを比べる TASK の変更範囲で分け、結果を組み立てる。
- 境界: 純粋核は、変えたファイルの一覧、TASK の情報（ID、状態、基準版と今の `changes`、文書のパス）、生成物の一覧を受け取り、分けた結果と終了コードを返す。比べる TASK の選び方と、待っている TASK の判定も純粋核に置く。Git、ファイル、Core の呼び出しは外殻（`cli.py` と、既にある `changes.py`、`basever.py`）に置く。
- 試験の層: AC-01〜AC-06 の判定は `unit`、AC-07 と AC-08 と Git からの入力は `integration`、コマンド全体は `conformance`（fixture）、依存の向きは `arch` で確かめる。

## Completion Criteria

- `bitz-sdd` の unit と integration の試験、fixture の全件が通り、ハッシュの種を変えても同じ結果になる
- ArchCheck に違反がなく、分岐カバレッジの結果を記録している
- PR #580 の変更で3つのファイルをすべて示し、PLAN-018 の「調べたこと」の PR を当て直した結果を記録している
- `record verify` が通過し、品質の計画、証拠、独立品質レビューが記録してある
- 提案50 §5.7 の項目（所見の数と処置、回数、時間、使用量）を記録している
