---
id: PLAN-014
title: "リポジトリ自身の設計書・詳細設計 26 文書を 27 件のベースライン TECH へ正本移管し用語集の definedBy を昇格する（提案43 第4段・第3計画）"
status: done
relations:
  serves:
    - MS-001
  related:
    - REQ-009
    - REQ-010
    - REQ-015
    - REQ-018
    - REQ-019
    - TECH-001
phases:
  - id: P1
    title: "要件と計画"
    exit:
      - spec: {id: REQ-019, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が 04_適合fixture仕様.md の 2 分割方針（案 1B）・用語集 definedBy 193 語の同時昇格（案 2A）・原文不変と既知警告の MS-002 送り（案 3A）・bitz-doc.yaml への 5 章追加（案 4A）を決定し、REQ-019 を承認して approved とした
      - manual: 独立の検分で REQ-019・PLAN-014・TASK-049 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "9cf18ecc8c6a88485b9f63d114e07924d39df911"
      at: "2026-12-23"
      by: "HIDE"
      manual:
        - condition: "利用者が 04_適合fixture仕様.md の 2 分割方針（案 1B）・用語集 definedBy 193 語の同時昇格（案 2A）・原文不変と既知警告の MS-002 送り（案 3A）・bitz-doc.yaml への 5 章追加（案 4A）を決定し、REQ-019 を承認して approved とした"
          result: "利用者（HIDE）が案 1B・2A・3A・4A を決定し REQ-019 を承認して approved とし PR #562 で main へ統合した"
        - condition: "独立の検分で REQ-019・PLAN-014・TASK-049 に重大な指摘が残っていないことを確かめた"
          result: "独立 reviewer の再検分で REQ-019・PLAN-014・TASK-049 の PASS（Major 0・Minor 0）を確認した"
  - id: P2
    title: "27 ベースライン TECH の正本移管・承認・definedBy 昇格と検証"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 利用者が移管した 27 文書（TECH-002〜TECH-028）の原文突合・リンク 0 切れ・意味不変を確認して approved への遷移を承認し、TASK-049 完了後の独立コミットで bitz-sdd doc build を実行して 5 章ページ・27 個別ページ・双方向リンク付き docs/glossary.md の生成と --check 通過、および共存対象手書き資産 6 項目（旧 docs/02.設計書/・docs/03.詳細設計/ 含む）の非破壊を確かめた
      - manual: PR の CI ログで自己適用 3 検査（check / lint / doc build --check）と適合 fixture 監査が成功し、27 文書移管後の GLOSSARY-FORBID-TERM 警告（既知許容 14 件のみ、英語初出括弧 9 件の自動除外含む）の棚卸し結果を確認したことを確かめた
    passed:
      commit: "9b19c8d862346599f1b6392a7c9ddb805d0241f3"
      at: "2026-12-23"
      by: "HIDE"
      manual:
        - condition: "利用者が移管した 27 文書（TECH-002〜TECH-028）の原文突合・リンク 0 切れ・意味不変を確認して approved への遷移を承認し、TASK-049 完了後の独立コミットで bitz-sdd doc build を実行して 5 章ページ・27 個別ページ・双方向リンク付き docs/glossary.md の生成と --check 通過、および共存対象手書き資産 6 項目（旧 docs/02.設計書/・docs/03.詳細設計/ 含む）の非破壊を確かめた"
          result: "利用者（HIDE）が 27 文書（TECH-002〜TECH-028）の原文突合・リンク 0 切れ・意味不変を確認して approved への遷移を承認し、独立コミットの bitz-sdd doc build で 5 章・27 個別ページ・双方向リンク付き docs/glossary.md の生成と --check 通過、および共存対象手書き資産 6 項目の非破壊を確認した"
        - condition: "PR の CI ログで自己適用 3 検査（check / lint / doc build --check）と適合 fixture 監査が成功し、27 文書移管後の GLOSSARY-FORBID-TERM 警告（既知許容 14 件のみ、英語初出括弧 9 件の自動除外含む）の棚卸し結果を確認したことを確かめた"
          result: "PR #564 のマージ後フル CI（Run 51258979518 attempt 1、全 18 ジョブ成功）で自己適用 3 検査と適合 fixture 監査の成功、および GLOSSARY-FORBID-TERM 警告（既知許容 33 件［新規 14 件・6 語＋既存 19 件］のみ、英語初出括弧 9 件自動除外）の棚卸し結果を確認した"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml、.spec/requirements/REQ-019.md、.spec/requirements/REQ-020.md、ほか 10 件）: bitz-doc.yaml・REQ-019.md・test_self_tech_baseline_spec.py・test_self_glossary_spec.py は TASK-049 の意図した追加・更新であり、REQ-020.md および bitz-github 試験群は origin/main（bcf390c2c、PR #561・#565）取り込みに伴う変更であることを独立 Q2 レビュー PASS（ready）で確認した"
---

# PLAN-014 リポジトリ自身の設計書・詳細設計 26 文書を 27 件のベースライン TECH へ正本移管し用語集の definedBy を昇格する（提案43 第4段・第3計画）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) 第4段の 3 番目の実行計画（`MS-001` 構成 3）として、
手書きの `docs/02.設計書/*.md`（5 件）および `docs/03.詳細設計/**/*.md`（21 件）の計 26 原文書を、意味不変の規範文なしベースライン `TECH`（`TECH-002`〜`TECH-028` の 27 文書、`04_適合fixture仕様.md` は 2 分割）として `.spec/technical/` へ正本移管し、`.spec/extensions/bitz-doc.yaml` への 5 章追加と `.spec/glossary/*.yaml` 193 語の `definedBy` 昇格を行う。

## 非目標

- `docs/02.設計書/10_決定記録/`（ADR 群）の `.spec/decisions/` 移管および `ADR-108` の `definedBy` 昇格（`MS-001` 構成 4）
- 契約 JSON Schema 4 ファイルの `schemas/core/` 移設・Core 適合監査（`fixtures/core/validate_conformance.py` 等）の `.spec/` 切替・旧 `docs/02.設計書/` と旧 `docs/03.詳細設計/` および旧 `docs/用語集.md` の物理削除・Gate A 再認定（`MS-001` 構成 5）
- 移管した 27 文書への EARS-AI 規範文付与、ならびに旧本文に残る表記ゆれ 14 件（6 語）および `REQ-001`・`REQ-003` の文言修正（`MS-002`）
- `bitz-core`・`bitz-sdd` 本体の機能追加・仕様変更

## 決めたこと（2026-12-23、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | `04_適合fixture仕様.md`（1,831 行・515 KiB）の移管単位 | 案 1B: 契約本文（§1〜§5・§8）を `TECH-010`、最小 matrix（§6・§7）を `TECH-011` の 2 文書へ分割し、元の節番号・アンカーを保ちつつ相互参照を設ける | 単一文書の肥大化（515 KiB）を抑え、契約本文と最小 matrix の保守性・可読性を高めるため（提案43 §2.2 の推奨に沿う） |
| 2 | `.spec/glossary/*.yaml` の `definedBy` 昇格のタイミング | 案 2A: 本計画（構成 3）の中で 26 原文書（移管後 `TECH-002`〜`TECH-025`）に対応する 193 語の `definedBy` を同時昇格する（未移管の ADR・README 等 13 語および外部参照は `notes` に残す） | `docs/glossary.md` に定義元双方向リンクを即時反映でき、定義元文書自身の英語初出括弧 9 件も `bitz-sdd lint` で自動除外されるため |
| 3 | 27 文書に残る `GLOSSARY-FORBID-TERM`（英語初出括弧 9 件を除く 14 件・6 語）の扱い | 案 3A: 原文・意味不変のベースライン移管を優先し、移管時点では本文語句を変えず既知の許容警告（`warning`、終了コード 0）として棚卸しし、修正は `MS-002` へ送る | 旧 26 原文書との差分 0（機械突合による欠落・改変防止）を担保し、文言統一を `REQ-001`・`REQ-003` とまとめて計画的に行うため |
| 4 | `.spec/extensions/bitz-doc.yaml` への章立て配置 | 案 4A: 旧ディレクトリ構成を反映した 5 章（`core-architecture`・`core-common-contract`・`core-ears-ai`・`core-spec-model`・`core-operations`）を新設して `TECH-002`〜`TECH-028` を収録する（`REQ-019` は `sdd-extension` 章） | 既存の自己適用要件章（`core` 等）と混在させず、旧設計書・詳細設計の読む順序をそのまま `docs/book/` に再現するため |

## 進め方

- **P1（要件と計画）**: 草案（`REQ-019`、`PLAN-014`、`TASK-049`）を独立 `reviewer` が検分し、利用者の承認により `REQ-019` を `approved`、`PLAN-014` を `active` にする。P1 PR でも `ADR-109` に従い独立コミットで `bitz-sdd doc build` を実行し、軽量経路（`spec-check`）の通過を確認してから `main` へ統合する。なお、P1 時点では `bitz-doc.yaml` 未更新のため一時的に `docs/book/unclassified.md` が生成され `DOC-CONFIG-UNCLASSIFIED: REQ-019`（`info`）が出るが、P2 の `doc build` で解消・自動削除される。
- **P2（27 ベースライン `TECH` の正本移管・承認・`definedBy` 昇格と検証）**:
  1. `TASK-049`（Q2）で 27 文書（`TECH-002.md`〜`TECH-028.md`）をまず `status: "draft"` として移管し、リンク変換・`bitz-doc.yaml` 5 章追加・`.spec/glossary/*.yaml` 193 語 `definedBy` 昇格・新規試験 `tests/tools/test_self_tech_baseline_spec.py` の実装を行う。
  2. 司令塔が原文突合・リンク 0 切れ・`GLOSSARY-FORBID-TERM` 棚卸し・旧 26 原文書無変更を検証したうえで、利用者に 27 文書の `draft` → `approved` 遷移の明示承認を得る。
  3. 利用者承認後に `TECH-002`〜`TECH-028` を `approved` へ更新して `TASK-049` 実装を確定コミットし、独立コミットで `bitz-sdd doc build` を実行したうえで、`record verify TASK-049`・P2 PR の全 CI 通過確認・独立品質レビュー（Q2）を実施する。
  4. 利用者の最終承認後に `TASK-049` `done`・`plan pass PLAN-014 P2 --by 'HIDE'`・`PLAN-014` `done`・最終独立コミットでの `bitz-sdd doc build` を反映し、全 CI 通過後にマージコミットで統合する。
- **提案資料の進捗更新**: `PLAN-014` 完了後の別 PR で提案43 と一覧の進捗欄を更新する（提案40 発見13）。
