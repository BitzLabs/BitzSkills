---
id: "TASK-061"
title: "bitz-sdd lint --only-new-warnings の規範と受入れ fixture を作る"
status: "open"
relations:
  addresses:
    - REQ-029:AC-01
    - REQ-029:AC-02
    - REQ-029:AC-03
    - REQ-029:AC-04
    - REQ-029:AC-05
    - REQ-029:AC-06
changes:
  - "plugins/bitz-sdd/spec/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-061/"
  - ".spec/extensions/bitz-quality/TASK-061/"
x-plan: PLAN-020
x-phase: P2
x-risk: Q1
---

# TASK-061 bitz-sdd lint --only-new-warnings の規範と受入れ fixture を作る

## Objective

`REQ-029`（`AC-01`〜`AC-06`）に基づき、`plugins/bitz-sdd/spec/` に `--only-new-warnings` の詳細な規範（既存在警告の算出対象、2 段階相殺規則、基準版固有警告の保持、基準版読取り不能時の安全側挙動、CLI ヘルプ）を追記し、対応する受入れ fixture を `fixtures/bitz-sdd/cases/` へ作成する。

## Completion Criteria

- `plugins/bitz-sdd/spec/01_共通契約.md`（および関連規範）に `--only-new-warnings` の規範が明記されている
- `fixtures/bitz-sdd/cases/` に `AC-01`〜`AC-06` を網羅する受入れ fixture が追加され、`uv run fixtures/bitz-sdd/validate_fixtures.py` が通過する
- 独立レビューで重大な指摘が残っていない
