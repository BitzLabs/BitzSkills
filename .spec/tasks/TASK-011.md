---
id: TASK-011
title: "固定したコミットのスキルを置き、3つのCLIから指す"
status: open
relations: {"requires": ["TASK-010"]}
changes: [".agents/skills/", ".claude/skills", ".codex/skills", "tests/skills/test_repo_skills.py"]
x-plan: PLAN-003
x-phase: P2
x-risk: Q1
---

# TASK-011 固定したコミットのスキルを置き、3つのCLIから指す

## Objective

`de3b4b35` の `plugins/*/skills/` の7つのスキルを `.agents/skills/` に複製し、固定したコミットを記録する。
`.claude/skills` と `.codex/skills` を、`.agents/skills` を指すシンボリックリンクにする。

## Completion Criteria

- 複製の全ファイルが、記録したコミットの正本とバイト単位で一致することを、`tests/skills/test_repo_skills.py` が確かめる
- 2つのシンボリックリンクが、リポジトリの中の `.agents/skills` を相対パスで指す
- スキルの単体試験が通る
