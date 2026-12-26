---
id: "TASK-053"
title: "github-pr スキルを書き、このリポジトリの作業で試す"
status: "done"
relations:
  addresses:
    - REQ-023:AC-01
    - REQ-023:AC-02
    - REQ-023:AC-03
    - REQ-023:AC-04
    - REQ-023:AC-05
    - REQ-023:AC-06
    - REQ-023:AC-07
    - REQ-023:AC-08
    - REQ-023:AC-09
    - REQ-023:AC-10
    - REQ-023:AC-11
    - REQ-023:AC-12
    - REQ-023:AC-13
    - REQ-023:AC-14
  requires:
    - TASK-052
changes:
  - "plugins/bitz-github/"
  - "tests/bitz-github/"
  - "AGENTS.md"
  - ".github/bitz-github.toml"
  - ".spec/requirements/REQ-023.md"
  - ".spec/extensions/bitz-sdd/TASK-053/"
  - ".spec/extensions/bitz-quality/TASK-053/"
x-plan: PLAN-015
x-phase: P3
x-risk: Q2
---

# TASK-053 github-pr スキルを書き、このリポジトリの作業で試す

## Objective

`plugins/bitz-github/skills/github-pr/SKILL.md` を書き、このリポジトリの実際の1つの作業で試す（REQ-023）。あわせて、このリポジトリの方針ファイルに、TASK-050 で加えたキーを今の AGENTS.md に合わせて書く。

スキルに書くこと:

- 開始、コミット、PR の作成、CI の確認、統合、片付けの手順と、それぞれで使う確認（提案49 §7、ADR-111）
- 書き込みごとに、方針の自動化の値と利用者の指示を確かめること。確認の結果を承認の代わりにしないこと
- 統合のときに、確かめたコミットの ID を指定すること。承認の後に状態が変わったら、承認を取り直すこと
- 信頼できない入力と、公開する前の確認（提案49 §3.3、§3.4）
- `github-setup` がない場合、方針に誤りがある場合、方針の有無を確かめられない場合は止まり、方針がないと確かめられた場合は、書き込みのたびに人の承認を得ること
- リポジトリの規則（AGENTS.md など）が優先すること

道具のコードは変えない。道具の欠陥が見つかったら、別の TASK とする。

## Completion Criteria

- スキルの本文にあるコマンドと引数が、道具と合うことを試験で確かめている
- 句ごとに、記述を消すか逆の意味に変えた写しで試験が失敗することを確かめている
- AC-01〜AC-14 を REQ-023 の `tests` に登録し、`record verify` が通過している
- 評価の道具が集めるスキルが、今と同じ7つである
- 試行の記録が JOURNAL にあり、行った書き込み、承認、止まった場面、起きなかった止まる場面、スキルの直すべき点を書いている
- AGENTS.md に、このリポジトリで `github-pr` を使う範囲を書いてある
- 品質の計画、証拠のファイル、作業者と別の担当による独立品質レビューが記録してある
