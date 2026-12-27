---
id: "TASK-103"
title: "AGENTS.md と agents/ を、固定した複製の資料への参照と差分に替える"
status: "done"
relations:
  addresses: [REQ-036:AC-01, REQ-036:AC-02, REQ-036:AC-03, REQ-036:AC-04, REQ-036:AC-05]
changes:
  - "AGENTS.md"
  - "CLAUDE.md"
  - ".codex/instructions.md"
  - "agents/"
  - "tests/tools/"
  - ".spec/requirements/REQ-036.md"
  - "docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md"
  - ".spec/extensions/bitz-sdd/TASK-103/"
  - ".spec/extensions/bitz-quality/TASK-103/"
x-plan: PLAN-029
x-phase: P3
x-risk: Q2
---

# TASK-103 AGENTS.md と agents/ を、固定した複製の資料への参照と差分に替える

## Objective

ADR-115 の `Decision` 2〜4、6、7 と PLAN-029 の一覧に従い、毎回読む `AGENTS.md` を常に守る決まりに絞る。
行き先は、TASK-100 の [規則の一覧](../extensions/bitz-quality/TASK-100/rules-inventory.md) による。このリポジトリだけの説明は `agents/skills.md` に分ける。

構造メモ:

- 責務: `AGENTS.md` は常に守る決まりと入口、`agents/` は資料への参照とこのリポジトリだけの差分、資料は一般の手順を持つ。
- 境界: 同じ規則の本文を2か所に書かない。食い違えば `AGENTS.md`、`agents/`、資料の順に従う。
- 試験の層: 節、文、参照先は `tests/tools/` の試験で確かめる。重なりがないことと、守りが弱くなっていないことは、独立の検分で確かめる。

TASK-102 と同じ `AGENTS.md` を変えるので、両方のコミットがそろった後に、レビュー、verify、品質の記録を行う。

## Completion Criteria

- 規則の一覧の361件のすべてに、残す、移した、消した理由のどれかが付いた突き合わせの結果が、この TASK の記録にある。
- REQ-036 の AC-01〜AC-05 に対応する文があり、`tests` に登録した試験で `bitz-sdd record verify` が `passed` になる。試験は、主な文を抜くか逆にした写しで失敗する。
- 移した節と節の番号を指す文が、`AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、`agents/`、`.claude/agents/`、`.codex/agents/` に残っていない。
- PLAN-029 の場面 a〜d の答えが1つに決まることを、独立の担当が確かめる。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
