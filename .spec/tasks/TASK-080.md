---
id: TASK-080
title: "固定の記録と導入の案内を PR #609 の統合コミットにそろえる"
status: done
relations:
  addresses: [REQ-006:AC-01, REQ-006:AC-02, REQ-006:AC-03, REQ-006:AC-04]
changes:
  - ".agents/skills-pin.json"
  - "AGENTS.md"
  - "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"
  - "docs/04.提案資料/README.md"
  - ".spec/extensions/bitz-sdd/TASK-080/"
x-plan: PLAN-027
x-phase: P1
x-risk: Q1
---

# TASK-080 固定の記録と導入の案内を PR #609 の統合コミットにそろえる

## Objective

固定先を `7577cebfb08d7af0cb4871fb1fd2a932c8b3d9d3` から `727ff65c9027244335da33ac86c472536a252f47` へ進める。
複製のファイル、リンクの配置、Core 1.1.0 は変えない。

## Completion Criteria

- `.agents/skills-pin.json` の `commit` と、`AGENTS.md` の `bitz-sdd` の導入元が `727ff65c9027244335da33ac86c472536a252f47` を、版の表示が `bitz-sdd 0.21.0` を示す。
- `tests/skills/test_repo_skills.py` が通り、7スキル、品質のスキーマと例、リンク、導入の案内が固定先と一致する。
- 固定先のコミットの `bitz-sdd` の版が 0.21.0 であることを、そのコミットの内容で確かめる。
- 提案48 §7 に、固定先の前後のコミット、固定の記録を更新したコミット、変わった点（複製の内容は変わらず、`bitz-sdd` が 0.20.0 から 0.21.0 になる）、`訂正` での `--reason` の例をスキルにまだ加えていないことを記録する。
- 提案48 の冒頭と、提案資料の一覧の提案48 の行に、PLAN-025 と PLAN-027 の更新を反映する。
- 作業者と別の担当が差分と検証の結果を検分し、`critical` と `major` の指摘が残っていない。
