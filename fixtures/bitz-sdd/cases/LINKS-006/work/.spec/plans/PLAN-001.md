---
id: PLAN-001
title: 保存の計画
status: active
relations:
  serves: [MS-001]
  related: [NOTE-001]
phases:
  - id: P1
    title: 作る
    exit:
      - tasks: {ids: [TASK-001, TASK-002], status: done}
      - verify: {ids: [TASK-001]}
      - spec: {id: REQ-001, status: approved}
      - tasks: done
  - id: P2
    title: 確かめる
    exit:
      - tasks: {ids: [TASK-001], status: done}
      - phase: {plan: PLAN-002, phase: P1}
      - verify: {scope: phase}
---

# PLAN-001 保存の計画
