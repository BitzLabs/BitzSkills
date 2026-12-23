---
id: "TASK-049"
title: "設計書・詳細設計 26 原文書の 27 ベースライン TECH 移管・5 章収録・用語集 193 語 definedBy 昇格・検証試験の実装"
status: "done"
relations:
  addresses:
    - REQ-019:AC-01
    - REQ-019:AC-02
    - REQ-019:AC-03
    - REQ-019:AC-04
    - REQ-019:AC-05
  requires:
    - TECH-001
changes:
  - ".spec/technical/"
  - ".spec/extensions/bitz-doc.yaml"
  - ".spec/glossary/"
  - ".spec/requirements/REQ-019.md"
  - ".spec/extensions/bitz-sdd/TASK-049/"
  - ".spec/extensions/bitz-quality/TASK-049/"
  - "tests/tools/test_self_tech_baseline_spec.py"
  - "tests/tools/test_self_glossary_spec.py"
x-plan: PLAN-014
x-phase: P2
x-risk: Q2
---

# TASK-049 設計書・詳細設計 26 原文書の 27 ベースライン TECH 移管・5 章収録・用語集 193 語 definedBy 昇格・検証試験の実装

## Objective

承認済み `REQ-019`（AC-01〜AC-05）および `PLAN-014` の決定（案 1B・2A・3A・4A）に従い、旧設計書・詳細設計 26 原文書を 27 件のベースライン `TECH` へ移管し、5 章収録・用語集 `definedBy` 昇格・検証試験を実装する。

- `.spec/technical/TECH-002.md`〜`TECH-028.md`（深さ 2・規範文 0 件）を作成し、26 原文書の全節と本文を欠落なく移管する（`04_適合fixture仕様.md` は `TECH-010`［§1〜§5・§8］と `TECH-011`［§6〜§7］へ 2 分割）。初期作成は `draft` とし、原文突合とリンク検証後に利用者の明示承認を得て `approved` へ遷移する。旧 26 原文書は変更・削除しない。
- 本文中の全相対リンク（文書間 `TECH-XXX.md`、旧 `README.md` は `TECH-007.md` / `TECH-022.md`、旧 `用語集.md` は `../../docs/glossary.md`、未移管資産は `../../...`）を書き換え、`.spec/technical/`・`docs/specs/` 双方でリンク切れ 0 件とする。
- `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章に `REQ-019`、新設 5 章（`core-architecture`〜`core-operations`）に `TECH-002`〜`TECH-028` を収録する。
- `.spec/glossary/*.yaml` の 193 語へ `definedBy` を昇格する（未移管 13 語は未設定、節番号と未移管定義元は `notes` に保持）。
- `tests/tools/test_self_tech_baseline_spec.py` を実装して `REQ-019`（`tools-arch`）へ登録し、`tests/tools/test_self_glossary_spec.py` の旧未移管フェーズ前提（全語 `definedBy` 空固定）を昇格後と整合する検査へ更新する。`doc build` 生成物は本 TASK の `changes` に含めない。

## 構造メモ（ADR-108 / 基準正本: `quality-plan` スキル `references/structure-and-tests.md`）

- **責務**: `tests/tools/test_self_tech_baseline_spec.py` は 27 文書の本文突合・相対リンク双方解決・`bitz-doc.yaml` 5 章・用語集 193 語 `definedBy` と英語初出括弧 9 件非発火・隔離コピー `doc build` / `--check` 安全共存を検証する。製品コード（`plugins/*/src/`）は変更しない。
- **境界**: 新規 Python コードは試験ファイルのみで製品側の純粋核・外殻境界の変更はない。試験内で Markdown 突合・リンク解決・章立てと `definedBy` 照合を純粋ヘルパーへ分離し、子プロセス起動と隔離コピー作成を外殻の試験メソッド側へ置く。
- **試験の層**: 実ファイル読込みと `bitz` / `bitz-sdd` プロセス起動を伴うため `integration` / `e2e`（`tests/tools/`、`tools-arch`）に置き、`tests/unit/` には置かない。製品純粋核の変更 0 件のため `arch`・分岐カバレッジは対象 0 件を確認する。

## Completion Criteria

- 27 ベースライン `TECH`（`approved`、規範文 0 件）が旧 26 原文書と本文一致し、旧 26 原文書が無変更で、`bitz check --full`・`bitz-sdd lint` がエラー 0・`LINK-BROKEN` 0・`DOC-CONFIG-UNCLASSIFIED` 0・用語集構造エラー 0 で通過する
- 193 語の `definedBy` 昇格と定義元英語初出括弧 9 件の `GLOSSARY-FORBID-TERM` 非発火、および残存警告 14 件の棚卸しを確認している
- `tests/tools/test_self_tech_baseline_spec.py` が `REQ-019` へ登録され、`record verify TASK-049`・`tests/tools/test_*.py` 全件・`fixtures/core/validate_conformance.py` が通過している
- `.spec/extensions/bitz-quality/TASK-049/` に品質計画と独立品質レビューが記録されている
