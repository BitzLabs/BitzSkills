---
id: "TASK-057"
title: "scope の規範、結果のスキーマ、受入れの fixture を作る"
status: "done"
relations:
  addresses:
    - REQ-027:AC-01
    - REQ-027:AC-02
    - REQ-027:AC-03
    - REQ-027:AC-04
    - REQ-027:AC-05
    - REQ-027:AC-06
    - REQ-027:AC-07
    - REQ-027:AC-08
changes:
  - "plugins/bitz-sdd/spec/"
  - "plugins/bitz-sdd/schemas/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-057/"
  - ".spec/extensions/bitz-quality/TASK-057/"
x-plan: PLAN-018
x-phase: P2
x-risk: Q2
---

# TASK-057 scope の規範、結果のスキーマ、受入れの fixture を作る

## Objective

1. 規範 `plugins/bitz-sdd/spec/14_scope.md` に、引数、TASK の選び方、パスの照合、比べないファイル、結果、終了コード、既知の制限を書き、`01_共通契約.md` と `README.md` を合わせる。
   変えたファイルの集合は `08_plan_status.md` §2.3 と、照合は Core の TASK の境界（TECH-008 §6.4）と同じ規則を基本とし、変える所は理由を書く。
   Core の境界と違い、記録を比べず、入れ子のワークスペースの中を比べる理由を書く。2つの理由に当たるファイルの数え方も決める。
   記録がどの TASK のものかは、`.spec/extensions/<名前>/<TASK-ID>/` の ID で決め、ID がなければ比べる TASK のものでないとする。
   `requires` の相手が `cancelled` の TASK は待っている扱いのままになることを、既知の制限に書く。
   `01_共通契約.md` §4.3 の例外として、今の版か基準版の TASK を1つでも読めないか、Core の `check` が通過状態でなければ、終了コード3とする。
2. 結果のスキーマ `scope-result.schema.json` と、要る診断コードを加える。`schemas.py` への登録は TASK-058 で行う。
3. 規範だけを根拠に、`fixtures/bitz-sdd/cases/` に受入れの fixture を加える（`fixture-author`）。実装は読まない。

## 構造メモ

- 責務: 規範、スキーマ、fixture だけを変え、製品のコードは変えない。fixture の実行の道具を変える場合は、`scope` の実行と結果の照合だけを加える。
- 境界: 製品のコードの境界は変わらない。
- 試験の層: AC-01〜AC-08 を、`conformance`（fixture）で確かめる。

## Completion Criteria

- AC-01〜AC-08 のそれぞれに、対応する規範の節と fixture がある
- `uv run fixtures/bitz-sdd/validate_fixtures.py` と、fixture の道具の単体試験が通る
- 規範と fixture が、独立のレビューを受けている
- 品質の計画、証拠、独立品質レビューが記録してある
