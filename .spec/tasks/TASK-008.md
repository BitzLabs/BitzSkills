---
id: "TASK-008"
title: "E03の発見を直す実装をする"
status: "open"
relations: {"addresses": ["REQ-005:AC-01", "REQ-005:AC-02", "REQ-005:AC-03", "REQ-005:AC-04", "REQ-005:AC-05"], "requires": ["TASK-007"]}
changes: ["plugins/bitz-sdd/", "tests/bitz-sdd/", ".spec/requirements/REQ-005.md", ".spec/extensions/bitz-sdd/TASK-008/"]
x-plan: PLAN-002
x-phase: P2
x-risk: Q1
---

# TASK-008 E03の発見を直す実装をする

## Objective

TASK-007のfixtureを通す実装と単体試験を書き、版を0.12.0にする。単体試験をREQ-005の`tests`に登録する。

## Completion Criteria

- fixtureがすべて一致し、`PYTHONHASHSEED`を変えても一致する
- bitz-sddの単体試験が通る
- 作業者と別の担当が実装を検分し、残った重大な指摘がない
