---
id: PLAN-005
title: "用語集 spec（.spec/glossary/*.yaml）と bitz-sdd lint 統合（提案43 第1段）"
status: active
phases:
  - id: P1
    title: "要件と規範"
    exit:
      - tasks: done
      - spec: {id: REQ-009, status: approved}
      - check: clean
      - lint: clean
      - manual: 規範と JSON Schema を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "ed4251955a65e6c87698b76a8cb2cab176759723"
      at: "2026-12-20"
      by: "hide"
      manual:
        - condition: "規範と JSON Schema を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立の検分を2回受け、2回目は PASS。重大な指摘は残っていない"
  - id: P2
    title: "fixture と実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: docs/用語集.md の一部を YAML 化した検証で、bitz-sdd lint の用語集検査と禁止語検出が動くことを確かめた
      - manual: 実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "8575d5fa12d39e3e0663f1bd0ecd93971e9a6ae7"
      at: "2026-12-21"
      by: "hide"
      manual:
        - condition: "docs/用語集.md の一部を YAML 化した検証で、bitz-sdd lint の用語集検査と禁止語検出が動くことを確かめた"
          result: "docs/用語集.md の TERM-WS-003 を YAML 化した検証で、定義元英語初出括弧の除外と禁止語検出（GLOSSARY-FORBID-TERM）が動くことを確かめた"
        - condition: "実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "TASK-017 と TASK-018 を作業者と別の担当が独立検分し、いずれも ready で重大な指摘は残っていない。全 947 件の受入れ fixture が一致した（test_wheel の uv build 3件は PR の CI で確認する）"
      notes:
        - "検査の変更（.spec/requirements/REQ-009.md、tests/bitz-sdd/test_glossary.py）: REQ-009.md への新規試験登録と tests/bitz-sdd/test_glossary.py の新規作成であり、意図した変更である"
---

# PLAN-005 用語集 spec（.spec/glossary/*.yaml）と bitz-sdd lint 統合（提案43 第1段）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) の第1段として、
`.spec/glossary/*.yaml` の用語集 spec の規範・JSON Schema を定め、`bitz-sdd lint` で用語集の静的検査と禁止語検出ができるようにする。

Core 1.1.0 の `.spec/glossary/` 予約（ADR-103）と文書索引 `bitz index`（ADR-104）を前提とし、
単一ワークスペースでの用語集検査を先に完成させる。

## 非目標

- `bitz-sdd doc build` / `--check`（提案43 第2段）
- 複合ワークスペース対応（提案43 第3段）
- 既存 `docs/` の段階移行（提案43 第4段）
- Core 本体の変更

## 進め方

- P1 で、要件（REQ-009）の承認を得て、規範文書と JSON Schema を書き、独立の検分を受ける。
- P2 で、適合 fixture（`fixture-author`。実装を読まない）→ 実装と単体試験（`implementer`）→ 独立の検分（`reviewer`）の順に進める。
- P2 の TASK（TASK-017、TASK-018）は Q2 とし、`quality-plan` と独立 `quality-review` の記録を `.spec/extensions/bitz-quality/<TASK-ID>/` に揃える。
- `TASK-018` は `TASK-017` を `requires` に持つため、TASK の順に人手レビューと利用者の判断で `done` にしてから次の TASK の `record verify` を採る（提案40 発見11）。
- 検分後の軽微な規範・スキーマ修正を範囲内で行えるよう、P2 の TASK の `changes` に `plugins/bitz-sdd/spec/` と `plugins/bitz-sdd/schemas/` を含める（提案40 発見4）。
- 提案43 の進捗欄の更新は本 PLAN の TASK の `changes` に入れず、経過は JOURNAL または本 PLAN の本文に書き、PLAN を `done` にした後の別コミットで行う（提案40 発見13）。
- REQ の承認、PLAN の `active` / `done`、TASK の `done`、段階の通過（`plan pass`）は利用者が判断する。verify と通過の記録を含むため、PR はマージコミットで統合する。
