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

TASK-157 で確定した規範、スキーマ、fixture に沿って実装する。実装と試験は `implementer` に委ね、司令塔が検収する。`REQ-040` は、`tests` の登録と、Verification のうち AC-02、AC-07〜AC-09、AC-11 の項目と、試験を登録していないと書いた文だけを、実装の後の事実に合わせる。AC-02 は、記録への参照を AC-07 の検査で見て、検査が見つけないもの（略記の ID、例の印が隠す同じ番号、ID もリンクもない言及）と、提案資料と作業の文書へのリンクを、独立の検分で見ると書く。規範文と求めの意味は変えない。

`changes` に規範と fixture を含むのは、実装中に見つけた規範の誤りを司令塔が直せるようにするためである。fixture の直しは `fixture-author` に委ね、実装とは別のコミットにする。期待値は、実装に合わせて変えない。

構造メモ:

- 責務: 新設の純粋核は3つとする。`bitz_sdd.record_markers` は、例の印とパスの印を読み、印の誤りと余った印を求める。`bitz_sdd.record_refs` は、行から記録の ID と記録へのリンクを見つける。`bitz_sdd.record_paths` は、行からパスを見つけ、コミットの ID が効く範囲と除くものを当てる。新設の外殻 `bitz_sdd.separation_rules` は、今の版と基準版の文書、ルートの直下の名前、文書の生成の出力先を集め、純粋核に渡して診断と構造キーを作る。既存の `lint_diff` には、新しい警告の相殺を加える。既存の `diagnostics` と `task_done_core` は、新しい診断に限り、構造キーも、まとめる鍵と並べる鍵に加える。`textdoc` のリンクには、行の中の範囲を加える。
- 境界: 純粋核は、行と、コードブロック、見出し、リンクの位置を値で受け取り、見つけたものの行と値を返す。ファイル、Git、設定、スキーマを読まない。字句の定数はスキーマに置き、外殻が値で渡す。3つは互いを読み込まない。`record_refs` は、コードブロックと印の行を除いた ID の全部を、例の印を当てる前の形で返す。`record_paths` は、初めの要素とコミットの ID で除く前の候補（規範が除くリンクは入れない）も返す。外殻がこの2つを `record_markers` の余りの判定に渡す。3つを `tests/tools/arch-config.json` の `pureCore` に登録する。本文の字句は既存の `textdoc` で読み、外殻が値に直して渡す。基準版で読むファイルを増やすのは、既存の `basever` に置く。
- 試験の層: AC-07 と AC-08 の字句、除き方、印の判定と、AC-09 の相殺は `unit` 層。設定、基準版、Git のない場所、分離を採らない場合（AC-11）は `integration` 層。4つの AC を受入れ fixture（`conformance`）でも確かめる。

構造メモが TASK-157 の規範と違えば、規範に従い、着手の前にメモを直す。

## Completion Criteria

- 受入れ fixture が、`--hash-seed` を変えた場合も全件一致し、`bitz-sdd` の試験が全部通る。
- TASK-157 の一覧にある、fixture で作れない場面の全部に試験がある。ないものは理由を示している。
- `REQ-040` の `tests` に AC-07、AC-08、AC-09、AC-11 の試験を登録し、`bitz-sdd record verify` が `passed` になる。
- 分離を採ると設定していないこのリポジトリの、同じコミットの内容に、着手前の道具と新しい道具を当て、`lint`、`lint --only-new-warnings`、`plan status` の結果（`message` と `toolVersion` を除く）が同じである。
- ArchCheck の違反が0件で、変えた行の分岐を計測し、通っていない分岐を説明している。
- 版の表示と、`plugins/bitz-sdd/` の README と規範の README の版ごとの説明（抜けている `0.23.0` を含む）が `0.24.0` にそろい、固定した複製、ルートの README、共通ルールの導入のコマンドは変えていない（P3 で進める）。
- 品質計画と独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
