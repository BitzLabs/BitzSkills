---
id: "TASK-007"
title: "E03の発見を直すfixtureを作る"
status: "done"
relations: {"addresses": ["REQ-005:AC-01", "REQ-005:AC-02", "REQ-005:AC-03", "REQ-005:AC-04", "REQ-005:AC-05"], "requires": ["TASK-006"]}
changes: ["fixtures/bitz-sdd/", ".spec/extensions/bitz-sdd/TASK-007/"]
x-plan: PLAN-002
x-phase: P2
x-risk: Q1
---

# TASK-007 E03の発見を直すfixtureを作る

## Objective

TASK-006の規範だけを根拠に、REQ-005の句を確かめる受入れのfixtureを作り、既存のfixtureの期待値と版（`toolVersion`）を改める。実装は読まない。

## Completion Criteria

- 新しい規則と診断に、陽性と陰性のfixtureがある（03_fixtureの形式の例外を除く）
- `uv run fixtures/bitz-sdd/validate_fixtures.py`で問題が0件である
