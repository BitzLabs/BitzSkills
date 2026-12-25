# `task done`（TASK の完了処理のまとめ）

本書は、承認済みの 1 件以上の TASK に対する `done` への状態変更、条件付きドキュメント再生成（`doc build`）、および最終確認（`lint`）を 1 コマンドで実行する `bitz-sdd task done` の規範を定める（0.18.0）。
要件は BitzSkills の `REQ-030`、設計の経緯は提案50 §3.2 W5 にある。

## 1. コマンドと引数の誤り（終了コード 4）

```text
bitz-sdd task done <TASK-ID>... [--base <リビジョン>] [--only-new-warnings] [--dry-run] [--no-doc-build] [--workspace <パス>] [--format json|text]
```

- `--only-new-warnings`、`--dry-run`、`--no-doc-build` は値を取らないフラグオプションである。
- `<TASK-ID>` は 1 件以上指定し、指定した順序を結果の `tasks` 配列に保持する。
- 次は引数の誤りとし、標準エラー出力へ理由を書き、標準出力へ何も書かずに終了コード 4 で終わる。
  - `task` の後に `done` がない、または `done` 以外のサブコマンドがある
  - `<TASK-ID>` が 1 件以上ない
  - `<TASK-ID>` が `^TASK-[0-9]{3,}$` に合わない
  - 同じ `<TASK-ID>` が 2 回以上指定されている
  - 未知のオプション、値の欠けたオプション（`--` で始まる値を含む）、同じオプションの 2 回以上の指定がある
  - `--format` の値が `json` か `text` でない
  - `--base` の値が空、空白のみ、制御文字（Unicode カテゴリ `Cc`）、Unicode 行区切り文字（`U+2028`・`U+2029`）、または孤立サロゲート（`U+D800`〜`U+DFFF`）を含む
  - `--dry-run` または `--no-doc-build` を `task done` 以外のコマンドに指定した
  - `--only-new-warnings` を `lint` と `task done` 以外のコマンドに指定した

## 2. 実行手順

1. **ワークスペース決定**: `01_共通契約.md` §2 に従い単一ワークスペースを決定する。見つからない場合は `EXT-WORKSPACE-MISSING`、複合ワークスペースの場合は `EXT-MULTI-UNSUPPORTED` をトップレベル `diagnostics` に 1 件だけ返し、`status: "error"`、`tasks: []`、`docBuild: null`、`lint: null`、終了コード 3 で停止する。
2. **Core 互換確認**: `01_共通契約.md` §4.2 の 1（`<Core> doctor --plugin bitz-sdd --plugin-version <版> --require-core-api ^1.0 --format json`）を実行する。失敗した場合は `EXT-CORE-UNAVAILABLE` をトップレベル `diagnostics` に 1 件だけ返し、`status: "error"`、`tasks: []`、`docBuild: null`、`lint: null`、終了コード 3 で停止する。
3. **事前検証（全 TASK の原子的検分）**: 指定されたすべての `<TASK-ID>` に対して、指定順に `<Core> status <TASK-ID> done --dry-run --format json`（`--base` 指定時は `--base <リビジョン>` を付与）を実行する。
   - **Core 非対応・通信異常**: Core を起動できない、標準出力を JSON オブジェクトとして読めない、`operation` が `"status"` でない、または `status` が想定 5 値（`passed` / `passed_with_warnings` / `failed` / `blocked` / `error`）以外のいずれか（Core 1.0 で `status` 未対応の終了コード 4・空出力を含む）に当たった場合、当該 TASK を `status: "error"`・`changed: false`・`writtenPaths: []`・`message: null`・`coreDiagnostics: []`、未実行の後続 TASK を `status: "not_run"`・`changed: false`・`writtenPaths: []`・`message: null`・`coreDiagnostics: []` とし、トップレベル `diagnostics` に `EXT-CORE-UNAVAILABLE`（`path: null`、`line: null`）を格納し、`docBuild: null`、`lint: null`、`status: "error"`、終了コード 3 で即停止する。
   - **Core 実行異常**: `bitz status` 自体が `status: "error"` を返した場合、当該 TASK に Core 結果を記録し、未実行の後続 TASK を `status: "not_run"`・`changed: false`・`writtenPaths: []`・`message: null`・`coreDiagnostics: []` として、`docBuild: null`、`lint: null`、`status: "error"`、終了コード 3 で即停止する。
   - **遷移不可・保留**: `bitz status` が `status: "failed"` または `status: "blocked"` を返した場合、当該 TASK に Core 結果を記録しつつ、残りの指定 TASK の事前検証も継続する（後続で上記の `error` 条件に当たればその時点で即停止する）。
   - 全指定 TASK の事前検証を終えた時点で、1 件でも `status` が `failed` または `blocked` の TASK がある場合は、いずれの TASK も書き換えず、ドキュメント再生成および最終確認へ進まずに、`docBuild: null`、`lint: null`、`status: "failed"`、終了コード 1 で停止する。
4. **状態変更**:
   - **`--dry-run` 指定時**: ファイルを一切書き換えず、手順 3 の各 TASK の事前検証結果（`changed: false`、`writtenPaths: []`）を保持したまま手順 5 へ進む。
   - **`--dry-run` 未指定時**: 指定順に各 `<TASK-ID>` に対して `<Core> status <TASK-ID> done --format json`（`--base` 指定時は `--base <リビジョン>` を付与）を実行する。`bitz-sdd` 自身は Core の仕様文書を直接書き換えない。
     - 通過状態（`passed` または `passed_with_warnings`）: `writtenPaths` に Core が返した `writtenPaths`（文字列配列）を、`changed` に `len(writtenPaths) > 0` を、`message` と `coreDiagnostics` に Core 結果を格納する。
     - 非通過状態: 完了済みの変更を自動ロールバックせず、未実行の後続 TASK を `status: "not_run"`・`changed: false`・`writtenPaths: []`・`message: null`・`coreDiagnostics: []` とし、`docBuild: null`、`lint: null` として即停止する。Core 非対応・通信異常なら `EXT-CORE-UNAVAILABLE` をトップレベル `diagnostics` に加えて `status: "error"`・終了コード 3、Core 自体の `status: "error"` なら `status: "error"`・終了コード 3、`failed` または `blocked` なら `status: "failed"`・終了コード 1 とする。
5. **ドキュメント再生成（条件付き `doc build`）**:
   - **対象判定**:
     - `--no-doc-build` が指定されている場合は対象外（`reason: "no-doc-build"`）。
     - `--no-doc-build` が指定されていない場合、ワークスペースルート基準で次のいずれかに当たれば **対象**、いずれにも当たらなければ対象外（`reason: "not-configured"`）とする（シンボリックリンクの判定には `lstat` 相当を用い、リンク切れも見落とさない）。
       1. `.spec/extensions/bitz-doc.yaml` が存在する（途中の `.spec/extensions` がシンボリックリンクでありその配下に `bitz-doc.yaml` が存在する場合、および `bitz-doc.yaml` 自体がシンボリックリンクの場合を含む。`.spec/extensions` がシンボリックリンクでも配下に `bitz-doc.yaml` が不在なら該当しない）。
       2. `docs` 自体がシンボリックリンクまたは通常ファイルである。
       3. `docs/.bitz-doc-manifest.json` が存在する（シンボリックリンクを含む）。
   - **実行**:
     - 対象外の場合: ファイルを生成せず、`docBuild` を `{status: "skipped", reason: <"no-doc-build" | "not-configured">, outputDir: null, written: [], unchanged: [], deleted: []}` として手順 6 へ進む。
     - 対象かつ `--dry-run` 指定時の場合: ファイルを一切変更せず、`docBuild` を `{status: "planned", reason: null, outputDir: null, written: [], unchanged: [], deleted: []}` として手順 6 へ進む。
     - 対象かつ `--dry-run` 未指定時の場合: 単一ワークスペースの `doc build`（`13_doc_build.md` §1.2）を実行し、`docBuild` に `{status, reason: null, outputDir, written, unchanged, deleted}` を記録し、`doc build` の診断をトップレベル `diagnostics` へ合流する。`doc build` が `failed` または `error` の場合は手順 6 へ進まず `lint: null` で停止する（`failed` ならトップレベル `status: "failed"`・終了コード 1、`error` なら `status: "error"`・終了コード 3）。
6. **最終確認（`lint`）**:
   - 単一ワークスペースの `bitz-sdd lint`（`--base` 指定時は同じ `--base`、`--only-new-warnings` 指定時は同じ `--only-new-warnings` を引き渡す。内部で `bitz check --full` を実行する）を実行し、`lint` に `{status: <lint の status>, onlyNewWarnings: <bool>}` を記録し、`lint` の診断をトップレベル `diagnostics` へ合流する。
   - `--only-new-warnings` は最終確認（`lint`）にのみ適用され、`doc build` や `bitz status` の警告は絞り込まない。

## 3. 集約規則（`status`・`diagnostics`・終了コード）

- **診断の境界**:
  - 各 TASK 要素の `coreDiagnostics` と `message` には Core の `bitz status` が返した内容をそのまま保持する（Core 出力の `diagnostics` が配列でない・欠けている場合は空配列、`message` が文字列でない・欠けている場合は `null` とする）。
  - トップレベル `diagnostics` には `bitz-sdd` 契約（`01_共通契約.md` §6.1、`schemas/lint-result.schema.json` の `$defs/diagnostic`）の診断のみを格納し、複数工程（`doc build` と `lint` 等）の診断を `01_共通契約.md` §6.1 の並び順（`path`、`line`、`code` 昇順）および重複排除（同一 `(path, line, code)` は 1 件にまとめる）で集約する。
- **トップレベル `status` と終了コード**: 次の優先順位で最初に該当するものを採る。
  1. 初期エラー、いずれかの `tasks[].status`、`docBuild.status`、または `lint.status` に `"error"` がある → `status: "error"`、終了コード `3`
  2. いずれかの `tasks[].status` に `"failed"` または `"blocked"` がある、`docBuild.status` または `lint.status` が `"failed"` である、またはトップレベル `diagnostics` に `severity == "error"` の診断がある → `status: "failed"`、終了コード `1`
  3. いずれかの `tasks[].status`、`docBuild.status`、または `lint.status` に `"passed_with_warnings"` がある、またはトップレベル `diagnostics` に `severity == "warning"` の診断がある → `status: "passed_with_warnings"`、終了コード `0`
  4. それ以外 → `status: "passed"`、終了コード `0`

## 4. 結果の形

`--format json` の形は `schemas/task-done-result.schema.json` による。

```json
{
  "schemaVersion": "1.0",
  "tool": "bitz-sdd",
  "toolVersion": "0.18.0",
  "operation": "task-done",
  "status": "passed",
  "dryRun": false,
  "tasks": [
    {
      "id": "TASK-001",
      "status": "passed",
      "changed": true,
      "writtenPaths": [".spec/tasks/TASK-001.md"],
      "message": "TASK-001 の状態を done に更新しました",
      "coreDiagnostics": []
    }
  ],
  "docBuild": {
    "status": "passed",
    "reason": null,
    "outputDir": "docs",
    "written": ["README.md", "archive/TASK-001.md"],
    "unchanged": [],
    "deleted": []
  },
  "lint": {
    "status": "passed",
    "onlyNewWarnings": false
  },
  "diagnostics": []
}
```

- `text` の形は契約にしない（`01_共通契約.md` §3）。

## 5. 非変更・決定性

- `--dry-run` 指定時、および事前検証で停止した場合は、ワークスペース内のファイルおよび Git の参照・インデックスを一切変更しない。
- `PYTHONHASHSEED` の違いによらず同一の出力（`message` を除く）を返す。
