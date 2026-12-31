---
id: TASK-143
title: "移管した TECH を現行版と照合し契約と内部構造を分類する"
status: open
relations:
  addresses: []
  related: [REQ-040, TECH-004]
changes:
  - ".spec/notes/NOTE-021.md"
  - ".spec/extensions/bitz-sdd/TASK-143/"
x-plan: PLAN-034
x-phase: P1
x-risk: Q1
---

# TASK-143 移管した TECH を現行版と照合し契約と内部構造を分類する

## Objective

着手時の main のコミットを固定し、PLAN-014 の移管元26文書と移管先27件の対応を調べる。現行の TECH との差を確認し、NOTE-021 に記録する。

## Completion Criteria

- 移管時の一覧と現行の一覧を照合し、増減、分割、対応不明を含めて件数を説明できる。
- 各文書について対象の節、保証する内容、変更可能な内部構造、混在または不明の区分と根拠がある。必須の依存制約は内部構造と区別する。
- PLAN-031 の関連する仕分けと照合し、独立の担当が全件の対応と混在箇所を確認した。
