---
id: "TASK-142"
title: "bitz-sdd journal に完了済み追記状態「再確認」を追加し 0.23.0 へ版上げする"
status: "done"
relations:
  addresses:
    - REQ-043:AC-01
    - REQ-043:AC-02
    - REQ-043:AC-03
    - REQ-043:AC-04
    - REQ-043:AC-05
  requires:
    - TASK-140
    - TASK-141
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-043.md"
  - ".spec/extensions/bitz-sdd/TASK-142/"
  - ".spec/extensions/bitz-quality/TASK-142/"
x-plan: PLAN-033
x-phase: P2
x-risk: Q2
---

# TASK-142 bitz-sdd journal に完了済み追記状態「再確認」を追加し 0.23.0 へ版上げする

## Objective

`REQ-043` に沿って、JOURNAL の状態に `再確認` を追加し、完了済み TASK への追記許可・`lint` の `JOURNAL-CLOSED` 判定・`plan status` の表示・スキーマ正本・受入れ fixture を整備し、`bitz-sdd 0.23.0` へ版上げする。

構造メモ:

- 責務: `journal-entry.schema.json` に `再確認` と `$defs/rules/const/closedAllowedStatuses`（`["訂正", "再確認"]`）を定義する。外殻の `bitz_sdd.schemas` がこの定数を読み込み、純粋核（新設の `bitz_sdd.journal_status` または `bitz_sdd.journal_reason` の拡張）が完了済み追記許可判定・`open` TASK 表示変換・理由項目名分離を行う。外殻の `bitz_sdd.journal_rules`・`bitz_sdd.plan_status`・`bitz_sdd.journal_add`・`bitz_sdd.cli` が純粋核を呼び出して検査・表示・書込み許可判定・ヘルプ文言を更新する。
- 境界: 判定・変換の純粋ロジックは I/O を持たない純粋核に留め（新設時は `tests/tools/arch-config.json` の `pureCore` へ登録）、スキーマ読込・ファイル走査・書込みは外殻（`schemas.py`・`journal_rules.py`・`plan_status.py`・`journal_add.py`・`cli.py`）に置く。
- 試験の層: 完了済み追記許可判定・`open` TASK 表示（`再確認` → `未着手`）・`再確認` 時の理由項目名（`止まった理由` 維持）は `unit` 層（`tests/unit/bitz-sdd/`、`UnitRunner`）で検証する。実ワークスペースでの `journal add --status 再確認`・`--did` 必須拒否・`lint`・`plan status`・スキーマ定数・`0.23.0` 版整合は `integration` 層（`tests/bitz-sdd/`）および受入れ fixture（`fixtures/bitz-sdd/cases/JOURNAL-*`）で検証する。

## Completion Criteria

- 仕様（`01_共通契約.md` §3・§7、`04_journal.md`、`08_plan_status.md`、`09_write_commands.md`）・スキーマ・実装・単体/結合試験・`fixtures/bitz-sdd/plan_reference.py`・新規 fixture および `0.23.0` 版更新が完了し、既存 944 件の fixture を書き換えずに `run_fixtures.py --jobs 6` が全件通過する
- `REQ-043.md` の `tests` に試験を登録し、`bitz-sdd record verify TASK-142` が `passed` で記録されている
- `TASK-141` と同一 PR に束ねた最終の証拠レビューを含め、品質計画・不変所見ファイル（`round-<回>.md`）・独立品質レビュー（`review.json`）が #638・#639 新運用に沿って記録され、`critical`・`major` が残っていない
