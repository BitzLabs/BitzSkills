# TASK-052 独立品質レビューの記録（diff-review）

- 対象のコミット: `ca7590b373499054202a8e9296cb1daa9e626241`（PR #568）
- 基準版: `9108c2c606f1196bc08fa1bbfd3bee2343f0eda6`（検分のときの `origin/main`）
- レビューの実行 ID: `review-052-3`（1回目は `review-052-1`、対象 `7217e4259f2de96300523ad004845f91382ea866`。2回目は `review-052-2`、対象 `146d9ee62b82b350242691c5f22e240ac9b4e97e`）。変更のない作業ツリーで実行した
- 3回とも同じ検分者で、実装、試験、規範、計画の作成に関わっていない。依頼文、JOURNAL、PR の本文、verify の記録、`live-check.md` の記述は主張として扱い、判定の根拠にしていない
- 正とした文書: REQ-022、`plugins/bitz-github/spec/05_cleanup_check.md`、`03_start_check.md`、ADR-111、TASK-052、品質計画 `plan.json`
- リスク帯: Q2（計画の帯を保つ）
- 判定: PASS（`review.json` の `decision` は `ready`）。未解決の critical、major、minor は0件、info は1件

## 1. 所見と解消の経過

| 所見 | 見つけた回 | 解消を確かめた回 | 対象のコミットでの結果 |
|---|---|---|---|
| 1 major: サブモジュールの場所のファイルを見落として `safe` にする | 1 | 2、3 | 空の場所に置いたファイルは `SUBMODULE-FILES`（終了コード1）。権限が `000`、`444`、`111`、`333` なら `WORKTREE-UNRESOLVED`（3）。空の場所は `safe` のまま |
| 2 minor: 取り外したサブモジュールのコミットを知らせない | 1 | 2、3 | `deinit` の後と、ブランチを切り替えた後に、`SUBMODULES` の確認を求めた |
| 3 minor: 追跡しているディレクトリの中の別のリポジトリ | 1 | 2、3 | `NESTED-REPOSITORY` の確認を求めた |
| 4 minor: `core.ignoreCase`、`core.fileMode` で変更が隠れる | 1 | 2、3 | `TRACKED.txt` を数えて `CHANGES` になった。サブモジュールの中でも同じ。`core.fileMode` は規範 03 §2 の制限にある |
| 5 minor: 誤った `safe` を防ぐ2つの処理に試験がない | 1 | 2、3 | 同じ2つの変異を、どちらも integration が検出した |
| 6 info: reflog だけに残るコミットを示さない | 1 | 2、3 | `notices` の4つ目に示した |
| 7 major: 必須のチェックの失敗（Git 2.56.1） | 2 | 3 | CI の必須の6件がすべて成功した（`pr-ci-log.md`） |
| 8 minor: 先のないリンクの `.git` の見落とし | 2 | 3 | `WORKTREE-UNRESOLVED`（3）になった |
| 9 minor: `start-check` が除外の判定を誤って止める | 2 | 3 | 基準版と同じ判定に戻った |

## 2. 3回目に確かめたこと

再現は、実際の Git 2.43.0 と `gh` の代役で行った。

- **所見7**: 試験は、`git status` が成功する版では `CHANGES` と `SUBMODULE-FILES`、失敗する版では `SUBMODULE-FILES` と `WORKTREE-UNRESOLVED` を期待する。どちらも終了コード1と `SUBMODULE-FILES` を求めるので、条件を分けても、見落としを通すことはない。2つの期待値は規範 05 §2、§4 から導ける
- **所見8**: `.git` のリンクの先が、ない相対パス、ない絶対パス、自分自身、読めないディレクトリの中のどれでも `WORKTREE-UNRESOLVED` になった。空の場所とメインの作業ツリーでも同じである。リンクの先が実際の Git のディレクトリなら、変更があれば `CHANGES`、なければ `safe` と `SUBMODULES` の確認で、正しいサブモジュールを止めない
- **所見9**: `core.ignoreCase=true` で `.gitignore` に `.WorkTrees/` と書いた場合、2回目の対象では出た `WORKTREE-NOT-IGNORED` が、基準版と同じく出なくなった。`false` では、3つの版とも出る。`TRACKED.txt` は、`start-check` でも片付けでも数える
- **残る違い**: `core.ignoreCase=true` で `*.log` に対する `A.LOG` は、Git 自身は除外するが、`CHANGES` になる。規範 03 §2 の制限に書かれていて、止める側である
- **`main` の取り込み**: 2つのマージコミットに、競合を手で直した跡はない。取り込んだのは `.spec` と `docs` だけで、道具と試験は変わっていない

## 3. 所見10（info）: `.git` が通常のファイルでもディレクトリでもない場合

- 箇所: `worktreefiles.py:18,27`
- サブモジュールの `.git` が、名前付きパイプか `/dev/null` へのリンクの場合、`git status` は成功して何も示さず、中の新しいファイルを見落として `safe` になる。「ほかの壊れ方では `git status` が失敗する」という注釈は、この2つでは成り立たない
- ふつうの作業では起きず、`SUBMODULES` の人の確認も必ず求めるので、受入れの条件にはしない。直すなら、`.git` が通常のファイルかディレクトリでなければ読めないものとする

## 4. 司令塔が決めた解釈の評価

2回目に評価した4つの解釈（サブモジュールだけがあるディレクトリも調べる、ディレクトリでない場所は中身があるものとする、壊れた `.git` は `WORKTREE-UNRESOLVED`、取り出したサブモジュールの中は調べず確認で示す）は、どれも妥当である。3つ目は、所見8の直しで、実際に起きうる形では守られるようになった。

## 5. 再実行した検査

| 検査 | 終了コード | 結果 |
|---|---|---|
| bitz-github の unit | 0 | 340件 |
| bitz-github の integration と e2e（3つに分けて実行） | 0 | 240件（107件、53件、80件） |
| 片付けと開始の確認と unit（CPython 3.12.3、3.13） | 0 | 443件ずつ |
| `tests/tools/test_*.py` | 0 | 248件 |
| ArchCheck、BranchCoverageCheck | 0 | 違反0件、110/110（`arch.md`、`branch-coverage.md`） |
| `bitz context TASK-052 --purpose verify`、`bitz check TASK-052`、`bitz check --full` | 0 | `passed` |
| `bitz verify TASK-052` | 0 | `passed`（integration 55件、unit 65件） |
| `bitz-sdd lint`、`bitz-sdd doc build --check` | 0 | 誤り0件（警告33件） |

- 手元の CPython は、断りのないものは 3.14.6 である
- `bitz check TASK-052 --base origin/main` は終了コード1だった。範囲の外とされたのは `docs/` の生成物3件だけで、1回目、2回目と同じである
- verify の記録のコミット `8a0c832c5` から対象のコミットまでの差は、記録だけである。`live-check.md` のコード `4d147b438` から後に、道具と試験は変わっていない

## 6. ほかのコマンドへの影響

既存の試験が作る応答と作業ツリーで、基準版と対象の道具を続けて動かし、出力、終了コード、要求を比べた。`policy` 161回、`check` 133回、`merge-check` 107回は、すべて同じだった。`start-check` は133回のうち1回が違い、`TRACKED.txt` を数えるようにした、規範 03 §2 のとおりの違いだった。引数の誤りで示す使い方の文は比べていない。

## 7. 変異の結果

- 1回目は70通りのうち63通り、2回目は29通りのうち27通りを検出した。1回目の残りのうち、誤った `safe` になる2通りは、所見5として直された
- 3回目は、直した箇所と所見5の処理に9通りを入れ、8通りを検出した。残りの1通りは、無視されるファイルの一覧で `core.ignoreCase=false` を渡さない変異である。除外の規則と大文字と小文字だけが違うファイルが、変更と一覧の両方に現れるだけで、`unsafe` は変わらない

## 8. 実際のリポジトリでの再実行

検分のときに手元にあったブランチ10件のすべてで実行し、別に書いたスクリプトの値と比べた。すべて一致した。`live-check.md` の11件のうち `fix/req-024-doc-chapter` は、検分のときには手元になかった。ほかの10件は、表と同じだった。道具の実行の前後で、Git の共通のディレクトリのファイル（オブジェクトを除く）の大きさと更新日時は変わらなかった。

## 9. 確かめなかったこと

- Git 2.56.1 での、手元の再現の手順（所見8の試験は CI の 2.56.1 で成功した）
- macOS、大文字と小文字を区別しないファイルシステム、reftable のリポジトリ
- スキル、Core、bitz-sdd、fixture の試験の手元での実行（CI の結果で確認した）
