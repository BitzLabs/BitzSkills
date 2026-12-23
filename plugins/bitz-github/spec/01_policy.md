# 方針ファイル

方針ファイルの形と、読み取りの規則を定める（REQ-016）。語は REQ-016 による。

## 1. 置き場と読み方

- 方針ファイルは `.github/bitz-github.toml` とする。
- TOML 1.0、BOM のない UTF-8、16 KiB 以下とする。上限は、点でつないだ長いキーなどで、解析が多くのメモリを使うことを防ぐ大きさにする。
- 秘密情報を書かない。道具は、書かれていないかを検査しない。

## 2. 調べる順序

次の順に調べ、最初に誤りが見つかった段で終わる。同じ段の誤りは、分かる限りすべて示す。

| 段 | 調べること | 誤りのときの終了コード |
|---|---|---|
| 1 | 引数 | 4 |
| 2 | 草案を指定した場合、草案の読み取りと検証（§4） | 4 |
| 3 | 対象のリポジトリ（§3.1） | 決められなければ4、確かめられなければ3 |
| 4 | 草案を指定しない場合、既定のブランチの版の取得（§3.2） | 方針がなければ4、確かめられなければ3 |
| 5 | 草案を指定しない場合、取得した内容の検証（§4） | 4 |

どの段でも、`gh` を起動できない場合と想定外の例外は、終了コード3とする。

## 3. 対象と読む版

### 3.1 対象のリポジトリ

扱うのは `github.com` のリポジトリだけとする。

- 引数 `--repo <owner>/<repo>` があれば、それだけを対象とし、リモートを読まない。フォークでもよい。
- なければ、作業ツリーのすべてのリモートの取得用の URL を読む。`https://github.com/<owner>/<repo>`、`git@github.com:<owner>/<repo>`、`ssh://git@github.com/<owner>/<repo>` の形
  （末尾の `.git` と `/` は省いてよい。`https` は利用者名を含んでもよい）を GitHub のリポジトリとする。ホストの名前は、大文字と小文字を区別しない。
- 次のどれかに当たるリモートは、**読めないリモート**とする。
  - 上の形に合わないが、ホストが `github.com`、`www.github.com`、`ssh.github.com` のどれかである（ポート番号が付く場合など）
  - SSH の URL（`ssh://`、`git+ssh://`、`ssh+git://`、`<ホスト>:<パス>` の形）で、上の形に合わない。SSH のホストは設定で別名を付けられ、接続先が GitHub かどうかを URL から決められないためである。GitHub でないサーバーでも同じとする
  - 取得用の URL を `git` から得られないか、ホストがあるかどうかを URL から決められない

  読めないリモートが1つでもあれば、候補の数によらず対象を決めず、読めないリモートの名前と候補を示して `--repo` を求める。URL は示さない。名前が `://` か `@` を含む場合は、名前も示さず、URL の形の名前であることだけを示す。
  `git` が URL の代わりにリモートの名前を返した場合は、URL を得られないリモートとする。
- 候補にも読めないリモートにも数えないのは、`https`、`http`、`git`、`ftp`、`ftps` の URL でホストが上の3つでないもの、`file` の URL、ローカルのパスだけとする。
  `:` を含み、最初の `:` より前に `/` がないものは、ローカルのパスではなく SSH の形とする（Git と同じ）。
- `owner/repo` の大文字と小文字だけが違うものは、同じリポジトリとする。
- 読めないリモートがなく、候補がちょうど1つで、API の応答の `fork` が `false` なら、それを対象とする。候補が0か2つ以上か、`fork` が `true` なら、候補を示して `--repo` を求める。
- `git` を起動できないか、Git の作業ツリーでなければ、候補が0の場合と同じとする。リモートの一覧を `git` から得られない場合も同じとする。
- リモートは `git remote` の一覧による。Git の設定でなく `.git/remotes/` と `.git/branches/` に置いた古い形のリモートは、対象の外とする。
- 結果に示す `owner/repo` は、API の応答の `full_name` とする。
- URL に含まれる利用者名とパスワードを、結果にもエラーにも出さない。

`owner` は英数字、ハイフン、下線（組織が管理する利用者の名前にある）、`repo` は英数字、ハイフン、下線、ピリオドだけからなる。`repo` は `.` と `..` にできない。合わない `--repo` は引数の誤りとする。

### 3.2 既定のブランチの版

1. `repos/<owner>/<repo>` の応答から `default_branch` を得る。
2. そのブランチの先頭のコミットの ID を得る。
3. **そのコミットの ID を指定して**、方針ファイルを取得する。ブランチの名前では取得しない。

3 の応答が404の場合だけ、方針がないとする。1 と 2 の404、認証と権限の不足、通信の失敗、時間切れ、解釈できない応答は、確かめられないとする。
コミットのない空のリポジトリも、確かめられないとする。
取得したものが通常のファイルでなければ、方針の誤り（`POLICY-NOT-FILE`）とする。API がシンボリックリンクをたどり、同じコミットの通常のファイルとして返した場合は、その内容を方針とする。

GitHub への要求は `gh api` の GET だけとし、ホストを `github.com` に固定する。1つの要求の制限時間は30秒とする。

## 4. キー

- 必須のキーは `schemaVersion` だけとする。表とその中のキーは、どれも省ける。
- 「比較」の欄が「する」のキーは、設定の期待値である。省けば期待値がないとし、既定値で補わない。
- 知らない表とキー、TOML の型の違いは誤りとする。真偽値を整数として受け付けない。
- 文字列には制御文字（Unicode の一般カテゴリー `Cc`）を含められない。
- 配列は、断りがなければ空でもよく、同じ値を2つ以上含められない。

| キー | 型と値 | 比較 | 省いたときの意味 |
|---|---|---|---|
| `schemaVersion` | 文字列 `"1.0"` | しない | 省けない |
| `branch.prefixes` | 1件以上の文字列。`^[a-z0-9][a-z0-9._-]*/$` に合う | しない | 作業ブランチの名前を制限しない |
| `branch.nameStyle` | `kebab`、`any` のどちらか。`kebab` は、種類の後ろを、英小文字と数字をハイフンでつないだ形に限る（03_start_check §3） | しない | `any` |
| `branch.allowForcePush` | 真偽値 | する | 期待値なし |
| `branch.allowDeletion` | 真偽値 | する | 期待値なし |
| `branch.bypassActors` | 文字列の配列。`OrganizationAdmin`、`DeployKey`、`RepositoryRole:<番号>`、`Team:<番号>`、`Integration:<番号>`、`User:<番号>`。番号は1以上の整数で、先頭に0を付けない。迂回できる場面（常時、PR だけなど）の違いは書けず、比べるときは、場面によらず迂回できる者をすべて数える | する | 期待値なし |
| `branch.deleteAfterMerge` | 真偽値 | する | 期待値なし |
| `worktree.use` | `when-needed`、`always`、`never` のどれか。作業ブランチをワークツリーで始めるか（03_start_check §5） | しない | `when-needed` |
| `worktree.directory` | メインの作業ツリーのルートからの相対パス。`/` で区切り、空、`.`、`..`、`.git`（大文字と小文字を区別しない）の成分とバックスラッシュを含まない。末尾に `/` を付けない | しない | `.worktrees` |
| `merge.methods` | 1件以上の `merge`、`squash`、`rebase` | する | 期待値なし |
| `merge.defaultMethod` | `merge`、`squash`、`rebase` のどれか | しない | 既定の方法を決めていない |
| `merge.requirePullRequest` | 真偽値 | する | 期待値なし |
| `merge.requireUpToDate` | 真偽値 | する | 期待値なし |
| `merge.requiredApprovals` | 0〜10の整数 | する | 期待値なし |
| `merge.requiredChecks` | 文字列の配列。各値は、前後に空白のない1〜200文字 | する | 期待値なし |
| `verify.commands` | コマンドの配列。各コマンドは1件以上の文字列の配列で、最初の要素は空でない。同じ引数を繰り返してよい | しない | 検証のコマンドを決めていない |
| `actions.defaultPermissions` | `read`、`write` のどちらか | する | 期待値なし |
| `actions.canApprovePullRequests` | 真偽値 | する | 期待値なし |
| `actions.allowedActions` | `all`、`local_only`、`selected` のどれか | する | 期待値なし |
| `security.secretScanning` | 真偽値 | する | 期待値なし |
| `security.pushProtection` | 真偽値 | する | 期待値なし |
| `security.dependencyAlerts` | 真偽値 | する | 期待値なし |
| `security.privateVulnerabilityReporting` | 真偽値 | する | 期待値なし |
| `files.required` | 文字列の配列。リポジトリのルートからの相対パス。`/` で区切り、空、`.`、`..` の成分とバックスラッシュを含まない。50件以下 | する | 期待値なし |
| `issue.language` | `reporter` か、`^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$` に合う言語のタグ | しない | `reporter`（報告者の言語に合わせる） |
| `issue.needsInfoDays` | 1〜365の整数 | しない | 日数を理由に閉じない |
| `issue.labels.<名前>` | 前後に空白のない1〜50文字の文字列。名前は下の一覧による | する | 期待値なし |
| `automation.<操作>` | `auto`、`ask`、`deny` のどれか。操作は下の一覧による | しない | `ask` |

- ラベルの名前: `bug`、`enhancement`、`documentation`、`question`、`needsTriage`、`needsInfo`、`accepted`、`duplicate`、`wontfix`
- 自動化の操作: `push`、`createPullRequest`、`updateBranch`、`rerunChecks`、`merge`、`createIssue`、`label`、`replyTemplate`、`replyCustom`、`closeIssue`

設定の適用、公開、ワークフローの起動と承認、外部の人のコードの実行、統合していない作業の削除には、自動化のキーを設けない。書けば知らないキーの誤りになる。

### 組合せ

- `merge.defaultMethod` を書くなら、`merge.methods` も書く。なければ、必須のキーの不足とする。
- `merge.defaultMethod` は、`merge.methods` のどれかとする。両方がそれぞれの規則に合う場合だけ調べる。
- `issue.labels` の値は、大文字と小文字の違いを無視して重ならない。

## 5. コマンド `policy`

方針を読んで検証し、結果を示す。GitHub の設定とは比べない。

```text
python3 <スキル>/scripts/github_setup.py policy [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]
python3 <スキル>/scripts/github_setup.py --help
```

- `--format` の既定は `text` とする。同じオプションを2度書けば、引数の誤りとする。オプションの省略形は受け付けない。
- `--draft` の相対パスは、作業ディレクトリを基準とする。シンボリックリンクは、たどった先が通常のファイルなら読む。
- `--help` は単独で指定し、使い方を標準出力に書いて終了コード0で終わる。`git` と `gh` を起動しない。ほかの引数と一緒なら、引数の誤りとする。
- 正しい方針を読めれば、終了コード0とする。
- Python が3.12より古ければ、必要な版を標準エラー出力に書き、標準出力には何も書かずに終了コード3で終わる。
- 引数の誤りは、理由と使い方を標準エラー出力に書き、標準出力には何も書かない。ほかの結果は、終了コードによらず標準出力に書く。

### 5.1 JSON の結果

キーはこの順に、値がない場合も `null` か空の配列で書く。末尾に改行を1つ付ける。

| キー | 値 |
|---|---|
| `schemaVersion` | `"1.0"` |
| `operation` | `"policy"` |
| `status` | `valid`（終了コード0）、`invalid`（4）、`unresolved`（3） |
| `repository` | `owner/repo`。決まっていなければ `null` |
| `source` | `kind`（`default-branch` か `draft`）、`path`、`branch`、`commit`。分からない値は `null` |
| `policy` | `valid` の場合だけ、方針の値。ほかは `null` |
| `errors` | 誤りの配列。各要素は `code`、`key`、`message` |

- `source.path` は、既定のブランチの版では `.github/bitz-github.toml`、草案では引数に書かれたとおりのパスとする。草案では `branch` と `commit` を `null` とする。
- `policy` には、書かれた値をそのまま入れ、`automation` のすべての操作、`issue.language`、`branch.nameStyle`、`worktree.use`、`worktree.directory` を §4 の意味で補う。ほかの省いたキーは入れない。書かれた空の表は、空のまま残す。表とキーは §4 の表の順に並べる。
- `errors` は、`key`（`null` は先頭）、`code` の順に、コードポイントの辞書順で並べる。
- `key` は、`merge.methods` のように表の名前を `.` でつなぐ。配列の要素は `merge.methods[1]` のように0からの番号を付ける。キーによらない誤りは `null` とする。重複の誤りは、配列では後に現れた要素、ラベルでは §4 の一覧で後の名前に付ける。

### 5.2 誤りのコード

| コード | 状態 | 条件 |
|---|---|---|
| `POLICY-TOO-LARGE` | `invalid` | 16 KiB を超える |
| `POLICY-ENCODING` | `invalid` | UTF-8 でないか、BOM がある |
| `POLICY-TOML` | `invalid` | TOML として読めない |
| `POLICY-NOT-FILE` | `invalid` | 既定のブランチの版が通常のファイルでない |
| `POLICY-KEY-UNKNOWN` | `invalid` | 知らない表かキー |
| `POLICY-KEY-MISSING` | `invalid` | 必須のキーの不足 |
| `POLICY-TYPE` | `invalid` | 型の違い |
| `POLICY-VALUE` | `invalid` | 値の範囲、形、重複の違反 |
| `POLICY-MERGE-METHOD` | `invalid` | 既定の方法が、許可する方法に含まれない |
| `POLICY-NOT-FOUND` | `invalid` | 既定のブランチに方針がない |
| `DRAFT-UNREADABLE` | `invalid` | 草案を読めない。通常のファイルでない場合を含む |
| `TARGET-UNDECIDED` | `invalid` | 対象のリポジトリを決められない |
| `GITHUB-UNRESOLVED` | `unresolved` | GitHub の応答から確かめられない |
| `GH-UNAVAILABLE` | `unresolved` | `gh` を起動できない |
| `INTERNAL` | `unresolved` | 想定外の例外 |

1つの値には、型の違いを先に調べ、型が違えば `POLICY-VALUE` を重ねない。

### 5.3 表示の安全

- テキストの出力では、GitHub、方針ファイル、引数から得た文字列の制御文字（`Cc`）、書式の文字（`Cf`。双方向の制御文字を含む）、行と段落の区切り（U+2028、U+2029）を、`\x1b` や `\u202e` のような表記に替える。JSON では JSON のエスケープによる。
- `gh` と `git` の標準エラー出力を、そのまま結果に写さない。HTTP の状態コードと、道具が決めた理由の文で示す。
- 想定外の例外では、例外の型と起きた場所だけを示し、例外の文は示さない。認証情報を含むおそれがあるためである。
- 環境変数、認証情報、`gh` に渡した環境を出力しない。
