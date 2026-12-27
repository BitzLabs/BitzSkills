---
id: "TASK-105"
title: "4つのプラグインを、このリポジトリの外で導入して使える形に整える"
status: "open"
relations:
  addresses: [REQ-037:AC-03, REQ-037:AC-04, REQ-037:AC-05, REQ-037:AC-06, REQ-037:AC-07, REQ-037:AC-08]
changes:
  - "README.md"
  - "plugins/"
  - "AGENTS.md"
  - "agents/"
  - "tests/skills/"
  - "tests/tools/"
  - "tests/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - ".github/workflows/ci.yml"
  - ".spec/bitz.yaml"
  - ".spec/technical/TECH-005.md"
  - ".spec/requirements/REQ-037.md"
  - ".spec/decisions/ADR-016.md"
  - ".spec/decisions/ADR-090.md"
  - ".spec/decisions/ADR-091.md"
  - ".spec/extensions/bitz-sdd/TASK-105/"
  - ".spec/extensions/bitz-quality/TASK-105/"
x-plan: PLAN-030
x-phase: P3
x-risk: Q2
---

# TASK-105 4つのプラグインを、このリポジトリの外で導入して使える形に整える

## Objective

ADR-116 を効かせる最初の変更である。導入の定義とタグはまだ置かない（TASK-108）。

- ルートに README を作る。Core の CLI の導入、更新、取り除く手順と、スキルをまだ公開していないことを書く。
- 4つのプラグインに `LICENSE` と `.claude-plugin/plugin.json` をそろえ、`bitz-github` に README を加える。`plugins/` を変えるので、4つの版を上げる。`bitz-sdd` は CLI の版も上がるので、受入れの fixture の版の値（`toolVersion` と `TOOL_VERSION`）だけを、`fixture-author` が別のコミットで替える。
- 読まれるファイルから、外を指す参照をなくす。保守者向けの手順（試験、公開、タグの付け方）は `agents/` に移す。移す時に、Core の公開の手順から `plugin.json` と CLI の版の一致を外し、`bitz-sdd` の README から `bitz-sdd-v<版>` のタグと、手元のディレクトリからの導入を外す。
- 引渡しの形式（`evals/skills/schemas/handoff.schema.json`）は、`sdd-implement` の参照資料に写しを置き、同じ内容であることを試験で確かめる。`evals/` は変えない。`bitz-quality` からは、スキルの名前で示す。
- 版の検査の道具を作る。比べる元は、基準版（`main`）の定義が指すタグとし、作業ツリーの定義は使わない。タグを引数で指すこともできる。比べる先は、定義を変える PR では新しい定義が指すタグの内容、タグを付ける前は対象のコミットの内容とする。CI では、定義を変える PR でだけ動かす。タグを付ける前は、公開の手順の中で動かす。
- TECH-005 §1、`AGENTS.md` の版のタグの規則と公開の手順の場所を、提案52 §7.1 と §7.3 の案で改める。TECH-005 は、改めることの承認を得てから `draft` に戻してコミットし、直した文を示して再承認を得る。`approved` に戻るまで、`main` に統合しない。
- `bitz-quality` の `core-compatibility.json` の `pluginVersion` が、CLI の版と分かるようにする。
- ADR-016、ADR-090、ADR-091 の `Notes` と `Revision History` に、ADR-116 による改訂を書き足す。

Core の CLI のソースと、CLI の動作は変えない。固定した複製（`.agents/`）も変えない。

構造メモ:

- 責務: 配布物の試験は「1つのチェックアウトの中で、プラグインが REQ-037 の形を満たすか」を、版の検査の道具は「組合せのタグの時から変わったプラグインの版が、大きくなっているか」を判定する。
- 境界: 版の検査の純粋核は、プラグインごとの、変わったファイルの一覧、前の版、今の版を受け取り、上げ忘れの一覧を返す。Git の読み取りと、定義の読み込みは外殻が行う。道具は書き込まない。
- 試験の層: AC-03、AC-04、AC-05、AC-08 は `arch`（`tests/skills/`）。AC-06 は、純粋核を `unit`、一時の Git リポジトリを使う外殻を `integration`（どちらも `tests/tools/`）。AC-07 は、文を `arch` で、導入先での動きを TASK-107 で確かめる。

## Completion Criteria

- REQ-037 の AC-03〜AC-08 の試験が `tests` に登録され、`bitz-sdd record verify` が `passed` になる。AC-06 は、定義がない時に比べないことと、`bitz-quality` のスキーマだけを変えた時に `bitz-sdd` の上げ忘れを見つけること、定義を新しいタグに進める変更でも前のタグからの上げ忘れを見つけることも試験する。
- どの試験も、違反を1つ入れた写しで失敗する。
- 移す前の保守者向けの手順に、行き先のないものがない。
- TECH-005 が、直した文について利用者の承認を得て `approved` に戻っている。
- 基準版との差で、`plugins/bitz-core/src/` に変更がなく、`plugins/bitz-sdd/src/` の変更が版の値だけである。
- 前からある試験が通る。`fixtures/bitz-sdd/` の監査が問題0件で、受入れが全件一致する。
- 品質計画、証拠、独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
