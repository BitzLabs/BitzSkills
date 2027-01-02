# 分離の検査の fixture の一覧

`plugins/bitz-sdd/spec/18_record_separation.md`（以下、18）の節と例の表の行を、`fixtures/bitz-sdd/cases/` のどの fixture で確かめるかを示す。
fixture にしなかった場面は、後半の「実装の試験に渡す一覧」にある。期待値は規範とスキーマだけから決めた。

略記: `REF`＝`RECORD-REF`、`PATH`＝`RECORD-PATH`、`INVALID`＝`RECORD-MARKER-INVALID`、`UNUSED`＝`RECORD-MARKER-UNUSED`、`UNREAD`＝`RECORD-NORMATIVE-UNREAD`。
fixture の ID は、この略記を使わずに全部書く。

## 1. 節ごとの対応

### 1.1 診断と並び（18 §1、01_共通契約 §6.1）

| 内容 | fixture |
|---|---|
| `REF` が出る、出ない | 出る: RECORD-REF-001〜005。出ない: RECORD-MARKER-UNUSED-003、RECORD-ADOPTED-002 |
| `PATH` が出る、出ない | 出る: RECORD-PATH-001〜018。出ない: RECORD-MARKER-UNUSED-003、RECORD-ADOPTED-002 |
| `INVALID` が出る、出ない | 出る: RECORD-MARKER-INVALID-001、RECORD-MARKER-INVALID-002。出ない: RECORD-MARKER-UNUSED-001〜003 |
| `UNUSED` が出る、出ない | 出る: RECORD-MARKER-UNUSED-001、RECORD-MARKER-UNUSED-002。出ない: RECORD-MARKER-INVALID-001、RECORD-MARKER-UNUSED-003 |
| `UNREAD` が出る、出ない | 出る: RECORD-NORMATIVE-UNREAD-004、RECORD-NORMATIVE-UNREAD-005。出ない: RECORD-NORMATIVE-UNREAD-001〜003 |
| 1行に2件を `subject` の順に並べる | RECORD-REF-001、RECORD-REF-002、RECORD-PATH-001、RECORD-MARKER-INVALID-002 |
| 行が `null` の2件を `subject` の順に並べる | RECORD-NORMATIVE-UNREAD-004 |
| 同じ行に同じものが2回あれば1件 | RECORD-REF-001、RECORD-REF-002、RECORD-PATH-001、RECORD-PATH-002 |

### 1.2 設定（18 §2.1）

| 例の表の行、規則 | fixture |
|---|---|
| `recordSeparation` がない | RECORD-ADOPTED-003（設定のファイルがない: RECORD-ADOPTED-004） |
| `adopted: false` | RECORD-ADOPTED-002（同じ文書で採った場合: RECORD-ADOPTED-001） |
| `adopted: yes` | EXT-SCHEMA-013 |
| `adopted` がない | EXT-SCHEMA-014 |
| `normativePaths: []` | EXT-SCHEMA-015 |
| `.spec` | EXT-SCHEMA-016。`adopted: false`: EXT-SCHEMA-019 |
| `.spec/decisions/` | EXT-SCHEMA-017。`adopted: false`: EXT-SCHEMA-020 |
| `.spec/notes/a.md` | EXT-SCHEMA-018。`adopted: false`: EXT-SCHEMA-021 |
| `.spec/decisions-guide` は誤りでない | EXT-SCHEMA-025 |
| まとめた書き方、重複、未知のキー | EXT-SCHEMA-022、EXT-SCHEMA-023、EXT-SCHEMA-024 |
| 引用符のある `"true"` も同じ | RECORD-PATH-003 |
| 末尾の `/` は、あってもなくても同じ | RECORD-NORMATIVE-UNREAD-003（ファイルとディレクトリ）、RECORD-NORMATIVE-UNREAD-004（ない場所） |

### 1.3 仕様と記録（18 §2.2〜§2.4）

| 規則 | fixture |
|---|---|
| Core の仕様を状態と下位のディレクトリを問わず見る。TASK は見ない | RECORD-REF-001 |
| スキーマに合わない、YAML として読めない、BOM のある用語集ファイルを見る。大きすぎるか UTF-8 でないものと、用語集ファイルでないエントリは見ない | RECORD-REF-004 |
| ディレクトリの対象の拡張子4つと対象外、大文字の拡張子、直接書いたファイル、黙って除くシンボリックリンク、書いていない場所 | RECORD-NORMATIVE-UNREAD-001 |
| 名前が `.md`、`.yaml`、`.json` だけのファイルも見る。`.md` だけのファイルしかないディレクトリは `UNREAD` にならない | RECORD-NORMATIVE-UNREAD-001（`named/.md`、`spec/sub/`） |
| 拡張子ごとの読み方（Markdown、YAML、印を持てない文字列） | RECORD-NORMATIVE-UNREAD-001 |
| フロントマターのある、ない、閉じない Markdown。YAML として読めないフロントマター。BOM と CRLF | RECORD-NORMATIVE-UNREAD-002 |
| `.spec/technical`、用語集の置き場、互いのパスとの重なり | RECORD-NORMATIVE-UNREAD-003 |
| `UNREAD` の1行目（ない場所が2つ、最後か途中がシンボリックリンク、途中がディレクトリでない） | RECORD-NORMATIVE-UNREAD-004 |
| `UNREAD` の2行目（対象のファイルのないディレクトリ、シンボリックリンクだけのディレクトリ） | RECORD-NORMATIVE-UNREAD-004 |
| `UNREAD` の3行目（1 MiB ちょうどと超過、UTF-8 でないファイル、用語集ファイルには返さない） | RECORD-NORMATIVE-UNREAD-005 |
| 記録とする note（フロントマターの値がスキーマに合わないものを含み、読めないものを含まない） | RECORD-PATH-007 |
| Core の `check` が通過しない場合 | EXT-CORE-CHECK-FAILED-006、LINT-DIFF-013 |

### 1.4 印（18 §3）

| 例の表の行（§3.4）、規則 | fixture |
|---|---|
| 仕様の表の中の `ADR-001` と例の印 | RECORD-MARKER-UNUSED-003 |
| 同じ仕様の、示していない「ADR-002 による」 | RECORD-MARKER-UNUSED-001 |
| 本文のコードブロックの外とフロントマターにない ID の印 | RECORD-MARKER-UNUSED-001（ADR-003。フロントマターだけにある ADR-005 は余りでない） |
| `TECH-001`、`ADR-1`、`ADR-001,` | RECORD-MARKER-INVALID-001 |
| ADR か note の例の印、仕様か note のパスの印 | RECORD-MARKER-INVALID-002（記録）、RECORD-MARKER-INVALID-001（仕様） |
| コードブロックの中の印 | RECORD-REF-005 |
| まだないディレクトリのパスの印 | RECORD-MARKER-UNUSED-003（`lib/core`） |
| `docs/a` と `docs/a/b` の印と、`docs/a/b/x.md` | RECORD-MARKER-UNUSED-002（ADR-001） |
| `docs/a` の印と、`docs/ab/x.md` だけ | RECORD-MARKER-UNUSED-002（ADR-002） |
| `docs`、`docs//a`、`./docs/a`、`docs/a#b` | RECORD-MARKER-INVALID-002 |
| 印の行でない書き方（§3.1） | RECORD-REF-005 |
| 誤りの値は効かず、書いたまま示し、初めの行だけに返す（§3.2） | RECORD-MARKER-INVALID-001、RECORD-MARKER-INVALID-002 |
| 余りのパスは末尾の `/` を除いて示し、初めの行だけに返す（§3.3） | RECORD-MARKER-UNUSED-002（ADR-003） |
| コミットの ID で除くパスと、除かないリンクも候補に数え、除いたリンクは数えない（§3.3） | RECORD-MARKER-UNUSED-003、RECORD-MARKER-UNUSED-002（ADR-005） |

### 1.5 参照（18 §4）

| 例の表の行（§4.2） | fixture |
|---|---|
| 用語集の `definedBy: ADR-001` | RECORD-REF-004（1つの値）、RECORD-REF-003（配列） |
| 「ADR-001 による」、`` `ADR-001` `` | RECORD-REF-001 |
| 1行の「ADR-001 と NOTE-001」 | RECORD-REF-001 |
| コードブロックの中の `requires: [ADR-001]` | RECORD-REF-001 |
| フロントマターの `requires: [ADR-001]` | RECORD-REF-001 |
| `[決めた理由](../decisions/index.md)` | RECORD-REF-002 |
| 例の印のある `[ADR-001](../decisions/ADR-001.md)` | RECORD-MARKER-UNUSED-003、RECORD-MARKER-UNUSED-001 |
| `XADR-001`、`ADR-1`、`adr-001` | RECORD-REF-001 |

### 1.6 パス（18 §5）

| 例の表の行（§5.5）、規則 | fixture |
|---|---|
| `tests/old.py`、`docs/guide/`、`docs/*.md` | RECORD-PATH-001 |
| `docs/a.md→docs/b.md` | RECORD-PATH-001 |
| `docs/{specs,archive}`、`docs/{a,{b,c}}/x` | RECORD-PATH-003 |
| `docs/{a, b}` | RECORD-PATH-003 |
| `docs/a.md:12`、`docs/a.md#x` | RECORD-PATH-001 |
| `詳細はdocs/a.mdにある`、`**docs/a.md**を見る` | RECORD-PATH-001 |
| 行の初めの `docs/a.mdにある` | RECORD-PATH-001 |
| `docs/`、`AGENTS.md`、`CLI/MCP`、`$PWD/docs/a.md`、`https://example.com/docs/a.md` | RECORD-PATH-001 |
| `` `tests/a.py` `` と、ルートの `README.md` へのリンク | RECORD-PATH-002 |
| ADR から、仕様、ほかの ADR、note への相対リンク | RECORD-PATH-002 |
| ADR から、`.spec/plans/PLAN-001.md` への相対リンク | RECORD-PATH-002 |
| ADR の項目「`abc1234` の `tests/a.py` で確かめた」と、その次の項目 | RECORD-PATH-004 |
| ADR の初めの段落だけにコミットの ID がある | RECORD-PATH-004 |
| note の初めにコミットの ID がある | RECORD-PATH-006 |
| `20270102` と同じ行の `tests/a.py` | RECORD-PATH-005 |
| note の `- [FACT] 実測: tests/a.py` | RECORD-PATH-006（NOTE-003） |
| ルートの直下の名前（§5.1）: リポジトリがない、索引が空、ルートのファイルだけ | RECORD-PATH-008、RECORD-PATH-009、RECORD-PATH-010 |
| 同: ステージだけ、作業ツリーから消した、ステージしていない | RECORD-PATH-011 |
| 同: 下位のワークスペース | RECORD-PATH-012、RECORD-PATH-013 |
| リンクの除き方と、`normativePaths` へのリンク（§5.2） | RECORD-PATH-002 |
| 生成した文書へのリンク: 章立てマニフェストがある、ない、`outputDir` を変えた、値を使えない、参照の誤りがある | RECORD-PATH-014、RECORD-PATH-015、RECORD-PATH-016、RECORD-PATH-017、RECORD-PATH-018 |
| 語の分け方の手順1〜7（§5.3）、リンクを取り去った所の区切り | RECORD-PATH-001、RECORD-PATH-003、RECORD-PATH-002 |
| 波括弧の中で取り去ったリンクと URL は、`,` でない区切りになる（§5.3 の初めの段落、手順1） | RECORD-PATH-003 |
| 手順8（その note の添付の置き場） | RECORD-PATH-006（NOTE-005） |
| コミットの ID の形（§5.4） | RECORD-PATH-005 |
| 塊（§5.4）: 段落の途中の改行、項目、番号付きの項目、表、見出し、コードブロック、印の行 | RECORD-PATH-004 |
| 文書の初め（§5.4）: 水準2の見出しが2つ以上、1つ以下 | RECORD-PATH-006、RECORD-PATH-007 |
| 後に続く文字とつながったパスと印（§7） | RECORD-MARKER-UNUSED-002（ADR-004） |

### 1.7 基準版との差（18 §6、15_lint_diff §3〜§5、16_task_done §3）

| 場面 | `lint` | `task done` |
|---|---|---|
| 採る設定を加えただけの変更。`UNREAD` だけが残る | LINT-DIFF-007 | TASK-DONE-011 |
| 参照とパスのある行に別のものを足す、行のずれ、同じ ID の2つ目の行（第1段と第2段の相殺）、印の値を足す、`UNREAD` が残る | LINT-DIFF-008 | TASK-DONE-012 |
| 印とコミットの ID を消す、例だけを消す | LINT-DIFF-009 | TASK-DONE-013 |
| 今の版の `normativePaths`、ルートの直下の名前、出力先を基準版にも当てる | LINT-DIFF-010 | — |
| 基準版のファイルが UTF-8 でない、シンボリックリンクである | LINT-DIFF-011 | — |
| 今の版で採らない | LINT-DIFF-012 | — |
| 基準版を解決できない | LINT-DIFF-013 | — |
| `--base` で指定した版と比べる | LINT-DIFF-014 | — |

## 2. 実装の試験に渡す一覧

次は、fixture の段の操作では作れないか、fixture にすると件数か時間だけが増えるので、作らなかった。「作れない」は前者、「作らない」は後者である。
Git を壊す場面では、Core の `check` も通過しないことがある。その場合は `EXT-CORE-CHECK-FAILED` も返り、Core の仕様と ADR は見ない（18 §2.4）。表の結果は、Core の `check` が通過した場合（試験では偽の Core を使ってよい）のものである。

| 区分 | 場面 | 期待する結果 | 根拠 |
|---|---|---|---|
| 作れない | リポジトリと `HEAD` は読めるが、索引だけが壊れている | `EXT-BASE-UNAVAILABLE` が1件、`RECORD-PATH` は0件。`RECORD-REF`、`RECORD-MARKER-INVALID`、`RECORD-MARKER-UNUSED`（パスの印の余りを含む）、`RECORD-NORMATIVE-UNREAD` は返す。基準版を使う規則（`NOTE-TRANSITION` など）も行う | 18 §5.1 |
| 作れない | 同じ場面で `lint --only-new-warnings` | 絞り込まず、全部の診断を返す | 18 §5.1、15_lint_diff §2 |
| 作れない | 分離を採らないワークスペースで、索引だけが壊れている | 分離の検査を理由とする `EXT-BASE-UNAVAILABLE` を返さない | 18 §2.1、01_共通契約 §7 |
| 作れない | Git を起動できず、ルートにもその親にも `.git` がない（`--base` の有無の両方） | `RECORD-PATH` は、ルートの直下のディレクトリの名前で決める。`--base` を指定した場合は、基準版の規則により `EXT-BASE-UNAVAILABLE` も返す | 18 §5.1、01_共通契約 §9 |
| 作れない | Git を起動できず、ルートかその親に `.git` がある | `EXT-BASE-UNAVAILABLE` を返し、`RECORD-PATH` は0件。余りの検査を含むほかの検査は行う | 18 §5.1、01_共通契約 §9 |
| 作れない | `.git` の指す先がない、所有者の検査で読み取りを拒まれた | 同上 | 18 §5.1、01_共通契約 §9 |
| 作れない | `normativePaths` のディレクトリの一覧を、読む権限がなくて取れない | 終了コード3、標準出力は空、標準エラー出力に理由 | 18 §2.2、01_共通契約 §10 |
| 作れない | `normativePaths` のファイルを読む権限がない | そのファイルのパスと `subject` の `RECORD-NORMATIVE-UNREAD` が1件 | 18 §2.2 |
| 作れない | 書いたパスが FIFO など、ファイルでもディレクトリでもない | 設定のパスの `RECORD-NORMATIVE-UNREAD` が1件。読み込みで止まらない | 18 §2.2 |
| 作れない | ディレクトリの中に、名前が `.md` で終わる FIFO がある | 見ない。ほかに対象のファイルがなければ、ディレクトリの `RECORD-NORMATIVE-UNREAD` | 18 §2.2 |
| 作れない | 部分クローンで、基準版の一覧か `normativePaths` のファイルの内容が欠けている（`--only-new-warnings`） | `EXT-BASE-UNAVAILABLE` を返し、絞り込まない。欠けたオブジェクトを取りに行かない | 18 §6、01_共通契約 §9 |
| 作れない | 同じ場面で、分離を採らないか `--only-new-warnings` を指定しない | `normativePaths` を基準版から読まないので、それを理由に `EXT-BASE-UNAVAILABLE` を返さない | 18 §6 |
| 作れない | 長い行（空白、バッククォート、`{`、`[`、`-`、`<!-- bitz-sdd:example-ids` の後の空白などを並べた 1 MiB の1行）と、多数の行 | 行の長さにほぼ比例する時間で終わる（時間の上限は試験で決める） | 18 の字句の定数。時間の要求は規範の文にはなく、依頼による |
| 作れない | 索引のパスに、UTF-8 として読めない名前か改行を含む名前がある | 異常終了せず、ほかの名前の判定は変わらない | 01_共通契約 §9、§10（NUL 区切りの考え方）。18 に直接の文はない |
| 作らない | `normativePaths` に、`.spec/plans`、`.spec/tasks`、`.spec/journal` とその中、`.spec/`、`/spec`、`a//b`、`a/../b`、`./a`、`.`、`?`、`[`、`]`、制御文字、空の文字列、配列でない値。`recordSeparation` がマッピングでない | どれも `EXT-SCHEMA`（`adopted` が `false` でも同じ） | 18 §2.1、`config.schema.json` |
| 作らない | 基準版のファイルが 1 MiB を超え、今の版では上限以下（中に参照がある） | 今の版の警告が全部残る。基準版を理由とする診断は出ない | 18 §6 |
| 作らない | 基準版の `normativePaths` のファイルのモードが `100755` | 基準版から読み、前からの警告を相殺する | 18 §6 |
| 作らない | コミットのないリポジトリか、リポジトリの外で `--only-new-warnings` | 空の基準版とし、分離の検査の警告を全部返す | 15_lint_diff §2 |
| 作らない | 文書の名前を変えただけの変更 | 構造キーに `path` があるので、前からの警告も増えたと出る | 15_lint_diff §5 |
| 作らない | 複数の `normativePaths` が重なる場合の、基準版の側の相殺 | 同じファイルを1度だけ数え、余分に相殺しない | 18 §2.2、§6 |
| 作らない | 語の全体が `**` か `****` だけである、`docs/./a.md` と `docs/../a.md` の語 | 前の2つはパスの候補にならない。後の2つは、書いたままの文字列の `RECORD-PATH` になる（初めの要素が `docs` で、空でない要素が3つある） | 18 §5.3 |
| 作らない | `PYTHONHASHSEED` を変える | 結果（`message` を除く）が同じ。`run_fixtures.py --hash-seed` で全部の fixture を使って確かめられる | 01_共通契約 §10 |
| 作らない | `text` の形で `subject` が読める | 形は契約でないので、異常終了しないことだけを確かめる | 01_共通契約 §3 |
| 作らない | `report`、`links`、`graph`、`scope`、`ids`、`plan` の結果が、分離を採っても変わらない | 分離の検査の診断を返さない | 18 の冒頭（`lint` が行う検査）、§6 |
