---
id: TASK-003
title: linksとgraphのfixtureを作る
status: open
relations:
  addresses: [REQ-004:AC-01, REQ-004:AC-02, REQ-004:AC-03, REQ-004:AC-04, REQ-004:AC-05]
  requires: [TASK-002]
changes:
  - fixtures/bitz-sdd/
  - .spec/extensions/bitz-sdd/TASK-003/
x-plan: PLAN-001
x-phase: P2
x-risk: Q1
---
# TASK-003 linksとgraphのfixtureを作る

## Objective

規範だけを根拠に、`links`、`graph`、切れたリンクの正しいパスの提示の受入れのfixtureを作る。実装を読まない。

## Completion Criteria

- `uv run fixtures/bitz-sdd/validate_fixtures.py`の問題が0件である
- 規範の条件ごとに、見分けられるfixtureがある
