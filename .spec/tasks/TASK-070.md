---
id: "TASK-070"
title: "JOURNAL 訂正の理由分離を bitz-sdd（0.21.0）に実装し試験・検証を完了する"
status: "open"
relations:
  addresses:
    - REQ-033:AC-01
    - REQ-033:AC-02
    - REQ-033:AC-03
    - REQ-033:AC-04
    - REQ-033:AC-05
  requires:
    - TASK-069
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-033.md"
  - ".spec/extensions/bitz-sdd/TASK-070/"
  - ".spec/extensions/bitz-quality/TASK-070/"
x-plan: PLAN-024
x-phase: P2
x-risk: Q2
---

# TASK-070 JOURNAL 訂正の理由分離を bitz-sdd（0.21.0）に実装し試験・検証を完了する

## Objective

`TASK-069` で確定した規範・スキーマ・受入れ fixture に沿って、`bitz-sdd`（`0.21.0`）に `訂正の理由` の分離を実装し、単体試験・結合試験・全受入れ fixture・構造検査・分岐カバレッジ検査および独立品質レビューを完了する。

構造メモ:

- 責務: 新設の純粋核モジュール `bitz_sdd.journal_reason` は、オプション定義列・状態値（前後の空白除去済み）・訂正状態名・通常理由項目名（`stopReasonItem`）・訂正理由項目名（`correctionReasonItem`）を受け取り、`journal add` が出力するオプションと項目名の対応列（表の順）を解決する責務を持つ。外殻の `bitz_sdd.schemas` は `journal-entry.schema.json` の `$defs/rules` から定数を読み込み、`bitz_sdd.write_values` は `journal_reason` を使って項目辞書を組み立て、`bitz_sdd.cli` のヘルプ文言を更新する。
- 境界: `bitz_sdd.journal_reason` は標準ライブラリ（I/O を除く）のみに依存する純粋核とし、`tests/tools/arch-config.json` の `pureCore` へ登録する。スキーマ読み込み・ファイル書込み・CLI 引数解析は外殻（`schemas.py`・`write_values.py`・`journal_add.py`・`cli.py`）に置く。
- 試験の層: `REQ-033:AC-01`・`AC-02` の状態に応じた項目名解決と順序保持（`訂正`・`停止`・`進行中`・`完了待ち`・未指定・未知状態）は `unit` 層（`tests/unit/bitz-sdd/test_journal_reason.py`、`UnitRunner`）で検証する。`REQ-033:AC-01`〜`AC-05` の実ワークスペースでの `journal add`・`lint`・スキーマ定数整合・複数行／コードブロック継続・後方互換・`停止` 時の `JOURNAL-ENTRY`・決定性は `integration` 層（`tests/bitz-sdd/test_journal_reason.py`、`test_schema_constants.py`）および受入れ fixture で検証する。

## Completion Criteria

- `bitz_sdd.journal_reason`・`schemas.py`・`write_values.py`・`cli.py` の実装および `0.21.0` への版更新が完了し、`fixtures/bitz-sdd/run_fixtures.py --jobs 6` が全件一致する
- `tests/unit/bitz-sdd/test_journal_reason.py` と `tests/bitz-sdd/test_journal_reason.py` を作成して `REQ-033.md` の `tests` に登録し、`bitz-sdd record verify` が `passed` で記録されている
- `ArchCheck` 違反 0 件・`BranchCoverageCheck` 確認・`bitz-sdd` 単体／unit 試験・fixture 監査＆実行がすべて通過している
- 品質計画（`plan.json`）・証拠・独立品質レビュー（`review.json`）が記録され、重大な指摘が残っていない
