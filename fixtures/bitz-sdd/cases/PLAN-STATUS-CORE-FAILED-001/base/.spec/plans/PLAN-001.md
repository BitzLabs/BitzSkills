---
id: PLAN-001
title: 計画の記録
status: active
phases:
  - id: P1
    title: 段階
    exit:
      - tasks: done
      - phase: {plan: PLAN-002, phase: P2}
    passed:
      commit: "e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3"
      at: "2027-01-20"
      by: hide
  - id: P2
    title: 段階
    exit:
      - tasks: done
      - tasks: {ids: [TASK-001], status: done}
      - spec: {id: ADR-001, status: proposed}
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - verify: {ids: [TASK-001]}
      - quality: {scope: phase}
      - review: {scope: phase}
      - phase: {plan: PLAN-002, phase: P1}
      - manual: 画面を見る
---

# PLAN-001 計画の記録

## 目的

目的を書く。
