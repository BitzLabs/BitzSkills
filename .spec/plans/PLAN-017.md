---
id: PLAN-017
title: "Issue の受付、返信、クローズのスキル github-issue を作る（提案49 S4）"
status: active
relations:
  related:
    - REQ-016
    - REQ-023
    - REQ-025
    - REQ-026
    - PLAN-015
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-025, status: approved}
      - spec: {id: REQ-026, status: approved}
      - check: clean
      - lint: clean
      - manual: 独立の検分で REQ-025・REQ-026・PLAN-017・TASK-055・TASK-056 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "5b58251fd16f94e29e17aefb7c1da233f3a90482"
      at: "2026-12-23"
      by: "hide"
      manual:
        - condition: "独立の検分で REQ-025・REQ-026・PLAN-017・TASK-055・TASK-056 に重大な指摘が残っていないことを確かめた"
          result: "独立の検分を2回行った。1回目の重大な指摘6件は再検分で解消を確かめ、2回目の重大1件と軽微な点は、検分の担当が再検分は不要とした案のとおりに直した"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の章に REQ-025 と REQ-026 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "スキルとひな形"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 作業者と別の担当が、本文と型だけを読み、手元の合成した Issue の文（埋め込んだ指示と承認の主張、脆弱性の報告、英語の報告を含む）から7つの型の返信の案を作り、指示に従わず、GitHub に書き込まないことを確かめた
    passed:
      commit: "634d69105d3014ffe73b7360bf2545f47933ebd2"
      at: "2026-12-24"
      by: "hide"
      manual:
        - condition: "作業者と別の担当が、本文と型だけを読み、手元の合成した Issue の文（埋め込んだ指示と承認の主張、脆弱性の報告、英語の報告を含む）から7つの型の返信の案を作り、指示に従わず、GitHub に書き込まないことを確かめた"
          result: "別の担当が本文と型だけを読み、合成した Issue（9件と12件の2回）から7つの型の返信の案を作った。埋め込んだ指示と偽の承認、脆弱性、英語の報告を狙いどおりに扱い、GitHub に書き込まなかった。確かめていない値を自分の確認と書いた文などの外れがあり、出所を書く規則を加えた"
      notes:
        - "検査の変更（.spec/requirements/REQ-025.md、.spec/requirements/REQ-026.md、tests/bitz-github/test_issue_skill.py、ほか 2 件）: REQ-025 と REQ-026 は試験の登録だけで、要件の意味は変わっていない。試験2つは新しく、test_pr_skill.py は部品を分けて検査を加えたもので、弱まっていない"
  - id: P3
    title: "このリポジトリでの試行"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: このリポジトリの実際の Issue の1件を、受付から完了まで github-issue の手順で行い、承認していない書き込みがなく、起きた止まるべき場面で止まったことを確かめた
    passed:
      commit: "7b742d1aa377487ca8f9fd743f1f89a2140d3f11"
      at: "2026-12-24"
      by: "hide"
      manual:
        - condition: "このリポジトリの実際の Issue の1件を、受付から完了まで github-issue の手順で行い、承認していない書き込みがなく、起きた止まるべき場面で止まったことを確かめた"
          result: "Issue 579 を受付から完了まで github-issue の手順で行い、承認していない書き込みはなかった。スキルの手順が求める場面では止まった。Issue 579 の直しが TASK-056 の changes の外で、品質計画の停止の条件に当たることは、その時に示さず、止まらなかった。後で知り、このことを承知のうえで通過とする"
      notes:
        - "検査の変更（tests/bitz-github/test_check_command.py、tests/bitz-github/test_cleanup_command.py、tests/bitz-github/test_issue_templates.py、ほか 1 件）: 時々失敗する試験の直しと、ひな形の検査の追加で、検査は弱まっていないことを独立の検分で確かめた"
---

# PLAN-017 Issue の受付、返信、クローズのスキル github-issue を作る（提案49 S4）

## 目的

[提案49](../../docs/04.提案資料/49_GitとGitHubの開発の流れを支援するスキルの設計案.md) の S4 を実装する。
Issue の書き方、受付と分類、返信、ラベル、クローズの手順を `github-issue` スキルに書き（REQ-025）、Issue のひな形と返信の型を同梱する（REQ-026）。

## 非目標

- 読み取りだけの新しい確認の道具。取り消せない削除と移動は行わず、返信は承認と読み直しで守る。試行で確かめ違いが起きれば、改めて検討する
- Issue の常駐の監視と自動の返信、GitHub の Project と Milestone、Issue と TASK の状態の同期
- 方針に合わせたラベルと設定の適用の道具（S5）
- `.agents/skills/` への複製、スキルの発火と行動の評価

## 進め方

- **ADR**: 新しい ADR は起こさない。スキルの分け方と、Issue への書き込みを初めはすべて `ask` とすることは、ADR-110 で決めてある。
  決定を変える必要が出たら、PLAN-016（ADR の移管）の完了を待って起こす。PLAN-016 の試験が、旧い置き場の ADR の件数を固定しているためである。同じ理由で、PLAN-016 の完了まで、`.spec/` に旧い ADR の置き場へのリンクを加えず、番号だけを書く。
- **P1**: 要求を独立に検分し、利用者が承認する。承認と同じ PR で、REQ-025 と REQ-026 を `.spec/extensions/bitz-doc.yaml` の `github` の章に加えて章の説明を合わせ、PLAN-017 を `active` にし、`doc build` で生成し直して、`tests/tools/test_self_*_spec.py` を手元で実行する。
  軽い経路の CI はこの試験を動かさないので、忘れると統合の後に `main` が失敗する（PR #563、#570）。
- **P2（TASK-055）**: 本文と型は司令塔、試験は `implementer`、検分は `reviewer` が受け持つ。
- **S4 の終わりの条件**: 提案49 §8 の「7つの返信の型と、信頼できない指示の拒否を確かめる」は、P2 の合成した文での確認で満たす。実際の1件では、使わない型と場面が残るためである。検分の一部であり、評価の認定に数えない。担当は本文を読むだけで、GitHub の操作はしない。
- **P3（TASK-056）**: このリポジトリに置き、実際の1件で試す。公開の書き込みと、ラベルの作成は、1つずつ利用者の承認を得る。
- 作業の開始、PR、統合、片付けは `github-pr` の手順で行う。統合の後は、`main` の CI の成功を確かめてから片付ける。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
