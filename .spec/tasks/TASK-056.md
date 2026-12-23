---
id: "TASK-056"
title: "このリポジトリに Issue のひな形とラベルを置き、github-issue を試す"
status: "open"
relations:
  addresses:
    - REQ-025:AC-16
    - REQ-026:AC-01
    - REQ-026:AC-06
  requires:
    - TASK-055
changes:
  - "plugins/bitz-github/skills/github-issue/"
  - "tests/bitz-github/"
  - ".github/ISSUE_TEMPLATE/"
  - ".github/bitz-github.toml"
  - "AGENTS.md"
  - ".spec/extensions/bitz-sdd/TASK-056/"
  - ".spec/extensions/bitz-quality/TASK-056/"
x-plan: PLAN-017
x-phase: P3
x-risk: Q2
---

# TASK-056 このリポジトリに Issue のひな形とラベルを置き、github-issue を試す

## Objective

1. ひな形を `.github/ISSUE_TEMPLATE/` に写し、GitHub の画面で表示を確かめる。
2. 方針の `issue.*` のキーを `.github/bitz-github.toml` に書く。
   値は利用者が決める: 返信の言語、返信を待つ日数、ラベルの名前。
3. 足りないラベル（`needs-triage`、`needs-info`、`accepted` の見込み）を GitHub に作る。設定の変更なので、名前、色、説明を示して利用者の承認を得てから行う。
   方針の統合より先に作る。逆にすると、`check` が不一致になる。
4. 実際に対応が要る1件を Issue にし、受付から完了までを `github-issue` の手順で行う。Issue の作成、返信、ラベル、クローズは、どれも文面を示して利用者の承認を得る。
5. `AGENTS.md` に、このリポジトリで `github-issue` を使う範囲を書く。

## Completion Criteria

- `github_setup.py check` が、方針と GitHub の設定の一致を示している
- 試行の記録に、行った書き込み、承認、止まった場面、起きなかった止まる場面、手順と違った点、直すべき点を書いている
- 本文か型を直した場合は、試験が通り、直した句の検分をやり直している
- `record verify` が通過し、品質の計画、証拠のファイル、独立品質レビューが記録してある
