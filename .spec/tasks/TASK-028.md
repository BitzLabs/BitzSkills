---
id: "TASK-028"
title: "依存の向きと循環と変えた関数の複雑度を検査する ArchCheck を作る"
status: "open"
relations: {"addresses": ["REQ-008:AC-01", "REQ-008:AC-02", "REQ-008:AC-03", "REQ-008:AC-04", "REQ-008:AC-05", "REQ-008:AC-06", "REQ-008:AC-07", "REQ-008:AC-08", "REQ-008:AC-09", "REQ-008:AC-10", "REQ-008:AC-11", "REQ-008:AC-12"]}
changes: ["tests/tools/arch_check.py", "tests/tools/changed_lines.py", "tests/tools/arch-config.json", "tests/tools/test_arch_check.py", "tests/tools/test_changed_lines.py", ".spec/requirements/REQ-008.md", ".spec/bitz.yaml", ".github/workflows/ci.yml", "tests/tools/test_repo_wiring.py", "AGENTS.md", ".spec/extensions/bitz-sdd/TASK-028/", ".spec/extensions/bitz-quality/TASK-028/"]
x-plan: PLAN-004
x-phase: P3
x-risk: Q2
---

# TASK-028 依存の向きと循環と変えた関数の複雑度を検査する ArchCheck を作る

## Objective

REQ-008 の ArchCheck の句（AC-01〜12）を満たす検査を `tests/tools/arch_check.py` に作る。
REQ-008 の語（設定、パッケージ、モジュールの名前、検査の対象のファイル、変えた行、関数の範囲、import、import の辺、循環）は、BranchCoverageCheck（TASK-030）と共有するので、
`tests/tools/changed_lines.py` に置く。

- 実行の形: `uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base <基準版> --config tests/tools/arch-config.json`
- 設定 `tests/tools/arch-config.json` には、パッケージごとに、名前、リポジトリのルートからのディレクトリ、純粋核のモジュール、循環の例外（モジュールの名前の配列の配列）を書く。
  純粋核には、PLAN-004 の決めたこと「純粋核のモジュール（2026-12-21）」の `bitz` の20件と `bitz_sdd` の3件を書き、循環の例外は空にする（ADR-106）。
  このうち `bitz.execfile` は、コードを確かめ直した結果、2026-12-21 に利用者が純粋核から外した（PLAN-004 の決めたこと）。設定には `bitz` の19件を書く
- 純粋核の各モジュールに I/O の呼び出しがないことを、設定に書く前にコードで確かめ直す。合わないモジュールがあれば、設定を変えずに司令塔へ報告する
- 試験は Git と ruff を子のプロセスとして起動するので、`tests/unit/` に置かず、`tests/tools/` に置く（REQ-008 の Verification）
- 試験を実行するコマンド `tools-arch` を `.spec/bitz.yaml` に加える（`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py {tests}`）。
  CI の「UnitRunner と配線の試験」の手順と AGENTS.md の検証コマンドの行も、`tests/tools/` の試験が ruff と coverage を使えるように改める。ArchCheck の実行の形も AGENTS.md の検証コマンドの表に書く
- この TASK の時点では、パッケージ`bitz`の既存の2つの循環が残るので、このリポジトリで実行すると終了コード1になる。取り除くのは TASK-029

## Completion Criteria

- REQ-008 の AC-01〜12 が、小さな合成のパッケージと Git の履歴を使う試験で確かめてあり、`tests` に登録してある（REQ-008 の Verification の境界と端の場合を含む）
- import の辺の規則で、相対と絶対の形、`from P import x` の `x` がモジュールの場合とそうでない場合、`TYPE_CHECKING` の単純な形と複合の条件、暗黙の親の `__init__.py` への辺を張らないことを確かめてある
- このリポジトリで実行し、循環が `{bitz.config, bitz.discovery, bitz.index_inputs}` と `{bitz.cli, bitz.writecontent, bitz.writeops}` の2件だけで、純粋核の違反が0件であることを JOURNAL に書く
- AGENTS.md の検証コマンドをそのまま実行して、すべて成功する
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
