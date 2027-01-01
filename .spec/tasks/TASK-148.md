---
id: TASK-148
title: "統合方法ごとの制約と未対応の追加承認条件を示す"
status: done
relations:
  addresses: [REQ-021:AC-13, REQ-021:AC-14, REQ-021:AC-15, REQ-021:AC-16, REQ-021:AC-22, REQ-021:AC-25, REQ-021:AC-27]
  requires: [TASK-147]
changes:
  - "plugins/bitz-github/skills/github-setup/scripts/bitz_github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - ".spec/extensions/bitz-quality/TASK-148/"
  - ".spec/extensions/bitz-sdd/TASK-148/"
x-plan: PLAN-035
x-phase: P4
x-risk: Q2
---

# TASK-148 統合方法ごとの制約と未対応の追加承認条件を示す

## Objective

T10、T11。ADR-122 と NOTE-024 に従い、方針、GitHub の各設定、PR の状態から確認できた範囲と、次に調べる条件を既存の理由欄で区別する。

## Completion Criteria

- 方法ごとの除外理由、許可を確認した範囲、未確認の条件を示す。候補の一部が未確定なら全体を null に保ち、全て除外できれば METHOD-NONE とする。
- 帰属不明の変更に対する追加承認が有効なら、条件名と人が確かめる内容を示す。他の未対応規則も残す。
- 判定表で未確認を充足とした例がなく、公開形式、理由コード、終了コード、通信を維持する。単体と結合、依存方向、変更行の分岐を検査し、独立検分を受ける。
