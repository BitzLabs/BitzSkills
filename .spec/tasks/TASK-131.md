---
id: "TASK-131"
title: "このリポジトリの固定した複製と AGENTS.md の版を P5 の正本へ進める"
status: "done"
relations:
  addresses: [REQ-006:AC-01, REQ-006:AC-03, REQ-006:AC-04, REQ-038:AC-07]
  requires: [TASK-130]
changes:
  - ".agents/"
  - "AGENTS.md"
  - "tests/skills/"
  - "tests/tools/test_agent_rules.py"
  - "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"
  - ".spec/extensions/bitz-sdd/TASK-131/"
  - ".spec/extensions/bitz-quality/TASK-131/"
x-plan: PLAN-030
x-phase: P5
x-risk: Q2
---

# TASK-131 このリポジトリの固定した複製と AGENTS.md の版を P5 の正本へ進める

## Objective

`agents/skills.md` の手順に従い、TASK-129〜TASK-130 を統合した `main` の正本コミットへ、このリポジトリの固定した複製と `AGENTS.md` の版を進める。

- `.agents/skills/` と `.agents/skills-pin.json` を、TASK-129〜TASK-130 統合後の正本コミットへ進める。
- `AGENTS.md` の `bitz-sdd` 囲みの始まりの目印の版（`0.22.3`）と実行体の導入案内（固定先のコミットと版 `0.22.3`）を同じコミットにそろえる。`AGENTS.md` の変更は、事前に差分を示して利用者の承認を得る。
- 固定先を進めたコミットを、提案48 §7 に記録する。
- 固定先と HEAD の間で複製する正本に差がないことを確かめ、マージコミットで統合する。

## Completion Criteria

- 固定した複製が固定の記録（`.agents/skills-pin.json`）のコミットの内容と一致し、提案48 §7 に記録されている。
- `AGENTS.md` の `bitz-sdd` 囲みの版と実行体の導入案内が固定先に一致し、利用者の承認を得ている。
- 関連試験（`test_repo_skills.py`、`test_agent_rules.py`、`test_standing_rules.py`）が通り、`bitz-sdd record verify TASK-131` が `passed` になる。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
