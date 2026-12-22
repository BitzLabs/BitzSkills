---
id: "TASK-041"
title: "統合の後の CI を確かめ、結果を提案44 に書く"
status: "open"
relations: {"requires": ["TASK-038", "TASK-039", "TASK-040"]}
changes: ["docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md", "docs/04.提案資料/README.md"]
x-plan: PLAN-009
x-phase: P3
x-risk: Q0
---

# TASK-041 統合の後の CI を確かめ、結果を提案44 に書く

## Objective

`main` へ統合した後の CI で2つの検査が動くことを確かめ、提案44 §8.4.4 の残件1〜3 の結果を書く（PLAN-009 の P3 の manual）。

## Completion Criteria

- `main` への push の CI のログで、2つの検査が動き、基準版が push の前の `main` のコミットであることを確かめ、実行の番号と結果を JOURNAL に書いてある
- 提案44 に、残件1〜3 を直した結果と、D2 より強く CI で落とすと決めたこと（PLAN-009 の決めたこと2）を書いてある
- 作業者と別の担当の検分を受けている
