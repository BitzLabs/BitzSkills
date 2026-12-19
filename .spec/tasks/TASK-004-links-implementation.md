---
id: TASK-004
title: linksとgraphを実装する
status: done
relations:
  addresses: [REQ-004:AC-01, REQ-004:AC-02, REQ-004:AC-03, REQ-004:AC-04, REQ-004:AC-05]
  requires: [TASK-003]
changes:
  - plugins/bitz-sdd/
  - tests/bitz-sdd/
  - .spec/requirements/REQ-004-document-links.md
  - .spec/bitz.yaml
  - .spec/extensions/bitz-sdd/TASK-004/
x-plan: PLAN-001
x-phase: P2
x-risk: Q1
---
# TASK-004 linksとgraphを実装する

## Objective

確定した規範とfixtureのとおりに、`links`、`graph`、切れたリンクの正しいパスの提示を実装し、fixtureで作れない部分の単体試験を書く。
`plugins/bitz-sdd/schemas/`に加えたスキーマを、配布物のスキーマの一覧と`tests/bitz-sdd/test_wheel.py`に加える（TASK-002の後、この TASK まで単体試験が4件落ちる）。
単体試験をREQ-004の`tests`へ登録し、`.spec/bitz.yaml`へbitz-sddの試験のコマンドを足す。

## Completion Criteria

- fixtureの全件と、bitz-sddの単体試験の全件が通る
- `bitz verify TASK-004`が通る
- 作業者と別の担当が実装を検分し、残った重大な指摘がない
