---
id: "TASK-060"
title: "bitz-quality に plan.json・review.json 補助スクリプト quality_doc.py を実装する"
status: "done"
relations:
  addresses:
    - REQ-028:AC-01
    - REQ-028:AC-02
    - REQ-028:AC-03
    - REQ-028:AC-04
    - REQ-028:AC-05
    - REQ-028:AC-06
    - REQ-028:AC-07
    - REQ-028:AC-08
changes:
  - "plugins/bitz-quality/scripts/quality_core.py"
  - "plugins/bitz-quality/scripts/quality_doc.py"
  - "plugins/bitz-quality/README.md"
  - "tests/skills/"
  - ".spec/requirements/REQ-028.md"
  - ".spec/extensions/bitz-sdd/TASK-060/"
  - ".spec/extensions/bitz-quality/TASK-060/"
x-plan: PLAN-019
x-phase: P2
x-risk: Q2
---

# TASK-060 bitz-quality に plan.json・review.json 補助スクリプト quality_doc.py を実装する

## Objective

`REQ-028`（`AC-01`〜`AC-08`）に従い、`plugins/bitz-quality/scripts/quality_core.py`（純粋核）と `plugins/bitz-quality/scripts/quality_doc.py`（外殻 CLI）を実装し、単体・結合試験を `tests/skills/` へ追加して `REQ-028` の `tests` へ登録する。`plugins/bitz-quality/README.md` に使い方を追記する。

## 構造メモ

- 責務: `quality_core.py` は `plan.json`・`review.json` のひな形構築、Core 観測レコードの構築と公開契約整合検査、証拠リスト更新（`missingEvidenceIds`・`qualityPlanPresent` 同期）、安全な相対パスの字句判定を担う。`quality_doc.py` は CLI 引数解析、実ファイル・シンボリックリンク検査、SHA-256 算出、原子的書き込み、`validate_quality.py` 連携、JSON 出力を担う。
- 境界: 純粋核 `quality_core.py` は標準ライブラリのみを使い、ファイル・環境・時刻・プロセス起動などの I/O を一切行わない。入力として辞書・文字列・バイト列（または計算済みハッシュ）を受け取り、更新後の辞書またはエラー一覧を返す。すべての I/O と終了コード決定は外殻 `quality_doc.py` に置く。
- 試験の層: `AC-01`〜`AC-04`・`AC-06` の純粋判定は `unit`（`tests/skills/test_quality_doc_core.py`、`UnitRunner` でも `skills` コマンドでも実行可能）、`AC-05`・`AC-06`・`AC-07` のファイル操作・シンボリックリンク拒否・原子的書き込み・`validate_quality.py` 連携は `integration`（`tests/skills/test_quality_doc_cli.py`）、`AC-08` は既存の `tests/skills/test_quality_contracts.py` で確かめる。`plugins/bitz-quality/scripts/` は `tests/tools/arch-config.json` の対象外のため、依存の向きと循環は直接読取りによる代わりの確認で記録し、純粋核の分岐は `coverage` または対応表で記録する。

## Completion Criteria

- `tests/skills/test_quality_doc_core.py`、`tests/skills/test_quality_doc_cli.py`、および既存の `tests/skills/test_*.py` がすべて通過する
- `UnitRunner` で `tests/skills/test_quality_doc_core.py` がプロセス起動・ソケット接続・名前解決の遮断下で通過する（ファイル I/O 非使用は直接読取りと単体試験で確認する）
- 既存の `TASK-058` の一次資料を使った隔離環境での実地確認（`init-plan`・`init-review`・`add-core`・`update-evidence` → `validate_quality.py` 通過）の結果を記録している
- `record verify` が通過し、品質計画（`plan.json`）、証拠、独立品質レビュー（`review.json`）が `.spec/extensions/bitz-quality/TASK-060/` に記録されている
