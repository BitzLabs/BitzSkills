---
id: "TASK-140"
title: "bitz-sdd 受入れ fixture の toolVersion を {{toolVersion}} プレースホルダ照合へ移行する"
status: "done"
relations:
  addresses:
    - REQ-041:AC-01
    - REQ-041:AC-02
    - REQ-041:AC-03
    - REQ-041:AC-04
changes:
  - "plugins/bitz-sdd/spec/03_fixtureの形式.md"
  - "fixtures/bitz-sdd/"
  - "agents/release.md"
  - ".spec/requirements/REQ-041.md"
  - ".spec/extensions/bitz-sdd/TASK-140/"
  - ".spec/extensions/bitz-quality/TASK-140/"
x-plan: PLAN-033
x-phase: P1
x-risk: Q2
---

# TASK-140 bitz-sdd 受入れ fixture の toolVersion を {{toolVersion}} プレースホルダ照合へ移行する

## Objective

`REQ-041` に沿って、`fixtures/bitz-sdd/` の監査・実行道具と全 944 件の `expected.json` を `"{{toolVersion}}"` プレースホルダ照合へ移行し、動作変更のない版上げ時に 944 ファイルの一括書き換えを不要にする。

構造メモ:

- 責務: `fixtures/bitz-sdd/validate_fixtures.py` は `expected.json` の `result.toolVersion` が `"{{toolVersion}}"` であることを必須として直書き版を拒否し、スキーマ検証時のみ仮 semver へ置換する。`fixtures/bitz-sdd/run_fixtures.py` は起動時に 1 回 `--cli --version` から版文字列を取得・検証し、比較時に `expected["result"]["toolVersion"]` へ差し込んで厳密一致を検査する。
- 境界: `validate_fixtures.py`・`run_fixtures.py` は `bitz_sdd` を import しない独立道具（ADR-049/099）を維持する。版文字列の構文抽出・プレースホルダ置換の純粋ロジックと、CLI 起動（`subprocess.run`）の外殻を分けて実装する。
- 試験の層: `REQ-041:AC-01`〜`AC-04` の版抽出・不正出力拒否・直書き版拒否・不一致検出は `fixtures/bitz-sdd/tests/test_fixture_tools.py` で検証し、全ケースの静的監査（`validate_fixtures.py`）と受入れ実行（`run_fixtures.py --jobs 6`、および `--hash-seed` 変更）で結合検証する。

## Completion Criteria

- `plugins/bitz-sdd/spec/03_fixtureの形式.md`、`validate_fixtures.py`、`run_fixtures.py`、`test_fixture_tools.py`、`fixtures/bitz-sdd/cases/README.md`、`agents/release.md`、および 944 件の `expected.json` が更新され、`validate_fixtures.py` と `run_fixtures.py --jobs 6`（`--hash-seed` 変更含む）が全件通過する
- `REQ-041.md` の `tests` に試験を登録し、`bitz-sdd record verify TASK-140` が `passed` で記録されている
- 品質計画（`plan.json`）・不変所見ファイル（`round-<回>.md`）・独立品質レビュー（`review.json`）が #638 新運用に沿って記録され、`critical`・`major` が残っていない
