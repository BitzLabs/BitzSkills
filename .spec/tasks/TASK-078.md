---
id: TASK-078
title: Codex の候補一覧と製品本文を分ける起動構成を検証する
status: done
relations:
  requires: [TASK-077]
  related: [ADR-068, ADR-092, ADR-093]
changes:
  - "docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md"
  - ".spec/extensions/bitz-sdd/TASK-078/"
x-plan: PLAN-026
x-phase: P3
x-risk: Q1
---

# TASK-078 Codex の候補一覧と製品本文を分ける起動構成を検証する

## Objective

ネットワークから隔離した一時環境で Codex の一覧取得と本文を仲介する構成を検査し、提案31に記録する。
製品の正本、評価器、既存設定を変更しない。モデルへの送信と正式枠の利用は含めない。

## Completion Criteria

- 製品全体を配置した場合と候補の情報だけを配置した場合の有効候補、説明、一覧エラーを比較する。
- 候補を公開する側から見えるファイルと評価用ホストが返す本文を比較する。余分な候補、直接読取りと許可外要求を検査する。
- 現行契約との相違、実行時に残る確認、正式評価の開始可否を記録する。
