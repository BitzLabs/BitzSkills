# 段階の通過の記録

本書は、PLAN の段階の通過を記録するコマンド `bitz-sdd plan pass` と、段階の TASK をまとめて確かめる `bitz-sdd record verify --plan` を定める（第5段の後半）。
設計の経緯は提案37 §3.8、§3.10 にある。条件の評価は [08_plan_status.md](08_plan_status.md)、書き込みの共通の決まりは [09_write_commands.md](09_write_commands.md) §1、
用語は [02_note.md](02_note.md) §1 による。

利用者の決定（2026-12-13）:

- 人の確認は、オプションで渡す。確認が要る項目の一覧を番号付きで出し、人が番号ごとに結果の文を付けて実行する。
- 人に示す変更は、段階の始まりから自動で求める。検査の変更は段階の始まりから、通過の条件の変更は PLAN が `active` になってから今までの全部とする。

段階の通過は「次へ進む」という人の判断である。エージェントは、人が示した判断なしに `--by` を付けて実行しない（規約。コマンドは検査できない）。

## 1. コマンド

```text
bitz-sdd plan pass <PLAN-ID> <段階の ID> [--workspace <パス>] [--format json|text]
bitz-sdd plan pass <PLAN-ID> <段階の ID> --by <名前> [--commit <コミットの ID>] [--confirm <番号>=<文>]... [--at <日>] [--workspace <パス>] [--format json|text]
bitz-sdd record verify --plan <PLAN-ID> [--workspace <パス>] [--timeout <秒>] [--format json|text]
```

1つ目は**下見**で、評価と、人の確認が要る項目の一覧を出すだけで、書かない。2つ目が記録する。

次は引数の誤り（終了コード4）とする。

- PLAN の ID（`^PLAN-[0-9]{3,}$`）と段階の ID（`^P[1-9][0-9]*$`）が、この順にちょうど1つずつない。
- `--by` がないのに、`--commit`、`--confirm`、`--at` のどれかがある。`--confirm` があるのに `--commit` がない。
- `--commit` の値が、40桁か64桁の小文字の16進数でない（省略した ID や `HEAD` は使えない）。
- `--confirm` の値が `^[1-9][0-9]{0,5}=` で始まらないか、同じ番号が2つ以上ある。`--at` の値が、07_plan §3.2 の実在する日の `YYYY-MM-DD` でない。
- `--by` の値か `--confirm` の文が、前後の空白（Python の `str.strip`）を除くと空になるか、除いた後に制御文字（Unicode の `Cc`。LF とタブを含む）、U+2028、U+2029、
  UTF-8 で表せない文字がある。どちらも1行の文とする。
- `plan pass` に `--base` がある（比べる相手は §3 で自動で決める）。
- `record verify` に、`--plan` と TASK の ID の両方があるか、どちらもない。`--plan` の値が PLAN の ID の形でない。

`--by` と `--confirm` は自由な文を取るので、次の引数が `--` で始まっていても値とする（09_write_commands §2）。`--confirm` だけは2回以上指定できる。

## 2. `plan pass` の手順

番号の順に行う。1〜6で当たったら、その手順の診断で状態を `error`、終了コードを3として止まる。

1. ワークスペースを決め、Core の `doctor` を実行する（01_共通契約 §2、§4.2 の1）。
2. 対象のコミット C を `HEAD` のコミットとする。決められない場合（09_write_commands §3.1 の2。ただし C は40桁か64桁とする）と、リポジトリが浅いクローンの場合
   （`git rev-parse --is-shallow-repository` が `true`。履歴がないと §3 を決められないため）は、`EXT-GIT-UNAVAILABLE`（パスは `null`）とする。
3. 作業ツリーに変更があれば `EXT-TREE-DIRTY`（09_write_commands §3.2 と同じ）とする。
4. Core の `check --full` と lint を行い、対象の PLAN を決める（08_plan_status §1 の2と3。`--base` は指定しない。PLAN を使えなければ `EXT-PLAN-UNAVAILABLE` とし、`diagnostics` は
   08_plan_status §8.1 と同じく lint の診断を合わせる）。Core の `check` が通過しないことでは止まらない（条件の結果が `unknown` か `failed` になる）。
5. 次のどれかに当たれば、`EXT-PASS-REFUSED`（パスは PLAN）を1件返す。`diagnostics` には、lint の診断も合わせる。
   - PLAN の `status` が `active` でない。
   - 段階の ID が PLAN にない。
   - その段階が今の段階（08_plan_status §4）でない（既に通過を記録したか、前の段階に通過の記録がない）。
6. 段階の始まりと、通過の条件の履歴を求める（§3）。求められなければ `EXT-GIT-UNAVAILABLE`（パスは `null`）とし、lint の診断も合わせる。
7. 段階を評価し（§4）、人の確認が要る項目を求める（§5）。
8. `--by` がなければ、下見の結果を返す（§7）。
9. 確認を照らし合わせる（§6）。書ける条件を満たさなければ、書かずに結果を返す。
10. `HEAD` と作業ツリーが変わっていないことを確かめてから書く（§8）。

## 3. 段階の始まりと通過の条件の履歴

**PLAN の版の並び** は、`git rev-list --topo-order --reverse --full-history HEAD -- <ワークスペースの .spec/plans>` のコミットの順とし、各コミットで 08_plan_status §6.2 の
「基準版の PLAN」の読み方で、対象の ID の PLAN を読む。読めないか値を使えない版は飛ばす。Git の失敗（欠けたオブジェクトを含む。取りに行かない）は、求められないものとする。

- **始まりの版** は、並びの中で、`status` が `active` の最初の版とする。なければ求められないものとする（C の版は `active` なので、ふつうは起きない）。
- **段階の始まり** は、次のとおりとする。
  1. 前の段階（`phases` の並びで直前の段階）があり、その通過の記録の `passed.commit` が、C の祖先のコミット（C 自身を含む）として解決できれば、そのコミット。
  2. そうでなければ（最初の段階、rebase などで前の段階のコミットの ID が変わった場合）、始まりの版のコミット。範囲が広がるだけで、変更は隠れない。
- **通過の条件の履歴** は、始まりの版から後の版を順に見て、対象の段階の `exit` の値（YAML を文字列として読んだ値）が直前の項目と違うときに、`{コミット, exit}` を1項目加えたものとする。
  段階がない版は飛ばす。段階が初めて現れた版は、最初の項目になる。最後に、C の版の値が直前の項目と違えば加える。
- **消えた段階** は、始まりの版から後の版のどれかにあり、C の版にない段階の ID とする。

`git rev-list` の並びの後の版が前の版の子孫とは限らない（合流した枝）が、どの枝の値も並びに現れるので、緩めた条件は隠れない。

## 4. 段階の評価

08_plan_status §2、§4〜§6 の評価を、次の2点だけ変えて行う。

1. 検査の変更と exit の変更（08_plan_status §6.2）と、§4.1 の「Q0 と Q1 だけの段階」の判定に使う**基準版を、段階の始まりのコミットとする**。基準版の内容を読めなければ、§2 の6と同じく
   `EXT-GIT-UNAVAILABLE` とする。lint（`lint: clean` の条件を含む）の基準版は、変えずに `HEAD` とする。
2. 通過の条件の履歴が2項目以上あるか、消えた段階があれば、対象の段階に exit の変更があるとする。

**人の確認のほかの条件** は、次の3つを満たされたものとみなして評価した、止める条件（`review` 以外）の結果とする。すべて `passed` なら**準備ができた**（`ready`）とする。

- `manual` の条件
- `quality` の人の確認（08_plan_status §5.2 の (g)）
- 条件の変更の確認（08_plan_status §4.1）

## 5. 人の確認が要る項目

次の順に並べ、1から番号を付ける。Core の文書を読めない場合（`EXT-CORE-CHECK-FAILED`）は、`manual` だけを並べる（このとき `ready` は偽になるか、Core の文書を使う条件がない）。
ただし、条件の変更の確認に当たる場合は、Core の文書を読めなくても `exit-change` を並べる（08_plan_status §4.1 が、TASK の帯を確かめられないときに止めるため）。

| `kind` | 項目 | 並び |
|---|---|---|
| `manual` | 対象の段階の `manual` の条件ごとに1件。同じ文は1件にまとめる | `exit` の並び |
| `review` | 段階の `exit` に `quality` があるとき、段階の TASK で 08_plan_status §5.3 の1（`decision` が `not_ready` か `unknown`）に当たるものごとに1件 | TASK の ID、パス |
| `check-change` | 段階の `exit` に `quality` があるとき、段階の TASK で 08_plan_status §5.3 の2に当たるもの（Q2 と Q3）ごとに1件。当たったパスをすべて持つ | TASK の ID、パス |
| `exit-change` | 08_plan_status §4.1 の条件の変更の確認に当たれば1件。Q0 と Q1 だけの段階では、履歴を結果に示すだけで、確認を求めない | — |

検査の変更を判定できない場合（08_plan_status §5.3 の3）は、基準版を読めているのに起きるのは Git の失敗だけなので、`EXT-GIT-UNAVAILABLE` とする。

## 6. 確認の照らし合わせ

`--by` がある場合に、次の順に見る。1と2は `EXT-CONFIRM-INVALID`（error、パスは PLAN）を1件返し、どの項目も確認していないものとする。

1. `--commit` があり、その値が C と等しくない（一覧を見た後に `HEAD` が変わった）。
2. `--confirm` の番号に、§5 の項目がない。
3. §5 の項目が1件以上あり、`--commit` がないか、`--confirm` のない番号がある。診断は出さず、足りない項目の `result` を `null` にして示す。

`ready` が真で、1〜3のどれにも当たらなければ書く。§5 の項目が0件なら、`--commit` がなくても書ける。

一覧はコミット C の内容で決まるので、番号と項目の対応は、`--commit` が等しい間は変わらない。

## 7. 結果

形は [`schemas/plan-pass-result.schema.json`](../schemas/plan-pass-result.schema.json) による。

| フィールド | 内容 |
|---|---|
| `operation` | `plan-pass` |
| `status` | `passed`（記録した）、`ready`（書いていない。下見で `ready` が真）、`failed`（書いていない。`ready` が偽か、§6 に当たった）、`error`（§2 の1〜6、10で止まった） |
| `written[]` | 記録したときだけ、PLAN の `{path, change}`。`change` は `modified` |
| `commit` | C。`error` なら `null` |
| `plan` | `{id, path, status}`。`error` なら `null` |
| `phase` | §4 の1と2で評価した対象の段階（08_plan_status §8.1.1 の形。書く前の状態なので `passed` は `false`）。`error` なら `null` |
| `ready` | §4。`error` なら `false` |
| `since` | `{commit, reason}`。段階の始まり。`reason` は `previous-phase`（§3 の1）か `activated`（§3 の2）。`error` なら `null` |
| `exitHistory[]` | §3 の履歴の `{commit, exit}`。`exit` は文字列として読んだ YAML の値。`error` なら空の配列 |
| `removedPhases[]` | §3 の消えた段階の ID。番号の昇順（ID の数字を整数として比べる）。`error` なら空の配列 |
| `confirmations[]` | §5 の項目の `{number, kind, condition, task, decision, paths, result}`。`error` なら空の配列 |
| `diagnostics[]` | 下のとおり。01_共通契約 §6.1 の並び |

- `confirmations[]` の `condition` は `manual` の文、`task` は TASK の ID、`decision` はレビューの判定、`paths` は検査の変更のパス（コードポイントの順）で、その `kind` にないものは `null`
  （`paths` は空の配列）とする。`result` は `--confirm` の文で、受け付けていなければ `null` とする。
- `diagnostics[]` は、§2 の手順4まで進んだ場合は lint の診断を含める（08_plan_status §8.1 と同じ）。`EXT-CONFIRM-INVALID` はそれに加える。
- 終了コードは、`passed` と `ready` が0、`failed` が1、`error` が3とする。01_共通契約 §6.2 に `ready` を加える。
- text の形では、`ready` のときに、確認が要る項目を番号付きで示し、記録するためのコマンドの形（`--commit <C>` と、番号ごとの `--confirm <番号>=<文>`）を示す。通過の条件の履歴が2項目以上
  あれば、そのすべてのコミットと `exit` を示す。

## 8. 書き込み

PLAN のファイルの、対象の段階のマッピングに `passed` を足す。ほかのバイトを変えない。

- 足す位置は、対象の段階のマッピングの最後の値が終わる行の、次の行とする（後に続くコメントと空行は、足したものの後に残す）。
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

- `at` は、`--at` があればその値、なければ実行した時点の、機械の時間帯の日とする。文字列は 09_write_commands §5.3 と同じく二重引用符で囲む。
- `manual` は、`kind` が `manual` の項目を番号の順に書く。`condition` は PLAN に書いてある文と等しい。なければキーを書かない。
- `notes` は、ほかの項目を番号の順に、次の文で書く。なければキーを書かない。パスは先頭の3件までを `、` でつなぎ、4件以上なら `、ほか <残りの数> 件` を続ける。
  パスの中の制御文字、U+2028、U+2029 は U+FFFD に置き換える。コミットの ID は先頭の12桁とする。

| `kind` | 文 |
|---|---|
| `review` | `レビューの判定 <decision>（<TASK-ID>）: <結果>` |
| `check-change` | `検査の変更（<TASK-ID>: <パス>）: <結果>` |
| `exit-change` | `通過の条件の変更（<since のコミット> から <C>）: <結果>` |

書く前に次を確かめ、当たれば `EXT-WRITE-REFUSED`（パスは PLAN。途中の要素なら、その要素）で、状態を `error` として書かない。

1. PLAN までの途中の要素かファイルが、シンボリックリンクであるか、通常のディレクトリとファイルでないか、書く権限がない（09_write_commands §1.2 の1、3、4と同じ）。
2. 対象の段階か `phases` が流れの形（`{…}`、`[…]`）で書かれている、または同じ行に複数の値があるなどで、上の位置に足せない。`message` に、手で足す内容を書く。
3. 足した後の全体を 07_plan の規則で読み直し、値を使える PLAN でないか、`PLAN-SCHEMA` か `PLAN-PASS-BY` に当たるか、フロントマターの値が「足す前の値に `passed` を足したもの」と等しくないか、
   1 MiB かフロントマターの 32 KiB の上限を超える。
4. 書く直前に、`HEAD` が C でないか、作業ツリーがきれいでないか、PLAN の内容が読んだときと違う。

書き込みは、同じディレクトリに作った一時ファイルへ全体を書き、ファイルの権限を揃えてから、PLAN と置き換える。途中で失敗したら、一時ファイルを消し、PLAN は変えない。信号の扱いは
09_write_commands §1.1 と同じとする。ステージもコミットもしない。

- 最後の段階を記録しても、PLAN の `status` は変えない。`done` にするのは人が行う。
- 通過の記録はコミットの ID を持つので、記録を含む PR はマージコミットで統合する（09_write_commands §3.6）。ID が変わっても、次の段階の始まりは §3 の2で広く取るので、通過の記録は妨げない。

## 9. `record verify --plan`

対象の PLAN の今の段階で、新しい通過の記録が足りない TASK を選び、09_write_commands §3 のとおりに記録する。提案37 §3.10 の `plan status --run-verify` に代える
（`plan status` は読むだけのままにし、書くコマンドを分けるため。記録の後に `plan status` を実行すれば、同じ結果を得られる）。

09_write_commands §3.1 の手順3を、次のとおりとする。

1. PLAN を 07_plan の規則で読む。ID の PLAN ファイルがちょうど1つで値を使えるものでなければ、`EXT-PLAN-UNAVAILABLE`（パスと件数は 08_plan_status §1 の3。lint は行わないので、その診断は含めない）とする。
2. 今の段階がなければ、対象は0件とする。
3. 今の段階の `exit` から、次の TASK を集める。Core の文書は 01_共通契約 §4.3 の読み方で読み、Core の `check` は待たない。
   - `verify: {scope: phase}` があれば、段階の TASK（08_plan_status §2.1）。
   - `verify: {ids: […]}` があれば、その ID の TASK。ちょうど1つでなければ `EXT-TARGET-UNAVAILABLE`（09_write_commands §1.3）とする。
   - `quality: {scope: phase}` があれば、段階の TASK のうち、`x-risk` が `Q1`、`Q2`、`Q3` のもの。
4. そのうち、`status` が `cancelled` のものと、08_plan_status §5.1 の TASK の verify の結果が `passed` のものを除く。

対象が0件なら、何も実行せずに `passed`、終了コード0とし、`written` と `records` を空の配列、`commit` を C とする。作業ツリーの確認（09_write_commands §3.2）は、対象を決めた後に行うので、
0件なら行わない。
