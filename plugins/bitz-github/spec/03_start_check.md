# 開始の前の確認

作業ブランチを作る前に、名前、起点、作業ツリーの状態を確かめる規則を定める（REQ-020、ADR-111）。語は REQ-020 による。方針の読み取りと対象の決め方は [01_policy.md](01_policy.md) による。

## 1. コマンド `start-check`

```text
python3 <スキル>/scripts/github_setup.py start-check <ブランチの名前> [--repo <owner>/<repo>] [--format json|text]
```

- 引数の規則は 01_policy §5 と同じとする。`--draft` は受け付けない。名前はちょうど1つ指定する。
- 名前が `-` で始まる場合は、引数の誤りとする。ほかの名前の誤りは §3 で調べる。
- 01_policy §2 の段で終わった場合は、確認をせず、`errors` を示してその終了コードで終わる。
- 作業ディレクトリを含む作業ツリーを調べる。Git の作業ツリーでなければ、起点と作業ツリーの確認を「確かめられない」とする。

| `status` | 条件 | 終了コード |
|---|---|---|
| `ready` | `blocked` と `unresolved` の理由がない | 0 |
| `blocked` | `blocked` の理由が1つ以上 | 1 |
| `unresolved` | `blocked` の理由がなく、`unresolved` の理由が1つ以上。方針か対象を確かめられない場合を含む | 3 |
| `invalid` | 方針か対象の誤り | 4 |

確認は、理由が見つかっても残りを続ける。想定外の例外と `gh` を起動できない場合は、01_policy §2 と同じく終了コード3とする。

## 2. 読み取り

- GitHub への要求は GET だけとし、規則は 01_policy §3.2 と 02_check §2（一覧の読み方）による。
- `git` は、次の引数で起動する。どれも参照、索引、作業ツリーを変えない。`git fetch` は行わない。索引の更新を避けるため、`--no-optional-locks` を付け、`core.fsmonitor` を無効にする。
  利用者の設定に左右されず、サブモジュールの中でも同じ結果になるように、`status.showUntrackedFiles` を `all`、`status.renames` を `false`、`diff.ignoreSubmodules` を `none` とする。名前の変更を調べると、部分クローンでは内容の取得が起きるためである。
  `git status` だけは、`core.ignoreCase` も `false` とする。真だと、追跡しているファイルと大文字と小文字だけが違う、追跡していないファイルが示されない。

| 名前 | 読み取り |
|---|---|
| 既定のブランチの先頭 | `repos/<owner>/<repo>/git/ref/heads/<既定のブランチ>` |
| GitHub のブランチ | `repos/<owner>/<repo>/branches`（一覧）の `name` |
| 名前の正しさ | `git check-ref-format refs/heads/<名前>` |
| 手元のブランチ | `git for-each-ref` で `refs/heads/` の名前と、`git worktree list` に現れるブランチの名前（まだコミットのないブランチを含む） |
| リモート | 01_policy §3.1 と同じ |
| 手元の起点 | `refs/remotes/<リモート>/<既定のブランチ>` が指すコミット |
| 作業ツリーの変更 | `git status --porcelain=v2 -z --untracked-files=all --ignore-submodules=none` |
| 途中の操作 | `git rev-parse --git-path` で求めた場所の有無。マージは `MERGE_HEAD`、チェリーピックは `CHERRY_PICK_HEAD`、打ち消しは `REVERT_HEAD`、リベースは `rebase-merge` か `rebase-apply`。`sequencer` があれば、`sequencer/todo` の注釈でない最初の命令が `pick`（`p`）ならチェリーピック、`revert` なら打ち消しの途中とする |
| 変更を見ない指定 | `git ls-files -v -z`。`assume-unchanged` のファイル（印が小文字）と、作業ツリーに実際にある `skip-worktree` のファイル（印が `S` か `s`）の件数。サブモジュールの中は調べない |
| メインの作業ツリー | `git worktree list --porcelain -z` の最初の項目 |
| 除外 | メインの作業ツリーのルートで `git check-ignore -q -- <置き場所>/`。0は除外、1は除外でない、ほかは読めない |

Git の失敗は「確かめられない」とし、標準エラー出力の文を写さない。

- `sequencer` の種類が分からなければ、途中の操作があるものとし、`inProgress` に `sequencer` と示す。複数のコミットのチェリーピックでは、途中のコミットを終えると `CHERRY_PICK_HEAD` が消え、`sequencer` だけが残る。
- `git worktree list -z` を使うので、Git 2.36 以上を前提とする。古い版では、名前の衝突と置き場所を「確かめられない」とする。
- 利用者が `submodule.<名前>.ignore` で名前を指定して無視している、入れ子のサブモジュールの変更は、数えられないことがある。
- `core.ignoreCase` が真で、除外の規則と大文字と小文字だけが違うファイルは、Git 自身は除外するが、追跡していないファイルとして数える。
- `core.fileMode` が `false` なら、実行の権限だけの変更は数えられない。ファイルシステムの性質を表す設定なので、替えない。
- 取り出していないサブモジュールの場所の中と、追跡しているディレクトリの中の別のリポジトリは、数えられない（消す前の確認では調べる。05_cleanup_check §4）。
- 権限がなくて読めないディレクトリの中の、追跡していないファイルは、数えられない。
- 更新日時だけが変わったファイルがあると、ふつうの `git status` と同じように、利用者が設定した clean フィルターが起動することがある。
- サブモジュールなど、一覧の最初の項目が作業ツリーでなく Git のディレクトリを指す場合は、そこから `git rev-parse --show-toplevel` でルートを求め直す。
- 参照の保存の形が `reftable` のリポジトリでは、チェリーピックと打ち消しの途中を、上の方法では見つけられないことがある。その場合も、作業ツリーの変更は数える。
- `GIT_DIR` などの環境変数があれば、`git` の通常の動作に従う。

## 3. 名前の確認

次のどれかに当たれば `blocked` の理由とする。当たるものをすべて示す。

| コード | 条件 |
|---|---|
| `NAME-INVALID` | Git のブランチの名前として正しくないか、`HEAD` である |
| `NAME-DEFAULT` | 既定のブランチと、大文字と小文字の違いを除いて同じ |
| `NAME-PREFIX` | 方針の `branch.prefixes` のどれでも始まらないか、その後ろが空 |
| `NAME-STYLE` | `branch.nameStyle` が `kebab` で、後ろの部分が `^[a-z0-9]+(-[a-z0-9]+)*$` に合わない |
| `NAME-EXISTS` | 大文字と小文字の違いを除いて同じ名前のブランチが、手元か GitHub にある |
| `NAME-CONFLICT` | 手元か GitHub のブランチと、一方がもう一方に `/` を加えたもので始まる関係にある（大文字と小文字の違いを除く） |

- 「後ろの部分」は、合った `branch.prefixes` のうち最も長いものの後ろとする。`branch.prefixes` がないか、どれにも合わなければ、最初の `/` の後ろ（`/` がなければ全体）とする。
- `NAME-INVALID` なら、`NAME-EXISTS` と `NAME-CONFLICT` は調べない。`NAME-DEFAULT` なら、同じ既定のブランチを `NAME-EXISTS` に数えない。
- GitHub のブランチの一覧を最後まで読めず、読めた範囲に当たるものがなければ「確かめられない」とする。
- TASK と Issue の番号の入れ方は調べない。

## 4. 起点の確認

- 対象のリポジトリを指すリモートは、URL が 01_policy §3.1 の形で、`owner/repo` が対象のリポジトリの名前（大文字と小文字を区別しない）と等しいものとする。フォークで作業する場合は、`--repo` で統合先を指定すれば、統合先を指すリモートが使われる。
- 接続先を URL から決められない SSH のリモート（01_policy §3.1）で、形が `<ホスト>:<パス>` か `ssh://` で、パスが対象のリポジトリの `owner/repo`（末尾の `.git` を除き、大文字と小文字を区別しない）と等しいものを、**別名のリモート**とする。
  別名のリモートの手元の起点が既定のブランチの先頭と等しければ、起点を確かめられたものとする。コミットの ID が等しければ、接続先によらず中身が同じためである。
- 確かめられたリモートがなく、別名のリモートか、取得用の URL を得られないリモートがある場合は、`BASE-MISSING` と `BASE-OUTDATED` の代わりに「確かめられない」とし、取得が要るかもしれないことを示す。ただし、対象のリポジトリを指すリモートに手元の起点があり、先頭と違う場合は `BASE-OUTDATED` とする。
- リポジトリの名前が変わり、リモートの URL が古い名前のままなら、`BASE-MISSING` になる。
- そのようなリモートが複数あれば、手元の起点が既定のブランチの先頭と等しいものが1つでもあればよい。
- `BASE-MISSING`: そのようなリモートがないか、どれにも手元の起点がない。
- `BASE-OUTDATED`: 手元の起点が、既定のブランチの先頭と違う。両方のコミットの ID と、`git fetch <リモート>` が要ることを示す。
- 手元の起点は、標準の置き場所（`refs/remotes/<リモート>/`）だけを見る。取得の設定を変えて別の場所に置いている場合は、ないものとする。

## 5. 始める場所の確認

1. 作業ツリーの変更か途中の操作があるか、`worktree.use` が `always` なら `worktree`、そうでなければ `current` とする。変更の有無か途中の操作のどちらかを読めなければ「確かめられない」とし、`always` でなければ始める場所も決めない。
2. `worktree` で、`worktree.use` が `never` なら `WORKTREE-NOT-ALLOWED` とする。
3. `worktree` で、`never` でなければ、置き場所（`worktree.directory`）を確かめる。

| コード | 条件 |
|---|---|
| `WORKTREE-DIRECTORY` | 置き場所か、その途中が、シンボリックリンクであるか、ディレクトリでないものとしてある |
| `WORKTREE-NOT-IGNORED` | 置き場所が Git の管理から除外されていない |

- 置き場所の基準は、確認を実行した場所によらず、メインの作業ツリーのルートとする。まだないディレクトリでもよい。末尾に `/` を付けて調べるので、ディレクトリだけに当たる除外の規則にも合う。
- 置き場所の中に Git が追跡しているファイルがあれば、除外されていないものとする。
- メインの作業ツリーがない（bare の）リポジトリでは「確かめられない」とする。

## 6. JSON の結果

キーはこの順に、値がない場合も `null` か空の配列で書く。末尾に改行を1つ付ける。

| キー | 値 |
|---|---|
| `schemaVersion`、`operation` | `"1.0"`、`"start-check"` |
| `status` | §1 の表 |
| `repository`、`source` | 01_policy §5.1 と同じ |
| `branch` | 候補の名前 |
| `base` | `branch`（既定のブランチ）、`commit`（その先頭）、`local`（リモートごとの `remote` と `commit` の配列。名前の順） |
| `startIn` | `current`、`worktree`、`null` |
| `worktree` | `use`、`directory`（方針の値か、省いたときの値） |
| `changes` | `staged`、`unstaged`、`untracked`、`unmerged` の件数と、`inProgress`（`merge`、`rebase`、`cherry-pick`、`revert`、`sequencer` の配列）。読めなければ `null` |
| `blocked`、`unresolved` | 理由の配列。各要素は `code` と `message`。`code`、`message` の順に並べる |
| `notices` | 確かめていないことの文の配列。ほかの作業が同時に進んでいるかと、文書の番号の重なりは、いつも示す。変更を見ない指定のあるファイルがあれば、その件数と、変更があっても数えていないことを示す。指定を読めなければ、そのことを示す |
| `errors` | 01_policy §5.1 と同じ |

- `unresolved` の `code` は、確かめられなかった確認により、`NAME-UNRESOLVED`、`BASE-UNRESOLVED`、`CHANGES-UNRESOLVED`、`WORKTREE-UNRESOLVED` のどれかとする。
- `base.local` には、別名のリモートも載せる。手元の起点がないリモートも `commit` を `null` として載せる。1つの理由に示すブランチの名前は5件までとし、残りは件数だけを示す。
- 変更されたファイルの名前は示さない。件数だけを示す。
- 表示の安全は 01_policy §5.3 による。リモートの名前は、01_policy §3.1 の規則（URL の形の名前を示さない）による。

## 7. テキストの結果

`status`、候補の名前、始める場所を先に示し、`blocked`、`unresolved`、確かめていないことの順に並べる。始める場所が `worktree` なら、置き場所を示す。実行するコマンドは組み立てない。
