---
id: "TASK-125"
title: "仕様の委ねる文の全件と、更新を続けている提案資料の行き先を一覧にする"
status: "done"
relations:
  addresses: []
  requires: [TASK-124]
  related: [REQ-040]
changes:
  - ".spec/notes/NOTE-014.md"
  - ".spec/notes/NOTE-015.md"
  - ".spec/extensions/bitz-sdd/TASK-125/"
x-plan: PLAN-031
x-phase: P2
x-risk: Q1
---

# TASK-125 仕様の委ねる文の全件と、更新を続けている提案資料の行き先を一覧にする

## Objective

PLAN-031 の P2 の成果物のうち、ADR の仕分けのほかの2つを作る。移行の計画を分ける材料にする。

- NOTE-014: 仕様（REQ、TECH、用語集、規範の文書）の中の委ねる文と、記録への参照の全件。場所、委ねる先、行き先を書く。NOTE-001〜013 で見つけたものを取り込み、重ねて書かない。仕様から ADR への参照は、ADR の側に仕様への関係があるかも書く（REQ-040 の AC-18）。
- NOTE-015: 更新を続けている提案資料の節ごとの行き先（PLAN、NOTE、仕様、運用の規則、そのまま残す）。更新を続けているかを決められない資料は、分けて示す。

今ある仕様、ADR、提案資料、運用の規則は変えない。

## Completion Criteria

- NOTE-014 が、番号の検索で見つかる参照の全件と、読んで見つけた委ねる文を分けて書き、検索の方法と件数を示している。
- NOTE-015 が、提案資料の一覧の「通常の更新対象」と、状態が `Active`、`Open`、`Draft` の資料のすべてを扱っている。
- 作業者と別の担当が、番号の検索の件数を数え直し、行き先を抜き取りで確かめ、`critical` と `major` の指摘が残っていない。
- 利用者の判断が要るものを、分けて示している。
