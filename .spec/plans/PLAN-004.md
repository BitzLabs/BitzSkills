---
id: PLAN-004
title: "試験の層と構造の検査をこのリポジトリに入れる（提案44 Step 2）"
status: active
phases:
  - id: P1
    title: "計測と方針"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: 計測の結果をもとに、純粋核と外殻の分け方、tests/unit/ の置き場、閾値の扱いを利用者が決めた
      - spec: {id: REQ-007, status: approved}
      - spec: {id: REQ-008, status: approved}
      - manual: 方針と要求を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
  - id: P2
    title: "unit の層"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: bitz verify --dry-run、bitz verify --command unit（終了コード5）、全件の bitz verify（終了コード0）を、このリポジトリで実行して結果を記録した
      - manual: CI と Gate B の認定が、移した試験を以前と同じ件数だけ実行することを確かめた
  - id: P3
    title: "arch と分岐カバレッジ"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: arch と差分の分岐カバレッジを、このリポジトリで実行して結果を記録した
      - manual: 計測と導入の結果を提案44 と提案40 に書いた
---

# PLAN-004 試験の層と構造の検査をこのリポジトリに入れる（提案44 Step 2）

## 目的

[提案44](../../docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md) §8.2 の Step 2 を、このリポジトリで行う。`bitz-core` と `bitz-sdd` の試験に、
unit の層（subprocess とソケットの遮断、時間の警告）と、`arch`（依存の向き、複雑度、引数の数）と差分の分岐カバレッジを入れ、
Core 1.1.0 の `verify --dry-run` と `verify --command` を実際に使う。

## 決めたこと（2026-12-20、利用者）

| 項目 | 決定 |
|---|---|
| 試験の置き場 | 純粋な試験を `tests/unit/` の下へ移す（提案44 の D6 の「既存の試験を大きく移さない」を改める。置き場の細部は P1 で決める） |
| PLAN の範囲 | 計測と方針（P1）、unit の層（P2）、arch と分岐カバレッジ（P3）。CI への組み込みと Step 3（ADR とスキルの規範）は後の PLAN に回す |
| REQ の登録の書き換え | 承認済みの REQ-001〜004 の `tests` の `command` を `default` から `unit` に変えることは、受入条件を変えないので意味の変更としない。書き換える前に、対象と差分を利用者に示す |

## 進め方

- 計測と、試験の道具の実装は、サブエージェントへ委譲する。提案資料と REQ の文言は司令塔が書く。Core の fixture と `plugins/bitz-core/src/` には触れない
- 提案資料を、verify と quality の条件を持つ段階の TASK の `changes` に入れない（提案40 §3.4 の発見13）。結果は P3 の最後の TASK でまとめて書く
- この PLAN の作業で、PLAN-003 の P3 の観察（sdd-track に照会だけを頼む、0.12.0 の改良と提案40 の発見1・4 の運用、AGENTS.md との食い違い、範囲の外でのスキルの選択）を行い、TASK-013 の JOURNAL に書く

## 確かめていないこと

- `tests/unit/` へ移したときに直す参照の数（TASK-014 で計測する）
- 既存のコードに、依存の向きの違反や循環があるか（TASK-014 で計測する）
