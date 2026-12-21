---
id: PLAN-006
title: "単一ワークスペースの doc build / --check と章立てマニフェスト（提案43 第2段）"
status: done
phases:
  - id: P1
    title: "要件と規範"
    exit:
      - tasks: done
      - spec: {id: REQ-010, status: approved}
      - check: clean
      - lint: clean
      - manual: 規範と JSON Schema を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "d9c180cab1578035af818c72580449f1c365fcaa"
      at: "2026-12-21"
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
      - manual: リポジトリ自身の .spec/ から使い捨ての出力先または検証環境で doc build と --check を実行し、既存ファイルと安全共存して生成・鮮度検査が動くことを確かめた
      - manual: 実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "e62a45a9e96fdbe78a4bbcb9c9033a710e436224"
      at: "2026-12-21"
      by: "hide"
      manual:
        - condition: "リポジトリ自身の .spec/ から使い捨ての出力先または検証環境で doc build と --check を実行し、既存ファイルと安全共存して生成・鮮度検査が動くことを確かめた"
          result: "本リポジトリの .spec/ を複製した使い捨て環境で doc build と --check を実行し、手書きファイル共存・完全一致・衝突保護を確認した"
        - condition: "実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立 reviewer の Q2 品質レビュー（TASK-020 / TASK-021 ともに ready、未解決重大指摘 0 件）を確認した"
      notes:
        - "検査の変更（.spec/requirements/REQ-010.md、tests/bitz-sdd/test_doc_build.py）: REQ-010.md の tests 登録のみの変更と test_doc_build.py の新規追加差分を確認した"
---

# PLAN-006 単一ワークスペースの doc build / --check と章立てマニフェスト（提案43 第2段）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) の第2段として、
章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）、生成管理マニフェスト（`docs/.bitz-doc-manifest.json`）、
5つの生成ビュー（`book/`、`specs/`、`traceability.md`、`roadmap.md`、`review-dashboard.md`、`archive/`、および用語集がある場合の `glossary.md` と各ページ末尾のミニ辞書）と GFM 変換を定め、
単一ワークスペース向けの `bitz-sdd doc build` / `bitz-sdd doc build --check` と `bitz-sdd lint` でのマニフェスト検査を実装する（`0.14.0`）。

Core 1.1.0 の `bitz index`（ADR-104）、`bitz-sdd` 0.11.0 の関係グラフ基盤（E04）、および `0.13.0` の用語集 spec（PLAN-005）を前提とする。

## 非目標

- 複合ワークスペース対応（`<multiWorkspaceRoot>/docs/<workspace-id>/` と横断リンク解決。提案43 第3段）
- BitzSkills 自身の既存 `docs/` の段階移行と旧資料整理（提案43 第4段）
- Core 本体の変更

## 進め方

- P1 で、要件（REQ-010）の承認を得て、規範文書と JSON Schema を書き、独立の検分を受ける。
- P2 で、適合 fixture（`fixture-author`。実装を読まない）→ 実装と単体試験（`implementer`）→ 独立の検分（`reviewer`）の順に進める。
- P2 の TASK（TASK-020、TASK-021）は Q2 とし、`quality-plan` と独立 `quality-review` の記録を `.spec/extensions/bitz-quality/<TASK-ID>/` に揃える。
- `TASK-021` は `TASK-020` を `requires` に持つため、TASK の順に人手レビューと利用者の判断で `done` にしてから次の TASK へ進む（提案40 発見11）。
- 検分後の軽微な規範・スキーマ修正を範囲内で行えるよう、P2 の TASK の `changes` に `plugins/bitz-sdd/spec/` と `plugins/bitz-sdd/schemas/` を含める（提案40 発見4）。
- 提案43 の進捗欄の更新は本 PLAN の TASK の `changes` に入れず、PLAN を `done` にした後の別コミットで行う（提案40 発見13）。
- 実装 TASK の `changes` に `docs/` を含めない（提案43 §8.2 の4）。
- REQ の承認、PLAN の `active` / `done`、TASK の `done`、段階の通過（`plan pass`）は利用者が判断する。verify と通過の記録を含むため、PR はマージコミットで統合する。
