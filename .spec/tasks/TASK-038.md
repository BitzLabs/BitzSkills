---
id: "TASK-038"
title: "2つの検査が想定外の例外で終了コード2で終わるようにする"
status: "done"
relations: {"addresses": ["REQ-008:AC-21", "REQ-008:AC-22"]}
changes: ["tests/tools/arch_check.py", "tests/tools/branch_coverage_check.py", "tests/tools/changed_lines.py", "tests/tools/test_arch_check.py", "tests/tools/test_branch_coverage_check.py", "tests/tools/test_changed_lines.py", ".spec/requirements/REQ-008.md", ".spec/extensions/bitz-sdd/TASK-038/", ".spec/extensions/bitz-quality/TASK-038/"]
x-plan: PLAN-009
x-phase: P2
x-risk: Q2
---

# TASK-038 2つの検査が想定外の例外で終了コード2で終わるようにする

## Objective

ArchCheck と BranchCoverageCheck が、想定外の例外（REQ-008 の語）を違反や閾値割れと区別できる終了コード2で終わるようにする。

- 例外の型と文、起きたファイルと行の番号を標準エラー出力に書く。集計の行は書かない
- `--help` は終了コード0のままにする。利用者の中断と `SystemExit` は捕まえない
- 今の異常の扱い（理由と、求められる違反の報告）は変えない

## Completion Criteria

- 検査の途中の関数を例外を起こすものに差し替えた試験が、2つの道具のそれぞれにあり、REQ-008 の `tests` に AC-21 と AC-22 を登録してある
- 例外を捕まえる処理を外した写しで、加えた試験が失敗する
- REQ-008 の変更で AC-11、AC-12、AC-17〜19 に書き加えた理由のそれぞれに、終了コード2を確かめる試験がある（足りないものは加える）
- UnitRunner と配線の試験（AGENTS.md の検証コマンド）が通り、このリポジトリでの2つの検査の結果が変更の前と同じである
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
