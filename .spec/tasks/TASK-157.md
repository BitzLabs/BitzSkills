---
id: "TASK-157"
title: "仕様から記録への参照と、記録の中のパスを見つける検査の規範・スキーマ・受入れ fixture を作る"
status: "open"
relations:
  addresses:
    - REQ-040:AC-07
    - REQ-040:AC-08
    - REQ-040:AC-09
    - REQ-040:AC-11
  requires: []
changes:
  - "plugins/bitz-sdd/spec/"
  - "plugins/bitz-sdd/schemas/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-157/"
  - ".spec/extensions/bitz-quality/TASK-157/"
x-plan: PLAN-036
x-phase: P2
x-risk: Q2
---

# TASK-157 仕様から記録への参照と、記録の中のパスを見つける検査の規範・スキーマ・受入れ fixture を作る

## Objective

NOTE-029 の案1〜案6を元に、2つの検査（参照、パス）、印、拡張の設定 `recordSeparation` の規範とスキーマを定め（`0.24.0`）、規範だけを根拠に受入れ fixture を作る。規範とスキーマは司令塔が書き、検分を受けて確定した後に、fixture を `fixture-author` に委ねる。

NOTE-029 が決めずに渡した点は、規範で次のとおり定める。規範を書く中で変える方がよいと分かれば、理由を示し、利用者に見える動作が変わるものは利用者に聞く。

- 結果の診断に、ID やパスを示す任意の欄を1つ設ける。欄がなければ、同じ行の2件を `message` でしか見分けられない。今ある診断には出さない。
- 略記の ID（`ADR-002・003` の `003`）は見ない。限界として規範に書く。
- Git のリポジトリの外では、ルートの直下のディレクトリの名前を使い、エラーにしない。リポジトリがあるのに Git で読めない場合は、黙って別の読み方に替えず、共通契約の基準版の節に合わせて扱いを定める。
- 診断のコードの名前。

NOTE-029 の案のうち、REQ-040 の意味を変えないと成り立たないものが見つかれば、止めて利用者に示す。

## Completion Criteria

- 規範が、NOTE-029 の案1〜案6の項目と上の4点を、当たる例と当たらない例を付けて定めている。共通契約（§6.1 のまとめ方と並べ方、§7、§8、§9、§10）、差分の規範（15_lint_diff の §3〜§6）、`task done` の規範（§3）、fixture の形式が、食い違わずに改められている。案と違えた点は、理由を JOURNAL に残している。
- 分離を採らないワークスペースでは、今ある診断、並び、状態、終了コードが変わらないことを、規範と fixture で示している。例外は、`recordSeparation` を書いた時の設定の検査だけである。
- 基準版にも今の版の設定を当て、採る設定を加えただけの変更で、前からある警告を増えたとしない fixture がある。`--only-new-warnings` と `task done` の両方で確かめる。
- fixture が規範だけを根拠に作られ、新しい診断のそれぞれに、出る例と出ない例がある。1本の履歴で作れない場面は、実装の試験に渡す一覧にしている。
- `validate_fixtures.py` と fixture の道具の試験が通る。実装を要する fixture が通らないことは、TASK-158 まで許す。
- 品質計画と独立の品質レビューが記録され、`critical` と `major` の指摘が残っていない。
