---
id: "TASK-062"
title: "bitz-sdd lint に --only-new-warnings を実装する"
status: "done"
relations:
  addresses:
    - REQ-029:AC-01
    - REQ-029:AC-02
    - REQ-029:AC-03
    - REQ-029:AC-04
    - REQ-029:AC-05
    - REQ-029:AC-06
  requires:
    - TASK-061
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-029.md"
  - ".spec/extensions/bitz-sdd/TASK-062/"
  - ".spec/extensions/bitz-quality/TASK-062/"
x-plan: PLAN-020
x-phase: P2
x-risk: Q2
---

# TASK-062 bitz-sdd lint に --only-new-warnings を実装する

## Objective

`TASK-061` の規範と受入れ fixture に従い、`bitz-sdd lint --only-new-warnings` を実装し、版を `0.17.0` にする。純粋核・結合試験を追加して `REQ-029` の `tests` に登録し、`plugins/bitz-sdd/README.md` に使い方を追記する。

## 構造メモ

- 責務: 新しい純粋核モジュール `plugins/bitz-sdd/src/bitz_sdd/lint_diff.py` は、現行診断リストと基準版既存在警告リストを受け取り、`error`・`info`・常に残す警告（基準版固有警告およびファイルシステム構造依存警告 8 種）を保持したうえで、構造キー `key`（`GLOSSARY-FORBID-TERM` は `(matchedWord, termId)`、その他は空）による 2 段階相殺（`(path, line, code, key)` 完全一致 → `(path, code, key)` 行番号昇順一致）で増えた警告だけを残す絞り込みを担う。基準版スナップショットへの `.spec/glossary/` 読込み、基準版設定（`snapshot.config`）と基準版 Core 文書フロントマターの `relations.supersedes` を使った既存在警告（`REQ-029` 所定の文書内容系 11 種）の収集、および CLI 引数解析は外殻（`basever.py`・`lint.py`・`cli.py`）に置く。
- 境界: 純粋核 `lint_diff.py` は標準ライブラリと `diagnostics.Diagnostic` 等のデータ型のみを受け取り、Git・ファイル・Core の I/O を一切行わない。`tests/tools/arch-config.json` の `bitz_sdd.pureCore` に `bitz_sdd.lint_diff` を追加する。
- 試験の層: `AC-02`・`AC-03`・`AC-04` の相殺・保持ロジックは `unit`（`tests/unit/bitz-sdd/test_lint_diff.py`、`UnitRunner`）、`AC-01`・`AC-05`・`AC-06` および実 Git リポジトリでの `HEAD` 既定・`--base` 指定・用語集追加・行ずれ非検出は `integration`（`tests/bitz-sdd/test_lint_diff.py`）、コマンド全体は `conformance`（`fixtures/bitz-sdd/`）、依存の向きと分岐カバレッジは `arch`（`ArchCheck`・`BranchCoverageCheck`）で確かめる。

## Completion Criteria

- `bitz-sdd` の `unit`（`UnitRunner`）と `integration` 試験、および `fixtures/bitz-sdd/run_fixtures.py` 全件（`--hash-seed` 変更含む）が通過する
- `ArchCheck` に違反がなく、`BranchCoverageCheck` の結果を記録している
- このリポジトリ自身で `bitz-sdd lint --only-new-warnings` を隔離確認した結果を記録している
- `record verify` が通過し、品質計画（`plan.json`）・証拠・独立品質レビュー（`review.json`）が `.spec/extensions/bitz-quality/TASK-062/` に記録されている
