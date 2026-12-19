---
id: TASK-005
title: スキルの手順と計画の文書を合わせる
status: done
relations:
  addresses: [REQ-004:AC-01, REQ-004:AC-03]
  requires: [TASK-004]
changes:
  - plugins/bitz-sdd/README.md
  - plugins/bitz-sdd/skills/
  - docs/04.提案資料/
  - .spec/extensions/bitz-sdd/TASK-005/
x-plan: PLAN-001
x-phase: P2
x-risk: Q1
---
# TASK-005 スキルの手順と計画の文書を合わせる

## Objective

`links`と`graph`の使いどころをスキルの手順とREADMEへ加え、提案40の進捗と、実地の利用（E03）で見つけたことを書く。

## Completion Criteria

- スキルの手順のコマンドが、CLIの引数として正しい（`tests/bitz-sdd/test_skill_commands.py`）
- 提案40に、E03で見つけたことの一覧がある
