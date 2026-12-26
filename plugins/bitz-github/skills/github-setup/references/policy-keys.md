# 方針ファイルのキー

`.github/bitz-github.toml` に書けるキーの一覧である。プラグインの `spec/01_policy.md` §4 の写しで、一致を試験で確かめている。直すのは規範の側とする。
次の例は、最も短い正しい方針である。

```toml
schemaVersion = "1.0"
```

## キー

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
