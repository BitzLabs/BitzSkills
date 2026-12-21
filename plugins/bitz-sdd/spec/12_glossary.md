# 用語集 spec と lint

本書は、用語集 spec（`.spec/glossary/*.yaml`）の置き場、形、および `bitz-sdd lint` における用語集検査の規則を定める（0.13.0）。
要件は BitzSkills の `REQ-009`、設計の経緯と裁定結果は提案43 §6・§7・§8.2 にある。
対象は単一ワークスペースとする（01_共通契約 §1。複合ワークスペースは提案43 の後の段で扱う）。

## 1. 置き場とファイルの分類

- 置き場は `.spec/glossary/` とする（Core 1.1.0 の予約ディレクトリ。ADR-103）。
- `.spec/glossary/` が存在しない場合、または `.spec/glossary/` がシンボリックリンクもしくはディレクトリ以外のエントリである場合は、用語集の規則を行わず、用語集に関する診断を出さない（Core の `check` 側が非ディレクトリやリンクを警告する）。
- `.spec/glossary/` がシンボリックリンクでないディレクトリである場合、直下のエントリを名前のコードポイントの辞書順で列挙する（シンボリックリンクはたどらず、サブディレクトリの中は探索しない）。
  読む権限がないなどで一覧を取れない場合は、01_共通契約 §10 のとおり実行の誤り（終了コード3）とする。
- 直下の各エントリを次の2つに分ける。
  - **用語集ファイル**: シンボリックリンクでない通常のファイルであり、ファイル名が `schemas/glossary.schema.json` の `$defs/rules` の `glossaryFilePattern`（`^[^./][^/]*\.yaml$`。先頭が `.` でなく `.yaml` で終わるファイル名）に一致するもの。
  - **未知のエントリ**: それ以外（サブディレクトリ、シンボリックリンク、`.yaml` 以外の通常ファイル、`.yaml` 単体または `.` で始まるファイル、通常ファイルでもディレクトリでもないエントリ）。
    未知のエントリごとに、診断 `GLOSSARY-FILE-UNKNOWN`（warning、パスはそのエントリ、行は `null`）を返す。

## 2. YAML の読み方とスキーマ（`GLOSSARY-SCHEMA`）

用語集ファイルは、ファイル全体を1つの YAML ドキュメントとして読む（フロントマターの区切りは使わない）。

1. **大きさの上限**: ファイルのバイト数が `schemas/glossary.schema.json` の `$defs/rules` の `maxBytes`（1 MiB ＝ 1,048,576 バイト）を超える場合は、中身を読まずに `GLOSSARY-SCHEMA`（error、パスはそのファイル、行は `null`）とする。
2. **YAML の読み方**: 01_共通契約 §5 の規則に従う（UTF-8、先頭の BOM を許さない、改行は LF に正規化、スカラーはすべて文字列、タグ・アンカー・エイリアス・マージキー・重複したキー・スカラーでないキー・複数のドキュメントを禁じる、トップレベルはマッピング）。
   これらに反する場合は `GLOSSARY-SCHEMA`（error、パスはそのファイル、行は `null`）とする。
3. **スキーマ検証**: 形は [`schemas/glossary.schema.json`](../schemas/glossary.schema.json) による。検証に通らなければ `GLOSSARY-SCHEMA`（error、パスはそのファイル、行は `null`）とする。

- `GLOSSARY-SCHEMA` になった用語集ファイルは**値を使えない**ものとし、そのファイルの用語に対する §3〜§6 の規則は行わない。
- 1〜3 をすべて通った用語集ファイルを**値を使える用語集ファイル**とする。

### 2.1 スキーマの主な項目

| フィールド | 必須 | 形・意味 |
|---|---|---|
| `schemaVersion` | 必須 | `"1.0"` |
| `domain` | 必須 | 用語集での見出し（空白のみ不可、改行なし） |
| `order` | 任意 | 表示順（`^[1-9][0-9]*$` の文字列） |
| `terms` | 必須 | 用語の配列（空配列可） |
| `terms[].id` | 必須 | `^TERM-[A-Z0-9]+-[0-9]{3,}$`（ワークスペース内で一意） |
| `terms[].ja` | 必須 | 本文で使う正式な日本語名（空白のみ不可、改行なし。ワークスペース内で一意） |
| `terms[].en` | 任意 | 対応する英語名（空白のみ不可、改行なし） |
| `terms[].identifiers` | 任意 | コード・JSON・CLI・設定上の識別子の配列（重複なし、各要素は空白のみ不可・改行なし） |
| `terms[].definition` | 必須 | 定義の要約（空白のみ不可。複数行可） |
| `terms[].definedBy` | 任意 | 定義元の Core 文書 ID（`^(?:REQ\|TECH\|ADR)-[0-9]{3,}$`）の配列（重複なし） |
| `terms[].forbid` | 任意 | 本文への混入を警告する禁止語・旧称の配列（重複なし、各要素は空白のみ不可・改行なし） |
| `terms[].related` | 任意 | 関連する用語 ID（`^TERM-[A-Z0-9]+-[0-9]{3,}$`）の配列（重複なし） |
| `terms[].notes` | 任意 | 文脈依存の書き分け注意や備考（空白のみ不可。複数行可。§6 の禁止語検出には使わない） |

値がないことはキーを省くことで表し、空文字列・`null`・`~` で表さない（01_共通契約 §5）。

## 3. 一意性（`GLOSSARY-ID-DUPLICATE`）

値を使えるすべての用語集ファイルの `terms[]` をワークスペース全体で集める。

- 同じ `id` が 2 件以上ある場合（同一ファイル内の重複および別ファイル間の重複を含む）、その `id` を持つ用語を含むすべてのファイルに `GLOSSARY-ID-DUPLICATE`（error、パスはそのファイル、行は `null`）を返す。
- 同じ `ja` が 2 件以上ある場合（同一ファイル内および別ファイル間を含む。大文字と小文字を区別し、Unicode の正規化をせずコードポイントの列として比べる）、その `ja` を持つ用語を含むすべてのファイルに `GLOSSARY-ID-DUPLICATE`（error、パスはそのファイル、行は `null`）を返す。
- 同じファイルで複数の重複があっても、01_共通契約 §6.1 に従い `(path, line, code)` ごとに1件にまとめる。

## 4. 定義元の照合（`GLOSSARY-DEFINED-BY-MISSING`、`GLOSSARY-DEFINED-BY-SUPERSEDED`）

### 4.1 Core の文書索引（`bitz index`）の呼び出し

- 値を使える用語集ファイルが1件以上あり、かつ 01_共通契約 §4.2 の2（`bitz check --full`）が通過している場合、`lint` は `<Core> index --format json` をワークスペースのルートを作業ディレクトリとして起動し、11_links §2.1 の手順1〜4と同じ方法で Core の文書一覧を読む。
  - `.spec/glossary/` がない場合、または値を使える用語集ファイルが0件の場合は、`bitz index` を起動しない。
  - `bitz check --full` が失敗している場合（`EXT-CORE-CHECK-FAILED`）は、`bitz index` を起動せず、本節の規則と §6 の Core 文書に対する検査を行わない。
- `bitz index` が 11_links §2.1 の手順1または3に当たる場合は、`EXT-CORE-INDEX-UNAVAILABLE`（error、パスは `null`、行は `null`）を返す。手順2に当たる場合は、`EXT-CORE-INDEX-FAILED`（error、パスは `null`、行は `null`）を返す。
  - どちらの場合も、§4.2 の規則は行わない（`lint` のほかの規則は継続し、状態は 01_共通契約 §6.1 に従い `failed`、終了コードは1とする）。

### 4.2 `definedBy` の判定

`bitz index` から Core の文書一覧を取得できた場合、値を使えるすべての用語集ファイルの各用語の `definedBy[]` の各 ID について次を判定する。

- **置換済みの集合**: 索引の文書のうち、同じ種別（`REQ`、`TECH`、`ADR` の接頭辞が一致）であり、かつ適用可能な状態（`schemas/glossary.schema.json` の `$defs/rules` の `definedByActiveSuccessorStatus`: `REQ` と `TECH` は `approved`、`ADR` は `accepted`）にある別の索引文書が、`workspaceId` が自ワークスペースと一致する `relations` の `type: "supersedes"` でその文書 ID を参照している文書 ID の集合とする。

| 規則 | 重大度 | 条件 | パス・行 |
|---|---|---|---|
| `GLOSSARY-DEFINED-BY-MISSING` | error | `definedBy` の文書 ID が索引の文書に存在しない | その用語集ファイル、`null` |
| `GLOSSARY-DEFINED-BY-SUPERSEDED` | warning | `definedBy` の文書 ID が索引に存在し、その文書の `status` が `schemas/glossary.schema.json` の `$defs/rules` の `definedByExcludedStatuses`（`rejected`、`superseded`）に含まれるか、上の置換済みの集合に含まれる | その用語集ファイル、`null` |

## 5. 関連用語の参照（`GLOSSARY-RELATED-MISSING`）

- 値を使えるすべての用語集ファイルに現れる `terms[].id` の集合を、ワークスペース内の有効な用語 ID 集合とする。
- 値を使える用語集ファイルの各用語の `related[]` の中に、この集合に含まれない用語 ID が1つ以上ある場合、その用語集ファイルに `GLOSSARY-RELATED-MISSING`（warning、パスはそのファイル、行は `null`）を返す。
- 本節は Core の文書を読まないため、`bitz check --full` や `bitz index` が失敗していても行う。

## 6. 禁止語の検出（`GLOSSARY-FORBID-TERM`）

値を使える用語集ファイルの `terms[]` のうち、`forbid` に1語以上を持つ用語（**禁止語を持つ用語**）が1つ以上ある場合、現行文書の本文から禁止語の混入を検出する。

### 6.1 検査対象の文書

次の文書のうち、除外状態に当たらない文書を対象とする。JOURNAL（`.spec/journal/`）は追記専用の経過の記録であり、用語集ファイル（`.spec/glossary/`）は用語定義そのものであるため、対象外とする。

| 対象文書 | 読む条件 | 除外する状態 |
|---|---|---|
| Core の文書（`.spec/{requirements,technical,decisions,tasks}/**/*.md`） | Core の `check --full` が通過し、拡張の読み方（01_共通契約 §4.3）で読めたもの | `status` が `forbidExcludedStatuses`（`rejected`、`superseded`、`archived`、`abandoned`、`cancelled`）のいずれか。または、§4.2 で置換済みの集合に含まれるもの（`bitz index` が取得できた場合） |
| 拡張の文書（note、MS、PLAN） | 読めたもの（フロントマターが読め、本文があるもの） | 値を使える文書で、`status` が `forbidExcludedStatuses` のいずれか |

### 6.2 検査する本文と除外領域

対象文書のフロントマターの後の本文を行ごとに検査する（行番号はファイルの先頭から1始まり。02_note §1 と同じ）。
各行に対して、次の5つの除外領域を検査対象から除く。

1. **フェンスコードブロック**: 02_note §6.1 の規則でコードブロックに入る行（開く行・中身・閉じる行）の全体を除外する。
2. **引用行**: コードブロックの外で、行が `schemas/glossary.schema.json` の `$defs/rules` の `quoteLinePattern`（`^ {0,3}>`）に一致する行の全体を除外する。
3. **インラインのコード**: 02_note §6.1 の規則でインラインのコードになる範囲（開くバッククォートの並びから閉じるバッククォートの並びまで）を除外する。
4. **リンクと画像の URL**: コードブロックの外の行で、02_note §9.1 の正規表現（`!?\[[^\]\n]*\]\(([^()\s]+)(?:[ \t]+"[^"\n]*")?\)`）に一致し、かつ 02_note §6.1 で除くもの（先頭の `!` か `[` がインラインのコードの中にある一致）でない一致について、参照先括弧 `(...)` の範囲（`(` から対応する `)` まで）を除外する。リンクテキスト（`[...]` の中身）は除外しない。
5. **定義元の英語初出括弧**: 検査対象の文書が、ある禁止語を持つ用語 `T` の `definedBy` に含まれる文書 ID を持つ場合、元の行内で `<T.ja>`（正規表現ではなく文字列リテラルとして一致させる）の各出現の直後に `schemas/glossary.schema.json` の `$defs/rules` の `definedByParenPattern`（`[ \u3000]*(?:\([^()\n]*\)|（[^（）\n]*）)`）が続くとき、その括弧部分の開始から終了までの範囲は、用語 `T` の `forbid` の語に対する照合から除外する（別の用語 `U` の `forbid` 語には適用しない）。

3・4・5 の各除外範囲はいずれも元の行テキストに対して独立に求め、それらの和集合を除外範囲とする。

### 6.3 一致の判定と診断

- 除外範囲を区切りとして行テキストを分割し、残った各断片に対して、禁止語を持つ用語 `T` の `forbid[]` のいずれかの語が部分文字列として含まれるか（大文字と小文字を区別し、コードポイントの列として比べる）を判定する。除外範囲の前後の断片を連結して一致させてはならない。
- 1件以上一致した場合、診断 `GLOSSARY-FORBID-TERM`（warning、パスはその文書、行はその行番号）を返す。
- 1行に複数の禁止語や複数の用語が一致しても、01_共通契約 §6.1 に従い `(path, line, code)` ごとに1件にまとめる。

## 7. 規則のまとめと非変更・決定性

| 規則 | 重大度 | パス | 行 | Core の文書を読む | 基準版を使う |
|---|---|---|---|---|---|
| `GLOSSARY-FILE-UNKNOWN` | warning | そのエントリ | `null` | — | — |
| `GLOSSARY-SCHEMA` | error | その用語集ファイル | `null` | — | — |
| `GLOSSARY-ID-DUPLICATE` | error | 重複を含む各用語集ファイル | `null` | — | — |
| `GLOSSARY-DEFINED-BY-MISSING` | error | その用語集ファイル | `null` | はい（`bitz index`） | — |
| `GLOSSARY-DEFINED-BY-SUPERSEDED` | warning | その用語集ファイル | `null` | はい（`bitz index`） | — |
| `GLOSSARY-RELATED-MISSING` | warning | その用語集ファイル | `null` | — | — |
| `GLOSSARY-FORBID-TERM` | warning | 禁止語を含む文書 | その行 | 一部 | — |

- 用語集の検査はファイルを一切書き換えない。
- 診断の並び、重複のまとめ方、決定性（`PYTHONHASHSEED` 非依存）は 01_共通契約 §6.1 および §10 に従う。
