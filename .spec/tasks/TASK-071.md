---
id: TASK-071
title: "7スキルの複製と導入案内を PR #606 の統合コミットにそろえる"
status: open
relations:
  addresses: [REQ-006:AC-01, REQ-006:AC-02, REQ-006:AC-03, REQ-006:AC-04]
changes:
  - ".agents/"
  - "AGENTS.md"
  - "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"
  - ".spec/extensions/bitz-sdd/TASK-071/"
  - ".spec/extensions/bitz-quality/TASK-071/"
x-plan: PLAN-025
x-phase: P1
x-risk: Q2
---

# TASK-071 7スキルの複製と導入案内を PR #606 の統合コミットにそろえる

## Objective

固定先を `bfb43a715` から `7577cebfb` へ進める。固定する正本から複製し、Core 1.1.0 とリンクの配置を維持する。

## Completion Criteria

- `tests/skills/test_repo_skills.py` で7スキル、品質スキーマ、例の内容、リンク、導入案内を照合する。
- bitz-sdd の導入元と版表示を 0.20.0 に合わせ、提案48に更新コミットを記録する。
- 品質計画と検証の記録を残し、作業者と別の担当が差分と証拠を検分する。
