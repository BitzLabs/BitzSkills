---
id: PLAN-009
title: "依存の向き、循環、分岐カバレッジの検査を CI で実行する"
status: draft
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-008, status: approved}
      - spec: {id: REQ-013, status: approved}
      - check: clean
      - lint: clean
      - manual: 独立の検分で、REQ-008 の変更と REQ-013 に重大な指摘が残っていない
  - id: P2
    title: "道具と CI"
    exit:
      - spec: {id: REQ-008, status: approved}
      - spec: {id: REQ-013, status: approved}
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: CI の手順のシェルを取り出して、違反、想定外の例外、分岐のデータの欠けのそれぞれで失敗し、違反がなければ成功することを確かめて記録した
  - id: P3
    title: "記録"
    exit:
      - tasks: done
      - lint: clean
      - manual: main へ統合した後の CI で2つの検査が動き、基準版が push の前のコミットであることを確かめ、結果を提案44 に書いた
---

# PLAN-009 依存の向き、循環、分岐カバレッジの検査を CI で実行する

## 目的

PLAN-004 で作った ArchCheck と BranchCoverageCheck（REQ-008）は、手で実行しなければ働かない。CI で実行し、純粋核の依存の向きの違反と新しい循環が、
気付かれずに `main` に入らないようにする。あわせて、[提案44](../../docs/04.提案資料/44_共通テスト運営と構造化設計制度の設計.md) §8.4.4 の残件1と残件2を直す。

## 範囲

| 残件（提案44 §8.4.4） | 扱い |
|---|---|
| 1. 想定外の例外が終了コード1になり、違反や閾値割れと区別できない | 終了コード2に揃える。REQ-008 を変える（下の「REQ-008 の変更案」） |
| 2. 書込みの操作の `--help` が UTF-8 のバイト列を書くことを確かめる試験がない | `tests/bitz-core/` に試験を加える。Core のソースと fixture は変えない |
| 3. 2つの検査を CI に組み込んでいない | CI の手順に加える（REQ-013） |
| 4. 複雑度の目安の15を超える関数が残る | この PLAN では扱わない。手を入れるときに分ける（D10） |

このほか、次もこの PLAN では扱わない。

- 分岐カバレッジの閾値を REQ で必須にすることと、リスクの帯との連動（提案44 の Step 3）
- 純粋核に列挙するモジュールの変更
- GitHub の必須のチェックの設定の変更

## 確かめた事実（2026-12-22、`64c06eff`）

- `main` のルールで、統合に必須のチェックは「適合fixtureの監査」「Coreの単体試験」「Coreの適合試験」の3件である（`gh api repos/bitzlabs/bitzskills/rules/branches/main`）。
  「Coreの単体試験」は、ジョブ `core-unit` と `fixture-unit` がどちらも成功したときだけ成功する
- PR の CI は、`main` の先頭と PR の先頭をまとめたマージコミットをチェックアウトする（PR #536 の実行のログ）。1番目の親が `main` の側である
- ジョブ `core-unit` のチェックアウトは深さ1で、基準版のコミットを持たない。2つの検査は基準版を解決できなければ終了コード2になる
- 分岐カバレッジのデータの採取は、`bitz-core` と `bitz-sdd` を合わせて約4秒だった（この環境で1回の計測）
- `cli.py` の `--help` が UTF-8 のバイト列を書くことは `tests/bitz-core/test_cli_help_version.py` が確かめている。書込みの操作（`init`、`new`、`edit`、`status`）の `--help` は `writecontent.py` の別の経路で書き、
  `test_writeops.py` の試験は `StringIO` に差し替えるので、バイト列を見ない

## 決めること（P1 で利用者が決める）

| # | 論点 | 司令塔の案 | 理由 |
|---|---|---|---|
| 1 | 分岐カバレッジの割合で CI を落とすか | 落とさない。割合と通っていない分岐を出すだけにする | データは unit の層の試験だけで採るので、ほかの試験が通す分岐を数えない。参考の計測は60.00%で（提案44 §8.4.2）、D4 の目安85%をそのまま当てると、試験のある変更も止まりうる |
| 2 | REQ-008 の変更 | 下の変更案のとおり、想定外の例外を終了コード2にする | AC-08 と AC-09 は、AC-10〜12 に当たらなければ終了コード1か0と定めているので、REQ-008 を変えずに2にすると食い違う |
| 3 | 実行する場所 | ジョブ `core-unit` の手順に加える | 必須のチェックの設定を変えずに、違反のある PR の統合を止められる |

複雑度と引数の数は、D10 のとおり警告のままで、CI を落とさない。

## REQ-008 の変更案

承認済みの REQ の意味の変更なので、利用者の承認を得てから `outdated` へ戻してコミットし、次のとおり変えて再承認を受ける（AGENTS.md、ADR-072）。

- Intent の語に「想定外の例外」を加える: 検査の入口（`main`）が引数を読み始めてから終わるまでに起き、ほかの受入条件に理由を定めていない例外。利用者の中断（`KeyboardInterrupt`）は含めない。
  入口に入る前の異常（Python や uv の起動の失敗、道具のモジュールの読み込みの失敗）は、本REQの範囲の外とする
- AC-08 と AC-09 の条件の「AC-10〜12 のいずれにも当たらない」を「AC-10〜12 と AC-21 のいずれにも当たらない」にする
- AC-14 と AC-15 の条件の「AC-16 と AC-17〜20 のいずれにも当たらず」を「AC-16〜20 と AC-22 のいずれにも当たらず」に、AC-16 の条件の「AC-17〜20 のいずれにも当たらない」を「AC-17〜20 と AC-22 のいずれにも当たらない」にする
- 次の2件を加える
  - `[REQ-008:AC-21] [ACTOR:ArchCheck] [IF_ERROR] 想定外の例外が起きた場合 [MUST] [THEN] 例外の型と発生した位置を標準エラー出力に書き、終了コード2で終わる。`
  - `[REQ-008:AC-22] [ACTOR:BranchCoverageCheck] [IF_ERROR] 想定外の例外が起きた場合 [MUST] [THEN] 例外の型と発生した位置を標準エラー出力に書き、終了コード2で終わる。`

影響を受ける文書は、`addresses` で参照する TASK-028 と TASK-030（どちらも done）と、PLAN-004（done）である。AC-01〜20 の番号は変えない。

## 進め方

- TASK は、P1 で2つの REQ が承認されてから作る（変更の前の REQ-008 には AC-21 と AC-22 がなく、参照できないため）。ID は、作る前に `origin/main` を取り込んで決める（提案40 の発見15）

| 予定の TASK | 段階 | 内容 | 帯 |
|---|---|---|---|
| 想定外の例外を終了コード2にする | P2 | `tests/tools/arch_check.py`、`branch_coverage_check.py` とその試験。REQ-008 の `tests` に AC-21 と AC-22 を登録する | Q2 |
| 書込みの操作の `--help` の試験を加える | P2 | `tests/bitz-core/test_cli_help_version.py`。UTF-8 でないロケールの下で、4つの操作の標準出力のバイト列を確かめる。テキストの層へ書く写しで失敗することも確かめる | Q1 |
| 2つの検査を CI の手順に加える | P2 | `.github/workflows/ci.yml`、配線の試験 `tests/tools/test_repo_wiring.py`、AGENTS.md。1件目が done になってから行う | Q2 |
| 結果を提案44 に書く | P3 | 統合の後の CI の確認を含む | Q0 |

- 道具、試験、CI の変更は `implementer` へ委譲し、Skill ツールとスキルを使わないことを指示に書く。REQ、PLAN、提案資料、AGENTS.md の文言は司令塔が書く。検分は `reviewer` が行う
- `--help` の試験は Core の単体試験なので、AGENTS.md の「スキルの利用」の「使う範囲」の外として扱い、スキルの手順に従わない
- `changes` の重なる TASK（REQ-008、`tests/tools/`）は、変更がすべて終わってから証拠を集める（提案40 の発見18）
- レビューの依頼には、品質の記録を `validate_quality.py` で確かめることを書く（提案40 の発見16）
- `main` へ統合した後でなければ確かめられないことは、P2 でなく P3 の条件にした（提案40 の発見19）
