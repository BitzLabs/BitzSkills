---
id: "TASK-117"
title: "分野 C のうち、Gate、CI、性能の ADR 12件を仕分ける"
status: "done"
relations:
  addresses: []
  requires: [TASK-113]
  related: [REQ-040]
changes:
  - ".spec/notes/NOTE-005.md"
  - ".spec/extensions/bitz-sdd/TASK-117/"
x-plan: PLAN-031
x-phase: P2
x-risk: Q1
---

# TASK-117 分野 C のうち、Gate、CI、性能の ADR 12件を仕分ける

## Objective

ADR-052、056〜059、069、077、088、089、107、109、112 の `Decision` を、NOTE-001 の「方法の直し」に従って項目ごとに仕分け、NOTE-005 に書く。読むのは `main` のコミット `d73741d50` の内容とする。
Gate C の条件は、提案12 §9.1 にだけあるものが見つかっている（NOTE-001）。同じ型がないかを見る。

今ある仕様、ADR、運用の規則は変えない。

## Completion Criteria

- 対象の `Decision` のすべての項目に、区分、根拠の場所、足りない範囲と今ある場所、行き先、食い違い（探した結果、見つからなければ「なし」）が書かれている。
- 「反映済み」は、条件、例外、禁止のそれぞれの場所が書かれている。1つでも場所がなければ「記録だけ」としている。
- 食い違いは、両方の内容と場所を書き、どちらが正しいかを決めていない。
- 作業者と別の担当が、「反映済み」と「経緯だけ」の区分と、食い違いの有無を全件、ほかを抜き取りで確かめ、`critical` と `major` の指摘が残っていない。
