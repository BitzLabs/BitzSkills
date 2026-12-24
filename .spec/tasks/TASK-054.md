---
id: "TASK-054"
title: "決定記録 ADR 111 件の正本移管・decisions 章収録・用語集 ADR-108 昇格・検証試験の実装"
status: "done"
relations:
  addresses:
    - REQ-024:AC-01
    - REQ-024:AC-02
    - REQ-024:AC-03
    - REQ-024:AC-04
    - REQ-024:AC-05
  requires:
    - TECH-001
changes:
  - ".spec/decisions/"
  - ".spec/extensions/bitz-doc.yaml"
  - ".spec/glossary/10-flow.yaml"
  - ".spec/requirements/REQ-024.md"
  - ".spec/extensions/bitz-sdd/TASK-054/"
  - ".spec/extensions/bitz-quality/TASK-054/"
  - "tests/tools/test_self_adr_baseline_spec.py"
  - "tests/tools/test_self_tech_baseline_spec.py"
x-plan: PLAN-016
x-phase: P2
x-risk: Q2
---

# TASK-054 決定記録 ADR 111 件の正本移管・decisions 章収録・用語集 ADR-108 昇格・検証試験の実装

## Objective

承認済み `REQ-024`（AC-01〜AC-05）および `PLAN-016`（案 1B・2A・3A-1・4-1・5A・6A）に従い、旧決定記録 111 件の `.spec/decisions/` 移管・`decisions` 章収録・用語集 `ADR-108` 昇格・検証試験を実装する。

- `.spec/decisions/ADR-001.md`〜`ADR-111.md` を作成し、全 111 件の `## Decision` 配下に禁止語なしの `- [DECISION]` / `- [RATIONALE]` 要約タグ 2 行を追記（既存本文不変、`ADR-093` は 227 字以内・`ADR-048` は 34 字以上）。誤爆 5 ADR・6 行は `- ` → `* `、`ADR-107` H1 は `title` に揃える。初期は `accepted` 対象 100 件を `proposed`・11 件を `superseded` としてステージング配置（`TECH-020` §4 の `requires` 52 本制約のため承認前機械検証は隔離コピーで `accepted` 化プローブ実施）し、利用者承認後に 100 件を `accepted` へ遷移する。旧 `10_決定記録/` は無変更。
- `superseded` 9 件の既存切れリンク 55 件はリンク解除して旧文書名をテキスト保持し、残る相対リンクを読者向け統一形式（`04_適合fixture仕様.md` 全 15 件は `TECH-010.md`）へ変換し 3 階層リンク切れ 0 件とする。既存 `.spec/` 側 95 リンクは無変更。
- `.spec/extensions/bitz-doc.yaml` に `REQ-024` と `decisions` 章（`accepted` 100 件）を収録し、`.spec/glossary/10-flow.yaml` 5 語へ `definedBy: ["ADR-108"]` を昇格（198 / 206 語）する。
- `tests/tools/test_self_adr_baseline_spec.py` を実装して `REQ-024`（`tools-arch`）へ登録し、`tests/tools/test_self_tech_baseline_spec.py` の用語集昇格数検証を整合更新する。`doc build` 生成物は `changes` に含めない。

## 構造メモ（ADR-108 / 基準正本: `quality-plan` スキル `references/structure-and-tests.md`）

- **責務**: `tests/tools/test_self_adr_baseline_spec.py` は 111 件の本文突合・要約タグ・3 階層リンク・`decisions` 章・用語集 `ADR-108` 5 語昇格と既知警告・隔離 `doc build` / `--check` 安全共存を検証する。製品コード（`plugins/*/src/`）は無変更。
- **境界**: 新規 Python コードは試験のみで製品側の純粋核・外殻境界の変更はない。本文突合・リンク解決・章立てと `definedBy` 照合を純粋ヘルパーへ分離し、子プロセス起動と隔離コピー作成を外殻メソッド側へ置く。
- **試験の層**: 実ファイル読込みと `bitz` / `bitz-sdd` 起動を伴うため `integration` / `e2e`（`tests/tools/`、`tools-arch`）に置き、`tests/unit/` には置かない。製品純粋核の変更 0 件のため `arch`・分岐カバレッジは対象 0 件を確認する。

## Completion Criteria

- 111 ベースライン `ADR`（`accepted` 100・`superseded` 11）が原文一致（許容変換除く）、旧 `10_決定記録/` 無変更、`bitz check --full`・`bitz-sdd lint` がエラー 0・`ADR-ACCEPT-TAGS` 0・`DOC-CONFIG-UNCLASSIFIED` 0・用語集構造エラー 0 で通過する
- 3 階層リンク切れ 0 件・`ADR-108` 5 語昇格（198 / 206 語）・既知許容警告（`GLOSSARY-FORBID-TERM` 23 件・`ADR-SIZE` 12 件）を確認している
- `tests/tools/test_self_adr_baseline_spec.py` を `REQ-024` へ登録し、`record verify TASK-054`・`tests/tools/test_*.py`・`validate_conformance.py` が通過している
- `.spec/extensions/bitz-quality/TASK-054/` に品質計画と独立品質レビューが記録されている
