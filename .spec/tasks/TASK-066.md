---
id: "TASK-066"
title: "品質証拠の再確認記録（revalidated）を bitz-sdd と bitz-quality に実装する"
status: "open"
relations:
  addresses:
    - REQ-031:AC-01
    - REQ-031:AC-02
    - REQ-031:AC-03
    - REQ-031:AC-04
    - REQ-031:AC-05
    - REQ-031:AC-06
    - REQ-031:AC-07
  requires:
    - TASK-065
changes:
  - "plugins/bitz-sdd/"
  - "plugins/bitz-quality/"
  - "fixtures/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/skills/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-031.md"
  - ".spec/extensions/bitz-sdd/TASK-066/"
  - ".spec/extensions/bitz-quality/TASK-066/"
x-plan: PLAN-022
x-phase: P2
x-risk: Q2
---

# TASK-066 品質証拠の再確認記録（revalidated）を bitz-sdd と bitz-quality に実装する

## Objective

`TASK-065` の規範・スキーマ・受入れ fixture に従い、`bitz-sdd`（`0.19.0`）の品質証拠古さ判定に `revalidated` 評価を実装し、`plugins/bitz-quality/scripts/validate_quality.py`・`quality_core.py`・`quality_doc.py`（`revalidate-evidence`）・`plugins/bitz-quality/README.md` および正本 `plugins/bitz-quality/skills/quality-review/SKILL.md` を更新する。単体・結合試験を追加して `REQ-031` の `tests` に登録する。

## 構造メモ

- 責務: 新規純粋核 `plugins/bitz-sdd/src/bitz_sdd/evidence_revalidation.py` は、`revalidated` 付き品質証拠の判定入力（`C0 != C1`・祖先関係、`C0`/`C1`/現行の `relations.addresses`、3 版の和集合に当たる `C0..C1` 変更パス集合、`revalidated.checkedPaths`、3 版の和集合に基づく `C1` 以降の古さ判定結果）から、集まっている（`stale=False`）・古い（`stale=True`）・判定できない（`stale=None`）と理由を決定論的に返す。外殻 `plan_eval.py`・`changes.py` は Git の祖先判定・木間差分・3 版の関係パス算出を担う。`bitz-quality` は純粋核 `quality_core.py` に `revalidate_evidence` と正規相対パス・実在日検証を置き、外殻 `quality_doc.py`・`validate_quality.py` が入出力と CLI を担う。
- 境界: 純粋核 `evidence_revalidation.py` は判定入力を受け取り、古さ判定結果（`stale: bool | None` と理由タプル）を返す。標準ライブラリ（I/O モジュール除く）・`bitz_sdd`（`pureCore` 列挙済み要素）・自前データ型のみに依存し（外殻の `diagnostics`・`schemas`・`changes` 等を import しない）、ファイル・Git・Core の I/O を一切行わない。入出力は外殻（`plan_eval.py`・`changes.py`）に置く。`tests/tools/arch-config.json` の `bitz_sdd.pureCore` に `"bitz_sdd.evidence_revalidation"` を追加する。
- 試験の層: `AC-03`・`AC-04`・`AC-07` の安全条件評価は `unit`（`tests/unit/bitz-sdd/test_evidence_revalidation.py`、`UnitRunner`）、実 Git での `plan status`・`plan next`・`plan pass`・`lint` と `AC-02`〜`AC-04`・`AC-07` は `integration`（`tests/bitz-sdd/test_evidence_revalidation.py`）、`AC-01`・`AC-05` のスキーマ・`validate_quality.py`・`quality_doc.py` は `tests/skills/test_quality_contracts.py`・`test_quality_doc_core.py`・`test_quality_doc_cli.py`、コマンド全体は `conformance`（`fixtures/bitz-sdd/`）、依存と分岐網羅は `arch`（`ArchCheck`・`BranchCoverageCheck`）で確かめる。

## Completion Criteria

- `bitz-sdd` の `unit`（`UnitRunner`）・`integration`・`tests/skills` 試験、および `fixtures/bitz-sdd/run_fixtures.py` 全件（`--hash-seed` 変更含む）が通過する
- `ArchCheck` に違反がなく、`BranchCoverageCheck` の結果を記録している
- 隔離クローン上で `quality_doc.py revalidate-evidence` と `bitz-sdd plan status` の回復・再変更検知を確かめた結果を記録している
- `record verify` が通過し、品質計画（`plan.json`）・証拠・独立品質レビュー（`review.json`）が `.spec/extensions/bitz-quality/TASK-066/` に記録されている
