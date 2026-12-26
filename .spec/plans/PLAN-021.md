---
id: PLAN-021
title: "bitz-sdd に TASK 完了処理をまとめる task done コマンドを加える（提案50 W5）"
status: done
relations:
  related:
    - REQ-030
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-030, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で REQ-030・PLAN-021・TASK-063・TASK-064 に重大な指摘が残っていないことを確かめた"
    passed:
      commit: "2e1d15d0f4fc2f0352eda7a8d26aae751729d314"
      at: "2026-12-25"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-030・PLAN-021・TASK-063・TASK-064 に重大な指摘が残っていないことを確かめた"
          result: "独立レビュー回1〜回3の指摘をすべて反映し、新しい担当による回4で PASS（critical 0・major 0・minor 0・info 0）を確認した（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の sdd-extension 章に REQ-030 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "規範・fixture・実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "隔離クローン上で bitz-sdd task done の --dry-run および本実行を行い、TASK の done 変更・docs 再生成・lint 確認が一括で完了することを確かめた"
    passed:
      commit: "476bd9f789ab954629f97dd276d4fb249f5541de"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "隔離クローン上で bitz-sdd task done の --dry-run および本実行を行い、TASK の done 変更・docs 再生成・lint 確認が一括で完了することを確かめた"
          result: "隔離クローン上で bitz-sdd task done TASK-064 の --dry-run および本実行を行い、done 変更・docs 再生成・lint 確認が一括完了することを確かめ、実ブランチの TASK-064 完了でも同じ動作を確認した（live-check.md に記録。sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/requirements/REQ-030.md、tests/bitz-sdd/test_task_done.py、tests/unit/bitz-sdd/test_task_done_core.py）: REQ-030 の AC-01〜AC-07 に新規試験 test_task_done_core.py（unit）と test_task_done.py（integration）を追加・登録しただけで、既存の検査は弱めていない"
---

# PLAN-021 bitz-sdd に TASK 完了処理をまとめる task done コマンドを加える（提案50 W5）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W5 を実装する（`REQ-030`）。
`bitz-sdd` に `task done <TASK-ID>...` コマンドを追加し（`0.18.0`）、Core 公開 CLI 経由の `done` 変更、必要に応じた `doc build`、および `lint`（内部の `bitz check --full` を含む）を 1 コマンドで安全に実行できるようにする。

## 非目標

- `record verify`（テスト実行）・`journal add`（経過記録）・`git commit` の自動実行
- 複合ワークスペースへの対応（単一ワークスペースのみ対象）
- `--by` 等の人名確認フラグの追加（Core の `bitz status` 契約に合わせ、`--dry-run` と運用・スキル側の承認確認で担保する）
- 途中失敗時の自動ロールバック（`bitz-sdd` が Core の仕様文書を直接書き戻さない原則を維持する）
- `.agents/skills/` の複製更新（提案48 §7 により別 TASK とする）

## 決めたこと（2026-12-25、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | コマンド構文 | `bitz-sdd task done <TASK-ID>... [--base <リビジョン>] [--only-new-warnings] [--dry-run] [--no-doc-build] [--workspace <パス>] [--format json|text]` | 既存の 2 語コマンド体系と揃え、複数 TASK を 1 回でまとめて完了できるようにする |
| 2 | 含める処理 | 全件事前検証（`bitz status --dry-run`）→ Core 経由で `done` 変更 → 条件付き `doc build` → `lint`（`--base`・`--only-new-warnings` 引き継ぎ） | 事前検証で原子的停止を保ちつつ、Core 仕様文書を拡張が直接書き換えない原則と `docs/` を勝手に作らない安全性を両立する |
| 3 | 人手承認の扱い | `--by` は設けず `--dry-run` と運用・スキル側の承認確認で担保する | `bitz status` は人名フィールドを持たず、Core の設計と一貫する |

## 進め方

- **ADR**: 起こさない。ADR-091 の範囲の中で、Core 公開 CLI と既存の `doc build`・`lint` を束ねるコマンドを追加する。
- **P1**: `REQ-030`・`PLAN-021`・`TASK-063`・`TASK-064` を独立に検分し、利用者が承認する。承認と同じ作業で `REQ-030` を `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章へ加え、`PLAN-021` を `active` にし、`bitz-sdd doc build` で生成し直す。
- **P2**: 規範とスキーマは司令塔、受入れ fixture は `fixture-author`（`TASK-063`）、実装と単体・結合試験は `implementer`（`TASK-064`）が受け持つ。2 つの TASK は 1 つの PR で統合する（fixture は実装まで通らないため）。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
