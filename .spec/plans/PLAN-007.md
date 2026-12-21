---
id: PLAN-007
title: "複合ワークスペースの doc build / --check 対応（提案43 第3段）"
status: done
phases:
  - id: P1
    title: "要件と規範"
    exit:
      - tasks: done
      - spec: {id: REQ-010, status: approved}
      - spec: {id: REQ-011, status: approved}
      - check: clean
      - lint: clean
      - manual: 規範と JSON Schema を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "5f1dcff4695900acb2247833e788b03778ae96ef"
      at: "2026-12-21"
      by: "HIDE"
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
      - manual: 使い捨ての複合ワークスペースおよび入れ子複合ワークスペースの検証環境で doc build と --check を実行し、ルート・メンバー間の相対リンク、用語集の完全独立、安全共存、および入れ子構成の独立生成が動くことを確かめた
      - manual: 実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "6db6bcfd4fa84e9d053a0749469a1c77fa5bac1c"
      at: "2026-12-21"
      by: "HIDE"
      manual:
        - condition: "使い捨ての複合ワークスペースおよび入れ子複合ワークスペースの検証環境で doc build と --check を実行し、ルート・メンバー間の相対リンク、用語集の完全独立、安全共存、および入れ子構成の独立生成が動くことを確かめた"
          result: "司令塔と独立レビュー担当が実 Core 1.1.0 の使い捨て複合・入れ子複合環境で doc build / --check を実行し、相対リンク・用語集完全独立・安全共存・入れ子独立生成を確認した"
        - condition: "実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立 reviewer の Q2 品質レビュー（TASK-023 / TASK-024 ともに ready、未解決重大・軽微指摘 0 件）および全 396 単体試験・全 1,031 受入れ fixture 一致を確認した"
      notes:
        - "検査の変更（.spec/requirements/REQ-011.md、tests/bitz-sdd/test_doc_build.py、tests/bitz-sdd/test_doc_build_multi.py）: REQ-011.md の tests 登録のみ、test_doc_build.py の REQ-010:AC-05 改訂に伴う単一テスト置換、test_doc_build_multi.py の新規追加であり、意図した変更であることを確認した"
---

# PLAN-007 複合ワークスペースの doc build / --check 対応（提案43 第3段）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) の第3段として、
複合ワークスペース（`multiWorkspace` を宣言したルートと登録メンバー、および `multiWorkspace.exclude` 配下の入れ子複合ワークスペース・独立単一ワークスペース）に対応した `bitz-sdd doc build` / `bitz-sdd doc build --check` を実装する（`0.15.0`）。

Core 1.1.0 の `bitz check --all-workspaces`・`bitz index --all-workspaces`（ADR-104）および `bitz-sdd` 0.14.0 の単一ワークスペース `doc build`（PLAN-006）を前提とし、
複合ワークスペース毎の `<multiWorkspaceRoot>/<outputDir>/<workspace-id>/` 生成、横断参照リンクと逆引き・テスト対応の反映、用語集のワークスペース単位完全独立を実現する。

## 非目標

- `doc build` 以外の既存 `bitz-sdd` コマンド（`lint`、`report`、`plan`、`journal`、`record verify`、`links`、`graph`）の複合ワークスペース対応（従来どおり `EXT-MULTI-UNSUPPORTED` を維持する）
- 複合ワークスペース間の用語集の継承（初版はワークスペースごとに完全独立。提案43 §8.2 の5）
- BitzSkills 自身の既存 `docs/` の段階移行と旧資料整理（提案43 第4段）
- Core 本体の変更

## 進め方

- 着手前に、承認済み `REQ-010` の `AC-05`（複合ワークスペース拒否）を ADR-072 の手順に従い先に `outdated` へ戻して改訂・コミットしたうえで、利用者のレビュー・承認により `REQ-010` の再承認、`REQ-011` の承認、`PLAN-007` の `active` 化を行う。
- P1 で、`REQ-010`（再承認）と `REQ-011`（承認）を得て、規範文書と JSON Schema を更新し（TASK-022）、独立の検分を受ける。
- P2 で、適合 fixture（TASK-023、`fixture-author`。実装を読まない）→ 実装と単体試験（TASK-024、`implementer`）→ 独立の検分（`reviewer`）の順に進める。
- P2 の TASK（TASK-023、TASK-024）は Q2 とし、`quality-plan` と独立 `quality-review` の記録を `.spec/extensions/bitz-quality/<TASK-ID>/` に揃える。
- `TASK-024` は `TASK-023` を `requires` に持つため、TASK の順に人手レビューと利用者の判断で `done` にしてから次の TASK へ進む（提案40 発見11）。
- 検分後の軽微な規範・スキーマ修正を範囲内で行えるよう、P2 の TASK の `changes` に `plugins/bitz-sdd/spec/` と `plugins/bitz-sdd/schemas/` を含める（提案40 発見4）。
- 提案43 の進捗欄の更新は本 PLAN の TASK の `changes` に入れず、PLAN を `done` にした後の別コミットで行う（提案40 発見13）。
- 実装 TASK の `changes` に `docs/` を含めない（提案43 §8.2 の4）。
- REQ の承認・再承認、PLAN の `active` / `done`、TASK の `done`、段階の通過（`plan pass`）は利用者が判断する。verify と通過の記録を含むため、PR はマージコミットで統合する。
