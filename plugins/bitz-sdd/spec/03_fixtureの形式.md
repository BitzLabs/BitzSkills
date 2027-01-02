# bitz-sdd の fixture の形式

本書は、`bitz-sdd` の受入れに使う fixture の形と、それを実行する道具の契約を定める（ADR-091 の Decision 4）。
fixture の期待値は、[01_共通契約.md](01_共通契約.md)、[02_note.md](02_note.md)、[04_journal.md](04_journal.md)、[05_spike.md](05_spike.md)、[06_ms.md](06_ms.md)、[07_plan.md](07_plan.md)、[08_plan_status.md](08_plan_status.md)、[09_write_commands.md](09_write_commands.md)、[10_plan_pass.md](10_plan_pass.md)、[11_links.md](11_links.md)、[12_glossary.md](12_glossary.md)、[13_doc_build.md](13_doc_build.md)、[14_scope.md](14_scope.md)、[15_lint_diff.md](15_lint_diff.md)、[16_task_done.md](16_task_done.md)、[17_ids.md](17_ids.md)、[18_record_separation.md](18_record_separation.md) と `schemas/` だけを根拠に決め、実装を読んで合わせない。

## 1. 置き場

```text
fixtures/bitz-sdd/
├── cases/
│   └── <fixture の ID>/
│       ├── manifest.json
│       ├── expected.json
│       └── <段の名前>/          # 各段で作業ツリーへ重ねるファイル（§3）
├── validate_fixtures.py         # fixture の形と網羅の監査（実装を呼び出さない）
├── run_fixtures.py              # fixture を実際の CLI で実行して比べる
├── plan_reference.py            # 08_plan_status の評価を、規範から独立に書いた計算（§5.1）
└── tests/
    └── test_fixture_tools.py    # 上の道具の試験（§7）
```

- 追加するのはデータ（`manifest.json`、`expected.json`、段のファイル）だけとし、fixture や群ごとの Python を足さない（ADR-094 の再編と同じ形）。
- Core の適合 fixture と意味が同じ処理は、`fixtures/core/conformance/harness.py` の関数（`safe_path`、`git`、`observe`、`compare_state`）を使い、写しを持たない。
  実装パッケージ（`bitz` / `bitz_sdd`）はインポートせず、スキーマ正本（`plugins/bitz-sdd/schemas/`、`plugins/bitz-quality/schemas/`）だけを参照する（ADR-049・ADR-099）。準備の手順（§2 の段）は、Core の操作の並びと形が違うので、本書の道具が持つ。

- fixture の ID は `^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*-[0-9]{3}$` とし、ディレクトリ名と `manifest.json` の `id` を一致させる。主に確かめる診断コードと連番で名付ける
  （例: `NOTE-SCHEMA-001`、`LINK-BROKEN-002`）。診断のない通過の例は `PASS-001` のように名付ける。
- 段のディレクトリの中は、作業ツリーに置くファイルを、作業ツリーのルートからの相対パスで置く。

## 2. `manifest.json`

```json
{
  "schemaVersion": "1.0",
  "id": "NOTE-TRANSITION-001",
  "description": "基準版で concluded の note を open に戻すと、NOTE-TRANSITION になる",
  "covers": ["NOTE-TRANSITION"],
  "git": true,
  "core": "real",
  "workspace": ".",
  "args": ["lint", "--format", "json"],
  "steps": [
    {"overlay": "base", "commitDate": "2026-01-01T00:00:00+00:00"},
    {"overlay": "work"}
  ]
}
```

| キー | 必須 | 内容 |
|---|---|---|
| `schemaVersion` | ○ | `"1.0"` |
| `id` | ○ | §1 の fixture の ID |
| `description` | ○ | 日本語の1行の説明 |
| `covers` | ○ | この fixture が確かめる診断コードの配列（重複なし）。診断コードを確かめない fixture（通過の例、引数の誤り、`--version`、text の形、診断のない report）は `[]` |
| `git` | ○ | `true` なら作業ツリーで `git init` する。`false` なら Git のリポジトリを作らない |
| `core` | — | `"real"`（既定。実際の Core を使う）か `"unavailable"`（存在しない実行体を `BITZ_SDD_CORE` に渡す） |
| `workspace` | — | CLI を起動する作業ディレクトリの、作業ツリーのルートからの相対パス。既定は `"."` |
| `args` | ○ | `bitz-sdd` に渡す引数の配列。`--now` は使わない。`journal add` と、`--by` のある `plan pass` には `--at` を必ず書く（引数の誤りの fixture を除く） |
| `steps` | ○ | 1件以上の段の配列（§3） |

段のキー:

| キー | 必須 | 内容 |
|---|---|---|
| `overlay` | — | fixture のディレクトリの中の、作業ツリーへ重ねるディレクトリの名前 |
| `delete` | — | 作業ツリーから消すファイルの相対パスの配列。並びの順に消す。中のファイルを消して空になったディレクトリも書ける（サブモジュールの項目を消すため）。空でないディレクトリは失敗とする |
| `generate` | — | 生成するファイルの配列。各要素は `{"path": <相対パス>, "bytes": <正の整数>}` で、`A`（0x41）を指定のバイト数だけ並べたファイルを作る |
| `symlinks` | — | 作るシンボリックリンクの配列。各要素は `{"path": <相対パス>, "target": <リンクの中身>}`。`path` に空のディレクトリ（前の操作で中のファイルを消したもの）があれば、リンクに替える |
| `stage` | — | `true` なら、この段の変更をステージし、コミットしない（第4段） |
| `commitDate` | — | あれば、この段の後に、その日時（ISO 8601、時差を含む）でコミットする。`git: false` では使えない |

- 段は配列の順に行う。1つの段の中では、`overlay`、`delete`、`generate`、`symlinks` の順に行う。
- 最後の段に `commitDate` がなければ、その段の変更はコミットしない作業ツリーの変更になる。
- `stage: true`（第4段）の段は、その段の変更を、`commitDate` のある段と同じくパスを指定してステージし、コミットしない。`commitDate` と一緒に使えず、`git: false` でも使えない。
  後の段で作業ツリーを戻せば、「ステージして作業ツリーで戻した変更」を作れる。`stage` の段の後に `commitDate` の段を置かない（ステージした変更がそのコミットに入るため）。
- **コミットの ID の差し込み**（第4段）: 段の `overlay` のファイルの名前と中身（UTF-8 として読めるもの）、`delete`、`symlinks` の `path` と `target` の中の `{{commit:N}}` を、
  N 番目（1始まり）の段のコミットの ID（40桁の小文字の16進数）に置き換えてから置く。N はその段より前の、`commitDate` のある段でなければならない。
  `expected.json` の中の `{{commit:N}}` も、比べる前に同じく置き換える（N は `commitDate` のある段ならどれでもよい）。`args` の中も、CLI を起動する前に同じく置き換える（第5段の後半。N は `commitDate` のある段ならどれでもよい）。`generate` のパスは置き換えない。
  差し込みのあるファイルは SHA-256 を前もって書けないので、品質の証拠（`collectedEvidence`）には差し込みのないファイルを使う。
  verify の記録の名前（`verify-<C>.json`）と `subjectCommit` を書くために使う。
- 1 MiB を超える添付のような大きなファイルは、`generate` で作り、fixture のディレクトリに置かない。

## 3. 実行の手順（`run_fixtures.py`）

1. このリポジトリの外（OS の一時ディレクトリ）に一時ディレクトリを作り、その中の `work/` を作業ツリーのルートとする。リポジトリの中に作ると、
   ワークスペースの探索がこのリポジトリの `.spec/bitz.yaml` や Git のリポジトリを見つけてしまうためである。
2. `git: true` なら、最初のブランチの名前を `master` に固定して（`git -c init.defaultBranch=master init -q`。`ids` の結果にブランチの名前が入るため）リポジトリを作り、コミットの作者と記録者を `bitz-sdd-fixture <fixture@example.invalid>` に固定する。
3. 段ごとに §2 の操作を行う。`commitDate` があれば、作業ツリーの変更されたファイルを**パスを指定して**ステージし（`git add -A` を使わない）、消したファイルも
   ステージし、`GIT_AUTHOR_DATE` と `GIT_COMMITTER_DATE` をその日時にして、メッセージ `step <番号>`（段の配列の1始まりの番号）でコミットする。
4. 環境を次に固定して、`workspace` を作業ディレクトリとして CLI を起動する。
   - `TZ=UTC`、`LANG=C.UTF-8`、`HOME` は一時ディレクトリの中、`GIT_CONFIG_GLOBAL=/dev/null`、`GIT_CONFIG_NOSYSTEM=1`
   - `GIT_CEILING_DIRECTORIES` は一時ディレクトリ（`work/` の親）。`git: false` の fixture が外の Git のリポジトリを見つけないようにする
   - `PATH` と `UV_` で始まる環境変数は、道具を起動した環境から引き継ぐ。`UV_CACHE_DIR` と `UV_PYTHON_INSTALL_DIR` が未設定なら、道具を起動した環境の
     `uv cache dir` と `uv python dir` の値を渡す（`HOME` を変えても uv のキャッシュと Python を使い直すため）
   - `BITZ_SDD_CORE`: `core` が `"real"` なら道具の引数 `--core`（既定は `uv run --project <リポジトリ>/plugins/bitz-core bitz`）、
     `"unavailable"` なら一時ディレクトリの中の存在しないパス
   - CLI は道具の引数 `--cli`（既定は `uv run --project <リポジトリ>/plugins/bitz-sdd bitz-sdd`）の argv に `args` を続けて起動する。通常の実行（`--core-status` を除く）では、fixture の実行前に 1 回 `--cli --version` を実行して `bitz-sdd <semver>` の形式から版文字列を取得・検証する（取得できないか形式不正であれば終了コード非 0 で失敗する）
5. 終了コード、標準出力、標準エラー出力を、`expected.json`（§4）と比べる。`expected.json` の `result.toolVersion` が `"{{toolVersion}}"` であれば、起動時に取得した版文字列へ差し込んだうえで `actual["toolVersion"]` との厳密一致を比べる。
6. **書き換えの検査**: 4の直前と直後に、作業ツリーのファイル（`.git` を除く。種類、内容、実行の権限、シンボリックリンクの先）、Git の状態とインデックス
   （`git: true` のとき）、`HOME` のファイルを観測する。作業ツリーのファイルの違いが `expected.json` の `files`（§4.1）と過不足なく一致しないか、インデックスか `HOME` の
   ファイルに違いがあれば、一致しないものとする。Git の状態の違いは、`files` の変更で説明できるもの（未追跡か変更として現れるもの）だけを許す。
   `files` がなければ、どのファイルも変わらないことを求める。
7. 一時ディレクトリを消す。

道具はどれも、依存をファイルの先頭に書き（PEP 723）、`uv run fixtures/bitz-sdd/run_fixtures.py` の形で起動できるものとする。

道具の引数:

| 引数 | 内容 |
|---|---|
| `--cli <argv>` | CLI の argv（空白で区切る） |
| `--core <argv>` | Core の argv（空白で区切る） |
| `--only <ID>` | 指定した fixture だけを実行する（複数回指定できる） |
| `--hash-seed <値>` | CLI の `PYTHONHASHSEED` を指定する。既定は指定しない |

すべての fixture が一致すれば終了コード0、1件でも一致しなければ、一致しない fixture と差分を標準出力へ書いて終了コード1とする。

## 4. `expected.json`

```json
{
  "exitCode": 1,
  "stdout": "json",
  "result": {
    "schemaVersion": "1.0",
    "tool": "bitz-sdd",
    "toolVersion": "{{toolVersion}}",
    "operation": "lint",
    "status": "failed",
    "diagnostics": [
      {"code": "NOTE-TRANSITION", "severity": "error", "path": ".spec/notes/NOTE-001.md", "line": null}
    ]
  }
}
```

| キー | 必須 | 内容 |
|---|---|---|
| `exitCode` | ○ | 期待する終了コード |
| `stdout` | ○ | `"json"`（JSON の結果）、`"text"`（空でない人が読む形）、`"empty"`（何も書かない） |
| `result` | `stdout` が `"json"` のとき必須 | 期待する結果。`diagnostics[].message` を書かない |
| `stderr` | — | `"nonempty"` なら、標準エラー出力が空でないことを確かめる |
| `files` | — | 期待するファイルの変更の配列（§4.1）。省けば変更なし |
| `text` | — | `stdout` が `"text"` のとき、標準出力の全体と等しいことを確かめる文字列（`graph` の fixture だけで使う） |

比べ方:

- `stdout: "json"` では、標準出力を JSON として読み、`operation` が `lint` なら `schemas/lint-result.schema.json` に、`report-stale` なら
  `schemas/report-stale.schema.json` に、`report-overdue` なら `schemas/report-overdue.schema.json` に、`plan-status` なら `schemas/plan-status.schema.json` に、`plan-next` なら同じスキーマの `$defs/planNext` に、`record-verify`、`journal-add`、`plan-new` なら `schemas/write-result.schema.json` に、`plan-pass` なら `schemas/plan-pass-result.schema.json` に、`links` なら `schemas/links-result.schema.json` に、`graph` なら `schemas/graph-result.schema.json` に、`doc-build` なら `schemas/doc-build-result.schema.json` に、`scope` なら `schemas/scope-result.schema.json` に、`task-done` なら `schemas/task-done-result.schema.json` に、`ids-next` と `ids-check` なら `schemas/ids-result.schema.json` の `$defs/idsNext` と `$defs/idsCheck` に合うことを確かめる。
  `plan-status` の `phases[].conditions[].reasons` と `plan-pass` の `phase.conditions[].reasons` は文言なので、`message` と同じく、比べる前に実際の結果から除く（期待値に書かない）。`task-done` の `tasks[].message` と `tasks[].coreDiagnostics[].summary`・`suggestedAction` も文言なので比べる前に除き（期待値に書かない）、`tasks[].coreDiagnostics` は配列長を合わせたうえで期待値に記載したキーだけを比べる。`result.toolVersion` の `"{{toolVersion}}"` は起動時に `--cli --version` から取得した版文字列へ差し込む。そのうえで、`diagnostics[]` の各要素から `message` を除いたものを、`result` と**完全に**比べる
  （キーの過不足、配列の順序と件数を含む）。
- `stdout: "text"` では、標準出力が空でないことだけを確かめる。文言は比べない。ただし、`expected.json` に `text`（文字列）があれば、標準出力の全体がそれと等しいことを確かめる（`graph` の text の形。
  ほかのコマンドの fixture では使わない）。
- `stdout: "empty"` では、標準出力が空であることを確かめる。

### 4.1 ファイルの変更（`files`）

コマンドの実行の前後で変わる、作業ツリーのファイルを、パスの順に並べる。各要素は次のキーを持つ。`text` と `record` は、通常はどちらか1つだけを書く。ただし `doc-build` および `docBuild` を伴う `task-done` の fixture では、`change` が `deleted` のとき両方省き、`created` または `modified` のときも生成文書の `text` を省ける。

| キー | 必須 | 内容 |
|---|---|---|
| `path` | ○ | 作業ツリーのルートからの相対パス。`{{commit:N}}` を使える |
| `change` | ○ | `created`（実行の前になかった）、`modified`（あった）、または `deleted`（実行の前にあったが後にない。`doc-build` および `docBuild` を伴う `task-done` の fixture だけ） |
| `text` | — | 実行の後の中身の全体。UTF-8 にしたバイト列を、改行を含めて完全に比べる。`{{commit:N}}` を使える |
| `record` | — | verify の記録として比べる（下） |

- `created` と `modified` で変わったファイルは、実行の権限のない、シンボリックリンクでない通常のファイルでなければならない。`modified` では、実行の前の種類と権限が変わらないことも確かめる。`deleted` では、実行の前に存在し、実行の後に存在しないことを確かめる。
- `doc-build`（および `docBuild` を伴う `task-done`）の fixture で生成文書（マニフェストを除く出力文書）の `change` が `created` または `modified` のときに `text` を省いた場合は、実行の後のファイルが UTF-8（BOM なし）、改行が LF で末尾に改行があり、1行目が生成マーカー（`<!-- GENERATED BY bitz-sdd doc — DO NOT EDIT DIRECTLY -->`）と一致することを確かめる。マニフェスト（`.bitz-doc-manifest.json`）には `text` を書く。
- ディレクトリは書かない。`files` のファイルの親でない、新しいディレクトリがあれば、一致しないものとする。
- `record` は、試験の所要時間など、実行ごとに変わる値を含むので、次のとおり比べる。
  1. ファイルの中身が、UTF-8 の JSON のオブジェクトで、`core-observation.schema.json` に合い、09_write_commands §3.5 のキーの順と整形の形（読んで同じ形で書き直すと、同じバイト列になる）である。
  2. `record` に書いたキーの値が、記録の値と等しい。`record` には、`status`、`exitCode`、`subjectCommit`、`argv` を必ず書く。`rawResult` を書いたら、オブジェクトは入れ子の中も、書いたキーだけを比べ、
     配列は件数を合わせて要素ごとに同じく比べる。
  3. `operation`、`source`、`role`、`roleReason`、`cwd` は、`record` に書かなくても、09_write_commands §3.5 の値と比べる。
- 試験が作るファイル（`EXT-VERIFY-UNUSABLE` の例）も、ここに書く。

## 5. 監査（`validate_fixtures.py`）

CLI と Core を呼び出さずに、次を確かめる。1件でも当たれば終了コード1とする。

1. 各 fixture が §1〜§4 の形に合う（ID とディレクトリ名、必須のキー、`overlay` のディレクトリがある、`git: false` で `commitDate` を使っていない、
   `args` に `--now` がない、`result.toolVersion` を持つケースでは値が `"{{toolVersion}}"` であり（具体的な版番号の直書きや別文字列を監査エラーとする）、`result` に `diagnostics[].message` と `phases[].conditions[].reasons`、`phase.conditions[].reasons` を補い（空の文字列と空の配列）、`result.toolVersion` の `"{{toolVersion}}"` を有効な semver 文字列（例: `"0.0.0"`）へ仮置換したものがスキーマに合う、
   `{{commit:N}}` の N が §2 の条件に合う（スキーマには、`{{commit:N}}` を `0` を40個並べた仮の値に置き換えてから当てる）、`files` が §4.1 の形に合い、`result.written[]` の各パスの前に、すべてに共通の1つの接頭辞（空か、ワークスペースのルートの
   `<ディレクトリ>/`）を付けたものが `files` にあり、`change` が、`created` には `created`、`appended` と `modified` には `modified` で対応する（`doc-build` では `result.written[]` のパスが `files` の `created` または `modified` と、`result.deleted[]` のパスが `files` の `deleted` と対応し、`result.unchanged[]` のパスは `files` に含まれず、更新時はマニフェスト `.bitz-doc-manifest.json` も `files` に含まれる）、終了コードが4でない `journal add` と `--by` のある `plan pass` の `args` に `--at` がある）。
2. `covers` の各コードが、`schemas/lint-result.schema.json` の診断コードの一覧にある。
3. 診断コードの一覧の各コードについて、そのコードを `covers` に持ち、かつ `result.diagnostics` にそのコードが現れる fixture が1件以上ある（陽性の例）。
   ただし、`EXT-CORE-INDEX-UNAVAILABLE` と `EXT-INPUT-CHANGED` は fixture で作れない（fixture の Core は索引を持ち、索引の後に文書を変えられない）ので、陽性の例を求めず、実装の単体試験で確かめる。
4. 診断コードの一覧の各コードについて、そのコードを `covers` に持ち、かつ `result.diagnostics` にそのコードが現れない fixture が1件以上ある（陰性の例。
   規則の条件の境目で診断が出ないことを確かめる）。ただし、`EXT-WORKSPACE-MISSING`、`EXT-MULTI-UNSUPPORTED`、`EXT-CORE-UNAVAILABLE`、`EXT-GIT-UNAVAILABLE` は除く。
5. `stdout` が `"empty"` の fixture の終了コードは4である。ただし、`graph` の text の形で状態が `error` の fixture は、終了コード3で、`stderr` を `"nonempty"` とする（11_links §5）。
6. `plan status`、`plan next`、`plan pass`、`record verify --plan`、`lint` の fixture の期待値が、`plan_reference.py` の計算（§5.1）と一致する。

### 5.1 独立の計算（`plan_reference.py`）

[08_plan_status.md](08_plan_status.md) の評価（条件の結果、`passable`、`status`、`currentPhase`、`nextTasks`、`nextTasksReason`、`otherTasks`、`checkChanges`、`exitChanged`、`PLAN-REGRESSION`、`PLAN-CHECK-CHANGED`）と、[10_plan_pass.md](10_plan_pass.md) §3〜§6 の計算（`status`、`phase`、`ready`、`since`、`exitHistory`、`reviewConditions`、`confirmations`、`changeCommands`）と、同 §9 で選ぶ TASK を、
規範から独立に書いた計算とする。期待値の書き誤りを、CLI がなくても見つけるためである。

- `plan pass` では、`lint: clean` の評価に `EXT-CONFIRM-INVALID` と `EXT-CONFIRM-MISSING` を数えない。状態が `error` になる fixture は、計算の対象の外とする。
- `bitz_sdd` を import せず、その実装を写さない。規範を改めたら、実装とは別に直す。
- fixture の作成者が期待値と同じ読み方で書くので、規範の読み違いは見つけられない。それは、独立の検分と、別の担当が書く実装との突き合わせで見つける。

## 6. fixture の入力の注意

- Core の `check --full` を通すため、ワークスペースには妥当な `.spec/bitz.yaml`（`schemaVersion: "1.0"`、`language: ja`、`earsAi: "1.0"`）を置く。
  Core の文書を置く場合は、Core の仕様（`docs/03.詳細設計/`）に合わせる。
- `.spec/notes/` と `.spec/extensions/` は、Core 1.0 では未知のエントリの警告になる（01_共通契約 §8）。これは Core の結果であり、`bitz-sdd` の結果には現れない。
- 基準版を使う規則の fixture は、`git: true` にし、基準版の段に `commitDate` を付ける。既定の基準版は `HEAD` である。
- `git: true` でコミットがない場合と `git: false` の場合は、基準版を空として扱う（01_共通契約 §9）。そのため、基準版にない note はすべて作成として扱う。
- `--base` を指定し、それを解決できない場合（`git: false` と、コミットのないリポジトリを含む）は、`EXT-BASE-UNAVAILABLE` と、Core の失敗による
  `EXT-CORE-CHECK-FAILED` の両方が返る（01_共通契約 §9）。`--base` を指定しなければ、基準版を理由としてはどちらも返らない。
- 分離の検査（18_record_separation）の fixture では、ルートの直下のディレクトリの名前が Git の索引で決まるので、見つけたいパスの初めのディレクトリに、ステージかコミットしたファイルを1つ以上置く。
- `scope` は、`--base` が必須で、基準版を空として扱わず、解決できなければ `EXT-BASE-UNAVAILABLE` だけを返す（14_scope §1、§2）。上の、基準版の既定の値と空の基準版の説明は当てはまらない。
- Core の `check` の結果は Core の仕様で決まる。Core の結果を通過状態にしたい fixture では、Core の文書を Core の仕様（`docs/03.詳細設計/`）に合わせ、
  Core が `failed` にしうる書き方（関係の参照先の状態、本文の EARS-AI の規範文の候補など）を避ける。迷う場合は報告する。
- 期待値で迷う点（規範が一意に決めていない点）は、期待値を決めずに報告する。

## 7. 道具の試験（`test_fixture_tools.py`）

道具が誤りを見逃さないことを、わざと壊した入力で確かめ、単体試験として毎回実行する。少なくとも次を含む。

- 実行: 終了コード、状態、診断の過不足と順、スキーマに合わない結果、標準エラー出力の欠け、`--cli --version` の出力不正と `toolVersion` の不一致を、それぞれ検出する。CLI がファイルを作る、変える、消す、
  インデックスを変える場合を検出する。正しい結果は一致とする。
- 書くコマンド: `files` の過不足、`created` と `modified` の取り違え、中身の1バイトの違い、余分なディレクトリ、記録のキーの値、順、整形の違いを、それぞれ検出する。
- 監査: §5 の1〜6のそれぞれの誤り（`result.toolVersion` への具体的な版番号の直書きを含む）を、1件ずつ検出する。
- fixture で作れない規則は、実装の単体試験で確かめる。偽の Core を使う `record verify` の使えない結果（09_write_commands §3.4 の1、2、5と、3のうち `status` と終了コードの不一致）と `sha256`、書く途中の失敗と戻し、追記の競合、
  `--at` を省いたときの日時。`plan pass` の、枝の合流（緩めて戻した枝、合流のときの変更、捨てた枝。`--full-history` と `-c` を外すと落ちること）、別の枝で採った記録（捨てた枝、古い枝）、下書きの枝での TASK の移動、`passed.commit` が最初の記録の版の祖先でない場合、浅いクローン、書く間の `HEAD` と PLAN の変更、
  信号、置き換えの途中の失敗、権限。
- 独立の計算: 規則を1か所ずつ壊した計算が、どれも1件以上の fixture の期待値と食い違う（fixture が、その規則を見分けられる）。
