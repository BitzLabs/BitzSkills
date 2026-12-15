---
id: TECH-041
title: 別のメンバーの規範文を確かめる方針
status: approved
tests:
  - path: tests/t41.py
    covers: [TECH-041:C-01, api::REQ-201:AC-01]
    command: frontend
---

# TECH-041 別のメンバーの規範文を確かめる方針

## Context

別のメンバーの規範文を確かめる方針を定める。

## Constraints

- [TECH-041:C-01] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] 入力を検証する。
