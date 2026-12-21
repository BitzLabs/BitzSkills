# ドキュメント生成と章立てマニフェスト

本書は、単一ワークスペースおよび複合ワークスペースの `.spec/` から GitHub Flavored Markdown（GFM）を安全・決定論的に生成し鮮度を検査するコマンド `bitz-sdd doc build` / `bitz-sdd doc build --check`、章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）と生成管理マニフェスト（`.bitz-doc-manifest.json`）の形、および `bitz-sdd lint` でのマニフェスト検査を定める（単一ワークスペース: 0.14.0、複合ワークスペース: 0.15.0）。
要件は BitzSkills の `REQ-010`（単一ワークスペース）および `REQ-011`（複合ワークスペース）、設計の経緯と裁定結果は提案43 §1.1・§2.4・§3・§4・§5・§6.4・§7・§8.2・§10 にある。
単一ワークスペースの規則は §1〜§6 に定め、複合ワークスペースの差分と追加規則は §7 に定める。`lint` は引き続き単一ワークスペースのみを対象とする（01_共通契約 §1・§2）。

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

1. **ワークスペース決定**: §7.1 に従い、対象なし・単一ワークスペース・複合ワークスペースを判別する。見つからない場合（`EXT-WORKSPACE-MISSING`）は診断 1 件、`status: "error"`、終了コード 3 とする。複合ワークスペースと判定された場合は §7.2 の手順へ進み、単一ワークスペースと判定された場合は以下の手順 2〜9 を実行する。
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

## 7. 複合ワークスペース対応（0.15.0）

複合ワークスペースでは、メンバーのディレクトリへ `docs/` を散らかさず、複合ワークスペースのルートの出力先ディレクトリ `<multiWorkspaceRoot>/<outputDir>/` 配下に全体表紙と各ワークスペース（`<workspace-id>/`）のドキュメントを一括生成する（提案43 §4.2、§8.2 の 2）。
Core の複合ワークスペース構成・除外範囲・入れ子の複合ワークスペースの規則は Core 1.1 の詳細設計（`05_複合ワークスペース仕様.md` §2.1・§3・§4・§5、`07_index.md`）に準拠する。

### 7.1 ワークスペースの決定と入れ子・除外範囲の扱い

`doc build` は、探索開始位置 `startDir`（`--workspace <パス>` 指定時はそのパス、未指定時は現在のディレクトリ。パスが存在しないかディレクトリでない場合は `EXT-WORKSPACE-MISSING`、状態 `error`、終了コード 3）を実パスに解決してから Git リポジトリのルートを確定し、次の規則で単一ワークスペースか複合ワークスペースかを決定する。

- ある設定ファイル `.spec/bitz.yaml` が `multiWorkspace` を宣言するかは、先頭の BOM（U+FEFF）を 1 つ除いて YAML マッピングとして読め、かつトップレベルにキー `multiWorkspace` を持つかで判定する。構文・型・必須フィールドが不正で読めない設定は宣言しないものとみなす（ただし `schemaVersion` または `earsAi` のメジャーバージョンが非対応でも `multiWorkspace` キーがあれば宣言するものとみなす。`05_複合ワークスペース仕様.md` §2.1・§3 に準拠）。
- **Git リポジトリの外、または Git を利用できない場合**:
  - `startDir` から親方向へ最も近い `.spec/bitz.yaml` を探す。見つからなければ `EXT-WORKSPACE-MISSING`（状態 `error`、終了コード 3）とする。
  - 見つかった設定が `multiWorkspace` を宣言していなければ、その `.spec/` の親ディレクトリを**単一ワークスペース**とする。
  - `multiWorkspace` を宣言していれば、その `.spec/` の親ディレクトリを**複合ワークスペースのルート**として §7.2 へ進む（Core の `check --all-workspaces` が Git 不在で非通過となり、`EXT-CORE-CHECK-FAILED` で安全に停止する）。
- **Git リポジトリの中（リポジトリのルート `repoRoot` を確定できた場合）**:
  1. `currentRoot = repoRoot` と置く。
  2. `currentRoot/.spec/bitz.yaml` が `multiWorkspace` を宣言していない場合、`startDir` から `currentRoot` までの範囲で親方向へ最も近い `.spec/bitz.yaml` を探し、見つかればその親ディレクトリを**単一ワークスペース**、見つからなければ `EXT-WORKSPACE-MISSING` とする。
  3. `currentRoot/.spec/bitz.yaml` が `multiWorkspace` を宣言している場合、`05_複合ワークスペース仕様.md` §2・§2.1 の「除外を信用できる条件」に従って**除外範囲の判定**を行う。
     - **除外を信用できる条件**（すべて満たすこと。定数は `doc-config.schema.json` の `$defs/rules` による）:
       - ルート設定の `schemaVersion` と `earsAi` がともにメジャーバージョン `1`（`^1\.[0-9]+$`）である。
       - `multiWorkspace` がマッピングであり、`members` が 1 件以上かつ実効上限以下の配列である（`maxMembers` 未指定時は `multiMaxMembersDefault` 20、指定時は 1 以上 `multiMaxMembersLimit` 100 以下の整数で `len(members) <= maxMembers`）。
       - `exclude` が 1 件以上 `multiMaxExcludeCount`（100）件以下の文字列配列であり、各要素が有効な相対ディレクトリパス（先頭 `/`・末尾 `/`・空文字列・空セグメント `//`・`.`・`..`・制御文字 U+0000〜U+001F / U+007F・glob 文字 `*?[]`・セグメント名が `.spec` のものを禁止）であり、Unicode NFC 正規化・`/` 区切り・セグメント単位で `exclude` の要素どうしに重複または入れ子（包含関係）がない。
       - `members` の各要素のうち `path` が上の有効な相対ディレクトリパス字句を満たすものについて、いずれの `members[].path` も、いずれの `exclude` 要素と（Unicode NFC 正規化・`/` 区切り・セグメント単位で）**一致またはその配下にない**こと（逆向き、すなわちメンバーの配下のディレクトリを `exclude` に書くことは許可する）。
     - この条件を満たし、かつ `startDir` の実パスを `currentRoot` の実パスからの相対パスへ変換して Unicode NFC 正規化した結果が、いずれかの `exclude` 要素 `ex` とセグメント単位で一致またはその配下にある場合（`exclude` どうしに入れ子がないため `ex` は一意に定まる）、`currentRoot` の実パスから `startDir` の実パスまでの経路のうち、一致した `ex` に対応するディレクトリ（自身を含む）から `startDir` までのディレクトリを浅い順に確認し、`.spec/bitz.yaml` の有無で次のように決める。
       - 経路上に `multiWorkspace` を宣言する `.spec/bitz.yaml` がある場合、`ex` に最も近い（最も浅い）そのディレクトリを新たな `currentRoot` とし、手順 3 を再帰的に適用する（**入れ子の複合ワークスペース**）。
       - 上記がなく経路上に `.spec/bitz.yaml` がある場合、`startDir` に最も近い `.spec/bitz.yaml` の親ディレクトリを**単一ワークスペース**とする（**除外範囲内の独立単一ワークスペース**）。
       - 経路上に `.spec/bitz.yaml` が 1 つもない場合、`currentRoot` を**複合ワークスペースのルート**とする。
     - 「除外を信用できる条件」を満たさないか、`startDir` がいずれの `exclude` にも含まれない場合は、`currentRoot` を**複合ワークスペースのルート**とする。

複合ワークスペースと判定された場合、診断の `path`、結果 JSON の `outputDir`、および出力先パスの基準はすべて複合ワークスペースのルート（`multiRoot`）からの相対パスとする（ルートワークスペース `workspace.path == "."` のファイルパスには先頭の `./` を付けない）。

### 7.2 複合ワークスペースでの実行手順

複合ワークスペースのルート `multiRoot` が決まった後、次の順で実行する。

1. **Core 互換確認**: `multiRoot` を作業ディレクトリとして `<Core> doctor --plugin bitz-sdd --plugin-version <版> --require-core-api ^1.0 --format json` を実行する（§1.2 の 2 と同じ）。失敗は `EXT-CORE-UNAVAILABLE`（`status: "error"`、終了コード 3、`outputDir: null`）。
2. **Core 全体検査**: `multiRoot` を作業ディレクトリとして `<Core> check --all-workspaces --format json` を実行する。起動できない、標準出力を JSON オブジェクトとして読めない、または `status` が `passed` か `passed_with_warnings` でない場合は、`EXT-CORE-CHECK-FAILED`（error、パスは `null`、行は `null`）を返し、書込み・削除を行わずに `status: "failed"`、終了コード 1、`outputDir: null` とする。
3. **Core 全体文書索引**: `multiRoot` を作業ディレクトリとして `<Core> index --all-workspaces --format json` を実行する。終了コードは見ず、標準出力の JSON の内容で次を検証する。
   - 起動できない、UTF-8 JSON オブジェクトとして読めない、`operation` が `"index"` でない、`schemaVersion` が `"1.1"` でない場合は `EXT-CORE-INDEX-UNAVAILABLE`（error、`status: "error"`、終了コード 3、`outputDir: null`）。
   - `status` が `passed` か `passed_with_warnings` でない、`documents` が配列でない、`scope` が `doc-config.schema.json` の `$defs/rules/allWorkspacesScope`（`"all-workspaces"`）でない、`workspaces` が 2 件以上の配列でない、`documentCount` が `documents` の件数と一致しない場合は、`EXT-CORE-INDEX-FAILED`（error、書込み・削除なし、`status: "failed"`、終了コード 1、`outputDir: null`）。
   - `workspaces[]` の各要素が `id`（`doc-config.schema.json` の `$defs/rules/workspaceIdPattern` に一致する文字列、重複なし）と `path`（文字列、重複なし）を持つオブジェクトであり、`workspaces[0].path == "."`、後続のメンバー要素の `path` が安全な相対パス（`doc-config.schema.json` の `$defs/relativePath` に適合）であること。また `documents[]` の各要素が `workspaceId`（`workspaces[]` のいずれかの `id` と一致）、`id`、`path`、`title`、`status`、`extensions`、`relations`、`statements`、`implements`、`tests`、`changes` を §1.2 の 4 と同じ形で持つこと。違反は `EXT-CORE-INDEX-UNAVAILABLE`（`status: "error"`、終了コード 3、`outputDir: null`）。
   - 複合ワークスペースでは、各文書の `relations[]` に対して `11_links §2.1` の手順 4 による別ワークスペース参照の除外を行わず、別ワークスペースを参照する要素も含めてすべて保持する。
   - カタログの並びは、`workspaces[0]`（ルートワークスペース）を先頭とし、残りのメンバーを `id` のコードポイント辞書順とする。
4. **各ワークスペースの章立てマニフェストの読込み・検査**:
   - カタログの全ワークスペース（ルート先頭、その後メンバー `id` 辞書順）について、それぞれのワークスペースルート配下の `.spec/extensions/bitz-doc.yaml` を §2 に従って検査する。
   - 診断の `path` は `multiRoot` 相対パスとする（ルートは `.spec/extensions/bitz-doc.yaml`、メンバー `<memberPath>` は `<memberPath>/.spec/extensions/bitz-doc.yaml`）。
   - `DOC-CONFIG-SCHEMA` の `chapters[].docs` は引き続き各ワークスペース内のローカル ID（`^(?:REQ|TECH|ADR)-[0-9]{3,}$`）のみを受け付ける。
   - `DOC-CONFIG-REF-MISSING` は、**そのワークスペース自身が所有する**索引文書に対してのみ判定する（別ワークスペースの同名 ID を流用しない）。
   - `DOC-CONFIG-UNCLASSIFIED` の判定対象はそのワークスペース自身が所有する現行有効文書（`activeBookStatuses` かつ未置換）に限るが、置換済みかどうかの判定には §7.4 の全ワークスペース横断の判定を用いる（`book/` の収録対象と一致させるため）。
   - `DOC-CONFIG-APPENDIX-MISSING` は、**そのワークスペース自身のルート**からの相対パスで存在確認する。
   - 出力先ディレクトリ（`outputDir`）は**ルートワークスペースのマニフェストの設定だけ**を有効とする（未指定または不在時は `defaultOutputDir` `"docs"`）。メンバーのマニフェストに `outputDir` が指定されていても、スキーマ検証（`DOC-CONFIG-SCHEMA`、禁止接頭辞を含む）は行うが、出力先の決定には無視する（警告・エラーは出さない）。
   - カタログの全ワークスペースについて検査を完了した後、`error` 診断（`DOC-CONFIG-SCHEMA`、`DOC-CONFIG-REF-MISSING`、`DOC-CONFIG-APPENDIX-MISSING`）が 1 件でもあれば、書込み・削除を行わずに `status: "failed"`、終了コード 1、`outputDir: null` で停止する。`DOC-CONFIG-UNCLASSIFIED`（`info`）はすべて収集して続行する。
5. **各ワークスペースの拡張文書・用語集の読込みと入力変更検出**:
   - 各ワークスペースごとに独立して、そのワークスペース自身の `.spec/notes/`、`.spec/plans/`（MS・PLAN）、`.spec/journal/`、および値を使える用語集（`.spec/glossary/*.yaml`）を読み込む。
   - 各 Core 文書の本文は、所有者ワークスペースのルート（`multiRoot / workspace.path`）からの相対パス `doc.path` から読む。読めないか、フロントマターの `id` と `status` が索引と違う場合は `EXT-INPUT-CHANGED`（warning、パスは `multiRoot` 相対パス［ルートでは `./` を付けず `doc.path`、メンバーでは `<memberPath>/<doc.path>`］、行は `null`）を返す。1 件でもあれば、書込み・削除を行わずに `status: "failed"`、終了コード 1（`outputDir` は解決済みパス）で停止する。
   - すべてのワークスペースを通じて、Core 文書・拡張文書（note、MS、PLAN）・値を使える用語集がいずれも 0 件であり、かつ `<multiRoot>/<outputDir>/.bitz-doc-manifest.json` が存在する場合は、`DOC-BUILD-EMPTY`（error、パスは `<outputDir>/.bitz-doc-manifest.json`、行は `null`）を返し、書込み・削除を行わずに `status: "failed"`、終了コード 1 で停止する。
6. **複合 Doc IR 構築と GFM 生成**: メモリ上で `<outputDir>/` 配下の全 Markdown ファイル（UTF-8、改行 LF、末尾改行あり）を決定論的に生成する（§7.3〜§7.5）。
7. **安全共存検査と差分判定**:
   - 既存管理マニフェストの読込みより前に、ルートの `outputDir` と各メンバーワークスペースの `path` の重なりを検査する。ルートの `outputDir` と、いずれかのメンバーワークスペースの `path` が（Unicode NFC 正規化・`/` 区切りのセグメント単位で）一致または包含関係（いずれか一方が他方の配下）にある場合は、`DOC-BUILD-CONFLICT`（error、パスは `<outputDir>`、行は `null`）とし、以降の差分判定へ進まずに停止する。
   - 上記を通過した後、`<multiRoot>/<outputDir>/` に対して §3 の規則を適用する。
   - `DOC-MANIFEST-INVALID` または `DOC-BUILD-CONFLICT` が 1 件でもあれば、一切の書込み・削除を行わずに `status: "failed"`、終了コード 1 で停止する。
8. **出力または鮮度検査**: §1.2 の 9 と同じ。生成管理マニフェスト `<multiRoot>/<outputDir>/.bitz-doc-manifest.json` 1 つで、全体表紙と全ワークスペース配下の生成ファイルを一元管理する。

### 7.3 出力構成と複合ワークスペース全体表紙

`<multiRoot>/<outputDir>/` 配下に次のファイルを生成する（すべて `<outputDir>` 相対パス）。`workspaces/` のような中間階層は設けない。

```text
<outputDir>/
├── .bitz-doc-manifest.json
├── README.md                         # 複合ワークスペース全体の表紙
├── <root-workspace-id>/              # ルートワークスペースの Doc 一式（§4 と同構成）
│   ├── README.md
│   ├── book/<chapter-id>.md
│   ├── specs/<ID>.md
│   ├── archive/<ID>.md
│   ├── glossary.md                   # そのワークスペースに値を使える用語集が 1 件以上ある場合のみ
│   ├── traceability.md
│   ├── roadmap.md
│   └── review-dashboard.md
└── <member-workspace-id>/            # 各メンバーワークスペースの Doc 一式（同構成）
    └── ...
```

複合ワークスペース全体の表紙（`<outputDir>/README.md`）には、先頭生成マーカー＋空行の後に次を出力する。

1. **タイトルと要約**: H1 `# <ルート設定の title（未指定時は defaultTitle）>`、ルート設定に `summary` があれば空行の後に要約段落。
2. **ワークスペース一覧（`## ワークスペース一覧`）**: ルートを先頭、メンバーを `workspace.id` のコードポイント辞書順とした表（列: `ワークスペース`［`<id>` を表示ラベルとして `<id>/README.md` へリンク］、`役割`［`ルート` / `メンバー`］、`パス`［コードスパン。ルートは `` `.` ``］、`タイトル`［各ワークスペースの設定の `title`、未指定時は `defaultTitle`］、`文書数`［そのワークスペースの Core 文書＋値を使える NOTE・MS・PLAN の合計件数］）。
3. **ワークスペース横断依存図（`## ワークスペース横断依存図`）**:
   - エッジの抽出:
     - Core 文書の `relations[]` のうち、`type` が Core の 5 語彙（`requires`、`refines`、`addresses`、`supersedes`、`related`）のいずれかであり、`target_ws != src_ws` かつ `target_ws` がカタログに含まれる組 `(src_ws, type, target_ws)`。
     - Core 文書の `tests[].covers[]` のうち、`cover.workspaceId != src_ws` かつ `cover.workspaceId` がカタログに含まれる組 `(src_ws, "covers", cover.workspaceId)`。
   - 上記の組が 1 件以上ある場合、Mermaid `graph LR` ブロックを出力する。
     - ノード: カタログの全ワークスペース（ルート先頭、その後メンバー `id` のコードポイント辞書順）。ノード ID は `ws_<workspace.id の '-' を '_' に置換>`、ノードラベルは `<workspace.id>（<役割>）`（役割は `ルート` または `メンバー`、§5.3 エスケープ適用）。
     - エッジ: 重複を除き、変換前の元のワークスペース ID とラベルの組 `(src_ws, label, dst_ws)` のコードポイント辞書順で並べ、`  <src_node> -->|<escaped_label>| <dst_node>` として出力する。
   - 横断参照が 0 件の場合は、Mermaid ブロックを出力せず「横断参照はありません。」と記す。
4. **付録（`## 付録`）**: ルート設定に `appendices` がある場合、`<outputDir>/README.md` から各 `appendices[].source`（`multiRoot` 相対）への POSIX 相対パスでリンクする。

### 7.4 横断参照リンク・逆引き・テスト対応・同名ローカル ID の分離

- **所有者付き識別**: すべての文書・規範文・関係・逆引き・置換判定・テスト対応・実装パス集約は、単独の ID ではなく **`(workspaceId, docId)` / `(workspaceId, statementId)` の組**で管理し、異なるワークスペースに同名のローカル ID（例: `platform::REQ-001` と `web::REQ-001`）があっても誤結合しない。
- **置換済みの判定**: 索引の全ワークスペース文書のうち、同じ種別（`REQ`、`TECH`、`ADR`）で適用可能状態（`activeBookStatuses`）にある別文書が `relations` の `type: "supersedes"` で `(target.workspaceId, targetDocId)` を参照している `(workspaceId, docId)` を置換済みとする。
- **宣言関係の並び順と相対リンク解決（個別仕様ページの `宣言関係` 行）**:
  - Core 文書の関係は `(rel_type, target_ws, target)`、拡張文書の関係は `(rel_type, current_ws, raw_value)` とし、重複を除いて **`(rel_type, target_ws, target)` のコードポイント辞書順**で並べる。
  - 同一ワークスペース内の参照（`target_ws == current_ws`）は、単一ワークスペース（§4）と同じ相対リンクとローカル表記を使う。
  - 別ワークスペースへの参照（`target_ws != current_ws`）は、参照先 `(target_ws, targetDocId)` が索引に存在する場合、出力元ページの `<outputDir>` 相対パスから参照先ページ `<target_ws>/<specs|archive>/<targetDocId>.md` への POSIX 相対パスでリンクし（例: `specs/` や `archive/` からは `../../<target_ws>/specs/<targetDocId>.md`、`traceability.md` からは `../<target_ws>/specs/<targetDocId>.md`）、表示ラベルを `<target_ws>::<target>`（正規修飾形式）とする。参照先が索引に存在しない場合はコードスパン `` `<target_ws>::<target>` `` とする。
- **逆引き参照（個別仕様ページの `逆引き関係` 行および `traceability.md`）**:
  - 個別仕様ページ（`<ws-id>/specs/<ID>.md`、`<ws-id>/archive/<ID>.md`）の `逆引き関係` 行には、同一ワークスペースからの参照に加えて他ワークスペースからの参照も含める。並び順は **`(rel_type, src_ws, src_id, target)` のコードポイント辞書順**とし、各要素は `{rel_type} ← {src_link} ({code_span(target)})` で表す（`target` は参照先すなわち自ワークスペース内のローカル ID または規範文 ID。他ワークスペース `src_ws` の `src_link` は `<src_ws>::<src_id>` を表示ラベルとする上の相対リンク）。
  - `traceability.md` の `具体化先`（`refines` 逆引き）および `担当 TASK`（`addresses` 逆引き）は、対象規範文またはその所有文書を指す `(src_ws, src_id)` の集合（同一・別ワークスペースの両方を含む）を **`(src_ws, src_id)` のコードポイント辞書順**で並べ、同一ワークスペースなら `<src_id>`、別ワークスペースなら `<src_ws>::<src_id>` を表示ラベルとする相対リンクで出力する。
- **横断実装パス集約（`traceability.md` の `実装パス` 列）**:
  - `traceability.md` の `実装パス` 列には、所有文書自身の `implements` に加えて、上の `具体化先`（`refines` 逆引き、他ワークスペースの文書を含む）が宣言した `implements` も集約する。
  - 自ワークスペースの文書が宣言したパスは `` `<path>` ``、別ワークスペース `owner_ws` の文書が宣言したパスは `` `<owner_ws>::<path>` `` とし、重複を除いて表示文字列のコードポイント辞書順で列挙する。
- **横断テスト対応**: あるワークスペース `W` の規範文 `(W.id, stmtId)` に対するテスト対応は、**全ワークスペースの索引文書の `tests[]`** から `cover.workspaceId == W.id` かつ `cover.target == stmtId` に一致するテストを集める。
  - テスト宣言元のワークスペースが `W` と同じ場合は `` `<test.path>` ``、異なるワークスペース `owner_ws` の場合は `` `<owner_ws>::<test.path>` `` とし、重複を除いて表示文字列のコードポイント辞書順で列挙する。
  - この横断テスト対応は、EARS-AI 6 列テーブルの「テスト」列、`traceability.md` のテスト列（`✅` / `⚠️ 未テスト`）、および `review-dashboard.md` の未テスト `MUST` 規範文一覧のすべてに反映する。

### 7.5 各ワークスペース内ページの差分と用語集の完全独立

- **上位への戻りリンク**: 各ワークスペースの表紙 `<ws-id>/README.md` の先頭生成マーカー＋空行の直後（H1 タイトル `# <title>` の直前）に、`← 複合ワークスペース全体へ` を表示ラベルとして `../README.md` へリンクする Markdown リンク行と空行 1 行を出力する。
- **個別仕様ページの「元パス」欄**: メタ情報表の「元パス」欄は、単一ワークスペースと同じく**所有者ワークスペースのルートからの相対パス**（例: `.spec/technical/TECH-010.md`）を表示する。
- **ワークスペース内 Mermaid 図の範囲**: 各ワークスペースの表紙 `<ws-id>/README.md` の「全体関係図」および `book/<chapter-id>.md` の「章内関係図」は、そのワークスペース内の文書どうしの関係（`target_ws == current_ws`）だけを描画し、別ワークスペースへの参照や別ワークスペースの同名 ID を結ばない。
- **付録リンク**: 各ワークスペース `W` の `<ws-id>/README.md` の付録リンクは、`<multiRoot>/<outputDir>/<W.id>/README.md` から `<multiRoot>/<W.path>/<appendices[].source>` への POSIX 相対パスで解決する。
- **用語集の完全独立**: 各ワークスペース `W` の `<ws-id>/glossary.md` および `W` の各個別仕様ページ末尾のミニ辞書には、`W` 自身の `.spec/glossary/*.yaml` だけを使用する。別ワークスペースの用語集を暗黙に継承・適用しない（提案43 §8.2 の 5）。
- **拡張文書の独立**: 各ワークスペース `W` の `roadmap.md`、`book/`、`review-dashboard.md` に含める拡張文書（NOTE・MS・PLAN）は、`W` 自身の `.spec/` の拡張文書だけとする。

### 7.6 結果 JSON・決定性・既存コマンドとの境界

- 結果 JSON の形は §6（`schemas/doc-build-result.schema.json`）と同一とする。`outputDir` は `multiRoot` 相対パス、`written` / `unchanged` / `deleted` は `<outputDir>` 相対パス（例: `README.md`、`<ws-id>/README.md`、`<ws-id>/specs/REQ-001.md`）をコードポイント辞書順で返す。
- 複合ワークスペースに対する `doc build` / `doc build --check` は、実行位置（ルートワークスペース、メンバーディレクトリ、またはそれらのサブディレクトリ）、実行時刻、`PYTHONHASHSEED` に依存せず、常に同一バイト列の GFM と同一の結果 JSON（`message` を除く）を返す。
- `doc build` 以外のコマンド（`lint`、`report`、`plan`、`journal`、`record verify`、`links`、`graph`）は、複合ワークスペースにおいて引き続き 01_共通契約 §2 に従い `EXT-MULTI-UNSUPPORTED`（`status: "error"`、終了コード 3）を返す。
