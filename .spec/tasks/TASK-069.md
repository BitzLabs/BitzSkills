---
id: "TASK-069"
title: "JOURNAL 訂正の理由分離の規範・スキーマ改訂と受入れ fixture を作成する"
status: "done"
relations:
  addresses:
    - REQ-033:AC-01
    - REQ-033:AC-02
    - REQ-033:AC-03
    - REQ-033:AC-04
    - REQ-033:AC-05
changes:
  - "plugins/bitz-sdd/spec/"
  - "plugins/bitz-sdd/schemas/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-069/"
x-plan: PLAN-024
x-phase: P2
x-risk: Q1
---

# TASK-069 JOURNAL 訂正の理由分離の規範・スキーマ改訂と受入れ fixture を作成する

## Objective

`REQ-033` に基づき、規範文書（`04_journal.md` §4、`09_write_commands.md` §4.2、`01_共通契約.md`、`spec/README.md`）およびスキーマ（`journal-entry.schema.json`）を `0.21.0` 向けに改訂し、受入れ fixture を追加・整合する。

- 規範とスキーマの文言は司令塔が書き、受入れ fixture の追加と `0.21.0` `toolVersion` 整合は `fixture-author` へ委譲する（実装コードを読ませない）。

## Completion Criteria

- `04_journal.md` §4・`09_write_commands.md` §4.2・`journal-entry.schema.json`（`stopReasonItem`・`correctionReasonItem`・`itemLinePattern`・`properties`）に `訂正の理由` の規則と定数が矛盾なく定義されている
- `fixtures/bitz-sdd/cases/` に `REQ-033:AC-01`〜`AC-05` の陽性・陰性ケース（`--status 訂正 --reason` で `訂正の理由` 出力、非 `訂正` で `止まった理由` 出力、`lint` での `訂正の理由` 許容・後方互換 `止まった理由` 許容、`停止` で `訂正の理由` のみ時の `JOURNAL-ENTRY` 違反）が追加され、`fixtures/bitz-sdd/validate_fixtures.py` の `TOOL_VERSION` を `0.21.0` に更新したうえで、`uv run fixtures/bitz-sdd/validate_fixtures.py`（問題 0 件）と `uv run fixtures/run_fixture_tests.py --target bitz-sdd` が通過する
- 独立レビューで規範・スキーマ・fixture に重大な指摘がないことを確認している
