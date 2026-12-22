---
id: "TASK-042"
title: "試験の層と構造の規範の正本を作り、4つのスキルから使う"
status: "done"
relations: {"addresses": ["REQ-014:AC-01", "REQ-014:AC-02", "REQ-014:AC-03", "REQ-014:AC-04", "REQ-014:AC-05", "REQ-014:AC-06", "REQ-014:AC-07", "REQ-014:AC-08", "REQ-014:AC-09", "REQ-014:AC-10", "REQ-014:AC-11", "REQ-014:AC-12", "REQ-014:AC-13", "REQ-014:AC-14", "REQ-014:AC-15", "REQ-014:AC-16", "REQ-014:AC-17"]}
changes: ["plugins/bitz-quality/skills/", "plugins/bitz-quality/README.md", "plugins/bitz-quality/plugin.json", "plugins/bitz-sdd/skills/sdd-plan/", "plugins/bitz-sdd/skills/sdd-implement/", "tests/skills/test_structure_rules.py", ".spec/bitz.yaml", ".spec/requirements/REQ-014.md", ".spec/extensions/bitz-sdd/TASK-042/", ".spec/extensions/bitz-quality/TASK-042/"]
x-plan: PLAN-010
x-phase: P2
x-risk: Q2
---

# TASK-042 試験の層と構造の規範の正本を作り、4つのスキルから使う

## Objective

ADR-108 の基準を`quality-plan` の参照資料`structure-and-tests.md` に書き、`quality-plan`、`quality-review`、`sdd-plan`、`sdd-implement` の手順につなぐ。
Core、`bitz-sdd` の CLI、品質の記録のスキーマ、4つのスキルの`description`、`.agents/` の固定した複製は変えない。

## Completion Criteria

- REQ-014 の17件の規範文に、対応する文がスキルか正本にあり、試験を`tests` に登録してある
- 目安の値を`sdd-*` に書き加えた写しと、リンクを壊した写しで、試験が失敗する
- `.spec/bitz.yaml` のコマンド`skills` で`jsonschema` を使う試験が動き、既存の`skills` の試験も通る
- スキルの単体試験と評価契約の監査が通り、4つのスキルの`description` が変わっていない
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
