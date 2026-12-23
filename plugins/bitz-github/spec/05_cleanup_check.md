# 片付けの前の確認

作業ブランチとワークツリーを消す前に、失う作業がないかを確かめる規則を定める（REQ-022、ADR-111）。語は REQ-022 による。方針の読み取りと対象の決め方は [01_policy.md](01_policy.md)、作業ツリーの読み取りは [03_start_check.md](03_start_check.md) による。

## 1. コマンド `cleanup-check`

```text
python3 <スキル>/scripts/github_setup.py cleanup-check <ブランチの名前> [--repo <owner>/<repo>] [--format json|text]
```

- 引数の規則は 01_policy §5 と同じとする。`--draft` は受け付けない。名前はちょうど1つ指定し、`-` で始まる名前は引数の誤りとする。`refs/heads/` を付けない。
- 01_policy §2 の段で終わった場合は、確認をせず、`errors` を示してその終了コードで終わる。
- 手元に、大文字と小文字も等しい `refs/heads/<名前>` がなければ（名前として正しくない場合と、`main~1` のような式を含む） `BRANCH-NOT-FOUND`（`invalid`、終了コード4）とする。Git の失敗や、Git のリポジトリの外での実行のために有無を確かめられないか、参照が壊れていてコミットを読めなければ `GIT-UNRESOLVED`（`unresolved`、終了コード3）とする。

| `status` | 条件 | 終了コード |
|---|---|---|
| `safe` | `unsafe` と `unresolved` の理由がない | 0 |
| `unsafe` | `unsafe` の理由が1つ以上 | 1 |
| `unresolved` | `unsafe` の理由がなく、`unresolved` の理由が1つ以上。方針、対象、ブランチを確かめられない場合を含む | 3 |
| `invalid` | 方針、対象の誤り、ブランチがない | 4 |

- 理由が見つかっても、残りの確認を続ける。想定外の例外と `gh` を起動できない場合は、終了コード3とする。
- **`safe` でも、`confirmation.required` が真なら、人の確認なしに消してはならない。** テキストの結果では、`status` のすぐ後に示す。

## 2. 読み取り

- GitHub への要求は GET だけとし、規則は 01_policy §3.2 と 02_check §2 による。
- `git` は 03_start_check §2 と同じ引数で起動し、参照、索引、作業ツリーを変えない。置き換えの参照（`refs/replace/`）で履歴が違って見えないように、`--no-replace-objects` も付け、`info/grafts` も使わない。部分クローンで、手元にないコミットの取得が起きないように、通信を禁じる。
- `git status` は、権限のないディレクトリを飛ばしても成功で終わる。標準エラー出力にその警告があれば、読めなかったものとする。警告の文は写さない。

| 名前 | 読み取り |
|---|---|
| 起点 | 方針を読んだときの、既定のブランチの先頭。終わりに読み直す |
| 対象のブランチの先頭 | `git rev-parse --verify` で `refs/heads/<名前>` のコミット。始めと終わりに読む |
| 祖先の関係 | `git merge-base --is-ancestor <対象の先頭> <起点>`。0は祖先、1は祖先でない、ほかは読めない |
| 浅い履歴 | `git rev-parse --is-shallow-repository` |
| 統合済みの PR | `repos/<owner>/<repo>/commits/<対象の先頭>/pulls`（一覧）。422で `message` が `No commit found for SHA:` で始まれば（1ページ目だけ）、GitHub にそのコミットがなく、PR もないと確かめられたものとする |
| 起点にないコミット | `git rev-list <対象の先頭> --not <起点>` |
| ワークツリーの一覧 | `git worktree list --porcelain -z` |
| 途中のブランチ | §4 |
| 作業ツリーの変更、途中の操作、変更を見ない指定 | 03_start_check §2 と同じ。二分探索は `BISECT_LOG` |
| 無視されるファイル | `git status --porcelain=v2 -z --ignored=traditional --untracked-files=normal` の、無視される項目（ディレクトリは、まとめて1件） |
| サブモジュール | `git ls-files -s -z` のモード160000のパスのうち、作業ツリーのその場所に `.git` があるもの |

## 3. 統合の証拠

- **履歴（`ancestor`）**: 対象の先頭が、起点と等しいか、起点の祖先である。
- **PR（`pull-request`）**: 統合済みの PR の一覧に、`merged_at` があり、`base.ref` が既定のブランチ、`base.repo.full_name` が対象のリポジトリ（大文字と小文字を区別しない）、`head.sha` が対象の先頭と等しいものがある。先頭のブランチの名前と、フォークかどうかは問わない。先頭のコミットが等しければ、中身が同じためである。

それぞれを、ある、ない、確かめられない、のどれかとする。

- 履歴は、起点のコミットが手元にない場合と、浅い履歴で祖先でないと出た場合に「確かめられない」とする。
- PR は、一覧を最後まで読めず、読めた範囲に証拠がない場合と、一覧の要素の形が違う場合に「確かめられない」とする。

| 種類 | コード | 条件 |
|---|---|---|
| `unsafe` | `NOT-MERGED` | どちらも「ない」。起点にないコミットの数と、新しい順に10件までの ID を示す |
| `unresolved` | `EVIDENCE-UNRESOLVED` | 「ある」がなく、どちらかが「確かめられない」。起点のコミットが手元になければ、取得が要ることを示す |
| 確認 | `NO-PULL-REQUEST` | 履歴の証拠だけがあり、PR の証拠がないか確かめられない。まだコミットのない、作ったばかりのブランチと見分けられないためである |

同じ変更のコミットが起点にあるかは調べない（ADR-111 の Decision 8）。

## 4. 使うワークツリー

Git の共通のディレクトリ（`git rev-parse --git-common-dir`）と、その `worktrees/` の下のすべての管理用のディレクトリについて、次のどれかに当たるものを、対象のブランチを使うワークツリーとする。

- ワークツリーの一覧の `branch` が `refs/heads/<名前>` である
- `rebase-merge/head-name` か `rebase-apply/head-name` の内容が `refs/heads/<名前>` である
- `rebase-merge/update-refs` に、`refs/heads/<名前>` と等しい行がある
- `BISECT_START` の内容が、`<名前>` か `refs/heads/<名前>` である

管理用のディレクトリとワークツリーの場所は、管理用のディレクトリの `gitdir` で結び付ける。共通のディレクトリ自身は、メインの作業ツリーとする。
どれかのファイルが、あるのに読めないか、一覧を読めないか、一覧と管理用のディレクトリを結び付けられないか、取り出しているものを読めないワークツリーがあれば、対象のブランチを使っているかを決められないので `WORKTREE-UNRESOLVED` とする。
使うワークツリーの場所の `.git` が、その管理用のディレクトリを指さなければ、場所がないものとする。

使うワークツリーごとに、次を調べる。

| 種類 | コード | 条件 |
|---|---|---|
| `unsafe` | `CHANGES` | 索引か作業ツリーの変更、追跡していないファイル、途中のマージ、リベース、チェリーピック、打ち消し、列（`sequencer`）、二分探索のどれかがある |
| `unsafe` | `WORKTREE-LOCKED` | ロックされている |
| `unsafe` | `WORKTREE-NESTED` | メインの作業ツリーでなく、その中に、ほかのワークツリーの登録された場所がある（実在するかは問わない） |
| `unresolved` | `WORKTREE-UNRESOLVED` | 場所がないか、上のどれかを読めない |
| `unresolved` | `HIDDEN-FILES` | 変更を見ない指定のファイルがある（03_start_check §2 と同じ数え方） |
| 確認 | `IGNORED-FILES` | メインの作業ツリーでなく、無視されるファイルがある。件数と、名前の順に10件までのパスを示す |
| 確認 | `SUBMODULES` | メインの作業ツリーでなく、取り出したサブモジュールがある。中のコミットが送られているかは調べない |

メインの作業ツリーは消せないので、中のファイルについての確認は求めない（件数は示す）。変更とロックは同じに調べる。

## 5. そのほかの条件

| 種類 | コード | 条件 |
|---|---|---|
| `unsafe` | `BRANCH-DEFAULT` | 既定のブランチと、大文字と小文字の違いを除いて同じ名前である |
| `unresolved` | `STATE-CHANGED` | 始めと終わりで、対象の先頭か起点が違うか、終わりの値を読めない |

## 6. JSON の結果

キーはこの順に、値がない場合も `null` か空の配列で書く。末尾に改行を1つ付ける。

| キー | 値 |
|---|---|
| `schemaVersion`、`operation` | `"1.0"`、`"cleanup-check"` |
| `status` | §1 の表 |
| `repository`、`source` | 01_policy §5.1 と同じ |
| `branch` | `name`、`commit`（始めに読んだ先頭） |
| `base` | `branch`（既定のブランチ）、`commit`（起点） |
| `confirmation` | `required`（真偽値。ブランチを読めなければ `null`）と `reasons`（`code`、`message` の配列） |
| `evidence` | `ancestor`（真偽値。確かめられなければ `null`）と `pullRequests`（証拠になった PR の番号の配列。確かめられなければ `null`） |
| `unmerged` | 起点にないコミットの `count` と `commits`（10件までの ID）。`NOT-MERGED` の場合だけで、読めない場合とほかの場合は `null` |
| `worktrees` | 使うワークツリーの配列。`path`（分からなければ `null`）、`main`（メインの作業ツリーか）、`current`（確認を実行した場所か）、`locked`（分からなければ `null`）、`changes`（03_start_check §6 の形に、`inProgress` の `bisect` を加えたもの。読めなければ `null`）、`ignored`（件数。読めなければ `null`） |
| `unsafe`、`unresolved` | 理由の配列。各要素は `code` と `message` |
| `notices` | 確かめていないことの文の配列 |
| `errors` | 01_policy §5.1 と同じ |

- 理由は `code`、`message` の順に並べ、重複を除く。`worktrees` は `path` の順に並べる。
- `notices` には、いつも次を示す: ブランチとワークツリーを誰が作ったか、リモートのブランチの有無、stash にある変更は、確かめていない。
- 変更されたファイルと追跡していないファイルの名前は示さず、件数だけを示す。無視されるファイルだけは、何を失うかを人が判断できるように、パスを示す。
- `path` は、手元の環境の絶対パスを含む。PR やコメントに写さないように、スキルで扱う（REQ-023 AC-09）。
- 表示の安全は 01_policy §5.3 による。

## 7. テキストの結果

`status`、人の確認の要否、ブランチの名前と先頭のコミット、統合の証拠を先に示し、`unsafe`、`unresolved`、人の確認が要る理由、使うワークツリー、確かめていないことの順に並べる。削除のコマンドは組み立てない。
