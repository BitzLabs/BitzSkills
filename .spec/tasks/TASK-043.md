---
id: "TASK-043"
title: "用語集と設計書を、試験の層と構造の規範に合わせる"
status: "open"
relations: {}
changes: ["docs/用語集.md", "docs/02.設計書/02_品質属性と安全境界.md"]
x-plan: PLAN-010
x-phase: P2
x-risk: Q0
---

# TASK-043 用語集と設計書を、試験の層と構造の規範に合わせる

## Objective

ADR-108 で使う語を用語集に加え、設計書から ADR-108 を参照する。Core の動作と既存の語の意味は変えない。

## Completion Criteria

- 用語集に、純粋核、外殻、試験の層、分岐カバレッジがあり、仕様のカバレッジ（`coverage`）との違いが分かる
- 「品質属性と安全境界」の品質モデルから ADR-108 をたどれる
