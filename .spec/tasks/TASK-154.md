---
id: "TASK-154"
title: "決定と完了を上位の計画に反映する手順の要求を作る"
status: "open"
relations:
  addresses: []
  requires: []
  related: [REQ-039, REQ-040]
changes:
  - ".spec/requirements/REQ-044.md"
  - ".spec/extensions/bitz-doc.yaml"
  - ".spec/extensions/bitz-sdd/TASK-154/"
x-plan: PLAN-036
x-phase: P1
x-risk: Q1
---

# TASK-154 決定と完了を上位の計画に反映する手順の要求を作る

## Objective

PLAN-036 の P1 の2を行う。決定と完了が MS と PLAN に反映されない漏れを防ぐ手順を、配布するスキルへの要求として REQ-044 の草案にする。

- 反映する時点、見る対象、担当の TASK の有無の確認、古くなった状態の記述の直しを含める。範囲は MS-004 の「気を付けること」を下回らない。
- 対象は、導入先が使っている文書だけとする。MS を使わず PLAN だけを使う導入先と、MS を使っていても PLAN に仕える MS がない場合は、上の項目のうち MS を見ることだけを除き、残り（PLAN への反映、担当の TASK の有無の確認、古くなった状態の記述の直し）を求める。MS だけを使う導入先では、MS への反映と、古くなった状態の記述の直しを求める。どちらも使わない導入先では、何も求めない。
- 人が決めること（段階の通過、達成の判断）をスキルに代行させない。

スキルは変えない。

## Completion Criteria

- PLAN-036 の P1 の2と、MS-004 の「気を付けること」がスキルに加えるとした項目のそれぞれに、対応する規範文がある。MS と PLAN の両方、両方を使うが PLAN に仕える MS がない、PLAN だけ、MS だけ、どちらも使わない、の5つの場合で、求めることが1つに決まる。
- REQ-044 の各規範文が1つの動作を示し、確かめる方法が `Verification` にある。
- 作業者と別の担当が草案を検分し、`critical` と `major` の指摘が残っていない。
- PLAN-036 の P1 の「作業」が示す決定の後に、利用者が REQ-044 を `approved` にすることを承認し、PLAN-036 の P1 の `spec` の条件に加えられている（PLAN の変更は、この TASK と別のコミットにする）。
- 閲覧用の章に REQ-044 が加わり、`bitz-sdd doc build --check` が通る（生成物は別のコミットにする）。
