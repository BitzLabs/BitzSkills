---
id: "TASK-159"
title: "bitz-sdd の規範と説明の、古い記述と記録に関わる案内を直す"
status: "open"
relations:
  addresses: []
  requires:
    - TASK-157
  related: [REQ-040]
changes:
  - "plugins/bitz-sdd/README.md"
  - "plugins/bitz-sdd/spec/"
  - ".spec/extensions/bitz-sdd/TASK-159/"
x-plan: PLAN-036
x-phase: P2
x-risk: Q1
---

# TASK-159 bitz-sdd の規範と説明の、古い記述と記録に関わる案内を直す

## Objective

PLAN-036 の表で P2 に変えると決めた文を、`0.24.0` と同じ版で改める。道具の動作、スキーマ、fixture は変えない。

| 元の食い違い | 直すこと |
|---|---|
| NOTE-003 の2 | 導入の説明の、`.spec/notes/` と `.spec/extensions/` を「Core 1.1 で予約する候補」とした文を、TECH-017 §3 のとおり、予約済みとする |
| NOTE-003 の13 | 08_plan_status §8.3 の、表示の定義の場所を、実際に定義がある所に直す |
| NOTE-003 の14、15 | 05_spike §2 の、`sandbox/` の規則との揃え方を後で決めるとした文を消す |
| NOTE-003 の19 のうち、通過の条件 | 07_plan に、分離を採る所では、決定の段階の条件に ADR の状態でなく仕様の承認を使うと書き足す。条件の形は残し、道具では止めない |
| NOTE-002 の23、NOTE-003 の19 のうち、根拠のパス | 02_note の `[FACT]` の根拠に、分離を採る所では、パスに対象のコミットの ID が要ると書き足す。検査は、TASK-157 が定めるパスの検査による |

TASK-157 と同じ規範のディレクトリを変えるので、その規範が確定した後に行う。

## Completion Criteria

- 表の5行がすべて改められ、分離を採らない所での扱いが変わらないと読める。
- 直した所が指す場所（TECH-017 §3、表示の定義、パスの検査の節）が実在し、内容が合う。同じ古い記述が、`plugins/bitz-sdd/` の規範と説明にほかに残っていないことを検索で確かめている。
- `fixtures/bitz-sdd/` の監査が通り、fixture の期待値を変えていない。
- 独立のレビューで `critical` と `major` の指摘が残っていない。
