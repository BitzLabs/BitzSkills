---
id: "TASK-040"
title: "2つの検査を CI の手順に加える"
status: "open"
relations: {"addresses": ["REQ-013:AC-01", "REQ-013:AC-02", "REQ-013:AC-03", "REQ-013:AC-04", "REQ-013:AC-05", "REQ-013:AC-06", "REQ-013:AC-07"], "requires": ["TASK-038"]}
changes: [".github/workflows/ci.yml", "tests/tools/test_repo_wiring.py", "AGENTS.md", ".spec/requirements/REQ-013.md", ".spec/extensions/bitz-sdd/TASK-040/", ".spec/extensions/bitz-quality/TASK-040/"]
x-plan: PLAN-009
x-phase: P2
x-risk: Q2
---

# TASK-040 2つの検査を CI の手順に加える

## Objective

`.github/workflows/ci.yml` のジョブ `core-unit` に、ArchCheck、分岐カバレッジのデータの採取、BranchCoverageCheck を実行する手順を加える（REQ-013）。手順の形は PLAN-009 の「進め方」の「CI の手順」に従う。

- ジョブの最後に1つの手順として置き、それぞれの終了コードを控えて最後にまとめて判定する
- チェックアウトで履歴をすべて取得する（`fetch-depth: 0`）
- 今の UnitRunner の手順は変えない。`test_repo_wiring.py` の REQ-007 AC-12 の試験は、データを採る手順を分けて数えるように改め、弱めない
- ruff は 0.17.8、coverage は 7.18.0 に固定する（REQ-008）

## Completion Criteria

- 手順のシェルを取り出して合成のリポジトリに当てる試験で、違反なし、ArchCheck の違反、異常（終了コード2）、データを採る試験の失敗、両方の失敗のそれぞれの結果と、実行された検査を確かめている
- 起動の種類（PR、push、定期、手動）ごとの基準版を確かめる試験がある
- AC-01〜07 を REQ-013 の `tests` に登録してある
- 試験が、手順を欠いた写し、終了コードを捨てる写し、基準版を取り違える写しで失敗する
- AGENTS.md の CI の説明を、検査を実行する形に改めてある
- PR の CI のログで、2つの検査が動き、基準版がマージコミットの1番目の親であることを確かめて JOURNAL に書いてある
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
