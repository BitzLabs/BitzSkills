---
id: TASK-020
title: "doc build / --check と章立てマニフェストの受入れ fixture を作る"
status: open
relations: {"addresses": ["REQ-010:AC-01", "REQ-010:AC-02", "REQ-010:AC-03", "REQ-010:AC-04", "REQ-010:AC-05", "REQ-010:AC-06"], "requires": ["TASK-019"]}
changes: ["fixtures/bitz-sdd/", "plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", ".spec/extensions/bitz-sdd/TASK-020/", ".spec/extensions/bitz-quality/TASK-020/"]
x-plan: PLAN-006
x-phase: P2
x-risk: Q2
---

# TASK-020 doc build / --check と章立てマニフェストの受入れ fixture を作る

## Objective

P1 で確定した規範文書と JSON Schema だけを根拠に（実装コードを読まずに `fixture-author` へ委譲し）、
`bitz-sdd doc build` / `--check` と `.spec/extensions/bitz-doc.yaml` の `lint` 検査の受入れ fixture（5 ビュー生成、EARS-AI 6列テーブル＋`<details>`、用語集 `glossary.md` とミニ辞書、手書きファイル共存・衝突停止・古い生成物削除、`--check` 一致/差分/衝突、マニフェスト不正・参照切れ・未分類、Core 失敗/複合ワークスペース拒否、決定性）を `fixtures/bitz-sdd/` に作成する。

## Completion Criteria

- `REQ-010:AC-01`〜`AC-06` と規範の全診断コード・生成ルールを網羅する受入れ fixture が `fixtures/bitz-sdd/` に追加されている
- `uv run fixtures/bitz-sdd/validate_fixtures.py` が通過する
- `quality-plan` の計画と、作業者と別の担当（`reviewer`）による `quality-review` の結果が `.spec/extensions/bitz-quality/TASK-020/` に記録されている
