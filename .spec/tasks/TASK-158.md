---
id: "TASK-158"
title: "記録への参照と記録の中のパスの検査を bitz-sdd（0.24.0）に実装し、試験と検証を終える"
status: "open"
relations:
  addresses:
    - REQ-040:AC-07
    - REQ-040:AC-08
    - REQ-040:AC-09
    - REQ-040:AC-11
  requires:
    - TASK-157
changes:
  - "plugins/bitz-sdd/"
  - "fixtures/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-040.md"
  - ".spec/extensions/bitz-sdd/TASK-158/"
  - ".spec/extensions/bitz-quality/TASK-158/"
x-plan: PLAN-036
x-phase: P2
x-risk: Q2
---

# TASK-158 記録への参照と記録の中のパスの検査を bitz-sdd（0.24.0）に実装し、試験と検証を終える

## Objective

TASK-157 で確定した規範、スキーマ、fixture に沿って実装する。実装と試験は `implementer` に委ね、司令塔が検収する。`REQ-040` は、`tests` の登録と、Verification の、試験を登録していないと書いた文だけを変え、規範文は変えない。

`changes` に規範と fixture を含むのは、実装中に見つけた規範の誤りを司令塔が直せるようにするためである。fixture の直しは `fixture-author` に委ね、実装とは別のコミットにする。期待値は、実装に合わせて変えない。

構造メモ:

- 責務: 新設の純粋核は3つとする。`bitz_sdd.record_markers` は、例の印とパスの印を読み、印の誤りと余った印を求める。`bitz_sdd.record_refs` は、行から記録の ID と記録へのリンクを見つける。`bitz_sdd.record_paths` は、行からパスを見つけ、コミットの ID が効く範囲と除くものを当てる。新設の外殻 `bitz_sdd.separation_rules` は、今の版と基準版の文書、ルートの直下の名前、文書の生成の出力先を集め、純粋核に渡して診断と構造キーを作る。既存の `lint_diff` は、新しい警告の相殺を加える。
- 境界: 純粋核は、行と、コードブロック、見出し、リンクの位置を値で受け取り、見つけたものの行と値を返す。ファイル、Git、設定、スキーマを読まない。3つを `tests/tools/arch-config.json` の `pureCore` に登録する。本文の字句は既存の `textdoc` で読み、外殻が値に直して渡す。基準版で読むファイルを増やすのは、既存の `basever` に置く。
- 試験の層: AC-07 と AC-08 の字句、除き方、印の判定と、AC-09 の相殺は `unit` 層。設定、基準版、Git のない場所、分離を採らない場合（AC-11）は `integration` 層。4つの AC を受入れ fixture（`conformance`）でも確かめる。

## Completion Criteria

- 受入れ fixture が、`--hash-seed` を変えた場合も全件一致し、`bitz-sdd` の試験が全部通る。
- `REQ-040` の `tests` に AC-07、AC-08、AC-09、AC-11 の試験を登録し、`bitz-sdd record verify` が `passed` になる。
- 設定のないこのリポジトリで、`lint` の結果（`message` と `toolVersion` を除く）が、着手前の版と同じである。
- ArchCheck の違反が0件で、変えた行の分岐を計測し、通っていない分岐を説明している。
- 版の表示、導入の説明、コマンドの使い方が `0.24.0` にそろい、固定した複製と、導入のコマンドは変えていない（P3 で進める）。
- 品質計画と独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
