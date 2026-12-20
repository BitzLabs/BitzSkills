---
id: TASK-011
title: "固定したコミットのスキルを置き、3つのCLIから指す"
status: open
relations: {"addresses": ["REQ-006:AC-01", "REQ-006:AC-02", "REQ-006:AC-03"], "requires": ["TASK-010"]}
changes: [".agents/skills/", ".agents/schemas/", ".agents/examples/", ".agents/skills-pin.json", ".claude/skills", ".claude/schemas", ".claude/examples", ".codex/skills", ".codex/schemas", ".codex/examples", "tests/skills/test_repo_skills.py", ".spec/bitz.yaml", ".spec/requirements/REQ-006.md", ".spec/extensions/bitz-sdd/TASK-011/", ".spec/extensions/bitz-quality/TASK-011/"]
x-plan: PLAN-003
x-phase: P2
x-risk: Q2
---

# TASK-011 固定したコミットのスキルを置き、3つのCLIから指す

## Objective

`de3b4b35` の `plugins/*/skills/` の7つのスキルを `.agents/skills/` に複製し、固定したコミットを `.agents/skills-pin.json` に記録する。
同じコミットの `plugins/bitz-quality/schemas/` と `examples/` を `.agents/schemas/` と `.agents/examples/` に複製し、`quality-plan` と `quality-review` のリンクを複製の中で解決させる。
`.claude/schemas`、`.claude/examples`、`.codex/schemas`、`.codex/examples` も、`../.agents/...` を指すシンボリックリンクにする。
`.claude/skills` と `.codex/skills` を、`.agents/skills` を指すシンボリックリンクにする。

## Completion Criteria

- 複製したスキーマと例も、記録したコミットの正本と一致することを、同じ試験が確かめる
- `.agents/skills`、`.claude/skills`、`.codex/skills` のそれぞれを起点に、複製の中の相対リンクが、実際のディレクトリでたどる方式と字句の上で畳む方式の両方で、すべて実在するファイルを指す
- 複製の全ファイルが、記録したコミットの正本とバイト単位で一致することを、`tests/skills/test_repo_skills.py` が確かめる
- 2つのシンボリックリンクが、リポジトリの中の `.agents/skills` を相対パスで指す
- REQ-006 の AC-01〜04 が、`tests/skills/test_repo_skills.py` として `tests` に登録してある
- `.spec/bitz.yaml` に、`tests/skills/` の試験を起動するコマンド `skills` がある
- `quality-plan` の計画と、作業者と別の担当による `quality-review` のレビューが記録してある
- スキルの単体試験が通る
