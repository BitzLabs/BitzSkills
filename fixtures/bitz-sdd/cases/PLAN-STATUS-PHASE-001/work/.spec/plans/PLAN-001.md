---
id: PLAN-001
title: 計画の記録
status: active
phases:
  - id: P1
    title: 段階
    exit:
      - check: clean
    passed:
      commit: "e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3"
      at: "2027-01-20"
      by: hide
  - id: P2
    title: 段階
    exit:
      - phase: {plan: PLAN-001, phase: P1}
      - phase: {plan: PLAN-002, phase: P1}
      - phase: {plan: PLAN-002, phase: P2}
      - phase: {plan: PLAN-002, phase: P9}
      - phase: {plan: PLAN-099, phase: P1}
      - phase: {plan: PLAN-003, phase: P1}
      - phase: {plan: PLAN-004, phase: P1}
      - phase: {plan: PLAN-005, phase: P1}
---

# PLAN-001 計画の記録

## 目的

目的を書く。
