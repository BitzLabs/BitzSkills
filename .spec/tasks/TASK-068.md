---
id: "TASK-068"
title: "TASK-SIZE の本文カウントを bitz-sdd（0.20.0）に実装し試験・検証を完了する"
status: "open"
relations:
  addresses:
    - REQ-032:AC-01
    - REQ-032:AC-02
    - REQ-032:AC-03
    - REQ-032:AC-04
    - REQ-032:AC-05
    - REQ-032:AC-06
  requires:
    - TASK-067
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-032.md"
  - ".spec/extensions/bitz-sdd/TASK-068/"
  - ".spec/extensions/bitz-quality/TASK-068/"
x-plan: PLAN-023
x-phase: P2
x-risk: Q2
---

# TASK-068 TASK-SIZE の本文カウントを bitz-sdd（0.20.0）に実装し試験・検証を完了する

## Objective

`TASK-067` で確定した規範と受入れ fixture に沿って、`bitz-sdd`（`0.20.0`）に `TASK-SIZE` の本文カウントを実装し、単体試験・結合試験・全受入れ fixture・構造検査・分岐カバレッジ検査および独立品質レビューを完了する。

構造メモ:

- 責務: 新設の純粋核モジュール `bitz_sdd.task_size` は、フロントマター付き文字列に対し先頭の BOM を 1 つ除き改行を LF に正規化したうえで本文を切り出し、字数と行数を計算する責務を持つ。`bitz_sdd.lint`（`Rules.core_sizes`）は `TASK-SIZE` に対して `task_size` を呼び出し、`NOTE-SIZE` と `ADR-SIZE` は従来の全体計算を維持する。
- 境界: `bitz_sdd.task_size` は標準ライブラリ（I/O を除く）のみに依存する純粋核とし、`tests/tools/arch-config.json` の `pureCore` へ登録する。ファイル読み込み・基準版スナップショット取得・診断収集は外殻の `bitz_sdd.lint` 側に置く。
- 試験の層: `REQ-032:AC-01`〜`AC-03` の本文抽出・境界値（空本文・末尾 LF 有無・CRLF・BOM・フロントマター内の `--- ` やインデント付き `  ---`・本文中の水平線 `---`・ちょうど目安／目安＋1・長大フロントマター）は `unit` 層（`tests/unit/bitz-sdd/test_task_size.py`、`UnitRunner`）で検証する。`REQ-032:AC-01`〜`AC-06` の実ワークスペースでの `lint` / `lint --only-new-warnings`・`NOTE-SIZE`/`ADR-SIZE` 不変・`sizeGuidelines.task` 上書き・非変更・決定性は `integration` 層（`tests/bitz-sdd/test_task_size.py`）および受入れ fixture（`fixtures/bitz-sdd/cases/TASK-SIZE-*`）で検証する。

## Completion Criteria

- `bitz_sdd.task_size` と `bitz_sdd.lint` の実装および `0.20.0` への版更新が完了し、`fixtures/bitz-sdd/run_fixtures.py --jobs 6` が全件一致する
- `tests/unit/bitz-sdd/test_task_size.py` と `tests/bitz-sdd/test_task_size.py` を作成して `REQ-032.md` の `tests` に登録し、`bitz-sdd record verify` が `passed` で記録されている
- `ArchCheck` 違反 0 件・`BranchCoverageCheck` 確認・`bitz-sdd` 単体／unit 試験・fixture 監査＆実行がすべて通過している
- 品質計画（`plan.json`）・証拠・独立品質レビュー（`review.json`）が記録され、重大な指摘が残っていない
