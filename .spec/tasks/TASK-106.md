---
id: "TASK-106"
title: "気付きの書き方をスキルに加える"
status: "done"
relations:
  addresses: [REQ-039:AC-01, REQ-039:AC-02]
  requires: [TASK-105]
changes:
  - "plugins/bitz-sdd/skills/sdd-implement/"
  - "plugins/bitz-sdd/skills/sdd-track/"
  - "tests/skills/"
  - "tests/bitz-sdd/test_skill_commands.py"
  - ".spec/requirements/REQ-039.md"
  - ".spec/extensions/bitz-sdd/TASK-106/"
  - ".spec/extensions/bitz-quality/TASK-106/"
x-plan: PLAN-030
x-phase: P3
x-risk: Q1
---

# TASK-106 気付きの書き方をスキルに加える

## Objective

`extension-cli.md` の経過の記録の所に、気付きの書式、`bitz-sdd journal add` での書き方、例、書き先、書かないものを加える。`sdd-track` の JOURNAL の追記からも、同じ所にたどれるようにする。
CLI と `description` は変えない。集め方と、作り手への送り方（AC-03、AC-04）は P5 で書く。

`bitz-sdd` の版は TASK-105 で上げてあり、間にタグを付けないので、ここでは上げない。変えたスキルの `metadata.version` は上げる。
このリポジトリの固定した複製には P4 まで入らないので、P3 の気付きは、提案52 §4.2 の書式で各 TASK の経過に書く。

## Completion Criteria

- REQ-039 の AC-01 と AC-02 の試験が `tests` に登録され、`bitz-sdd record verify` が `passed` になる。文を抜くか逆にした写しで失敗する。
- 資料の例を、使い捨てのワークスペースで `bitz-sdd journal add` により書き、`bitz-sdd lint` が通る。
- スキルの入口の数と `description` が変わっていない。
- 作業者と別の担当が検分し、`critical` と `major` の指摘が残っていない。
