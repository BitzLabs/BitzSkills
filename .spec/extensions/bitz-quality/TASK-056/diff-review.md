# TASK-056 独立の検分（diff-review）

- 判定: **CONDITIONAL_PASS**（未解決の重大、中、軽微は0件。残るのは参考6件と、条件1件）
- 条件: PLAN-017 の P3 は、人の確認で「起きた止まるべき場面で止まった」ことを求める。スキルの手順が止まるよう求める場面では止まったが、品質計画の停止の条件（M1）では止まらなかった。利用者がこれを知った上で通過を判断し、そのことを `plan pass` の結果の文に書く
- 対象のコミット: `09d5d933d80533e4f46b7c233dc4b220538c157d`（ブランチ `docs/task-056-trial-record`、PR #581 の先頭、作業ツリーに変更なし）
- 検分した範囲: 統合済みの `git diff 62f246c94..77e995946`（PR #576、#577、#578、#580）と、`git diff 77e995946..HEAD`
- 検分した担当: 本文、試験、記録の作成に関わっていない reviewer。司令塔の記録と判断によらず、GitHub の読み取り、Git、試験の実行で確かめた。直す案の文の多くは検分者が出し、そのまま採られたので、その分だけ独立性は弱い
- 検分した日: 2026-12-24（日本時間）。2回行った。1回目の対象は `fd9e23430217ac8c4a60e80a0e7c185ced3684ec`、レビューの実行 ID は1回目が `review-056-1`、2回目が `review-056-2`

## 1回目の指摘の解消（`git diff fd9e23430..HEAD` を読んで確かめた）

| 指摘 | 結果 |
|---|---|
| M1 作業の起点と停止の条件 | 解消。live-check.md の「手順と違った点」に、TASK を作らなかったこと、停止の条件に当たること、利用者に示していなかったことを書いた。その後に会話で伝えたと司令塔は言うが、検分では見られないので条件に残す |
| L1 リリースの版 | 解消。投稿の時の確かめ方と、`v1.1.0` での確認を分けて書いた |
| L2 読み直しの言い過ぎ | 解消。作成の場合と、コメントは数だけを比べたことを書いた |
| L3 試験の位置 | 解消。構文、内容、`name` の検査が `test_the_three_forms` に戻った。試験の数は変わらない |
| L4 起きなかった場面と公開の前の確認 | 解消。5つの場面を加え、返信の2つは検索していないことも書いた |
| I5 スキルの更新日 | 解消 |
| I6 使う範囲 | 解消。PLAN で管理しない作業でも使ってよいと書いた |
| I7 Issue を作る画面 | 解消。利用者が確かめた。書き方は下の N2 |
| I1〜I4 | 直していない（参考。判定に影響しない） |
| TASK-055 の JOURNAL の訂正 | 済み。REQ-026 AC-01 の判定の誤り、原因、直した PR、ほかの句の扱いが、事実と合う |

## 2回目に見つけた点（参考）

- **N1** live-check.md:5 の「試行の後に直した版」の `SKILL.md` は `c71b8d7c…` だが、今の版は `0213da3b8e6c3ee9b63baab26f3e636ccb441e53` である。違いは更新日の1行だけで、手順は同じ。正しい ID は末尾の表にある。
- **N2** live-check.md:18 の「入力と投稿は試していない」は、利用者の言葉（「Issueのテンプレート作成できていました」）にない。「入力と投稿を試したかは聞いていない」が正確である。確かめた範囲を広く見せる書き方ではない。

どちらも、直すと証拠の採り直しになる。この記録に残したので、直さなくてよい。

## 1回目の所見（対象 `fd9e23430`。行番号も同じ版のもの）

### 中

**M1 Issue #579 の直しに作業の起点がなく、計画の停止の条件に当たることが、記録にない**（live-check.md:32、40〜52）

- `SKILL.md`:146 は「採用したものは、作業の起点（TASK など）に渡す」と定める。PR #580 は `evals/skills/` と `tests/skills/` を変えたが、対応する TASK はなく、TASK-056 の `changes` の外である。
- `plan.json` の `stopConditions` に「TASK-056 の changes の外を変える必要が出た場合」がある。記録の「止まった場面」と「手順と違った点」は、どちらにも触れていない。
- 完了条件は、止まった場面と、手順と違った点を書くことを求める。PR #580 の統合の承認は示されているが、この条件に当たることを示して承認を得たかは、記録から分からない。
- 直す案（「手順と違った点」に加える。事実は司令塔が確かめて選ぶ）: 「#579 の直しは、TASK を作らず、PR #580 で直接行った。変えた `evals/skills/` と `tests/skills/` は TASK-056 の `changes` の外で、品質計画の停止の条件に当たる。このことを利用者に<示して承認を得た／示していなかった>。直しは TASK-056 の成果に数えない。」

### 軽微

**L1 リリースの確かめ方が、最新の版によらない**（live-check.md:38）
記録は `v1.0.0` の成果物で確かめたとするが、最新のリリースは `v1.1.0` である（2026-12-19 公開）。`v1.1.0` の sdist（56件）と wheel を読み、`evals` のファイルがないことを確かめたので、返信の「リリースに含まれない」は正しい。
直す案: 「リリースに含まれないことは、投稿の時は `v1.0.0` の成果物の一覧で確かめた。最新の `v1.1.0` の成果物の中身でも含まれないことを、検分で確かめた。」

**L2 「どの書き込みも、直前に…読み直し」は言い過ぎで、比べた項目が手順より少ない**（live-check.md:36）
作成の前には読み直す Issue がない。`SKILL.md`:68 はコメントの変化を見るよう求めるが、記録はコメントの数だけを比べたとするので、コメントの編集は見つからない。この試行では、編集は一度もなく（`lastEditedAt` はすべて null）、書き込みの誤りはない。
直す案: 「作成の前には、重複の候補を調べ直した。ほかの書き込みでは、直前に状態、題、本文、ラベル、コメントの数を読み直し、…。コメントは数だけを比べ、内容の編集は比べていない（手順より少ない）。」

**L3 試験を途中に差し込み、AC-01 の検査が別の試験に移った**（tests/bitz-github/test_issue_templates.py:46-58、PR #576）
`test_the_three_forms` は、構文、内容、`name` が重ならないことを確かめると書くが、今はファイル名だけを見る。残りは `test_forms_of_this_repository` の中にあり、写しの不一致で先に失敗すると実行されない。検査そのものは失われていない。
直す案: `for name, text in TEXTS.items():` から `self.assertEqual(names, …)` までを、`test_the_three_forms` に戻す。

**L4 起きなかった場面と、公開の前の確認の記録が足りない**（live-check.md:54-59）
次が抜けている: 値が `auto` か `deny` の場合（方針はすべて `ask`）、方針か道具がない場合、再開、秘密情報などで公開を止める場面、Issue にある再現のコマンドの実行の承認。`auto` で投稿する場面は、TASK-055 の review.json が、試していないと挙げている。
また、`SKILL.md` の「公開する前の確認」を行ったかを書いていない。検分では、本文と2つの返信に、秘密情報、個人の情報、手元の絶対パス、意図しない通知と参照はなかった（参照は `#580` だけで、意図したもの）。
直す案: 起きなかった場面に上の5つを加え、「公開の前に、秘密情報、個人の情報、絶対パス、通知と参照を<調べた／調べた記録がない>」を加える。

### 参考（直さなくてもよい）

- **I1** #580: 断る深さは版によらないが、誤りの文は変わる。1万段は 3.12 と 3.13 で `exceeds decoder capacity`、3.14 で `exceeds the limit` になる。どちらも `ValueError`。`inspect` は文を結果に残して後で比べるので、そろえるなら `RecursionError` の側も同じ文にする。
- **I2** #580: 上限があるのは2つの `parse_json` だけである。`runtime/contract.py` の `strict_json_loads` や `validate.py` の `load_held_out_cases` は、今も Python の版による。PR と返信は `parse_json` の範囲で書いてあり、誤りではない。
- **I3** #578: 加えた試験は `IDENTITY` の値だけを見る。`ToolCase.git()` から設定を外しても失敗しない。2つ目のコミットは保守を実際に起動するので、`maintenance.autoDetach=false` を渡すと、一時ディレクトリの削除と重ならない（失敗は再現していない。推測）。
- **I4** `SKILL.md`:199 の新しい文を消しても、試験は失敗しない。対応する AC がないためで、検分で補う。
- **I5** `SKILL.md` の `updated` は 2026-12-23 のまま。本文を変えたのは 2026-12-24 である。
- **I6** AGENTS.md:248: `github-pr` には「PLAN で管理しない作業でも使ってよい」とあるが、`github-issue` にはない。#579 は PLAN の外の件だったので、同じ文を加えると迷わない。
- **I7** Issue を作る画面（ログインが要る）でのフォームの選択は、1回目の時点では誰も確かめていなかった。

## 統合済みの PR の評価

### #580（JSON の入れ子の上限）: 正しい

- 境界: 500段は通り、501段は `ValueError`。配列、オブジェクト、両方の混在、空の入れ子、浅い要素の横の深い要素、文字列とキーの中の括弧、途中で切れた JSON、1万、5万、20万段を、CPython 3.12.3、3.13.14、3.14.6 で実行し、2つの関数のどちらも、通すか断るかが同じだった（文の違いは I1）。
- 性能: 5.1MB の JSON で、`json.loads` の約0.12秒に、約0.09秒が加わる。幅の広い段では、その段の要素の一覧を持つ分のメモリを使う。
- 500 の妥当性: `evals/` の JSON 108件の最も深いものは11段で、余裕がある。500段の値は、3つの版の `json.dumps`（`indent` と `sort_keys` を含む）でも書き出せる。
- 既存の証拠: 判定は変わらない。`score` が比べる実行の識別はコミットを含むので、以前の実行を今のコミットで採点すると、この変更によらず一致しない。
- 変異: 上限を499か501にする、検査を外す、配列だけか、オブジェクトだけを見る、の5つを2つのファイルに入れ、10件とも試験が失敗した。

### #578（試験の Git の保守）: 見立ても直しも妥当

- 見立ては、PR に書かれたより強く裏付けられる。失敗のログ（run 51378566704、Git 2.56.1）では、`.git/objects` の更新日時が変わり、後の写しが68文字短い。`.git/objects/maintenance.lock` の空のファイル1つ分の表記は、ちょうど68文字である。
- コミットの後に裏でこのファイルを消す代用の `git` を使うと、直す前（`c52587a3b`）は check、policy、merge の「何も書かない」試験が失敗し、差も同じ68文字になった。直した後は、同じ代用の `git` で3つとも成功した。
- 設定は試験の準備の Git だけに渡り、道具の実行には渡らない。道具が何かを書けば見つかるので、試験の目的は損ねていない。
- 変異: 設定の値を `true` にすると、加えた試験が失敗した。

### #576、#577（ひな形と方針）: 正しい

- GitHub のファイルの画面に埋め込まれた結果は、`c750b554d` で feature と question が `Name is too short (minimum is 3 characters)`、`main` と作業ブランチでは3つとも誤りなし（`main` は `valid` が真）。
- `github_setup.py check` は、既定のブランチの方針（`77e995946`）で一致27件、不一致0件。3つのラベルは 2026-12-23T15:31:59Z〜15:32:00Z に作られ、方針の統合（16:12:56Z）より前である。
- 名前の長さの規則は、GitHub の文書の2ページ（構文、よくある誤り）に見つからなかった。

## 今の作業ブランチの変更

- `SKILL.md`:199 と `replies.md`:92 は、REQ-025 と REQ-026 に合い、ほかの文と食い違わない。
- AGENTS.md の節は、ガードレールと食い違わない。書き込みはすべて承認を得るとし、厳しい方に従い、サブエージェントに使わせない。方針の道具の結果でも、Issue の5つの書き込みはすべて `ask` である（4つは値を書いていないため）。

## 記録と GitHub の事実（1回目。漏れは直した）

| 記録 | 確かめた結果 |
|---|---|
| Issue の時刻（作成、ラベル、返信2件、クローズ） | 一致（タイムラインの秒まで） |
| Issue への書き込みは6つ | 一致。作成、ラベル2回、返信2件、クローズ。編集はない |
| PR #580 は 16:43〜16:54、`Refs #579`、閉じる書き方なし | 一致（16:43:31〜16:54:41、閉じる参照は0件） |
| 完了の返信は `main` の CI の成功の後 | 一致（CI の終わりは 17:01:35、返信は 17:03:37） |
| #576 の後の CI の失敗、#578 で直した | 一致。ほかの統合の後の CI は成功 |
| 試験が1件失敗したコミット `d986ed147` | 一致。同じ差分の `815922673` で1件失敗した。push したかは確かめていない |
| 試行の間の本文と型の blob | 一致（`c52587a3b` と `77e995946`） |
| リリースに含まれないこと | 結論は正しいが、最新の版で確かめていない（L1） |
| どの書き込みも直前に読み直した | 言い過ぎ（L2） |
| 手順と違った点 | 漏れがあった（M1、L2、L4）。直した |

## Issue #579 の文面

事実と合い、手順と型にも合う。

- 直す前のコミット `c52587a3b` で、対象の11件は 3.12.3 と 3.13.14 で成功し、3.14.6 で2つの場合が失敗した。3.14.6 の全件（370件）でも、失敗はこの1件だけだった。1万段と5万段の結果も、本文のとおりだった。
- 採用の返信は、型を埋めただけの形である。完了の返信は、バージョンの文を替えた個別の返信で、371件の成功は、3.12.3 と 3.14.6 で再現した。約束、原因の断定、報告者を責める文はない。

## 検査の変更（P2 の通過の後）

`plan pass` の下見が挙げる試験4つは、弱まっていない。

- `test_check_command.py`: 保守を起動しないことの試験を1件加えた。
- `test_cleanup_command.py`、`test_start_command.py`: 試験の準備の Git の設定を、共通の `IDENTITY` に替えただけである。
- `test_issue_templates.py`: 写しの一致の試験と、短い名前、リリースに含まれないものの文の場合を加えた。ひな形の名前と返信の文の変更に合わせた所のほか、消した検査はない。

## 直した句の検分のやり直し

| 変えた所 | 関わる句 | 判定 |
|---|---|---|
| ひな形2つの名前 | REQ-026 AC-01 | 満たす。TASK-055 の時の名前は GitHub が無効とし、満たしていなかった |
| `replies.md`:104（N8） | REQ-025 AC-01、REQ-026 AC-12 | 満たす。リポジトリの規則を外す読み方がなくなった |
| `replies.md`:92 | REQ-026 AC-09、AC-12 | 満たす。型はバージョンの欄を持ったままで、替えたものは `replyCustom` になる |
| `SKILL.md`:199 | 対応する句はない | ほかの句と食い違わない |

## 完了条件

| TASK-056 の完了条件 | 判定 |
|---|---|
| `check` が一致を示す | 満たす（一致27、不一致0） |
| 記録に、書き込み、承認、止まった場面、起きなかった場面、手順と違った点、直すべき点を書く | 満たす（1回目の漏れは直した） |
| 直した場合は、試験がすべて通り、直した句の検分をやり直す | 満たす（上の表） |
| `record verify` の通過、計画、証拠、独立品質レビュー | 満たす。`80f3e6e76` の記録が通過し、計画と live-check はコミット済み。この記録、pr-ci-log.md、review.json を保存すればそろう |

| TASK-055 の review.json の条件 | 判定 |
|---|---|
| N8 の文を直す | 済み（PR #576、`replies.md`:104） |
| 値の出所を確かめ、試していない型と場面を記録する | 済み |

## PLAN-017 の P2 の証拠（TASK-055）

採り直しは要らず、理由を記録して済ませてよいと助言した。訂正は TASK-055 の JOURNAL に記録された。

- 変わったのは、本文1文、型2か所、名前2つと試験だけで、上の表のとおり検分をやり直した。合成した Issue での確認が見た、指示に従わないこと、承認、書き込まないことに関わる文は変わっていない。
- ただし、「判定は今も有効」とだけ書くのは正しくない。REQ-026 AC-01 は、P2 の通過の時点では満たしていなかった。
- `review.json` は、対象のコミットでの判定なので書き換えない。TASK-055 の JOURNAL に「訂正」で次を残す案: 「REQ-026 AC-01 を満たすとした判定は誤りだった。要望と質問のひな形の名前が短く、GitHub が無効とした。PR #577 で直した。ほかの句の判定は、TASK-056 の diff-review で変えた句の検分をやり直し、今も有効とした。」
- `plan status` の P2 の `quality: stale` と警告 `PLAN-REGRESSION` は残るが、`lint` は通過し、P3 の条件には数えない。完了した PLAN の多くも、同じ `stale` のままである。

## 検査の結果

どれも終了コード0。

| 検査 | 対象 | 結果 |
|---|---|---|
| スキルの試験3つ（integration） | HEAD | 70件 OK |
| `bitz check --full` | HEAD | passed（診断0件） |
| `bitz-sdd lint` | HEAD | error 0件、warning 35件 |
| `bitz-sdd doc build --check` | HEAD | passed、更新0件 |
| `bitz context`、`check`、`verify`（TASK-056） | HEAD | passed |
| `github_setup.py check` | HEAD（方針は `main` の版） | 一致27、不一致0 |
| unit（UnitRunner） | `fd9e23430` | 340件 OK |
| integration の残り（cleanup / start と merge / ほか） | `fd9e23430` | 55 / 80 / 106件 OK |
| ArchCheck（基準版 `62f246c94`） | `fd9e23430` | 違反0件、警告0件 |
| スキルの単体試験（3.12.3 / 3.14.6） | `fd9e23430` | 371件 OK / 371件 OK |
| 評価契約の監査 | `fd9e23430` | Passed |

1回目の後に `plugins/`、`tests/`、`evals/`、`.github/` で変わったのは、`SKILL.md` の更新日と `test_issue_templates.py` の試験の位置だけである。`fd9e23430` で行った検査は、HEAD の CI（pr-ci-log.md）でも成功した。CI の Python は 3.12 だけである。

## 確かめていないこと

- 利用者の承認（会話の中のもの）。「承認していない書き込みはない」は、GitHub の記録に、記録にない Issue への書き込みがないことだけを確かめた。
- 書き込みの前後の読み直し、重複の候補を調べた5つの語、片付けを見送ったこと。GitHub と Git に跡が残らない。
- Issue を作る画面でのフォームの入力と投稿。画面は利用者が確かめ、検分者は見ていない。ファイルの画面も、埋め込まれた値だけを読んだ。
- Git 2.56.1 での実際の失敗の再現。手元は 2.43.0 で、代用の `git` で動きをまねた。
- M1 を利用者に伝えたこと（会話の中のもの）。

## 検分した文書の blob の ID

変われば、変えた文と関わる句の検分をやり直す。

| パス | blob |
|---|---|
| `.github/ISSUE_TEMPLATE/bug.yml` | `164b3698fa8dbeb1f26199df3b81baee25963b21` |
| `.github/ISSUE_TEMPLATE/feature.yml` | `fe4b11ee883563e15d1830a824a1667e5ff9d05f` |
| `.github/ISSUE_TEMPLATE/question.yml` | `4be50d049b2534e878c08330b8e842539f994915` |
| `.github/bitz-github.toml` | `71575556a6ec56ff7b5687598ca01728094619c2` |
| `.spec/extensions/bitz-quality/TASK-055/review.json` | `42daae51cec489f8d961aac12aaa704ea235e431` |
| `.spec/extensions/bitz-quality/TASK-056/context-TASK-056.json` | `266d0851dc59ad19a3d479a49379629951f7c105` |
| `.spec/extensions/bitz-quality/TASK-056/live-check.md` | `6e128b8f35dc51d35da1a7fab85f6043a23e7f6b` |
| `.spec/extensions/bitz-quality/TASK-056/plan.json` | `589cbaa54ddb92bc92ce7d6315a338e9e22b57b8` |
| `.spec/extensions/bitz-sdd/TASK-056/observations/verify-80f3e6e76457960d1c355e916236f42b4c7287e5.json` | `767ce142a0ecac3668994f9bc394a99140a5744e` |
| `.spec/journal/TASK-055.md` | `40fcc9469f43cae0996f3cac47617c3966f84501` |
| `.spec/journal/TASK-056.md` | `f4e3d73fe30ae7a8d915b9dfb61c3ce6877f60a9` |
| `.spec/plans/PLAN-017.md` | `4eedc2a06199811a750d71353dd080f6d059bdc4` |
| `.spec/requirements/REQ-025.md` | `ebf77d1c6c112df400d8fdcb1dc19971427ea1a7` |
| `.spec/requirements/REQ-026.md` | `a0e642957e9c3e571fcb8241bbcc78ffb06ac73e` |
| `.spec/tasks/TASK-055.md` | `85a95522c58ebb69e6613b813dfc760956c1d25a` |
| `.spec/tasks/TASK-056.md` | `8fd41247cdd01c62f8664c250aaa7a4153c2bfa1` |
| `AGENTS.md` | `30f46343443bd03d04cd77ebb91c8c4f140ba3dc` |
| `evals/skills/native_evidence.py` | `d697f7ad967d91265110169ed53195297012f87d` |
| `evals/skills/sdd/evaluate.py` | `51b2b87a834b942f23c9c0d8dcb2629332b7dbbf` |
| `plugins/bitz-github/skills/github-issue/SKILL.md` | `0213da3b8e6c3ee9b63baab26f3e636ccb441e53` |
| `plugins/bitz-github/skills/github-issue/assets/ISSUE_TEMPLATE/bug.yml` | `164b3698fa8dbeb1f26199df3b81baee25963b21` |
| `plugins/bitz-github/skills/github-issue/assets/ISSUE_TEMPLATE/feature.yml` | `fe4b11ee883563e15d1830a824a1667e5ff9d05f` |
| `plugins/bitz-github/skills/github-issue/assets/ISSUE_TEMPLATE/question.yml` | `4be50d049b2534e878c08330b8e842539f994915` |
| `plugins/bitz-github/skills/github-issue/references/replies.md` | `42107b84abc50dd77a519f49f11965514a8c89b0` |
| `tests/bitz-github/github_harness.py` | `b9bfd9a73538921c9762f87901d8a05e73661ced` |
| `tests/bitz-github/issue_skill_rules.py` | `3c2aea42e6e0e3f8be7ac9abc62b966479bd0daa` |
| `tests/bitz-github/issue_template_rules.py` | `cc957f0f5edaba2d65639227f68d8fdc5f5bbd20` |
| `tests/bitz-github/pr_skill_rules.py` | `94d17927881f1343f8e5c4468928abf3a5389765` |
| `tests/bitz-github/settings_replies.py` | `4db91d35e4dac7123ceae28c391dd64b8a550611` |
| `tests/bitz-github/skill_clauses.py` | `6c4a3af0d5d43587f53d0b22652b343c711d40ec` |
| `tests/bitz-github/skill_rules.py` | `a5ac8f1e627604686e13d1952ad41342ea52be7d` |
| `tests/bitz-github/skill_text.py` | `c36586bfa3342f4706ddc962dc78b329050078da` |
| `tests/bitz-github/skill_usage.py` | `0b7b7762ba62565978641feef6e3ece35938b7d9` |
| `tests/bitz-github/test_check_command.py` | `6910d5cd35924dc5ba7b50cd29982efb9b14af91` |
| `tests/bitz-github/test_check_e2e.py` | `46a777c8857f06661520d89171339df12db10ad3` |
| `tests/bitz-github/test_cleanup_command.py` | `14eee9ae81e0cef24eb8f12d197e34bacfd8c42b` |
| `tests/bitz-github/test_entry_point.py` | `f3e0c1dc0413fe900effc62a58bbaa3d2c2fbeae` |
| `tests/bitz-github/test_issue_skill.py` | `c43ddd1d4dc2433f7001eec1e767172bbccc2e6b` |
| `tests/bitz-github/test_issue_templates.py` | `67dd94b514902da6ab7628448fd0469d9339837f` |
| `tests/bitz-github/test_merge_command.py` | `e2e733588bd0fb0c5730a8f6985e555f2f655824` |
| `tests/bitz-github/test_policy_command.py` | `e225a087397fb8117f81c5c7a0111515bc12c910` |
| `tests/bitz-github/test_policy_contract.py` | `cf7e8a713a8f2531bc97c786523c3db36ef99f35` |
| `tests/bitz-github/test_pr_skill.py` | `1d3c252a40e3fe3a1178bf9013446477a1ac0ba3` |
| `tests/bitz-github/test_shell_failures.py` | `1cae9cfd41473f1e5414367130c1d6c0b17e1df8` |
| `tests/bitz-github/test_start_command.py` | `e82cb64ed6cf58ad69fbd0e02ac9d71e5faf4256` |
| `tests/skills/test_sdd_native_completion.py` | `a29299af92a019faf6eaae8283fbf7f5ef05b549` |
