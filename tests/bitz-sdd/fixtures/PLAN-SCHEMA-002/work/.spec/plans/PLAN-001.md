---
id: PLAN-001
title: 計画の記録
status: active
phases:
  - id: P1
    title: 段階
    exit:
      - tasks: done
      - tasks: {ids: [TASK-001], status: cancelled}
      - spec: {id: REQ-001, status: approved}
      - spec: {id: TECH-001, status: outdated}
      - spec: {id: ADR-001, status: superseded}
      - spec: {id: TASK-001, status: open}
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - verify: {ids: [TASK-001]}
      - quality: {scope: phase}
      - review: {scope: phase}
      - phase: {plan: PLAN-002, phase: P1}
      - manual: 手で確かめる
    passed:
      commit: "e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f30123456789abcdef01234567"
      at: "2024-02-29"
      by: hide
      manual:
        - {condition: 画面, result: 確かめた}
      notes: [補足]
  - id: P2
    title: 段階
    exit:
      - check: clean
---

# PLAN-001 計画の記録

## 目的

目的を書く。
