---
id: "TASK-056"
title: "このリポジトリに Issue のひな形とラベルを置き、github-issue を試す"
status: "done"
relations:
  addresses:
    - REQ-025:AC-22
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

次の順で行う。フォームも方針も、既定のブランチに入った後に効くので、PR は2つに分かれる。

1. 方針の `issue.*` の値（返信の言語、返信を待つ日数、ラベルの名前）と、空の Issue の可否や非公開の窓口への案内（`config.yml`）を置くかを、利用者が決める。
2. 足りないラベル（`needs-triage`、`needs-info`、`accepted` の見込み）を作る。`github-issue` の手順の外の、設定の変更である。名前、色、説明を示して利用者の承認を得てから、司令塔が行う。
   方針より先に作る。逆にすると、`check` が不一致になる。
3. ひな形を `.github/ISSUE_TEMPLATE/` に写し、方針のキーを `.github/bitz-github.toml` に書いて、PR を統合する。
4. `github_setup.py check` の一致と、GitHub の画面でのフォームの表示を確かめる。
5. 実際に対応が要る1件を Issue にし、受付から完了までを `github-issue` の手順で行う。書き込みは、どれも文面を示して利用者の承認を得る。
6. 試行の記録と、`AGENTS.md` の使う範囲を、2つ目の PR で加える。

## Completion Criteria

- `github_setup.py check` が、方針と GitHub の設定の一致を示している
- 試行の記録に、行った書き込み、承認、止まった場面、起きなかった止まる場面、手順と違った点、直すべき点を書いている
- 本文か型を直した場合は、REQ-025 と REQ-026 のすべての試験が通り、直した句の検分をやり直している
- `record verify` が通過し、品質の計画、証拠のファイル、独立品質レビューが記録してある
