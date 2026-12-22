# TASK-031（arch と分岐カバレッジの実行の記録）の独立品質レビュー（`diff-review`）

- 対象のコミット: `1f18e082bae97333a54143b41acf01e18b2f2b54`。検分の開始時と、このファイルを書く直前に、`git rev-parse HEAD` の一致と `git status --short` が空であることを確かめた
- 範囲: `6797347e..1f18e082`。検分の主な対象は `.spec/journal/TASK-031.md`
- 品質計画: `.spec/extensions/bitz-quality/TASK-031/plan.json`（Q1、必須の証拠6件）
- 検分の実行: `reviewer-task031-quality-2026-12-22`。記録した司令塔とは別の、新しい文脈
- モデル: 役割の定義（`.claude/agents/reviewer.md`）の fable が利用の上限に達したため、利用者の決定（PLAN-004 の「決めたこと」）で opus に替えて実行した
- 日付: 2026-12-22

依頼文にあった件数と JOURNAL の主張は確かめる対象として読み、判定の根拠は自分の再実行の結果と `git` の履歴だけにした。データと出力の控えは `.venv/probe-review031/` に置き、検分の後に消した。

## 1. 判定

`ready`（受入れの助言。人の判断ではない）。JOURNAL の件数、割合、終了コードはすべて再実行の結果と一致した。`critical`、`major`、`minor` の指摘はなく、`info` が3件ある。

## 2. 再実行と JOURNAL の照合

AGENTS.md の表のコマンドを、データの置き場だけ `.venv/probe-review031/unit.coverage` に替えて実行した。

| 項目 | JOURNAL | 再実行 |
|---|---|---|
| ArchCheck（`--base f1ede5c8`） | 循環0、純粋核の違反0、警告17、終了コード0 | `違反 0 件、警告 17 件`、終了コード0 |
| 警告の内訳 | 複雑度13（15を超えるもの9、最大24の `doc_build._apply_or_check_output`）、引数の数4、`bitz` は0 | 一致 |
| データの採取 | Core 340件 OK、bitz-sdd 17件 OK | 一致（どちらも終了コード0） |
| BranchCoverageCheck（`--base f1ede5c8`） | 変えた行に分岐がない、終了コード0 | `純粋核のモジュールの変えた行に分岐がありません`、終了コード0 |
| BranchCoverageCheck（`--base bae330887~1`） | 72/120、60.00%、終了コード0 | 一致（基準版は `063ad673`） |
| `bitz` の小計 | 37/60（23/26、6/10、0/10、2/6、5/6、1/2） | 一致 |
| `bitz_sdd` の小計 | 35/60（0/22、35/38） | 一致 |

ArchCheck の「違反 0 件」は循環と依存の向きをまとめた数なので、`ast` で import の辺を求める別のスクリプトでも確かめた。`bitz`（50モジュール）と `bitz_sdd`（56モジュール）のどちらにも循環に入るモジュールはなく、純粋核から純粋核の外への辺もない。

作業者が残した `.venv/coverage/unit.coverage` を読んで検査しても、どちらの基準版でも標準出力は上の再実行とバイト単位で同じだった。

## 3. JOURNAL の説明

- 警告の出た関数は main から取り込んだもの: 正しい。警告のある5ファイル（`coreindex`、`doc_build`、`doc_config`、`doc_render`、`workspace`）を `f1ede5c8..HEAD` で変えたコミットは `f99ae3cfe` だけで、`origin/main` の祖先であり、マージ `1a24ddfd` で入った。PLAN-004 が製品のソースを変えたのは `e7159b56`（`bitz` だけ）である
- 変わった純粋核のモジュールは `bitz_sdd` の `__init__` だけ: 正しい。差分は `__version__` の `0.14.0` から `0.15.0` の1行だけである
- 分岐がない場合の書き方: 「変えた行に分岐がない（通った0 / 全体0、割合なし）」とあり、100% や合格と読ませない。60.00% は「参考」とし、unit の層の試験だけで採った値であることも書いてある

## 4. P3 の manual の3件目（arch と分岐カバレッジの実行の記録）

記録の中身は「このリポジトリで実行して結果を記録した」を満たす。条件に割合の下限はない。確認済みにするかは利用者が決める。

## 5. 変更の範囲と verify

- `6797347e..HEAD` の変更は5ファイル。4つは TASK-031 の `changes` の2つのディレクトリと JOURNAL の中にある。残る `.spec/plans/PLAN-004.md` の1行は reviewer のモデルの利用者の決定の記録で、TASK-031 の対象の外である。`.claude/settings.json`、コード、試験は変わっていない
- verify の記録（`313c85b3`）: `passed`、`dirty` は false、`statements` と `commands` は空（対象の試験なし）。HEAD で採り直した `bitz verify TASK-031` も同じ `contextDigest`（`sha256:472724cd…`）で `passed`
- HEAD の `bitz context`（`resolution.complete` は true、文書5件）と `bitz check`（診断0件）も `passed`

## 6. 指摘

- F1（`info`）: P3 の変更に対する分岐カバレッジの割合は得られていない。純粋核の変えた行に分岐がないためで、60.00% は PLAN-004 より前の変更を含む範囲の参考値である。P3 の通過を判断するときに、60.00% を P3 の変更の割合と読まないこと
- F2（`info`）: 複雑度が15を超える関数が `bitz_sdd` に9件ある。D10 で警告に留めるので違反ではなく、TASK-031 で直す対象でもない
- F3（`info`）: TASK-031 の Objective は対象の条件を「P3 の manual の2件目」と書くが、今の PLAN-004 では3件目である。括弧の前の文で対象は分かるので、記録の判定には影響しない

## 7. 確かめていないこと

- 作業者の `.venv/probe-task031/` のデータ（残っていない）。自分のデータで代えた
- AGENTS.md の採取の2行を `.venv/coverage/` の置き場のまま実行すること（作業者のデータを上書きしないため）
- CI と macOS での実行
