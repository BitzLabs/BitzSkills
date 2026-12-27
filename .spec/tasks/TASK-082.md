---
id: "TASK-082"
title: "番号の空きと重なりを確かめる ids を bitz-sdd（0.22.0）に実装し試験・検証を完了する"
status: "done"
relations:
  addresses: [REQ-034:AC-01, REQ-034:AC-02, REQ-034:AC-03, REQ-034:AC-04, REQ-034:AC-05, REQ-034:AC-06, REQ-034:AC-07, REQ-034:AC-08, REQ-034:AC-09, REQ-034:AC-10, REQ-034:AC-11, REQ-034:AC-12]
  requires:
    - TASK-081
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-034.md"
  - ".spec/extensions/bitz-sdd/TASK-082/"
  - ".spec/extensions/bitz-quality/TASK-082/"
x-plan: PLAN-028
x-phase: P2
x-risk: Q2
---

# TASK-082 番号の空きと重なりを確かめる ids を bitz-sdd（0.22.0）に実装し試験・検証を完了する

## Objective

`TASK-081` で確定した規範、スキーマ、fixture に沿って、`bitz-sdd ids next` と `bitz-sdd ids check` を実装する。

構造メモ:

- 責務: 新設の純粋核 `bitz_sdd.ids_rules` は、場所ごとのファイルのパスの一覧と、場所ごとの merge base にある ID の集合を受け取り、文書の ID、最大の番号、連続した ID、加えた ID、重なりを求める。新設の外殻 `bitz_sdd.ids` は、場所の一覧、ファイルの一覧、merge base を Git とファイルシステムから集め、結果と診断を組み立てる。
- 境界: `bitz_sdd.ids_rules` は標準ライブラリ（I/O を除く）だけに依存し、`tests/tools/arch-config.json` の `pureCore` に登録する。Git の起動は既存の `gitutil` に置く。
- 試験の層: AC-01〜AC-06 の判定は `unit` 層（`tests/unit/bitz-sdd/test_ids_rules.py`）、ブランチとワークツリーを使う場面と AC-07〜AC-12 は `integration` 層（`tests/bitz-sdd/test_ids.py`）と受入れ fixture で確かめる。

## Completion Criteria

- 受入れ fixture が全件一致し、`REQ-034` の `tests` に登録した試験で `bitz-sdd record verify` が `passed` になる。
- `TASK-074` の重なりの場面と、統合先に同じ番号が先に入った場面を再現する試験がある。
- ArchCheck の違反が0件で、変えた行の分岐を計測し、通っていない分岐を説明している。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
