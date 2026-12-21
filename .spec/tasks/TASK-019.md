---
id: TASK-019
title: "doc build / --check と章立てマニフェストの規範文書と JSON Schema を書く"
status: done
changes: ["plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/"]
x-plan: PLAN-006
x-phase: P1
x-risk: Q1
---

# TASK-019 doc build / --check と章立てマニフェストの規範文書と JSON Schema を書く

## Objective

提案43 §3・§4.1・§4.3・§5・§6.4・§7・§8.2 の裁定結果にもとづき、章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）、生成管理マニフェスト（`.bitz-doc-manifest.json`）、安全共存ルール、5 ビュー＋用語集ビューと EARS-AI 6列テーブル＋`<details>` の GFM 出力規則、`bitz-sdd doc build` / `--check` のコマンド契約・結果 JSON スキーマ、および `bitz-sdd lint` でのマニフェスト検査の規範文書と JSON Schema を `plugins/bitz-sdd/spec/` と `plugins/bitz-sdd/schemas/` に作成・更新する。

## Completion Criteria

- `plugins/bitz-sdd/spec/` に `doc build` と章立てマニフェストの規範文書が追加され、`01_共通契約.md`・`README.md` と整合している
- `plugins/bitz-sdd/schemas/` に章立てマニフェスト・管理マニフェスト・`doc build` 結果の JSON Schema が追加され、`lint-result.schema.json` の診断コードと整合している
- 出力バイト列の完全決定性、先頭生成マーカーによる上書き・削除・衝突停止ルール、EARS-AI テーブルエスケープ、未分類章と診断重大度が曖昧なく定まっている
- 作業者と別の担当（`reviewer`）による独立の検分で、重大な指摘が残っていない
