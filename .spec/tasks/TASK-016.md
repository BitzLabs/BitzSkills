---
id: TASK-016
title: "用語集 spec と lint の規範文書と JSON Schema を書く"
status: open
changes: ["plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/"]
x-plan: PLAN-005
x-phase: P1
x-risk: Q1
---

# TASK-016 用語集 spec と lint の規範文書と JSON Schema を書く

## Objective

提案43 §6・§7・§8.2 の裁定結果にもとづき、`.spec/glossary/*.yaml` の構造・制約・JSON Schema、および `bitz-sdd lint` における用語集検査（7種の診断コード、除外領域、決定論的な出力順、`bitz index` との接続、単一ワークスペース時の扱い）の規範文書を `plugins/bitz-sdd/spec/` と `plugins/bitz-sdd/schemas/` に作成・更新する。

## Completion Criteria

- `plugins/bitz-sdd/spec/` に用語集 spec と `lint` の規範が記載され、目次（`README.md`）と整合している
- `plugins/bitz-sdd/schemas/` に `.spec/glossary/*.yaml` 用の JSON Schema が追加されている
- 7種の診断コード（`GLOSSARY-FILE-UNKNOWN`、`GLOSSARY-SCHEMA`、`GLOSSARY-ID-DUPLICATE`、`GLOSSARY-DEFINED-BY-MISSING`、`GLOSSARY-RELATED-MISSING`、`GLOSSARY-DEFINED-BY-SUPERSEDED`、`GLOSSARY-FORBID-TERM`）の条件・重大度・除外領域・出力順が曖昧なく定まっている
- 作業者と別の担当（`reviewer`）による独立の検分で、重大な指摘が残っていない
