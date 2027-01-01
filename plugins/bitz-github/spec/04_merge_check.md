# 統合の前の確認

PR を統合する直前に、統合の条件と、人の承認の要否を確かめる規則を定める（REQ-021、ADR-111）。語は REQ-021 による。方針の読み取りと対象の決め方は [01_policy.md](01_policy.md)、保護の読み取りと合成は [02_check.md](02_check.md) による。

## 1. コマンド `merge-check`

```text
python3 <スキル>/scripts/github_setup.py merge-check <PR の番号> [--repo <owner>/<repo>] [--expect-head <コミットの ID>] [--format json|text]
```

- 引数の規則は 01_policy §5 と同じとする。`--draft` は受け付けない。番号は1以上の整数を、先頭に0や `#` を付けずに、ちょうど1つ指定する。
- `--expect-head` は、省略しない ID（40桁か64桁の小文字の16進数）とする。
- 01_policy §2 の段で終わった場合は、確認をせず、`errors` を示してその終了コードで終わる。PR が404なら `PR-NOT-FOUND`（`invalid`、終了コード4）とする。

| `status` | 条件 | 終了コード |
|---|---|---|
| `ready` | `blocked` と `unresolved` の理由がない | 0 |
| `blocked` | `blocked` の理由が1つ以上 | 1 |
| `unresolved` | `blocked` の理由がなく、`unresolved` の理由が1つ以上。方針、対象、PR を確かめられない場合を含む | 3 |
| `invalid` | 方針、対象、PR の番号の誤り | 4 |

- 理由が見つかっても、残りの確認を続ける。想定外の例外と `gh` を起動できない場合は、終了コード3とする。
- **`ready` でも、`approval.required` が真なら、人の承認なしに統合してはならない。** テキストの結果では、`status` のすぐ後に承認の要否を示す。

## 2. 読み取り

要求は GET だけとし、規則は 01_policy §3.2 と 02_check §2 による。`repos/<owner>/<repo>` の後を示す。

| 名前 | 要求 | 使う値 |
|---|---|---|
| PR | `/pulls/<番号>`。始めと終わりの2回 | `state`、`draft`、`base.ref`、`head.sha`、`head.repo.full_name`、`user.login`、`title`、`body`、`commits`、`changed_files`、`review_comments`、`comments`、`mergeable`、`mergeable_state`、`rebaseable` |
| 既定のブランチの先頭 | `/git/ref/heads/<既定のブランチ>`。始めは方針を読んだときの値を使い、終わりに読み直す | `object.sha` |
| 遅れ | `/compare/<既定のブランチの先頭>...<PR の先頭のコミット>` | `behind_by` |
| コミット | `/pulls/<番号>/commits`（一覧） | `sha`、`parents` の数、`commit.message` |
| 変えたファイル | `/pulls/<番号>/files`（一覧） | `filename`、`previous_filename` |
| レビュー | `/pulls/<番号>/reviews`（一覧） | `user.login`、`state`、`commit_id`、`body` の有無 |
| 権限 | `/collaborators/<利用者>/permission` | `permission` |
| チェック、ステータス | 02_check §2 と同じ | チェックの `name`、`app.id`、`status`、`conclusion`、ステータスの `context`、`state` |
| 保護、統合の方法 | 02_check §2 のルール、従来の保護、リポジトリ | 02_check §3.3〜§3.6 の値と §8 の条件 |

- コミットと変えたファイルの一覧は、読めた件数が PR の `commits`、`changed_files` と違えば、最後まで読めなかったものとする。GitHub は、コミットを250件、ファイルを3000件までしか返さないためである。
- `mergeable`、`mergeable_state`、`rebaseable` は、終わりに読んだ値を使う。GitHub は、初めの要求の後に計算を始めることがあるためである。
- チェックとステータスの一覧は、読めた件数が、最後に読んだページの `total_count` と違えば、最後まで読めなかったものとする。
- ステータスは `statuses` の一覧だけを使い、全体の `state` は使わない。1件もない場合も `pending` になるためである。

## 3. PR の状態

| 種類 | コード | 条件 |
|---|---|---|
| `blocked` | `PR-NOT-OPEN` | `state` が `open` でない |
| `blocked` | `PR-DRAFT` | 下書きである |
| `blocked` | `PR-BASE` | 統合先が既定のブランチでない |
| `blocked` | `HEAD-CHANGED` | `--expect-head` が、始めに読んだ先頭のコミットと違う |
| `blocked` | `BEHIND` | 方針の `merge.requireUpToDate` が真か、GitHub が最新の取り込みを求め（02_check §3.3）、`behind_by` が1以上 |
| `blocked` | `CONFLICT` | `mergeable` が偽 |
| `unresolved` | `BASE-UNRESOLVED` | 遅れを読めず、最新の取り込みが求められているか、求められているかが分からない |
| `unresolved` | `MERGEABLE-UNRESOLVED` | `mergeable` が `null` か、`mergeable_state` が §3.1 で分からない値 |
| `unresolved` | `GITHUB-BLOCKED` | `mergeable_state` が `blocked` か `behind` で、`blocked` の理由がほかにない |
| `unresolved` | `STATE-CHANGED` | 始めと終わりで、先頭のコミット、統合先、`state`、下書きかどうか、既定のブランチの先頭のどれかが違うか、終わりの読み取りができない |

### 3.1 `mergeable_state`

`clean`、`unstable`、`has_hooks` は、止めていないものとする。`blocked` と `behind` は止めているものとする。`dirty` は `CONFLICT` と同じとする。`draft` は下書きと同じとする。`unknown` とほかの値は、分からないものとする。

## 4. チェック

- 必須のチェックは、方針の `merge.requiredChecks` と、GitHub の必須のチェック（02_check §3.3）の和集合とする。提供元の指定は 02_check §3.6 の1による。
- 報告は、名前が等しいチェックとステータスとする。提供元の指定があれば、`app.id` が等しいチェックだけを報告とし、指定ごとに報告を求める。名前が等しいステータスだけがある場合と、`app` のないチェックだけがある場合は（違うアプリの同じ名前のチェックがあっても）、提供元を確かめられないものとする。
- 状態は、チェックの `status` が `completed` でなければ `pending`、`completed` なら `conclusion` の値、ステータスなら `state` の値とする。`success`、`skipped`、`neutral`（ステータスは `success` だけ）を合格とする。
- 1つの名前に複数の報告があれば、すべてを数える。
- 必須のチェックの報告に使わなかったチェックとステータスは、必須でないものとする。

| 種類 | コード | 条件 |
|---|---|---|
| `blocked` | `CHECK-MISSING` | 必須のチェックに報告がない |
| `blocked` | `CHECK-PENDING` | 必須のチェックの報告に、終わっていないものがある（ステータスの `pending` を含む） |
| `blocked` | `CHECK-FAILED` | 必須のチェックの報告に、終わって合格でないものがある |
| 承認 | `SKIPPED-CHECKS` | 必須のチェックの報告に、`skipped` か `neutral` がある |
| 承認 | `OPTIONAL-CHECKS` | 必須でないものに、終わっていないか合格でないものがある |
| 承認 | `GITHUB-UNSTABLE` | `mergeable_state` が `unstable` で、`OPTIONAL-CHECKS` に当たるものが見つからない。読んだ後に始まったチェックなどがありうる |
| 承認 | `NO-CI` | 必須のチェックが1つもないと確かめられたか、先頭のコミットにチェックもステータスもない |
| `unresolved` | `CHECKS-UNRESOLVED` | チェックかステータスを最後まで読めない、必須のチェックを読めない、提供元を確かめられない |

チェックかステータスの一覧を最後まで読めない場合は、報告が見つからなくても `CHECK-MISSING` としない。読めた範囲の失敗と、終わっていないものは示す。

## 5. レビュー

- 利用者ごとに、`COMMENTED` と `PENDING` を除いた最後のレビューを、その人の判断とする。`DISMISSED` は、承認でも変更の要求でもない。PR の作成者と、利用者の分からないレビューは数えない。
- 判断が `APPROVED` か `CHANGES_REQUESTED` の人だけ、権限を読む。`admin` か `write` を、書き込める権限とする。
- 有効な承認は、書き込める権限のある人の判断が `APPROVED` で、`commit_id` が先頭のコミットと等しいものとする。
- **レビューのコメント**は、コードへのコメント（`review_comments`）、PR の会話のコメント（`comments`）、本文のあるレビュー（`PENDING` のほかのすべての `state`）とし、合計の件数を示す。始めと終わりに読んだ値の大きい方を使う。
  会話のコメントには、道具が自動で書いたものも含まれるが、見分けない。
- 空白だけの本文は、本文がないものとする。
- レビューの一覧を途中までしか読めなければ、後のレビューが判断を変えうるので、読めた判断も使わない。コメントは、読めた範囲で1件以上あれば `REVIEW-COMMENTS` とし、件数は `null` とする。
- 求める数は、方針の `merge.requiredApprovals`（省けば0）と、GitHub の値（02_check §3.3）の大きい方とする。

| 種類 | コード | 条件 |
|---|---|---|
| `blocked` | `APPROVALS` | 有効な承認の数が、求める数より少ない |
| `blocked` | `CHANGES-REQUESTED` | 書き込める権限のある人の判断が `CHANGES_REQUESTED` |
| 承認 | `REVIEW-COMMENTS` | レビューのコメントが1件以上ある |
| `unresolved` | `REVIEWS-UNRESOLVED` | レビューを最後まで読めない、求める数を読めない、権限を読めない人がいて、その人の権限によって結果が変わる |

## 6. 統合の方法

使える方法は、02_check §3.5 の許された方法から、次を除いたものとする。

- 方針の `merge.methods` があれば、それに含まれない方法
- PR のコミットに、親が2つ以上のものがあれば、`merge` のほかの方法
- `rebaseable` が偽なら、`rebase`

すすめる方法は、方針の `merge.defaultMethod` が使えればそれ、使える方法が1つだけならそれとし、ほかは `null` とする。

| 種類 | コード | 条件 |
|---|---|---|
| `blocked` | `METHOD-NONE` | 使える方法が1つもない |
| 承認 | `METHOD-UNDECIDED` | 使える方法が2つ以上あり、すすめる方法が `null` |
| `unresolved` | `COMMITS-UNRESOLVED` | コミットの一覧を最後まで読めない |
| `unresolved` | `METHOD-UNRESOLVED` | 統合の方法の設定を読めないか、`rebase` が残っていて `rebaseable` が `null` |

一部を読めなくても、読めた範囲で使える方法が1つもなければ `METHOD-NONE` とする。

候補が未確定か全て除外されたときは、既存の理由欄で方法ごとに除外した根拠、許可を確認できた範囲、次に確認する条件を分けて示す。例えばルールセットで許された `merge` でも、従来の保護を読めなければ線形履歴が必須かを確認する。許可を一部で確認できても、候補が未確定なら `methods.available` は `null` とする。

## 7. Issue、ファイル、PR の出所

- **閉じるキーワード**: 次の3つがこの順に続くものとする。全体で、大文字と小文字を区別しない。
  1. **キーワード**: `close`、`closes`、`closed`、`fix`、`fixes`、`fixed`、`resolve`、`resolves`、`resolved`。直前か直後が英数字なら当てない（`_Fixes_` のように下線で囲んだ強調は当てる）
  2. **間**: 空白（改行を含む）と、`:`、`*`、`_`、`~`、`` ` ``、`(`、`[`、`<`、`"`、`'`、`|`、`-` の、合わせて0〜20文字。その中に、語 `issue`、`issues`、`pr`、`pull request`、`pull requests` を1つまで含んでよい（語の文字は数えない）
  3. **参照**: `#<番号>`、`GH-<番号>`、`<owner>/<repo>#<番号>`、GitHub の URL（`http` か `https`、`github.com` か `www.github.com` の `/<owner>/<repo>/issues/<番号>` か `/<owner>/<repo>/pull/<番号>`）、または、その URL への Markdown のリンク（`[<200文字までの文>](<URL>)`。文の中の参照と URL が違うものを指せば、両方を示す）
- 参照の後に、空白、`,`、`、`、`;`、`&`、`/`、`)`、`]`、`>`、上の「間」に挙げた記号、語 `and` だけを、合わせて100個まで挟んで別の参照が続けば、それも閉じるものとする。
- GitHub が閉じる形は、文書に書かれたものより広い。`closes [#1](<URL>)`、`Fixes : #1`、PR の URL で閉じた例を、公開のリポジトリの記録で確かめた（2026-12-23）。見落としを避けるため、実際には閉じない形も含めて広く取る。
  ただし、`fix: 説明 (#12)` のように、キーワードと参照の間にほかの語があるものは当てない。
- PR の題名と本文（始めと終わりに読んだ両方）と、すべてのコミットメッセージを調べる。結果は、Issue も PR も `<owner>/<repo>#<番号>` の形で、重複を除いて示す。コードの囲みや引用の中も区別しない。
- **影響の大きいファイル**: `.github/bitz-github.toml`、`.github/workflows/` と `.github/actions/` の中、`CODEOWNERS`、`.github/CODEOWNERS`、`docs/CODEOWNERS`、方針の `verify.commands` の引数（先頭の `./` を除く）と等しいパス。変える前の名前も調べる。

| 種類 | コード | 条件 |
|---|---|---|
| `blocked` | `CLOSES-DENIED` | 閉じる Issue があり、方針の `closeIssue` が `deny` |
| 承認 | `CLOSES` | 閉じる Issue があり、方針の `closeIssue` が `ask` |
| 承認 | `SENSITIVE-FILES` | 影響の大きいファイルを変える |
| 承認 | `FORK` | `head.repo` がないか、対象のリポジトリと違う |
| `unresolved` | `COMMITS-UNRESOLVED` | コミットの一覧を最後まで読めない |
| `unresolved` | `FILES-UNRESOLVED` | 変えたファイルの一覧を最後まで読めない |

## 8. 保護と方針

| 種類 | コード | 条件 |
|---|---|---|
| `blocked` | `POLICY-DENIED` | 方針の `merge` が `deny` |
| 承認 | `POLICY-ASK` | 方針の `merge` が `ask` |
| 承認 | `PROTECTION` | ルールセットと従来の保護を合わせて、PR を必須にし、必須のチェックを1つ以上求めていると確かめられない（どちらも利用不可の場合を含む） |
| 承認 | `UNHANDLED-RULES` | 扱わない条件が有効である |
| `unresolved` | `PROTECTION-UNRESOLVED` | ルールセットか従来の保護を読めない（迂回できる者だけを読めない場合を除く） |

**扱わない条件**は次のとおりとし、名前を示す。

`pull_request.require_extra_approval_for_unattributed_changes` が有効なら、帰属不明の変更の有無と、該当する場合に追加承認を得たかを人が確認するよう、条件名に添える。通常の必要承認数が0でも省かない。

- ルールセットの、`deletion`、`non_fast_forward`、`pull_request`、`required_status_checks`、`required_linear_history` のほかの種類のルール（`merge_queue` を含む）
- `pull_request` の `parameters` のうち、`required_approving_review_count`、`dismiss_stale_reviews_on_push`、`allowed_merge_methods`、`dismissal_restriction` のほかで、有効なもの（`pull_request.<名前>` と示す）。値が `false`、`null`、`0`、空の文字列、空の配列、空のオブジェクト、`enabled` が `false` のオブジェクトのどれかなら有効でなく、ほかは有効とする。知らない名前と形の指定を見落とさないためである
- 従来の保護の、有効な `required_signatures`、`required_conversation_resolution`、`lock_branch`、`restrictions` と、`required_pull_request_reviews` の真の `require_code_owner_reviews`、`require_last_push_approval`。`require_code_owner_reviews` がない応答は、従来の保護の一部を読めないものとし、`require_last_push_approval` がなければ求めていないものとする。名前は API の項目名で示す

## 9. JSON の結果

キーはこの順に、値がない場合も `null` か空の配列で書く。末尾に改行を1つ付ける。

| キー | 値 |
|---|---|
| `schemaVersion`、`operation` | `"1.0"`、`"merge-check"` |
| `status` | §1 の表 |
| `repository`、`source` | 01_policy §5.1 と同じ |
| `pullRequest` | `number`、`head`（始めの先頭のコミット）、`base`、`baseCommit`（既定のブランチの先頭）、`behindBy`、`fork` |
| `approval` | `required`（真偽値。PR を読めなければ `null`）と `reasons`（`code`、`message` の配列） |
| `methods` | `available`（使える方法の一部でも確かめられなければ、全体を `null`）と `recommended` |
| `checks` | `required` と `other`。それぞれ `name`、`states`（重複を除いた状態の配列。報告がなければ空）の配列。`other` は、終わっていないか合格でないものだけ |
| `reviews` | `requiredApprovals`、`validApprovals`、`comments`（§5 のレビューのコメントの件数）。読めなければ `null` |
| `closes` | 閉じる Issue と PR の配列 |
| `sensitiveFiles` | 影響の大きいファイルの配列。50件までとし、超えた件数を `notices` に示す |
| `blocked`、`unresolved` | 理由の配列。各要素は `code` と `message` |
| `notices` | 確かめていないことの文の配列 |
| `errors` | 01_policy §5.1 と同じ |

- 理由は `code`、`message` の順、`checks` は `name` の順に並べ、重複を除く。集合の値は、コードポイントの辞書順とする。
- `notices` には、いつも次を示す: 解決していないレビューの指摘の有無、画面で結び付けた Issue、これから作られるかもしれない必須でないチェック、検証コマンドが呼ぶファイルの先は、確かめていない。
- PR の題名、本文、コミットメッセージ、レビューの本文は示さない。
- 表示の安全は 01_policy §5.3 による。

## 10. テキストの結果

`status`、承認の要否、PR の番号と先頭のコミットを先に示し、`blocked`、`unresolved`、承認が要る理由、遅れているコミットの数（読めなければその理由）、使える方法とすすめる方法、閉じる Issue と PR、確かめていないことの順に並べる。統合のコマンドは組み立てない。
