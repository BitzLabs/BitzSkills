# 文書のつながり

本書は、文書のつながりを調べるコマンド `bitz-sdd links` と `bitz-sdd graph` と、切れたリンクの正しいパスの提示（`LINK-BROKEN` の `suggestions`）を定める（0.11.0）。Core の文書は Core 1.1 の文書索引から読む。
要件は BitzSkills の `REQ-004`、設計の経緯は提案36 §10 にある。用語と本文の字句は [02_note.md](02_note.md) §1、§6.1、§9.1 による。

## 1. コマンド

```text
bitz-sdd links <ID> [--workspace <パス>] [--format json|text]
bitz-sdd graph <ID> [--depth <深さ>] [--workspace <パス>] [--format json|text]
```

次は引数の誤り（終了コード4）とする。

- ID がちょうど1つない。ID が `^(REQ|TECH|ADR|TASK|NOTE|MS|PLAN)-[0-9]{3,}$` に合わない（規範文の ID `REQ-001:AC-01` も使えない）。
- `--depth` の値が `^[1-9]$` に合わない。既定は1とする。

利用者の決定（2026-12-19）: Core の文書の一覧と関係は、Core 1.1 の文書索引（`bitz index`。ADR-104）から読む。拡張は Core の文書のフロントマターを自分で解釈しない。
本文のリンクと言及は、索引が本文を返さないので、拡張が文書のファイルを読んで求める（ADR-104 の `Decision` 4）。

手順は次のとおりとする。

1. ワークスペースを決め、Core の `doctor` を実行する（01_共通契約 §2、§4.2 の1）。ワークスペースの誤りと `doctor` の失敗は、その診断1件で状態 `error`、終了コード3とする。
   Core の `check` と、拡張の lint は行わない。
2. `<Core> index --format json` を、ワークスペースのルートを作業ディレクトリとして起動する（§2.1）。
3. ID の文書（§2.2）を決める。ちょうど1つでなければ `EXT-DOCUMENT-UNAVAILABLE`（error）を返し、状態 `error`、終了コード3とする。パスは、ないときは `null`、2つ以上あればそれぞれの文書に1件ずつとする。
   手順2の診断があれば、それも合わせて返す。
4. つながりを求めて返す（§3〜§5）。手順2の `EXT-CORE-INDEX-FAILED` があれば、Core の文書を含まない、欠けた結果なので、状態を `failed`、終了コードを1とする。なければ `passed`、0とする。

どちらもファイルを書かない。

## 2. 文書

### 2.1 索引の読み方

手順2の結果を、次の順に確かめる。`index` の終了コードは見ず、標準出力の JSON の内容だけで決める（01_共通契約 §4.2 の `doctor` と同じ）。

1. 起動できない、標準出力を UTF-8 の JSON のオブジェクトとして読めない、`operation` が `index` でない、`schemaVersion` が `1.1` でない（この2つの値はスキーマの `$defs/rules` の `coreIndex` による）、のどれかに当たれば、`EXT-CORE-INDEX-UNAVAILABLE`（error）を1件返し、
   状態 `error`、終了コード3とする。Core 1.0 は `index` を持たないので、ここに当たる。`message` に、Core 1.1 以上が要ることを書く。
   Core 1.1 の開発版は、`doctor` の API の版を 1.0 と返し、`index` の有無を `doctor` から知る方法がないので、`index` を実際に起動して確かめる。
2. `status` が `passed` か `passed_with_warnings` でないか、`documents` が配列でないか、`scope` が `workspace` でないか、`workspaces` がちょうど1件でないか、`documentCount` が `documents` の件数と等しくなければ、
   `EXT-CORE-INDEX-FAILED`（error）を1件返す。このとき Core の文書はないものとして先へ進む。`message` に、Core の `status` と、`bitz index` で理由を見られることを書く。
3. 通った場合、`documents` の各要素を Core の文書とする。拡張が使うのは、`id`、`path`、`title`、`status`、`extensions`、`relations` の `type`、`workspaceId`、`target` だけとする。
   `workspaces[0]` が `id` を文字列で持つオブジェクトでないか、要素のどれかが次の形に合わなければ、`EXT-CORE-INDEX-UNAVAILABLE` とする（1と同じく、状態 `error`、終了コード3）。`id` が `^(REQ|TECH|ADR|TASK)-[0-9]{3,}$` に合う文字列、`path`、`title`、`status` が文字列（`title` が空の文字列なら、題は `null` とする）、
   `extensions` がオブジェクト、`relations` が配列で、その各要素の `type`、`workspaceId`、`target` が文字列。
4. 関係は、`workspaceId` が `workspaces[0].id` と等しい要素だけを使う（別のワークスペースへの参照を、同じ ID のローカルの文書へ結ばないため。07_index §5）。
   `path` は、ワークスペースのルートからの相対パスとして扱う。

拡張は、Core の索引の結果を保存しない。Core の `contextDigest` にも影響しない。

### 2.2 文書

つながりに使う**文書**は次のとおりとする。

| `kind` | 文書 | ID | 使うもの |
|---|---|---|---|
| `requirement`、`technical`、`decision`、`task` | 索引の Core の文書。`kind` は ID の接頭辞で決める | 索引の `id` | 関係と題（索引から）、本文（ファイルから） |
| `note`、`milestone`、`plan` | note、MS、PLAN のファイル（02_note §2、07_plan §1） | ファイル名の ID | 値を使えるものは関係と題、読めたものは本文 |
| `journal` | JOURNAL のファイル（04_journal §2） | 対象の TASK の ID | 読めたものは本文 |

- コマンドの ID は、`journal` でない文書を指す。`TASK-001` は TASK の文書で、その JOURNAL ではない。
- 値を使えない、または読めない note、MS、PLAN も、ファイルがあれば ID の文書として数える。関係か本文がないものとして扱う。
- 文書の**本文**は、JOURNAL ではファイルの全体、ほかではフロントマターの後の部分とする。本文の字句は、コードブロックの外の行だけを見る（02_note §6.1）。行番号はファイルの先頭から数える。
- Core の文書の本文は、索引の `path` のファイルを、01_共通契約 §4.3 の読み方（先頭の BOM を1つ除き、§5 の規則）で読む。読めないか、フロントマターの `id` と `status` が索引と違う
  （索引を読んだ後に変わった）場合は、その文書の本文はないものとし、`EXT-INPUT-CHANGED`（warning、パスはその文書）を返す。`id` と `status` しか比べないので、索引の後に関係や題だけが変わっても検出しない。
- ある ID の `journal` でない文書がちょうど1つでないとき、その ID の `path` と `title` は `null` とする（TASK の JOURNAL は数えない）。

## 3. つながり

### 3.1 型のある関係

次の値の1つを、1本の関係とする。関係は、宣言する文書から出て、値の示す ID の文書へ入る。値が `REQ-001:AC-01` のような規範文の ID なら、`:` の前を ID とする。

| 宣言する文書 | `relation` | 値 |
|---|---|---|
| Core の文書 | 索引の `relations[].type` の値 | 索引の `relations[].target`。`type` は Core の語彙（`requires`、`refines`、`addresses`、`supersedes`、`related`）のどれかで、ほかの値の要素は使わない |
| ADR | `x-derived-from` | 索引の `extensions` の `x-derived-from` の要素（02_note §10.1 の形に合うとき） |
| TASK | `x-plan` | 索引の `extensions` の `x-plan` の値（07_plan §5 のスキーマの `x-plan` の形に合う文字列のとき。`x-phase` の有無とほかの拡張のフィールドは問わない） |
| 値を使える note | `analyzes`、`follows`、`related` | `relations` の同じ名前の配列の要素 |
| 値を使える MS | `after`、`related` | 同上 |
| 値を使える PLAN | `serves`、`related` | 同上 |
| 値を使える PLAN | `exit` | 通過の条件の参照先（07_plan §3.1 の「参照」）。`tasks` と `verify` の `ids` の各値、`spec` の `id`、`phase` の `plan` |
| JOURNAL | `journal` | ファイル名の TASK の ID |

同じ文書の同じ `relation` の同じ値は、1本にまとめる（PLAN の複数の段階が同じ TASK を参照する場合など）。自分自身への関係も1本と数える。

### 3.2 本文のリンク

本文の、02_note §9.1 の正規表現の一致のうち、画像（`!` で始まるもの）でなく、インラインのコードの中のものを除いたものを、1件のリンクとする。参照先の位置は 02_note §9.1 の手順1〜4で求め、次のものは数えない。

- 検査しない参照先（スキームで始まる、`/` で始まる、`#` で始まる、残りが空）と、UTF-8 として戻せない参照先。
- ワークスペースのルートの外か、ワークスペースのルート自身になる参照先。
- 自分のファイルを指すもの。

参照先が文書のファイルと同じ位置なら、その文書へのリンクとする。

### 3.3 言及

本文の、次の正規表現の一致を**言及**とする。§3.2 の正規表現のリンクか画像の一致の範囲にかかる一致は、リンクとして数えるかによらず（インラインのコードの中の一致と、検査しない参照先を含む）除く。
それ以外は、インラインのコードの中も数える。例えば、`` `[REQ-001](11_links.md)` `` の `REQ-001` は数えず、`` `REQ-001` `` は数える。

```text
(?<![A-Za-z0-9_-])(?:REQ|TECH|ADR|TASK|NOTE|MS|PLAN)-[0-9]{3,}(?![A-Za-z0-9_])
```

自分の ID への言及は数えない（JOURNAL では、対象の TASK の ID を自分の ID とする）。同じ文書の中の同じ ID への言及は、行番号の一覧にまとめる。

## 4. `links` の結果

形は [`schemas/links-result.schema.json`](../schemas/links-result.schema.json) による。

| フィールド | 内容 |
|---|---|
| `operation` | `links` |
| `status` | `passed`、`failed`、`error`（§1） |
| `document` | 対象の `{id, kind, path, title}`。`error` なら `null`。`title` は、値を使えなければ `null` |
| `outgoing` | `{relations, links, mentions}`。対象の文書から出るもの |
| `incoming` | `{relations, links, mentions}`。対象でない文書から、対象の文書へ入るもの |
| `diagnostics[]` | 01_共通契約 §6.1 の形と並び |

| 配列 | `outgoing` の要素 | `incoming` の要素 |
|---|---|---|
| `relations` | `{relation, value, id, path}`。`id` は参照先の ID、`path` はその文書のパス | `{relation, value, id, kind, path}`。`id`、`kind`、`path` は宣言する文書 |
| `links` | `{line, target, path, id, exists}`。`target` は書いてあるとおりの参照先、`path` は求めた位置、`id` はその位置の文書の ID（文書でないか `journal` なら `null`）、`exists` は 02_note §9.1 の手順5で参照先があるか | `{id, kind, path, line, target}`。リンクを書いた文書と行 |
| `mentions` | `{id, path, lines}`。`path` はその ID の文書のパス | `{id, kind, path, lines}`。言及した文書と行 |

- 対象の文書への自分の関係は、`outgoing` だけに入れる。
- 並びは次のとおりとし、文字列はコードポイントの辞書順、行は昇順で比べる。
  - `relations`: `relation`、`value`、`path` の順（`outgoing` では `relation`、`value`）。
  - `links`: `outgoing` は `line`、同じ行の中では現れる順。`incoming` は `path`、`line`、同じ行の中では現れる順。
  - `mentions`: `outgoing` は `id`。`incoming` は `path`。
- `error` なら、`outgoing` と `incoming` の配列をすべて空とする。
- `x-plan`、`journal` などの拡張の関係も、Core の関係と区別せずに並べる。
- text の形では、出るものと入るものを、関係、リンク、言及に分けて、文書ごとに ID、題、パスで示す（同じ文書の行はまとめる）。参照先のない関係とリンクは、ないことが分かるように示し、文書がないのか2つ以上あるのかを区別する。
  題とパスの中の制御文字（`Cc`）、U+2028、U+2029 は U+FFFD に替えて示す（端末への制御の文字を書かないため）。
- lint の text の形では、`suggestions` のある診断の下に、候補を示す。

## 5. `graph` の結果

図は、本文を使わない（Core の文書の本文を読まず、`EXT-INPUT-CHANGED` も返さない）。図は、§3.1 の型のある関係のうち、`journal` を除いたものだけで作る（JOURNAL は文書の構造でなく経過の記録なので、図に入れない。REQ-004 の AC-02 の「型のある関係」も、この意味とする）。**節点**は ID とする（値の参照先の文書がない ID も節点になる）。

1. 対象の ID を距離0とする。節点に入る関係と出る関係の両方を、向きによらず1つたどるごとに、距離を1増やす。距離は、対象からの最短の距離とする。距離が `--depth` 以下の ID を図に入れる。
2. 図の両端の節点がどちらも図に入る関係を、すべて**辺**にする。同じ向きの同じ `relation` は、値が違っても1本にまとめる。

形は [`schemas/graph-result.schema.json`](../schemas/graph-result.schema.json) による。

| フィールド | 内容 |
|---|---|
| `operation` | `graph` |
| `status` | `passed`、`failed`、`error`（§1） |
| `root` | 対象の ID。`error` なら `null` |
| `depth` | 深さの整数（指定した値、なければ既定の1。`error` でも同じ） |
| `nodes[]` | `{id, kind, path, title, distance}`。距離、ID の順。`kind` は ID の接頭辞で決める（`REQ` は `requirement`、`TECH` は `technical`、`ADR` は `decision`、`MS` は `milestone`、ほかは小文字）。`path` はその ID の `journal` でない文書がちょうど1つでなければ `null`。`title` は、`path` が `null` か値を使えなければ `null` |
| `edges[]` | `{from, to, relation}`。この順に比べて並べる |
| `mermaid` | 図の文字列（下）。`error` なら `null` |
| `diagnostics[]` | 01_共通契約 §6.1 の形と並び |

`mermaid` は次の行を LF でつなぎ、最後の行の後にも LF を置いたものとする。

```text
graph LR
  REQ_004["REQ-004<br/>仕様文書と拡張の文書のつながりを調べる"]
  TASK_002["TASK-002<br/>linksとgraphの規範とスキーマを書く"]
  TASK_002 -->|addresses| REQ_004
  style REQ_004 stroke-width:4px
```

1. `graph LR` の行。
2. `nodes[]` の順に、`  <名前>["<ID><br/><題>"]`。名前は ID の `-` を `_` に替えたものとする。題が `null` で `path` があれば `  <名前>["<ID>"]`、`path` が `null` なら、その ID の文書がなければ `  <名前>["<ID><br/>（文書がない）"]`、2つ以上あれば `  <名前>["<ID><br/>（文書が2つ以上ある）"]` とする。
   題の中の `&`、`#`、`%`、`:`、`<`、`>`、`"`、`` ` `` は、元の題の1文字ずつに `#<10進のコードポイント>;` へ替え（例: `"` は `#34;`。替えた後の `#` をもう一度替えない）、制御文字（`Cc`）、U+2028、U+2029 は U+FFFD に替える。
3. `edges[]` の順に、`  <from の名前> -->|<relation>| <to の名前>`。
4. `  style <対象の名前> stroke-width:4px`。

text の形では、`mermaid` の文字列だけを標準出力へ書く（文書へ貼れるようにするため。この形は契約とする）。診断があれば、標準エラー出力へ書く。`error` なら標準出力へ何も書かない。

## 6. 切れたリンクの正しいパスの提示

lint の `LINK-BROKEN` の診断に、正しいパスの候補を `suggestions` として付ける。診断を返す条件と重大度は変えない。ほかの診断には付けない。

`LINK-BROKEN` になる1つの参照先 t について、次をすべて満たすとき、候補がある。画像（`!` で始まる一致）の参照先には、候補を付けない（画像は文書を指さないため）。

1. 02_note §9.1 の手順4で位置が決まり、その最後の要素が `^(REQ|TECH|ADR|TASK|NOTE|MS|PLAN)-[0-9]{3,}(?![0-9])` に一致する（先頭から一致すればよい）。一致した部分を ID とする。
2. その ID の `journal` でない文書が、ちょうど1つある。ただし、最後の要素がちょうど `<TASK-ID>.md` で、その TASK の JOURNAL もあれば、候補が2つになるので提示しない（どちらを指したか決まらないため）。lint は索引を使わないので、文書は lint と同じ読み方（01_共通契約 §4.3、02_note §2、07_plan §1）で求め、
   Core の `check` が通過していなければ、Core の文書は候補にしない。lint の Core の文書の読み方を索引へ移すことは、本書の範囲の外とする（ADR-104 の Consequences）。

候補は、リンクを書いた文書のあるディレクトリから、その文書への相対パスとし、次のとおり書く。

- `/` で区切り、上のディレクトリは `..` で書く。同じディレクトリなら、ファイル名だけを書く（`./` を付けない）。
- 空白（Python の `str.isspace`）、制御文字（`Cc`）と、スキーマの `$defs/rules` の `suggestionEncoded` の文字（`(`、`)`、`%`、`#`、`?`、`"`、`:`、`` ` ``、`\`、`<`、`>`）は、UTF-8 のバイトごとに `%XX`（大文字の16進数）で書く。
- t に `#` か `?` があれば、最初のそれから後を、そのまま後ろに付ける。

`suggestions` は `{target, path}` の配列とする。`target` は t のとおりの文字列、`path` は候補である。1つの診断は、同じ行の切れたリンクをまとめたもの（01_共通契約 §6.1）なので、候補のあるものを行に現れる順に並べ、
同じ `target` は1つにまとめる。候補が1つもなければ、`suggestions` のキーを書かない。`journal add` と `plan new` が書く前に見る `LINK-BROKEN`（09_write_commands §4.4、§5.3）では、`message` に候補を書く。これらは Core の `check` を行わないので、条件2の Core の文書は 01_共通契約 §4.3 の読み方で読めたものとする。

lint はファイルを書き換えない。`LINK-BROKEN` を見る文書は、今と同じ（note、MS、PLAN、JOURNAL）とする。
