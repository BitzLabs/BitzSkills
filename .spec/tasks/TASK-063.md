---
id: "TASK-063"
title: "bitz-sdd task done の規範・スキーマ・受入れ fixture を作る"
status: "open"
relations:
  addresses:
    - REQ-030:AC-01
    - REQ-030:AC-02
    - REQ-030:AC-03
    - REQ-030:AC-04
    - REQ-030:AC-05
    - REQ-030:AC-06
    - REQ-030:AC-07
changes:
  - "plugins/bitz-sdd/spec/"
  - "plugins/bitz-sdd/schemas/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-063/"
x-plan: PLAN-021
x-phase: P2
x-risk: Q1
---

# TASK-063 bitz-sdd task done の規範・スキーマ・受入れ fixture を作る

## Objective

`REQ-030`（`AC-01`〜`AC-07`）に基づき、`plugins/bitz-sdd/spec/16_task_done.md`（および `01_共通契約.md`・`spec/README.md` の更新）と `plugins/bitz-sdd/schemas/task-done-result.schema.json` を作成し、対応する受入れ fixture を `fixtures/bitz-sdd/cases/` へ追加する。あわせて、`01_共通契約.md` §3 の版、`fixtures/bitz-sdd/validate_fixtures.py` の `TOOL_VERSION`、既存 fixture の `toolVersion`、および `fixtures/bitz-sdd/tests/test_fixture_tools.py` を `0.18.0` に更新する。

## Completion Criteria

- `plugins/bitz-sdd/spec/16_task_done.md`・`01_共通契約.md`・`spec/README.md` と `plugins/bitz-sdd/schemas/task-done-result.schema.json` に `task done` の規範・結果契約・版 `0.18.0` が明記されている
- `fixtures/bitz-sdd/cases/` に `AC-01`〜`AC-07` を網羅する受入れ fixture が追加され、`uv run fixtures/bitz-sdd/validate_fixtures.py` と `uv run fixtures/run_fixture_tests.py --target bitz-sdd` が通過する
- 独立レビューで重大な指摘が残っていない
