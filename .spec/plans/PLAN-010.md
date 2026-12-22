---
id: PLAN-010
title: "試験の層と構造の規範をスキルに統合する（提案44 Step 3）"
status: draft
phases:
  - id: P1
    title: "決定と要求"
    exit:
      - spec: {id: REQ-014, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が ADR-108 を承認し、状態を accepted にした
      - manual: 独立の検分で、ADR-108 と REQ-014 に重大な指摘が残っていない
  - id: P2
    title: "スキルの正本と試験"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: スキルの単体試験と評価契約の監査（evals/skills/validate.py audit）が通り、4つのスキルの description が変わっていないことを確かめて記録した
  - id: P3
    title: "固定した複製の更新と記録"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - quality: {scope: phase}
      - manual: 固定したコミットと複製の一致を試験で確かめ、結果と残件を提案44 と提案48 に書いた
---

# PLAN-010 試験の層と構造の規範をスキルに統合する（提案44 Step 3）

## 目的

[提案44](../../docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md) の Step 3 を行う。Step 2 で確かめた試験の層と構造の基準を、
`sdd-plan`、`sdd-implement`、`quality-plan`、`quality-review` の規範にする。決定は ADR-108、要求は REQ-014 に書く。

## 扱わないこと

- TypeScript、C#、Python の雛形と、言語別・種別ごとの手順（Step 4）
- モデルの動作の評価と認定。新規開発での実地の適用（Step 4）
- 提案44 §8.4.4 の残件4と §8.5.3 の残件5〜8、CI の変更
- Core、`bitz-sdd` の CLI、品質の記録のスキーマの変更

## 確かめた事実（2026-12-22、`4f676832`）

- `.spec/bitz.yaml` のコマンド`skills` には`jsonschema` がなく、`validate_quality.py` を使う試験は`ModuleNotFoundError` で失敗する（`test_quality_contracts.py` で確かめた）。CI の手順は`--with jsonschema==4.23.0` を付けている
- 品質の評価の実行器（`evals/skills/quality/evaluate.py` の`setup`）は、ケースのスキル1つだけを複製する。`quality-review` のケースでは、`../quality-plan/` の正本へのリンクが切れる（コードを読んで確かめた）
- `.agents/skills/` は7つのスキルを1つのディレクトリに並べる。`plugins/` では、`sdd-*` から`quality-plan` への相対パスがこれと違う。同じプラグインの中の`../quality-plan/` は、両方で同じである
- `tests/skills/test_quality_contracts.py` は、`bitz-quality` の文書のリンクがプラグインの中で解決することを求める
- 品質の計画の`evidencePlan` は、証拠の ID を自由な文字列で持つ。層と構造の証拠を加えるのに、スキーマの変更は要らない見込みである（P2 の試験で確かめる）。同じ ID を取得済みと不足の両方に入れると形式の検査で不正になるので、計測、説明、代わりの確認で ID を分ける
- `bitz check --full` と`bitz-sdd lint` は、草案を作る前に`passed` だった

## 利用者が決める論点

| # | 論点 | 案 | 理由 |
|---|---|---|---|
| 1 | Q2 以上での分岐カバレッジの扱い（D2・D4 と D20 の食い違い） | 計測と、通っていない分岐の説明を必須とし、85%は目安にとどめる（ADR-108 の Decision 4） | `unit` の層だけのデータでは、試験のある変更も85%を下回りうる。参考の計測は60.00%だった。D2・D4 の「85%以上で必須」を改める |
| 2 | 層のコマンドや検査の道具がないプロジェクトの扱い | 試験は既存のコマンドで必ず実行する。依存の検査は直接の確認で、分岐の計測は分岐と試験の対応表で代えてよい。道具がないことを記録する（同 Decision 6） | 道具の導入を前提にすると、既存のプロジェクトでスキルを使えない。D2 の「初日から強制」と「`arch` の静的検査を必須」を、既存のプロジェクトについて緩めることになる |
| 3 | スキルの動作の確認をこの PLAN で行うか | 行わず、Step 4 の実地の適用で確かめる | 文の試験と独立の検分までをこの PLAN で終える。その間、モデルが規範のとおり動くことは未確認のまま残る |

## 進め方

TASK は、REQ-014 の承認の後に作る。ID は、作る前に`origin/main` を取り込んで決める。

| 予定の TASK | 段階 | 内容 | 帯 |
|---|---|---|---|
| 正本を作り、品質管理の2スキルから使う | P2 | `structure-and-tests.md`、`quality-plan`、`quality-review`、README と版、試験、REQ-014 の`tests`、`.spec/bitz.yaml` のコマンド`skills` への`jsonschema` の追加 | Q2 |
| SDD の2スキルに手順の要約を加える | P2 | `sdd-plan`、`sdd-implement` とその参照資料、版、試験。1件目が done になってから行う | Q2 |
| 用語集と設計書を合わせる | P2 | 用語集に純粋核、外殻、試験の層、分岐カバレッジを加え、「品質属性と安全境界」から ADR-108 を参照する | Q0 |
| 固定した複製を更新し、結果を書く | P3 | `.agents/`、`AGENTS.md` の導入のコマンド、提案44、提案48。P2 を`main` に統合した後のコミットに固定する | Q2 |

- スキルの本文と参照資料は規範の文なので、司令塔が書く。試験は、Skill ツールとスキルを使わないことを指示して委譲する。検分は`reviewer` が行う
- P1 で REQ を承認してから P2 で試験を登録するまで、引数を付けない`bitz verify` は`CTX-COVERAGE-TEST-001` で止まる。CI は`bitz verify` を実行しないので受け入れる
- P3 の PR は、固定したコミットの ID を記録するので、マージコミットで統合する
- 品質の評価の実行器は、この PLAN では直さない。今ある評価の結果は、版を固定した過去の記録である。次に`quality-review` を評価する前に直すことを、残件として提案44 に書く

## 経過の記録

- 2026-12-22: 草案（`5383a87c`）を`reviewer` が独立に検分し、FAIL（重大1件、中8件、軽微8件）。重大は、ADR-108 の Decision 6 が試験の実行まで読解で代えられると読め、D2 を断りなく緩めていたことである。
  代えられるものを分け、改める決定を Decision 7 に列挙した。`verify` の使い分け、提案44 §8.4.5 の引渡し事項、`sdd-implement` の義務、依存の違反の重大度を加え、REQ-014 の規範文を1文1結果に分けた。
  評価の実行器のリンク切れは残件とし、ほかの指摘は反映した
