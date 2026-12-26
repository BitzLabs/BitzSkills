---
id: PLAN-023
title: "bitz-sdd lint の TASK-SIZE でフロントマターを除いた本文だけを数える（提案50 W9）"
status: active
relations:
  related:
    - REQ-032
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-032, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で REQ-032・PLAN-023・TASK-067・TASK-068 に重大な指摘が残っていないことを確かめた"
  - id: P2
    title: "規範・fixture・実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "このリポジトリで bitz-sdd lint を実行し、TASK-055.md の TASK-SIZE 警告が 0 件になり、既存の他警告に意図しない変化がないことを確かめた"
---

# PLAN-023 bitz-sdd lint の TASK-SIZE でフロントマターを除いた本文だけを数える（提案50 W9）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W9 を実装する（`REQ-032`）。
`bitz-sdd lint`（`0.20.0`）の `TASK-SIZE` 判定で、フロントマター（`relations.addresses` の句の一覧など）を除外し、本文の字数・行数だけを数えるように改める。

## 非目標

- `NOTE-SIZE` および `ADR-SIZE` の数え方の変更（引き続きフロントマターを含むファイル全体で数える）
- `TASK-SIZE` の既定目安（3,000 字か 80 行）および `sizeGuidelines.task` 設定形式の変更
- `lint-result.schema.json` の出力形式変更
- `.agents/skills/` の複製更新（提案48 §7 により別 TASK とする）

## 進め方

- **ADR**: 起こさない。ADR-091 の範囲の中で、`02_note.md` §10.3 の `TASK-SIZE` の計測対象を本文のみに改める。
- **P1**: `REQ-032`・`PLAN-023`・`TASK-067`・`TASK-068` を独立に検分し、利用者が承認する。承認と同じ作業で `REQ-032` を `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章へ加え、`PLAN-023` を `active` にし、`bitz-sdd doc build` で生成し直す。
- **P2**: 規範は司令塔、受入れ fixture は `fixture-author`（`TASK-067`）、実装と単体・結合試験は `implementer`（`TASK-068`）が受け持つ。2 つの TASK は 1 つの PR で統合する（fixture は実装まで通らないため）。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
