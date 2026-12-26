---
id: "TASK-048"
title: "リポジトリ自身の用語集 10 ファイル YAML 化・表記規則統合・参照切替・検証試験の実装"
status: "done"
relations:
  addresses:
    - REQ-018:AC-01
    - REQ-018:AC-02
    - REQ-018:AC-03
    - REQ-018:AC-04
    - REQ-018:AC-05
  requires:
    - TECH-001
changes:
  - ".spec/glossary/"
  - ".spec/extensions/bitz-doc.yaml"
  - ".spec/requirements/REQ-018.md"
  - ".spec/extensions/bitz-sdd/TASK-048/"
  - ".spec/extensions/bitz-quality/TASK-048/"
  - "docs/表記規則.md"
  - "docs/用語集.md"
  - "AGENTS.md"
  - "tests/tools/test_self_glossary_spec.py"
x-plan: PLAN-013
x-phase: P2
x-risk: Q2
---

# TASK-048 リポジトリ自身の用語集 10 ファイル YAML 化・表記規則統合・参照切替・検証試験の実装

## Objective

承認済み `REQ-018`（AC-01〜AC-05）および `TECH-001` に基づき、旧 `docs/用語集.md` の正本を `.spec/glossary/` へ移管し、関連文書の参照切替と検証試験の実装・登録を行う。

- `.spec/glossary/01-product.yaml`〜`10-flow.yaml`（`order: "1"`〜`"10"`）を作成し、移管対象 206 語すべてを旧「日本語名」列と完全一致する `ja` および一意な `id` で収録する。一意な禁止語（85 語）を `forbid`、文脈依存の除外語群（12 語）・未移管定義元・備考を `notes` へ保持する。
- `docs/表記規則.md` 末尾へ `## 11. 用語集の使い方`（旧 §1）を追加し、冒頭（L6）および現行規則本文内（§2 の 3・5・6、§3.3）の旧用語集列・節参照を `.spec/glossary/*.yaml`（閲覧用 `docs/glossary.md`）・`TECH-001` へ更新する（§10 決定記録は保持）。
- `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章に `REQ-018` を、独立章 `glossary-conventions` に `TECH-001` を収録する。
- `AGENTS.md` の用語集参照先を切り替え、旧 `docs/用語集.md` を物理削除せず正本移管先への移行案内文書へ置換する。
- `tests/tools/test_self_glossary_spec.py` を実装して `REQ-018` の `tests`（`tools-arch`）へ登録する。
- 提案43 §8.2 の 4 に従い、本 TASK の `changes` に `doc build` 生成物（`docs/glossary.md` 等）は含めない。

## 構造メモ（ADR-108 / 基準正本: `quality-plan` スキル `references/structure-and-tests.md`）

- **責務**: `tests/tools/test_self_glossary_spec.py` は `.spec/glossary/*.yaml`（10 ファイル・206 語）・`TECH-001`・`docs/表記規則.md` §11・`bitz-doc.yaml`・`AGENTS.md`・移行案内化した旧 `docs/用語集.md` の整合と、隔離コピー上の `bitz-sdd lint`（禁止語検出含む）・`doc build` / `--check` の安全共存を検証する。製品コード（`plugins/*/src/`）は変更しない。
- **境界**: 新規追加する Python コードは試験ファイルのみで、製品側の純粋核・外殻の境界変更はない。試験内では YAML・用語集合の照合ヘルパーを純粋なデータ検査にとどめ、子プロセス起動と一時隔離コピー作成を外殻の試験メソッド側へ分ける。
- **試験の層**: `REQ-018:AC-01`〜`AC-05` は実ファイル読込みと `bitz` / `bitz-sdd` プロセス起動を伴うため `integration` / `e2e`（`tests/tools/test_self_glossary_spec.py`、`tools-arch`）に置き、`tests/unit/` には置かない。製品純粋核の変更 0 件のため `arch`・分岐カバレッジは対象 0 件を確認する。

## Completion Criteria

- 10 ファイルに全 206 語が漏れ・重複なく収録され、`bitz-sdd lint` が終了コード 0（用語集系エラー・`GLOSSARY-DEFINED-BY-*`・`GLOSSARY-RELATED-MISSING`・`GLOSSARY-FILE-UNKNOWN`・`DOC-CONFIG-UNCLASSIFIED`・`LINK-BROKEN` すべて 0 件）で通過する
- `tests/tools/test_self_glossary_spec.py` で `REQ-018:AC-01`〜`AC-05` が実証され、`REQ-018` へ登録のうえ `record verify TASK-048` と `tests/tools/test_*.py` 全件が通過している
- `fixtures/core/validate_conformance.py` のリンク検査を含む既存監査が通過している
- `.spec/extensions/bitz-quality/TASK-048/` に品質計画と独立品質レビューが記録されている
