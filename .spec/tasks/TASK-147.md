---
id: TASK-147
title: "保護設定の取得元と不足理由を二つの検査で共有する"
status: open
relations:
  addresses: [REQ-017:AC-01, REQ-017:AC-16, REQ-021:AC-01, REQ-021:AC-25, REQ-021:AC-27]
  requires: [TASK-146]
  related: [ADR-122, NOTE-024]
changes:
  - "plugins/bitz-github/skills/github-setup/scripts/bitz_github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - "tests/tools/arch-config-github.json"
  - ".spec/extensions/bitz-quality/TASK-147/"
  - ".spec/extensions/bitz-sdd/TASK-147/"
x-plan: PLAN-035
x-phase: P3
x-risk: Q2
---

# TASK-147 保護設定の取得元と不足理由を二つの検査で共有する

## Objective

ADR-122 の T07〜T09。保護設定の取得に失敗したとき、従来の保護とルールセットのどちらを読めたか、何が不足したかを既存の説明欄に示す。方法別の説明と未対応の規則は P4 で扱う。

## Completion Criteria

- 権限不足、利用不可、レート制限、存在を確認できない場合、部分失敗を区別する。応答の秘密値を出さない。
- 既存の成功結果、GET の回数、JSON の形、理由コード、終了コードと両検査の判定を維持する。
- NOTE-024 に沿った単体・結合試験、依存方向と変更行の分岐検査に通り、独立検分を受ける。
