---
id: TECH-043
title: 不在の規範文を確かめる方針
status: approved
tests:
  - path: tests/t43.py
    covers: [TECH-043:C-01, api::REQ-201:AC-99]
    command: frontend
---

# TECH-043 不在の規範文を確かめる方針

## Context

不在の規範文を確かめる方針を定める。

## Constraints

- [TECH-043:C-01] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] 入力を検証する。
