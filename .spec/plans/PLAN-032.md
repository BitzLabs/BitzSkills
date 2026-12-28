---
id: PLAN-032
title: "監査と試験が読む仕様を変える PR で、全件の検査を動かす"
status: active
relations:
  serves: [MS-004]
  related: [ADR-119, REQ-015, PLAN-031]
phases:
  - id: P1
    title: "決定と要求"
    exit:
      - spec: {id: REQ-015, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で、ADR-119、REQ-015、PLAN-032 の草案に `critical` と `major` の指摘が残っていないことを確かめ、利用者が ADR-119 と REQ-015 を承認した"
    passed:
      commit: "88d82a3888161fcdd20b08ea354495b3888e3b1f"
      at: "2026-12-28"
      by: "Hide"
      manual:
        - condition: "独立の検分で、ADR-119、REQ-015、PLAN-032 の草案に `critical` と `major` の指摘が残っていないことを確かめ、利用者が ADR-119 と REQ-015 を承認した"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 確認した。問題ない"
  - id: P2
    title: "判定の実装と確認"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "NOTE-005 の食い違い1の再現の手順で、技術仕様の表を1行消した変更が通常経路と判定され、監査が失敗することを確かめた。承認済みの決定記録のリンクを1つ壊した変更は、通常経路と判定され、監査が失敗することと、リンクの先の計画だけを変えた変更は、軽い経路と判定され、自己適用の試験が失敗することも、使い捨ての複製で確かめた"
    passed:
      commit: "84931f5f96999c2c16368d50293dd1e7a160254a"
      at: "2026-12-29"
      by: "Hide"
      manual:
        - condition: "NOTE-005 の食い違い1の再現の手順で、技術仕様の表を1行消した変更が通常経路と判定され、監査が失敗することを確かめた。承認済みの決定記録のリンクを1つ壊した変更は、通常経路と判定され、監査が失敗することと、リンクの先の計画だけを変えた変更は、軽い経路と判定され、自己適用の試験が失敗することも、使い捨ての複製で確かめた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/requirements/REQ-015.md、tests/tools/test_ci_changes.py、ほか 1 件）: 確認した。問題ない"
---

# PLAN-032 監査と試験が読む仕様を変える PR で、全件の検査を動かす

## 目的

技術仕様か決定記録を変える PR で、適合 fixture の監査と、それを読む試験が動かない穴を塞ぐ。理由は ADR-119、守る内容は REQ-015 にある。

## P1: 決定と要求

- **すること**: ADR-119 の草案と、REQ-015 の改訂（軽い経路の対象、AC-03、AC-07〜AC-09）を書き、独立の検分を受けて直す。
- **成果物**: 承認された ADR-119 と REQ-015。
- **承認が要る点**: ADR-119 の `accepted`、REQ-015 の `approved`、本書の `active`。
- 承認と同じ作業で、ADR-056、107、109、112 の `Notes` と `Revision History` に改訂を記録し、章立ての設定に ADR-119 を加える。
- P1 と P2 は、1つのブランチと1つの PR で行う。P1 だけの PR は、直す前の判定で軽い経路になり、監査が動かないためである。P1 の通過の記録がコミットの ID を持つので、マージコミットで統合する。

## P2: 判定の実装と確認

- **すること**: 1つの TASK（Q2）で行う。`addresses` は REQ-015 の AC-03、AC-07、AC-09 とする。AC-08 は完了条件に入れ、独立の検分で確かめる。
  - 判定の道具（`tests/tools/ci_changes.py`）が、`.spec/technical/` と `.spec/decisions/` の配下を軽い経路の対象から外す。
  - 判定の試験（`tests/tools/test_ci_changes.py`）に、2つの置き場、似た名前の置き場、ほかの文書と混ざる場合、監査の道具のソースに書かれた置き場との照合を加える。監査の道具は `jsonschema` が要るので読み込まず、構文として読む。
  - 技術仕様と承認済みの決定記録のリンクを確かめる自己適用の試験（`tests/tools/test_self_<対象>_spec.py`）を加える。
  - REQ-015 の `tests` に AC-07 と AC-09 を登録する。`tests` だけの変更は意味の変更でないので、状態は戻さない。
  - CI の説明（`agents/verification.md`、`ci.yml` の注釈、判定の道具の説明文）を、今の対象に合わせる。
- **成果物**: 判定と試験、説明の文書。CI のジョブの構成と必須のチェックは変えない。
- GitHub の上での動きは、この PR が道具も変えて必ず通常経路になるので、P2 では確かめられない。統合の後、2つの置き場だけを変える最初の PR で、通常経路になることを見る。
- **順序**: 先に試験を加えて失敗を確かめ、判定を直す。実装は `implementer`、検分は `reviewer` が行う。品質計画と、型のある品質レビューの記録を作る。
- **承認が要る点**: 段階の通過、PR の統合。

## 非目標

- 適合 fixture の監査と、今ある試験の中身の変更
- 自己適用の試験の名前の変更
- REQ-015 のほかの古い記述（なくなった手書きの資産など）の直し。MS-004 の移行で行う

## 並行する作業との関係

PLAN-030 の P4 は、REQ-036、REQ-038、ADR-115 と `agents/` を変える。`agents/verification.md` を両方が変えたら、後から統合する側が取り込んで直す。
