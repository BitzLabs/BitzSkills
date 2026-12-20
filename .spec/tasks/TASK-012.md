---
id: TASK-012
title: "スキルの使い方を共通ルールと各CLIの補足に書く"
status: open
relations: {"addresses": ["REQ-006:AC-04"], "requires": ["TASK-011"]}
changes: ["AGENTS.md", "CLAUDE.md", ".codex/instructions.md", "tests/skills/test_repo_skills.py", ".spec/requirements/REQ-006.md", ".spec/extensions/bitz-sdd/TASK-012/", ".spec/extensions/bitz-quality/TASK-012/", "docs/04.提案資料/48_スキルのこのリポジトリへの反映.md"]
x-plan: PLAN-003
x-phase: P2
x-risk: Q2
---

# TASK-012 スキルの使い方を共通ルールと各CLIの補足に書く

## Objective

AGENTS.md に、スキルを使う作業の範囲、AGENTS.md が優先すること、実行体の導入と版の確かめ方、複製を更新する手順を書く。
CLAUDE.md と `.codex/instructions.md` には、各 CLI に固有のことだけを書く。

## Completion Criteria

- 提案48 §4 の範囲の外の4つ（Core の fixture と実装、Gate の認定、版のタグと公開、スキルの評価と実操作の試行の実行）でスキルの手順に従わないことが、AGENTS.md に書いてある
- `fixture-author` と `implementer` が対象を問わずスキルを使わないこと、`sdd-implement` は司令塔が委譲の前後の確認にだけ使うことが書いてある
- P2 の確認の結果に応じて、評価と試行の作業場所の規則（提案48 §6）が書いてある
- 実行体の導入のコマンドと、`bitz --version` と `bitz-sdd --version` の確かめ方が書いてある
- 導入のコマンドが固定の記録と同じ版を指すことを、`tests/skills/test_repo_skills.py` が確かめる
- `quality-plan` の計画と、作業者と別の担当による `quality-review` のレビューが記録してある
- 作業者と別の担当の検分で、重大な指摘が残っていない
