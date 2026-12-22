---
id: TASK-036
title: "試行した7スキルと品質の記録形式を固定し、導入案内と一致検査を更新する"
status: done
relations:
  addresses: ["REQ-006:AC-01", "REQ-006:AC-02", "REQ-006:AC-03", "REQ-006:AC-04"]
  requires: ["TASK-035"]
changes: [".agents/skills/", ".agents/schemas/", ".agents/examples/", ".agents/skills-pin.json", "AGENTS.md", "tests/skills/test_repo_skills.py", "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md", "docs/04.提案資料/README.md", ".spec/extensions/bitz-sdd/TASK-036/", ".spec/extensions/bitz-quality/TASK-036/"]
x-plan: PLAN-008
x-phase: P6
x-risk: Q2
---

# TASK-036 試行した7スキルと品質の記録形式を固定し、導入案内と一致検査を更新する

## Objective

P5 の対象 deeca3090e2a3f8e2964d23d5068f908c02232f0 の配布元から複製を更新する。
Core 1.1.0 のタグを維持し、bitz-sdd 0.15.0 の導入案内を同じコミットに合わせる。
利用者環境へのインストールと PLAN-004 の変更は含めない。

## Completion Criteria

- 7スキル、品質スキーマと例の集合と内容、各 CLI の参照先を確認し、提案48に記録する。
- 正本のパスと名前、導入先のリポジトリと版を検査し、注釈と継続行を含む負例を確認する。
- 固定先の版、通常の検証と独立品質レビューの結果を記録する。
