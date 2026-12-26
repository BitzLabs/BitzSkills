---
id: PLAN-023
title: "bitz-sdd lint の TASK-SIZE でフロントマターを除いた本文だけを数える（提案50 W9）"
status: done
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
    passed:
      commit: "ee7a647e54412c68b45722887ab3761023f04cb0"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-032・PLAN-023・TASK-067・TASK-068 に重大な指摘が残っていないことを確かめた"
          result: "独立レビュー回1で PASS（critical 0・major 0・minor 3）を確認し、minor 3 件もすべて反映して bitz check・bitz-sdd lint 診断 0 件を確認した（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の sdd-extension 章に REQ-032 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "規範・fixture・実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "このリポジトリで bitz-sdd lint を実行し、TASK-055.md の TASK-SIZE 警告が 0 件になり、既存の他警告に意図しない変化がないことを確かめた"
    passed:
      commit: "277fb3a48080080ac085b2b41173f5576f7e54d4"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "このリポジトリで bitz-sdd lint を実行し、TASK-055.md の TASK-SIZE 警告が 0 件になり、既存の他警告に意図しない変化がないことを確かめた"
          result: "このリポジトリで bitz-sdd 0.20.0 lint を実行し、TASK-055.md の TASK-SIZE 警告が 1 件から 0 件へ解消し、総数が 69 件から 68 件（ADR-SIZE 12 件・GLOSSARY-FORBID-TERM 56 件）へ変化して他警告に意図しない変化がないことを live-check.md および独立品質レビューで確かめた（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/requirements/REQ-032.md、tests/bitz-sdd/test_task_size.py、tests/unit/bitz-sdd/test_task_size.py）: REQ-032 の AC-01〜AC-06 に新規試験 test_task_size.py（unit と integration）を追加・登録しただけで、既存の検査は弱めていない"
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
