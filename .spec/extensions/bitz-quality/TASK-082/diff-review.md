# TASK-082 差分レビュー

## 第1回（2026-12-27、実装）

- 担当: 新しい独立レビュー担当（`reviewer`）。作業者の会話と自己評価は引き継いでいない。実行の ID は実行環境から示されていない
- 対象: `c3d35f02c8bd2d98c5ccaa27eda5e5b7ad4a2662`。基準: `b27f316f3f6a354c0973f3f9bf1f8822c3198fc2`。作業ツリーの HEAD は `c8ec8498a` で、対象との差は、証拠7件、依頼文、verify の記録2件、経過の記録の11ファイルだけである
- 範囲: `ids` の実装（新設5つと `gitutil.py`、`schemas.py`、`cli.py`）、試験、17_ids への書き足し（`2ae6a95c2`）、REQ-034 の試験の登録
- 読んだ手順（HEAD の blob の ID）: `.agents/skills/quality-review/SKILL.md` f920a65e36c4986cf0e39b4dac15530c0f291cdf、同 `references/independence-and-evidence.md` 532e0e49752cf633d885265493dfa656fd847b9f、`.agents/skills/quality-plan/references/structure-and-tests.md` 17b0ab9011ded84d832b1f05051a1325f8cbf84f、`agents/reviewer.md` eaf79804e143a9f71617dce69b55884aaa72a550、`agents/review-process.md` a1b361da6fedfdf6dbe7b44b2214ca234bae6b9d、`agents/verification.md` 09a27aa705b960ee1e27252e103b85847c64bc0f
- 判定: `ready_with_conditions`。critical 0件、major 0件、minor 3件、info 3件

### 所見

#### R1-1（minor）実地の確認の証拠が、「別のワークツリーの番号を避ける」ことを示していない

- 場所: `.spec/extensions/bitz-quality/TASK-082/evidence/live-check.txt` の1つ目の実行
- 根拠: `plan.json` の `live-check` と PLAN-028 の P2 の `manual` は、別のワークツリーのブランチが使う番号を避けることを求める。証拠の `ids next TASK` は、最大の `TASK-083` が今のワークツリー自身の文書なので、今のファイルだけを見る実装でも同じ `TASK-084` になる
- 補い: この担当が、`docs/r04-preflight` のワークツリーを `--workspace` に指定して `ids next TASK` を実行した。そこにある最大の番号は `TASK-076` で、結果は `TASK-084`、最大の文書の場所は `feat/prop50-w7-id-check` のブランチとワークツリーだった。動作は条件を満たす。実行の前後で、相手の作業ツリーの状態は変わらなかった
- 影響: 記録だけを読む人が、P2 の `manual` の条件を確かめられない
- 直す案: `live-check.txt` に、自分より大きい番号が別のワークツリーにある場所での実行（上と同じもの）と出力を加える

#### R1-2（minor）規範の2つの定めが壊れても、試験が気付かない

- 場所: `tests/bitz-sdd/test_ids.py` の `test_places_that_are_links` と `test_name_that_is_not_utf8`
- 根拠: 49通りの壊した写しで `test_ids_rules.py` と `test_ids.py` を実行した。次の2つは全件が通った。今の実装の動作は、どちらも規範のとおりである
  - 置き場の途中（`.spec`）がシンボリックリンクかを見ない写し（`ids_documents.py` の `_is_directory` で、最後の要素だけを調べる）。17_ids §2 は0件とするが、写しは重なりを示した。試験の説明は「置き場かその途中」と書くが、置き場だけを試している
  - Git の出力を、UTF-8 として読めなくても置き換えて読む写し（`ids_places.py` の `read_text`）。17_ids §3.3 は止まるとするが、写しは `passed` になった。試験は、ワークツリーのファイルの名前だけを試している
- 影響: 後の変更で、読めないものがあっても `passed` になる退行が入っても、気付けない
- 直す案: `test_places_that_are_links` に、ほかのワークツリーの `.spec` を、別の名前のディレクトリへのシンボリックリンクに替えた場面（重なりは0件）を加える。`test_name_that_is_not_utf8` に、UTF-8 でない名前の文書をコミットしたブランチと、UTF-8 でない名前のブランチの場面（どちらも `EXT-GIT-UNAVAILABLE`）を加える

#### R1-3（minor）大文字と小文字を区別しないファイルシステムで、綴りの違うパスから実行すると、ほかのブランチの文書を黙って見落とす見込みがある

- 場所: `plugins/bitz-sdd/src/bitz_sdd/ids_places.py` の `open_repository`（`prefix` の求め方）、17_ids §2 と §7
- 条件: ワークスペースがリポジトリのルートより下にあり、`App` のように、コミットの木（`app`）と大文字と小文字だけが違うパスで実行した場合。ルートがワークスペースなら起きない
- 確かめた事実:
  - 大文字と小文字を区別しない場所（WSL の Windows のドライブ）で、`os.getcwd()` と `os.path.realpath()` は、指定した綴りをそのまま返し、実際の綴りに直さなかった
  - コミットの木は区別して引かれる。Linux で、ディレクトリの名前を `app` から `App` に変えて同じ状態を作ると、元は `failed`（別のブランチの `TASK-002` と重なる）だったものが、`passed` になった。`ids next` も、そのブランチの文書を見なかった
- 推測: この2つから、対象環境の macOS の既定のファイルシステムでも起きると考える。macOS では実行していない
- 影響: 見落としたまま `passed` になる（AC-01、AC-04）。ほかのワークツリーのファイルは見えるので、見落とすのは、参照と `HEAD` のコミットの文書である
- 直す案: 次のどちらか。(A) `open_repository` で、`prefix` の各要素が、親のディレクトリの一覧に同じ綴りであることを確かめ、なければ `EXT-GIT-UNAVAILABLE` とし、17_ids §2 に書く。(B) 17_ids §7 に「大文字と小文字を区別しないファイルシステムで、リポジトリのルートより下のワークスペースを、実際と違う綴りのパスで指定すると、コミットの文書が見えない」を加える

#### R1-4（info）置き換えの参照（`refs/replace/`）があると、置き換えた後の履歴と木で判定する

- 場所: 17_ids §7
- 根拠: 重なりのある2つのブランチで、`git replace --graft` で片方をもう片方の子にすると、`failed` が `passed` になった。片方の木を文書のない木に置き換えても同じだった。利用者が明示して置いた参照に限るので、欠陥とは扱わない
- 直す案: §7 に1行加えるか、`ids` の Git に `--no-replace-objects` を付ける。直さなくてもよい

#### R1-5（info）依頼文が推測とした2つの限界は、実際に起きる。17_ids §7 には書かれていない

- 根拠: `HEAD` という名前のブランチかタグがあると、`ids check` は `EXT-BASE-UNAVAILABLE` で止まり、`ids next` は動いた。4400桁の番号の文書をブランチに置くと、`ids next` は、JSON を出さず、標準エラー出力に Python の例外を出して、終了コード3で終わった。加えた ID と関わらない `ids check` は動いた。どちらも黙って通過しない
- 直す案: §7 に、確かめた事実として加える

#### R1-6（info）TASK-081 の品質の証拠が古い

- 根拠: `plan status PLAN-028` で、`TASK-081` の必須の証拠5件が `stale`。17_ids（`2ae6a95c2`）と REQ-034 の登録で、関係するパスが変わったためである。TASK-081 のレビューの条件に書かれていて、予定どおりである。`2ae6a95c2` の3か所（`--literal-pathspecs`、`core.warnAmbiguousRefs`、`message` の制限）は、この回で、文と実測の両方を確かめた
- 直す案: P2 の通過の前に、TASK-081 の条件のとおりに確かめ直す

### 評価を求められた解釈

- 注釈付きタグを直接指す `refs/remotes` の参照を数えない: 17_ids §3.1 の「指すものがコミットでない参照は、数えない」の文字どおりの読み方で、妥当である。タグを見ない定めとも合う
- 指す先のない `origin/HEAD` では止まらない: 妥当である。Git 2.43.0 で、`git for-each-ref` は標準エラー出力に何も書かず、`ids next` と `ids check` は `passed` だった。指す先がないので、見落とす文書もない。`--base origin` とすれば `EXT-BASE-UNAVAILABLE` で止まる

### 要件との対応（requirements）

| 規範文 | 確かめた試験と、この担当の実測 |
|---|---|
| AC-01、AC-02、AC-03 | `unit` の `Next`、結合の `test_two_worktrees_use_the_same_number`、`test_detached_head`、`test_count`、`test_places_over_the_limit`。下の照合で、7つの種別の番号と場所が一致した |
| AC-04 | `SameNumber`、`Same`、`test_places_over_the_limit`。照合で、ID、場所、パス、`same` が一致した |
| AC-05、AC-06 | `Inherited`、`Bases`、`unit` の `Overlaps`。照合で、複数の merge base と取り込みを含む履歴を確かめた |
| AC-07、AC-08 | `test_worktree_without_a_directory`、`test_references_that_are_not_places`、`test_bare_repository` |
| AC-09、AC-10 | `Unreadable`、`Bases`、`Worktrees` の止まる場面。R1-2 の1つを除き、壊した写しで試験が落ちた |
| AC-11、AC-12 | `LeavesNoTrace`。一時ディレクトリの全体の比較、起動した Git の種類、欠けたオブジェクトを取りに行かないこと、`PYTHONHASHSEED` を変えた出力 |

- TASK の完了条件にある `TASK-074` の場面と、統合先に先に入った番号の場面の試験がある。基準版を merge base でなく渡したコミットにした写しで、後者が落ちた

### 行った検査

- 再実行（作業ツリー、対象のコミットの内容）: 結合 543件 `OK`、unit 131件 `OK`（遮断 0件）、fixture の監査 問題0件、fixture の実行 1209件一致（既定と `--hash-seed 4242`）、fixture の道具 60件 `OK`、tests/tools 281件 `OK`、tests/skills 458件 `OK`、ArchCheck 違反0件と警告3件、変えた行の分岐 16/16。すべて終了コード0で、保存された証拠と一致した
- 対象のコミットの clean な写しで `bitz context`、`bitz check`、`bitz verify TASK-082`（`passed`）を実行した。`bitz check --full`、`lint`、`doc build --check` も終了コード0
- 自分で再現する: 規範から別に書いた計算（祖先の集合から merge base を求める）と実装を、無作為に作った360のリポジトリで比べた。複数のブランチ、追跡参照、ワークツリー、取り込み、未コミットの文書、ディレクトリのないワークツリー、下のディレクトリのワークスペースを含む。`ids check` 836回（`failed` 83回）と、同じ場所での7つの種別の `ids next` に、食い違いはなかった
- このほか、フックの中（`GIT_DIR` と `GIT_INDEX_FILE` がある）、移したワークツリー、同じ場所の二重の登録、rebase の途中、SHA-256 のリポジトリ、シンボリックリンクの輪、サブモジュールの `.spec`、改行を含む固定（lock）の理由を試した。見落としも、読めないままの通過もなかった
- 壊して確かめる: 49通りの写しのうち40通りで試験が気付いた（1つは試験が終わらなくなる形で、担当が止めた）。残る9通りのうち、2通りが R1-2、5通りは結果が変わらない写し（1つは写しの作り方の誤り）、2通り（`core.worktree` の設定を読めない場合を無視する、`--git-dir` の場所を解かない）は、結果が変わる場面を作れなかった
- 前の版と比べる: `gitutil.py` の切り出しは、例外、文言、戻り値が前と同じだった。基準版と対象で `lint`、`scope`、`plan status`、`plan next`、`report`、`links`、`graph`、`doc build --check` と、2つの誤りの場合の出力が、版の表示を除いて一致した。既存の fixture の期待値の変更は、版の表示だけだった
- 始めと終わりで、作業ツリーの状態、参照の一覧、`git worktree list` は変わらなかった
- `bitz-sdd scope` で、範囲の外は `.spec/decisions/ADR-114.md` と `.spec/extensions/bitz-doc.yaml` の2件。取得した `origin/main` は、手元にあるものを使った

### 検査していないこと

- macOS での実行、Git 2.43.0 以外の版、GitHub の CI

## 第2回（2026-12-27、差分の再レビュー）

- 担当: 第1回と同じ担当の続き。手順は第1回と同じ版
- 対象: `082a74d1ca937a4cde7033460420adfcd7806158`。前の回の対象 `c3d35f02c8bd2d98c5ccaa27eda5e5b7ad4a2662` からの差分のうち、試験2件と 17_ids §7 の4項目、採り直した証拠7件、verify の記録2件、`rounds.md`、経過の記録を見た。実装のコードに変更はない
- 判定: `ready_with_conditions`。新しい所見は critical 0件、major 0件、minor 1件、info 0件

### 前の回の所見

- R1-1: 解消。`ids next MS` は、今のワークツリーと `origin/main` の最大が `MS-002` で、`docs/r04-preflight` だけにある `MS-003` を避けて `MS-004` を示した。再実行で同じ結果になった
- R1-2: 解消。途中のリンクを見ない写しでは `test_link_above_the_place` だけが、置き換えて読む写しでは `test_git_output_that_is_not_utf8` だけが落ちた。木の一覧だけ、参照の一覧だけを置き換えて読む写しでも、後者だけが落ちた。壊さない写しは62件とも通った
- R1-3、R1-4、R1-5: 解消。§7 の4項目は、第1回の実測と合う。R1-3 と R1-4 は制限として残し、動作は変えない。R1-3 の文には、この担当の案 (B) が、言い回しを改めて採られた
- R1-6: 残る。P2 の通過の前に、TASK-081 の証拠を確かめ直す

### 所見

#### R2-1（minor）加えた試験が、macOS で失敗する見込みがある

- 場所: `tests/bitz-sdd/test_ids.py` の `test_git_output_that_is_not_utf8`
- 根拠: UTF-8 でない名前のファイルを作るが、同じことをする `test_name_that_is_not_utf8` と、`test_scope.py` の試験にある macOS の除外（`skipIf(sys.platform == "darwin", "macOS は UTF-8 でない名前を作れない")`）がない。macOS は対象環境である（ADR-053、ADR-055）。macOS では実行しておらず、失敗することは推測である
- 影響: macOS で REQ-034 の verify が通らない。CI は Linux だけなので、CI では気付かない。コマンドの動作には影響しない
- 直す案: 同じ `skipIf` を付ける。直した後は、証拠を採り直し、その1行の再レビューを受ける

### 行った検査

- 対象のコミットの clean な写しで `bitz context`、`bitz check`、`bitz verify TASK-082`（`passed`）、`bitz check --full`、`lint`、`doc build --check` が終了コード0
- 採り直した証拠は、対象のコミットと件数（結合は2件増えて545件）が合う。verify の記録2件は、対象のコミットの clean な状態の `passed` である
- 結合の全件、fixture、tests/tools、tests/skills は、依頼のとおり再実行していない

## 第3回（2026-12-27、差分の再レビュー）

- 担当: 第1回と同じ担当の続き。手順は第1回と同じ版
- 対象: `bf01c2017f9764c662c8b66c6265c64236e37e21`。前の回の対象 `082a74d1ca937a4cde7033460420adfcd7806158` からの差分は、記録を除くと `tests/bitz-sdd/test_ids.py` の1行だけである。その1行と、採り直した証拠7件、verify の記録2件、`rounds.md` を見た
- 判定: `ready_with_conditions`。新しい所見は0件。残る条件は R1-6 だけである

### 前の回の所見

- R2-1: 解消。`test_git_output_that_is_not_utf8` に、既存の試験と同じ `skipIf` が付いた。Linux では実行されて通り、`sys.platform` を `darwin` に替えて読み込むと飛ばされた。macOS では実行していない
- R1-6: 残る。P2 の通過の前に、TASK-081 の証拠を確かめ直す

### 行った検査

- 対象のコミットの clean な写しで `bitz context`、`bitz check`、`bitz verify TASK-082` が `passed`、終了コード0
- 採り直した証拠の対象のコミットと件数、verify の記録2件（対象のコミットの clean な状態の `passed`）に誤りはない。`live-check.txt` のわざと重ねた番号の実行は `082a74d1c` のもので、そのことが書かれている。実装は変わっていないので、足りる
- 結合の全件、fixture、ArchCheck、分岐の計測は再実行していない

## 第4回（2026-12-27、最終の証拠）

- 担当: 第1回と同じ担当の続き。手順は第1回と同じ版
- 対象: PR #612 の先端 `f4835646a155e0750034c83b0af274dc217282e4`。基準 `b27f316f3f6a354c0973f3f9bf1f8822c3198fc2`。前の回の対象 `bf01c2017f9764c662c8b66c6265c64236e37e21` から、`plugins/`、`fixtures/`、`tests/`、REQ-034 に差はない
- 判定: `ready`。新しい所見は info 1件。残る条件はない

### 前の回の所見

- R1-6: 解消。TASK-081 の第5回のレビュー（対象 `bf01c2017`、`ready`、条件なし）の記録が、P2 の通過の記録より前に保存された。証拠8件のハッシュは実物と一致し、`plan status PLAN-028` で P2 の `quality` は `passed` である

### 照合

- 証拠: TASK-082 の `review.json` の証拠10件のハッシュは、この回の書き足しの前の実物と一致した。採った対象は `bf01c2017` で、その後に関係するパスの変更はなく、古くない
- P2 の通過の記録: `tasks`、`check`、`lint`、`verify`、`quality`、`manual` がすべて `passed`。`manual` の条件は `live-check.txt` で確かめられる。利用者が判断したことは、この担当からは確かめられない
- CI の実行 52049613105: PR の先端 `f4835646a` を基準 `b27f316f3` に合わせたコミットで動き、`success`。飛ばされたのは、Gate A の認定と軽量整合検査の2つで、PR の通常の経路では動かないものである。ログの件数は、unit 131件、結合 545件、fixture 1209件（通常と `PYTHONHASHSEED=12345`）、監査の問題0件、tests/tools 281件、tests/skills 458件、ArchCheck の違反0件と警告3件、分岐 16/16 で、証拠と PR の本文に合う
- 手元の再実行: `bitz check --full` 診断0件、`lint` error 0件と warning 68件、`doc build --check` 更新0件、`ids check --base origin/main` 重なりなし、`bitz-sdd scope` の範囲の外は PR の本文にある2件だけ
- `rounds.md`: 第1回から第3回の対象、判定、件数、処置は、`diff-review.md` とコミットに合う。言い過ぎと漏れはなかった
- PR の本文の実装、検証、範囲の外、レビューの回数と判定は、R4-1 を除いて事実と合う。草案のレビューの `PASS` は、PR のコメントがまだないので、TASK-081 の経過の記録と合うことだけを確かめた

### 所見

#### R4-1（info）PR の本文の「既存の893件」が、既存の fixture の全数に読める

- 根拠: 既存の fixture は1129件で、そのうち `toolVersion` を持つ893件の期待値を改めた。新しい80件と合わせて1209件である
- 直す案: 「既存の1129件のうち、版を持つ893件は `toolVersion` だけを改めた」とする。直さなくてもよい

### 行わなかったこと

- 試験の全件は手元で再実行せず、CI のログで確かめた。この回の記録を保存するコミットの CI は、まだない
