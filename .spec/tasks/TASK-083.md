---
id: "TASK-083"
title: "番号の空きと重なりを確かめる時点を AGENTS.md に書く"
status: "open"
relations:
  addresses: [REQ-034:AC-01, REQ-034:AC-04]
  requires:
    - TASK-082
changes:
  - "AGENTS.md"
  - "agents/verification.md"
  - "agents/document-ids.md"
  - "docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md"
  - "docs/04.提案資料/README.md"
  - ".spec/extensions/bitz-sdd/TASK-083/"
x-plan: PLAN-028
x-phase: P2
x-risk: Q1
---

# TASK-083 番号の空きと重なりを確かめる時点を AGENTS.md に書く

## Objective

`ids next` と `ids check` を使う時点、先に `git fetch` すること、重なったときにどちらを直すか、見えないもの（push していない別の環境の作業）を、短く書く。

## Completion Criteria

- 使う時点と、重なったときの直し方が1つに決まる。示された番号の使い方（`bitz new` と `plan new` は番号を受け取らないので、作った後に、ファイルの名前、`id`、H1 をその番号に直すか、手で書く）も書かれている。コマンドは `agents/verification.md` の表に、手順は `agents/document-ids.md` に置く。
- 導入済みの `bitz-sdd` に `ids` がない間の実行の仕方（`uv run --project plugins/bitz-sdd`）が書かれている。
- 提案50 の W7 の進捗を反映している。
- 作業者と別の担当が検分し、`critical` と `major` の指摘が残っていない。
