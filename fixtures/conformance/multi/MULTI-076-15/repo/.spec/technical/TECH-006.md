---
id: TECH-006
title: メンバーの規範文を確かめる方針
status: approved
tests:
  - path: tests/t06.py
    covers: [TECH-006:C-01, web::REQ-101:AC-01]
    command: platform
---

# TECH-006 メンバーの規範文を確かめる方針

## Context

メンバーの規範文を確かめる方針を定める。

## Constraints

- [TECH-006:C-01] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] 結果を記録する。
