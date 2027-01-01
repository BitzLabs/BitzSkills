---
id: TASK-149
title: "保護を読めない場合の統合手順と比較結果を示す"
status: done
relations:
  addresses: [REQ-023:AC-02, REQ-023:AC-03, REQ-023:AC-04, REQ-023:AC-06, REQ-021:AC-25, REQ-021:AC-27]
  requires: [TASK-148]
changes:
  - "plugins/bitz-github/skills/github-pr/SKILL.md"
  - "plugins/bitz-github/README.md"
  - "plugins/bitz-github/spec/02_check.md"
  - "plugins/bitz-github/spec/04_merge_check.md"
  - "tests/bitz-github/test_pr_skill.py"
  - "tests/bitz-github/pr_skill_rules.py"
  - ".spec/notes/NOTE-025.md"
  - ".spec/extensions/bitz-quality/TASK-149/"
  - ".spec/extensions/bitz-sdd/TASK-149/"
x-plan: PLAN-035
x-phase: P5
x-risk: Q2
---

# TASK-149 保護を読めない場合の統合手順と比較結果を示す

## Objective

T12。ADR-122 に沿って github-pr の停止と再確認、設定検査と統合検査の説明、導入文書を揃え、NOTE-025 に比較を残す。

## Completion Criteria

- 許可と候補を区別し、未確認を承認で補わず、再確認と追加承認の手順を示す。
- 同条件の変更前後で確認した条件数、残る不足、通信回数と時間を示す。実地と合成を分ける。
- リポジトリ外からの読取り、回帰試験、独立検分を行い、利用者が結果を確認する。
