---
id: "TASK-081"
title: "番号の空きと重なりを確かめる ids の規範・スキーマ・受入れ fixture を作る"
status: "done"
relations:
  addresses: [REQ-034:AC-01, REQ-034:AC-02, REQ-034:AC-03, REQ-034:AC-04, REQ-034:AC-05, REQ-034:AC-06, REQ-034:AC-07, REQ-034:AC-08, REQ-034:AC-09, REQ-034:AC-10, REQ-034:AC-11, REQ-034:AC-12]
changes:
  - "plugins/bitz-sdd/spec/"
  - "plugins/bitz-sdd/schemas/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-081/"
  - ".spec/extensions/bitz-quality/TASK-081/"
x-plan: PLAN-028
x-phase: P2
x-risk: Q2
---

# TASK-081 番号の空きと重なりを確かめる ids の規範・スキーマ・受入れ fixture を作る

## Objective

`REQ-034` の動作を、`plugins/bitz-sdd/spec/17_ids.md`（新設）と `schemas/ids-result.schema.json`（新設）に定め、01_共通契約、03_fixtureの形式、09_write_commands §5.2（`ids` への案内）、README を合わせる（`0.22.0`）。
受入れ fixture は、1本の履歴で表せる場面（引数の誤り、1つのブランチでの結果、基準版を読めない場合、text と JSON の形）を作る。

## Completion Criteria

- 規範が、見る場所、置き場と名前の読み方、merge base が複数の場合とない場合（浅いクローンで止まる条件を含む）、コミットのない `HEAD`（今のワークツリーを含む）、ベアの項目、ディレクトリはあるが `.git` のない場所の扱い、引数の誤り（種別、個数の範囲、`--base`）、Core を呼ばないこと、複合ワークスペースの扱い、中身が同じかの比べ方（改行の変換を含む）、診断と終了コード、結果の形と並びの順（重なりは ID ごとにまとめ、text では場所を途中で切ってよいが、残りの件数を示し、JSON にはすべてを入れる）を定めている。
- ほかのワークツリーの示し方が決まっている。ブランチがあればその名前、なければ `HEAD` のコミットの ID で示し、場所はリポジトリのルートからの相対パスとする。01_共通契約 §2 の例外に加える。
- fixture が規範だけを根拠に作られ、`validate_fixtures.py` と道具の試験が通る。実装を要する fixture が通らないことは、`TASK-082` まで許す。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
