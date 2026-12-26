---
id: "TASK-059"
title: "scope を CI と PR の前の手順で使う"
status: "done"
relations:
  addresses:
    - REQ-027:AC-09
    - REQ-027:AC-10
    - REQ-027:AC-11
    - REQ-027:AC-12
    - REQ-027:AC-13
  requires:
    - TASK-058
changes:
  - ".github/workflows/ci.yml"
  - "tests/tools/"
  - "AGENTS.md"
  - "fixtures/bitz-sdd/cases/README.md"
  - ".spec/requirements/REQ-027.md"
  - ".spec/extensions/bitz-sdd/TASK-059/"
  - ".spec/extensions/bitz-quality/TASK-059/"
  - "docs/04.提案資料/"
x-plan: PLAN-018
x-phase: P3
x-risk: Q2
---

# TASK-059 scope を CI と PR の前の手順で使う

## Objective

1. PR の CI に、`scope` を実行するジョブを加える。軽い経路と通常の経路の両方で動かし、必須のチェックには加えない。権限は読み取りだけとする。
   基準版は、ほかのジョブと同じくマージコミットの1番目の親（`HEAD^1`）とする。
2. ジョブの配線の試験を `tests/tools/` に加える。
3. `AGENTS.md` に、PR を作る前と統合の承認を求める前に `scope` を実行し、範囲の外のファイルとその理由を PR の本文に書くことを加える。
   導入済みの `bitz-sdd` は固定した版なので、`uv run --project plugins/bitz-sdd` で実行する形と、`--base "$(git merge-base origin/main HEAD)"` を示す。
4. 提案50 の進捗を改める。
5. fixture の README の、EXT-GIT-UNAVAILABLE-010 を確かめた Git の版の文を、CI の結果に合わせる（TASK-058 のレビューの R3-01）。

## 構造メモ

- 責務: ジョブは `scope` を実行し、`tests/tools/scope_report.py` が、終了コードと結果を読み替えて、要約とログに書く。範囲の判定は持たない。
- 境界: 範囲の判定は `bitz-sdd` にある。`scope_report.py` の中では、読み替えと文面の組み立てを、入出力のない関数に分ける。
- 試験の層: AC-09〜AC-13 の配線は `integration`（`tests/tools/`、`tools-arch`）で確かめる。実際の PR の実行は、手で確かめて記録する。

## Completion Criteria

- 終了コード0、1、3と、終了コード1で出力がない場合、終了コードと結果が合わない場合、改行や書式の文字を含むパスの場合に、ジョブの結果と要約が AC-09〜AC-13 のとおりになることを試験で確かめている
- 実際の PR で、要約の表示と、必須のチェックに影響しないことを確かめている
- `record verify` が通過し、品質の計画、証拠、独立品質レビューが記録してある
