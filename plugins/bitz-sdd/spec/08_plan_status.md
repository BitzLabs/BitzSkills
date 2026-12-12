# PLAN の通過の条件の評価

本書は、PLAN の通過の条件の評価（`bitz-sdd plan status`、`bitz-sdd plan next`）と、記録の読み方、記録の古さ、検査の保護、
lint の `PLAN-REGRESSION` と `PLAN-CHECK-CHANGED` を定める（第4段）。設計の経緯は提案37 §3.1、§3.5〜§3.10 にある。PLAN の形と静的な規則は
[07_plan.md](07_plan.md)、用語は [02_note.md](02_note.md) §1 による。

第4段は記録を**読むだけ**で、書かない。`record verify`、`plan pass`、`plan new`、`plan status --run-verify` は第5段で加える。

利用者の決定（2026-12-08 と 2026-12-12）:

- 記録の古さは、記録のコミットから**作業ツリー**までの変えたパス（Core の `check` と同じ集合。ステージした変更と未追跡のファイルを含む）で判定する。
- `plan status` は、`check` と `lint` の条件のために、Core の `check --full` と自分の lint を実行する。`verify` は実行せず、記録を読む。
- `PLAN-REGRESSION` と `PLAN-CHECK-CHANGED` は、lint と `plan status` の両方で報告する。lint の中では、`check`、`lint`、`manual`、`review` の条件を評価しない。
- 1つの TASK に `verify` の記録が複数あるときは、古くない記録がすべて通過していれば通す（§5.1）。
- `verify` の記録は、`role` が `current_gate` のものだけを使う。
- 証拠の `source` は、ワークスペースのルートから解決する。
- TASK の文書そのものの変更（状態や `x-` のフィールドの更新）は、記録の古さに数えない。
- `PLAN-REGRESSION` は、`status` が `active` の PLAN だけに出す。完了した PLAN は履歴として扱う（`plan status` では、どの状態の PLAN も評価して表示する）。
- 着手できる TASK（§8.2）は、`status` が `active` の PLAN だけで求める。ほかの状態の PLAN では空とする。

## 1. コマンド

```text
bitz-sdd plan status <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
bitz-sdd plan next <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
```

1. ワークスペースを決め、Core の `doctor` と `check --full` を実行する（01_共通契約 §2、§4.2。`--base` は `check` にも渡す）。ワークスペースの誤りと
   `doctor` の失敗は、lint と同じく、その診断1件で状態 `error`、終了コード3とする。
2. lint（01〜07 と本書 §7）を、同じワークスペースと基準版で、同じプロセスの中で行う（自分の実行体を起動し直さない）。
3. 対象の PLAN を決める。`<PLAN-ID>` の ID を持つ PLAN ファイル（07_plan §1）がちょうど1つあり、値を使える PLAN（07_plan §2）なら、それを対象にする。
   そうでなければ `EXT-PLAN-UNAVAILABLE`（error）を返し、状態 `error`、終了コード3とする。パスは、ファイルがなければ `null`、1つあれば（値を使えない）そのファイル、
   2つ以上あればそれぞれのファイルに1件ずつとする。このときの `diagnostics` は、手順2の lint の診断とこの診断を、01_共通契約 §6.1 の並びとまとめで並べる。
4. §4〜§6 で段階と条件を評価し、結果を出す。状態は `passed`、終了コードは0とする。通過できない段階があっても、終了コードを非0にしない。

`<PLAN-ID>` の字句が `^PLAN-[0-9]{3,}$` に合わなければ、引数の誤り（終了コード4）とする。

結果の形は [`schemas/plan-status.schema.json`](../schemas/plan-status.schema.json) による（§8）。`plan next` は、同じ評価をして、今の段階の着手できる TASK（§8.2）だけを出す。

## 2. 対象の文書と関係するパス

### 2.1 段階の TASK

段階 P の **段階の TASK** は、Core の TASK の文書のうち、`TASK-EXT-INVALID`（07_plan §5）でなく、`x-plan` がその PLAN の ID、`x-phase` が P の ID のものとする。
Core の文書を読めない場合（`EXT-CORE-CHECK-FAILED`）は、段階の TASK はないものとし、TASK と Core の文書を使う条件の結果を `unknown` とする
（`review` を除く。`review` の結果は常に `passed` で、`review[]` は空の配列とする）。

### 2.2 TASK の範囲

TASK T の **範囲の文書** は、T の `relations.addresses` の各値の**持ち主の文書**とする。持ち主の文書は、値が文書の ID（`REQ-001`）ならその `id` の Core の文書、
規範文の ID（`REQ-001:AC-01`）なら `:` の前の ID の Core の文書とする（同じ `id` が2つ以上あれば、そのすべて）。T 自身は範囲の文書に入れない（利用者の決定）。

T の **関係するパス** は、次の和集合とする。

1. T の `changes` の各要素
2. 範囲の文書のファイルのパス
3. 範囲の文書の `implements` の各要素と、`tests[].path` の各要素

T 自身の文書のパスは、`changes` の要素（例: `.spec/`、`.spec/tasks/`）に含まれていても、記録の古さを判定するとき（§3）の当たりに数えない（利用者の決定。
Core の TASK の境界の比較も、TASK 自身のファイルを除く。Core の `check` §7）。

拡張は、01_共通契約 §4.3 の項目に加えて、Core の文書の `relations.addresses`、`implements`、`tests[].path` を読む。

### 2.3 変えたパスの集合

コミット C からの **変えたパスの集合** は、Core の `check` の変更集合（Core の `check` §5）と同じく、次の3つの和集合とする。

1. `git diff --cached --name-only -z --no-renames --no-relative <C> --`（C からインデックスへの差）
2. `git diff --name-only -z --no-renames --no-relative --`（インデックスから作業ツリーへの差）
3. `git ls-files --others --exclude-standard --full-name -z`（未追跡のファイル。無視の設定に当たるものを除く）

- Git のコマンドは、ワークスペースのルートを作業ディレクトリとして起動する。1と2はリポジトリのルートからのパスを、3は `--full-name` によりリポジトリのルートからのパスを出す。
  これらをワークスペースのルートからの相対パスに直し、ワークスペースの外のパスを除く。
- `--no-relative` は省かない。利用者の設定 `diff.relative=true` の下では、省くとワークスペースからのパスが出て、ワークスペースの外とみなされ、古い記録を見落とす
  （Git 2.43.0 で実測）。
- 1と2は、利用者の設定で結果が変わらないように、`-c diff.autoRefreshIndex=true`（`false` だと、日時だけが変わった同じ内容のファイルが差として出る）と
  `-c diff.ignoreSubmodules=untracked`（`all` だと、サブモジュールの変更を見落とす）を付けて起動する（Git 2.43.0 で実測）。
- 部分クローンの欠けたオブジェクトを取りに行かない（Core の実行環境の契約と同じ。ネットワークを使わない。01_共通契約 §10）。取りに行く必要があれば、集合を求められないものとする。
- さらに、Core の TASK の境界の比較と同じく、次を除く（Core の `check` §7）。
  - `.spec/plans` と `.spec/journal` と、その配下
  - 入れ子のワークスペースのルート自身と、その配下。入れ子のワークスペースは、ワークスペースのルートより下のディレクトリ d で、`d/.spec/bitz.yaml` が、C の木か作業ツリー
    （無視の設定に当たるファイルを含む）のどちらかで、シンボリックリンクでない通常のファイルとしてあるものとする。d のパスの要素に `.spec` を含むものは除く
  - 記録の置き場 `.spec/extensions/<名前>/`（`.spec/extensions/` の直下のディレクトリ）の配下
- C を解決できない（浅いクローンにない、存在しない）、Git を読めない、またはワークスペースが Git のリポジトリの中にない場合は、集合を**求められない**ものとする。

### 2.4 パスの当たり

変えたパス f が関係するパス p に**当たる**とは、p から末尾の `/` を1つ除いた q について、f が q と等しいか、`q + "/"` で始まることをいう。

f が `/` で終わる場合（中に別の Git のリポジトリがある未追跡のディレクトリでは、§2.3 の3がディレクトリだけを出す）は、中のどのファイルが変わったか分からないので、
安全側に倒し、f と p が重なれば（07_plan §6.1）当たるとする。

## 3. 記録

記録の置き場、名前、読み方の定数は、`schemas/plan-status.schema.json` の `$defs/rules` を正本とする。記録の形は、品質管理のプラグイン `bitz-quality` の
スキーマ（`plugins/bitz-quality/schemas/core-observation.schema.json`、`quality-plan.schema.json`、`quality-review.schema.json`）を正本とし、拡張は
写しをリポジトリに持たない（実装は、開発の実行ではリポジトリのそのファイルを、配布物ではビルドで同梱したものを読む）。

記録のファイルは、次をすべて満たすときだけ **妥当な記録** とする。妥当でない記録は、ないものとして扱い、結果の理由（§8 の `reasons`）にそのパスを書く。

1. 記録の置き場（`.spec/extensions/` から記録のファイルまで）の途中の要素がシンボリックリンクでないディレクトリで、ファイルがシンボリックリンクでない通常のファイルである。
2. 大きさが 1 MiB 以下で、先頭に BOM がなく、UTF-8 の JSON のオブジェクトとして読める。オブジェクトのキーの重複がない。
3. 対応する `bitz-quality` のスキーマに合う。

`observations/` の中の、名前が §3.1 の形に合わないファイルは、黙って無視する。

### 3.1 verify の記録

- 置き場: `.spec/extensions/bitz-sdd/<TASK-ID>/observations/verify-<C>.json`（C は40桁か64桁の小文字の16進数）。
- 妥当な記録の条件に、次を加える。
  - `operation` が `verify`、`role` が `current_gate`。
  - `subjectCommit` がファイル名の C と等しい。
  - `argv` の要素のどれかが、ディレクトリ名の `<TASK-ID>` と等しい。
  - `rawResult` がオブジェクトで、その `operation` が `verify`、`status` が最上位の `status` と等しく、その `revision` が `commit`（40桁か64桁の小文字の16進数）と `dirty`（真偽値）だけを持つ
    オブジェクトで、`revision.commit` が C と等しい。
- 記録の**結果**: `rawResult.revision.dirty` が `true` なら「受け付けない」。そうでなく最上位の `status` が `passed` か `passed_with_warnings` なら「通過」、それ以外は「失敗」。
- 記録が**古い**とは、C からの変えたパスの集合（§2.3）に、その TASK の関係するパス（§2.2）に当たるものがあることをいう。集合を求められなければ、古さを判定できないものとする。
- 注記: 今の `bitz-quality` の `core-observation.schema.json` は `subjectCommit` を40桁に限るので、64桁のコミット（SHA-256 のリポジトリ）の記録は妥当にならない。
  `bitz-quality` のスキーマの改訂を待つ。

### 3.2 品質の記録

- 置き場: `.spec/extensions/bitz-quality/<TASK-ID>/plan.json`（品質計画）と `review.json`（レビュー）。
- 証拠の項目（妥当な `review.json` の `collectedEvidence[]` の1件）の**判定**は、次の順で決める。
  1. `source` が、スキーム（`^[A-Za-z][A-Za-z0-9+.-]*:`）で始まるか、`/` で始まるか、NUL を含めば「不足」。
  2. `source` を、**ワークスペースのルートから**、`.` と `..` を字句の上で畳んで解決する（パーセントの符号の復号と、`#`・`?` の除去はしない）。結果がワークスペースの外なら「不足」。
  3. その位置が、02_note §9.1 の手順5と同じ判定で、シンボリックリンクでない通常のファイルでなければ「不足」。
  4. ファイルのバイト列の SHA-256（小文字の16進数）が `sha256` と等しくなければ「不足」。
  5. `subjectCommit` からの変えたパスの集合を求められなければ「判定できない」。集合に、その TASK の関係するパスに当たるものがあれば「古い」。なければ「集まっている」。

## 4. 段階

- **今の段階** は、`phases` の並びで、通過の記録（07_plan §2）がない最初の段階とする。すべての段階に通過の記録があれば、今の段階はない。
- 段階が**通過できる**とは、§5 の止める条件（`review` 以外）の結果がすべて `passed` であることをいう。`review` は結果に表示するが、通過できるかに影響しない。
  止める条件が1つもない段階（`review` だけの段階）は、通過できるとする。
- `manual` の条件と §5.3 の人の確認は、通過の記録がない段階では `unknown` になるので、それらを持つ段階は、通過を記録するまで「通過できる」にならない。人の確認は、
  第5段の `plan pass` で記録する。
- 通過の記録がある段階でも、条件は評価して表示する。

## 5. 条件の評価

条件の結果は、`passed`、`failed`、`unknown`、`stale` のいずれかとする（提案37 §3.9）。複数の結果をまとめるときは、1つでも `failed` があれば `failed`、
なければ1つでも `stale` があれば `stale`、なければ1つでも `unknown` があれば `unknown`、それ以外は `passed` とする（**まとめの順**）。
段階の TASK についてまとめる条件で、対象の TASK が0件なら `unknown` とする。

| 条件 | 評価 |
|---|---|
| `tasks: done` | 段階の TASK のそれぞれについて、`status` が `done` なら `passed`、そうでなければ（`cancelled` を含む）`failed`。まとめの順でまとめる。取りやめた TASK は、段階から外す（`x-plan` と `x-phase` を消す） |
| `tasks: {ids, status}` | `ids` の各 ID について、その `id` の Core の TASK の文書がちょうど1つあり、その `status` が指定の値なら `passed`、違えば `failed`、文書がないか2つ以上なら `unknown`。まとめの順でまとめる |
| `spec: {id, status}` | その `id` の Core の文書がちょうど1つあり、`status` が指定の値なら `passed`、違えば `failed`、ないか2つ以上なら `unknown` |
| `check: clean` | §1 の1の Core の `check` の `status` が `passed` か `passed_with_warnings` なら `passed`、Core の `check` を起動できないか JSON を読めなければ `unknown`、それ以外は `failed` |
| `lint: clean` | §1 の2の lint の結果に severity が `error` の診断がなければ `passed`、あれば `failed` |
| `verify: {scope: phase}` | 段階の TASK のそれぞれに §5.1 を当て、まとめの順でまとめる |
| `verify: {ids}` | `ids` の各 ID について、その `id` の Core の TASK の文書がちょうど1つあれば §5.1 を当て、なければ `unknown`。まとめの順でまとめる |
| `quality: {scope: phase}` | 段階の TASK のそれぞれに §5.2 を当て、まとめの順でまとめる |
| `review: {scope: phase}` | 止めない。段階の TASK ごとに、妥当な `review.json` の `decision` と、`findings` のうち `resolved` が `false` の件数を表示する。結果は常に `passed` とする |
| `phase: {plan, phase}` | その ID の値を使える PLAN がちょうど1つあり、その段階に通過の記録があれば `passed`、なければ `failed`。PLAN か段階がなければ `unknown` |
| `manual: <文>` | この段階に通過の記録があり、その `manual` に `condition` が同じ文の項目があれば `passed`。それ以外は `unknown`（人の確認を待つ） |

### 5.1 TASK の verify

結果が「受け付けない」の記録は、ないものとして扱う。残りの妥当な記録のうち、古さを判定できて古くないものを**新しい記録**とする。

- 新しい記録に「失敗」が1件でもあれば `failed`。
- そうでなく、新しい記録が1件以上あり、すべて「通過」なら `passed`。
- そうでなく、古さを判定できて古い記録があれば `stale`。
- それ以外（記録がない、受け付けない記録だけ（古いものを含む）、古さを判定できない記録だけ）は `unknown`。

### 5.2 TASK の quality

TASK の `x-risk`（07_plan §5）がなければ `unknown` とする。帯ごとに、次の要素の結果を、まとめの順でまとめる。

| 帯 | 要素 |
|---|---|
| Q0 | (a) `check: clean` と同じ評価、(b) `lint: clean` と同じ評価 |
| Q1 | Q0 に加えて、(c) §5.1 の verify |
| Q2、Q3 | Q1 に加えて、(d)〜(g) |

- (d) 妥当な `plan.json` がなければ `unknown`、あれば `passed`。
- (e) 妥当な `plan.json` がなければ `unknown`。妥当な `review.json` がなければ `unknown`。どちらもあれば、`plan.json` の `evidencePlan` のうち `priority` が
  `required` の各 `evidenceId`（重複は1つとみなす）について、次の結果を求め、まとめの順でまとめる（`required` の `evidenceId` が0件なら `passed`）。
  1. `collectedEvidence` に同じ `evidenceId` の項目がなければ `failed`。
  2. 項目のどれかが「集まっている」（§3.2）なら `passed`。
  3. そうでなく、どれかが「古い」なら `stale`（§5.1 とまとめの順に揃える）。
  4. そうでなく、どれかが「判定できない」なら `unknown`。
  5. それ以外（すべて「不足」）は `failed`。
- (f) 妥当な `review.json` がなければ `unknown`、`independence.independent` が `false` なら `failed`、`true` なら `passed`。
- (g) 人の確認（§5.3）。

`review.json` の `missingEvidenceIds` は使わない（提案37 §3.6.2）。

### 5.3 人の確認

Q2 と Q3 の TASK で、次のどちらかに当たる場合、その段階に通過の記録がなければ、(g) を `unknown`（人の確認を待つ）とする。通過の記録があれば、
人が確かめて記録したものとして `passed` とする。どちらにも当たらなければ `passed` とする。

1. 妥当な `review.json` の `decision` が `not_ready` か `unknown` である。
2. その TASK に、検査の変更（§6.2）が当たる。

## 6. 検査の保護

### 6.1 保護するパス

| 出どころ | パス |
|---|---|
| Core の文書から導く | `status` が `approved` の REQ と TECH の `tests[].path` |
| 既定 | `.spec/bitz.yaml`、`.spec/extensions/` の直下の `*.yaml`（記録の置き場のディレクトリは含めない）、`.github/workflows/` |
| 拡張の設定 | `protectedChecks.paths`（01_共通契約 §8） |

すべてワークスペースのルートからの相対パスである。ワークスペースのルートがリポジトリのルートより下にある場合、リポジトリのルートの `.github/workflows/` は
ワークスペースの外なので、変えたパスの集合（§2.3）に入らず、検査の変更として検出しない。

### 6.2 検査の変更

基準版（01_共通契約 §9。`--base`、既定は `HEAD`）のコミットからの変えたパスの集合（§2.3）のうち、保護するパスのどれかに当たる（§2.4）パスを**検査の変更**とする。
基準版が空として扱われる場合（コミットがない、Git のリポジトリの外）と、集合を求められない場合は、検査の変更はないものとする。

検査の変更が TASK T に**当たる**とは、そのパスと T の `changes` のどれかが重なる（07_plan §6.1 の重なり）ことをいう（記録の古さと違い、T 自身の文書も除かない）。

PLAN の今の段階と通過の記録がある段階について、基準版の同じ ID の PLAN（基準版の `.spec/plans/` の直下にちょうど1つあり、読めて値を使えるもの）に同じ ID の段階があり、
その `exit` と今の `exit` が、YAML を文字列として読んだ値として等しくなければ、その段階に **exit の変更** があるとする。基準版にその PLAN か段階がない場合と、
今の段階でも通過の記録がある段階でもない段階は、exit の変更はないものとする。

## 7. lint の規則

| 規則 | 重大度 | 主語 | 条件 | Core | 基準版 |
|---|---|---|---|---|---|
| `PLAN-REGRESSION` | warning | PLAN | `status` が `active` の値を使える PLAN の、通過の記録がある段階のどれかで、`tasks`、`spec`、`verify`、`quality`、`phase` の条件のどれかの結果が `failed` か `stale` である。lint の中では、`quality` の (a)(b)(g) を `passed` とみなす（§5.2）。`check`、`lint`、`manual`、`review` は評価しない | 一部 | — |
| `PLAN-CHECK-CHANGED` | warning | PLAN | `status` が `active` の値を使える PLAN で、今の段階か通過の記録がある段階の、段階の TASK のどれかに検査の変更が当たるか、それらの段階のどれかに exit の変更がある | 一部 | はい |

- パスは PLAN ファイル、行は `null` とする。
- Core の文書を読めない場合、`PLAN-REGRESSION` は `phase` の条件だけを、`PLAN-CHECK-CHANGED` は exit の変更だけを判定する。
- `PLAN-REGRESSION` の `unknown` は警告にしない（浅いクローンで記録のコミットがない場合などに、誤った警告を出さないため）。

## 8. 結果

### 8.1 `plan status`

| フィールド | `passed` のとき | `error` のとき |
|---|---|---|
| `operation` | `plan-status` | 同じ |
| `status` | `passed` | `error` |
| `plan` | `{id, path, status}` | `null` |
| `currentPhase` | 今の段階の ID。ないときは `null` | `null` |
| `phases[]` | `phases` の並びの順に、§8.1.1 の形 | 空の配列 |
| `nextTasks[]` | §8.2 の TASK の `{id, path}` | 空の配列 |
| `diagnostics[]` | §1 の手順2の lint の診断（01_共通契約 §6.1 の並び） | 手順1で止まれば、その診断1件。手順3で止まれば、手順2の lint の診断と `EXT-PLAN-UNAVAILABLE`（01_共通契約 §6.1 の並び） |

#### 8.1.1 段階

| フィールド | 内容 |
|---|---|
| `id`、`title` | 段階の ID と題 |
| `passed` | 通過の記録があるか |
| `passable` | §4 |
| `tasks[]` | 段階の TASK を `id`、パスの順に。`id`、`path`、`status`（TASK の状態）、`display`（§8.3） |
| `conditions[]` | `exit` の並びの順に、`kind`（条件のキー）、`blocking`（`review` だけ `false`）、`result`、`reasons[]`（結果の理由の文。契約にしない）。`review` の条件だけ、`review[]` を持つ |
| `conditions[].review[]` | 段階の TASK の `id`、パスの順に、`{task, decision, unresolvedFindings}`。妥当な `review.json` がなければ `decision` は `null`、`unresolvedFindings` は0 |
| `checkChanges[]` | 段階の TASK に当たる検査の変更の `{task, path}` を、`task`、`path` の順に。同じ組は1つにまとめる |
| `exitChanged` | この段階に exit の変更があるか（§6.2。対象外の段階は `false`） |

### 8.2 着手できる TASK

PLAN の `status` が `active` の場合に、今の段階の段階の TASK のうち、`status` が `open` で、`relations.requires` の値のうち `^TASK-[0-9]{3,}$` に合う各 ID について、その `id` の Core の TASK の文書が
ちょうど1つあり `status` が `done` であるものを、`id`、パスの順に並べる。PLAN の `status` が `active` でない場合と、今の段階がない場合は、空とする（エラーにしない）。

`plan next` の結果は、`operation` が `plan-next`、`status`、`plan`、`currentPhase`、`nextTasks[]`、`diagnostics[]` を持つ（`plan-status.schema.json` の `$defs/planNext`）。
error のときの値は §8.1 と同じとする。

### 8.3 TASK の表示

04_journal §4.3 の表示（提案37 §4.3）を使う。**状態を持つ記録** は、同じ ID の読めた JOURNAL の記録のうち、`状態` の項目の値が `進行中`、`停止`、`完了待ち`、`訂正`
のどれかであるものとする（語彙にない値の記録は数えない）。

| TASK の状態 | JOURNAL | `display` |
|---|---|---|
| `open` | 状態を持つ記録がない（JOURNAL がない場合を含む） | `未着手` |
| `open` | 最後の状態を持つ記録の `状態` が `進行中`、`停止`、`完了待ち` | その状態 |
| `open` | 最後の状態を持つ記録の `状態` が `訂正` | `未着手` |
| `done` | — | `完了` |
| `cancelled` | — | `取りやめ` |
