---
id: "TASK-116"
title: "分野 C のうち、適合 fixture と harness の ADR 8件を仕分ける"
status: "done"
relations:
  addresses: []
  requires: [TASK-113]
  related: [REQ-040]
changes:
  - ".spec/notes/NOTE-004.md"
  - ".spec/extensions/bitz-sdd/TASK-116/"
x-plan: PLAN-031
x-phase: P2
x-risk: Q1
---

# TASK-116 分野 C のうち、適合 fixture と harness の ADR 8件を仕分ける

## Objective

ADR-046、048、050、051、080、085、094、099 の `Decision` を、NOTE-001 の「方法の直し」に従って項目ごとに仕分け、NOTE-004 に書く。読むのは `main` のコミット `d73741d50` の内容とする。
ADR-099 が改めた ADR-049 の5と6、ADR-091 の4は、ADR-099 の側で仕分ける。

今ある仕様、ADR、運用の規則は変えない。

## Completion Criteria

- 対象の `Decision` のすべての項目に、区分、根拠の場所、足りない範囲と今ある場所、行き先、食い違い（探した結果、見つからなければ「なし」）が書かれている。
- 「反映済み」は、条件、例外、禁止のそれぞれの場所が書かれている。1つでも場所がなければ「記録だけ」としている。
- 食い違いは、両方の内容と場所を書き、どちらが正しいかを決めていない。
- 作業者と別の担当が、「反映済み」と「経緯だけ」の区分と、食い違いの有無を全件、ほかを抜き取りで確かめ、`critical` と `major` の指摘が残っていない。
