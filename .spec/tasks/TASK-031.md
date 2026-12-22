---
id: "TASK-031"
title: "このリポジトリで arch と分岐カバレッジを実行して記録する"
status: "done"
relations: {"requires": ["TASK-029", "TASK-030"]}
changes: [".claude/settings.json", ".spec/extensions/bitz-sdd/TASK-031/", ".spec/extensions/bitz-quality/TASK-031/"]
x-plan: PLAN-004
x-phase: P3
x-risk: Q1
---

# TASK-031 このリポジトリで arch と分岐カバレッジを実行して記録する

## Objective

ArchCheck と BranchCoverageCheck を、このリポジトリの `bitz` と `bitz_sdd` で実行し、結果を記録する（PLAN-004 の P3 の manual の3件目）。

- 基準版は、P3 を始める前のコミット（REQ-008 を承認したコミット f1ede5c8）とする
- コードの分岐カバレッジのデータは、unit の層の試験を UnitRunner で、`coverage run --branch`（coverage 7.18.0）の下で実行して採る。データの置き場は `.venv/probe-<名前>/` とする
- AGENTS.md の検証コマンドの表に TASK-028 と TASK-030 で書いた形のとおりに実行する。`.claude/settings.json` に許可を足す場合は、変える前に差分を利用者に示す
- `arch` の CI への組み込みは、後の PLAN に回す（PLAN-004 の決めたこと「PLAN の範囲」）

## Completion Criteria

- ArchCheck の結果（違反、循環、警告の件数と終了コード）を JOURNAL に書く。循環は0件、純粋核の違反は0件である
- BranchCoverageCheck の結果（変えた行の分岐の数、通った数、割合、終了コード）を、パッケージごとに JOURNAL に書く
- AGENTS.md の検証コマンドの表のコマンドをそのまま実行して、記録した結果と一致する
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
