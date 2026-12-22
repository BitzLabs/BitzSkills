---
id: "TASK-044"
title: "固定したスキルの複製を更新し、Step 3 の結果を書く"
status: "done"
relations: {"addresses": ["REQ-006:AC-01", "REQ-006:AC-02", "REQ-006:AC-03", "REQ-006:AC-04"], "requires": ["TASK-042", "TASK-043"]}
changes: [".agents/", "AGENTS.md", "docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md", "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md", "docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md", "docs/04.提案資料/README.md", ".spec/extensions/bitz-sdd/TASK-044/", ".spec/extensions/bitz-quality/TASK-044/"]
x-plan: PLAN-010
x-phase: P3
x-risk: Q2
---

# TASK-044 固定したスキルの複製を更新し、Step 3 の結果を書く

## Objective

P2 を統合した`bfb43a715` の7つのスキルに`.agents/` の複製を固定し直し、このリポジトリの作業でも ADR-108 の規範を使えるようにする。
正本の`plugins/`、試験、Core は変えない。利用者の環境への導入は含まない。

## Completion Criteria

- `.agents/` の複製が、固定の記録に書いたコミットの正本と一致し、リンクが解決することを`tests/skills/test_repo_skills.py` で確かめてある
- `AGENTS.md` の`bitz-sdd` の導入元が、同じコミットを指す
- 提案44 に Step 3 の結果と残件、提案48 に更新したコミットと、この PLAN でスキルを使った場面を書いてある
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
