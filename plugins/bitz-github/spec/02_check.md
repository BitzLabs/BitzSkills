# 設定のチェック

GitHub のリポジトリの設定を方針と比べる規則を定める（REQ-017）。語は REQ-017 による。方針の読み取りと対象の決め方は [01_policy.md](01_policy.md) による。

## 1. コマンド `check`

```text
python3 <スキル>/scripts/github_setup.py check [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]
```

引数の規則は 01_policy §5 と同じとする。01_policy §2 の段1〜5で終わった場合は、設定を比べず、`errors` を示してその終了コードで終わる。

| `status` | 条件 | 終了コード |
|---|---|---|
| `matched` | 不一致、利用不可、確認不能が0件 | 0 |
| `mismatched` | 不一致か利用不可が1件以上 | 1 |
| `unresolved` | 不一致と利用不可が0件で、確認不能が1件以上。方針か対象を確かめられない場合を含む | 3 |
| `invalid` | 方針か対象の誤り | 4 |

期待値のある項目が1つもなければ `matched` になる。テキストの出力では、比べた項目がないことをはっきり示す。

途中で `gh` を起動できなくなった場合と想定外の例外は、`status` を `unresolved`、`items` を空の配列とし、`errors` に `GH-UNAVAILABLE` か `INTERNAL` を示す。

## 2. 読み取り

- 要求は `gh api` の GET だけとする。方法、ホスト、制限時間は 01_policy §3.2 による。
- 一覧は `per_page=100` と `page` を付けて読む。応答の `Link` ヘッダーに `rel="next"` がある間、`page` を1ずつ増やす。応答が示す URL はたどらない。
  50ページを読んでも続きがあれば、最後まで読めなかったものとする。
- 下の表の要求の応答は、状態コードと、表に書いた形で解釈する。表にない状態コード、形の違い、必要な項目の不足は「読めない」とし、理由を示す。
- ブランチの名前とファイルのパスは、URL に使えない文字を符号化する。ブランチの名前の `/` は、ルールと従来の保護の要求では `%2F` とする。

| 名前 | 要求（`repos/<owner>/<repo>` の後） | 読めた場合 | 設定がないと確かめられた場合 | 利用不可と確かめられた場合 |
|---|---|---|---|---|
| リポジトリ | （なし） | 200 | — | — |
| 先頭のコミット | `/git/ref/heads/<ブランチ>` | 200 | — | — |
| ルール | `/rules/branches/<ブランチ>`（一覧） | 200。空の配列は、ルールがない | — | 下の形 |
| ルールセット | `/rulesets/<番号>?includes_parents=true`。ルールに現れた番号ごと | 200で `bypass_actors` がある | — | — |
| 従来の保護 | `/branches/<ブランチ>/protection` | 200 | 404で `message` が `Branch not protected` | 下の形 |
| Actions | `/actions/permissions` | 200 | — | — |
| Actions の権限 | `/actions/permissions/workflow` | 200 | — | — |
| 脆弱性の通知 | `/vulnerability-alerts` | 204は有効。404で `message` が `Vulnerability alerts are disabled.` なら無効 | — | — |
| 非公開の報告 | `/private-vulnerability-reporting` | 200 | — | — |
| ラベル | `/labels`（一覧） | 200 | — | — |
| ファイル | `/contents/<パス>?ref=<コミット>` | 200で `type` が `file` | 404、または `file` でない | — |
| PR | `/pulls?state=all&base=<ブランチ>&sort=updated&direction=desc&per_page=10` の1ページ目だけ | 200 | — | — |
| チェック | `/commits/<コミット>/check-runs?filter=latest`（一覧） | 200 | — | — |
| ステータス | `/commits/<コミット>/status`（一覧） | 200 | — | — |
| フォークの承認 | `/actions/permissions/fork-pr-contributor-approval` | 200 | — | — |

利用不可と確かめる形は、状態コードが403で、`message` が `Upgrade to GitHub Pro or make this repository public to enable this feature.` に等しい場合だけとする
（2026-12-23 に、無料の契約の非公開リポジトリで実測した）。ほかの文面は「読めない」とする。

先頭のコミットは、方針を既定のブランチの版から読んだ場合、そのとき固定したものを使う。草案を使う場合は、ここで読む。

## 3. 項目

項目の `key` は方針のキーと同じとし、必須のチェックの報告だけ `merge.requiredChecks.reported` とする。`issue.labels` は、9つの名前ごとに1つの項目とする。
方針に期待値がなければ対象外とする。`merge.requiredChecks` の配列が空なら期待値がないものとし、`merge.requiredChecks` と `merge.requiredChecks.reported` を対象外とする。

### 3.1 合成しない項目

| 項目 | 実際の値 |
|---|---|
| `branch.deleteAfterMerge` | リポジトリの `delete_branch_on_merge` |
| `actions.defaultPermissions` | Actions の権限の `default_workflow_permissions` |
| `actions.canApprovePullRequests` | Actions の権限の `can_approve_pull_request_reviews` |
| `actions.allowedActions` | Actions の `allowed_actions`。`enabled` が `false` なら `disabled` とし、どの期待値とも不一致とする |
| `security.secretScanning` | リポジトリの `security_and_analysis.secret_scanning.status` が `enabled` なら真、`disabled` なら偽 |
| `security.pushProtection` | 同じく `secret_scanning_push_protection.status` |
| `security.dependencyAlerts` | 脆弱性の通知が有効かどうか |
| `security.privateVulnerabilityReporting` | 非公開の報告の `enabled` |
| `issue.labels.<名前>` | 方針のラベルがあるかどうか。大文字と小文字を区別しない |
| `files.required` | 先頭のコミットにない必須のファイルの一覧 |

- 期待値と等しければ一致、違えば不一致、読めなければ確認不能とする。
- ラベルは、読めた範囲にあれば一致とする。なくて、一覧を最後まで読めていなければ確認不能とする。
- 必須のファイルは、ないと確かめられたものが1つでもあれば不一致、なくて読めないものがあれば確認不能、すべてあれば一致とする。

### 3.2 合成する仕組み

- **ルールセット**: ルールの一覧。迂回できる者は、ルールに現れたすべてのルールセットの `bypass_actors` による。
- **従来の保護**: 従来のブランチ保護。
- **リポジトリの設定**: リポジトリの `allow_merge_commit`、`allow_squash_merge`、`allow_rebase_merge`。統合の方法だけで使う。

仕組みごとに、読めた（設定がない場合を含む）、利用不可、読めない、のどれかとする。利用不可の仕組みは、制限も保護もないものとして合成する。
制限は足されるだけなので、途中まで読めた仕組みでも、読めた制限は成り立つものとして使う。応答の一部だけが欠けた場合は、その欠けた部分が影響する項目だけを、一部を読めないものとする。

保護を読めない理由を示すときは取得元を付け、同時に確認できた制約があれば添える。403 は、利用不可の定型応答、レート制限、権限不足を区別する。原因を特定できない場合は推測せず、応答本文やヘッダーの値をそのまま表示しない。

### 3.3 合成する項目

| 項目 | 実際の値 | 比べ方 |
|---|---|---|
| `merge.requirePullRequest` | ルール `pull_request` があるか、従来の保護に `required_pull_request_reviews` があれば真 | 等しい |
| `merge.requiredApprovals` | 両方の `required_approving_review_count` の大きい方。PR が必須でなければ0 | 等しい |
| `merge.requiredChecks` | 両方の必須のチェックの名前の和集合 | 方針の名前がすべて含まれれば一致 |
| `merge.requireUpToDate` | 必須のチェックが1つ以上あり、最新の取り込みも求めるルール（`strict_required_status_checks_policy`）か従来の保護（`strict`）があれば真。必須のチェックがないルールの指定は効かないので、別のルールのチェックと組み合わせない | 等しい |
| `branch.allowForcePush` | ルール `non_fast_forward` があるか、従来の保護があって `allow_force_pushes.enabled` が `false` なら偽。どちらもなければ真 | 等しい |
| `branch.allowDeletion` | 同じく、ルール `deletion` と `allow_deletions.enabled` | 等しい |
| `branch.bypassActors` | 迂回できる者の和集合（§3.4） | 集合として等しい |
| `merge.methods` | リポジトリの設定が許す方法から、各仕組みが許さないものを除いた集合（§3.5） | 集合として等しい |

**一部を読めない場合**は、読めない仕組みがどんな設定でも結果が変わらないときだけ、その結果とする。ほかは確認不能とする。具体的には次のとおり。

| 項目 | 読めた範囲だけで決まる結果 |
|---|---|
| `merge.requirePullRequest`、`merge.requireUpToDate` | 読めた範囲で真なら、実際の値は真 |
| `branch.allowForcePush`、`branch.allowDeletion` | 読めた範囲で偽なら、実際の値は偽 |
| `merge.requiredApprovals` | 読めた範囲の値が期待値より大きければ不一致 |
| `merge.requiredChecks` | 方針の名前が読めた範囲にすべて含まれれば一致 |
| `branch.bypassActors` | 読めた範囲に方針にない者がいれば不一致 |
| `merge.methods` | 読めた仕組みだけで許されない方法が期待値にあれば不一致。リポジトリの設定を読めなければ、3つの方法から始める |

ブランチの保護の項目（`merge.methods` のほか）は、ルールセットと従来の保護の両方が利用不可なら、利用不可とする。

### 3.4 迂回できる者

- ルールセットの `bypass_actors` は、`actor_type` と `actor_id` から 01_policy §4 の表記にする。`OrganizationAdmin` と `DeployKey` には番号を付けない。`bypass_mode` によらず数える。
- 従来の保護がある場合、`enforce_admins.enabled` が `false` なら `RepositoryRole:5`（管理者の役割）を加える。
  `required_pull_request_reviews.bypass_pull_request_allowances` の `users`、`teams`、`apps` を、`User:<番号>`、`Team:<番号>`、`Integration:<番号>` として加える。
- 表記にできない種類は `<種類>` のまま実際の値に示し、方針にない者とする。
- どちらの仕組みにもルールか保護がなければ、迂回できる者を定める保護がないので、期待値によらず不一致とし、その理由を示す。
- ルールセットのどれかの `bypass_actors` を読めなければ、この項目の一部を読めないものとする。読めたルールセットの者は数える。
- 従来の保護を独自の役割の権限で迂回できる者は、API に現れないので数えられない。

### 3.5 統合の方法

次をすべて満たす方法だけを、許された方法とする。

- リポジトリの設定が許す。
- ルール `pull_request` のすべてで、`allowed_merge_methods` があれば、それに含まれる。
- ルール `required_linear_history` か、従来の保護の `required_linear_history.enabled` があれば、`merge` でない。
- ルール `merge_queue` のすべてで、`merge_method`（大文字と小文字を区別しない）に等しい。

### 3.6 必須のチェックの報告

1. 方針の名前ごとに、提供元のアプリの指定を、ルールセットの `integration_id` と従来の保護の `app_id` から求める。値がないか負の数なら、指定がないとする。同じ名前に複数の指定があれば、すべての報告を求める。
2. 調べる PR を新しい順に見て、先頭のコミットのチェックとステータスから報告を探す。すべての名前の報告が見つかれば、そこで止めてよい。
3. 指定がなければ、チェックの `name` かステータスの `context` が等しければ報告とする。結論によらない。
4. 指定があれば、チェックの `name` と `app.id` が等しければ報告とする。名前が等しいステータスだけが見つかった場合と、名前が等しいチェックに `app` がない場合は、提供元を確かめられないものとする。
5. 結果は次の順で決める。

| 条件 | 結果 |
|---|---|
| ルールセットか従来の保護を読めず、提供元の指定を確かめられない | 確認不能 |
| すべての名前に報告がある | 一致 |
| 調べる PR が0件、PR・チェック・ステータスのどれかを最後まで読めない、提供元を確かめられない名前がある | 確認不能 |
| それ以外 | 不一致。報告のない名前を示す |

### 3.7 成り立たない期待値の組

`requirePullRequest = false` と `requiredApprovals = 2` のように、同時に満たせない期待値は、方針の誤りにしない。項目ごとに比べるので、少なくとも一方が不一致か確認不能になる。

## 4. 方針にない設定と、表示だけの情報

- **方針にない設定**: 次を `unlisted` に示す。項目の結果と終了コードに影響しない。
  - `label`: 方針のどのラベルとも等しくないラベル
  - `required-check`: 方針の必須のチェックにない、必須のチェック
  - `rule`: §3.3〜§3.5 で使わない種類のルールと、使う種類のうち、対応する項目のすべてに期待値がないもの
  - `classic-protection`: 従来の保護で有効な `required_signatures`、`required_conversation_resolution`、`lock_branch`、`block_creations`、`restrictions` と、対応する項目のすべてに期待値がない保護。`name` は API の項目名とする（強制プッシュの禁止は `allow_force_pushes`）。`branch.bypassActors` に対応する保護は、`required_pull_request_reviews` と `enforce_admins` とする
- 読めないために全部を示せなければ、その理由を `unlistedNotes` に示す。
- **表示だけの情報**: `description`、`visibility`、`forkPullRequestApproval`（フォークの承認の `approval_policy`）を `information` に示す。読めなければ値を `null` とし、理由を示す。

## 5. JSON の結果

キーはこの順に、値がない場合も `null` か空の配列で書く。末尾に改行を1つ付ける。

| キー | 値 |
|---|---|
| `schemaVersion`、`operation` | `"1.0"`、`"check"` |
| `status` | §1 の表 |
| `repository`、`source` | 01_policy §5.1 と同じ |
| `checked` | 比べた対象の `branch` と `commit`。分からなければ `null` |
| `counts` | `match`、`mismatch`、`unavailable`、`unresolved`、`notApplicable` の件数 |
| `items` | 項目の配列。各要素は `key`、`result`、`expected`、`actual`、`reason` |
| `unlisted` | `kind`、`name` の配列 |
| `unlistedNotes` | 理由の文の配列 |
| `information` | `key`、`value`、`reason` の配列 |
| `errors` | 01_policy §5.1 と同じ |

- `items` は、01_policy §4 の表の順に並べ、`merge.requiredChecks.reported` は `merge.requiredChecks` の直後に置く。
- `result` は `match`、`mismatch`、`unavailable`、`unresolved`、`not-applicable` のどれかとする。
- `expected` と `actual` は、項目の値をそのままの型で示す。`merge.requiredChecks.reported` の `expected` は名前の配列、`actual` は報告のあった名前の配列とする。
  `issue.labels.<名前>` の `actual` は GitHub の表記のラベル、`files.required` の `actual` はあると確かめたファイルの配列とする。
- 確認不能と利用不可では、`actual` を `null` とする。読めた範囲で不一致か一致と決まった場合は、読めた範囲の値を示し、一部を読めないことを `reason` に書く。
- 一致では、一部を読めない場合のほかは `reason` を `null` とする。対象外では `expected`、`actual`、`reason` を `null` とする。
- 集合の値は、コードポイントの辞書順に並べる。統合の方法は `merge`、`squash`、`rebase` の順とする。`unlisted` は `kind`、`name` の順に並べ、重複を除く。

表示の安全は 01_policy §5.3 による。GitHub の応答の本文は、上に定めた値のほかは示さない。

## 6. テキストの結果

対象、方針の出所、`status` と件数を先に示し、不一致、利用不可、確認不能、一致の順に項目を並べる。対象外は件数だけとする。方針にない設定と表示だけの情報は、項目と分けて最後に示す。
草案と比べた場合は、草案と比べたことを先頭に示す。
