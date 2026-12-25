---
id: "TASK-065"
title: "品質証拠の再確認記録（revalidated）の規範・スキーマ・受入れ fixture を作る"
status: "open"
relations:
  addresses:
    - REQ-031:AC-01
    - REQ-031:AC-02
    - REQ-031:AC-03
    - REQ-031:AC-04
    - REQ-031:AC-07
changes:
  - "plugins/bitz-sdd/spec/"
  - "plugins/bitz-quality/schemas/quality-review.schema.json"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-065/"
x-plan: PLAN-022
x-phase: P2
x-risk: Q1
---

# TASK-065 品質証拠の再確認記録（revalidated）の規範・スキーマ・受入れ fixture を作る

## Objective

`REQ-031`（`AC-01`〜`AC-04`・`AC-07`）に基づき、`plugins/bitz-quality/schemas/quality-review.schema.json` の `collectedEvidence[]` に任意の `revalidated` オブジェクトを追加し、`plugins/bitz-sdd/spec/08_plan_status.md` §3.2、`10_plan_pass.md` §3.3（履歴起点コミット収集での元 `subjectCommit` 保持）、`01_共通契約.md`、および `spec/README.md` に再確認記録の安全条件と古さ判定規則を追記する。あわせて、`fixtures/bitz-sdd/plan_reference.py`・`validate_fixtures.py`・`tests/test_fixture_tools.py` を `0.19.0` と `revalidated` 評価へ対応させ、新規受入れ fixture を `fixtures/bitz-sdd/cases/` へ追加し、既存 fixture の `toolVersion` を `0.19.0` に更新する。

## Completion Criteria

- `plugins/bitz-quality/schemas/quality-review.schema.json` と `plugins/bitz-sdd/spec/08_plan_status.md`・`10_plan_pass.md`・`01_共通契約.md`・`spec/README.md` に `revalidated` の契約と版 `0.19.0` が明記されている
- `fixtures/bitz-sdd/cases/` に `AC-01`〜`AC-04`・`AC-07` を網羅する受入れ fixture が追加され、`uv run fixtures/bitz-sdd/validate_fixtures.py` と `uv run fixtures/run_fixture_tests.py --target bitz-sdd` が通過する
- 独立レビューで重大な指摘が残っていない
