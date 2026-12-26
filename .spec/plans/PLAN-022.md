---
id: PLAN-022
title: "品質証拠の「今も有効」再確認記録を bitz-sdd と bitz-quality に加える（提案50 W3）"
status: done
relations:
  related:
    - REQ-031
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-031, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で REQ-031・PLAN-022・TASK-065・TASK-066 に重大な指摘が残っていないことを確かめた"
    passed:
      commit: "f42a5557ede6085f7b38bdb0bdb3b0f8b5b38461"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-031・PLAN-022・TASK-065・TASK-066 に重大な指摘が残っていないことを確かめた"
          result: "独立レビュー回1（major 5件・minor 2件）をすべて修正し、新しい担当による回2で PASS（critical 0・major 0・minor 3・info 1）を確認した。回2の minor 3件・info 1件も REQ-031 へ反映済み（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の sdd-extension 章に REQ-031 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "規範・スキーマ・fixture・実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "隔離クローン上で quality_doc.py revalidate-evidence を実行し、stale となった品質証拠が bitz-sdd plan status で passed へ回復し、その後の再変更で再び stale になることを確かめた"
    passed:
      commit: "57a7cea68f934b778b7cabcfbe6919075d99b009"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "隔離クローン上で quality_doc.py revalidate-evidence を実行し、stale となった品質証拠が bitz-sdd plan status で passed へ回復し、その後の再変更で再び stale になることを確かめた"
          result: "隔離クローン上で quality_doc.py revalidate-evidence を実行し、stale となった品質証拠が bitz-sdd plan status で passed へ回復し、その後の C2 変更で再び stale になることを確かめた（live-check.md に記録。sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/requirements/REQ-031.md、tests/bitz-sdd/test_evidence_revalidation.py、tests/skills/test_quality_contracts.py、ほか 3 件）: REQ-031 の AC-01〜AC-07 に新規試験 test_evidence_revalidation.py（unit/integration）と test_quality_{contracts,doc_core,doc_cli}.py の試験を追加・登録し、test_quality_contracts.py の PYTHONPATH 既定値を補っただけで、既存の検査は弱めていない"
---

# PLAN-022 品質証拠の「今も有効」再確認記録を bitz-sdd と bitz-quality に加える（提案50 W3）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W3 を実装する（`REQ-031`）。
`quality-review.schema.json` の `collectedEvidence[]` に任意の再確認記録 `revalidated` を追加し、`bitz-sdd`（`0.19.0`）の古さ判定で安全条件を検証したうえで「今も有効」として扱えるようにし、`quality_doc.py` の補助コマンドと `quality-review` スキル正本の記述を整える。

## 非目標

- `verify` 記録（`.spec/extensions/bitz-sdd/<TASK-ID>/observations/verify-*.json`）に対する再確認機能（テストは再実行して新しい `record verify` を採る前提を維持する）
- `.agents/skills/` および `.agents/schemas/` の固定した複製更新（提案48 §7 により別 TASK とする）
- `review.json` の元の `subjectCommit`・`source`・`sha256` の自動書換え

## 決めたこと（2026-12-26、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | 記録の形 | `review.json` の `collectedEvidence[]` に任意の `revalidated`（`commit`, `by`, `at`, `reason`, `checkedPaths`）を追加し、元の `subjectCommit`・`sha256` は書き換えない | 既存 `review.json`・`validate_quality.py` と 100% 後方互換を保ちつつ、元のレビューと再確認を明確に区別できる |
| 2 | 安全条件 | `subjectCommit` が `revalidated.commit` の祖先、`relations.addresses` 不変、`subjectCommit..revalidated.commit` の関係変更パスを `checkedPaths` が全件網羅、`revalidated.commit` 以降に変更なし、のすべてを要求する | 未確認の変更や要求変更を「今も有効」で握りつぶす抜け道を機械的に塞ぐ |
| 3 | 補助とスキル | `quality_doc.py` に `revalidate-evidence` を追加し、`plugins/bitz-quality/skills/quality-review/SKILL.md`（正本）へ使い分けを追記する | 手書きミスを防ぎつつ、全面再レビューとの使い分けを明確にする |

## 進め方

- **ADR**: 起こさない。ADR-091・ADR-108 の範囲の中で、既存の品質証拠スキーマと `08_plan_status.md` §3.2 を後方互換に拡張する。
- **P1**: `REQ-031`・`PLAN-022`・`TASK-065`・`TASK-066` を独立に検分し、利用者が承認する。承認と同じ作業で `REQ-031` を `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章へ加え、`PLAN-022` を `active` にし、`bitz-sdd doc build` で生成し直す。
- **P2**: 規範とスキーマは司令塔、受入れ fixture と `plan_reference.py` 更新は `fixture-author`（`TASK-065`）、`bitz-sdd`・`bitz-quality` 実装と単体・結合試験は `implementer`（`TASK-066`）が受け持つ。2 つの TASK は 1 つの PR で統合する。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
