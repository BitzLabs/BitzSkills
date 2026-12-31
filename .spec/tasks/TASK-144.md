---
id: TASK-144
title: "設計の記述先を判断する例と比較試行の条件をまとめる"
status: open
relations:
  addresses: []
  requires: [TASK-143]
  related: [REQ-040, TECH-004]
changes:
  - ".spec/notes/NOTE-022.md"
  - ".spec/extensions/bitz-sdd/TASK-144/"
x-plan: PLAN-034
x-phase: P2
x-risk: Q1
---

# TASK-144 設計の記述先を判断する例と比較試行の条件をまとめる

## Objective

NOTE-021 の分類から局所的な判定と入出力を伴う変更を選び、NOTE-022 に記述例と比較方法をまとめる。既存仕様の移管や実装は行わない。

## Completion Criteria

- 各例で REQ、TECH、DESIGN、TASK に残す情報と重複を避ける方法を示し、設計を伏せても製品の保証を読み取れるか別の担当が確認した。
- 設計の不足と要求の不足で戻り先を分け、構造メモだけで足りる条件と設計の差替えを確認する方法を示した。
- 同じ起点で見落とし、追加質問の理由、調査・更新時間を比較する手順、試行を見送る条件、未決事項を記録した。
