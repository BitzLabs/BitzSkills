# bitz-sdd の受入れの fixture

`bitz-sdd` の受入れの fixture である。第1段（note の検査）、第2段（JOURNAL と spike、放置した TASK の報告）、第3段（MS と PLAN の静的な検査、TASK のリスクの帯、report --overdue）、第4段（PLAN の通過の条件の評価、記録の古さ、検査の保護）、第5段の前半（書くコマンドの `record verify`、`journal add`、`plan new`）と後半（段階の通過の記録の `plan pass` と `record verify --plan`）を含み、その後の使いにくさの改良（止まった理由、足りない確認、変更を見るコマンド、`record verify --plan --all-phases`）と、文書のつながり（`links`、`graph`、切れたリンクの正しいパスの提示）、実地の利用で見つけた使いにくさの改良（記録した後の `manual` の評価し直し、記録の中の手元の絶対パスの警告 `EXT-RECORD-LOCAL-PATH`）、用語集 spec と `lint` の用語集検査（`.spec/glossary/*.yaml`）、単一・複合ワークスペースのドキュメント生成 `doc build` / `--check` と章立てマニフェスト検査（`.spec/extensions/bitz-doc.yaml`）までの規範（0.15.0）に期待値を合わせている。形と道具の契約は
[`plugins/bitz-sdd/spec/03_fixtureの形式.md`](../../../plugins/bitz-sdd/spec/03_fixtureの形式.md) による。
期待値は、規範（`plugins/bitz-sdd/spec/01_共通契約.md`、`02_note.md`、`04_journal.md`、`05_spike.md`、`06_ms.md`、`07_plan.md`、`08_plan_status.md`、`09_write_commands.md`、`10_plan_pass.md`、`11_links.md`、`12_glossary.md`、`13_doc_build.md`）と `plugins/bitz-sdd/schemas/` だけを根拠に決め、実装を読んで合わせていない。

## 道具

| 目的 | コマンド |
|---|---|
| 形と網羅の監査（CLI と Core を呼ばない） | `uv run fixtures/bitz-sdd/validate_fixtures.py` |
| CLI で実行して比べる（実行の前後で、作業ツリー、Git の状態とインデックス、`HOME` が、期待する変更（`files`。03 §4.1）のほかに変わらないことも確かめる） | `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6` |
| `PYTHONHASHSEED` を変えて比べる | `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 12345` |
| 各 fixture の Core の `check --full`、`verify`、`index` の状態を確かめる | `uv run fixtures/bitz-sdd/run_fixtures.py --core-status --jobs 6` |
| PLAN の評価の期待値を、独立の計算と突き合わせる（監査にも含む） | `uv run fixtures/bitz-sdd/plan_reference.py`（`--only <ID>` で絞れる） |
| 道具の試験 | `uv run fixtures/run_fixture_tests.py --target bitz-sdd` |

- 道具の依存は、各ファイルの先頭に書いてある（PEP 723）。パスの検査、準備の Git、書き換えの観測は、Core の適合 fixture と同じ関数（`fixtures/core/conformance/harness.py`）を使う（03 §1）。
- `run_fixtures.py` は、03 §3 の引数（`--cli`、`--core`、`--only`、`--hash-seed`）に加えて、`--jobs`（同時に実行する数）と `--core-status` を持つ。
- `{{commit:N}}`（03 §2）は、段の名前と中身と、`args` と、期待値の中で、N 番目の段のコミットの ID に置き換える。記録（`.spec/extensions/`）の名前と中身で使う。
- `stage: true` の段（03 §2）は、その段で書いたか消したファイルだけを、パスを指定してステージし、コミットしない。
- `--core-status` は CLI を起動せず、`lint`、`plan status`、`plan next`、`plan pass` の fixture の最後の作業ツリーで、Core の `check --full --format json`（`args` の `--base` があれば同じ `--base`）だけを実行する。
  `EXT-CORE-CHECK-FAILED` を期待する fixture では Core が通過状態でないこと、期待しない fixture では通過状態（`passed` か `passed_with_warnings`）であることを確かめる。
  `record verify` の fixture では、TASK ごとに Core の `verify` を実行し、期待する記録の `status`、終了コード、コミットが、Core の結果と合い、`failed` なら `commands` に `failed` の項目があること（09 §3.4 の4）を確かめる。`EXT-VERIFY-UNUSABLE` と `EXT-TREE-DIRTY` の fixture では、Core の結果を表示するだけで、判定しない。`record verify --plan` の fixture では、期待する記録の TASK だけを実行する（どの TASK を選ぶかは `plan_reference.py` が確かめる）。
  `links` と `graph` の JSON の形の fixture では、Core の `index --format json` を実行し、`EXT-CORE-INDEX-FAILED` を期待する fixture では索引が 11 §2.1 の2で通らないこと、期待しない fixture では通ること（`status`、`scope`、`workspaces`、`documentCount`）を確かめる。`doc build` の JSON の形の fixture では、複合ワークスペースなら Core の `check --all-workspaces --format json` と `index --all-workspaces --format json`、単一ワークスペースなら `check --full --format json` と `index --format json` を実行し、`EXT-CORE-CHECK-FAILED`・`EXT-CORE-INDEX-FAILED` の期待と一致することを確かめる。
- `HOME` を一時ディレクトリに変えても uv のキャッシュと Python を使い直せるよう、`UV_CACHE_DIR` と `UV_PYTHON_INSTALL_DIR` が未設定なら、`uv cache dir` と `uv python dir` の値を渡す（03 §3 の4）。
- 段のコミットのメッセージは、段の配列の1始まりの番号で `step <番号>` とする（03 §3 の3）。`report --stale` の期待値の `lastCommit` は、この道具で段を行った作業ツリーで
  `git log -1 -- <パス>` が返すコミットの ID であり、作者と記録者と日時とメッセージを固定しているので、どの環境でも同じになる。
- `validate_fixtures.py` は、03 §5 の1〜6に加えて、期待値が 01 §6.1 と §6.2（重大度、状態、並びとまとめ、行番号、終了コード）、02 §11 と 04 §8（items の並び、note と TASK のそれぞれの閾値、noteDays と taskDays）、06 §7（report --overdue の並び、passed の診断が空）、08 §1、§4、§4.1 と §8（状態、今の段階、passable、null の範囲、並び、`nextTasksReason` と `otherTasks` の対応、error の形）、09 §1.1、§1.4、§3.5、§3.5.1、§4.5、§5.4（書いたファイルの置き場と、`written`、`records`、`task`、`plan` の対応、`record verify` の状態と `EXT-RECORD-LOCAL-PATH` のパス）、10 §4〜§7（`ready` と状態、`manual` の条件の結果（記録したら `passed`、ほかは `unknown`）、確認の項目の番号と並び、受け付けない確認の result、足りない確認の診断、`changeCommands` のパス）、11 §1、§4〜§6（`links` と `graph` の状態と診断と終了コード、出入りの配列の並び、自分の ID の扱い、図の節点の並びと距離と辺、`root`、`nodes`、`edges` から決まる `mermaid`、`suggestions` の target の重複と `./`）、13 §1.2・§3・§6・§7（`doc build` の状態・`checkOnly`・`outputDir`・`written`/`unchanged`/`deleted`・`DOC-BUILD-STALE`・`files`・`.bitz-doc-manifest.json` の整合）、01 §3 の版（0.15.0）と食い違わないことも確かめる。
  `expected.json` の `text`（03 §4）は、`graph` の text の形の fixture だけに書け、mermaid の文字列の形（`graph LR`、節点、辺、`style` の行と最後の LF）であることを確かめる。`graph` の text の形の error は標準出力へ何も書かない（11 §5）ので、`stdout: "empty"` で終了コード3を認め、そのときは `stderr: "nonempty"` を求める（03 §5 の5 の例外）。
  `EXT-CORE-INDEX-UNAVAILABLE` と `EXT-INPUT-CHANGED` は fixture で作れない（fixture の Core は索引を持ち、CLI の実行の途中に Core の文書を変えられない）ので、陽性の例を求めず、陰性の例だけを求める（03 §5 の3 の例外。実装の単体試験で確かめる）。
  `result` のスキーマの検証では、比べない `message` に空の文字列を、`plan status` と `plan pass` の `reasons` に空の配列を補う（スキーマはどちらも必須とするため。03 §5 の1）。
  同時に確かめる fixture の数は `--jobs` で変えられる。
- `plan_reference.py` は、08 の評価を規範から独立に書いた計算で、`plan status`、`plan next`、`lint` の fixture の期待値と突き合わせる（03 §5.1）。10 §3〜§6 の `plan pass` の計算と、10 §9 の `record verify --plan` が選ぶ TASK も含む（`status` が `error` の fixture と、`plan pass` が書く中身は計算しない）。Core の `check` の結果、基準版を使えるか、
  lint の error の有無は、期待値の `diagnostics` から読む。規範を改めたら、`bitz_sdd` の実装を見ずに直す。
- `test_fixture_tools.py` は、道具が誤りを見逃さないことを、わざと壊した入力で確かめる（03 §7）。`plan_reference.py` の式を変えたら、規則を1か所ずつ壊す一覧（`MUTATIONS`）の元の式も合わせる。
  08 と 10 の規則を見分ける fixture を加えたら、その規則を壊した式を一覧に足す。

## covers の扱い

- 診断を確かめる fixture は、確かめるコードを `covers` に持つ。陽性の例は結果にそのコードが現れ、陰性の例は現れない（03 §5 の3と4）。
- 診断コードを確かめない fixture（通過の例 `PASS-*`、`report --stale` と `report --overdue` の一覧の `REPORT-STALE-*` と `REPORT-OVERDUE-*`、引数の誤り `ARGS-*`、`VERSION-001`、`TEXT-*`、条件の評価を確かめる `PLAN-STATUS-*` と `PLAN-NEXT-*` の多く、書くコマンドの通過の例 `RECORD-VERIFY-*`、`JOURNAL-ADD-*`、`PLAN-NEW-*` の一部、`plan pass` の下見、履歴、記録を確かめる `PLAN-PASS-VIEW-*`、`PLAN-PASS-START-*`、`PLAN-PASS-EXIT-*`、`PLAN-PASS-CHECK-*`、`PLAN-PASS-COMMAND-*`、`PLAN-PASS-TASK-*`、`PLAN-PASS-REVIEW-*`、`PLAN-PASS-RECORD-*`、`PLAN-PASS-WRITE-*` の多く、文書のつながりを確かめる `LINKS-*` と `GRAPH-*` の多く）は `covers` を `[]` とする（03 §2）。

## 対応表

| fixture | 内容 | covers | 根拠の規範 |
|---|---|---|---|
| `ADR-ACCEPT-NOTE-OPEN-001` | 承認する ADR の x-derived-from の note が open なら ADR-ACCEPT-NOTE-OPEN になる | `ADR-ACCEPT-NOTE-OPEN` | 02 §10.2 |
| `ADR-ACCEPT-NOTE-OPEN-002` | note が concluded、note が値を使えない、基準版ですでに accepted の ADR は ADR-ACCEPT-NOTE-OPEN にならない | `ADR-ACCEPT-NOTE-OPEN` | 02 §10.2（値を使える note、承認する ADR） |
| `ADR-ACCEPT-REJECTED-001` | 承認する ADR の蒸留元に comparison か architecture の note があり、[REJECTED] のタグの行（コードブロックの外）がなければ ADR-ACCEPT-REJECTED になる | `ADR-ACCEPT-REJECTED` | 02 §10.2、§8.2 |
| `ADR-ACCEPT-REJECTED-002` | [REJECTED] のある ADR と、蒸留元が investigation だけの ADR は ADR-ACCEPT-REJECTED にならない | `ADR-ACCEPT-REJECTED` | 02 §10.2 |
| `ADR-ACCEPT-TAGS-001` | 基準版のない accepted の ADR に [DECISION] か [RATIONALE] のタグの行がなければ ADR-ACCEPT-TAGS になる（コードブロックの中は数えない） | `ADR-ACCEPT-TAGS` | 02 §10.2、§6.1、§6.2 |
| `ADR-ACCEPT-TAGS-002` | 基準版で proposed の ADR を accepted にすれば承認する ADR で、基準版で accepted の ADR（別のパスへ移したものを含む）は承認する ADR でない | `ADR-ACCEPT-TAGS` | 02 §10.2（承認する ADR、基準版の同じ id） |
| `ADR-ACCEPT-TAGS-003` | 字下げしたタグの行のある accepted、タグのない proposed と rejected の ADR は ADR-ACCEPT-TAGS にならない | `ADR-ACCEPT-TAGS` | 02 §6.2（tagLinePattern）、§10.2 |
| `ADR-ACCEPT-TAGS-004` | Core の文書と基準版の ADR は先頭の BOM を除いて読むので、BOM のある accepted の ADR も判定し、基準版で BOM のある accepted の ADR は承認する ADR でない | `ADR-ACCEPT-TAGS` | 01 §4.3（BOM を除く）、02 §10.2 |
| `ADR-DERIVED-FROM-INVALID-001` | x-derived-from が文字列、マッピング、字句の誤りを含む配列、note でない ID の配列なら ADR-DERIVED-FROM-INVALID で、正しい要素も使わない（ADR-ACCEPT-NOTE-OPEN を行わない） | `ADR-DERIVED-FROM-INVALID`、`ADR-ACCEPT-NOTE-OPEN` | 02 §10.1、§10.2、note-frontmatter.schema.json の noteIdArray |
| `ADR-DERIVED-FROM-INVALID-002` | 空の配列と、ブロックの形の note の ID の配列は ADR-DERIVED-FROM-INVALID にならない | `ADR-DERIVED-FROM-INVALID` | 02 §10.1（空でもよい） |
| `ADR-SIZE-001` | 121行か5,001字の ADR（入れ子のディレクトリを含む）は ADR-SIZE になる | `ADR-SIZE` | 02 §10.3 |
| `ADR-SIZE-002` | ちょうど120行、ちょうど5,000字、BOM を除いて5,000字の ADR は ADR-SIZE にならない | `ADR-SIZE` | 02 §10.3（超えた場合だけ、BOM を除く） |
| `ADR-SIZE-003` | 設定の adr.chars: 300 を使う | `ADR-SIZE` | 01 §8、02 §10.3 |
| `ARGS-001` | --format の値が json でも text でもなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-002` | 同じオプションの2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-003` | 未知のオプションは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-004` | 値の欠けたオプションは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-005` | report に --stale も --overdue もなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-006` | report に --base があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-007` | lint に report のオプション --note-days があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-008` | --note-days 0 は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-009` | --note-days が10桁なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-010` | 未知のコマンド（規範にない trace）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-011` | --workspace の値がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-012` | --note-days の先頭の0は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-013` | lint に report のオプション --stale があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2 |
| `ARGS-014` | コマンドを指定しない bitz-sdd は引数の誤りで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-015` | ワークスペースのない場所でも、引数の誤り（--format の値）を先に判定し、EXT-WORKSPACE-MISSING にならないで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-016` | ない --workspace のパスと引数の誤りが重なっても、引数の誤りを先に判定するで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-017` | ワークスペースのない場所の report に --stale も --overdue もなくても、引数の誤りを先に判定するで、標準出力に何も書かず、終了コード4になる | — | 01 §3（コマンドのない bitz-sdd、引数の誤りはワークスペースの決定より先）、§6.2 |
| `ARGS-018` | lint に report のオプション --task-days があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-019` | --task-days 0 は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-020` | --task-days が10桁なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-021` | --task-days の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-022` | journal add に --status も項目もなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（引数の誤り）、§6.2、09 §2 |
| `ARGS-023` | report に --stale と --overdue の両方があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-024` | --overdue に --note-days があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-025` | --overdue に --task-days があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-026` | report --overdue に --base があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-027` | lint に report のオプション --overdue があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-028` | --overdue の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-029` | plan status に PLAN の ID がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、§6.2 |
| `ARGS-030` | plan に status、next、new のどれもなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-031` | plan の未知のコマンドは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-032` | 桁の足りない PLAN の ID は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-033` | PLAN の ID が2つあれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-034` | plan next に PLAN の ID がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-035` | 小文字の PLAN の ID は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-036` | 末尾に改行のある PLAN の ID は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-037` | plan に report のオプション --stale があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-038` | plan に report のオプション --note-days があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-039` | まだ加えていない（第5段の後半の）--run-verify は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-040` | plan status の --base の値がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-041` | ワークスペースのない場所でも、PLAN の ID の誤りを先に判定する引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-042` | plan status の --format の値が json でも text でもなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §1、§3（引数の誤り）、08 §1 |
| `ARGS-043` | record に verify がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-044` | record の未知のコマンドは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-045` | journal に add がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-046` | plan new に位置の引数があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-047` | record verify に TASK の ID が1つもないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-048` | record verify に同じ TASK の ID が2つあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-049` | record verify の ID の1つが字句に合わない（桁が足りない）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-050` | record verify の、末尾に改行のある ID は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §10（文字列の全体に一致）、01 §3、§6.2 |
| `ARGS-051` | journal add に TASK の ID がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-052` | journal add に TASK の ID が2つあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-053` | journal add の、TASK でない ID は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-054` | --timeout 0 は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-055` | --timeout の先頭の0は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-056` | --timeout 3601（範囲の上限を1つ超える）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-057` | --timeout の、末尾に改行のある値は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §10（文字列の全体に一致）、01 §3、§6.2 |
| `ARGS-058` | record verify の --workspace の値が -- で始まる（値の欠けとし、EXT-WORKSPACE-MISSING にしない）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-059` | plan new の --workspace の値が -- で始まるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-060` | --timeout の値がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-061` | --status の値がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-062` | --at の値がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-063` | 自由な文を取る --did の値がない（引数の最後にある）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-064` | --title の値がない（引数の最後にある）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-065` | --serves の値が -- で始まるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-066` | journal add に --status がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-067` | --at の値が日時の形に合わない（T でなく空白で区切る）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.3、01 §3、§6.2 |
| `ARGS-068` | --at の時差がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.3、01 §3、§6.2 |
| `ARGS-069` | --at の時が24なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.3、01 §3、§6.2 |
| `ARGS-070` | --at の日が実在しない（閏年でない年の2月29日）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.3、01 §3、§6.2 |
| `ARGS-071` | --at の時差の分が60なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.3、01 §3、§6.2 |
| `ARGS-072` | --at の、末尾に改行のある値は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.3、01 §10（文字列の全体に一致）、01 §3、§6.2 |
| `ARGS-073` | --status の値が語彙にないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.5、01 §3、§6.2 |
| `ARGS-074` | --status 完了待ち に --did がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.5、01 §3、§6.2 |
| `ARGS-075` | --status 停止 に --reason がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.5、01 §3、§6.2 |
| `ARGS-076` | --status 停止 に --resume がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、04 §4.5、01 §3、§6.2 |
| `ARGS-077` | 必須でない項目の値が空の文字列なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-078` | 必須でない項目の値が、全角の空白と改行だけ（前後の空白を除くと空）なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-079` | plan new に --title がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-080` | plan new に --single-phase も --phase もないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-081` | plan new に --single-phase と --phase の両方があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-082` | --title が、前後の空白を除くと空なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-083` | --title が、前後の空白を除いて121字なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、plan-frontmatter.schema.json の title、01 §3、§6.2 |
| `ARGS-084` | --title の途中に改行があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-085` | --title の途中にタブがある（タブを許すのは項目の値だけ）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-086` | 2つ目の --phase が、前後の空白を除くと空なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-087` | --phase の途中に U+2029 があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-088` | --serves の値の字句の誤り（PLAN の ID）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-089` | --serves の同じ値が2つあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-090` | 項目の値の途中に制御文字（U+001B）があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-091` | 項目の値の途中に、LF の続かない CR があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、§4.2（CRLF だけを直す）、01 §3、§6.2 |
| `ARGS-092` | 項目の値の途中に U+0085（Cc）があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-093` | 項目の値の途中に U+2028 があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-094` | 項目の値に UTF-8 で表せない文字（0xFF のバイト）があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-095` | --title に UTF-8 で表せない文字（0xFF のバイト）があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-096` | --timeout の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-097` | --did の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-098` | --title の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-099` | --single-phase の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-100` | record verify の、Core のオプションの --report は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-101` | record verify の --base は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-102` | journal add の --base は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-103` | plan new の --base は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-104` | plan status の、plan new のオプションの --title は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、01 §3、§6.2 |
| `ARGS-105` | record verify の --format の値が json でも text でもないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2、01 §3、§6.2 |
| `ARGS-106` | ワークスペースのない場所の、record verify の ID の誤りは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2（ファイルを見ずに決まる）、01 §3（ワークスペースの決定より先）、01 §3、§6.2 |
| `ARGS-107` | ワークスペースのない場所の、journal add の項目の欠けは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2（ファイルを見ずに決まる）、01 §3（ワークスペースの決定より先）、01 §3、§6.2 |
| `ARGS-108` | ワークスペースのない場所の、plan new の --serves の字句の誤りは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 09 §2（ファイルを見ずに決まる）、01 §3（ワークスペースの決定より先）、01 §3、§6.2 |
| `ARGS-109` | plan pass に PLAN の ID も段階の ID もないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-110` | plan pass に段階の ID がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-111` | plan pass の段階の ID と PLAN の ID の順が逆なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-112` | plan pass の PLAN の ID の字句の誤り（数字が2桁）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-113` | plan pass の段階の ID の字句の誤り（P0）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-114` | plan pass に段階の ID が2つあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-115` | --by のない plan pass に --commit があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-116` | --by のない plan pass に --confirm があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-117` | --by のない plan pass に --at があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-118` | --by のある plan pass に --commit がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-119` | --commit の値が省略した7桁の ID なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-120` | --commit の値が HEAD なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-121` | --commit の値が大文字の16進数なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-122` | --commit の値が41桁なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-123` | --commit の値の末尾に改行があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §10（字句は全体に一致させる）、01 §3、§6.2 |
| `ARGS-124` | --confirm の値に番号も = もないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-125` | --confirm の値に = がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-126` | --confirm の番号が0なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-127` | --confirm の番号が0で始まるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-128` | --confirm の番号が7桁なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-129` | --confirm の番号の前に空白があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-130` | --confirm の番号が全角の数字なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-131` | --confirm の同じ番号が2つあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-132` | --confirm の文が空なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-133` | --confirm の文が、前後の空白（全角の空白）を除くと空なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-134` | --confirm の文の途中に改行があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-135` | --confirm の文の途中にタブがあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-136` | --confirm の文の途中に U+2028 があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-137` | --confirm の文に UTF-8 で表せない文字（0xFF のバイト）があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-138` | --by の値が空なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-139` | --by の値が、前後の空白を除くと空なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-140` | --by の値の途中に改行があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-141` | --by の値の途中に U+0085 があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-142` | --by の値の途中に U+2029 があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-143` | --by の値に UTF-8 で表せない文字（0xFF のバイト）があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-144` | --at の日が実在しない（2月30日）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、07 §3.2、01 §3、§6.2 |
| `ARGS-145` | --at の値が日時なのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、07 §3.2、01 §3、§6.2 |
| `ARGS-146` | plan pass に --base があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-147` | --by の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-148` | --commit の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-149` | --by の値がない（引数の最後にある）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-150` | --confirm の値がない（引数の最後にある）のは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-151` | --confirm の次の引数がほかのオプションなら、それを値とするので、番号で始まらない値は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-152` | plan pass に record verify のオプションの --timeout があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、01 §3、§6.2 |
| `ARGS-153` | plan pass の --format の値が json でも text でもないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3、01 §3、§6.2 |
| `ARGS-154` | plan status に plan pass のオプションの --by があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、01 §3、§6.2 |
| `ARGS-155` | ワークスペースのない場所の、plan pass の段階の ID の欠けは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3（ワークスペースの決定より先）、01 §3、§6.2 |
| `ARGS-156` | record verify に --plan と TASK の ID の両方があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-157` | record verify の --plan の値が PLAN の ID の形でないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-158` | record verify の --plan の値がないのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-159` | record verify の --plan の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-160` | plan status に record verify のオプションの --plan があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、01 §3、§6.2 |
| `ARGS-161` | record verify に TASK の ID だけがあって --plan がないのに --all-phases があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-162` | record verify に --plan も TASK の ID もないのに --all-phases があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1、01 §3、§6.2 |
| `ARGS-163` | record verify に --plan と TASK の ID と --all-phases のすべてがあるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 10 §1（--all-phases は値を取らない）、01 §3、§6.2 |
| `ARGS-164` | record verify の --all-phases の2回の指定があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（同じオプションの2回以上の指定）、§6.2 |
| `ARGS-165` | plan pass に record verify のオプションの --all-phases があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、§6.2 |
| `ARGS-166` | plan next に record verify のオプションの --all-phases があるのは引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、§6.2 |
| `ARGS-167` | links に ID がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-168` | links に ID が2つあれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-169` | links の ID が規範文の ID（REQ-001:AC-01）なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-170` | links の ID の数字が2桁なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-171` | links の ID が小文字なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-172` | links の ID の接頭辞が対象の種類でない（JOURNAL）なら引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-173` | links に graph のオプションの --depth があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、11 §1、§6.2 |
| `ARGS-174` | graph の --depth 0 は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-175` | graph の --depth 10 は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-176` | graph の --depth の先頭の0（01）は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-177` | graph の --depth の値がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（値の欠けたオプション）、11 §1、§6.2 |
| `ARGS-178` | graph の --depth の2回の指定は引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（同じオプションの2回以上の指定）、11 §1、§6.2 |
| `ARGS-179` | graph に ID がなければ引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 11 §1、01 §3（引数の誤り）、§6.2 |
| `ARGS-180` | graph に lint のオプションの --base があれば引数の誤りで、標準出力に何も書かず、標準エラー出力に理由を書き、終了コード4になる | — | 01 §3（未知のオプション）、11 §1、§6.2 |
| `ARGS-181` | ワークスペースのない場所でも、graph の --depth の誤りを先に判定し、EXT-WORKSPACE-MISSING にならないで、標準出力に何も書かず、終了コード4になる | — | 01 §3（引数の誤りはワークスペースの決定より先）、11 §1、§6.2 |
| `DOC-ARGS-001` | doc の後に build がない場合は引数の誤り（終了コード 4）になる | — | 13 §1.1、01 §3、§6.2 |
| `DOC-ARGS-002` | doc の後に build 以外のサブコマンドがある場合は引数の誤り（終了コード 4）になる | — | 13 §1.1、01 §3、§6.2 |
| `DOC-ARGS-003` | doc build に位置引数がある場合は引数の誤り（終了コード 4）になる | — | 13 §1.1、01 §3、§6.2 |
| `DOC-ARGS-004` | doc build に未知のオプションがある場合は引数の誤り（終了コード 4）になる | — | 13 §1.1、01 §3、§6.2 |
| `DOC-ARGS-005` | doc build で --check を 2 回指定した場合は引数の誤り（終了コード 4）になる | — | 13 §1.1、01 §3、§6.2 |
| `DOC-ARGS-006` | doc build で --format の値が json でも text でもない場合は引数の誤り（終了コード 4）になる | — | 13 §1.1、01 §3、§6.2 |
| `DOC-BUILD-001` | マニフェストなしの初回 doc build で 5 ビュー・specs・archive・book/unclassified.md・管理マニフェストを生成し手書き資料と共存する | — | 13 §1.2、§3、§4、§4.1、§6 |
| `DOC-BUILD-002` | 章立てマニフェスト・カスタム出力先・用語集・付録ありの doc build で glossary.md と章ページを生成し draft のみの章は book/ に作らず置換済み ADR を archive/ へ振り分ける | — | 13 §1.2、§2、§3、§4、§4.1、§6 |
| `DOC-BUILD-003` | 再生成で不要になった古い生成物と空の生成サブディレクトリを削除し既存の手書きファイルを無傷で残す | — | 13 §1.2 の9、§3、§6 |
| `DOC-BUILD-004` | --format を省いた doc build は text 出力で生成を行い終了コード 0 になる | — | 13 §1、01 §3、§6.2 |
| `DOC-BUILD-CONFLICT-001` | 管理マニフェスト未登録の既存ファイルと衝突した場合は一切書込み・削除せず DOC-BUILD-CONFLICT で停止する | `DOC-BUILD-CONFLICT` | 13 §1.2 の8、§3、§6 |
| `DOC-BUILD-CONFLICT-002` | 管理対象ファイルの先頭生成マーカーが消されている場合は一切書込み・削除せず DOC-BUILD-CONFLICT で停止する | `DOC-BUILD-CONFLICT` | 13 §1.2 の8、§3、§6 |
| `DOC-BUILD-CONFLICT-003` | 削除対象ファイルの先頭生成マーカーが消されている場合は一切書込み・削除せず DOC-BUILD-CONFLICT で停止する | `DOC-BUILD-CONFLICT` | 13 §1.2 の8、§3、§6 |
| `DOC-BUILD-CONFLICT-004` | 出力先ディレクトリ自体が通常ファイルの場合は DOC-BUILD-CONFLICT で停止する | `DOC-BUILD-CONFLICT` | 13 §3、§6 |
| `DOC-BUILD-CONFLICT-005` | 出力先ディレクトリ自体がシンボリックリンクの場合は DOC-BUILD-CONFLICT で停止する | `DOC-BUILD-CONFLICT` | 13 §3、§6 |
| `DOC-BUILD-CONFLICT-006` | 生成対象と重ならない既存の手書きファイルは DOC-BUILD-CONFLICT にならず無傷で共存する | `DOC-BUILD-CONFLICT` | 13 §3、§6 |
| `DOC-BUILD-EMPTY-001` | 文書が 0 件かつ既存の管理マニフェストがある場合は全削除せず DOC-BUILD-EMPTY で停止する | `DOC-BUILD-EMPTY` | 13 §1.2 の6、§6 |
| `DOC-BUILD-EMPTY-002` | 文書が 0 件でも既存の管理マニフェストがない場合は初回生成として DOC-BUILD-EMPTY にならず通過する | `DOC-BUILD-EMPTY` | 13 §1.2 の6、§4、§6 |
| `DOC-BUILD-EMPTY-003` | 既存の管理マニフェストがあっても文書が 1 件以上あれば DOC-BUILD-EMPTY にならない | `DOC-BUILD-EMPTY` | 13 §1.2 の6、§6 |
| `DOC-BUILD-STALE-001` | doc build --check で出力先に未生成ファイルがある場合は非変更で DOC-BUILD-STALE と終了コード 1 を返す | `DOC-BUILD-STALE` | 13 §1.2 の9、§6 |
| `DOC-BUILD-STALE-002` | doc build --check で更新対象と削除対象の差分がある場合は非変更で各ファイルに DOC-BUILD-STALE を返す | `DOC-BUILD-STALE` | 13 §1.2 の9、§6 |
| `DOC-BUILD-STALE-003` | --check を付けない doc build では出力先が空でも DOC-BUILD-STALE にならず生成して通過する | `DOC-BUILD-STALE` | 13 §1.2 の9、§6 |
| `DOC-BUILD-STALE-004` | doc build --check でも未管理ファイル衝突があれば手順 8 の DOC-BUILD-CONFLICT で停止し DOC-BUILD-STALE にならない | `DOC-BUILD-STALE`、`DOC-BUILD-CONFLICT` | 13 §1.2 の8・9、§3、§6 |
| `DOC-CONFIG-APPENDIX-MISSING-001` | appendices[].source が存在しないパスの場合は lint で DOC-CONFIG-APPENDIX-MISSING になる | `DOC-CONFIG-APPENDIX-MISSING` | 13 §2.1 |
| `DOC-CONFIG-APPENDIX-MISSING-002` | appendices[].source がディレクトリまたはシンボリックリンクの場合は lint で DOC-CONFIG-APPENDIX-MISSING になる | `DOC-CONFIG-APPENDIX-MISSING` | 13 §2.1 |
| `DOC-CONFIG-APPENDIX-MISSING-003` | appendices[].source が存在しないパスの場合は doc build で DOC-CONFIG-APPENDIX-MISSING となり書込みせず停止する | `DOC-CONFIG-APPENDIX-MISSING` | 13 §1.2 の5、§2.1、§6 |
| `DOC-CONFIG-APPENDIX-MISSING-004` | appendices[].source がワークスペース内の既存通常ファイルの場合は DOC-CONFIG-APPENDIX-MISSING にならない | `DOC-CONFIG-APPENDIX-MISSING` | 13 §2.1 |
| `DOC-CONFIG-REF-MISSING-001` | chapters[].docs に存在しない文書 ID がある場合は lint で DOC-CONFIG-REF-MISSING になる | `DOC-CONFIG-REF-MISSING` | 13 §2.1 |
| `DOC-CONFIG-REF-MISSING-002` | chapters[].docs に存在しない文書 ID がある場合は doc build で DOC-CONFIG-REF-MISSING となり書込みせず停止する | `DOC-CONFIG-REF-MISSING` | 13 §1.2 の5、§2.1、§6 |
| `DOC-CONFIG-REF-MISSING-003` | chapters[].docs のすべての文書 ID が bitz index に存在する場合は DOC-CONFIG-REF-MISSING にならない | `DOC-CONFIG-REF-MISSING` | 13 §2.1 |
| `DOC-CONFIG-SCHEMA-001` | 章立てマニフェストが 64 KiB を超える場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2 |
| `DOC-CONFIG-SCHEMA-002` | 章立てマニフェストに BOM が付いている場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2、01 §5 |
| `DOC-CONFIG-SCHEMA-003` | 章立てマニフェストに YAML 禁止構文（アンカー・エイリアス）がある場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2、01 §5 |
| `DOC-CONFIG-SCHEMA-004` | outputDir の先頭要素が禁止プレフィックス（.spec や .git）の場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2、doc-config.schema.json |
| `DOC-CONFIG-SCHEMA-005` | outputDir が末尾スラッシュや .. を含む場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2、doc-config.schema.json |
| `DOC-CONFIG-SCHEMA-006` | chapters[].id に予約 ID unclassified を指定した場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2、doc-config.schema.json |
| `DOC-CONFIG-SCHEMA-007` | chapters[].id が重複している場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2 |
| `DOC-CONFIG-SCHEMA-008` | 異なる章の chapters[].docs に同じ文書 ID が重複している場合は DOC-CONFIG-SCHEMA になる | `DOC-CONFIG-SCHEMA` | 13 §2 |
| `DOC-CONFIG-SCHEMA-009` | 章立てマニフェストがシンボリックリンクの場合は doc build で DOC-CONFIG-SCHEMA となり書込みせず停止する | `DOC-CONFIG-SCHEMA` | 13 §1.2 の5、§2、§6 |
| `DOC-CONFIG-SCHEMA-010` | ちょうど 64 KiB で先頭要素が .spec でない outputDir を持つ妥当な章立てマニフェストは DOC-CONFIG-SCHEMA にならない | `DOC-CONFIG-SCHEMA` | 13 §2、doc-config.schema.json |
| `DOC-CONFIG-SCHEMA-011` | 章立てマニフェストが存在しない場合は DOC-CONFIG-SCHEMA にならない | `DOC-CONFIG-SCHEMA` | 13 §2 |
| `DOC-CONFIG-UNCLASSIFIED-001` | chapters ありで未分類の現行有効文書がある場合は lint で DOC-CONFIG-UNCLASSIFIED（info）になる | `DOC-CONFIG-UNCLASSIFIED` | 13 §2.1 |
| `DOC-CONFIG-UNCLASSIFIED-002` | chapters ありで未分類の現行有効文書がある場合は doc build で info 診断を出しつつ book/unclassified.md を生成して通過する | `DOC-CONFIG-UNCLASSIFIED` | 13 §1.2、§2.1、§4、§4.1、§6 |
| `DOC-CONFIG-UNCLASSIFIED-003` | chapters 未指定または空配列のときは現行有効文書があっても DOC-CONFIG-UNCLASSIFIED にならない | `DOC-CONFIG-UNCLASSIFIED` | 13 §2.1 |
| `DOC-CONFIG-UNCLASSIFIED-004` | 現行有効文書がすべて分類済みであれば draft や superseded や TASK が章外でも DOC-CONFIG-UNCLASSIFIED にならない | `DOC-CONFIG-UNCLASSIFIED` | 13 §2.1、§4.1 |
| `DOC-CORE-FAILED-001` | Core の check --full が失敗した場合は EXT-CORE-CHECK-FAILED で書込み・削除せず停止する | `EXT-CORE-CHECK-FAILED` | 13 §1.2 の3、§6 |
| `DOC-CORE-UNAVAILABLE-001` | Core を起動できない場合は doc build が EXT-CORE-UNAVAILABLE（error、終了コード 3）で停止する | `EXT-CORE-UNAVAILABLE` | 13 §1.2 の2、§6 |
| `DOC-MANIFEST-INVALID-001` | 既存の .bitz-doc-manifest.json が壊れた JSON の場合は書込み・削除せず DOC-MANIFEST-INVALID で停止する | `DOC-MANIFEST-INVALID` | 13 §1.2 の8、§3、§6 |
| `DOC-MANIFEST-INVALID-002` | 既存の .bitz-doc-manifest.json がスキーマ違反の場合は書込み・削除せず DOC-MANIFEST-INVALID で停止する | `DOC-MANIFEST-INVALID` | 13 §1.2 の8、§3、§6 |
| `DOC-MANIFEST-INVALID-003` | 既存の .bitz-doc-manifest.json がシンボリックリンクの場合は DOC-MANIFEST-INVALID で停止する | `DOC-MANIFEST-INVALID` | 13 §1.2 の8、§3、§6 |
| `DOC-MANIFEST-INVALID-004` | 妥当な .bitz-doc-manifest.json がある場合の再生成は DOC-MANIFEST-INVALID にならない | `DOC-MANIFEST-INVALID` | 13 §3、§6 |
| `DOC-MULTI-BUILD-001` | 複合ワークスペースのルートから doc build を実行すると全体表紙と <ws-id>/ 配下に全ワークスペース分を一括生成し手書き資料と共存する | — | 13 §7.1〜§7.3、§7.6 |
| `DOC-MULTI-BUILD-002` | 複合ワークスペースのメンバー配下サブディレクトリから doc build を実行してもルート実行と同一の docs/ 配下・マニフェスト・結果 JSON になる | — | 13 §7.1〜§7.3、§7.6 |
| `DOC-MULTI-BUILD-003` | 複合ワークスペースで --workspace にメンバー配下を指定し --format を省いた doc build は text 出力でルート docs/ へ生成し終了コード 0 になる | — | 13 §7.1、§7.6、01 §3、§6.2 |
| `DOC-MULTI-COEXIST-001` | 複合ワークスペースの再生成で既存の手書きファイルを無傷で残しつつ古い生成物と空サブディレクトリを削除し DOC-BUILD-CONFLICT にならない | `DOC-BUILD-CONFLICT` | 13 §7.2 の7・8、§3、§6 |
| `DOC-MULTI-CONFIG-APPENDIX-001` | メンバーの章立てマニフェストの appendices[].source がルートにのみ存在しメンバーにない場合は DOC-CONFIG-APPENDIX-MISSING で無変更停止する | `DOC-CONFIG-APPENDIX-MISSING` | 13 §7.2 の4、§2.1、§6 |
| `DOC-MULTI-CONFIG-REF-001` | メンバーの章立てマニフェストがルートのみに存在する文書 ID を指定した場合は別ワークスペースの ID を流用せず DOC-CONFIG-REF-MISSING で無変更停止する | `DOC-CONFIG-REF-MISSING` | 13 §7.2 の4、§2.1、§6 |
| `DOC-MULTI-CONFIG-SCHEMA-001` | メンバーの章立てマニフェストに禁止出力先（.spec/out）がある場合は multiRoot 相対パスで DOC-CONFIG-SCHEMA となり無変更停止する | `DOC-CONFIG-SCHEMA` | 13 §7.2 の4、§2、§6 |
| `DOC-MULTI-CONFLICT-001` | 複合ワークスペースでルートの outputDir がメンバーの path と一致する場合は DOC-BUILD-CONFLICT で無変更停止する | `DOC-BUILD-CONFLICT` | 13 §7.2 の7、§6 |
| `DOC-MULTI-CONFLICT-002` | 複合ワークスペースでルートの outputDir がメンバーの path 配下にある場合は DOC-BUILD-CONFLICT で無変更停止する | `DOC-BUILD-CONFLICT` | 13 §7.2 の7、§6 |
| `DOC-MULTI-CONFLICT-003` | 複合ワークスペースでメンバーの path がルートの outputDir 配下にある場合は DOC-BUILD-CONFLICT で無変更停止する | `DOC-BUILD-CONFLICT` | 13 §7.2 の7、§6 |
| `DOC-MULTI-CONFLICT-004` | 複合ワークスペースで未管理ファイル衝突と先頭生成マーカー欠落がある場合は一切書込み・削除せず DOC-BUILD-CONFLICT で停止する | `DOC-BUILD-CONFLICT` | 13 §7.2 の7、§3、§6 |
| `DOC-MULTI-CONFLICT-005` | 複合ワークスペースでルートの outputDir（app）とメンバー path（apps/web）がセグメント単位で包含されない場合は DOC-BUILD-CONFLICT にならず生成する | `DOC-BUILD-CONFLICT` | 13 §7.2 の7、§6 |
| `DOC-MULTI-CORE-FAILED-001` | 複合ワークスペースでメンバーに Core 仕様エラーがある場合は EXT-CORE-CHECK-FAILED・outputDir null で無変更停止する | `EXT-CORE-CHECK-FAILED` | 13 §7.2 の2、§6 |
| `DOC-MULTI-CORE-FAILED-002` | 複合ワークスペースにカタログ未登録の .spec/ がある場合は check --all-workspaces 非通過により EXT-CORE-CHECK-FAILED で無変更停止する | `EXT-CORE-CHECK-FAILED` | 13 §7.2 の2、§6 |
| `DOC-MULTI-CORE-FAILED-003` | Git 不在の複合ワークスペースで doc build を実行すると Core の check --all-workspaces 非通過により EXT-CORE-CHECK-FAILED で無変更停止する | `EXT-CORE-CHECK-FAILED` | 13 §7.1、§7.2 の2、§6 |
| `DOC-MULTI-EMPTY-001` | 複合ワークスペースで全ワークスペースの文書が 0 件かつ既存の管理マニフェストがある場合は全削除せず DOC-BUILD-EMPTY で停止する | `DOC-BUILD-EMPTY` | 13 §7.2 の5、§6 |
| `DOC-MULTI-EMPTY-002` | 複合ワークスペースでメンバーが文書 0 件でもルートに 1 件文書があれば既存管理マニフェストがあっても DOC-BUILD-EMPTY にならず生成する | `DOC-BUILD-EMPTY` | 13 §7.2 の5、§6 |
| `DOC-MULTI-GLOSSARY-001` | 複合ワークスペースでは用語集をワークスペース単位で独立生成し（用語集のないメンバーには glossary.md を作らない）ルートの outputDir のみを使う | — | 13 §7.2 の4、§7.3、§7.5 |
| `DOC-MULTI-MANIFEST-001` | 複合ワークスペースで既存の管理マニフェストが壊れた JSON の場合は書込み・削除せず DOC-MANIFEST-INVALID で停止する | `DOC-MANIFEST-INVALID` | 13 §7.2 の7、§3、§6 |
| `DOC-MULTI-NESTED-001` | exclude 配下に入れ子複合ワークスペースと独立単一ワークスペースがあっても外側実行では除外範囲を含めず書き込まない | — | 13 §7.1、§7.2 |
| `DOC-MULTI-NESTED-002` | exclude 配下の入れ子複合ワークスペースのメンバー配下から実行すると入れ子自身の docs/ へ独立して複合生成する | — | 13 §7.1、§7.2 |
| `DOC-MULTI-NESTED-003` | exclude 配下の独立単一ワークスペースから実行すると単一ワークスペース構成として自身の docs/ へ独立生成する | — | 13 §7.1、§1.2 |
| `DOC-MULTI-NESTED-004` | メンバー配下ディレクトリを exclude に書いた合法構成でメンバー配下除外内の独立単一ワークスペースが単一構成として動く | — | 13 §7.1、§1.2 |
| `DOC-MULTI-NESTED-005` | exclude 配下の経路上に .spec/bitz.yaml が 1 つもないディレクトリから実行すると外側の複合ワークスペースルートへ生成する | — | 13 §7.1、§7.2 |
| `DOC-MULTI-NESTED-006` | 外側の exclude に不正な入れ子があり除外を信用できる条件を満たさない場合は除外範囲内からの実行でも外側複合ワークスペースとして Core 失敗になる | `EXT-CORE-CHECK-FAILED` | 13 §7.1、§7.2 の2 |
| `DOC-MULTI-STALE-001` | 複合ワークスペースのメンバー配下から doc build --check を実行し追加・更新・削除の差分がある場合は非変更で各ファイルに DOC-BUILD-STALE と終了コード 1 を返す | `DOC-BUILD-STALE` | 13 §7.2 の8、§1.2 の9、§6、§7.6 |
| `DOC-MULTI-STALE-002` | 複合ワークスペースで doc build --check 実行時に未管理ファイル衝突があれば手順 7 の DOC-BUILD-CONFLICT で停止し DOC-BUILD-STALE にならない | `DOC-BUILD-STALE`、`DOC-BUILD-CONFLICT` | 13 §7.2 の7・8、§3、§6 |
| `DOC-MULTI-UNCLASSIFIED-001` | ルートとメンバーの両方に未分類の現行有効文書がある場合はそれぞれの multiRoot 相対パスに DOC-CONFIG-UNCLASSIFIED（info）を返しつつ生成して通過する | `DOC-CONFIG-UNCLASSIFIED` | 13 §7.2 の4、§2.1、§6 |
| `DOC-MULTI-UNCLASSIFIED-002` | メンバーによる横断 supersedes で置換済みとなったルート文書は章外でも DOC-CONFIG-UNCLASSIFIED にならず archive/ へ振り分けられる | `DOC-CONFIG-UNCLASSIFIED` | 13 §7.2 の4、§7.4、§4.1 |
| `DOC-MULTI-XREF-001` | 横断 refines・requires・related・covers・implements・横断 supersedes と同名ローカル ID を持つ複合ワークスペースで置換済みルート文書のみ archive/ へ振り分ける | — | 13 §7.4、§4.1、§7.3 |
| `DOC-ORPHAN-001` | 関係もリンクも出入りしない値を使える note は DOC-ORPHAN で、画像、自分の添付、自分自身、スキームのリンク、切れたリンク、値を使えない note からの follows は数えない | `DOC-ORPHAN`、`LINK-BROKEN`、`NOTE-SCHEMA` | 02 §9.2、§9.1 |
| `DOC-ORPHAN-002` | DOC-ORPHAN は info なので、それだけなら状態は passed、終了コードは0になる | `DOC-ORPHAN` | 02 §9.2、01 §6.1、§6.2 |
| `DOC-ORPHAN-003` | 参照先のない関係、ADR の蒸留先、ADR の本文のリンク、note どうしのリンク、値を使えない note からのリンク、related、analyzes は出入りとして数える | `DOC-ORPHAN`、`EXT-RELATED-MISSING`、`NOTE-SCHEMA` | 02 §9.2 の表 |
| `DOC-ORPHAN-004` | x-derived-from が noteIdArray に合わない ADR は蒸留先でないので、その ADR からの入りは数えず DOC-ORPHAN になる | `DOC-ORPHAN`、`ADR-DERIVED-FROM-INVALID` | 02 §9.2（自分の蒸留先である ADR）、§1、§10.1 |
| `DOC-ORPHAN-005` | 値を使える MS と PLAN（H1 の不一致を含む）の related と、読めた MS と PLAN の本文のリンクは note への入りとして数え、値を使えない MS の related は数えない | `DOC-ORPHAN`、`MS-SCHEMA` | 02 §9.2（第3段で MS と PLAN を加えた）、06 §2（値を使える MS） |
| `DOC-WORKSPACE-MISSING-001` | ワークスペースが見つからない場合は doc build が EXT-WORKSPACE-MISSING（error、終了コード 3）で停止する | `EXT-WORKSPACE-MISSING` | 13 §1.2 の1、01 §2、§6 |
| `EXT-BASE-UNAVAILABLE-001` | 解決できない --base は EXT-BASE-UNAVAILABLE と EXT-CORE-CHECK-FAILED を返し、基準版を使う規則（遷移、ADR の承認の前の確認）を行わない | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED`、`NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（--base を解決できない場合）、§4.2 の2、03 §6 |
| `EXT-BASE-UNAVAILABLE-002` | Git のリポジトリの外で --base を指定すると、EXT-BASE-UNAVAILABLE と EXT-CORE-CHECK-FAILED になる | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 01 §9、03 §6 |
| `EXT-BASE-UNAVAILABLE-003` | コミットのないリポジトリで --base HEAD を指定すると、EXT-BASE-UNAVAILABLE と EXT-CORE-CHECK-FAILED になる | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 01 §9、03 §6 |
| `EXT-BASE-UNAVAILABLE-004` | --base HEAD~1 を指定すると、HEAD ではなくそのコミットを基準版として遷移を検査する | `EXT-BASE-UNAVAILABLE`、`NOTE-TRANSITION` | 01 §9（--base の基準版）、02 §8.1 |
| `EXT-BASE-UNAVAILABLE-005` | Git の外で --base を指定しなければ、基準版を空とし、診断を出さない（archived の note は作成、accepted の ADR は承認する ADR） | `EXT-BASE-UNAVAILABLE`、`NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（--base を指定しない場合）、02 §8.1、§10.2 |
| `EXT-BASE-UNAVAILABLE-006` | コミットのないリポジトリで --base を指定しなければ、基準版を空とし、診断を出さない | `EXT-BASE-UNAVAILABLE`、`NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（--base を指定しない場合）、02 §8.1、§10.2 |
| `EXT-CONFIRM-INVALID-001` | --commit が HEAD の前のコミットなら、確認がそろっていても EXT-CONFIRM-INVALID の failed になり、どの項目の result も null にして書かない | `EXT-CONFIRM-INVALID` | 10 §6 の1 |
| `EXT-CONFIRM-INVALID-002` | 確認の項目が0件でも、--commit が HEAD と違えば（実在しない64桁の ID）EXT-CONFIRM-INVALID になる | `EXT-CONFIRM-INVALID` | 10 §1（64桁も字句に合う）、§6 の1 |
| `EXT-CONFIRM-INVALID-003` | --confirm の番号の項目がなければ、ほかの番号の確認がそろっていても EXT-CONFIRM-INVALID になり、どの項目の result も null にする | `EXT-CONFIRM-INVALID` | 10 §6 の2 |
| `EXT-CONFIRM-INVALID-004` | 確認の項目が0件のときに --confirm を渡せば EXT-CONFIRM-INVALID になる | `EXT-CONFIRM-INVALID` | 10 §6 の2 |
| `EXT-CONFIRM-INVALID-005` | --commit の不一致と、ない番号の両方に当たっても、EXT-CONFIRM-INVALID は1件になる | `EXT-CONFIRM-INVALID` | 10 §6（1件返す） |
| `EXT-CONFIRM-INVALID-006` | EXT-CONFIRM-INVALID は lint の診断ではないので、lint: clean は passed のままで ready は真になる | `EXT-CONFIRM-INVALID` | 10 §4、03 §5.1 |
| `EXT-CONFIRM-MISSING-001` | 3件の項目のうち2件に --confirm がなければ、EXT-CONFIRM-MISSING は1件だけで failed になり、受け付けた文を残し、足りない項目の result を null にする | `EXT-CONFIRM-MISSING` | 10 §6 の3 |
| `EXT-CONFIRM-MISSING-002` | done でない TASK があって ready が偽でも、--confirm のない番号があれば EXT-CONFIRM-MISSING になる | `EXT-CONFIRM-MISSING` | 10 §6 の3（ready が偽でも返す） |
| `EXT-CONFIRM-MISSING-003` | EXT-CONFIRM-MISSING は lint の診断ではないので、lint: clean は passed のままで ready は真になる | `EXT-CONFIRM-MISSING` | 10 §4、03 §5.1 |
| `EXT-CONFIRM-MISSING-004` | --commit が HEAD と違えば、足りない番号があっても EXT-CONFIRM-INVALID だけを返し、EXT-CONFIRM-MISSING は出さない | `EXT-CONFIRM-INVALID`、`EXT-CONFIRM-MISSING` | 10 §6（1か2に当たれば3は見ない） |
| `EXT-CONFIRM-MISSING-005` | --confirm の番号の項目がなければ、足りない番号があっても EXT-CONFIRM-INVALID だけを返し、EXT-CONFIRM-MISSING は出さない | `EXT-CONFIRM-INVALID`、`EXT-CONFIRM-MISSING` | 10 §6（1か2に当たれば3は見ない） |
| `EXT-CONFIRM-MISSING-006` | Core の check が通過しないときに確認が足りなければ、EXT-CORE-CHECK-FAILED と EXT-CONFIRM-MISSING の両方を、パスの順に返す | `EXT-CORE-CHECK-FAILED`、`EXT-CONFIRM-MISSING` | 10 §4、§6 の3（ready が偽でも返す）、01 §6.1 |
| `EXT-CONFIRM-MISSING-007` | manual だけを確認して検査の変更の確認が足りなければ EXT-CONFIRM-MISSING になり、書かないときも changeCommands を返す | `EXT-CONFIRM-MISSING` | 10 §6 の3、§7（changeCommands） |
| `EXT-CORE-CHECK-FAILED-001` | Core の check が failed なら EXT-CORE-CHECK-FAILED を返し、Core の文書を読む規則（と一部の規則の Core の部分）は行わず、ほかの規則は行う | `EXT-CORE-CHECK-FAILED`、`DOC-ORPHAN`、`NOTE-REF-MISSING`、`EXT-RELATED-MISSING`、`NOTE-CONCLUDED`、`NOTE-ARCHIVED`、`NOTE-ARCHIVE-READY`、`ADR-ACCEPT-TAGS`、`ADR-DERIVED-FROM-INVALID`、`TASK-SIZE`、`LINK-BROKEN` | 01 §4.2 の2、§7 の表の「Core の文書を読む」、02 §8 の表、§8.2、§8.3、§10 |
| `EXT-CORE-CHECK-FAILED-002` | Core の check が passed_with_warnings（未知のフィールドの警告）なら通過状態とし、Core の文書を読む規則を行う | `EXT-CORE-CHECK-FAILED`、`NOTE-REF-MISSING`、`DOC-ORPHAN` | 01 §4.2 の2（passed か passed_with_warnings）、02 §8.3、§9.2 |
| `EXT-CORE-CHECK-FAILED-003` | Core の check が failed でも、MS と PLAN の SPIKE-REF、PLAN の phase の参照、note の related の判定は行い、Core の文書を使う判定（ADR の SPIKE-REF、TASK の拡張のフィールド、TASK と Core の文書の参照）は行わない | `EXT-CORE-CHECK-FAILED`、`SPIKE-REF`、`PLAN-EXIT-REF`、`EXT-RELATED-MISSING`、`TASK-EXT-INVALID`、`TASK-RISK-REQUIRED`、`DOC-ORPHAN` | 01 §4.2 の2、05 §2（一部）、06 §5、07 §7 |
| `EXT-CORE-INDEX-FAILED-001` | Core の索引が通過状態でなければ EXT-CORE-INDEX-FAILED を返し、Core の文書がないものとして求めた欠けた結果で failed、終了コード1になる | `EXT-CORE-INDEX-FAILED` | 11 §1 の4、§2.1 の2 |
| `EXT-CORE-INDEX-FAILED-002` | Core の索引が通過状態でないときの Core の文書の ID の links は、EXT-CORE-INDEX-FAILED とパスが null の EXT-DOCUMENT-UNAVAILABLE で error になる | `EXT-CORE-INDEX-FAILED`、`EXT-DOCUMENT-UNAVAILABLE` | 11 §1 の3と4、§2.1 の2 |
| `EXT-CORE-INDEX-FAILED-003` | Core の索引が通過状態でなければ、graph も Core の文書のない図を返して failed になり、Core の文書の ID の節点は（文書がない）になる | `EXT-CORE-INDEX-FAILED` | 11 §1 の4、§2.1 の2、§5 |
| `EXT-CORE-UNAVAILABLE-001` | Core を起動できなければ、設定と note の誤りがあっても EXT-CORE-UNAVAILABLE の1件だけで error になる | `EXT-CORE-UNAVAILABLE` | 01 §4.1、§4.2 の1と最後の段落 |
| `EXT-CORE-UNAVAILABLE-002` | Core を起動できなければ、解決できない --base を指定しても基準版を読まず、EXT-CORE-UNAVAILABLE の1件だけになる | `EXT-CORE-UNAVAILABLE` | 01 §4.2 の最後の段落（基準版を読まない） |
| `EXT-CORE-UNAVAILABLE-003` | plan status で Core を起動できなければ、PLAN がなく lint の誤りがあっても EXT-CORE-UNAVAILABLE の1件だけの error になる | `EXT-CORE-UNAVAILABLE` | 08 §1 の1、01 §4.2 |
| `EXT-CORE-UNAVAILABLE-004` | plan next で Core を起動できなければ、EXT-CORE-UNAVAILABLE の error になる | `EXT-CORE-UNAVAILABLE` | 08 §1 の1、§8.2 |
| `EXT-CORE-UNAVAILABLE-005` | record verify で Core を起動できなければ、Git のリポジトリがなく TASK がなくても EXT-CORE-UNAVAILABLE の1件だけの error になる | `EXT-CORE-UNAVAILABLE`、`EXT-GIT-UNAVAILABLE` | 09 §3.1 の1、01 §4.2 の1 |
| `EXT-CORE-UNAVAILABLE-006` | plan pass で Core を起動できなければ、Git のリポジトリがなく PLAN がなくても EXT-CORE-UNAVAILABLE の1件だけの error になる | `EXT-CORE-UNAVAILABLE` | 10 §2 の1と2の順、01 §4.2 の1 |
| `EXT-CORE-UNAVAILABLE-007` | links は Core の doctor を行い、Core を起動できなければ EXT-CORE-UNAVAILABLE だけで error になる | `EXT-CORE-UNAVAILABLE` | 11 §1 の1、01 §4.2 の1 |
| `EXT-CORE-UNAVAILABLE-008` | graph も Core を起動できなければ EXT-CORE-UNAVAILABLE だけで error になる | `EXT-CORE-UNAVAILABLE` | 11 §1 の1、01 §4.2 の1 |
| `EXT-DOC-TOO-LARGE-001` | 1 MiB を超える note は EXT-DOC-TOO-LARGE で、ほかの規則を行わないが、ファイル名で存在を数え、添付の UNUSED を行わない | `EXT-DOC-TOO-LARGE`、`NOTE-REF-MISSING`、`NOTE-ATTACH-UNUSED`、`NOTE-ATTACH-ORPHAN` | 01 §5（1 MiB）、02 §3 の1と最初の段落、§7、§8.3 |
| `EXT-DOC-TOO-LARGE-002` | ちょうど 1 MiB の note は大きさの上限に当たらず、次の段（フロントマターがない）で EXT-YAML-INVALID になる | `EXT-DOC-TOO-LARGE`、`EXT-YAML-INVALID` | 02 §3 の1と3（超えた場合だけ） |
| `EXT-DOC-TOO-LARGE-003` | フロントマターが 32 KiB を超える note（各行の LF を含めて 32,770 バイト）は EXT-DOC-TOO-LARGE になる | `EXT-DOC-TOO-LARGE` | 02 §3 の4（境目から離れた値。境目は EXT-DOC-TOO-LARGE-007） |
| `EXT-DOC-TOO-LARGE-004` | フロントマターが 32 KiB を超えない note（各行の LF を含めて 32,766 バイト）は上限に当たらない（NOTE-SIZE は設定で外す） | `EXT-DOC-TOO-LARGE`、`NOTE-SIZE` | 02 §3 の4（境目から離れた値。境目は EXT-DOC-TOO-LARGE-008）、01 §8 |
| `EXT-DOC-TOO-LARGE-005` | 64 KiB を超える設定は EXT-DOC-TOO-LARGE で、すべての値に既定を使う | `EXT-DOC-TOO-LARGE`、`NOTE-SIZE` | 01 §8（64 KiB、既定の値を使う） |
| `EXT-DOC-TOO-LARGE-006` | ちょうど 64 KiB の設定は大きさの上限に当たらず、トップレベルがマッピングでないので EXT-YAML-INVALID になる | `EXT-DOC-TOO-LARGE`、`EXT-YAML-INVALID` | 01 §8（超えた場合だけ）、§5（トップレベル） |
| `EXT-DOC-TOO-LARGE-007` | フロントマター（区切りの2行の間の各行を末尾の LF を含めて数える）がちょうど 32,769 バイトの note は EXT-DOC-TOO-LARGE になる | `EXT-DOC-TOO-LARGE` | 02 §3 の4（数え方） |
| `EXT-DOC-TOO-LARGE-008` | フロントマターがちょうど 32,768 バイトの note は上限に当たらない（NOTE-SIZE は設定で外す） | `EXT-DOC-TOO-LARGE`、`NOTE-SIZE` | 02 §3 の4（超えた場合だけ、数え方）、01 §8 |
| `EXT-DOCUMENT-UNAVAILABLE-001` | links の対象の ID の文書が2つあれば、それぞれのパスの EXT-DOCUMENT-UNAVAILABLE で error になる | `EXT-DOCUMENT-UNAVAILABLE` | 11 §1 の3 |
| `EXT-DOCUMENT-UNAVAILABLE-002` | JOURNAL だけがあり TASK の文書がない ID の links は、パスが null の EXT-DOCUMENT-UNAVAILABLE で error になる | `EXT-DOCUMENT-UNAVAILABLE` | 11 §1 の3、§2.2（TASK の JOURNAL は数えない） |
| `EXT-DOCUMENT-UNAVAILABLE-003` | 文書のない ID の graph は、パスが null の EXT-DOCUMENT-UNAVAILABLE で error になり、root、nodes、edges、mermaid は空で、depth は指定の値になる | `EXT-DOCUMENT-UNAVAILABLE` | 11 §1 の3、§5（error の形） |
| `EXT-DOCUMENT-UNAVAILABLE-004` | graph の text の形は、error なら標準出力へ何も書かず、診断を標準エラー出力へ書き、終了コード3になる | `EXT-DOCUMENT-UNAVAILABLE` | 11 §5（text の形の error） |
| `EXT-GIT-UNAVAILABLE-001` | report --stale を Git のリポジトリの外で実行すると EXT-GIT-UNAVAILABLE の error で、noteDays は既定の60になる | `EXT-GIT-UNAVAILABLE` | 02 §11 の2と3、結果のフィールドの表 |
| `EXT-GIT-UNAVAILABLE-002` | コミットのないリポジトリの report --stale は EXT-GIT-UNAVAILABLE で、--note-days の値と設定の診断を返す | `EXT-GIT-UNAVAILABLE`、`EXT-SCHEMA` | 02 §11 の2と3、結果のフィールドの表、01 §8 |
| `EXT-GIT-UNAVAILABLE-003` | Git のリポジトリの外の report --stale --task-days 7 は EXT-GIT-UNAVAILABLE の error で、taskDays は7になる | `EXT-GIT-UNAVAILABLE` | 02 §11 の2と3、結果のフィールドの表 |
| `EXT-GIT-UNAVAILABLE-004` | Git のリポジトリの外の report --overdue は EXT-GIT-UNAVAILABLE の error で、reference は null、items は空になる | `EXT-GIT-UNAVAILABLE` | 06 §7 の2、結果のフィールドの表 |
| `EXT-GIT-UNAVAILABLE-005` | Git のリポジトリの外の record verify は、TASK がなくても EXT-GIT-UNAVAILABLE の1件だけの error になる | `EXT-GIT-UNAVAILABLE`、`EXT-TARGET-UNAVAILABLE` | 09 §3.1 の2と3 |
| `EXT-GIT-UNAVAILABLE-006` | コミットのないリポジトリの record verify は、HEAD を解決できないので EXT-GIT-UNAVAILABLE になる | `EXT-GIT-UNAVAILABLE`、`EXT-TREE-DIRTY` | 09 §3.1 の2 |
| `EXT-GIT-UNAVAILABLE-007` | Git のリポジトリの外の plan pass は EXT-GIT-UNAVAILABLE の1件だけの error になる（PLAN がないことは見ない） | `EXT-GIT-UNAVAILABLE` | 10 §2 の2 |
| `EXT-GIT-UNAVAILABLE-008` | コミットのないリポジトリの plan pass は、HEAD を解決できないので、作業ツリーの変更より先に EXT-GIT-UNAVAILABLE になる | `EXT-GIT-UNAVAILABLE` | 10 §2 の2 |
| `EXT-GIT-UNAVAILABLE-009` | Git のリポジトリの外の record verify --plan は、PLAN がなくても EXT-GIT-UNAVAILABLE の1件だけの error になる | `EXT-GIT-UNAVAILABLE` | 09 §3.1 の2、10 §9（手順3を代える） |
| `EXT-ID-DUPLICATE-001` | 同じ ID の note ファイルはすべて EXT-ID-DUPLICATE で、ほかの規則はそれぞれのファイルに行う（読めないファイルも数える） | `EXT-ID-DUPLICATE`、`NOTE-SECTIONS`、`EXT-YAML-INVALID` | 02 §2、01 §6.1（並び） |
| `EXT-ID-DUPLICATE-002` | NOTE-001 と NOTE-0001 は数字の並び全体が異なる別の ID で、重複にならない | `EXT-ID-DUPLICATE` | 02 §2（ID は数字の並び全体）、§1 |
| `EXT-ID-DUPLICATE-003` | 同じ種類の中で同じ ID の MS ファイルと PLAN ファイルは、それぞれのすべてに EXT-ID-DUPLICATE を返す | `EXT-ID-DUPLICATE` | 07 §1、01 §7 |
| `EXT-ID-DUPLICATE-004` | 種類の違う NOTE-001、MS-001、PLAN-001 は重複にならない | `EXT-ID-DUPLICATE` | 07 §1（同じ種類の中で） |
| `EXT-MULTI-UNSUPPORTED-001` | ワークスペースの設定に multiWorkspace があれば、設定や note の誤りがあっても EXT-MULTI-UNSUPPORTED の1件だけで error になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、§4.2 の最後 |
| `EXT-MULTI-UNSUPPORTED-002` | リポジトリのルートの設定だけが multiWorkspace を持てば、パスが null の EXT-MULTI-UNSUPPORTED になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、§7 の表のパスの列 |
| `EXT-MULTI-UNSUPPORTED-003` | ワークスペースとリポジトリのルートの設定の両方が multiWorkspace を持てば、ワークスペースの設定のパスで1件返す | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4 |
| `EXT-MULTI-UNSUPPORTED-004` | .spec/bitz.yaml の先頭の BOM を除いて読むので、BOM の直後の multiWorkspace のキーを見つける | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4（BOM を1つ除いて読む） |
| `EXT-MULTI-UNSUPPORTED-005` | report --stale でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の error で、noteDays は null になる | `EXT-MULTI-UNSUPPORTED` | 02 §11 の1、01 §2 の4 |
| `EXT-MULTI-UNSUPPORTED-006` | plan status でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の1件だけの error になる | `EXT-MULTI-UNSUPPORTED` | 08 §1 の1、01 §2 の4 |
| `EXT-MULTI-UNSUPPORTED-007` | record verify でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の1件だけの error になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、09 §3.1 の1 |
| `EXT-MULTI-UNSUPPORTED-008` | journal add でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の error になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、09 §4.1 の1 |
| `EXT-MULTI-UNSUPPORTED-009` | plan new でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の error になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、09 §5.1 の1 |
| `EXT-MULTI-UNSUPPORTED-010` | plan pass でも複合ワークスペースは EXT-MULTI-UNSUPPORTED の error になる | `EXT-MULTI-UNSUPPORTED` | 01 §2 の4、10 §2 の1 |
| `EXT-MULTI-UNSUPPORTED-011` | links でも複合ワークスペースは引き続き EXT-MULTI-UNSUPPORTED（error、終了コード 3）になる | `EXT-MULTI-UNSUPPORTED` | 01 §2、11 §1、13 §7.6 |
| `EXT-MULTI-UNSUPPORTED-012` | graph でも複合ワークスペースは引き続き EXT-MULTI-UNSUPPORTED（error、終了コード 3）になる | `EXT-MULTI-UNSUPPORTED` | 01 §2、11 §1、13 §7.6 |
| `EXT-PASS-REFUSED-001` | PLAN が draft なら EXT-PASS-REFUSED の error になる（一度も active になっていない） | `EXT-PASS-REFUSED` | 10 §2 の5 |
| `EXT-PASS-REFUSED-002` | PLAN が done なら、通過の記録のない段階でも EXT-PASS-REFUSED になる（PLAN-DONE の診断も合わせて返す） | `EXT-PASS-REFUSED`、`PLAN-DONE` | 10 §2 の5、§2（lint の診断を合わせる） |
| `EXT-PASS-REFUSED-003` | PLAN が cancelled なら、--by を渡しても EXT-PASS-REFUSED になり、書かない | `EXT-PASS-REFUSED` | 10 §2 の5 |
| `EXT-PASS-REFUSED-004` | 段階の ID が PLAN になければ EXT-PASS-REFUSED になる | `EXT-PASS-REFUSED` | 10 §2 の5 |
| `EXT-PASS-REFUSED-005` | 前の段階に通過の記録がなければ、後の段階は今の段階でないので EXT-PASS-REFUSED になる | `EXT-PASS-REFUSED` | 10 §2 の5（今の段階でない） |
| `EXT-PASS-REFUSED-006` | 既に通過を記録した段階は、次の段階が今の段階なので EXT-PASS-REFUSED になる | `EXT-PASS-REFUSED` | 10 §2 の5（既に通過を記録した） |
| `EXT-PASS-REFUSED-007` | すべての段階を通過した active の PLAN では、最後の段階も EXT-PASS-REFUSED になる | `EXT-PASS-REFUSED` | 10 §2 の5、08 §4（今の段階がない） |
| `EXT-PASS-REFUSED-008` | EXT-PASS-REFUSED で止まったときは、Core の check の失敗と、lint の診断（ほかの PLAN の error）を、パスの順に合わせて返す | `EXT-PASS-REFUSED`、`EXT-CORE-CHECK-FAILED` | 10 §2 の4と5、01 §6.1 |
| `EXT-PLAN-UNAVAILABLE-001` | ID の PLAN ファイルがなければ、パスが null の EXT-PLAN-UNAVAILABLE を lint の診断と合わせて返し、error、終了コード3になる | `EXT-PLAN-UNAVAILABLE` | 08 §1 の3、§8.1（error のとき）、01 §6.1 |
| `EXT-PLAN-UNAVAILABLE-002` | PLAN が値を使えなければ（未知のキー）、そのファイルの EXT-PLAN-UNAVAILABLE を PLAN-SCHEMA と合わせて返す | `EXT-PLAN-UNAVAILABLE` | 08 §1 の3、§8.1（error のとき）、01 §6.1 |
| `EXT-PLAN-UNAVAILABLE-003` | 同じ ID の PLAN ファイルが2つあれば、片方だけが値を使えても、それぞれのファイルに EXT-PLAN-UNAVAILABLE を返す | `EXT-PLAN-UNAVAILABLE` | 08 §1 の3、§8.1（error のとき）、01 §6.1 |
| `EXT-PLAN-UNAVAILABLE-004` | PLAN ファイルを読めなければ、そのファイルの EXT-PLAN-UNAVAILABLE を EXT-YAML-INVALID と合わせて返す | `EXT-PLAN-UNAVAILABLE` | 08 §1 の3、§8.1（error のとき）、01 §6.1 |
| `EXT-PLAN-UNAVAILABLE-005` | plan next でも、ID の PLAN ファイルがなければ EXT-PLAN-UNAVAILABLE の error になる | `EXT-PLAN-UNAVAILABLE` | 08 §1 の3、§8.2 |
| `EXT-PLAN-UNAVAILABLE-006` | H1 の不一致と PLAN-PASS-BY だけの PLAN は値を使えるので、EXT-PLAN-UNAVAILABLE にならず評価する | `EXT-PLAN-UNAVAILABLE`、`PLAN-SCHEMA`、`PLAN-PASS-BY` | 08 §1 の3、07 §2（値を使える PLAN） |
| `EXT-PLAN-UNAVAILABLE-007` | plan pass の PLAN ファイルがなければ、パスが null の EXT-PLAN-UNAVAILABLE を lint の診断と合わせて返す | `EXT-PLAN-UNAVAILABLE` | 10 §2 の4、08 §1 の3 |
| `EXT-PLAN-UNAVAILABLE-008` | plan pass の PLAN が値を使えなければ、段階の ID によらず、そのファイルの EXT-PLAN-UNAVAILABLE を PLAN-SCHEMA と合わせて返す | `EXT-PLAN-UNAVAILABLE`、`PLAN-SCHEMA` | 10 §2 の4と5の順 |
| `EXT-PLAN-UNAVAILABLE-009` | record verify --plan の PLAN ファイルがなければ、パスが null の EXT-PLAN-UNAVAILABLE だけを返し（lint の診断を含めない）、作業ツリーの変更より先に止まる | `EXT-PLAN-UNAVAILABLE` | 10 §9 の1 |
| `EXT-PLAN-UNAVAILABLE-010` | record verify --plan の ID の PLAN ファイルが2つあれば、それぞれのファイルの EXT-PLAN-UNAVAILABLE だけを返す（EXT-ID-DUPLICATE は含めない） | `EXT-PLAN-UNAVAILABLE` | 10 §9 の1、08 §1 の3 |
| `EXT-RECORD-LOCAL-PATH-001` | 試験がワークスペースのルートの絶対パスを標準出力へ書けば、記録を書き、その記録の EXT-RECORD-LOCAL-PATH（warning）を返して、結果は passed_with_warnings、終了コードは0になる | `EXT-RECORD-LOCAL-PATH` | 09 §3.5.1 の1（ワークスペースのルート）、§3.5（結果の status）、§1.4、03 §4.1 |
| `EXT-RECORD-LOCAL-PATH-002` | 試験が環境変数 HOME の絶対パスを標準エラー出力へ書けば、記録を書き、その記録の EXT-RECORD-LOCAL-PATH（warning）を返して、結果は passed_with_warnings になる | `EXT-RECORD-LOCAL-PATH` | 09 §3.5.1 の2（HOME）、03 §3 の4（HOME は一時ディレクトリの中） |
| `EXT-RECORD-LOCAL-PATH-003` | 試験が失敗し、ワークスペースのルートの絶対パスを書けば、失敗の記録を書き、結果は failed、終了コードは1で、EXT-RECORD-LOCAL-PATH（warning）も返す | `EXT-RECORD-LOCAL-PATH` | 09 §3.5.1、§3.5（failed が先）、write-result.schema.json の recordVerify |
| `EXT-RECORD-LOCAL-PATH-004` | EXT-RECORD-LOCAL-PATH は手元のパスが入った記録ごとに1件で、1つの記録に何回、何種類入っても1件とし、ルートの後に文字が続くパスも部分文字列として当たる。入らない記録には返さない | `EXT-RECORD-LOCAL-PATH` | 09 §3.5.1（記録ごとに1件、部分文字列）、01 §6.1（並び） |
| `EXT-RECORD-LOCAL-PATH-005` | リポジトリの下位のワークスペースで、試験がリポジトリのルート（ワークスペースのルートの親）の絶対パスと、ルートの最後の1文字を除いた文字列を書いても、ワークスペースのルートも HOME も含まないので EXT-RECORD-LOCAL-PATH にならず、passed になる | `EXT-RECORD-LOCAL-PATH` | 09 §3.5.1 の1（ルートの絶対パスを部分文字列として含む場合だけ） |
| `EXT-RECORD-LOCAL-PATH-006` | 試験がワークスペースのルートの絶対パスを書いても、新しいファイルを作って結果を使えなければ、記録を書かないので、EXT-VERIFY-UNUSABLE だけを返し、EXT-RECORD-LOCAL-PATH にならない | `EXT-RECORD-LOCAL-PATH`、`EXT-VERIFY-UNUSABLE` | 09 §3.1 の7（書いた記録を調べる）、§3.4 の7、§1.4（error の手順の診断だけ） |
| `EXT-RECORD-LOCAL-PATH-007` | record verify --plan で選んだ TASK の記録に、ワークスペースのルートの絶対パスが入れば、その記録の EXT-RECORD-LOCAL-PATH を返し、入らない記録には返さず、結果は passed_with_warnings になる | `EXT-RECORD-LOCAL-PATH` | 09 §3.5.1、10 §9 |
| `EXT-RELATED-MISSING-001` | related の参照先の note か Core の文書がなければ、note ごとに1件の EXT-RELATED-MISSING（warning）になる | `EXT-RELATED-MISSING` | 02 §8.3、01 §6.1（まとめ）、§6.2 |
| `EXT-RELATED-MISSING-002` | related の参照先が、読めない note ファイル、ADR、TASK、REQ、TECH として存在すれば、EXT-RELATED-MISSING にならない | `EXT-RELATED-MISSING`、`EXT-YAML-INVALID` | 02 §2（ファイル名で存在を数える）、§3、§8.3、01 §4.3 |
| `EXT-RELATED-MISSING-003` | MS と PLAN の related の参照先（note、MS、PLAN、Core の文書）がなければ、文書ごとに1件の EXT-RELATED-MISSING（warning）になる | `EXT-RELATED-MISSING` | 06 §5、07 §7 |
| `EXT-RELATED-MISSING-004` | MS と PLAN の related の参照先が、note、MS、読めない PLAN ファイル、Core の文書として存在すれば EXT-RELATED-MISSING にならない | `EXT-RELATED-MISSING`、`EXT-YAML-INVALID` | 06 §5、07 §2、§7 |
| `EXT-SCHEMA-001` | 未知のキーがある設定は EXT-SCHEMA で、すべての値に既定を使う（lines: 5 を使わない） | `EXT-SCHEMA`、`NOTE-SIZE` | 01 §8、config.schema.json |
| `EXT-SCHEMA-002` | schemaVersion が 1.1 の設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-003` | 値が 0 の設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-004` | 値が10桁の設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-005` | schemaVersion のない設定は EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-006` | sizeGuidelines の中の未知のキーは EXT-SCHEMA になる | `EXT-SCHEMA` | 01 §8、config.schema.json |
| `EXT-SCHEMA-007` | 引用符のない 1.0 と 999999999 は文字列として読むのでスキーマに合い、lines: 30 を使い、chars は値ごとの既定を使う | `EXT-SCHEMA`、`NOTE-SIZE` | 01 §5（スカラーは文字列）、§8（値ごとの既定）、config.schema.json |
| `EXT-SCHEMA-008` | riskFloors の aspect が語彙にない設定は EXT-SCHEMA で、既定の空の最低帯を使う（TASK-RISK-REQUIRED にならない） | `EXT-SCHEMA`、`TASK-RISK-REQUIRED` | 01 §8（riskFloors の形の誤り、既定の値を使う）、config.schema.json の riskFloors |
| `EXT-SCHEMA-009` | riskFloors の paths の .. は EXT-SCHEMA で、既定の空の最低帯を使う | `EXT-SCHEMA`、`TASK-RISK-REQUIRED` | 01 §8（riskFloors の形の誤り、既定の値を使う）、config.schema.json の riskFloors |
| `EXT-SCHEMA-010` | riskFloors の paths の glob の文字と空の paths は EXT-SCHEMA になる | `EXT-SCHEMA`、`TASK-RISK-REQUIRED` | 01 §8（riskFloors の形の誤り、既定の値を使う）、config.schema.json の riskFloors |
| `EXT-SCHEMA-011` | protectedChecks.paths が絶対パスの設定は EXT-SCHEMA で、既定の空の値を使う（pyproject.toml の変更は検査の変更にならない） | `EXT-SCHEMA`、`PLAN-CHECK-CHANGED` | 01 §8（protectedChecks の形の誤り）、08 §6.1 |
| `EXT-SCHEMA-012` | protectedChecks.paths が空の配列の設定は EXT-SCHEMA で、既定の空の値を使う（pyproject.toml の変更は検査の変更にならない） | `EXT-SCHEMA`、`PLAN-CHECK-CHANGED` | 01 §8（protectedChecks の形の誤り）、08 §6.1 |
| `EXT-TARGET-UNAVAILABLE-001` | record verify の TASK の文書が2つともなければ、パスが null の1件にまとまり、作業ツリーの変更より先に判定して、ほかの TASK も実行しない | `EXT-TARGET-UNAVAILABLE`、`EXT-TREE-DIRTY` | 09 §1.3、§3.1 の3と4、01 §6.1（まとめ） |
| `EXT-TARGET-UNAVAILABLE-002` | record verify の TASK の id を持つ文書が2つあれば、それぞれの文書に1件ずつ返し、ほかの TASK がないことも合わせて返す | `EXT-TARGET-UNAVAILABLE` | 09 §1.3、§3.1 の3（当たる TASK の全部）、01 §6.1 |
| `EXT-TARGET-UNAVAILABLE-003` | 名前だけが TASK-001 で id の違う文書、TASK でない置き場の文書は、対象の TASK に数えず、EXT-TARGET-UNAVAILABLE（パスは null）になる | `EXT-TARGET-UNAVAILABLE` | 09 §1.3、01 §4.3（種別はディレクトリ、ID は id） |
| `EXT-TARGET-UNAVAILABLE-004` | journal add の TASK の id を持つ文書が2つあれば、それぞれの文書に1件ずつ返し、完了の確認より先に判定する | `EXT-TARGET-UNAVAILABLE`、`EXT-WRITE-REFUSED` | 09 §1.3、§4.1 の2と3 |
| `EXT-TARGET-UNAVAILABLE-005` | シンボリックリンクの TASK の文書と、キーの重複でフロントマターを読めない文書は、ないものとして扱い、EXT-TARGET-UNAVAILABLE になる | `EXT-TARGET-UNAVAILABLE` | 09 §1.3、01 §4.3（シンボリックリンクをたどらない、読めない文書）、§5 |
| `EXT-TARGET-UNAVAILABLE-006` | --serves の MS ファイルが2つともなければ、パスが null の1件にまとまる（ある MS は診断に影響しない） | `EXT-TARGET-UNAVAILABLE` | 09 §5.1 の2、01 §6.1（まとめ） |
| `EXT-TARGET-UNAVAILABLE-007` | MS ファイルの名前でも、ディレクトリなら MS ファイルではないので、EXT-TARGET-UNAVAILABLE になる | `EXT-TARGET-UNAVAILABLE` | 09 §5.1 の2、07 §1（通常のファイル） |
| `EXT-TARGET-UNAVAILABLE-008` | シンボリックリンクの MS は MS ファイルではないので、EXT-TARGET-UNAVAILABLE になる | `EXT-TARGET-UNAVAILABLE` | 09 §5.1 の2、07 §1（シンボリックリンクでない） |
| `EXT-TARGET-UNAVAILABLE-009` | .spec/plans がファイルでも、MS がないことを先に判定し、EXT-TARGET-UNAVAILABLE だけを返す | `EXT-TARGET-UNAVAILABLE`、`EXT-WRITE-REFUSED` | 09 §5.1 の2〜4（手順の順） |
| `EXT-TARGET-UNAVAILABLE-010` | --plan の今の段階の verify の ids が指す TASK がなければ、作業ツリーの変更より先に、パスが null の EXT-TARGET-UNAVAILABLE になり、ほかの TASK も実行しない | `EXT-TARGET-UNAVAILABLE` | 10 §9 の3、09 §1.3 |
| `EXT-TARGET-UNAVAILABLE-011` | --plan で選んだ段階の TASK の id を持つ文書が、段階の外にもう1つあれば、取りやめた TASK でも、それぞれの文書の EXT-TARGET-UNAVAILABLE になる | `EXT-TARGET-UNAVAILABLE` | 10 §9 の3（3は4より先）、09 §1.3 |
| `EXT-TARGET-UNAVAILABLE-012` | --all-phases で、通過済みの2つの段階の verify の ids に、ない TASK がそれぞれあれば、今の段階に確かめる TASK があっても全体を EXT-TARGET-UNAVAILABLE（パスが null の1件）で止め、何も書かない | `EXT-TARGET-UNAVAILABLE` | 10 §9（--all-phases の ids）、09 §1.3、01 §6.1 |
| `EXT-TARGET-UNAVAILABLE-013` | --all-phases で、通過済みの段階の verify の ids の TASK の文書が2つあれば、それぞれの文書に1件ずつ EXT-TARGET-UNAVAILABLE になり、何も書かない | `EXT-TARGET-UNAVAILABLE` | 10 §9（--all-phases の ids）、09 §1.3 |
| `EXT-TREE-DIRTY-001` | 未追跡のファイルがあれば EXT-TREE-DIRTY（パスは null）で、Core の verify を実行しない | `EXT-TREE-DIRTY` | 09 §3.2、§3.1 の4 |
| `EXT-TREE-DIRTY-002` | 追跡しているファイルを変えて、ステージしていなければ EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 09 §3.2 |
| `EXT-TREE-DIRTY-003` | 変更をステージし、作業ツリーを HEAD の中身へ戻しても EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 09 §3.2 |
| `EXT-TREE-DIRTY-004` | 下位のワークスペースの外の、リポジトリの中の未追跡のファイルでも EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 09 §3.2（リポジトリの全体を見る） |
| `EXT-TREE-DIRTY-005` | 前の record verify の記録をコミットしていなければ EXT-TREE-DIRTY で、記録があることの EXT-WRITE-REFUSED より先に判定する | `EXT-TREE-DIRTY`、`EXT-WRITE-REFUSED` | 09 §3.2、§3.1 の4と5 |
| `EXT-TREE-DIRTY-006` | 追跡しているファイルを消して、ステージしていなければ EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 09 §3.2 |
| `EXT-TREE-DIRTY-007` | plan pass の下見でも、PLAN に未コミットの変更があれば EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 10 §2 の3 |
| `EXT-TREE-DIRTY-008` | plan pass は、未追跡のファイルがあれば、PLAN がないことと lint の診断より先に、EXT-TREE-DIRTY の1件だけを返す | `EXT-TREE-DIRTY` | 10 §2 の3と4の順 |
| `EXT-TREE-DIRTY-009` | plan pass は、下位のワークスペースの外の、リポジトリの中の変更でも EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 10 §2 の3、09 §3.2 |
| `EXT-TREE-DIRTY-010` | 無視の設定に当たるファイルは数えないので、plan pass は EXT-TREE-DIRTY にならない | `EXT-TREE-DIRTY` | 10 §2 の3、09 §3.2 |
| `EXT-TREE-DIRTY-011` | record verify --plan の対象の TASK があり、作業ツリーに変更があれば EXT-TREE-DIRTY になる | `EXT-TREE-DIRTY` | 10 §9、09 §3.2 |
| `EXT-VERIFY-UNUSABLE-001` | 試験の実行ファイルがなく、Core の結果が blocked なら、記録を書かずに、TASK の文書の EXT-VERIFY-UNUSABLE になる | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の3、Core の verify §5.1 |
| `EXT-VERIFY-UNUSABLE-002` | 途中の TASK の結果を使えなければ、先に通過した TASK の記録も書かず、残りの TASK を実行しないで、その TASK の1件だけを返す | `EXT-VERIFY-UNUSABLE` | 09 §3.1 の6と7、§3.4 |
| `EXT-VERIFY-UNUSABLE-003` | 試験が、無視の設定に当たらない新しいファイルを作れば、通過していても記録を書かず、残りの TASK を実行せず、作ったファイルは消さない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の7（元へ戻さない）、§3.1 の6 |
| `EXT-VERIFY-UNUSABLE-004` | 試験が追跡しているファイルを変えれば、通過していても記録を書かず、変えたファイルは元へ戻さない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の7（元へ戻さない） |
| `EXT-VERIFY-UNUSABLE-005` | 試験のファイルが無視の設定に当たり、HEAD の木にないと、作業ツリーがきれいで通過していても使えない | `EXT-VERIFY-UNUSABLE`、`EXT-TREE-DIRTY` | 09 §3.4 の6（commands[].tests のパス） |
| `EXT-VERIFY-UNUSABLE-006` | TASK の文書が無視の設定に当たり、HEAD の木にないと使えない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の6（TASK の文書） |
| `EXT-VERIFY-UNUSABLE-007` | 範囲の REQ の文書が無視の設定に当たり、HEAD の木にないと使えない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の6（範囲の文書。08 §2.2） |
| `EXT-VERIFY-UNUSABLE-008` | 時間切れで Core の結果が error なら、記録を書かない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の3、Core の verify §6 |
| `EXT-VERIFY-UNUSABLE-009` | 範囲の REQ が draft で、Core の結果が blocked なら、記録を書かない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の3 |
| `EXT-VERIFY-UNUSABLE-010` | TASK が cancelled で、Core の結果が blocked なら、記録を書かない（対象の TASK には数える） | `EXT-VERIFY-UNUSABLE`、`EXT-TARGET-UNAVAILABLE` | 09 §3.4 の3、§1.3、Core の verify §3 |
| `EXT-VERIFY-UNUSABLE-011` | 試験がコミットを作って HEAD が動けば、作業ツリーがきれいで通過していても使えない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の7（HEAD のコミット） |
| `EXT-VERIFY-UNUSABLE-012` | 範囲の REQ がなく、Core が試験を起動せずに failed を返した結果（commands に failed の項目がない）は、試験の合否を示さないので記録しない | `EXT-VERIFY-UNUSABLE` | 09 §3.4 の4、Core の verify §3 |
| `EXT-WORKSPACE-MISSING-001` | .spec/bitz.yaml がなければ EXT-WORKSPACE-MISSING の1件だけで error、終了コード3になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、§4.2 の最後、§6.1、§6.2 |
| `EXT-WORKSPACE-MISSING-002` | --workspace のパスがなければ、引数の誤りではなく EXT-WORKSPACE-MISSING になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、§3（--workspace のパスがないことは引数の誤りでない） |
| `EXT-WORKSPACE-MISSING-003` | report --stale でワークスペースがなければ、reference と noteDays が null の error、終了コード3になる | `EXT-WORKSPACE-MISSING` | 02 §11 の1、結果のフィールドの表 |
| `EXT-WORKSPACE-MISSING-004` | report --overdue でワークスペースがなければ EXT-WORKSPACE-MISSING の error、終了コード3になる | `EXT-WORKSPACE-MISSING` | 06 §7 の1 |
| `EXT-WORKSPACE-MISSING-005` | plan status でワークスペースがなければ、EXT-WORKSPACE-MISSING の1件だけの error になる | `EXT-WORKSPACE-MISSING` | 08 §1 の1、01 §2 |
| `EXT-WORKSPACE-MISSING-006` | record verify でワークスペースがなければ、Core を起動できなくても EXT-WORKSPACE-MISSING の1件だけの error になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、09 §3.1 の1 |
| `EXT-WORKSPACE-MISSING-007` | journal add で --workspace のパスがなければ EXT-WORKSPACE-MISSING の error になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、09 §4.1 の1 |
| `EXT-WORKSPACE-MISSING-008` | plan new でワークスペースがなければ EXT-WORKSPACE-MISSING の error で、.spec/ を作らない | `EXT-WORKSPACE-MISSING` | 01 §2 の3、09 §5.1 の1 |
| `EXT-WORKSPACE-MISSING-009` | plan pass でもワークスペースがなければ EXT-WORKSPACE-MISSING の error になる | `EXT-WORKSPACE-MISSING` | 01 §2 の3、10 §2 の1 |
| `EXT-WORKSPACE-MISSING-010` | links でワークスペースが見つからなければ、EXT-WORKSPACE-MISSING だけで error になる | `EXT-WORKSPACE-MISSING` | 11 §1 の1、01 §2 の3 |
| `EXT-WORKSPACE-MISSING-011` | graph の text の形でワークスペースが見つからなければ、標準出力へ何も書かず、終了コード3になる | `EXT-WORKSPACE-MISSING` | 11 §1 の1、§5（text の形の error） |
| `EXT-WRITE-REFUSED-001` | HEAD のコミットの記録が既にあれば（無視の設定に当たり、作業ツリーはきれい）、上書きせずに、そのファイルの EXT-WRITE-REFUSED になり、Core の verify を実行しない | `EXT-WRITE-REFUSED` | 09 §1.2 の2、§3.1 の5 |
| `EXT-WRITE-REFUSED-002` | 記録を作る場所に、先のないシンボリックリンクがあっても、書かずに EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §1.2 の2（シンボリックリンクを含む） |
| `EXT-WRITE-REFUSED-003` | 記録の置き場の途中の要素がディレクトリを指すシンボリックリンクなら、たどらずに、その要素の EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §1.2 の1 |
| `EXT-WRITE-REFUSED-004` | 複数の TASK の置き場の途中の要素がファイルなら、当たる TASK の全部について、当たった要素ごとに返し、書ける TASK の verify も実行しない | `EXT-WRITE-REFUSED` | 09 §1.2 の1、§3.1 の5 |
| `EXT-WRITE-REFUSED-005` | 共通の途中の要素 .spec/extensions がシンボリックリンクなら、2つの TASK の診断は1件にまとまる | `EXT-WRITE-REFUSED` | 09 §1.2 の1、01 §6.1（まとめ） |
| `EXT-WRITE-REFUSED-006` | .spec/journal がファイルなら、journal add は書かずに、.spec/journal の EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §1.2 の1 |
| `EXT-WRITE-REFUSED-007` | .spec/journal がディレクトリを指すシンボリックリンクなら、たどらずに .spec/journal の EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §1.2 の1 |
| `EXT-WRITE-REFUSED-008` | JOURNAL が通常のファイルを指すシンボリックリンクなら、追記せずに EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §1.2 の3 |
| `EXT-WRITE-REFUSED-009` | JOURNAL の場所がディレクトリなら EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §1.2 の3 |
| `EXT-WRITE-REFUSED-010` | HEAD で done の TASK に 訂正 でない記録を書こうとすれば、JOURNAL がなくても、そのパスの EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.3 |
| `EXT-WRITE-REFUSED-011` | HEAD の別の場所に同じ id の TASK が2つあり、片方が cancelled なら、今の作業ツリーで1つの open でも EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.3（どれかの status、HEAD の版で決める） |
| `EXT-WRITE-REFUSED-012` | 完了した TASK の確認は、書けるかの確認より先に行うので、.spec/journal がファイルでも、JOURNAL のパスの EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.1 の3と4、§1.4（手順の順） |
| `EXT-WRITE-REFUSED-013` | 先頭に BOM のある JOURNAL は読めないので、追記せずに EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED`、`EXT-YAML-INVALID` | 09 §4.4（読めなければ）、04 §3 の2 |
| `EXT-WRITE-REFUSED-014` | UTF-8 として読めない JOURNAL には追記せず、EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED`、`EXT-YAML-INVALID` | 09 §4.4（読めなければ）、04 §3 の2 |
| `EXT-WRITE-REFUSED-015` | 1 MiB を超える JOURNAL には追記せず、EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED`、`EXT-DOC-TOO-LARGE` | 09 §4.4（読めなければ）、04 §3 の1 |
| `EXT-WRITE-REFUSED-016` | ちょうど 1 MiB の JOURNAL は読めるが、足した後に 1 MiB を超えるので、追記せずに EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED`、`EXT-DOC-TOO-LARGE` | 09 §4.4 の1 |
| `EXT-WRITE-REFUSED-017` | CR だけで終わる JOURNAL には追記せず、EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.4（CR だけで終わるファイル） |
| `EXT-WRITE-REFUSED-018` | 前の記録に閉じていないコードブロックがあると、足した見出しが記録にならないので、EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.4 の2 |
| `EXT-WRITE-REFUSED-019` | 値の2行目以降で開いたコードブロックを閉じなければ EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.4 の4 |
| `EXT-WRITE-REFUSED-020` | コードブロックを開く行で始まる値の閉じる行が、空白を足すと字下げが4つ以上になって閉じなくなるなら EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.2（足す前の行で判定する）、§4.4 の4、02 §6.1 |
| `EXT-WRITE-REFUSED-021` | 値の2行目以降に水準2の見出しに見える行があると、記録が2件に分かれるので EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.4 の2、02 §5.2（先頭の空白は3つまで） |
| `EXT-WRITE-REFUSED-022` | 値の2行目以降に水準1の見出しに見える行があると、新しい記録の JOURNAL-FORMAT になるので EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED`、`JOURNAL-FORMAT` | 09 §4.4 の3、04 §4.2 の3 |
| `EXT-WRITE-REFUSED-023` | 新しい記録の行のリンクの参照先がなければ EXT-WRITE-REFUSED になる（参照先は JOURNAL のあるディレクトリから解決する） | `EXT-WRITE-REFUSED`、`LINK-BROKEN` | 09 §4.4 の5、04 §5 |
| `EXT-WRITE-REFUSED-024` | コードブロックを閉じた後に、もう1つ開いて閉じない値は EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.2、§4.4 の4 |
| `EXT-WRITE-REFUSED-025` | リポジトリの下位のワークスペースでも、HEAD の版の TASK が done なら EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.3、01 §9（リポジトリのルートからのパスに直す） |
| `EXT-WRITE-REFUSED-026` | .spec/plans がファイルなら、plan new は書かずに .spec/plans の EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §5.2、§1.2 の1 |
| `EXT-WRITE-REFUSED-027` | .spec/plans がディレクトリを指すシンボリックリンクなら、たどらずに .spec/plans の EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §5.2、§1.2 の1 |
| `EXT-WRITE-REFUSED-028` | 題のリンクの参照先がなければ、H1 が LINK-BROKEN に当たるので、採った番号のファイルの EXT-WRITE-REFUSED になり、.spec/plans/ も作らない | `EXT-WRITE-REFUSED`、`LINK-BROKEN` | 09 §5.3（読み直し）、§1.1（error なら何も書かない） |
| `EXT-WRITE-REFUSED-029` | 題に YAML で使えない文字（U+FFFE。制御文字ではないので引数の誤りにならない）があれば、作った内容を読み直せないので EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §5.3（値を使える PLAN でない）、§2、01 §5 |
| `EXT-WRITE-REFUSED-030` | 前の記録の閉じていないコードブロックを、足した値が閉じると、日時と値が同じでも記録の件数が増えないので EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.4 の2 |
| `EXT-WRITE-REFUSED-031` | 前の項目の閉じていないフェンスを後の項目の値が閉じ、後の項目がコードブロックの中に入って読めなくなるなら EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 09 §4.4 の3（読んだ項目と値が等しくない） |
| `EXT-WRITE-REFUSED-032` | 対象の段階が流れの形なら、plan pass は PLAN を変えずに EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 10 §8 の2 |
| `EXT-WRITE-REFUSED-033` | phases が流れの形なら、plan pass は PLAN を変えずに EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 10 §8 の2 |
| `EXT-WRITE-REFUSED-034` | 改行が CR だけの PLAN は読めるが、足す位置の前の行の改行が LF でも CRLF でもないので EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 10 §8 の2、01 §5 |
| `EXT-WRITE-REFUSED-035` | 前の段階の通過の記録に by がなく PLAN-PASS-BY に当たる PLAN は、次の段階を記録しても当たるままなので EXT-WRITE-REFUSED になり、lint の診断も合わせて返す | `EXT-WRITE-REFUSED`、`PLAN-PASS-BY` | 10 §8 の3、§2 |
| `EXT-WRITE-REFUSED-036` | H1 の ID がファイル名と違い PLAN-SCHEMA に当たる PLAN は、値を使えて評価もできるが、記録は EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED`、`PLAN-SCHEMA` | 10 §8 の3、07 §2、§3.2 |
| `EXT-WRITE-REFUSED-037` | 足した後のフロントマターが 32 KiB を1バイト超えるなら EXT-WRITE-REFUSED になる | `EXT-WRITE-REFUSED` | 10 §8 の3、02 §3 の4 |
| `EXT-WRITE-REFUSED-038` | 確認が足りなければ、書けない形の PLAN でも、書けるかを確かめる前に EXT-CONFIRM-MISSING の failed になり、EXT-WRITE-REFUSED は出ない | `EXT-WRITE-REFUSED`、`EXT-CONFIRM-MISSING` | 10 §2 の9と10の順、§6 の3 |
| `EXT-YAML-INVALID-001` | フロントマターがない、閉じない、空、トップレベルがマッピングでない note は EXT-YAML-INVALID で、ほかの規則を行わない | `EXT-YAML-INVALID` | 01 §5（フロントマターの範囲、トップレベル）、02 §3 の3 |
| `EXT-YAML-INVALID-002` | 構文の誤り、タグ、アンカーとエイリアス、重複したキー、マージキー、スカラーでないキーは EXT-YAML-INVALID で、ほかの規則を行わない | `EXT-YAML-INVALID`、`NOTE-FACT-EVIDENCE`、`LINK-BROKEN` | 01 §5（禁じる構文）、02 §3 の3 |
| `EXT-YAML-INVALID-003` | UTF-8 でない note、先頭に BOM のある note と設定は EXT-YAML-INVALID になる（設定は既定の値を使う） | `EXT-YAML-INVALID` | 01 §5（UTF-8、BOM）、§8、02 §3 の2 |
| `EXT-YAML-INVALID-004` | YAML として読めない設定は EXT-YAML-INVALID で、すべての値に既定を使う（601行の note は NOTE-SIZE） | `EXT-YAML-INVALID`、`NOTE-SIZE` | 01 §8（読めなければ EXT-YAML-INVALID、既定の値を使う）、02 §10.3 |
| `EXT-YAML-INVALID-005` | CRLF の note、null・2027・true などのスカラー（すべて文字列）、x- の入れ子、コメントは読める（陰性の例） | `EXT-YAML-INVALID`、`NOTE-SCHEMA`、`NOTE-QUESTION` | 01 §5（改行の正規化、スカラーはすべて文字列）、02 §4 |
| `EXT-YAML-INVALID-006` | 区切りはちょうど --- の行だけで、フロントマターの中の --- の行は2つ目のドキュメント、閉じの行が --- だけならフロントマターが閉じず、どちらも EXT-YAML-INVALID になる（本文の --- の行は影響しない） | `EXT-YAML-INVALID` | 01 §5（区切りの行、複数のドキュメント）、02 §3 の3 |
| `GLOSSARY-CORE-FAILED-001` | Core の check --full が失敗した場合は definedBy 検査と Core 文書の禁止語検査を行わず、related・未知ファイル・拡張文書の禁止語検査は継続する | `EXT-CORE-CHECK-FAILED`、`GLOSSARY-FILE-UNKNOWN`、`GLOSSARY-RELATED-MISSING`、`GLOSSARY-FORBID-TERM`、`GLOSSARY-DEFINED-BY-MISSING` | 12 §4.1、§5、§6.1 |
| `GLOSSARY-DEFINED-BY-MISSING-001` | definedBy の参照先文書 ID が bitz index に存在しない場合は GLOSSARY-DEFINED-BY-MISSING を返す | `GLOSSARY-DEFINED-BY-MISSING` | 12 §4.2 |
| `GLOSSARY-DEFINED-BY-MISSING-002` | definedBy の参照先（REQ・TECH・ADR）がすべて bitz index に存在し有効な状態であれば GLOSSARY-DEFINED-BY-MISSING にならない | `GLOSSARY-DEFINED-BY-MISSING`、`GLOSSARY-DEFINED-BY-SUPERSEDED` | 12 §4.2 |
| `GLOSSARY-DEFINED-BY-SUPERSEDED-001` | definedBy の参照先が superseded の ADR または rejected の REQ・TECH・ADR である場合は GLOSSARY-DEFINED-BY-SUPERSEDED を返す | `GLOSSARY-DEFINED-BY-SUPERSEDED` | 12 §4.2 |
| `GLOSSARY-DEFINED-BY-SUPERSEDED-002` | definedBy の参照先が有効な後継（approved の REQ/TECH、accepted の ADR）から supersedes されている場合は GLOSSARY-DEFINED-BY-SUPERSEDED を返す | `GLOSSARY-DEFINED-BY-SUPERSEDED` | 12 §4.2 |
| `GLOSSARY-DEFINED-BY-SUPERSEDED-003` | draft の後継 REQ/TECH や proposed の後継 ADR による supersedes、および outdated/proposed 自身の参照は GLOSSARY-DEFINED-BY-SUPERSEDED にならない | `GLOSSARY-DEFINED-BY-SUPERSEDED` | 12 §4.2 |
| `GLOSSARY-FILE-UNKNOWN-001` | .spec/glossary/ 直下のサブディレクトリ・シンボリックリンク・非.yaml・ドット始まり・.yaml単体は GLOSSARY-FILE-UNKNOWN になり、サブディレクトリ内は探索しない | `GLOSSARY-FILE-UNKNOWN` | 12 §1 |
| `GLOSSARY-FILE-UNKNOWN-002` | .spec/glossary/ 直下に妥当な *.yaml ファイルのみがある場合は GLOSSARY-FILE-UNKNOWN にならない | `GLOSSARY-FILE-UNKNOWN` | 12 §1 |
| `GLOSSARY-FILE-UNKNOWN-003` | .spec/glossary/ が存在しないワークスペースでは用語集に関する診断を出さない（REQ-009:AC-05） | `GLOSSARY-FILE-UNKNOWN`、`GLOSSARY-SCHEMA`、`GLOSSARY-FORBID-TERM` | 12 §1、REQ-009:AC-05 |
| `GLOSSARY-FILE-UNKNOWN-004` | .spec/glossary がディレクトリでない通常ファイルの場合は用語集の規則を行わず診断を出さない | `GLOSSARY-FILE-UNKNOWN`、`GLOSSARY-SCHEMA` | 12 §1 |
| `GLOSSARY-FILE-UNKNOWN-005` | .spec/glossary がシンボリックリンクの場合は用語集の規則を行わず診断を出さない | `GLOSSARY-FILE-UNKNOWN`、`GLOSSARY-SCHEMA` | 12 §1 |
| `GLOSSARY-FORBID-TERM-001` | 現行の Core 文書（REQ・TECH・ADR・TASK）および拡張文書（note・MS・PLAN）の本文にある禁止語を行番号付きで検出し、1行の複数一致は1件にまとめる | `GLOSSARY-FORBID-TERM` | 12 §6.1、§6.3 |
| `GLOSSARY-FORBID-TERM-002` | 除外状態・置換済み Core 文書・JOURNAL・用語集自身・フロントマター・大文字小文字違い・notes の語では GLOSSARY-FORBID-TERM にならない | `GLOSSARY-FORBID-TERM` | 12 §2.1、§6.1、§6.2、§6.3 |
| `GLOSSARY-FORBID-TERM-003` | フェンスコードブロック・引用行・インラインコード・リンク/画像URLは除外され、空白4つ引用・閉じないバッククォート・リンクテキスト内は検出する | `GLOSSARY-FORBID-TERM` | 12 §6.2 の1〜4 |
| `GLOSSARY-FORBID-TERM-004` | 定義元の英語初出括弧（半角・全角・複数出現・リテラル一致・和集合）を除外し、非定義元・別用語禁止語・括弧外・リテラル不一致は検出する | `GLOSSARY-FORBID-TERM` | 12 §6.2 の5 |
| `GLOSSARY-FORBID-TERM-005` | 除外領域（インラインコード・定義元初出括弧）の前後を連結して禁止語に偽一致させない | `GLOSSARY-FORBID-TERM` | 12 §6.3 |
| `GLOSSARY-ID-DUPLICATE-001` | 同一ファイル内で terms[].id または terms[].ja が重複すると GLOSSARY-ID-DUPLICATE になり、同一ファイル内の複数重複は1件にまとめる | `GLOSSARY-ID-DUPLICATE` | 12 §3 |
| `GLOSSARY-ID-DUPLICATE-002` | 別ファイル間で terms[].id または terms[].ja が重複すると、重複を含むすべてのファイルに GLOSSARY-ID-DUPLICATE を返す | `GLOSSARY-ID-DUPLICATE` | 12 §3 |
| `GLOSSARY-ID-DUPLICATE-003` | terms[].id が異なり terms[].ja も大文字と小文字を区別して一致しなければ GLOSSARY-ID-DUPLICATE にならない | `GLOSSARY-ID-DUPLICATE` | 12 §3 |
| `GLOSSARY-PASS-001` | 複数用語集ファイル・全任意フィールド・空の terms 配列・現行 Core/拡張文書がある正常系で診断なしの passed になり、ファイルを書き換えない | — | 12 §1〜§7、REQ-009:AC-06 |
| `GLOSSARY-RELATED-MISSING-001` | related が存在しない用語 ID または GLOSSARY-SCHEMA で値を使えないファイルの用語 ID を参照する場合は GLOSSARY-RELATED-MISSING を返す | `GLOSSARY-RELATED-MISSING`、`GLOSSARY-SCHEMA` | 12 §2、§5 |
| `GLOSSARY-RELATED-MISSING-002` | related が自分自身・同一ファイル内の別用語・別ファイルの用語 ID を参照する場合は GLOSSARY-RELATED-MISSING にならない | `GLOSSARY-RELATED-MISSING` | 12 §5 |
| `GLOSSARY-SCHEMA-001` | 用語集ファイルが 1 MiB（1,048,576 バイト）を超えると中身を読まずに GLOSSARY-SCHEMA になる | `GLOSSARY-SCHEMA` | 12 §2 の1 |
| `GLOSSARY-SCHEMA-002` | 用語集ファイルに先頭 BOM または不正な UTF-8 バイト列があると GLOSSARY-SCHEMA になる | `GLOSSARY-SCHEMA` | 12 §2 の2、01 §5 |
| `GLOSSARY-SCHEMA-003` | 用語集ファイルに YAML 禁止構文（タグ・アンカー・マージキー・重複キー・非スカラーキー・複数ドキュメント・非マッピング・構文誤り）があると GLOSSARY-SCHEMA になる | `GLOSSARY-SCHEMA` | 12 §2 の2、01 §5 |
| `GLOSSARY-SCHEMA-004` | 用語集ファイルのトップレベルでスキーマ違反（必須欠け・未知キー・schemaVersion不正・order不正・domain空白/改行）があると GLOSSARY-SCHEMA になる | `GLOSSARY-SCHEMA` | 12 §2 の3、glossary.schema.json |
| `GLOSSARY-SCHEMA-005` | 用語集ファイルの terms[] 内でスキーマ違反（ID形式不正・空文字・空白のみ・definedBy不正・配列重複・related不正・identifiers改行・未知キー）があると GLOSSARY-SCHEMA になる | `GLOSSARY-SCHEMA` | 12 §2 の3、glossary.schema.json |
| `GLOSSARY-SCHEMA-006` | GLOSSARY-SCHEMA になったファイルは値を使えないため、そのファイルの用語に対する重複・definedBy・related・禁止語の検査を行わない | `GLOSSARY-SCHEMA`、`GLOSSARY-ID-DUPLICATE`、`GLOSSARY-DEFINED-BY-MISSING`、`GLOSSARY-RELATED-MISSING`、`GLOSSARY-FORBID-TERM` | 12 §2 |
| `GLOSSARY-SCHEMA-007` | 空の terms 配列・全任意フィールド・複数行 definition/notes・order・CRLF 改行を含む妥当な用語集ファイルは GLOSSARY-SCHEMA にならない | `GLOSSARY-SCHEMA` | 12 §2、01 §5、glossary.schema.json |
| `GRAPH-001` | 深さ1の図は、向きによらず1つたどった節点と、両端が図に入る型のある関係（同じ向きの同じ relation は値が違っても1本）だけを持ち、JOURNAL の journal を除く | — | 11 §5 の1と2、§5 の mermaid |
| `GRAPH-002` | 深さ2の図は距離2の節点（文書のない PLAN-002 を含む）までを持ち、距離3の節点と、それへの辺を持たない | — | 11 §5 の1と2、§5（文書がない節点） |
| `GRAPH-003` | mermaid は題の & # % < > " ` を #<10進>; に、制御文字と U+2028、U+2029 を U+FFFD に替え、題が null なら ID だけ、文書がない ID と2つ以上ある ID はその旨を書き、自分への関係と重複した文書の関係も辺にする | — | 11 §5（mermaid の置き換え、題が null、文書がない、2つ以上ある）、§3.1（自分自身への関係） |
| `GRAPH-004` | 深さ9の図は、向きによらない最短の距離（近道の related で距離2になる MS-005 から数える）が9以下の節点だけを持ち、距離10の MS-013 を持たず、JOURNAL の journal を辺にしない | — | 11 §5 の1（最短の距離、--depth）、§5 の2、§3.1（journal を除く） |
| `JOURNAL-ADD-001` | JOURNAL がなければ、.spec/journal/ を作り、H1、空行、記録の順に新しく書く（Core を呼び出さないので、Core を起動できなくてもよい） | `EXT-CORE-UNAVAILABLE`、`EXT-WRITE-REFUSED`、`EXT-TARGET-UNAVAILABLE` | 09 §4.1 の1、§4.2、§4.4、§1.1 |
| `JOURNAL-ADD-002` | LF で終わる JOURNAL には、前の中身を変えずに、空行を1つ足して記録を追記する | — | 09 §4.4（a\n には1つ） |
| `JOURNAL-ADD-003` | 改行で終わらない JOURNAL には、改行と空行を足して追記する | — | 09 §4.4（a には改行を2つ） |
| `JOURNAL-ADD-004` | 空行で終わる JOURNAL には、空行を足さずに追記する | — | 09 §4.4（a\n\n には足さない） |
| `JOURNAL-ADD-005` | 最後の行が、改行のない半角の空白とタブだけなら、改行を足した後のその行を空行と数え、空行を足さない | — | 09 §4.4（半角の空白とタブだけの行を含む） |
| `JOURNAL-ADD-006` | CRLF の JOURNAL には、足す空行も、複数行の値を含む記録も、CRLF で書く | — | 09 §4.4（足す改行） |
| `JOURNAL-ADD-007` | 最後の改行が CRLF で、その後の行が改行で終わらない JOURNAL（前の方は LF）には、CRLF で足す | — | 09 §4.4（最後の改行が CRLF なら CRLF） |
| `JOURNAL-ADD-008` | 前の方が CRLF でも、最後の改行が LF の JOURNAL には、LF で足し、前の CRLF を変えない | — | 09 §4.4（最後の改行が CRLF なら CRLF、それ以外は LF） |
| `JOURNAL-ADD-009` | 空の JOURNAL には、JOURNAL がない場合と同じ内容（H1 を含む）を足し、change は appended になる | — | 09 §4.4（空のファイル） |
| `JOURNAL-ADD-010` | すべての項目を逆の順に指定しても、記録の項目は表の順（状態、行ったこと、検証と結果、止まった理由、再開の条件、次に行うこと、要約）に並べる | — | 09 §4.2 |
| `JOURNAL-ADD-011` | 複数行の値は、2行目以降の先頭に空白を2つ足し、半角の空白とタブだけの行は空の行にし、行末の空白、元の字下げ、全角の空白だけの行はそのまま残す | — | 09 §4.2 |
| `JOURNAL-ADD-012` | コードブロックを開く行で始まり、後の行で閉じる値は、項目の行をコロンで終えて、次の行から書く（閉じる行は、開いた数より多くてもよい） | — | 09 §4.2、02 §6.1 |
| `JOURNAL-ADD-013` | コードブロックを開く行で始まっても、閉じる行がない値は、項目の行に書く（2行目以降があってもよい） | `EXT-WRITE-REFUSED` | 09 §4.2（閉じる行がなければ、項目の行に書く） |
| `JOURNAL-ADD-014` | 値の中の、1行目の ##、水準3の見出し、空白のない ##、字下げが4つになる ##、項目の行に似た箇条書き、閉じたコードブロックの中の ## は、記録を分けないので書ける | `EXT-WRITE-REFUSED` | 09 §4.4 の2〜4、02 §5.2、04 §4.4 |
| `JOURNAL-ADD-015` | HEAD で done の TASK にも、状態が 訂正 の記録は書ける（行ったことはなくてもよい） | `EXT-WRITE-REFUSED` | 09 §4.3、04 §4.5、§6.2 |
| `JOURNAL-ADD-016` | HEAD で open の TASK を作業ツリーだけで done にした変更の中では、訂正 でない最後の記録を書ける | `EXT-WRITE-REFUSED` | 09 §4.3（HEAD の版で決める） |
| `JOURNAL-ADD-017` | HEAD の版にない done の TASK（同じ変更の中で作った）には、訂正 でない記録を書ける | `EXT-WRITE-REFUSED` | 09 §4.3（HEAD の版にその TASK がない） |
| `JOURNAL-ADD-018` | Git のリポジトリの外では基準版を空とするので、done の TASK にも 訂正 でない記録を書ける | `EXT-WRITE-REFUSED`、`EXT-GIT-UNAVAILABLE` | 09 §4.3（基準版が空）、01 §9 |
| `JOURNAL-ADD-019` | コミットのないリポジトリでは基準版を空とするので、cancelled の TASK にも 訂正 でない記録を書ける | `EXT-WRITE-REFUSED`、`EXT-GIT-UNAVAILABLE` | 09 §4.3（基準版が空）、01 §9 |
| `JOURNAL-ADD-020` | 参照先のあるリンク、インラインのコードとコードブロックの中の切れたリンクは書け、前からある記録の切れたリンクは報告しない | `LINK-BROKEN`、`EXT-WRITE-REFUSED` | 09 §4.4（新しい記録の行だけ、前の違反は lint に任せる）、02 §6.1、§9.1 |
| `JOURNAL-ADD-021` | 前からある H1 の誤り、日時でない見出し、状態のない記録は、記録の件数と文字列が変わらなければ報告せずに追記する | `JOURNAL-FORMAT`、`JOURNAL-ENTRY`、`EXT-WRITE-REFUSED` | 09 §4.4（前からある記録の違反は報告しない） |
| `JOURNAL-ADD-022` | リポジトリの下位のワークスペースを --workspace で指定すると、JOURNAL はそのルートの下に書き、パスはルートからの相対で返す | — | 01 §2、09 §1.1 |
| `JOURNAL-ADD-023` | 値は、CRLF を LF に直し、前後の空白（全角の空白、U+2028、U+0085 を含む）を除いてから検査するので、状態の前後の空白と、端の制御文字は誤りにならず、中のタブは残る | — | 09 §4.2、§2（前後の空白を除いた後の値に当てる） |
| `JOURNAL-ADD-024` | 項目のオプションの値は、-- で始まっていても、ほかのオプションの名前と同じでも、そのまま値とする | — | 09 §2（自由な文を取るオプション） |
| `JOURNAL-ADD-025` | --at は、秒と Z のある形でも、その文字列のまま見出しと結果の at に書く | — | 09 §4.2（日時）、04 §4.3 |
| `JOURNAL-ADD-026` | TASK の文書は、BOM を除いて読み、.spec/tasks/ の下のどの深さでも、名前でなく id で決める | `EXT-TARGET-UNAVAILABLE` | 09 §1.3、01 §4.3 |
| `JOURNAL-ADD-027` | H1 だけの JOURNAL には、空行を1つ足して最初の記録を書く（Core の check が通らないワークスペースでも書ける） | `EXT-CORE-CHECK-FAILED` | 09 §4.4、§1.3（Core の check を待たない） |
| `JOURNAL-ADD-028` | 2行目以降の、先頭に空白が2つあるフェンスの行は、空白を足すと字下げが4つになってコードブロックを開かないので、閉じていなくても書ける | `EXT-WRITE-REFUSED` | 09 §4.4 の4、02 §6.1（先頭の空白は3つまで） |
| `JOURNAL-ADD-029` | 新しく作る JOURNAL の記録の、その JOURNAL 自身と、書くために作る .spec/journal/ へのリンクは、書いた後の状態で参照先があるので書ける | `LINK-BROKEN`、`EXT-WRITE-REFUSED` | 09 §4.4 の5（書いた後の状態で判定する）、02 §9.1 |
| `JOURNAL-APPEND-ONLY-001` | 基準版の記録の変更、記録の削除、ファイルの削除、シンボリックリンクへの置き換え、前への挿入、行末の空白、同じ時点の見出しへの書き換えは JOURNAL-APPEND-ONLY になる | `JOURNAL-APPEND-ONLY`、`JOURNAL-FILE-UNKNOWN` | 04 §4.1（記録の文字列）、§6.1、§2 |
| `JOURNAL-APPEND-ONLY-002` | 記録の追記、記録の末尾の空行、前書きの変更、基準版で読めない JOURNAL、今読めない JOURNAL、CRLF への変更、新しい JOURNAL は JOURNAL-APPEND-ONLY にならない | `JOURNAL-APPEND-ONLY`、`EXT-YAML-INVALID` | 04 §3、§4.1、§6、§6.1 |
| `JOURNAL-APPEND-ONLY-003` | 解決できない --base では基準版を使う JOURNAL-APPEND-ONLY と JOURNAL-CLOSED を行わない | `JOURNAL-APPEND-ONLY`、`JOURNAL-CLOSED`、`EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 01 §9、04 §5 の表 |
| `JOURNAL-CLOSED-001` | 基準版で done か cancelled の TASK の JOURNAL に、基準版の記録より後に 訂正 でない記録（状態のない記録を含む）を書くと、記録ごとに JOURNAL-CLOSED になる | `JOURNAL-CLOSED`、`JOURNAL-ENTRY` | 04 §6、§6.2、§4.5 |
| `JOURNAL-CLOSED-002` | 完了した TASK への 訂正 の記録、同じ変更で TASK を done にして書く 完了待ち の記録、変えない JOURNAL は JOURNAL-CLOSED にならない | `JOURNAL-CLOSED` | 04 §6.2 |
| `JOURNAL-ENTRY-001` | 状態の欠け・語彙の誤り・重複・空の値、必須の項目の欠け、字下げした項目の行、コードブロックの中の項目、最初の項目の行だけを見ること、字下げした見出しで値が終わること、値の続きの行は、記録の見出しの行で JOURNAL-ENTRY になる（見出しが日時でない記録も判定する） | `JOURNAL-ENTRY`、`JOURNAL-FORMAT` | 04 §4.4、§4.5、journal-entry.schema.json |
| `JOURNAL-ENTRY-002` | 全角のコロン、続きの行の値、訂正だけの記録、停止の必須の項目、自由に書いた行、字下げした行、コードブロックの中の状態の行、要約は JOURNAL-ENTRY にならない | `JOURNAL-ENTRY` | 04 §4.4、§4.5 |
| `JOURNAL-FILE-UNKNOWN-001` | .spec/journal/ の直下の、TASK-<数字>.md でないエントリ（slug、.gitkeep、大文字の拡張子、小文字の task、桁の足りない ID、ディレクトリ、シンボリックリンク）は JOURNAL-FILE-UNKNOWN になる | `JOURNAL-FILE-UNKNOWN` | 04 §2 |
| `JOURNAL-FILE-UNKNOWN-002` | .spec/journal がファイルなら、JOURNAL は0件で、.spec/journal に JOURNAL-FILE-UNKNOWN を返す | `JOURNAL-FILE-UNKNOWN` | 04 §2 |
| `JOURNAL-FILE-UNKNOWN-003` | .spec/journal がシンボリックリンクなら、たどらず JOURNAL は0件で、.spec/journal に JOURNAL-FILE-UNKNOWN を返す（リンク先の誤った JOURNAL は検査しない） | `JOURNAL-FILE-UNKNOWN`、`JOURNAL-FORMAT` | 04 §2 |
| `JOURNAL-FILE-UNKNOWN-004` | TASK-001.md と4桁の TASK-1234.md は JOURNAL ファイルで、JOURNAL-FILE-UNKNOWN にならない | `JOURNAL-FILE-UNKNOWN` | 04 §2（filePattern） |
| `JOURNAL-FORMAT-001` | H1 の不一致、空のファイル、前書きのない記録、前書きの余分な行、2つ目の H1（前書きと記録の中）、日時の形と範囲に合わない見出し（T24:00、+09:60、+24:00、閏日でない2月29日、秒60、年0000、時差なし、小文字の z など）、--- で始まるファイルは JOURNAL-FORMAT になる | `JOURNAL-FORMAT` | 04 §1（フロントマターを持たない）、§4.1、§4.2、§4.3、journal-entry.schema.json の timestampPattern と timestampRanges |
| `JOURNAL-FORMAT-002` | H1 の前の空行、範囲の端の日時（0001年、閏日、秒あり、Z、時差 ±23:59）、閉じの # の並び、字下げした見出し、記録の中の H3 とコードブロックの中の # は JOURNAL-FORMAT にならない | `JOURNAL-FORMAT`、`JOURNAL-ORDER` | 04 §4.2、§4.3、02 §5.2、§6.1 |
| `JOURNAL-ORDER-001` | 記録の時点が、直前の日時の形に合う記録の時点より前なら JOURNAL-ORDER（warning）で、時差を考えて比べ、日時の形に合わない記録は飛ばす | `JOURNAL-ORDER`、`JOURNAL-FORMAT` | 04 §4.3（時点）、§5 の表 |
| `JOURNAL-ORDER-002` | 同じ時点（表し方の違い、秒の有無）と、文字列では前でも時差を考えると後の記録は JOURNAL-ORDER にならない | `JOURNAL-ORDER` | 04 §4.3、§5 の表（同じ時点は許す） |
| `JOURNAL-ORDER-003` | journal add の日時が直前の記録の時点より前なら、書いたうえで、新しい記録の見出しの行の JOURNAL-ORDER を返し、passed_with_warnings、終了コード0になる | `JOURNAL-ORDER` | 09 §4.5、04 §5 |
| `JOURNAL-ORDER-004` | journal add の日時は、日時の形に合う直前の記録とだけ比べるので、それと同じ時点なら、もっと前の記録や日時でない見出しがあっても JOURNAL-ORDER にならず、前からある順の違反は報告しない | `JOURNAL-ORDER`、`JOURNAL-FORMAT` | 09 §4.5、04 §5（同じ時点は許す、直前の記録） |
| `JOURNAL-SIZE-001` | 要約の記録の後（なければ全体）の記録が21件か、30,001字の JOURNAL は JOURNAL-SIZE になる（要約の値が空の記録は要約の記録でない） | `JOURNAL-SIZE` | 04 §7、config.schema.json の journal の既定 |
| `JOURNAL-SIZE-002` | 記録が20件、要約の記録の後が20件（全体22件）、ちょうど30,000字、LF に直して30,000字の CRLF の JOURNAL は JOURNAL-SIZE にならない | `JOURNAL-SIZE` | 04 §7（超えた場合だけ、LF に正規化） |
| `JOURNAL-SIZE-003` | 設定の journal.entriesSinceSummary: 3 と journal.chars: 1000 を使い、contextEntries は lint に使わない | `JOURNAL-SIZE` | 01 §8、04 §7 |
| `JOURNAL-TASK-001` | ファイル名の TASK の文書がなければ JOURNAL-TASK で、読めない JOURNAL（BOM、1 MiB 超え）には JOURNAL-TASK だけを行う | `JOURNAL-TASK`、`EXT-YAML-INVALID`、`EXT-DOC-TOO-LARGE`、`JOURNAL-FORMAT` | 04 §3、§5 |
| `JOURNAL-TASK-002` | Core の check が failed なら、Core の文書を読む JOURNAL-TASK、JOURNAL-CLOSED、SPIKE-REF を行わず、JOURNAL の LINK-BROKEN は行う | `JOURNAL-TASK`、`JOURNAL-CLOSED`、`SPIKE-REF`、`EXT-CORE-CHECK-FAILED`、`LINK-BROKEN` | 01 §4.2 の2、04 §5 の表、05 §2 の表 |
| `LINK-BROKEN-001` | 参照先のない相対リンクと画像は、行ごとに1件の LINK-BROKEN（行番号つき）になる（インラインのコードの外の [、%FF、途中のシンボリックリンク、閉じないバッククォート） | `LINK-BROKEN` | 02 §9.1、§6.1、01 §6.1（まとめ） |
| `LINK-BROKEN-002` | インラインのコードの中、スキーム・/・# で始まる参照先、空になる参照先、ワークスペースの外、符号化、ディレクトリ、末端のシンボリックリンク、入れ子の外側、フェンスの中は LINK-BROKEN にならない | `LINK-BROKEN` | 02 §9.1（手順1〜5、入れ子）、§6.1 |
| `LINK-BROKEN-003` | フェンスは同じ文字の同じ数以上で、後に空白とタブだけの行で閉じ、4つの空白の字下げはフェンスでない | `LINK-BROKEN` | 02 §6.1（fenceClosePattern）、§9.1 |
| `LINK-BROKEN-004` | 値を使えない（NOTE-SCHEMA の）note でも、読めた note なので LINK-BROKEN を判定する | `LINK-BROKEN`、`NOTE-SCHEMA` | 02 §9.1（読めた note）、§1、01 §6.1（並び） |
| `LINK-BROKEN-005` | JOURNAL の相対リンクを JOURNAL のあるディレクトリから解決し、参照先がなければ LINK-BROKEN（行番号つき）で、コードブロックとインラインのコードの中は見ない | `LINK-BROKEN` | 04 §5 の表、02 §9.1、§6.1 |
| `LINK-BROKEN-006` | 読めない JOURNAL（BOM）には LINK-BROKEN を行わない | `LINK-BROKEN`、`EXT-YAML-INVALID` | 04 §3、§5 |
| `LINK-BROKEN-007` | MS と PLAN（値を使えない MS を含む読めたもの）の本文の相対リンクと画像の参照先がなければ LINK-BROKEN（行番号つき）で、読めない MS には行わない | `LINK-BROKEN`、`MS-SCHEMA`、`EXT-YAML-INVALID` | 07 §2、02 §9.1 |
| `LINK-BROKEN-008` | LINK-BROKEN の参照先の最後の要素の ID の文書がちょうど1つあれば、書いた文書のディレクトリからの相対パス（符号化と # か ? の後ろを付けたもの）を、行に現れる順に target ごとに1つ suggestions に付け、文書がない、2つある、TASK の JOURNAL と重なる、ID の形でない参照先と、画像の参照先には付けない | `LINK-BROKEN`、`EXT-ID-DUPLICATE`、`EXT-YAML-INVALID` | 11 §6、02 §9.1、04 §5、07 §2、01 §6.1（まとめ） |
| `LINK-BROKEN-009` | Core の check が通過しなければ、Core の文書は正しいパスの候補にしない（note は候補にする） | `LINK-BROKEN`、`EXT-CORE-CHECK-FAILED` | 11 §6 の2（Core の check）、01 §4.2 の2 |
| `LINKS-001` | Core の文書へ入る関係（addresses の規範文 ID ごと、refines、note の analyzes、PLAN の exit）、リンク、JOURNAL の言及を返し、形の誤った x-derived-from の要素は使わない | — | 11 §3.1（規範文の ID、Core の関係、x-derived-from の形）、§3.2、§3.3、§4、02 §10.1 |
| `LINKS-002` | TASK から出る関係（規範文 ID の値は : の前を ID とし、x-plan、requires）と入る関係（同じ TASK を複数の段階と条件で参照する PLAN の exit は1本、JOURNAL の journal）を返し、別のワークスペースへの参照を除く | — | 11 §2.1 の4、§3.1（x-plan、exit のまとめ、journal）、§4 |
| `LINKS-003` | note から出る関係（analyzes、related）と入る関係（follows、MS と PLAN の related、ADR の x-derived-from）を、relation、value、path の順に返す | — | 11 §3.1、§4（並び） |
| `LINKS-004` | PLAN から出る exit（tasks と verify の ids、spec、phase の plan。段階をまたいでまとめ、文書のない PLAN の path は null）、serves、related と、入る x-plan（形に合う文字列だけ）を返す | — | 11 §3.1（exit の参照、x-plan の形）、§2.2（文書のない ID の path）、07 §3.1、§5 |
| `LINKS-005` | MS から出る after と related、入る serves を返す | — | 11 §3.1、06 §2 |
| `LINKS-006` | ADR から出る supersedes と x-derived-from、入る requires を返す | — | 11 §3.1、02 §10.1 |
| `LINKS-007` | 別のワークスペースの REQ-002 への related は、同じ ID のローカルの REQ-002 へ入る関係にしない | — | 11 §2.1 の4 |
| `LINKS-008` | 本文のリンク（exists の真偽、符号化、ディレクトリ、JOURNAL は id が null）と言及（前後の字、インラインのコード、自分の ID、行のまとめ）を出入りの両方で返し、検査しない参照先、外、ルート、自分、戻せない符号、画像、インラインのコードとフェンスの中、読めない note を除く | `EXT-CORE-INDEX-FAILED`、`EXT-CORE-INDEX-UNAVAILABLE`、`EXT-INPUT-CHANGED` | 11 §2.2（本文、BOM）、§3.2、§3.3、§4、02 §6.1、§9.1 |
| `LINKS-009` | 値を使えない（読めた）note の題は null で、関係は使わず、本文の言及は使う | — | 11 §2.2（値を使えない note）、§3.3、§4 |
| `LINKS-010` | 読めない note も、ファイルがあれば ID の文書で、題は null、本文のリンクと言及はない | — | 11 §2.2（読めない note も文書）、§4 |
| `LINKS-011` | TASK の ID は JOURNAL でなく TASK の文書を指し、JOURNAL からは journal の関係が入り、JOURNAL のファイルへのリンクは TASK へ入るリンクでない | `EXT-DOCUMENT-UNAVAILABLE` | 11 §2.2（TASK と JOURNAL）、§3.1 の journal、§3.2、§3.3 |
| `LINKS-012` | links は Core の check を行わないので、関係の参照先がなく Core の check が通らなくても、索引が通れば EXT-CORE-CHECK-FAILED を返さずに passed になる | `EXT-CORE-CHECK-FAILED` | 11 §1 の1（check を行わない）、§2.1 |
| `LINKS-013` | TASK の x-plan は、値が PLAN の ID の形の文字列なら、x-phase がなくても、ほかの拡張のフィールド（x-risk）が誤っていても、PLAN へ入る x-plan の関係になる | — | 11 §3.1（x-plan の値の形だけで決まる） |
| `MS-AFTER-MISSING-001` | relations.after の ID の MS ファイルがなければ MS-AFTER-MISSING になる | `MS-AFTER-MISSING` | 06 §5 |
| `MS-AFTER-MISSING-002` | after の参照先が、slug のある MS、読めない MS ファイルとして存在すれば MS-AFTER-MISSING にならない | `MS-AFTER-MISSING`、`EXT-YAML-INVALID` | 06 §5、07 §1、§2（止まったファイルも参照先として数える） |
| `MS-DONE-001` | done の MS に仕える PLAN の最後の段階に通過の記録がなければ、仕える PLAN のどれか1つでも MS-DONE になる | `MS-DONE` | 06 §6、07 §2（通過の記録がある段階） |
| `MS-DONE-002` | 最後の段階に passed のキーがあれば（by の欠けでも）通過の記録があり、cancelled の PLAN、値を使えない PLAN、仕える PLAN のない MS、done でない MS は MS-DONE にならない | `MS-DONE`、`PLAN-PASS-BY`、`PLAN-SCHEMA` | 06 §6、07 §2 |
| `MS-ORDER-CYCLE-001` | after の循環（自分自身への辺を含む）に入る MS すべてに MS-ORDER-CYCLE を返し、循環へ入るだけの MS には返さない | `MS-ORDER-CYCLE` | 06 §5 |
| `MS-ORDER-CYCLE-002` | 循環のない after の鎖と、値を使えない MS の after を通る循環は MS-ORDER-CYCLE にならない | `MS-ORDER-CYCLE` | 06 §5（値を使える MS の after を辺とする） |
| `MS-ORDER-TARGET-001` | 先行の MS の target の期間の始まりが、後続の MS の target の期間の終わりより後なら、後続の MS に MS-ORDER-TARGET（warning）を返す | `MS-ORDER-TARGET` | 06 §3（期間）、§5 |
| `MS-ORDER-TARGET-002` | 先行の期間の始まりと後続の期間の終わりが同じ日、先行に target がない場合は MS-ORDER-TARGET にならない | `MS-ORDER-TARGET` | 06 §3、§5（両方の target が合う場合だけ判定する） |
| `MS-SCHEMA-001` | MS のフロントマターの違反（必須の欠け、未知のキー、語彙、after の字句と重複、120字を超える title、空の target_label、related の字句）、H1 の不一致と2つ目の H1、id とファイル名の不一致は MS-SCHEMA で、H1 の不一致だけなら値を使える | `MS-SCHEMA`、`MS-AFTER-MISSING` | 06 §2、§5、02 §4.1、§5.1 |
| `MS-SCHEMA-002` | H1 の前の空行、120字の title、target_label、空の relations の配列、関連の4種の ID、x- のフィールドは MS-SCHEMA にならない | `MS-SCHEMA` | 06 §2、ms-frontmatter.schema.json |
| `MS-TARGET-FORMAT-001` | target が5つの形に合わないか範囲の外（0000、2027-13、2027-02-30、閏日でない2月29日、Q5、H3、FY、桁の誤り）なら MS-TARGET-FORMAT で、値を使える MS のまま target だけを使わない（MS-ORDER-TARGET を判定しない） | `MS-TARGET-FORMAT`、`MS-AFTER-MISSING`、`MS-ORDER-TARGET` | 06 §2、§3、§5 |
| `MS-TARGET-FORMAT-002` | 閏日、範囲の端の日、四半期、半期、年、月、引用符のない 2027 は MS-TARGET-FORMAT にならない | `MS-TARGET-FORMAT` | 06 §3、01 §5（スカラーは文字列） |
| `MS-TRANSITION-001` | 基準版から許さない MS の遷移（planned→done、active→planned、done→active、cancelled→planned、名前を変えた planned→done）は MS-TRANSITION になる | `MS-TRANSITION` | 06 §4、ms-frontmatter.schema.json の transitions |
| `MS-TRANSITION-002` | 許す遷移、基準版に2つある ID、基準版で読めない MS、基準版で語彙にない status、新しい MS、値を使えない今の MS は MS-TRANSITION にならない | `MS-TRANSITION` | 06 §4、§5（値を使う） |
| `NOTE-ABANDONED-001` | status: abandoned で abandoned_reason がなければ NOTE-ABANDONED で、値を使える note として NOTE-SECTIONS も判定する | `NOTE-ABANDONED`、`NOTE-SECTIONS` | 02 §4、§4.1、§1 |
| `NOTE-ABANDONED-002` | abandoned_reason のある abandoned、abandoned_reason のある open は NOTE-ABANDONED にならない | `NOTE-ABANDONED` | 02 §4、note-frontmatter.schema.json の allOf |
| `NOTE-ARCHIVE-READY-001` | concluded で、蒸留先がすべて終わりの状態か、蒸留先がなく no_decision_reason があれば NOTE-ARCHIVE-READY（info）で、状態は passed のまま | `NOTE-ARCHIVE-READY` | 02 §8.2、01 §6.1（info は状態を変えない） |
| `NOTE-ARCHIVE-READY-002` | 蒸留先に proposed の ADR がある concluded、NOTE-CONCLUDED を返す concluded、open は NOTE-ARCHIVE-READY にならない | `NOTE-ARCHIVE-READY`、`NOTE-CONCLUDED` | 02 §8.2 |
| `NOTE-ARCHIVED-001` | archived の蒸留先に、accepted・rejected・superseded でない ADR があれば NOTE-ARCHIVED になる | `NOTE-ARCHIVED` | 02 §8.2、schemas の adrTerminalStatuses |
| `NOTE-ARCHIVED-002` | 蒸留先がすべて accepted・rejected・superseded の archived と、蒸留先がなく no_decision_reason のある archived は NOTE-ARCHIVED にならない | `NOTE-ARCHIVED` | 02 §8.2 |
| `NOTE-ATTACH-LIMIT-001` | 1 MiB を超える添付のファイルは、そのファイルのパスで NOTE-ATTACH-LIMIT になる | `NOTE-ATTACH-LIMIT` | 02 §7 |
| `NOTE-ATTACH-LIMIT-002` | ちょうど 1 MiB のファイル5つと1バイトのファイル（合計 5,242,881 バイト）は、添付のディレクトリのパスで NOTE-ATTACH-LIMIT になる | `NOTE-ATTACH-LIMIT` | 02 §7（合計 5 MiB、ファイルは超えた場合だけ） |
| `NOTE-ATTACH-LIMIT-003` | ちょうど 1 MiB のファイル5つ（合計ちょうど 5 MiB）は NOTE-ATTACH-LIMIT にならない | `NOTE-ATTACH-LIMIT` | 02 §7（超えた場合だけ） |
| `NOTE-ATTACH-ORPHAN-001` | 同じ ID の note ファイルのない添付のディレクトリは NOTE-ATTACH-ORPHAN で、中の UNUSED は行わず、TYPE は行う | `NOTE-ATTACH-ORPHAN`、`NOTE-ATTACH-UNUSED`、`NOTE-ATTACH-TYPE` | 02 §7 |
| `NOTE-ATTACH-ORPHAN-002` | slug のある note ファイル、読めない note ファイルがあれば添付のディレクトリは ORPHAN でなく、読めた note がなければ UNUSED も行わない | `NOTE-ATTACH-ORPHAN`、`NOTE-ATTACH-UNUSED`、`EXT-YAML-INVALID` | 02 §7、§2（ID はファイル名） |
| `NOTE-ATTACH-TYPE-001` | 許さない拡張子、大文字の拡張子、拡張子のないファイル、シンボリックリンクは NOTE-ATTACH-TYPE になる | `NOTE-ATTACH-TYPE` | 02 §7 |
| `NOTE-ATTACH-TYPE-002` | 8種の拡張子の添付と、入れ子のディレクトリの中の添付は NOTE-ATTACH-TYPE にならない | `NOTE-ATTACH-TYPE` | 02 §7、note-frontmatter.schema.json の attachments |
| `NOTE-ATTACH-UNUSED-001` | 本文に名前（.spec/notes/ からの相対パス）が現れない添付のファイルは、入れ子の中もフロントマターにだけある場合も NOTE-ATTACH-UNUSED になる | `NOTE-ATTACH-UNUSED` | 02 §7、§1（本文） |
| `NOTE-ATTACH-UNUSED-002` | コードブロックの中、./ を前に付けた部分文字列、同じ ID の別の note、値を使えない note の本文に現れる添付は NOTE-ATTACH-UNUSED にならない | `NOTE-ATTACH-UNUSED`、`EXT-ID-DUPLICATE`、`NOTE-SCHEMA` | 02 §7（読めた note の本文、コードブロックの中も探す） |
| `NOTE-CONCLUDED-001` | concluded と archived で、結論の節がない・空・H3・別の名前、または蒸留先も no_decision_reason もなければ NOTE-CONCLUDED になる（形の誤った x-derived-from は蒸留先にならない） | `NOTE-CONCLUDED`、`NOTE-SECTIONS`、`ADR-DERIVED-FROM-INVALID` | 02 §5.3（結論は NOTE-CONCLUDED）、§8.2、§10.1、§1（空行、蒸留先） |
| `NOTE-CONCLUDED-002` | 結論があり no_decision_reason か蒸留先のある concluded は NOTE-CONCLUDED にならない（結論の空行の後の1行でよい） | `NOTE-CONCLUDED`、`NOTE-ARCHIVE-READY` | 02 §8.2、§5.3 |
| `NOTE-FACT-EVIDENCE-001` | 根拠の種類と参照のない [FACT] の行は、行ごとに NOTE-FACT-EVIDENCE（行番号つき）になり、値を使えない note でも判定する | `NOTE-FACT-EVIDENCE`、`NOTE-SCHEMA` | 02 §6.2、§1（行番号）、§8 の表、01 §6.1 |
| `NOTE-FACT-EVIDENCE-002` | 実測・コード・出典の参照を持つ [FACT]（全角のコロン、括弧、リンク、字下げ）、[FACT] でないタグ、コードブロックの中は NOTE-FACT-EVIDENCE にならない | `NOTE-FACT-EVIDENCE` | 02 §6.1、§6.2、note-frontmatter.schema.json の factEvidence |
| `NOTE-FILE-UNKNOWN-001` | .spec/notes/ の直下の、note でも添付のディレクトリでもないエントリ（シンボリックリンクを含む）は NOTE-FILE-UNKNOWN で、note として数えない | `NOTE-FILE-UNKNOWN`、`NOTE-REF-MISSING` | 02 §2、§8.3 |
| `NOTE-FILE-UNKNOWN-002` | 日本語の slug、4桁の ID、slug の中の . は note ファイルの名前に合い、NOTE-001 は添付のディレクトリである | `NOTE-FILE-UNKNOWN` | 02 §2（noteFilePattern、attachmentDirPattern） |
| `NOTE-FOLLOWS-CYCLE-001` | follows の循環（自分自身への辺を含む）に入る note すべてに NOTE-FOLLOWS-CYCLE を返し、循環へ入るだけの note には返さない | `NOTE-FOLLOWS-CYCLE` | 02 §8.3 |
| `NOTE-FOLLOWS-CYCLE-002` | 循環のない follows の鎖と、値を使えない note の follows を通る循環は NOTE-FOLLOWS-CYCLE にならない | `NOTE-FOLLOWS-CYCLE` | 02 §8.3（値を使える note の follows を辺とする） |
| `NOTE-QUESTION-001` | question が201字、空白だけ、全角の空白だけ、改行を含む、空文字列なら NOTE-QUESTION で、値を使える note として NOTE-SECTIONS も判定する | `NOTE-QUESTION`、`NOTE-SECTIONS` | 02 §4、§4.1、§1（値を使える note）、01 §10（Python の re） |
| `NOTE-QUESTION-002` | question がちょうど200字、前後に空白のある文は NOTE-QUESTION にならない | `NOTE-QUESTION` | 02 §4（1〜200コードポイント） |
| `NOTE-REF-MISSING-001` | analyzes の Core の文書、follows の note、ADR の x-derived-from の note がなければ NOTE-REF-MISSING になる | `NOTE-REF-MISSING` | 02 §8.3、§10.1 |
| `NOTE-REF-MISSING-002` | 参照先が ADR・TASK・REQ・TECH、読めない note ファイル、大きすぎる note ファイルとして存在すれば NOTE-REF-MISSING にならない | `NOTE-REF-MISSING`、`EXT-YAML-INVALID`、`EXT-DOC-TOO-LARGE` | 02 §2、§3（止まった note も参照先として数える）、§8.3、§10.1 |
| `NOTE-SCHEMA-001` | フロントマターのスキーマの違反（必須の欠け、未知のキー、語彙、関係の型、question の欠け、abandoned_reason の空など）は NOTE-SCHEMA で、値を使う規則を行わない | `NOTE-SCHEMA`、`NOTE-QUESTION`、`NOTE-ABANDONED`、`NOTE-SECTIONS` | 02 §4、§4.1（x-diagnostic のないサブスキーマは NOTE-SCHEMA）、§1（値を使える note）、§8 の表 |
| `NOTE-SCHEMA-002` | H1 の不一致・欠け・2つ以上、id とファイル名の不一致は NOTE-SCHEMA で、値を使える note のまま NOTE-SECTIONS も判定する | `NOTE-SCHEMA`、`NOTE-SECTIONS` | 02 §5.1、§1（§5.1 は値を使えるかに影響しない）、§5.3 |
| `NOTE-SCHEMA-003` | H1 の前の空行（空白とタブだけの行を含む）、コードブロックの中の # の行、120字の title、任意のフィールド、x- の入れ子は NOTE-SCHEMA にならない | `NOTE-SCHEMA` | 02 §4、§5.1、§1（空行、コードブロックの外）、§6.1 |
| `NOTE-SCHEMA-004` | spike の値が sandbox/<名前> の字句に合わない（末尾の /、. と ..、sandbox だけ、./ で始まる、2階層、空白、/ で始まる）note は NOTE-SCHEMA で、値を使えないので SPIKE-NOTE が残る | `NOTE-SCHEMA`、`SPIKE-NOTE` | 02 §4、05 §1、note-frontmatter.schema.json の spike |
| `NOTE-SCHEMA-005` | spike の値の sandbox/..x、sandbox/.hidden、sandbox/日本語 は字句に合う | `NOTE-SCHEMA` | 05 §1、note-frontmatter.schema.json の spike |
| `NOTE-SECTIONS-001` | 必須の節の欠け、名前の不一致、水準の誤り、[OPTION] が1行だけ（コードブロックの中と別の節は数えない）、コードブロックの中の見出しは NOTE-SECTIONS になる | `NOTE-SECTIONS` | 02 §5.2、§5.3、§6.1、§6.2 |
| `NOTE-SECTIONS-002` | 条件を満たす同じ名前の節が1つあればよく、閉じの # の並び、3つの空白の字下げ、H3 の節、順序の違い、OPTION のない architecture の選択肢と評価は通る | `NOTE-SECTIONS` | 02 §5.2、§5.3（節の順序と入れ子は検査しない） |
| `NOTE-SIZE-001` | 20,001字か601行（最後の行が LF で終わらない場合を含む）の note は NOTE-SIZE で、値を使えない note も判定する | `NOTE-SIZE`、`NOTE-SCHEMA` | 02 §10.3（数え方）、§8 の表 |
| `NOTE-SIZE-002` | ちょうど20,000字、ちょうど600行（最後の行が LF で終わらない場合を含む）、LF に直して20,000字の CRLF の note は NOTE-SIZE にならない | `NOTE-SIZE` | 02 §10.3（超えた場合だけ、LF に正規化） |
| `NOTE-SIZE-003` | 設定の note.lines: 40 を使い、chars は値ごとの既定（20,000）を使う | `NOTE-SIZE` | 01 §8（値ごとの既定）、02 §10.3 |
| `NOTE-TRANSITION-001` | 基準版（HEAD）から許さない遷移（concluded→open、archived→concluded、abandoned→open、open→archived、名前を変えた concluded→open）は NOTE-TRANSITION になる | `NOTE-TRANSITION` | 02 §8.1（表、slug が異なってもよい）、01 §9、§8.2 |
| `NOTE-TRANSITION-002` | 許す遷移、基準版に2つある ID、基準版で読めない note、基準版で語彙にない status、基準版にない note、値を使えない今の note は NOTE-TRANSITION にならない | `NOTE-TRANSITION` | 02 §8.1、§8 の表（値を使う） |
| `NOTE-TRANSITION-003` | 日本語のファイル名の note と ADR も基準版から読む（git ls-tree -z） | `NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §9（-z）、02 §8.1、§10.2 |
| `NOTE-TRANSITION-004` | ワークスペースがリポジトリのルートの下にあっても、基準版の note と ADR を読み、パスはワークスペースのルートからの相対で返す | `NOTE-TRANSITION`、`ADR-ACCEPT-TAGS` | 01 §2（結果のパス）、§9（パスをリポジトリのルートからの相対に直す）、02 §8.1 |
| `NOTE-TRANSITION-005` | --base を指定しなければ HEAD が基準版なので、HEAD のコミットで open に戻した note は NOTE-TRANSITION にならない | `NOTE-TRANSITION` | 01 §9（既定は HEAD）、03 §6 |
| `PASS-001` | 妥当な note が2つあり、基準版のコミットの後に変更がなければ、診断なしで passed になる | — | 01 §6.1、§6.2、02 §5.3、§9.2 |
| `PASS-002` | 全種類の note、添付、根拠のある [FACT]、蒸留先の ADR、TASK、妥当な設定がそろった作業ツリーは、診断なしで passed になる | — | 01 §6.1、§8、02 §4〜§10 |
| `PASS-003` | Git のリポジトリの外でも、妥当な note は診断なしで passed になる | — | 01 §9（Git の外の基準版は空） |
| `PLAN-CHECK-CHANGED-001` | active の PLAN の今の段階か通過の記録がある段階の TASK に検査の変更が当たるか、それらの段階の exit が変われば PLAN-CHECK-CHANGED（warning）になる | `PLAN-CHECK-CHANGED` | 08 §6.2、§7 |
| `PLAN-CHECK-CHANGED-002` | 後の段階の TASK と exit、active でない PLAN、重ならない changes、基準版にない PLAN、基準版で値を使えない PLAN と2つある PLAN は PLAN-CHECK-CHANGED にならない | `PLAN-CHECK-CHANGED` | 08 §6.2、§7 |
| `PLAN-CHECK-CHANGED-003` | --base HEAD~1 を指定すると、そのコミットからのコミット済みの変更と exit の変更を PLAN-CHECK-CHANGED にする | `PLAN-CHECK-CHANGED` | 08 §6.2（--base）、01 §9 |
| `PLAN-CHECK-CHANGED-004` | --base を指定しなければ HEAD が基準版なので、コミット済みの変更は PLAN-CHECK-CHANGED にならない | `PLAN-CHECK-CHANGED` | 08 §6.2（既定は HEAD）、01 §9 |
| `PLAN-CHECK-CHANGED-005` | 解決できない --base では PLAN-CHECK-CHANGED を判定しない | `PLAN-CHECK-CHANGED`、`EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 08 §7（基準版）、01 §9 |
| `PLAN-CHECK-CHANGED-006` | Core の check が failed なら、TASK に当たる検査の変更は判定せず、exit の変更だけを PLAN-CHECK-CHANGED にする | `PLAN-CHECK-CHANGED`、`EXT-CORE-CHECK-FAILED` | 08 §7（Core の文書を読めない場合） |
| `PLAN-CHECK-CHANGED-007` | ステージして作業ツリーで戻した検査の変更だけがある場合も、lint は PLAN-CHECK-CHANGED を返す | `PLAN-CHECK-CHANGED` | 08 §2.3、§6.2、§7、03 §2（stage） |
| `PLAN-CHECK-CHANGED-008` | 段階の ID を変えるか、通過していない最後の段階を消せば PLAN-CHECK-CHANGED になり、段階を足すだけの PLAN、新しい PLAN、通過を記録しただけの PLAN はならない | `PLAN-CHECK-CHANGED` | 08 §6.2、§7 |
| `PLAN-CHECK-CHANGED-009` | 承認済みの REQ の tests の付け替えで、基準版の試験だけを変えた場合も PLAN-CHECK-CHANGED になる | `PLAN-CHECK-CHANGED` | 08 §6.1、§7 |
| `PLAN-CHECK-CHANGED-010` | TASK に当たる exit が変わった PLAN（ID を変えて弱めた PLAN、弱い今の段階へ移した PLAN）は PLAN-CHECK-CHANGED になり、exit が同じ段階へ移した PLAN、移した元の PLAN、後の段階へ移した PLAN、draft の PLAN はならない | `PLAN-CHECK-CHANGED` | 08 §6.2 の3、§7 |
| `PLAN-CHECK-CHANGED-011` | Core の check が failed なら、TASK を弱い段階へ移しただけの PLAN は判定できないので PLAN-CHECK-CHANGED にせず、段階の ID が消えた PLAN だけを知らせる | `PLAN-CHECK-CHANGED`、`EXT-CORE-CHECK-FAILED` | 08 §6.2、§7（Core の文書を読めない場合） |
| `PLAN-CHECK-CHANGED-012` | 弱い段階へ移した TASK が TASK-EXT-INVALID でも PLAN-CHECK-CHANGED になる | `PLAN-CHECK-CHANGED`、`TASK-EXT-INVALID` | 08 §2.1、§6.2 の3、§7 |
| `PLAN-CHECK-CHANGED-013` | 検査を変える変更の中で TASK の changes から検査のパスを外しても PLAN-CHECK-CHANGED になり、どちらの版の範囲にも入らない TASK と範囲の重ならない新しい TASK の PLAN はならない | `PLAN-CHECK-CHANGED` | 08 §6.2、§7 |
| `PLAN-CHECK-CHANGED-014` | TASK が満たす承認済みの REQ の試験の変更は、changes に書いていなくても、addresses を同じ変更で外しても PLAN-CHECK-CHANGED になり、満たさない REQ の試験、draft の REQ の試験、検査でない implements の変更ではならない | `PLAN-CHECK-CHANGED` | 08 §6.2（当たる、の2）、§7 |
| `PLAN-CHECK-CHANGED-015` | 基準版で active の PLAN を、同じ変更の中で done か cancelled にしながら、通過した段階、通過を記録した段階、今の段階の exit を変えれば PLAN-CHECK-CHANGED になる | `PLAN-CHECK-CHANGED` | 08 §7（基準版の status が active） |
| `PLAN-CHECK-CHANGED-016` | 基準版で active の PLAN を done にしながら、その TASK が満たす REQ の試験を変えれば PLAN-CHECK-CHANGED になる。done の PLAN なので、通過した段階の TASK が open でも PLAN-REGRESSION は出ない | `PLAN-CHECK-CHANGED`、`PLAN-REGRESSION` | 08 §7（PLAN-REGRESSION は active だけ） |
| `PLAN-CHECK-CHANGED-017` | 基準版も done の PLAN、基準版が draft で cancelled にした PLAN、基準版で値を使えない PLAN を done にした場合は、exit を変えても PLAN-CHECK-CHANGED にならず、active の PLAN の通過を記録して done にしただけでもならない | `PLAN-CHECK-CHANGED` | 08 §7、§6.2（基準版の PLAN） |
| `PLAN-CHECK-CHANGED-018` | --base のコミットで active の PLAN を、後のコミットで exit を変えて done にしていれば、plan status でも PLAN-CHECK-CHANGED を返し、段階の exitChanged が true になる | `PLAN-CHECK-CHANGED` | 08 §7、§8.1 |
| `PLAN-DONE-001` | status が done で通過の記録のない段階があれば PLAN-DONE になる | `PLAN-DONE` | 07 §7 |
| `PLAN-DONE-002` | すべての段階に通過の記録（by の欠けを含む）がある done、通過していない段階のある active は PLAN-DONE にならない | `PLAN-DONE`、`PLAN-PASS-BY` | 07 §2、§7 |
| `PLAN-EXIT-REF-001` | 通過の条件の参照先（tasks と verify の TASK、spec の Core の文書、phase の PLAN と段階）がなければ PLAN-EXIT-REF になる | `PLAN-EXIT-REF` | 07 §3.1、§7 |
| `PLAN-EXIT-REF-002` | 値を使えない PLAN と読めない PLAN の段階は判定せず、同じ ID の PLAN のどれかにある段階と自分の段階は参照先があるので PLAN-EXIT-REF にならない | `PLAN-EXIT-REF`、`PLAN-SCHEMA`、`EXT-YAML-INVALID`、`EXT-ID-DUPLICATE` | 07 §1、§7 |
| `PLAN-NEW-001` | PLAN がなければ .spec/plans/ を作って PLAN-001 を書き、--single-phase なら題が 実装と検証 の段階を1つ持つ（Core を呼び出さないので、Core を起動できなくてもよい） | `EXT-CORE-UNAVAILABLE`、`EXT-WRITE-REFUSED`、`EXT-TARGET-UNAVAILABLE` | 09 §5.1〜§5.4 |
| `PLAN-NEW-002` | --phase と --serves は、引数の順に並べ、段階の ID を P1、P2、… とする（値を使えない MS と、slug の付いた名前の MS も、ファイルがあればよい） | `EXT-TARGET-UNAVAILABLE` | 09 §5.1 の2、§5.3、07 §1 |
| `PLAN-NEW-003` | 番号は、欠けた番号を埋めずに最も大きいものに1を足し、PLAN ファイルの名前の形に合うディレクトリも数える | — | 09 §5.2（種類によらない） |
| `PLAN-NEW-004` | PLAN ファイルの名前の形に合うシンボリックリンク（先がない）と、slug の付いた名前も番号に数える | — | 09 §5.2（種類によらない） |
| `PLAN-NEW-005` | PLAN-999 の次は、0を足さずに PLAN-1000 になる | — | 09 §5.2（3桁に満たなければ0を足す） |
| `PLAN-NEW-006` | 番号は文字列でなく整数として比べるので、PLAN-999 と PLAN-1000 があれば PLAN-1001 になる | — | 09 §5.2（10進の整数） |
| `PLAN-NEW-007` | PLAN-0009 の次は PLAN-010 で、2桁の番号、拡張子のない名前、.MD の名前、slug の空の名前、MS の番号は数えない | — | 09 §5.2、07 §1 |
| `PLAN-NEW-008` | 題の二重引用符とバックスラッシュは、フロントマターでは置き換えて引用符で囲み、H1 には置き換えずに書く（段階の題も同じ） | — | 09 §5.3 |
| `PLAN-NEW-009` | 題の前後の空白（タブ、改行、全角の空白）は除いてから検査して書き、除いた後が120字の題と、120字を超える段階の題は誤りにならない | — | 09 §2（前後の空白を除いた後）、§5.3、plan-frontmatter.schema.json |
| `PLAN-NEW-010` | --title と --phase の値は、-- で始まっていても、ほかのオプションの名前と同じでも、そのまま値とする | — | 09 §2（自由な文を取るオプション） |
| `PLAN-NEW-011` | 題の、参照先のあるリンクとインラインのコードの中のリンクと、段階の題（本文に出ない）の切れたリンクは書ける | `LINK-BROKEN`、`EXT-WRITE-REFUSED` | 09 §5.3（本文の LINK-BROKEN）、02 §6.1、§9.1 |
| `PLAN-NEW-012` | YAML と Markdown で意味を持つ文字だけの題も、引用符で囲むので、読み直した題が引数と等しくなる | — | 09 §5.3 |
| `PLAN-NEW-013` | Git のリポジトリの外の、下位のディレクトリから起動しても、ワークスペースのルートの下に PLAN を書く | `EXT-GIT-UNAVAILABLE` | 01 §2、09 §5.1 |
| `PLAN-NEW-014` | 番号が0の PLAN だけがあれば、次は PLAN-001 になる | — | 09 §5.2 |
| `PLAN-NEW-015` | 題の、新しく作る PLAN 自身と、書くために作る .spec/plans/ へのリンクは、書いた後の状態で参照先があるので書ける | `LINK-BROKEN`、`EXT-WRITE-REFUSED` | 09 §5.3、§4.4 の5（書いた後の状態で判定する）、02 §9.1 |
| `PLAN-NEXT-001` | plan next は、今の段階の open の TASK のうち、requires の TASK がすべて done のもの（PLAN の外の TASK と、TASK でない参照は数え方が違う）を id の順に返し、先行が open か cancelled の TASK、ほかの段階の TASK、TASK-EXT-INVALID の TASK は入れない。今の段階の残りの TASK は、理由を付けて otherTasks に並べる | — | 08 §1、§8.2 |
| `PLAN-NEXT-002` | plan next は、すべての段階に通過の記録があれば currentPhase が null、nextTasks が空で、理由が all-phases-passed の passed になる | — | 08 §8.2 |
| `PLAN-NEXT-003` | draft の PLAN では、今の段階を返すが nextTasks と otherTasks は空で、理由は plan-not-active になる | — | 08 §8.2、07 §1（slug のあるファイル名） |
| `PLAN-NEXT-004` | cancelled の PLAN では、今の段階を返すが nextTasks と otherTasks は空で、理由は plan-not-active になる | — | 08 §8.2、07 §1（slug のあるファイル名） |
| `PLAN-NEXT-005` | --workspace のワークスペースの PLAN を対象にし、パスはそのワークスペースのルートからの相対で返す | — | 08 §1 の1、01 §2 |
| `PLAN-NEXT-006` | Core の check が通過しなければ、plan next は failed、終了コード1になり、理由は core-check-failed で、nextTasks と otherTasks は空、今の段階は返す | `EXT-CORE-CHECK-FAILED` | 08 §1 の4、§8.2（nextTasksReason の core-check-failed） |
| `PLAN-NEXT-007` | 解決できない --base では Core の check も失敗するので、plan next は failed、終了コード1になり、理由は core-check-failed になる | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 08 §1 の4、§8.2、01 §9 |
| `PLAN-NEXT-008` | Core の check の失敗と draft の PLAN の両方に当たれば、理由は先にある core-check-failed になる | — | 08 §8.2（最初に当たるもの） |
| `PLAN-NEXT-009` | Core の check の失敗と、すべての段階の通過の両方に当たれば、理由は先にある core-check-failed になり、今の段階は null になる | — | 08 §8.2（最初に当たるもの） |
| `PLAN-NEXT-010` | すべての段階を通過した done の PLAN では、理由は all-phases-passed より先にある plan-not-active になる | — | 08 §8.2（最初に当たるもの） |
| `PLAN-NEXT-011` | 今の段階の TASK が0件なら、ほかの段階に TASK があっても理由は no-tasks で、otherTasks は空になる | — | 08 §8.2（nextTasksReason、otherTasks） |
| `PLAN-NEXT-012` | 今の段階の TASK が0件なら、段階に結び付けられない TASK だけがあっても理由は no-tasks で、それらを otherTasks に並べる。lint の error があっても passed、終了コード0のままになる | `PLAN-PHASE-UNKNOWN`、`TASK-EXT-INVALID` | 08 §1 の4（lint のほかの error）、§2.1、§8.2 |
| `PLAN-NEXT-013` | 今の段階の TASK がすべて done なら、後の段階に open の TASK と結び付けられない TASK があっても、理由は tasks-done になる | `TASK-EXT-INVALID` | 08 §2.1（加える段階）、§8.2（tasks-done） |
| `PLAN-NEXT-014` | 今の段階の TASK が done と cancelled だけなら、理由は tasks-closed になる | — | 08 §8.2（tasks-closed の取りやめ） |
| `PLAN-NEXT-015` | 今の段階の TASK がすべて done でも、PLAN にない段階を指す TASK があれば、それが open でも done でも、理由は tasks-closed になる | `PLAN-PHASE-UNKNOWN` | 08 §2.1、§8.2（tasks-closed の結び付けられないもの） |
| `PLAN-NEXT-016` | 今の段階の TASK がすべて done でも、今の段階を指す拡張のフィールドに誤りのある TASK があれば、理由は tasks-closed になる | `TASK-EXT-INVALID` | 08 §2.1、§8.2（tasks-closed の結び付けられないもの） |
| `PLAN-NEXT-017` | open の TASK がすべて先行する TASK を待っていれば、理由は tasks-waiting になる。requires には done のものと TASK でない参照を入れず、open と cancelled を ID のコードポイントの順（TASK-1000 は TASK-999 より前）に並べる | — | 08 §8.2（tasks-waiting、requires）、01 §1（コードポイント） |
| `PLAN-NEXT-018` | nextTasks が空でなければ理由は null で、ほかの TASK を5つの reason で otherTasks に、パスでなく id の順に並べる。結び付けられない TASK は、拡張のフィールドの誤りを PLAN にない段階より先に、どちらも status より先に見て、後の段階を指す誤りのある TASK と、ほかの PLAN の TASK は入れない。requires-open でない TASK の requires は空になる | `PLAN-PHASE-UNKNOWN`、`TASK-EXT-INVALID` | 08 §2.1、§8.2（otherTasks の reason の順、並び） |
| `PLAN-NEXT-019` | Core の check が通過せず、対象の PLAN もなければ、failed でなく error、終了コード3になり、理由は null、otherTasks は空になる | `EXT-CORE-CHECK-FAILED`、`EXT-PLAN-UNAVAILABLE` | 08 §1 の3と4、§8.2（error のとき） |
| `PLAN-ORDER-001` | requires の先行の TASK が、同じ PLAN の後の段階にあれば PLAN-ORDER になる | `PLAN-ORDER` | 07 §7 |
| `PLAN-ORDER-002` | 前か同じ段階の先行、別の PLAN の先行、段階が PLAN にない先行、TASK-EXT-INVALID の先行、値を使える PLAN がちょうど1つでない場合は PLAN-ORDER にならない | `PLAN-ORDER`、`PLAN-PHASE-UNKNOWN`、`TASK-EXT-INVALID`、`EXT-ID-DUPLICATE` | 07 §7（B の文書がない場合は Core が SPEC-RELATION-MISSING-001 で止めるので fixture にしない） |
| `PLAN-PASS-BY-001` | 通過の記録の by の欠け・空、commit の大文字・桁の誤りは PLAN-PASS-BY で、値を使える PLAN のまま（commit と by の両方の欠けは PLAN-SCHEMA も） | `PLAN-PASS-BY`、`PLAN-SCHEMA`、`PLAN-SERVES-MISSING` | 07 §2、§3.3（x-diagnostic） |
| `PLAN-PASS-CHECK-001` | 検査をいったん緩めて元へ戻し、始まりとの差がなくなっても、間のコミットを1つずつ見て check-change に並べる | — | 10 §3.3 の1 |
| `PLAN-PASS-CHECK-002` | PLAN を active にするコミットの中の検査の変更も、check-change に並べる | — | 10 §3.3（S が X なら X 自身も加える） |
| `PLAN-PASS-CHECK-003` | PLAN を active にする前の、下書きの間の検査の変更は並べない | — | 10 §3.1、§3.3 |
| `PLAN-PASS-CHECK-004` | 下書きの間に検査を緩めて採った verify の記録を使えば、active にする前に検査を戻していても、記録のコミットとの差を check-change に並べる | — | 10 §3.3 の3 |
| `PLAN-PASS-CHECK-005` | exit に quality がなく TASK が Q0 でも、レビューの集まっている証拠（計画で required でないものを含む）の subjectCommit との差を check-change に並べる | — | 10 §3.3 の3（証拠） |
| `PLAN-PASS-CHECK-006` | 使わない記録（current_gate でない、dirty、古い、壊れた verify の記録と、ハッシュ値の合わない証拠と古い証拠、tasks の ids だけが指す TASK の記録）のコミットとの差は並べない | — | 10 §3.3 の3、08 §3.1、§3.2、§5.1 |
| `PLAN-PASS-CHECK-007` | 段階の外の TASK でも、exit の verify の ids が指していれば、その新しい記録のコミットとの差を並べる | — | 10 §3.3 の3（verify の ids） |
| `PLAN-PASS-CHECK-008` | 新しい verify の記録は、結果が failed でも、exit に verify がなくても、コミットとの差を並べる | — | 10 §3.3 の3（結果によらない） |
| `PLAN-PASS-CHECK-009` | 承認済みの REQ の tests を、前からある甘い試験へ付け替えるか、TECH の tests の covers を変えれば、試験のファイルを変えなくても、その文書のパスを check-change に並べる | — | 10 §3.3（tests の値が変わった文書） |
| `PLAN-PASS-CHECK-010` | 前からある試験を使う承認済みの REQ を新しく足す、題や本文だけを変える、draft のまま tests を変える、tests を変えずに承認する、tests の書き方だけを変える、文書を移す、tests のない REQ の本文を変えるのは、どれも検査の変更にしない | — | 10 §3.3（両方の版にあり、どちらかが approved で、tests が違うものだけ） |
| `PLAN-PASS-CHECK-011` | 新しく足した承認済みの REQ の試験も新しく足せば、C の版で保護されるので、試験のファイルだけを並べ、REQ の文書は並べない | — | 10 §3.3（保護するパスは C の版も見る） |
| `PLAN-PASS-CHECK-012` | tests の付け替えを戻しても、付け替えていたコミットで採った記録を使えば、その版との差で REQ の文書を並べる | — | 10 §3.3（tests の値を R の版とも比べる） |
| `PLAN-PASS-CHECK-013` | 始まりで approved の REQ を tests を消して outdated にした場合と、draft の REQ の tests を変えて承認した場合は、どちらかの版が approved なので並べる | — | 10 §3.3（どちらかの status が approved） |
| `PLAN-PASS-CHECK-014` | PLAN を active にするコミットの中の tests の付け替えは、そのコミットの第1親の版と比べて並べる | — | 10 §3.3（S が X なら、X の第1親の版も） |
| `PLAN-PASS-CHECK-015` | 始まりの版の設定だけが保護するパスも、保護を外した後の変更を並べる | — | 10 §3.3（保護するパスは S の版も見る） |
| `PLAN-PASS-CHECK-016` | 対象のコミットの版の設定だけが保護するパスも、保護する前の変更を並べる | — | 10 §3.3（保護するパスは C の版も見る） |
| `PLAN-PASS-CHECK-017` | PLAN を active にするコミットで保護を外しても、その第1親の版で保護されているパスの変更を並べる | — | 10 §3.3（保護するパスは X の第1親の版も見る） |
| `PLAN-PASS-CHECK-018` | 使った記録のコミットの版の設定だけが保護するパスも、そのコミットとの差に現れれば並べる | — | 10 §3.3（保護するパスは R の版も見る） |
| `PLAN-PASS-CHECK-019` | 始まりと対象のコミットのどちらでも保護されず、途中でだけ保護されていたパスの変更は並べず、設定のファイルだけを並べる | — | 10 §3.3（見る版）、README の既知の制限 |
| `PLAN-PASS-CHECK-020` | 保護するパスがシンボリックリンクなら、たどった先のファイルの変更を並べる | — | 10 §3.3、08 §2.4（実の位置） |
| `PLAN-PASS-CHECK-021` | 検査のファイルの追加、削除、名前の変更（元と先の両方）、空白と日本語のある名前、.spec/extensions/ の直下のほかの YAML を、コードポイントの順にすべて並べる | — | 10 §3.3（--no-renames、-z）、§5（paths の並び）、08 §6.1 |
| `PLAN-PASS-CHECK-022` | 記録の古さでは除く .spec/journal の下でも、設定が保護していれば並べ、記録の置き場の追加は並べない | — | 10 §3.3（08 §2.3 で除くパスも除かない） |
| `PLAN-PASS-CHECK-023` | 2つ目の段階でも、段階の始まりより前に検査を緩めて採った記録を使えば、その差を並べる | — | 10 §3.3 の3（古い記録のコミット） |
| `PLAN-PASS-CHECK-024` | 承認済みの REQ のファイル名と tests を同時に変えれば、前の tests も見えるように、変える前と後の両方のパスを並べる | — | 10 §3.3（C と比べた版の両方でのパス） |
| `PLAN-PASS-COMMAND-001` | 始まりが X からなら、changeCommands は、X 自身を含む log、X の第1親との diff、使った記録のコミットごとの diff の順に並ぶ。記録のコミットはコミットの ID の順で、2つの TASK に同じものがあっても1回だけ、X の第1親と同じものと対象のコミットと同じものは省く | — | 10 §7（changeCommands の1と2）、§3.3 の2と3 |
| `PLAN-PASS-COMMAND-002` | 始まりが前の段階の通過のコミット S なら、changeCommands は、S..C の log、S との diff、使った記録のコミットごとの diff の順に並び、S と同じ記録のコミットは省く | — | 10 §7（changeCommands の1と2）、§3.1 の1 |
| `PLAN-PASS-COMMAND-003` | X に親がなければ第1親との diff を省き、使った記録のコミットが X 自身なら、それとの diff を並べる | — | 10 §7（changeCommands の1と2。親がない場合）、§3.3 の3 |
| `PLAN-PASS-COMMAND-004` | 日本語、空白、*、[ ]、引用符を含むパスも、paths と同じ文字列のまま、changeCommands の1つの引数にする（パターンに当たるだけの、変えていない a.yml は入らない） | — | 10 §7（changeCommands の <パス>…、--literal-pathspecs） |
| `PLAN-PASS-EXIT-001` | 通過の条件をいったん緩めて元へ戻しても、履歴は3項目になり、exit-change（history）の確認を求める | — | 10 §3.2（履歴）、§5 |
| `PLAN-PASS-EXIT-002` | 始まりの版は active の最初の版で、その前の下書きの条件と、後から draft に戻した間の条件は履歴に入れない | — | 10 §3.1（始まりの版、後の版）、§3.2 |
| `PLAN-PASS-EXIT-003` | done と cancelled にした間の版の条件も履歴に入れる（除くのは draft だけ） | — | 10 §3.1（後の版） |
| `PLAN-PASS-EXIT-004` | 2つ目の段階の条件は、段階の始まりでなく PLAN が active になってからの全部を見るので、前の段階を通過する前の変更も履歴に入れる | — | 10 §3.2（履歴は後の版の全部）、利用者の決定 |
| `PLAN-PASS-EXIT-005` | 途中で足した段階の履歴は、足した版から始まり、1項目だけなら exit-change にしない。ほかの段階の条件の変更も数えない | — | 10 §3.2（段階がない版は飛ばす） |
| `PLAN-PASS-EXIT-006` | 段階を消して同じ条件で戻せば、段階がない版を飛ばして履歴は1項目のままだが、間に置いた段階は消えた段階になる | — | 10 §3.2（消えた段階） |
| `PLAN-PASS-EXIT-007` | 後の段階を消せば removed-phase になり、ids は数字を整数として比べた昇順（P2、P10）で並べる | — | 10 §3.2、§5（causes の ids の並び） |
| `PLAN-PASS-EXIT-008` | 前の段階の通過より前に消えた段階（P3）は数えず、その後に消えた段階（P4）だけを removed-phase にする | — | 10 §3.2（前の通過の前に消えた段階は数えない） |
| `PLAN-PASS-EXIT-009` | 前の段階の通過を記録する変更の中で段階を消しても、始まりのコミットの木の PLAN にあるので removed-phase になる | — | 10 §3.2（S の版） |
| `PLAN-PASS-EXIT-010` | 途中の、値を使えない版（未知のキー）と、同じ ID の PLAN ファイルが2つある版は飛ばし、その条件と段階を数えない | — | 10 §3.1（読めない版は飛ばす）、08 §6.2 |
| `PLAN-PASS-EXIT-011` | exit の書き方（流れの形、引用符、キーの順、コメント）だけの変更と、ほかの段階の exit の変更は、履歴の項目を増やさない | — | 10 §3.2（YAML を文字列として読んだ値） |
| `PLAN-PASS-EXIT-012` | active の PLAN を消して別の ID の PLAN を active で作れば、消えた active の PLAN の ID を plan-replaced に並べる（draft だった PLAN、slug だけを変えた PLAN、残る PLAN は並べない） | — | 10 §3.2（置き換えた PLAN）、§5 |
| `PLAN-PASS-EXIT-013` | 通過の記録を引き継いで PLAN の ID を変えれば、次の段階の始まりは新しい PLAN より前の passed.commit になり、置き換えた PLAN を plan-replaced に並べる | — | 10 §3.2（X が S の祖先でない場合） |
| `PLAN-PASS-EXIT-014` | 置き換えた PLAN は、新しい PLAN の最初の段階を通過した後の段階では繰り返さない | — | 10 §3.2（次の段階では繰り返さない） |
| `PLAN-PASS-EXIT-015` | active になったコミットに親がなければ、置き換えた PLAN はなく、そのコミットで置いた検査のファイルをすべて検査の変更に並べる | — | 10 §3.2、§3.3（--root、X 自身） |
| `PLAN-PASS-EXIT-016` | 始まりのコミットの木の PLAN が値を使えなければ、PLAN が active になった版の段階を代わりに見て、その後に消えた段階を removed-phase にする | — | 10 §3.2（S の版を読めなければ X の版） |
| `PLAN-PASS-EXIT-017` | PLAN のファイルの名前（slug）を変えても、履歴は ID で読むので途切れず、変える前の版からの条件の変更を並べる | — | 10 §3.1（対象の ID の PLAN）、08 §6.2 |
| `PLAN-PASS-EXIT-018` | 新しい PLAN の最初の段階を、PLAN が active になったコミットで通過した場合も、次の段階では置き換えた PLAN を繰り返さない | — | 10 §3.2（X が S の祖先。S 自身を含む） |
| `PLAN-PASS-ORDER-001` | 通過の記録を持つ段階より前に通過の記録のない段階があれば PLAN-PASS-ORDER になる | `PLAN-PASS-ORDER` | 07 §7 |
| `PLAN-PASS-ORDER-002` | 前から順に通過した段階と、通過の記録のない段階だけの PLAN は PLAN-PASS-ORDER にならない | `PLAN-PASS-ORDER` | 07 §7 |
| `PLAN-PASS-RECORD-001` | 確認の項目が0件でも、--by と --commit を渡せば、段階のマッピングの終わりに commit、at、by だけの passed を足し、ほかのバイトと PLAN の status を変えない（最後の段階） | `EXT-PASS-REFUSED`、`EXT-CONFIRM-INVALID`、`EXT-WRITE-REFUSED` | 10 §6、§8 |
| `PLAN-PASS-RECORD-002` | manual の確認は、--confirm の順によらず番号の順に passed.manual へ書き、重複する文は1件にする。記録した後の結果では、manual の条件を、書いた通過の記録で評価し直して passed とする | `EXT-CONFIRM-INVALID`、`EXT-CONFIRM-MISSING` | 10 §6〜§8（manual）、§7（記録した後の manual の評価し直し） |
| `PLAN-PASS-RECORD-003` | --confirm のない番号があれば、EXT-CONFIRM-MISSING の failed になり、受け付けた文と、足りない項目の null を示して、書かない | `EXT-CONFIRM-INVALID`、`EXT-CONFIRM-MISSING` | 10 §6 の3 |
| `PLAN-PASS-RECORD-004` | --confirm を1つも渡さなければ、ready が真でも、すべての項目の result が null の、EXT-CONFIRM-MISSING の failed になる | `EXT-CONFIRM-MISSING` | 10 §6 の3 |
| `PLAN-PASS-RECORD-005` | すべての項目を確認しても、done でない TASK があって ready が偽なら、受け付けた文を示して failed になり、EXT-CONFIRM-MISSING は出さず、書かない | `EXT-CONFIRM-MISSING` | 10 §6（ready が真で、1〜3に当たらなければ書く） |
| `PLAN-PASS-RECORD-006` | Core の check が通過しなければ、manual だけの段階の確認がそろっていても failed になり、書かない | `EXT-CORE-CHECK-FAILED` | 10 §4、§6 |
| `PLAN-PASS-RECORD-007` | review だけの段階も、TASK が open のまま通過を記録できる | — | 10 §4、§8 |
| `PLAN-PASS-RECORD-008` | 途中の段階の記録は、その段階の終わりに足し、前の段階の記録と後の段階を変えない | `EXT-PASS-REFUSED` | 10 §8（足す位置） |
| `PLAN-PASS-RECORD-009` | manual のほかの確認（レビュー、4件の検査の変更、通過の条件の変更、TASK の変更）は、番号の順に、種類ごとの決まった文で passed.notes へ書き、manual のキーは書かない | — | 10 §5、§8（notes の文） |
| `PLAN-PASS-RECORD-010` | 同じ履歴の下見は、すべての種類の確認の項目を、表の順に1から番号を付けて並べる | — | 10 §5、§7 |
| `PLAN-PASS-RECORD-011` | manual とほかの確認が両方あれば、passed に manual、notes の順に書き、パスが3件なら「ほか」を続けない | — | 10 §8（notePathLimit） |
| `PLAN-PASS-RECORD-012` | --by と --confirm の文は、-- で始まっていても値とし、前後の空白（全角の空白、タブ、改行を含む）を除いて書く。番号の後の最初の = より後の全部を文とする | — | 10 §1（自由な文、前後の空白）、§8 |
| `PLAN-PASS-RECORD-013` | リポジトリの下位のワークスペースの中のディレクトリから起動しても、ワークスペースの PLAN へ書き、written のパスはルートからの相対にする | — | 10 §7、§8、01 §2 |
| `PLAN-PASS-REVIEW-001` | exit に quality も review もなく TASK が Q0 でも、decision が not_ready と unknown の妥当なレビューを確認の項目に並べ、ready_with_conditions の条件は確認を求めず reviewConditions に並べる。妥当でないレビューと、別の段階のレビューは並べない | — | 10 §5（review）、§7（reviewConditions） |
| `PLAN-PASS-REVIEW-002` | Q2 の TASK のレビューが not_ready で検査の変更も当たっていても、quality は人の確認を満たされたものとみなして passed になり、ready で、その2つを確認の項目に並べる | — | 10 §4（08 §5.2 の (g)）、§5 |
| `PLAN-PASS-REVIEW-003` | Q2 の TASK の verify の記録と品質の記録がなければ、quality は unknown で ready にならない | — | 10 §4、08 §5.2 |
| `PLAN-PASS-START-001` | 2つ目の段階の始まりは、直前の段階の passed.commit（PLAN をコミットした版ではない）で、その前の検査の変更を並べず、後の変更だけを並べる | — | 10 §3.1、§3.3 |
| `PLAN-PASS-START-002` | 直前の段階の passed.commit が実在しなければ（rebase などで ID が変わった）、始まりは PLAN が active になったコミットになり、前の段階の間の検査の変更も並べる | — | 10 §3.1 の2 |
| `PLAN-PASS-START-003` | 直前の段階の passed.commit を、記録した版より後のコミットへ書き換えていれば、その値を始まりに使わず、PLAN が active になったコミットから見る | — | 10 §3.1 の1（後の版の passed.commit がすべて同じ） |
| `PLAN-PASS-START-004` | 3つ目の段階の始まりは、最初の段階でなく、直前の段階の passed.commit になる | — | 10 §3.1（直前の段階） |
| `PLAN-PASS-START-005` | 直前の段階を、PLAN が active になったコミットで通過していれば、始まりはそのコミット（reason は previous-phase）で、そのコミット自身の検査の変更は前の段階で確かめているので並べず、後の変更だけを並べる | — | 10 §3.1（「S が X から」に含めない場合）、§3.3 |
| `PLAN-PASS-START-006` | 直前の段階の passed.commit を、最初に記録した値より後で、記録した版より前のコミットへ書き換えていても、その値を始まりに使わず、PLAN が active になったコミットから見る | — | 10 §3.1 の1（後の版の passed.commit がすべて同じ） |
| `PLAN-PASS-START-007` | 直前の段階の passed.commit が40桁か64桁の小文字の16進数でなければ（HEAD~2）、祖先のコミットとして解決できる値でも始まりに使わず、PLAN が active になったコミットから見る | `PLAN-PASS-BY` | 10 §3.1 の1（字句）、07 §2（PLAN-PASS-BY だけの PLAN は値を使える） |
| `PLAN-PASS-TASK-001` | PLAN が active になってから別の段階（別の PLAN を含む）に属していた TASK は joined になり、属していた段階を重複なく並べる。前は段階になかった TASK、新しい TASK、段階の ID の形でない x-phase だった TASK、文書を移した TASK はならない | — | 10 §3.4（属していた、入った TASK）、§5 |
| `PLAN-PASS-TASK-002` | 段階から外した（x-plan と x-phase を消した）、文書を消した、別の段階か別の PLAN へ移した、途中で入れて外した TASK は left になり、ずっと別の段階の TASK はならない | — | 10 §3.4（外れた TASK） |
| `PLAN-PASS-TASK-003` | 今の版で拡張のフィールドに誤りのある TASK は、段階の TASK でないので left になり、tasks は unknown で ready にならない | — | 10 §3.4、08 §2.1 |
| `PLAN-PASS-TASK-004` | どれかの版より x-risk が低いか、消えた TASK は、x-risk-downgrade の記録があっても risk-lowered になり、from は最も高い値になる。段階に属していなかった版の値も見る。上げた TASK と、元の値へ戻した TASK はならない | — | 10 §3.4（帯を下げた TASK）、§5（risk） |
| `PLAN-PASS-TASK-005` | 別の段階から入り、帯も下げた TASK は、1件の task-change に joined と risk-lowered を並べる | — | 10 §5（causes の並び） |
| `PLAN-PASS-TASK-006` | PLAN が active になる前、draft に戻した間、PLAN が値を使えない版での TASK の段階と帯は見ない | — | 10 §3.4（TASK の版の並び） |
| `PLAN-PASS-TASK-007` | 2つ目の段階でも、TASK の変更は PLAN が active になってからの全部を見るので、前の段階を通過する前に入った TASK も joined になる | — | 10 §3.4（TASK の版の並びは X から） |
| `PLAN-PASS-TASK-008` | 同じ id の TASK の文書が2つある版では、そのすべての文書の段階と帯を見る | — | 10 §3.4（同じ id の文書が2つ以上ある版） |
| `PLAN-PASS-TASK-009` | PLAN を draft に戻した間に上げた帯を、PLAN だけを active にしたコミットの後で下げると、TASK を変えていないその版も見るので risk-lowered になる | — | 10 §3.4（版の並びは、TASK か PLAN を変えたコミット） |
| `PLAN-PASS-VIEW-001` | 検査も通過の条件も変えない普通の流れ（PLAN を active にし、作業し、verify を記録する）の下見は、確認の項目が0件の ready で、何も書かない | `EXT-PASS-REFUSED`、`EXT-CONFIRM-INVALID` | 10 §3〜§5、§7、提案37 §3.8 |
| `PLAN-PASS-VIEW-002` | manual の条件は unknown のままで ready を妨げず、同じ文の条件は1件にまとめて exit の並びで確認の項目にする。下見では EXT-CONFIRM-MISSING を出さない | `EXT-CONFIRM-MISSING` | 10 §4、§5（manual）、§6（--by がある場合だけ） |
| `PLAN-PASS-VIEW-003` | review だけの段階は、止める条件がないので、TASK が open でも ready になる | — | 10 §4（1件もなければ満たす） |
| `PLAN-PASS-VIEW-004` | 止める条件に通過していないもの（done でない TASK）があれば、下見は ready が偽の failed で、終了コード1になり、確認の項目も並べる | — | 10 §4、§7 |
| `PLAN-PASS-VIEW-005` | Core の check が通過しなければ、段階の TASK は空で、確認の項目は manual と exit-change だけを並べ（検査の変更、レビュー、TASK の変更は並べない）、ready が偽の failed になる | `EXT-CORE-CHECK-FAILED` | 10 §2 の4、§4、§5、08 §2.1 |
| `PLAN-PASS-VIEW-006` | exit に check がなく manual だけの段階でも、Core の check が通過しなければ ready にならない | `EXT-CORE-CHECK-FAILED` | 10 §4（exit に check がなくても当てる） |
| `PLAN-PASS-VIEW-007` | lint に error の診断があれば、lint: clean は failed で ready にならず、diagnostics に lint の診断を並べる | — | 10 §2 の4、§4、08 §5（lint: clean） |
| `PLAN-PASS-VIEW-008` | exit に lint がなければ、lint に error の診断があっても ready になり、diagnostics に lint の診断を並べる | — | 10 §4、§7 |
| `PLAN-PASS-VIEW-009` | lint の診断が warning だけなら lint: clean は passed で、ready の diagnostics に warning を並べる | — | 10 §4、§7、08 §5（lint: clean） |
| `PLAN-PASS-VIEW-010` | リポジトリの下位のワークスペースでは、履歴とパスをワークスペースのルートからの相対で求め、ワークスペースの外の変更（リポジトリのルートの .github/workflows/ と、同じ相対パスのファイル）を検査の変更にしない | — | 10 §3.1、§3.3、08 §6.1 |
| `PLAN-PASS-VIEW-011` | 流れの形で書いた段階も、下見は書けるかを確かめないので ready になる | — | 10 §2 の8、§8 の2 |
| `PLAN-PASS-WRITE-001` | 足す位置は、段階の最後の値の行（行末のコメントを含む）の次で、後に続くコメントだけの行（深い字下げを含む）と空行は、足したものの後に残す | — | 10 §8（足す位置、コメントと空行） |
| `PLAN-PASS-WRITE-002` | exit が最後のキーでなければ、最後のキーの値（複数行に折り返した二重引用符の題）の次に足す | — | 10 §8（最後の値） |
| `PLAN-PASS-WRITE-003` | 最後の値がブロックスカラーなら、その中の # で始まる行も値として、最後の空行（空白だけの行を含む）でない行の次に足す | — | 10 §8（コメントだけの行は値に入らない。ブロックスカラーの中の行は値） |
| `PLAN-PASS-WRITE-004` | 最後の値が折り返した引用符のない題なら、その続きの行の次に足す | — | 10 §8（最後の値） |
| `PLAN-PASS-WRITE-005` | phases の並びを字下げせずに書いた PLAN では、段階のキーと同じ2桁の空白で足し、後に続く最上位のキーを変えない | — | 10 §8（足す形の桁） |
| `PLAN-PASS-WRITE-006` | - の後の空白が多い、広い字下げの PLAN では、段階のキーと同じ8桁の空白で足す | — | 10 §8（足す形の桁） |
| `PLAN-PASS-WRITE-007` | - だけの行の次から書いた段階と、引用符で囲んだキー、閉じる括弧が別の行の流れの形の exit でも、段階がブロックの形なら足せる | — | 10 §8（流れの形で拒むのは段階か phases だけ） |
| `PLAN-PASS-WRITE-008` | CRLF の PLAN には、CRLF で足す | — | 10 §8（改行） |
| `PLAN-PASS-WRITE-009` | 改行が混ざった PLAN では、足す位置の前の行の改行（LF）と同じ改行で足す | — | 10 §8（足す位置の前の行の改行） |
| `PLAN-PASS-WRITE-010` | 引用符、バックスラッシュ、制御文字、U+2028、U+2029、U+FEFF を持つ条件の文と、U+FFFE、U+FFFF を持つ確認の文は、大文字の16進数のエスケープで書き、ほかの文字（絵文字を含む）はそのまま書く | — | 10 §8（文字列） |
| `PLAN-PASS-WRITE-011` | 条件の文の前後の空白は、PLAN に書いてあるとおりに残す | — | 10 §8（condition は PLAN に書いてある文と等しい） |
| `PLAN-PASS-WRITE-012` | 検査の変更のパスの制御文字と U+2028 は、notes では U+FFFD に置き換え、引用符はエスケープする。confirmations の paths は元の名前のままにする | — | 10 §8（パスの中の制御文字） |
| `PLAN-PASS-WRITE-013` | 足した後のフロントマターがちょうど 32 KiB なら書く | — | 10 §8 の3、02 §3 の4 |
| `PLAN-PHASE-UNKNOWN-001` | x-plan の値を使える PLAN がちょうど1つあり、その段階に x-phase がなければ PLAN-PHASE-UNKNOWN になる | `PLAN-PHASE-UNKNOWN` | 07 §7 |
| `PLAN-PHASE-UNKNOWN-002` | x-phase が PLAN の段階にあるか、PLAN が値を使えなければ PLAN-PHASE-UNKNOWN にならない | `PLAN-PHASE-UNKNOWN`、`PLAN-SCHEMA` | 07 §7 |
| `PLAN-REGRESSION-001` | active の PLAN の通過の記録がある段階の tasks、spec、verify（失敗と古い記録）、quality、phase の条件のどれかが failed か stale なら PLAN-REGRESSION（warning）になる | `PLAN-REGRESSION` | 08 §7、§5 |
| `PLAN-REGRESSION-002` | active でない PLAN、通過の記録のない段階の failed、unknown だけの条件、check・lint・manual・review の条件、quality の (a)(b)(g)（lint の error と not_ready）は PLAN-REGRESSION にならない | `PLAN-REGRESSION` | 08 §7 |
| `PLAN-REGRESSION-003` | 通過した段階の TASK の changes を狭めても記録は古いままなので PLAN-REGRESSION になり、TASK を done にするだけの変更ではならない | `PLAN-REGRESSION` | 08 §2.2、§7 |
| `PLAN-RISK-001` | open で x-plan があり x-risk がない TASK は PLAN-RISK になる | `PLAN-RISK` | 07 §7 |
| `PLAN-RISK-002` | done と cancelled の TASK、x-risk のある TASK は PLAN-RISK にならない（open の TASK だけに当てる） | `PLAN-RISK` | 07 §7（利用者の決定: open の TASK だけ） |
| `PLAN-SCHEMA-001` | PLAN のフロントマターと段階の違反（phases の欠けと空、段階の ID の字句と重複、at の形と実在、commit と at の欠け、キー2つの条件、spec の種別と状態の組、各条件の値の誤り、空の exit）、H1 とファイル名の不一致は PLAN-SCHEMA で、H1 の不一致だけなら値を使える（段階の重複と at の実在の違反は値を使えない） | `PLAN-SCHEMA`、`PLAN-SERVES-MISSING` | 07 §2（値を使える PLAN）、§3、§3.1、§3.2、§3.3、plan-frontmatter.schema.json |
| `PLAN-SCHEMA-002` | 通過の条件の9種の妥当な形、64桁の commit、閏日の at、manual と notes のある通過の記録は PLAN-SCHEMA にならない（通過した段階の条件が今は満たされないので PLAN-REGRESSION の warning だけが出る） | `PLAN-SCHEMA`、`PLAN-EXIT-REF`、`PLAN-PASS-BY`、`PLAN-REGRESSION` | 07 §3.1、§3.3、08 §7 |
| `PLAN-SERVES-MISSING-001` | relations.serves の ID の MS ファイルがなければ PLAN-SERVES-MISSING になる | `PLAN-SERVES-MISSING` | 07 §7 |
| `PLAN-SERVES-MISSING-002` | serves の参照先が、読めない MS ファイルとして存在すれば PLAN-SERVES-MISSING にならない | `PLAN-SERVES-MISSING`、`EXT-YAML-INVALID` | 07 §2、§7 |
| `PLAN-STATUS-CHECK-LINT-001` | Core の check が passed_with_warnings なら check: clean は passed、lint の診断が warning だけなら lint: clean は passed で、Q0 の quality も passed になる | — | 08 §5（check、lint）、§5.2（Q0） |
| `PLAN-STATUS-CHECK-LINT-002` | lint に error の診断があれば lint: clean は failed で、Q0 の quality も failed になる（check: clean は passed のまま、状態は passed、終了コードは0） | — | 08 §1 の4、§5（lint）、§5.2（Q0） |
| `PLAN-STATUS-CORE-FAILED-001` | Core の check が failed なら、段階の TASK はないものとし、TASK と Core の文書を使う条件は unknown、check と lint は failed、review は空の passed で、phase と manual は評価する（PLAN-REGRESSION は phase だけを見る）。exit の変更を判定できないので、今の段階と通過の記録がある段階の exitChanged は null になる。評価した内容を出したうえで、状態は failed、終了コードは1になる | `EXT-CORE-CHECK-FAILED`、`PLAN-REGRESSION` | 08 §1 の4、§2.1、§5、§6.2、§7（Core の文書を読めない場合） |
| `PLAN-STATUS-CORE-FAILED-002` | 解決できない --base では Core の check が JSON を返さないので check: clean は unknown、lint: clean は failed になり、checkChanges と、今の段階と通過の記録がある段階の exitChanged は null になる（状態は failed、終了コードは1） | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED`、`PLAN-REGRESSION` | 08 §1 の1、§2.1、§5（check）、§6.2、§8.1.1、01 §9 |
| `PLAN-STATUS-CORE-FAILED-003` | Core の check が通過せず、対象の PLAN もなければ、plan status は failed でなく error、終了コード3になる | `EXT-CORE-CHECK-FAILED`、`EXT-PLAN-UNAVAILABLE` | 08 §1 の3と4、§8.1 |
| `PLAN-STATUS-DISPLAY-001` | open の TASK の表示は JOURNAL の最後の状態を持つ記録の状態で、JOURNAL がない・読めない・最後が訂正なら未着手、語彙にない値と状態のない記録は数えず、done は完了、cancelled は取りやめになる | — | 08 §8.3、04 §4.4 |
| `PLAN-STATUS-EVIDENCE-001` | 証拠は、source が絶対パス・スキーム・NUL・ワークスペースの外・ない・ディレクトリ・シンボリックリンク（途中を含む）か、SHA-256 が違えば不足で failed、字句の上で畳んだパスと % や # を含む名前はそのまま読み、recommended の証拠は見ず、同じ evidenceId の required は1つとみなす | — | 08 §3.2（1〜4）、§5.2 の (e) |
| `PLAN-STATUS-EVIDENCE-002` | 同じ evidenceId の項目に集まっているものがあれば passed、なければ古いものがあれば stale、なければ判定できないものがあれば unknown、すべて不足なら failed で、証拠の間はまとめの順でまとめる | — | 08 §3.2 の5、§5.2 の (e)、§5 |
| `PLAN-STATUS-EVIDENCE-003` | / で始まるか、スキームで始まる source の証拠は、その文字列の位置にあたるワークスペースの中のファイルがあり、SHA-256 が合っていても不足で failed、: の前がスキームの形でない（数字で始まる、/ を含む）source は、そのままパスとして読んで passed になる | — | 08 §3.2 の1と2、§5.2 の (e) |
| `PLAN-STATUS-EXIT-001` | 基準版の同じ ID の PLAN（ファイル名が違ってもよい）の同じ ID の段階と exit が違えば、今の段階と通過の記録がある段階は exitChanged が true で、後の段階と基準版にない段階は false になる。通過の記録がない今の段階は、TASK がないので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2（exit の変更）、§8.1.1 |
| `PLAN-STATUS-EXIT-002` | 引用符、フローとブロックの書き方、マッピングのキーの順の違いと、題と通過の記録の変更は exit の変更でない | `PLAN-CHECK-CHANGED` | 08 §6.2（YAML を文字列として読んだ値として比べる） |
| `PLAN-STATUS-GATE-001` | Q2 の TASK がある今の段階の exit を弱めれば、条件がすべて passed でも通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-002` | どちらの版でも Q0 と Q1 の TASK だけの段階の exit の変更は、exitChanged と PLAN-CHECK-CHANGED で知らせるだけで、通過を止めない（この変更で足した Q1 の TASK と、ほかの段階の Q3 の TASK は妨げない） | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-003` | exit を弱める変更の中で Q2 の TASK を段階から外しても、基準版ではその段階の TASK なので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-004` | exit を弱める変更の中で x-risk を Q2 から Q1 に下げても（x-risk-downgrade がそろっていても）、基準版の帯が Q2 なので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-005` | exit を弱める変更の中で x-risk を語彙にない値にすれば、段階に結び付けられない TASK として見るので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-006` | exit を弱める変更の中で x-risk を Q1 から Q2 に上げれば、今の版の帯が Q2 なので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-007` | 基準版で x-risk のなかった TASK に Q1 を足しても、基準版の帯が分からないので、exit の変更のある段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-008` | 基準版ではどの段階にも属さず Q2 だった TASK を、Q1 に下げて段階に入れても、基準版の値を見るので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-009` | 基準版で段階に結び付けられなかった Q2 の TASK（PLAN にない段階を指す）を段階から外しても、exit の変更のある段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-010` | exit を review だけに変えて止める条件をなくしても、Q2 の TASK がある段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-011` | もとから review だけの段階は、exit を変えていなければ、Q2 の TASK があっても通過できる | `PLAN-CHECK-CHANGED` | 08 §4 |
| `PLAN-STATUS-GATE-012` | 段階の ID を P1 から P3 に変えて exit を弱めれば、基準版の段階が消えたので今の段階に exit の変更があるとし、Q2 の TASK があれば通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2（段階の ID） |
| `PLAN-STATUS-GATE-013` | 段階の ID を変えた場合も、消えた段階と今の段階の TASK がどちらの版でも Q1 だけなら、知らせるだけで通過を止めない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2（段階の ID） |
| `PLAN-STATUS-GATE-014` | 消えた段階の Q2 の TASK を外し、新しい ID の段階に Q1 の TASK だけを置いても、消えた段階の分も合わせて見るので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1（消えた段階の分も合わせる）、§6.2 |
| `PLAN-STATUS-GATE-015` | 通過していない最後の段階を消して今の段階がなくなれば、最後の段階に exit の変更があるとする（通過の記録がある段階なので passable は変わらない） | `PLAN-CHECK-CHANGED` | 08 §6.2（今の段階がない場合） |
| `PLAN-STATUS-GATE-016` | 段階を足すだけ（前にも後にも）なら exit の変更でなく、足した今の段階は、条件が passed なら Q2 の TASK があっても通過できる | `PLAN-CHECK-CHANGED` | 08 §6.2（段階を足すだけでは当たらない） |
| `PLAN-STATUS-GATE-017` | PLAN を作る最初の変更では、基準版にその PLAN がないので、Q2 の TASK がある段階も exit の変更に当たらず通過できる | `PLAN-CHECK-CHANGED` | 08 §6.2（基準版にその PLAN がない） |
| `PLAN-STATUS-GATE-018` | 後の段階の exit を変えても、今の段階の Q2 の TASK の通過は止めない | `PLAN-CHECK-CHANGED` | 08 §6.2（対象外の段階） |
| `PLAN-STATUS-GATE-019` | exit を変えずに Q2 の TASK を done にして通過の条件を満たす変更は通過できる | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-020` | exit を強める変更でも、Q2 の TASK がある段階は人の確認が要り、条件が passed でも通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-021` | 基準版を使えなければ、checkChanges はすべての段階で null、exitChanged は今の段階と通過の記録がある段階で null になり、止める条件がすべて passed の今の段階も通過できない（後の段階は false で、通過の記録がある段階は止めない） | `PLAN-CHECK-CHANGED`、`EXT-BASE-UNAVAILABLE` | 08 §4.1、§6.2、§7、§8.1.1 |
| `PLAN-STATUS-GATE-022` | exit を弱める変更の中で、PLAN にない段階を指す Q2 の TASK を足せば、今の版の段階に結び付けられない TASK として見るので通過できない | `PLAN-CHECK-CHANGED` | 08 §2.1、§4.1 |
| `PLAN-STATUS-GATE-023` | 足した TASK が PLAN にない段階を指していても、Q1 なら、例外のとおり知らせるだけで通過を止めない | `PLAN-CHECK-CHANGED` | 08 §2.1、§4.1 |
| `PLAN-STATUS-GATE-024` | PLAN の ID を変えて（PLAN-002 を消し、TASK を PLAN-001 へ付け替える）exit を弱めれば、TASK に当たる exit が変わったので、Q2 の TASK がある段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-025` | PLAN の ID だけを変え、exit が同じ（書き方の違いだけ）なら、exit の変更に当たらず通過できる | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-026` | Q2 の TASK を、もとからある別の PLAN の exit の弱い段階へ移せば、移した先の段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-027` | Q2 の TASK を、同じ PLAN の exit の弱い今の段階へ移せば、その段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-028` | Q2 の TASK を exit が同じ段階（同じ PLAN と別の PLAN）から移しても、exit の変更に当たらず通過できる | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-029` | 基準版でどの段階にも属していなかった Q2 の TASK と、新しい Q2 の TASK を段階に入れても、exit の変更に当たらず通過できる | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-030` | Q2 の TASK を今の段階から exit の弱い後の段階へ移しても、後の段階は対象でなく、今の段階の exit も変わらないので、exit の変更に当たらない | `PLAN-CHECK-CHANGED` | 08 §6.2（対象の段階でない段階） |
| `PLAN-STATUS-GATE-031` | exit の弱い段階へ移した TASK がどちらの版でも Q1 なら、知らせるだけで通過を止めない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-032` | 通過の記録がある段階へ exit の違う段階から TASK を移せば、その段階の exitChanged で知らせる（通過の記録があるので passable は止めない） | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-033` | Core の check が failed なら、Q0 と Q1 だけの例外を認めず、止める条件が phase だけで passed でも、exit の変更がある今の段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1（今の版の Core の文書を読めて）、§6.2 の1 |
| `PLAN-STATUS-GATE-034` | Core の check が通れば、同じ変更は Q1 だけの例外に当たり通過できる | `PLAN-CHECK-CHANGED` | 08 §4.1 |
| `PLAN-STATUS-GATE-035` | Core の check が failed なら、TASK に当たる exit が変わったかを判定できないので、exitChanged は null になり、止める条件が phase だけで passed でも今の段階は通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2（Core の文書を読めない場合） |
| `PLAN-STATUS-GATE-036` | Core の check が通れば、同じ移動は exit の変更に当たり、Q2 の TASK があるので通過できない | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-037` | TASK の移動元の基準版の PLAN が値を使えなければ、比べる exit がないので exit の変更に当たらない | `PLAN-CHECK-CHANGED` | 08 §6.2（基準版の PLAN） |
| `PLAN-STATUS-GATE-038` | Q2 の TASK を同じ PLAN の exit の弱い今の段階へ移し、同時に x-risk を語彙にない値にしても、段階に結び付けられない TASK として exit の変更に当たり、通過できない | `PLAN-CHECK-CHANGED` | 08 §2.1、§4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-039` | PLAN の ID を変えて exit を弱め、TASK を付け替えて x-risk を語彙にない値にしても、exit の変更に当たり、通過できない | `PLAN-CHECK-CHANGED` | 08 §2.1、§4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-040` | 別の PLAN の弱い段階へ移した TASK の x-phase を消しても、すべての段階に unknown を加える TASK として見るので、今の段階は exit の変更に当たり、通過できない | `PLAN-CHECK-CHANGED` | 08 §2.1、§4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-041` | 移した TASK が TASK-EXT-INVALID でも、移動元の段階と exit が同じなら exit の変更に当たらない（誤りは TASK-EXT-INVALID で分かる） | `PLAN-CHECK-CHANGED` | 08 §2.1、§4.1、§6.2 の3 |
| `PLAN-STATUS-GATE-042` | 基準版で x-risk が語彙になかった TASK も、x-plan と x-phase が指す段階に属していたとみなすので、弱い段階へ移して Q2 に直せば exit の変更に当たり、通過できない | `PLAN-CHECK-CHANGED` | 08 §6.2 の3（基準版で属していた） |
| `PLAN-STATUS-GATE-043` | 基準版で x-phase がなかったか文字列でなかった TASK は、どの段階にも属していなかったので、段階に入れても exit の変更に当たらない | `PLAN-CHECK-CHANGED` | 08 §6.2 の3（基準版で属していた） |
| `PLAN-STATUS-GATE-044` | Core の check が failed で1と2に当たらなければ、今の段階と通過の記録がある段階の exitChanged は null で、今の段階だけを止め、通過の記録がある段階は止めず、後の段階は false になる | `PLAN-CHECK-CHANGED` | 08 §4.1、§6.2（Core の文書を読めない場合）、§8.1.1 |
| `PLAN-STATUS-GATE-045` | Core の check が failed でも、段階の ID が消えたことは判定できるので、今の段階の exitChanged は true で PLAN-CHECK-CHANGED になり、ほかの通過の記録がある段階は null になる | `PLAN-CHECK-CHANGED` | 08 §6.2 の2、§7（Core の文書を読めない場合） |
| `PLAN-STATUS-GATE-046` | 基準版が空（コミットのないリポジトリ）なら、Core の check が failed でも exitChanged は false で、止める条件が phase だけで passed の段階は通過できる | `PLAN-CHECK-CHANGED` | 08 §6.2（基準版が空の場合） |
| `PLAN-STATUS-HUMAN-001` | Q2 と Q3 で decision が not_ready か unknown、または検査の変更が当たれば、通過の記録のない段階では unknown、ある段階では passed になる（ready_with_conditions と Q1 の検査の変更は妨げない） | `PLAN-CHECK-CHANGED`、`PLAN-REGRESSION` | 08 §5.3、§6.2、§7 |
| `PLAN-STATUS-HUMAN-002` | 検査を変える変更の中で Q2 の TASK の changes から検査のパスを外しても、基準版の範囲に当たるので人の確認が要り unknown になる。どちらの版の範囲にも入らない TASK は passed のまま | `PLAN-CHECK-CHANGED` | 08 §5.3 の2、§6.2（今の版か基準版の changes） |
| `PLAN-STATUS-HUMAN-003` | Q2 の TASK が満たす REQ の試験を、changes に書かずに同じ変更で弱めれば、addresses を外した場合も人の確認が要り quality は unknown になる。満たさない REQ の試験の変更だけなら passed のまま | `PLAN-CHECK-CHANGED` | 08 §5.3 の2、§6.2（当たる、の2） |
| `PLAN-STATUS-LINK-001` | 範囲のパスの途中か自身がシンボリックリンクなら、作業ツリーでたどった実の位置も範囲に加え（つながったリンク、先がまだないリンク、片方の版にだけある範囲を含む）、実の位置の変更で stale、変わっていなければ passed。先がワークスペースの外か循環なら、ほかに当たりがなければ unknown、あれば stale になる | — | 08 §2.4（実の位置）、§2.2 |
| `PLAN-STATUS-LINK-002` | 保護するパスと TASK の changes のどちらがシンボリックリンク越しでも、実の位置で検査の変更を検出し（基準版の changes を含む）、パスは実の位置で返す。先がワークスペースの外のリンク、関係のない変更は当たらない | `PLAN-CHECK-CHANGED` | 08 §2.4（実の位置）、§6.1、§6.2 |
| `PLAN-STATUS-LINK-003` | つながったリンク a → b → v1 の途中の b の先を替えれば、a/x.py を範囲に持つ記録は stale になり、替える前の先（変わっていない v1/）は passed。先がワークスペースのルート自身のリンクはどの変更とも重なり、途中でワークスペースの外を通るリンクは、当たりがなければ unknown、通ったワークスペースの中のリンクを替えれば stale になる。リンク gone を消せば、gone/x.py の親が変わったので stale になる | — | 08 §2.4（重なり、通ったリンクの位置、先がルート自身、外を通る場合） |
| `PLAN-STATUS-MANUAL-001` | manual の条件は、その段階の通過の記録の manual に同じ文の項目があれば passed、文が違うか通過の記録がなければ unknown になる | — | 08 §4、§5（manual） |
| `PLAN-STATUS-NEXT-001` | nextTasks は、今の段階の open の TASK のうち、requires の TASK がすべて done のもの（PLAN の外の TASK と、TASK でない参照は数え方が違う）を id の順に返し、先行が open か cancelled の TASK、ほかの段階の TASK、TASK-EXT-INVALID の TASK は入れない | — | 08 §4（今の段階）、§8.2 |
| `PLAN-STATUS-NEXT-002` | すべての段階に通過の記録があれば、今の段階は null で、open の TASK があっても nextTasks は空になる | — | 08 §4、§8.2 |
| `PLAN-STATUS-PHASE-001` | phase の条件は、値を使える PLAN がちょうど1つあり、その段階に通過の記録（by の欠けを含む）があれば passed、なければ failed、PLAN か段階がないか、値を使える PLAN が1つでなければ unknown になる | — | 08 §5（phase）、07 §2（通過の記録がある段階） |
| `PLAN-STATUS-PHASE-002` | 段階の ID が重複した PLAN と、通過の日付が実在しない PLAN は値を使えないので、その段階に通過の記録があっても phase の条件は unknown で、実在する閏日なら passed になる | — | 07 §2（値を使える PLAN）、§3.2、08 §5（phase） |
| `PLAN-STATUS-PROTECT-001` | 基準版から変えた、承認済みの REQ と TECH の tests の path、.spec/bitz.yaml、.spec/extensions/ の直下の *.yaml、.github/workflows/、protectedChecks.paths は検査の変更で、changes と重なる段階の TASK ごとに task、path の順に並べる（draft の REQ の試験、その下のディレクトリの yaml は当たらない。後の段階にも表示する） | `PLAN-CHECK-CHANGED` | 08 §6.1、§6.2、§8.1.1、01 §8（protectedChecks） |
| `PLAN-STATUS-PROTECT-002` | Git のリポジトリの外では、基準版が空なので検査の変更はなく、記録の古さを判定できないので verify と証拠は unknown になる | `PLAN-CHECK-CHANGED` | 08 §2.3（求められない）、§5.1、§5.2、§6.2 |
| `PLAN-STATUS-PROTECT-003` | コミットのないリポジトリでは、基準版が空なので検査の変更はなく、記録の古さを判定できないので verify と証拠は unknown になる | `PLAN-CHECK-CHANGED` | 08 §2.3（求められない）、§5.1、§5.2、§6.2 |
| `PLAN-STATUS-PROTECT-004` | ワークスペースがリポジトリのルートより下にあれば、リポジトリのルートの .github/workflows/ の変更は検査の変更にせず、ワークスペースの .github/workflows/ の変更だけを数える | `PLAN-CHECK-CHANGED` | 08 §6.1、§2.3 |
| `PLAN-STATUS-PROTECT-005` | ステージだけした検査の変更と、ステージして作業ツリーで戻した検査の変更（中身の変更、消したファイル、加えたファイル。基準版と作業ツリーの差はない）を検出する | `PLAN-CHECK-CHANGED` | 08 §2.3（1と2の和集合）、§6.2、03 §2（stage） |
| `PLAN-STATUS-PROTECT-006` | 承認済みの REQ と TECH の tests の path は、今の版と基準版のどちらかで保護されていれば保護し、付け替えた前の試験と後の試験、承認から戻した REQ の試験、新しく承認した REQ の試験の変更を検出する（どちらの版でも承認済みでない REQ の試験は当たらない） | `PLAN-CHECK-CHANGED` | 08 §6.1 |
| `PLAN-STATUS-PROTECT-007` | 設定のファイルを消して protectedChecks を外しても、基準版の設定の protectedChecks.paths と、設定のファイル自身の変更を検出する | `PLAN-CHECK-CHANGED` | 08 §6.1（今の版か基準版の設定） |
| `PLAN-STATUS-PROTECT-008` | 基準版の設定がスキーマに合わなければ、基準版の分はないものとし、今の設定の protectedChecks.paths だけを足す | `PLAN-CHECK-CHANGED` | 08 §6.1（基準版の設定が壊れている場合） |
| `PLAN-STATUS-PROTECT-009` | .spec/extensions がシンボリックリンクで、その先を替えれば、.spec/extensions 自身の変更を検査の変更とする | `PLAN-CHECK-CHANGED` | 08 §6.1（.spec/extensions 自身）、§2.4 |
| `PLAN-STATUS-PROTECT-010` | 入れ子のワークスペースを後から置くか消しても、その中の保護するパスの変更は検査の変更として検出し、基準版からある入れ子のワークスペースの中の変更は検出しない | `PLAN-CHECK-CHANGED` | 08 §2.3（入れ子のワークスペース）、§6.2 |
| `PLAN-STATUS-PROTECT-011` | 検査を変える変更の中で changes を狭めるか消しても、基準版の changes と重なる検査の変更を検出し、どちらの版の範囲にも入らない検査の変更、範囲の重ならない新しい TASK、基準版に文書が2つあった TASK の前の範囲は数えない | `PLAN-CHECK-CHANGED` | 08 §6.2（今の版か基準版の changes） |
| `PLAN-STATUS-PROTECT-012` | TASK の範囲の文書（addresses の持ち主の REQ と TECH）の保護された試験と implements の変更は、changes に書いていなくても検査の変更として当たり、addresses を同じ変更で外すか、REQ の試験を付け替えても基準版の範囲で当たる。addresses に持たない REQ の試験、draft の REQ の試験、検査でない implements の変更は当たらない | `PLAN-CHECK-CHANGED` | 08 §6.2（当たる、の2）、§6.1、§2.2 |
| `PLAN-STATUS-QUALITY-001` | quality は帯ごとの要素をまとめ、Q0 は check と lint、Q1 は verify も、Q2 と Q3 は品質計画・証拠・独立性・人の確認も見て、x-risk のない TASK、plan.json か review.json のない TASK、required の証拠が0件の TASK は unknown、independent が false なら failed になる | — | 08 §5.2、§5.3 |
| `PLAN-STATUS-QUALITY-002` | quality は段階の TASK の結果をまとめの順でまとめ、TASK が0件なら unknown になる | — | 08 §5（まとめの順、対象が0件）、§5.2 |
| `PLAN-STATUS-QUALITY-003` | 品質計画の planningStatus が proposed でないか、品質計画の risk.band かレビューの riskBand が null か TASK の x-risk より低ければ unknown、同じか高ければ通り、independent が false なら riskBand が null でも failed になる | — | 08 §5.2 の (d) と (f) |
| `PLAN-STATUS-RANGE-001` | 記録の古さは、今の版と記録のコミットの版の関係するパスの和集合で判定し、changes を狭めるか addresses を外しても古いままで、done にするか x-risk を足すだけ、ファイル名を変えるだけでは古くならない。記録のコミットの木に TASK の文書がちょうど1つない（ない、壊れている、2つある）なら unknown、壊れた持ち主の文書は無視する | — | 08 §2.2（記録のコミットの版）、§3.1、§5.1 |
| `PLAN-STATUS-RANGE-002` | changes が .spec/tasks/ を含む TASK のファイル名を変えても、今の位置と記録のコミットの木での位置の両方を当たりに数えないので、verify の記録は古くならない | — | 08 §2.2（T 自身の文書のパスは、C の木での位置も数えない） |
| `PLAN-STATUS-RANGE-003` | 証拠の古さも、証拠のコミットの版の changes を含めて判定し、範囲を狭めた後でも狭める前のコミットの証拠は stale、そのコミットに TASK がなければ unknown、狭めた後のコミットの証拠は passed になる | — | 08 §2.2、§3.2 の5、§5.2 の (e) |
| `PLAN-STATUS-RANGE-004` | Core の文書は先頭の BOM を除いて読むので、記録のコミットの版にだけ BOM がある TASK も、今の版にだけ BOM がある TASK も判定できて passed で、BOM のある持ち主の文書の implements を変えれば stale、BOM のある文書の状態も spec の条件で読む | — | 01 §4.3（先頭の BOM を除く）、08 §2.2（記録のコミットの版）、§5（spec） |
| `PLAN-STATUS-REVIEW-001` | review の条件は常に passed で止めず、段階の TASK ごとに decision と resolved が false の指摘の件数を並べ、妥当な review.json（ない、キーの重複、スキーマに合わない）がなければ null と0にする | — | 08 §3、§4（review は影響しない）、§5（review）、§8.1.1 |
| `PLAN-STATUS-SCOPE-001` | 今の版と記録のコミットの版の範囲から、.spec/plans、.spec/journal、記録の置き場を除いて1つも残らない TASK の verify は、記録の結果によらず unknown で、addresses だけの TASK、どちらかの版にだけ範囲がある TASK、.spec/extensions/ を範囲に持つ TASK は判定できる | — | 08 §2.2（範囲が残らない場合）、§3.1、§5.1 |
| `PLAN-STATUS-SCOPE-002` | 証拠も、今の版と証拠のコミットの版のどちらにも範囲がなければ判定できず unknown で、証拠のコミットの版にだけ範囲があれば判定できる（verify の記録はどちらも新しい通過） | — | 08 §2.2（範囲が残らない場合）、§3.2 の5、§5.2 の (e) |
| `PLAN-STATUS-SCOPE-003` | 範囲が TASK 自身の文書（その下のパスを含む）、除く入れ子のワークスペースの配下、その組み合わせだけの TASK の verify は unknown で、ほかのパスも持つ TASK、ほかの TASK の文書を持つ TASK、片方の版にだけ bitz.yaml がある入れ子を持つ TASK は判定できる | — | 08 §2.2（当たりうるパス）、§2.3（入れ子のワークスペース） |
| `PLAN-STATUS-SCOPE-004` | 入れ子のワークスペースを含む親のディレクトリ（apps/）を範囲に持つ TASK は、入れ子の外の変更で古くなりうるので判定でき、除く入れ子の中だけが変わった記録は passed、TASK の文書の名前を変えても今の位置と記録のコミットの版の位置だけの範囲は unknown になる | — | 08 §2.2（当たりうるパス。今の版と C の版での位置） |
| `PLAN-STATUS-SCOPE-005` | 末尾の / のない .spec/extensions/<名前> だけを範囲に持つ TASK は、今そこがディレクトリか、何もなければ、記録の置き場とみなして unknown になり、名前が .yaml で終わるか、通常のファイルがあれば判定できて、そのファイルを変えれば stale になる | — | 08 §2.2（当たりうるパス。末尾の / のない記録の置き場）、§5.1 |
| `PLAN-STATUS-SPEC-001` | spec の条件は、文書の状態が指定の値なら passed、違えば failed、文書がなければ unknown で、draft の PLAN も評価し、nextTasks は空にする | — | 08 §5（spec）、§8.2、§4 |
| `PLAN-STATUS-STALE-001` | 記録のコミットから作業ツリーまでに、変更・削除・未追跡で変えたパスが TASK の changes に当たれば stale で、無視の設定のファイル、名前が途中まで同じパス（src/aut、lib と lib2）、大文字と小文字の違うパスは当たらない。範囲のない TASK は unknown になる | — | 08 §2.2、§2.3（2と3）、§2.4、§3.1 |
| `PLAN-STATUS-STALE-002` | コミットした変更、名前の変更の移動元と移動先、コミットした後に作業ツリーで戻した変更は stale で、後のコミットで元に戻した変更（記録のコミットとの差がない）と、変更の後のコミットの記録は古くない | — | 08 §2.3（1と2、--no-renames）、§3.1 |
| `PLAN-STATUS-STALE-003` | .spec/plans と .spec/journal と記録の置き場の配下、TASK 自身の文書（changes が含む場合も）は古さに数えず、ほかの TASK の文書、拡張の設定、.spec/journals のような似た名前は数える。範囲が記録の置き場だけの TASK は、判定できないので unknown になる | — | 08 §2.2（TASK 自身の文書）、§2.3（除くもの） |
| `PLAN-STATUS-STALE-004` | 記録のコミットの木と作業ツリーの両方で d/.spec/bitz.yaml が通常のファイルである入れ子のワークスペースの配下だけを古さに数えず、後から置いたもの（無視の設定のファイルを含む）、消したもの、シンボリックリンクかディレクトリのもの、名前の前の部分だけが同じディレクトリ、.spec の配下の d は数える。除く入れ子の配下だけを範囲に持つ TASK は、判定できないので unknown になる | — | 08 §2.3（入れ子のワークスペース） |
| `PLAN-STATUS-STALE-005` | addresses の持ち主の文書の implements、tests の path、文書そのものの変更は stale で、変えていない持ち主の文書と、requires だけで参照する文書の変更は古さに数えない | — | 08 §2.2（範囲の文書、関係するパス） |
| `PLAN-STATUS-STALE-006` | ワークスペースがリポジトリのルートより下にあれば、変えたパスをワークスペースのルートからの相対に直し、外のパス（ルートの src/x.py、.github/workflows/、未追跡の top/）は古さに数えない | — | 08 §2.3 |
| `PLAN-STATUS-STALE-007` | 記録の後にステージだけした変更と、ステージして作業ツリーで戻した変更（中身の変更、消したファイル、加えたファイル。記録のコミットと作業ツリーの差はない）は stale で、触れていないファイルは古くない | — | 08 §2.3（1と2の和集合）、§3.1、03 §2（stage） |
| `PLAN-STATUS-STALE-008` | 変えたパスが関係するパスの親でも当たりとし、シンボリックリンク lib の先を替えれば lib/core.py を changes に持つ TASK の記録は stale、ファイルをディレクトリに、ディレクトリをファイルに替えた場合も stale、リンクの先の変えていないディレクトリと名前が似たディレクトリは当たらない | — | 08 §2.4（重なり）、07 §6.1 |
| `PLAN-STATUS-TASKS-001` | tasks の条件は、段階の TASK がすべて done なら passed、open か cancelled があれば failed、0件なら unknown で、ids は文書のない TASK を unknown としてまとめの順でまとめる（TASK-EXT-INVALID の TASK は段階の TASK に入れず、その段階の tasks: done に unknown を加える） | — | 08 §2.1、§5（まとめの順、tasks）、07 §5 |
| `PLAN-STATUS-UNBOUND-001` | TASK-EXT-INVALID の TASK（cancelled を含む）の x-phase が PLAN の段階を指せば、その段階の tasks: done、verify、quality にだけ unknown を加え（failed はそのまま）、ids の条件とほかの段階には加えない | `TASK-EXT-INVALID` | 08 §2.1、§5（まとめの順） |
| `PLAN-STATUS-UNBOUND-002` | x-phase が PLAN にない段階を指す（PLAN-PHASE-UNKNOWN の）TASKは、どの段階か分からないので、すべての段階の TASK をまとめる条件に unknown を加える（ids の条件は変えない） | `PLAN-PHASE-UNKNOWN` | 08 §2.1 |
| `PLAN-STATUS-UNBOUND-003` | x-phase のない（TASK-EXT-INVALID の）TASKは、どの段階か分からないので、すべての段階の TASK をまとめる条件に unknown を加える（ids の条件は変えない） | `TASK-EXT-INVALID` | 08 §2.1 |
| `PLAN-STATUS-UNBOUND-004` | x-phase が文字列でない（TASK-EXT-INVALID の）TASKは、どの段階か分からないので、すべての段階の TASK をまとめる条件に unknown を加える（ids の条件は変えない） | `TASK-EXT-INVALID` | 08 §2.1 |
| `PLAN-STATUS-UNBOUND-005` | 別の PLAN を指す TASK、x-plan が文字列でないか字句の誤った TASK、x-phase だけの TASK の誤りは、この PLAN の条件に影響しない（lint の error は lint: clean で分かる） | — | 08 §2.1（x-plan の値がその PLAN の ID と等しい文字列）、README の既知の制限 |
| `PLAN-STATUS-VERIFY-001` | verify の条件は、新しい記録に失敗が1件でもあれば failed、すべて通過なら passed、新しい記録がなく古い記録があれば stale、記録がない・dirty だけ・ないコミットだけなら unknown で、TASK の結果をまとめの順でまとめる | — | 08 §3.1、§5（verify）、§5.1 |
| `PLAN-STATUS-VERIFY-002` | 妥当でない verify の記録（role、operation、ファイル名と subjectCommit、status、argv、キーの重複、BOM、シンボリックリンクのファイルと途中のディレクトリ、名前、rawResult、revision、スキーマの違反、JSON の誤り）だけなら unknown で、role が current_gate でない妥当な記録と名前の形が合わないファイルは、ほかの通過の記録を妨げない | — | 08 §3、§3.1、core-observation.schema.json |
| `PLAN-STATUS-VERIFY-003` | dirty の記録は、古くても、失敗でも、ないものとして扱い、dirty で古い記録だけなら unknown、dirty でない古い記録もあれば stale、新しい通過があれば passed になる | — | 08 §3.1、§5.1（受け付けない記録は、ないものとして扱う） |
| `PLAN-STATUS-VERIFY-004` | 名前の形が合うのに妥当でない verify の記録（BOM、JSON の誤り、通過なのに exitCode が0でない、シンボリックリンク）が1件でもあれば、新しい通過があっても unknown で、新しい失敗があれば failed、新しい記録がなく古い記録があれば stale のまま。role が current_gate でない妥当な記録、dirty の記録、名前の形が合わないファイルは妨げない | — | 08 §3、§3.1（exitCode、role）、§5.1 |
| `PLAN-STATUS-VERIFY-005` | rawResult.revision.commit がファイル名のコミットと等しくても、subjectCommit だけが違う verify の記録は妥当でないので unknown で、どちらも等しい記録は passed になる | — | 08 §3.1（subjectCommit）、§5.1 |
| `PLAN-TRANSITION-001` | 基準版から許さない PLAN の遷移（draft→done、active→draft、done→active、cancelled→active）は PLAN-TRANSITION になる | `PLAN-TRANSITION` | 07 §4 |
| `PLAN-TRANSITION-002` | 許す遷移（draft→active、active→done、active→cancelled、draft→cancelled）、基準版に2つある ID、新しい done の PLAN は PLAN-TRANSITION にならない | `PLAN-TRANSITION` | 07 §4、06 §4（基準版にちょうど1つの場合だけ） |
| `PLANS-FILE-UNKNOWN-001` | .spec/plans/ の直下の、MS でも PLAN でもないエントリ（README、桁の足りない ID、小文字、大文字の拡張子、slug の空、ディレクトリ、シンボリックリンク）は PLANS-FILE-UNKNOWN になる | `PLANS-FILE-UNKNOWN` | 07 §1 |
| `PLANS-FILE-UNKNOWN-002` | .spec/plans がファイルなら、MS と PLAN は0件で、.spec/plans に PLANS-FILE-UNKNOWN を返す | `PLANS-FILE-UNKNOWN` | 07 §1 |
| `PLANS-FILE-UNKNOWN-003` | .spec/plans がシンボリックリンクなら、たどらず0件で、.spec/plans に PLANS-FILE-UNKNOWN を返す（リンク先の誤った MS は検査しない） | `PLANS-FILE-UNKNOWN`、`MS-SCHEMA` | 07 §1 |
| `PLANS-FILE-UNKNOWN-004` | 日本語の slug の MS、4桁の ID の MS、slug のある PLAN は MS と PLAN のファイルで、PLANS-FILE-UNKNOWN にならない | `PLANS-FILE-UNKNOWN` | 07 §1、ms-frontmatter と plan-frontmatter の filePattern |
| `RECORD-VERIFY-001` | TASK の Core の verify が通過すれば、HEAD のコミットの ID を名前に持つ記録を、Core の結果の全体を入れて新しく作り、passed になる | — | 09 §3.1、§3.3、§3.5、03 §4.1 |
| `RECORD-VERIFY-002` | 複数の TASK は、引数の順によらず、ID の順に1つずつ Core の verify を実行して、TASK ごとの記録を作る（done の TASK と、規範文のない TECH を範囲に持つ TASK も記録する） | — | 09 §3.1 の6、§3.3、§3.5（records の順） |
| `RECORD-VERIFY-003` | 試験が失敗した結果（failed、終了コード1）も記録し、結果は failed、終了コードは1になる | `EXT-VERIFY-UNUSABLE` | 09 §3.4（failed は記録する）、§3.5、§1.4 |
| `RECORD-VERIFY-004` | failed の後の TASK も実行し、通過と失敗の記録をどちらも書いて、1つでも failed があれば結果は failed になる | `EXT-VERIFY-UNUSABLE` | 09 §3.1 の6と7、§3.5（結果の status） |
| `RECORD-VERIFY-005` | Core の結果が passed_with_warnings（設定の予約キーの警告）なら、記録の status は passed_with_warnings、結果は passed になる | — | 09 §3.4 の3、§3.5、Core の設定仕様 §5（profiles） |
| `RECORD-VERIFY-006` | inChanges は、末尾が / の changes の要素（TASK の記録の置き場、.spec/、observations/）で記録のパスが始まれば true、末尾に / のない要素、ほかの TASK の置き場、changes がない場合は false になる | — | 09 §3.5（inChanges） |
| `RECORD-VERIFY-007` | --timeout の値を Core の verify へ渡し、記録の argv に --timeout と秒を続ける（オプションは TASK の ID より前にも書ける） | — | 09 §3.3、§3.5（argv）、Core の verify §5.2 |
| `RECORD-VERIFY-008` | --timeout 3600 は範囲の上限で、引数の誤りにならず、記録の argv にその値のまま残る（Core の実効の値は設定の300秒） | — | 09 §2（--timeout の範囲）、§3.5、Core の設定仕様 §7 |
| `RECORD-VERIFY-009` | リポジトリの下位のワークスペースの中から起動しても、記録はワークスペースのルートの下に作り、パスはルートからの相対で返し、C の木の確認はリポジトリの中の位置で行う | `EXT-VERIFY-UNUSABLE`、`EXT-TREE-DIRTY` | 01 §2、09 §3.1、§3.4 の6、§3.5 |
| `RECORD-VERIFY-010` | 前のコミットの記録をコミットしてあれば、新しい HEAD のコミットの記録を別のファイルに作り、前の記録を変えない | `EXT-TREE-DIRTY`、`EXT-WRITE-REFUSED` | 09 §3.1、§3.2（記録をコミットしてから実行する）、§1.1 |
| `RECORD-VERIFY-011` | 無視の設定に当たるファイルは、実行の前からあっても試験が作っても、作業ツリーの変更に数えず、記録を書く | `EXT-TREE-DIRTY`、`EXT-VERIFY-UNUSABLE` | 09 §3.2、§3.4 の7 |
| `RECORD-VERIFY-012` | 対象の TASK は、.spec/tasks/ の下のどの深さの、slug の付いた名前の文書でも、フロントマターの id で決める | `EXT-TARGET-UNAVAILABLE` | 09 §1.3、01 §4.3 |
| `RECORD-VERIFY-013` | --plan は、今の段階の verify の scope の条件から、verify がまだ通過していない TASK（記録がない、古い、失敗、current_gate でない記録だけ）を選び、取りやめた TASK、既に通過した記録のある TASK、ほかの段階の TASK、拡張のフィールドに誤りのある TASK を除いて記録する | — | 10 §9 の3と4、08 §2.1、§5.1 |
| `RECORD-VERIFY-014` | --plan は、quality の条件からは、x-risk が Q1、Q2、Q3 の TASK だけを選び、Q0 と x-risk のない TASK を選ばない | — | 10 §9 の3（quality） |
| `RECORD-VERIFY-015` | --plan は、verify の ids と quality の両方が指す TASK を1つにまとめて ID の順に記録し、ids が指す段階の外の TASK も選び、取りやめた TASK と既に通過した TASK を除く | — | 10 §9 の3と4（ids） |
| `RECORD-VERIFY-016` | --plan の対象の TASK がすべて既に通過していれば、作業ツリーに変更があっても、何も実行せず、何も書かずに passed になる | `EXT-TREE-DIRTY` | 10 §9（対象が0件、作業ツリーの確認の順） |
| `RECORD-VERIFY-017` | --plan の PLAN に今の段階がなければ（すべて通過した done の PLAN）、対象は0件で passed になる | — | 10 §9 の2 |
| `RECORD-VERIFY-018` | --plan の今の段階の exit に verify も quality もなければ、TASK に記録がなくても対象は0件で passed になる | — | 10 §9 の3 |
| `RECORD-VERIFY-019` | --plan は PLAN の status を問わず（draft）、--timeout の値を Core へ渡す。失敗した TASK の記録も書いて failed、終了コード1になる | — | 10 §9 の2（PLAN の status は問わない）、§1（--timeout） |
| `RECORD-VERIFY-020` | --plan は Core の check を待たないので、ほかの TASK の関係の誤りで check が通過しない状態でも、選んだ TASK の verify を実行して記録する | — | 10 §9 の3（check は待たない） |
| `RECORD-VERIFY-021` | --all-phases は、最初の段階から今の段階までの TASK を合わせ、通過済みの段階の古い記録の TASK を選ぶ。2つの段階の条件が指す TASK は1つにまとめ、取りやめた TASK、既に通過した TASK、quality の Q0 の TASK を除き、今の段階より後の、通過の記録のある段階（PLAN-PASS-ORDER の違反）の TASK は選ばない | — | 10 §9（--all-phases、重複なし、後の段階） |
| `RECORD-VERIFY-022` | --all-phases は、今の段階がなければ（すべて通過した done の PLAN）すべての段階の TASK を選ぶ。オプションの順は問わない | — | 10 §9（今の段階がなければ、すべての段階） |
| `RECORD-VERIFY-023` | --all-phases の対象の TASK がすべて既に通過していれば、作業ツリーに変更があっても、何も実行せず、何も書かずに passed になる | `EXT-TREE-DIRTY` | 10 §9（手順4、対象が0件） |
| `RECORD-VERIFY-024` | --all-phases でも、今の段階より後の段階の verify の ids の TASK の欠けは見ないので、EXT-TARGET-UNAVAILABLE にならない | `EXT-TARGET-UNAVAILABLE` | 10 §9（後の段階は対象にしない） |
| `RECORD-VERIFY-025` | --all-phases がなければ、通過済みの段階の記録のない TASK を選ばず、その段階の verify の ids の TASK の欠けも見ない | `EXT-TARGET-UNAVAILABLE` | 10 §9 の2と3（今の段階だけ） |
| `REPORT-OVERDUE-001` | HEAD の時点を UTC に直した日（2027-03-01）より期間の終わりが前の、planned と active の値を使える MS を、超過の日数・ID・パスの順に返し、設定を読まない | — | 06 §3、§7 |
| `REPORT-OVERDUE-002` | MS がなければ一覧は空で passed になる | — | 06 §7 |
| `REPORT-STALE-001` | HEAD のコミットの日時から60日以上変更のない、値を使える open の note を、日数・ID・パスの順に返し、59日のもの、ほかの状態、値を使えない note、未コミットの note を除く | — | 02 §11 の3〜8、結果のフィールドの表 |
| `REPORT-STALE-002` | --note-days 30 は設定の noteDays: 90 より優先し、日数の降順（60日の NOTE-002、30日の NOTE-001）に並べる | — | 02 §11 の2、6、7 |
| `REPORT-STALE-003` | 設定の stale.noteDays: 61 を閾値とし、61日の note を含め、60日の note を除く | — | 02 §11 の2、6、01 §8 |
| `REPORT-STALE-004` | 設定がスキーマに合わなければ EXT-SCHEMA を diagnostics に入れ、状態は passed のまま既定の60日を使う | `EXT-SCHEMA` | 02 §11 の2、8 |
| `REPORT-STALE-005` | 最後の変更の日時が HEAD のコミットの日時より後の note は、日数が負になり一覧に入らない | — | 02 §11 の6 |
| `REPORT-STALE-006` | --note-days の上限の9桁（999999999）は引数の誤りでない | — | 01 §3（--note-days の字句）、02 §11 |
| `REPORT-STALE-007` | open の TASK を、TASK のコミットと JOURNAL の最後の記録の遅い方から14日以上で一覧に入れ、id・status の誤り・読めない TASK・未コミットを除き、note と同じ日数なら ID の順に並べる | — | 04 §8、02 §11 の7〜9、結果のフィールドの表 |
| `REPORT-STALE-008` | --task-days 30 は設定の taskDays: 5 より優先し、JOURNAL の最後の記録から30日の TASK を含め、29日の TASK を除く | — | 04 §8 の5、02 §11 の2 |
| `REPORT-STALE-009` | 設定の stale.taskDays: 61 を閾値とし、61日の TASK を含め、60日の TASK を除く | — | 04 §8 の5、01 §8 |
| `REPORT-STALE-010` | --task-days の上限の9桁（999999999）は引数の誤りでない | — | 01 §3、04 §8 |
| `SORT-001` | 診断は path（コードポイントの順）、line（null を先、数の昇順）、code の順に並び、同じ path・line・code は1件にまとめる | `EXT-SCHEMA`、`NOTE-REF-MISSING`、`DOC-ORPHAN`、`NOTE-SCHEMA`、`NOTE-SECTIONS`、`NOTE-FACT-EVIDENCE`、`LINK-BROKEN`、`NOTE-ATTACH-UNUSED`、`NOTE-FILE-UNKNOWN` | 01 §6.1、02 §1（行番号） |
| `SORT-002` | path が null の診断（EXT-BASE-UNAVAILABLE、EXT-CORE-CHECK-FAILED）はほかの診断より先に、code の順で並ぶ | `EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED`、`EXT-SCHEMA`、`NOTE-SECTIONS` | 01 §6.1、§9 |
| `SPIKE-LEFTOVER-001` | concluded・archived・abandoned の note の spike のパスに、ディレクトリ、ファイル、壊れたシンボリックリンクのどれかが残り、spike_retained がなければ SPIKE-LEFTOVER になる | `SPIKE-LEFTOVER`、`SPIKE-NOTE` | 05 §1（後始末）、§2 |
| `SPIKE-LEFTOVER-002` | spike_retained のある note、spike のパスに何もない note、open の note は SPIKE-LEFTOVER にならない | `SPIKE-LEFTOVER` | 05 §2 |
| `SPIKE-NOTE-001` | spike のディレクトリを spike の値に持つ値を使える note がなければ SPIKE-NOTE（値を使えない note は数えず、入れ子のワークスペースの spike も同じ） | `SPIKE-NOTE`、`NOTE-SCHEMA` | 05 §1、§2、02 §1（値を使える note） |
| `SPIKE-NOTE-002` | spike の note、kind が spike でない note の spike、sandbox の直下のファイル、sandbox の直下のシンボリックリンクは SPIKE-NOTE にならない | `SPIKE-NOTE` | 05 §1、§2（kind が spike でない note の spike も数える） |
| `SPIKE-NOTE-003` | sandbox がシンボリックリンクなら spike は0件で、spike のパスの途中がシンボリックリンクなので SPIKE-LEFTOVER にもならない | `SPIKE-NOTE`、`SPIKE-LEFTOVER` | 05 §1、§2、02 §9.1 の手順5 |
| `SPIKE-NOTE-004` | sandbox がファイルなら spike は0件である | `SPIKE-NOTE` | 05 §1 |
| `SPIKE-REF-001` | Core の文書（ADR、TASK）の本文のリンクと画像が sandbox か sandbox/ の中を指せば、参照先の有無と符号化によらず、行ごとに SPIKE-REF になる | `SPIKE-REF` | 05 §2、02 §9.1 の手順1〜4 |
| `SPIKE-REF-002` | sandbox2/ と sandbox.md、畳むと外へ出るパス、スキーム・/・# のリンク、ルートの外、インラインのコードとフェンスの中、戻せない符号化、note と JOURNAL からのリンクは SPIKE-REF にならない | `SPIKE-REF` | 05 §2 |
| `SPIKE-REF-003` | MS と PLAN の本文のリンクと画像が sandbox の中を指せば SPIKE-REF（行番号つき）になる | `SPIKE-REF`、`LINK-BROKEN` | 05 §1、§2（第3段で MS と PLAN を加えた） |
| `TASK-EXT-INVALID-001` | x-plan と x-phase の片方だけ、字句の誤り、Q0〜Q3 でない x-risk、x-risk-downgrade の余分なキー・空の値・配列、マッピングの x-plan は TASK-EXT-INVALID で、その TASK の拡張のフィールドをほかの規則に使わない | `TASK-EXT-INVALID`、`TASK-PLAN-MISSING`、`TASK-RISK-REQUIRED`、`PLAN-RISK` | 07 §5（dependentRequired）、§7（値を使う）、task-extension.schema.json |
| `TASK-EXT-INVALID-002` | x-plan と x-phase の両方、Q0 の x-risk、そろった x-risk-downgrade、reason だけの x-risk-downgrade、ほかの x- のフィールドは TASK-EXT-INVALID にならない | `TASK-EXT-INVALID` | 07 §5 |
| `TASK-PLAN-MISSING-001` | x-plan の ID の PLAN ファイルがなければ TASK-PLAN-MISSING になる | `TASK-PLAN-MISSING` | 07 §7 |
| `TASK-PLAN-MISSING-002` | x-plan の参照先が読めない PLAN ファイルなら TASK-PLAN-MISSING でなく、値を使える PLAN がちょうど1つでない（読めない、同じ ID が2つ）なら PLAN-PHASE-UNKNOWN を判定しない | `TASK-PLAN-MISSING`、`PLAN-PHASE-UNKNOWN`、`EXT-YAML-INVALID`、`EXT-ID-DUPLICATE` | 07 §1、§2、§7 |
| `TASK-RISK-FLOOR-001` | x-risk が重なる最低帯の最大より低く、x-risk-downgrade がそろっていなければ TASK-RISK-FLOOR になる | `TASK-RISK-FLOOR` | 07 §6.1（最も高い帯）、§6.2、§5（そろっている） |
| `TASK-RISK-FLOOR-002` | 最低帯と同じか高い x-risk、そろった x-risk-downgrade、done の TASK、重なる項目だけの最大は TASK-RISK-FLOOR にならない | `TASK-RISK-FLOOR` | 07 §6.1、§6.2 |
| `TASK-RISK-LOWERED-001` | 基準版の x-risk より低くするか消し、x-risk-downgrade がそろっていなければ、TASK の状態や基準版のほかのフィールドの誤りによらず TASK-RISK-LOWERED になる | `TASK-RISK-LOWERED` | 07 §6.2（利用者の決定: 消すことも下げたとし、状態によらず当てる） |
| `TASK-RISK-LOWERED-002` | そろった x-risk-downgrade のある引き下げ、引き上げ、同じ帯、基準版に x-risk がない、基準版の x-risk が帯でない、今の TASK が TASK-EXT-INVALID の場合は TASK-RISK-LOWERED にならない | `TASK-RISK-LOWERED`、`TASK-EXT-INVALID` | 07 §5、§6.2 |
| `TASK-RISK-LOWERED-003` | 解決できない --base では、基準版を使う TASK-RISK-LOWERED、MS-TRANSITION、PLAN-TRANSITION を行わない | `TASK-RISK-LOWERED`、`MS-TRANSITION`、`PLAN-TRANSITION`、`EXT-BASE-UNAVAILABLE`、`EXT-CORE-CHECK-FAILED` | 01 §9、06 §5、07 §7 |
| `TASK-RISK-REQUIRED-001` | open で x-plan がなく、changes が最低帯の paths と重なる（配下のファイル、末尾の / のない src、末尾の / のない src/auth）TASK に x-risk がなければ TASK-RISK-REQUIRED になる | `TASK-RISK-REQUIRED` | 07 §6.1（重なり）、§6.2、01 §8 |
| `TASK-RISK-REQUIRED-002` | 重ならない changes（src2/、src/authz/、大文字の SRC/auth/）、changes のない TASK、done の TASK、x-risk のある TASK は TASK-RISK-REQUIRED にならず、x-plan のある TASK は PLAN-RISK になる | `TASK-RISK-REQUIRED`、`PLAN-RISK` | 07 §6.1、§6.2（open の TASK だけ）、§7 |
| `TASK-SIZE-001` | 81行か3,001字の TASK（入れ子のディレクトリを含む）は TASK-SIZE になる | `TASK-SIZE` | 02 §10.3 |
| `TASK-SIZE-002` | ちょうど80行、ちょうど3,000字の TASK は TASK-SIZE にならない | `TASK-SIZE` | 02 §10.3（超えた場合だけ） |
| `TASK-SIZE-003` | 設定の task.lines: 12 を使い、13行の TASK は TASK-SIZE、12行の TASK はならない | `TASK-SIZE` | 01 §8、02 §10.3 |
| `TEXT-001` | --format を省けば text の形で、failed なら終了コード1になる | — | 01 §3（既定は text）、§6.2 |
| `TEXT-002` | report --stale も --format を省けば text の形で、終了コード0になる | — | 01 §3、02 §11 の8 |
| `TEXT-003` | report --overdue も --format を省けば text の形で、終了コード0になる | — | 01 §3、06 §7 の6 |
| `TEXT-004` | plan status も --format を省けば text の形で、終了コード0になる | — | 01 §3、08 §1 の4 |
| `TEXT-005` | plan next も --format を省けば text の形で、終了コード0になる | — | 01 §3、08 §1 の4 |
| `TEXT-006` | record verify も --format を省けば text の形で、記録を書き、failed なら終了コード1になる | — | 01 §3、09 §3.5 |
| `TEXT-007` | journal add も --format を省けば text の形で、JOURNAL を書き、終了コード0になる | — | 01 §3、09 §4.5 |
| `TEXT-008` | journal add の TASK がないときも --format を省けば text の形で、何も書かず、終了コード3になる | — | 01 §3、§6.2、09 §1.3 |
| `TEXT-009` | plan new も --format を省けば text の形で、PLAN を書き、終了コード0になる | — | 01 §3、09 §5.4 |
| `TEXT-010` | plan pass の下見も --format を省けば text の形で、何も書かず、ready なら終了コード0になる | — | 01 §3、10 §7 |
| `TEXT-011` | plan pass の記録も --format を省けば text の形で、PLAN を書き、終了コード0になる | — | 01 §3、10 §7 |
| `TEXT-012` | plan pass が書いていない（確認が足りない）ときも --format を省けば text の形で、終了コード1になる | — | 01 §3、10 §7 |
| `TEXT-013` | record verify --plan も --format を省けば text の形で、対象が0件なら何も書かず、終了コード0になる | — | 01 §3、10 §9 |
| `TEXT-014` | Core の check が通過しないときの plan next も --format を省けば text の形で、終了コード1になる | — | 01 §3、08 §1 の4 |
| `TEXT-015` | Core の check が通過しないときの plan status も --format を省けば text の形で、終了コード1になる | — | 01 §3、08 §1 の4 |
| `TEXT-016` | --format を省いた graph は text の形で、mermaid の文字列（深さの既定は1）だけを標準出力へ書く | — | 11 §5（text の形）、01 §3（--format の既定）、11 §1（--depth の既定） |
| `TEXT-017` | graph の --format text は、JSON の形の mermaid と同じ文字列だけを標準出力へ書く | — | 11 §5（text の形） |
| `TEXT-018` | --format を省いた links は text の形で、空でない標準出力を書き、終了コード0になる | — | 11 §4（text の形）、01 §3 |
| `TEXT-019` | failed の graph の text の形も mermaid の文字列だけを標準出力へ書き、診断を標準エラー出力へ書き、終了コード1になる | — | 11 §5（text の形、診断は標準エラー出力）、§1 の4 |
| `TEXT-020` | graph の text の形は、置き換えた題を含む mermaid の文字列と等しい | — | 11 §5（text の形、置き換え） |
| `TEXT-021` | active の PLAN のすべての段階に通過の記録があるときの plan status も、--format を省けば text の形で、終了コード0になる | — | 01 §3、08 §8.1.2 |
| `TEXT-022` | active の PLAN のすべての段階に通過の記録があるとき（all-phases-passed）の plan next も、--format を省けば text の形で、終了コード0になる | — | 01 §3、08 §8.2（all-phases-passed） |
| `TEXT-023` | すべての段階に通過の記録がある active の PLAN に、古い verify の記録による PLAN-REGRESSION があるときの plan status も、--format を省けば text の形で、終了コード0になる | — | 01 §3、08 §7（PLAN-REGRESSION の message）、§8.1.2 |
| `TEXT-024` | すべての段階に通過の記録がある active の PLAN に、PLAN-REGRESSION があるときの plan next も、--format を省けば text の形で、終了コード0になる | — | 01 §3、08 §8.2、§8.1.2 |
| `TEXT-025` | record verify の記録に手元のパスが入っても、--format を省けば text の形で、記録を書き、passed_with_warnings なので終了コード0になる | — | 01 §3、09 §3.5.1、§1.4 |
| `VERSION-001` | --version は版を標準出力へ書き、終了コード0になる | — | 01 §3（--version） |
| `WORKSPACE-001` | --workspace の相対パスのワークスペースを検査し、パスはそのワークスペースのルートからの相対で返す | `NOTE-SECTIONS` | 01 §2 の1と2、結果のパス |
| `WORKSPACE-002` | ワークスペースの下のディレクトリから起動しても、親の方向へ .spec/bitz.yaml を探し、パスはワークスペースのルートからの相対で返す | `NOTE-SECTIONS` | 01 §2 の1と2 |

規範の節は、`01` が `01_共通契約.md`、`02` が `02_note.md`、`03` が `03_fixtureの形式.md`、`04` が `04_journal.md`、`05` が `05_spike.md`、`06` が `06_ms.md`、`07` が `07_plan.md`、`08` が `08_plan_status.md`、`09` が `09_write_commands.md`、`10` が `10_plan_pass.md`、`11` が `11_links.md`、`12` が `12_glossary.md`、`13` が `13_doc_build.md` を指す。
