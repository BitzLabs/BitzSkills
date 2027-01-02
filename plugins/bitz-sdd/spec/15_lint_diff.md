# `lint --only-new-warnings`（基準版からの差分警告表示）

本書は、`bitz-sdd lint` に基準版から増えた警告だけを表示するオプション `--only-new-warnings` を追加する規範を定める（0.17.0）。
要件は BitzSkills の `REQ-029`、設計の経緯は提案50 §3.2 W6 にある。

## 1. オプションと引数の誤り

```text
bitz-sdd lint [--workspace <パス>] [--base <リビジョン>] [--only-new-warnings] [--format json|text]
```

- `--only-new-warnings` は値を取らないフラグオプションである。
- `--only-new-warnings` を指定しない場合の `bitz-sdd lint` の診断・状態・終了コードは既存仕様と完全に同一とする。
- 次は引数の誤り（標準エラー出力へ理由を書き、標準出力は空、終了コード 4）とする。
  - `--only-new-warnings` を `lint` と `task done` 以外のコマンドに指定した
  - `--only-new-warnings` を 2 回以上指定した

## 2. 基準版とフォールバック

- 基準版の決定は `01_共通契約.md` §9 に従う（`--base` 省略時は `HEAD`）。
- 基準版が解決できないか内容を読めない場合（`EXT-BASE-UNAVAILABLE` が発生した場合）は、安全側として警告の絞り込みを行わず、`EXT-BASE-UNAVAILABLE` を含む全件の診断をそのまま返す。
- `--base` を省略し、Git リポジトリがないかコミットがない場合は、`01_共通契約.md` §9 に従い空の基準版（既存在警告 0 件）として扱い、`EXT-BASE-UNAVAILABLE` は出さず現行の警告を全件返す。
- `EXT-CORE-UNAVAILABLE`・`EXT-WORKSPACE-MISSING`・`EXT-MULTI-UNSUPPORTED` による `error` 終了（終了コード 3）の場合は、既存仕様どおりその 1 件だけを返す。

## 3. 対象警告の分類

`--only-new-warnings` 指定時、現行の `bitz-sdd lint` が生成した診断を次の 3 つに分ける。

1. **常に残す非警告**: `severity` が `error` または `info` の診断は、すべて残す。
2. **常に残す警告**: 次の `warning` は基準版との相殺を行わず、すべて残す。
   - `path` が `null` の警告
   - 設定した場所を読めない警告: `RECORD-NORMATIVE-UNREAD`
   - 基準版固有の警告: `PLAN-CHECK-CHANGED`、`PLAN-REGRESSION`、`EXT-BASE-UNAVAILABLE`
   - 作業ツリーのディレクトリ構造・非通常ファイル・`.gitignore` 対象に依存する警告 8 種:
     `NOTE-FILE-UNKNOWN`、`JOURNAL-FILE-UNKNOWN`、`PLANS-FILE-UNKNOWN`、`GLOSSARY-FILE-UNKNOWN`、`NOTE-ATTACH-ORPHAN`、`NOTE-ATTACH-UNUSED`、`SPIKE-NOTE`、`SPIKE-LEFTOVER`
3. **差分相殺の対象警告（文書内容系 15 種）**: 次の `warning` 15 種について、§4 の既存在警告と §5 の 2 段階相殺を行う。
   - `GLOSSARY-FORBID-TERM`
   - `GLOSSARY-RELATED-MISSING`
   - `GLOSSARY-DEFINED-BY-SUPERSEDED`
   - `ADR-SIZE`
   - `TASK-SIZE`
   - `NOTE-SIZE`
   - `JOURNAL-SIZE`
   - `NOTE-FACT-EVIDENCE`
   - `JOURNAL-ORDER`
   - `EXT-RELATED-MISSING`
   - `MS-ORDER-TARGET`
   - `RECORD-REF`
   - `RECORD-PATH`
   - `RECORD-MARKER-INVALID`
   - `RECORD-MARKER-UNUSED`

## 4. 基準版の既存在警告の算出

基準版スナップショット（`01_共通契約.md` §9 の通常ファイル一式: `.spec/notes/`、Core 4 ディレクトリ、`.spec/journal/`、`.spec/plans/`、`.spec/glossary/`、`.spec/extensions/bitz-sdd.yaml`）に対して、基準版の設定（`snapshot.config`、なければ既定設定）を用いて §3 の 3 に挙げた文書内容系 15 種の警告規則を適用し、基準版の既存在警告の集合を得る。

- 基準版スナップショット上の Core 文書は、現行の `EXT-CORE-CHECK-FAILED` が出ていない場合（現行で Core 文書を読む規則を実行した場合）に限り読む。現行で `EXT-CORE-CHECK-FAILED` が出ている場合は、現行でも Core 文書を読む規則を行っていないため、基準版側も Core 文書を読まない。
- `RECORD-` で始まる 4 種では、上の基準版の設定でなく、今の版の `recordSeparation`、ルートの直下のディレクトリの名前、文書の生成の出力先を当て、スナップショットに、今の設定の `normativePaths` のファイルを加える（`18_record_separation.md` §6）。
- 基準版では `bitz index` を起動しない（ワークスペースや Git の状態を変えず、基準版スナップショットだけで決定論的に算出する）。
  - `GLOSSARY-DEFINED-BY-SUPERSEDED` および `GLOSSARY-FORBID-TERM` の置換済み（`superseded`）文書の除外は、基準版スナップショットの Core 文書フロントマターの `status` と `relations.supersedes` から `12_glossary.md` §4.2・§6.1 と同じ定義で算出する。

## 5. 構造キーと 2 段階相殺

相殺は `diagnostics[].message` の自然文に依存せず（`01_共通契約.md` §6.1）、各警告に定めた **構造キー `key`** で行う。

| 診断コード | 構造キー `key` |
|---|---|
| `GLOSSARY-FORBID-TERM` | `(matchedWord, termId)`（1 行に複数の禁止語・用語が一致する場合は、一致した `(termId, matchedWord)` のうちコードポイントの辞書順で最小の組から得られる `(matchedWord, termId)` を構造キーとする） |
| `RECORD-REF`、`RECORD-PATH` | `(subject)` |
| `RECORD-MARKER-INVALID`、`RECORD-MARKER-UNUSED` | `(印の名前, subject)` |
| その他の対象警告 10 種 | `()`（空タプル） |

現行の対象警告リスト `C` と基準版の既存在警告リスト `B` について、次の 2 段階で 1 対 1 に相殺する。

1. **第 1 段（完全一致）**: `(path, line, code, key)` が一致する要素同士を 1 対 1 で相殺する。
2. **第 2 段（行番号ずれ吸収）**: 第 1 段で残った `C` の要素と `B` の要素について、`(path, code, key)` が一致する要素同士を 1 対 1 で相殺する。同じ `(path, code, key)` に複数の現行要素がある場合は、現行側の `line` が小さい順（`null` は先頭）に相殺する。

第 2 段の後も `C` に残った要素だけを「基準版から増えた警告」として残す。

## 6. 結果の形・状態・非変更・決定性

- JSON 出力の形は既存の `schemas/lint-result.schema.json` と完全に同一とする（絞り込みのためのキーを加えない）。
- 診断の並び順は `01_共通契約.md` §6.1に従う。
- 結果の `status` と終了コードは、絞り込み後の診断集合から `01_共通契約.md` §6.2 に従って決める。
  - `error` が 1 件以上あれば `status: "failed"`、終了コード `1`
  - `error` がなく `warning` が 1 件以上あれば `status: "passed_with_warnings"`、終了コード `0`
  - `error` も `warning` も 0 件（`info` のみを含む）であれば `status: "passed"`、終了コード `0`
- ワークスペースのファイル・Git の参照・インデックスを一切変更しない。
- `PYTHONHASHSEED` の違いによらず同一の結果（`message` を除く）を返す。
