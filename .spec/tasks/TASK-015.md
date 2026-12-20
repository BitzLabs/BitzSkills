---
id: "TASK-015"
title: "試験の層の要求と、純粋核と外殻の分け方を決める"
status: "open"
relations: {"requires": ["TASK-014"]}
changes: ["docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md", ".spec/requirements/REQ-007.md", ".spec/requirements/REQ-008.md"]
x-plan: PLAN-004
x-phase: P1
x-risk: Q0
---

# TASK-015 試験の層の要求と、純粋核と外殻の分け方を決める

## Objective

TASK-014 の計測をもとに、unit の層（REQ-007）と、arch と差分の分岐カバレッジ（REQ-008）の要求の草案を書く。
純粋核と外殻のモジュールの分け方、`tests/unit/` の置き場、閾値を警告にするか失敗にするかを、利用者に決めてもらい、提案44 に書く。

## Completion Criteria

- REQ-007 と REQ-008 の草案があり、受入条件が観測できる形で書いてある
- 純粋核と外殻の分け方、`tests/unit/` の置き場、閾値の扱いについて、利用者の決定が提案44 に書いてある
- 提案44 の D6（既存の試験を大きく移さない）を、純粋な試験を `tests/unit/` へ移す決定（2026-12-20）で改めたことが書いてある
