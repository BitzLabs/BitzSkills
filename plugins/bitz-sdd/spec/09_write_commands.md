# 書くコマンド

本書は、拡張の文書と記録を書くコマンド（`bitz-sdd record verify`、`bitz-sdd journal add`、`bitz-sdd plan new`）を定める（第5段の前半）。
設計の経緯は提案37 §3.4、§3.6.1、§3.6.3、§3.10、§4 にある。用語は [02_note.md](02_note.md) §1 による。

段階の通過を記録する `plan pass` と、`plan status --run-verify` は、第5段の後半で加える。

利用者の決定（2026-12-13）:

- 第5段を2回に分け、前半は機械的に書ける3つのコマンドとする。
- `verify` の記録は、コミットの ID を持つ。記録を含む PR は、ID が変わらないようにマージコミットで統合する（§3.6）。

## 1. 共通の決まり

### 1.1 書くもの

- 3つのコマンドが作るか追記するのは、下の表のファイルと、そのために要るディレクトリだけである。Core の仕様文書、拡張の設定、Git のインデックスと参照、ほかのファイルを変えない。
  ステージもコミットもしない。`record verify` が起動する Core が、利用者の試験を実行して起こす変更は、これに含めない（§3.4）。

| コマンド | 書くファイル | 書き方 |
|---|---|---|
| `record verify` | `.spec/extensions/bitz-sdd/<TASK-ID>/observations/verify-<C>.json` | 新しく作る |
| `journal add` | `.spec/journal/<TASK-ID>.md` | なければ作り、あれば末尾へ足す |
| `plan new` | `.spec/plans/<PLAN-ID>.md` | 新しく作る |

- 書く中身は UTF-8（BOM なし）とし、改行は LF とする（`journal add` の追記は §4.4）。
- 結果の `status` が `error` のときは、何も書かない。途中で書けなくなったら、自分が作ったファイルとディレクトリを消し、足した部分を除いて、始める前の状態へ戻す。

### 1.2 書けるかの確認

書く前に次を確かめ、当たれば `EXT-WRITE-REFUSED` を返して書かない。パスは、当たった要素のパスとする。

1. ワークスペースのルートの下から書くファイルまでの途中の要素に、シンボリックリンクか、ディレクトリでないものがある。ない要素は、ディレクトリを作る。
2. 新しく作るファイルの場所に、何か（シンボリックリンクとディレクトリを含む）がある。**既にあるファイルは上書きしない**。確認の後に別のプロセスが作った場合も、上書きせずに同じ診断とする。
3. 足すファイルの場所に、シンボリックリンクでない通常のファイルでないものがある。
4. 権限か容量などの理由で、書けない。

ルートから順に見て、1つの書くファイルについて、最初に当たった1件だけを返す。

### 1.3 対象の TASK

`record verify` と `journal add` の `<TASK-ID>` は、その `id` を持つ Core の TASK の文書が、今の作業ツリーにちょうど1つあるものとする。文書は 01_共通契約 §4.3 の読み方で
読む（Core の `check` を待たない。04_journal §8 と同じ）。ちょうど1つでなければ `EXT-TARGET-UNAVAILABLE` を返す。パスは、なければ `null`、2つ以上あればそれぞれの文書に1件ずつとする。

### 1.4 結果

結果の形は [`schemas/write-result.schema.json`](../schemas/write-result.schema.json) による。

| フィールド | 内容 |
|---|---|
| `operation` | `record-verify`、`journal-add`、`plan-new` |
| `status` | `passed`（書いた）、`passed_with_warnings`（書いたが `warning` の診断がある）、`failed`（`record verify` だけ。§3.5）、`error`（書かなかった） |
| `written[]` | 書いたファイルの `{path, change}` を、パスの順に。`change` は `created` か `appended`。`error` なら空の配列 |
| `diagnostics[]` | 01_共通契約 §6.1 の形と並び |

コマンドごとのフィールドは、§3.5、§4.5、§5.4 による。

- 終了コードは、01_共通契約 §6.2 のとおり、`passed` と `passed_with_warnings` が0、`failed` が1、`error` が3とする。
- 次のそれぞれの手順は、番号の順に行う。1つの手順で `error` の診断が出たら、その手順の診断だけを返して止まる（後の手順の診断を混ぜない）。

## 2. コマンド

```text
bitz-sdd record verify <TASK-ID>... [--workspace <パス>] [--timeout <秒>] [--format json|text]
bitz-sdd journal add <TASK-ID> --status <状態> [--did <文>] [--result <文>] [--reason <文>] [--resume <文>] [--next <文>] [--summary <文>]
                     [--at <日時>] [--workspace <パス>] [--format json|text]
bitz-sdd plan new --title <題> (--single-phase | --phase <題>...) [--serves <MS-ID>]... [--workspace <パス>] [--format json|text]
```

次は引数の誤り（終了コード4。01_共通契約 §3）とする。ファイルを見ずに、引数だけで決まるものである。

- `record` に `verify` がない、`journal` に `add` がない、`plan new` に位置の引数がある。
- `record verify` に TASK の ID（`^TASK-[0-9]{3,}$`）が1つもないか、同じ ID が2つ以上ある。`journal add` に TASK の ID がちょうど1つない。字句に合わない ID がある。
- `--timeout` の値が `^[1-9][0-9]{0,3}$` に合わないか、3600 を超える（Core の `verify` と同じ範囲）。
- `journal add` に `--status` がない。`--at` の値が、04_journal §4.3 の日時の形と範囲に合わない。項目の値（§4.2）から作ったマッピングが、`journal-entry.schema.json` に合わない
  （`状態` の語彙の誤り、`停止` での止まった理由の欠けなど）。項目の値が、前後の空白（Python の `str.strip`）を除くと空になる。
- `plan new` に `--title` がない。`--single-phase` と `--phase` のどちらもないか、両方ある。題が、前後の空白を除いた後に `plan-frontmatter.schema.json` の `title` と `phases[].title` の形に
  合わない。`--serves` の値が `^MS-[0-9]{3,}$` に合わないか、同じ値が2つ以上ある。
- 項目の値と題に、制御文字（Unicode の一般カテゴリの `Cc`。項目の値では、LF とタブと、LF の直前の CR を除く）、U+2028、U+2029、UTF-8 で表せない文字（孤立したサロゲート）がある。

`--phase` と `--serves` は、2回以上指定できる。ほかのオプションは、01_共通契約 §3 のとおり1回だけとする。

## 3. `record verify`

TASK ごとに Core の `verify` を実行し、その結果を、08_plan_status §3.1 の verify の記録として保存する。

### 3.1 手順

1. ワークスペースを決め、Core の `doctor` を実行する（01_共通契約 §2、§4.2 の1。`check` は実行しない）。
2. **対象のコミット** C を `HEAD` のコミットとする。Git を起動できない、ワークスペースが Git のリポジトリの中にない、`HEAD` を解決できない、C が40桁の小文字の16進数でない
   （記録の形が40桁に限るため。08_plan_status §3.1 の注記）場合は、`EXT-GIT-UNAVAILABLE`（パスは `null`）とする。
3. 対象の TASK を決める（§1.3）。当たる TASK があれば、その全部の診断を返す。
4. 作業ツリーがきれいなことを確かめる（§3.2）。
5. 対象の TASK のすべてについて、記録を書けることを確かめる（§1.2）。当たる TASK があれば、その全部の診断を返す。
6. TASK の ID のコードポイントの順に、1つずつ Core の `verify` を実行し、結果を確かめる（§3.3、§3.4）。1つでも使えなければ、残りを実行せずに止まる。
7. すべての記録をまとめて書く（§3.5）。

全部を実行してから書くのは、1つ目の記録を書くと作業ツリーがきれいでなくなり、次の結果が `dirty: true` になって受け付けられないためである。

### 3.2 作業ツリーの確認

`git --no-optional-locks status --porcelain=v1 -z --untracked-files=all --ignore-submodules=none` を、ワークスペースのルートを作業ディレクトリとして起動し、出力が空でなければ
`EXT-TREE-DIRTY`（パスは `null`）を返す。ワークスペースの外を含む、リポジトリの全体を見る。無視の設定に当たるファイルは数えない。Git が失敗すれば `EXT-GIT-UNAVAILABLE` とする。

- 前の `record verify` の記録をまだコミットしていない場合も、これに当たる。同じコミットで採り直すときは、前の記録を消してから実行する。記録をコミットしてから実行すれば、
  新しいコミットの記録になる。
- サブモジュールごとの `ignore` の設定によらず、サブモジュールの変更を見る（08_plan_status §2.3 と同じ理由）。

### 3.3 Core の実行

`<Core> verify <TASK-ID> --format json` を、`--timeout <秒>` があればそれを続けて、01_共通契約 §4.1 のとおり起動する。`--report` は付けない。TASK ごとに1回ずつ起動し、
複数の TASK を1回の `verify` にまとめない（まとめると、どの TASK の結果かを記録の `status` で表せないため）。

### 3.4 使える結果

次のどれかに当たれば、その結果は使えないものとし、`EXT-VERIFY-UNUSABLE` を1件返して、どの TASK の記録も書かない。パスは TASK の文書とする。

1. 起動できない。標準出力を UTF-8 の JSON のオブジェクト（キーの重複がない）として読めない。
2. 結果の `revision` が `{"commit": C, "dirty": false}` でない。
3. 結果から作った記録（§3.5）が、08_plan_status §3 の妥当な記録でない（大きさの上限を含む）。終了コードの誤りと `status` の矛盾も、ここで見つかる。
4. 実行の後に、`HEAD` のコミットが C でないか、作業ツリーがきれいでない（§3.2 と同じコマンド）。試験が、無視の設定に当たらないファイルを作るか、追跡しているファイルを変えると、これに当たる。
   確かめた中身が C と同じだと言えないためである。Git が失敗した場合も、これに当たるとする。

結果の `status` は問わない。`failed`、`blocked`、`error` の結果も、使えれば記録する（失敗を残さないと、通過した記録だけが残るため。08_plan_status §5.1 が失敗の記録を使う）。

4に当たったとき、試験が変えたファイルは、元へ戻さない。

### 3.5 記録と結果

記録は、`bitz-quality` の `core-observation.schema.json` の形の JSON を1つ持つファイルで、キーの順を下の表のとおりとし、2文字の字下げと、ASCII でない文字をそのまま書く形
（Python の `json.dumps(…, ensure_ascii=False, indent=2)` と同じ）に、LF を1つ続ける。

| キー | 値 |
|---|---|
| `operation` | `verify` |
| `status` | Core の結果の `status` |
| `exitCode` | Core の終了コード |
| `source` | `stdout`（Core の標準出力から直に取ったことを表す。08_plan_status §3.2 の証拠の `source` とは別のもので、ファイルを指さない） |
| `sha256` | Core の標準出力のバイト列の SHA-256（小文字の16進数）。整形する前の値なので、記録から計算し直すことはできない |
| `subjectCommit` | C |
| `role` | `current_gate` |
| `roleReason` | `bitz-sdd record verify が subjectCommit の作業ツリーで実行した結果` |
| `argv` | `["bitz", "verify", "<TASK-ID>", "--format", "json"]`。`--timeout` があれば、`"--timeout", "<秒>"` を続ける。実行体の部分は、`BITZ_SDD_CORE` の値によらず `bitz` と書く（機械ごとの絶対パスを残さないため） |
| `cwd` | `.`（ワークスペースのルート） |
| `rawResult` | Core の結果の JSON の全体。キーの順も変えない |
| `stderr` | Core の標準エラー出力。UTF-8 として読めないバイトは U+FFFD に置き換える |

`rawResult` には、Core が伏せ字にした試験の出力の抜粋が入る。記録はコミットするものなので、公開してよい内容かをコミットの前に確かめる（README に書く）。

結果には、§1.4 のほかに次を持つ。

| フィールド | 内容 |
|---|---|
| `commit` | C。`error` なら `null` |
| `records[]` | 書いた記録ごとに、TASK の ID の順に、`{task, path, status, exitCode, inChanges}`。`status` と `exitCode` は記録の値。`error` なら空の配列 |

- `inChanges` は、記録のパスが TASK の `changes` で許可されているか（要素が記録のパスと等しいか、末尾が `/` の要素で記録のパスが始まる。Core の `check` §7 と同じ）。
  `false` なら、その TASK の `check <TASK-ID>` が、記録を境界の外の変更（`SPEC-TASK-BOUNDARY-001`）とする。拡張は Core の文書を書き換えないので、TASK の `changes` へ
  `.spec/extensions/bitz-sdd/<TASK-ID>/` を足すかは利用者が決める（提案37 §3.6.3）。
- 結果の `status` は、書いた記録の `status` がすべて `passed` か `passed_with_warnings` なら `passed`、1つでも違えば `failed` とする。`failed` でも、記録は書いてある。

### 3.6 記録を含む PR の統合

記録は、確かめたコミットの ID をファイル名と中身に持つ。rebase merge と squash merge は ID を変えるので、統合の後に記録のコミットを解決できず、古さを判定できなくなる
（08_plan_status §5.1 で `unknown`）。記録を含む PR は、マージコミットで統合する。コマンドは統合の方法を検査できないので、使う側の決まりとして README に書く。

## 4. `journal add`

### 4.1 手順

1. ワークスペースを決める（01_共通契約 §2）。Core を呼び出さない。
2. 対象の TASK を決める（§1.3）。
3. 完了した TASK への追記かを確かめる（§4.3）。
4. JOURNAL を書けることを確かめ（§1.2）、今の JOURNAL を読み、足す内容を作って確かめる（§4.4）。
5. 書く。

### 4.2 項目

| オプション | 項目 |
|---|---|
| `--status` | `状態` |
| `--did` | `行ったこと` |
| `--result` | `検証と結果` |
| `--reason` | `止まった理由` |
| `--resume` | `再開の条件` |
| `--next` | `次に行うこと` |
| `--summary` | `要約` |

値は、CRLF を LF に直し、前後の空白（Python の `str.strip`）を除いたものとする。

記録は次の形とする。書く項目は、指定したものだけを、上の表の順に並べる。

```text
## <日時>
- <項目>: <値の1行目>
  <値の2行目以降。行の先頭に半角の空白を2つ足す。空白だけの行は空行にする>
```

日時は、`--at` があればその文字列のまま、なければ実行した時点とする。実行した時点は、機械の時間帯の `YYYY-MM-DDTHH:MM:SS±HH:MM`（秒未満を切り捨てる。時差0も `+00:00` と書く）とする。
時差に秒の端数がある時間帯では、UTC で書く。

### 4.3 完了した TASK

`--status` が `訂正` でない場合に、その TASK が完了していれば、`EXT-WRITE-REFUSED`（パスは JOURNAL のパス）を返す。完了しているかは、次のとおり決める。

- `HEAD` の版の TASK（04_journal §6 の基準版の TASK の読み方で、`--base` を指定しない場合）のうち、同じ `id` のもののどれかの `status` が `done` か `cancelled` なら、完了している。
  `HEAD` の版にその TASK がないか、すべて `open` なら、完了していない（同じ変更の中で TASK を `done` にして最後の記録を書けるようにする。04_journal §6.2 と同じ）。
- 基準版が空として扱われる場合（01_共通契約 §9）は、完了していない。
- 基準版を読めない場合（01_共通契約 §9 の `EXT-BASE-UNAVAILABLE` に当たる場合）は、今の作業ツリーの TASK の `status` が `done` か `cancelled` なら、完了しているとする。

### 4.4 足す内容

- JOURNAL がなければ、`# <TASK-ID> 経過の記録`、空行、記録の順に書く。
- JOURNAL があれば、04_journal §3 の規則で読む。読めなければ `EXT-WRITE-REFUSED` とする。今のバイト列を変えずに、末尾へ足す。最後の行が改行で終わっていなければ改行を足し、
  最後の行が空行でなければ空行を1つ足してから、記録を書く（空のファイルには、JOURNAL がない場合と同じ内容を足す）。足す改行は、今のファイルの最後の改行が CRLF なら CRLF、それ以外は LF とする。
- 足した後の全体を 04_journal §3〜§4 の規則で読み直し、次のどれかに当たれば `EXT-WRITE-REFUSED` とする。
  1. 読めない（1 MiB を超えるなど）。
  2. 記録が、足す前の記録（文字列が順に等しいもの）と、新しい1件だけでない。前の記録に閉じていないコードブロックがある場合と、値の中に見出しに見える行がある場合に当たる。
  3. 新しい記録に `JOURNAL-FORMAT` か `JOURNAL-ENTRY` の違反があるか、見出しの名前が日時と、読んだ項目と値が §4.2 で書いたものと等しくない。

`EXT-WRITE-REFUSED` のパスは、いずれも JOURNAL のパスとする。前からある記録の `JOURNAL-FORMAT` などの違反は、ここでは報告せず、lint に任せる。

### 4.5 結果

§1.4 のほかに、`task`（TASK の ID）と `at`（見出しの日時の文字列）を持つ。`error` なら、どちらも `null` とする。

新しい記録が `JOURNAL-ORDER`（04_journal §5）に当たれば、書いたうえで、その診断（行は新しい記録の見出しの行）を `diagnostics` に入れ、`passed_with_warnings` とする。
後から気付いたことを、起きた日時で書けるようにするためである。

## 5. `plan new`

### 5.1 手順

1. ワークスペースを決める（01_共通契約 §2）。Core を呼び出さない。
2. `--serves` の各 ID の MS ファイル（07_plan §1）があることを確かめる。ない ID ごとに `EXT-TARGET-UNAVAILABLE`（パスは `null`）を1件返す（同じ `path`、`line`、`code` なので、
   01_共通契約 §6.1 により1件にまとまる。`message` にすべての ID を書く）。
3. 新しい ID を決める（§5.2）。
4. 書けることを確かめ（§1.2）、書く（§5.3）。

### 5.2 ID

`.spec/plans/` の直下の、名前が PLAN ファイルの形（07_plan §1 の `^PLAN-[0-9]{3,}(-.+)?\.md$`）に合うエントリ（種類によらない）の番号の、最も大きいものに1を足す。なければ1とする。
番号は10進の整数として比べ、3桁に満たなければ0を前に足して3桁にする。`.spec/plans` が、シンボリックリンクでないディレクトリでなければ、番号を決めずに §1.2 の1とする。

別のブランチで同じ番号を採ることは防げない。統合の後に lint の `EXT-ID-DUPLICATE` で見つかる。

### 5.3 ひな形

```text
---
id: PLAN-001
title: "ログイン機能の公開"
status: draft
relations:
  serves: [MS-001]
phases:
  - id: P1
    title: "実装と検証"
    exit:
      - tasks: done
      - quality: {scope: phase}
---

# PLAN-001 ログイン機能の公開
```

- `relations` は、`--serves` があるときだけ書き、値を引数の順に `, ` でつなぐ。
- 段階は、`--single-phase` なら題が `実装と検証` の1つ、`--phase` なら引数の順に1つずつとし、ID を `P1`、`P2`、… とする。`exit` は、どの段階も上の2つとする。
  ほかの条件（`manual`、`spec` など）は、`draft` の間に人が書き足す。
- 題は、前後の空白（Python の `str.strip`）を除き、`\` を `\\`、`"` を `\"` に置き換えて、二重引用符で囲む。H1 には、置き換えず囲まずに書く。
- ファイルは、`---` の行で始まり、H1 の行の LF で終わる。
- 作った内容を 07_plan の規則で読み直し、値を使える PLAN でないか、`PLAN-SCHEMA` に当たるか、`title` か段階の題が引数と等しくなければ、`EXT-WRITE-REFUSED`（パスは書くファイル）とする。

### 5.4 結果

§1.4 のほかに、`plan`（`{id, path, status}`。`status` は `draft`）を持つ。`error` なら `null` とする。
