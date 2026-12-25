---
id: "TASK-064"
title: "bitz-sdd に task done コマンドを実装する"
status: "done"
relations:
  addresses:
    - REQ-030:AC-01
    - REQ-030:AC-02
    - REQ-030:AC-03
    - REQ-030:AC-04
    - REQ-030:AC-05
    - REQ-030:AC-06
    - REQ-030:AC-07
  requires:
    - TASK-063
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-030.md"
  - ".spec/extensions/bitz-sdd/TASK-064/"
  - ".spec/extensions/bitz-quality/TASK-064/"
x-plan: PLAN-021
x-phase: P2
x-risk: Q2
---

# TASK-064 bitz-sdd に task done コマンドを実装する

## Objective

`TASK-063` の規範・スキーマ・受入れ fixture に従い、`bitz-sdd task done` コマンドを実装し、版を `0.18.0` にする。純粋核・結合試験を追加して `REQ-030` の `tests` に登録し、`plugins/bitz-sdd/README.md` に使い方を追記する。

## 構造メモ

- 責務: 新規純粋核モジュール `plugins/bitz-sdd/src/bitz_sdd/task_done_core.py` は、各工程の実行結果（事前検証・状態変更・ドキュメント再生成の要否判定と結果・最終確認の結果）を受け取り、全体の `status`・終了コード・集約診断・`task-done-result.schema.json` 準拠の結果オブジェクトを決定論的に組み立てる責務を担う（`.spec/extensions` 単体がシンボリックリンクでも `.spec/extensions/bitz-doc.yaml` が不在なら `doc build` を `skipped` とする）。外殻 `plugins/bitz-sdd/src/bitz_sdd/task_done.py` および `cli.py`・`schemas.py` は、引数解析、単一ワークスペース決定、`bitz doctor`・`bitz status` サブプロセスの実行、`.spec/extensions`・`.spec/extensions/bitz-doc.yaml`・`docs`・`docs/.bitz-doc-manifest.json` のファイルシステム種別（不在・通常ファイル・ディレクトリ・シンボリックリンク）の取得、`doc build` および `lint` の呼出しを担う。
- 境界: 純粋核 `task_done_core.py` は各工程の実行結果（事前検証・状態変更・`doc build` 判定/結果・`lint` 結果のデータ構造）を受け取り、集約結果オブジェクトと終了コードを返す。標準ライブラリおよび `bitz_sdd`（`__version__` 等、`pureCore` に列挙済みの要素）とモジュール内定義の軽量データ型のみに依存し（外殻に属する `bitz_sdd.diagnostics`・`bitz_sdd.schemas` を import しない）、ファイル・Git・Core の I/O を一切行わない。すべての入出力は外殻（`task_done.py`・`cli.py`）に置く。`tests/tools/arch-config.json` の `bitz_sdd.pureCore` に `bitz_sdd.task_done_core` を追加する。
- 試験の層: `AC-02`・`AC-03`・`AC-04`・`AC-05`・`AC-06`・`AC-07` の工程結果集約・途中失敗時の状態決定・`--dry-run` 時の `planned`/`skipped` 判定・決定論的結果構築は `unit`（`tests/unit/bitz-sdd/test_task_done_core.py`、`UnitRunner`）、`AC-01`〜`AC-07` の実ワークスペースと Core CLI 連携（`--dry-run` 非変更、単一・複数 TASK 本実行、原子的事前停止、`--no-doc-build`、`--base`・`--only-new-warnings` 引き継ぎ、途中失敗非ロールバック）は `integration`（`tests/bitz-sdd/test_task_done.py`）、コマンド全体は `conformance`（`fixtures/bitz-sdd/`）、依存の向きと分岐カバレッジは `arch`（`ArchCheck`・`BranchCoverageCheck`）で確かめる。

## Completion Criteria

- `bitz-sdd` の `unit`（`UnitRunner`）と `integration` 試験、および `fixtures/bitz-sdd/run_fixtures.py` 全件（`--hash-seed` 変更含む）が通過する
- `ArchCheck` に違反がなく、`BranchCoverageCheck` の結果を記録している
- 隔離クローン上で `bitz-sdd task done` の `--dry-run` および本実行を確かめた結果を記録している
- `record verify` が通過し、品質計画（`plan.json`）・証拠・独立品質レビュー（`review.json`）が `.spec/extensions/bitz-quality/TASK-064/` に記録されている
