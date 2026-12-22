---
id: "TASK-029"
title: "パッケージ bitz の既存の2つのインポートの循環を取り除く"
status: "done"
relations: {"requires": ["TASK-028"]}
changes: ["plugins/bitz-core/src/bitz/", "tests/bitz-core/", "tests/unit/bitz-core/", ".spec/extensions/bitz-sdd/TASK-029/", ".spec/extensions/bitz-quality/TASK-029/"]
x-plan: PLAN-004
x-phase: P3
x-risk: Q2
---

# TASK-029 パッケージ bitz の既存の2つのインポートの循環を取り除く

## Objective

ADR-106 のとおり、パッケージ`bitz`の既存の2つの循環（モジュール`config`・`discovery`・`index_inputs` と、モジュール`cli`・`writecontent`・`writeops`）を、
Core の振る舞いを変えずにモジュールの間の依存を整理して取り除く。

- 実装は `implementer` へ委譲する（PLAN-004 の進め方の例外）。適合 fixture は変えない（ADR-049）
- Core の実装は AGENTS.md の「スキルの利用」の範囲の外なので、この TASK ではスキルの手順に従わない。品質の記録は、司令塔と `reviewer` がスキルを使わずに作る
- 関数`cli.main` の中の遅延のインポートは、先頭へ移さない（ADR-106 の Decision 3）
- 関数やモジュールを移すときは、公開の名前（試験が使う名前を含む）を変えない。変える必要があれば、委譲の前に司令塔へ上げる

## Completion Criteria

- ArchCheck（TASK-028）をこのリポジトリで実行し、パッケージ`bitz`の循環が0件であることを JOURNAL に書く
- AGENTS.md の検証コマンドの「Core の単体試験」「Core の unit の層の単体試験」と、Step 5 までの「Core の適合試験」が通る
- clean tree で「Gate B 認定」（`--step 5`）をローカルで実行し、root の環境で再現できない WRITE-021 のほかに失敗がないことと、root 以外のユーザーで書込みの適合試験の全件が通ることを確かめ、結果を JOURNAL に書く
  （2026-12-22 に、利用者の決定で「実行して通り」から改めた。PLAN-004 の「決めたこと」の「Gate B のローカルの認定」）
- 適合 fixture と `fixtures/` の下のファイルを変えていない
- 品質の計画と、作業者と別の担当による独立品質レビューが記録してある
