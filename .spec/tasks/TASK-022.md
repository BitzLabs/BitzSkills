---
id: TASK-022
title: "複合ワークスペースの doc build / --check の規範文書と JSON Schema を更新する"
status: open
changes: ["plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/"]
x-plan: PLAN-007
x-phase: P1
x-risk: Q1
---

# TASK-022 複合ワークスペースの doc build / --check の規範文書と JSON Schema を更新する

## Objective

提案43 §1.1・§2.4・§4.2・§5・§7・§8.1・§8.2・§10 および REQ-010（改訂後）・REQ-011 にもとづき、複合ワークスペースでの `bitz-sdd doc build` / `bitz-sdd doc build --check` の規範（ワークスペース解決と入れ子複合ワークスペース・除外範囲の扱い、Core の `doctor`・`check --all-workspaces`・`index --all-workspaces` 呼び出し、`<multiWorkspaceRoot>/<outputDir>/<workspace-id>/` 出力配置と全体表紙 `README.md`、横断リンク・逆引き・テスト対応の解決、同名ローカル ID の分離、用語集のワークスペース単位完全独立、ルート・メンバー各章立てマニフェストの扱い、安全共存と管理マニフェスト、結果 JSON・診断パスの規約、他コマンドの `EXT-MULTI-UNSUPPORTED` 維持）を `plugins/bitz-sdd/spec/`（`01_共通契約.md`、`13_doc_build.md`、`README.md` 等）と `plugins/bitz-sdd/schemas/` に反映する。

## Completion Criteria

- `plugins/bitz-sdd/spec/13_doc_build.md` に複合ワークスペースの `doc build` / `--check` の規範が曖昧なく追記され、`01_共通契約.md`・`README.md` と整合している
- `plugins/bitz-sdd/schemas/`（`doc-config.schema.json`、`doc-manifest.schema.json`、`doc-build-result.schema.json`、`lint-result.schema.json` 等）が複合ワークスペースの契約と整合している
- 出力バイト列の完全決定性（実行位置・時刻・`PYTHONHASHSEED` 非依存）、横断リンクと逆引き・テスト対応、用語集完全独立、入れ子複合ワークスペースと除外範囲、衝突時・異常時の原子的停止が曖昧なく定まっている
- 作業者と別の担当（`reviewer`）による独立の検分で、重大な指摘が残っていない
