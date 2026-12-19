---
id: "TASK-006"
title: "E03の発見を直す規範とスキーマを書く"
status: "done"
relations: {"addresses": ["REQ-005:AC-01", "REQ-005:AC-02", "REQ-005:AC-03", "REQ-005:AC-04", "REQ-005:AC-05"]}
changes: ["plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", ".spec/requirements/REQ-005.md", ".spec/extensions/bitz-sdd/TASK-006/"]
x-plan: PLAN-002
x-phase: P1
x-risk: Q1
---

# TASK-006 E03の発見を直す規範とスキーマを書く

## Objective

`plan pass`の記録の後の結果（10_plan_pass §7）、`verify`と`quality`の理由の決め方（08_plan_status §5.1、§8）、`PLAN-REGRESSION`の診断に示す採り直しのコマンド、
すべての段階を通過した`active`のPLANの案内（08_plan_status §8.2）、`record verify`の記録に手元の絶対パスが入るときのwarningの診断（09_write_commands §3、01_共通契約 §7）を、
`plugins/bitz-sdd/spec/`の規範とスキーマに書く。別々の担当がfixtureと実装を書いても食い違わない詳しさにする。

## Completion Criteria

- REQ-005の5句が、規範のどこかに対応している
- 作業者と別の担当が規範を検分し、残った重大な指摘がない
- スキーマがDraft 2020-12として妥当である
