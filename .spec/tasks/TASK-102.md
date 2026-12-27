---
id: "TASK-102"
title: "スキルの固定した複製と導入の案内を、レビューと委譲の資料を加えた版に進める"
status: "done"
relations:
  addresses: [REQ-006:AC-01, REQ-006:AC-02, REQ-006:AC-03, REQ-006:AC-04]
changes:
  - ".agents/skills/"
  - ".agents/skills-pin.json"
  - "AGENTS.md"
  - "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"
  - "docs/04.提案資料/README.md"
  - ".spec/extensions/bitz-sdd/TASK-102/"
  - ".spec/extensions/bitz-quality/TASK-102/"
x-plan: PLAN-029
x-phase: P3
x-risk: Q2
---

# TASK-102 スキルの固定した複製と導入の案内を、レビューと委譲の資料を加えた版に進める

## Objective

固定先を `727ff65c9027244335da33ac86c472536a252f47` から、正本を最後に変えた `863f3da6d3ddfe03e0a795797ab29782a4ef8199` へ進める（提案48 §7、ADR-115 の `Decision` 5）。
`AGENTS.md` は、導入のコマンドのコミットと版の表示だけを変える。ほかの節は TASK-103 で変える。Core 1.1.0、スキーマ、例、リンクの配置は変えない。

固定先はこの PR のブランチのコミットなので、マージコミットで統合する。`bitz-sdd` の導入は、統合の後に利用者の指示で行う。

## Completion Criteria

- `.agents/skills/` の複製、`.agents/skills-pin.json` の `commit`、`AGENTS.md` の `bitz-sdd` の導入元が `863f3da6d3ddfe03e0a795797ab29782a4ef8199` に一致し、版の表示が `bitz-sdd 0.22.0` を示す。
- `tests/skills/test_repo_skills.py` を含むスキルの試験が通る。
- 固定先のコミットの `bitz-sdd` の版が 0.22.0 であることを、そのコミットの内容で確かめる。
- 固定先と HEAD の間で、7つのスキル、スキーマ、例の正本に差がない。
- 提案48 §7 に、固定先の前後のコミットと、変わった点を記録する。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
