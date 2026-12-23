---
id: "TECH-010"
title: "適合fixture仕様（契約本文）"
status: "approved"
relations:
  related:
    - REQ-019
    - TECH-011
---

# TECH-010 適合fixture仕様（契約本文）

> 分割案内: 本書は旧 `04_適合fixture仕様.md` の契約本文（§1〜§5・§8）を収録する。最小matrix（§6・§7）は [TECH-011](TECH-011.md) を参照する。

## 1. 本書の範囲

本書はCore 1.0の適合試験の正本である。fixtureの配置、マニフェスト、共通の正規化器（normalizer）、比較の規則、
最小matrixを所有する。各fixtureが期待する動作の根拠は、当該契約を所有する仕様が定義し、
本書はそれを再定義しない。

Core 1.0の実装の受入れは、バージョン管理した本matrixの全fixtureが通過することを条件とする。
matrixは最小集合であり、実装は追加のfixtureを持ってもよいが、本matrixの行を削除・緩和できない。

`MULTI-*`の由来は[提案23 §8](../../docs/04.提案資料/23_複合workspace残存P2裁定案.md#8-f-適合fixtureと期待matrix)、
`SINGLE-*`の由来は[提案24](../../docs/04.提案資料/24_Core-1.0実装着手方針.md)である。提案資料は検討の履歴であり、
適合条件の正本は本書とする。

### 1.1 matrixとfixtureの変更

Gate Aの認定後にmatrixの行、またはfixtureの入力、期待値、副作用の期待値を変更する場合は、変更を次の4種類に分け、
種類ごとの条件を満たす。判断の理由は
[ADR-051](../../docs/02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)に記録する。

| 種類 | 対象 | 条件 |
|---|---|---|
| 追加 | matrixの行、またはfixtureの新設 | 期待する動作の根拠となる規範文を示す |
| 期待値の訂正 | 期待結果、期待するテキスト、副作用の期待値、構文解析器の期待値が規範文と食い違うもの | 規範文に合わせる。規範文自体を直す必要があれば先に規範文を変更し、決定に関わる場合はADRを起こす。人間の管理者の承認を要する |
| 削除・緩和 | 到達できない条件、規範文どうしの矛盾 | 規範文の側で裁定し、根拠を規範文へ注記する。人間の管理者の承認を要する |
| 非意味的な変更 | 名前、形式、検証基盤の整備で、入力と期待する動作が変わらないもの | 監査が通過する |

診断の`summary`、`suggestedAction`など、規範文が文字列を1つに定めないCoreの出力文言は、[表記規則](../../docs/表記規則.md) §3.5を根拠とする。
§3.5に反する文言を固定した期待値を、§3.5に合う文言へ変えることは期待値の訂正にあたり、変更後の文字列は人間の管理者が承認したものを固定する
（[ADR-062](../../docs/02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)）。

Core実装の観測出力は、期待値の訂正、削除、緩和の根拠にしない。Coreがfixtureを通過しないことは、
それだけではfixtureの欠陥を示さない。次のいずれかにあたる変更は緩和とする。

- 期待する状態、終了コード、診断、レポート、副作用の制約を弱める
- 入力を変えて、fixtureが検査する条件が成立しなくなるようにする
- 正規化器または比較の範囲を広げる

変更の際は次を行う。

1. 追加、期待値の訂正、削除・緩和では、根拠の規範文と変更内容を、該当するfixture群のレビュー記録へ日付付きの節で記録する。
2. fixtureの変更とCore実装の変更を同じコミットに含めない。
3. `uv run fixtures/core/validate_conformance.py`を通し、`uv run fixtures/core/certify_gate_a.py`でGate Aを再認定して、
   結果を適合fixture検証記録へ残す。
4. 診断レジストリ（`05_診断レジストリ.md`）の条件や意味が変わる場合は、診断の網羅表（`fixtures/core/conformance/diagnostic-coverage.json`）を再度レビューして更新する（[ADR-094](../../docs/02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）。
5. Gate Bが`Passed`になったStepの完了条件に含まれるfixtureを変更した場合は、そのStepのGate Bを判定し直す。

### 1.2 Core 1.1 の書込み操作の追加試験

[書込み操作](TECH-026.md) の初期試験は
[書込み用ベクトル](../../fixtures/core/write/vectors.json) に置く。変更には §1.1 を適用する。
既存の `SINGLE`・`MULTI` は読取り専用操作を対象とする。書込み操作は、書き換えを許すパスと
差分の両方を検査するため、次の追加の表で管理する。Core 1.0 の Step 割当てに含めない。

| ID | 操作仕様 | 検査する条件 |
|---|---|---|
| `WRITE-001` ～ `WRITE-003` | §1・4・5 | 初期設定、既存設定の保護、下見 |
| `WRITE-004` ～ `WRITE-007` | §1・2・4・5 | 4種の初回採番、配置、状態、題、節の順序・内容 |
| `WRITE-008` ～ `WRITE-009` | §1・2・4・5 | 新設の下見、指定した基準版の解決失敗 |
| `WRITE-010` ～ `WRITE-011` | §1・4・5 | 追加順と指定外の記述の保護、編集の下見 |
| `WRITE-012` ～ `WRITE-013` | §3・4・5 | 前後に空白がある独立行と文中の部分一致の区別 |
| `WRITE-014` ～ `WRITE-016` | §3・4・5 | 完了の下見、完了、終端からの再開拒否 |

`setup` は初回コミット前の独立した Git リポジトリへ置く相対パスと UTF-8 の内容を示す。
`invocation` に `--format json` を加え、`expect` の終了コード、確定したパス、文書の内容と照合する。
指定外の変更、下見でのファイルやディレクトリの作成、Git の索引・履歴の変更は不合格とする。
下見の差分は同じ入力で別に本実行して確かめる。前提となる承認・完了の判断は取得済みとする。

Gate A は `write_vectors` の静的監査と試験基盤の単体試験を独立した2つのクローンで行う。
初期16件と §1.3 の追加5件の欠落を許さない。CLI に対する実行結果は Gate A の判定に用いない。

### 1.3 書込み操作の採番・競合・保存失敗

書込み操作 §2・4〜6 に基づく。§1.2 と同じ設定、TASK のひな形、JSON 結果の照合、指定外の変更の禁止を適用する。
ケースごとに別の Git リポジトリを用い、基準版に置く文書だけをコミットした後、現在版を準備する。

| ID | 入力と操作 | 期待結果 |
|---|---|---|
| `WRITE-017` | HEAD に TASK-999。基準版を省略して `new task` | TASK-1000 を新設 |
| `WRITE-018` | 基準版に TASK-007、現在版に同じ文書と未追跡の TASK-009。`new task --base HEAD` | TASK-010 を新設。欠番は保持 |
| `WRITE-019` | 基準版に TASK-009、現在版には TASK-008 のみ。`new task --base HEAD` | 終了1。削除を新設で隠さず、変更なし |
| `WRITE-020` | 初回コミット前、設定のみ。異なる題の `new task` 2プロセスを同じ場所で並行起動 | 両方成功なら TASK-001・002。片方が終了2なら成功した側の TASK-001 のみ。各結果の題・差分とファイルが一致 |
| `WRITE-021` | 初回コミット前の TASK-001（open）。親ディレクトリを0555とし `status TASK-001 done` | 終了3。原本・権限を保ち、一時物を残さない |

`WRITE-020` は両プロセスの起動を同期し、実行順を固定しない。結果の整合を検査し、ロックの取得時点や全スケジュールを保証しない。
`WRITE-021` は同じ実効権限で作成禁止を事前に確認する。禁止を再現できない環境を合格に数えない。試験後は必ず親の権限を戻す。

### 1.3 Core 1.1 の verify の補助操作の追加試験

[補助操作 §1〜4](TECH-027.md) の試験は `fixtures/core/verify_aux/` で管理する。
Gate A では基盤の単体試験で入力・期待値を監査する。Gate B Step 5 では通常実行と補助操作について、
同じテスト割当てに対する起動履歴、状態、終了コードと保存の有無を実際の CLI で照合する。

### 1.4 同一対象の一部の割当てを起動前に遮断する試験

[通常の verify §6・8](TECH-024.md) と [補助操作 §3](TECH-027.md) に基づく。
§1.3 と同じ試験基盤で、同一対象の一部遮断と残りの成功・失敗・障害、全遮断、複数対象での共有、
複合構成の所有者、事前表示・選択実行を照合する。対象の参照、コマンドの実体、遮断の診断数、
起動履歴、状態と終了コードを区別して検査する。

### 1.5 拡張用ディレクトリと文書索引

`fixtures/core/index/` の追加試験を Gate A の試験基盤で監査し、Gate B Step 5 の両クローンの CLI で実行する。
予約候補3か所は実ディレクトリ・同名ファイル・リンク・類似名を区別し、許可外の変更を見逃さない。
索引は単独・複合の所有者、参照、状態、原文、拡張値、テスト対応、空と失敗の区別、無変更を照合する。

### 1.6 Core 1.1.0 の Gate C

[ADR-105](../../docs/02.設計書/10_決定記録/ADR-105_Core-1.1の採用範囲と公開前の受入条件を定める.md) に従い、
下限・基準の各環境で公開対象コミットから導入した CLI に対して、従来の試験に加えて次の3群を実行する。
各環境の証拠の `cliSuites` に群ごとの `exitCode` と `report` を保存する。

| 群 | 対象コミットでの件数の求め方 | 全件合格時の結果 |
|---|---|---|
| `write` | `fixtures/core/write/vectors.json` の要素数と `additional.cases()` の件数の和 | `count` が一致し `failures` が空のオブジェクト |
| `verify_aux` | `fixtures/core/verify_aux/vectors.json` の要素数 | `cases` が一致し `errors` が空の配列 |
| `index` | `fixtures/core/index/vectors.json` の要素数 | `cases` が一致し `errors` が空の配列 |

集約時は対象コミットの試験定義を使い、両環境の全群で終了コードが整数の0、`report.status` が `Passed`、
件数が正の整数で上表を満たすことを確認する。真偽値を整数として扱わない。定義の取得失敗、証拠の欠落、
形式不正、対象コミットや件数の不一致、試験失敗があれば Gate C は合格としない。

## 2. 配置

```text
fixtures/core/conformance/single/<fixture-id>/repo/...
fixtures/core/conformance/single/<fixture-id>/changes/...
fixtures/core/conformance/single/<fixture-id>/manifest.json
fixtures/core/conformance/single/<fixture-id>/expected/<operation>.json
fixtures/core/conformance/single/<fixture-id>/expected/<operation>.txt
fixtures/core/conformance/single/<fixture-id>/expected/parser-ir.json
fixtures/core/conformance/multi/<fixture-id>/repo/...
fixtures/core/conformance/multi/<fixture-id>/changes/...
fixtures/core/conformance/multi/<fixture-id>/dataset.json
fixtures/core/conformance/multi/<fixture-id>/manifest.json
fixtures/core/conformance/multi/<fixture-id>/expected/<operation>.json
fixtures/core/conformance/manifest.schema.json
```

`repo/`は基準版コミットを作る前の入力の木構造とする。`changes/`は`setup.operations[]`の`source`からだけ参照できる
固定入力であり、実行リポジトリへは自動でコピーしない。通常ファイルのバイト列と実行ビット、シンボリックリンクの
リンク文字列をバージョン管理する。Gitの履歴と基準版コミット後の状態は、マニフェストだけから構築する。
`expected/<operation>.txt`は、テキスト出力を比較するfixtureだけが持つ。
`dataset.json`は`setup.generate`を持つ生成fixtureだけが持ち、そのfixtureは`repo/`を持たない（§3.4）。
`manifest.schema.json`は全マニフェストが従う機械可読なスキーマであり、harnessは実行前にマニフェストを検証する。
契約の正本である公開結果とフロントマターのスキーマは[`docs/03.詳細設計/schemas/`](../../docs/03.詳細設計/schemas/)に置き、
fixtureは参照するだけで写しを持たない（[ADR-050](../../docs/02.設計書/10_決定記録/ADR-050_契約スキーマの正本を詳細設計へ置く.md)）。
`result.schema.json`は、Core 1.0の全公開JSON結果が従うJSON Schema（Draft 2020-12）である。harnessは期待結果を実行前に、
実際の結果とレポートを正規化器の適用前に検証し、いずれかが不適合ならfixtureの比較自体をエラーにする。
`frontmatter.schema.json`は、YAML解析後のフロントマター構造が従うJSON Schema（Draft 2020-12）である。harnessは配置ディレクトリから
文書種別ごとの定義を選び、Coreの実行とは独立に正例を受理し、スキーマの反例を拒否することを確認する。

内部の構文解析器受入は§4.1の追加比較とし、公開する起動の回数を増やさない。
1つのfixtureは1回の起動、1種類の独立した原因、1つの期待する状態、1つの期待する終了コードだけを持つ。
並び順や集約を検査するfixtureは、同じ原因を複数箇所で発生させてもよいが、別の原因を混ぜてはならない。
同じ論点の入力の種類、操作の種類、成功または非成功の種類は、fixture ID、入力ディレクトリ、マニフェストを分ける。
共通の入力を物理的に共有するシンボリックリンク、ハードリンク、親ディレクトリの参照は使用しない。

fixture IDは`SINGLE-NNN`または`MULTI-NNN`をケースファミリーとし、分割が必要なファミリーは
`SINGLE-NNN-NN`または`MULTI-NNN-NN`を使う。計画文書の`SINGLE-001`〜`006`のような範囲表記は、
その範囲に属する接尾辞付きfixtureをすべて含む。接尾辞なしのファミリーIDと接尾辞付きIDを同時に使ってはならない。

## 3. マニフェスト

```json
{
  "fixtureId": "SINGLE-031",
  "description": "approved REQの意味変更でstatusを戻していない",
  "setup": {
    "git": true,
    "baseCommit": {"message": "base", "paths": ["."]},
    "operations": [
      {
        "op": "update",
        "path": ".spec/REQ/REQ-031_example.md",
        "source": "changes/REQ-031_example.md"
      }
    ]
  },
  "invocation": {
    "runner": "bitz",
    "cwd": ".",
    "argv": ["check", "--base", "HEAD", "--format", "json"],
    "env": {}
  },
  "expect": {
    "status": "failed",
    "exitCode": 1,
    "stdout": "json",
    "resultFile": "expected/check.json",
    "reportFileCount": 0
  }
}
```

| キー | 必須 | 意味 |
|---|:--:|---|
| `fixtureId` | ○ | 本matrixのID |
| `description` | ○ | 検査する論点の1行要約 |
| `setup.git` | ○ | Gitのリポジトリを作るかどうか。`false`はGit不在のfixture |
| `setup.generate` | — | 生成する入力。`repo/`と排他。§3.4 |
| `setup.materialize` | — | コピーした入力の名前を、`git init`の前に付け替える。`[{from, to}]`または`[{from, toBytes}]`。§3.1の1.5 |
| `setup.baseCommit` | — | 基準版コミットの作り方。省略時はコミットを作らない |
| `setup.operations` | ○ | 基準版コミットの後に順番に適用する準備の処理。0件でも配列を置く |
| `invocation.runner` | ○ | `bitz`、`consumer`、`migration`、`package`のいずれか |
| `invocation.cwd` | ○ | `repo/`から相対の実行ディレクトリ |
| `invocation.argv` | ○ | 選択した`runner`へ渡す引数列。`bitz`では`bitz`に続く引数。シェルを介さない |
| `invocation.env` | ○ | 追加の環境変数。0件でもキーを置く |
| `invocation.python` | — | `bitz`だけ。起動するCPythonの`<major>.<minor>`。§3.5 |
| `invocation.gitVersion` | — | `bitz`だけ。Gitのシムが返す`<major>.<minor>.<patch>`。§3.5 |
| `expect.status` | — | 結果を返す起動では必須。結果を返さない起動（引数不正、`--help`、`--version`）では省略する |
| `expect.outcome` | — | `consumer`、`migration`、`package`だけで必須。`accepted`、`rejected`、`passed`のいずれか |
| `expect.exitCode` | ○ | 期待する終了コード |
| `expect.stdout` | ○ | `json`、`text`、`markdown`、`none`のいずれか。`none`は結果を返さない起動（終了コード4、`--help`、`--version`）で、`runner: bitz`だけに使う。標準出力と標準エラー出力は`cli-output.json`で比べる |
| `expect.resultFile` | — | 期待するJSON。`stdout: none`では持たない |
| `expect.resultDigest` | — | 生成fixtureの期待結果について、正規JSONのSHA-256。`resultFile`と排他 |
| `expect.textFile` | — | 期待するテキストまたはMarkdown。`stdout: text|markdown`で必須 |
| `expect.reportFileCount` | ○ | 実行後に`.spec/reports/`へ増える件数 |
| `parserChecks` | — | §4.1の内部の構文解析器受入。`path`と`resultFile`を持つ配列 |

`stdout: none`のfixtureは、`expected/cli-output.json`に標準出力と標準エラー出力の期待を置く。キーは次のとおりとする。

| キー | 内容 |
|---|---|
| `stdout` | 標準出力のUTF-8のバイト列との完全一致。空文字列は「何も書かない」を表す |
| `stdoutNonEmptyText` | `true`だけを持つ。標準出力がUTF-8で、空でなく、LFで終わることだけを比べる（文言を契約にしない`--help`。Core実行環境・CLI基盤契約 §5.1） |
| `stdoutVersionLine` | `true`だけを持つ。標準出力が`bitz <major>.<minor>.<patch>`とLFの1行で、`<major>.<minor>`が`doctor`の`core.version`の期待値と一致することを比べる。パッチ部は§4と同じく比べない |
| `stderrLineCount` | 標準エラー出力の行数。0は「何も書かない」を表す |
| `stderrPrefix`、`stderrReasonRequired`、`stderrTerminalControls` | 終了コード4の標準エラー出力の1行の形（結果・診断・終了コード §3） |

`stdout`、`stdoutNonEmptyText`、`stdoutVersionLine`は、どれか1つだけを持つ。

`runner: bitz`はシェルを介さず、§3.5の隔離環境にある検査対象のコンソールスクリプト`bitz`を実行する。
`runner: consumer`と`runner: migration`は、Core配布物のモジュール`bitz.compat`を同じ隔離環境で
`python -m bitz.compat <runner> <argv...>`としてシェルなしで実行する。`runner: package`はCoreの実行体を起動せず、
fixture harnessの参照実装が、検査対象のソースの木構造、ビルド成果物、隔離環境への導入メタデータを検査する。
この3つの`runner`は、Coreの結果の`status`ではなく`outcome`を返す。標準出力は`{"outcome": "<値>"}`のJSON 1件とLFであり、
`expect.resultFile`は同じオブジェクトを持つ。終了コードは`accepted`と`passed`が0、`rejected`が1であり、
それ以外の終了はfixtureのエラーとする。

| `runner` | ケース（`argv[0]`） | 内容 |
|---|---|---|
| `consumer` | `result-shape <path>` | 指定したJSONを[結果・診断・終了コードの仕様 §2](TECH-007.md#2-結果の形)の排他的な外形で判定する |
| `migration` | `MULTI-024`で固定 | 複合ワークスペース化と完全なロールバックの適用、部分的なロールバックの拒否 |
| `package` | `metadata` | 配布物名、`import`パッケージ名、コンソールスクリプト名が`bitz`であり、`requires-python`が3.12以上を許容する |
| `package` | `dependencies` | ランタイム依存が標準ライブラリと、ロックファイルで厳密なバージョンへ固定したYAMLライブラリ1つだけである |

`migration`は、`setup`で適用済みの変更集合が、原子的な複合ワークスペース化（`root`から`multiWorkspace`宣言とメンバー
登録への一括切替え）、または完全なロールバック（複合ワークスペース宣言と修飾参照を残さず単一ワークスペース形式へ戻す）に
なっているかを読取り専用で検証する。修飾参照が1件でも残る部分的なロールバックは`rejected`とする。Core（`bitz.compat`）は
この検証のためにファイルを書き換えない。

`consumer result-shape`は、指定したJSONが次のどちらか一方の外形だけを満たす場合に`accepted`とする。

- 単一ワークスペース外形: 最上位に`workspace`を持ち、`multiWorkspace`と`workspaces`を持たない。
- 複合ワークスペース外形: 最上位に`multiWorkspace`と`workspaces`の両方を持ち、`workspace`を持たない。

両外形の固有キー（`workspace`と、`multiWorkspace`または`workspaces`）を同時に持つ場合、またはどちらの固有キーも
持たない場合は、排他的外形の違反として`rejected`とする。

マニフェストは1つの正確な終了コードと、状態または`outcome`を記録する。範囲、選択肢、条件分岐、`元statusと同じ`、
`成功・非成功`のような入力依存の表現を書かない。
`setup.baseCommit`を持つfixtureは、`--base`を`argv`へ明示する。Coreは既定ブランチとマージベースを
推測しないため、fixtureも推測に依存しない。ただし、`--base`の省略（基準版を`HEAD`とする。`check` §5）そのものを確かめるfixtureは、
matrixの行に省略を明記し、監査が例外としてIDで列挙する（`SINGLE-188-10`）。最初のコミットは`setup.baseCommit`で作り、準備の処理`commit`で代えない。

### 3.1 準備手順の適用順序

harnessは各fixtureを新しい一時ディレクトリへコピーし、次の順で準備手順を適用する。

1. `repo/`の通常ファイルとディレクトリを一時ディレクトリへコピーする。シンボリックリンクはシンボリックリンクとして再作成する。
1.5. `setup.materialize`があれば、配列順に`from`を`to`へ付け替える（`git init`の前。付け替えの後の名前が基準版のコミットに入る）。`repo/`へ直接置けない名前（Unicodeの正規化形だけが異なる名前、NFCで同じ名前になる2つの兄弟の項目。macOSのファイルシステムとGitの既定の設定で、名前が正規化または衝突する）を、ASCIIの名前の入力から作る。`to`はJSONの`\u`エスケープで書く（`\u00e9`はNFC、`e\u0301`はNFD）。`to`の代わりに`toBytes`（付け替えた後のパスのバイト列を16進の小文字の文字列で表したもの。`/`の`2f`はセグメントの区切りとして扱う）を書けば、UTF-8でない名前を作れる。`toBytes`の名前は、ファイルシステムの名前の符号化（Pythonの`sys.getfilesystemencoding()`）がUTF-8の環境で準備し、副作用のスナップショットでもその符号化で比べる。`to`と`toBytes`は排他とする（[ADR-085](../../docs/02.設計書/10_決定記録/ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md)）。`from`が存在しない、または`to`（`toBytes`）が存在すれば準備の誤りとする。この付け替えは、NFCとNFDの名前が共存できる環境（Linux）で行う。`setup.materialize`を使うfixtureはLinux専用で、macOSでは名前が正規化または衝突して準備に失敗するため対象外とする（[ADR-055](../../docs/02.設計書/10_決定記録/ADR-055_Core-1.0の対象OSをPOSIXに限定する.md)。harnessは変えない）。
2. `setup.git: true`なら`git init`し、同一性、時刻、既定ブランチ名をharnessの固定値にする。
3. `setup.baseCommit`があれば、その`paths[]`だけをステージして1コミットを作る。
4. `setup.operations[]`を配列順に適用する。
5. Gitのインデックス、作業ツリー、ファイル種別、ファイルのバイト列がマニフェストどおりであることを確認してから起動を開始する。

`setup`用のGitの値は、既定ブランチ`fixture`、`user.name=Bitz Fixture`、`user.email=fixture@bitz.invalid`、
作成者とコミッターの日時`2000-01-01T00:00:00Z`、`commit.gpgSign=false`、`core.autocrlf=false`、
`core.fileMode=true`に固定する。ホスト側のグローバルまたはシステムのGit設定を読まず、フックを実行しない。
リポジトリのオブジェクトの形式は、`setup.objectFormat`（`sha1`または`sha256`、既定は`sha1`）で指定し、`git init --object-format`に渡す（[ADR-084](../../docs/02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)）。

`setup.git: false`では、`setup.objectFormat`（[ADR-086](../../docs/02.設計書/10_決定記録/ADR-086_複合ワークスペースでUTF-8でないパスの名前の診断の置き場と、設定の候補の扱いを定める.md)）、`baseCommit`、Gitを使う準備の処理（`stage`、`submodule`、`worktree`、`commit`、`branch`、`checkout`、`merge`、`shallow`）、起動の`--base`を禁止する。
起動の`--base`には、`HEAD`のほか、枝の名前と`HEAD~1`のようなリビジョンの式を書ける。式はGitが解決する（[ADR-080](../../docs/02.設計書/10_決定記録/ADR-080_適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える.md)）。
`setup.git: true`かつ`baseCommit`なし、`operations: []`が、コミットのないリポジトリを表す。
`baseCommit`あり、`operations: []`が、クリーンなコミット済みの状態を表す。状態名を別のフィールドで重複指定しない。

### 3.2 準備の処理

各準備の処理は次の閉じた集合とする。全パスは、fixtureの一時リポジトリのルートからの`/`区切りの相対パスであり、
空のパス、絶対パス、`.`、`..`セグメント、NULを禁止する。`source`はfixtureディレクトリからの相対パスで、
`changes/`配下の通常ファイルまたはシンボリックリンクだけを指す。準備の処理はシェルを介さない。シンボリックリンクの
`source`と対象は参照解決せず、リンク文字列そのものをコピー・比較する。

| `op` | 必須フィールド | 事前条件 | 結果 |
|---|---|---|---|
| `create` | `path`, `source` | `path`が存在しない | `source`のファイル種別、バイト列またはリンク文字列、実行ビットを再現する |
| `update` | `path`, `source` | `path`が通常ファイルまたはシンボリックリンクとして存在する | `source`のファイル種別、バイト列またはリンク文字列、実行ビットで置換する |
| `delete` | `path` | `path`がファイル、シンボリックリンク、またはディレクトリとして存在する | シンボリックリンクを参照解決せず対象の木構造だけを削除する |
| `rename` | `from`, `to` | `from`が存在し、`to`が存在しない | ファイル、シンボリックリンク、ディレクトリの木構造を同じファイルシステム内で移動する |
| `stage` | `paths` | `setup.git: true` | 列挙したパスだけに`git add -A -- <paths...>`相当を適用する |
| `submodule` | `path`, `source` | `path`が存在せず`setup.git: true` | `source`ディレクトリの内容を持つ別リポジトリを`path`へ作り、親のインデックスへgitlinkと`.gitmodules`を記録する |
| `worktree` | `path`, `source` | `path`が存在せず`setup.git: true` | `source`ディレクトリの内容だけを持つコミットを作り、`path`を同じリポジトリの別ワークツリーとして追加する |
| `commit` | `message` | `setup.git: true`。インデックスに未解決の衝突がない | インデックスの内容でコミットを作る。空のコミットを許す。マージの途中なら、親の1つ目を`HEAD`、2つ目をマージした枝の先端とするマージコミットを作り、マージの途中を終える |
| `branch` | `name` | `setup.git: true`。`HEAD`のコミットがあり、同じ名前の枝が存在せず、マージの途中でない | `HEAD`のコミットを指す枝を作る。`HEAD`は切り替えない |
| `checkout` | `name` | `setup.git: true`。枝`name`が存在し、クリーンな作業ツリーで、マージの途中でない | `HEAD`を枝`name`へ切り替え、インデックスと作業ツリーをその枝のコミットに合わせる |
| `merge` | `name` | `setup.git: true`。枝`name`が存在してその先端が`HEAD`と同じでも`HEAD`の祖先でもなく、クリーンな作業ツリーで、マージの途中でない | 枝`name`を`HEAD`へ、早送りせず、コミットせずにマージし、マージの途中にする。衝突は準備の誤りとせず、衝突の印を含むファイルを作業ツリーに残す |
| `shallow` | `revisions` | `setup.git: true`。各リビジョンを解決でき、マージの途中でない | 列挙したリビジョンのコミットを、シャロークローンの境界のコミットとしてGitの`shallow`ファイルへ追記する（すでに記録したコミットは重ねない）。オブジェクトは削除しない |

未知のフィールドは禁止する。`paths`は1件以上で重複を禁止し、`.`はリポジトリ全体を明示するときだけ許可する。
`submodule`と`worktree`の`source`だけは`changes/`配下のディレクトリを指し、その中の通常ファイルとシンボリックリンクを再現する。
両方の準備の処理は、harnessが固定した同一性、時刻、ブランチ名を使い、2回の`setup`で同じGit構造とコミットIDを与える
（[ADR-048](../../docs/02.設計書/10_決定記録/ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md)）。
`commit`、`branch`、`checkout`、`merge`、`shallow`も同じとする（[ADR-080](../../docs/02.設計書/10_決定記録/ADR-080_適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える.md)）。
`merge`の後、`commit`の前をマージの途中とする。準備の処理の最後でマージの途中なら、準備の誤りとする。`revisions`は1件以上で重複を禁止する。
マージで衝突したパスは、マージの途中に`update`または`delete`で内容を与えなければ準備の誤りとする（衝突の印のバイト列はGitの版と設定で変わり得るので、
fixtureの入力と期待値に使わない）。クリーンな作業ツリーとは、追跡しているパスのインデックスと作業ツリーが`HEAD`のコミットと同じで、
未追跡のファイル（無視されているファイルを除く）がない状態をいう。`branch`と`checkout`の`name`は、英小文字、数字、`-`だけからなり、英小文字で始まる。
部分クローンの欠けたオブジェクトと、2つ目以降の根となる親のないコミット（`setup.baseCommit`の履歴と別の根から始まる履歴）は準備の処理で作らず、Coreの単体試験で確かめる。
`create`、`update`、`rename`で親ディレクトリがなければharnessが作成する。`delete`後に空になった親ディレクトリは残す。
`rename`と`delete`のGit上の判定はGit自身に委ねるが、期待するインデックス／作業ツリーの状態は、後続の`stage`の有無で一意に決まる。

### 3.3 実成果物との対応

matrixの各行は同名のfixtureディレクトリを1つ持ち、そのディレクトリは`manifest.json`、`repo/`、必要に応じた
`changes/`、およびマニフェストから参照される全`expected/`ファイルを持たなければならない。matrixだけに存在するID、
マニフェストだけに存在するID、参照先がないファイル、マニフェストから参照されない期待ファイルは、適合試験の開始前のエラーとする。

期待結果のフィールドと診断が後続の規範修正で変わる場合も、選択的な期待値を置いてはならない。
当該fixtureを未確定のまま実行対象へ入れず、契約確定と同じ変更で唯一の期待ファイルを追加する。

### 3.4 生成入力

リソース上限の境界のように、入力の木構造をバージョン管理できない大きさになるfixtureは、`repo/`の代わりに
`setup.generate`を持つ。`setup.generate`は、`dataset`（fixtureディレクトリ相対のデータセットのマニフェスト）と
`treeDigest`（生成した木構造の期待するハッシュ値）を必須とし、未知のフィールドを禁止する。harnessは§3.1の準備手順より前に、
データセットのマニフェストから入力の木構造を決定論的に生成し、ハッシュ値が一致しなければfixtureのエラーとする。

木構造のハッシュ値は、生成した木構造の全ファイルをパス昇順に並べ、`<repository root相対path>`、NUL、
`<内容のbyte長を8 byte big endianで表した値>`、`<内容>`を連結したバイト列のSHA-256とし、`sha256:`を前置した
小文字16進64桁とする。生成器は同じバイト列をファイルシステムへ書かずに流せるものとし、ハッシュ値の照合へ実体化を要求しない。

生成fixtureは、期待結果と副作用の期待値も同じデータセットのマニフェストから導き、`expect.resultDigest`（期待結果の
正規JSONのSHA-256）と副作用の`stateDigest`で固定する。`expect.resultFile`と`resultDigest`は排他とし、
生成物を期待ファイルとしてバージョン管理しない。レビューの対象は生成器とデータセットのマニフェストとする。

データセットのマニフェストは、上限を超える1つの次元と、その他の次元を通常規模へ保つベースラインだけを持つ。
生成器はfixture harness側の参照実装であり、Coreの実装ではない。Step 0Bの既定の検証は、同じデータセットのマニフェストを
一定比率で縮小した規模の設定で生成器の決定論と次元の計数を照合し、実寸の生成と木構造のハッシュ値の照合は
独立した`scale`の検証（`uv run fixtures/core/validate_scale.py`）で行う。

上限の境界の判定は、`limits`で小さい上限を設定したfixtureで固定する。絶対上限の値は、`limits`を宣言した設定に対する`doctor`の結果で固定する。
実寸の上限のfixture（`MULTI-020-*`、`MULTI-021-*`、`MULTI-041-*`）と`scale`の検証は、手動で実行する検証とし、`steps.json`のStepに含めない。
Gate A、Gate B、CIの認定は、これらを対象にせず、記録を必要としない。Gate Cの最終の集約の前に、確定したコミットで1回実行し、結果を認定記録に残す
（[ADR-076](../../docs/02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)）。

### 3.5 検査対象と実行環境

harnessは、検査対象のCoreをソースディレクトリまたはwheelとしてCLI引数で受け取り、マニフェストへ書かない。
要求されるCPythonのマイナーバージョンごとに、`uv`でリポジトリ、`HOME`、`XDG_CACHE_HOME`、`TMPDIR`のいずれとも別の
ディレクトリへ環境を作り、候補とロック済みの依存だけを導入する。環境構築は準備手順より前に行い、§5の副作用比較へ含めない。

`invocation.python`を指定したfixtureは、そのマイナーバージョンのCPythonで作った環境を使う。該当するCPythonを用意できなければ
fixtureのエラーとし、スキップしない。省略したfixtureは基準環境のCPythonを使う。

`invocation.gitVersion`を指定したfixtureでは、harnessは起動専用の空ディレクトリへ実行可能な`git`のシムを置き、
そのディレクトリを起動環境の`PATH`の先頭へ加える。シムは、`argv`が`--version`だけのとき`git version <gitVersion>`と
LFを標準出力へ書いて終了0とし、それ以外の`argv`はシムの作成時に解決した実際のGitへ変更せず渡す。§3.1の準備手順は
シムを使わない。`gitVersion`と`env.PATH`は同時に指定しない。Coreのバージョン判定は
[Core実行環境・CLI基盤契約 §4](TECH-013.md#4-git)に従う。

## 4. 共通正規化器

比較の前に、実際の結果と期待するJSONの双方へ同じ正規化器を適用する。除外するのは次だけとする。

- `durationMs`（最上位、`workspaces[]`、`commands[]`のすべて）
- レポートのファイル名に含まれる生成時刻と連番
- GitのコミットID。`revision.base`と`revision.commit`は、fixtureのリポジトリのオブジェクトの形式（`setup.objectFormat`）に応じた40桁（`sha1`）または64桁（`sha256`）の
  小文字16進であることだけを検査し、期待値には同じ桁数の`0`を置く（[ADR-085](../../docs/02.設計書/10_決定記録/ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md)）
- `core.version`のパッチ部（`--version`の出力のパッチ部も同じく比べない。§3の`stdoutVersionLine`）
- 実行環境に依存するプロセス出力の抜粋

除外するフィールドをfixtureごとに追加してはならない。上記以外のフィールド、値、配列順、`null`と空配列の区別、
キーの有無はすべて構造比較する。コンテキストのハッシュ値は除外せず、期待値との完全一致を要求する。

テキストの比較はUTF-8のバイト列の完全一致とする。ただし、実際の出力と期待するテキストの双方について、ASCII正規表現
`\([0-9]+ms\)`に一致する所要時間のトークンだけを`(<duration>ms)`へ置換する。行全体やトークン前後の空白、
状態、スコープ、件数は除外しない。一致するトークンが1行に複数あればすべて置換する。

コンテキストのハッシュ値のfixtureは、ハッシュ値の材料の正規JSONを、UTF-8・BOMなし・末尾改行なしのバイト列として
`expected/context.canonical.json`へ置き、そのバイト列から計算した小文字16進64桁の値を`sha256:`付きで
期待結果へ記録する。harnessは、正規JSONのバイト一致とハッシュ値の文字列の一致を別々に検査する。
単一ワークスペースのgoldenは`SINGLE-042`、複合ワークスペースのgoldenは`MULTI-002-01`が所有する。両fixtureは、マニフェストから個別に
再構築した隔離済みコピーを2つ実行し、正規JSONとハッシュ値が各回でバイト一致することも検査する。ロケール、入力ファイルの作成順、キャッシュの有無を
一度に混ぜず、個別の再現性試験として同じgolden値へ一致させる。

### 4.1 内部の構文解析器受入

`context`の公開結果には、意味中間表現の`source`や`raw`を追加しない。matrixが要求する
完全な意味中間表現の比較は、同じfixture入力を使う内部の構文解析器受入として行う。公開する起動では従来どおり
結果JSONとコンテキストのハッシュ値を比較し、内部比較の成功で公開結果の比較を代用しない。

`parserChecks`を持つマニフェストは、次のオブジェクトを1件以上列挙する。未知のフィールドを禁止する。

- `path`: `setup`後のリポジトリのルート相対の文書パス。通常ファイルに限定する。
- `resultFile`: `expected/`配下の、完全な意味中間表現の期待するJSON。各項目は異なる入力パスと期待ファイルを持つ。

期待するJSONは、文書が所有する全規範文の意味中間表現のオブジェクト配列とし、`source`の行、列、ID順で保持する。
フィールドは[EARS-AI仕様 §6](TECH-014.md#6-意味中間表現)に従う。
`source.path`は入力パス、位置はフロントマターを含む元ファイルのUnicodeコードポイント単位の1始まりとする。
`source.column`は規範文IDの開始角括弧を指す。`raw`はリストマーカーを含む候補行全体で、改行を含めない。
`source`、`raw`、`unknownExtensions`を含む全フィールド、値、配列順、`null`と省略を比較し、正規化器で除外しない。

Step 0Bでは、固定した入力・完全な意味中間表現の期待値の整合と検証器の改変検出だけを確認する。
Step 2のGate Bでは、実装側のテストアダプターが実際の走査器／構文解析器を同じ`setup`済みの入力へ適用し、
得られた全部の意味中間表現を完全に比較する。公開するCLIオプション、公開する`runner`、製品の出力フィールドは追加しない。
アダプターが存在しない場合は未受入とし、fixture側の参照計算を実装の代わりに呼んで合格にしてはならない。
内部の構文解析器の呼出しにも§5の読取り専用の副作用条件を適用する。該当する`context`機能のGate Bでは、別途その公開結果を比較する。

## 5. 副作用の検査

全fixtureは、実行前後でGitの状態とファイルシステムのマニフェストを比較する。

- `--report`なしでは、成功・非成功にかかわらず、ファイル生成、既存レポートの更新、ワークスペース内外へのCoreの書込みを0件とする。
- `--report`指定時は、`check`と`verify`だけが規定の場所へ1件を排他的に作成する。
- 引数不正、`context`、`doctor`は、`--report`の指定の有無にかかわらずレポートを作らない。
- Coreは`.spec/`、コード、テストを変更しない。

全fixtureの副作用の期待値は、実行前の観測値を正規JSONのSHA-256（`stateDigest`）で固定する（[ADR-094](../../docs/02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）。
`read-only`では実行前後の観測値が同じハッシュ値になることを要求し、`explicit-report`では実行前の観測値を基準に新規レポート以外の既存パスがすべて不変であることを要求する。

ファイルシステムのマニフェストは、入れ子を含むすべての`.git`ディレクトリと、別ワークツリーの`.git`ファイルを除外する。
Gitのメタデータそのものは比較対象ではなく、作業ツリーのファイルと親リポジトリの状態・インデックスで観測する。

harnessは、fixtureごとにリポジトリとは別の空ディレクトリを`HOME`、`XDG_CACHE_HOME`、`TMPDIR`として割り当て、その3つの木構造も
実行前後で比較する。Coreが暗黙に永続キャッシュ、索引、ロックファイル、作業用ディレクトリを作れば、fixture失敗とする。
明示したレポートの原子的な作成に使う一時ファイルは、規定のレポートディレクトリ内だけに許し、操作終了時には残存0件とする。
`verify`のCore副作用fixtureは、ファイルを書かない固定のテストコマンドを使い、テストプロセス自身の副作用と分離する。
ただし、テスト割当ての実行の順を観測するfixtureに限り、テストのプロセスが`TMPDIR`の中に一時ファイルを作り、操作が終わるまでに
テストのプロセス自身で消すことを許す。実行の前後の`TMPDIR`の比較は変えないので、起動しなかったテストのプロセスによる消し忘れは副作用の差として検出する。

> 分割案内: §6（最小matrix: 単一ワークスペース）および §7（最小matrix: 複合ワークスペース）は [TECH-011](TECH-011.md) に収録している。

## 8. 性能fixture

性能は適合fixtureとは別に、[品質属性と安全境界 §4](TECH-003.md#4-性能予算)の
基準fixtureと環境マニフェストで測定する。測定条件は、クリーンな作業ツリー、マニフェストに固定したストレージの種類（`storageClass`）、
ネットワークなし、`--report`なし、JSON出力、Coreの永続キャッシュなし、OSのファイルキャッシュを1回暖機した後の5回の中央値とする。
WSL2では、仮想ディスクを、ゲストから観測できない物理SSDとして推定しない。
性能fixtureはmatrixへ含めず、回帰検査として独立に運用する。

基準入力は、リポジトリのルートの[`fixtures/core/performance`](../../fixtures/core/performance/README.md)に置く。バージョン管理した
データセットのマニフェスト、生成器のバージョン、期待する木構造のハッシュ値の3つが一致した生成した木構造だけを測定へ使用する。単一ワークスペースは
300 SPEC／1,000規範文／5,000関係、複合ワークスペースは20ワークスペース／1,000 SPEC／20,000関係とする。
測定するケース、固定したSLO、基準となる環境、観測結果のフィールドは、同じディレクトリのJSONを正とする。基準の比較キーと
一致しない実行は`not_comparable`であり、性能ゲートの成功または失敗へ数えない。

人間による完了時間、仕様記述時間、レビュー時間、欠陥検出数は、
[`fixtures/core/comparison`](../../fixtures/core/comparison/README.md)のプロトコル、5件の比較タスク、非公開の正解表で
任意に測定できる。この測定はCoreのプロセスの実時間またはメモリの結果へ混ぜず、Core 1.0のGate Cまたは
リリースの条件にしない。有効な結果を取得するまでは、人の生産性に対する優位性を主張しない
（[ADR-058](../../docs/02.設計書/10_決定記録/ADR-058_Gate-Cから比較タスクの実測を外す.md)）。

`limit + 1`の絶対上限のfixtureは性能SLOの対象ではなく、安全な停止だけを検査する。
