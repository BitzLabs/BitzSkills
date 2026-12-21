# ドキュメント生成と章立てマニフェスト

本書は、単一ワークスペースの `.spec/` から GitHub Flavored Markdown（GFM）を安全・決定論的に生成し鮮度を検査するコマンド `bitz-sdd doc build` / `bitz-sdd doc build --check`、章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）と生成管理マニフェスト（`.bitz-doc-manifest.json`）の形、および `bitz-sdd lint` でのマニフェスト検査を定める（0.14.0）。
要件は BitzSkills の `REQ-010`、設計の経緯と裁定結果は提案43 §3・§4.1・§4.3・§5・§6.4・§7・§8.2・§10 にある。
対象は単一ワークスペースとする（01_共通契約 §1。複合ワークスペース対応は提案43 第3段で定める）。

## 1. コマンドと実行手順

```text
bitz-sdd doc build [--workspace <パス>] [--check] [--format json|text]
```

### 1.1 引数の誤り（終了コード 4）

次は引数の誤りとし、標準エラー出力へ理由を書き、標準出力へ何も書かずに終了コード 4 で終わる。

- `doc` の後に `build` がない、または `build` 以外のサブコマンドがある。
- 位置引数がある。
- 未知のオプション、値の欠けたオプション、同じオプションの 2 回以上の指定がある。
- `--format` の値が `json` か `text` でない。

### 1.2 実行手順

1. **ワークスペース決定**: 01_共通契約 §2 に従う。失敗（`EXT-WORKSPACE-MISSING`、`EXT-MULTI-UNSUPPORTED`）は診断 1 件、`status: "error"`、終了コード 3 とする。
2. **Core 互換確認**: 01_共通契約 §4.2 の 1（`<Core> doctor --plugin bitz-sdd --plugin-version <版> --require-core-api ^1.0 --format json`）を実行する。失敗（`EXT-CORE-UNAVAILABLE`）は診断 1 件、`status: "error"`、終了コード 3 とする。
3. **Core 検査**: `<Core> check --full --format json` を実行する（01_共通契約 §4.2 の 2）。通過状態（`passed` または `passed_with_warnings`）でなければ、`EXT-CORE-CHECK-FAILED`（error）を返し、書込み・削除を行わずに `status: "failed"`、終了コード 1 とする。
4. **Core 文書索引**: `<Core> index --format json` を 11_links §2.1 の手順 1〜4 と同じ方法で実行する。
   - 手順 1 または 3 に当たる場合は `EXT-CORE-INDEX-UNAVAILABLE`（error）、`status: "error"`、終了コード 3 とする。
   - 手順 2 に当たる場合は `EXT-CORE-INDEX-FAILED`（error）、書込み・削除を行わずに `status: "failed"`、終了コード 1 とする。
   - `doc build` では、`11_links §2.1` の手順 3 の項目に加えて、索引の `documents[]` の各要素の `statements`（配列）、`implements`（配列）、`tests`（配列）、`changes`（配列）も読む。
5. **章立てマニフェストの読込み・検査**: `.spec/extensions/bitz-doc.yaml` が存在する場合は §2 に従って検査する。`error` 診断（`DOC-CONFIG-SCHEMA`、`DOC-CONFIG-REF-MISSING`、`DOC-CONFIG-APPENDIX-MISSING`）が 1 件でもあれば、書込み・削除を行わずに `status: "failed"`、終了コード 1 とする。
6. **拡張文書・用語集の読込みと入力変更検出**:
   - note、MS、PLAN、JOURNAL、および値を使える用語集（`.spec/glossary/*.yaml`、12_glossary §1〜§2）を読む。値を使えない拡張文書（NOTE・MS・PLAN）や値を使えない用語集ファイルは生成対象から黙って除外する（検査は `lint` が担う）。`GLOSSARY-ID-DUPLICATE` を持つ用語集ファイルも、値を使えるファイルとして読み込む。
   - Core 文書の本文は 11_links §2.2 と同じく索引の `path` から読む。読めないか、フロントマターの `id` と `status` が索引と違う場合は `EXT-INPUT-CHANGED`（warning）を返す。`doc build` では不整合な内容で出力しないよう、01_共通契約 §6.1 の例外として `EXT-INPUT-CHANGED` でも書込み・削除を行わずに `status: "failed"`、終了コード 1 で停止する。
   - Core 文書・拡張文書（note、MS、PLAN）・値を使える用語集がいずれも 0 件であり、かつ出力先に既存の管理マニフェスト（`<outputDir>/.bitz-doc-manifest.json`）が存在する場合は、既存生成物の誤った全削除を防ぐため `DOC-BUILD-EMPTY`（error、パスは管理マニフェスト、行は `null`）を返し、書込み・削除を行わずに `status: "failed"`、終了コード 1 で停止する。
7. **Doc IR 構築と GFM 生成**: メモリ上で出力先の全 Markdown ファイル（UTF-8、改行 LF、末尾改行あり）を決定論的に生成する（§4〜§5）。
8. **安全共存検査と差分判定**: §3 に従い出力先ディレクトリと照合する。`DOC-MANIFEST-INVALID` または `DOC-BUILD-CONFLICT` が 1 件でもあれば、書込み・削除を一切行わずに `status: "failed"`、終了コード 1 で停止する。
9. **出力または鮮度検査**:
   - `--check` 指定時（`checkOnly: true`）: ファイルを一切書き換え・削除しない。`written` または `deleted` に 1 件以上あれば、該当ファイルごとに `DOC-BUILD-STALE`（error、パスはワークスペース相対パス、行は `null`）を返し、`status: "failed"`、終了コード 1 とする。なければ `status: "passed"`（警告があれば `passed_with_warnings`）、終了コード 0 とする。
   - `--check` 未指定時（`checkOnly: false`）: `written` のファイルを親ディレクトリごと書き込み、`deleted` のファイルを削除し、空になった生成サブディレクトリを片付け、`<outputDir>/.bitz-doc-manifest.json` を書き込む。`status: "passed"`（警告があれば `passed_with_warnings`）、終了コード 0 とする。

## 2. 章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）と `lint` 検査

定数の正本は [`schemas/doc-config.schema.json`](../schemas/doc-config.schema.json) の `$defs/rules` に置く。

- 置き場は `configPath`（`.spec/extensions/bitz-doc.yaml`）とし、存在しなくてもよい。存在しない場合は `outputDir: "docs"`、`title: "仕様書"`、`chapters: []`、`appendices: []` として動作し、マニフェストに関する診断を出さない。
- ファイルが存在する場合（シンボリックリンクでない通常ファイル。シンボリックリンクの場合は `DOC-CONFIG-SCHEMA`）は次の順で検査する。
  1. **大きさの上限**: `configMaxBytes`（64 KiB ＝ 65,536 バイト）を超える場合は `DOC-CONFIG-SCHEMA`（error、パスは `configPath`、行は `null`）。
  2. **YAML の読み方**: 01_共通契約 §5 の規則に従う（フロントマター区切りなし、UTF-8、BOM 不可、禁止構文拒否、スカラーはすべて文字列）。違反は `DOC-CONFIG-SCHEMA`（error）。
  3. **スキーマと追加制約**: `doc-config.schema.json` に適合すること。さらに次を満たさない場合は `DOC-CONFIG-SCHEMA`（error）とする。
     - `outputDir` の先頭要素が `forbiddenOutputPrefixes`（`.spec`、`.git`）のいずれかである（例: `.spec`、`.spec/out`、`.git/docs`）。
     - `chapters[].id` が重複している。
     - 異なる章の `chapters[].docs` に同じ文書 ID が重複して含まれている。
- 1〜3 をすべて通ったマニフェストを**値を使える章立てマニフェスト**とする。値を使えない場合は以下の参照検査を行わない。

### 2.1 マニフェストの参照検査（`lint` と `doc build` 共通）

| 規則 | 重大度 | 条件 | パス・行 | Core の文書を読む |
|---|---|---|---|---|
| `DOC-CONFIG-SCHEMA` | error | マニフェストの 64 KiB 超過、UTF-8/YAML 不正、スキーマ違反、禁止 `outputDir`、章 ID 重複、章間の文書 ID 重複 | `.spec/extensions/bitz-doc.yaml`、`null` | — |
| `DOC-CONFIG-REF-MISSING` | error | `chapters[].docs` の文書 ID が `bitz index` の一覧に存在しない | `.spec/extensions/bitz-doc.yaml`、`null` | はい（`bitz index`） |
| `DOC-CONFIG-APPENDIX-MISSING` | error | `appendices[].source` がワークスペース内に存在しない（途中の各要素がシンボリックリンクでないディレクトリであり、最後の要素がシンボリックリンクでない通常ファイルとして存在すること） | `.spec/extensions/bitz-doc.yaml`、`null` | — |
| `DOC-CONFIG-UNCLASSIFIED` | info | `chapters` が 1 件以上指定されており、現行有効な REQ・TECH・ADR（§4.1 の `activeBookStatuses` かつ未置換）のうちどの `chapters[].docs` にも含まれない文書が 1 件以上ある（`chapters` 未指定または空配列のときは出さない） | `.spec/extensions/bitz-doc.yaml`、`null` | はい（`bitz index`） |

- `bitz-sdd lint` で `.spec/extensions/bitz-doc.yaml` が値を使える場合、`bitz check --full` が通過していれば `bitz index` を起動して `DOC-CONFIG-REF-MISSING` と `DOC-CONFIG-UNCLASSIFIED` を検査する（12_glossary §4.1 と同じく、既に用語集検査で `bitz index` を呼んでいれば結果を共有する。`bitz index` が使えない・失敗した場合は `EXT-CORE-INDEX-UNAVAILABLE` / `EXT-CORE-INDEX-FAILED` を返し、索引を使う 2 規則は行わない）。

## 3. 安全共存と生成管理マニフェスト

定数は `doc-config.schema.json` の `$defs/rules`（`manifestFileName`、`generatedMarker`）による。

- **先頭生成マーカー**: 生成するすべての `.md` ファイルの 1 行目は `<!-- GENERATED BY bitz-sdd doc — DO NOT EDIT DIRECTLY -->` とする。
- **管理マニフェスト**: `<outputDir>/.bitz-doc-manifest.json` に [`schemas/doc-manifest.schema.json`](../schemas/doc-manifest.schema.json) の形で、今回生成した `<outputDir>` 相対パス一覧（`files`、コードポイント辞書順。`.bitz-doc-manifest.json` 自身は含めない）を UTF-8 JSON（インデント 2、末尾改行あり）で保存する。
- **出力先の安全確認**:
  - ワークスペースルートから `<outputDir>` までの途中にシンボリックリンクがある、または `<outputDir>` 自体がシンボリックリンクか通常ファイルである場合は、`DOC-BUILD-CONFLICT`（error、パスは `<outputDir>`、行は `null`）とする。
- **既存管理マニフェストの読込み**:
  - `<outputDir>/.bitz-doc-manifest.json` が存在する場合、シンボリックリンクでない通常ファイルであり UTF-8 JSON として読め `doc-manifest.schema.json` に適合しなければならない。違反した場合は `DOC-MANIFEST-INVALID`（error、パスは `<outputDir>/.bitz-doc-manifest.json`、行は `null`）とし、書込み・削除を行わずに停止する。
  - 存在しない場合は前回の生成ファイル集合を空集合とする。
- **上書き・新規作成・削除・衝突の判定**:
  - 今回生成する各 `<relPath>`（`<outputDir>` 相対パス）について：
    - 出力先にファイルが存在しない（途中にファイルやシンボリックリンクの障害がない）場合 → **`written`**（新規作成対象）。
    - 出力先にシンボリックリンクでない通常ファイルが存在する場合：
      - 前回の `files` に含まれ、かつ LF 正規化後の 1 行目が `generatedMarker` と一致する場合のみ上書き可能とする。既存内容のバイト列が今回生成したバイト列と完全一致すれば **`unchanged`**、異なれば **`written`** とする。
      - 前回の `files` に含まれない、または 1 行目が `generatedMarker` でない場合は **`DOC-BUILD-CONFLICT`**（error、パスは `<outputDir>/<relPath>`、行は `null`）とする。
    - 出力先にディレクトリ、シンボリックリンク、または途中のパス要素に通常ファイル・シンボリックリンクがある場合は **`DOC-BUILD-CONFLICT`**（error）とする。
  - 前回の `files` に含まれ、今回の生成対象に含まれない各 `<relPath>` について：
    - 出力先に存在しない場合は何もしない（`deleted` にも含めず、`--check` でも差分なしとする）。
    - シンボリックリンクでない通常ファイルとして存在し、LF 正規化後の 1 行目が `generatedMarker` と一致する場合は **`deleted`**（削除対象）とする。
    - それ以外（マーカーが消されている、ディレクトリまたはシンボリックリンクになっている）場合は **`DOC-BUILD-CONFLICT`**（error、パスは `<outputDir>/<relPath>`、行は `null`）とする。
  - 前回の `files` にも今回の生成対象にも含まれない既存のファイル・ディレクトリ（手書き資料等）には一切触れない。
- **原子的な事前停止**: `DOC-MANIFEST-INVALID` または `DOC-BUILD-CONFLICT` が 1 件でも検出された場合、他のファイルを含めて一切の書込み・削除を行わない。

## 4. 生成するビューとファイル構成

`<outputDir>/` 配下に次のファイルを生成する（すべて `<outputDir>` 相対パス）。

| パス | 条件 | 内容 |
|---|---|---|
| `README.md` | 常時 | 表紙: タイトル、要約、文書種別・状態サマリ表、章立て目次（`book/*.md` へのリンク）、ビュー一覧（`traceability.md`、`roadmap.md`、`review-dashboard.md`、`glossary.md`）、付録リンク（`appendices`）、全体関係 Mermaid 図 |
| `book/<chapter-id>.md` | 現行有効な REQ・TECH・ADR が 1 件以上ある章（未分類は `book/unclassified.md`） | 現行有効仕様ブックの章ページ: 章タイトル・要約、読む順の仕様一覧表（ID・種別・タイトル・1行要約・`../specs/<ID>.md` へのリンク）、章内関係 Mermaid 図（本文は複製しない） |
| `specs/<ID>.md` | 現行・作業中の文書（§4.1） | 個別仕様ページ: 状態バナー、メタ情報表（ID・種別・状態・元パス・宣言関係・逆引き関係）、本文（EARS-AI 節は 6 列テーブル＋`<details>` 原文へ変換）、用語集がある場合は末尾にミニ辞書 |
| `archive/<ID>.md` | 履歴文書（§4.1） | 履歴個別ページ: `> [!CAUTION]` バナー＋個別仕様ページと同形式 |
| `glossary.md` | 値を使える `.spec/glossary/*.yaml` が 1 件以上 | 用語集: `order` 数値昇順（省略時は末尾、同順はファイル名辞書順）のドメイン別用語テーブル、識別子逆引き表、禁止語一覧表、定義元仕様ページへのリンク |
| `traceability.md` | 常時 | トレーサビリティ表: 現行有効 REQ・TECH の全規範文について、規範文 ID・具体化先（`refines` 逆引き）・担当 TASK（`addresses` 逆引き）・実装パス（`implements`）・テスト対応（`tests[].covers` 逆引きと `✅` / `⚠️ 未テスト`）を一覧化 |
| `roadmap.md` | 常時 | ロードマップ: MS → PLAN → Phase → TASK の Mermaid 図と、MS 一覧表・PLAN 段階別 TASK 進捗表 |
| `review-dashboard.md` | 常時 | レビューダッシュボード: 承認待ち（`reviewPendingStatuses`: `draft` / `outdated` / `proposed`）一覧、未テスト `MUST` 規範文一覧、`open` NOTE および `[OPEN]` タグ抽出表 |

### 4.1 現行有効・作業中・履歴の振り分け

- **置換済みの判定**: 12_glossary §4.2 と同じ（同じ種別の適用可能状態 `REQ`/`TECH`: `approved`、`ADR`: `accepted` の別文書から `supersedes` されている文書 ID）。
- **現行有効仕様ブック（`book/`）の対象**: Core 文書のうち、`status` が `activeBookStatuses`（REQ/TECH は `approved`、ADR は `accepted`）であり、かつ置換済みでないもの。`chapters[].docs` に `draft`・`outdated`・`proposed` や履歴文書が含まれていても、`book/` の章ページには収録しない。`chapters` が未指定または空配列のとき、現行有効文書はすべて `book/unclassified.md` に収録する。
- **履歴（`archive/<ID>.md`）の対象**:
  - `status` が `archiveStatuses`（`rejected`、`superseded`、`archived`、`abandoned`、`done`、`cancelled`）のいずれかの文書。
  - または、上の置換済みの集合に含まれる Core 文書（`status` が `approved` / `accepted` のまま後継に置換されたものを含む）。
- **作業中・現行（`specs/<ID>.md`）の対象**: 上記の履歴に該当しないすべての Core 文書（REQ、TECH、ADR、TASK）および値を使える拡張文書（NOTE、MS、PLAN）。JOURNAL は個別ページを生成しない。

### 4.2 要約（1行要約）の取得順

一覧表に出す各文書の 1 行要約は、次の優先順で最初に見つかった非空文字列を使う。

1. フロントマターの `x-summary`（文字列の場合）
2. 本文の H2 見出しのうち `summaryHeadingPriority`（`Intent`、`Context`、`Objective`、`Summary`、`問いと背景`）の順で最初に一致した節の先頭段落（見出し・箇条書き・コードブロックを除く最初の非空行の並び）
3. 本文の先頭段落
4. 空文字列（表では `-` と表示）

## 5. GFM 変換・エスケープ・決定性規則

### 5.1 EARS-AI 規範文の 6 列テーブル変換

REQ および TECH の本文のうち、`earsSectionNames`（`Acceptance Criteria`、`Contract`、`Constraints`）の H2 節に、索引の `statements[].source.line` がその H2 節の行範囲（見出し行の次行から次の H2 見出し行の直前または本文末尾まで）に含まれる規範文があるとき、その節内の規範文行（`source.line` に該当する行）をまとめて 6 列テーブル＋直下の `<details><summary>EARS-AI 原文</summary>` のコードブロックへ置き換える。同じ節内の規範文以外の行は元の順序のまま残す。

| 列 | 内容 |
|---|---|
| `ID` | 規範文 ID（コードスパン） |
| `実行主体` | `actor`（コードスパン） |
| `発動条件` | `activationLabels[activation.kind]`（`activation.text` があれば半角空白区切りで併記） |
| `強度` | `modalityLabels[modality]`（`reason` があれば `（理由: <reason>）` を併記） |
| `振る舞い・制約` | `<operationLabels[operation.kind]>: <operation.text>`（`extensions` または `unknownExtensions` があれば末尾に半角空白区切りで併記） |
| `テスト` | ワークスペース内の全索引文書の `tests[]` から、`workspaceId` が自ワークスペースと一致し `target` がその規範文 ID に一致する `path` を集め、重複を除いてコードポイント辞書順でコードスパン列挙する（0 件なら `⚠️ 未テスト`） |

### 5.2 各仕様ページ末尾のミニ辞書

値を使える用語集が 1 件以上あるとき、各個別仕様ページ（`specs/<ID>.md`、`archive/<ID>.md`）の元本文から、`terms[].ja` はフェンスコードブロックとインラインコードスパンを除いた本文に対して、`terms[].identifiers[]` はフェンスコードブロックのみを除いた本文（インラインコードスパン内も対象）に対して部分文字列一致する用語を抽出し（`id` の辞書順）、1 件以上あれば末尾に `<details><summary>この仕様で登場する用語</summary>` のテーブルを出力する。

### 5.3 エスケープと決定性

- GFM テーブルセル内の `|` は `\|` に、改行（`\n`）は `<br>` に置換する。
- Mermaid ラベル内の文字は、11_links §5 と同じ置換（制御文字 `Cc`・U+2028・U+2029 の U+FFFD 置換、および `&`・`#`・`%`・`:`・`<`・`>`・`"`・`` ` `` の文字参照化）に加え、`[` を `#91;`、`]` を `#93;` に置換する。
- すべての配列・表行・リンク一覧・Mermaid 節点および辺はコードポイントの辞書順（または明示された数値順・定義順）で固定し、実行時刻や `PYTHONHASHSEED` に一切依存しない。

## 6. `doc build` の結果 JSON

形は [`schemas/doc-build-result.schema.json`](../schemas/doc-build-result.schema.json) による。

| フィールド | 内容 |
|---|---|
| `operation` | `"doc-build"` |
| `status` | `passed`、`passed_with_warnings`、`failed`、`error` |
| `checkOnly` | `--check` 指定時は `true`、未指定時は `false` |
| `outputDir` | 解決した出力先のワークスペース相対パス。手順 1〜5 で停止した場合（ワークスペース未決定、Core 失敗、マニフェスト不正）は `null` |
| `written` | 新規作成または内容更新された（`--check` 時は更新が必要な）`<outputDir>` 相対パスの辞書順配列（管理マニフェストを除く）。手順 1〜8 で停止し書込み・削除を行わなかった場合は `[]` |
| `unchanged` | 内容が一致し変更不要だった `<outputDir>` 相対パスの辞書順配列（管理マニフェストを除く）。手順 1〜8 で停止した場合は `[]` |
| `deleted` | 削除された（`--check` 時は削除が必要な）`<outputDir>` 相対パスの辞書順配列。手順 1〜8 で停止した場合は `[]` |
| `diagnostics` | 01_共通契約 §6.1 の形と並び |

終了コードは 01_共通契約 §6.2 による（`passed` / `passed_with_warnings` は 0、`failed` は 1、`error` は 3、引数の誤りは 4）。
