---
id: "TASK-009"
title: "スキルの手順と計画の文書を合わせる（0.12.0）"
status: "done"
relations: {"addresses": ["REQ-005:AC-03", "REQ-005:AC-04", "REQ-005:AC-05"], "requires": ["TASK-008"]}
changes: ["plugins/bitz-sdd/README.md", "plugins/bitz-sdd/skills/", "docs/04.提案資料/40_SDDの拡張の開発計画と進捗.md", ".spec/extensions/bitz-sdd/TASK-009/"]
x-plan: PLAN-002
x-phase: P2
x-risk: Q1
---

# TASK-009 スキルの手順と計画の文書を合わせる（0.12.0）

## Objective

スキルの手順に、`main`を取り込んだ後の記録の採り直しと、すべての段階を通過したPLANを`done`にすることを書く。READMEに0.12.0の変更を書き、提案40のE03の発見の扱いを更新する。

## Completion Criteria

- スキルの手順のコマンドが、CLIの引数として正しい（`tests/bitz-sdd/test_skill_commands.py`）
- 提案40の発見3・6・7・8に、0.12.0で直したことが書いてある
