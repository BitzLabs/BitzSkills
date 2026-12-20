---
id: "TASK-016"
title: "unit の層の試験を遮断して実行する UnitRunner を作る"
status: "open"
relations: {"addresses": ["REQ-007:AC-01", "REQ-007:AC-02", "REQ-007:AC-03", "REQ-007:AC-04", "REQ-007:AC-05", "REQ-007:AC-06", "REQ-007:AC-07", "REQ-007:AC-08", "REQ-007:AC-09", "REQ-007:AC-10", "REQ-007:AC-11", "REQ-007:AC-15"]}
changes: ["tests/tools/unit_runner.py", "tests/tools/test_unit_runner.py", ".spec/requirements/REQ-007.md", ".spec/extensions/bitz-sdd/TASK-016/", ".spec/extensions/bitz-quality/TASK-016/"]
x-plan: PLAN-004
x-phase: P2
x-risk: Q2
---

# TASK-016 unit の層の試験を遮断して実行する UnitRunner を作る

## Objective

REQ-007 の UnitRunner の句（AC-01〜11、AC-15）を満たす実行器を `tests/tools/unit_runner.py` に作る。標準ライブラリだけで書き、`bitz-core` と `bitz-sdd` のどちらの環境でも
`uv run --project <プロジェクト> python tests/tools/unit_runner.py <試験ファイル>...` で動くようにする。
UnitRunner 自身の試験は、UnitRunner を子のプロセスとして起動するので `tests/unit/` に置かず、`tests/tools/test_unit_runner.py` に置く。

## Completion Criteria

- 遮断の期間に AC-01 と AC-02 の呼び出しをすると、プロセスの起動も接続も名前の解決もせずに、`OSError` の派生でない例外を送出する
- 例外を捕まえる試験、捕まえてから skip する試験、expectedFailure の試験、読み込みと `setUpModule`・`setUpClass` で呼ぶ試験を、AC-03 と AC-04 のとおりに失敗かエラーに数える
- 0.5秒を超える試験と、1回の実行の合計が5秒を超える場合に、標準エラー出力へ警告を書き、警告だけでは終了コードを変えない
- 終了コードが AC-08〜11、AC-15 のとおりになる（成功、失敗、存在しないファイル、読み込みの例外、0件のファイル、ファイルの指定なし）
- REQ-007 の AC-01〜11 と AC-15 が、`tests/tools/test_unit_runner.py` として `tests` に登録してあり、`bitz verify --dry-run` に現れる
- `quality-plan` の計画と、作業者と別の担当による `quality-review` のレビューが記録してある
