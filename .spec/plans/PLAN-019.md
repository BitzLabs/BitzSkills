---
id: PLAN-019
title: "plan.json と review.json のひな形生成・Core 結果取込み・証拠ハッシュ記入スクリプトを作る（提案50 W4）"
status: active
relations:
  related:
    - REQ-028
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-028, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で REQ-028・PLAN-019・TASK-060 に重大な指摘が残っていないことを確かめた"
    passed:
      commit: "f42dd6ee55a0d936d59dbceed9a53be7bf59490b"
      at: "2026-12-25"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-028・PLAN-019・TASK-060 に重大な指摘が残っていないことを確かめた"
          result: "独立レビュー回1（major 3 件）をすべて修正し、新しい担当による回2で PASS（critical 0・major 0・minor 1・info 1）を確認した（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の skills 章に REQ-028 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "実装と検証"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "既存の TASK-058 の一次資料を隔離環境へ写し、init-plan・init-review・add-core・update-evidence で生成・更新した文書が validate_quality.py を通過し、SHA-256 と rawResult が一次資料と一致することを確かめた"
    passed:
      commit: "bbad52bb88f9122b033f99f0d1b7a25d13c241fc"
      at: "2026-12-25"
      by: "Hide"
      manual:
        - condition: "既存の TASK-058 の一次資料を隔離環境へ写し、init-plan・init-review・add-core・update-evidence で生成・更新した文書が validate_quality.py を通過し、SHA-256 と rawResult が一次資料と一致することを確かめた"
          result: "隔離環境で TASK-058 の一次資料に対して init-plan・init-review・add-core・update-evidence を実行し、validate_quality.py valid と SHA-256・rawResult の完全一致を確認済み（live-check.md および独立レビューで再現済み。sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/requirements/REQ-028.md、tests/skills/test_quality_doc_cli.py、tests/skills/test_quality_doc_core.py）: REQ-028 の AC-01〜AC-08 に新規試験 test_quality_doc_core.py と test_quality_doc_cli.py を追加・登録しただけで、既存の検査は弱めていない"
---

# PLAN-019 plan.json と review.json のひな形生成・Core 結果取込み・証拠ハッシュ記入スクリプトを作る（提案50 W4）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W4 を実装する（`REQ-028`）。
`plugins/bitz-quality/scripts/` 配下にスタンドアロン CLI スクリプト `quality_doc.py`（純粋核 `quality_core.py`）を追加し、`plan.json` と `review.json` のひな形生成、Core 出力の取込み、証拠ファイルの SHA-256 ハッシュ記入を安全に行えるようにする。

## 非目標

- `plugins/bitz-quality/` の uv プロジェクト化や installable CLI 化（利用者の決定により、既存の `validate_quality.py` と同じスタンドアロンスクリプト配置とする）
- `bitz-sdd` へのサブコマンド統合
- 品質の合否判定や `decision: "ready"` の自動設定
- `.agents/skills/` の複製更新（提案48 §7 により別 TASK とする）
- `validate_quality.py` や `schemas/*.json` の既存契約の変更

## 決めたこと（2026-12-25、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | 道具の配置・形態 | `plugins/bitz-quality/scripts/` 配下のスタンドアロン CLI スクリプト | 既存の `validate_quality.py` と配置・実行前提を揃え、uv プロジェクト化や配布形態の変更を広げない |
| 2 | 着手順序 | 提案50 W2 を先に完了させてから W4 の REQ・PLAN 草案に着手する | 1 PR = 1 関心事を保ち、W2 の CI 改善を先に確定させる |

## 進め方

- **ADR**: 起こさない。既存の `plugins/bitz-quality/scripts/` の枠内で、既存契約を変えずに補助スクリプトを追加する。
- **P1**: `REQ-028`・`PLAN-019`・`TASK-060` を独立に検分し、利用者が承認する。承認と同じ作業で、`REQ-028` を `.spec/extensions/bitz-doc.yaml` の `skills` 章へ加え、`PLAN-019` を `active` にし、`bitz-sdd doc build` で生成し直す。
- **P2（`TASK-060`、Q2）**: 品質計画（`plan.json`）を作成したうえで、純粋核（`quality_core.py`）と外殻 CLI（`quality_doc.py`）および試験（`tests/skills/test_quality_doc_core.py`・`test_quality_doc_cli.py`）を実装し、`plugins/bitz-quality/README.md` に使い方を追記する。既存の `tests/skills` 実行（CI の必須チェック「スキル評価契約の監査」および `.spec/bitz.yaml` の `skills` コマンド）で全件検証し、`record verify` と独立品質レビュー（`review.json`）を記録する。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
