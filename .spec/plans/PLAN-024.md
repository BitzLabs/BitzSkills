---
id: PLAN-024
title: "bitz-sdd journal の訂正記録で理由の項目名を訂正の理由として分離する（提案50 W8）"
status: done
relations:
  related:
    - REQ-033
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-033, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で REQ-033・PLAN-024・TASK-069・TASK-070 に重大な指摘が残っていないことを確かめた"
    passed:
      commit: "5cc6462e6ccae18db2c161c4ece49ee9b82cffc9"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-033・PLAN-024・TASK-069・TASK-070 に重大な指摘が残っていないことを確かめた"
          result: "独立レビュー回1で PASS（critical 0・major 0・minor 3）を確認し、minor 3 件もすべて反映して bitz check・bitz-sdd lint 診断 0 件を確認した（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の sdd-extension 章に REQ-033 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "規範・スキーマ・fixture・実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "隔離ワークスペースで bitz-sdd journal add --status 訂正 --reason ... を実行し、訂正の理由が書き出されて bitz-sdd lint が通過することを確かめた"
    passed:
      commit: "584e0edf7fb46904f0790f878a2eb7088bca9b4d"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "隔離ワークスペースで bitz-sdd journal add --status 訂正 --reason ... を実行し、訂正の理由が書き出されて bitz-sdd lint が通過することを確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/requirements/REQ-033.md、tests/bitz-sdd/test_journal_reason.py、tests/unit/bitz-sdd/test_journal_reason.py）: 確認した。問題ない"
---

# PLAN-024 bitz-sdd journal の訂正記録で理由の項目名を訂正の理由として分離する（提案50 W8）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W8 を実装する（`REQ-033`）。
`bitz-sdd`（`0.21.0`）の JOURNAL 項目に `訂正の理由` を追加し、`journal add` で `--status 訂正` と `--reason` を指定したときの出力項目名を `止まった理由` から `訂正の理由` へ分離する（案 1: 2026-12-26 利用者決定）。

## 非目標

- 新しい CLI オプション（`--correction-reason` 等）の追加（既存 `--reason` を状態に応じて使い分ける）
- 既存の JOURNAL ファイルの書き換え（後方互換により既存の `止まった理由` 付き訂正記録もそのまま許容する）
- `訂正` 記録で `訂正の理由` を必須化すること（任意項目とする）
- `.agents/skills/` の複製更新（提案48 §7 により別 TASK とする）

## 決めたこと（2026-12-26、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | CLI オプションと項目名 | 案 1: `04_journal.md` と `journal-entry.schema.json` に新項目 `訂正の理由` を追加し、`journal add` は既存 `--reason` を `--status 訂正` 時のみ `訂正の理由` として書き出す | オプション数を増やさず直感的に使え、既存の訂正記録とも 100% 後方互換を保てる |

## 進め方

- **ADR**: 起こさない。ADR-091 の範囲の中で、`04_journal.md`・`09_write_commands.md` とスキーマの JOURNAL 項目を拡張する。
- **P1**: `REQ-033`・`PLAN-024`・`TASK-069`・`TASK-070` を独立に検分し、利用者が承認する。承認と同じ作業で `REQ-033` を `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章へ加え、`PLAN-024` を `active` にし、`bitz-sdd doc build` で生成し直す。
- **P2**: 規範とスキーマは司令塔、受入れ fixture は `fixture-author`（`TASK-069`）、実装と単体・結合試験は `implementer`（`TASK-070`）が受け持つ。2 つの TASK は 1 つの PR で統合する（fixture は実装まで通らないため）。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
