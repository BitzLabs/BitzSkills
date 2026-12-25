# 段階の通過の記録

本書は、PLAN の段階の通過を記録するコマンド `bitz-sdd plan pass` と、段階の TASK をまとめて確かめる `bitz-sdd record verify --plan` を定める（第5段の後半）。
設計の経緯は提案37 §3.8、§3.10 にある。条件の評価は [08_plan_status.md](08_plan_status.md)、書き込みの共通の決まりは [09_write_commands.md](09_write_commands.md) §1、
用語は [02_note.md](02_note.md) §1 による。

利用者の決定（2026-12-13）:

- 人の確認は、オプションで渡す。確認が要る項目の一覧を番号付きで出し、人が番号ごとに結果の文を付けて実行する。
- 人に示す変更は、段階の始まりから自動で求める。検査の変更は段階の始まりから、通過の条件の変更は PLAN が `active` になってから今までの全部とする。
- `plan pass` では、検査と通過の条件の変更があれば、リスクの帯によらず人の確認を求める。

段階の通過は「次へ進む」という人の判断である。エージェントは、人が示した判断なしに `--by` を付けて実行しない（規約。コマンドは検査できない）。

## 1. コマンド

```text
bitz-sdd plan pass <PLAN-ID> <段階の ID> [--workspace <パス>] [--format json|text]
bitz-sdd plan pass <PLAN-ID> <段階の ID> --by <名前> --commit <コミットの ID> [--confirm <番号>=<文>]... [--at <日>] [--workspace <パス>] [--format json|text]
bitz-sdd record verify --plan <PLAN-ID> [--all-phases] [--workspace <パス>] [--timeout <秒>] [--format json|text]
```

1つ目は**下見**で、評価と、人の確認が要る項目の一覧を出すだけで、書かない。2つ目が記録する。

次は引数の誤り（終了コード4）とする。

- PLAN の ID（`^PLAN-[0-9]{3,}$`）と段階の ID（`^P[1-9][0-9]*$`）が、この順にちょうど1つずつない。
- `--by` がないのに、`--commit`、`--confirm`、`--at` のどれかがある。`--by` があるのに `--commit` がない。
- `--commit` の値が、40桁か64桁の小文字の16進数でない（省略した ID や `HEAD` は使えない）。
- `--confirm` の値が、`^[1-9][0-9]{0,5}$` の番号と `=` で始まらないか（最初の `=` より後の全部を文とする）、同じ番号が2つ以上ある。`--at` の値が、07_plan §3.2 の実在する日の `YYYY-MM-DD` でない。
- `--by` の値か `--confirm` の文が、前後の空白（Python の `str.strip`）を除くと空になるか、除いた後に制御文字（Unicode の `Cc`。LF とタブを含む）、U+2028、U+2029、
  UTF-8 で表せない文字がある。どちらも1行の文とする。
- `plan pass` に `--base` がある（比べる範囲は §3 で自動で決める）。
- `record verify` に、`--plan` と TASK の ID の両方があるか、どちらもない。`--plan` の値が PLAN の ID の形でない。`--plan` がないのに `--all-phases` がある。

`--by` と `--confirm` は自由な文を取るので、次の引数が `--` で始まっていても値とする（09_write_commands §2）。`--confirm` だけは2回以上指定できる。

## 2. `plan pass` の手順

番号の順に行う。1〜6と10で当たったら、その診断で状態を `error`、終了コードを3として止まる。手順4以降で止まったときは、`diagnostics` に lint の診断も合わせる。

1. ワークスペースを決め、Core の `doctor` を実行する（01_共通契約 §2、§4.2 の1）。
2. 対象のコミット C を `HEAD` のコミットとする。決められない場合（09_write_commands §3.1 の2。ただし C は40桁か64桁とする）と、リポジトリが浅いクローンの場合
   （`git rev-parse --is-shallow-repository` が `true`。履歴がないと §3 を決められないため）は、`EXT-GIT-UNAVAILABLE`（パスは `null`）とする。
3. 作業ツリーに変更があれば `EXT-TREE-DIRTY`（09_write_commands §3.2 と同じ）とする。
4. Core の `check --full` と lint を行い（基準版は `HEAD`）、対象の PLAN を決める（08_plan_status §1 の2と3。PLAN を使えなければ `EXT-PLAN-UNAVAILABLE`）。
   Core の `check` が通過しないことでは止まらない（§4 で準備ができていないことになる）。
5. 次のどれかに当たれば、`EXT-PASS-REFUSED`（パスは PLAN）を1件返す。
   - PLAN の `status` が `active` でない。
   - 段階の ID が PLAN にない。
   - その段階が今の段階（08_plan_status §4）でない（既に通過を記録したか、前の段階に通過の記録がない）。
6. 履歴を読み、始まりと変更を求める（§3）。Git の失敗（欠けたオブジェクトを含む。取りに行かない）で求められなければ `EXT-GIT-UNAVAILABLE`（パスは `null`）とする。
7. 段階を評価し（§4）、人の確認が要る項目を求める（§5）。評価の途中の Git の失敗は、08_plan_status のとおり条件の結果に現れ、ここでは止まらない。
8. `--by` がなければ、下見の結果を返す（§7）。
9. 確認を照らし合わせる（§6）。書ける条件を満たさなければ、書かずに結果を返す。
10. 書く（§8）。

## 3. 履歴から求めるもの

始まりと HEAD の差だけを見ると、検査をいったん緩めて記録を採り、元へ戻した変更が見えない。そのため、間のコミットを1つずつ見る。

### 3.1 始まり

- **PLAN の版の並び** は、`git rev-list --topo-order --reverse --full-history HEAD -- .spec/plans`（ワークスペースの `.spec/plans`）のコミットの順とし、各コミットで 08_plan_status §6.2 の
  「基準版の PLAN」の読み方で、対象の ID の PLAN を読む。読めないか値を使えない版は飛ばす。
- **始まりの版** X は、並びの中で `status` が `active` の最初の版のコミットとする。C の版は `active` なので、ふつうは必ずある。
  C の版に対象の PLAN がない、値を使えない、今の作業ツリーの PLAN と内容が違う場合（無視の設定に当たる、`skip-worktree` を付けたなどで、作業ツリーの確認に現れない）は、履歴を求められないものとする。
- **後の版** は、X の版と、並びの中の、X の祖先でなく X より後のコミットの版のうち、`status` が `draft` でないものとする（古い枝の下書きを数えないため）。C の版も含める。
- **段階の始まり** S は、次のとおりとする。
  1. 対象の段階の直前の段階（`phases` の並び）の通過の記録の `passed.commit` が、次をすべて満たせば、そのコミット。
     - 40桁か64桁の小文字の16進数で、C の祖先のコミット（C 自身を除く）として解決できる。
     - 後の版のうち、その段階に通過の記録がある版で、`passed.commit` の値がすべて同じである。
     - 後の版のうち、その段階に通過の記録がある最初の版のコミットの祖先（自身を除く）である。
     祖先かは、`git merge-base --is-ancestor` と同じ判定とする（コミットの日時が逆転した履歴でも正しく決めるため）。
  2. そうでなければ（最初の段階、rebase などで ID が変わった、後から書き換えた）、X。範囲が広がるだけで、変更は隠れない。

以下で「S が X から」とは、2で決めたことをいう。1で決めた S がたまたま X と同じコミットの場合（X 自身で前の段階を通過した場合）は含めない。

### 3.2 通過の条件と段階の変更

- **通過の条件の履歴** は、後の版を並びの順に見て、対象の段階の `exit` の値（YAML を文字列として読んだ値）が直前の項目と違うときに `{コミット, exit}` を1項目加えたものとする。
  段階がない版は飛ばす。最後に、C の版の値が直前の項目と違えば、C で1項目加える。並びの後の版が前の版の子孫とは限らない（合流した枝）が、どの枝の値も並びに現れるので、緩めた条件は隠れない。
- **消えた段階** は、S の版（S の木の PLAN。読めなければ X の版）か、後の版のうち S の祖先でないコミットの版にあり、C の版にない段階の ID とする。
  前の通過の前に消えた段階は、前の通過で確かめているので数えない。
- **置き換えた PLAN** は、S が X からの場合か、X が S の祖先（S 自身を含む）でない場合だけ見る（後の段階で ID を変えると、引き継いだ通過の記録により S が X より前になるため。次の段階では S が X より後になり、繰り返さない）。X の第1親の `.spec/plans/` の直下に `status` が `active` の値を使える PLAN としてあり、X の `.spec/plans/` に同じ ID のファイルがない PLAN の
  ID とする（ID を変えて履歴を切る変更を見せるため）。X に親がなければ、ない。

### 3.3 検査の変更

- **間のコミット** は、`git rev-list S..C` のコミットとする。S が X からなら、X 自身も加える。
- **検査の変更** は、次のパスの和集合のうち、保護するパス（08_plan_status §6.1）に当たる（同 §2.4。実の位置を含む）ものとする。パスはワークスペースのルートからの相対パスに直し、外のパスを除く。
  1. 間のコミットごとの `git diff-tree --root -r -c --name-only --no-renames --no-relative --ignore-submodules=none --no-commit-id -z <コミット>`。親が1つならその親との差、合流なら、どの親とも違うファイル（合流の
     ときに手で変えたもの）である。
  2. S の木と C の木の差（`git diff-tree -r --name-only --no-renames --no-relative --ignore-submodules=none -z <S> <C>`）。S が X からなら X の第1親を S の代わりに使い、親がなければ1だけとする。合流で捨てた変更にも気付くためである。
  3. **使った記録のコミット** R ごとの、R の木と C の木の差（2と同じコマンド）。R は、段階の TASK と、対象の段階の `verify: {ids}` の TASK の、新しい verify の記録（08_plan_status §5.1。結果によらない）の
     コミットと、「集まっている」証拠（同 §3.2。`required` かによらない）の `subjectCommit` とする（`revalidated` により「集まっている」と判定された証拠であっても、監視履歴を狭めないため元の `subjectCommit` を R に含める）。証拠は、段階の TASK の妥当な `review.json` のものとし、`exit` に `quality` があるかと、帯によらない。古い枝、下書きの間、捨てた枝で採った記録は、間のコミットに現れない緩い検査で採ったものでありうるためである。
- 保護するパスは、C、S、X の第1親（S が X からで、親がある場合）、R、間のコミットのどれかの版で保護されているものとする（08_plan_status §6.1 の「基準版」を、これらの版に読み替える）。
- さらに、`tests` の値が変わった REQ と TECH の文書の、C でのパスと、比べた版でのパスを、検査の変更に加える（`tests[].path` を、前からある甘い試験へ替える変更は、ファイルの差に現れないため）。C の版と、S の版（S が X からで親があれば、
  X の第1親の版も）、R と間のコミットの各版とを比べ、両方の版に同じ `id` の文書がちょうど1つずつあり、どちらかの `status` が `approved` で、`tests` の値（文字列として読んだ YAML の値。ないものは空の配列）が等しくなければ当たる。比べた版でのパスも加えるのは、ファイル名を同時に変えられても、前の `tests` を見せるためである。
- どの TASK に当たるかと、リスクの帯は見ない（利用者の決定）。08_plan_status §2.3 で除くパス（入れ子のワークスペースなど）も除かない。

### 3.4 TASK の変更

- **TASK の版の並び** は、X と、`git rev-list --topo-order --reverse --full-history X..C -- .spec/tasks .spec/plans` のコミット（PLAN だけを `active` に戻した版も、そのときの TASK を見るため）のうち、その版の対象の PLAN が読めて値を使え、`status` が `draft` でないものの順とし
  （古い枝の下書きを数えないため）、各コミットの Core の TASK の文書を、01_共通契約 §4.3 の読み方で読み、
  `id`（`^TASK-[0-9]{3,}$` に合うものだけ）で対応させる。同じ `id` の文書が2つ以上ある版では、そのすべてを見る。C の版も含める。
- TASK が版で段階に**属していた**とは、その版の `x-plan` と `x-phase` の値が、ある PLAN の ID と段階の ID の形の文字列であることをいう（ほかの拡張のフィールドの誤りと、PLAN の有無は問わない）。
- **入った TASK** は、今の段階の TASK（08_plan_status §2.1）で、どれかの版で、この PLAN のこの段階とは別の段階（別の PLAN を含む）に属していたものとする。
- **外れた TASK** は、どれかの版でこの PLAN のこの段階に属していて、今の段階の TASK にない `id` とする（文書が消えたものを含む）。
- **帯を下げた TASK** は、今の段階の TASK で、どれかの版の `x-risk` が `Q0`〜`Q3` のどれかであり、今の `x-risk` がないかそれより低いものとする。最も高い値を、下げる前の帯とする。
  `x-risk-downgrade` の記録の有無によらない。

## 4. 段階の評価

対象の段階の `exit` の各条件を、08_plan_status §5 で評価する。`manual` の結果は `unknown` とし（まだ確認を記録していない）、`quality` の人の確認（同 §5.2 の (g)）は満たされたものとみなす
（§5 で代わりに確認を求めるため）。同 §4.1 の条件の変更の確認と §6 の検査の変更は使わず、§3 で代える。

次をすべて満たせば**準備ができた**（`ready`）とする。

- Core の `check` が通過している（`EXT-CORE-CHECK-FAILED` がない。通過していないと、§3 と §5 の TASK と保護するパスを求められないため。`exit` に `check` がなくても当てる）。
- 止める条件（`review` 以外）のうち、`manual` のほかのものの結果が、すべて `passed` である。1件もなければ、満たすとする。

`plan status` の `passable` は、人の確認が済んでいない段階では偽のままである。`plan pass` の `ready` は、人の確認を除いて満たしているかを表す。

## 5. 人の確認が要る項目

次の順に並べ、1から番号を付ける。リスクの帯によらない（利用者の決定。提案37 §3.7 の「Q0 と Q1 は知らせるだけ」は、`plan status` と lint に残し、`plan pass` では改める）。
Core の文書を読めない場合は、`manual` と `exit-change` だけを並べる。

| `kind` | 項目 | 並び | 持つ値 |
|---|---|---|---|
| `manual` | 対象の段階の `manual` の条件ごとに1件。同じ文は1件にまとめる | `exit` の並び | `condition`（条件の文） |
| `review` | 段階の TASK のうち、妥当な `review.json`（08_plan_status §3）の `decision` が `not_ready` か `unknown` のものごとに1件。`exit` に `quality` か `review` があるかによらない | TASK の ID、パス | `task`、`decision` |
| `check-change` | 検査の変更（§3.3）が1つでもあれば、まとめて1件 | — | `paths`（すべてのパス。コードポイントの順） |
| `exit-change` | 通過の条件の履歴が2項目以上ある、消えた段階がある、置き換えた PLAN がある、のどれかに当たれば1件 | — | `causes` |
| `task-change` | 入った TASK、外れた TASK、帯を下げた TASK の、どれかに当たる TASK の ID ごとに1件 | TASK の ID | `task`、`causes`、`risk` |

`causes` は `{cause, ids}` の配列とし、当たるものを次の順に並べる。

| `kind` | `cause` | `ids` |
|---|---|---|
| `exit-change` | `history`（履歴が2項目以上） | 空 |
| `exit-change` | `removed-phase` | 消えた段階の ID。数字を整数として比べた昇順 |
| `exit-change` | `plan-replaced` | 置き換えた PLAN の ID。コードポイントの順 |
| `task-change` | `joined`（入った） | 属していた別の段階を `<PLAN-ID>/<段階の ID>` と書いたもの。コードポイントの順、重複なし |
| `task-change` | `left`（外れた） | 空 |
| `task-change` | `risk-lowered`（帯を下げた） | 空。下げる前と今の帯を `risk` の `{from, to}` に入れる（今の帯がなければ `to` は `null`） |

## 6. 確認の照らし合わせ

`--by` がある場合に、次の順に見る。1か2に当たれば `EXT-CONFIRM-INVALID`（error、パスは PLAN）を1件だけ返し、
どの項目も確認していないものとして（`result` はすべて `null`）、3は見ない。

1. `--commit` の値が C と等しくない（一覧を見た後に `HEAD` が変わった）。
2. `--confirm` の番号に、§5 の項目がない。
3. `--confirm` のない番号がある。`EXT-CONFIRM-MISSING`（error、パスは PLAN）を1件返し、足りない項目の `result` を `null` にして示す。`message` に、足りない番号をすべて書く。
   `ready` が偽でも返す。

`ready` が真で、1〜3のどれにも当たらなければ書く。項目が0件でも `--commit` は要る（下見で条件と履歴を見てから記録するようにするため）。

一覧はコミット C の内容で決まるので、番号と項目の対応は、`--commit` が等しい間は変わらない。

## 7. 結果

形は [`schemas/plan-pass-result.schema.json`](../schemas/plan-pass-result.schema.json) による。

| フィールド | 内容 |
|---|---|
| `operation` | `plan-pass` |
| `status` | `passed`（記録した）、`ready`（下見で、`ready` が真）、`failed`（書いていない。`ready` が偽か、§6 の1〜3に当たった）、`error`（§2 で止まった） |
| `written[]` | 記録したときだけ、PLAN の `{path, change}`。`change` は `modified` |
| `commit` | C。`error` なら `null` |
| `plan` | `{id, path, status}`。`error` なら `null` |
| `phase` | 対象の段階の `{id, title, tasks, conditions}`。`tasks` と `conditions` は 08_plan_status §8.1.1 の形で、結果は §4 による。ただし `status` が `passed`（記録した）なら、`manual` の条件は、書いた通過の記録で評価し直した結果（08_plan_status §5 の表。受け付けた確認と同じ文の条件は `passed` で、`reasons` は空）とする（下の注記）。`error` なら `null` |
| `ready` | §4。`error` なら `false` |
| `since` | `{commit, reason}`。段階の始まり S。`reason` は `previous-phase`（§3.1 の1）か `activated`（§3.1 の2）。`error` なら `null` |
| `exitHistory[]` | §3.2 の履歴の `{commit, exit}`。`exit` は文字列として読んだ YAML の値。`error` なら空の配列 |
| `reviewConditions[]` | 段階の TASK の妥当な `review.json` のうち、`decision` が `ready_with_conditions` のものの `conditions[]` を、`{task, action, owner, dueOrDecisionPoint}` として、TASK の ID、パス、`conditions[]` の順に並べたもの。確認は求めない。`error` なら空の配列 |
| `confirmations[]` | §5 の項目。`number`、`kind`、`condition`、`task`、`decision`、`paths`、`causes`、`risk`、`result` をすべて持ち、その `kind` が持たない値は `null`（`paths` と `causes` は空の配列）とする。`result` は `--confirm` の文（前後の空白を除いたもの）で、受け付けていなければ `null`。`error` なら空の配列 |
| `changeCommands[]` | `check-change` の項目があるとき、その変更の中身を見るコマンドの argv の配列（下）。なければ空の配列。`error` なら空の配列 |
| `diagnostics[]` | lint の診断と、`EXT-CONFIRM-INVALID`、`EXT-CONFIRM-MISSING`、§2 で止まった診断。01_共通契約 §6.1 の並び |

- 終了コードは、`passed` と `ready` が0、`failed` が1、`error` が3とする。
- `passed` のときの `manual` の評価し直しは、記録の後に `plan status` を実行したときの `manual` の結果と同じにするためである（提案40 §3.4 の発見3）。記録するには、すべての確認の項目に結果が要る（§6 の3）ので、`passed` では、段階の `manual` の条件はすべて `passed` になる。ほかの条件は、記録の前の評価（§4）のままとする。
- text の形では、条件の結果、`reviewConditions`、確認が要る項目を番号付きで（`causes` と `paths` をすべて含めて）示し、履歴が2項目以上あればすべてのコミットと `exit` を示す。検査の変更の中身を見るコマンドは `changeCommands[]` をシェルの引用符で
  囲んで示す。段階の題、条件の文、レビューの条件、パスの中の制御文字は、`notes` と同じく置き換えて示す（`changeCommands[]` のパスは、実行できるように置き換えず、シェルの引用符で囲む。
  制御文字は `$'…'` の形で書く）。`ready` なら、記録するためのコマンドの形（`--commit <C>` と、番号ごとの `--confirm <番号>=<文>`）を示す。確認が要る項目が0件なら、条件の結果を見て、次へ進めると
  人が判断してから実行する、と書く。
- text の形の `failed` では、条件の未達、確認の不足（`EXT-CONFIRM-MISSING`）、確認の無効（`EXT-CONFIRM-INVALID`）のうち当たるものをすべて示す。確認が無効なら下見からやり直すように案内する。Core の `check` が失敗していれば、TASK と検査の変更を調べていないことを示す。
- `changeCommands[]` の各要素は、ワークスペースのルートで起動する argv（文字列の配列）とし、次の順に並べる。`<パス>…` は、`check-change` の `paths` のすべてを同じ順に並べたものである。
  1. `git -c log.showRoot=true -c log.follow=false -c core.quotePath=false --literal-pathspecs log -p --diff-merges=separate --full-history <共通> <S>..<C> -- <パス>…`。S が X からなら、`<S>..<C>` の代わりに `<C> --not <X>^@` の3つの引数とする。
  2. §3.3 の2で比べたコミット（S か X の第1親。ない場合と C と等しい場合は省く）と、使った記録のコミット R（コードポイントの順。C と等しいもの、前に挙げたものは省く）ごとの
     `git -c core.quotePath=false --literal-pathspecs diff <共通> <比べたコミット> <C> -- <パス>…`。

  `<共通>` は、`--ignore-submodules=none --text --no-ext-diff --no-textconv --no-renames` の5つの引数とする（サブモジュールの `ignore`、`.gitattributes` の `-diff`、外部の差分の道具、名前の変更の検出で、中身が隠れないようにするため）。
  `--diff-merges=separate` は、合流で捨てた変更を、合流のコミットとそれぞれの親との差で見せる。`-m` は、利用者の設定 `log.diffMerges` で弱まるので使わない（Git 2.43.0 で実測）。
- UTF-8 で表せないバイトを含むパスは、JSON では `paths` と同じく、孤立したサロゲートの `\udcXX` で表す。

## 8. 書き込み

PLAN のファイルの、対象の段階のマッピングに `passed` を足す。ほかのバイトを変えない。

- 足す位置は、対象の段階のマッピングの最後の値の、最後の空行でない行（02_note §1 の空行。コメントだけの行は値に入らない）の次の行とする。後に続くコメントと空行は、足したものの後に残る。
- 足す形は次のとおりで、行の先頭に、対象の段階のキー（`exit` など）と同じ桁数の半角の空白を置く。改行は、足す位置の前の行の改行（LF か CRLF）と同じにする。

```text
passed:
  commit: "<C>"
  at: "<日>"
  by: "<名前>"
  manual:
    - condition: "<文>"
      result: "<文>"
  notes:
    - "<文>"
```

- `at` は、`--at` があればその値、なければ実行した時点の、機械の時間帯の日とする。`by` は、前後の空白を除いた値とする。
- 文字列は二重引用符で囲み、`\` を `\\`、`"` を `\"` に置き換える。制御文字（`Cc`）、U+2028、U+2029、U+FEFF、U+FFFE、U+FFFF は、`\xNN`（U+00FF まで）か `\uNNNN`（大文字の16進数）で書く（PLAN に元からある `manual` の文が持つことがある）。
- `manual` は、`kind` が `manual` の項目を番号の順に書く。`condition` は PLAN に書いてある文と等しい。なければキーを書かない。
- `notes` は、ほかの項目を番号の順に、次の文で書く。なければキーを書かない。パスは先頭の3件までを `、` でつなぎ、4件以上なら `、ほか <残りの数> 件` を続ける。パスの中の制御文字、U+2028、U+2029、UTF-8 で表せないバイトは
  U+FFFD に置き換える。原因が2つ以上なら `、` でつなぐ。`ids` も `、` でつなぐ。

| `kind` | 文 |
|---|---|
| `review` | `レビューの判定 <decision>（<TASK-ID>）: <結果>` |
| `check-change` | `検査の変更（<パス>）: <結果>` |
| `exit-change` | `通過の条件の変更（<原因>）: <結果>`。原因は、`history` が `条件の履歴 <項目の数> 件`、`removed-phase` が `消えた段階 <ids>`、`plan-replaced` が `置き換えた PLAN <ids>` |
| `task-change` | `TASK の変更（<TASK-ID>: <原因>）: <結果>`。原因は、`joined` が `<ids> から入った`、`left` が `段階から外れた`、`risk-lowered` が `帯を <from> から <to> へ下げた`（`to` がなければ `帯 <from> を消した`） |

書く前に次を順に確かめ、当たれば `EXT-WRITE-REFUSED`（パスは PLAN。途中の要素なら、その要素）とし、書かない。

1. PLAN までの途中の要素かファイルが、シンボリックリンクであるか、通常のディレクトリとファイルでないか、書く権限がない（09_write_commands §1.2 の1、3、4と同じ。置き換えるので、置き場の
   ディレクトリに書く権限も要る。それがないときのパスは PLAN とする）。
2. 対象の段階か `phases` が流れの形（`{…}`、`[…]`）で書かれている、または足す位置の前の行の改行が LF でも CRLF でもないなどで、上の位置に足せない。`message` に、手で足す内容を書く。
3. 足した後の全体を 07_plan の規則で読み直し、値を使える PLAN でないか、`PLAN-SCHEMA` か `PLAN-PASS-BY` に当たるか、フロントマターの値が「足す前の値に `passed` を足したもの」と等しくないか、
   1 MiB かフロントマターの 32 KiB の上限を超える。`message` に、手で足す内容を書く。H1 の不一致など、足す前からある違反にも当たる（下見の `diagnostics` に lint の診断として現れる）。
4. `HEAD` が C でないか、作業ツリーがきれいでないか、それらを Git から読めないか、PLAN の内容が読んだときと違う。一時ファイルを作る前に確かめ、PLAN の内容だけは置き換える直前にもう一度確かめる。

書き込みは、同じディレクトリに作った一時ファイルへ全体を書き、ファイルの権限を揃えてから、PLAN と置き換える。途中で失敗したら、一時ファイルを消し、PLAN は変えない。信号の扱いは
09_write_commands §1.1 と同じとする。ステージもコミットもしない。

- 最後の段階を記録しても、PLAN の `status` は変えない。`done` にするのは人が行う。
- 通過の記録はコミットの ID を持つので、記録を含む PR はマージコミットで統合する（09_write_commands §3.6）。ID が変わっても、次の段階の始まりは §3.1 の2で広く取るので、通過の記録は妨げない。

## 9. `record verify --plan`

対象の PLAN の今の段階で、新しい通過の記録が足りない TASK を選び、09_write_commands §3 のとおりに記録する。提案37 §3.10 の `plan status --run-verify` に代える
（`plan status` は読むだけのままにし、書くコマンドを分けるため。記録の後に `plan status` を実行すれば、同じ結果を得られる）。

09_write_commands §3.1 の手順3を、次のとおりとする。

1. PLAN を 07_plan の規則で読む。ID の PLAN ファイルがちょうど1つで値を使えるものでなければ、`EXT-PLAN-UNAVAILABLE`（パスと件数は 08_plan_status §1 の3。lint は行わないので、その診断は含めない）とする。
2. 今の段階がなければ、対象は0件とする。PLAN の `status` は問わない。
3. 今の段階の `exit` から、次の TASK を集める。Core の文書は 01_共通契約 §4.3 の読み方で読み、Core の `check` は待たない。
   - `verify: {scope: phase}` があれば、段階の TASK（08_plan_status §2.1）。
   - `verify: {ids: […]}` があれば、その ID の TASK。ちょうど1つでなければ `EXT-TARGET-UNAVAILABLE`（09_write_commands §1.3）とする。
   - `quality: {scope: phase}` があれば、段階の TASK のうち、`x-risk` が `Q1`、`Q2`、`Q3` のもの。
   同じ `id` の文書が2つ以上ある TASK は、`EXT-TARGET-UNAVAILABLE`（09_write_commands §1.3）とする。
4. そのうち、`status` が `cancelled` のものと、08_plan_status §5.1 の TASK の verify の結果が `passed` のものを除く。

取りやめた TASK が検証の条件に残っていれば、記録の採り直しでは解消できない（08_plan_status §5.1）。対象が0件なら、何も実行せずに `passed`、終了コード0とし、`written` と `records` を空の配列、`commit` を C とする。作業ツリーの確認（09_write_commands §3.2）は、対象を決めた後に行うので、
0件なら行わない。

`--all-phases` があれば、手順2と3の「今の段階」を、最初の段階から今の段階まで（今の段階がなければ、すべての段階）のそれぞれに読み替え、集めた TASK を重複なしで合わせる。後の段階の変更で
古くなった、通過済みの段階の記録を、まとめて採り直すためである。手順4の除き方は同じとする。

- 今の段階より後の段階は、通過の記録があっても（`PLAN-PASS-ORDER` の違反）対象にしない。
- どれかの段階の `verify: {ids}` の TASK がちょうど1つでなければ、全体を `EXT-TARGET-UNAVAILABLE` で止める。対象のすべての段階を見て、当たる診断を合わせて返す。
- `quality` の証拠（レビューの記録）が古いことによる `PLAN-REGRESSION` は、`verify` の記録では解消しない。
