---
id: "TASK-055"
title: "github-issue スキルの本文、返信の型、Issue のひな形を作る"
status: "done"
relations:
  addresses:
    - REQ-025:AC-01
    - REQ-025:AC-02
    - REQ-025:AC-03
    - REQ-025:AC-04
    - REQ-025:AC-05
    - REQ-025:AC-06
    - REQ-025:AC-07
    - REQ-025:AC-08
    - REQ-025:AC-09
    - REQ-025:AC-10
    - REQ-025:AC-11
    - REQ-025:AC-12
    - REQ-025:AC-13
    - REQ-025:AC-14
    - REQ-025:AC-15
    - REQ-025:AC-16
    - REQ-025:AC-17
    - REQ-025:AC-18
    - REQ-025:AC-19
    - REQ-025:AC-20
    - REQ-025:AC-21
    - REQ-025:AC-22
    - REQ-025:AC-23
    - REQ-025:AC-24
    - REQ-025:AC-25
    - REQ-025:AC-26
    - REQ-025:AC-27
    - REQ-025:AC-28
    - REQ-025:AC-29
    - REQ-026:AC-01
    - REQ-026:AC-02
    - REQ-026:AC-03
    - REQ-026:AC-04
    - REQ-026:AC-05
    - REQ-026:AC-06
    - REQ-026:AC-07
    - REQ-026:AC-08
    - REQ-026:AC-09
    - REQ-026:AC-10
    - REQ-026:AC-11
    - REQ-026:AC-12
changes:
  - "plugins/bitz-github/"
  - "tests/bitz-github/"
  - ".spec/requirements/REQ-025.md"
  - ".spec/requirements/REQ-026.md"
  - ".spec/extensions/bitz-sdd/TASK-055/"
  - ".spec/extensions/bitz-quality/TASK-055/"
x-plan: PLAN-017
x-phase: P2
x-risk: Q2
---

# TASK-055 github-issue スキルの本文、返信の型、Issue のひな形を作る

## Objective

`plugins/bitz-github/skills/github-issue/` に、手順（`SKILL.md`）、返信の型（`references/replies.md`）、Issue フォームのひな形（`assets/ISSUE_TEMPLATE/`）を書く（REQ-025、REQ-026）。

- 本文と型の文は司令塔が書き、試験は `implementer` が作る。
- 道具のコードは変えない。方針は `policy` コマンドで読み、Issue は `gh` の読み取りで調べる。
- 承認、信頼できない入力、公開の前の確認、方針か道具がない場合の扱いは、`github-pr` と食い違わないように書く。人が既に決めた判断は、根拠を示して済んだものとする。
- `github-pr` は、閉じる書き方をコミットの文にも使えると読める。提案49 §6.5 と REQ-025 AC-26 に合わせて直し（`closeIssue` が `deny` なら使わないことも書く）、直した句の検分をやり直す。`github-pr` の説明に、Issue の返信と分類は `github-issue` が受け持つことも書く。

構造メモ:

- 責務: `SKILL.md` は手順と止まる条件、`replies.md` は文の形、フォームは報告者に求める情報を受け持つ。同じ規則を2か所に書かない。
- 境界: コードの変更はない。試験の補助（本文を節と文に分ける部分）は、`github-pr` の試験のものを使い、句ごとの検査だけを加える。
- 試験の層: 句ごとの記述、コマンドと方針のキー、フォームの構文と欄は `integration`。文の意味は検分で確かめる。

## Completion Criteria

- 句の要素ごとに、記述を消すか逆の意味に変えた写しで試験が失敗することを確かめている
- 本文のコマンド、引数、方針のキーが、道具と規範に合うことを試験で確かめている
- フォームの構文を、GitHub の文書から書いた規則で確かめ、壊した写しで失敗することを確かめている
- AC-01〜AC-29（REQ-025）と AC-01〜AC-12（REQ-026）を `tests` に登録し、`record verify` が通過している
- 評価の道具が集めるスキルが、今と同じ7つである
- REQ-023 の試験（`test_pr_skill.py`）が通り、直した `github-pr` の `SKILL.md` の blob の ID を証拠に書いている
- 作業者と別の担当が、本文と型だけを読み、手元の合成した Issue の文から返信の案を作る確認をしている（PLAN-017 の P2 の条件）。合成した文と結果を証拠に残している
- 3つのスキルの説明が、互いの場面を取り合わないことを検分で確かめている
- 品質の計画、証拠のファイル、検分した文書の blob の ID、作業者と別の担当による独立品質レビューが記録してある
