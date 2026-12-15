---
id: PLAN-001
title: 計画の記録
status: active
phases:
  - id: P1
    title: 段階
    exit:
      - verify: {ids: [TASK-001]}
      - verify: {ids: [TASK-002]}
      - verify: {ids: [TASK-003]}
      - verify: {ids: [TASK-004]}
      - verify: {ids: [TASK-005]}
      - verify: {ids: [TASK-006]}
      - verify: {ids: [TASK-007]}
      - verify: {ids: [TASK-008]}
      - verify: {ids: [TASK-009]}
      - verify: {ids: [TASK-010]}
      - verify: {ids: [TASK-011]}
      - verify: {ids: [TASK-012]}
      - verify: {ids: [TASK-013]}
      - verify: {ids: [TASK-014]}
      - verify: {ids: [TASK-015]}
      - verify: {ids: [TASK-001, TASK-002]}
      - verify: {ids: [TASK-002, TASK-005]}
      - verify: {ids: [TASK-002, TASK-004, TASK-005]}
      - verify: {ids: [TASK-001, TASK-005]}
      - verify: {ids: [TASK-001, TASK-099]}
  - id: P2
    title: 段階
    exit:
      - verify: {scope: phase}
  - id: P3
    title: 段階
    exit:
      - verify: {scope: phase}
---

# PLAN-001 計画の記録

## 目的

目的を書く。
