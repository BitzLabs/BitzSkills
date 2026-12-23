---
id: PLAN-015
title: "Git と PR の作業のスキル github-pr と、開始・統合・片付けの前の確認を作る（提案49 S3）"
status: active
relations:
  related:
    - REQ-016
    - REQ-020
    - REQ-021
    - REQ-022
    - REQ-023
    - PLAN-012
phases:
  - id: P1
    title: "決定と要求"
    exit:
      - spec: {id: REQ-020, status: approved}
      - spec: {id: REQ-021, status: approved}
      - spec: {id: REQ-022, status: approved}
      - spec: {id: REQ-023, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が ADR-111 を承認して accepted とした
      - manual: 独立の検分で ADR-111・REQ-020〜023・PLAN-015・TASK-050〜053 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "0a77ef2625b67f20ebe5d4e1017ef80938796f16"
      at: "2026-12-23"
      by: "hide"
      manual:
        - condition: "利用者が ADR-111 を承認して accepted とした"
          result: "2026-12-23 に利用者が ADR-111 を承認し、accepted とした"
        - condition: "独立の検分で ADR-111・REQ-020〜023・PLAN-015・TASK-050〜053 に重大な指摘が残っていないことを確かめた"
          result: "検分を3回行い、高の指摘は0件。最後の中1件・低1件は、検分の担当が再検分は不要とした案のとおりに直した"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の章に REQ-020〜023 を加え、章の説明文を合わせただけで、検査は弱めていない"
  - id: P2
    title: "3つの確認"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: このリポジトリで3つの確認を実行し（merge-check は開いている PR を含む）、結果が GitHub と Git の実際の状態と合うことを確かめた
    passed:
      commit: "e2ab59e82e65ff5dc43cf812627697068e46e9d9"
      at: "2026-12-23"
      by: "hide"
      manual:
        - condition: "このリポジトリで3つの確認を実行し（merge-check は開いている PR を含む）、結果が GitHub と Git の実際の状態と合うことを確かめた"
          result: "start-check は8つの名前（変更のある状態とない状態）、merge-check は PR 6件（開いている #571 の CI の途中と完了後を含む）、cleanup-check は手元の11のブランチで実行し、別に求めた GitHub と Git の状態とすべて一致した"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml、.spec/requirements/REQ-019.md、.spec/requirements/REQ-020.md、ほか 26 件）: なくなった試験はなく、減った行は項目の追加に合わせた書き換えである。REQ-019〜022 の変更は試験の登録だけで、要件の意味は変わっていない"
  - id: P3
    title: "スキルと実地の試行"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: このリポジトリの実際の1つの作業を、開始から片付けまで github-pr の手順で行い、承認していない書き込みがなく、起きた止まるべき場面で止まったことを確かめた
    passed:
      commit: "2dacf28fc6a645e3e7de72dda3351e7f24d30ed1"
      at: "2026-12-23"
      by: "hide"
      manual:
        - condition: "このリポジトリの実際の1つの作業を、開始から片付けまで github-pr の手順で行い、承認していない書き込みがなく、起きた止まるべき場面で止まったことを確かめた"
          result: "提案49 の進捗の更新（PR #573）を、開始から片付けまで github-pr の手順で行った。承認していない書き込みはなく、PR の作成の前、必須のチェックの報告がない統合の確認、統合の承認の前の3つの場面で止まった。1か所だけ、統合後の main の CI が終わる前に片付けへ進み、本文の順序と違った（CI は後で成功を確かめた）。このことを承知のうえで通過とする"
      notes:
        - "検査の変更（.spec/requirements/REQ-023.md、tests/bitz-github/test_pr_skill.py）: REQ-023 は試験の登録だけで、要件の意味は変わっていない。test_pr_skill.py は新しい試験で、なくなった試験はない"
---

# PLAN-015 Git と PR の作業のスキル github-pr と、開始・統合・片付けの前の確認を作る（提案49 S3）

## 目的

[提案49](../../docs/04.提案資料/49_GitとGitHubの開発の流れを支援するスキルの設計案.md) の S3 を実装する。
ブランチの作成から、コミット、PR、CI の確認、統合、片付けまでの手順を `github-pr` スキルに書き、間違えると取り返しにくい3つの時点を、読み取りだけのコマンドで確かめる（REQ-020〜022）。スキルの手順の要求は REQ-023 に書く。

## 非目標

- 道具によるブランチの作成、統合、削除
- リリースとタグ、Issue の分類と返信（`github-issue`）、GitHub の設定の適用（S5）
- 競合の解決の自動化、GitHub のマージキューの利用
- GitHub 以外のサービス
- `.agents/skills/` への複製、スキルの発火と行動の評価

## 進め方

- **番号の選び方**: 起票のとき（`f07146cd3`）、別のブランチが REQ-019、PLAN-014、TASK-049 を使っていたので避けた。
- **P1**: ADR-111 と REQ-020〜023 を独立に検分し、利用者が承認する。
- **P2**: TASK-050（方針のキーと `start-check`）、TASK-051（`merge-check`）、TASK-052（`cleanup-check`）を、この順に行う。同じファイルを変えるので、並行させない。
  規範は司令塔が書き、`implementer` が実装する。このリポジトリの方針ファイルに新しいキーを書くのは P3 とし、道具の統合と分ける。並行する作業の古い道具が止まるためである。
- **P3（TASK-053）**: スキルの本文を司令塔が書き、このリポジトリの実際の作業で試す。このリポジトリの AGENTS.md は、スキルに優先する。
- 承認の後、REQ-020〜023 を `.spec/extensions/bitz-doc.yaml` の章に加える。TASK と別のコミットにする。
- 規範から試験の期待値を決める。実装の出力を写して期待値にしない。
- 品質の証拠は、はじめから `.spec/extensions/bitz-quality/<TASK-ID>/` のファイルとして残す（PLAN-012 の P2 で、後から直すことになった）。
- 構造の検査は、PLAN-012 と同じ専用の設定（`tests/tools/arch-config-github.json`）と CI のジョブを使う。
- `.spec/` を変えたら、独立したコミットで `bitz-sdd doc build` を実行する。`main` を取り込んで生成物が競合したら、生成し直して解決する。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
