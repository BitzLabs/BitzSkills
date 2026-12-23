---
id: "TASK-053"
title: "github-pr スキルを書き、このリポジトリの作業で試す"
status: "open"
relations:
  addresses:
    - REQ-020:AC-07
    - REQ-021:AC-04
    - REQ-021:AC-16
    - REQ-022:AC-03
  requires:
    - TASK-052
changes:
  - "plugins/bitz-github/"
  - "tests/bitz-github/"
  - "AGENTS.md"
  - ".spec/extensions/bitz-sdd/TASK-053/"
  - ".spec/extensions/bitz-quality/TASK-053/"
x-plan: PLAN-015
x-phase: P3
x-risk: Q2
---

# TASK-053 github-pr スキルを書き、このリポジトリの作業で試す

## Objective

`plugins/bitz-github/skills/github-pr/SKILL.md` を書き、このリポジトリの実際の1つの作業で試す。スキルが道具の結果に従って止まることを、対象の規範文（確かめられない場合、承認の後にコミットが変わった場合、人の承認が要る場合、統合していない作業がある場合）について確かめる。

スキルに書くこと:

- 開始、コミット、PR の作成、CI の確認、統合、片付けの手順と、それぞれで使う確認（提案49 §7、ADR-111）
- 書き込みごとに、方針の自動化の値と利用者の指示を確かめること。確認の結果を承認の代わりにしないこと
- 統合のときに、確かめたコミットの ID を指定すること。承認の後に状態が変わったら、承認を取り直すこと
- 信頼できない入力と、公開する前の確認（提案49 §3.3、§3.4）
- `github-setup` がない場合と、方針がない場合に止まること
- リポジトリの規則（AGENTS.md など）が優先すること

コードは変えない。道具の欠陥が見つかったら、別の TASK とする。

## Completion Criteria

- スキルの本文にあるコマンドと引数が、道具と合うことを試験で確かめている
- 評価の道具が集めるスキルが、今と同じ7つである
- 試行の記録が JOURNAL にあり、行った書き込み、承認、止まった場面、スキルの直すべき点を書いている
- AGENTS.md に、このリポジトリで `github-pr` を使う範囲を書いてある
- 品質の計画、証拠のファイル、作業者と別の担当による独立品質レビューが記録してある
