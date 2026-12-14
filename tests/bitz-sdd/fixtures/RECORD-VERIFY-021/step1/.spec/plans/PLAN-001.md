---
id: PLAN-001
title: 計画の記録
status: active
phases:
  - id: P1
    title: 段階
    exit:
      - verify: {scope: phase}
    passed:
      commit: "1111111111111111111111111111111111111111"
      at: "2026-01-05"
      by: hide
  - id: P2
    title: 段階
    exit:
      - quality: {scope: phase}
    passed:
      commit: "1111111111111111111111111111111111111111"
      at: "2026-01-05"
      by: hide
  - id: P3
    title: 段階
    exit:
      - verify: {ids: [TASK-005, TASK-001]}
  - id: P4
    title: 段階
    exit:
      - verify: {scope: phase}
    passed:
      commit: "1111111111111111111111111111111111111111"
      at: "2026-01-05"
      by: hide
---

# PLAN-001 計画の記録

## 目的

目的を書く。
