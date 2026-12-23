# TASK-050 独立品質レビューの記録（diff-review）

- 対象のコミット: `d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2`（PR #565）
- 基準版: `6cb108fdb1506b9d9e6393a42b41718f8e11adef`（検分のときの `origin/main`）
- レビューの実行 ID: `review-050-3`（1回目は `b9edcc8f4`、2回目は `f50ea7883` が対象）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した
- 3回とも同じ検分者で、実装、試験、規範、計画の作成に関わっていない。JOURNAL、PR の本文、verify の記録、`live-check.md` の記述は主張として扱い、判定の根拠にしていない
- 正とした文書: REQ-020、`plugins/bitz-github/spec/03_start_check.md`、`01_policy.md`、`02_check.md` §2、ADR-111、TASK-050、品質計画 `plan.json`
- リスク帯: Q2（計画の帯を保つ）
- 判定: PASS（`review.json` の `decision` は `ready`）。未解決の critical、major、minor は0件、info は1件

## 1. 差分の範囲

- 1回目に、基準版からの差分を読んだ。2回目と3回目は、前の対象からの差分の全行を読んだ
- 3回目の差分は、`git` に渡す設定1つ、`BASE-MISSING` の文1つ、規範の2か所、試験1件と、記録、`live-check.md`、JOURNAL である
- `bitz check TASK-050 --base origin/main` は終了コード1だった。範囲の外とされたのは `docs/` の生成物3件だけで、独立したコミット `b9edcc8f4` に分かれている
- verify の記録と `live-check.md` が対象としたコミット（`7e213cd610c2f15e3abb40d8a4d8aa72ff44da50`）から対象のコミットまでの差は、記録、`live-check.md`、JOURNAL だけである

## 2. 再実行した検査（3回目の対象）

| 検査 | 終了コード | 結果 |
|---|---|---|
| bitz-github の unit | 0 | 211件 |
| bitz-github の integration | 0 | 151件 |
| 上の2つをまとめた実行（CPython 3.13、3.14） | 0 | 362件ずつ |
| `tests/tools/test_*.py` | 0 | 243件 |
| スキルの単体試験 | 0 | 370件 |
| ArchCheck、BranchCoverageCheck | 0 | 違反0件、98/98（`arch.md`、`branch-coverage.md`） |
| `bitz context TASK-050 --purpose verify` | 0 | `passed` |
| `bitz check TASK-050`、`bitz check --full` | 0 | `passed` |
| `bitz verify TASK-050` | 0 | `passed`（integration 46件、unit 49件） |
| `bitz-sdd lint`、`bitz-sdd doc build --check` | 0 | 誤り0件（lint の警告19件は、この変更で触れていない文書の用語である） |

## 3. 2回目の所見の対応

| 所見 | 対象のコミットでの結果 |
|---|---|
| minor: 入れ子のサブモジュールの変更が、`diff.ignoreSubmodules=all` で隠れる | 解消。全体の設定でも、サブモジュール自身の設定でも、追跡中の変更と追跡していないファイルのどちらも `worktree` になった。作業ツリーと `.git` は変わらず、入れ子の fsmonitor のフックも起動しなかった。設定を外す変異で、加わった試験が失敗した |
| info: 「指すリモートがない」と示す URL | 「指すと確かめられるリモートがない」に改まり、事実と合う |
| info: サブモジュールの中の `assume-unchanged` | 調べないことが規範 §2 に書かれた |

**残る限界（info）**: サブモジュールの中の設定で、入れ子のサブモジュールを名前で指定して無視している場合（`submodule.nested.ignore=all`）は、変更があっても `ready`、`current` になる。1段目のサブモジュールの同じ設定では、見落とさない。

## 4. 1回目と2回目に見つけて解消した所見

| 所見 | 解消の確認 |
|---|---|
| major: チェリーピックと打ち消しの列の途中を見落とす | 2回目に、同じ手順で `worktree` と `cherry-pick`、`revert` になることを確かめた |
| minor: サブモジュールの追跡していないファイル、部分クローンでの取得、SSH の別名のリモート、変更を見ない指定 | 2回目に、それぞれの再現の手順で確かめた。加わった試験は変異を検出した |
| info: まだコミットのない同じ名前のブランチ、clean フィルター、試験の不足の3つ | 2回目に確かめた |

## 5. 前の回の結果をもとにする範囲

3回目の差分が触れていないので、次は確かめ直していない。登録された試験は、すべて再実行した。

- 名前の衝突、起点の比較、別名のリモートの緩め方（10通りの URL）、置き場所、除外の規則の突き合わせ
- 方針のキーの追加による `policy` と `check` の結果の違い（補われた3つの値だけ）
- 終了コード、想定外の例外、出力の安全
- 変異: 1回目に59通りのうち52通り、2回目に36通りのすべてを検出した。1回目の試験の不足による4通りは、2回目に検出した

## 6. 実際のリポジトリでの再実行

`live-check.md` の8つの名前と、ほかの1つの名前で実行し、別に書いたスクリプトで `gh api` の GET と `git` の読み取りから求めた理由、起点、始める場所と比べた。9つともすべて合い、実行の前後で Git の状態は変わらなかった。

## 7. 確かめなかったこと

- macOS での動作と、git 2.43.0 のほかの版での個別の確認（CI の版での試験の成功だけを確認した）
- `reftable` のリポジトリ
- 実際の GitHub での、フォーク、古い起点、部分クローン、SSH の別名
- Core、bitz-sdd、fixture の試験の手元での実行（CI の結果で確認した）
