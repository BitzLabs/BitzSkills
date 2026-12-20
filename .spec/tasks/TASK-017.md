---
id: TASK-017
title: "用語集 spec と lint の受入れ fixture を作る"
status: done
relations: {"addresses": ["REQ-009:AC-01", "REQ-009:AC-02", "REQ-009:AC-03", "REQ-009:AC-04", "REQ-009:AC-05", "REQ-009:AC-06"], "requires": ["TASK-016"]}
changes: ["fixtures/bitz-sdd/", "plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", ".spec/extensions/bitz-sdd/TASK-017/", ".spec/extensions/bitz-quality/TASK-017/"]
x-plan: PLAN-005
x-phase: P2
x-risk: Q2
---

# TASK-017 用語集 spec と lint の受入れ fixture を作る

## Objective

P1 で確定した規範文書と JSON Schema だけを根拠に（実装コードを読まずに `fixture-author` へ委譲し）、
用語集 spec と `bitz-sdd lint` の受入れ fixture（正常系、スキーマ違反、1 MiB 超過、ID/日本語名重複、`definedBy` 欠落・置換済み・`rejected`、`related` 欠落、未知ファイル、禁止語検出と除外領域、`.spec/glossary/` 不在、非変更・決定性）を `fixtures/bitz-sdd/` に作成する。

## Completion Criteria

- `REQ-009:AC-01`〜`AC-06` と規範の 7 診断コード・除外領域を網羅する受入れ fixture が `fixtures/bitz-sdd/` に追加されている
- `uv run fixtures/bitz-sdd/validate_fixtures.py` が通過する
- `quality-plan` の計画と、作業者と別の担当（`reviewer`）による `quality-review` の結果が `.spec/extensions/bitz-quality/TASK-017/` に記録されている
