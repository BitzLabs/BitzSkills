---
id: "TASK-030"
title: "変えた行のコードの分岐カバレッジを測る BranchCoverageCheck を作る"
status: "open"
relations: {"addresses": ["REQ-008:AC-13", "REQ-008:AC-14", "REQ-008:AC-15", "REQ-008:AC-16", "REQ-008:AC-17", "REQ-008:AC-18", "REQ-008:AC-19", "REQ-008:AC-20"], "requires": ["TASK-028"]}
changes: ["tests/tools/branch_coverage_check.py", "tests/tools/changed_lines.py", "tests/tools/test_branch_coverage_check.py", "tests/tools/test_changed_lines.py", ".spec/requirements/REQ-008.md", "AGENTS.md", ".spec/extensions/bitz-sdd/TASK-030/", ".spec/extensions/bitz-quality/TASK-030/"]
x-plan: PLAN-004
x-phase: P3
x-risk: Q2
---

# TASK-030 変えた行のコードの分岐カバレッジを測る BranchCoverageCheck を作る

## Objective

REQ-008 の BranchCoverageCheck の句（AC-13〜20）を満たす検査を `tests/tools/branch_coverage_check.py` に作る。設定と変えた行の求め方は、TASK-028 の `tests/tools/changed_lines.py` を使う。

- 実行の形: `uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base <基準版> --config tests/tools/arch-config.json --data <データのファイル> [--threshold <0〜100>]`
- 分岐の組は、coverage 7.18.0 の解析が数える組から求める（REQ-008 の「変えた行の分岐」）。データの分岐の記録の有無と coverage の版は、データのファイルのメタ情報で判定する
- 作業ツリーと違うソースで記録した古いデータを検出するかは、この TASK の設計で決め、決めた内容を JOURNAL に書く（REQ-008 の Verification）
- 試験は Git を子のプロセスとして起動するので、`tests/unit/` に置かず、`tests/tools/` に置く
- 実行の形と、分岐カバレッジのデータの採り方（unit の層の試験を `coverage run --branch` の下で UnitRunner で実行する）を、AGENTS.md の検証コマンドの表に書く

## Completion Criteria

- REQ-008 の AC-13〜20 が、小さな合成のパッケージと Git の履歴と coverage のデータを使う試験で確かめてあり、`tests` に登録してある
- 閾値ちょうど、分岐がない場合、`elif` と `case` の節のヘッダーの行を変えた場合、複数の行にわたる条件を確かめてある
- AGENTS.md の検証コマンドをそのまま実行して、すべて成功する
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
