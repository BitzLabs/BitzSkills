---
id: "TASK-100"
title: "レビューと委譲の資料をスキルに加え、入口と番号の節をそろえる"
status: "open"
relations:
  addresses: [REQ-035:AC-01, REQ-035:AC-02, REQ-035:AC-03, REQ-035:AC-04, REQ-035:AC-05, REQ-035:AC-06, REQ-035:AC-07, REQ-035:AC-08, REQ-035:AC-09, REQ-035:AC-10, REQ-035:AC-11, REQ-035:AC-12, REQ-035:AC-13, REQ-035:AC-14, REQ-035:AC-15, REQ-035:AC-16, REQ-035:AC-17, REQ-035:AC-18, REQ-035:AC-19]
changes:
  - "plugins/bitz-quality/skills/quality-review/"
  - "plugins/bitz-quality/README.md"
  - "plugins/bitz-quality/plugin.json"
  - "plugins/bitz-sdd/skills/sdd-implement/"
  - "plugins/bitz-sdd/skills/sdd-plan/"
  - "plugins/bitz-sdd/README.md"
  - "plugins/bitz-github/skills/github-pr/"
  - "plugins/bitz-github/plugin.json"
  - "tests/skills/"
  - "tests/bitz-github/"
  - ".spec/requirements/REQ-035.md"
  - ".spec/extensions/bitz-sdd/TASK-100/"
  - ".spec/extensions/bitz-quality/TASK-100/"
x-plan: PLAN-029
x-phase: P2
x-risk: Q2
---

# TASK-100 レビューと委譲の資料をスキルに加え、入口と番号の節をそろえる

## Objective

ADR-115 の `Decision` 1 の正本を `plugins/` に加える。先に、移す前の規則の一覧を、元のコミットの ID を付けて作り、行き先を1つずつ付ける。

構造メモ:

- 責務: 頼む側の資料は「いつ、誰に、何を渡して頼むか」、担当の資料は「どう見て、どう判定し、どう報告するか」、定義の資料は「担当をどう起動し、水準をどう確かめるか」、委譲の資料は「作業をどう渡し、どう受け取るか」だけを扱う。
- 境界: `SKILL.md` は入口と手順、参照資料は基準を持つ。判定の表は担当の資料に置き、`SKILL.md` はそこを指す。別のプラグインの資料は名前で示し、短い要約を持つ。
- 試験の層: 文、入口、リンク、固有の内容がないことは、`tests/skills/` と `tests/bitz-github/` の試験で確かめる。担当が手順のとおり動くかは TASK-101 で確かめる。

## Completion Criteria

- 規則の一覧に、行き先のない規則がない。
- REQ-035 の AC-01〜AC-19 に対応する文と入口があり、`tests` に登録した試験で `bitz-sdd record verify` が `passed` になる。試験は、主な文を抜くか逆にした写しで失敗する。
- 7つのスキルの入口の数と `description` が、c0d2b3907 と同じである。
- 前からあるスキルの試験がすべて通る。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
