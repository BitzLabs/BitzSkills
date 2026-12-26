---
id: "TASK-047"
title: "GitHub の設定のチェックと、github-setup スキルの初版を作る"
status: "done"
relations:
  addresses:
    - REQ-017:AC-01
    - REQ-017:AC-02
    - REQ-017:AC-03
    - REQ-017:AC-04
    - REQ-017:AC-05
    - REQ-017:AC-06
    - REQ-017:AC-07
    - REQ-017:AC-08
    - REQ-017:AC-09
    - REQ-017:AC-10
    - REQ-017:AC-11
    - REQ-017:AC-12
    - REQ-017:AC-13
    - REQ-017:AC-14
    - REQ-017:AC-15
    - REQ-017:AC-16
    - REQ-017:AC-17
    - REQ-017:AC-18
    - REQ-017:AC-19
    - REQ-017:AC-20
  requires:
    - TASK-046
changes:
  - "plugins/bitz-github/"
  - "tests/unit/bitz-github/"
  - "tests/bitz-github/"
  - "tests/tools/arch-config-github.json"
  - "evals/skills/cli.py"
  - "evals/skills/suites/"
  - "tests/skills/"
  - ".github/workflows/ci.yml"
  - "tests/tools/test_repo_wiring.py"
  - ".spec/bitz.yaml"
  - "AGENTS.md"
  - ".spec/requirements/REQ-017.md"
  - ".spec/extensions/bitz-sdd/TASK-047/"
  - ".spec/extensions/bitz-quality/TASK-047/"
x-plan: PLAN-012
x-phase: P3
x-risk: Q2
---

# TASK-047 GitHub の設定のチェックと、github-setup スキルの初版を作る

## Objective

規範に項目と比較の規則を加え、SettingsCheck を作る（REQ-017）。`github-setup` スキルの初版として、方針の草案を作る手順と、チェックを実行して結果を説明する手順を書く。
あわせて、`evals/skills/` の評価の道具が集めるスキルを、評価の対象のプラグインに限る（ADR-110 の Consequences）。
設定の適用を求められたら、この版ではできないことを伝えて止まるように書く。

構造メモ:

- 責務: 取得は、GitHub の応答を項目の実際の値か、確かめられない理由に直す。比較は、方針と実際の値から、項目の結果を返す。表示は、結果を JSON かテキストに直す。
- 境界: 応答の解釈、保護の合成、比較、終了コードの決定、表示の組立てを純粋核とする。`gh` の起動と標準出力への書き出しを外殻とする。外殻は GET の要求だけを作れる形にする。
- 試験の層: AC-02〜AC-04、AC-10〜AC-12、AC-20 の判定は `unit`、AC-01、AC-05〜AC-09、AC-14〜AC-20 の結合は `gh` の代役を使う `integration`、AC-13 は `e2e` で確かめる。AC-05〜AC-09 と AC-14〜AC-17 の判定は `unit` でも確かめる。

## Completion Criteria

- 規範に、すべての項目の API、比較の規則、利用不可と確認不能を見分ける応答の形がある
- 規範に、ルールセットと従来のブランチ保護を合成する規則がある。承認の数、必須のチェック、迂回できる者（従来の保護の管理者への適用を含む）、許可する統合の方法を含む
- 従来のブランチ保護だけ、ルールセットだけ、両方、組織のルールセットの各場合を試験で確かめている
- 権限の不足で項目を省いた応答、404、通信の失敗を、一致としない試験がある
- 片方の保護だけを読めない場合に、証明できる項目だけが一致か不一致になる試験と、片方か両方が利用不可の場合の試験がある
- ラベル、チェック、PR の一覧が2ページ以上ある試験と、途中のページで失敗する試験がある
- 代役が受け取った要求がすべて GET であることを試験で確かめている
- AC-01〜AC-20 を REQ-017 の `tests` に登録し、`record verify` が通過している
- このリポジトリで実行した結果と、同じ時点の `gh api` の結果を比べた記録と、非公開のリポジトリと権限のない公開リポジトリでの結果（非公開のリポジトリの名前は書かない）が JOURNAL にある
- `github-setup` の本文に、設定を変える操作がない
- スキルの単体試験と、評価の契約の監査が通過している。評価の道具が集めるスキルは、`github-setup` を置いた後も同じ7つである
- 専用の設定で、依存の向きと分岐カバレッジの検査を実行し、通っていない分岐を1つずつ説明している
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
