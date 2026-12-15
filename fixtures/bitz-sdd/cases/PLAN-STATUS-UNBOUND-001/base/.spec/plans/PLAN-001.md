---
id: PLAN-001
title: 計画の記録
status: active
phases:
  - id: P1
    title: 段階
    exit:
      - tasks: done
      - verify: {scope: phase}
  - id: P2
    title: 段階
    exit:
      - tasks: done
      - verify: {scope: phase}
  - id: P3
    title: 段階
    exit:
      - tasks: done
      - quality: {scope: phase}
  - id: P4
    title: 段階
    exit:
      - quality: {scope: phase}
      - tasks: {ids: [TASK-002], status: cancelled}
---

# PLAN-001 計画の記録

## 目的

目的を書く。
