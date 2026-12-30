# PLAN の通過の条件の評価

本書は、PLAN の通過の条件の評価（`bitz-sdd plan status`、`bitz-sdd plan next`）と、記録の読み方、記録の古さ、検査の保護、
lint の `PLAN-REGRESSION` と `PLAN-CHECK-CHANGED` を定める（第4段）。設計の経緯は提案37 §3.1、§3.5〜§3.10 にある。PLAN の形と静的な規則は
[07_plan.md](07_plan.md)、用語は [02_note.md](02_note.md) §1 による。

本書のコマンドは記録を**読むだけ**で、書かない。verify の記録は `record verify`（[09_write_commands.md](09_write_commands.md) §3）が書く。段階の通過は `plan pass`（[10_plan_pass.md](10_plan_pass.md)）が記録する。

利用者の決定（2026-12-08 と 2026-12-12）:

- 記録の古さは、記録のコミットから**作業ツリー**までの変えたパス（Core の `check` と同じ集合。ステージした変更と未追跡のファイルを含む。§2.3 に書く、サブモジュールと入れ子のワークスペースの差を除く）で判定する。
- `plan status` は、`check` と `lint` の条件のために、Core の `check --full` と自分の lint を実行する。`verify` は実行せず、記録を読む。
- `PLAN-REGRESSION` と `PLAN-CHECK-CHANGED` は、lint と `plan status` の両方で報告する。lint の中では、`check`、`lint`、`manual`、`review` の条件を評価しない。
- 1つの TASK に `verify` の記録が複数あるときは、古くない記録がすべて通過していれば通す（§5.1）。
- `verify` の記録は、`role` が `current_gate` のものだけを使う。
- 証拠の `source` は、ワークスペースのルートから解決する。
- TASK の文書そのものの変更（状態や `x-` のフィールドの更新）は、記録の古さに数えない。ただし、`changes` などの範囲を狭めて古い記録を有効に戻せないように、
  記録のコミットの版の範囲と今の範囲の両方で古さを判定する（§2.2）。
- 保護するパス（§6.1）は、今の版と基準版のどちらかで保護されているものとする。判定される変更の中で保護を外せないようにする。
- 拡張のフィールドに誤りがある TASK がその PLAN を指していれば、段階の TASK を使う条件を通さない（§2.1。PLAN にない段階を指す TASK にも当てる）。
- 品質計画とレビューの帯が TASK の `x-risk` より低いか、計画が済んでいなければ、`quality` を通さない（§5.2）。
- `PLAN-REGRESSION` は、`status` が `active` の PLAN だけに出す。完了した PLAN は履歴として扱う（`plan status` では、どの状態の PLAN も評価して表示する）。
- 着手できる TASK（§8.2）は、`status` が `active` の PLAN だけで求める。ほかの状態の PLAN では空とする。
- Core の `check` が失敗しているときは、`plan status` と `plan next` の状態を `failed`、終了コードを1とする（2026-12-14。0.9.0 までは `passed` と0だった）。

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
4. §4〜§6 で段階と条件を評価し、結果を出す。手順2の診断に `EXT-CORE-CHECK-FAILED` があれば、評価できた内容を出したうえで、状態を `failed`、終了コードを1とする（TASK と Core の文書を読めず、
   評価が欠けているため）。なければ状態は `passed`、終了コードは0とする。その場合は、通過できない段階、lint のほかの error、`EXT-BASE-UNAVAILABLE` があっても、終了コードを非0にしない
   （`--base` を解決できないと、Core の `check` も失敗するので、ふつうは `failed` になる。01_共通契約 §9）。

`<PLAN-ID>` の字句が `^PLAN-[0-9]{3,}$` に合わなければ、引数の誤り（終了コード4）とする。

結果の形は [`schemas/plan-status.schema.json`](../schemas/plan-status.schema.json) による（§8）。`plan next` は、同じ評価をして、今の段階の着手できる TASK（§8.2）だけを出す。

## 2. 対象の文書と関係するパス

### 2.1 段階の TASK

段階 P の **段階の TASK** は、Core の TASK の文書のうち、`TASK-EXT-INVALID`（07_plan §5）でなく、`x-plan` がその PLAN の ID、`x-phase` が P の ID のものとする。
Core の文書を読めない場合（`EXT-CORE-CHECK-FAILED`）は、段階の TASK はないものとし、TASK と Core の文書を使う条件の結果を `unknown` とする
（`review` を除く。`review` の結果は常に `passed` で、`review[]` は空の配列とする）。

**段階に結び付けられない TASK**: Core の TASK の文書で、`x-plan` の値がその PLAN の ID と等しい文字列であり、かつ `TASK-EXT-INVALID` であるか、`x-phase` の値がその PLAN の
段階の ID のどれとも等しくない（`PLAN-PHASE-UNKNOWN`）ものは、段階の TASK には入れないが、段階の TASK についてまとめる条件
（`tasks: done`、`verify: {scope: phase}`、`quality: {scope: phase}`）の結果に `unknown` を1つ加えてまとめる（§5 のまとめの順）。加える段階は、`x-phase` の値が
その PLAN の段階の ID と等しい文字列ならその段階だけ、そうでなければすべての段階とする。TASK の `status` によらない（取りやめた TASK は、`x-plan` と `x-phase` を消して外す。§5）。

### 2.2 TASK の範囲

TASK T の **範囲の文書** は、T の `relations.addresses` の各値の**持ち主の文書**とする。持ち主の文書は、値が文書の ID（`REQ-001`）ならその `id` の Core の文書、
規範文の ID（`REQ-001:AC-01`）なら `:` の前の ID の Core の文書とする（同じ `id` が2つ以上あれば、そのすべて）。T 自身は範囲の文書に入れない（利用者の決定）。

T の **関係するパス** は、次の和集合とする。

1. T の `changes` の各要素
2. 範囲の文書のファイルのパス
3. 範囲の文書の `implements` の各要素と、`tests[].path` の各要素

T 自身の文書のパスは、`changes` の要素（例: `.spec/`、`.spec/tasks/`）に含まれていても、記録の古さを判定するとき（§3）の当たりに数えない（利用者の決定。
Core の TASK の境界の比較も、TASK 自身のファイルを除く。Core の `check` §7）。

ただし、記録のコミットと今の TASK の `relations.addresses` の文字列の集合が異なれば、verify の記録と品質の証拠を古いとする。
同じ文書の別の規範文を加えた場合も、検証の対象が変わるためである。順序と重複は問わず、値がなければ空集合とする。
変更の集合を取得できない場合、記録の版の TASK を特定できない場合、下記の当たりうるパスがない場合は、この比較に先立ち古さを判定できないものとする。

**記録のコミットの版の関係するパス**: 記録の古さ（§3.1、§3.2）を判定するときは、今の版から求めた上の集合と、記録のコミット C の木の Core の文書から同じ方法で求めた
T の集合の、和集合を使う。C の木の文書は、01_共通契約 §4.3 と同じ読み方で読み、`id` で対応させる（T 自身の文書のパスは、C の木での位置も当たりに数えない）。
読むのは、モードが `100644` か `100755` のファイルとする（01_共通契約 §9 と同じ）。

- C の木の一覧か、Core の文書のどれかの内容を Git から取り出せない場合（部分クローンで欠けたオブジェクトなど）と、C の木に T の `id` の TASK の文書がちょうど1つない場合は、
  古さを判定できないものとする。
- 和集合の中に、**何かが変わったときに当たりうるパス**が1つもない場合は、古さを判定できないものとする（何が変わっても古くならず、確かめたことにならないため）。
  当たりうるパスとは、和集合の要素のうち、次のどれにも当たらないものをいう。このとき、結果の `reasons` に、判定に使える範囲がないことを書く。
  - §2.3 で必ず除くパス（`.spec/plans`、`.spec/journal`、記録の置き場 `.spec/extensions/<名前>/`）自身と、その配下。末尾の `/` のない `.spec/extensions/<名前>` は、
    名前が `.yaml` で終わらず、今そこに通常のファイルがなければ、記録の置き場とみなす
  - T 自身の文書のパス（今の版と C の版での位置）と、その配下
  - §2.3 で除く入れ子のワークスペース（C の木と作業ツリーの両方にあるもの）のルート自身と、その配下
- 取り出せたが YAML などとして読めない文書は、ないものとする（01_共通契約 §4.3）。持ち主の文書がない `relations.addresses` の値は、無視する。

拡張は、01_共通契約 §4.3 の項目に加えて、Core の文書の `relations.addresses`、`implements`、`tests[].path` を読む。

### 2.3 変えたパスの集合

コミット C からの **変えたパスの集合** は、Core の `check` の変更集合（Core の `check` §5）と同じく、次の3つの和集合とする。

1. `git diff --cached --name-only -z --no-renames --no-relative --ignore-submodules=none <C> --`（C からインデックスへの差）
2. `git diff --name-only -z --no-renames --no-relative --ignore-submodules=none --`（インデックスから作業ツリーへの差）
3. `git ls-files --others --exclude-standard --full-name -z`（未追跡のファイル。無視の設定に当たるものを除く）

- Git のコマンドは、ワークスペースのルートを作業ディレクトリとして起動する。1と2はリポジトリのルートからのパスを、3は `--full-name` によりリポジトリのルートからのパスを出す。
  これらをワークスペースのルートからの相対パスに直し、ワークスペースの外のパスを除く。
- `--no-relative` は省かない。利用者の設定 `diff.relative=true` の下では、省くとワークスペースからのパスが出て、ワークスペースの外とみなされ、古い記録を見落とす
  （Git 2.43.0 で実測）。
- 1と2は、`-c status.showUntrackedFiles=all` も付けて起動する（利用者の設定が `no` だと、`--ignore-submodules=none` があっても、サブモジュールの中の未追跡のファイルを見落とす。Git 2.43.0 で実測）。
- 1と2は、`-c diff.autoRefreshIndex=true` を付けて起動する（利用者の設定が `false` だと、日時だけが変わった同じ内容のファイルが差として出る。Git 2.43.0 で実測）。
  このため、Git が `.git/index` の日時の情報を書き直すことがある。ワークスペースのファイルは変えない。
- 1と2は、`-c core.safecrlf=false` も付けて起動する。下のとおり、標準エラー出力に何かがあれば集合を求められないものとするので、害のない改行コードの変換の警告を出させないためである（Git 2.43.0 で実測）。
- `--ignore-submodules=none` は引数で付ける。`.gitmodules` のサブモジュールごとの `ignore` は `-c diff.ignoreSubmodules` より優先するので、設定の形では
  `ignore = all` のサブモジュールの変更を見落とす（Git 2.43.0 で実測）。サブモジュールの中の未追跡のファイルも、ワークスペースの未追跡のファイルと同じく数える。
- 部分クローンの欠けたオブジェクトを取りに行かない（Core の実行環境の契約と同じ。ネットワークを使わない。01_共通契約 §10）。取りに行く必要があれば、集合を求められないものとする。
- さらに、Core の TASK の境界の比較と同じく、次を除く（Core の `check` §7）。
  - `.spec/plans` と `.spec/journal` と、その配下
  - 入れ子のワークスペースのルート自身と、その配下。入れ子のワークスペースは、ワークスペースのルートより下のディレクトリ d で、`d/.spec/bitz.yaml` が、C の木と作業ツリー
    の**両方**で、シンボリックリンクでない通常のファイルとしてあるものとする。d のパスの要素に `.spec` を含むものは除く。Core はどちらか一方にあれば除くが、ここでは、
    後から `bitz.yaml` を置くか消すかして変更を隠せないように、両方にあるものに限る
  - 記録の置き場 `.spec/extensions/<名前>/`（`.spec/extensions/` の直下のディレクトリ）の配下
- 入れ子のワークスペースを理由に除いたパスが、TASK の関係するパスに当たるとき（§2.4）は、その TASK を使う条件の `reasons` に、その入れ子のルートを書く
  （Core の `SPEC-TASK-BOUNDARY-003` に当たる。結果は変えない）。
- C を解決できない（浅いクローンにない、存在しない）、Git を読めない、ワークスペースが Git のリポジトリの中にない、または1〜3の Git のどれかが正常に終わっても標準エラー出力に何かを書く場合は、集合を**求められない**ものとする。
  Git は、中を調べられないディレクトリがあると、警告だけを出して終了コード0で終わり、中のファイルを一覧から抜くためである（`git ls-files` は 09_write_commands §3.2、`git diff` は Git 2.43.0 で実測）。
  なお、Git が害のない警告を書く場合（`.gitattributes` の否定のパターン、標準エラー出力に書く clean フィルター、`GIT_TRACE` など）も、同じく集合を求められないものとする。

### 2.4 パスの当たり

変えたパス f が関係するパス p に**当たる**とは、f と p が重なる（07_plan §6.1。等しいか、一方が他方の配下にある）ことをいう。

p が f の配下にある場合（f が p の親）も当たりとする。サブモジュール、シンボリックリンク、中に別の Git のリポジトリがある未追跡のディレクトリでは、
Git がその場所だけを変えたパスとして出し、中のどのファイルが変わったかが分からないので、安全側に倒すためである。

**実の位置**: 関係するパス（§2.2）、保護するパス（§6.1）、検査の変更が当たるかを見る TASK の `changes`（§6.2）の各パス p について、作業ツリーで、p の途中の要素か p 自身が
シンボリックリンクなら、リンクをたどった先の位置（Python の `os.path.realpath` と同じ。先がなくてもよい）と、たどる途中で通ったすべてのシンボリックリンク自身の位置を、
ワークスペースのルートからの相対パスにして、p に加えて使う（`a → b → v1` のつながったリンクで、途中の `b` の先を替えた変更にも当たるようにする）。
Git は、リンク越しのパスでなく実の位置で変更を出すためである。位置を求めるだけで、先の内容は読まない。加えた位置も、§2.2 の「当たりうるパス」に数える。
先がワークスペースのルート自身なら、変えたパスのどれとも重なるとする。たどった先か途中のリンクがワークスペースの外にあるか、リンクが循環しているか（1つのパスで40個を超えてたどった場合を含む）、途中を読む権限がない場合は、
p と、通ったワークスペースの中のリンクの位置を使い、関係するパスについては、当たるものがなければ古さを判定できないものとする（外のリンクの付け替えは Git に見えないため）。

## 3. 記録

記録の置き場、名前、読み方の定数は、`schemas/plan-status.schema.json` の `$defs/rules` を正本とする。記録の形は、品質管理のプラグイン `bitz-quality` の
スキーマ（`plugins/bitz-quality/schemas/core-observation.schema.json`、`quality-plan.schema.json`、`quality-review.schema.json`）を正本とし、拡張は
写しをリポジトリに持たない（実装は、開発の実行ではリポジトリのそのファイルを、配布物ではビルドで同梱したものを読む）。

記録のファイルは、次をすべて満たすときだけ **妥当な記録** とする。妥当でない `plan.json` と `review.json` は、ないものとして扱い（§5.2）、妥当でない verify の記録は、TASK の verify を通さない（§5.1）。
どちらも、結果の理由（§8 の `reasons`）にそのパスを書く。

1. 記録の置き場（`.spec/extensions/` から記録のファイルまで）の途中の要素がシンボリックリンクでないディレクトリで、ファイルがシンボリックリンクでない通常のファイルである。
2. 大きさが 1 MiB 以下で、先頭に BOM がなく、UTF-8 の JSON のオブジェクトとして読める。オブジェクトのキーの重複がない。
3. 対応する `bitz-quality` のスキーマに合う。

`observations/` の中の、名前が §3.1 の形に合わないファイルは、黙って無視する。

### 3.1 verify の記録

- 置き場: `.spec/extensions/bitz-sdd/<TASK-ID>/observations/verify-<C>.json`（C は40桁か64桁の小文字の16進数）。
- 妥当な記録の条件に、次を加える。
  - `operation` が `verify`。
  - 最上位の `status` が `passed` か `passed_with_warnings` なら、`exitCode` が0。
  - `subjectCommit` がファイル名の C と等しい。
  - `argv` の要素のどれかが、ディレクトリ名の `<TASK-ID>` と等しい。
  - `rawResult` がオブジェクトで、その `operation` が `verify`、`status` が最上位の `status` と等しく、その `revision` が `commit`（40桁か64桁の小文字の16進数）と `dirty`（真偽値）だけを持つ
    オブジェクトで、`revision.commit` が C と等しい。
- `role` が `current_gate` でない記録は、ほかが妥当なら、ないものとして扱う（利用者の決定。`reasons` にも書かない）。
- 記録の**結果**: `rawResult.revision.dirty` が `true` なら「受け付けない」。そうでなく最上位の `status` が `passed` か `passed_with_warnings` なら「通過」、それ以外は「失敗」。
- 記録が**古い**とは、C からの変えたパスの集合（§2.3）に、その TASK の関係するパス（§2.2。C の版を含む）に当たるものがあるか、§2.2 の `relations.addresses` の集合が変わったことをいう。集合か C の版の関係するパスを求められなければ、古さを判定できないものとする。
- 注記: 今の `bitz-quality` の `core-observation.schema.json` は `subjectCommit` を40桁に限るので、64桁のコミット（SHA-256 のリポジトリ）の記録は妥当にならない。
  `bitz-quality` のスキーマの改訂を待つ。

### 3.2 品質の記録

- 置き場: `.spec/extensions/bitz-quality/<TASK-ID>/plan.json`（品質計画）と `review.json`（レビュー）。
- 証拠の項目（妥当な `review.json` の `collectedEvidence[]` の1件）の**判定**は、次の順で決める。
  1. `source` が、スキーム（`^[A-Za-z][A-Za-z0-9+.-]*:`）で始まるか、`/` で始まるか、NUL を含めば「不足」。
  2. `source` を、**ワークスペースのルートから**、`.` と `..` を字句の上で畳んで解決する（パーセントの符号の復号と、`#`・`?` の除去はしない）。結果がワークスペースの外なら「不足」。
  3. その位置が、02_note §9.1 の手順5と同じ判定で、シンボリックリンクでない通常のファイルでなければ「不足」。
  4. ファイルのバイト列の SHA-256（小文字の16進数）が `sha256` と等しくなければ「不足」。
  5. 古さの判定（`revalidated` の有無で分ける。0.19.0、REQ-031）:
     - **`revalidated` がない場合**: `subjectCommit` からの変えたパスの集合か、`subjectCommit` の版の関係するパス（§2.2）を求められなければ「判定できない」。集合に、その TASK の関係するパスに当たるものがあるか、§2.2 の `relations.addresses` の集合が変わっていれば「古い」。なければ「集まっている」。
     - **`revalidated` がある場合**（`C0 = subjectCommit`、`C1 = revalidated.commit`）:
       1. `C0` と `C1` の両方のコミット、`C0` の木と `C1` の木の Core の文書（それぞれに該当 TASK の文書がちょうど 1 つあること）、`C0` の木と `C1` の木の差（`git diff-tree -r --name-only --no-renames --no-relative --ignore-submodules=none -z <C0> <C1>` からワークスペース外を除く）、および `C1` から作業ツリーまでの変えたパスの集合（§2.3）がすべて取得できることを確かめる。いずれか取得できない場合は「判定できない」。
       2. 関係するパスは、`C0` の版・`C1` の版・今の版の 3 版の和集合に §2.4 の実の位置を加えたもの（TASK 自身の 3 版の位置を除く）とする。入れ子のワークスペース除外は、`C0..C1` 差分・`C1` から作業ツリーまでの変更集合・3 版の和集合に対する当たりうるパス判定のすべてで、`C0` の木・`C1` の木・作業ツリーの 3 つすべてで通常ファイル `d/.spec/bitz.yaml` が存在するものに適用する。和集合に当たりうるパス（§2.2）が 1 つもない場合は「判定できない」。
       3. 安全条件 (a)〜(c) を検査する:
          - (a) `C0 != C1` であり、かつ `C0` が `C1` の祖先である（`git merge-base --is-ancestor <C0> <C1>` が真）。
          - (b) `C0` の版と `C1` の版の TASK の `relations.addresses` の集合が一致する。
          - (c) `C0..C1` の差分から §2.3 の除外規則（上記 3 版の入れ子除外）と TASK 自身の 3 版の位置を除いた集合のうち、上記 3 版の関係するパスに当たるパスが 1 件以上あり、そのすべてが正規相対パスの完全一致（ディレクトリ指定による一括包含は不可）で `revalidated.checkedPaths` に含まれている。
       4. 安全条件 (a)〜(c) のいずれかが不成立なら「古い」（§2.4 の未解決シンボリックリンクがあり、`C0..C1` でも `C1` 以降でも当たる変更がない場合は「判定できない」）。
       5. 安全条件 (a)〜(c) がすべて成立した場合、`C1` から作業ツリーまでの変えたパスの集合（上記 3 版の入れ子除外と TASK 自身の 3 版の位置を除く）に、上記 3 版の関係するパスに当たるものがあるか、`C1` の版と今の版の `relations.addresses` の集合が変わっていれば「古い」。そうでなく §2.4 の未解決シンボリックリンクがあれば「判定できない」。いずれにも当たらなければ「集まっている」。

## 4. 段階

- **今の段階** は、`phases` の並びで、通過の記録（07_plan §2）がない最初の段階とする。すべての段階に通過の記録があれば、今の段階はない。
- 段階が**通過できる**（`passable`）とは、次の2つをどちらも満たすことをいう。
  1. §5 の止める条件（`review` 以外）の結果が、すべて `passed` である。止める条件が1つもない段階（`review` だけの段階）は、満たすとする。
  2. §4.1 の「条件の変更の確認」に当たらない。
- `review` は結果に表示するが、通過できるかに影響しない。
- `manual` の条件、§4.1、§5.3 の人の確認は、通過の記録がない段階では満たされないので、それらに当たる段階は、通過を記録するまで「通過できる」にならない。
  人の確認は、`plan pass` で記録する。`plan pass` は、人に示す変更を、基準版との差でなく履歴から求め、リスクの帯によらず確認を求める（10_plan_pass §3、§5）。
- 通過の記録がある段階でも、条件は評価して表示する。

### 4.1 条件の変更の確認

通過の記録がない段階で、その `exitChanged`（§6.2、§8.1.1）が `true`（exit の変更がある）か `null`（判定できない）なら、人の確認が要るものとし、通過できない。
止める条件がない段階にも当てる。`quality` の条件の中でなくここで止めるのは、`exit` から `quality` を消す変更でも止めるためである。

ただし、提案37 §3.7 のとおり、Q0 と Q1 だけの段階は `exitChanged` と `PLAN-CHECK-CHANGED` で知らせるだけとし、止めない。これに当たるのは、次をすべて満たす場合に限る。

- 今の版の Core の文書を読めて（Core の `check` が通過し）、基準版を使えて（01_共通契約 §9）、次の2つを合わせた TASK が1件以上ある。
  - 今の版の、その段階の TASK と、その段階に `unknown` を加える「段階に結び付けられない TASK」（§2.1）
  - 基準版の TASK と基準版の同じ ID の PLAN から、同じ方法で求めた、その段階の TASK と結び付けられない TASK。段階の ID が消えたことで exit の変更があるとした場合
    （§6.2）は、消えた段階の分も合わせる
- それらの `x-risk` の値が、今の版でも基準版でも、すべて `Q0` か `Q1` である。TASK は `id` で対応させ、その `id` の文書がない版は見ない。
  その版で TASK が段階に属していなくても、値は見る。

TASK が0件の場合、`x-risk` がないか語彙にない TASK がある場合、どちらかの版で `Q2` か `Q3` の TASK がある場合は、止める。同じ変更の中で TASK を段階から外すか、
`x-risk` を下げるか、誤った値にして、確認を外せないようにするためである。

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

TASK の `status` が `cancelled` なら過去の記録によらず `failed` とする。Core は取りやめた TASK を検証できない。
`reasons` に TASK の ID と、段階の対象なら `x-plan` と `x-phase` を外し、`verify.ids` に指定した場合はその条件を見直すように書く。

それ以外では、結果が「受け付けない」の記録は、ないものとして扱う。残りの妥当な記録のうち、古さを判定できて古くないものを**新しい記録**とする。

- 新しい記録に「失敗」が1件でもあれば `failed`。
- そうでなく、新しい記録が1件以上あり、すべて「通過」で、妥当でない verify の記録（名前の形が合うのに §3 と §3.1 の条件を満たさないもの）が1件もなければ `passed`。
  妥当でない記録があれば `unknown` とする（失敗の記録を壊して、前の通過だけを残せないようにする。記録を直すか消せば戻る）。
- そうでなく、古さを判定できて古い記録があれば `stale`。
- それ以外（記録がない、受け付けない記録だけ（古いものを含む）、古さを判定できない記録だけ）は `unknown`。

TASK に新しい記録が1件以上ある場合は、結果によらず、その条件の `reasons`（§8.1.1）に、その TASK の古い記録、古さを判定できない記録、受け付けない記録についての理由を書かない。妥当でない記録（§3）の理由と、新しい記録から求めた理由（§2.3 の入れ子のルートなど）は書く。結果を決めていない記録の理由は、採り直した後も残り続け、条件が満たされていないように読めるためである（提案40 §3.4 の発見6）。`quality` の (c) も同じとする。`reasons` は契約にしない（§8.1.1）ので、fixture では比べず、実装の単体試験で確かめる。

### 5.2 TASK の quality

TASK の `x-risk`（07_plan §5）がなければ `unknown` とする。帯ごとに、次の要素の結果を、まとめの順でまとめる。

| 帯 | 要素 |
|---|---|
| Q0 | (a) `check: clean` と同じ評価、(b) `lint: clean` と同じ評価 |
| Q1 | Q0 に加えて、(c) §5.1 の verify |
| Q2、Q3 | Q1 に加えて、(d)〜(g) |

- (d) 妥当な `plan.json` がない、`planningStatus` が `proposed` でない（`needs_information`、`blocked`）、`risk.band` が `null` か TASK の `x-risk` より低い、の
  どれかに当たれば `unknown`、そうでなければ `passed`。
- (e) 妥当な `plan.json` がなければ `unknown`。妥当な `review.json` がなければ `unknown`。どちらもあれば、`plan.json` の `evidencePlan` のうち `priority` が
  `required` の各 `evidenceId`（重複は1つとみなす）について、次の結果を求め、まとめの順でまとめる。`required` の `evidenceId` が0件なら `unknown` とする
  （Q2 と Q3 は証拠を求める帯で、0件ではレビューの後の変更にも気付けないため）。
  1. `collectedEvidence` に同じ `evidenceId` の項目がなければ `failed`。
  2. 項目のどれかが「集まっている」（§3.2）なら `passed`。
  3. そうでなく、どれかが「古い」なら `stale`（§5.1 とまとめの順に揃える）。
  4. そうでなく、どれかが「判定できない」なら `unknown`。
  5. それ以外（すべて「不足」）は `failed`。
- (f) 妥当な `review.json` がなければ `unknown`。`independence.independent` が `false` か、`independence.implementationRunId` と `independence.reviewRunId` が同じなら `failed`。そうでなく `riskBand` が `null` か TASK の `x-risk` より低ければ `unknown`。
  それ以外は `passed`。
- (g) 人の確認（§5.3）。

`review.json` の `missingEvidenceIds` は使わない（提案37 §3.6.2）。

### 5.3 人の確認

Q2 と Q3 の TASK で、次のどれかに当たる場合、その段階に通過の記録がなければ、(g) を `unknown`（人の確認を待つ）とする。通過の記録があれば、
人が確かめて記録したものとして `passed` とする。どれにも当たらなければ `passed` とする。

1. 妥当な `review.json` の `decision` が `not_ready` か `unknown` である。
2. その TASK に、検査の変更（§6.2）が当たる。
3. 検査の変更を判定できない（§6.2）。

exit の変更は、ここでなく §4.1 で止める。

## 6. 検査の保護

### 6.1 保護するパス

| 出どころ | パス |
|---|---|
| Core の文書から導く | 今の版か基準版で、`status` が `approved` の REQ と TECH の `tests[].path` |
| 既定 | `.spec/bitz.yaml`、`.spec/extensions/` の直下の `*.yaml`（記録の置き場のディレクトリは含めない。変えたパスが `.spec/extensions` か `.spec` 自身の場合も当たるとする）、`.github/workflows/` |
| 拡張の設定 | 今の版か基準版の設定の `protectedChecks.paths`（01_共通契約 §8。基準版の設定のファイルがない、UTF-8 か YAML として読めない、上限を超える、スキーマに合わない場合は、基準版の分はないものとする。Git から内容を取り出せない場合は、01_共通契約 §9 の `EXT-BASE-UNAVAILABLE` とする） |

すべてワークスペースのルートからの相対パスである。ワークスペースのルートがリポジトリのルートより下にある場合、リポジトリのルートの `.github/workflows/` は
ワークスペースの外なので、変えたパスの集合（§2.3）に入らず、検査の変更として検出しない。

### 6.2 検査の変更

基準版（01_共通契約 §9。`--base`、既定は `HEAD`）のコミットからの変えたパスの集合（§2.3）のうち、保護するパスのどれかに当たる（§2.4）パスを**検査の変更**とする。
基準版が空として扱われる場合（コミットがない、Git のリポジトリの外）は、検査の変更も exit の変更もないものとする。
基準版を使えない場合（`EXT-BASE-UNAVAILABLE`。01_共通契約 §9）と、基準版は空でないのに集合を求められない場合は、検査の変更と exit の変更を**判定できない**ものとする
（「ない」とはしない。§4.1、§5.3）。

検査の変更が TASK T に**当たる**とは、そのパスと、次のどれかが重なる（07_plan §6.1。実の位置を含む。§2.4）ことをいう。

1. T の `changes` の要素（記録の古さと違い、T 自身の文書も除かない）
2. T の関係するパスのうち、範囲の文書とその `implements`、`tests[].path`（§2.2 の2と3）

どちらも、今の版の T と、基準版の T（同じ `id` の TASK の文書がちょうど1つ。基準版の Core の文書から求める）の両方で見る。基準版も見るのは、同じ変更の中で範囲を狭めて、
検査の変更を外せないようにするためである。2を見るのは、TASK が満たす REQ の試験を変えたのに、`changes` に書き忘れた場合にも知らせるためである。

**exit の変更** は、PLAN の**対象の段階**（今の段階と、通過の記録がある段階）について判定する。`exit` の値は、YAML を文字列として読んだ値として比べる。
「基準版の PLAN」は、基準版の `.spec/plans/` の直下に、その ID のファイルがちょうど1つあり、読めて値を使えるものとする。対象の段階が次のどれかに当たれば、
その段階に exit の変更があるとする。

1. **同じ段階の exit が変わった**: 基準版の同じ ID の PLAN に同じ ID の段階があり、その `exit` が今の `exit` と等しくない。
2. **段階が消えた**: 基準版の同じ ID の PLAN にある段階の ID のどれかが、今の PLAN にない。この場合は、今の段階（今の段階がなければ、最後の段階）だけに当てる。
3. **TASK に当たる exit が変わった**: その段階の TASK か、その段階に `unknown` を加える「段階に結び付けられない TASK」（§2.1）のどれかが、基準版（同じ `id` の TASK の
   文書がちょうど1つ）で、基準版の PLAN の別の段階（同じ PLAN の別の段階か、別の PLAN の段階）に属していて、その段階の `exit` が今の段階の `exit` と等しくない。
   基準版で属していたとは、`x-plan` と `x-phase` の値が、その PLAN と段階の ID と等しい文字列であることをいう（ほかの拡張のフィールドの誤りは問わない）。

- 2と3は、段階か PLAN の ID を変えて、または TASK を条件の弱い段階へ移して、条件の変更を隠せないようにするためである。ID を変えても `exit` が等しければ、3には当たらない。
- 基準版にその PLAN か段階がなく、2と3にも当たらない場合（PLAN を作った、段階を足した、TASK を新しく段階に入れた）は、exit の変更はないものとする。
- 対象の段階でない段階には、exit の変更はないものとする。
- 今の版の Core の文書を読めない場合は、3を判定できない。1か2に当たる段階は exit の変更があるとし、当たらない対象の段階は、exit の変更を**判定できない**（`exitChanged` は `null`）
  ものとする。基準版が空の場合は、ほかと同じく exit の変更はないものとする。

## 7. lint の規則

| 規則 | 重大度 | 主語 | 条件 | Core | 基準版 |
|---|---|---|---|---|---|
| `PLAN-REGRESSION` | warning | PLAN | `status` が `active` の値を使える PLAN の、通過の記録がある段階のどれかで、`tasks`、`spec`、`verify`、`quality`、`phase` の条件のどれかの結果が `failed` か `stale` である。lint の中では、`quality` の (a)(b)(g) を `passed` とみなす（§5.2）。`check`、`lint`、`manual`、`review` は評価しない | 一部 | — |
| `PLAN-CHECK-CHANGED` | warning | PLAN | `status` が `active` か、基準版の PLAN（§6.2）の `status` が `active` の、値を使える PLAN で、今の段階か通過の記録がある段階の、段階の TASK のどれかに検査の変更が当たるか、それらの段階のどれかに exit の変更がある | 一部 | はい |

- パスは PLAN ファイル、行は `null` とする。
- `PLAN-CHECK-CHANGED` を基準版の `status` でも見るのは、1つの変更の中で PLAN を `done` か `cancelled` にしながら、検査や exit を緩めた場合にも知らせるためである。定数は `$defs/rules` の
  `checkChangedPlanStatuses` と `checkChangedBasePlanStatuses` による。
- Core の文書を読めない場合、`PLAN-REGRESSION` は `phase` の条件だけを、`PLAN-CHECK-CHANGED` は exit の変更の1と2（§6.2）だけを判定する。
- `PLAN-CHECK-CHANGED` は、検査の変更か exit の変更を判定できない場合（§6.2）には、その判定できない部分を警告にしない（`plan status` の `null` と、基準版を使えないときの
  `EXT-BASE-UNAVAILABLE` で知らせる）。
- `PLAN-REGRESSION` の `unknown` は警告にしない（浅いクローンで記録のコミットがない場合などに、誤った警告を出さないため）。
- `PLAN-REGRESSION` の `message` には、段階ごとに、当たった条件と結果を書く。当たった `verify` か `quality` の条件の評価で §5.1 を当てた TASK（`quality` では (c) を持つ帯の TASK）に、§5.1 の結果が `stale` のものが1つでもあれば、記録を採り直すコマンド
  `bitz-sdd record verify --plan <PLAN-ID> --all-phases`（`<PLAN-ID>` は PLAN の `id`）を、変更をコミットしてからワークスペースのルートで実行するように書く。`main` の取り込みなど、自分の変更でない変更でも記録は古くなるためである（提案40 §3.4 の発見8）。`quality` が品質の証拠（§5.2 の (e)）だけで `stale` の場合は、verify の記録を採り直しても直らないので、コマンドを書かず、証拠を集め直すように書く。`message` は契約にしない（01_共通契約 §6.1）ので、fixture では比べず、実装の単体試験で確かめる。

## 8. 結果

### 8.1 `plan status`

| フィールド | `passed` と `failed` のとき | `error` のとき |
|---|---|---|
| `operation` | `plan-status` | 同じ |
| `status` | `passed` か `failed`（§1 の4） | `error` |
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
| `passable` | §4（条件の結果がすべて `passed` でも、§4.1 に当たれば `false`。理由は `exitChanged` で分かる） |
| `tasks[]` | 段階の TASK を `id`、パスの順に。`id`、`path`、`status`（TASK の状態）、`display`（§8.3） |
| `conditions[]` | `exit` の並びの順に、`kind`（条件のキー）、`blocking`（`review` だけ `false`）、`result`、`reasons[]`（結果の理由の文。契約にしない）。`review` の条件だけ、`review[]` を持つ |
| `conditions[].review[]` | 段階の TASK の `id`、パスの順に、`{task, decision, unresolvedFindings}`。妥当な `review.json` がなければ `decision` は `null`、`unresolvedFindings` は0 |
| `checkChanges[]` | 段階の TASK に当たる検査の変更の `{task, path}` を、`task`、`path` の順に。同じ組は1つにまとめる。検査の変更を判定できない場合（§6.2）は、段階の TASK の有無によらず、すべての段階で `null` |
| `exitChanged` | この段階に exit の変更があるか（§6.2。対象外の段階は `false`）。対象の段階で判定できない場合は `null` |

#### 8.1.2 text の形

PLAN の `status` が `active` で、今の段階がない（すべての段階に通過の記録がある）場合は、`plan status` の text の形に、すべての段階の通過を記録したことと、PLAN の `status` を `done` にすることを示す。
`active` のままだと、後の変更で記録が古くなるたびに `PLAN-REGRESSION` が出るためである（`done` の PLAN には出さない。本書の冒頭。提案40 §3.4 の発見8）。
`PLAN-REGRESSION` がある場合は、`done` にする前に、回帰を直す（§7 の採り直しなど）ことを先に示す（`done` にすると回帰の警告が消えるため）。Core の `check` が失敗している場合も示す。
`plan next` は §8.2 の `all-phases-passed` と `core-check-failed` で示す。text の形は契約にしない（03_fixtureの形式 §4）ので、実装の単体試験で確かめる。

### 8.2 着手できる TASK

PLAN の `status` が `active` の場合に、今の段階の段階の TASK のうち、`status` が `open` で、`relations.requires` の値のうち `^TASK-[0-9]{3,}$` に合う各 ID について、その `id` の Core の TASK の文書が
ちょうど1つあり `status` が `done` であるものを、`id`、パスの順に並べる。PLAN の `status` が `active` でない場合と、今の段階がない場合は、空とする（エラーにしない）。

`plan next` の結果は、`operation` が `plan-next`、`status`、`plan`、`currentPhase`、`nextTasks[]`、`nextTasksReason`、`otherTasks[]`、`diagnostics[]` を持つ（`plan-status.schema.json` の `$defs/planNext`）。
error のときの値は §8.1 と同じとする。

`nextTasksReason` は、`nextTasks` が空の場合の理由とし、次のうち最初に当たるものとする。`nextTasks` が空でなければ `null` とする。

| 値 | 条件 |
|---|---|
| `core-check-failed` | `EXT-CORE-CHECK-FAILED` がある |
| `plan-not-active` | PLAN の `status` が `active` でない |
| `all-phases-passed` | 今の段階がない |
| `no-tasks` | 今の段階の TASK（§2.1）が0件である |
| `tasks-done` | 今の段階の TASK のすべての `status` が `done` で、今の段階に `unknown` を加える「段階に結び付けられない TASK」（§2.1）もない |
| `tasks-closed` | 今の段階の TASK のすべての `status` が `open` でない（取りやめたものか、結び付けられないものがある） |
| `tasks-waiting` | それ以外（`open` の TASK のすべてが、先行する TASK を待っている） |

`otherTasks[]`（着手できる TASK でないもの）は、今の段階の TASK のうち `nextTasks` にないものと、今の段階に `unknown` を加える「段階に結び付けられない TASK」（§2.1）を、`id`、パスの順に並べた
`{id, path, reason, requires}` とする。`nextTasksReason` が上の初めの3つのどれかなら、空とする。`nextTasks` が空でない場合も並べる。

| `reason` | 条件（上から順に、最初に当たるもの） |
|---|---|
| `invalid-extension` | 段階に結び付けられない TASK で、`TASK-EXT-INVALID`（07_plan §5）である |
| `phase-unknown` | 段階に結び付けられない TASK で、上に当たらない（`x-phase` が PLAN の段階の ID のどれでもない） |
| `done`、`cancelled` | TASK の `status` がその値である |
| `requires-open` | 先行する TASK が終わっていない。`requires` に、`relations.requires` の `^TASK-[0-9]{3,}$` に合う値のうち、その `id` の Core の TASK の文書がちょうど1つあって `status` が `done` である、とはいえないものを、コードポイントの順に、重複なしで、`{id, status}` として入れる。`status` は、その文書がちょうど1つならその値（`open` か `cancelled`）、そうでなければ `null` |

`requires` は、`reason` が `requires-open` でなければ空の配列とする。`error` のときは、`nextTasksReason` を `null`、`otherTasks` を空の配列とする。

text の形では、理由と、次に行うことを文で示す。

- `core-check-failed`: Core の `check --full` の診断を直す（`--base` を指定していれば、解決できるリビジョンかも確かめる）。PLAN が `active` で今の段階がなければ、直した後に PLAN の `status` を `done` にすることも示す。`PLAN-REGRESSION` があれば、先に回帰を直す（§8.1.2）。
- `all-phases-passed`: すべての段階の通過を記録したので、PLAN の `status` を `done` にする。`PLAN-REGRESSION` があれば、先に回帰を直す（§8.1.2）。
- `tasks-done`: `plan status` で条件を見て、`plan pass` の下見へ進む。
- `tasks-closed`: 取りやめた TASK は `x-plan` と `x-phase` を消して段階から外し、結び付けられない TASK は直す（そのままでは `tasks: done` を満たせない）。
- `tasks-waiting`: 先行する TASK を先に終わらせる。取りやめたものか、後の段階のものなら、`relations.requires` か段階を見直す。
- `requires-open`: 先行する TASK の ID と状態を示す。`cancelled` のものは待っても終わらないので、`relations.requires` を見直すことを示す。

### 8.3 TASK の表示

04_journal §4.3 の表示（提案37 §4.3）を使う。**状態を持つ記録** は、同じ ID の読めた JOURNAL の記録のうち、`状態` の項目の値が `進行中`、`停止`、`完了待ち`、`訂正`、`再確認`
のどれかであるものとする（語彙にない値の記録は数えない）。

| TASK の状態 | JOURNAL | `display` |
|---|---|---|
| `open` | 状態を持つ記録がない（JOURNAL がない場合を含む） | `未着手` |
| `open` | 最後の状態を持つ記録の `状態` が `進行中`、`停止`、`完了待ち` | その状態 |
| `open` | 最後の状態を持つ記録の `状態` が `訂正` または `再確認` | `未着手` |
| `done` | — | `完了` |
| `cancelled` | — | `取りやめ` |
