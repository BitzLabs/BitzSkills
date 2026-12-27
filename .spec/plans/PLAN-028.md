---
id: PLAN-028
title: "bitz-sdd に、ほかのブランチも見て番号の空きと重なりを確かめる ids を加える（提案50 W7）"
status: done
relations:
  related:
    - REQ-034
    - ADR-114
phases:
  - id: P1
    title: "要求と決定"
    exit:
      - spec: {id: REQ-034, status: approved}
      - spec: {id: ADR-114, status: accepted}
      - check: clean
      - lint: clean
      - manual: "独立の検分で、ADR-114・REQ-034・PLAN-028 と TASK の草案に `critical` と `major` の指摘が残っていないことを確かめた"
    passed:
      commit: "e777a59afaa6fe5e5554329c602dc2662ac047c7"
      at: "2026-12-27"
      by: "Hide"
      manual:
        - condition: "独立の検分で、ADR-114・REQ-034・PLAN-028 と TASK の草案に `critical` と `major` の指摘が残っていないことを確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 確認した。問題ない"
  - id: P2
    title: "規範・fixture・実装・使い方"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "このリポジトリで ids next と ids check を実行し、別のワークツリーのブランチが使う番号を避けることと、わざと重ねた番号を見つけることを確かめた"
    passed:
      commit: "a59f423ebae9bccfd430eb3735bf582d527ab8e1"
      at: "2026-12-27"
      by: "Hide"
      manual:
        - condition: "このリポジトリで ids next と ids check を実行し、別のワークツリーのブランチが使う番号を避けることと、わざと重ねた番号を見つけることを確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/requirements/REQ-034.md、tests/bitz-sdd/test_ids.py、tests/unit/bitz-sdd/test_ids_rules.py）: 確認した。問題ない"
---

# PLAN-028 bitz-sdd に、ほかのブランチも見て番号の空きと重なりを確かめる ids を加える（提案50 W7）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W7 を、`ADR-114` の方法で実装する（`REQ-034`、`bitz-sdd` `0.22.0`）。

## 非目標

- 番号の予約と、自動の付け替え
- `bitz new` と `plan new` の採番の変更
- CI での確認。CI の環境には、ほかのワークツリーと push していないブランチがない
- スキルの本文の変更と `.agents/skills/` の複製の更新（提案48 §7 により別の TASK とする）

## 進め方

- **P1**: `ADR-114`、`REQ-034`、本書、`TASK-081`〜`TASK-083` の草案を独立に検分し、利用者が承認する。承認と同じ作業で、`REQ-034` と `ADR-114` を `.spec/extensions/bitz-doc.yaml` の章へ加え、本書を `active` にする。
- **P2**: 規範とスキーマは司令塔、受入れ fixture は `fixture-author`（`TASK-081`）、実装と試験は `implementer`（`TASK-082`）、`AGENTS.md` の使い方は司令塔（`TASK-083`）が受け持つ。3つの TASK は1つの PR で統合する（fixture は実装まで通らず、使い方は実装がないと書けない）。
- 使う時点は、番号を決める時、草案のレビューに出す直前、PR を作る前、統合の承認を求める前の4つを案とし、`TASK-083` で確定する。
- 並行する `PLAN-026` の作業と番号が重ならないことを、P1 の承認の前と PR の前に確かめる。
- verify と段階の通過の記録を含む PR は、マージコミットで統合する。
