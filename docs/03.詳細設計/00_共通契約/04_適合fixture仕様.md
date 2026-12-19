# 適合fixture仕様

## 1. 本書の範囲

本書はCore 1.0の適合試験の正本である。fixtureの配置、マニフェスト、共通の正規化器（normalizer）、比較の規則、
最小matrixを所有する。各fixtureが期待する動作の根拠は、当該契約を所有する仕様が定義し、
本書はそれを再定義しない。

Core 1.0の実装の受入れは、バージョン管理した本matrixの全fixtureが通過することを条件とする。
matrixは最小集合であり、実装は追加のfixtureを持ってもよいが、本matrixの行を削除・緩和できない。

`MULTI-*`の由来は[提案23 §8](../../04.提案資料/23_複合workspace残存P2裁定案.md#8-f-適合fixtureと期待matrix)、
`SINGLE-*`の由来は[提案24](../../04.提案資料/24_Core-1.0実装着手方針.md)である。提案資料は検討の履歴であり、
適合条件の正本は本書とする。

### 1.1 matrixとfixtureの変更

Gate Aの認定後にmatrixの行、またはfixtureの入力、期待値、副作用の期待値を変更する場合は、変更を次の4種類に分け、
種類ごとの条件を満たす。判断の理由は
[ADR-051](../../02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)に記録する。

| 種類 | 対象 | 条件 |
|---|---|---|
| 追加 | matrixの行、またはfixtureの新設 | 期待する動作の根拠となる規範文を示す |
| 期待値の訂正 | 期待結果、期待するテキスト、副作用の期待値、構文解析器の期待値が規範文と食い違うもの | 規範文に合わせる。規範文自体を直す必要があれば先に規範文を変更し、決定に関わる場合はADRを起こす。人間の管理者の承認を要する |
| 削除・緩和 | 到達できない条件、規範文どうしの矛盾 | 規範文の側で裁定し、根拠を規範文へ注記する。人間の管理者の承認を要する |
| 非意味的な変更 | 名前、形式、検証基盤の整備で、入力と期待する動作が変わらないもの | 監査が通過する |

診断の`summary`、`suggestedAction`など、規範文が文字列を1つに定めないCoreの出力文言は、[表記規則](../../表記規則.md) §3.5を根拠とする。
§3.5に反する文言を固定した期待値を、§3.5に合う文言へ変えることは期待値の訂正にあたり、変更後の文字列は人間の管理者が承認したものを固定する
（[ADR-062](../../02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)）。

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
4. 診断レジストリ（`05_診断レジストリ.md`）の条件や意味が変わる場合は、診断の網羅表（`fixtures/core/conformance/diagnostic-coverage.json`）を再度レビューして更新する（[ADR-094](../../02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）。
5. Gate Bが`Passed`になったStepの完了条件に含まれるfixtureを変更した場合は、そのStepのGate Bを判定し直す。

### 1.2 Core 1.1 の書込み操作の追加試験

[書込み操作](../03_操作仕様/05_書込み操作.md) の初期試験は
[書込み用ベクトル](../../../fixtures/core/write/vectors.json) に置く。変更には §1.1 を適用する。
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

[補助操作 §1〜4](../03_操作仕様/06_verifyの補助操作.md) の試験は `fixtures/core/verify_aux/` で管理する。
Gate A では基盤の単体試験で入力・期待値を監査する。Gate B Step 5 では通常実行と補助操作について、
同じテスト割当てに対する起動履歴、状態、終了コードと保存の有無を実際の CLI で照合する。

### 1.4 同一対象の一部の割当てを起動前に遮断する試験

[通常の verify §6・8](../03_操作仕様/03_verify.md) と [補助操作 §3](../03_操作仕様/06_verifyの補助操作.md) に基づく。
§1.3 と同じ試験基盤で、同一対象の一部遮断と残りの成功・失敗・障害、全遮断、複数対象での共有、
複合構成の所有者、事前表示・選択実行を照合する。対象の参照、コマンドの実体、遮断の診断数、
起動履歴、状態と終了コードを区別して検査する。

### 1.5 拡張用ディレクトリと文書索引

`fixtures/core/index/` の追加試験を Gate A の試験基盤で監査し、Gate B Step 5 の両クローンの CLI で実行する。
予約候補3か所は実ディレクトリ・同名ファイル・リンク・類似名を区別し、許可外の変更を見逃さない。
索引は単独・複合の所有者、参照、状態、原文、拡張値、テスト対応、空と失敗の区別、無変更を照合する。

### 1.6 Core 1.1.0 の Gate C

[ADR-105](../../02.設計書/10_決定記録/ADR-105_Core-1.1の採用範囲と公開前の受入条件を定める.md) に従い、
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
契約の正本である公開結果とフロントマターのスキーマは[`docs/03.詳細設計/schemas/`](../schemas/)に置き、
fixtureは参照するだけで写しを持たない（[ADR-050](../../02.設計書/10_決定記録/ADR-050_契約スキーマの正本を詳細設計へ置く.md)）。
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
| `consumer` | `result-shape <path>` | 指定したJSONを[結果・診断・終了コードの仕様 §2](01_結果・診断・終了コード.md#2-結果の形)の排他的な外形で判定する |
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
1.5. `setup.materialize`があれば、配列順に`from`を`to`へ付け替える（`git init`の前。付け替えの後の名前が基準版のコミットに入る）。`repo/`へ直接置けない名前（Unicodeの正規化形だけが異なる名前、NFCで同じ名前になる2つの兄弟の項目。macOSのファイルシステムとGitの既定の設定で、名前が正規化または衝突する）を、ASCIIの名前の入力から作る。`to`はJSONの`\u`エスケープで書く（`\u00e9`はNFC、`e\u0301`はNFD）。`to`の代わりに`toBytes`（付け替えた後のパスのバイト列を16進の小文字の文字列で表したもの。`/`の`2f`はセグメントの区切りとして扱う）を書けば、UTF-8でない名前を作れる。`toBytes`の名前は、ファイルシステムの名前の符号化（Pythonの`sys.getfilesystemencoding()`）がUTF-8の環境で準備し、副作用のスナップショットでもその符号化で比べる。`to`と`toBytes`は排他とする（[ADR-085](../../02.設計書/10_決定記録/ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md)）。`from`が存在しない、または`to`（`toBytes`）が存在すれば準備の誤りとする。この付け替えは、NFCとNFDの名前が共存できる環境（Linux）で行う。`setup.materialize`を使うfixtureはLinux専用で、macOSでは名前が正規化または衝突して準備に失敗するため対象外とする（[ADR-055](../../02.設計書/10_決定記録/ADR-055_Core-1.0の対象OSをPOSIXに限定する.md)。harnessは変えない）。
2. `setup.git: true`なら`git init`し、同一性、時刻、既定ブランチ名をharnessの固定値にする。
3. `setup.baseCommit`があれば、その`paths[]`だけをステージして1コミットを作る。
4. `setup.operations[]`を配列順に適用する。
5. Gitのインデックス、作業ツリー、ファイル種別、ファイルのバイト列がマニフェストどおりであることを確認してから起動を開始する。

`setup`用のGitの値は、既定ブランチ`fixture`、`user.name=Bitz Fixture`、`user.email=fixture@bitz.invalid`、
作成者とコミッターの日時`2000-01-01T00:00:00Z`、`commit.gpgSign=false`、`core.autocrlf=false`、
`core.fileMode=true`に固定する。ホスト側のグローバルまたはシステムのGit設定を読まず、フックを実行しない。
リポジトリのオブジェクトの形式は、`setup.objectFormat`（`sha1`または`sha256`、既定は`sha1`）で指定し、`git init --object-format`に渡す（[ADR-084](../../02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)）。

`setup.git: false`では、`setup.objectFormat`（[ADR-086](../../02.設計書/10_決定記録/ADR-086_複合ワークスペースでUTF-8でないパスの名前の診断の置き場と、設定の候補の扱いを定める.md)）、`baseCommit`、Gitを使う準備の処理（`stage`、`submodule`、`worktree`、`commit`、`branch`、`checkout`、`merge`、`shallow`）、起動の`--base`を禁止する。
起動の`--base`には、`HEAD`のほか、枝の名前と`HEAD~1`のようなリビジョンの式を書ける。式はGitが解決する（[ADR-080](../../02.設計書/10_決定記録/ADR-080_適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える.md)）。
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
（[ADR-048](../../02.設計書/10_決定記録/ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md)）。
`commit`、`branch`、`checkout`、`merge`、`shallow`も同じとする（[ADR-080](../../02.設計書/10_決定記録/ADR-080_適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える.md)）。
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
（[ADR-076](../../02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)）。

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
[Core実行環境・CLI基盤契約 §4](06_Core実行環境・CLI基盤契約.md#4-git)に従う。

## 4. 共通正規化器

比較の前に、実際の結果と期待するJSONの双方へ同じ正規化器を適用する。除外するのは次だけとする。

- `durationMs`（最上位、`workspaces[]`、`commands[]`のすべて）
- レポートのファイル名に含まれる生成時刻と連番
- GitのコミットID。`revision.base`と`revision.commit`は、fixtureのリポジトリのオブジェクトの形式（`setup.objectFormat`）に応じた40桁（`sha1`）または64桁（`sha256`）の
  小文字16進であることだけを検査し、期待値には同じ桁数の`0`を置く（[ADR-085](../../02.設計書/10_決定記録/ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md)）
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
フィールドは[EARS-AI仕様 §6](../01_EARS-AI/01_EARS-AI言語・意味中間表現仕様.md#6-意味中間表現)に従う。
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

全fixtureの副作用の期待値は、実行前の観測値を正規JSONのSHA-256（`stateDigest`）で固定する（[ADR-094](../../02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）。
`read-only`では実行前後の観測値が同じハッシュ値になることを要求し、`explicit-report`では実行前の観測値を基準に新規レポート以外の既存パスがすべて不変であることを要求する。

ファイルシステムのマニフェストは、入れ子を含むすべての`.git`ディレクトリと、別ワークツリーの`.git`ファイルを除外する。
Gitのメタデータそのものは比較対象ではなく、作業ツリーのファイルと親リポジトリの状態・インデックスで観測する。

harnessは、fixtureごとにリポジトリとは別の空ディレクトリを`HOME`、`XDG_CACHE_HOME`、`TMPDIR`として割り当て、その3つの木構造も
実行前後で比較する。Coreが暗黙に永続キャッシュ、索引、ロックファイル、作業用ディレクトリを作れば、fixture失敗とする。
明示したレポートの原子的な作成に使う一時ファイルは、規定のレポートディレクトリ内だけに許し、操作終了時には残存0件とする。
`verify`のCore副作用fixtureは、ファイルを書かない固定のテストコマンドを使い、テストプロセス自身の副作用と分離する。
ただし、テスト割当ての実行の順を観測するfixtureに限り、テストのプロセスが`TMPDIR`の中に一時ファイルを作り、操作が終わるまでに
テストのプロセス自身で消すことを許す。実行の前後の`TMPDIR`の比較は変えないので、起動しなかったテストのプロセスによる消し忘れは副作用の差として検出する。

## 6. 最小matrix: 単一ワークスペース

### 6.1 導入と設定

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-001` | 最小の`bitz.yaml`だけのワークスペース | doctor | passed／0 | `core`、`checks[]`、レポート0件 |
| `SINGLE-002` | `.spec/bitz.yaml`不在 | doctor | blocked／2 | `SPEC-DOCTOR-WORKSPACE-001`、最小設定の`suggestedAction` |
| `SINGLE-003` | `schemaVersion`が未知のメジャーバージョン | check | blocked／2 | `SPEC-CONFIG-SCHEMA-001`、索引を作らない |
| `SINGLE-004-01` | 設定フィールドの型不正 | check | error／3 | `SPEC-CONFIG-SCHEMA-001`、`source.key` |
| `SINGLE-004-02` | 設定の必須キーの欠如 | check | error／3 | `SPEC-CONFIG-SCHEMA-001`、`source.key` |
| `SINGLE-005-01` | 未知の標準キー | check | passed_with_warnings／0 | `SPEC-CONFIG-UNKNOWN-001`だけ。値を変更しない |
| `SINGLE-005-02` | 予約キー`profiles` | check | passed_with_warnings／0 | `SPEC-CONFIG-UNKNOWN-001`だけ。値を変更しない |
| `SINGLE-006-01` | 解決できないコマンドの実行ファイル | doctor | blocked／2 | `SPEC-DOCTOR-COMMAND-001` |
| `SINGLE-006-02` | 解決できないコマンドの`cwd` | doctor | blocked／2 | `SPEC-DOCTOR-COMMAND-001` |
| `SINGLE-160` | 最小の`bitz.yaml`のワークスペース。`doctor --plugin bitz-sdd --plugin-version 1.2.0 --require-core-api ^1.0 --require-capability context.v1 --require-capability check.v1` | doctor | passed／0 | 検査項目`core`の直後に`plugin`、`capability`（ともに`passed`）。診断なし。ほかの検査項目と状態は`SINGLE-001`と同じ（ADR-061） |
| `SINGLE-161` | `SINGLE-160`と同じ入力で`--require-core-api >=1.1` | doctor | blocked／2 | `SPEC-DOCTOR-API-001`の1件（発生元は`{kind: environment, component: plugin, identifier: bitz-sdd}`、`evidence`は`{"coreApi": "1.0", "required": ">=1.1"}`）。`plugin`は`blocked`、要求した対応機能は公開しているので`capability`は`passed` |
| `SINGLE-162` | `SINGLE-160`と同じ入力で`--require-capability context.v2 --require-capability check.v1` | doctor | blocked／2 | `SPEC-DOCTOR-CAPABILITY-001`の1件（`evidence`は`{"missing": ["context.v2"]}`）。`capability`は`blocked`、Core APIは範囲を満たすので`plugin`は`passed` |
| `SINGLE-163` | `--plugin bitz-sdd --require-capability context.v1`だけ（`--plugin-version`と`--require-core-api`がない） | doctor | failed／1 | `SPEC-DOCTOR-PLUGIN-001`の1件（`evidence`は`{"missing": ["--plugin-version", "--require-core-api"]}`）。`plugin`は`failed`、`capability`は置かない（検査2と検査3は行わない） |
| `SINGLE-164-01` | `--require-core-api ~1.0`（ほかの要求は正しい） | doctor | 結果なし／4 | npm形式の範囲は字句の不一致。標準出力に結果なし、レポートなし |
| `SINGLE-164-02` | `--plugin Bitz-SDD` | doctor | 結果なし／4 | プラグインIDの大文字は字句の不一致 |
| `SINGLE-164-03` | `--require-capability context.v0` | doctor | 結果なし／4 | 対応機能名のバージョンは1以上 |
| `SINGLE-164-04` | `--plugin-version 1.0` | doctor | 結果なし／4 | SemVerは`MAJOR.MINOR.PATCH` |
| `SINGLE-164-05` | `--require-core-api ^1.0.0` | doctor | 結果なし／4 | 範囲にパッチバージョンは使えない |
| `SINGLE-164-06` | `--require-core-api ">=1.0  <2.0"`（比較子の間が空白2文字） | doctor | 結果なし／4 | 区切りは空白1文字 |
| `SINGLE-164-07` | `--plugin-version v1.2.0` | doctor | 結果なし／4 | 接頭辞`v`は字句の不一致 |
| `SINGLE-164-08` | `--plugin`に65文字のID | doctor | 結果なし／4 | プラグインIDは64文字以下 |

### 6.2 EARS-AIと文書

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-007` | `approved`のREQにおけるタグの順序不正 | check | failed／1 | `EAI-CORE-SYNTAX-001`、行・列 |
| `SINGLE-008` | 同じ違反を`draft`で持つ | check | passed_with_warnings／0 | 同じコードが`warning`へ降格 |
| `SINGLE-009-01` | 桁不足ID | check | failed／1 | `EAI-CORE-ID-001`。本文として見逃さない |
| `SINGLE-009-02` | 未知接頭辞ID | check | failed／1 | `EAI-CORE-ID-001`。本文として見逃さない |
| `SINGLE-009-03` | 3階層ID | check | failed／1 | `EAI-CORE-ID-001`。本文として見逃さない |
| `SINGLE-010-01` | GFMのチェックボックス | check | passed／0 | 候補抽出の走査器が誤検出しない |
| `SINGLE-010-02` | コードスパン内の角括弧 | check | passed／0 | 候補抽出の走査器が誤検出しない |
| `SINGLE-011` | 規範文ID重複 | check | failed／1 | `draft`でも`EAI-CORE-ID-002` |
| `SINGLE-012-01` | 未閉鎖のタグ | check | failed／1 | `EAI-CORE-SYNTAX-004` |
| `SINGLE-012-02` | 未閉鎖のコードスパン | check | failed／1 | `EAI-CORE-SYNTAX-005` |
| `SINGLE-012-03` | 句点欠落 | check | failed／1 | `EAI-CORE-SYNTAX-006` |
| `SINGLE-013` | 未知の名前空間の拡張タグ | check | passed_with_warnings／0 | `EAI-EXT-UNKNOWN-001`、解析を継続 |
| `SINGLE-014` | ファイル名のIDとフロントマターの`id`の不一致 | check | failed／1 | `SPEC-FILE-NAME-001` |
| `SINGLE-015` | 文書ID重複 | check | failed／1 | `SPEC-ID-DUPLICATE-001`。新IDを提案しない |
| `SINGLE-016` | `approved`のREQに妥当な規範文が0件 | check | failed／1 | `SPEC-REQ-STATEMENT-001` |
| `SINGLE-017-01` | H1不一致 | check | failed／1 | `SPEC-STYLE-H1-001` |
| `SINGLE-017-02` | REQ必須H2欠落 | check | failed／1 | `SPEC-STYLE-SECTION-001` |
| `SINGLE-017-03` | ADR内の規範文 | check | failed／1 | `SPEC-STYLE-PLACEMENT-001` |
| `SINGLE-018-01` | H2順序違い | check | passed／0 | スタイルの診断を返さない |
| `SINGLE-018-02` | 空の任意節 | check | passed／0 | スタイルの診断を返さない |
| `SINGLE-018-03` | 疑似節 | check | passed／0 | スタイルの診断を返さない |
| `SINGLE-019` | UTF-8として復号できないファイル | check | failed／1 | `SPEC-INPUT-READ-001`、置換文字で継続しない |

### 6.3 関係とトレース

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-020` | 強い関係の参照先が不在 | check | failed／1 | `SPEC-RELATION-MISSING-001`だけ |
| `SINGLE-021` | 参照元／参照先の型不適合 | check | failed／1 | `CTX-RELATION-TYPE-001`。1エッジにつき主診断1件 |
| `SINGLE-022-01` | `requires`の禁止循環 | check | failed／1 | `CTX-CYCLE-001` |
| `SINGLE-022-02` | `refines`の禁止循環 | check | failed／1 | `CTX-CYCLE-001` |
| `SINGLE-022-03` | `related`の循環 | check | passed／0 | `CTX-CYCLE-001`を返さない |
| `SINGLE-023` | 旧`refs` | check | failed／1 | `SPEC-RELATION-LEGACY-001`。自動変換しない |
| `SINGLE-024` | `approved`文書の`implements`のパスが不在 | check | failed／1 | `SPEC-PATH-INVALID-001` |
| `SINGLE-025` | `draft`文書の未作成予定のパス | check | passed_with_warnings／0 | 同じコードが`warning` |
| `SINGLE-026` | 存在しない規範文への`covers` | check | failed／1 | `SPEC-TEST-COVERAGE-001` |
| `SINGLE-133` | 同じ`relations.requires`内に参照先の不在が2件 | check | failed／1 | `SPEC-RELATION-MISSING-001`が2件、`evidence`だけで区別できる |

### 6.4 基準版

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-027` | 禁止状態遷移 | check --base | failed／1 | `SPEC-STATE-TRANSITION-001` |
| `SINGLE-028` | 基準版に存在しない新規文書 | check --base | passed／0 | 現在値の語彙だけを検査 |
| `SINGLE-029` | 管理済みSPECの削除 | check --base | failed／1 | `SPEC-STATE-TRANSITION-001` |
| `SINGLE-030` | パスだけの変更 | check --base | passed／0 | `rename`として同一文書 |
| `SINGLE-031` | `approved`のREQの意味変更で状態を戻さない | check --base | failed／1 | `SPEC-SAFETY-APPROVED-001` |
| `SINGLE-158` | 基準版の`approved`のREQ 2件（REQ-001、REQ-002）。作業ツリーでREQ-001の`title`と見出しを変えて状態は`approved`のままにし、REQ-002を削除する。ワークスペースのルートはリポジトリのルートで、下位のディレクトリ`docs`で実行する | check --full --base | failed／1 | `scope: full`、`workspace`は`root`（`.`）、`checkedDocumentCount`は1（現在版に残るREQ-001。削除したREQ-002は数えない）、`checkedStatementCount`は1。診断は`REQ-001`の`SPEC-SAFETY-APPROVED-001`（`source.key`は`title`）と`REQ-002`の`SPEC-STATE-TRANSITION-001`（管理済みの仕様文書の削除）の2件で、ルートで実行した場合と同じ。基準版の一覧は現在のディレクトリによらずワークスペースのルートを基準に求める（`check` §5）。引数なしの`check`が削除した文書を`selection.targetDocumentCount`に数えることは、この群の追加の後に`check` §9へ明記した（実装の確認事項C28）。この群は`--full`だけを固定し、引数なしを使わない |
| `SINGLE-032-01` | `implements`だけの変更 | check --base | passed／0 | 保護対象外 |
| `SINGLE-032-02` | `tests`だけの変更 | check --base | passed／0 | 保護対象外 |
| `SINGLE-032-03` | `related`だけの変更 | check --base | passed／0 | 保護対象外 |
| `SINGLE-032-04` | `x-`拡張フィールドだけの変更 | check --base | passed／0 | 保護対象外 |
| `SINGLE-032-05` | 説明文だけの変更 | check --base | passed／0 | 保護対象外 |
| `SINGLE-033` | 強い関係の参照先の変更（`approved`のTECHの説明文だけを変える） | check --base | passed_with_warnings／0 | `SPEC-IMPACT-OUTDATED-001` |
| `SINGLE-034` | 明示TASKの`src/`と`src2/` | check TASK-ID | failed／1 | `SPEC-TASK-BOUNDARY-001`、セグメント境界 |
| `SINGLE-035-01` | 引数なしの`check`でTASKが選ばれる | check | passed／0 | 境界未実施を`warning`にしない |
| `SINGLE-035-02` | `check --full`でTASKが選ばれる | check --full | passed／0 | 境界未実施を`warning`にしない |
| `SINGLE-036` | 解決できない`--base` | check | 結果なし／4 | 標準出力結果なし、レポートなし |
| `SINGLE-037` | Git不在時の引数なしの`check` | check | passed_with_warnings／0 | `SPEC-GIT-DEGRADED-001`、失われる保証を明示 |
| `SINGLE-038` | Git不在時の明示TASKの`check` | check TASK-ID | blocked／2 | `SPEC-TASK-BOUNDARY-002` |
| `SINGLE-039` | コミットのないリポジトリ | check | passed／0 | 全体検査、`revision: null` |
| `SINGLE-040` | 変更集合が空 | check | passed／0 | `selection`の3件数、実装前検査の代用にしない |
| `SINGLE-041` | どの逆索引にも該当しないコードまたはテストの変更 | check | passed／0 | 診断なし、件数だけ残す |

### 6.5 `context`とコンテキストのハッシュ値

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-042` | 固定入力の完全解決 | context | passed／0 | 正規JSONのバイト列と期待するハッシュ値が完全一致、2回の実行でも一致 |
| `SINGLE-043-01` | 固定起点を`--detail`付きで解決 | context --detail | passed／0 | `SINGLE-042`とハッシュ値、`resolution`が一致 |
| `SINGLE-043-02` | 固定起点を`--expand`付きで解決 | context --expand | passed／0 | `SINGLE-042`とハッシュ値、`resolution`が一致 |
| `SINGLE-044-01` | 本文の空行数だけを変更 | context | passed／0 | ハッシュ値が変化する |
| `SINGLE-044-02` | 表の桁揃えだけを変更 | context | passed／0 | ハッシュ値が変化する |
| `SINGLE-045` | `x-`拡張フィールドだけを変更 | context | passed／0 | ハッシュ値が変化しない |
| `SINGLE-046` | ハッシュ値が不一致の`--expect-digest` | context | blocked／2 | `CTX-STALE-001` |
| `SINGLE-047` | 解決集合外の`--expand` | context | failed／1 | `CTX-PROJECTION-001`、依存へ追加しない |
| `SINGLE-048-01` | 完全閉包が文書数上限超過 | context | blocked／2 | `CTX-LIMIT-001`、部分的なコンテキスト一式を返さない |
| `SINGLE-048-02` | 完全閉包がバイト上限超過 | context | blocked／2 | `CTX-LIMIT-001`、部分的なコンテキスト一式を返さない |
| `SINGLE-049` | 提示の絶対上限超過 | context | failed／1 | `CTX-PROJECTION-LIMIT-001` |
| `SINGLE-050` | 起点ID不在 | context | failed／1 | `CTX-ROOT-MISSING-001` |
| `SINGLE-051` | 先行TASKが未`done` | context --purpose implement | blocked／2 | `CTX-TASK-DEPENDENCY-001` |
| `SINGLE-144` | 先行TASKが`cancelled` | context --purpose implement | blocked／2 | `CTX-TASK-DEPENDENCY-001`だけを返し、同じ原因の`CTX-STATE-001`を重ねない |
| `SINGLE-147` | 状態`open`のTASK起点が、状態`proposed`のADR-001を`requires`する（TASKが`addresses`するREQ-001は`approved`） | context --purpose implement | failed／1 | 状態の検査の`CTX-STATE-001`ではなく、型制約の`CTX-RELATION-TYPE-001`の1件（発生元は起点のTASK-001の`relations.requires`、`evidence`はADR-001）。`unresolvedStrongRelations`は1 |
| `SINGLE-148` | `approved`のREQ-001が、状態`draft`のREQ-002と状態`proposed`のADR-001を`requires`する | context --purpose implement | failed／1 | 独立した2つの原因を両方返す。REQ-001の`relations.requires`の`CTX-RELATION-TYPE-001`（`evidence`はADR-001）とREQ-002の`CTX-STATE-001`の順で、状態は最悪値の`failed`、`unresolvedStrongRelations`は型制約の1件だけ |
| `SINGLE-159` | 状態`done`のTASK-001が、`approved`のREQ-001:AC-01を`addresses`する（先行TASKも`requires`もなし） | context TASK-001 --purpose implement | blocked／2 | 起点が目的に適用できないので`CTX-STATE-001`の1件（発生元は起点のTASK-001の文書、`key`なし）。`CTX-TASK-DEPENDENCY-001`は返さない。`contextDigest`は`null`、`resolution.complete`は`false`、`unresolvedStrongRelations`は0、`documents`は空。`done`のTASKは`verify`の再実行と`interpret`を許すので、目的が`implement`で起点にした場合だけ`blocked`とする |
| `SINGLE-052-01` | 起点が置換済み | context | blocked／2 | `CTX-STATE-SUPERSEDED-001`、後継へ差替えない |
| `SINGLE-052-02` | 依存先が置換済み | context | blocked／2 | `CTX-STATE-SUPERSEDED-001`、後継へ差替えない |
| `SINGLE-053` | 有効な後継が複数 | context | failed／1 | `CTX-STATE-SUPERSEDED-002` |
| `SINGLE-054` | `implement`対象の`MUST`が未`addressed` | context --purpose implement | passed_with_warnings／0 | `CTX-COVERAGE-TASK-001`、カバレッジ5区分 |
| `SINGLE-154` | テスト対応が`command`を持たず、文書の`verify: default`でコマンド名を解決する（設定に`default`を定義。起点のREQ-001のみ） | context --purpose verify | passed／0 | ハッシュ値の材料の`commands`は`root::default`の1件、`verifyTimeouts`は`root`の1件（既定値300）。ハッシュ値は2系統の参照計算と一致 |

### 6.6 `verify`

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-055` | テスト成功 | verify | passed／0 | `targetResults[]`、`commands[]`が1件、`bindingId`が`<ws>::<name>` |
| `SINGLE-056` | テストの非0終了 | verify | failed／1 | `termination: exit`、`exitCode`が非0 |
| `SINGLE-057` | 実行ビット付きだがOSが拒否する実行形式 | verify | error／3 | 事前検査後の`spawn_error`、`SPEC-VERIFY-COMMAND-001`、空抜粋 |
| `SINGLE-058` | シグナル終了 | verify | error／3 | `termination: signal` |
| `SINGLE-059` | タイムアウト後も終了しない直接のプロセス | verify | error／3 | `SPEC-VERIFY-TIMEOUT-001`、強制終了、タイムアウト到達から5秒以内 |
| `SINGLE-060` | 対象の`MUST`が未`tested` | verify | blocked／2 | `CTX-COVERAGE-TEST-001`、テストを開始しない |
| `SINGLE-061` | コマンド名を解決できない | verify | blocked／2 | `SPEC-VERIFY-BLOCKED-001` |
| `SINGLE-062` | 引数なしで対象0件 | verify | blocked／2 | `SPEC-VERIFY-BLOCKED-002`、空CIを成功にしない |
| `SINGLE-063` | 2つの検証対象が同じコマンド名を要求 | verify | passed／0 | ハッシュ値2件、コマンドの実体1件、テストパスの重複排除 |
| `SINGLE-064` | 非成功の検証対象と通過した検証対象の混在 | verify | blocked／2 | 非成功は`bindingRefs: []`、通過分は実行 |
| `SINGLE-065` | `{tests}`なしのコマンドと複数のテストパス | verify | passed／0 | `argv`を1回だけ実行 |
| `SINGLE-066` | 規範文なしTECHの文書単位のテスト対応 | verify | passed／0 | `statements: []`でも`bindingRefs`を持つ |
| `SINGLE-067` | `cancelled`のTASK起点 | verify | blocked／2 | `CTX-STATE-001` |
| `SINGLE-068` | `done`のTASK起点 | verify | passed／0 | 再検証を許可 |
| `SINGLE-137` | 先行TASKが未完了（`open`）のTASK起点 | verify | blocked／2 | `CTX-TASK-DEPENDENCY-001`、`contextDigest: null`、`bindingRefs: []`、テストを開始しない |
| `SINGLE-138` | 先行TASKがすべて`done`のTASK起点 | verify | passed／0 | `CTX-TASK-DEPENDENCY-001`と`CTX-STATE-001`を返さない、先行TASKとその`addresses`の参照先を対象に加えない |
| `SINGLE-143` | `open`のTASK起点で、TASKが`addresses`するREQ-001を状態`draft`のTECH-005が文書単位で`refines`する（REQ-001とTECH-005のテスト対応はどちらもREQ-001:AC-01を`covers`する） | verify | passed／0 | TECH-005を閉包へ含めず、その状態を検査しないので`CTX-STATE-001`を返さない。テストのコマンドはREQ-001のテスト対応だけで、TECH-005のテストを実行しない |
| `SINGLE-146` | `done`のTASK起点が、状態`draft`のREQ-002を`requires`する（TASKが`addresses`するREQ-001は`approved`でテスト対応を持つ） | verify | blocked／2 | REQ-002の`CTX-STATE-001`が検証対象の`diagnostics`に1件、`contextDigest: null`、`bindingRefs: []`、テストを開始しない。`requires`の閉包はコンテキストへ含めないが、適用可能性は検査する |
| `SINGLE-149` | `done`のTASK起点が、状態`approved`のREQ-002を`requires`し、REQ-002が状態`proposed`のADR-001を`requires`する（TASKが`addresses`するREQ-001は`approved`でテスト対応を持つ） | verify | failed／1 | REQ-002の`relations.requires`の`CTX-RELATION-TYPE-001`（`evidence`はADR-001）が検証対象の`diagnostics`に1件、`contextDigest: null`、`bindingRefs: []`、テストを開始しない。`requires`の閉包はコンテキストへ含めないが、強い関係の型制約は検査する |
| `SINGLE-155` | `SINGLE-154`と同じ入力 | verify | passed／0 | `root::default`を実行し、検証対象の`contextDigest`が`SINGLE-154`と同じ値（`context`と`verify`が同じ材料を作る） |
| `SINGLE-156` | `open`のTASK起点が、規範文のないTECH-001（文書単位のテストを宣言する）だけを`addresses`する | verify | passed／0 | `statements: []`、`bindingRefs`は`root::default`の1件、`commands`はTECH-001のテストを実行する（TECHを起点にした`SINGLE-066`と同じ文書単位のテスト割当て）。規範文を足さない |
| `SINGLE-157` | `SINGLE-156`の入力に、テスト対応を持つREQ-001を加え、TASK-001がREQ-001:AC-01とTECH-001を`addresses`する（2つのテスト対応は同じコマンド名`default`） | verify | passed／0 | `statements`はREQ-001:AC-01だけ、`bindingRefs`は`root::default`の1件、`commands`の`tests`と`covers`はREQ-001とTECH-001の両方 |
| `SINGLE-069-01` | 成功コマンドの標準出力／標準エラー出力が64 KiBを超える | verify | passed／0 | パイプを止めず、伏せ字化したUTF-8末尾65,536バイトと切り詰めフラグを保持 |
| `SINGLE-069-02` | 非0終了コマンドの標準出力／標準エラー出力が64 KiBを超える | verify | failed／1 | パイプを止めず、伏せ字化したUTF-8末尾65,536バイトと切り詰めフラグを保持 |
| `SINGLE-165-01` | コミット済みのクリーンなGitのリポジトリ。ワークスペースの設定の`schemaVersion`が`2.0`（Coreが対応するメジャーバージョンは1）、ほかは`SINGLE-062`と同じ。既存のレポート`.spec/reports/existing.json`あり | verify --report | blocked／2 | `SPEC-CONFIG-SCHEMA-001`（`blocked`、キー`schemaVersion`、`workspaceId`は`root`）の1件だけ。設定が停止して検証対象の解決に進まない結果でも、コミットがあるので`revision`は`null`にせず、`{commit, dirty: false}`（結果・診断・終了コード §2）。`--report`は状態にかかわらず保存するので（同 §8）、`.spec/reports/`に新しいレポートが1件でき、内容は標準出力の結果と一致する。`dirty`はレポートの保存より前の作業ツリーの状態で、保存したレポートによって`true`にならない |
| `SINGLE-165-02` | `SINGLE-165-01`と同じ入力から、`schemaVersion`は`1.0`に戻し、設定の`language`の値にYAMLのアンカー（`&label`）を置く（構文の不正） | verify --report | error／3 | `SPEC-CONFIG-SCHEMA-001`（`error`、キー`language`、`workspaceId`は`null`）の1件だけ。ワークスペースの同一性を構成する前の停止なので`workspace.id`は`null`、`path`は`.`（同 §2）。`revision`は`{commit, dirty: false}`で、レポートが1件でき、内容は標準出力の結果と一致する |
| `SINGLE-165-03` | `SINGLE-165-01`と同じ入力から、設定は停止しない値（`schemaVersion`は`1.0`）に戻す。`approved`のREQがない（REQ-001は`draft`）ので、引数なしの検証対象は0件 | verify --report | blocked／2 | `SPEC-VERIFY-BLOCKED-002`の1件だけ（`SINGLE-062`と同じ診断）。コミットがあるので`revision`は`{commit, dirty: false}`。対象が0件の結果でも`--report`のレポートが1件でき、内容は標準出力の結果と一致する |
| `SINGLE-165-04` | `SINGLE-165-03`と同じ入力（`--report`なし） | verify | blocked／2 | 対照: `SPEC-VERIFY-BLOCKED-002`の1件。`revision`は`{commit, dirty: false}`で、`null`にしない。`--report`がないので、新しいファイルを作らず、既存のレポートを変えない（同 §8） |
| `SINGLE-165-05` | `SINGLE-165-01`と同じ入力。ただし基準版のコミットには`.spec/`だけを含め、作業ツリーに未追跡のファイル`docs/notes.md`がある（`--report`なし） | verify | blocked／2 | 対照: `SPEC-CONFIG-SCHEMA-001`（`blocked`）の1件。`revision`は`{commit, dirty: true}`。`dirty`は実行時の作業ツリーの状態を表す。`--report`がないので、新しいファイルを作らない |
| `SINGLE-165-06` | `SINGLE-165-01`と同じ入力。ただしコミットのないGitのリポジトリ（入力はステージだけで、コミットしない） | verify --report | blocked／2 | 対照: `SPEC-CONFIG-SCHEMA-001`（`blocked`）の1件。コミットのないリポジトリなので`revision: null`（同 §2）。`revision`が`null`でも、`--report`のレポートは1件でき、内容は標準出力の結果と一致する |
| `SINGLE-165-07` | `SINGLE-165-03`と同じ仕様文書と設定。Gitのリポジトリにせず（`setup.git: false`）、`PATH=/dev/null`で実行（`.git`はあるがGitの実行ファイルがない場合は単体試験が押さえる） | verify --report | blocked／2 | 対照: `SPEC-VERIFY-BLOCKED-002`の1件。Git不在なので`revision: null`（同 §2）。`--report`のレポートは1件でき、内容は標準出力の結果と一致する |
| `SINGLE-167-01` | `SINGLE-042`のcorpus（`REQ-001`と`TECH-001`が宣言するテスト2件）の設定のコマンド`default`の`cwd`だけを替える（インデックスにステージ。`check`は基準版のコミットあり）。`cwd: "../.."` | verify REQ-001 | error／3 | 字句の違反（`..`のセグメント）。診断は`SPEC-CONFIG-SCHEMA-001`（`error`／`error`、summary「作業ディレクトリのパスの形式が不正です」、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml, key: verify.commands.default.cwd}`）の1件だけで、コマンドを起動しない。`workspace`は`{id: null, path: .}`、`targetResults`と`commands`は空、`revision`は`null`（結果・診断・終了コード §2、ワークスペース・設定仕様 §6）。形は`SINGLE-126-01`と同じ |
| `SINGLE-167-02` | 同上。`cwd: "/tmp"`（絶対パス） | doctor | error／3 | 字句の違反。`doctor`も設定の検査で止まり、コマンドや作業ディレクトリの検査項目へ進まない（`doctor` §3）。診断は`SPEC-CONFIG-SCHEMA-001`の1件（`SINGLE-167-01`と同じ）。結果の形は`SINGLE-092`と同じ（`checks`の`config`が`error`） |
| `SINGLE-167-03` | 同上。`cwd: "t*"`（globの文字） | check --full --base HEAD | error／3 | 字句の違反。`SPEC-CONFIG-SCHEMA-001`の1件（`SINGLE-167-01`と同じ）。結果の形は`SINGLE-004-01`と同じ（`checkedDocumentCount`と`checkedStatementCount`は0） |
| `SINGLE-167-04` | 同上。`cwd: "tests//"`（空のセグメント） | context REQ-001 --purpose verify | error／3 | 字句の違反。`SPEC-CONFIG-SCHEMA-001`の1件（`SINGLE-167-01`と同じ）。結果の形は`SINGLE-150`と同じ（`purpose`は`verify`、`contextDigest: null`） |
| `SINGLE-167-05` | 同上。`cwd: "./tests"`（`.`のセグメント。単独の`.`だけが許可される） | verify REQ-001 | error／3 | 字句の違反。`SINGLE-167-01`と同じ |
| `SINGLE-167-06` | 同上。`cwd: "a]"`（閉じ括弧だけ。globの文字は`*?[]`の4つで、対にならない括弧も違反） | verify REQ-001 | error／3 | 字句の違反。`SINGLE-167-01`と同じ |
| `SINGLE-167-07` | 同上。`cwd: up`で、`up`はワークスペースのルートの親を指すシンボリックリンク（`up -> ..`） | verify REQ-001 | blocked／2 | 末端がシンボリックリンクの`cwd`は、リンクを辿らず、ディレクトリとして存在しない（安全な入出力・互換性 §6.2の5.）。診断は`SPEC-VERIFY-BLOCKED-001`（`VERIFY-CWD-UNAVAILABLE`、`error`／`blocked`、summary「コマンドの作業ディレクトリが利用できません」、`source`は`{kind: file, workspaceId: root, path: .spec/bitz.yaml, key: verify.commands.default.cwd}`）の1件を最上位に置く（`skip-binding`。`verify` §6）。`targetResults`は`REQ-001`が`blocked`で`contextDigest`あり、`bindingRefs: []`、`commands`は空でテストを起動しない。テストのパスは字句では`cwd`の配下にもないが、`cwd`の判定がその前提なので、`VERIFY-TEST-OUTSIDE-CWD`は重ならない。2026-11-15に条件名を`VERIFY-CWD-OUTSIDE`から`VERIFY-CWD-UNAVAILABLE`へ訂正した（ADR-071。診断のJSONは同じで、修正前のCoreも通る） |
| `SINGLE-167-08` | 同上。`cwd: tests`（対照） | verify REQ-001 | passed／0 | `commands[].cwd`は`tests`、`argv`はテストのパスを`cwd`からの相対で展開した`[/bin/true, test_auth.py, test_session.py]`、`tests`はワークスペース相対の宣言のパス。診断は0件 |
| `SINGLE-167-09` | 同上。ただしテストの実体を`real/`へ置き、`inner -> real`のシンボリックリンクを`cwd`にし、`TECH-001`のテストのパスを`inner/test_auth.py`、`inner/test_session.py`にする | verify REQ-001 | failed／1 | テストのパスの途中のセグメントがシンボリックリンクなので、リンク先がルートの中でも存在しないパスと同じに扱う（§6.2の4.）。使うテスト対応のテストのパスの検査（`verify` §4の4.）は起動前の`cwd`の判定より前なので、`cwd`は判定しない。`REQ-001`は`failed`で、診断は`SPEC-PATH-INVALID-001`（`source`は`{file, root, .spec/technical/TECH-001.md, tests[0].path}`と`tests[1].path`、summary「テストのパスが存在しません」）の2件。`bindingRefs`と`commands`は空。2026-11-15に`passed`（対照）から`failed`へ訂正した（ADR-051。ADR-071）。修正前のCoreは`passed`／0 |
| `SINGLE-167-10` | 同上。ただし`cwd: lnk/sub`で、`lnk -> real`（`real/sub/keep.txt`が実在する）。テストは`tests/`のまま | verify REQ-001 | blocked／2 | 途中のセグメントがシンボリックリンクの`cwd`は、リンク先に実在するディレクトリでも、リンクを辿らず、ディレクトリとして存在しない（§6.2の4.）。診断は`SINGLE-167-07`と同じ形（`VERIFY-CWD-UNAVAILABLE`の1件。`source`は設定ファイルの`verify.commands.default.cwd`）。`cwd`の判定が前提なので、テストのパスが字句で`cwd`の外にあることは判定しない。修正前のCoreは、`cwd`の実パスで包含を判定し、`VERIFY-TEST-OUTSIDE-CWD`（`source`が`TECH-001`の`tests[0].path`）で`blocked`／2にする |

### 6.7 出力とレポート

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-070-01` | `--report`なしの成功`check` | check | passed／0 | ファイル生成0件、既存レポート不変 |
| `SINGLE-070-02` | `--report`なしの失敗`check` | check | failed／1 | ファイル生成0件、既存レポート不変 |
| `SINGLE-070-03` | `--report`なしの成功`verify` | verify | passed／0 | ファイル生成0件、既存レポート不変 |
| `SINGLE-070-04` | `--report`なしの失敗`verify` | verify | failed／1 | ファイル生成0件、既存レポート不変 |
| `SINGLE-071-01` | 明示`--report`付きの成功`check` | check | passed／0 | 規定先へ1件を排他的作成 |
| `SINGLE-071-02` | 明示`--report`付きの失敗`check` | check | failed／1 | 規定先へ1件を排他的作成 |
| `SINGLE-071-03` | 明示`--report`付きの成功`verify` | verify | passed／0 | 規定先へ1件を排他的作成 |
| `SINGLE-071-04` | 明示`--report`付きの失敗`verify` | verify | failed／1 | 規定先へ1件を排他的作成 |
| `SINGLE-072` | レポートの保存先が書込み不能 | check --report | error／3 | `SPEC-REPORT-WRITE-001`、元結果を端末へ保持、診断は結果・診断・終了コード §7の順（`.spec/reports`が`.spec/technical/TECH-001.md`より前） |
| `SINGLE-073-01` | `context`へ`--report` | context | 結果なし／4 | 未知オプションとして引数不正 |
| `SINGLE-073-02` | `doctor`へ`--report` | doctor | 結果なし／4 | 未知オプションとして引数不正 |
| `SINGLE-074-01` | 排他的オプションを同時指定 | check | 結果なし／4 | JSON本体なし、標準エラー1行、レポート0件 |
| `SINGLE-074-02` | 対象にコードのパスを指定 | verify | 結果なし／4 | JSON本体なし、標準エラー1行、レポート0件 |
| `SINGLE-074-03` | 対象に構文不正のIDを指定 | check | 結果なし／4 | JSON本体なし、標準エラー1行、レポート0件 |
| `SINGLE-075-01` | テキスト出力の成功 | check | passed／0 | 成功1行、JSONと同じ状態と件数 |
| `SINGLE-075-02` | テキスト出力の失敗 | check | failed／1 | 診断行の形式、JSONと同じ状態と件数 |
| `SINGLE-076` | 端末制御文字を含む失敗診断の要約とパス | check | failed／1 | 無害化して出力 |
| `SINGLE-077` | 同じ診断の条件を3か所で発生 | check | failed／1 | ワークスペース、パス、行、列、コード、`specRefs`の辞書順 |

### 6.8 上限

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-078` | `bitz.yaml` 64 KiB超 | check | failed／1 | `SPEC-INPUT-LIMIT-001`、読取りを続けない。設定を読めないので明示したIDも分からず、既定値`root`を補わない。`workspace.id`と`source.workspaceId`は`null`、`path`は`.`（結果・診断・終了コード §2・§5、確認事項C59。修正前のCoreは`root`を補う） |
| `SINGLE-079-01` | SPEC Markdown 1 MiB超 | check | failed／1 | `SPEC-INPUT-LIMIT-001` |
| `SINGLE-079-02` | フロントマター32 KiB超 | check | failed／1 | `SPEC-INPUT-LIMIT-001` |
| `SINGLE-080-01` | 1文書の規範文と関係配列が`limit` | check | passed／0 | 境界内を誤遮断しない |
| `SINGLE-080-02` | 1文書の規範文が`limit + 1` | check | failed／1 | `SPEC-INPUT-LIMIT-001`だけを返す |
| `SINGLE-080-03` | 1文書の関係配列が`limit + 1` | check | failed／1 | `SPEC-INPUT-LIMIT-001`だけを返す |

### 6.9 診断レジストリ閉包

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-081` | `bitz.yaml`先頭の既存BOM | check | passed_with_warnings／0 | `SPEC-INPUT-BOM-001`、BOMを除いて解析継続 |
| `SINGLE-082` | SPEC Markdown先頭の既存BOM | check | passed_with_warnings／0 | `SPEC-INPUT-BOM-001`、フロントマターを解析継続 |
| `SINGLE-083` | `.spec/`内の未知ファイル | check | passed_with_warnings／0 | `SPEC-WORKSPACE-UNKNOWN-001`、SPECとして読まない |
| `SINGLE-084` | REQにTASK専用`changes` | check | passed_with_warnings／0 | `SPEC-FM-UNAVAILABLE-001`だけ |
| `SINGLE-085` | `x-`で始まらない未知のフロントマターフィールド | check | passed_with_warnings／0 | `SPEC-FM-UNKNOWN-001`だけ |
| `SINGLE-086` | フロントマターYAML構文不正 | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-087-01` | フロントマターのカスタムタグ | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-087-02` | フロントマターのアンカー | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-087-03` | フロントマターのエイリアス | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-087-04` | フロントマターのマージキー | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-087-05` | フロントマターの重複キー | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-088` | フロントマターフィールドの型不正 | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-089` | `SHOULD`の理由フィールドの欠如 | check | passed_with_warnings／0 | `EAI-CORE-SHOULD-001`だけ |
| `SINGLE-090` | `related`の参照先が不在 | check | passed_with_warnings／0 | `SPEC-RELATION-ADVISORY-MISSING-001`だけ |
| `SINGLE-091` | 設定の禁止YAML構文 | check | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ |
| `SINGLE-092` | 設定の型不正を`doctor`で検査 | doctor | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ。`doctor`固有の設定コードなし |
| `SINGLE-093` | 単一ワークスペースでGit不在 | doctor | passed_with_warnings／0 | `SPEC-DOCTOR-GIT-001`だけ |
| `SINGLE-094` | `.spec/bitz.yaml`不在 | check | blocked／2 | `SPEC-WORKSPACE-MISSING-001`だけ |
| `SINGLE-095` | 未知のEARS-AIメジャーバージョン | check | blocked／2 | `SPEC-EARS-VERSION-001`だけ |
| `SINGLE-150` | 設定フィールドの型不正（`SINGLE-004-01`と同じ設定。起点のREQ-001は有効） | context | error／3 | `SPEC-CONFIG-SCHEMA-001`（`source.key`は`language`）の1件だけ。`SPEC-WORKSPACE-MISSING-001`を返さない。`contextDigest: null`、`documents: []` |
| `SINGLE-151` | 設定`context.maxBytes`が値の範囲外（100。下限は4,096。起点のREQ-001は有効） | context | error／3 | `SPEC-CONFIG-SCHEMA-001`（`source.key`は`context.maxBytes`）の1件だけ。`SPEC-WORKSPACE-MISSING-001`を返さない。`contextDigest: null`、`documents: []` |
| `SINGLE-152` | `.spec/bitz.yaml`不在（仕様文書のREQ-001はある） | context | blocked／2 | `SPEC-WORKSPACE-MISSING-001`の1件だけ。発生元は`environment`（`component: workspace`、`identifier: .`）。`SINGLE-094`の`check`と同じ診断。`contextDigest: null` |
| `SINGLE-153` | 未知の標準キー`futureOption`を持つ設定（起点のREQ-001は有効、目的`interpret`） | context | passed_with_warnings／0 | 成功した結果に`SPEC-CONFIG-UNKNOWN-001`（`warning`）の1件だけを加える。`complete: true`、`contextDigest`は設定にキーのない同じ入力と同じ値（未知のキーは許可リストにない） |
| `SINGLE-168-01` | `REQ-001`（`approved`、規範文`AC-01`、`AC-02`）と、`REQ-001`を`refines`する`TECH-001`（`SINGLE-042`のcorpus。`approved`、テスト対応2件）がある。`TECH-001`が`related: [ADR-001, ADR-099]`を宣言する（`ADR-001`は存在し、`ADR-099`は存在しない）。`REQ-001`と関係を持たない`TECH-002`（`approved`）が存在しない`ADR-098`を`related`する（コミットのないGitのリポジトリ） | context REQ-001 --purpose interpret | passed_with_warnings／0 | 成功した結果に警告を加える。診断は`SPEC-RELATION-ADVISORY-MISSING-001`（`warning`）の1件だけで、`source`は`{file, root, .spec/technical/TECH-001.md, relations.related}`、`evidence`は`ADR-099`、`summary`は「関係型relatedの参照先が存在しません」。閉包の文書は`REQ-001`と`TECH-001`の2件（`related`は閉包を増やさないので`ADR-001`と`TECH-002`は入らず、`TECH-002`の警告は返さない）。存在する`ADR-001`は警告にならない。`complete: true`、`unresolvedStrongRelations: 0`、`contextDigest`は2系統の参照計算で導く（`related`の宣言は材料の`relations`に残る）。修正前のCoreは警告を返さず`passed` |
| `SINGLE-168-02` | `SINGLE-168-01`と同じ入力に、`REQ-001`の2件の規範文を`addresses`する状態`open`の`TASK-001`を加える | context REQ-001 --purpose implement | passed_with_warnings／0 | `SINGLE-168-01`と同じ警告1件だけを加える。`TASK-001`が両方の規範文を`addresses`し、テスト対応も両方にあるので、`CTX-COVERAGE-TASK-001`と`CTX-COVERAGE-TEST-001`は返さない。閉包の文書は`REQ-001`、`TECH-001`、`TASK-001`の3件。修正前のCoreは警告を返さず`passed` |
| `SINGLE-168-03` | `SINGLE-168-01`と同じ入力（インデックスにステージ） | verify REQ-001 | passed_with_warnings／0 | 警告は検証対象`REQ-001`の`diagnostics`に1件置き、最上位の`diagnostics`は空。検証対象の状態は`passed_with_warnings`、`bindingRefs`は`root::default`で、コマンドは通る（`commands[]`は1件、`status: passed`）。全体の状態も`passed_with_warnings`。`TECH-002`の警告は返さない。修正前のCoreは検証対象の`diagnostics`が空で、全体は`passed` |
| `SINGLE-168-04` | `REQ-001`（`approved`、規範文`AC-01`）だけがあり、存在しない`REQ-099`を`requires`し、存在しない`TECH-099`、`ADR-099`をこの順で`related`する（コミットのないGitのリポジトリ） | context REQ-001 --purpose interpret | failed／1 | 失敗の結果にも警告を並べる。診断は3件で、同じ`path`では`code`の辞書順なので`SPEC-RELATION-ADVISORY-MISSING-001`が`SPEC-RELATION-MISSING-001`より前、同じ鍵の警告2件は宣言の順（`evidence`は`TECH-099`、`ADR-099`、続いて`REQ-099`）。`contextDigest`は`null`、`complete: false`、`unresolvedStrongRelations`は1（`related`の警告は数えない）、`documents`は空。修正前のCoreは`SPEC-RELATION-MISSING-001`の1件だけ |
| `SINGLE-168-05` | `SINGLE-168-04`と同じ入力（インデックスにステージ） | verify REQ-001 | failed／1 | 同じ3件を検証対象`REQ-001`の`diagnostics`に同じ並びで置く。検証対象は`failed`、`contextDigest: null`、`statements`と`bindingRefs`は空で、テストを開始しない（`commands`は空）。最上位の`diagnostics`は空。修正前のCoreは`SPEC-RELATION-MISSING-001`の1件だけ |
| `SINGLE-168-06` | `SINGLE-168-01`と同じ入力（基準版のコミットあり） | check --full --base HEAD | passed_with_warnings／0 | 対照: `check`は全文書を検査するので、閉包の外の`TECH-002`の警告も返す。診断は`SPEC-RELATION-ADVISORY-MISSING-001`の2件で、`path`の辞書順に`TECH-001`（`evidence`は`ADR-099`）、`TECH-002`（`ADR-098`）。`checkedDocumentCount`は4、`checkedStatementCount`は2。修正前のCoreも通る |
| `SINGLE-169-01` | `REQ-001`（`approved`、規範文`AC-01`は`MUST`、テスト対応あり）を、`TECH-001`（`approved`、規範文`C-01`は`MUST`、テスト対応なし）が`refines: [REQ-001]`（文書ID）で具体化する（コミットのないGitのリポジトリ） | context REQ-001 --purpose implement | passed_with_warnings／0 | 起点の文書を文書IDで`refines`する適用可能な文書の規範文も対象規範文に含める（関係・トレースモデル §6.4の規則1）。制約台帳は`REQ-001:AC-01`（役割`root`）、`TECH-001:C-01`（役割`refinement`）の2件、`coverage.must`の`total`は同じ2件、`tested`は`REQ-001:AC-01`、`untested`は`TECH-001:C-01`、`addressed`は空。診断は`CTX-COVERAGE-TASK-001`（`REQ-001:AC-01`、`TECH-001:C-01`）と`CTX-COVERAGE-TEST-001`（`TECH-001:C-01`）の3件（すべて`warning`）。`contextDigest`は2系統の参照計算で導く（対象規範文はハッシュ値の材料に入らないので、修正前のCoreと同じ値）。修正前のCoreは、制約台帳とカバレッジに`TECH-001:C-01`が入らず、診断は`REQ-001:AC-01`の`CTX-COVERAGE-TASK-001`の1件だけ |
| `SINGLE-169-02` | `SINGLE-169-01`と同じ入力（インデックスにステージ） | verify REQ-001 | blocked／2 | `statements`は`REQ-001:AC-01`、`TECH-001:C-01`。`TECH-001:C-01`のテスト対応がなく、目的`verify`の`MUST`の未テストなので、`CTX-COVERAGE-TEST-001`（`blocked`、summary「対象規範文MUST TECH-001:C-01にテスト対応がありません」、`source`は`TECH-001`のパス）の1件を検証対象の`diagnostics`に置く。`bindingRefs`と`commands`は空でテストを開始しない。修正前のCoreは`statements`が`REQ-001:AC-01`だけで`passed`／0（`TECH-001`の未テストの`MUST`を通す） |
| `SINGLE-169-03` | `REQ-001`（`MUST`1件、テスト対応あり）、`TECH-001`が`REQ-001`を、`TECH-002`が`TECH-001`を文書IDで、`TECH-003`が`TECH-002:C-01`を規範文IDで`refines`する（いずれも`approved`、`MUST`1件。`TECH-003`だけテスト対応なし）（コミットのないGitのリポジトリ） | context REQ-001 --purpose implement | passed_with_warnings／0 | 推移的な具体化を終端まで辿る。制約台帳とカバレッジは`REQ-001:AC-01`、`TECH-001:C-01`、`TECH-002:C-01`、`TECH-003:C-01`の4件。距離2以上の`TECH-002`と`TECH-003`は、所有する規範文がすべて制約台帳にあるので提示形式`normative`、距離1の`TECH-001`は`full`。診断は4件の`CTX-COVERAGE-TASK-001`と`TECH-003:C-01`の`CTX-COVERAGE-TEST-001`の5件（`warning`）。修正前のCoreは制約台帳が`REQ-001:AC-01`の1件だけで、`TECH-002`と`TECH-003`も`full` |
| `SINGLE-169-04` | `SINGLE-169-03`と同じ入力（インデックスにステージ） | verify REQ-001 | blocked／2 | `statements`は4件。テスト対応のない`TECH-003:C-01`だけが`CTX-COVERAGE-TEST-001`（`blocked`、`source`は`TECH-003`のパス）。`bindingRefs`と`commands`は空。修正前のCoreは`statements`が`REQ-001:AC-01`だけで`passed`／0 |
| `SINGLE-169-05` | `SINGLE-169-01`と同じ入力（インデックスにステージ） | verify REQ-001:AC-01 | passed／0 | 対照: 規範文を起点にした場合は、指定した規範文の具体化文書だけを含め、文書IDで`refines`する文書の規範文を含めない（関係・トレースモデル §6.4の規則2）。`statements`は`REQ-001:AC-01`だけで、`TECH-001:C-01`の未テストは診断にならない。コマンド`default`が1回通る。`TECH-001`は閉包の文書として、`contextDigest`の材料に入る。修正前のCoreも通る |
| `SINGLE-169-06` | `SINGLE-169-01`と同じ入力。ただし`TECH-001`は状態`draft`（インデックスにステージ） | verify REQ-001 | passed／0 | 対照: 目的`verify`は`refines`する状態`draft`の文書を閉包へ含めない（関係・トレースモデル §6.1の末尾）ので、`statements`は`REQ-001:AC-01`だけで、`TECH-001:C-01`は対象規範文にならない。コマンド`default`が1回通る。修正前のCoreも通る |
| `SINGLE-169-07` | `REQ-001`（`MUST`1件、テスト対応あり）を`TECH-002`（`MUST`1件、テスト対応あり）が`refines: [REQ-001:AC-01]`（規範文ID）で、`TECH-002`を`TECH-003`（`MUST`1件、テスト対応なし）が`refines: [TECH-002]`（文書ID）で具体化する（インデックスにステージ） | verify REQ-001 | blocked／2 | 見つけた具体化文書は選択済みの文書として、その文書を文書IDで`refines`する文書も辿る（関係・トレースモデル §6.4）。`statements`は`REQ-001:AC-01`、`TECH-002:C-01`、`TECH-003:C-01`。`TECH-003:C-01`の`CTX-COVERAGE-TEST-001`（`blocked`）の1件を検証対象の`diagnostics`に置く。`bindingRefs`と`commands`は空。修正前のCoreと、起点の文書からだけ文書IDで辿る途中のCoreは、`statements`が`REQ-001:AC-01`、`TECH-002:C-01`の2件で`passed`／0 |
| `SINGLE-169-08` | `SINGLE-169-07`と同じ入力に、`REQ-001`を`refines: [REQ-001]`（文書ID）で具体化する`TECH-001`（`MUST`1件、テスト対応なし）を加える（インデックスにステージ） | verify REQ-001:AC-01 | blocked／2 | 規範文を起点にした場合も、見つけた具体化文書`TECH-002`からは文書IDの`refines`を辿るので、`statements`は`REQ-001:AC-01`、`TECH-002:C-01`、`TECH-003:C-01`。起点の所有文書`REQ-001`を文書IDで`refines`する`TECH-001`の規範文は含めない（規則2）ので、未テストの`TECH-001:C-01`は診断にならず、`TECH-003:C-01`の`CTX-COVERAGE-TEST-001`の1件だけ。`TECH-001`は閉包の文書として`contextDigest`の材料に入る。修正前のCoreと途中のCoreは、`statements`が2件で`passed`／0 |
| `SINGLE-169-09` | `SINGLE-169-08`と同じ入力に、`REQ-001:AC-01`を`addresses`する状態`open`の`TASK-001`を加える（インデックスにステージ） | verify TASK-001 | blocked／2 | TASKを起点にした場合（規則3）も`SINGLE-169-08`と同じ。`statements`は3件で、`TECH-001:C-01`を含めず、`TECH-003:C-01`の`CTX-COVERAGE-TEST-001`の1件だけ。修正前のCoreと途中のCoreは、`statements`が2件で`passed`／0 |

### 6.10 EARS-AI文法、走査器、位置

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-096-01` | 1行に異なる長さを含む複数のコードスパン | context | passed／0 | 同じ連続数だけで閉じ、内部の構文解析器受入で完全な意味中間表現（`text`と`source`を含む）、公開JSONとハッシュ値を比較 |
| `SINGLE-096-02` | 開始と同じ連続数の終了の区切り文字なし | check | failed／1 | `EAI-CORE-SYNTAX-005`だけ、開始バッククォートの行／列 |
| `SINGLE-097-01` | テキストの`\[`、`\]`、`\\`、``\` ``、`\"` | context | passed／0 | 内部の構文解析器受入で各エスケープを1コードポイントへ解除した完全な意味中間表現、公開JSONとハッシュ値を比較 |
| `SINGLE-097-02` | 未知のエスケープ | check | failed／1 | `EAI-CORE-SYNTAX-004`だけ、バックスラッシュの行／列 |
| `SINGLE-098-01` | 未知の`quality`名前空間における、引用付き拡張タグの値の中のエスケープした`DQUOTE` | context | passed_with_warnings／0 | 内部の構文解析器受入で不透明な値を含む完全な意味中間表現、公開JSONとハッシュ値を比較 |
| `SINGLE-098-02` | 引用付き拡張タグの値が未閉鎖 | check | failed／1 | `EAI-CORE-SYNTAX-004`だけ、開始`DQUOTE`の行／列 |
| `SINGLE-099-01` | バッククォートのフェンス内の規範文のように見える文字列 | check | passed／0 | 候補を0件として扱う |
| `SINGLE-099-02` | チルダのフェンス内の規範文のように見える文字列 | check | passed／0 | 候補を0件として扱う |
| `SINGLE-099-03` | 引用ブロック内の規範文のように見える文字列 | check | passed／0 | 候補を0件として扱う |
| `SINGLE-099-04` | 半角スペース4個分の字下げによる規範文のように見える文字列 | check | passed／0 | 候補を0件として扱う |
| `SINGLE-100-01` | 短い既知接頭辞ID | check | failed／1 | 候補化し、`EAI-CORE-ID-001`だけ |
| `SINGLE-100-02` | 未知の大文字接頭辞ID | check | failed／1 | 候補化し、`EAI-CORE-ID-001`だけ |
| `SINGLE-100-03` | 3階層ID | check | failed／1 | 候補化し、`EAI-CORE-ID-001`だけ |
| `SINGLE-100-04` | `[ACTOR:...]`から始まるID欠落行 | check | failed／1 | 候補化し、`EAI-CORE-ID-001`だけ |
| `SINGLE-101-01` | `[SHOULD] [REASON] <text>` | context | passed／0 | 内部の構文解析器受入で`reason`を含む完全な意味中間表現、公開JSONとハッシュ値を比較 |
| `SINGLE-101-02` | `[MUST] [REASON] <text>` | check | failed／1 | `EAI-CORE-SYNTAX-001`だけ |
| `SINGLE-101-03` | `[MAY] [REASON] <text>` | check | failed／1 | `EAI-CORE-SYNTAX-001`だけ |
| `SINGLE-102` | マルチバイト文字とTABの後の不正なタグ | check | failed／1 | Unicodeコードポイント単位の1始まりの行／列を完全比較 |
| `SINGLE-103-01` | 未閉鎖のコードスパンと未閉鎖のタグが同じ`raw`に起因 | check | failed／1 | 主診断は`EAI-CORE-SYNTAX-005`だけ |
| `SINGLE-103-02` | 未閉鎖のタグとID形式不正が同じ`raw`に起因 | check | failed／1 | 主診断は`EAI-CORE-SYNTAX-004`だけ |

### 6.11 公開結果スキーマと既定表示

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-104-01` | `--format`省略の`context` | context | passed／0 | 標準出力は期待するMarkdownとバイト一致 |
| `SINGLE-104-02` | `--format`省略の`check` | check | passed／0 | 標準出力はテキスト |
| `SINGLE-104-03` | `--format`省略の`verify` | verify | passed／0 | 標準出力はテキスト |
| `SINGLE-104-04` | `--format`省略の`doctor` | doctor | passed／0 | 標準出力はテキスト、`scope=`なし |
| `SINGLE-105-01` | Gitありの`context`の`revision` | context | passed／0 | コミットは40桁の小文字16進 |
| `SINGLE-105-02` | Gitなしの`verify`の`revision` | verify | passed／0 | `revision: null` |
| `SINGLE-166-01` | `SINGLE-152`と同じ入力（`.spec/bitz.yaml`がなく、REQ-001だけがある）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 | blocked／2 | `SPEC-WORKSPACE-MISSING-001`の1件（`SINGLE-152`と同じ）。設定がない結果でも、コミットがあるので`revision`は`null`にせず、`{commit, dirty: false}`（結果・診断・終了コード §2）。`workspace.id`は`null` |
| `SINGLE-166-02` | `SINGLE-150`と同じ入力（設定の`language`が文字列でない）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（`SINGLE-150`と同じ）。設定の停止の結果でも`revision`は`{commit, dirty: false}`。`workspace.id`は`null` |
| `SINGLE-166-03` | `SINGLE-050`と同じ入力（存在しない起点TECH-999）を、コミット済みのクリーンなGitのリポジトリに置く | context TECH-999 --purpose interpret | failed／1 | `CTX-ROOT-MISSING-001`の1件（`SINGLE-050`と同じ）。`revision`は`{commit, dirty: false}` |
| `SINGLE-166-04` | `SINGLE-020`と同じ入力（REQ-001が存在しないREQ-999を`requires`する）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 | failed／1 | `SPEC-RELATION-MISSING-001`の1件（`source`は`{file, root, .spec/requirements/REQ-001.md, relations.requires}`、`evidence`は`REQ-999`。`SINGLE-020`の`check`と同じ診断）。対象展開は誤りを返さず、強い関係の検査だけが失敗する経路。`contextDigest`は`null`、`resolution.complete`は`false`、`unresolvedStrongRelations`は1、`documents`は空。`revision`は`{commit, dirty: false}` |
| `SINGLE-166-05` | `SINGLE-148`と同じ入力（`approved`のREQ-001が、状態`draft`のREQ-002と状態`proposed`のADR-001を`requires`する）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 --purpose implement | failed／1 | `CTX-RELATION-TYPE-001`と`CTX-STATE-001`の2件（`SINGLE-148`と同じ並び）。対象展開の誤りと強い関係の検査の失敗が重なる経路。`revision`は`{commit, dirty: false}` |
| `SINGLE-166-06` | `SINGLE-048-01`と同じ入力（`context.maxDocuments`が1で、完全閉包が2文書）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 --purpose verify | blocked／2 | `CTX-LIMIT-001`の1件（`SINGLE-048-01`と同じ）。部分的なコンテキスト一式を返さず、`contextDigest`は`null`。`revision`は`{commit, dirty: false}` |
| `SINGLE-166-07` | `SINGLE-047`と同じ入力（完全解決した集合にないADR-001を`--expand`に指定）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 --purpose verify --expand ADR-001 | failed／1 | `CTX-PROJECTION-001`の1件（`SINGLE-047`と同じ）。`contextDigest`と`resolution`は`SINGLE-047`と同じで、`documents`は空。`revision`は`{commit, dirty: false}` |
| `SINGLE-166-08` | `SINGLE-046`と同じ入力（現在のハッシュ値と一致しない`--expect-digest`）を、コミット済みのクリーンなGitのリポジトリに置く | context REQ-001 --purpose verify --expect-digest | blocked／2 | `CTX-STALE-001`の1件（`SINGLE-046`と同じ）。`contextDigest`と`resolution`は`SINGLE-046`と同じで、`documents`は空。`revision`は`{commit, dirty: false}` |
| `SINGLE-166-09` | `SINGLE-166-03`と同じ入力。ただし基準版のコミットには`.spec/`だけを含め、作業ツリーに未追跡のファイル`docs/notes.md`がある | context TECH-999 --purpose interpret | failed／1 | 対照: `CTX-ROOT-MISSING-001`の1件。`revision`は`{commit, dirty: true}`。`dirty`は実行時の作業ツリーの状態を表す |
| `SINGLE-166-10` | `SINGLE-166-04`と同じ入力。ただしコミットのないGitのリポジトリ（入力はステージだけで、コミットしない） | context REQ-001 | failed／1 | 対照: `SPEC-RELATION-MISSING-001`の1件。コミットのないリポジトリなので`revision: null`（結果・診断・終了コード §2）。ほかの値は`SINGLE-166-04`と同じ |
| `SINGLE-166-11` | `SINGLE-166-03`と同じ入力。Gitの実行ファイルを見つけられない環境（`PATH=/dev/null`）で実行 | context TECH-999 --purpose interpret | failed／1 | 対照: `CTX-ROOT-MISSING-001`の1件。Git不在なので`revision: null`（同 §2）。ほかの値は`SINGLE-166-03`と同じ |
| `SINGLE-106-01` | コンテキスト一式の`full`提示 | context | passed／0 | `full`だけの必須フィールドと禁止フィールドをスキーマで検証 |
| `SINGLE-106-02` | コンテキスト一式の`normative`提示 | context | passed／0 | `normative`だけの必須フィールドと禁止フィールドをスキーマで検証 |
| `SINGLE-106-03` | `interpret`で起点を具体化する`draft`文書 | context | passed／0 | `advisory`を`reference`で提示し、必須フィールドと禁止フィールドをスキーマで検証 |
| `SINGLE-106-04` | 標準出力、標準エラー出力とも空の`verify`コマンド | verify | passed／0 | 空の抜粋、両方とも切り詰めフラグは`false` |
| `SINGLE-106-05` | 2つの検証対象に同じ診断の条件 | verify | failed／1 | テキストの`diagnostics`は両方の検証対象上の診断の総数 |
| `SINGLE-106-06` | `requires`の鎖で距離2以上のREQとTECH | context --purpose verify | passed／0 | 距離によらず役割`requirement`と`constraint`の文書を`full`で提示し、距離2の`MUST`の本文がコンテキスト一式に現れる |
| `SINGLE-106-07` | `SINGLE-107-01`と同じ起点を`--detail compact`で解決 | context --purpose verify --detail compact | passed／0 | 全文書を`reference`提示にし、コンテキストのハッシュ値を`--detail`省略時と同じ値にする |

### 6.12 共通の対象展開

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-107-01` | REQに具体化文書と`requires`の参照先がある | context --purpose verify | passed／0 | 具体化文書は対象規範文、`requires`の参照先はコンテキスト文書だけ |
| `SINGLE-107-02` | `SINGLE-107-01`と同じ起点 | verify | passed／0 | `context`と同じ対象規範文の集合 |
| `SINGLE-108-01` | 規範文ありTECHに具体化文書と`requires`の参照先がある | context --purpose verify | passed／0 | 4集合を完全比較 |
| `SINGLE-108-02` | `SINGLE-108-01`と同じ起点 | verify | passed／0 | `context`と同じ対象規範文の集合 |
| `SINGLE-109` | 規範文起点と同じ文書のほかの規範文 | context --purpose implement | passed／0 | 起点に指定した規範文と具体化文書は対象規範文、同じ文書のほかの規範文は隣接規範文 |
| `SINGLE-110` | TASKの`addresses`先と`requires`先のTASK | context --purpose verify | passed／0 | 自身の`addresses`先だけが対象規範文、`requires`先のTASKとその`addresses`先をコンテキスト文書へ含めない |
| `SINGLE-134` | 先行TASKがすべて`done`のTASKが、テスト対応のない`MUST`を`addresses`する | context --purpose implement | passed_with_warnings／0 | `CTX-STATE-001`と`CTX-TASK-DEPENDENCY-001`を返さない。先行TASKは役割`work`でコンテキストへ含め、対象規範文は対応済み・未テストで、`CTX-COVERAGE-TEST-001`が警告1件 |
| `SINGLE-145` | 直接の先行TASKは`done`で、そのTASKが`requires`するTASKが`cancelled`（TASK-001が`requires`でTASK-002、TASK-002が`requires`でTASK-003。TASK-001はテスト対応のない`MUST`を`addresses`する） | context --purpose implement | passed_with_warnings／0 | `CTX-STATE-001`と`CTX-TASK-DEPENDENCY-001`を返さない（推移的に到達したTASKの状態は検査しない）。TASK-002とTASK-003は`requires`の閉包として役割`work`で含め、並びはTASK-001、REQ-001、TASK-002、TASK-003。`CTX-COVERAGE-TEST-001`が警告1件 |
| `SINGLE-135` | 起点の`refines`の参照先に、`requires`の鎖でも到達する（REQ-001が`requires`でREQ-002、`refines`でREQ-003、REQ-002が`requires`でREQ-003） | context --purpose implement | passed_with_warnings／0 | REQ-003は役割`refinement`（役割の表の上から最初に該当する行）で、その規範文は制約台帳にない。提示形式`normative`にせず`full`で提示し、`MUST`の本文がコンテキスト一式に現れる。`CTX-COVERAGE-TASK-001`が警告1件 |
| `SINGLE-136` | 文書単位で具体化した距離2の文書（REQ-001をTECH-002が、TECH-002をTECH-003が文書単位で`refines`する） | context --purpose interpret | passed／0 | 対象規範文と制約台帳が空なので、距離2のTECH-003は役割`refinement`でも`normative`にせず`full`で提示し、`MUST`の本文がコンテキスト一式に現れる |
| `SINGLE-139` | 起点の`refines`の参照先に、`requires`の鎖より短い経路で到達する（REQ-001が`requires`でREQ-003、`refines`でREQ-002、REQ-003が`requires`でREQ-002） | context --purpose interpret | passed／0 | REQ-002とREQ-003はどちらも距離1（最短の段数）で、文書の並びはREQ-001、REQ-002、REQ-003。REQ-002は役割`refinement`、REQ-003は役割`requirement`で、どちらも`full` |
| `SINGLE-140` | TASKを起点にした具体化の鎖（TASK-001が`addresses`でREQ-001:AC-01、TECH-002が規範文REQ-001:AC-01を、TECH-003が規範文TECH-002:AC-01を`refines`する） | context --purpose implement | passed_with_warnings／0 | 距離はTASK-001が0、REQ-001が1、TECH-002が2、TECH-003が3。TECH-002とTECH-003の規範文は制約台帳にあるので提示形式`normative`、REQ-001は役割`requirement`で`full`。未対応のTECH-002:AC-01とTECH-003:AC-01の`CTX-COVERAGE-TASK-001`が警告2件 |
| `SINGLE-141` | 置換済みの起点の後継（TECH-005が`requires`でTECH-007、TECH-009が`supersedes`でTECH-005） | context --purpose interpret | passed／0 | TECH-005は役割`advisory`で`reference`、TECH-009は役割`replacement`で距離1、TECH-007も距離1で、並びはTECH-005、TECH-007、TECH-009。ハッシュ値の材料の適用可能性はTECH-009が`replacement` |
| `SINGLE-142` | 目的`implement`で、REQ-001:AC-01を`refines`する状態`draft`のTECH-005がある（TECH-005のテスト対応がREQ-001:AC-01を`covers`し、REQ-001自身のテスト対応はない） | context --purpose implement | passed_with_warnings／0 | `refines`する状態`draft`の文書を閉包へ含めないので、文書はREQ-001だけで役割`advisory`の文書はない。TECH-005のテスト対応をテスト済みに数えず、REQ-001:AC-01は未対応・未テストで、`CTX-COVERAGE-TASK-001`と`CTX-COVERAGE-TEST-001`が警告各1件 |
| `SINGLE-172-01` | REQ-001が`requires`でREQ-002を参照し、TECH-001（規範文あり）がREQ-002:AC-01を、TECH-002（規範文あり）がREQ-001:AC-01を`refines`する（いずれも`approved`、TASKなし） | context --purpose interpret | passed／0 | 下方向の出発点は起点文書だけであり、上方向（`requires`）で着いた文書を`refines`する文書は含めない（関係・トレースモデル §6.1の2.）。文書はREQ-001（root）、REQ-002（`requirement`）、起点を`refines`するTECH-002（`refinement`）の3件で、TECH-001は閉包に入らない。参照計算Bが規範どおりの閉包を導く（実装の確認事項C91。Coreは修正前も通る） |
| `SINGLE-172-02` | `SINGLE-172-01`の入力に、TECH-002:AC-01とREQ-001:AC-01を`addresses`する`open`のTASK-001を加える | context --purpose implement | passed／0 | 同じ閉包の規則で、REQ-002（`requires`で到達）の規範文もTECH-001の規範文も対象規範文へ入らない（§6.4の4.）。文書はREQ-001、REQ-002、TECH-002、TASK-001の4件（距離は0、1、1、1で、種別の順）。対象規範文はREQ-001:AC-01とTECH-002:AC-01の2件で、どちらも対応済み・テスト済み。診断は0件 |
| `SINGLE-111-01` | ワークスペースの仕様文書にない明示の文書ID | check | failed／1 | `CTX-ROOT-MISSING-001`、終了コード4ではない |
| `SINGLE-111-02` | 所有文書はあるが規範文IDが不在 | check | failed／1 | `CTX-ROOT-MISSING-001`、所有文書の`check`へ置換しない |
| `SINGLE-111-03` | ワークスペースに存在しない、構文上妥当な仕様文書のパス | check | failed／1 | `CTX-ROOT-MISSING-001`、終了コード4ではない |
| `SINGLE-111-04` | ワークスペースの仕様文書にない明示の文書ID | verify | failed／1 | 検証対象の診断に`CTX-ROOT-MISSING-001` |
| `SINGLE-112-01` | ADR起点 | context --purpose interpret | passed／0 | 対象規範文は空 |
| `SINGLE-112-02` | ADR起点 | context --purpose implement | 結果なし／4 | 標準出力結果なし、レポートなし |
| `SINGLE-112-03` | ADR起点 | check | passed／0 | 文書検査だけを行う |
| `SINGLE-112-04` | ADR起点 | verify | 結果なし／4 | 標準出力結果なし、レポートなし |
| `SINGLE-113` | 文書IDと同じ文書の規範文IDを複数指定 | verify | passed／0 | 起点、規範文、テスト割当てを各規定時点で重複排除 |
| `SINGLE-114` | `tests`のオブジェクト配列を持つREQ | check | passed／0 | フロントマタースキーマの正例、規範例との一致 |
| `SINGLE-115-01` | 最小REQフロントマター | check | passed／0 | REQの定義を通過 |
| `SINGLE-115-02` | 最小TECHフロントマター | check | passed／0 | TECHの定義を通過 |
| `SINGLE-115-03` | 最小ADRフロントマター | check | passed／0 | ADRの定義を通過 |
| `SINGLE-115-04` | `changes`省略の最小TASKフロントマター | check | passed／0 | TASKの定義を通過、許可パス0件 |
| `SINGLE-116-01` | `title`が120のUnicodeコードポイント | check | passed／0 | 境界値を受理 |
| `SINGLE-116-02` | `title`が121のUnicodeコードポイント | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-116-03` | `title`が空文字列 | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-116-04` | `title`が空白だけ | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-116-05` | `title`が改行を含む | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-117-01` | 必須フィールドの欠如 | check | failed／1 | `SPEC-FM-REQUIRED-001`だけ |
| `SINGLE-117-02` | Core標準フィールドが`null` | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-117-03` | `tests[].covers`が空配列 | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-118-01` | スカラー配列の重複 | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-118-02` | `covers`の順だけが異なる重複したテスト要素 | check | failed／1 | キーのタプルにより`SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-118-03` | 同じテストパスでコマンドまたは`covers`が異なる | check | passed／0 | 異なるテスト対応として受理 |
| `SINGLE-119-01` | `relations`内の未知キー | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-119-02` | `tests[]`内の未知キー | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ |
| `SINGLE-119-03` | 最上位の未知フィールド | check | passed_with_warnings／0 | `SPEC-FM-UNKNOWN-001`だけ |
| `SINGLE-119-04` | `x-`拡張フィールド | check | passed／0 | 値を保持し診断なし |
| `SINGLE-120-01` | TASK `changes: []`と変更差分なし | explicit TASK check | passed／0 | 省略と同じ許可パス0件 |
| `SINGLE-120-02` | `changes`省略TASKに変更差分あり | explicit TASK check | failed／1 | `SPEC-TASK-BOUNDARY-001`だけ |
| `SINGLE-120-03` | REQに正しい型の`changes` | check | passed_with_warnings／0 | `SPEC-FM-UNAVAILABLE-001`だけ |
| `SINGLE-120-04` | REQに型不正の`changes` | check | failed／1 | `SPEC-FM-SCHEMA-001`だけ、利用不能の`warning`なし |
| `SINGLE-121` | Core 1.0の固定したハッシュ値の材料 | context | passed／0 | `digestVersion`と`resolverVersion`がともに`1.0` |
| `SINGLE-122` | 同一パスで`command`または`covers`が異なるテスト対応 | context | passed／0 | `(path, commandSortKey, covers)`の完全順序 |
| `SINGLE-123` | 同一の名前空間・`TERM`で値が異なる拡張タグ | context | passed_with_warnings／0 | `(namespace, term, valueSortKey)`の完全順序 |
| `SINGLE-124` | 非パス文字列と`argv`にバックスラッシュを含む | context --purpose verify | passed／0 | パス型フィールド以外のバックスラッシュを保持 |
| `SINGLE-125-01` | `context`のCore副作用 | context | passed／0 | リポジトリ、`HOME`、キャッシュ、一時ディレクトリへの書込み0件 |
| `SINGLE-125-02` | `doctor`のCore副作用 | doctor | passed／0 | リポジトリ、`HOME`、キャッシュ、一時ディレクトリへの書込み0件 |
| `SINGLE-125-03` | レポートなし`check`のCore副作用 | check | passed／0 | リポジトリ、`HOME`、キャッシュ、一時ディレクトリへの書込み0件 |
| `SINGLE-125-04` | 書込みなしコマンドによる`verify` | verify | passed／0 | テストプロセスを除くCore書込み0件 |
| `SINGLE-125-05` | 明示したレポート付き`check`のCore副作用 | check --report | passed／0 | 最終レポート1件だけ、一時ファイル残存0件 |
| `SINGLE-125-06` | `.spec/reports`がリポジトリ内ディレクトリへのシンボリックリンク | check --report | error／3 | `SPEC-REPORT-WRITE-001`、診断は結果・診断・終了コード §7の順、シンボリックリンク先の既存ファイル不変、一時ファイル残存0件 |
| `SINGLE-126-01` | `argv`要素が非文字列 | verify | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ、起動なし |
| `SINGLE-126-02` | `argv[0]`が空文字列 | verify | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ、起動なし |
| `SINGLE-126-03` | `argv`要素にNUL | verify | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ、起動なし |
| `SINGLE-126-04` | `argv`テンプレートが256要素超過 | verify | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ、起動なし |
| `SINGLE-126-05` | `argv`テンプレートの1要素が32 KiB超過 | verify | error／3 | `SPEC-CONFIG-SCHEMA-001`だけ、起動なし |
| `SINGLE-126-07` | `argv[1:]`に空文字列 | verify | passed／0 | 空の1引数として変更せず渡す |
| `SINGLE-126-08` | `{tests}`展開後`argv`上限超過 | verify | blocked／2 | `SPEC-VERIFY-BLOCKED-001`、起動なし、`bindingRefs: []` |
| `SINGLE-126-09` | `PATH`上に実行ファイルがない | verify | blocked／2 | `SPEC-VERIFY-BLOCKED-001`、`spawn_error`にしない |
| `SINGLE-126-10` | 標準入力を読むコマンド | verify | passed／0 | nullデバイスから即時`EOF` |
| `SINGLE-126-11` | ロケールと任意の環境変数を読むコマンド | verify | passed／0 | 起動環境を継承し、`PWD`だけ実効の作業ディレクトリ |
| `SINGLE-126-12` | 子孫プロセスが標準出力／標準エラー出力のファイルディスクリプタを保持 | verify | error／3 | タイムアウト到達から5秒以内、`EOF`を待たない |
| `SINGLE-126-13` | タイムアウトしたテスト割当ての後に独立したテスト割当て | verify | error／3 | 後続のテスト割当てを実行して結果を保持 |
| `SINGLE-126-14` | 不正UTF-8、CR、ESC、C0／DEL／C1 | verify | passed／0 | U+FFFD、LF、`\\uNNNN`へ決定論的変換 |
| `SINGLE-126-15` | 環境の秘密情報と定型の秘密情報がチャンク境界をまたぐ | verify | passed／0 | 全対象を`[REDACTED]`へ置換し生値なし |
| `SINGLE-126-16` | 伏せ字化で公開文字列が64 KiB超 | verify | passed／0 | コードポイント境界での末尾保持、`raw`が上限内なら切り詰めフラグは`false` |
| `SINGLE-127-01` | `--format`を2回指定 | check | 結果なし／4 | 同じ値でも重複オプションとして操作開始前に拒否 |
| `SINGLE-127-02` | `--full`を2回指定 | check | 結果なし／4 | 重複フラグとして操作開始前に拒否 |
| `SINGLE-127-03` | 異なる`--expand`を反復 | context | passed／0 | 反復を受理し、正規ID辞書順 |
| `SINGLE-127-04` | 同じ`--expand`値を反復 | context | passed／0 | 1件へ重複排除 |
| `SINGLE-127-05` | 空文字列の明示対象 | check | 結果なし／4 | 引数なしの`check`へ置換しない |
| `SINGLE-127-06` | 起点0件の`context` | context | 結果なし／4 | 操作結果とレポートなし |
| `SINGLE-127-07` | `--workspace`の値が空文字列 | doctor | 結果なし／4 | オプション値の不足と同じく操作開始前に拒否 |
| `SINGLE-127-08` | `--timeout 0` | verify | 結果なし／4 | 下限外 |
| `SINGLE-127-09` | `--timeout 3601` | verify | 結果なし／4 | 上限外 |
| `SINGLE-127-10` | `--timeout +1` | verify | 結果なし／4 | 非正規の十進表記 |
| `SINGLE-127-11` | `--report=out.json` | check | 結果なし／4 | 未知オプション形式、任意のパスへ書かない |
| `SINGLE-127-12` | `--format json --report` | check | passed／0 | 両オプションを受理し、標準出力JSONと規定のレポートを生成 |
| `SINGLE-127-13` | ワークスペースの仕様文書にない構文上妥当な起点 | context | failed／1 | `CTX-ROOT-MISSING-001`、終了コード4ではない |
| `SINGLE-127-14` | カタログにない`--workspace` | doctor | 結果なし／4 | ワークスペース探索後、公開操作結果なし |
| `SINGLE-127-15` | Git 2.29を解決 | doctor | passed_with_warnings／0 | Git不在へ縮退し、下限値は詳細設計から取得 |
| `SINGLE-127-16` | Git 2.30を解決 | doctor | passed／0 | 下限境界を利用可能として扱う |
| `SINGLE-127-17` | Coreパッケージのメタデータ | package test | accepted／0 | 配布物、`import`パッケージ、CLI名は`bitz`、`requires-python`は3.12以上 |
| `SINGLE-127-18` | ビルドのメタデータとロックファイル | package test | accepted／0 | ランタイム依存は標準ライブラリと、厳密にロックしたYAMLライブラリ1つだけ |
| `SINGLE-127-19` | CPython 3.12でCoreを起動 | doctor | passed／0 | 3.12で利用できない構文／標準ライブラリのAPIへの依存なし |
| `SINGLE-127-20` | `--help` | なし | 結果なし／0 | 標準出力は空でなく、UTF-8で、改行で終わる。標準エラー出力は空。結果とレポートなし（Core実行環境・CLI基盤契約 §5.1） |
| `SINGLE-127-21` | `--help --no-such-option` | なし | 結果なし／0 | 最初の要素が`--help`なら後に続く要素を見ない。`SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-22` | `--help --version` | なし | 結果なし／0 | 最初の要素が`--help`なので`--help`として扱う。`SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-23` | `check --help` | check | 結果なし／0 | `SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-24` | `context --help`（起点なし） | context | 結果なし／0 | 起点0件の引数不正（`SINGLE-127-06`）にしない。`SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-25` | `verify --help` | verify | 結果なし／0 | `SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-26` | `doctor --help` | doctor | 結果なし／0 | `SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-27` | `check --no-such-option --help` | check | 結果なし／0 | `--help`が未知のオプションより優先する |
| `SINGLE-127-28` | `verify REQ-001 --help --timeout` | verify | 結果なし／0 | `--help`が値の不足より優先する |
| `SINGLE-127-29` | `context REQ-001 --purpose --help` | context | 結果なし／0 | 値の位置の要素も`--help`と完全に一致すれば`--help`として扱う |
| `SINGLE-127-30` | `check --full --full --help` | check | 結果なし／0 | `--help`が重複したフラグより優先する |
| `SINGLE-127-31` | `check "" --help`（空文字列の位置引数） | check | 結果なし／0 | `--help`が空文字列の位置引数より優先する |
| `SINGLE-127-32` | `doctor --help --help` | doctor | 結果なし／0 | `--help`の反復を重複として扱わない |
| `SINGLE-127-33` | `foo --help` | なし | 結果なし／4 | 未知の操作。標準出力は空、標準エラー出力は`bitz: `で始まる空でない1行 |
| `SINGLE-127-34` | `--version` | なし | 結果なし／0 | 標準出力は`bitz <major>.<minor>.<patch>`（Core 1.1.0 は `bitz 1.1.0`）とLFの1行（`doctor`の結果の`core.version`と同じ値。パッチ部は§4により比べない）。標準エラー出力は空。結果とレポートなし |
| `SINGLE-127-35` | `--version check` | なし | 結果なし／4 | `--version`はほかの要素を伴えば受け付けない。`SINGLE-127-33`と同じ出力の契約 |
| `SINGLE-127-36` | `check --version` | check | 結果なし／4 | 未知のオプション。標準エラー出力は`bitz: check: `で始まる1行 |
| `SINGLE-127-37` | `--version --version` | なし | 結果なし／4 | `SINGLE-127-33`と同じ出力の契約 |
| `SINGLE-127-38` | `check --help=1` | check | 結果なし／4 | `--help`と完全に一致しない。`--name=value`形式の未知のオプション。`SINGLE-127-36`と同じ出力の契約 |
| `SINGLE-127-39` | `--help`。`.spec/bitz.yaml`がないGitのリポジトリ | なし | 結果なし／0 | ワークスペースの外でも同じ。`SINGLE-127-20`と同じ出力の契約、ファイルの作成0件 |
| `SINGLE-127-40` | `--version`。`SINGLE-127-39`と同じ入力 | なし | 結果なし／0 | `SINGLE-127-34`と同じ出力の契約、ファイルの作成0件 |
| `SINGLE-127-41` | `doctor --help`。`.spec/bitz.yaml`がなく、Gitのリポジトリでもないディレクトリ | doctor | 結果なし／0 | `SINGLE-127-20`と同じ出力の契約、ファイルの作成0件 |
| `SINGLE-127-42` | `--version`。`SINGLE-127-41`と同じ入力 | なし | 結果なし／0 | `SINGLE-127-34`と同じ出力の契約、ファイルの作成0件 |
| `SINGLE-127-43` | `check --help`。設定のYAMLの構文が不正（`SINGLE-170-01`と同じ設定） | check | 結果なし／0 | 設定を読まない（`SPEC-CONFIG-SCHEMA-001`の停止にしない）。`SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-44` | `--version`。`SINGLE-127-43`と同じ入力 | なし | 結果なし／0 | 設定を読まない。`SINGLE-127-34`と同じ出力の契約 |
| `SINGLE-127-45` | `check --format json --report --help` | check | 結果なし／0 | 操作を始めず、レポート0件。`SINGLE-127-20`と同じ出力の契約 |
| `SINGLE-127-46` | `verify REQ-001 --report --help` | verify | 結果なし／0 | 操作を始めず、レポート0件。`SINGLE-127-20`と同じ出力の契約 |

### 6.13 規範文IDの文書一致と`local-id`の文法

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-128` | `approved`のREQ-001中の`[REQ-002:AC-01]` | check | failed／1 | `EAI-CORE-ID-001`、文書部分の不一致の要約 |
| `SINGLE-129` | `draft`のREQ-001中の`[REQ-002:AC-01]` | check | failed／1 | `EAI-CORE-ID-001`、`draft`でも重大度`error` |
| `SINGLE-130` | `local-id`の先頭が小文字の`[REQ-001:ac1]` | check | failed／1 | `EAI-CORE-ID-001`、形式不正の要約 |
| `SINGLE-131` | `local-id`に区切りのハイフンと数字がない`[REQ-001:AC1]` | check | failed／1 | `EAI-CORE-ID-001`、形式不正の要約 |
| `SINGLE-132` | `local-id`が複数のハイフンを含む`[REQ-001:A-B-01]` | check | passed／0 | ADR-054の境界を誤遮断しない |

### 6.14 単一ワークスペースの`--workspace`と宣言のない`--all-workspaces`

単一ワークスペースの`--workspace`は、設定がない場合と同一性を構成できない場合に値を比べない（Core実行環境・CLI基盤契約 §6）。`multiWorkspace`を宣言しない設定の`--all-workspaces`は、
複合ワークスペースを発見できず引数不正になる（複合ワークスペース仕様 §8）。いずれも実装の確認事項C73・C64で、既存の`--workspace`のfixtureは`SINGLE-127-14`（同一性を構成できる設定で、カタログにない値）だけだった。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-170-01` | 設定のYAMLの構文が不正（閉じられていないフロー配列`workspace: [`）。`REQ-001`がある（基準版のコミットあり） | check --workspace app --full --base HEAD | error／3 | 同一性を構成できないので`app`を比べず、`--workspace`なしと同じ停止の結果を返す。診断は`SPEC-CONFIG-SCHEMA-001`（`error`／`error`、summary「設定YAMLの構文が不正です」）の1件で、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml}`、`workspace`は`{null, .}`、`scope`は`full`、`checkedDocumentCount`と`checkedStatementCount`は0。修正前のCoreは結果を作らず終了コード4 |
| `SINGLE-170-02` | 設定の`language`が整数`42`（型の不正。`SINGLE-092`と同じ入力） | doctor --workspace app | error／3 | `SINGLE-092`と同じ結果を返す（`app`を比べない）。診断は`SPEC-CONFIG-SCHEMA-001`（`error`／`error`）の1件、`source`は`{file, null, .spec/bitz.yaml, key: language}`、`checks[]`の`config`は`error`。修正前のCoreは終了コード4 |
| `SINGLE-170-03` | 既定値`root`の設定（`workspace.id`なし）。`REQ-001`がある（基準版のコミットあり） | context REQ-001 --workspace app | 結果なし／4 | 対照: 同一性を構成できる（既定値`root`）ので、一致しない`app`は引数不正。結果もレポートも作らず、標準エラー出力は`bitz: context: `で始まる1行。修正前のCoreも通る |
| `SINGLE-170-04` | `.spec/bitz.yaml`がない。`REQ-001`がある（基準版のコミットあり） | verify --workspace app REQ-001 | blocked／2 | 設定がないので`app`を比べず、設定の不在の停止の結果を返す。診断は`SPEC-WORKSPACE-MISSING-001`（`blocked`、`source`は`{environment, workspace, .}`）の1件だけ。`workspace`は`{null, .}`、`scope`は`selected`、`targetResults`と`commands`は空、`revision`は`commit`と`dirty: false`。修正前のCoreは終了コード4 |
| `SINGLE-170-05` | 既定値`root`の設定（`multiWorkspace`なし）。`REQ-001`がある（基準版のコミットあり） | check --all-workspaces --base HEAD | 結果なし／4 | `multiWorkspace`を宣言しないので複合ワークスペースを発見できず、引数不正。結果もレポートも作らず、標準エラー出力は`bitz: check: `で始まる1行。修正前のCoreは`root`だけを処理して`passed`／0で成功した |
| `SINGLE-170-06` | 既定値`root`の設定（`multiWorkspace`なし）と、入れ子の`services/api/.spec/bitz.yaml`（`workspace.id: api`）。基準版のコミットあり | doctor --all-workspaces | 結果なし／4 | 入れ子の`.spec`があっても、ルートの設定が宣言しなければ引数不正。標準エラー出力は`bitz: doctor: `で始まる1行。修正前のCoreは入れ子の設定を`SPEC-MULTI-UNREGISTERED-001`として`blocked`／2にした |
| `SINGLE-170-07` | `schemaVersion`が`2.0`（Coreが対応するメジャーバージョンは1）で、`multiWorkspace`なしの設定。`REQ-001`がある（基準版のコミットあり） | verify --all-workspaces | 結果なし／4 | 構文、型、必須フィールド、IDの検査を通過したルートの設定は、版の非対応でも宣言がなければ発見できず、引数不正。標準エラー出力は`bitz: verify: `で始まる1行。修正前のCoreはスキーマの版の非対応（`SPEC-CONFIG-SCHEMA-001`）の`blocked`／2を返した |
| `SINGLE-170-08` | `SINGLE-170-01`と同じ入力（設定のYAMLの構文が不正） | check --all-workspaces --base HEAD | error／3 | 対照: 設定を読めないので宣言の有無を判定できず、候補を発見した後の不適合として全体事前検査の停止の結果を返す（引数不正にしない）。診断は`SPEC-CONFIG-SCHEMA-001`の1件で`source`は`SINGLE-170-01`と同じ、`multiWorkspace`は`{null, .}`、`workspaces`は空、`scope`は`all-workspaces`。修正前のCoreも通る |

### 6.15 フロントマターのパスのglobの文字

仕様文書に記録するパスは、globの文字`*?[]`を禁止する（ワークスペース・設定仕様 §9、文書種別・本文テンプレートの`changes`）。フロントマターのパス（`implements`、`changes`、`tests[].path`）は、
修正前は閉じ括弧`]`を除く3つしか拒否せず、`]`だけを含むパスを受理した（実装の確認事項C43。メンバーのパス、除外のパス、`cwd`は4つを拒否していた）。
いずれも入力は、基準版のコミットへ入れた最小設定と対象の文書1件で、操作は`check --full --base HEAD`である。違反の診断は`SPEC-FM-SCHEMA-001`（`error`／`failed`）の1件で、
文書をスキップするので`checkedDocumentCount`と`checkedStatementCount`は0（`SINGLE-120-04`と同じ形）。`source`は`{kind: file, workspaceId: root, path: 仕様文書, key: フィールド}`である。
`summary`は、型の不正（`SINGLE-088`・`SINGLE-120-04`の「…は文字列が必要です」「…は文字列の配列が必要です」）とは別に、パスの字句の違反として「フロントマターのフィールド{key}のパスの形式が不正です」とする
（実装の確認事項C85。ADR-062 Decision 2の承認。出力文言の対応表の#48・#49は型の不正の文言で、変えない）。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-171-01` | `approved`のREQ-001（規範文`AC-01`）の`implements: ["src/a]b.py"]`。`src/a]b.py`は通常のファイルとして基準版のコミットに含む | check --full --base HEAD | failed／1 | 閉じ括弧だけを含むパスも、globの文字として拒否する。診断は`SPEC-FM-SCHEMA-001`（summary「フロントマターのフィールドimplementsのパスの形式が不正です」、キー`implements`）の1件だけで、実ファイルがあるので不在の診断は重ならない。修正前のCoreは文書を受理して`passed`／0（`checkedDocumentCount`は1） |
| `SINGLE-171-02` | `open`のTASK-001の`changes: ["src/a]b.py"]`。`src/a]b.py`は通常のファイルとして基準版のコミットに含む | check --full --base HEAD | failed／1 | `changes`も同じ。診断は`SPEC-FM-SCHEMA-001`（summary「フロントマターのフィールドchangesのパスの形式が不正です」、キー`changes`）の1件だけ。修正前のCoreは`passed`／0 |
| `SINGLE-171-03` | `approved`のREQ-001（規範文`AC-01`）の`tests: [{path: tests/t]x.py, covers: [REQ-001:AC-01], command: default}]`。`tests/t]x.py`は通常のファイルとして基準版のコミットに含み、設定にコマンド`default`を定義する | check --full --base HEAD | failed／1 | `tests[].path`も同じ。診断は`SPEC-FM-SCHEMA-001`（summary「フロントマターのフィールドtests[0].pathのパスの形式が不正です」、キー`tests[0].path`）の1件だけ。修正前のCoreは`passed`／0 |
| `SINGLE-171-04` | `SINGLE-171-01`と同じ形で、`implements: ["src/a*b.py"]`（`*`。実ファイルは置かない） | check --full --base HEAD | failed／1 | 対照: アスタリスクも拒否する。字句の検査が実在の検査より前なので、診断は`SINGLE-171-01`と同じ1件だけ。C85の修正前のCoreも拒否するが、summaryが型の不正と同じ旧い文言なので、期待と一致しない |
| `SINGLE-171-05` | `SINGLE-171-02`と同じ形で、`changes: ["src/a?b.py"]`（`?`。実ファイルは置かない） | check --full --base HEAD | failed／1 | 対照: 疑問符も拒否する。診断は`SINGLE-171-02`と同じ1件だけ。C85の修正前のCoreも拒否するが、summaryが旧い文言なので、期待と一致しない |
| `SINGLE-171-06` | `SINGLE-171-03`と同じ形で、`tests[0].path`が`tests/t[x.py`（`[`。実ファイルは置かない） | check --full --base HEAD | failed／1 | 対照: 開き括弧も拒否する。診断は`SINGLE-171-03`と同じ1件だけ。C85の修正前のCoreも拒否するが、summaryが旧い文言なので、期待と一致しない |
| `SINGLE-171-07` | `approved`のREQ-001の`implements: ["src/a(1){2}!.py"]`と、`tests[0].path`が`tests/t(1){2}!.py`（`*?[]`以外の記号`(){}!`を含む。実ファイルは基準版のコミットに含み、設定にコマンド`default`を定義する） | check --full --base HEAD | passed／0 | 対照: globの文字は`*?[]`の4つだけで、ほかの記号は拒否しない。診断は0件。`checkedDocumentCount`は1、`checkedStatementCount`は1。修正前のCoreも通る |
| `SINGLE-171-08` | `open`のTASK-001の`changes: ["src/a(1){2}!.py"]`（実ファイルは基準版のコミットに含む） | check --full --base HEAD | passed／0 | 対照: `changes`も`*?[]`以外の記号を拒否しない。診断は0件。`checkedDocumentCount`は1、`checkedStatementCount`は0。修正前のCoreも通る |

### 6.16 パスの字句（空のセグメント、末尾の`/`、制御文字、`.`のセグメント）

仕様文書に記録するパスは、絶対パス、`.`と`..`のセグメント、空のセグメント（`a//b`と末尾の`/`。TASKの`changes`のディレクトリの接頭辞の末尾の`/`1つだけを除く）、
NULを含む制御文字（U+0000〜U+001F、U+007F）、globの文字`*?[]`を禁止する（ワークスペース・設定仕様 §9。実装の確認事項C101〜C103）。制御文字は`cwd`
（同 §6）、メンバーのパスと除外のパス（複合ワークスペース仕様 §2）にも禁止する。修正前のCoreは、フロントマターのパスの空のセグメントと末尾の`/`、NUL以外の制御文字
（`cwd`、メンバーのパス、除外のパスを含む）を受理した。制御文字は、YAMLの二重引用符のエスケープ（`\t`、`\n`、`\0`、`\u007f`）で書く。制御文字を含むファイル名は置かない
（パスに対応する実ファイルがなければ、修正前のCoreは字句を通した後の実在の検査で別の診断になる）。フロントマターのケースの入力は、基準版のコミットへ入れた最小設定と対象の文書1件で、
操作は`check --full --base HEAD`、違反の診断は`SPEC-FM-SCHEMA-001`（`error`／`failed`、summaryは承認済みの「フロントマターのフィールド{key}のパスの形式が不正です」）の1件、
文書をスキップするので`checkedDocumentCount`と`checkedStatementCount`は0（`SINGLE-171`と同じ形）である。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-173-01` | `approved`のREQ-001（規範文`AC-01`）の`implements: ["src//a.py"]`（空のセグメント）。`src/a.py`は通常のファイルとして基準版のコミットに含む | check --full --base HEAD | failed／1 | 診断は`SPEC-FM-SCHEMA-001`（キー`implements`）の1件だけ。修正前のCoreは文書を受理して`passed`／0 |
| `SINGLE-173-02` | `approved`のREQ-001の`tests[0].path`が`tests/t.py/`（末尾の`/`。`tests/t.py`は通常のファイルとして基準版のコミットに含み、設定にコマンド`default`を定義する） | check --full --base HEAD | failed／1 | 診断はキー`tests[0].path`の1件だけ。修正前のCoreは「テストのパスが存在しません」（`SPEC-PATH-INVALID-001`） |
| `SINGLE-173-03` | `open`のTASK-001の`changes: ["src//"]`（空のセグメント。`src/a.py`を基準版のコミットに含む） | check --full --base HEAD | failed／1 | 末尾の`/`1つを許す`changes`でも、空のセグメントは拒否する。診断はキー`changes`の1件だけ。修正前のCoreは`passed`／0 |
| `SINGLE-173-04` | `open`のTASK-001の`changes: ["src/"]`（ディレクトリの接頭辞の末尾の`/`1つ。`src/a.py`を基準版のコミットに含む） | check --full --base HEAD | passed／0 | 対照: 診断は0件。`checkedDocumentCount`は1、`checkedStatementCount`は0。`SINGLE-035-02`も`changes: [src/]`を受理する。修正前のCoreも通る |
| `SINGLE-173-05` | `approved`のREQ-001の`implements: ["src/a\tb.py"]`（タブ。実ファイルなし） | check --full --base HEAD | failed／1 | 制御文字を拒否する。診断はキー`implements`の1件だけ。修正前のCoreは「実装パスが存在しません」（`SPEC-PATH-INVALID-001`） |
| `SINGLE-173-06` | `open`のTASK-001の`changes: ["src/a\nb/"]`（改行。`changes`は対象の存在を要求しない） | check --full --base HEAD | failed／1 | 診断はキー`changes`の1件だけ。修正前のCoreは`passed`／0 |
| `SINGLE-173-07` | `approved`のREQ-001の`tests[0].path`が`tests/t\u007f.py`（DEL U+007F。実ファイルなし。設定にコマンド`default`を定義する） | check --full --base HEAD | failed／1 | 制御文字の上限（U+007F）を拒否する。診断はキー`tests[0].path`の1件だけ。修正前のCoreは「テストのパスが存在しません」 |
| `SINGLE-173-08` | `approved`のREQ-001の`implements: ["src/a\0b.py"]`（NUL。実ファイルなし） | check --full --base HEAD | failed／1 | 対照: 診断はキー`implements`の1件だけ。修正前のCoreも拒否する |
| `SINGLE-173-09` | `approved`のREQ-001の`implements: ["src/a b.py"]`（空白U+0020は制御文字ではない。実ファイルあり） | check --full --base HEAD | passed／0 | 対照: 診断は0件。`checkedDocumentCount`は1、`checkedStatementCount`は1。修正前のCoreも通る |
| `SINGLE-173-10` | `approved`のREQ-001の`implements: ["src/./a.py"]`（`.`のセグメント。確認事項C103。`src/a.py`を基準版のコミットに含む） | check --full --base HEAD | failed／1 | 対照: 診断はキー`implements`の1件だけ。`.`のセグメントは修正前から拒否する |
| `SINGLE-173-11` | `SINGLE-167-01`と同じ入力（`SINGLE-042`のcorpus。インデックスにステージ）の`cwd`を`"tests\t"`（タブ）に替える | verify REQ-001 | error／3 | 制御文字を含む`cwd`は、設定の検査で止まる。結果は`SINGLE-167-01`と同じ（`SPEC-CONFIG-SCHEMA-001`の1件、summary「作業ディレクトリのパスの形式が不正です」）。修正前のCoreは設定の検査を通し、「コマンドの作業ディレクトリが利用できません」（`SPEC-VERIFY-BLOCKED-001`、`blocked`／2） |
| `SINGLE-173-12` | `SINGLE-173-11`と同じ入力。`cwd`が`"tests\0"`（NUL） | verify REQ-001 | error／3 | 対照: 結果は`SINGLE-173-11`と同じ。修正前のCoreも拒否する |

### 6.17 字句のパスでの所有と包含（シンボリックリンクを辿らない、上位のディレクトリのシンボリックリンク、テストと実効`cwd`）

パスは、字句のパス（基準のルートから数えたセグメントの列。各セグメントをUnicode NFCへ正規化したもの）だけで扱い、シンボリックリンクを辿らない（[安全な入出力・互換性 §6](02_安全な入出力・互換性.md#6-正規パス)、
[ADR-071](../../02.設計書/10_決定記録/ADR-071_パスと所有の境界をGitに倣い強い関係の閉包を辺の向きごとの到達可能性で定める.md) Decision 1。実装の確認事項C88・C90・C109、N1・N3）。
2026-11-15にADR-071で書き直す前は、上位のディレクトリのシンボリックリンクを解決した実パス（ADR-042）で判定し、リンク先が所有領域の中なら許していた。次の期待値は、ADR-051の期待値の訂正として、規範の書き直しに合わせて訂正した
（管理者の承認済み。根拠はADR-071と書き直した規範文）。

- `implements`と`tests[].path`は、通常のファイルとして存在するときだけ存在するパスとして扱う。途中または末端がシンボリックリンクのパスは、リンク先が同じ所有領域の中でも外でも、存在しないパスと同じに扱い、
  診断`SPEC-PATH-INVALID-001`（`error`／`failed`、summaryは承認済みの「実装パスが存在しません」「テストのパスが存在しません」。キーは`implements`、`tests[0].path`）とする。単一ワークスペースと複合ワークスペースで同じである。
- 所有は、字句のパスのセグメント単位の包含で判定する。字句のパスが別のワークスペースの所有領域にあれば`SPEC-MULTI-OWNERSHIP-001`（`MULTI-061-02`）。
- `verify`が使うテスト対応のテストのパスも同じ規則で検査し（`verify` §4の4.）、不正なら検証対象を`failed`、`bindingRefs: []`にして、テストを起動しない。この検査は、起動前の検査
  （`VERIFY-CWD-UNAVAILABLE`、`VERIFY-TEST-OUTSIDE-CWD`）より前に行う。
- 実効`cwd`がディレクトリとして存在しなければ（途中または末端がシンボリックリンクを含む）、`VERIFY-CWD-UNAVAILABLE`（`SPEC-VERIFY-BLOCKED-001`、`blocked`、`skip-binding`、`source`は設定ファイルの`verify.commands.<名前>.cwd`、
  summaryは承認済みの「コマンドの作業ディレクトリが利用できません」）。`cwd`の判定は、テストのパスと`cwd`の包含の判定の前提なので、`cwd`が利用できなければ、テストのパスが`cwd`の配下にないことは判定しない。
  単一ワークスペースでは、字句の検査を通った`cwd`は常にルートの配下にあるので、所有の違反は生じない（`VERIFY-CWD-OUTSIDE`は診断レジストリから除いた）。
- 存在するテストのパスが実効`cwd`の字句の配下にないときは`VERIFY-TEST-OUTSIDE-CWD`（`SPEC-VERIFY-BLOCKED-001`、`blocked`、summary「テストのパスが実効の作業ディレクトリの配下にありません」）。包含は、テストのパスと`cwd`の字句のパスのセグメントの境界で判定する。
  `source`は、配下にないテストのパスを宣言した仕様文書（複数あればパスの辞書順で最初の文書）、`key`はその文書の`tests[i].path`（配下にないテストが複数あれば最小の添字）で、テスト割当てごとに1件とする（`verify` §5.1）。
  このfixtureは`SINGLE-179-13`・`14`が固定する。

リポジトリの外のディレクトリは、fixtureがサンドボックスの外へ書けないので、ホストの`/usr/bin`を指す絶対パスのシンボリックリンクで置く（`/usr/bin/env`は通常のファイルで、監査が確かめる）。
同じ性質をホストに依存せず押さえるのが、ワークスペースのルートを`pkg`にした`SINGLE-174-05`・`06`である。入力は`SINGLE-001`の最小設定と対象のREQ 1件（`check`）、`SINGLE-042`のcorpus（`verify`）。
「修正前のCore」は、規範の書き直しの前の`968bc84`（実パスで判定する）を指す。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-174-01` | `approved`のREQ-001（規範文`AC-01`）の`tests[0].path`が`ext/env`。`ext`は`/usr/bin`を指すシンボリックリンク（リポジトリの外）。設定にコマンド`default`を定義する | check --full --base HEAD | failed／1 | 診断は`SPEC-PATH-INVALID-001`（キー`tests[0].path`、summary「テストのパスが存在しません」）の1件だけ。`checkedDocumentCount`と`checkedStatementCount`は1。修正前のCoreも通る |
| `SINGLE-174-02` | REQ-001の`implements: [ext/env]`。`ext -> /usr/bin` | check --full --base HEAD | failed／1 | 診断は`SPEC-PATH-INVALID-001`（キー`implements`、summary「実装パスが存在しません」）の1件だけ。修正前のCoreも通る |
| `SINGLE-174-03` | REQ-001の`tests[0].path`が`ext/t.py`。`ext -> real`（ワークスペースの中）、`real/t.py`は通常のファイル | check --full --base HEAD | failed／1 | 上位のディレクトリのシンボリックリンクは、リンク先がワークスペースの中でも辿らない。診断は`SPEC-PATH-INVALID-001`（キー`tests[0].path`）の1件だけ。2026-11-15に`passed`（対照）から訂正した（ADR-051）。修正前のCoreは`passed`／0 |
| `SINGLE-174-04` | REQ-001の`implements: [ext/a.py]`。`ext -> real`、`real/a.py`は通常のファイル | check --full --base HEAD | failed／1 | `implements`も同じ。診断は`SPEC-PATH-INVALID-001`（キー`implements`）の1件だけ。同上の訂正。修正前のCoreは`passed`／0 |
| `SINGLE-174-05` | ワークスペースのルートが`pkg`（リポジトリのルートの下。`pkg/.spec/`を持つ）。REQ-001の`tests[0].path`が`ext/t.py`。`pkg/ext -> ../shared`（リポジトリの中でワークスペースの外）、`shared/t.py`は通常のファイル（`pkg`で実行） | check --full --base HEAD | failed／1 | 診断は`SPEC-PATH-INVALID-001`（キー`tests[0].path`）の1件だけ。ワークスペースのルートが基準になり、リンク先に関係なく途中のリンクは存在しないパスと同じ。修正前のCoreも通る |
| `SINGLE-174-06` | `SINGLE-174-05`と同じ配置で、REQ-001の`implements: [ext/a.py]`、`shared/a.py` | check --full --base HEAD | failed／1 | 診断は`SPEC-PATH-INVALID-001`（キー`implements`）の1件だけ。修正前のCoreも通る |
| `SINGLE-174-07` | `SINGLE-042`のcorpusで、コマンド`default`の`cwd`が`inner`（`inner -> real`）、TECH-001のテストが`real/test_auth.py`、`real/test_session.py`（実在する通常のファイル。字句では`cwd`の外） | verify REQ-001 | blocked／2 | 末端がシンボリックリンクの`cwd`は、リンク先がワークスペースの中でもディレクトリとして存在しない。診断は`VERIFY-CWD-UNAVAILABLE`（`SPEC-VERIFY-BLOCKED-001`、`source`は設定ファイルの`verify.commands.default.cwd`）の最上位に1件（`SINGLE-167-07`と同じ形）。`REQ-001`は`blocked`、`bindingRefs`と`commands`は空。テストが字句で`cwd`の外にあることは、`cwd`が前提なので判定しない。2026-11-15に`passed`から訂正した（ADR-051）。修正前のCoreは`passed`／0 |
| `SINGLE-174-08` | `cwd`が`tests`、TECH-001のテストが`tests/link/test_auth.py`、`tests/link/test_session.py`（`tests/link -> ../other`。途中のセグメントがシンボリックリンク。`other`はワークスペースの中） | verify REQ-001 | failed／1 | テストのパスの途中のシンボリックリンクは、リンク先がワークスペースの中でも存在しないパスと同じ（`verify` §4の4.）。`REQ-001`の`diagnostics`に`SPEC-PATH-INVALID-001`（`source`は`{file, root, .spec/technical/TECH-001.md, tests[0].path}`と`tests[1].path`、summary「テストのパスが存在しません」）の2件。`bindingRefs`と`commands`は空、最上位の`diagnostics`は空。2026-11-15に`blocked`（`VERIFY-TEST-OUTSIDE-CWD`）から訂正した（ADR-051）。修正前のCoreは`blocked`／2 |
| `SINGLE-174-09` | `cwd`が`tests`、TECH-001の`tests[0]`が`tests/test_ok.py`（正しい）、`tests[1]`が`tests/link/test_auth.py`、TECH-002（`REQ-001`を`refines`）の`tests[0]`が`tests/link/test_auth.py`。同じコマンド`default`。`tests/link -> ../other` | verify REQ-001 | failed／1 | 違反したエントリごとに、宣言した仕様文書とキーを発生元にして1件ずつ返す（TECH-001の`tests[1].path`、TECH-002の`tests[0].path`の2件。パスの辞書順）。正しい`tests[0]`の診断はない。`bindingRefs`と`commands`は空。同上の訂正（`blocked`から）。修正前のCoreは`blocked`／2 |
| `SINGLE-174-10` | `cwd`が`.`、TECH-001のテストが`ext/test_auth.py`、`ext/test_session.py`（`ext -> real`） | verify REQ-001 | failed／1 | `cwd`が`.`でも、テストのパスの途中のシンボリックリンクは存在しないパスと同じ。診断は`SPEC-PATH-INVALID-001`（TECH-001の`tests[0].path`と`tests[1].path`）の2件。`bindingRefs`と`commands`は空。2026-11-15に`passed`（対照）から訂正した（ADR-051）。修正前のCoreは`passed`／0 |

`SINGLE-174-07`は`cwd`がシンボリックリンクで、テストが字句では`cwd`の外にもあるが、`cwd`の判定が前提なので`cwd`の1件だけを返す（`cwd`が利用できなければ、`cwd`との包含は判定できない。
複合ワークスペース仕様 §5.1の`cwd`の判定と、`MULTI-051-01`の記述と同じ）。

### 6.18 `verify`が使うテスト対応のテストのパスと`covers`の検査

`verify`は、その検証対象が使うテスト対応（対象規範文を`covers`するテスト対応。規範文のないTECHは文書単位の`tests`）のテストのパスの存在と所有境界、`covers`の妥当性を、`check`と同じ規則で検査する
（[`verify` §4の4.](../03_操作仕様/03_verify.md#4-処理)。実装の確認事項N2・C92、PR-cの独立レビューのM1）。違反は`check`と同じ診断（`SPEC-PATH-INVALID-001`、複合ワークスペースで所有領域の外は`SPEC-MULTI-OWNERSHIP-001`、
`covers`は`SPEC-TEST-COVERAGE-001`。文言と発生元は同じ。承認済みの文言「テストのパスが存在しません」「フィールドcoversの参照先が存在しないか、対応できません」）を検証対象の`diagnostics`へ返し、
その検証対象は`failed`、`bindingRefs: []`で、テストを起動せず、独立した検証対象は続ける。コンテキストは完成するので、`contextDigest`と`statements`は値を持つ。使わないテスト対応と`implements`は検査しない。
入力は`SINGLE-042`のcorpus（`REQ-001`の`MUST`と`SHOULD`の規範文、規範文のないTECH-001。コマンド`default`）を基にする。違反するエントリは、正しいエントリと同じ規範文を`covers`する
（正しいエントリが規範文を数えるので、違反したエントリをカバレッジに数えるかどうかに依存しない）。リポジトリの外のディレクトリは、ホストの`/usr/bin`を指す絶対パスのシンボリックリンクで置く（`/usr/bin/env`がファイルへ解決する前提）。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-175-01` | TECH-001の`tests[2].path`が存在しない`tests/nope.py`（`REQ-001:AC-01`を`covers`。`tests[0]`・`[1]`は正しい）。インデックスにステージ | verify REQ-001 | failed／1 | `REQ-001`は`failed`で、診断は`SPEC-PATH-INVALID-001`（`source`は`{file, root, .spec/technical/TECH-001.md, tests[2].path}`、summary「テストのパスが存在しません」）の1件。`bindingRefs`は空、`commands`は空（`tests/test_auth.py`も起動しない）。`statements`は`REQ-001:AC-01`・`AC-02`。修正前のCoreは`passed`／0 |
| `SINGLE-175-02` | `tests[2].path`がディレクトリ`tests/suite`（中に通常のファイルがある） | verify REQ-001 | failed／1 | 結果は`SINGLE-175-01`と同じ。ディレクトリは通常のファイルではないので不在と同じに扱う。修正前のCoreは`passed`／0 |
| `SINGLE-175-03` | `tests[2].path`が`ext/env`。`ext`は`/usr/bin`を指すシンボリックリンク（リポジトリの外） | verify REQ-001 | failed／1 | 結果は`SINGLE-175-01`と同じ。上位のディレクトリのシンボリックリンクがワークスペースの外へ解決するパスは、存在しないパスと同じ（ワークスペース・設定仕様 §9）。修正前のCoreは`blocked`／2 |
| `SINGLE-175-04` | TECH-001（`REQ-001`を`refines`、正しいテスト2件）に加え、TECH-002が`TECH-001`だけを`refines`し、`tests[0]`が`REQ-001:AC-02`を`covers`する（推移的） | verify REQ-001 | failed／1 | 診断は`SPEC-TEST-COVERAGE-001`の1件（`source`は`{file, root, .spec/technical/TECH-002.md, tests[0].covers}`、証拠`REQ-001:AC-02`）。直接`refines`していない規範文は`covers`に指定できない（(a)〜(c)）。`bindingRefs`と`commands`は空。修正前のCoreは`passed`／0 |
| `SINGLE-175-05` | 規範文を持たないTECH-001の`tests[2].path`が存在しない（文書単位の`tests`） | verify TECH-001 | failed／1 | `TECH-001`は`failed`、`SPEC-PATH-INVALID-001`（キー`tests[2].path`）の1件。`statements`は空、`bindingRefs`は空。修正前のCoreは`passed`／0 |
| `SINGLE-175-06` | `SINGLE-175-01`の入力に、独立したREQ-002とTECH-003（`tests/test_other.py`、正しい）を足す | verify REQ-001 REQ-002 | failed／1 | `REQ-001`は`SINGLE-175-01`と同じ`failed`、`REQ-002`は`passed`（`bindingRefs`は`root::default`、診断なし）。`commands`は1件で、`tests`は`tests/test_other.py`だけ（`REQ-001`の正しいテストは起動しない）。修正前のCoreは`passed`／0（`commands`は1件で、`tests`は`tests/nope.py`を含む4件） |
| `SINGLE-175-07` | `SINGLE-175-06`と同じ入力 | verify REQ-002 | passed／0 | 対照: `REQ-001`の不在のパスは、`REQ-002`が使わないので検査しない。`commands`は`tests/test_other.py`だけ。修正前のCoreも通る |
| `SINGLE-175-08` | TECH-001の`implements`が存在しない`src/gone.py`。テスト対応は正しい | verify REQ-001 | passed／0 | 対照: `implements`の検査は`check`の責務で、`verify`は検査しない。`commands`は`tests/test_auth.py`と`tests/test_session.py`。修正前のCoreも通る |

### 6.19 `verify`の完全な閉包の上限

`verify`は、検証対象ごとに、`context` §8と同じ規則で完全な閉包の上限を判定する（[`verify` §4の1.](../03_操作仕様/03_verify.md#4-処理)と§9。実装の確認事項C95）。
使う値は起点を所有するワークスペースの`context.maxDocuments`と`context.maxBytes`で、バイト数は詳細度`standard`の提示で測る。上限を超えた検証対象は、診断`CTX-LIMIT-001`（`blocked`。
`source`は`{file, 起点を所有するワークスペース, 起点の文書}`、summaryは`context`の承認済みの文言「コンテキストの完全な閉包が文書数上限を超過しました」「コンテキストの完全な閉包がバイト数上限を超過しました」）の1件だけを
検証対象の`diagnostics`へ返し、`contextDigest: null`、`statements: []`、`bindingRefs: []`で、テストを起動しない。独立した検証対象は続ける。`related`の参照切れの警告は、上限で止まる結果に加えない（`context` §10と同じ）。
修正前のCoreは上限を判定せず、上限を超えた閉包を通過にしてテストを起動した。単一ワークスペースの入力は`SINGLE-042`のcorpus（閉包は`REQ-001`と`TECH-001`の2文書。コマンド`default`）を基にし、インデックスにステージする。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-176-01` | `SINGLE-042`のcorpusに`context.maxDocuments: 1`（`SINGLE-048-01`と同じ設定） | verify REQ-001 | blocked／2 | `REQ-001`は`blocked`で、診断は`CTX-LIMIT-001`（文書数のsummary、`source`は`{file, root, .spec/requirements/REQ-001.md}`）の1件。`contextDigest`は`null`、`statements`と`bindingRefs`は空、`commands`は空。修正前のCoreは`passed`／0（`tests/test_auth.py`と`tests/test_session.py`を起動） |
| `SINGLE-176-02` | `SINGLE-048-02`の入力（REQ-001の本文を詰め物で増やす）に`context.maxBytes: 4096`。標準の提示（起点とTECH-001の本文）が4096バイトを超える | verify REQ-001 | blocked／2 | 診断は`CTX-LIMIT-001`（バイト数のsummary）の1件。結果は`SINGLE-176-01`と同じ形。修正前のCoreは`passed`／0 |
| `SINGLE-176-03` | `SINGLE-168-03`の入力（`TECH-001`が存在しない`ADR-099`を`related`する。閉包に入らない`TECH-002`が存在しない`ADR-098`を`related`する）に`context.maxDocuments: 1` | verify REQ-001 | blocked／2 | 診断は`CTX-LIMIT-001`の1件だけで、`SPEC-RELATION-ADVISORY-MISSING-001`の警告を加えない。修正前のCoreは`passed_with_warnings`／0（警告を返し、テストを起動する） |
| `SINGLE-176-04` | `SINGLE-042`のcorpusに、`TECH-001`を`refines`する`TECH-002`（`REQ-001`の閉包は3文書）と、独立した`REQ-002`・`TECH-003`（`tests/test_other.py`。`REQ-002`の閉包は2文書）を足す。`context.maxDocuments: 2` | verify REQ-001 REQ-002 | blocked／2 | `REQ-001`は`SINGLE-176-01`と同じ`blocked`、`REQ-002`は`passed`（`bindingRefs`は`root::default`、診断なし）。`commands`は1件で、`tests`は`tests/test_other.py`だけ（`REQ-001`のテストは起動しない）。修正前のCoreは`passed`／0（`REQ-001`のテストも起動） |
| `SINGLE-176-05` | `SINGLE-176-03`と同じ入力で、`context.maxDocuments: 2`（閉包は2文書で、上限ちょうど） | verify REQ-001 | passed_with_warnings／0 | 対照: 上限ちょうどは超えない。`REQ-001`は`passed_with_warnings`で、診断は`SPEC-RELATION-ADVISORY-MISSING-001`（`ADR-099`）の1件。`commands`は`tests/test_auth.py`と`tests/test_session.py`。修正前のCoreも通る |
| `SINGLE-176-06` | `SINGLE-042`のcorpusに`context.maxBytes: 4096`（標準の提示は4096バイト以下） | verify REQ-001 | passed／0 | 対照: バイト数の上限の内側は通る。`commands`は`tests/test_auth.py`と`tests/test_session.py`。修正前のCoreも通る |

### 6.20 閉包を作るときに辿る文書IDの重複と、IDを読めない現在版のファイル

文書IDの重複（`SPEC-ID-DUPLICATE-001`、`failed`）は、`context`と`verify`では、閉包を作るときに辿るID（起点、`requires`、`refines`、`addresses`の参照先、置換の参照先（`supersedes`の参照先の旧文書と、起点を置換する後継）、
逆参照で閉包に入る文書のID。`related`の参照先は含めない）が重複していれば、その結果（`verify`は当該の検証対象）へ返す。起点のIDが重複している場合は`CTX-ROOT-MISSING-001`に併記する。
`check`は文書IDの一意性をカタログ全体の検査として扱い、スコープによらず作業ワークスペースのすべての重複を返す。閉包と無関係な重複は`context`と`verify`には返さない（[関係・トレースモデル §5.1](../02_仕様文書モデル/04_関係・トレースモデル.md#51-関係の診断の優先順位)。実装の確認事項C96）。診断の文言と発生元は`check`の完全検査と同じである。
基準版のIDが現在版のどこにもなく、基準版の文書と同じパスに、現在版でIDを読めないファイルがある場合は、削除（`SPEC-STATE-TRANSITION-001`）とせず、その文書の状態遷移、承認済み要求の保護、影響候補の比較も行わない。
基準版のIDが現在版の別のパスにあれば、通常どおりIDで対応付けて比べる。引数なしの`check`は、そのファイルを基準版のIDの所有文書として`targetDocumentCount`に数え、その文書への直接の逆参照も完全検査の対象に加え、
そのファイル自身の診断を変更されたパスの診断として返す（IDを読めない新規のファイルも返す）。パスの変更とIDを読めない破損が同時に起きた場合は削除とする（[`check` §5](../03_操作仕様/02_check.md#5-git基準版と変更集合)。確認事項C105）。
修正前のCoreは、閉包を作るときに重複したIDを黙って辿らず、IDを読めない現在版を削除として返し、依存元へ影響候補を返し、そのファイル自身の診断を返さなかった。
単一ワークスペースの入力は`SINGLE-042`のcorpus（`SINGLE-177-10`〜`15`は`REQ-001`と、それを`refines`する`TECH-001`だけの最小の入力、`SINGLE-177-16`・`17`は`REQ-002`と旧文書`REQ-001`だけの入力、`SINGLE-177-18`は`REQ-001`・`REQ-002`と旧文書`REQ-003`だけの入力）を基にする。重複した文書は、同じ内容の`<ID>.md`と`<ID>-copy.md`の2ファイルで、
診断の発生元は、パスの辞書順で最初の`<ID>-copy.md`である。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-177-01` | `TECH-001`を`refines`する`TECH-002`が2ファイル（`REQ-001`の閉包に逆参照で入る） | context REQ-001 --purpose verify | failed／1 | 診断は`SPEC-ID-DUPLICATE-001`（`文書ID TECH-002が重複しています`）の1件。修正前のCoreは`passed`／0 |
| `SINGLE-177-02` | `SINGLE-177-01`と同じ入力 | verify REQ-001 | failed／1 | `REQ-001`の`diagnostics`に重複の1件。`contextDigest`は`null`、`commands`は空。修正前のCoreは`passed`／0 |
| `SINGLE-177-03` | `SINGLE-177-01`と同じ入力 | check REQ-001 --base HEAD | failed／1 | 重複の1件。`checkedDocumentCount`は2。対照: 修正前のCoreも通る |
| `SINGLE-177-04` | 起点`REQ-001`が2ファイル | context REQ-001 --purpose verify | failed／1 | `CTX-ROOT-MISSING-001`と`SPEC-ID-DUPLICATE-001`の2件。修正前のCoreは前者だけ |
| `SINGLE-177-05` | `SINGLE-177-04`と同じ入力 | verify REQ-001 | failed／1 | `REQ-001`の`diagnostics`に`CTX-ROOT-MISSING-001`と重複。修正前のCoreは前者だけ |
| `SINGLE-177-06` | `REQ-001`が`requires`する`TECH-003`が2ファイル | context REQ-001 --purpose verify | failed／1 | `SPEC-RELATION-MISSING-001`（`TECH-003`）と重複。`unresolvedStrongRelations`は1。修正前のCoreは前者だけ |
| `SINGLE-177-07` | 閉包の`REQ-001`を`related`で指すだけの`TECH-009`が2ファイル | verify REQ-001 | passed／0 | 対照: 重複を返さない。`SINGLE-042`と同じ`contextDigest`。修正前のCoreも通る |
| `SINGLE-177-08` | `SINGLE-168-03`の入力に、`TECH-001`が`related`で指す`ADR-099`が2ファイル | verify REQ-001 | passed_with_warnings／0 | 対照: `SINGLE-168-03`と同じ結果。`related`の参照先の重複は辿らず、参照切れの警告だけ。修正前のCoreも通る |
| `SINGLE-177-09` | `SINGLE-042`の入力に、閉包と無関係な`TECH-008`が2ファイル | context REQ-001 --purpose verify | passed／0 | 対照: `SINGLE-042`と同じ結果。重複を返さない。修正前のCoreも通る |
| `SINGLE-177-10` | 基準版は`REQ-001`と、それを`refines`する`TECH-001`（ともに`approved`）。作業ツリーで`REQ-001`の`title`が不正なYAML | check --base HEAD | failed／1 | 診断は`REQ-001`自身の`SPEC-FM-SCHEMA-001`と、その文書への直接の逆参照`TECH-001`の`SPEC-RELATION-MISSING-001`（索引にない`REQ-001`を`refines`する）。削除と`TECH-001`への影響候補を返さない。`selection`は`changedPathCount: 1`、`targetDocumentCount: 1`（基準版のIDの所有文書として数える）。修正前のCoreは削除と影響候補を返し、自身の診断を返さない |
| `SINGLE-177-11` | `SINGLE-177-10`と同じ入力 | check --full --base HEAD | failed／1 | `REQ-001`の`SPEC-FM-SCHEMA-001`と、索引にない`REQ-001`を`refines`する`TECH-001`の`SPEC-RELATION-MISSING-001`。削除を返さない。修正前のCoreは削除も返す |
| `SINGLE-177-12` | `SINGLE-177-10`の基準版。作業ツリーで`REQ-001.md`を削除し、別のパス`REQ-001-moved.md`にフロントマターが不正な文書を置く | check --base HEAD | failed／1 | IDでもパスでも対応しないので削除（`REQ-001.md`）と影響候補（`TECH-001`）に加え、`REQ-001-moved.md`自身の`SPEC-FM-SCHEMA-001`。修正前のCoreは自身の診断を返さない |
| `SINGLE-177-13` | `SINGLE-177-10`の基準版。作業ツリーで`REQ-001`の`status`を`approved`から`outdated`へ | check --base HEAD | passed_with_warnings／0 | 対照: IDを読める変更は影響候補（`TECH-001`）を返す。修正前のCoreも通る |
| `SINGLE-177-14` | `SINGLE-177-10`の基準版。作業ツリーで、基準版にない新規の`TECH-009.md`のフロントマターが不正 | check --base HEAD | failed／1 | 診断は`TECH-009.md`自身の`SPEC-FM-SCHEMA-001`の1件。`selection`は`changedPathCount: 1`、`targetDocumentCount: 0`（所有文書がない）。修正前のCoreは診断を返さず`passed` |
| `SINGLE-177-15` | `SINGLE-177-10`の基準版。作業ツリーで`REQ-001.md`の内容を`REQ-001-moved.md`へ移して`title`を変え、元の`REQ-001.md`に壊れたファイルを置く | check --base HEAD | failed／1 | 基準版のIDが現在版の別のパスにあるので、IDで対応付けて比べる。移動後の`SPEC-SAFETY-APPROVED-001`、元のパスの`SPEC-FM-SCHEMA-001`、`TECH-001`への影響候補。削除は返さない。`selection`は`changedPathCount: 2`、`targetDocumentCount: 1`。修正前のCoreは元のパスの診断を返さない |
| `SINGLE-177-16` | 設定、`REQ-002`（`REQ-001`を`supersedes`する）、旧文書`REQ-001`が2ファイル | context REQ-002 --purpose verify | failed／1 | `requires`の参照先の重複（`SINGLE-177-06`）と同じ形。`SPEC-ID-DUPLICATE-001`（`REQ-001`）と、`REQ-002`の`SPEC-RELATION-MISSING-001`（`key`は`relations.supersedes`）。`unresolvedStrongRelations`は1。修正前のCoreは後者だけ |
| `SINGLE-177-17` | `SINGLE-177-16`と同じ入力 | verify REQ-002 | failed／1 | `REQ-002`の`diagnostics`に重複と`SPEC-RELATION-MISSING-001`。修正前のCoreは後者だけ |
| `SINGLE-177-18` | 設定、`REQ-001`、`REQ-001`を置換する後継`REQ-002`（`supersedes: [REQ-001, REQ-003]`）、旧文書`REQ-003`が2ファイル | context REQ-001 --purpose interpret | failed／1 | 目的`interpret`は後継`REQ-002`を閉包の文書（役割`replacement`）に含めるので、後継が置き換える起点以外の旧文書`REQ-003`も辿る。診断は`REQ-002`の`SPEC-RELATION-MISSING-001`（`REQ-003`）と重複（`REQ-003`）。`unresolvedStrongRelations`は1。修正前のCoreは前者だけ |

### 6.21 閉包の到達可能性（下方向の出発点、具体化文書、上方向の閉包）

閉包は、下方向の出発点（起点がREQ・TECH・ADRなら起点文書、規範文なら所有文書、TASKならその`addresses`の参照先の所有文書）から`refines`の逆向きに具体化文書を辿り、出発点と具体化文書をSとして、
Sから`requires`・`refines`・`addresses`の参照先を、辺の種類を区別せず終端まで辿って得る（[関係・トレースモデル §6.1](../02_仕様文書モデル/04_関係・トレースモデル.md#61-interpret)、
[ADR-071](../../02.設計書/10_決定記録/ADR-071_パスと所有の境界をGitに倣い強い関係の閉包を辺の向きごとの到達可能性で定める.md) Decision 2）。
上方向の辺がSの文書へ戻る場合は、その文書へ着いたとみなさず、役割・`reachedBy`・距離に使わない。状態`draft`のadvisoryは、Sの文書またはその規範文を`refines`する文書だけで、
上方向でも着く文書はadvisoryにせず、上方向で着いた文書として扱う（強い関係を優先する。関係・トレースモデル §6.1の6.）。
TASKを起点にすると、目的`interpret`・`implement`・`verify`のすべてで`addresses`の参照先の所有文書を下方向の出発点にし、起点のTASKの`requires`を、`interpret`と`implement`では上方向の辺として
閉包に含め、`verify`ではコンテキストに含めず適用可能性だけを検査する。目的`implement`の起点がTASKのとき、ほかの状態`open`のTASKは加えない。
修正前のCoreは、`refines`の参照先を1段だけ含めてその`requires`を辿らず、閉包の全文書から`draft`のadvisoryを辿り、TASK起点の`interpret`と`implement`で`addresses`の参照先の上方向を辿らず、
`verify`で先行TASKの`addresses`の参照先の適用可能性を検査しなかった。欠陥は10件（01・02・03・04・06・08・09・11・12・14）、対照は7件である（16・17は、上方向でも着く`draft`の文書を`advisory`にしない今の挙動の固定で、修正前のCoreも通る）。
入力は群のモジュール（`closure_reachability_fixtures`）が持つ小さなcorpusで、期待値は規範から導き、ハッシュ値は独立に書いた2系統の参照計算（リテラルA、入力の木構造から導出するB）の一致を要求する。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-178-01` | `TECH-003`が`TECH-002`を、`TECH-002`が`REQ-001`を`refines`し`REQ-002`を`requires`、`REQ-001`が`REQ-003`を`requires`する | context TECH-003 --purpose interpret | passed／0 | 閉包は5文書（`refines`の参照先の`requires`と祖父の`refines`も辿る）。`TECH-002`と`REQ-001`は役割`refinement`、`REQ-002`と`REQ-003`は`requirement`。修正前のCoreは`TECH-003`と`TECH-002`だけ |
| `SINGLE-178-02` | `TECH-004`→`TECH-003`（規範文あり）→`TECH-002`（規範文なし）→`REQ-001`（規範文あり）と`refines`が連なる | context TECH-004 --purpose interpret | passed／0 | 上方向に`refines`で着いた文書は役割`refinement`。距離2で規範文を持たない`TECH-002`は`normative`、距離1の`TECH-003`と、規範文が制約台帳にない距離3の`REQ-001`は`full`。修正前のCoreは`TECH-004`と`TECH-003`だけ |
| `SINGLE-178-03` | `TECH-010`が`REQ-001`と`REQ-002`を、`TECH-011`が`REQ-001`を`refines`し、`REQ-002`が`REQ-003`を`requires`する | context REQ-001 --purpose interpret | passed／0 | 具体化文書が`refines`する別の親`REQ-002`（役割`refinement`）と、その`requires`の`REQ-003`も含める。修正前のCoreは`REQ-002`と`REQ-003`を含めない |
| `SINGLE-178-04` | `SINGLE-178-03`と同じ入力 | context TECH-010 --purpose interpret | passed／0 | `TECH-010`、`REQ-001`、`REQ-002`、`REQ-003`。兄弟の`TECH-011`を含めない。修正前のCoreは`REQ-003`を含めない |
| `SINGLE-178-05` | `REQ-001`を`TECH-010`と`TECH-011`が`refines`する | context TECH-010 --purpose interpret | passed／0 | 対照: `TECH-010`と`REQ-001`だけ。同じ親を`refines`する兄弟の`TECH-011`を含めない。修正前のCoreも通る |
| `SINGLE-178-06` | `TECH-010`・`TECH-011`が`REQ-001`を、`TECH-012`が`TECH-011`を、`TECH-013`が`TECH-012`を`refines`し、`TECH-010`が`REQ-001`と`TECH-013`を`requires`する | context REQ-001 --purpose interpret | passed／0 | Sへ戻る`requires`の辺は着いたとみなさない。`TECH-013`は距離3で`reachedBy`は`refines:TECH-013`だけ。修正前のCoreは`requires:TECH-010`も加え距離2 |
| `SINGLE-178-07` | `SINGLE-178-06`から`TECH-010`の`requires`を除く | context REQ-001 --purpose interpret | passed／0 | 対照: `SINGLE-178-06`と同じ文書、距離、`reachedBy`。修正前のCoreも通る |
| `SINGLE-178-08` | `TASK-001`が`REQ-001:AC-01`を`addresses`し、`TECH-010`が`REQ-001`を`refines`する | context TASK-001 --purpose interpret | passed／0 | `REQ-001`は距離1、役割`requirement`、`reachedBy`は`addresses:TASK-001`だけ（`TECH-010`の`refines`が戻る辺で役割を`refinement`にしない）。`TECH-010`は距離2。修正前のCoreは`TASK-001`だけ |
| `SINGLE-178-09` | `TECH-001`が`REQ-001`を`refines`し、`draft`の`TECH-005`が`REQ-001`を、`draft`の`TECH-006`が`TECH-001`を`refines`する | context TECH-001 --purpose interpret | passed／0 | advisoryは`TECH-006`だけ。上方向で着いた`REQ-001`の`draft`の具体化文書`TECH-005`は含めない。修正前のCoreは`TECH-005`もadvisory |
| `SINGLE-178-10` | `SINGLE-178-09`と同じ入力 | context REQ-001 --purpose interpret | passed／0 | 対照: `TECH-005`と`TECH-006`がどちらもadvisory。修正前のCoreも通る |
| `SINGLE-178-11` | `TASK-001`が`TASK-002`（`done`）を`requires`し`REQ-001:AC-01`を`addresses`。`REQ-001`が`REQ-004`を`requires`し、`TECH-002`が`REQ-001`を`refines`して`TECH-007`を`requires`。`TASK-002`が`REQ-009:AC-01`を`addresses`し、`REQ-009`が`REQ-008`を`requires`する。`open`の`TASK-003`も`REQ-001:AC-01`を`addresses`する | context TASK-001 --purpose interpret | passed／0 | `addresses`の参照先の所有文書`REQ-001`、具体化文書`TECH-002`、先行TASK`TASK-002`が`addresses`する`REQ-009`と、それらの上方向の閉包を含める（8文書）。`TASK-003`は含めない。修正前のCoreは`TASK-001`と`TASK-002`だけ |
| `SINGLE-178-12` | `SINGLE-178-11`と同じ入力。`REQ-001`は自身の規範文を`covers`するテスト対応を持つ | context TASK-001 --purpose implement | passed／0 | 閉包は`SINGLE-178-11`と同じ。先行TASKの`addresses`の参照先`REQ-009`は文書にあるが対象規範文にない（対象規範文は`REQ-001:AC-01`だけ）。`TASK-003`を加えない。修正前のCoreは`REQ-004`・`TECH-002`などを含めない |
| `SINGLE-178-13` | `SINGLE-178-12`と同じ入力 | context REQ-001 --purpose implement | passed／0 | 対照: 対象規範文を`addresses`する状態`open`のTASK（`TASK-001`、`TASK-003`）を役割`work`で加え、`done`の`TASK-002`は加えない。加えたTASKからは辿らない。修正前のCoreも通る |
| `SINGLE-178-14` | `SINGLE-178-11`と同じ入力で、`REQ-009`の状態が`outdated` | context TASK-001 --purpose verify | blocked／2 | 先行TASKが`addresses`する`REQ-009`は適用可能性の検査の範囲なので、`CTX-STATE-001`の1件（`REQ-009は状態outdatedのため目的verifyに適用できません`）。`REQ-009`をコンテキストに含めない。修正前のCoreは検査せず`passed`／0 |
| `SINGLE-178-15` | `SINGLE-178-11`と同じ入力 | context TASK-001 --purpose verify | passed／0 | 対照: `REQ-009`・`REQ-008`・`TASK-002`をコンテキストに含めない。閉包は`TASK-001`、`REQ-001`、`REQ-004`、`TECH-002`、`TECH-007`。修正前のCoreも通る |
| `SINGLE-178-16` | `TECH-010`が`REQ-001`を`refines`して`TECH-020`を`requires`し、`draft`の`TECH-020`も`REQ-001`を`refines`する | context REQ-001 --purpose interpret | passed／0 | 上方向の`requires`でも着く`draft`の`TECH-020`は`advisory`にせず、上方向で着いた文書として扱う。役割`constraint`、提示形式`full`、`reachedBy`は`requires:TECH-010`だけ、距離2（関係・トレースモデル §6.1の6.）。修正前のCoreも通る（今の挙動の固定） |
| `SINGLE-178-17` | `SINGLE-178-16`から`TECH-010`の`requires`を除く | context REQ-001 --purpose interpret | passed／0 | 対照: 上方向で着かない`draft`の`TECH-020`は、Sの文書`REQ-001`を`refines`するので役割`advisory`、提示形式`reference`、`reachedBy`は`refines:TECH-020`。修正前のCoreも通る |

### 6.22 パスの厳密な比較（NFC、NFCの衝突、シンボリックリンク、`cwd`、TASKの`changes`、逆索引、明示した仕様文書のパス）

[安全な入出力・互換性 §6](02_安全な入出力・互換性.md#6-正規パス)の字句のパスの規則を、`SINGLE-174`（途中のシンボリックリンク）と別に固定する（ADR-051の追加。ADR-071 Decision 1）。
パスは、宣言したパスと、ディレクトリの項目名（ファイルシステムが返す名前）をどちらもNFCへ正規化し、セグメントごとにコードポイントの完全一致（大文字と小文字を区別する）で比べる。
同じディレクトリに、NFCで同じ名前になる項目が複数ある（Linuxでは、NFCの名前とNFDの名前が共存できる）パスは、存在しない扱いにせず拒否し、既存の診断コードの下の専用の文言で示す。
文言は、ユーザーが承認した値である（ADR-062。[Coreの出力文言のレビュー記録](../../../fixtures/core/conformance/Coreの出力文言のレビュー記録.md)の2026-11-15の節）。

| 診断コード | 対象 | 文言 |
|---|---|---|
| `SPEC-PATH-INVALID-001` | `implements` | NFCで同じ名前になる項目が複数あり、実装パスが一つに決まりません |
| `SPEC-PATH-INVALID-001` | `tests[].path` | NFCで同じ名前になる項目が複数あり、テストのパスが一つに決まりません |
| `SPEC-MULTI-PATH-001` | メンバーのパス | NFCで同じ名前になる項目が複数あり、メンバーのパスが一つに決まりません |

`implements`と`tests[].path`のNFCの衝突の重大度は、不在と同じく文書の状態で分ける（状態`draft`は`warning`、状態`approved`は`error`）。衝突の文言は存在の有無を述べないので、状態`draft`にも同じ文言を使う
（「状態draftの実装パスは未作成です」に当たる別の文言は置かない）。`cwd`のNFCの衝突は`VERIFY-CWD-UNAVAILABLE`、メンバーのパスの衝突は`SPEC-MULTI-PATH-001`である。
NFCとNFDの名前、NFCで同じ名前になる2つの兄弟の項目は、`repo/`へ直接置かず（macOSのファイルシステムとGitの既定の設定で、名前が正規化または衝突する）、ASCIIの名前の入力を、マニフェストの`setup.materialize`で、
`git init`の前に付け替えて作る（§3.1の1.5）。付け替えの先の名前は、JSONの`\u`エスケープで書く（`\u00e9`はNFC、`e\u0301`はNFD）。これらのfixtureは、NFCとNFDの名前が共存できるLinuxで準備する。
`SINGLE-179-25`〜`27`は、起動するコマンドの`{tests}`が、存在の検査で一致した実在の綴りで組み立てられることを固定する（ワークスペース・設定仕様 §6）。公開結果の`argv`と`tests`は宣言の綴りのままで、
プロセスへ渡す綴りは公開結果に現れないので、コマンド自身が引数のファイルを開けるか確かめる（`/bin/sh`が、すべての引数を通常のファイルとして開けるときだけ終了コード0で終わる）。
入力は`SINGLE-001`の最小設定と対象のREQ 1件（`check`）、`SINGLE-042`のcorpus（`verify`）。期待値は、`lexical_path_reference`（NFCにしたセグメントの完全一致だけ。`realpath`を使わない）と、準備手順の後の作業ツリーから導く。
「修正前のCore」は`968bc84`を指す。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-179-01` | `approved`のREQ-001の`implements: [src/café.py]`（NFC）。`src/`に、NFCの名前のファイルとNFDの名前のファイルがどちらも実在する | check --full --base HEAD | failed／1 | 末端の項目がNFCで同じ名前になる2つの兄弟を持つので、存在しない扱いにせず拒否する。診断は`SPEC-PATH-INVALID-001`（`error`、キー`implements`、summary「NFCで同じ名前になる項目が複数あり、実装パスが一つに決まりません」）の1件だけ。修正前のCoreは`passed`／0 |
| `SINGLE-179-02` | `approved`のREQ-001の`tests[0].path`が`tests/café.py`（NFC）。NFCとNFDの名前のファイルがどちらも実在する。設定にコマンド`default`を定義する | check --full --base HEAD | failed／1 | 診断は`SPEC-PATH-INVALID-001`（キー`tests[0].path`、summary「NFCで同じ名前になる項目が複数あり、テストのパスが一つに決まりません」）の1件だけ。修正前のCoreは`passed`／0 |
| `SINGLE-179-03` | `approved`のREQ-001の`implements: [lib/café/a.py]`（NFC）。`lib/`に、NFCの名前のディレクトリとNFDの名前のディレクトリがあり、どちらも`a.py`を持つ | check --full --base HEAD | failed／1 | 途中のセグメントでNFCの衝突があるので、末端まで辿らず拒否する。診断は`SINGLE-179-01`と同じ1件。修正前のCoreは`passed`／0 |
| `SINGLE-179-04` | `SINGLE-179-01`と同じ入力で、REQ-001の状態が`draft` | check --full --base HEAD | passed_with_warnings／0 | NFCの衝突の重大度は不在と同じく状態で分ける。診断は`SPEC-PATH-INVALID-001`（`warning`、キー`implements`、summaryは`SINGLE-179-01`と同じ専用の文言。「状態draftの実装パスは未作成です」ではない）の1件。修正前のCoreは`passed`／0（診断なし） |
| `SINGLE-179-05` | `approved`のREQ-001の`implements: [src/café.py]`（NFC）。実在するのはNFDの名前のファイルだけ | check --full --base HEAD | passed／0 | NFCへ正規化して比べ、存在するパスとして受け付ける。診断は0件。修正前のCoreは`failed`／1（`SPEC-PATH-INVALID-001`） |
| `SINGLE-179-06` | `approved`のREQ-001の`tests[0].path`が`tests/café.py`（NFC）。実在するのはNFDの名前のファイルだけ。設定にコマンド`default`を定義する | check --full --base HEAD | passed／0 | `tests[].path`も同じ。診断は0件。修正前のCoreは`failed`／1 |
| `SINGLE-179-07` | `approved`のREQ-001の`implements`が、NFDで書いた`src/café.py`（YAMLの`\u`エスケープ）。実在するのはNFCの名前のファイルだけ | check --full --base HEAD | passed／0 | 宣言のパスもNFCへ正規化して比べる。診断は0件。修正前のCoreは`failed`／1 |
| `SINGLE-179-08` | `approved`のREQ-001の`implements: [src/auth.py]`。実在するのは`src/Auth.py`だけ | check --full --base HEAD | failed／1 | 対照: 大文字と小文字だけが違う綴りは存在しないパス（大文字と小文字を区別する）。診断は`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」）の1件。修正前のCoreも通る |
| `SINGLE-179-09` | `approved`のREQ-001の`implements: [src/link.py]`。`src/link.py -> real.py`（末端がシンボリックリンク）、`src/real.py`は通常のファイル | check --full --base HEAD | failed／1 | 対照: 末端がシンボリックリンクのパスは、リンク先が同じ領域の通常のファイルでも、存在しないパス。診断は`SINGLE-179-08`と同じ1件。修正前のCoreも通る |
| `SINGLE-179-10` | `approved`のREQ-001の`tests[0].path`が`lib/café/t.py`（NFC）。実在するのはNFDの名前のディレクトリ`lib/café/`の`t.py`だけ。設定にコマンド`default`を定義する | check --full --base HEAD | passed／0 | 途中のセグメントもNFCで比べる。診断は0件。修正前のCoreは`failed`／1 |
| `SINGLE-179-11` | `SINGLE-042`のcorpus。コマンド`default`の`cwd`が`café`（NFC）で、ルートにNFCの名前のディレクトリとNFDの名前のディレクトリがどちらも実在する。テストは`tests/` | verify REQ-001 | blocked／2 | `cwd`の項目がNFCで同じ名前になる2つの兄弟を持つので、`cwd`が利用できない。診断は`VERIFY-CWD-UNAVAILABLE`（`SPEC-VERIFY-BLOCKED-001`、summary「コマンドの作業ディレクトリが利用できません」、`source`は設定ファイルの`verify.commands.default.cwd`）の最上位に1件。テストが字句で`cwd`の外にあることは判定しない。修正前のCoreは`VERIFY-TEST-OUTSIDE-CWD`（`source`が`TECH-001`の`tests[0].path`）で`blocked`／2 |
| `SINGLE-179-12` | `SINGLE-042`のcorpus。`cwd`が`.`、TECH-001の`tests[0].path`が`tests/café.py`（NFC。NFCとNFDの名前のファイルがどちらも実在する）、`tests[1].path`は`tests/test_session.py` | verify REQ-001 | failed／1 | 使うテスト対応のテストのパスのNFCの衝突は、`check`と同じ専用の文言で検証対象を`failed`にする（`verify` §4の4.）。`REQ-001`の`diagnostics`に`SPEC-PATH-INVALID-001`（`source`は`{file, root, .spec/technical/TECH-001.md, tests[0].path}`、summary「NFCで同じ名前になる項目が複数あり、テストのパスが一つに決まりません」）の1件。`bindingRefs`と`commands`は空。修正前のCoreは`passed`／0 |
| `SINGLE-179-13` | `SINGLE-042`のcorpus。`cwd`が`tests`、TECH-001のテストが`other/test_auth.py`、`other/test_session.py`（実在する通常のファイル。`other`は通常のディレクトリ） | verify REQ-001 | blocked／2 | 対照: 存在するテストのパスが`cwd`の字句の配下にないので、`VERIFY-TEST-OUTSIDE-CWD`（`SPEC-VERIFY-BLOCKED-001`、summary「テストのパスが実効の作業ディレクトリの配下にありません」）の最上位に1件。`source`は宣言したTECH-001（`.spec/technical/TECH-001.md`）、キーは`tests[0].path`（設定ファイルではない）。`REQ-001`は`blocked`、`bindingRefs`と`commands`は空。修正前のCoreも通る |
| `SINGLE-179-14` | `cwd`が`tests`、TECH-001の`tests[0]`が`tests/test_ok.py`（配下）、`tests[1]`が`other/test_auth.py`（配下にない）、TECH-002（`REQ-001`を`refines`）の`tests[0]`が`other/test_auth.py`。同じコマンド`default` | verify REQ-001 | blocked／2 | 対照: 同じテスト割当てを複数の文書が宣言するときは、パスの辞書順で最初の文書（TECH-001）を発生元にし、キーは配下にないテストの添字（`tests[1].path`）にする（全体の最小の添字`tests[0]`のTECH-002ではない）。診断は1件。修正前のCoreも通る |
| `SINGLE-179-15` | `open`のTASK-001（`changes: [src/]`）。`src/link`はシンボリックリンクで、基準版は`../../outside`（ワークスペースの外）、現在版は`a.py`（`src/a.py`は通常のファイル） | check TASK-001 --base HEAD | passed／0 | 差分のシンボリックリンクのエントリは、エントリ自身の字句のパス（`src/link`。許可の`src/`の配下）だけで許可を判定し、リンク先は使わない（基準版のリンク先も現在版のリンク先も使わない）。診断は0件。`checkedDocumentCount`は1、`checkedStatementCount`は0、`revision.dirty`は`true`。修正前のCoreも通る |
| `SINGLE-179-16` | `open`のTASK-001（`changes: [src/]`）。`lib/link`はシンボリックリンクで、基準版は`../src/a.py`、現在版は`../src/b.py`（どちらのリンク先も許可の範囲の中） | check TASK-001 --base HEAD | failed／1 | 差分のエントリの字句のパス`lib/link`が許可の外なので、リンク先が許可の範囲の中でも許可を広げない。診断は`SPEC-TASK-BOUNDARY-001`（summary「パスlib/linkはTASK-001の変更許可パスの外です」、`source`は`{file, root, lib/link}`）の1件。修正前のCoreも通る |
| `SINGLE-179-17` | `open`のTASK-001の`changes: [ext/a.py]`。`ext -> real`（基準版に含める）、`real/a.py`は通常のファイル。差分なし | check TASK-001 --base HEAD | passed／0 | 対照: `changes`に書いたパスは字句の許可で、存在の検査も途中のリンクの拒否もしない。診断は0件、`revision.dirty`は`false`。修正前のCoreも通る |
| `SINGLE-179-18` | `SINGLE-179-17`と同じ入力で、`real/a.py`の内容が変わる | check TASK-001 --base HEAD | failed／1 | 許可は字句のパスの一致だけなので、`ext/a.py`の許可は、リンクの先の差分のパス`real/a.py`を許可しない。診断は`SPEC-TASK-BOUNDARY-001`（summary「パスreal/a.pyはTASK-001の変更許可パスの外です」）の1件。修正前のCoreも通る |
| `SINGLE-179-19` | `approved`のREQ-001の`implements: [src/café.py]`（NFC）。基準版に含める実在のファイルはNFDの名前の`src/café.py`で、作業ツリーで内容が変わる | check --base HEAD | passed／0 | 引数なしのcheckで、Gitが返す変更のパス（NFD）と、NFCで書いた`implements`をNFCで照合し、逆索引でREQ-001を対象にする。`scope`は`changed`、`selection`は`changedPathCount: 1`、`targetDocumentCount: 1`、`excludedCodeTestPathCount: 0`。診断は0件。修正前のCoreは`targetDocumentCount: 0`、`excludedCodeTestPathCount: 1` |
| `SINGLE-179-20` | `approved`のREQ-001の`tests[0].path`が`tests/café.py`（NFC）。基準版に含める実在のファイルはNFDの名前で、作業ツリーで内容が変わる。設定にコマンド`default`を定義する | check --base HEAD | passed／0 | `tests[].path`の逆索引も同じ。`selection`は`SINGLE-179-19`と同じ。修正前のCoreは`targetDocumentCount: 0` |
| `SINGLE-179-21` | `approved`のREQ-001の`implements`が、NFDで書いた`src/café.py`（YAMLの`\u`エスケープ）。基準版に含める実在のファイルはNFCの名前で、作業ツリーで内容が変わる | check --base HEAD | passed／0 | Gitが返す変更のパス（NFC）と、NFDで書いた宣言も、NFCで照合する。`selection`は`SINGLE-179-19`と同じ。修正前のCoreは`targetDocumentCount: 0` |
| `SINGLE-179-22` | 仕様文書のファイルがNFDの名前の`REQ-001-café.md`（`approved`のREQ-001）。`.spec/requirements/REQ-001-café.md`（NFC）を明示する | check .spec/requirements/REQ-001-café.md --base HEAD | passed／0 | 指定したパスと仕様文書のパスをNFCで照合し、1件に一致すれば受け付ける。`checkedDocumentCount`は1、`checkedStatementCount`は1、診断は0件。修正前のCoreは`CTX-ROOT-MISSING-001`で`failed`／1 |
| `SINGLE-179-23` | 仕様文書のファイルがNFCの名前の`REQ-001-café.md`。NFDで書いたパスを明示する | check .spec/requirements/REQ-001-café.md（NFD） --base HEAD | passed／0 | 同じ。診断は0件。修正前のCoreは`failed`／1 |
| `SINGLE-179-24` | 仕様文書のファイルが、NFCの名前の`REQ-001-café.md`（REQ-001）と、NFDの名前の`REQ-001-café.md`（フロントマターのIDはREQ-002）の2つ。NFCで書いたパスを明示する | check .spec/requirements/REQ-001-café.md --base HEAD | failed／1 | 指定したパスがNFCで2つの仕様文書に一致するので、一致しない場合と同じ`CTX-ROOT-MISSING-001`にし、新しい診断を作らない。診断は`CTX-ROOT-MISSING-001`（summary「起点.spec/requirements/REQ-001-café.mdが存在しません」、`source`は`{invocation, argument}`）の1件。`checkedDocumentCount`は0。修正前のCoreは1件に一致して`passed`／0 |
| `SINGLE-179-25` | `SINGLE-042`のcorpus。コマンド`default`の引数列は`["/bin/sh", "-c", "for f; do [ -f $f ] \|\| exit 1; done", "sh", "{tests}"]`で、`cwd`は`.`。TECH-001の`tests[0].path`が`tests/café.py`（NFC）、`tests[1].path`が`tests/test_session.py`。実在するのは、NFDの名前の`tests/café.py`だけ | verify REQ-001 | passed／0 | 起動するコマンドの`{tests}`は、存在の検査で一致した実在の綴り（NFD）で組み立てる（ワークスペース・設定仕様 §6）ので、`sh`が引数のファイルを開けて終了コード0になる。公開結果の`commands[0].argv`と`tests`は宣言の綴り（`tests/café.py`のNFC）で、`argv`は`["/bin/sh", "-c", <スクリプト>, "sh", "tests/café.py", "tests/test_session.py"]`、`REQ-001`は`passed`、`bindingRefs`は`root::default`。修正前のCoreは、宣言の綴り（NFC）を渡すので、Linuxでは`sh`が開けず、コマンドが`failed`（終了コード1）で`REQ-001`が`failed`／1 |
| `SINGLE-179-26` | `SINGLE-179-25`と同じコマンドで、`cwd`が`tests`、`tests[0].path`が`tests/café/a.py`（NFC）、`tests[1].path`が`tests/test_session.py`。実在するのは、NFDの名前のディレクトリ`tests/café/`の`a.py`だけ | verify REQ-001 | passed／0 | `cwd`相対の引数も、途中のセグメントを実在の綴り（NFD）で組み立てる（プロセスの引数は`café/a.py`のNFD、`test_session.py`）。公開結果の`argv`は宣言の綴り（`café/a.py`のNFC）。`cwd`は`tests`のまま。修正前のCoreは、宣言の綴りを渡すので`failed`／1 |
| `SINGLE-179-27` | `SINGLE-179-25`と同じコマンドで、`cwd`が`café`（NFC）、`tests[0].path`が`café/test_auth.py`、`tests[1].path`が`café/test_session.py`。実在するのは、NFDの名前のディレクトリ`café/`だけ | verify REQ-001 | passed／0 | `cwd`は存在の検査で一致した実在の綴りで起動し、`cwd`相対の引数（`test_auth.py`、`test_session.py`）は綴りが同じなので通る。公開結果の`cwd`は宣言の綴り。引数の綴りは宣言と同じなので、この入力で欠陥になるのは`cwd`のNFCでの照合だけである。修正前のCoreは、`cwd`とテストのパスを別の綴りとして不在にし、`failed`／1 |

`SINGLE-179-24`の2つの仕様文書は、ファイル名のIDとフロントマターのIDが一致しない（NFDの名前のファイル）が、明示した仕様文書が解決しないので、ファイル自身の診断（`SPEC-FILE-NAME-001`）は返さない
（明示対象の完全検査は閉包の文書だけを対象にする。`check` §3）。この点は、規範から一意に決まらず、既存の`SINGLE-111-03`の形（起点が解決しない場合の結果）に合わせて決めた。

### 6.23 上限の設定（`limits`）

上限の境界の判定は、`bitz.yaml`の`limits`で小さい上限を設定したfixtureで固定し（§3.4）、絶対上限の値は`limits`を宣言した設定に対する`doctor`の結果で固定する
（[安全な入出力・互換性 §4.1](02_安全な入出力・互換性.md#41-上限の設定)、[ADR-076](../../02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)）。
小さい値を設定したときの`summary`は、§4.1の規則と[Coreの出力文言のレビュー記録](../../../fixtures/core/conformance/Coreの出力文言のレビュー記録.md)の2026-11-17の承認済みの対応表による（単位を付けた表記は3桁区切りの整数に`バイト`を付けた表記へ置き換え、値を数として持つ文言は形を変えずに値を入れる）。
引数列のバイト数は、終端のNULや区切りを含めない各文字列のUTF-8のバイト数とその総和で測る（ワークスペース・設定仕様 §6）ので、ちょうどの境界を固定する。フロントマターの大きさは、改行を正規化した後の本文で、区切りの行の間の各行を改行（1バイト）を含めて数え、区切りの行自身は含めない（[文書・フロントマター・状態仕様 §11](../02_仕様文書モデル/02_文書・フロントマター・状態仕様.md#11-yaml制約)）ので、LFの文書とCRLFの文書で、ちょうどの境界を固定する。
`SINGLE-180-11`・`16`・`181`・`182-*`・`183-01`・`02`・`11`は、既存のfixture（`079-01`・`042`・`055`・`SINGLE-001`・`092`）の設定へ`limits`の行を足した入力で、期待結果は基のfixtureから導く。
仕様文書のファイル数の超過（`INPUT-LIMIT-SPEC-COUNT`）は`parse`の操作のどれでも`stop-operation`である（[診断レジストリ](05_診断レジストリ.md)）。`SINGLE-180-14`・`15`の結果の形は、同一性を構成した後に`stop-operation`で止まる既存のfixture（`context`は`MULTI-040-08`・`MULTI-036-07`、`verify`は`SINGLE-165-01`）と、明示した起点で止まる`SINGLE-166-02`・`SINGLE-126-01`に倣う。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-180-01` | `SINGLE-079-01`の基の文書（334バイトの`REQ-001`）と`limits.specBytes: 334` | check --full --base | passed／0 | ちょうどは遮断しない。検査文書1、規範文1 |
| `SINGLE-180-02` | `SINGLE-180-01`の文書と`limits.specBytes: 333` | check --full --base | failed／1 | `SPEC-INPUT-LIMIT-001`の1件（summary「仕様文書のMarkdownが333バイト上限を超過しました」、発生元は`REQ-001`のパス）。検査文書0、規範文0 |
| `SINGLE-180-03` | `SINGLE-180-01`の文書（フロントマターは、区切りの行の間の3行`id`・`title`・`status`を改行を含めて数えて52バイト）と`limits.frontmatterBytes: 52` | check --full --base | passed／0 | ちょうどは遮断しない。区切りの行は数えない。検査文書1、規範文1 |
| `SINGLE-180-04` | `SINGLE-180-01`の文書と`limits.frontmatterBytes: 51` | check --full --base | failed／1 | 1バイトの超過。`SPEC-INPUT-LIMIT-001`の1件（summary「フロントマターが51バイト上限を超過しました」、発生元は`REQ-001`のパス）。検査文書0、規範文0 |
| `SINGLE-180-05` | `SINGLE-080-01`と同じ形で規範文3件と`tests[0].covers` 3件、`limits.documentStatementCount: 3` | check --full --base | passed／0 | ちょうどは遮断しない。検査文書1、規範文3 |
| `SINGLE-180-06` | `SINGLE-180-05`から規範文だけを4件にする | check --full --base | failed／1 | `SPEC-INPUT-LIMIT-001`だけ（summary「1文書の規範文数が3上限を超過しました」）。検査文書0、規範文0 |
| `SINGLE-180-07` | `SINGLE-180-05`と同じ文書、`limits.documentArrayItemCount: 3` | check --full --base | passed／0 | ちょうどは遮断しない。検査文書1、規範文3 |
| `SINGLE-180-08` | `SINGLE-080-03`と同じ形で`tests[0].covers`を4件（4件目は`REQ-002:AC-01`）、`limits.documentArrayItemCount: 3` | check --full --base | failed／1 | `SPEC-INPUT-LIMIT-001`だけ（summary「1文書の関係・パスの配列の項目数が3上限を超過しました」、`source.key`は`tests[0].covers`）。`REQ-002`だけを検査して1／1 |
| `SINGLE-180-09` | 仕様文書2件（`REQ-001`、`REQ-002`）と`limits.specFileCount: 2` | check --full --base | passed／0 | ちょうどは遮断しない。検査文書2、規範文2 |
| `SINGLE-180-10` | `SINGLE-180-09`の仕様文書2件と`limits.specFileCount: 1` | check --full --base | failed／1 | `SPEC-INPUT-LIMIT-001`の1件だけ（summary「仕様文書のファイルが1件上限を超過しました」、発生元は`{file, root, .spec}`で`key`なし。§4.1）。`stop-operation`なので検査文書0、規範文0 |
| `SINGLE-180-11` | `SINGLE-079-01`の入力（1 MiBを超える文書1件）の設定に`limits.specBytes: 1048576`（絶対上限と同じ値を明示） | check --full --base | failed／1 | `SINGLE-079-01`と同じ結果。summaryは「仕様文書のMarkdownが1 MiB上限を超過しました」のまま（§4.1「絶対上限を使うときの診断の文言は変えない」） |
| `SINGLE-180-12` | `SINGLE-180-01`の文書のすべての改行をCRLFにした文書（原文のフロントマターは区切りの行の間で55バイト、改行を正規化すると52バイト）と`limits.frontmatterBytes: 52` | check --full --base | passed／0 | 改行を正規化した後に数え、CRLFも1バイトの改行とするので、ちょうどは遮断しない。検査文書1、規範文1 |
| `SINGLE-180-13` | `SINGLE-180-12`の文書と`limits.frontmatterBytes: 51` | check --full --base | failed／1 | `SINGLE-180-04`と同じ結果（summary「フロントマターが51バイト上限を超過しました」）。検査文書0、規範文0 |
| `SINGLE-180-14` | `SINGLE-180-10`と同じ入力（仕様文書2件と`limits.specFileCount: 1`） | context REQ-001 | failed／1 | 操作全体を止める（`stop-operation`）。診断は`SPEC-INPUT-LIMIT-001`の1件だけ（summary「仕様文書のファイルが1件上限を超過しました」、発生元は`{file, root, .spec}`で`key`なし。§4.1）。起点の`REQ-001`は存在するので`CTX-ROOT-MISSING-001`を返さない。`workspace.id`は`root`、`purpose`は`interpret`、`roots`は`["REQ-001"]`、`contextDigest: null`、`revision`はコミットの`{commit, dirty: false}`、`resolution`は`complete: false`・`documentCount: 0`・`unresolvedStrongRelations: 0`、`documents`・制約台帳・カバレッジは空（結果・診断・終了コード §2。`SINGLE-166-02`・`MULTI-040-08`と同じ形） |
| `SINGLE-180-15` | `SINGLE-180-10`と同じ入力 | verify REQ-001 | failed／1 | 操作全体を止める。最上位の診断は`SINGLE-180-14`と同じ1件だけで、`CTX-ROOT-MISSING-001`を返さない。`scope: selected`、`workspace.id`は`root`、`targetResults`と`commands`は空、`revision`はコミットの`{commit, dirty: false}`（`SINGLE-165-01`・`SINGLE-126-01`と同じ形） |
| `SINGLE-180-16` | `SINGLE-055`の設定に`limits.specFileCount: 3`（`.spec/`の仕様文書3件。ちょうど） | verify REQ-001 | passed／0 | `SINGLE-055`と同じ結果。ちょうどは遮断しない（`context`のちょうどは`SINGLE-181`が固定する） |
| `SINGLE-181` | `SINGLE-042`の設定に、どの上限も超えない`limits`（ファイル単位の5キーを基の入力の最大値に合わせ、引数列の3キーを1にする） | context REQ-001 --purpose verify | passed／0 | `SINGLE-042`と同じ結果で、`contextDigest`も同じ（`limits`はハッシュ値の材料に含めない。コンテキストのハッシュ値の正規化仕様 §3、§4.1） |
| `SINGLE-182-01` | `SINGLE-055`の設定に`limits.expandedArgvCount: 3`（展開した後の要素数ちょうど） | verify REQ-001 | passed／0 | `SINGLE-055`と同じ結果 |
| `SINGLE-182-02` | `SINGLE-055`の設定に`limits.expandedArgvElementBytes: 21`（最長の要素`tests/test_session.py`は21バイト。ちょうど） | verify REQ-001 | passed／0 | `SINGLE-055`と同じ結果 |
| `SINGLE-182-03` | `SINGLE-055`の設定に`limits.expandedArgvElementBytes: 20` | verify REQ-001 | blocked／2 | テスト割当てを起動しない。最上位に`SPEC-VERIFY-BLOCKED-001`の1件（summary「{tests}展開後のargvの要素がバイト数上限20バイトを超えます」、`source.key`は`verify.commands.default.argv`）、検証対象は`blocked`で`bindingRefs: []`、`commands`は空。`contextDigest`は`SINGLE-055`と同じ（`SINGLE-126-08`と同じ形） |
| `SINGLE-182-04` | `SINGLE-055`の設定に`limits.expandedArgvBytes: 48`（要素のバイト数の総和は48バイト。ちょうど） | verify REQ-001 | passed／0 | `SINGLE-055`と同じ結果 |
| `SINGLE-182-05` | `SINGLE-055`の設定に`limits.expandedArgvBytes: 47` | verify REQ-001 | blocked／2 | `SINGLE-182-03`と同じ形で、summaryは「{tests}展開後のargvがバイト数上限47バイトを超えます」 |
| `SINGLE-182-06` | `SINGLE-055`の設定に、複合ワークスペースのスナップショット全体の次元の6キー（`inputBytes`、`statementCount`、`relationEdgeCount`、`traceEntryCount`、`commandDefinitionCount`、`verifyBindingCount`）をすべて1で書く | verify REQ-001 | passed／0 | `SINGLE-055`と同じ結果。単一ワークスペースはこれらのキーを使わない（§4.1） |
| `SINGLE-182-07` | `SINGLE-055`の設定に`limits.expandedArgvCount: 2`（展開した後の要素は3件） | verify REQ-001 | blocked／2 | `SINGLE-182-03`と同じ形で、summaryは「{tests}展開後のargvの要素数が上限2を超えます」 |
| `SINGLE-183-01` | `SINGLE-001`の設定に`limits: {}` | doctor | passed／0 | `SINGLE-001`の結果の最上位に`limits`を加え、16キーすべてが絶対上限（`doctor` §7。空のマッピングも宣言とする） |
| `SINGLE-183-02` | `SINGLE-001`の設定に`limits`の`expandedArgvBytes: 4096`、`specFileCount: 5`（この順に書く） | doctor | passed／0 | `limits`は`specFileCount`が5、`expandedArgvBytes`が4096、残りの14キーが絶対上限。キーは§4.1の表の順 |
| `SINGLE-183-03` | `SINGLE-001`の設定に、`limits`の16キーすべてを絶対上限ちょうどで書く | check --full --base | passed／0 | 診断なし。絶対上限ちょうどの値は設定の不適合にしない（ワークスペース・設定仕様 §5） |
| `SINGLE-183-04` | `SINGLE-001`の設定に`limits: 1024`（マッピングでない） | check --full --base | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（summary「設定キーlimitsはマッピングで指定してください」、`source.key`は`limits`）。同一性を構成できないので`workspace.id`と`source.workspaceId`は`null`（`SINGLE-004-01`と同じ形） |
| `SINGLE-183-05` | `SINGLE-001`の設定に`limits`の未知のキー`futureLimit: 1` | check --full --base | passed_with_warnings／0 | `SPEC-CONFIG-UNKNOWN-001`（`warning`、summary「未知の設定キーです」、`source.key`は`limits.futureLimit`）の1件だけ。判定に使わない |
| `SINGLE-183-06` | `SINGLE-001`の設定に`limits`の`specBytes: 0`（0） | check --full --base | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（summary「設定キーlimits.specBytesは1〜1048576の整数で指定してください」、`source.key`は`limits.specBytes`）。結果の形は`SINGLE-183-04`と同じ（ワークスペース・設定仕様 §5） |
| `SINGLE-183-07` | `SINGLE-001`の設定に`limits`の`documentStatementCount: -1`（負） | check --full --base | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（summary「設定キーlimits.documentStatementCountは1〜1000の整数で指定してください」、`source.key`は`limits.documentStatementCount`）。結果の形は`SINGLE-183-04`と同じ（ワークスペース・設定仕様 §5） |
| `SINGLE-183-08` | `SINGLE-001`の設定に`limits`の`expandedArgvBytes: 1048577`（絶対上限+1） | check --full --base | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（summary「設定キーlimits.expandedArgvBytesは1〜1048576の整数で指定してください」、`source.key`は`limits.expandedArgvBytes`）。結果の形は`SINGLE-183-04`と同じ（ワークスペース・設定仕様 §5） |
| `SINGLE-183-09` | `SINGLE-001`の設定に`limits`の`specFileCount: true`（真偽値） | check --full --base | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（summary「設定キーlimits.specFileCountは1〜10000の整数で指定してください」、`source.key`は`limits.specFileCount`）。結果の形は`SINGLE-183-04`と同じ（ワークスペース・設定仕様 §5） |
| `SINGLE-183-10` | `SINGLE-001`の設定に`limits`の`statementCount: "5"`（文字列） | check --full --base | error／3 | `SPEC-CONFIG-SCHEMA-001`の1件（summary「設定キーlimits.statementCountは1〜100000の整数で指定してください」、`source.key`は`limits.statementCount`）。結果の形は`SINGLE-183-04`と同じ（ワークスペース・設定仕様 §5） |
| `SINGLE-183-11` | `SINGLE-092`の形で、設定は`SINGLE-001`の最小設定に`limits`の`specBytes: 0` | doctor | error／3 | `SINGLE-092`と同じ結果の形で、診断は`SPEC-CONFIG-SCHEMA-001`の1件（`SINGLE-183-06`と同じ）。設定がスキーマに適合しないので`limits`を返さない（`doctor` §7） |
| `SINGLE-183-12` | `SINGLE-001`の設定に値のない`limits:` | check --full --base | error／3 | `SINGLE-183-04`と同じ結果（値のない`limits:`はマッピングでない。ワークスペース・設定仕様 §5） |

### 6.24 入れ子のワークスペースのTASK境界と、予約したディレクトリ

単一ワークスペースのTASK境界は、入れ子のワークスペースのルートとその配下の変更を比較の対象から除く（[`check`仕様 §7](../03_操作仕様/02_check.md#7-task境界)、[ADR-074](../../02.設計書/10_決定記録/ADR-074_入れ子のワークスペースをTASK境界から除き、経過の記録と計画の置き場を予約する.md)）。
入れ子のワークスペースのルートは、作業ワークスペースのルートの下位で、作業ツリーまたは基準版に`.spec/bitz.yaml`を持つディレクトリとし、設定の内容を読まず、シンボリックリンクをたどらない。
名前が`.spec`のセグメントを含むディレクトリは、入れ子のワークスペースのルートにしない。入れ子のワークスペースとして比較から除いた変更が1件以上あれば、そのルートごとに1件、
`SPEC-TASK-BOUNDARY-003`（`warning`。summary「入れ子のワークスペース{path}の配下の変更を、TASK TASK-001の境界の比較から除きました」、`source.path`はルートのディレクトリのワークスペース相対のパス）を返し、
`SPEC-TASK-BOUNDARY-001`と同じく`path`、`code`の辞書順に並べる。変更が入れ子の入れ子の配下にあるときは最も内側のルートで数え、TASKの`changes`が許可した変更でも入れ子として除いたものは数える。予約したディレクトリの除外には返さない（同 §7）。
`SINGLE-184-*`は、TASK-001（`changes: [src/]`）を`check TASK-001 --base HEAD`で検査する。作業ツリーの`.spec/bitz.yaml`は、Gitで追跡しているか、未追跡か、無視されているかによらず数え、
`.spec/bitz.yaml`という名前のディレクトリは数えない（[`check`仕様 §7](../03_操作仕様/02_check.md#7-task境界)。[レビュー記録](../../../fixtures/core/conformance/reviews/single/入れ子のワークスペースと予約したディレクトリのレビュー記録.md)）。
作業ワークスペースの予約したディレクトリ`.spec/journal`と`.spec/plans`の、エントリ自身とその配下の変更も比較の対象から除き、名前が似た別のエントリは除かない（同 §7）。
`.spec/journal`と`.spec/plans`は、エントリの種別にかかわらず既知のエントリとし、探索せず、中身を読まず、未知のエントリとしても扱わない。シンボリックリンクを未知のエントリとする規則からも、
`.spec/reports`と同じく、この2つとその中を除く（[ワークスペース・設定仕様 §3](../02_仕様文書モデル/01_ワークスペース・設定仕様.md#3-探索対象)）。
`SINGLE-185-*`の中身は、仕様文書として読めばIDの重複（`REQ-001`）、ファイル名とIDの不一致、フロントマターの構文の不正になるMarkdownを含む。`SINGLE-185-06`〜`08`と`MULTI-070-01`は、既存のfixture（`SINGLE-042`・`055`・`001`・`MULTI-053-04`）の入力に予約したディレクトリを足し、期待結果は基のfixtureから導く。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-184-01` | 基準版に入れ子のワークスペース`sandbox/exp1`（`sandbox/exp1/.spec/bitz.yaml`）と`sandbox/exp1/note.md`。作業ツリーで`note.md`を変える（未ステージ） | check TASK-ID --base | passed_with_warnings／0 | 入れ子のワークスペースの配下の変更を比較から除き、`SPEC-TASK-BOUNDARY-001`にしない。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件（summary「入れ子のワークスペースsandbox/exp1の配下の変更を、TASK TASK-001の境界の比較から除きました」）。`scope: selected`、検査文書1、規範文0、`dirty: true` |
| `SINGLE-184-02` | `SINGLE-184-01`から`sandbox/exp1/.spec/bitz.yaml`を除く（同じ変更） | check TASK-ID --base | failed／1 | 対照: `SPEC-TASK-BOUNDARY-001`の1件（`sandbox/exp1/note.md`、summary「パスsandbox/exp1/note.mdはTASK-001の変更許可パスの外です」） |
| `SINGLE-184-03` | 基準版に`sandbox/exp1/note.md`だけ。`sandbox/exp1/.spec/bitz.yaml`を追加してステージし（基準版になく、インデックスと作業ツリーにある）、`note.md`を変える | check TASK-ID --base | passed_with_warnings／0 | 作業ツリーの設定で入れ子とし、設定自身の追加と配下の変更を除く。除いた変更は2件でも、診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件（ルートごとに1件） |
| `SINGLE-184-04` | `SINGLE-184-01`の基準版。`sandbox/exp1/.spec/bitz.yaml`を作業ツリーで削除する（未ステージ。ほかの変更なし） | check TASK-ID --base | passed_with_warnings／0 | 設定自身の削除を除く。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-05` | `SINGLE-184-01`の基準版。`sandbox/exp1/.spec/bitz.yaml`の削除をステージし（基準版にだけある）、`note.md`を変える | check TASK-ID --base | passed_with_warnings／0 | 基準版の設定で入れ子とし、設定の削除と配下の変更を除く。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-06` | `SINGLE-184-01`の`sandbox/exp1/.spec/bitz.yaml`がシンボリックリンク（`../../../.spec/bitz.yaml`）。`note.md`を変える | check TASK-ID --base | failed／1 | シンボリックリンクの設定では入れ子にしない。`SINGLE-184-02`と同じ1件 |
| `SINGLE-184-07` | `sandbox/exp1/.spec`がシンボリックリンク（`../cfg`。`sandbox/cfg/bitz.yaml`は通常のファイル）。`note.md`を変える | check TASK-ID --base | failed／1 | シンボリックリンクをたどらないので入れ子にしない。`SINGLE-184-02`と同じ1件 |
| `SINGLE-184-08` | 入れ子のワークスペース`a`の中に入れ子のワークスペース`a/b`（`a/.spec/bitz.yaml`と`a/b/.spec/bitz.yaml`）。`a/top.md`と`a/b/deep.md`を変える | check TASK-ID --base | passed_with_warnings／0 | 入れ子の入れ子の配下も除く。診断は`SPEC-TASK-BOUNDARY-003`の2件（`a`、`a/b`の順）。`a/b/deep.md`は最も内側のルート`a/b`の変更として数え、`a`は`a/top.md`で返す（`check` §7） |
| `SINGLE-184-09` | 2段の下位の入れ子のワークスペース`tools/lab/exp`だけ。`tools/lab/exp/n.md`と`tools/lab/other.md`を変える | check TASK-ID --base | failed／1 | 入れ子の配下だけを除く。`SPEC-TASK-BOUNDARY-003`（`tools/lab/exp`）と、`tools/lab/other.md`の`SPEC-TASK-BOUNDARY-001`の2件（`path`の辞書順） |
| `SINGLE-184-10` | 入れ子のワークスペース`sandbox/exp1`。`sandbox/exp1/note.md`と`sandbox/exp10/note.md`を変える | check TASK-ID --base | failed／1 | 除外はセグメントの境界で行う。`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）と、`sandbox/exp10/note.md`の`SPEC-TASK-BOUNDARY-001`の2件（この順） |
| `SINGLE-184-11` | `SINGLE-184-01`の入れ子の設定がYAMLの構文の不正な設定（`SINGLE-127-43`と同じ） | check TASK-ID --base | passed_with_warnings／0 | 設定の内容を読まず有無だけで判定し、設定の診断（`SPEC-CONFIG-SCHEMA-001`）を出さない。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-12` | `SINGLE-184-01`の基準版。作業ツリーで入れ子の設定だけを構文の不正な設定へ変える | check TASK-ID --base | passed_with_warnings／0 | 入れ子の設定自身の変更を除き、内容を読まない。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-13` | ワークスペースのルートは`app`（リポジトリのルートの下位）。入れ子のワークスペース`app/sandbox/x`。`app/sandbox/x/note.md`を変え、`app`で実行 | check TASK-ID --base | passed_with_warnings／0 | リポジトリのルートがワークスペースのルートより上にあっても入れ子を除く。`workspace`は`root`（`.`）。診断はワークスペース相対の`SPEC-TASK-BOUNDARY-003`（`sandbox/x`）の1件 |
| `SINGLE-184-14` | `SINGLE-184-13`に`app/sandbox/y.md`を足し、`app/sandbox/x/note.md`と`app/sandbox/y.md`を変える（`app`で実行） | check TASK-ID --base | failed／1 | `SPEC-TASK-BOUNDARY-003`（`sandbox/x`）と、ワークスペース相対の`sandbox/y.md`の`SPEC-TASK-BOUNDARY-001`の2件（この順） |
| `SINGLE-184-15` | TASK-001の`changes: [src/, sandbox/exp1/note.md]`（入れ子の配下を指す）。入れ子のワークスペース`sandbox/exp1`。`sandbox/exp1/note.md`と`src2/outside.py`を変える | check TASK-ID --base | failed／1 | 宣言の検査は今どおりで診断を出さない。`changes`が許可する入れ子の配下の変更も入れ子として除くので`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）を返す。`src2/outside.py`の`SPEC-TASK-BOUNDARY-001`と合わせて2件（この順） |
| `SINGLE-184-16` | `SINGLE-184-01`の基準版。作業ワークスペース自身の`.spec/bitz.yaml`（既定値と同じ`context.maxDocuments: 20`を足す）と`sandbox/exp1/note.md`を変える | check TASK-ID --base | failed／1 | 作業ワークスペース自身のルートは入れ子に含めない。`.spec/bitz.yaml`の`SPEC-TASK-BOUNDARY-001`と`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の2件（この順） |
| `SINGLE-184-17` | `SINGLE-184-01`の基準版。作業ツリーに未追跡の`sandbox/exp1/new.md`を作る | check TASK-ID --base | passed_with_warnings／0 | 未追跡のパス（`check` §5の変更集合）も入れ子の配下なら除く。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-18` | 基準版に`sandbox/exp1/note.md`だけ。作業ツリーに`sandbox/exp1/.spec/bitz.yaml`を作り（未追跡。基準版にもインデックスにもない）、`note.md`を変える | check TASK-ID --base | passed_with_warnings／0 | 未追跡の設定でも入れ子とし、設定自身の追加と配下の変更を除く。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-19` | `SINGLE-184-18`の基準版に`.gitignore`（`sandbox/exp1/.spec/bitz.yaml`）を足す。同じ設定を作業ツリーに作り（無視される）、`note.md`を変える | check TASK-ID --base | passed_with_warnings／0 | `.gitignore`で無視された設定でも入れ子とし、配下の変更を除く（無視された設定自身は変更集合に入らないが、`note.md`を除く）。診断は`SPEC-TASK-BOUNDARY-003`（`sandbox/exp1`）の1件 |
| `SINGLE-184-20` | 基準版の`sandbox/exp1/.spec/bitz.yaml`が、`config.yaml`を持つディレクトリ。`note.md`を変える | check TASK-ID --base | failed／1 | 対照: `.spec/bitz.yaml`という名前のディレクトリは設定のファイルではないので入れ子にしない。`SINGLE-184-02`と同じ1件 |
| `SINGLE-184-21` | TASK-001（`changes: [src/]`）と`src/inside.py`だけの基準版（入れ子のワークスペースなし）。作業ツリーに未追跡の`.spec/journal/TASK-001.md`を作る | check TASK-ID --base | passed／0 | 作業ワークスペースの予約したディレクトリ`.spec/journal`の配下の変更を比較から除く。予約したディレクトリの除外には`SPEC-TASK-BOUNDARY-003`を返さない。診断0件 |
| `SINGLE-184-22` | 基準版に`.spec/journal/TASK-001.md`。作業ツリーでそれを変える（未ステージ） | check TASK-ID --base | passed／0 | 追跡しているファイルの変更も除く。診断0件 |
| `SINGLE-184-23` | 基準版に`.spec/plans/TASK-001.md`と`.spec/plans/sub/old.md`。`TASK-001.md`を変えてステージし、`sub/old.md`を作業ツリーで削除する | check TASK-ID --base | passed／0 | `.spec/plans`の配下のステージした変更と削除（下位のディレクトリを含む）も除く。診断0件 |
| `SINGLE-184-24` | 基準版の`.spec/journal`が通常のファイル。作業ツリーでそれを変える | check TASK-ID --base | passed／0 | エントリの種別にかかわらず、エントリ自身の変更も除く。診断0件 |
| `SINGLE-184-25` | 基準版に`.spec/journal/TASK-001.md`。それを変え、作業ツリーに未追跡の`.spec/plans.md`を作る | check TASK-ID --base | failed／1 | 対照: 名前が似た別のエントリは除かない。`.spec/plans.md`の`SPEC-TASK-BOUNDARY-001`（summary「パス.spec/plans.mdはTASK-001の変更許可パスの外です」）と、同じパスの`SPEC-WORKSPACE-UNKNOWN-001`（summaryは`SINGLE-083`と同じ）の2件（同じ`path`なので`code`の辞書順）。`.spec/journal/TASK-001.md`の変更は除く |
| `SINGLE-184-26` | 基準版に`sandbox/.spec/journal/TASK-001.md`（`sandbox`は`.spec/bitz.yaml`を持たない）。それを変える | check TASK-ID --base | failed／1 | 対照: 作業ワークスペースのルートの`.spec`でないので除かない。`SPEC-TASK-BOUNDARY-001`は`sandbox/.spec/journal/TASK-001.md`の1件だけ |
| `SINGLE-184-27` | ワークスペースのルートは`app`（リポジトリのルートの下位）。基準版の`app/.spec/journal/TASK-001.md`を変え、未追跡の`app/.spec/plans/TASK-001.md`を作り、`app`で実行 | check TASK-ID --base | passed／0 | ワークスペース相対へ変換した`.spec/journal`と`.spec/plans`の配下の変更を除く。診断0件 |
| `SINGLE-184-28` | 基準版に`.spec/.spec/bitz.yaml`と`SINGLE-083`と同じREQ-001。作業ツリーで`.spec/.spec`を削除し（未ステージ）、`.spec/bitz.yaml`（`SINGLE-184-16`と同じ変更）とREQ-001の節`Verification`の散文を変える | check TASK-ID --base | failed／1 | 名前が`.spec`のセグメントを含むディレクトリ（作業ワークスペースの`.spec`）を入れ子にしない。`SPEC-TASK-BOUNDARY-001`の3件（`.spec/.spec/bitz.yaml`、`.spec/bitz.yaml`、`.spec/requirements/REQ-001.md`の順）。`SPEC-TASK-BOUNDARY-003`なし。作業ツリーに`.spec/.spec`を残さないので、未知のディレクトリの診断は生じない。REQ-001はTASK-001の完全検査の対象でないので、状態遷移と承認済み要求の保護の対象にならない（`check` §3） |
| `SINGLE-184-29` | 基準版に`.spec/requirements/.spec/bitz.yaml`とREQ-001。作業ツリーで`.spec/requirements/.spec`を削除し、`.spec/bitz.yaml`とREQ-001を`SINGLE-184-28`と同じに変える | check TASK-ID --base | failed／1 | `.spec/requirements`を入れ子にしない。`SPEC-TASK-BOUNDARY-001`の3件（`.spec/bitz.yaml`、`.spec/requirements/.spec/bitz.yaml`、`.spec/requirements/REQ-001.md`の順）。`SPEC-TASK-BOUNDARY-003`なし |
| `SINGLE-184-30` | 基準版に`sandbox/x/.spec/y/.spec/bitz.yaml`、`sandbox/x/.spec/y/note.md`、`sandbox/x/note.md`（`sandbox/x`は`.spec/bitz.yaml`を持たない）。2つの`note.md`を変える | check TASK-ID --base | failed／1 | 作業ワークスペースの`.spec`の外でも、`.spec`のセグメントを含む`sandbox/x/.spec/y`を入れ子にしない。`SPEC-TASK-BOUNDARY-001`の2件（`sandbox/x/.spec/y/note.md`、`sandbox/x/note.md`の順）。`SPEC-TASK-BOUNDARY-003`なし |
| `SINGLE-184-31` | 入れ子のワークスペース`sandbox/exp1`、`sandbox/exp2`、`sandbox/exp3`と、`sandbox/exp2/.spec/v/.spec/bitz.yaml`。`sandbox/exp1/note.md`を変えて未追跡の`sandbox/exp1/new.md`を作り、`sandbox/exp2/note.md`と`sandbox/exp2/.spec/v/note.md`を変える（`exp3`は変えない） | check TASK-ID --base | passed_with_warnings／0 | `SPEC-TASK-BOUNDARY-003`の2件（`sandbox/exp1`、`sandbox/exp2`の順）。ルートごとに1件で、変更を除かなかった`sandbox/exp3`と、ルートにしない`sandbox/exp2/.spec/v`には返さない |
| `SINGLE-184-32` | 基準版に`.spec/journal/.spec/bitz.yaml`と`.spec/journal/TASK-001.md`。`TASK-001.md`を変える | check TASK-ID --base | passed／0 | `.spec/journal`を入れ子にせず、予約したディレクトリの変更として除く。`SPEC-TASK-BOUNDARY-003`を返さない。診断0件 |
| `SINGLE-184-33` | `SINGLE-184-08`の入力。`a/b/deep.md`だけを変える | check TASK-ID --base | passed_with_warnings／0 | 入れ子の入れ子の配下の変更は最も内側のルートの変更として数える（`check` §7）。`SPEC-TASK-BOUNDARY-003`は`a/b`の1件だけで、外側の`a`には返さない |
| `SINGLE-185-01` | `.spec/journal/`に`2026-11-18.md`と`requirements/REQ-001.md`（どちらも`REQ-001`と同じ内容）、壊れたフロントマターの`broken.md`、`sub/notes.txt`。ほかは`SINGLE-083`と同じREQ-001（コミット済み） | check --full --base | passed／0 | 診断0件。`.spec/journal/`を`SPEC-WORKSPACE-UNKNOWN-001`にせず、中身を仕様文書として読まない。検査文書1、規範文1 |
| `SINGLE-185-02` | `SINGLE-185-01`と同じ形の中身を`.spec/plans/`に置く | check --full --base | passed／0 | `SINGLE-185-01`と同じ結果 |
| `SINGLE-185-03` | `.spec/journal`が通常のファイル | check --full --base | passed／0 | エントリの種別にかかわらず既知のエントリとする。`SINGLE-185-01`と同じ結果 |
| `SINGLE-185-04` | `.spec/journal`がシンボリックリンク（`../docs/journal`。リンク先は`REQ-001`と同じ内容のMarkdownと壊れたフロントマターのMarkdown） | check --full --base | passed／0 | エントリの種別にかかわらず既知のエントリとし、リンクをたどらない。`SINGLE-185-01`と同じ結果 |
| `SINGLE-185-05` | `SINGLE-185-01`の`.spec/journal/`と、未知のファイル`.spec/journal.txt`、`.spec/plans.txt` | check --full --base | passed_with_warnings／0 | 対照: 予約した名前と完全に一致しないエントリは未知のエントリ。`SPEC-WORKSPACE-UNKNOWN-001`の2件（`.spec/journal.txt`、`.spec/plans.txt`の順。summaryは`SINGLE-083`と同じ） |
| `SINGLE-185-06` | `SINGLE-042`の入力に、`SINGLE-185-01`と同じ形の`.spec/journal/`と`.spec/plans/` | context REQ-001 --purpose verify | passed／0 | `SINGLE-042`と同じ結果で、`contextDigest`も同じ |
| `SINGLE-185-07` | `SINGLE-055`の入力に、同じ`.spec/journal/`と`.spec/plans/` | verify REQ-001 | passed／0 | `SINGLE-055`と同じ結果 |
| `SINGLE-185-08` | `SINGLE-001`の入力に、同じ`.spec/journal/`と`.spec/plans/` | doctor | passed／0 | `SINGLE-001`と同じ結果 |
| `SINGLE-185-09` | `SINGLE-185-01`の`.spec/journal/`に、ファイルへのシンボリックリンク`linked.md`（`../requirements/REQ-001.md`）、ディレクトリへのシンボリックリンク`linked-dir`（`../../docs/linked`。リンク先は`REQ-001`と同じ内容のMarkdownと壊れたフロントマターのMarkdown）、リンク先のないシンボリックリンク`sub/dangling.md`を足す | check --full --base | passed／0 | `.spec/journal`の中のシンボリックリンクを未知のエントリにせず、たどらない。`SINGLE-185-01`と同じ結果 |
| `SINGLE-185-10` | `SINGLE-185-09`と同じ形の中身を`.spec/plans/`に置く | check --full --base | passed／0 | `SINGLE-185-09`と同じ結果 |

### 6.25 承認済みの契約の保護（TECH、途中のコミット、途中のコミットを完全には読めない場合）

承認済みの契約の保護は、基準版の`approved`のREQとTECHを現在版と比べ、`title`、規範文、強い関係を変えながら状態を`draft`または`outdated`へ戻していない文書を、
途中のコミットにその文書の状態を`draft`または`outdated`へ変えた版がない限り`SPEC-SAFETY-APPROVED-001`（`failed`）とする
（[文書・フロントマター・状態仕様 §8、§8.1、§8.2](../02_仕様文書モデル/02_文書・フロントマター・状態仕様.md#8-承認済み要求の保護)、[ADR-072](../../02.設計書/10_決定記録/ADR-072_承認済みの契約の保護をTECHへ広げ、途中のコミットの状態で再承認を判定する.md)、
[ADR-078](../../02.設計書/10_決定記録/ADR-078_承認済みの契約の保護で認める途中の版を変更したコミットに限り、履歴の読取りに上限を設ける.md)、[ADR-079](../../02.設計書/10_決定記録/ADR-079_承認済みの契約の保護の途中のコミットの読み方と診断の形を定める.md)、
[ADR-081](../../02.設計書/10_決定記録/ADR-081_承認済みの契約の保護で認める途中の版を状態を戻した版に限る.md)）。状態を変えた版とは、`status`が`draft`または`outdated`で、親の少なくとも1つで同じIDの文書がないか、その`status`が`draft`でも`outdated`でもない版である（§8.1）。
診断は意味が変わった1文書に1件で、`source`は現在版のその文書のファイル、`source.key`は変わった項目のうち`title`、`relations.requires`、`relations.refines`、`relations.addresses`、
`relations.supersedes`、`statements`の順で最初のもの、`evidence`は持たない。`summary`は、通常は「状態approvedのREQの意味変更時に文書の状態が戻されていません」（TECHは「状態approvedのTECHの意味変更時に文書の状態が戻されていません」）、途中のコミットを完全には読めない場合
（診断レジストリ`CHECK-APPROVED-MEANING-HISTORY`）は「状態approvedのREQの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）」（TECHは「状態approvedのTECHの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）」）とする。

途中のコミットの履歴は、準備の処理`commit`、`branch`、`checkout`、`merge`、`shallow`で作る（§3.2、[ADR-080](../../02.設計書/10_決定記録/ADR-080_適合harnessの準備の処理にコミット、枝、マージ、シャロークローンを加える.md)）。
`SINGLE-187-*`と`SINGLE-188-*`の多くは、基準版のコミットの直後に枝`base`を作り（承認の前から始めるものは、承認したコミットに作る）、`--base base`で起動する。
REQは`SINGLE-031`と同じ`REQ-001`（規範文1件、`title`は「文書の検査」）、TECHは規範文1件（`TECH-001:AC-01`）を節Contractに持つ`TECH-001`（`title`は「出力の制約」）とし、
`title`の変更はH1も同じく変える。`--full`の結果の`checkedDocumentCount`と`checkedStatementCount`は現在版のすべての仕様文書の数と規範文の数である。
最後の状態がコミット済みでクリーンなら`revision.dirty`は`false`、作業ツリーまたはインデックスに変更があれば`true`とする。部分クローンの欠けたオブジェクトと親のないコミットは、準備の処理で作らない（§3.2）。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-186-01` | `approved`のTECH-001の`title`を作業ツリーで変え、状態は`approved`のまま | check --full --base HEAD | failed／1 | `SPEC-SAFETY-APPROVED-001`の1件（summary「状態approvedのTECHの意味変更時に文書の状態が戻されていません」、`source.key`は`title`）。検査文書1、規範文1 |
| `SINGLE-186-02` | TECH-001の規範文の`operation`の文だけを変える | check --full --base HEAD | failed／1 | 同じ1件で、`source.key`は`statements` |
| `SINGLE-186-03` | `approved`のREQ-001とTECH-001。TECH-001に`relations.requires: [REQ-001]`だけを足す | check --full --base HEAD | failed／1 | TECH-001の1件で、`source.key`は`relations.requires`。検査文書2、規範文2 |
| `SINGLE-186-04` | 規範文のないTECH-001（`SINGLE-033`のTECH-001と同じ形）。`title`を変え、基準版と現在版のどちらにも規範文がない | check --full --base HEAD | failed／1 | TECH-001の1件で、`source.key`は`title`（`title`と強い関係だけを比べる。§8）。検査文書1、規範文0 |
| `SINGLE-186-05` | TECH-001の`title`を変え、状態を`outdated`へ戻す | check --full --base HEAD | passed／0 | 診断なし（`approved -> outdated`は許可した遷移） |
| `SINGLE-186-06` | TECH-001の節Contextの説明文だけを変える | check --full --base HEAD | passed／0 | 保護の対象外。診断なし |
| `SINGLE-186-07` | REQ-001の規範文の`operation`の文だけを変える | check --full --base HEAD | failed／1 | `SPEC-SAFETY-APPROVED-001`の1件（summary「状態approvedのREQの意味変更時に文書の状態が戻されていません」、`source.key`は`statements`） |
| `SINGLE-186-08` | REQ-001と規範文のないTECH-001。REQ-001に`relations.requires: [TECH-001]`だけを足す | check --full --base HEAD | failed／1 | REQ-001の1件で、`source.key`は`relations.requires`。検査文書2、規範文1 |
| `SINGLE-186-09` | `SINGLE-186-08`の入力で、REQ-001の`title`、`relations.requires`、規範文を同時に変える | check --full --base HEAD | failed／1 | 1件だけで、`source.key`は最初の項目の`title` |
| `SINGLE-186-10` | REQ-001、REQ-002、規範文のないTECH-001。REQ-001の規範文を変え、`relations.refines: [REQ-002:AC-01]`と`relations.requires: [TECH-001]`を足す（`title`は変えない） | check --full --base HEAD | failed／1 | 1件だけで、`source.key`は関係型の順で最初の`relations.requires`。検査文書3、規範文2 |
| `SINGLE-186-11` | REQ-001とTECH-001。TECH-001の規範文を変え、`relations.refines: [REQ-001:AC-01]`を足す | check --full --base HEAD | failed／1 | TECH-001の1件で、`source.key`は規範文より前の`relations.refines`。検査文書2、規範文2 |
| `SINGLE-187-01` | 基準版の後に、REQ-001の`title`を変えて状態を`draft`にしたコミット、状態を`approved`に戻したコミットを作る（クリーン） | check --full --base base | passed／0 | 途中のコミットがREQ-001の状態を`approved`から`draft`へ変えたので違反にしない。`dirty: false` |
| `SINGLE-187-02` | 基準版の後に、REQ-001の状態だけを`outdated`にしたコミット、`title`を変えて`approved`にしたコミットを作る | check --full --base HEAD~2 | passed／0 | `outdated`の途中の版も認める。基準版はリビジョンの式で指定する（§3.1） |
| `SINGLE-187-03` | 途中のコミットの版が`rejected`で、その後に`title`を変えて`approved`にする | check --full --base base | failed／1 | `rejected`は`draft`でも`outdated`でもないので違反のまま（summaryは通常の文言） |
| `SINGLE-187-04` | 基準版の後に、`title`を変えた`approved`のREQ-001をコミットし、`draft`の版をインデックスにだけステージし、作業ツリーは`approved`の版に戻す | check --full --base base | failed／1 | インデックスの版は途中の状態としない（§8.1）。`dirty: true` |
| `SINGLE-187-05` | 最初のコミットのREQ-001は`draft`で、そこで枝`old`を作る。REQ-001を`approved`にしたコミットに枝`base`を作る。`old`ではREQ-001に触れず`docs/note.md`を足し、`fixture`で`title`を変え（`approved`のまま）、`old`をマージする | check --full --base base | failed／1 | 枝`old`のコミットはREQ-001の状態を変えていない（親も`draft`）ので、その`draft`の版を途中の状態として認めない（ADR-078、ADR-081） |
| `SINGLE-187-06` | `SINGLE-187-05`の形で、枝`old`のコミットが`draft`のREQ-001の節Verificationを変える。マージの結果は`approved`で、`title`と節Verificationが変わる | check --full --base base | failed／1 | 枝`old`のコミットは`draft`の文書を編集したが、親も`draft`なので状態を変えた版ではなく、途中の状態として認めない（ADR-081。2026-11-21の期待値の訂正。ADR-078の決定1のもとでは`passed`だった）。summaryは通常の文言 |
| `SINGLE-187-07` | `SINGLE-187-05`の形で、枝`old`（REQ-001に触れない）をマージしたコミットでREQ-001を`old`と同じ`draft`の版にし、その後のコミットで`title`を変えて`approved`にする | check --full --base base | passed／0 | マージコミットの版は2つ目の親と同じ`draft`だが、1つ目の親の状態が`approved`なので、状態を変えた版として認める（親の少なくとも1つで状態が`draft`でも`outdated`でもなければ変えた。§8.1） |
| `SINGLE-187-08` | 基準版の後に、`draft`の版をコミットし、次のコミットでパスを`.spec/requirements/REQ-001-renamed.md`へ移して`title`を変え`approved`にする | check --full --base base | passed／0 | 途中のコミットの版と現在版のパスが異なっても、IDで対応付ける |
| `SINGLE-187-09` | `SINGLE-187-05`の形で、枝`old`のコミットがREQ-001（`draft`）のパスだけを`.spec/requirements/REQ-001-renamed.md`へ移す。マージの結果は新しいパスの`approved`で`title`が変わる | check --full --base base | failed／1 | パスだけを変えたコミットは、同じIDの親の版も`draft`なので状態を変えていない。診断の`source.path`は現在版の`.spec/requirements/REQ-001-renamed.md` |
| `SINGLE-187-10` | 途中のコミットのREQ-001のフロントマターがYAMLの構文の不正（`title: [閉じていない`。状態の行は`draft`）。その後に`title`を変えて`approved`にする | check --full --base base | failed／1 | IDを読めない版は`draft`の版としない（`check` §5の索引に入らない版。ADR-079の決定4） |
| `SINGLE-187-11` | `SINGLE-187-01`の形で、途中の`draft`の版を説明文で長くし、`limits.specBytes`をその版のバイト数より1小さくする（基準版と現在版は上限以内） | check --full --base base | failed／1 | 途中の版にも`specBytes`を当て、超えた版をIDを読めない版とする（安全な入出力・互換性 §4.1） |
| `SINGLE-187-12` | `SINGLE-187-11`の入力で、`limits.specBytes`を途中の版のバイト数ちょうどにする | check --full --base base | passed／0 | ちょうどは遮断しない |
| `SINGLE-187-13` | 途中のコミットで、REQ-001を`draft`にし、同じIDの`.spec/requirements/REQ-001-copy.md`（`draft`）も置く。その後のコミットで複製を削除し、`title`を変えて`approved`にする | check --full --base base | failed／1 | 同じIDの文書が2つあるコミットの版は途中の状態として認めない（§8.1） |
| `SINGLE-187-14` | REQ-001とREQ-002。途中のコミットでREQ-001を`draft`にしてREQ-002の`title`を変え（`approved`のまま）、その後のコミットでREQ-001を`approved`にする。両方の`title`が変わる | check --full --base base | failed／1 | REQ-002の1件だけ（文書ごとに判定する）。検査文書2、規範文2 |
| `SINGLE-187-15` | `SINGLE-187-01`の形で、TECH-001を`draft`にしてから`approved`に戻す | check --full --base base | passed／0 | TECHも途中の状態を認める |
| `SINGLE-187-16` | 基準版の後に、`title`を変えて`draft`にしたコミット、`draft`のまま節Verificationを変えたコミット、`approved`に戻したコミットを作る | check --full --base base | passed／0 | `draft`のままの編集のコミットは状態を変えた版ではないが、状態を戻したコミットが別にあるので通過する（ADR-081の`Consequences`。`SINGLE-187-06`は状態を戻したコミットがない対照） |
| `SINGLE-187-17` | 途中のコミット1でREQ-001を`draft`にし、`draft`の複製`.spec/requirements/REQ-001-copy.md`も置く。コミット2で複製だけを削除する（REQ-001は同じバイト列の`draft`）。コミット3で`title`を変えて`approved`にする | check --full --base base | failed／1 | コミット1の版は同じIDの文書が2つあるので認めない。コミット2の版は、親（コミット1）に同じIDの文書が2つあるので、その親との比較では状態を変えたとせず、ほかの親もないので認めない（§8.1） |
| `SINGLE-187-18` | `SINGLE-187-01`の形で、途中の`draft`の版のフロントマターに`x-note`を足して長くし、`limits.frontmatterBytes`をその版のフロントマターの大きさより1小さくする（基準版と現在版は上限以内） | check --full --base base | failed／1 | 途中の版にも`frontmatterBytes`を当て、超えた版をIDを読めない版とする（安全な入出力・互換性 §4.1） |
| `SINGLE-187-19` | `SINGLE-187-18`の入力で、`limits.frontmatterBytes`を途中の版のフロントマターの大きさちょうどにする | check --full --base base | passed／0 | ちょうどは遮断しない |
| `SINGLE-187-20` | 基準版から枝`feat`を分け、`feat`で`title`を変えて`draft`にしたコミットと`approved`にしたコミットを作り、`fixture`で`feat`を早送りせずにマージする | check --full --base base | passed／0 | 状態を戻したコミットは2つ目の親の側にしかないが、途中のコミットのうち少なくとも1つなので通過する（§8.1。1つ目の親の列だけをたどらない） |
| `SINGLE-187-21` | `SINGLE-187-05`の形で、枝`old`（REQ-001は`draft`のまま）に`base`をマージし、マージコミットのREQ-001を`old`と同じ`draft`の版にする。その後のコミットで`title`を変えて`approved`にする（`HEAD`は枝`old`） | check --full --base base | passed／0 | マージコミットの版は1つ目の親（`draft`）と同じ状態だが、2つ目の親（`base`）の状態が`approved`なので、状態を変えた版として認める（親の少なくとも1つ。§8.1） |
| `SINGLE-187-22` | `SINGLE-187-05`の形で、最初のコミットのREQ-001を`outdated`にする。枝`old`で状態だけを`draft`に変え、`fixture`で`title`を変え（`approved`のまま）、`old`をマージする（衝突は`update`で`approved`の版に解く） | check --full --base base | failed／1 | 枝`old`のコミットの版は`draft`だが、親の状態が`outdated`なので状態を`draft`または`outdated`へ変えた版ではない（§8.1、ADR-081） |
| `SINGLE-187-23` | 基準版の後に、YAMLの構文が不正でIDを読めない版のコミット、`title`を変えた読める`draft`の版のコミット、`approved`に戻したコミットを作る | check --full --base base | passed／0 | 親の版のIDを読めなければ、その親には同じIDの文書がない（IDを読めない版は索引に入らない版と同じ。§8.1）ので、読める`draft`の版は状態を変えた版になる |
| `SINGLE-188-01` | `SINGLE-187-01`の入力で、`draft`の途中のコミット（`HEAD~1`）をシャロークローンの境界にする | check --full --base base | failed／1 | 境界が`HEAD`から到達できるので、途中に`draft`の版があっても違反のまま。summary「状態approvedのREQの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）」、`source.key`は`title` |
| `SINGLE-188-02` | 基準版のコミットの後に`docs/note.md`を足したコミットに枝`base`を作り、その後に`SINGLE-187-01`と同じ2つのコミットを作る。基準版の親（`base~1`。最初のコミット）をシャロークローンの境界にする | check --full --base base | failed／1 | 境界が基準版から到達できるので、途中のコミットでもその親でもない境界でも`SINGLE-188-01`と同じ文言の違反 |
| `SINGLE-188-03` | `SINGLE-187-01`の入力で、基準版から分けた枝`other`の`docs/note.md`のコミットだけをシャロークローンの境界にする | check --full --base base | passed／0 | 境界が`HEAD`からも基準版からも到達できないので、通常どおり判定する |
| `SINGLE-188-04` | 基準版のコミットをシャロークローンの境界にし（深さ1）、作業ツリーでREQ-001の`title`を変える | check --full --base HEAD | failed／1 | 基準版が`HEAD`と同じなので境界を見ない。summaryは通常の文言（ADR-079の決定1） |
| `SINGLE-188-05` | `docs/note.md`を足したコミットに枝`old`、REQ-001の`title`を変えたコミットに枝`base`を作り、`old`へ戻して`HEAD`を境界にする | check --full --base base | failed／1 | `HEAD`が基準版の祖先なので途中のコミットはなく、境界を見ない。summaryは通常の文言 |
| `SINGLE-188-06` | TECH-001。基準版の後に、`draft`のコミット、枝`side`の`docs/note.md`のコミット、`side`のマージコミット、`approved`に戻したコミット（途中のコミットは4つ）。`limits.historyCommitCount: 3` | check --full --base base | failed／1 | 途中のコミットの数が上限を超えるので、`draft`の版があっても違反のまま。summary「状態approvedのTECHの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）」（マージコミットと`HEAD`も数える。§4.1） |
| `SINGLE-188-07` | `SINGLE-188-06`の入力で`limits.historyCommitCount: 4` | check --full --base base | passed／0 | ちょうどは遮断しない |
| `SINGLE-188-08` | 設定に`safety.protectApprovedRequirements: false`（基準版のコミットに含むので、基準版と現在版の両方の設定で`false`）。基準版の後に、REQ-001の`title`を変えたコミット（`approved`のまま）を作り、`HEAD`を境界にする | check --full --base base | passed／0 | 保護を無効にした設定では履歴を読まないので、シャロークローンでも違反にしない |
| `SINGLE-188-09` | `SINGLE-188-01`の入力 | check REQ-001 --base base | failed／1 | 明示対象でも途中のコミットを読む。`scope: selected`、検査文書1、規範文1、`SINGLE-188-01`と同じ診断 |
| `SINGLE-188-10` | 基準版のコミットを`setup.baseCommit`で作り、`HEAD`を境界にし、作業ツリーでREQ-001の`title`を変える。`--base`を省く（§3の例外。監査がIDで列挙する） | check REQ-001 | failed／1 | `--base`なしでは基準版を`HEAD`とする（`check` §5）。深さ1のチェックアウトでも通常の文言（ADR-079の`Consequences`）。`scope: selected` |
| `SINGLE-188-11` | `SINGLE-186-01`の入力 | check --full --base HEAD --format text | failed／1 | 要約行`check failed scope=full targets=1 diagnostics=1 (<duration>ms)`と、診断の行`root:.spec/technical/TECH-001.md::: error: SPEC-SAFETY-APPROVED-001: 状態approvedのTECHの意味変更時に文書の状態が戻されていません`（結果・診断・終了コード §7） |
| `SINGLE-188-12` | `SINGLE-188-01`の入力 | check --full --base base --format text | failed／1 | 要約行と、診断の行`root:.spec/requirements/REQ-001.md::: error: SPEC-SAFETY-APPROVED-001: 状態approvedのREQの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）` |
| `SINGLE-188-13` | 基準版のコミットから枝`side`を分け、`docs/note.md`を足したコミット（枝の先端）に枝`base`を作る。`fixture`で`SINGLE-187-01`と同じ2つのコミットを作り、基準版（`base`）をシャロークローンの境界にする | check --full --base base | failed／1 | 基準版は`HEAD`の祖先でなく、境界は`HEAD`から到達できないが、基準版から到達できるので、途中に`draft`の版があっても`SINGLE-188-01`と同じ文言の違反 |
| `SINGLE-188-14` | `SINGLE-188-13`の形で、枝`side`にもう1つコミットを足して枝`base`を作り、枝の上の祖先（`base~1`）を境界にする | check --full --base base | failed／1 | 境界は基準版自身でも途中のコミットの親でもないが、基準版から到達できるので同じ違反 |
| `SINGLE-189-01` | 基準版の設定は保護の既定（`true`）。作業ツリーで、設定に`safety.protectApprovedRequirements: false`を足し、同じ変更でREQ-001の`title`を変える | check --full --base HEAD | failed／1 | 保護は基準版と現在版の設定のどちらかで有効なら有効（§8、ADR-082の決定4）。`SPEC-SAFETY-APPROVED-001`の1件（summary「状態approvedのREQの意味変更時に文書の状態が戻されていません」） |
| `SINGLE-189-02` | 基準版の設定は`safety.protectApprovedRequirements: false`。作業ツリーでその行を除き（現在版は既定の`true`）、REQ-001の`title`を変える | check --full --base HEAD | failed／1 | 現在版の設定で有効なので保護する。`SINGLE-189-01`と同じ診断 |
| `SINGLE-189-03` | 基準版と現在版の設定がどちらも`safety.protectApprovedRequirements: false`。作業ツリーでREQ-001の`title`を変える | check --full --base HEAD | passed／0 | 両方の設定で`false`と明示した場合だけ無効とする |
| `SINGLE-189-04` | 基準版の設定の値が文字列`"false"`（真偽値でないのでスキーマに適合しない）。作業ツリーで設定を`false`（真偽値）に直し、REQ-001の`title`を変える | check --full --base HEAD | failed／1 | スキーマに適合しない基準版の設定は、基準版の側を有効とみなす（§8、ADR-082の決定4）。`SINGLE-189-01`と同じ診断。現在版の設定は適合するので設定の診断はない |
| `SINGLE-189-05` | `SINGLE-187-01`の形で、途中の`draft`の版だけが`relations.related`に3件を持ち、`limits.documentArrayItemCount: 2`（基準版と現在版は配列を持たない） | check --full --base base | failed／1 | 途中の版にも`documentArrayItemCount`を当て、超えた版をIDを読めない版とする（安全な入出力・互換性 §4.1、ADR-082の決定3） |
| `SINGLE-189-06` | `SINGLE-189-05`の入力で`limits.documentArrayItemCount: 3` | check --full --base base | passed／0 | ちょうどは遮断しない |

### 6.26 変更集合の名前の変更（`selection`の件数）

変更集合は、Gitの名前の変更とコピーの検出をせずに求め、名前の変更は移動元のパスの削除と移動先のパスの追加として入れる。`selection.changedPathCount`は変更集合のパスの数、
`selection.excludedCodeTestPathCount`はどの逆索引にも該当しないコードまたはテストのパスの数で、名前の変更は2つのパスとして数える
（[`check`仕様 §5、§9](../03_操作仕様/02_check.md#5-git基準版と変更集合)、[ADR-083](../../02.設計書/10_決定記録/ADR-083_変更集合をGitの名前の変更の検出なしに求め、Gitの読取りの失敗をblockedにする.md)）。
どれも引数なしの`check --base HEAD`（`scope: changed`）で、`revision.dirty`は`true`である。変更集合または入れ子の判定に使う設定のパスの一覧をGitから求められない場合
（`SPEC-GIT-CHANGES-001`）は、Gitの読取りの失敗を準備の処理で作れないので、適合fixtureを置かない（Coreの単体試験で確かめる）。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-190-01` | `approved`のREQ-001（`implements`なし）と、どの文書にも所有されないコード`src/old.py`。作業ツリーだけで`src/new.py`へ移す | check --base HEAD | passed／0 | `selection`は`changedPathCount: 2`、`targetDocumentCount: 0`、`excludedCodeTestPathCount: 2`。診断なし |
| `SINGLE-190-02` | `SINGLE-190-01`と同じ移動をステージする（インデックス。同じ内容なのでGitは名前の変更として検出し得る） | check --base HEAD | passed／0 | `SINGLE-190-01`と同じ結果（名前の変更を検出しない） |
| `SINGLE-190-03` | `approved`のREQ-001が`implements: [src/old.py]`で所有するコードを`src/new.py`へ移し、ステージする | check --base HEAD | failed／1 | 移動元だけが`implements`の逆索引でREQ-001へ写り、移動先は所有されない（§6）。`changedPathCount: 2`、`targetDocumentCount: 1`、`excludedCodeTestPathCount: 1`。REQ-001の`SPEC-PATH-INVALID-001`の1件（summary「実装パスが存在しません」、`source.key`は`implements`。`SINGLE-024`と同じ形） |
| `SINGLE-190-04` | `approved`のREQ-001のパスだけを`.spec/requirements/REQ-001-renamed.md`へ移し、ステージする | check --base HEAD | passed／0 | 2つのパスを同じ文書IDのREQ-001へ写す（移動元は基準版のID。§9）。`changedPathCount: 2`、`targetDocumentCount: 1`、`excludedCodeTestPathCount: 0` |
| `SINGLE-190-05` | `SINGLE-190-04`と同じ移動を作業ツリーだけで行う | check --base HEAD | passed／0 | `SINGLE-190-04`と同じ結果 |

### 6.27 SHA-256のリポジトリ

Core 1.0は、オブジェクトの形式がSHA-1とSHA-256のリポジトリを対象とし、ほかの規則はオブジェクトの形式によらず同じとする
（[Core実行環境・CLI基盤契約 §4](06_Core実行環境・CLI基盤契約.md#4-git)、[ADR-084](../../02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)の決定5）。
リポジトリは`setup.objectFormat: sha256`で作る（§3.1）。`doctor`の結果は`revision`を持たないので、期待結果は基のfixtureと同じである。`revision`を持つ操作の期待結果は、基のfixtureの結果の`revision.base`と`revision.commit`を64桁の`0`にしたものである（§4、[ADR-085](../../02.設計書/10_決定記録/ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md)の決定2）。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-191-01` | `SINGLE-001`の入力を、`setup.objectFormat: sha256`のリポジトリにコミットする | doctor | passed／0 | `SINGLE-001`と同じ結果。検査項目`git`は`passed`で、`SPEC-DOCTOR-GIT-001`を返さない（`doctor` §6） |
| `SINGLE-191-02` | `SINGLE-041`の入力と変更を、`sha256`のリポジトリで準備する | check --base HEAD | passed／0 | `SINGLE-041`と同じ`selection`と診断で、`revision`は64桁の`0` |
| `SINGLE-191-03` | `SINGLE-031`の入力と変更を、`sha256`のリポジトリで準備する | check --full --base HEAD | failed／1 | `SINGLE-031`と同じ`SPEC-SAFETY-APPROVED-001`の1件。`revision`は64桁の`0` |
| `SINGLE-191-04` | `SINGLE-187-01`の履歴（`draft`へ戻して再承認）を、`sha256`のリポジトリで準備する | check --full --base base | passed／0 | 途中のコミットを読み、`SINGLE-187-01`と同じ結果。`revision`は64桁の`0` |
| `SINGLE-191-05` | `SINGLE-105-01`の入力を、`sha256`のリポジトリで準備する | context REQ-001 --purpose verify | passed／0 | `SINGLE-105-01`と同じ結果（`contextDigest`を含む）。`revision.commit`は64桁の`0` |
| `SINGLE-191-06` | `SINGLE-055`の入力を、`sha256`のリポジトリにコミットする（`SINGLE-055`はコミットのないリポジトリ） | verify REQ-001 | passed／0 | `revision`は`{commit: 64桁の0, dirty: false}`、ほかは`SINGLE-055`と同じ結果 |

### 6.28 UTF-8でないパスの名前

`check`と全体事前検査で読むGitのパスの一覧に、UTF-8として復号できないパスがあれば、パスごとに`SPEC-PATH-INVALID-001`（`error`、`failed`。`CHECK-PATH-NOT-UTF8`）を返し、
そのパスを除いて続ける。変更集合では、どの逆索引にも該当しないパスとして数える（[安全な入出力・互換性 §6](02_安全な入出力・互換性.md#6-正規パス)、
[`check`仕様 §5、§9](../03_操作仕様/02_check.md#5-git基準版と変更集合)、[ADR-084](../../02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)の決定1）。
UTF-8でない名前は`setup.materialize`の`toBytes`で作る（§3.1の1.5。Linux専用）。

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `SINGLE-192-01` | `approved`のREQ-001。基準版のコミットは`.spec/`だけを含み、未追跡の`notes/<0xff>.txt`（`toBytes`で作る、UTF-8でない名前） | check --base HEAD | failed／1 | `SPEC-PATH-INVALID-001`の1件（summary「パスnotes/\xff.txtの名前をUTF-8として読めません」、`source`は`{file, root, notes/\xff.txt}`で`key`なし）。`selection`は`changedPathCount: 1`、`targetDocumentCount: 0`、`excludedCodeTestPathCount: 1`。`dirty: true` |
| `SINGLE-192-02` | `SINGLE-184-*`と同じTASK-001（`changes: [src/]`）。基準版のコミットに入れ子の設定`sandbox/<0xff>/.spec/bitz.yaml`（`toBytes`で作る）を含め、作業ツリーで`src/inside.py`を変える | check TASK-001 --base HEAD | passed／0 | 診断なし。入れ子のワークスペースの判定（`check` §7）に使う設定のパスの一覧のUTF-8でないパスは、診断せずに除く（安全な入出力・互換性 §6。ADR-087の決定1）。変わっていない設定なので変更集合にも入らない。`scope: selected`、検査文書1、規範文0、`dirty: true` |
| `SINGLE-192-03` | `SINGLE-192-01`の入力で、未追跡の`notes/<0xff>.txt`をステージする（基準版とインデックスの差分） | check --base HEAD | failed／1 | `SINGLE-192-01`と同じ結果（summary「パスnotes/\xff.txtの名前をUTF-8として読めません」、`source`は`{file, root, notes/\xff.txt}`、`selection`は1・0・1） |
| `SINGLE-192-04` | `SINGLE-192-01`の入力を基準版のコミットに含め、作業ツリーで`notes`を削除する（インデックスと作業ツリーの差分） | check --base HEAD | failed／1 | `SINGLE-192-01`と同じ結果 |
| `SINGLE-192-05` | `SINGLE-184-*`と同じTASK-001（`changes: [src/]`）。変更許可パスの外に未追跡の`docs/<0xff>.txt` | check TASK-001 --base HEAD | failed／1 | UTF-8でないパスは一覧から除く（安全な入出力・互換性 §6）ので、`SPEC-TASK-BOUNDARY-001`を返さず、`SPEC-PATH-INVALID-001`の1件だけ（`source.path`は`docs/\xff.txt`）。`scope: selected`、検査文書1、規範文0 |
| `SINGLE-192-06` | `SINGLE-192-01`の入力 | check --full --base HEAD | failed／1 | `--full`でも変更集合を求めるので同じ診断の1件。`scope: full`、検査文書1、規範文1 |
| `SINGLE-192-07` | `SINGLE-192-01`の入力 | check REQ-001 --base HEAD | failed／1 | 明示対象でも同じ診断の1件。`scope: selected`、検査文書1、規範文1 |
| `SINGLE-192-08` | `SINGLE-192-01`の形で、名前のバイト列が`notes/caf`、`c3 a9`（é）、`ff`、`.txt` | check --base HEAD | failed／1 | 復号できないバイトだけを`\xNN`で表し、正しいマルチバイトの文字はそのまま（summary「パスnotes/café\xff.txtの名前をUTF-8として読めません」、`source.path`は`notes/café\xff.txt`）。`selection`は1・0・1 |
| `SINGLE-192-09` | `SINGLE-192-02`の入力で、作業ツリーを変えない | check TASK-001 --base HEAD | passed／0 | 対照: 診断なし。`SINGLE-192-02`と同じ結果で`dirty: false`。入れ子の判定に使う設定のパスの一覧のUTF-8でないパスは、境界の比較の候補の有無によらず結果を変えない（安全な入出力・互換性 §6。ADR-087の決定1） |
| `SINGLE-192-10` | `SINGLE-184-*`と同じTASK-001（`changes: [src/]`）。基準版のコミットは`.spec/`と`src/`だけで、入れ子の設定`sandbox/<0xff>/.spec/bitz.yaml`（`toBytes`で作る）を未追跡で残し、作業ツリーで`src/inside.py`を変える | check TASK-001 --base HEAD | failed／1 | 変更集合のUTF-8でないパスとして`SPEC-PATH-INVALID-001`の1件だけ（summary「パスsandbox/\xff/.spec/bitz.yamlの名前をUTF-8として読めません」、`source`は`{file, root, sandbox/\xff/.spec/bitz.yaml}`）。作業ツリーの入れ子の判定の一覧からは診断せずに除くので、入れ子のルートにせず`SPEC-TASK-BOUNDARY-003`を返さない。変更集合の一覧からも除くので`SPEC-TASK-BOUNDARY-001`を返さない（ADR-087の決定1、`SINGLE-192-05`）。`scope: selected`、検査文書1、規範文0、`dirty: true` |

## 7. 最小matrix: 複合ワークスペース

| fixture | 主な入力 | 操作 | 状態／終了コード | 必須確認 |
|---|---|---|---|---|
| `MULTI-001` | 別ワークスペースに同じローカルID | check all | passed／0 | 修飾IDで衝突しない |
| `MULTI-002-01` | 横断する`refines`と直接のカバレッジ | context | passed／0 | 修飾エッジ、カバレッジ、正規JSONとハッシュ値のgolden完全一致、2回の実行も一致 |
| `MULTI-002-02` | 横断する`refines`と直接のカバレッジ | verify | passed／0 | 修飾エッジ、ハッシュ値、カバレッジ |
| `MULTI-003` | 非修飾で別ワークスペースだけにある参照先 | check all | failed／1 | `SPEC-MULTI-REF-001`だけ |
| `MULTI-004-01` | `context`時に存在するワークスペース内の参照先が不在 | context | failed／1 | `SPEC-RELATION-MISSING-001`だけ |
| `MULTI-004-02` | `check`時に存在するワークスペース内の参照先が不在 | check | failed／1 | `SPEC-RELATION-MISSING-001`だけ |
| `MULTI-027-01` | メンバー`web`のREQ-001が、ルート`platform`のTECH-020を`requires`し、TECH-020が状態`proposed`のADR-001（`platform`）を`requires`する（`web`の作業ディレクトリから起点`REQ-001`。2026-11-29に、ADR-073の向きの規則に合わせてTECH-020とADR-001を`api`から`platform`へ移した） | context --purpose implement | failed／1 | 他のワークスペースの文書でも、状態の検査の`CTX-STATE-001`ではなく、型制約の`CTX-RELATION-TYPE-001`の1件（発生元は`workspaceId: platform`の`.spec/technical/TECH-020.md`の`relations.requires`、`evidence`は`ADR-001`）。`unresolvedStrongRelations`は1、`contextDigest`は`null` |
| `MULTI-027-02` | `MULTI-027-01`と同じ入力（REQ-001は通るテスト対応を持つ） | verify `web::REQ-001` | failed／1 | 同じ`CTX-RELATION-TYPE-001`が検証対象の`diagnostics`に1件、`contextDigest: null`、`bindingRefs: []`、テストを開始しない |
| `MULTI-028` | メンバー`web`のTASK-001が、ルート`platform`の規範文のないTECH-020（`platform`のコマンド`backend`で文書単位のテストを宣言する）を`addresses`する（2026-11-29に、ADR-073の向きの規則に合わせてTECH-020を`api`から`platform`へ移した） | verify `web::TASK-001` | passed／0 | `statements: []`、`bindingRefs`は`platform::backend`の1件、`commands`は`platform`が所有するテストを実行し、`covers`は`platform::TECH-020`。修飾IDの`platform::TECH-020`を文書として扱い、例外で失敗しない |
| `MULTI-029-01` | ルート`platform`のREQ-001（`MUST`の規範文1件）とTECH-020（関係なし）、`web`のTECH-010（`platform::TECH-020`を`requires`し、`platform::REQ-001:AC-01`を`refines`する）とTECH-011（関係なし）、`api`の無関係なTECH-050（存在しないTECH-998を`requires`する）。状態はすべて`approved`で、変更集合は空（`apps/web`で実行。2026-11-29に、ADR-073の向きの規則に合わせてTECH-020を`api`から`platform`へ移した） | check --full | passed／0 | 修飾した参照を`SPEC-RELATION-MISSING-001`にしない。`workspace`は`web`（`apps/web`）。完全検査は`web`の2文書と、閉包で到達した`platform::TECH-020`、`platform::REQ-001`の4文書、規範文1件で、無関係な`api::TECH-050`の誤りは返さない |
| `MULTI-029-02` | `MULTI-029-01`と同じ入力（リポジトリのルートで実行） | check --workspace web --full | passed／0 | `MULTI-029-01`と同じ結果。ルートで`--workspace`を指定すると作業ワークスペースが`web`になる |
| `MULTI-029-03` | `web`のTASK-030（状態`open`。`platform::TECH-020`を`requires`する）の本文を変更する。ルート`platform`のTECH-020（存在しないTECH-999を`requires`する）、`web::TASK-030`を`requires`するTASK-040（状態`open`。存在しないTASK-997も`requires`する）、TECH-020を`refines`するTECH-060と無関係なTECH-050（それぞれ存在しない参照を1件持つ）（`apps/web`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、他のワークスペースの文書を`api`から`platform`へ移し、変更する文書と直接の逆参照をTASKにした） | check（引数なし） | failed／1 | `scope: changed`、`workspace`は`web`（`apps/web`）、`selection`は`changedPathCount: 1`、`targetDocumentCount: 1`、`excludedCodeTestPathCount: 0`。診断は直接の逆参照の`platform::TASK-040`と閉包で到達した`platform::TECH-020`の`SPEC-RELATION-MISSING-001`の2件（`path`の順）で、`workspaceId`は`platform`。閉包の逆参照の`platform::TECH-060`と無関係な`platform::TECH-050`は対象にしない |
| `MULTI-030-01` | ルート`platform`、メンバー`web`、`api`。`web`の基準版の`approved`のREQ 2件（REQ-010、REQ-011）。作業ツリーでREQ-010の`title`と見出しを変えて状態は`approved`のままにし、REQ-011を削除する（`apps/web`で実行） | check --full --base | failed／1 | `scope: full`、`workspace`は`web`（`apps/web`）、`checkedDocumentCount`は1（`web`の現在版に残るREQ-010。関係を宣言しないので閉包と逆参照で加わる文書はない。削除したREQ-011は数えない）、`checkedStatementCount`は1。診断は`REQ-010`の`SPEC-SAFETY-APPROVED-001`（`source.key`は`title`）と`REQ-011`の`SPEC-STATE-TRANSITION-001`の2件で、`workspaceId`は`web`、`path`は`web`のルートからの相対。基準版との比較は作業ワークスペースの文書だけに行い、現在のディレクトリによらない |
| `MULTI-030-02` | ルート`platform`、メンバー`web`、`api`（`web`にREQ-010）。メンバーの外に未追跡で無視されない`tools/x/.spec/bitz.yaml`（カタログ未登録）を置く（`apps/web`で実行） | check --all-workspaces --base | blocked／2 | `workspaces: []`、`scope: all-workspaces`。診断は`SPEC-MULTI-UNREGISTERED-001`の1件（`workspaceId: null`、`path`は`tools/x/.spec/bitz.yaml`）。候補は現在のディレクトリによらずリポジトリ全体から列挙するので、ルートで実行した場合と同じ。`revision.dirty`は`true` |
| `MULTI-031-01` | ルート`platform`、メンバー`web`、`api`。ルートと`web`が同じローカルID `REQ-001`の`approved`のREQを持つ（ルートは規範文2件、`web`は1件で、タイトルと本文が異なる）。`web`のTECH-010と`api`のTECH-020は関係を宣言しない。変更集合は空（`apps/web`で実行） | check --workspace platform --full | passed／0 | `workspace`は`platform`（`.`）。メンバーの中から`--workspace`でルートのIDを指定すると、最寄りの設定の`web`ではなくルートが作業ワークスペースになる（複合ワークスペース仕様 §3の5.）。完全検査の対象は`platform`の文書だけで、`checkedDocumentCount`は1（`platform::REQ-001`）、`checkedStatementCount`は2。メンバーの文書は閉包にも逆参照にも入らないので対象にしない |
| `MULTI-031-02` | `MULTI-031-01`と同じ入力（`apps/web`で実行） | context --workspace platform REQ-001 --purpose interpret | passed／0 | 非修飾の起点`REQ-001`は`--workspace`のルートで解決し、`roots`は`["platform::REQ-001"]`（`web::REQ-001`ではない）。`workspace`は`platform`（`.`）、文書は`platform::REQ-001`の1件（`workspaceId: platform`、`path`は`.spec/requirements/REQ-001.md`、本文はルートのREQ-001）、`resolution.workspaces`は`platform`の1件、`crossWorkspaceEdges`は空。目的`interpret`は対象規範文を持たないので制約台帳とカバレッジは空。`contextDigest`は参照計算（到達ワークスペースは`platform`だけ）の値 |
| `MULTI-034-01` | ルート`platform`のREQ-001（`MUST`の規範文`AC-01`）、`web`のTECH-010（`platform::REQ-001:AC-01`を`refines`し、コマンド`frontend`のテスト対応で`AC-01`をカバーする）、`api`のTECH-010（`web`と同じローカルID。規範文を持たず、コマンド`backend`の文書単位のテスト対応を持つ）。状態はすべて`approved`（`apps/web`で実行） | verify TECH-010 | passed／0 | メンバーの中の非修飾のIDは、最寄りの設定のメンバー`web`で解決し、`target`は`web::TECH-010`（`api::TECH-010`ではない）。`scope: selected`、`workspace`は`web`（`apps/web`）、`statements`は空、`bindingRefs`は`web::frontend`、`commands`は`web`が所有する1件（`covers`は`platform::REQ-001:AC-01`）。修飾した関係`platform::REQ-001:AC-01`は統合索引で解決し、遮断しない。`contextDigest`は参照計算の値 |
| `MULTI-034-02` | `MULTI-034-01`と同じ入力（リポジトリのルートで実行） | verify TECH-010 --workspace web | passed／0 | `--workspace`が最寄りの設定のルートを置き換え、`MULTI-034-01`と同じ結果（`workspace`は`web`、`scope: selected`）。非修飾の`TECH-010`は`--workspace`のメンバーで解決する（複合ワークスペース仕様 §3の5.） |
| `MULTI-034-03` | `MULTI-034-01`と同じ入力（リポジトリのルートで実行） | verify --workspace web | passed／0 | `scope: all`、`workspace`は`web`（`apps/web`）。既定の対象は作業ワークスペース`web`の文書だけで、`targetResults`は`web::TECH-010`の1件（`platform::REQ-001`と`api::TECH-010`を対象に加えない）。`commands`は`web::frontend`の1件 |
| `MULTI-034-04` | `MULTI-034-01`と同じ入力（リポジトリのルートで実行） | verify | passed／0 | `scope: all`、`workspace`は`platform`（`.`）。誤って`blocked`にならない。既定の対象はルートの`approved`のREQだけで、`targetResults`は`platform::REQ-001`の1件（`statements`は`platform::REQ-001:AC-01`、`bindingRefs`は`web::frontend`）。`web::TECH-010`と`api::TECH-010`を対象に加えない。`commands`は`web::frontend`の1件 |
| `MULTI-034-05` | `MULTI-034-01`と同じ入力（`apps/web`で実行） | verify | passed／0 | `scope: all`、`workspace`は`web`（`apps/web`）。既定の対象は`web`の文書だけで、`MULTI-034-03`と同じ`targetResults`と`commands` |
| `MULTI-034-06` | `MULTI-034-01`と同じ入力（`apps/web`で実行） | verify REQ-009 | failed／1 | 存在しない非修飾の文書ID。`scope: selected`、`workspace`は`web`（`apps/web`）。`target`は検証対象の正規ID（`verify` §8、複合ワークスペース仕様 §4）として作業ワークスペースで修飾した`web::REQ-009`（非修飾の`REQ-009`ではない）。診断は`targetResults[]`の`CTX-ROOT-MISSING-001`の1件（`error`、`failed`、発生元は呼出しの引数`REQ-009`）で、`contextDigest`は`null`、`statements`と`bindingRefs`は空、`commands`は空（テストを開始しない）。最上位の`diagnostics`は空 |
| `MULTI-005` | 未知`--workspace` | check | 結果なし／4 | 標準出力結果なし、レポートなし |
| `MULTI-006` | Git既知の未登録設定 | check all | blocked／2 | `workspaces: []`、コマンドなし |
| `MULTI-007-01` | メンバーの入れ子 | doctor all | failed／1 | `SPEC-MULTI-PATH-001` |
| `MULTI-007-02` | メンバーがサブモジュール | doctor all | failed／1 | `SPEC-MULTI-PATH-001` |
| `MULTI-007-03` | メンバーが別ワークツリー | doctor all | failed／1 | `SPEC-MULTI-PATH-001` |
| `MULTI-008` | 末端がシンボリックリンクの`implements`が別メンバーのコードを指す | check all | failed／1 | リンクを辿らず存在しないパス。`web`に`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」、キー`implements`）。所有境界のコード、TASKのコードなし。2026-11-15に`SPEC-MULTI-OWNERSHIP-001`から訂正した（ADR-051）。修正前のCoreは`SPEC-MULTI-OWNERSHIP-001` |
| `MULTI-009` | `src/`と`src2/`のTASK変更 | explicit TASK check | failed／1 | セグメント境界 |
| `MULTI-010` | 基準版と現在版でシンボリックリンクのリンク先を変更 | explicit TASK check | passed／0 | 差分のシンボリックリンクのエントリは、エントリ自身の字句のパス（`src/link`。許可の`src/`の配下）だけで許可を判定し、基準版と現在版のリンク先を使わない。診断は0件。2026-11-15に`failed`から訂正した（ADR-051）。修正前のCoreは`failed`／1 |
| `MULTI-011` | 1メンバーの文書が`failed`、後続のワークスペースは独立 | check all | failed／1 | 後続のワークスペースの件数を保持 |
| `MULTI-012` | 不正な文書に強く依存する検証対象。メンバー`api`のTECH-020は規範文IDの重複を持ち（`skip-document`）、同じ`api`のTECH-011が`TECH-020`を`requires`し`platform::REQ-001:AC-01`を`refines`する。`web`のTECH-010は`platform::REQ-001:AC-01`だけを`refines`する（2026-11-29に、ADR-073の向きの規則に合わせて入力を改めた） | verify all | failed／1 | 依存する検証対象は`blocked`、独立した検証対象は実行。`api::TECH-020`は`EAI-CORE-ID-002`で`failed`。`api::TECH-011`は、索引に入らない`TECH-020`への参照なので`SPEC-RELATION-MISSING-001`（`evidence`は`TECH-020`）の1件で`failed`とし、依存遮断を重ねない（関係・トレースモデル §5.1、複合ワークスペース仕様 §8。2026-11-29の利用者の決定）。`platform::REQ-001`は非成功の具体化文書`api::TECH-011`を閉包に必要とするので`SPEC-MULTI-DEPENDENCY-001`／`blocked`（`dependencyWorkspaces`は`api`、`dependencySpecRefs`は根本原因の`api::TECH-020`。複合ワークスペース仕様 §8）。`platform::REQ-002`、`api::TECH-030`、`web::TECH-010`は通過し、`api::backend`と`web::frontend`を実行する。ワークスペースの状態は`blocked`、`failed`、`passed` |
| `MULTI-013` | 異なる2つのコンテキスト、共有するテスト割当て | verify all | passed／0 | ハッシュ値2件、コマンド1件 |
| `MULTI-014` | コマンド失敗後に独立したテスト割当てあり | verify all | failed／1 | 後続のテスト割当ても実行 |
| `MULTI-015` | 1メンバーだけ対象0件 | verify all | passed_with_warnings／0 | メンバーの`warning`、空配列 |
| `MULTI-016` | 複合ワークスペース全体で対象0件 | verify all | blocked／2 | 空CIを成功にしない |
| `MULTI-017` | IDを維持したメンバーのパス移動 | check all with base | passed／0 | 同一ワークスペース扱い |
| `MULTI-018-01` | メンバーのワークスペースID変更 | check all with base | failed／1 | 管理済みSPEC削除検査 |
| `MULTI-018-02` | メンバーの削除 | check all with base | failed／1 | 管理済みSPEC削除検査 |
| `MULTI-019` | Git不在 | doctor all | blocked／2 | `SPEC-MULTI-GIT-001` |
| `MULTI-020-01` | `memberCount = 99` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-02` | `memberCount = 100` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-03` | `specFileCount = 9,999` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-04` | `specFileCount = 10,000` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-05` | `inputBytes = 268,435,455` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-06` | `inputBytes = 268,435,456` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-07` | `statementCount = 99,999` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-08` | `statementCount = 100,000` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-09` | `relationEdgeCount = 999,999` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-10` | `relationEdgeCount = 1,000,000` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-11` | `traceEntryCount = 999,999` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-12` | `traceEntryCount = 1,000,000` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-13` | `commandDefinitionCount = 9,999` | check all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-14` | `commandDefinitionCount = 10,000` | check all | passed／0 | 境界値を誤遮断しない |
| `MULTI-020-15` | `verifyBindingCount = 9,999` | verify all | passed／0 | 境界内を誤遮断しない |
| `MULTI-020-16` | `verifyBindingCount = 10,000` | verify all | passed／0 | 境界値を誤遮断しない |
| `MULTI-021-01` | `memberCount = 101` | check all | blocked／2 | `dimension=memberCount`、`limit=100`、早期停止 |
| `MULTI-021-02` | `specFileCount = 10,001` | check all | blocked／2 | `dimension=specFileCount`、`limit=10000`、早期停止 |
| `MULTI-021-03` | `inputBytes = 268,435,457` | check all | blocked／2 | `dimension=inputBytes`、`limit=268435456`、早期停止 |
| `MULTI-021-04` | `statementCount = 100,001` | check all | blocked／2 | `dimension=statementCount`、`limit=100000`、早期停止 |
| `MULTI-021-05` | `relationEdgeCount = 1,000,001` | check all | blocked／2 | `dimension=relationEdgeCount`、`limit=1000000`、早期停止 |
| `MULTI-021-06` | `traceEntryCount = 1,000,001` | check all | blocked／2 | `dimension=traceEntryCount`、`limit=1000000`、早期停止 |
| `MULTI-021-07` | `commandDefinitionCount = 10,001` | check all | blocked／2 | `dimension=commandDefinitionCount`、`limit=10000`、早期停止 |
| `MULTI-021-08` | `verifyBindingCount = 10,001` | verify all | blocked／2 | `dimension=verifyBindingCount`、`limit=10000`、早期停止 |
| `MULTI-022-01` | 既定の複合ワークスペースの`check` | check all | passed／0 | レポートファイル0件 |
| `MULTI-022-02` | 明示`--report`付き複合ワークスペースの`check` | check all | passed／0 | 規定先へレポート1件 |
| `MULTI-022-03` | 既定の複合ワークスペースの`verify` | verify all | passed／0 | レポートファイル0件 |
| `MULTI-022-04` | 明示`--report`付き複合ワークスペースの`verify` | verify all | passed／0 | 規定先へレポート1件 |
| `MULTI-023-01` | 単一ワークスペースのJSON | consumer test | accepted／0 | 単一外形として受理 |
| `MULTI-023-02` | 複合ワークスペースのJSON | consumer test | accepted／0 | 複合ワークスペース外形として受理 |
| `MULTI-023-03` | 単一／複合ワークスペースのフィールドが混在するJSON | consumer test | rejected／1 | 排他的外形として拒否 |
| `MULTI-024-01` | 複合ワークスペース形式への移行 | migration test | passed／0 | 原子的に切り替える |
| `MULTI-024-02` | 完全なロールバック | migration test | passed／0 | 旧形式へ完全に戻る |
| `MULTI-024-03` | 部分的なロールバック | migration test | rejected／1 | 部分的なロールバックを拒否 |
| `MULTI-025-01` | 存在するワークスペースの、不在の修飾起点 | check | failed／1 | `CTX-ROOT-MISSING-001`、未知`--workspace`と区別 |
| `MULTI-025-02` | 存在するワークスペースの、不在の修飾起点 | verify | failed／1 | 検証対象の診断に`CTX-ROOT-MISSING-001` |
| `MULTI-026-01` | カタログの事前検査を通過するルートワークスペースと2つのメンバー | doctor all | passed／0 | ルートワークスペースが先頭・メンバーID順、ワークスペースに依存しない検査項目と各ワークスペースの検査項目を分離 |
| `MULTI-026-02` | 1つのメンバーのコマンドが不在 | doctor all | blocked／2 | 後続のワークスペースを継続、各ワークスペースの診断と全体の状態を集約、テキストの件数 |
| `MULTI-032` | `MULTI-026-01`と同じ入力（`apps/web`で実行）。`doctor --all-workspaces --plugin bitz-sdd --plugin-version 1.2.0 --require-core-api ^2.0 --require-capability context.v1 --require-capability check.v1` | doctor all | blocked／2 | 最上位の`checks[]`は`core`、`plugin`（`blocked`）、`capability`（`passed`）、`git`、`catalog`の順で、`plugin`と`capability`は1回だけ。診断は最上位の`SPEC-DOCTOR-API-001`の1件（メジャーバージョンが異なる範囲。`evidence`は`{"coreApi": "1.0", "required": "^2.0"}`）で、各ワークスペースの`checks[]`と`diagnostics[]`には複製しない。プラグインとCoreの検査はワークスペースの診断を止めないので、3つのワークスペースは`MULTI-026-01`と同じく`passed` |
| `MULTI-033` | ルートの設定の`earsAi`が`2.0`（Coreが対応するメジャーバージョンは1）で、メンバー`web`は正しい。リポジトリのルートで`doctor --all-workspaces` | doctor all | blocked／2 | 全体事前検査が非成功なので、ワークスペースの診断を開始せず`workspaces`は空配列。最上位の`checks[]`は`core`、`git`（ともに`passed`）と、ルートの設定のメジャーバージョンが非対応なので`blocked`の`catalog`（`doctor`仕様 §3）。診断は`doctor`のコード`SPEC-DOCTOR-EARS-001`の1件（`error`、発生元はルートの`.spec/bitz.yaml`のキー`earsAi`、修復手順`suggestedAction`つき）で、`check`などのコード`SPEC-EARS-VERSION-001`を返さない |
| `MULTI-035-01` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。仕様文書とコマンドは置かない（`apps/web`で実行） | doctor --workspace platform | passed／0 | メンバーの中から`--workspace`でルートへ切り替える。`workspace`は`platform`、`path`は`.`（最寄りの設定の`web`ではない）。検査項目は`doctor`仕様 §3の検査順序の順に`core`、`workspace`、`config`、`catalog`（検査6。複合ワークスペースの全体事前検査が成功したので置く）、`schema`、`ears`、`git`、`command`が`passed`、`impact`が`info`の9項目。診断は0件 |
| `MULTI-035-02` | `MULTI-035-01`と同じ入力（リポジトリのルートで実行） | doctor --workspace web | passed／0 | `workspace`は`web`、`path`は`apps/web`（リポジトリのルートからの相対パス。ルートの`.`ではない）。検査項目と診断は`MULTI-035-01`と同じ |
| `MULTI-035-03` | `MULTI-035-01`と同じ入力（`apps/web`で実行） | doctor | passed／0 | `--workspace`なしは最寄りの設定のメンバー。`workspace`は`web`、`path`は`apps/web`（カタログのパスで、`.`ではない）。検査項目と診断は`MULTI-035-01`と同じ |
| `MULTI-036-01` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。メンバーの外にGitで追跡する、カタログ未登録の`tools/x/.spec/bitz.yaml`（それ自体は妥当な単一の設定）を置く（`tools/x`で実行） | check（引数なし） | blocked／2 | 単独の`check`が全体事前検査で停止する（複合ワークスペース仕様 §3の手順4・§7）。`scope: changed`、`selection`の3件は0（処理を始める前の停止）。`workspace`は`{id: null, path: tools/x}`（未登録なので`id`は`null`）、`revision`は`{base, commit, dirty: false}`。診断は`SPEC-MULTI-UNREGISTERED-001`の1件（summary「選択した設定ファイルがカタログに登録されていません」、`source.workspaceId`は`null`、`path`は`tools/x/.spec/bitz.yaml`）。単独の`check`はGitが認識する設定を列挙しないので、「Gitが認識する設定ファイルが…」の診断は出ない（ADR-063） |
| `MULTI-036-02` | `MULTI-036-01`と同じ入力に、`web`のREQ-010を加える（`tools/x`で実行） | context web::REQ-010 --workspace web | blocked／2 | `--workspace`があっても、選択した最も近い設定の照合は行う（複合ワークスペース仕様 §3の手順4の後の段落）。`workspace`は`{id: null, path: tools/x}`、診断は`MULTI-036-01`と同じ1件。`contextDigest: null`、`documents`・制約台帳・カバレッジは空、`resolution`は`{complete: false, documentCount: 0, unresolvedStrongRelations: 0}`で、複合固有の`resolution.workspaces`と`crossWorkspaceEdges`を持たない。`revision`は`{commit, dirty: false}`、`roots`は引数どおりの`web::REQ-010` |
| `MULTI-036-03` | `MULTI-034-01`と同じ入力から、メンバー`api`の`.spec/bitz.yaml`と仕様文書を除く（`services/api`のディレクトリは残す）（`apps/web`で実行） | verify（引数なし） | failed／1 | メンバーの設定の不在は全体事前検査の非成功で、`web`の`verify`の処理を始めない。`scope: all`、`workspace`は`{id: web, path: apps/web}`（選択した設定は登録されていて有効なIDを持つ）、`targetResults`と`commands`は空、`revision`は`{commit, dirty: false}`。診断は`SPEC-MULTI-MEMBER-001`の1件（`failed`、`source`はルートの`.spec/bitz.yaml`の`multiWorkspace.members`）。テストコマンドを実行しない |
| `MULTI-036-04` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。Git不在（`setup.git: false`、`PATH`は空）（リポジトリのルートで実行） | check（引数なし） | blocked／2 | リポジトリのルートを確定できず、最も近い設定が`multiWorkspace`を宣言しているので複合ワークスペースとして`SPEC-MULTI-GIT-001`で停止する（ADR-063の決定5）。Git不在なので`scope: full`、`checkedDocumentCount`と`checkedStatementCount`は0。`workspace`は`{id: platform, path: .}`、`revision`は`null`（Gitを利用できない状態で停止したため。結果・診断・終了コード §2）。診断は`SPEC-MULTI-GIT-001`の1件だけで、`SPEC-GIT-DEGRADED-001`を返さない |
| `MULTI-036-05` | `MULTI-036-04`と同じ入力に、`.spec/`を持たない`docs/notes.md`を加える（`docs`で実行） | check（引数なし） | blocked／2 | `docs`に設定がないので、最も近い設定はリポジトリのルートの設定（`multiWorkspace`を宣言する）。`MULTI-036-04`と同じ結果（`workspace`は`{id: platform, path: .}`、`revision: null`、`SPEC-MULTI-GIT-001`） |
| `MULTI-036-06` | `MULTI-036-04`と同じ入力に、ルートのREQ-001と`web`のREQ-010を加える。Git不在（`apps/web`で実行） | check（引数なし） | passed_with_warnings／0 | 最も近い設定（`apps/web`）が`multiWorkspace`を宣言しないので、ルートで複合を宣言していても単一ワークスペースとして動く（ADR-063の決定5。メンバーの中ではGitなしではルートを発見できない）。止まらない。`scope: full`、`workspace`は`{id: web, path: .}`（単一ワークスペースの`path`）、`revision: null`、`checkedDocumentCount`は1、`checkedStatementCount`は1（`web`のREQ-010だけで、ルートのREQ-001は数えない）。診断は`SPEC-GIT-DEGRADED-001`（`warning`）の1件で、`SINGLE-037`と同じ縮退 |
| `MULTI-036-07` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定の`earsAi`が`2.0`（Coreが対応するメジャーバージョンは1）で、`multiWorkspace`を宣言する。ルートにREQ-001（リポジトリのルートで実行） | context platform::REQ-001 | blocked／2 | ルートの設定のメジャーバージョンが非対応でも、`multiWorkspace`の宣言があれば複合ワークスペースと判定し、全体事前検査で停止する（ADR-063の決定4）。`workspace`は`{id: platform, path: .}`。診断は`SPEC-EARS-VERSION-001`の1件（`blocked`、`source`はルートの`.spec/bitz.yaml`のキー`earsAi`）で、`doctor`のコード`SPEC-DOCTOR-EARS-001`ではない。`contextDigest: null`、複合固有のフィールドなし |
| `MULTI-036-08` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定が禁止されたYAML（`language: &label ja`のアンカー）を含み、読めない（リポジトリのルートで実行） | check --full | error／3 | ルートの設定を読めないときは、`multiWorkspace`の有無を判定せず単一ワークスペースとして扱う（複合ワークスペース仕様 §3、ADR-063の決定4）。`SINGLE-091`と同じ設定の停止: `SPEC-CONFIG-SCHEMA-001`の1件だけ（`source.workspaceId`は`null`、`path`は`.spec/bitz.yaml`、`key`は`language`）。`workspace`は`{id: null, path: .}`。複合の診断（`SPEC-MULTI-*`）を返さない |
| `MULTI-036-09` | `MULTI-036-03`と同じ入力（`apps/web`で実行） | check --full --workspace nope | failed／1 | カタログにない妥当な字句の`--workspace`でも、全体事前検査が非成功なら終了コード4にせず結果を返す（複合ワークスペース仕様 §3の手順5）。`MULTI-036-03`と同じ診断`SPEC-MULTI-MEMBER-001`、`scope: full`、`checkedDocumentCount`と`checkedStatementCount`は0、`workspace`は`{id: web, path: apps/web}` |
| `MULTI-036-10` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。`HEAD`のコミットにだけカタログ未登録の`tools/x/.spec/bitz.yaml`がある（コミット後に作業ツリーから削除する）（リポジトリのルートで実行） | doctor | blocked／2 | 単独の`doctor`は`--all-workspaces`と同じく`HEAD`と現在のスナップショットでGitが認識する設定を比較する（`doctor`仕様 §3）。`workspace`は`{id: platform, path: .}`。`checks`は`core`、`git`（ともに`passed`）、`catalog`（`blocked`）の3件で、ワークスペース固有の検査項目を置かない。診断は`SPEC-MULTI-UNREGISTERED-001`の1件（summary「Gitが認識する設定ファイルがカタログに登録されていません」、`path`は`tools/x/.spec/bitz.yaml`）。`revision`と`workspaces`を持たない |
| `MULTI-036-11` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。Git不在（`PATH`は空）（リポジトリのルートで実行） | doctor | blocked／2 | `MULTI-019`の単独版。`checks`は`core`（`passed`）、`git`（`blocked`）の2件で、`catalog`を置かない。診断は`SPEC-MULTI-GIT-001`の1件。`workspace`は`{id: platform, path: .}`、`multiWorkspace`と`workspaces`と`revision`を持たない |
| `MULTI-036-12` | `MULTI-034-01`と同じ入力に、メンバーの外にGitで追跡するカタログ未登録の`tools/x/.spec/bitz.yaml`を加える（`apps/web`で実行） | verify（引数なし） | passed／0 | 単独の`verify`はGitが認識する設定を列挙せず、選択した最も近い設定（`apps/web`、登録済み）だけを照合するので、無関係な`tools/x`の未登録では止まらない（ADR-063の決定2。リポジトリ全体の完全性は`--all-workspaces`と`doctor`が検査する）。結果は`MULTI-034-05`と同じ |
| `MULTI-036-13` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。メンバーの外の`tools/x/.spec/bitz.yaml`（未登録）を、`.gitignore`（`tools/x/.spec/`）で無視された未追跡のファイルとして置く（`tools/x`で実行） | doctor | blocked／2 | 最も近い設定が未登録なので、選択した設定の照合で停止する。Gitは無視したパスを列挙しないので、Gitが認識する設定の比較には現れず、診断は「選択した設定ファイルがカタログに登録されていません」の1件だけ。`workspace`は`{id: null, path: tools/x}`、`checks`は`core`、`git`（`passed`）、`catalog`（`blocked`）の3件 |
| `MULTI-037-01` | ルート`platform`（`.`、REQ-001を1件）、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定の`multiWorkspace.exclude`が`[cases, apps/web/tests/data]`。Gitで追跡する、カタログ未登録の設定を除外した範囲の中に置く: `cases/single`（単一の設定、`workspace.id`は`single`、REQ-010）、`cases/nested`（`multiWorkspace`を宣言する入れ子のルート、`workspace.id`は`nested`、REQ-020。メンバー`m`は`cases/nested/apps/m`、REQ-030）、`apps/web/tests/data/x`（`SINGLE-055`と同じ単一の設定）（`.`で実行） | check --all-workspaces --base HEAD | passed／0 | 除外した範囲の中の4件の設定は、Gitが認識しても未登録にならない（除外がなければ4件が未登録で`blocked`になる）。`multiWorkspace`は`{platform, .}`。`workspaces`はルートを先頭に`platform`（`.`、文書1・規範文1）、`api`（`services/api`、0・0）、`web`（`apps/web`、0・0）の3件で、除外した範囲の文書を数えない。診断は0件。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-02` | `MULTI-037-01`と同じ入力（`.`で実行） | doctor | passed／0 | 単独の`doctor`も、`HEAD`と現在のスナップショットの比較で除外した範囲の中の設定を数えない。`workspace`は`{platform, .}`、`checks`は`core`、`workspace`、`config`、`catalog`（`passed`）、`schema`、`ears`、`git`、`command`が`passed`、`impact`が`info`の9項目。診断は0件 |
| `MULTI-037-03` | `MULTI-037-01`と同じ入力（`cases/single`で実行） | check --full --base HEAD | passed／0 | 開始位置は除外のディレクトリ`cases`の中で、経路の上に`multiWorkspace`を宣言した設定がなく、`cases/single`の設定があるので、最も近い設定を単一ワークスペースとして使う（複合ワークスペース仕様 §2.1の2.）。外側の全体事前検査を行わない。`scope: full`、`workspace`は`{single, .}`（`cases/single`ではない）、`checkedDocumentCount`は1、`checkedStatementCount`は1（REQ-010）。診断は0件。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-04` | `MULTI-037-01`と同じ入力（`cases/single`で実行） | check --all-workspaces --base HEAD | 結果なし／4 | 単一ワークスペースとして使う場所の`--all-workspaces`は、複合ワークスペースを発見できない引数不正（複合ワークスペース仕様 §2.1の2.、ADR-064 決定4）。標準出力結果なし、レポートなし |
| `MULTI-037-05` | `MULTI-037-01`と同じ入力（`cases/nested`で実行） | check --full --base HEAD | passed／0 | 経路の上で除外のディレクトリ`cases`に最も近い`multiWorkspace`を宣言した設定は`cases/nested`なので、これを入れ子の複合ワークスペースのルートとする。単独の`check`は、そのルートワークスペースを作業ワークスペースにして、入れ子の全体事前検査を通る。`workspace`は`{nested, .}`、`scope: full`、文書1・規範文1（REQ-020だけで、メンバー`m`のREQ-030は数えない）。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-06` | `MULTI-037-01`と同じ入力（`cases/nested/apps/m`で実行） | check --all-workspaces --base HEAD | passed／0 | 最も近い設定はメンバー`m`だが、`m`は`multiWorkspace`を宣言しない。経路の上で除外のディレクトリに最も近い宣言は`cases/nested`なので、入れ子の複合ワークスペース全体を対象にする。`multiWorkspace`は`{nested, .}`、`workspaces`は`nested`（`.`、1・1）、`m`（`apps/m`、1・1）の2件で、パスは入れ子のルートからの相対。外側の`platform`、`web`、`api`を含まない。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-07` | `MULTI-037-01`と同じ入力（`cases/nested`で実行） | doctor --all-workspaces | passed／0 | 入れ子の複合ワークスペースの`doctor`の全体。`multiWorkspace`は`{nested, .}`、最上位の`checks`は`core`、`git`、`catalog`（すべて`passed`）、`workspaces`は`nested`（`.`）、`m`（`apps/m`）で、それぞれ`workspace`、`config`、`schema`、`ears`、`command`が`passed`、`impact`が`info`。診断は0件 |
| `MULTI-037-08` | `MULTI-037-01`と同じ入力（`apps/web/tests/data/x`で実行） | verify REQ-001 | passed／0 | 開始位置は除外のディレクトリ`apps/web/tests/data`の中で、経路の上に宣言した設定がなく、`x`の設定があるので、`x`を単一ワークスペースとして使う（メンバー`web`の設定ではない）。結果は`SINGLE-055`と同じ（`workspace`は`{root, .}`、`scope: selected`、`contextDigest`は`SINGLE-055`のgolden値）。コミットがあるので`revision`は`{commit, dirty: false}` |
| `MULTI-037-09` | ルート`platform`（`.`、REQ-001を1件）、メンバー`web`（`apps/web`）、`api`（`services/api`）。除外した範囲の中の設定は置かない。ルートの設定の`multiWorkspace.exclude`が`[../x]`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 字句の不正（`..`）。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「除外のパスの形式が不正です」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.exclude}`）。`multiWorkspace`は`{platform, .}`、`workspaces`は空。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-10` | `MULTI-037-09`と同じ入力。`exclude: [cases/]`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 末尾の`/`は空のパスの区切りとして不正。診断は`MULTI-037-09`と同じ（summary「除外のパスの形式が不正です」） |
| `MULTI-037-11` | `MULTI-037-09`と同じ入力。`exclude: [cases, cases]`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 除外のパスの重複。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「除外のパスが重複しています」）。ほかは`MULTI-037-09`と同じ |
| `MULTI-037-12` | `MULTI-037-09`と同じ入力。`exclude: [cases, cases/a]`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 除外どうしの入れ子。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「除外のパスが別の除外のパスの配下にあります」）。ほかは`MULTI-037-09`と同じ |
| `MULTI-037-13` | `MULTI-037-09`と同じ入力。`exclude: [cases/x/.spec]`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 名前が`.spec`のセグメントを含む除外。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「除外のパスに.specが含まれています」）。ほかは`MULTI-037-09`と同じ |
| `MULTI-037-14` | `MULTI-037-09`と同じ入力。`exclude: cases`（文字列）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 文字列の配列でない。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.excludeは文字列の配列で指定してください」）。ほかは`MULTI-037-09`と同じ |
| `MULTI-037-15` | `MULTI-037-09`と同じ入力。`exclude`が101件（`ex001`〜`ex101`。字句は妥当で重ならない）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 100件を超える。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.excludeは100件以下で指定してください」）。ほかは`MULTI-037-09`と同じ |
| `MULTI-037-16` | `MULTI-037-09`と同じ入力。`exclude: [apps]`（メンバー`web`〈`apps/web`〉が配下）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーのパスが除外のパスの配下にある。診断は`SPEC-MULTI-PATH-001`の1件（summary「メンバーのパスが除外した範囲にあります」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）。`workspaces`は空。ほかは`MULTI-037-09`と同じ |
| `MULTI-037-17` | `MULTI-037-09`と同じ入力。`exclude: [apps/web]`（メンバー`web`のパスと同じ）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーのパスが除外のパスと同じ。診断は`MULTI-037-16`と同じ。メンバーの配下のディレクトリを除外に書ける（`apps/web/tests/data`）ことは`MULTI-037-01`が固定する |
| `MULTI-037-18` | `MULTI-037-01`と同じ入力で、`exclude: [cases, cases]`（重複）（`cases/single`で実行） | check --base HEAD | failed／1 | `exclude`が妥当でないので、除外した範囲を決めず、外側の規則（§3）で決める。最も近い`cases/single`の設定はカタログにないが、外側の全体事前検査の主診断は`SPEC-MULTI-CONFIG-001`（summary「除外のパスが重複しています」）の1件だけ。単独の`check`は、作業ワークスペースの処理を始めない（`scope: changed`、`selection`の3件は0）。`workspace`は`{id: null, path: cases/single}`（登録されていない）。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-19` | `MULTI-037-01`と同じ入力から、メンバー`api`の設定を除く（`services/api`のディレクトリは残す）（`cases/single`で実行） | check --full --base HEAD | passed／0 | `exclude`が妥当なので、外側の全体事前検査のほかの非成功（メンバー`api`の設定の不在）は、除外した範囲の中の操作を止めない。結果は`MULTI-037-03`と同じ。同じ入力でルートから実行すると`SPEC-MULTI-MEMBER-001`で止まる（陰性対照） |
| `MULTI-037-20` | `MULTI-037-09`と同じ入力。`exclude: [generated]`（存在しないディレクトリ）（`.`で実行） | check --all-workspaces --base HEAD | passed／0 | 存在しない除外は診断にしない（ADR-064 決定1）。`workspaces`は`platform`（`.`、1・1）、`api`（`services/api`、0・0）、`web`（`apps/web`、0・0）。診断は0件。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-21` | `MULTI-037-01`と同じ入力で、ルートの設定が禁止されたYAML（`language: &label ja`のアンカー）を含み、読めない（`cases/nested`で実行） | check --full --base HEAD | passed／0 | 外側のルートの設定を読めないので、複合ワークスペースと判定せず、除外も入れ子も決めない（複合ワークスペース仕様 §2.1、ADR-064 決定3、ADR-063 決定4）。通常の単一ワークスペースの探索で最も近い`cases/nested`の設定を単一ワークスペースとして使う（`multiWorkspace`を宣言していても入れ子のルートにしない）。ルートの設定の診断`SPEC-CONFIG-SCHEMA-001`は返さない（選択した設定ではない）。`workspace`は`{nested, .}`、文書1・規範文1。診断は0件。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-22` | `MULTI-037-01`と同じ入力に、入れ子の中のカタログ未登録の設定`cases/nested/tools/z/.spec/bitz.yaml`をGitで追跡して加える（`cases/nested`で実行） | doctor --all-workspaces | blocked／2 | Gitが認識する設定の列挙は、入れ子のルートの配下だけを対象にする（ADR-064 決定6）。診断は`SPEC-MULTI-UNREGISTERED-001`の1件（summary「Gitが認識する設定ファイルがカタログに登録されていません」、`source.workspaceId`は`null`、`path`は入れ子のルート相対の`tools/z/.spec/bitz.yaml`）。入れ子の外の設定（`cases/single`、`web`など）は数えない。`multiWorkspace`は`{nested, .}`、`checks`は`core`、`git`（`passed`）、`catalog`（`blocked`）、`workspaces`は空 |
| `MULTI-037-23` | `MULTI-037-01`と同じ入力に、入れ子の`cases/nested/.spec/technical/TECH-021.md`（`approved`のTECH）を加える。基準のコミットの後に、入れ子の中でTECH-021の更新と`cases/nested/src/extra.py`の追加（未追跡）、入れ子の外でルートのREQ-001の更新、`services/api/src/session.py`の更新、`tools/outside.py`の追加（未追跡）（`cases/nested`で実行） | check --base HEAD | passed／0 | Gitが返すパスを入れ子のルートからの相対へ写し、入れ子のルートの外の3件はどのワークスペースにも属さないので変更集合に入れない（ADR-064 決定6、複合ワークスペース仕様 §2.1）。`scope: changed`、`workspace`は`{nested, .}`、`selection`は`changedPathCount: 2`（TECH-021と`extra.py`）、`targetDocumentCount: 1`、`excludedCodeTestPathCount: 1`（`extra.py`）。`revision`は`{base, commit, dirty: true}`。診断は0件 |
| `MULTI-037-24` | `MULTI-037-01`と同じ入力（除外した範囲の中の`cases/single`などを含む）で、ルートの設定の`multiWorkspace`だけを入れ替える。`exclude: [cases]`は妥当。`members`を書かない（`cases/single`で実行） | check --base HEAD | failed／1 | `multiWorkspace`が設定不適合なので、妥当な`exclude`も信用せず除外を決めない（複合ワークスペース仕様 §2.1、ADR-064 決定3）。外側の規則で決めて外側の全体事前検査で停止し、`cases/single`は除外の中の単一ワークスペースにならない。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.membersは1件以上指定してください」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）。`members`の不在は重なりを判定できない。`scope: changed`、`selection`の3件は0、`workspace`は`{id: null, path: cases/single}`（登録されていない）。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-25` | `MULTI-037-01`と同じ入力（除外した範囲の中の`cases/single`などを含む）で、ルートの設定の`multiWorkspace`だけを入れ替える。`exclude: [cases]`は妥当。`members: web`（配列でない）（`cases/single`で実行） | check --base HEAD | failed／1 | `multiWorkspace`が設定不適合なので、妥当な`exclude`も信用せず除外を決めない（複合ワークスペース仕様 §2.1、ADR-064 決定3）。外側の規則で決めて外側の全体事前検査で停止し、`cases/single`は除外の中の単一ワークスペースにならない。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.membersは配列で指定してください」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）。配列でない`members`は重なりを判定できない。`scope: changed`、`selection`の3件は0、`workspace`は`{id: null, path: cases/single}`（登録されていない）。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-26` | `MULTI-037-01`と同じ入力（除外した範囲の中の`cases/single`などを含む）で、ルートの設定の`multiWorkspace`だけを入れ替える。`exclude: [cases]`は妥当。`members: []`（0件）（`cases/single`で実行） | check --base HEAD | failed／1 | `multiWorkspace`が設定不適合なので、妥当な`exclude`も信用せず除外を決めない（複合ワークスペース仕様 §2.1、ADR-064 決定3）。外側の規則で決めて外側の全体事前検査で停止し、`cases/single`は除外の中の単一ワークスペースにならない。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.membersは1件以上指定してください」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）。メンバーが0件の`multiWorkspace`は設定不適合。`scope: changed`、`selection`の3件は0、`workspace`は`{id: null, path: cases/single}`（登録されていない）。`revision`は`{base, commit, dirty: false}` |
| `MULTI-037-27` | `MULTI-037-01`と同じ入力（除外した範囲の中の`cases/single`などを含む）で、ルートの設定の`multiWorkspace`だけを入れ替える。`exclude: [cases]`は妥当。`members`は`web`と`api`で妥当、`maxMembers: 0`（範囲は1〜100）（`cases/single`で実行） | check --base HEAD | failed／1 | `multiWorkspace`が設定不適合なので、妥当な`exclude`も信用せず除外を決めない（複合ワークスペース仕様 §2.1、ADR-064 決定3）。外側の規則で決めて外側の全体事前検査で停止し、`cases/single`は除外の中の単一ワークスペースにならない。診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.maxMembersは1〜100の整数で指定してください」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.maxMembers}`）。`scope: changed`、`selection`の3件は0、`workspace`は`{id: null, path: cases/single}`（登録されていない）。`revision`は`{base, commit, dirty: false}` |
| `MULTI-038-01` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`にREQ-001（`approved`、`MUST`1件、関係なし）と、互いを`requires`する`TECH-020`、`TECH-021`（どこからも到達できない）（`.`で実行） | context web::REQ-001 --purpose interpret | passed／0 | 禁止された循環は閉包の外（`TECH-020`⇄`TECH-021`）にだけある。`context`は閉包の文書の強い関係と循環だけを検査するので失敗しない（関係・トレースモデル §6、`context` §3、複合ワークスペース仕様 §6・§7）。文書はREQ-001の1件、診断は0件。`contextDigest`は参照計算（到達ワークスペースは`web`だけ）の値。単一ワークスペースの対照は`MULTI-038-05` |
| `MULTI-038-02` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`にREQ-001（`approved`、`MUST`1件、テスト対応を持つ）が`TECH-010`を`requires`し、`TECH-010`と`TECH-011`が互いを`requires`する（`.`で実行） | context web::REQ-001 --purpose interpret | failed／1 | 禁止された循環が閉包の中にある。`CTX-CYCLE-001`を循環に参加するエッジの宣言元ごとに2件（`web`の`.spec/technical/TECH-010.md`、`TECH-011.md`、`key`は`relations.requires`、summary「関係型requiresに禁止された循環があります」）。REQ-001の`requires`は循環に参加しない。`contextDigest: null`、`documents`は空、`resolution.complete: false`。`unresolvedStrongRelations`は0（禁止された循環を参照切れ・型違反の件数に数えない。規範が定めていない点）。修正前のCoreでも通る対照 |
| `MULTI-038-03` | `MULTI-038-02`と同じ入力（`.`で実行） | verify web::REQ-001 | failed／1 | `verify`は検証対象ごとに目的`verify`のコンテキストを完全解決するので、閉包の中の循環の`CTX-CYCLE-001`を検証対象の`diagnostics`に2件返す（`verify` §9）。`contextDigest: null`、`statements`と`bindingRefs`は空、`commands`は空でテストを開始しない。`workspace`は`{web, apps/web}`、`scope: selected` |
| `MULTI-038-04` | `MULTI-038-02`と同じ入力（`.`で実行） | verify --all-workspaces | failed／1 | 全体の`verify`も同じ診断を返す。`workspaces`は`platform`、`api`、`web`の順で、`platform`と`api`は検証対象がなく警告`SPEC-VERIFY-BLOCKED-002`（`passed_with_warnings`）、`web`は`failed`で検証対象`web::REQ-001`が`CTX-CYCLE-001`を2件持つ（`web`の`TECH-010`、`TECH-011`は規範文もテスト対応も持たず検証対象にならない）。最上位の`status`は`failed`、`commands`はどのワークスペースも空 |
| `MULTI-038-05` | ルート`.spec/bitz.yaml`が`multiWorkspace`を宣言しない単一ワークスペース（`workspace.id`は`root`）。`MULTI-038-01`と同じ文書をワークスペースのルートに置く（`.`で実行） | context REQ-001 --purpose interpret | passed／0 | 対照: 単一ワークスペースも閉包の外の循環で失敗しない。単一ワークスペースの形（複合ワークスペース固有のフィールドと`documents[].workspaceId`を持たず、IDは非修飾）。`contextDigest`は単一ワークスペースの参照計算の値。修正前のCoreでも通る |
| `MULTI-038-06` | `MULTI-038-05`と同じ単一ワークスペースに、`MULTI-038-02`と同じ文書とテスト対応を置く（`.`で実行） | verify REQ-001 | failed／1 | 対照: 単一ワークスペースの`verify`は閉包の中の循環を検証対象の`diagnostics`に`CTX-CYCLE-001`で2件返す（`workspaceId`は`root`）。`contextDigest: null`、テストを開始しない。修正前のCoreでも通る |
| `MULTI-038-07` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`approved`）が`web`の`TECH-010`と`TECH-011`を非修飾で`requires`し、`TECH-011`が自ワークスペースを修飾した`web::TECH-010`を`requires`する（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、別のメンバー`api`を経由する修飾を自ワークスペースの修飾に改めた） | context web::REQ-001 --purpose interpret --detail compact | passed／0 | `web`の`TECH-010`は、非修飾の宣言と、修飾した宣言（`web::TECH-010`）の2つの表記で到達されるが、同じ文書なので1件だけ収録する（関係・トレースモデル §5・§7）。`documents`は距離と種別とIDの順に`web::REQ-001`（`root`）、`web::TECH-010`（`constraint`、`reachedBy`は`requires:web::REQ-001`、`requires:web::TECH-011`）、`web::TECH-011`（`constraint`、`reachedBy`は`requires:web::REQ-001`）の3件、`documentCount`は3。`resolution.workspaces`は`web`、`crossWorkspaceEdges`は空。`contextDigest`は参照計算の値（文書3件の材料） |
| `MULTI-038-08` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（テスト対応を持つ）が自ワークスペースを修飾した`web::TECH-010`を`requires`し、`web`の`TECH-010`が存在しない`TECH-999`を`requires`する（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、別のメンバー`api`を経由する修飾を自ワークスペースの修飾に改めた） | context web::REQ-001 --purpose interpret | failed／1 | `web::TECH-010`には修飾した宣言（別名）だけで到達する。それでも閉包の文書なので、`TECH-010`の強い関係の参照切れを検出する。`SPEC-RELATION-MISSING-001`の1件（`source`は`{file, web, .spec/technical/TECH-010.md, relations.requires}`、`evidence`は`TECH-999`）、`unresolvedStrongRelations`は1、`contextDigest: null`。他の診断は返さない |
| `MULTI-038-09` | `MULTI-038-08`と同じ入力（`.`で実行） | verify web::REQ-001 | failed／1 | 同じ`SPEC-RELATION-MISSING-001`を検証対象の`diagnostics`に1件、`contextDigest: null`、`bindingRefs: []`、テストを開始しない |
| `MULTI-038-10` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001が`TECH-010`（非修飾）を`requires`し、`TECH-010`が存在しない`TECH-999`を`requires`する（`.`で実行） | context web::REQ-001 --purpose interpret | failed／1 | 対照: 非修飾の宣言で到達する同じ参照切れ。`MULTI-038-08`と同じ診断を返す。修正前のCoreでも通る |
| `MULTI-038-11` | `MULTI-027-01`と同じ入力（`web`のREQ-001がルート`platform`のTECH-020を`requires`し、TECH-020が状態`proposed`のADR-001を`requires`する）（`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | 目的`interpret`でも、他のワークスペースの文書の`requires`が承認されていないADRを指せば、型制約の`CTX-RELATION-TYPE-001`を1件返す（発生元は`platform`の`.spec/technical/TECH-020.md`の`relations.requires`、`evidence`は`ADR-001`）。`MULTI-027-01`の目的`implement`と同じ診断。`unresolvedStrongRelations`は1、`contextDigest: null`、`purpose`は`interpret` |
| `MULTI-038-12` | `MULTI-027-01`と同じ入力で、TECH-020が自ワークスペースを修飾した`platform::ADR-001`で`requires`する（`apps/web`で実行） | context REQ-001 --purpose implement | failed／1 | `MULTI-027-01`と同じ`CTX-RELATION-TYPE-001`の1件。`evidence`は参照先を宣言どおりの文字列で持つ（結果・診断・終了コード §4）ので、`platform::ADR-001`（修飾を保つ） |
| `MULTI-038-13` | `MULTI-038-12`と同じ入力（`.`で実行） | verify web::REQ-001 | failed／1 | 同じ`CTX-RELATION-TYPE-001`を検証対象の`diagnostics`に1件。`evidence`は`platform::ADR-001`、`contextDigest: null`、`bindingRefs: []`、テストを開始しない。`MULTI-027-02`の宣言が修飾された版 |
| `MULTI-038-14` | 単一ワークスペース（`workspace.id`は`root`）。REQ-001が`TECH-020`を`requires`し、TECH-020が状態`proposed`のADR-001を`requires`する。コミットなし、ステージのみ（`.`で実行） | context REQ-001 --purpose interpret | failed／1 | 対照: 単一ワークスペースの`interpret`は、承認されていないADRへの`requires`を型制約の`CTX-RELATION-TYPE-001`で1件返す（`workspaceId`は`root`、`path`は`.spec/technical/TECH-020.md`、`evidence`は`ADR-001`）。`unresolvedStrongRelations`は1、`revision`は`null`。修正前のCoreでも通る |
| `MULTI-038-15` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`にREQ-001（`approved`、`MUST`1件、関係なし）、`api`にTECH-030（`approved`、`refines: [platform::REQ-001]`）（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて起点を`web`から`platform`へ移した） | context platform::REQ-001 --purpose interpret | passed／0 | 起点の`platform::REQ-001`を修飾した宣言（別名）で`refines`する適用可能な文書も、起点を具体化する文書として閉包に含める（関係・トレースモデル §6.1の2.）。`documents`は`platform::REQ-001`（`root`）と`api::TECH-030`（`refinement`、`reachedBy`は`refines:api::TECH-030`）の2件、`documentCount`は2、`resolution.workspaces`は`platform`、`api`、`crossWorkspaceEdges`は`api::TECH-030`→`platform::REQ-001`の1件。`contextDigest`は文書2件の参照計算の値（含めない実装とはハッシュ値が異なる） |
| `MULTI-038-16` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`にREQ-001（`approved`、`MUST`1件、関係なし）と、REQ-001を非修飾で`refines`するTECH-001（`approved`）（`.`で実行） | context web::REQ-001 --purpose interpret --detail compact | passed／0 | 起点を具体化する適用可能な文書を下方向で含める（関係・トレースモデル §6.1の2.）。統合索引は起点ワークスペースの文書を非修飾と修飾の別名で持つが、同じ文書は1回だけ収録する（同 §7）。`documents`は`web::REQ-001`（`root`）と`web::TECH-001`（`refinement`、`reachedBy`は`refines:web::TECH-001`）の2件、`documentCount`は2。`contextDigest`は文書2件の参照計算の値（修正前から変わらない） |
| `MULTI-038-17` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`にREQ-001（`approved`、`MUST`1件）と、REQ-001を非修飾で`supersedes`するREQ-002（`approved`、`MUST`1件）。有効な後継はREQ-002の1つ（`.`で実行） | context web::REQ-001 --purpose interpret --detail compact | passed／0 | 置換済みの起点は役割`advisory`、後継は役割`replacement`として示し、後継へ暗黙に起点を差し替えない（関係・トレースモデル §6.1の5.・§10）。有効な後継を別名で二重に数えて`CTX-STATE-SUPERSEDED-002`にしない。`documents`は`web::REQ-001`（`advisory`、`reachedBy`は`root`）と`web::REQ-002`（`replacement`、`reachedBy`は`supersedes:web::REQ-002`）の2件。ハッシュ値の材料の適用可能性はREQ-001が`advisory`、REQ-002が`replacement`（`SINGLE-141`と同じ） |
| `MULTI-038-18` | ルート`platform`（`.`、文書なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`にREQ-001（`approved`、`MUST`1件、`covers: [web::REQ-001:AC-01]`のテスト対応を持つ）と、`web::REQ-001:AC-01`を`addresses`する状態`open`のTASK-001（`changes: [src/login.py]`）（`.`で実行） | context web::REQ-001 --purpose implement | passed／0 | 起点の規範文を`addresses`する状態`open`のTASKを閉包へ含める（関係・トレースモデル §6.2）。自ワークスペースを修飾した規範文IDでも同じで、対応済みになるので`CTX-COVERAGE-TASK-001`を返さない。テスト対応も宣言済みで診断は0件。`documents`は`web::REQ-001`（`root`）と`web::TASK-001`（`work`、`reachedBy`は`addresses:web::TASK-001`）の2件、制約台帳は`web::REQ-001:AC-01`の1件、`coverage.must`の`total`・`addressed`・`tested`は同じ1件。`contextDigest`は目的`implement`の参照計算の値（TASKを含めない実装とはハッシュ値が異なる） |
| `MULTI-038-19` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`にREQ-001（`approved`、`MUST`1件、テスト対応を持つ）、`api`にREQ-009（`approved`、`MUST`1件）。REQ-009が`supersedes: [platform::REQ-001]`（有効な後継は他のワークスペースの文書1つ）（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて起点を`web`から`platform`へ移した） | context platform::REQ-001 --purpose interpret --detail compact | passed／0 | 他のワークスペースの文書が起点を置換するとき、置換済みの起点は役割`advisory`、後継は役割`replacement`として示し、後継へ暗黙に起点を差し替えない（関係・トレースモデル §6.1の5.・§10）。`documents`は`platform::REQ-001`（`advisory`、`reachedBy`は`root`）と`api::REQ-009`（`replacement`、`reachedBy`は`supersedes:api::REQ-009`）の2件、`resolution.workspaces`は`platform`、`api`、`crossWorkspaceEdges`は`api::REQ-009`→`platform::REQ-001`（`supersedes`）の1件。`contextDigest`は文書2件の参照計算の値（起点が`advisory`、後継が`replacement`の材料。後継を含めない実装とはハッシュ値が異なる） |
| `MULTI-038-20` | `MULTI-038-19`と同じ入力（`.`で実行） | verify platform::REQ-001 | blocked／2 | 置換済みの起点の`verify`は、起点が目的に適用できないので`CTX-STATE-SUPERSEDED-001`（`blocked`）の1件（`source`は`{file, platform, .spec/requirements/REQ-001.md}`、`key`なし、summary「起点platform::REQ-001はapi::REQ-009に置換されています」。複合ワークスペースの文書IDは修飾IDで書く）を検証対象の`diagnostics`に返す（関係・トレースモデル §10、`verify` §4・§9、`SINGLE-052-01`と同じ形）。`contextDigest: null`、`bindingRefs: []`、テストを開始しない。後継へ暗黙に差し替えない |
| `MULTI-038-21` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`にREQ-001（`approved`、`MUST`1件、関係なし）、`api`にTECH-040（状態`draft`、`refines: [platform::REQ-001]`）（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて起点を`web`から`platform`へ移した） | context platform::REQ-001 --purpose interpret | passed／0 | 下方向の文書（ここでは起点）を`refines`する状態`draft`の文書は、役割`advisory`として含め、規範として適用しない（関係・トレースモデル §6.1の6.）。`documents`は`platform::REQ-001`（`root`、`full`）と`api::TECH-040`（`advisory`、`reference`、`status`は`draft`、`reachedBy`は`refines:api::TECH-040`）の2件、`crossWorkspaceEdges`は`api::TECH-040`→`platform::REQ-001`（`refines`）の1件。ハッシュ値の材料の適用可能性はTECH-040が`advisory`。制約台帳とカバレッジは空 |
| `MULTI-038-22` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`にREQ-001（`approved`、`MUST`1件、`covers: [platform::REQ-001:AC-01]`のテスト対応を持つ）、`api`に状態`open`のTASK-009（`addresses: [platform::REQ-001:AC-01]`、`changes: [src/login.py]`）（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて起点を`web`から`platform`へ移した） | context platform::REQ-001 --purpose implement | passed／0 | 他のワークスペースの状態`open`のTASKも、起点の規範文を`addresses`するので閉包に含める（関係・トレースモデル §6.2）。対応済みになり警告はない。`documents`は`platform::REQ-001`（`root`）と`api::TASK-009`（`work`、`reachedBy`は`addresses:api::TASK-009`）の2件、制約台帳は`platform::REQ-001:AC-01`の1件、`coverage.must`の`total`・`addressed`・`tested`は同じ1件、`crossWorkspaceEdges`は`api::TASK-009`→`platform::REQ-001:AC-01`（`addresses`）の1件。`contextDigest`は目的`implement`の参照計算の値（TASKを含めない実装とはハッシュ値が異なる） |
| `MULTI-039-01` | ルート`platform`（`.`）にREQ-001（`approved`、`MUST`1件、関係なし）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`にREQ-001の規範文を`refines`するTECH-001（`approved`、規範文なし、`platform::REQ-001:AC-01`を`refines`し、`tests[0]`が`platform::REQ-001:AC-01`を`covers`し、コマンド名は`missing`）。`api`にも同じ相対パス`.spec/technical/TECH-001.md`のTECH-001（同じ`refines`と`covers`、コマンド名は`absent`）。設定が定義するコマンド名は`web`が`frontend`、`api`が`backend`だけで、`missing`と`absent`はどちらの設定にも定義がない（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて起点のREQ-001を`web`から`platform`へ移した） | verify platform::REQ-001 | blocked／2 | 検証対象の閉包に、別のワークスペースの同じ相対パスの文書がある。どちらのテスト対応もコマンド名が設定に定義されていないので、テスト割当てを構成できない（`verify` §6の`skip-target`）。独立した元の原因（テスト対応のエントリ単位）はそれぞれ主診断を持ち（診断レジストリ §2）、診断の`source`は`workspaceId`と`path`の組で一意なので（結果・診断・終了コード §4・§5）、所有ワークスペースが異なる2つの欠落は別の原因である。検証対象`platform::REQ-001`の`diagnostics`は`SPEC-VERIFY-BLOCKED-001`（`blocked`）の2件。1件目は`source`が`{file, api, .spec/technical/TECH-001.md, tests[0].command}`でsummary「コマンド名absentが設定に定義されていません」、2件目は`source`が`{file, web, .spec/technical/TECH-001.md, tests[0].command}`でsummary「コマンド名missingが設定に定義されていません」（診断の並びは発生元のワークスペースIDの辞書順）。`contextDigest`は目的`verify`の文書3件（`platform::REQ-001`、`api::TECH-001`、`web::TECH-001`）の参照計算の値（収録できたテスト割当てがないのでコマンドとタイムアウトは材料に含めない）、`statements`は`platform::REQ-001:AC-01`の1件、`bindingRefs: []`、`commands: []`でテストを開始しない。`workspace`は`{platform, .}`。片方の診断を落とさない |
| `MULTI-039-02` | `MULTI-039-01`と同じ入力（`.`で実行） | verify --all-workspaces | blocked／2 | 検証対象は`approved`のREQと、規範文を持たず`tests`を宣言する`approved`のTECH（`verify` §7）。`workspaces`は`platform`、`api`、`web`の順で、どれも`blocked`。`platform`の検証対象`platform::REQ-001`の診断は`MULTI-039-01`と同じ2件。`api`の検証対象は`api::TECH-001`で、診断は`api`が所有する`tests[0].command`の欠落（summary「コマンド名absentが設定に定義されていません」）の1件。`web`の検証対象は`web::TECH-001`で、診断は`web`が所有する欠落（summary「コマンド名missingが設定に定義されていません」）の1件（規範文のないTECHが起点なので、起点自身の文書単位のテスト対応だけを使う。関係・トレースモデル §6.4の規則5）。各検証対象は`contextDigest`を持ち、`bindingRefs: []`。TECHが起点の閉包は、起点とその`refines`の参照先（`platform::REQ-001`）の2文書（上方向で着いた参照先からは下方向へ辿らないので、参照先を`refines`する別の文書は含めない。同 §6.1の2.・3.）。`commands: []`、最上位の`diagnostics`は0件 |
| `MULTI-039-03` | `MULTI-039-01`と同じ入力から、REQ-001の`MUST`を2件（`AC-01`・`AC-02`）にし、各TECH-001の`tests[0]`が2件とも`covers`する（`covers: [platform::REQ-001:AC-01, platform::REQ-001:AC-02]`）。TECH-001の`refines`は、規範文2件を`covers`できるよう、文書`platform::REQ-001`にする（`covers`の規則。2026-11-08の入力の訂正）（`.`で実行） | verify platform::REQ-001 | blocked／2 | 同じエントリを2件の規範文が指しても、同じ元の原因（同じ所有ワークスペースの`path`と`key`）は1件に畳む（診断レジストリ §2）。所有ワークスペースが異なるエントリは別の原因なので、診断は`api`と`web`の各1件、計2件（`MULTI-039-01`と同じ診断）。規範文ごとに複製した4件にしない。`statements`は`platform::REQ-001:AC-01`と`platform::REQ-001:AC-02`の2件、`bindingRefs: []`、`contextDigest`は文書3件の参照計算の値 |
| `MULTI-039-04` | 単一ワークスペース（`workspace.id`は`root`、`multiWorkspace`なし）。REQ-001（`approved`、`MUST`2件）と、文書`REQ-001`を`refines`するTECH-001（`approved`、規範文なし、`tests[0]`が2件とも`covers`し、コマンド名`missing`は設定に定義がない）（`.`で実行） | verify REQ-001 | blocked／2 | 対照: 単一ワークスペースで、同じエントリを2件の規範文が指しても、診断は`SPEC-VERIFY-BLOCKED-001`の1件（`source`は`{file, root, .spec/technical/TECH-001.md, tests[0].command}`、summary「コマンド名missingが設定に定義されていません」）。`statements`は`REQ-001:AC-01`と`REQ-001:AC-02`の2件、`bindingRefs: []`、`contextDigest`は文書2件の参照計算の値。修正前から同じ結果を返す |
| `MULTI-040-01` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定の`earsAi`が`2.0`（Coreが対応するメジャーバージョンは1）、ほかは正しい。Git不在（`PATH`は空）（リポジトリのルートで実行） | doctor all | blocked／2 | `doctor`は設定の不適合とGitの不在を独立した2つの原因とし（`doctor`仕様 §3、ADR-065）、ルートの設定で全体事前検査が止まってもGitの境界を確定できなければ`SPEC-MULTI-GIT-001`（`blocked`）を加える。診断は`SPEC-MULTI-GIT-001`（発生元は環境`git`）と`SPEC-DOCTOR-EARS-001`（`error`／`blocked`、発生元はルートの`.spec/bitz.yaml`のキー`earsAi`、修復手順つき）の2件。診断の並びは発生元のワークスペースIDの辞書順で、IDを持たない環境の発生元が、ID`platform`のファイルの発生元より先（結果・診断・終了コード §7）。`checks[]`は`core`（`passed`）、`git`（`blocked`）、`catalog`（`blocked`、版の非対応）。`multiWorkspace`は`{platform, .}`、`workspaces`は空配列 |
| `MULTI-040-02` | `MULTI-040-01`と同じ入力から、`earsAi`は`1.0`に戻し、ルートの設定の`schemaVersion`を`2.0`にする（リポジトリのルートで実行） | doctor all | blocked／2 | 診断は`SPEC-MULTI-GIT-001`と`SPEC-CONFIG-SCHEMA-001`（`blocked`、summary「未対応のスキーマのメジャーバージョンです」、キー`schemaVersion`）の2件。`checks[]`と`multiWorkspace`は`MULTI-040-01`と同じ |
| `MULTI-040-03` | `MULTI-040-01`と同じ入力から、`earsAi`は`1.0`に戻し、ルートの設定の`language`の値にYAMLのアンカー（`&label`）を置く（構文の不正。リポジトリのルートで実行） | doctor all | error／3 | 構文などの不正も設定の停止であり（`doctor`仕様 §3）、`SPEC-MULTI-GIT-001`を加える。診断は`SPEC-CONFIG-SCHEMA-001`（`error`／`error`、summary「設定YAMLのアンカーは禁止です」、`workspaceId`は`null`、キー`language`）と`SPEC-MULTI-GIT-001`の2件。有効なルートのIDを構成できないので`multiWorkspace`は`{null, .}`、版の非対応ではないので`catalog`を置かず、`checks[]`は`core`（`passed`）、`git`（`blocked`）の2件。状態は最悪値の`error`。`workspaceId: null`のファイルの発生元の後に環境の発生元を置く（結果・診断・終了コード §7） |
| `MULTI-040-04` | `MULTI-040-01`と同じ入力（リポジトリのルートで実行） | doctor | blocked／2 | 単独の`doctor`の全体事前検査も同じ（`doctor`仕様 §3）。診断と`checks[]`は`MULTI-040-01`と同じ。単独結果なので`workspace`は`{platform, .}`で、`multiWorkspace`と`workspaces`を持たない |
| `MULTI-040-05` | `MULTI-040-02`と同じ入力に、設定を持たないサブディレクトリ`docs`を加える（`docs`で実行） | doctor | blocked／2 | 最も近い設定はルートの設定で、`multiWorkspace`を宣言し、スキーマのメジャーバージョンの非対応で止まる（ADR-063の決定4・5）。診断と`checks[]`は`MULTI-040-02`と同じ。`workspace`は`{platform, .}` |
| `MULTI-040-06` | `MULTI-040-01`と同じ入力（リポジトリのルートで実行） | check | blocked／2 | 対照: `doctor`以外の操作は設定の停止の診断だけを返す（ADR-063の決定5、ADR-065の決定3）。診断は`SPEC-EARS-VERSION-001`（`blocked`、キー`earsAi`）の1件で、`SPEC-MULTI-GIT-001`を返さない。Git不在なので`scope`は`full`、`revision`は`null`、`checkedDocumentCount`と`checkedStatementCount`は0 |
| `MULTI-040-07` | `MULTI-040-02`と同じ入力（リポジトリのルートで実行） | verify | blocked／2 | 対照: 診断は`SPEC-CONFIG-SCHEMA-001`（`blocked`、キー`schemaVersion`）の1件で、`SPEC-MULTI-GIT-001`を返さない。`revision`は`null`、`targetResults`と`commands`は空 |
| `MULTI-040-08` | `MULTI-040-01`と同じ入力に、ルートワークスペースのREQ-001を加える（リポジトリのルートで実行） | context REQ-001 | blocked／2 | 対照: 診断は`SPEC-EARS-VERSION-001`の1件で、`SPEC-MULTI-GIT-001`を返さない。`roots`は`[REQ-001]`、`contextDigest`は`null`、`revision`は`null`、`documents`は空、`resolution.complete`は`false`で、複合固有のフィールドを持たない |
| `MULTI-040-09` | `MULTI-040-02`と同じ入力。Gitのリポジトリ（コミット済み。リポジトリのルートで実行） | doctor | blocked／2 | 対照: Gitがあれば、Gitの境界は確定し、診断は`SPEC-CONFIG-SCHEMA-001`の1件だけ。`checks[]`は`core`、`git`（ともに`passed`）と`catalog`（`blocked`）。`workspace`は`{platform, .}` |
| `MULTI-040-10` | `MULTI-040-03`と同じ入力。Gitのリポジトリ（コミット済み。リポジトリのルートで実行） | doctor all | error／3 | 対照: 診断は`SPEC-CONFIG-SCHEMA-001`（`error`）の1件だけ。`checks[]`は`core`、`git`（ともに`passed`）で、`catalog`を置かない。`multiWorkspace`は`{null, .}`、`workspaces`は空配列 |
| `MULTI-041-01` | 生成入力（`setup.generate`）。ルート`platform`のREQ（検証対象。`approved`、`MUST`1件）52件と、13のメンバーのTECH52件（各TECHがルートのREQ1件を`refines`し、そのREQの規範文を`covers`するテスト対応を最大250件持つ）。実行計画のテスト割当て（所有ワークスペースとコマンド名の組）が10,001件、コマンド定義が10,001件（`verifyBindingCount`と`commandDefinitionCount`の両方が上限10,000を超過する）（リポジトリのルートで実行） | verify（ルートのREQ全件を位置引数に並べる） | blocked／2 | 単独の`verify`は`commandDefinitionCount`を全体事前検査では判定せず、実行計画を確定した後に`verifyBindingCount`と合わせて判定し、両方が超過していれば`verifyBindingCount`を報告する（複合ワークスペース仕様 §7・§10、ADR-066）。診断は`SPEC-MULTI-LIMIT-001`（`blocked`）の1件で、`evidence`は`dimension=verifyBindingCount`、`limit=10000`、`observedAtLeast=10001`、summary「テスト割当て数が上限10,000を超過しました」。部分的な結果とコマンドの実行へ進まず、`targetResults`と`commands`は空、`workspace`は`{platform, .}`、`scope`は`selected`。`resultDigest`で固定する。ADR-066の前のCoreは`commandDefinitionCount`を報告する |
| `MULTI-041-02` | `MULTI-041-01`と同じ形で、実行計画のテスト割当てが10,000件（上限内）、コマンド定義が10,001件（超過）。使わないコマンド定義を10,001件目まで足す（リポジトリのルートで実行） | verify（ルートのREQ全件を位置引数に並べる） | blocked／2 | `commandDefinitionCount`だけが超過していれば、実行計画を確定した後にそれを報告する（複合ワークスペース仕様 §10、ADR-066）。`evidence`は`dimension=commandDefinitionCount`、`limit=10000`、`observedAtLeast=10001`、summary「コマンド定義数が上限10,000を超過しました」。結果の形は`MULTI-041-01`と同じ。`MULTI-041-01`との差は、実行計画が上限内であることだけ |
| `MULTI-041-03` | `MULTI-041-01`と同じ形で、実行計画のテスト割当てが10,000件、コマンド定義が10,000件（どちらも境界値）（リポジトリのルートで実行） | verify（ルートのREQ全件を位置引数に並べる） | passed／0 | 対照: 境界値は遮断しない。`MULTI-020-16`の単独版で、検証対象52件が`passed`、10,000件のコマンドを所有ワークスペースごとに1回ずつ実行する（`verify` §3・§4・§8）。`bindingRefs`は検証対象ごとの重複なし辞書順、`commands`は所有ワークスペースの処理順とコマンド名の辞書順。`resultDigest`で固定する |
| `MULTI-041-04` | `MULTI-041-02`と同じ形で、実行計画のテスト割当ては1件、コマンド定義が10,001件（超過）。`--workspace`のIDはカタログにない（リポジトリのルートで実行） | verify --workspace nope | 終了コード4 | 結果を作らない引数不正。`commandDefinitionCount`は全体事前検査では判定しないので、全体事前検査が成功し、ADR-063の決定3（全体事前検査が非成功なら終了コード4より診断を優先する）は当てはまらず、カタログにない`--workspace`が終了コード4になる（ADR-066）。標準出力は空で、標準エラー出力は`bitz: verify: `で始まる1行。ADR-066の前のCoreは`blocked`／2を返す |
| `MULTI-042-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`のREQ-001（`approved`、`MUST`1件）が`platform`のREQ-003を`requires`する。`platform`のTECH-005、`api`のTECH-010、`web`のTECH-010が`REQ-001:AC-01`を`refines`し（距離1）、`platform`のTECH-002と`api`のTECH-020が`platform::TECH-005:C-01`を`refines`する（距離2）。TECHは規範文`C-01`を1件ずつ持つ。3つのワークスペースに状態`open`のTASK-001があり、それぞれ自ワークスペースの対象規範文と`platform::REQ-001:AC-01`を`addresses`する。対象規範文はすべてテスト対応を持つ（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、REQ-003を`web`から`platform`へ移し、`web::TECH-010:C-01`は`web`のTASK-001が`addresses`するようにした） | context platform::REQ-001 --purpose interpret --detail compact | passed／0 | `documents`は距離、種別、修飾IDの順（関係・トレースモデル §7の6.、複合ワークスペース仕様 §4・§6）: `platform::REQ-001`、`platform::REQ-003`（距離1、種別REQ）、`api::TECH-010`、`platform::TECH-005`、`web::TECH-010`（距離1、種別TECH。内部のID`TECH-005`ではなく出力のIDの辞書順）、`api::TECH-020`、`platform::TECH-002`（距離2。`TECH-002`のIDは小さいが距離が遠いので後ろ）。TASKは閉包に含めない。`crossWorkspaceEdges`は3件、`contextDigest`は目的`interpret`の参照計算の値（並びの修正の前後で同じ）。修正前のCoreは`platform::TECH-005`を`api::TECH-010`の前に置く |
| `MULTI-042-02` | `MULTI-042-01`と同じ入力（`.`で実行） | context platform::REQ-001 --purpose implement --detail compact | passed／0 | `documents`は`MULTI-042-01`の並びに、距離1の種別TASK（`api::TASK-001`、`platform::TASK-001`、`web::TASK-001`。TECHの後ろ、距離2の前）が加わる。制約台帳は対象規範文6件（`platform::REQ-001:AC-01`、`api::TECH-010:C-01`、`platform::TECH-005:C-01`、`web::TECH-010:C-01`、`api::TECH-020:C-01`、`platform::TECH-002:C-01`）、`coverage.must`の`total`・`addressed`・`tested`は同じ6件を同じ順に持つ（関係・トレースモデル §6.4・§7の7.・§8。`platform::REQ-003`は`requires`で到達しただけなので対象規範文に昇格しない）。`unaddressed`・`untested`は空で警告はない。`crossWorkspaceEdges`は5件。`contextDigest`は目的`implement`の参照計算の値。修正前のCoreは制約台帳とカバレッジの各配列も`platform::TECH-005:C-01`を`api::TECH-010:C-01`の前に置く |
| `MULTI-042-03` | 単一ワークスペース（`workspace.id`は`root`、`multiWorkspace`なし）。REQ-001（`approved`、`MUST`1件）を、TECH-005とTECH-010が`REQ-001:AC-01`を`refines`し（距離1）、TECH-002が`TECH-005:C-01`を`refines`する（距離2）。TASK-001が4件の規範文を`addresses`し、すべてテスト対応を持つ（`.`で実行） | context REQ-001 --purpose implement --detail compact | passed／0 | 対照: 単一ワークスペースの並びは、修飾しないIDのまま変わらない。`documents`は`REQ-001`、`TECH-005`、`TECH-010`、`TASK-001`、`TECH-002`、制約台帳とカバレッジは`REQ-001:AC-01`、`TECH-005:C-01`、`TECH-010:C-01`、`TECH-002:C-01`の順。`workspaceId`・`resolution.workspaces`・`resolution.crossWorkspaceEdges`は持たない |
| `MULTI-043-01` | ルート（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定が`workspace`を持たない（`workspace.id`の省略）。メンバーは`id: web`、`id: api`を明示し、カタログのIDと一致する。ルートのREQ-001を置く（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートワークスペースのIDを構成できない全体事前検査の停止（複合ワークスペース仕様 §2、結果・診断・終了コード §2）。停止結果の診断は`SPEC-MULTI-CONFIG-001`（`error`／`failed`）の1件で、`summary`は「ルートワークスペースの設定キーworkspace.idがありません」、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml, key: workspace.id}`。`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列、`revision`は`base`・`commit`・`dirty`を持つ。ルートの省略は全体事前検査で単独に止める。修正前のCoreは既定値`root`をルートのIDとして`passed`を返す |
| `MULTI-043-02` | `MULTI-043-01`と同じ入力（`.`で実行） | verify --all-workspaces | failed／1 | `MULTI-043-01`と同じ診断1件。`scope`は`all-workspaces`、`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列、`revision`は`commit`と`dirty`だけ。修正前のCoreは、ルートの省略を見ず、既定値`root`のルートのREQ-001を検証対象にして`blocked`／2を返す（ルートの`CTX-COVERAGE-TEST-001`による`blocked`、`targetResults`は1件、メンバーは`SPEC-VERIFY-BLOCKED-002`の警告）。`multiWorkspace.id`は`root` |
| `MULTI-043-03` | `MULTI-043-01`と同じ入力（`.`で実行） | doctor --all-workspaces | failed／1 | `MULTI-043-01`と同じ診断1件。`suggestedAction`は付けない（`doctor` §8の表の診断ではない）。`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列、最上位の`checks[]`は`core`・`git`（ともに`passed`）と`failed`の`catalog`（`doctor` §3）。修正前のCoreは`passed`を返す |
| `MULTI-043-04` | `MULTI-043-01`と同じ入力（`.`で実行） | check --base HEAD | failed／1 | 単独の`check`も全体事前検査で止まる（複合ワークスペース仕様 §7、ADR-063）。診断は`MULTI-043-01`と同じ1件。ルートは明示した有効なIDを持たないので`workspace`は`{id: null, path: .}`（結果・診断・終了コード §2）。`scope`は`changed`、`selection`の件数は0。修正前のCoreは`workspace.id`を`root`にして`passed`を返す |
| `MULTI-043-05` | `MULTI-043-01`と同じ入力（`apps/web`で実行） | check --base HEAD | failed／1 | メンバーからの単独の`check`。診断は`MULTI-043-01`と同じ1件（`source.workspaceId`は`null`）。メンバー`web`は明示したIDがカタログのIDと一致するので、`workspace`は`{id: web, path: apps/web}`。修正前のCoreは`passed`を返す |
| `MULTI-043-06` | `MULTI-043-01`と同じ入力（`.`で実行） | verify | failed／1 | 単独の`verify`。診断は`MULTI-043-01`と同じ1件。`workspace`は`{id: null, path: .}`、`scope`は`all`、`targetResults`と`commands`は空。修正前のCoreは、既定値`root`のルートのREQ-001を検証対象にして`blocked`／2を返す（`CTX-COVERAGE-TEST-001`による`blocked`、`targetResults`は1件、`workspace.id`は`root`） |
| `MULTI-043-07` | `MULTI-043-01`と同じ入力（`.`で実行） | doctor | failed／1 | 単独の`doctor`。診断は`MULTI-043-01`と同じ1件で`suggestedAction`なし。`workspace`は`{id: null, path: .}`、`checks[]`は`core`・`git`（ともに`passed`）と`failed`の`catalog`。修正前のCoreは`passed`を返す |
| `MULTI-043-08` | `MULTI-043-01`と同じ入力に、メンバー`api`の`.spec/bitz.yaml`を除き（`services/api`のディレクトリは残す）、Gitで追跡するカタログ未登録の`tools/x/.spec/bitz.yaml`を加える（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートの省略は、ほかのカタログの不備（メンバーの設定の不在、未登録の設定）より優先し、`SPEC-MULTI-CONFIG-001`の1件だけで単独に止める（ユーザーの決定、2026-10-20）。結果の形は`MULTI-043-01`と同じ。修正前のCoreは、ルートの省略を見ずにメンバーの不在の`SPEC-MULTI-MEMBER-001`を返す |
| `MULTI-043-09` | `MULTI-043-01`と同じ入力から、メンバー`web`の設定の`id`だけをカタログと異なる`frontend`にする（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーのIDの不一致（`SPEC-MULTI-MEMBER-001`）が重なっても、ルートの省略の1件だけで止める。結果の形は`MULTI-043-01`と同じ。修正前のCoreは、不一致の`SPEC-MULTI-MEMBER-001`を返す |
| `MULTI-043-10` | ルート`platform`（`.`、`workspace.id`を明示）、カタログのIDが`root`のメンバー（`apps/web`）と`api`（`services/api`）。`apps/web`の設定は`workspace`を持たない（`workspace.id`の省略）。`api`は明示する。ルートのREQ-001を置く（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 既定値`root`は明示のIDではないので、カタログの`id`が`root`でも一致とみなさない（複合ワークスペース仕様 §2、結果・診断・終了コード §2）。診断は`SPEC-MULTI-MEMBER-001`（`error`／`failed`）の1件、`summary`は「メンバーの設定キーworkspace.idがカタログのIDと一致しません」、`source`は`{kind: file, workspaceId: platform, path: .spec/bitz.yaml, key: multiWorkspace.members}`。ルートのIDは明示した有効な値なので`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列。修正前のCoreは`passed`を返す |
| `MULTI-043-11` | `MULTI-043-10`と同じ入力（`apps/web`で実行） | check --base HEAD | failed／1 | IDを省略したメンバーからの単独の`check`。診断は`MULTI-043-10`と同じ1件。メンバーはカタログのIDと一致する明示したIDを持たないので、`workspace`は`{id: null, path: apps/web}`（結果・診断・終了コード §2）。修正前のCoreは`workspace.id`を`root`にして`passed`を返す |
| `MULTI-043-12` | `MULTI-001`の入力のルートのIDを`root`に変える（`workspace.id: root`を明示し、修飾した参照も`root::`にする）（`.`で実行） | check --all-workspaces --base HEAD | passed／0 | 対照: 明示した`root`は有効なIDであり、遮断しない。`MULTI-001`と同じ形の結果で、`multiWorkspace`は`{id: root, path: .}`、`workspaces`は`root`・`api`・`web`の順（ルートが先頭、以降はIDの辞書順）、診断なし。修正の前後で通過する |
| `MULTI-043-13` | `MULTI-043-01`と同じ入力から、ルートの設定の`earsAi`だけを`2.0`にする（Coreが対応するメジャーバージョンは1。メンバー`web`、`api`は明示。`.`で実行） | check --all-workspaces --base HEAD | blocked／2 | ルートの`workspace.id`の省略は、停止の原因（版の非対応を含む）によらず、有効なルートワークスペースのIDを構成できないものとする（結果・診断・終了コード §2・§5、2026-10-25の明記）。診断は`SPEC-EARS-VERSION-001`（`error`／`blocked`、summary「未対応のEARS-AIのメジャーバージョンです」、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml, key: earsAi}`）の1件。`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列、`revision`は`base`・`commit`・`dirty`を持つ。修正前のCoreは、版の非対応の診断の`source.workspaceId`と`multiWorkspace.id`を既定値`root`にする |
| `MULTI-043-14` | `MULTI-043-01`と同じ入力から、ルートの設定の`schemaVersion`だけを`2.0`にする（`.`で実行） | check --all-workspaces --base HEAD | blocked／2 | `MULTI-043-13`と同じ形。診断は`SPEC-CONFIG-SCHEMA-001`（`error`／`blocked`、summary「未対応のスキーマのメジャーバージョンです」、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml, key: schemaVersion}`）の1件。修正前のCoreは`MULTI-043-13`と同じ差 |
| `MULTI-043-15` | `MULTI-043-13`と同じ入力（`.`で実行） | doctor --all-workspaces | blocked／2 | `doctor`のEARS-AIの非対応は`SPEC-DOCTOR-EARS-001`（`error`／`blocked`、summary「未対応のEARS-AIのメジャーバージョンです」、`source`は`MULTI-043-13`と同じ、修復手順`suggestedAction`は「設定キーearsAiをCoreが対応するメジャーバージョン1に合わせてください」）の1件（診断レジストリ、`MULTI-033`）。`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列、`checks[]`は`core`・`git`（ともに`passed`）と`blocked`の`catalog`。修正前のCoreは`MULTI-043-13`と同じ差 |
| `MULTI-043-16` | `MULTI-043-14`と同じ入力（`.`で実行） | doctor --all-workspaces | blocked／2 | 診断は`SPEC-CONFIG-SCHEMA-001`（`MULTI-043-14`と同じ）の1件。`multiWorkspace`・`workspaces`・`checks[]`は`MULTI-043-15`と同じ（`MULTI-040-02`と同じ`catalog`の`blocked`）。修正前のCoreは`MULTI-043-13`と同じ差 |
| `MULTI-043-17` | ルート（`.`）の設定が`workspace`を持たず、`multiWorkspace:`をキーだけで値なしに宣言する。メンバー`web`、`api`の設定は`id: web`、`id: api`を明示して置く。ルートのREQ-001を置く（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | `multiWorkspace`の宣言はキーの有無で判定する（複合ワークスペース仕様 §2.1）。値が空でも複合ワークスペースのルートであり、`workspace.id`の省略を既定値`root`で通さない。結果は`MULTI-043-01`と同じ（`SPEC-MULTI-CONFIG-001`の1件、`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列）。メンバーの設定はカタログにない（メンバーの一覧がない）ので、ルートの省略はほかのカタログの不備（未登録の設定）より優先して止める。修正前のCoreは、メンバーの設定2件の`SPEC-MULTI-UNREGISTERED-001`で`blocked`／2を返し、`multiWorkspace.id`は`root` |
| `MULTI-043-18` | `MULTI-043-17`と同じ入力（`.`で実行） | check --base HEAD | failed／1 | 単独の`check`。結果は`MULTI-043-04`と同じ（`SPEC-MULTI-CONFIG-001`の1件、`workspace`は`{id: null, path: .}`）。修正前のCoreは`workspace.id`を`root`にして`passed`を返す |
| `MULTI-044-01` | 単一ワークスペース（`workspace.id`は`root`、`multiWorkspace`なし）。REQ-001（`approved`、`MUST`2件）が、規範文を`AC-10`、`AC-02`の順に書く。テスト対応は1件で、両方の規範文を`covers`する（`.`で実行） | verify REQ-001 | passed／0 | `statements`は出力する規範文IDの重複なし辞書順（`verify` §8の`targetResults[]`の表）で、`["REQ-001:AC-02", "REQ-001:AC-10"]`。文書に書いた順（`AC-10`、`AC-02`）にしない。`bindingRefs`は`["root::default"]`、`commands`は1件（`tests`は`tests/test_req_001.py`、`covers`は`["REQ-001:AC-02", "REQ-001:AC-10"]`）、`contextDigest`は目的`verify`の参照計算の値で、材料の規範文を`id`の辞書順に置く（正規化仕様 §3の表。`96eba759…`）。修正前のCoreは`statements`を`["REQ-001:AC-10", "REQ-001:AC-02"]`の順に返し、`contextDigest`も別の値（材料の規範文を文書に書いた順に置いた`7d4629a7…`。C60）を返す |
| `MULTI-044-02` | 単一ワークスペース。TECH-005（`approved`、規範文`C-01`）を、TECH-003（規範文`C-01`）が`TECH-005:C-01`を`refines`する。どちらもテスト対応を持つ（`.`で実行） | verify TECH-005 | passed／0 | `statements`は`["TECH-003:C-01", "TECH-005:C-01"]`。対象規範文は起点が所有する規範文と具体化文書の規範文（関係・トレースモデル §6.4）で、起点より辞書順で前の文書の規範文が、起点の規範文の前に並ぶ。`bindingRefs`は`["root::default"]`、`commands`は1件（`tests`は`tests/test_tech_003.py`、`tests/test_tech_005.py`の順）。修正前のCoreは`["TECH-005:C-01", "TECH-003:C-01"]`の順に返す |
| `MULTI-044-03` | ルート`platform`（`.`）、メンバー`api`（`services/api`）。`platform`のREQ-001（`approved`、規範文`AC-01`）にテスト対応はない。`api`のTECH-010（規範文`C-01`）が`platform::REQ-001:AC-01`を`refines`し、そのテスト対応が`api::TECH-010:C-01`と`platform::REQ-001:AC-01`の両方を`covers`する（`.`で実行） | verify REQ-001 | passed／0 | `target`は`platform::REQ-001`。`statements`は修飾IDの重複なし辞書順（複合ワークスペース仕様 §4・§6）で`["api::TECH-010:C-01", "platform::REQ-001:AC-01"]`。比べる対象は出力する修飾IDで、起点ワークスペースの規範文を修飾しない内部のIDで比べない。`bindingRefs`は`["api::backend"]`、`commands`は1件（`covers`は`statements`と同じ並び）。修正前のCoreは`["platform::REQ-001:AC-01", "api::TECH-010:C-01"]`の順に返す |
| `MULTI-044-04` | 単一ワークスペース。REQ-001（`MUST`2件）が規範文を`AC-01`、`AC-02`の順に書き、TECH-010（規範文`C-01`）が`REQ-001:AC-01`を`refines`する。どれもテスト対応を持つ（`.`で実行） | verify REQ-001 | passed／0 | 対照: 最初から辞書順の入力は、修正の前後で同じ順に返す。`statements`は`["REQ-001:AC-01", "REQ-001:AC-02", "TECH-010:C-01"]`。`bindingRefs`は`["root::default"]`、`commands`は1件（`tests`は`tests/test_req_001.py`、`tests/test_tech_010.py`）。修正前のCoreも通る |
| `MULTI-044-05` | `MULTI-044-01`と同じ入力（REQ-001が規範文を`AC-10`、`AC-02`の順に書く。`.`で実行） | context REQ-001 --purpose interpret --detail compact | passed／0 | `contextDigest`は、ハッシュ値の材料の`documents[].statements`を`id`のコードポイント辞書順（`AC-02`、`AC-10`）に置いた値（コンテキストのハッシュ値の正規化仕様 §3の表）。文書に書いた順に置いた値ではない。`documents`は`REQ-001`だけ（役割`root`）、制約台帳とカバレッジは空。独立に書いた2系統の参照計算のバイト列の一致で固定する。修正前のCoreは、材料の規範文を文書に書いた順（`AC-10`、`AC-02`）に置いた別の`contextDigest`を返す |
| `MULTI-045-01` | ルート`platform`（`.`、`workspace.id: platform`を明示）、メンバー`web`（`apps/web`）と`api`（`services/api`）。`web`は設定を持ち、`api`は`.spec/bitz.yaml`を持たない（`services/api`のディレクトリは`src/session.py`で残す）。ルートのREQ-001を置く。コミット済みの既存のレポート`.spec/reports/existing.json`がある（`.`で実行） | check --all-workspaces --base HEAD --report | failed／1 | 全体事前検査の停止でも、`--report`が指定されていれば結果のJSONを保存する（結果・診断・終了コード §8の「状態にかかわらず」）。端末の結果は`SPEC-MULTI-MEMBER-001`の1件（summary「メンバーの.spec/bitz.yamlがありません」、`source`はルートの`.spec/bitz.yaml`のキー`multiWorkspace.members`）、`multiWorkspace`は`{platform, .}`、`workspaces`は空、`revision`は`{base, commit, dirty: false}`（保存より前の状態で決まる）。ルートの`.spec/reports/`に新しいレポートがちょうど1件でき（名前は`<YYYYMMDDTHHMMSSZ>-check[-<sequence>].json`）、その内容は端末の結果と同じ。メンバーの`.spec/reports/`と一時ファイルを作らず、既存のレポートを変えない。修正前のCoreはレポートを保存しない（0件） |
| `MULTI-045-02` | `MULTI-045-01`と同じ入力（`.`で実行） | verify --all-workspaces --report | failed／1 | `MULTI-045-01`の`verify`版。端末の結果は同じ診断1件、`multiWorkspace`は`{platform, .}`、`workspaces`は空、`revision`は`{commit, dirty: false}`。ルートの`.spec/reports/`にレポートが1件（名前は`<YYYYMMDDTHHMMSSZ>-verify[-<sequence>].json`）でき、内容は端末の結果と同じ。修正前のCoreは保存しない |
| `MULTI-045-03` | `MULTI-045-01`と同じ入力。ただし`.spec/reports`の位置に通常ファイルを置く（`SINGLE-072`と同じ。既存のレポートはない）（`.`で実行） | check --all-workspaces --base HEAD --report | error／3 | 保存の失敗は`SPEC-REPORT-WRITE-001`（`error`、結果への効果`error`、summary「レポートの保存先へ排他的に作成できません」、`source`はルートワークスペースの`{file, platform, .spec/reports}`）とし、元の結果と診断は端末に保持する（§8）。診断は`SPEC-MULTI-MEMBER-001`、`SPEC-REPORT-WRITE-001`の2件で、§7の順（同じワークスペースIDでは`path`の辞書順で`.spec/bitz.yaml`が`.spec/reports`より前）。状態は診断の最悪値の`error`、終了コードは3。レポートは作られず、作業ツリーは変わらない。修正前のCoreは保存を試みないので、`SPEC-MULTI-MEMBER-001`の1件だけの`failed`／1を返す |
| `MULTI-045-04` | `MULTI-045-03`と同じ入力（`.`で実行） | verify --all-workspaces --report | error／3 | `MULTI-045-03`の`verify`版。診断の並び、状態、終了コードは同じ。`revision`は`{commit, dirty: false}`。修正前のCoreは`failed`／1 |
| `MULTI-045-05` | `MULTI-043-01`と同じ入力（ルートの設定が`workspace`を持たない〈`workspace.id`の省略〉。メンバー`web`、`api`は`id`を明示）に、コミット済みの既存のレポート`.spec/reports/existing.json`を加える（`.`で実行） | check --all-workspaces --base HEAD --report | failed／1 | ルートの`workspace.id`の省略で、ルートの同一性を構成できない停止の結果も保存する。端末の結果は`SPEC-MULTI-CONFIG-001`の1件（`source.workspaceId`は`null`。結果・診断・終了コード §5）、`multiWorkspace`は`{null, .}`、`workspaces`は空。ルートの`.spec/reports/`にレポートが1件でき、内容は端末の結果と同じ。修正前のCoreは保存しない |
| `MULTI-045-06` | `MULTI-045-05`と同じ入力（`.`で実行） | verify --all-workspaces --report | failed／1 | `MULTI-045-05`の`verify`版。ルートの`.spec/reports/`にレポートが1件でき、内容は端末の結果と同じ。修正前のCoreは保存しない |
| `MULTI-045-07` | `MULTI-045-05`と同じ入力。ただし`.spec/reports`の位置に通常ファイルを置く（`SINGLE-072`と同じ。既存のレポートはない）（`.`で実行） | check --all-workspaces --base HEAD --report | error／3 | ルートの同一性を構成できないとき、保存の失敗の診断`SPEC-REPORT-WRITE-001`の`source.workspaceId`も`null`、`path`は`.spec/reports`（結果・診断・終了コード §5の、同一性を構成できずに停止した結果のレポートの保存の失敗についての文。2026-10-26の明記）。診断は`SPEC-MULTI-CONFIG-001`、`SPEC-REPORT-WRITE-001`の2件で、どちらも`workspaceId`が`null`のため§7の順は`path`の辞書順（`.spec/bitz.yaml`、`.spec/reports`）。`multiWorkspace`は`{null, .}`。状態は`error`、終了コードは3。レポートは作られない。修正前のCoreは`failed`／1 |
| `MULTI-045-08` | `MULTI-045-07`と同じ入力（`.`で実行） | verify --all-workspaces --report | error／3 | `MULTI-045-07`の`verify`版。修正前のCoreは`failed`／1 |
| `MULTI-045-09` | `MULTI-045-01`と同じ入力（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 対照: `--report`がなければ、状態にかかわらず新しいファイルを作らず、既存のレポートを変えない（§8、複合ワークスペース仕様 §9）。結果は`MULTI-045-01`と同じ。ファイル生成0件。修正前のCoreも通る |
| `MULTI-045-10` | `MULTI-045-01`と同じ入力（`.`で実行） | verify --all-workspaces | failed／1 | 対照: `MULTI-045-09`の`verify`版。ファイル生成0件。修正前のCoreも通る |
| `MULTI-045-11` | `MULTI-045-05`と同じ入力（ルートの`workspace.id`の省略）。ただしGitのリポジトリにしない（`setup.git: false`、`PATH`は`/dev/null`。`MULTI-036-04`と同じ）で、`.spec/reports`の位置に通常ファイルを置く（`.`で実行） | check --all-workspaces --report | error／3 | Gitの境界を確定できない停止（`SPEC-MULTI-GIT-001`、`environment`の発生元。Gitがないときは設定の版の非対応でなければ`SPEC-MULTI-GIT-001`で止め、ルートの`workspace.id`の省略の`SPEC-MULTI-CONFIG-001`は返さない。複合ワークスペース仕様 §3）に、保存の失敗`SPEC-REPORT-WRITE-001`（`file`、`workspaceId`は`null`、`path`は`.spec/reports`。結果・診断・終了コード §5）が加わる。診断の並びは§7: `workspaceId: null`の`file`が先、ワークスペースIDを持たない発生元（`environment`）がその後（ユーザーの決定）なので、`SPEC-REPORT-WRITE-001`、`SPEC-MULTI-GIT-001`の順。保存の失敗を末尾に足す実装は逆順になる。`multiWorkspace`は`{null, .}`、`workspaces`は空、`revision`は`null`（Gitの境界を確定できない停止。§2）。状態は`error`、終了コードは3。レポートは作られない。`--base`は渡さない（Git不在では明示の`--base`を解決できない）。修正前のCoreは保存を試みないので`SPEC-MULTI-GIT-001`の1件だけの`blocked`／2を返す |
| `MULTI-045-12` | `MULTI-045-11`と同じ入力（`.`で実行） | verify --all-workspaces --report | error／3 | `MULTI-045-11`の`verify`版。診断の並び、状態、終了コード、`revision: null`は同じ。修正前のCoreは`blocked`／2 |
| `MULTI-045-13` | `MULTI-045-11`と同じ入力。ただし`.spec/reports`は通常のディレクトリで、既存のレポート`.spec/reports/existing.json`を持つ（Gitのリポジトリではないので、コミットしない）（`.`で実行） | check --all-workspaces --report | blocked／2 | Gitの境界を確定できない停止の結果も、`--report`が指定されていれば、ルートの候補の`.spec/reports/`へ保存する（§8）。端末の結果は`SPEC-MULTI-GIT-001`の1件、`multiWorkspace`は`{null, .}`、`revision`は`null`。レポートが1件でき、内容は端末の結果と同じ。メンバーの`.spec/reports/`を作らず、既存のレポートを変えない。修正前のCoreは保存しない |
| `MULTI-045-14` | `MULTI-045-13`と同じ入力（`.`で実行） | verify --all-workspaces --report | blocked／2 | `MULTI-045-13`の`verify`版。修正前のCoreは保存しない |
| `MULTI-046-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`と`api`はREQ-001を1件ずつ持つ（`platform`は自身のIDで修飾した`covers`、`api`は非修飾の`covers`）。`web`は6文書で、すべて自ワークスペースを自身のIDで修飾した`covers`を持つ。REQ-001（`AC-01`）は`web::REQ-001:AC-01`、REQ-002（`AC-01`）は`web::REQ-002:AC-01`、TECH-010（`C-01`）は`web::REQ-001:AC-01`を`refines`して`web::REQ-001:AC-01`と`web::TECH-010:C-01`、規範文を持たないTECH-011は`web::TECH-011`、規範文を持たないTECH-012は`web::REQ-002`（文書ID）を`refines`して`web::REQ-002:AC-01`、規範文を持たないTECH-013は`REQ-002:AC-01`（非修飾）を`refines`して`web::REQ-002:AC-01`を`covers`する。状態はすべて`approved`、`tests[].path`のテストは実在する（`.`で実行） | check --all-workspaces --base HEAD | passed／0 | 同じワークスペースを自身のIDで修飾した`covers`は、非修飾形式と同じ規範文または文書を指すものとして許可する（複合ワークスペース仕様 §4）。`covers`の値は(a)自身の規範文、(b)規範文を持たない文書の自身の文書ID、(c)`refines`で直接参照する規範文そのもの、または直接参照する文書の規範文である（文書・フロントマター・状態仕様 §5、関係・トレースモデル §9）。上の6文書は3分類を含み、`refines`と`covers`の書き方（修飾の有無、文書IDか規範文IDか）の組合せが混ざる。診断は0件。`workspaces`は`platform`（1文書・1規範文）、`api`（1・1）、`web`（6・3）の順で、すべて`passed`。修正前のCoreは、自ワークスペースの修飾の`covers`を`SPEC-TEST-COVERAGE-001`で拒否する（`platform`に1件、`web`に6件）。`context`と`verify`は同じ入力を通し、自ワークスペースの修飾の`covers`を含む既存のfixtureは`context`と`verify`だけを実行するので、`check`の欠陥は拾えなかった |
| `MULTI-046-02` | `MULTI-046-01`と同じ入力（`apps/web`で実行） | check --full --base HEAD | passed／0 | メンバーの単独の`check --full`でも、自ワークスペースの修飾の`covers`を許可する。`scope: full`、`workspace`は`web`（`apps/web`）、`checkedDocumentCount`は6、`checkedStatementCount`は3、診断は0件。`web`の文書は他のワークスペースの文書を参照しないので、閉包は`web`の6文書だけ。修正前のCoreは6件を拒否して`failed`／1 |
| `MULTI-046-03` | `MULTI-046-01`と同じ`platform`と`api`。`web`は3文書。REQ-001（`AC-01`）の`covers`は`web::REQ-001:AC-01`と存在しない`web::REQ-001:AC-99`、REQ-002（`AC-01`）の`covers`は`web::REQ-002:AC-01`、TECH-010（`C-01`）は`web::REQ-001:AC-01`だけを`refines`し、`covers`は`web::TECH-010:C-01`と`refines`していない`web::REQ-002:AC-01`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 対照（陰性）: 修飾そのものは拒否の原因ではなく、存在しない規範文と、`refines`していない規範文だけを拒否する。診断は`web`の`SPEC-TEST-COVERAGE-001`の2件（`.spec/requirements/REQ-001.md`の`evidence`は`web::REQ-001:AC-99`、`.spec/technical/TECH-010.md`の`evidence`は`web::REQ-002:AC-01`。どちらも`source.key`は`tests[0].covers`、summary「フィールドcoversの参照先が存在しないか、対応できません」）。`evidence`は宣言どおりの表記（修飾したまま）で、通る`web::REQ-001:AC-01`と`web::TECH-010:C-01`は拒否しない（複合ワークスペース仕様 §4、結果・診断・終了コード §4）。`workspaces`は`platform`と`api`が`passed`、`web`（3・3）だけが`failed`。最上位の`diagnostics`は空。修正前のCoreは、通る修飾の`covers`も拒否して`platform`に1件、`web`に5件を返す |
| `MULTI-046-04` | `MULTI-046-01`と同じ文書で、自ワークスペースの参照（`covers`と`refines`）をすべて非修飾に書いた入力（`.`で実行） | check --all-workspaces --base HEAD | passed／0 | 対照: 非修飾形式は引き続き通り、結果は`MULTI-046-01`と同じ（修飾の有無で`check`の出力は変わらない。複合ワークスペース仕様 §4）。修正前のCoreも通る |
| `MULTI-047-01` | ルート`platform`（`.`）、メンバー`api`（`services/api`）。`platform`のREQ-001（状態`draft`、`MUST`1件）だけを持つ（`.`で実行） | context REQ-001 --purpose implement | blocked／2 | 起点が目的に適用できないので`CTX-STATE-001`の1件。summaryは「platform::REQ-001は状態draftのため目的implementに適用できません」で、作業ワークスペース（`platform`）の起点のIDも`<ワークスペース>::`で修飾する（ユーザーの決定 2026-10-26。複合ワークスペース仕様 §4、表記規則 §3.5の6・7）。発生元は`platform`の`.spec/requirements/REQ-001.md`（`key`なし）。`contextDigest: null`、`revision`は`{commit, dirty: false}`、`resolution`は`complete: false`、`workspaces`は起点ワークスペースだけ。修正前のCoreは起点を修飾せず「REQ-001は状態draft…」と返す |
| `MULTI-047-02` | `MULTI-047-01`と同じメンバー。`platform`のTASK-001とTASK-002（どちらも状態`open`）、`api`のTASK-100（状態`open`）。TASK-002は`requires: [TASK-001, api::TASK-100]`。各TASKは`approved`の`MUST`1件を持つREQの規範文を`addresses`する（`.`で実行） | context TASK-002 --purpose implement | blocked／2 | 先行するTASKが状態`done`でないので`CTX-TASK-DEPENDENCY-001`の2件（関係・トレースモデル §6.2）。summaryは「先行するplatform::TASK-001が状態openで、状態doneではありません」と「先行するapi::TASK-100が状態openで、状態doneではありません」、`suggestedAction`は「先行するplatform::TASK-001を完了して状態doneにするか、起点のTASKのフィールドrequiresから外してください」と、`api::TASK-100`の同じ文型。作業ワークスペースの先行TASKも、他のメンバーの先行TASKと同じ形で修飾する。発生元はどちらも`platform`の`.spec/tasks/TASK-002.md`の`relations.requires`で、並びは宣言の順（結果・診断・終了コード §7）。修正前のCoreは`platform`の先行TASKを修飾しない |
| `MULTI-047-03` | `MULTI-047-01`と同じメンバー。`platform`のREQ-050（`approved`、`MUST`1件`AC-01`）を、`api`のTECH-100（`approved`、`MUST`1件`C-01`）が`platform::REQ-050:AC-01`を`refines`する。テスト対応も、`addresses`するTASKもない（`.`で実行） | context REQ-050 --purpose implement --detail compact | passed_with_warnings／0 | 対象規範文は`platform::REQ-050:AC-01`と`api::TECH-100:C-01`で、どちらも未対応・未テスト。診断は`CTX-COVERAGE-TASK-001`と`CTX-COVERAGE-TEST-001`の各2件で、並びは発生元のワークスペースID、`path`、`code`の順（`api`の`TASK`、`TEST`、`platform`の`TASK`、`TEST`）。summaryは「目的implementの対象規範文MUST api::TECH-100:C-01を実装するTASKがありません」「対象規範文MUST api::TECH-100:C-01にテスト対応がありません」と、`platform::REQ-050:AC-01`の同じ文型。作業ワークスペースの規範文IDも修飾する。`documents`は`platform::REQ-050`（`root`）、`api::TECH-100`（`refinement`）、`contextDigest`は2系統の参照計算で固定する。修正前のCoreは`platform`の規範文IDを修飾しない |
| `MULTI-047-04` | `MULTI-047-01`と同じメンバー。`api`のREQ-004（`approved`）が、状態`draft`の`api`のREQ-003と`platform`のREQ-100を`requires`する（`services/api`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、作業ワークスペースをルートから`api`へ移した） | context REQ-004 --purpose implement | blocked／2 | 強い関係の参照先が目的に適用できないので`CTX-STATE-001`の2件。summaryは「api::REQ-003は状態draftのため目的implementに適用できません」「platform::REQ-100は状態draftのため目的implementに適用できません」で、作業ワークスペースの依存先も、他のワークスペースの依存先と同じ形で修飾する。発生元はそれぞれ依存先の文書で、並びは発生元のワークスペースIDの辞書順（`api`、`platform`）。`workspace`は`api`（`services/api`）。修正前のCoreは作業ワークスペースの依存先を修飾しない |
| `MULTI-047-05` | `MULTI-047-02`と同じ形で、作業ワークスペースがメンバー`api`。`api`のTASK-101（状態`open`）が`requires: [TASK-100, platform::TASK-001]`、TASK-100とTASK-001は状態`open`（`services/api`で実行） | context TASK-101 --purpose implement | blocked／2 | 作業ワークスペースがルート以外でも、そのメンバーのIDで修飾する。`CTX-TASK-DEPENDENCY-001`の2件で、summaryは「先行するapi::TASK-100が状態openで、状態doneではありません」「先行するplatform::TASK-001が状態openで、状態doneではありません」、`suggestedAction`は同じ文型。最上位の`workspace`は`api`（`services/api`）、`roots`は`api::TASK-101`、`resolution.workspaces`は`api`だけ。発生元は`api`の`.spec/tasks/TASK-101.md`の`relations.requires` |
| `MULTI-048-01` | ルート`platform`（`.`）。`workspace.id: platform`を明示し、`multiWorkspace:`をキーだけで値なしに宣言する（メンバーの設定は置かない）。ルートのREQ-001を置く（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 宣言はキー`multiWorkspace`の有無で判定し、メンバーが0件の`multiWorkspace`は設定不適合とする（複合ワークスペース仕様 §2・§2.1）。値が空の宣言は`members: []`と同じ扱いで、診断は`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.membersは1件以上指定してください」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`。ユーザーの決定 2026-10-26）。ルートのIDは明示した有効な値なので`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列。修正前のCoreは、値が空の宣言をメンバー0件の複合ワークスペースとして`passed`／0（`workspaces`は`platform`の1件）を返す |
| `MULTI-048-02` | `MULTI-048-01`と同じ入力（`.`で実行） | doctor --all-workspaces | failed／1 | `MULTI-048-01`の`doctor`版。診断は同じ1件。`checks`は`core`と`git`が`passed`、`catalog`が`failed`、`suggestedAction`は付けない（`doctor`仕様 §3・§8。`MULTI-043-03`と同じ）。`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列。修正前のCoreは`passed`／0 |
| `MULTI-048-03` | `MULTI-048-01`と同じ入力に、カタログ未登録の`apps/web/.spec/bitz.yaml`（`workspace.id: web`）を足す（`apps/web`で実行） | check --base HEAD | failed／1 | 単独の`check`も全体事前検査で止まる。診断は`SPEC-MULTI-CONFIG-001`の1件だけで、`SPEC-MULTI-UNREGISTERED-001`は返さない（優先順位は`MULTI-CONFIG`の900が`MULTI-UNREGISTERED`の960より前。診断レジストリ）。`scope: changed`、`selection`の3件は0、`workspace`は`{id: null, path: apps/web}`（選択した設定がカタログに登録されていないので`id`は`null`。結果・診断・終了コード §2）。`source.workspaceId`は明示したルートのID`platform`。修正前のCoreは`SPEC-MULTI-UNREGISTERED-001`の1件で`blocked`／2を返す |
| `MULTI-048-04` | ルート`platform`（`.`、`workspace.id`を明示）が、メンバー`web`（`apps/web`）だけを登録する。`web`の設定は`workspace.id: web`と、キーだけで値なしの`multiWorkspace:`を持つ。ルートのREQ-001を置く（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーは`multiWorkspace`を宣言できない（複合ワークスペース仕様 §2）。宣言はキーの有無で判定するので、値が空でも宣言である（同 §2.1）。診断は`SPEC-MULTI-MEMBER-001`の1件（summary「メンバーは設定キーmultiWorkspaceを宣言できません」）。`source`はメンバー自身の設定ではなくカタログの宣言で、`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`（`MULTI-036-03`、`MULTI-043-10`と同じ）。`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列。修正前のCoreは宣言を拒否せず`passed`／0（`workspaces`は`platform`と`web`の2件）を返す |
| `MULTI-048-05` | `MULTI-048-01`と同じ形で、ルートの`multiWorkspace`が`members: []`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 対照: 値が空の宣言は、値のある空の`members`と同じ設定不適合。結果は`MULTI-048-01`と同じ。修正前のCoreも通る |
| `MULTI-048-06` | 基準版（コミット）: ルート`platform`（`.`）が`workspace.id: platform`と値の空の`multiWorkspace:`を持ち、REQ-001（`approved`）と、カタログ未登録の`apps/web/.spec/bitz.yaml`（`workspace.id: web`）をコミットする。現在版（作業ツリー）: ルートの`multiWorkspace`が`members`に`web`（`apps/web`）を登録する（`.`で実行） | check --all-workspaces --base HEAD | blocked／2 | 各スナップショット自身のルートの設定が`multiWorkspace`を宣言する場合に、そのスナップショット自身のカタログとの差分を検査する（複合ワークスペース仕様 §8）。宣言はキーの有無で決まる（§2.1）ので、値が空の基準版も宣言ありで、`members: []`と同じメンバー0件のルートだけのカタログになる（ユーザーの決定 2026-10-26）。基準版でGitが認識する`apps/web/.spec/bitz.yaml`は未登録で、`SPEC-MULTI-UNREGISTERED-001`の1件（summary「Gitが認識する設定ファイルがカタログに登録されていません」、`workspaceId`は`null`、`path`は`apps/web/.spec/bitz.yaml`）。`workspaces`は空配列、`multiWorkspace`は`{id: platform, path: .}`、`revision`は`{base, commit, dirty: true}`。修正前のCoreは基準版を宣言なしとみなして`passed`／0を返す |
| `MULTI-048-07` | 基準版（コミット）: ルートが`workspace.id`を省略し、値の空の`multiWorkspace:`とREQ-001（`approved`、規範文`AC-01`、`AC-02`）を持つ。`apps/web`の設定はない。現在版（作業ツリー）: ルートが`workspace.id: platform`を明示して`web`（`apps/web`）を登録し、`apps/web/.spec/bitz.yaml`（`workspace.id: web`）を足す（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 既定値`root`から明示のIDへの写像は、基準版に`multiWorkspace`がない場合だけに使う（複合ワークスペース仕様 §4.1）。値が空の基準版は宣言ありなので写像せず、ID変更は旧ワークスペース`root`の削除と新しいワークスペース`platform`の追加として扱う。旧ワークスペースの管理済みの仕様文書の削除として`SPEC-STATE-TRANSITION-001`の1件（summary「管理済みの仕様文書が削除されています」、`workspaceId`は`root`、`path`は`.spec/requirements/REQ-001.md`。`MULTI-018-01`と同じ形）。現在版は全体事前検査を通過するので、`workspaces`は`platform`（`checkedDocumentCount`1、`checkedStatementCount`2）と`web`（0、0）の2件でともに`passed`。`revision`は`{base, commit, dirty: true}`。修正前のCoreは基準版の`root`を`platform`へ写像して`passed`／0を返す |
| `MULTI-048-08` | `MULTI-048-06`と同じ入力で、基準版のルートの`multiWorkspace`が`members: []`（`.`で実行） | check --all-workspaces --base HEAD | blocked／2 | 対照: 基準版の値が空の宣言は`members: []`と同じ。結果は`MULTI-048-06`と同じ。修正前のCoreも通る |
| `MULTI-048-09` | `MULTI-048-07`と同じ入力で、基準版のルートの`multiWorkspace`が`members: []`（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 対照: 基準版の値が空の宣言は`members: []`と同じ。結果は`MULTI-048-07`と同じ。修正前のCoreも通る |
| `MULTI-049-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。ルートの設定が、有効な設定にコメント行を足して64 KiBを超える（`web`の設定は上限内。ルートのREQ-001を置く）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートの設定を読まずに止まる全体事前検査の停止。診断は`SPEC-INPUT-LIMIT-001`（`INPUT-LIMIT-CONFIG`、`error`／`failed`、summary「設定ファイルが64 KiB上限を超過しました」）の1件で、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml}`。設定を読めないので明示したIDも分からず、既定値`root`を同一性に補わない（結果・診断・終了コード §2・§5、複合ワークスペース仕様 §9、確認事項C59。ユーザーの決定 2026-10-26）。`multiWorkspace`は`{id: null, path: .}`、`workspaces`は空配列、`revision`は`base`・`commit`・`dirty`を持つ。読取りの失敗（権限）は適合harnessが作れないので単体試験が固定する。修正前のCoreは、`multiWorkspace.id`と`source.workspaceId`を`root`にする |
| `MULTI-049-02` | `MULTI-049-01`と同じ形で、ルートの設定は上限内、メンバー`web`の設定が64 KiBを超える（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーの設定を読まずに止まる全体事前検査の停止。診断は`SPEC-INPUT-LIMIT-001`の1件（`MULTI-049-01`と同じ`summary`）で、`source`は`{kind: file, workspaceId: null, path: apps/web/.spec/bitz.yaml}`（メンバーの設定を読めないのでメンバーのIDを構成できない。`path`は、どのメンバーの設定かが分かるよう複合ワークスペースのルートからの相対パス。結果・診断・終了コード §5、確認事項C72）。ルートの同一性は確定しているので`multiWorkspace`は`{id: platform, path: .}`（複合ワークスペース仕様 §9は、`id: null`をルートの設定を読めない場合などに限る）、`workspaces`は空配列。修正前のCoreは、`source.workspaceId`を`root`にする（C59の修正の前）。C59の修正後、C72の修正の前のCoreは、`source.path`を`.spec/bitz.yaml`にする |
| `MULTI-050-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`の状態`open`のTASK-030が`api::TASK-130`を`requires`し、`api`の状態`open`のTASK-130が`platform::TASK-030`を`requires`する（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、REQの循環をTASKの`requires`の循環にした。向きを満たす参照だけから成るワークスペースをまたぐ循環は、ルートのTASKとメンバーのTASKの`requires`の間でだけ生じる） | context TASK-030 --purpose interpret | failed／1 | ワークスペースをまたぐ循環は、閉包に入ったどのワークスペースの文書が宣言する辺でも報告する（関係・トレースモデル §6.3の最後の文、§6・§7、`check`の完全検査と同じ範囲）。`CTX-CYCLE-001`を宣言元ごとに2件（`api`の`.spec/tasks/TASK-130.md`、`platform`の`TASK-030.md`の順。`key`は`relations.requires`、summary「関係型requiresに禁止された循環があります」）。`roots`は`platform::TASK-030`、`contextDigest: null`、`documents`は空、`resolution.complete: false`、`unresolvedStrongRelations`は0（循環は数えない。`MULTI-038-02`と同じ）。修正前のCoreは作業ワークスペースの辺の1件しか返さない |
| `MULTI-050-02` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。文書はすべて`approved`のREQ（`MUST`1件）。`web`のREQ-040（テスト対応あり。コマンドは`web`だけが持つ）が`platform::REQ-140`を`requires`し、`platform`のREQ-140とREQ-141が互いを`requires`する（`apps/web`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、起点を`web`に、閉包に入る他のワークスペースをルートにした） | context REQ-040 --purpose interpret | failed／1 | 閉包に入った他のワークスペースの中だけで閉じる循環も報告する（§6.3）。`CTX-CYCLE-001`が2件（`platform`の`REQ-140.md`、`REQ-141.md`）。`workspace`は`web`（`apps/web`）、`contextDigest: null`、`documents`は空。修正前のCoreは循環を報告せず、`passed`／0で`contextDigest`と3文書を返す |
| `MULTI-050-03` | `MULTI-050-02`と同じ入力（`apps/web`で実行） | verify REQ-040 | failed／1 | `verify`は検証対象ごとに目的`verify`のコンテキストを完全解決するので、同じ`CTX-CYCLE-001`の2件を検証対象`web::REQ-040`の`diagnostics`に返す（`verify` §9）。`contextDigest: null`、`statements`と`bindingRefs`は空、`commands`は空でテストを開始しない。修正前のCoreは`passed`／0でテストを実行する |
| `MULTI-050-04` | `MULTI-050-02`と同じ形で、`web`のREQ-050が`platform::REQ-150`を`requires`し、`platform`のREQ-150が存在しない`REQ-999`を`requires`する（`apps/web`で実行） | context REQ-050 --purpose interpret --detail compact | passed／0 | 対照: 参照先の不在は、他のワークスペースの文書では検査しない（§6.3）。診断は0件で（`context` §3の例外により、`resolution.complete: true`、`unresolvedStrongRelations`は0）、`documents`は`web::REQ-050`（役割`root`）と`platform::REQ-150`（役割`requirement`、`reachedBy`は`requires:web::REQ-050`）、`crossWorkspaceEdges`は1件。`contextDigest`は参照計算の値で、`platform::REQ-150`の`strongRelations`は空（参照先を解決できない関係は含めない。正規化仕様 §3）。宣言は`frontmatter.relations.requires`に残る。修正前のCoreでも通る |
| `MULTI-050-05` | `MULTI-050-01`と同じ形で、状態`open`のTASKの`requires`が`platform::TASK-060`→`api::TASK-160`→`platform::TASK-061`→`web::TASK-260`→`platform::TASK-060`と連なる（`.`で実行） | context TASK-060 --purpose interpret | failed／1 | 3つのワークスペースをまたぐ循環も、すべての辺を報告する。`CTX-CYCLE-001`が4件（`api`の`TASK-160.md`、`platform`の`TASK-060.md`、`TASK-061.md`、`web`の`TASK-260.md`の順）。ほかは`MULTI-050-01`と同じ。修正前のCoreは`platform`の辺しか返さない |
| `MULTI-050-06` | `MULTI-050-01`と同じ形で、`platform`のREQ-001は関係なし。`api`のREQ-170とREQ-171が互いを`requires`する（どちらも閉包に入らない）（`.`で実行） | context REQ-001 --purpose interpret --detail compact | passed／0 | 対照: 他のメンバーの循環が閉包の外にあれば報告しない（§6.3、`MULTI-038-01`の他のメンバー版）。診断は0件、`documents`は`platform::REQ-001`の1件で、到達ワークスペースは`platform`だけ。`contextDigest`は参照計算の値。修正前のCoreでも通る |
| `MULTI-050-07` | `MULTI-050-04`と同じ形で、`platform`のREQ-150が存在しない`REQ-999`と、存在しない`api::REQ-404`を`requires`する（`apps/web`で実行） | context REQ-050 --purpose interpret --detail compact | passed／0 | 対照: 参照先を解決できない横断のエッジは収録しない（複合ワークスペース仕様 §6、§6.3が検査しないとする他のワークスペースの文書の参照切れ）。`platform::REQ-150 → api::REQ-404`はルートからメンバーへの向きでもあるが、参照先が存在しないので向きの診断にもならない（同 §4.2の順位）。診断は0件、`unresolvedStrongRelations`は0、`resolution.complete: true`（`context` §3の例外）。`crossWorkspaceEdges`は`web::REQ-050 → platform::REQ-150`の1件だけ。`contextDigest`の材料も同じ扱いで（正規化仕様 §3.2）、`platform::REQ-150`の`strongRelations`は空。修正前のCoreでも通る |
| `MULTI-051-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。どちらもコマンド`t`（`/bin/true`と`{tests}`）を持ち、`platform`の`REQ-001`（テスト`tests/test_platform.py`）と`web`の`REQ-101`（テスト`tests/test_web.py`、`apps/web`の配下）がテストを宣言する。`platform`の`cwd`が`apps/web`（メンバーのルートの配下）、`web`の`cwd`は`.`（`.`で実行） | verify --all-workspaces | failed／1 | ルートワークスペースの`cwd`は、実パスがメンバーのルートの配下なら所有領域の外（複合ワークスペース仕様 §5.1）。`platform`の`diagnostics`に`SPEC-MULTI-OWNERSHIP-001`（`MULTI-OWNERSHIP-CWD`、`error`／`failed`、summary「パスapps/webがワークスペースplatformの所有領域の外です」、`source`は`{kind: file, workspaceId: platform, path: .spec/bitz.yaml, key: verify.commands.t.cwd}`）を1件だけ置く（`skip-binding`は所有ワークスペースへ置く。`verify` §6）。`platform`は`failed`で、`platform::REQ-001`は`blocked`・`bindingRefs: []`・`contextDigest`あり・`commands`は空。`web`は`passed`で、独立したテスト割当て`web::t`を実行する。最上位の`diagnostics`は空。`cwd`の違反とテストが`cwd`の配下にないことが重なるが、`cwd`が前提なので`cwd`の1件だけを返す |
| `MULTI-051-02` | `MULTI-051-01`と同じ形で、`platform`の`cwd`がシンボリックリンク`lk`（`lk -> apps/web`）（`.`で実行） | verify platform::REQ-001 | blocked／2 | 末端がシンボリックリンクの`cwd`は、リンク先がメンバーのルートの配下でも、辿らず、ディレクトリとして存在しない。単独の`verify`はワークスペースの配列を持たないので、`VERIFY-CWD-UNAVAILABLE`（`SPEC-VERIFY-BLOCKED-001`、`blocked`、summary「コマンドの作業ディレクトリが利用できません」、`source`は`{file, platform, .spec/bitz.yaml, verify.commands.t.cwd}`）を最上位の`diagnostics`に1件置く。`workspace`は`{platform, .}`、`platform::REQ-001`は`blocked`、`commands`は空。2026-11-15に`failed`の`SPEC-MULTI-OWNERSHIP-001`から訂正した（ADR-051）。修正前のCoreは`failed`／1 |
| `MULTI-051-03` | `MULTI-051-01`と同じ形で、`platform`の`cwd`は`.`、`web`の`cwd`がシンボリックリンク`esc`（`apps/web/esc -> ../..`）（`.`で実行） | verify --all-workspaces | blocked／2 | メンバーの`cwd`も、リンクを辿らず、ディレクトリとして存在しない。`web`の`diagnostics`に`VERIFY-CWD-UNAVAILABLE`（`SPEC-VERIFY-BLOCKED-001`、summary「コマンドの作業ディレクトリが利用できません」、`source.workspaceId`は`web`）を1件置き、`web`は`blocked`、`web::REQ-101`は`blocked`。`platform`のテスト割当て`platform::t`は独立しているので実行して`passed`。最上位の`diagnostics`は空。最上位の状態は最悪値の`blocked`。同上の訂正（`failed`から）。修正前のCoreは`failed`／1 |
| `MULTI-051-04` | `MULTI-051-03`と同じ入力（`.`で実行） | verify --workspace web web::REQ-101 | blocked／2 | 単独の`verify`。`workspace`は`{web, apps/web}`。`VERIFY-CWD-UNAVAILABLE`を最上位の`diagnostics`に1件置き、`web::REQ-101`は`blocked`、`commands`は空。同上の訂正。修正前のCoreは`failed`／1 |
| `MULTI-051-05` | `MULTI-051-01`と同じ形で、`platform`の`cwd`が絶対パス`"/tmp"`（字句の違反）、`web`の`cwd`は`.`（`.`で実行） | verify --all-workspaces | error／3 | 字句の違反は設定の検査で止める全体事前検査の停止。`SPEC-CONFIG-SCHEMA-001`（summary「作業ディレクトリのパスの形式が不正です」、`source`は`{kind: file, workspaceId: null, path: .spec/bitz.yaml, key: verify.commands.t.cwd}`）の1件だけ。`multiWorkspace`は`{id: null, path: .}`（ルートの設定の型・構文などで有効な同一性を構成できないとき。複合ワークスペース仕様 §9）、`workspaces`は空、`revision`は`{commit, dirty: false}` |
| `MULTI-051-06` | `MULTI-051-01`と同じ形で、`platform`と`web`の`cwd`がどちらも`tests`（対照）（`.`で実行） | verify --all-workspaces | passed／0 | 診断は0件。`platform::t`と`web::t`をどちらも実行し、`commands[].cwd`は`tests`、`argv`はテストのパスを`cwd`からの相対で展開した値 |
| `MULTI-051-07` | `MULTI-051-01`と同じ形で、`platform`の`cwd`は`.`、`web`の`cwd`が`ext/sub`（`apps/web/ext -> real`、`apps/web/real/sub/keep.txt`が実在する）（`.`で実行） | verify --all-workspaces | blocked／2 | 途中のセグメントがシンボリックリンクの`cwd`は、リンク先がメンバーの中に実在するディレクトリでも、辿らず、ディレクトリとして存在しない。結果の形は`MULTI-051-03`と同じ（`web`の`diagnostics`に`VERIFY-CWD-UNAVAILABLE`の1件、`platform::t`は実行して`passed`）。修正前のCoreは、`cwd`の実パスの包含を通し、`VERIFY-TEST-OUTSIDE-CWD`（`source`は`web`の`REQ-101`の`tests[0].path`）を返す |
| `MULTI-052-01` | ルート`zeta`（`.`）、メンバー`beta`（`apps/beta`）、`alpha`（`apps/alpha`）をこの順でカタログに宣言する。ルートの`REQ-001`（AC-01、AC-02）はコマンド`b`（`tests/b.py`が`REQ-001:AC-02`、`REQ-001:AC-01`を`covers`）と`a`（`tests/a.py`が`REQ-001:AC-02`を`covers`）を宣言する。ルートの`REQ-002`（AC-01）は`beta`の`TECH-001`（規範文なし、コマンド`t`）が、`REQ-001:AC-01`は`alpha`の`TECH-001`（同）が`refines`し、それぞれ`covers`する。各ワークスペースのコマンドは、各ワークスペースのルートの`seq.sh`を`/bin/sh`で起動し、共有の連番ファイル（`TMPDIR`の下）の連番を`<ワークスペース>::<コマンド名> <連番>`として標準出力へ出力し、最後のコマンドが連番ファイルを削除する。すべてコミットする（`.`で実行） | verify --all-workspaces | passed／0 | 実行の順は、ルート`zeta`を先頭に、コマンド名の辞書順で`zeta::a`、`zeta::b`、その後のメンバーをワークスペースIDの辞書順で`alpha::t`、`beta::t`である（`verify` §4の6.・§10）。`commands[].stdoutExcerpt`の連番が1〜4でこの順を固定する。`workspaces`は`zeta`、`alpha`、`beta`の順。連番ファイルは最後に消えるので、実行の前後の状態は同じ。修正前のCoreは`(ワークスペースID, コマンド名)`の素の辞書順で実行し、`alpha::t`、`beta::t`、`zeta::a`、`zeta::b`の順になる |
| `MULTI-052-02` | ルート`zeta`（`.`）、メンバー`beta`、`alpha`（この順で宣言）。ルートの`REQ-001`（AC-01、AC-02）はコマンド`b`、`a`を宣言し、`alpha`の`TECH-001`が`REQ-001:AC-01`を、`beta`の`TECH-001`が`REQ-001:AC-02`を`refines`して、それぞれコマンド`t`で`covers`する。コマンドは`MULTI-052-01`と同じく連番を出力する（`.`で実行） | verify REQ-001 | passed／0 | 単独の`verify`も、`commands[]`をテスト割当ての実行の順（`zeta::a`、`zeta::b`、`alpha::t`、`beta::t`）に並べ、実行も同じ順（単独の操作でも§10と同じワークスペースの処理順。§4の6.・§8）。`targetResults[].bindingRefs`は重複なし辞書順の`alpha::t`、`beta::t`、`zeta::a`、`zeta::b`で、`commands[]`の並びとは別である。`statements`は`zeta::REQ-001:AC-01`、`zeta::REQ-001:AC-02`。修正前のCoreは`alpha::t`が先頭になる |
| `MULTI-052-03` | ルート`zeta`（`.`）、メンバー`beta`、`alpha`（この順で宣言）。`beta`の状態`open`のTASK-201が、ルートの`REQ-201`（AC-01、コマンド`a`のテスト対応あり）の`zeta::REQ-201:AC-01`を`addresses`する。`alpha`の`TECH-100`と`beta`の`TECH-300`（どちらも規範文なし、コマンド`t`）が`zeta::REQ-201:AC-01`を`refines`し`covers`する。コマンドは連番を出力する（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、ルートと別のメンバーがメンバーの規範文を具体化する形を、メンバーのTASKがルートの規範文を`addresses`する形に改めた） | verify --workspace beta beta::TASK-201 | passed／0 | 起点のワークスペースを先頭にしない。`commands[]`と実行は、ルートを先頭に`zeta::a`、`alpha::t`、`beta::t`の順（`beta`は起点だが最後）。`workspace`は`{beta, apps/beta}`、`statements`は`zeta::REQ-201:AC-01`、`bindingRefs`は辞書順の`alpha::t`、`beta::t`、`zeta::a`。修正前のCoreは`alpha::t`、`beta::t`、`zeta::a`の順になる |
| `MULTI-052-04` | ルート`alpha`（`.`）、メンバー`zeta`（`apps/zeta`）。ルートの`TECH-900`（規範文`C-01`）を、`zeta`の`TECH-100`（規範文`C-01`）が直接`refines`する。テスト割当てを持つワークスペースはメンバーだけで、コマンド`a`のテスト対応を辞書順の逆の宣言で2件持つ: `TECH-100`の`tests/z2.py`が`covers: [TECH-100:C-01, alpha::TECH-900:C-01]`、`tests/z1.py`が`covers: [alpha::TECH-900:C-01]`（別のワークスペースの規範文を`covers`できるのは、宣言する文書がメンバーの文書で、規範文がルートワークスペースのものであり、その規範文またはそれを所有する文書を直接`refines`する場合に限る。関係・トレースモデル §9）。コマンドは連番を出力する（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて、ルートとメンバーのIDを入れ替えた） | verify --workspace alpha alpha::TECH-900 | passed／0 | 対照: `commands[]`は`zeta::a`の1件。`tests`は`tests/z1.py`、`tests/z2.py`、`covers`は修飾IDの辞書順の`alpha::TECH-900:C-01`、`zeta::TECH-100:C-01`（宣言の順ではない。修飾しないIDで整列すると`TECH-100:C-01`が先になり順が変わる。`verify` §8）。`statements`も同じ順。`workspace`は`{alpha, .}`。修正の前後で同じ |
| `MULTI-052-05` | `MULTI-052-01`と同じ形で、ルートのIDが`aaa`、メンバーが`ccc`、`bbb`（この順で宣言）。`bbb`の`TECH-001`が`REQ-001:AC-01`を、`ccc`の`TECH-001`が`REQ-002:AC-01`を`refines`する（`.`で実行） | verify --all-workspaces | passed／0 | 対照: ルートのIDが辞書順で最初なら、実行の順は`aaa::a`、`aaa::b`、`bbb::t`、`ccc::t`（連番1〜4）。修正前のCoreも同じ順になる |
| `MULTI-052-06` | `MULTI-052-01`と同じ形で、ルートのIDが`mid`、メンバーが`zeta`、`alpha`（この順で宣言）。`alpha`の`TECH-001`が`REQ-001:AC-01`を、`zeta`の`TECH-001`が`REQ-002:AC-01`を`refines`する（`.`で実行） | verify --all-workspaces | passed／0 | ルートのIDが辞書順でメンバーの間にあっても、ルートが先頭: 実行の順は`mid::a`、`mid::b`、`alpha::t`、`zeta::t`（連番1〜4）。`workspaces`は`mid`、`alpha`、`zeta`の順。修正前のCoreは`alpha::t`、`mid::a`、`mid::b`、`zeta::t`の順になる |
| `MULTI-053-01` | ルート`platform`（`.`、`workspace.id: platform`を明示）、メンバー`web`（`apps/web`）、`api`（`services/api`）、`cli`（`apps/cli`）をこの順でカタログに宣言する。どのワークスペースも`REQ-001`（`approved`、規範文`AC-01`）を1件持つ。`platform`の設定は未知の標準キー`futureOption`、`web`の設定は予約キー`profiles`、`api`の設定は先頭にBOMを持ち、`cli`は警告の原因を持たない（`.`で実行） | check --all-workspaces --base HEAD | passed_with_warnings／0 | 設定の警告の4つの条件（`INPUT-BOM-CONFIG`、`CONFIG-SCHEMA-MINOR-NEWER`、`CONFIG-KEY-PROFILES`、`CONFIG-KEY-UNKNOWN`）の返しうる操作は`all`なので、全体操作は各ワークスペースの設定の警告を、そのワークスペースの`diagnostics`へ置く（結果・診断・終了コード §2）。`platform`に`SPEC-CONFIG-UNKNOWN-001`（summary「未知の設定キーです」、`key`は`futureOption`）、`web`に`SPEC-CONFIG-UNKNOWN-001`（summary「設定キーprofilesはCore 1.0では使用しません」、`key`は`profiles`）、`api`に`SPEC-INPUT-BOM-001`（summary「設定ファイル先頭のBOMを除いて解析を続行します」、`key`なし）を1件ずつ置く。最上位の`diagnostics`は空で、警告を複製しない。3つのワークスペースと全体は`passed_with_warnings`、警告のない`cli`は`passed`。`workspaces`は`platform`、`api`、`cli`、`web`の順。修正前のCoreは1件も返さず、全体は`passed` |
| `MULTI-053-02` | `MULTI-053-01`と同じ入力（`.`で実行） | verify --all-workspaces | passed_with_warnings／0 | `MULTI-053-01`の`verify`版。置き場所、診断、状態は同じ。どのワークスペースの`REQ-001`の検証対象も`passed`で、コマンド`t`を所有ワークスペースの`commands[]`に1件ずつ置く。`contextDigest`はBOMを含まない設定の値で決まる（BOMは除いて解析を続ける）。修正前のCoreは1件も返さず、全体は`passed` |
| `MULTI-053-03` | `MULTI-053-01`と同じ入力（`.`で実行） | doctor --all-workspaces | passed_with_warnings／0 | 対照: `doctor`の全体操作は同じ警告を、同じ置き場所に返す。最上位の`checks[]`は`core`、`git`、`catalog`がすべて`passed`で、最上位の`diagnostics`は空。警告を持つワークスペースの検査項目`config`は`warning`、警告のない`cli`は`passed`（`doctor`仕様 §3の検査5）。修正前のCoreも通る |
| `MULTI-053-04` | ルート`platform`（`.`）は警告なし。メンバー`web`（`apps/web`）の設定が先頭にBOMと予約キー`profiles`を持ち、`.spec/aaa.txt`と`.spec/notes.txt`（未知のファイル）を置く（`.`で実行） | check --all-workspaces --base HEAD | passed_with_warnings／0 | 設定の警告と文書の診断が同じワークスペースに並ぶときは、結果・診断・終了コード §7の順序（発生元のワークスペースID、`path`、`line`、`column`、`code`、`specRefs`の辞書順）に従う。`web`の`diagnostics`は、`.spec/aaa.txt`の`SPEC-WORKSPACE-UNKNOWN-001`、`.spec/bitz.yaml`の`SPEC-CONFIG-UNKNOWN-001`（`profiles`）、同じ`.spec/bitz.yaml`の`SPEC-INPUT-BOM-001`（`code`の辞書順）、`.spec/notes.txt`の`SPEC-WORKSPACE-UNKNOWN-001`の4件。最上位は空。修正前のCoreは設定の警告を返さず、`.spec/aaa.txt`と`.spec/notes.txt`の2件だけ |
| `MULTI-053-05` | ルート`platform`（`.`）は`REQ-001`を持つ。メンバー`web`（`apps/web`）の設定が先頭にBOMと予約キー`profiles`を持ち、仕様文書とコマンドを持たない（検証対象が0件）（`.`で実行） | verify --all-workspaces | passed_with_warnings／0 | 全体の対象は1件以上なので`blocked`にならず、`web`の対象0件は警告`SPEC-VERIFY-BLOCKED-002`（`VERIFY-MEMBER-TARGETS-EMPTY`、summary「検証対象がありません」、`source`は`.spec/bitz.yaml`でキーなし）になる。設定の警告と同じ発生元（`.spec/bitz.yaml`）なので、`code`の辞書順に`SPEC-CONFIG-UNKNOWN-001`（`profiles`）、`SPEC-INPUT-BOM-001`、`SPEC-VERIFY-BLOCKED-002`の3件を並べる（§7）。`platform`の検証対象は`passed`、全体は`passed_with_warnings`。修正前のCoreは`SPEC-VERIFY-BLOCKED-002`の1件だけ |
| `MULTI-053-06` | ルート`platform`（`.`）は警告なし。メンバー`web`（`apps/web`）の設定が先頭にBOMを持つ。メンバー`api`（`services/api`）の設定が未知の標準キー`futureOption`を持ち、`REQ-001`が存在しない`REQ-999`を`requires`する（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 設定の警告は、ほかのワークスペースの失敗に隠れない。`api`の`diagnostics`は、`.spec/bitz.yaml`の`SPEC-CONFIG-UNKNOWN-001`（`futureOption`）、`.spec/requirements/REQ-001.md`の`SPEC-RELATION-MISSING-001`（`evidence`は`REQ-999`）の順で、`api`は`failed`。`web`は`SPEC-INPUT-BOM-001`を1件置き`passed_with_warnings`、`platform`は`passed`。最悪値の集約で全体は`failed`、終了コードは1。最上位は空。修正前のCoreは`api`の警告と`web`の警告を返さず、`web`は`passed` |
| `MULTI-054-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）をこの順で宣言する。`platform`の`REQ-001`、`web`の`REQ-101`、`api`の`REQ-201`はいずれも`approved`で規範文`AC-01`を1件持ち、`REQ-101`だけがテスト対応（コマンド`t`）を持つ。`REQ-101`が`platform::REQ-001`を`requires`し、`api::REQ-201`（存在する）と`platform::REQ-099`（存在しない）を`related`する（`.`で実行） | context web::REQ-101 --purpose verify --detail compact | passed_with_warnings／0 | 横断の`related`の参照切れも警告にする。診断は`SPEC-RELATION-ADVISORY-MISSING-001`（`warning`）の1件だけで、`source`は`{file, web, .spec/requirements/REQ-101.md, relations.related}`、`evidence`は宣言どおりの`platform::REQ-099`。解決できる横断の`related`（`api::REQ-201`）は`related`が閉包を増やさないので、閉包にも`resolution.crossWorkspaceEdges`にも入らない。`crossWorkspaceEdges`は同じ文書の横断の`requires`（`web::REQ-101`から`platform::REQ-001`）の1件だけ。閉包は`web::REQ-101`と`platform::REQ-001`の2文書、`resolution.workspaces`は`web`、`platform`。`contextDigest`は2系統の参照計算で導く（材料の`crossWorkspaceEdges`は`requires`の1件だけ）。修正前のCoreは警告を返さず`passed` |
| `MULTI-054-02` | `MULTI-054-01`と同じ入力（`.`で実行） | verify web::REQ-101 | passed_with_warnings／0 | 警告は検証対象`web::REQ-101`の`diagnostics`に1件置き、最上位とワークスペースの`diagnostics`は空。検証対象の状態は`passed_with_warnings`、`bindingRefs`は`web::t`で、コマンド`t`は通る。全体の状態も`passed_with_warnings`。修正前のCoreは検証対象の`diagnostics`が空で、全体は`passed` |
| `MULTI-054-03` | `MULTI-054-01`と同じ入力。ただし`REQ-101`は存在しない`platform::REQ-099`を`related`しない（`api::REQ-201`だけを`related`する）（`.`で実行） | context web::REQ-101 --purpose verify --detail compact | passed／0 | 対照: 解決できる横断の`related`は、横断のエッジに収録しない。同じ文書の横断の`requires`は収録する（`crossWorkspaceEdges`は`requires`の1件だけ）。診断は0件。修正前のCoreも通る |
| `MULTI-054-04` | `MULTI-054-01`と同じ入力。ただし`REQ-101`の`requires`に存在しない`platform::REQ-098`も宣言する（`.`で実行） | context web::REQ-101 --purpose verify --detail compact | failed／1 | 強い関係の参照切れで失敗する結果にも、横断の`related`の警告を並べる。診断は2件で、同じ`path`では`code`の辞書順なので`SPEC-RELATION-ADVISORY-MISSING-001`（`evidence`は`platform::REQ-099`）、`SPEC-RELATION-MISSING-001`（`platform::REQ-098`）の順。`contextDigest`は`null`、`complete: false`、`unresolvedStrongRelations`は1、`documents`と`crossWorkspaceEdges`は空、`resolution.workspaces`は`web`の1件（`MULTI-038-08`と同じ形）。修正前のCoreは`SPEC-RELATION-MISSING-001`の1件だけ |
| `MULTI-055-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`platform`の`REQ-001`（`approved`、`MUST`1件`AC-01`、コマンド`p`のテスト対応）を、`web`の`TECH-010`（`approved`、`MUST`1件`C-01`、コマンド`t`のテスト対応）が`refines: [platform::REQ-001]`（修飾した文書ID）で具体化する（`.`で実行） | context platform::REQ-001 --purpose verify --detail compact | passed／0 | 他のワークスペースの文書が起点の文書を修飾した文書IDで`refines`する場合も、その規範文を対象規範文に含める。制約台帳とカバレッジは`platform::REQ-001:AC-01`（役割`root`）、`web::TECH-010:C-01`（役割`refinement`）の2件、`tested`は2件、`untested`は空。`crossWorkspaceEdges`は`{refines, web::TECH-010, platform::REQ-001}`の1件、`resolution.workspaces`は`platform`、`web`。診断は0件。`contextDigest`は2系統の参照計算で導く。修正前のCoreは制約台帳とカバレッジが`platform::REQ-001:AC-01`の1件だけ |
| `MULTI-055-02` | `MULTI-055-01`と同じ入力。ただし`web`の`TECH-010`はテスト対応を持たない（`.`で実行） | verify platform::REQ-001 | blocked／2 | `statements`は`platform::REQ-001:AC-01`、`web::TECH-010:C-01`。`web::TECH-010:C-01`が未テストなので、`CTX-COVERAGE-TEST-001`（`blocked`、summary「対象規範文MUST web::TECH-010:C-01にテスト対応がありません」、`source`は`{file, web, .spec/technical/TECH-010.md}`）の1件を検証対象の`diagnostics`に置く。`bindingRefs`と`commands`は空。`workspace`は`platform`。修正前のCoreは`statements`が1件だけで`passed`／0 |
| `MULTI-055-03` | `MULTI-055-02`と同じ入力（`.`で実行） | verify platform::REQ-001:AC-01 | passed／0 | 対照: 規範文を起点にした場合は、文書IDで`refines`する`web::TECH-010`の規範文を含めない。`statements`は`platform::REQ-001:AC-01`だけで、コマンド`platform::p`が1回通る。修正前のCoreも通る |
| `MULTI-055-04` | `MULTI-055-01`と同じ入力（`.`で実行） | verify platform::REQ-001 | passed／0 | `statements`は2件。ルートのテスト割当てを先頭に、`commands[]`と`bindingRefs`は`platform::p`、`web::t`の順。`web::t`の`covers`は`web::TECH-010:C-01`。修正前のCoreは`statements`が1件で、`web::t`を実行しない |
| `MULTI-056-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`platform`の`REQ-001`（`approved`）、`web`の`REQ-001`（`draft`。作業ツリーで本文の意図を変更する）、`TECH-010`（`approved`、`refines: [web::REQ-001:AC-01]`。自ワークスペースを修飾した参照）、`TECH-011`（`approved`、`refines: [REQ-001:AC-01]`。非修飾の参照）。TECHは規範文を持たない（`.`で実行） | check --all-workspaces --base HEAD | passed_with_warnings／0 | 複合ワークスペース内の診断の`summary`は、作業ワークスペースの文書IDも修飾する（複合ワークスペース仕様 §4）。自ワークスペースを修飾した参照は非修飾形式と同じ文書を指すので、2つの依存元とも警告する。`web`の`diagnostics`は`SPEC-IMPACT-OUTDATED-001`の2件で、`path`の辞書順に`TECH-010`（`key`は`relations.refines`、summary「web::TECH-010が強く依存するweb::REQ-001が変更されています。再確認してください」）、`TECH-011`（同じ文型で`web::TECH-011`）。`platform`は診断なしで`passed`（件数は1文書・1規範文）、`web`は`passed_with_warnings`（3文書・1規範文）、最上位の`diagnostics`は空。`revision.dirty`は`true`。修正前のCoreは`TECH-010`を見落とし（照合しない）、`TECH-011`のsummaryも非修飾 |
| `MULTI-056-02` | `MULTI-056-01`と同じ入力。ただし`TECH-011`を置かない（`.`で実行） | check --all-workspaces --base HEAD | passed_with_warnings／0 | 依存元が自ワークスペースを修飾した参照の`TECH-010`だけでも警告する。`web`の`diagnostics`は`TECH-010`の1件（summaryは`MULTI-056-01`と同じ）。`web`は2文書・1規範文。修正前のCoreは照合せず、診断なしで`passed`／0 |
| `MULTI-056-03` | `MULTI-056-01`と同じ入力（`.`で実行） | check --workspace web --full --base HEAD | passed_with_warnings／0 | 単独の操作も同じsummaryを返す。結果は単独の操作の形で、`workspace`は`{web, apps/web}`、`scope`は`full`、`checkedDocumentCount`は3、`checkedStatementCount`は1。診断は`MULTI-056-01`の`web`と同じ2件。修正前のCoreは件数と対象は同じで、summaryが非修飾（`TECH-010が強く依存するREQ-001が…`） |
| `MULTI-056-04` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`platform`は`REQ-003`（`approved`）を持つ。`web`の`REQ-003-a.md`と`REQ-003-b.md`が同じ文書ID`REQ-003`（`approved`。規範文のラベルは`AC-01`と`AC-02`で、規範文IDは重ならない）を定義する（コミット済み、`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 文書IDの重複のsummaryは、作業ワークスペースの文書IDも修飾する。`web`の`diagnostics`は`SPEC-ID-DUPLICATE-001`の1件（`source`は`apps/web`の`.spec/requirements/REQ-003-a.md`、`key`は`id`、summary「文書ID web::REQ-003が重複しています」）。重複した2つのファイルはどちらも完全検査の文書に数えない（`SINGLE-015`と同じ）ので、`web`は`failed`（0文書・0規範文）、`platform`は`passed`（1文書・1規範文）。全体は`failed`で、`revision.dirty`は`false`。修正前のCoreはsummaryが「文書ID REQ-003が重複しています」 |
| `MULTI-056-05` | `MULTI-056-04`と同じ入力（`.`で実行） | check --workspace web --full --base HEAD | failed／1 | 単独の操作も同じsummaryを返す。単独の操作の形（`workspace`は`{web, apps/web}`、`scope`は`full`、`checkedDocumentCount`と`checkedStatementCount`は0）で、診断は`MULTI-056-04`の`web`と同じ1件。修正前のCoreはsummaryが非修飾。単一ワークスペースの対照は`SINGLE-015`（`文書ID TECH-001が重複しています`）と`SINGLE-033`（影響の候補のsummaryが修飾しない形）が固定している |
| `MULTI-057-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`web`の設定の`language`が整数`42`（型の不正。`SINGLE-004-01`と同じ値）。ほかの設定は正しい（`.`で実行） | check --all-workspaces --base HEAD | error／3 | メンバーの設定の型の不正で止まる全体事前検査の停止。診断は`SPEC-CONFIG-SCHEMA-001`（`error`／`error`、summary「設定キーlanguageは文字列で指定してください」）の1件で、`source`は`{kind: file, workspaceId: null, path: apps/web/.spec/bitz.yaml, key: language}`。メンバーのIDを構成できないので`workspaceId`は`null`、`path`はどのメンバーの設定かが分かるよう複合ワークスペースのルートからの相対パス（結果・診断・終了コード §5、確認事項C72）。`key`は保つ。`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列。修正前のCoreは`source.path`を`.spec/bitz.yaml`にし、ルートの設定の診断と区別できない |
| `MULTI-057-02` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`web`の設定のYAMLの構文が不正（閉じられていないフロー配列`workspace: [`）。ほかの設定は正しい（`apps/web`で実行） | check --full --base HEAD | error／3 | メンバーの中の単独の操作も、全体事前検査の診断だけを返す（複合ワークスペース仕様 §7）。診断は`SPEC-CONFIG-SCHEMA-001`（summary「設定YAMLの構文が不正です」）の1件で、`source`は`{kind: file, workspaceId: null, path: apps/web/.spec/bitz.yaml}`（`key`なし）。`workspace`は`{id: null, path: apps/web}`（設定を読めないので同一性を構成できない）、`scope`は`full`、`checkedDocumentCount`と`checkedStatementCount`は0。修正前のCoreは`source.path`を`.spec/bitz.yaml`にする |
| `MULTI-057-03` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`web`の設定に、UTF-8として復号できないバイト（コメント行の中の`0xFF`）がある。ほかの設定は正しい（`.`で実行） | doctor --all-workspaces | failed／1 | メンバーの設定の文字コードの不正で止まる全体事前検査の停止。診断は`SPEC-INPUT-READ-001`（`INPUT-UTF8-CONFIG`、`error`／`failed`、summary「設定ファイルをUTF-8として復号できません」）の1件で、`source`は`{kind: file, workspaceId: null, path: apps/web/.spec/bitz.yaml}`。`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列、`checks[]`は`core`・`git`（ともに`passed`）と、全体事前検査の状態と同じ`failed`の`catalog`（`MULTI-007-01`の慣例。`doctor` §3は定めない）。読取りの失敗（権限）は適合harnessが作れないので単体試験が固定する。修正前のCoreは`source.path`を`.spec/bitz.yaml`にする |
| `MULTI-057-04` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。ルートの設定の`schemaVersion`が`2.0`（Coreが対応するメジャーバージョンは1）。`web`の設定とREQ-001は正しい（`.`で実行） | check --all-workspaces --base HEAD | blocked／2 | 対照（確認事項C37）。ルートワークスペース自身のスキーマの非対応は`SPEC-MULTI-VERSION-001`ではなく、設定の読込みの診断`SPEC-CONFIG-SCHEMA-001`（`CONFIG-SCHEMA-MAJOR`、`error`／`blocked`、summary「未対応のスキーマのメジャーバージョンです」）の1件で、`source`は`{kind: file, workspaceId: platform, path: .spec/bitz.yaml, key: schemaVersion}`。ルートのIDは有効なので`workspaceId`と`multiWorkspace.id`は`platform`（`MULTI-043-14`は`workspace.id`を省略するので`null`）、`workspaces`は空配列。修正前のCoreも通る |
| `MULTI-057-05` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。ルートの設定の`earsAi`が`2.0`。`web`の設定とREQ-001は正しい（`apps/web`で実行） | doctor --all-workspaces | blocked／2 | 対照（確認事項C37）。ルートワークスペース自身のEARS-AIの非対応は`doctor`の設定の診断`SPEC-DOCTOR-EARS-001`（`DOCTOR-EARS-VERSION`、`error`／`blocked`、summary「未対応のEARS-AIのメジャーバージョンです」、`suggestedAction`は「設定キーearsAiをCoreが対応するメジャーバージョン1に合わせてください」）の1件で、`source`は`{kind: file, workspaceId: platform, path: .spec/bitz.yaml, key: earsAi}`。メンバーの中から実行しても、発生元はメンバーの設定ではなくルートの設定である。`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列、`checks[]`は`core`・`git`（ともに`passed`）と`blocked`の`catalog`。`MULTI-033`は同じ入力を`.`で実行する。修正前のCoreも通る |
| `MULTI-057-06` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）。`web`の設定の`earsAi`が`2.0`。ルートの設定とREQ-001は正しい（`.`で実行） | check --all-workspaces --base HEAD | blocked／2 | 対照（確認事項C37）。`SPEC-MULTI-VERSION-001`はメンバーの版の非対応にだけ使う（`error`／`blocked`、summary「メンバーの設定キーearsAiのメジャーバージョンが未対応です」）。診断は1件で、`source`はメンバーの設定ではなく、ルートの設定のカタログ`{kind: file, workspaceId: platform, path: .spec/bitz.yaml, key: multiWorkspace.members}`。`multiWorkspace`は`{id: platform, path: .}`、`workspaces`は空配列。修正前のCoreも通る |
| `MULTI-058-01` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定の`multiWorkspace.members`が空配列`[]`、ほかは正しい。Git不在（`PATH`は空）（リポジトリのルートで実行） | doctor all | failed／1 | 確認事項C50。`doctor`は設定の不適合とGitの不在を独立した原因とし、Gitの境界を確定できずに止まる場合も、ルートの設定の本文だけで判定できるカタログの不適合を並べて返し、`catalog`を`failed`とする（`doctor`仕様 §3）。診断は`SPEC-MULTI-GIT-001`（発生元は環境`git`）と`SPEC-MULTI-CONFIG-001`（`error`／`failed`、summary「設定キーmultiWorkspace.membersは1件以上指定してください」、発生元はルートの`.spec/bitz.yaml`のキー`multiWorkspace.members`、`workspaceId`は`platform`）の2件。並びは、IDを持たない環境の発生元が、ID`platform`のファイルの発生元より先（結果・診断・終了コード §7）。`checks[]`は`core`（`passed`）、`git`（`blocked`）、`catalog`（`failed`）。`multiWorkspace`は`{platform, .}`、`workspaces`は空配列。状態は最悪値の`failed`。修正前のCoreは`SPEC-MULTI-GIT-001`の1件だけの`blocked`／2を返し、カタログの不適合を隠した |
| `MULTI-058-02` | `MULTI-058-01`の`members`を2件の妥当な指定に戻し、ルートの設定の`multiWorkspace.exclude`に`../x`（`..`の要素を含む不正な除外のパス）を置く。Git不在（リポジトリのルートで実行） | doctor | failed／1 | 単独の`doctor`の全体事前検査も同じ（`doctor`仕様 §3）。診断は`SPEC-MULTI-GIT-001`と`SPEC-MULTI-CONFIG-001`（`error`／`failed`、summary「除外のパスの形式が不正です」、キー`multiWorkspace.exclude`、`workspaceId`は`platform`）の2件で、並びは`MULTI-058-01`と同じ。`checks[]`は`MULTI-058-01`と同じ。単独結果なので`workspace`は`{platform, .}`で、`multiWorkspace`と`workspaces`を持たない。修正前のCoreは`MULTI-058-01`と同じ差 |
| `MULTI-058-03` | `MULTI-058-01`の`members`を2件の妥当な指定に戻し、ルートの設定が`workspace.id`を省略する（`workspace`キーがない）。Git不在（リポジトリのルートで実行） | doctor all | failed／1 | ルートの`workspace.id`の省略もルートの設定の本文だけで判定できる（`doctor`仕様 §3）。診断は`SPEC-MULTI-CONFIG-001`（`error`／`failed`、summary「ルートワークスペースの設定キーworkspace.idがありません」、キー`workspace.id`、有効なルートのIDを構成できないので`workspaceId`は`null`）と`SPEC-MULTI-GIT-001`の2件。`workspaceId: null`のファイルの発生元の後に環境の発生元を置く（結果・診断・終了コード §7。`MULTI-040-03`と同じ）。`checks[]`は`MULTI-058-01`と同じ。`multiWorkspace`は`{null, .}`、`workspaces`は空配列。修正前のCoreは`MULTI-058-01`と同じ差 |
| `MULTI-058-04` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの設定は正しい。Git不在（リポジトリのルートで実行） | doctor all | blocked／2 | 対照: カタログが妥当なら、併記する不適合がない。診断は`SPEC-MULTI-GIT-001`の1件だけ。`checks[]`は`core`（`passed`）、`git`（`blocked`）の2件で、`catalog`を置かない。`multiWorkspace`は`{platform, .}`、`workspaces`は空配列。`MULTI-019`と同じ結果。修正前のCoreも通る |
| `MULTI-058-05` | `MULTI-058-04`と同じ入力に、`web`の設定の`workspace.id`をカタログと異なる`frontend`にし、カタログにない`tools/x`に設定を加える。Git不在（リポジトリのルートで実行） | doctor all | blocked／2 | 対照: メンバーの設定、メンバーのパス、未登録の設定など、ルートの候補の位置に依存する検査は行わない（`doctor`仕様 §3）。メンバーのIDの不一致（`SPEC-MULTI-MEMBER-001`）と未登録の設定（`SPEC-MULTI-UNREGISTERED-001`）を返さず、診断は`SPEC-MULTI-GIT-001`の1件だけ。`checks[]`と`multiWorkspace`は`MULTI-058-04`と同じ。修正前のCoreも通る |
| `MULTI-058-06` | `MULTI-058-01`と同じ入力（リポジトリのルートで実行） | check --all-workspaces | blocked／2 | 対照: `doctor`以外の操作は、Gitの境界を確定できずに止まる場合に`SPEC-MULTI-GIT-001`だけを返す（複合ワークスペース仕様 §3）。`SPEC-MULTI-CONFIG-001`を返さない。`multiWorkspace`は`{platform, .}`、`workspaces`は空配列、`revision`は`null`、`scope`は`all-workspaces`。レポートは作らない。修正前のCoreも通る |
| `MULTI-059-01` | ルート`zeta`（`.`）、メンバー`beta`（`apps/beta`）、`alpha`（`apps/alpha`）をこの順でカタログに宣言する。ルートの`REQ-001`（AC-01、AC-02。コマンド`p`が両方を`covers`）を、`alpha`の`TECH-001`が`REQ-001:AC-01`、`beta`の`TECH-001`が`REQ-001:AC-02`について`refines`する（どちらも規範文なし、コマンド`t`。`.`で実行） | verify --all-workspaces | passed／0 | 検証対象は3件。`zeta::REQ-001`の閉包は3文書で、メンバーの`TECH-001`を起点にした閉包は、自身と`zeta::REQ-001`だけで、同じ`REQ`を具体化する別のメンバーの文書を含まない（下方向の出発点は起点文書だけ。関係・トレースモデル §6.1の2.）。コンテキストのハッシュ値は、リテラルの参照計算Aと、直した参照計算Bの両方と一致する（実装の確認事項C91。Coreは修正前も通る） |
| `MULTI-059-02` | ルート`zeta`（`.`）、メンバー`beta`、`alpha`（この順で宣言）。ルートの`REQ-001`（AC-01、コマンド`p`）が`REQ-002`（AC-01）を`requires`し、`alpha`と`beta`の`TECH-001`が、どちらも`REQ-002:AC-01`を`refines`する（コマンド`t`。`.`で実行） | verify REQ-001 | passed／0 | 閉包は`zeta::REQ-001`と`zeta::REQ-002`だけ。`requires`で到達した`REQ-002`は逆参照の出発点にならず、それを`refines`するメンバーの`TECH-001`2件も、`alpha`と`beta`の設定とコマンドも、閉包とハッシュ値の材料に含まない。`commands[]`は`zeta::p`の1件だけ。`requires`を持つ構成は、閉包の外の文書が閉包内の文書を`requires`する辺を参照計算Bが拒否するため、全体の`verify`にせず単独の起点にする |
| `MULTI-059-03` | ルート`zeta`（`.`）、メンバー`alpha`（`apps/alpha`）。ルートの`REQ-001`（AC-01、コマンド`p`）が`REQ-002`を`requires`し、`alpha`の`TECH-001`（規範文`C-01`、コマンド`t`）が`REQ-001:AC-01`を`refines`する（`.`で実行） | verify --workspace alpha alpha::TECH-001 | passed／0 | 閉包は`alpha::TECH-001`と、その`refines`の参照先`zeta::REQ-001`、参照先が`requires`する`zeta::REQ-002`である（上方向の閉包。関係・トレースモデル §6.1、ADR-071）。ハッシュ値の材料のワークスペースは`alpha`、`zeta`の順で、`zeta`のコマンドは閉包の文書（`REQ-001`）が使う`p`だけである。2026-11-09にADR-071の閉包の書き直しに合わせて期待値を訂正した（ADR-051。ユーザーが承認済み。修正前は`zeta::REQ-002`を含めず、ハッシュ値が異なる） |
| `MULTI-060-01` | `MULTI-037-09`と同じ入力。`exclude: ["cases\tx"]`（タブを含む。除外のパスは実在しなくてよい）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 除外のパスの制御文字の違反（確認事項C102）。診断は`MULTI-037-09`と同じ（`SPEC-MULTI-CONFIG-001`の1件、summary「除外のパスの形式が不正です」）。修正前のCoreは除外を受理して`passed`／0（`workspaces`は3件） |
| `MULTI-060-02` | `MULTI-037-09`と同じ入力から`exclude`を除き、メンバー`web`のパスを`"apps/we\nb"`（改行を含む）にする。`web`の設定は置かない（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーのパスの制御文字の違反（確認事項C102）。診断は`SPEC-MULTI-PATH-001`の1件（summary「メンバーのパスの形式が不正です」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）で、形は`MULTI-037-16`と同じ（全体事前検査の停止。`workspaces`は空）。修正前のCoreはパスを受理し、メンバーの設定の不在（`SPEC-MULTI-MEMBER-001`、summary「メンバーの.spec/bitz.yamlがありません」） |
| `MULTI-061-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの領域に`tests/test_x.py`（通常のファイル）。`web`のREQ-101（`approved`、規範文`AC-01`）の`tests[0].path`が`ext/test_x.py`で、`apps/web/ext -> ../../tests`（ルートの領域へ解決）。`web`の設定にコマンド`default`を定義する（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 上位のディレクトリのシンボリックリンクは、リンク先が別のワークスペースの領域でも辿らず、存在しないパスと同じ。`web`の`diagnostics`に`SPEC-PATH-INVALID-001`（summary「テストのパスが存在しません」、`source`は`{file, web, .spec/requirements/REQ-101.md, tests[0].path}`）の1件を置く（N1）。`web`は`failed`（文書1件・規範文1件）、`platform`と`api`は`passed`。2026-11-15に`SPEC-MULTI-OWNERSHIP-001`から訂正した（ADR-051）。修正前のCoreは`SPEC-MULTI-OWNERSHIP-001` |
| `MULTI-061-02` | ルート`platform`、メンバー`web`、`api`。`apps/web/src/a.py`は通常のファイル。ルートのREQ-001の`implements: [apps/web/src/a.py]`（字句でメンバーの配下）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートワークスペースはメンバーの配下を所有しない（複合ワークスペース仕様 §5.1）。字句のパスで所有を判定する。`platform`の`diagnostics`に`SPEC-MULTI-OWNERSHIP-001`（summary「パスapps/web/src/a.pyがワークスペースplatformの所有領域の外です」、キー`implements`）の1件。変更なし。修正前のCoreも通る |
| `MULTI-061-03` | `MULTI-061-01`と同じ形で、`web`のREQ-101の`implements: [ext/a.py]`、`apps/web/ext -> real`、`apps/web/real/a.py`は通常のファイル（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 上位のディレクトリのシンボリックリンクは、リンク先がそのメンバーの中でも辿らない。`web`に`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」、キー`implements`）の1件。2026-11-15に`passed`（対照）から訂正した（ADR-051）。修正前のCoreは`passed`／0 |
| `MULTI-061-04` | `MULTI-061-01`と同じ形で、`web`のREQ-101の`implements: [ext/session.py]`、`apps/web/ext -> ../../services/api/src`（別のメンバー）、`services/api/src/session.py`は通常のファイル（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 別のメンバーを指す上位のディレクトリのシンボリックリンクも、辿らず存在しないパスと同じ。`web`に`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」、キー`implements`）の1件。`MULTI-008`は末端のシンボリックリンクで、これは上位のディレクトリ。2026-11-15に`SPEC-MULTI-OWNERSHIP-001`から訂正した（ADR-051）。修正前のCoreは`SPEC-MULTI-OWNERSHIP-001` |
| `MULTI-061-05` | `MULTI-061-01`と同じ形で、ルートのREQ-001の`implements: [lk/a.py]`、`lk -> apps/web/src`（ルートの領域から、メンバーの配下を指す）、`apps/web/src/a.py`は通常のファイル（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートの上位のディレクトリのシンボリックリンクも辿らない。`platform`に`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」、キー`implements`）の1件。同上の訂正（`SPEC-MULTI-OWNERSHIP-001`から）。修正前のCoreは`SPEC-MULTI-OWNERSHIP-001` |
| `MULTI-061-06` | `MULTI-061-01`と同じ形で、`web`のREQ-101の`implements: [ext/env]`、`apps/web/ext -> /usr/bin`（リポジトリの外）（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | リポジトリの外を指すシンボリックリンクも辿らない。`web`に`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」、キー`implements`）の1件。同上の訂正。修正前のCoreは`SPEC-MULTI-OWNERSHIP-001` |
| `MULTI-061-07` | `MULTI-061-01`と同じ形で、ルートのREQ-001の`tests[0].path`が`lib/test_x.py`、`lib -> shared`（ルートの領域の中）、`shared/test_x.py`は通常のファイル。ルートの設定にコマンド`default`を定義する（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートの領域の中を指すシンボリックリンクも辿らない。`platform`に`SPEC-PATH-INVALID-001`（summary「テストのパスが存在しません」、キー`tests[0].path`）の1件。2026-11-15に`passed`（対照）から訂正した（ADR-051）。修正前のCoreは`passed`／0 |
| `MULTI-062-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-101（`approved`、`MUST`1件）の`tests[0].path`が`tests/ok.py`（正しい）、`tests[1].path`が`ext/test_x.py`。`apps/web/ext -> ../../tests`（ルートの領域）。どちらも`AC-01`を`covers`する（`.`で実行） | verify web::REQ-101 | failed／1 | `web::REQ-101`は`failed`で、診断は`SPEC-PATH-INVALID-001`（summary「テストのパスが存在しません」、`source`は`{file, web, .spec/requirements/REQ-101.md, tests[1].path}`）の1件。上位のディレクトリのシンボリックリンクは辿らない。`bindingRefs`と`commands`は空。`workspace`は`web`。2026-11-15に`SPEC-MULTI-OWNERSHIP-001`から訂正した（ADR-051）。修正前のCoreは`SPEC-MULTI-OWNERSHIP-001` |
| `MULTI-062-02` | `MULTI-062-01`と同じ形で、`tests[1].path`が存在しない`tests/nope.py` | verify web::REQ-101 | failed／1 | 診断は`SPEC-PATH-INVALID-001`（summary「テストのパスが存在しません」、`source`は`{file, web, .spec/requirements/REQ-101.md, tests[1].path}`）の1件。修正前のCoreは`passed`／0 |
| `MULTI-062-03` | ルートのREQ-001（`MUST`1件）の`tests[0].path`が`tests/root.py`（正しい）、`tests[1].path`が`apps/web/t.py`（字句でメンバーの配下） | verify REQ-001 | failed／1 | ルートワークスペースはメンバーの配下を所有しない。`platform::REQ-001`は`failed`で、診断は`SPEC-MULTI-OWNERSHIP-001`（summary「パスapps/web/t.pyがワークスペースplatformの所有領域の外です」、`source`は`{file, platform, .spec/requirements/REQ-001.md, tests[1].path}`）の1件。修正前のCoreは`passed`／0 |
| `MULTI-062-04` | ルートのREQ-001（`MUST`1件、自身の`tests/root.py`が`covers`する）。`web::TECH-005`が`platform::REQ-001`を`refines`し、`web::TECH-010`が`TECH-005`だけを`refines`して`platform::REQ-001:AC-01`を`covers`する（横断で直接`refines`なし） | verify REQ-001 | failed／1 | `platform::REQ-001`は`failed`で、診断は`SPEC-TEST-COVERAGE-001`（`source`は`{file, web, .spec/technical/TECH-010.md, tests[0].covers}`、証拠`platform::REQ-001:AC-01`）の1件。別のワークスペースの規範文を`covers`できるのは、宣言する文書が、その規範文またはそれを所有する文書を直接`refines`する場合に限る（関係・トレースモデル §9）。`bindingRefs`と`commands`は空。修正前のCoreは`passed`／0 |
| `MULTI-062-05` | `MULTI-062-04`と同じ形で、`web::TECH-010`が`platform::REQ-001:AC-01`を直接`refines`する | verify REQ-001 | passed／0 | 対照: 直接`refines`していれば横断の`covers`は指定できる。`commands`は`platform::default`（`tests/root.py`）と`web::default`（`tests/web.py`）の2件。修正前のCoreも通る |
| `MULTI-062-06` | `web`のREQ-101は`tests[1].path`が存在しない`tests/nope.py`（`tests[0]`は正しい）、`api`のREQ-201は`tests[0].path`が正しい。ルートは文書を持たない（`.`で実行） | verify --all-workspaces | failed／1 | `workspaces`は`platform`（`passed_with_warnings`、`SPEC-VERIFY-BLOCKED-002`の警告）、`api`（`passed`）、`web`（`failed`）の順。`web::REQ-101`は`failed`で`SPEC-PATH-INVALID-001`の1件、`api::REQ-201`は`passed`で`api::default`を起動する（`commands`は`api`に1件）。`web`は`commands`を持たない。修正前のCoreは`passed_with_warnings`／0 |
| `MULTI-062-07` | `MULTI-062-05`の入力に、`web`のREQ-102（`approved`、`MUST`1件。`tests[0].path`が存在しない）を足す。REQ-001のどの検証対象も使わない | verify REQ-001 | passed／0 | 対照: 検証対象が使わないメンバーの文書のテスト対応は検査しない（`check`は検出する）。結果は`MULTI-062-05`と同じ。修正前のCoreも通る |
| `MULTI-063-01` | `MULTI-053-06`と同じ入力（`api`の設定の警告とREQ-001の強い関係の参照先の不在、`web`の設定のBOMの警告）。`--format`を省略する（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | text出力。要約行は`targets=3 diagnostics=3`（すべての`workspaces[].checkedDocumentCount`の和と、結果の木構造の診断の総数）で、JSONと一致する。診断の行は`api`の2件、`web`の1件の順。修正前のCoreは`targets=3 diagnostics=0`で診断の行を出さない |
| `MULTI-063-02` | `MULTI-039-02`と同じ入力（`platform`、`api`、`web`の検証対象のテスト割当ての欠落）。`--format`を省略する（`.`で実行） | verify --all-workspaces | blocked／2 | text出力。要約行は`targets=3 diagnostics=4`（すべての`workspaces[].targetResults.length`の和と、ワークスペースの診断と検証対象の診断の総数）。診断の行は、`platform`の検証対象の診断2件、`api`の検証対象の診断1件、`web`の検証対象の診断1件の順に、ワークスペースの処理順に続けて出す（2026-11-29に`MULTI-039-02`の入力を改めたので、`platform`のワークスペースの警告はなくなった。ワークスペースの診断を数えることは`MULTI-063-03`と`05`が固定する）。修正前のCoreは`targets=0 diagnostics=0` |
| `MULTI-063-03` | `MULTI-016`と同じ入力（全体で検証対象が0件）。`--format`を省略する（`.`で実行） | verify --all-workspaces | blocked／2 | text出力。要約行は`targets=0 diagnostics=4`。最上位の診断（`error`）を先に置き、続けて`platform`、`api`、`web`のワークスペースの診断（`warning`）を出す。診断を複製して件数を合わせない（JSONの木構造にある4件）。修正前のCoreは最上位の1件だけ（`diagnostics=1`） |
| `MULTI-063-04` | ルート`platform`のコマンドは自分へ`SIGTERM`を送るシェルスクリプト、`api`のコマンドは実行形式をOSが拒否するファイル、`web`のコマンドは`/bin/sleep 60`で`verify.timeoutSeconds`が1。各ワークスペースにREQを1件ずつ置き、自分のコマンドを使う（`.`で実行） | verify --all-workspaces | error／3 | 起動した後の診断（`SPEC-VERIFY-COMMAND-001`のシグナルと起動失敗、`SPEC-VERIFY-TIMEOUT-001`）は、テスト割当てを所有するワークスペース（`platform`、`api`、`web`）の`diagnostics`へ1件ずつ置き、最上位の`diagnostics`は空である（`verify` §6）。各ワークスペースと検証対象の状態は`error`。修正前のCoreは3件を最上位へ置き、ワークスペースの`diagnostics`は空 |
| `MULTI-063-05` | `MULTI-063-04`と同じ入力。`--format`を省略する | verify --all-workspaces | error／3 | text出力。要約行は`targets=3 diagnostics=3`。診断の行は、`platform`（シグナル）、`api`（起動失敗）、`web`（タイムアウト）のワークスペースの処理順に出す。いずれも発生元が`environment`なので先頭のフィールドは`command:::`で、`SPEC-VERIFY-COMMAND-001`、`SPEC-VERIFY-COMMAND-001`、`SPEC-VERIFY-TIMEOUT-001`。修正前のCoreは`targets=0 diagnostics=3`（診断は最上位の3件で、順は同じ） |
| `MULTI-063-06` | `MULTI-063-04`と同じ入力 | verify web::REQ-101 | error／3 | 対照: 複合ワークスペースの単独の操作は、起動した後の診断を最上位の`diagnostics`へ置く（`SPEC-VERIFY-TIMEOUT-001`、発生元`web::default`）。`workspaces`を持たない。修正前のCoreも通る |
| `MULTI-064-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`の`REQ-101`（`approved`、`MUST`1件、自身の`tests[0].path`が`tests/ok.py`）と、それを`refines`する`TECH-101`（`web`の閉包は2文書）。`web`の`context.maxDocuments: 1`、ルートは既定（`.`で実行） | verify web::REQ-101 | blocked／2 | `web::REQ-101`は`blocked`で、診断は`CTX-LIMIT-001`（文書数のsummary、`source`は`{file, web, .spec/requirements/REQ-101.md}`）の1件。`contextDigest`は`null`、`statements`と`bindingRefs`は空、`commands`は空。`workspace`は`web`。起点を所有するワークスペースの上限を使う。修正前のCoreは`passed`／0 |
| `MULTI-064-02` | `MULTI-064-01`と同じ文書で、ルートの`context.maxDocuments: 1`、`web`は既定 | verify web::REQ-101 | passed／0 | 対照: 起点を所有する`web`の上限（既定）で判定し、ルートの上限は使わない。`web::REQ-101`は`passed`、`bindingRefs`は`web::default`。`contextDigest`の`settings.context`は`web`の設定（20文書、128 KiB）。修正前のCoreも通る |
| `MULTI-064-03` | ルートのREQ-001（`MUST`1件、自身の`tests/root.py`が`covers`する）。`web::TECH-005`が`platform::REQ-001`を`refines`し、`web::TECH-010`が`platform::REQ-001:AC-01`を直接`refines`して`tests/web.py`が`covers`する（`MULTI-062-05`と同じ。閉包は3文書で、うち2文書は`web`が所有する）。ルートの`context.maxDocuments: 2`、`web`は既定 | verify REQ-001 | blocked／2 | `platform::REQ-001`は`blocked`で、診断は`CTX-LIMIT-001`（文書数のsummary、`source`は`{file, platform, .spec/requirements/REQ-001.md}`）の1件。他のワークスペースが所有する文書も閉包の文書数に数え、起点を所有するルートの上限で判定する。`workspace`は`platform`。修正前のCoreは`passed`／0 |
| `MULTI-064-04` | `MULTI-064-03`と同じ文書で、ルートの`context.maxDocuments: 3`（閉包は3文書で、上限ちょうど）、`web`の`context.maxDocuments: 1` | verify REQ-001 | passed／0 | 対照: 上限ちょうどは超えず、`web`の上限は使わない。`commands`は`platform::default`（`tests/root.py`）と`web::default`（`tests/web.py`）の2件（`MULTI-062-05`と同じ）。修正前のCoreも通る |
| `MULTI-064-05` | `web`のREQ-101とTECH-101（`web`の閉包は2文書、`web`の`context.maxDocuments: 1`）、`api`のREQ-201（`tests/ok.py`、閉包は1文書、`api`は既定）。ルートは文書を持たない（`.`で実行） | verify --all-workspaces | blocked／2 | `workspaces`は`platform`（`passed_with_warnings`、`SPEC-VERIFY-BLOCKED-002`の警告）、`api`（`passed`）、`web`（`blocked`）の順。`web::REQ-101`は`CTX-LIMIT-001`の1件で`blocked`、`api::REQ-201`は`passed`で`api::default`を起動する（`commands`は`api`に1件）。`web`は`commands`を持たない。最上位の`diagnostics`は空。修正前のCoreは`passed_with_warnings`／0 |
| `MULTI-064-06` | `MULTI-064-01`と同じ文書で、`TECH-101`が存在しない`ADR-099`を`related`する | verify web::REQ-101 | blocked／2 | 診断は`CTX-LIMIT-001`の1件だけで、`SPEC-RELATION-ADVISORY-MISSING-001`の警告を加えない。修正前のCoreは`passed_with_warnings`／0 |
| `MULTI-065-01` | ルート`platform`の`REQ-001`と、それを`refines`する`web`の`TECH-005`が2ファイル | context REQ-001 --purpose verify | failed／1 | 診断は`SPEC-ID-DUPLICATE-001`（`文書ID web::TECH-005が重複しています`、`source.workspaceId`は重複した文書を所有する`web`、`path`は`.spec/technical/TECH-005-copy.md`）の1件。`resolution.workspaces`は`platform`だけ。修正前のCoreは`passed`／0 |
| `MULTI-065-02` | `MULTI-065-01`と同じ入力 | verify REQ-001 | failed／1 | `platform::REQ-001`の`diagnostics`に重複の1件（`web`が所有）。`commands`は空。修正前のCoreは`passed`／0 |
| `MULTI-065-03` | `MULTI-065-01`と同じ入力 | check REQ-001 --base HEAD | failed／1 | 重複の1件（`web`が所有）。`checkedDocumentCount`は1。修正前のCoreは`passed`／0 |
| `MULTI-065-04` | `MULTI-065-01`と同じ入力 | verify --all-workspaces | failed／1 | `platform`の検証対象`platform::REQ-001`の`diagnostics`に重複の1件（`web`が所有）。`api`と`web`は検証対象なしの警告（`SPEC-VERIFY-BLOCKED-002`）。修正前のCoreは`passed_with_warnings`／0 |
| `MULTI-065-05` | ルート`platform`の`REQ-001`が2ファイル。`web`の`TECH-010`が`platform::REQ-001`を`refines`する | context web::TECH-010 --purpose verify | failed／1 | 診断は重複（`文書ID platform::REQ-001が重複しています`、`platform`が所有）と、`web`の`TECH-010`の`SPEC-RELATION-MISSING-001`（`platform::REQ-001`）。ワークスペースIDの辞書順。修正前のCoreは後者だけ |
| `MULTI-065-06` | `platform`の`REQ-001`が`related`で指す`web::TECH-007`が2ファイル | check REQ-001 --base HEAD | passed_with_warnings／0 | 対照: `related`の参照先の重複は辿らず、重複を返さない。`SPEC-RELATION-ADVISORY-MISSING-001`（`web::TECH-007`）だけ。修正前のCoreも通る |
| `MULTI-065-07` | 閉包と無関係な`web`の`TECH-008`が2ファイル | check REQ-001 --base HEAD | passed／0 | 対照: 重複を返さない。`checkedDocumentCount`は1。修正前のCoreも通る |
| `MULTI-065-08` | 基準版は`web`の`TECH-001`。作業ツリーで`web::TECH-001`の`title`が不正なYAML | check --all-workspaces --base HEAD | failed／1 | `web`の`diagnostics`は`SPEC-FM-SCHEMA-001`の1件だけ（削除を返さない）。`platform`と`api`は通過。修正前のCoreは削除も返す |
| `MULTI-065-09` | ルート`platform`の`REQ-001`と、`REQ-001`を置換する`api`の後継`REQ-030`（`supersedes: [platform::REQ-001, REQ-031]`）、`api`の旧文書`REQ-031`が2ファイル | context REQ-001 --purpose interpret | failed／1 | 目的`interpret`は後継`api::REQ-030`を閉包の文書に含めるので、後継が置き換える起点以外の旧文書`api::REQ-031`も辿る。診断は重複（`文書ID api::REQ-031が重複しています`、`api`が所有）の1件。他のメンバーの文書の参照先の不在は検査しない。修正前のCoreは`passed`／0 |
| `MULTI-066-01` | ルート`zeta`（`.`）、メンバー`beta`（`apps/beta`）、`alpha`（`apps/alpha`）をこの順でカタログに宣言する。`zeta`の`REQ-001`（AC-01、コマンド`p`）が`REQ-002`（AC-01）を`requires`し、`zeta`の`TECH-002`と`beta`の`TECH-003`が`REQ-001`を、`alpha`の`TECH-001`（規範文`C-01`、コマンド`t`）が`zeta::TECH-002`を`refines`する（`.`で実行。2026-11-29に、ADR-073の向きの規則に合わせて`TECH-002`を`beta`から`zeta`へ移した） | verify --workspace alpha alpha::TECH-001 | passed／0 | 上方向の閉包がワークスペースをまたいで`refines`と`requires`を連ねる。閉包は`alpha::TECH-001`、`zeta::TECH-002`、`zeta::REQ-001`、`zeta::REQ-002`で、同じ`zeta::REQ-001`を具体化する兄弟の`beta::TECH-003`は含まない。コンテキストのハッシュ値は、リテラルの参照計算Aと参照計算Bの両方と一致する。修正前のCoreは`zeta::TECH-002`の先を含めず失敗する |
| `MULTI-066-02` | `MULTI-066-01`と同じ入力 | verify REQ-001 | passed／0 | 対照: 起点を共通の親`zeta::REQ-001`にすると、具体化文書を下方向に辿り、`alpha::TECH-001`、`zeta::TECH-002`、`beta::TECH-003`と`zeta::REQ-002`を含める。対象規範文は`alpha::TECH-001:C-01`と`zeta::REQ-001:AC-01`、`commands[]`は`zeta::p`と`alpha::t`。修正前のCoreも通る |
| `MULTI-067-01` | ルート`platform`（`.`）、メンバー`web`（`apps/café`。NFC）、`api`（`services/api`）。`apps/`に、NFCの名前のディレクトリとNFDの名前のディレクトリがあり、どちらも`.spec/bitz.yaml`（`workspace.id: web`）を持つ（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーのパスの項目がNFCで同じ名前になる2つの兄弟を持つので、存在しない扱いにせず、全体事前検査を止める。診断は`SPEC-MULTI-PATH-001`（`error`、summary「NFCで同じ名前になる項目が複数あり、メンバーのパスが一つに決まりません」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）の1件。`workspaces`は空（形は`MULTI-060-02`と同じ）。修正前のCoreは、メンバーのパスを受け付けず`SPEC-MULTI-MEMBER-001`で`blocked`／2 |
| `MULTI-067-02` | メンバー`web`が`apps/café`（NFC）。実在するのはNFDの名前のディレクトリだけ（`.spec/bitz.yaml`を持つ）。ルートの`REQ-001`（2規範文） | check --all-workspaces --base HEAD | passed／0 | NFCへ正規化して比べ、存在するメンバーとして受け付ける。`workspaces`は`platform`（文書1件・規範文2件）、`api`、`web`（`path`は宣言どおり`apps/café`）で、診断は0件。修正前のCoreは`failed`／1（メンバーの設定の不在） |
| `MULTI-067-03` | メンバー`web`が`apps/café`（NFC）、`dup`が`apps/café`（NFD）。実在するディレクトリはNFCの名前の1つ（`.spec/bitz.yaml`を持つ） | check --all-workspaces --base HEAD | failed／1 | NFCとNFDで書き分けた同じパスは、NFCにしたセグメントで同じディレクトリを引く（同一）。同じディレクトリは設定を1つしか持てず、その`workspace.id`（`web`）が`dup`のカタログのIDと一致しないので、重複は同じ元の原因であり（診断レジストリ §2、複合ワークスペース仕様 §2）、優先順位が最小の`SPEC-MULTI-MEMBER-001`（summary「メンバーの設定キーworkspace.idがカタログのIDと一致しません」、`source`は`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`）の1件だけを返し、`SPEC-MULTI-PATH-001`は返さない。`workspaces`は空。NFCで同じディレクトリを引けることの確認である。修正前のCoreは、`dup`のパスを別の綴りとして不在にし、`SPEC-MULTI-MEMBER-001`（summary「メンバーの.spec/bitz.yamlがありません」） |
| `MULTI-067-04` | メンバー`web`が`apps/café`（NFC）、`inner`が`apps/café/inner`（`café`をNFDで書く）。実在するのはNFCの名前の`apps/café/`と`apps/café/inner/`（どちらも`.spec/bitz.yaml`を持つ） | check --all-workspaces --base HEAD | failed／1 | メンバーのパスの入れ子を、NFCにしたセグメントで判定し、入れ子として全体事前検査を止める。診断は`SPEC-MULTI-PATH-001`（summary「メンバーのパスが別のメンバーの配下にあります」）の1件。修正前のCoreは`SPEC-MULTI-MEMBER-001` |
| `MULTI-067-05` | メンバー`web`が`apps/web`で、`apps/web -> real`（末端がシンボリックリンク）、`apps/real/.spec/bitz.yaml`が実在する | check --all-workspaces --base HEAD | failed／1 | 対照: メンバーのパスの末端がシンボリックリンクなら、リンク先が実在するディレクトリでも全体事前検査を止める。診断は`SPEC-MULTI-PATH-001`（既存の承認済みの文言「メンバーのパスの経路にシンボリックリンクが含まれています」）の1件。`workspaces`は空。修正前のCoreも通る |
| `MULTI-067-06` | メンバー`web`が`apps/lnk/web`で、`apps/lnk -> real`（途中がシンボリックリンク）、`apps/real/web/.spec/bitz.yaml`が実在する | check --all-workspaces --base HEAD | failed／1 | 対照: 途中のセグメントがシンボリックリンクでも同じ。診断は`MULTI-067-05`と同じ1件。修正前のCoreも通る |
| `MULTI-067-07` | メンバー`web`のREQ-101の`implements: [lnk.py]`。`apps/web/lnk.py -> real.py`（末端がシンボリックリンク）、`apps/web/real.py`は通常のファイル。`web`のREQ-101だけを置く | check --all-workspaces --base HEAD | failed／1 | 複合ワークスペースでも、末端がシンボリックリンクのパスは、リンク先が同じ所有領域の通常のファイルでも、存在しないパス（C109。単一ワークスペースの`SINGLE-179-09`と同じ規則）。`web`に`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」、キー`implements`）の1件。`web`は`failed`、`platform`と`api`は`passed`。修正前のCoreは`passed`／0 |
| `MULTI-067-08` | メンバー`web`のTASK-010の`changes: [ext/a.py]`。`apps/web/ext -> ../../services/api/src`（別のメンバーの領域を指す）。差分なし | check web::TASK-010 --base HEAD | passed／0 | 対照: `changes`に書いたパスの途中のセグメントがシンボリックリンクで、別のメンバーの領域を指していても、拒否しない（字句の許可で、ファイルシステムを読まない）。診断は0件。`workspace`は`{web, apps/web}`、`checkedDocumentCount`は1、`checkedStatementCount`は0。修正前のCoreも通る |
| `MULTI-067-09` | `MULTI-067-07`と同じ形で、`web`のREQ-101の`implements: [src/café.py]`（NFC）。`apps/web/src/`にNFCの名前とNFDの名前のファイルがどちらも実在する | check --all-workspaces --base HEAD | failed／1 | 複合ワークスペースでも、NFCの衝突は専用の文言で拒否する。`web`に`SPEC-PATH-INVALID-001`（summary「NFCで同じ名前になる項目が複数あり、実装パスが一つに決まりません」、キー`implements`）の1件。修正前のCoreは`passed`／0 |
| `MULTI-067-10` | ルート`platform`、メンバー`web`（`apps/web`）、`api`（`services/api`）。ルートの`approved`のREQ-001の`implements: [apps/web/src/missing.py]`。`apps/web/src/missing.py`は存在しない（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 複合ワークスペースの`implements`は、所有の判定を存在の検査より先に行う（複合ワークスペース仕様 §5.1）。別のメンバーの所有領域のパスは、存在しなくても`SPEC-MULTI-OWNERSHIP-001`（`error`、`failed`。summary「パスapps/web/src/missing.pyがワークスペースplatformの所有領域の外です」、`source`は`{file, platform, .spec/requirements/REQ-001.md, implements}`）の1件で、`SPEC-PATH-INVALID-001`にしない。`platform`は`failed`（文書1件・規範文1件）、`web`と`api`は`passed`。修正前のCoreは`SPEC-PATH-INVALID-001`（summary「実装パスが存在しません」） |
| `MULTI-067-11` | `MULTI-067-10`と同じ入力で、REQ-001の状態が`draft` | check --all-workspaces --base HEAD | failed／1 | 状態`draft`の未作成の予定でも、別のワークスペースの所有領域を指す宣言は`SPEC-MULTI-OWNERSHIP-001`（`error`。文書の状態で重大度を分けない）。診断は`MULTI-067-10`と同じ1件で、`platform`は`failed`。`warning`の`SPEC-PATH-INVALID-001`（「状態draftの実装パスは未作成です」）にしない。修正前のCoreは後者（`passed_with_warnings`／0） |
| `MULTI-067-12` | `MULTI-067-10`と同じ形で、ルートの`approved`のREQ-001の`tests[0].path`が`services/api/tests/missing.py`（存在しない別のメンバーの所有領域）。ルートの設定にコマンド`default`を定義する | check --all-workspaces --base HEAD | failed／1 | `tests[].path`も同じ順序で、`SPEC-MULTI-OWNERSHIP-001`（summary「パスservices/api/tests/missing.pyがワークスペースplatformの所有領域の外です」、キー`tests[0].path`）の1件。修正前のCoreは`SPEC-PATH-INVALID-001`（summary「テストのパスが存在しません」） |
| `MULTI-067-13` | `MULTI-067-10`と同じ形で、ルートの`draft`のREQ-001の`implements: [src/missing.py]`（存在しない、ルート自身の所有領域のパス） | check --all-workspaces --base HEAD | passed_with_warnings／0 | 対照: 自分の所有領域のパスだけを存在の検査にかけ、未作成の予定は重大度`warning`の`SPEC-PATH-INVALID-001`（summary「状態draftの実装パスは未作成です」、キー`implements`）の1件。`platform`は`passed_with_warnings`。修正前のCoreも通る |
| `MULTI-067-14` | ルート`platform`、メンバー`web`（`apps/café`。NFC）と`api`（`services/api`。設定を持たない）。ディスク上のウェブのディレクトリはNFDの名前で、`.spec/bitz.yaml`を持つ。NFDの`apps/café`で実行 | check --full --base HEAD | failed／1 | カタログのメンバーのパスと選んだ設定のディレクトリを、NFCにしたセグメントの完全一致で照合する（複合ワークスペース仕様 §2）。`api`の設定がないので全体事前検査が止まる（`SPEC-MULTI-MEMBER-001`、summary「メンバーの.spec/bitz.yamlがありません」）が、停止した単独結果の`workspace`は登録済みのメンバー`{id: web, path: apps/café}`で、`path`はカタログに宣言した綴り（NFC）。`scope`は`full`、`checkedDocumentCount`は0。修正前のCoreは、生の文字列で比べて未登録とみなし、`workspace.id`が`null`（診断は2件） |
| `MULTI-068-01` | `MULTI-037-01`の入力（除外2件）のルートの設定に`limits.excludeCount: 2` | check all | passed／0 | `MULTI-037-01`と同じ結果 |
| `MULTI-068-02` | `MULTI-037-01`の入力のルートの設定に`limits.excludeCount: 1` | check all | failed／1 | `MULTI-037-15`と同じ停止で、`SPEC-MULTI-CONFIG-001`の1件（summary「設定キーmultiWorkspace.excludeは1件以下で指定してください」、`source.key`は`multiWorkspace.exclude`） |
| `MULTI-068-03` | `MULTI-026-01`のルートの設定に`limits`の`inputBytes: 65536`、`verifyBindingCount: 50`、`excludeCount: 3`（`apps/web`で実行） | doctor --all-workspaces | passed／0 | `MULTI-026-01`の結果の最上位にだけ`limits`を加える（3キーは設定した値、残りは絶対上限）。`workspaces[]`の要素へ複製しない（`doctor` §7） |
| `MULTI-068-04` | `MULTI-035-03`のルートの設定に`limits`の`specBytes: 2048`、`statementCount: 10`（`apps/web`で実行） | doctor | passed／0 | 作業ワークスペースは`web`でも、`limits`はルートの設定の値（`doctor` §7） |
| `MULTI-068-05` | `MULTI-001`のルートの設定に`limits.memberCount: 1`（メンバーは2件） | check all | passed_with_warnings／0 | `memberCount`は`limits`のキーではない（§4.1、複合ワークスペース仕様 §10）。ルートの`diagnostics`に`SPEC-CONFIG-UNKNOWN-001`（`source.key`は`limits.memberCount`）の1件を置き（`MULTI-053-01`と同じ置き場所）、メンバー数の判定に使わない |
| `MULTI-068-06` | `MULTI-001`のメンバー`web`の設定に`limits.specBytes: 2048` | check all | failed／1 | メンバーの設定は`limits`を持てない（複合ワークスペース仕様 §10）。`multiWorkspace`を宣言したメンバー（`MULTI-048-04`）と同じく`SPEC-MULTI-MEMBER-001`の1件（summary「メンバーの設定は設定キーlimitsを指定できません」）。`source`も`MULTI-048-04`と同じくメンバー自身の設定ではなくカタログの宣言で、`{file, platform, .spec/bitz.yaml, multiWorkspace.members}`。`workspaces`は空配列 |
| `MULTI-068-07` | `MULTI-001`のメンバー`web`の設定に`limits: 1024`（マッピングでない） | check all | failed／1 | `MULTI-068-06`と同じ結果。メンバーの設定の`limits`の値は検査しないので`SPEC-CONFIG-SCHEMA-001`を返さない（複合ワークスペース仕様 §10） |
| `MULTI-068-08` | `MULTI-001`のメンバー`web`の設定に`limits.specBytes: 0`（範囲の外） | check all | failed／1 | `MULTI-068-06`と同じ結果（同上） |
| `MULTI-068-09` | `MULTI-007-01`（メンバーの入れ子）のルートの設定に`limits`の`specBytes: 4096`、`excludeCount: 5` | doctor --all-workspaces | failed／1 | `MULTI-007-01`の結果の最上位に`limits`を加える。全体事前検査がほかの原因で非成功でも、ルートの設定を読めてスキーマに適合し`limits`を宣言していれば返す（`doctor` §7） |
| `MULTI-068-10` | `MULTI-037-20`の入力（ルート`platform`、メンバー`web`、`api`、ルートのREQ-001）で、基準版のルートの設定は`exclude: [vendor/a, vendor/b]`（`limits`なし）、Gitで追跡するカタログ未登録の`vendor/a/.spec/bitz.yaml`を置く（`vendor/b`は実在しない）。作業ツリーでルートの設定を`exclude: [vendor/a]`と`limits.excludeCount: 1`にする | check all | passed／0 | `excludeCount`は現在版のルートの設定の除外にだけ当て、基準版の設定の除外の件数（2件）は絶対上限（100件）で検査する（安全な入出力・互換性 §4.1）。各スナップショットは自身の除外で`vendor/a`の設定を列挙しない（複合ワークスペース仕様 §2.1・§8）。診断は0件（`SPEC-MULTI-CONFIG-001`も`SPEC-MULTI-UNREGISTERED-001`もない）。結果は`MULTI-037-20`と同じで、`revision.dirty`は`true` |
| `MULTI-068-11` | `MULTI-068-10`と同じ入力（`.`で実行） | check --full --base HEAD | passed／0 | 単独の`check`も、基準版の除外の件数を理由に止まらない。`workspace`は`{platform, .}`、`scope: full`、検査文書1、規範文1、`revision.dirty`は`true`。診断は0件 |
| `MULTI-069-01` | ルート`platform`、メンバー`m001`、`m002`（`multi_generator`の小さい値）。仕様文書4件と`limits.specFileCount: 4` | check all | passed／0 | ちょうどは遮断しない（`MULTI-020-04`の小さい上限版） |
| `MULTI-069-02` | `MULTI-069-01`の形で仕様文書5件、`limits.specFileCount: 4` | check all | blocked／2 | `SPEC-MULTI-LIMIT-001`の1件（summary「仕様文書のファイル数が上限4を超過しました」、`evidence`は`dimension=specFileCount`、`limit=4`、`observedAtLeast=5`）。`workspaces`は空 |
| `MULTI-069-03` | すべての設定と仕様文書の合計4,096バイト、`limits.inputBytes: 4096` | check all | passed／0 | ちょうどは遮断しない。`limits`の行も設定のバイト数に数える |
| `MULTI-069-04` | 合計4,097バイト、`limits.inputBytes: 4096` | check all | blocked／2 | summary「入力バイト数が上限4,096を超過しました」（値を数として持つ文言なので単位を付けない）、`limit=4096`、`observedAtLeast=4097` |
| `MULTI-069-05` | 規範文5件、`limits.statementCount: 5` | check all | passed／0 | ちょうどは遮断しない |
| `MULTI-069-06` | 規範文6件、`limits.statementCount: 5` | check all | blocked／2 | summary「規範文数が上限5を超過しました」、`limit=5`、`observedAtLeast=6` |
| `MULTI-069-07` | `relations`のエッジ3件、`limits.relationEdgeCount: 3` | check all | passed／0 | ちょうどは遮断しない |
| `MULTI-069-08` | エッジ4件、`limits.relationEdgeCount: 3` | check all | blocked／2 | summary「関係のエッジ数が上限3を超過しました」、`limit=3`、`observedAtLeast=4` |
| `MULTI-069-09` | トレースのエントリ8件（テスト3件、`covers`3件、TASKの`changes`2件）、`limits.traceEntryCount: 8` | check all | passed／0 | ちょうどは遮断しない |
| `MULTI-069-10` | エントリ9件、`limits.traceEntryCount: 8` | check all | blocked／2 | summary「トレースのエントリ数が上限8を超過しました」、`limit=8`、`observedAtLeast=9` |
| `MULTI-069-11` | コマンド定義4件、`limits.commandDefinitionCount: 4` | check all | passed／0 | ちょうどは遮断しない |
| `MULTI-069-12` | コマンド定義5件、`limits.commandDefinitionCount: 4` | check all | blocked／2 | summary「コマンド定義数が上限4を超過しました」、`limit=4`、`observedAtLeast=5` |
| `MULTI-069-13` | テスト割当て4件、`limits.verifyBindingCount: 4` | verify all | passed／0 | ちょうどは遮断せず、4件を所有ワークスペースで実行する（`MULTI-020-16`の小さい上限版） |
| `MULTI-069-14` | テスト割当て5件（コマンド定義も5件で絶対上限以内）、`limits.verifyBindingCount: 4` | verify all | blocked／2 | summary「テスト割当て数が上限4を超過しました」、`limit=4`、`observedAtLeast=5`。コマンドを起動しない |
| `MULTI-069-15` | `MULTI-069-14`と同じ文書、`limits.verifyBindingCount: 4`と`limits.commandDefinitionCount: 4`（両方が5件で超過） | verify all | blocked／2 | 実行計画の次元を優先して`verifyBindingCount`だけを報告する（複合ワークスペース仕様 §10、`MULTI-021-08`の小さい上限版） |
| `MULTI-069-16` | `MULTI-041-01`と同じ形（ルートのREQとメンバーのTECH）で、実行計画のテスト割当て5件、コマンド定義5件。`limits`の両方が4 | verify（ルートのREQ全件） | blocked／2 | `verifyBindingCount`（`limit=4`、`observedAtLeast=5`）。`targetResults`と`commands`は空（`MULTI-041-01`の小さい上限版） |
| `MULTI-069-17` | `MULTI-069-16`の形で、テスト割当て4件、コマンド定義5件 | verify（ルートのREQ全件） | blocked／2 | `commandDefinitionCount`だけが超過し、実行計画の確定後にそれを報告する（`MULTI-041-02`の小さい上限版） |
| `MULTI-069-18` | `MULTI-069-16`の形で、テスト割当て4件、コマンド定義4件 | verify（ルートのREQ全件） | passed／0 | 境界値は遮断せず、4件のコマンドを1回ずつ実行する（`MULTI-041-03`の小さい上限版） |
| `MULTI-069-19` | `MULTI-069-16`の形で、テスト割当て1件、コマンド定義5件、`limits.commandDefinitionCount: 4`。`--workspace`のIDはカタログにない | verify --workspace nope | 終了コード4 | 全体事前検査では`commandDefinitionCount`を判定しないので、引数不正になる（`MULTI-041-04`の小さい上限版） |
| `MULTI-069-20` | 基準版はルートの`draft`のTECHを含めて規範文6件で、ルートの設定に`limits`がない。作業ツリーでルートの設定に`limits.statementCount: 5`を足し、`draft`のTECHの規範文を1件減らす（現在版は5件） | check --all-workspaces --base HEAD | blocked／2 | 上限は現在版のルートの設定から決め、基準版にも適用する（複合ワークスペース仕様 §10、§4.1）。`statementCount`（`limit=5`、`observedAtLeast=6`）の1件。`revision.dirty`は`true` |
| `MULTI-069-21` | `MULTI-069-20`の基準版で、ルートの設定に`limits.statementCount: 5`がある。作業ツリーでルートの設定から`limits`を除く（現在版も規範文6件） | check --all-workspaces --base HEAD | passed／0 | 対照: 基準版の設定の`limits`は使わない。`revision.dirty`は`true` |
| `MULTI-069-22` | ルート、`m001`、`m002`の文書が規範文1件、2件、1件（`m001`の2件は別々のコマンドのテスト対応）。ルートの設定に`limits.documentStatementCount: 2` | check all | passed／0 | ルートの設定のファイル単位の上限をメンバーの文書へ適用し、ちょうどは遮断しない（§4.1） |
| `MULTI-069-23` | `MULTI-069-22`の入力で`limits.documentStatementCount: 1` | check all | failed／1 | `m001`の`diagnostics`に`SPEC-INPUT-LIMIT-001`の1件（summary「1文書の規範文数が1上限を超過しました」、`source`は`{file, m001, .spec/technical/TECH-000002.md}`）。`m001`は`failed`で検査0／0、ほかのワークスペースは`passed` |
| `MULTI-069-24` | `MULTI-069-22`の形で、`m001`の2件のテスト対応が同じコマンド`c00001`を使う（展開した後の引数列は3要素、ほかは2要素）。ルートの設定に`limits.expandedArgvCount: 2` | verify all | blocked／2 | 展開した後の引数列の上限もルートの設定の値をメンバーのテスト割当てへ適用する（§4.1）。`m001`の`diagnostics`に`SPEC-VERIFY-BLOCKED-001`の1件（summary「{tests}展開後のargvの要素数が上限2を超えます」、`source.key`は`verify.commands.c00001.argv`）、`m001`の検証対象は`blocked`で`bindingRefs: []`、`commands`は空。ルートと`m002`は実行して`passed`（`MULTI-051-03`と同じ形） |
| `MULTI-069-25` | `MULTI-069-20`と同じ基準版と変更で、変更した2つのファイルをインデックスへステージする（インデックスと作業ツリーは規範文5件、基準版のコミットは6件） | check --all-workspaces --base HEAD | blocked／2 | 基準版のスナップショットの上限は、作業ツリーとインデックスではなく基準版のコミットの内容で数える（安全な入出力・互換性 §4.1）。結果は`MULTI-069-20`と同じ（`statementCount`、`limit=5`、`observedAtLeast=6`、`revision.dirty`は`true`） |
| `MULTI-070-01` | `MULTI-053-04`の入力から、メンバー`web`の設定のBOMと`profiles`、未知のファイル`.spec/aaa.txt`と`.spec/notes.txt`を除き、`web`に`SINGLE-185-01`と同じ形の`.spec/journal/`と`.spec/plans/`を置く | check --all-workspaces --base HEAD | passed／0 | メンバーの予約したディレクトリも`SPEC-WORKSPACE-UNKNOWN-001`にせず、読まない（[ADR-074](../../02.設計書/10_決定記録/ADR-074_入れ子のワークスペースをTASK境界から除き、経過の記録と計画の置き場を予約する.md)）。`platform`と`web`の`diagnostics`は空で、どちらも`passed`。件数は`MULTI-053-04`と同じ |
| `MULTI-071-01` | ルート`platform`（仕様文書なし）、メンバー`web`（`approved`のREQ-010）と`api`（`approved`のTECH-020）。基準版の後に、REQ-010の`title`を変えて`draft`にしたコミット、`approved`に戻したコミットを作る（`apps/web`で実行） | check --full --base base | passed／0 | 作業ワークスペース`web`の文書でも途中の状態を認める。`workspace`は`web`（`apps/web`）、検査文書1、規範文1、`dirty: false` |
| `MULTI-071-02` | `MULTI-071-01`の履歴に、TECH-020の`title`を変えたコミット（`approved`のまま）を足す（ルートで実行） | check --all-workspaces --base base | failed／1 | `api`の`diagnostics`に`SPEC-SAFETY-APPROVED-001`の1件（summary「状態approvedのTECHの意味変更時に文書の状態が戻されていません」、`source`は`{file, api, .spec/technical/TECH-020.md, title}`）。`platform`と`web`は`passed`、最上位の`diagnostics`は空 |
| `MULTI-071-03` | `MULTI-071-01`の入力。基準版の後に、REQ-010を`draft`にしたコミットを作り、次のコミットでメンバー`web`のディレクトリを`apps/site`へ移してルートのカタログを改め、同時に`title`を変えて`approved`にする（ルートで実行） | check --all-workspaces --base base | failed／1 | 途中のコミットは現在版のカタログのルート（`apps/site`）の配下だけを読むので、移す前のコミットの`draft`の版を対応付けない（§8.1、ADR-078の決定4）。`web`（`apps/site`）の`diagnostics`に1件（summary「状態approvedのREQの意味変更時に文書の状態が戻されていません」、`source`は`{file, web, .spec/requirements/REQ-010.md, title}`）。`platform`と`api`は`passed` |
| `MULTI-071-04` | `MULTI-071-03`の形で、ルートを移すコミットではREQ-010を`draft`のまま（同じバイト列）にし、その後のコミットで`title`を変えて`approved`にする | check --all-workspaces --base base | passed／0 | ルートを移したコミットの`draft`の版は、親（移す前）の新しいルートの配下に同じIDの文書がないので、状態を変えた版として認める（§8.1） |
| `MULTI-071-05` | `MULTI-071-01`の入力で、ルートの設定に`limits.historyCommitCount: 1`（途中のコミットは2つ。ルートで実行） | check --all-workspaces --base base | failed／1 | 複合ワークスペースではルートの設定の値を使う（安全な入出力・互換性 §4.1）。`web`の`diagnostics`に1件（summary「状態approvedのREQの意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）」） |
| `MULTI-071-06` | `MULTI-071-01`の入力で、メンバー`web`の設定（基準版と現在版）に`safety.protectApprovedRequirements: false`。ルートと`api`の設定は既定。作業ツリーでREQ-010の`title`を変える（ルートで実行） | check --all-workspaces --base HEAD | passed／0 | `--all-workspaces`では、各ワークスペース自身の基準版と現在版の設定で保護の有無を判定する（§8、ADR-082の決定5）。`web`は無効なので診断なし。`dirty: true` |
| `MULTI-072-01` | ルート`platform`、メンバー`web`（`approved`のREQ-010）と`api`。`web`のどの文書にも所有されないコード`apps/web/src/old.py`を`apps/web/src/new.py`へ移し、ステージする（`apps/web`で実行） | check --base HEAD | passed／0 | 複合ワークスペースの単独操作でも名前の変更を検出しない。`workspace`は`web`（`apps/web`）、`selection`は`changedPathCount: 2`、`targetDocumentCount: 0`、`excludedCodeTestPathCount: 2` |
| `MULTI-073-01` | `MULTI-026-01`の入力を、`setup.objectFormat: sha256`のリポジトリにコミットする（`apps/web`で実行） | doctor --all-workspaces | passed／0 | `MULTI-026-01`と同じ結果（ADR-084の決定5） |
| `MULTI-073-02` | `MULTI-001`の入力を、`setup.objectFormat: sha256`のリポジトリにコミットする | check --all-workspaces --base HEAD | passed／0 | `MULTI-001`と同じ結果で、`revision`は64桁の`0`（§4） |
| `MULTI-074-01` | `MULTI-071-01`の入力で、基準版のルートの設定のYAMLの構文が不正（`workspace: [platform`）。作業ツリーで適合する設定に直す | check --all-workspaces --base HEAD | failed／1 | 比べるリビジョンのルートの設定がYAMLのマッピングとして読めない（複合ワークスペース仕様 §2）。`SPEC-MULTI-CONFIG-001`の1件（summary「比べるリビジョンのルートワークスペースの設定が不正です」、`source`は`{file, platform, .spec/bitz.yaml}`で`key`なし。ADR-085の決定3）。`workspaces: []`、`dirty: true`（`MULTI-037-15`と同じ停止の形） |
| `MULTI-074-02` | `MULTI-074-01`と同じ入力（`HEAD`のルートの設定が不正） | doctor --all-workspaces | failed／1 | `doctor`は`HEAD`のスナップショットも事前検査する（§8）。`MULTI-048-02`と同じ形（検査項目`catalog`が`failed`、`workspaces: []`）で、診断は`MULTI-074-01`と同じ1件 |
| `MULTI-074-03` | `MULTI-071-01`の入力で、基準版のルートの設定がシンボリックリンク（`../config/root.yaml`）。作業ツリーで通常のファイルにする | check --all-workspaces --base HEAD | failed／1 | 比べるリビジョンのルートの設定が通常のファイルでない。`MULTI-074-01`と同じ結果 |
| `MULTI-074-04` | `MULTI-074-01`の形で、基準版のルートの設定がYAMLとして正しいがマッピングでない（最上位がシーケンス） | check --all-workspaces --base HEAD | failed／1 | `MULTI-074-01`と同じ結果（YAMLのマッピングとして読めない。複合ワークスペース仕様 §2） |
| `MULTI-074-05` | `MULTI-074-01`の形で、基準版のルートの設定のパスがディレクトリ（`.spec/bitz.yaml/x.yaml`を持つ）。作業ツリーで通常のファイルにする | check --all-workspaces --base HEAD | failed／1 | 通常のファイルでないので、`MULTI-074-01`と同じ結果 |
| `MULTI-075-01` | `MULTI-071-01`の入力。基準版のコミットは設定と仕様文書だけを含み、メンバー`web`の配下に未追跡の`apps/web/notes/<0xff>.txt`（`toBytes`で作る） | check --all-workspaces --base HEAD | failed／1 | UTF-8でないパスの`SPEC-PATH-INVALID-001`を、所有するワークスペース`web`の`diagnostics`に置く（summary「パスnotes/\xff.txtの名前をUTF-8として読めません」、`source`は`{file, web, notes/\xff.txt}`。安全な入出力・互換性 §6、ADR-086の決定1）。最上位の`diagnostics`は空、`platform`と`api`は`passed` |
| `MULTI-075-02` | `MULTI-075-01`の形で、メンバーの外に未追跡の`notes/<0xff>.txt` | check --all-workspaces --base HEAD | failed／1 | ルートワークスペース`platform`の`diagnostics`に1件（`source`は`{file, platform, notes/\xff.txt}`） |
| `MULTI-075-03` | `MULTI-075-01`の形で、メンバーのパスの親の直下に未追跡の`apps/<0xff>/x.txt` | check --all-workspaces --base HEAD | failed／1 | UTF-8として復号できないセグメントはどのメンバーのパスとも一致しない（複合ワークスペース仕様 §5）ので、`platform`の`diagnostics`に1件（`source.path`は`apps/\xff/x.txt`） |
| `MULTI-075-04` | `MULTI-075-01`の形で、未追跡の設定の候補`tools/<0xff>/.spec/bitz.yaml` | check --all-workspaces --base HEAD | blocked／2 | 設定の候補の一覧のUTF-8でないパスは未登録の設定とする（§8、ADR-086の決定2）。`SPEC-MULTI-UNREGISTERED-001`の1件（summary「Gitが認識する設定ファイルがカタログに登録されていません」、`source`は`{file, null, tools/\xff/.spec/bitz.yaml}`）、`workspaces: []`、`CHECK-PATH-NOT-UTF8`は返さない（`MULTI-030-02`と同じ形） |
| `MULTI-075-05` | `MULTI-075-04`と同じ入力 | doctor --all-workspaces | blocked／2 | `MULTI-048-02`と同じ形で、検査項目`catalog`は`blocked`、診断は`MULTI-075-04`と同じ1件（`MULTI-036-10`と同じ未登録の設定の停止） |
| `MULTI-075-06` | `MULTI-075-04`の設定の候補`tools/<0xff>/.spec/bitz.yaml`を基準版のコミットに含め、作業ツリーで`tools`を削除する（基準版のスナップショットにだけある） | check --all-workspaces --base HEAD | blocked／2 | 基準版のスナップショットの候補も比べる（§8）ので、`MULTI-075-04`と同じ結果 |
| `MULTI-075-07` | `MULTI-075-01`の形で、メンバー`api`の配下に未追跡の`services/api/notes/<0xff>.txt`（`apps/web`で実行） | check --base HEAD | passed／0 | 単独の`check`は作業ワークスペースが所有するパスだけを診断の対象とし、ほかのワークスペースが所有するパスは診断せずに除く（安全な入出力・互換性 §6、ADR-086の`Notes`）。作業ワークスペースが所有する変更されたパスだけを数える（`check` §6）ので、`selection`は0・0・0、診断なし。`workspace`は`web`、`dirty: true` |
| `MULTI-075-08` | `MULTI-075-07`の形で、ルートワークスペースに未追跡の`notes/<0xff>.txt` | check --base HEAD | passed／0 | `MULTI-075-07`と同じ結果 |
| `MULTI-075-09` | `MULTI-075-07`の形で、作業ワークスペース`web`の配下に未追跡の`apps/web/notes/<0xff>.txt` | check --base HEAD | failed／1 | `SPEC-PATH-INVALID-001`の1件（`source`は`{file, web, notes/\xff.txt}`）。`selection`は1・0・1 |
| `MULTI-076-01` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`のREQ-001、`api`のREQ-201（どちらも`MUST`1件）。`web`のTECH-011が`api::REQ-201`を`refines`し、TECH-012が`api::REQ-201`を`requires`し、状態`open`のTASK-013が`api::REQ-201:AC-01`を`addresses`し、REQ-014（`MUST`1件）が`api::REQ-201`を`supersedes`する（参照先はどれも存在し、型の組も適合する。`.`で実行） | check --all-workspaces --base HEAD | failed／1 | メンバーから別のメンバーへの強い関係は、エッジごとに`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（複合ワークスペース仕様 §4.2、診断レジストリの`MULTI-DIRECTION`）。`web`の`diagnostics`に4件で、`path`の順に`REQ-014`（`key`は`relations.supersedes`）、`TASK-013`（`relations.addresses`）、`TECH-011`（`relations.refines`）、`TECH-012`（`relations.requires`）。summaryは「メンバーから別のメンバーapiへの関係型<関係型>は許可されません」、`evidence`は宣言どおりの参照先。`platform`と`api`は`passed`。件数は`platform`が1・1、`api`が1・1、`web`が4・1 |
| `MULTI-076-02` | `MULTI-076-01`と同じ入力（`apps/web`で実行） | check TECH-011 --base HEAD | failed／1 | 明示対象の`check`も返す。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/technical/TECH-011.md, relations.refines}`、`evidence`は`api::REQ-201`）。向きに反するエッジは`skip-edge`で、その先を辿らない（§4.2。`check`の閉包も辿らないことは、§4.2の2026-12-05の追記が定める）ので、`TargetExpansion(TECH-011, interpret)`の`contextDocuments`は起点だけで、`checkedDocumentCount`は1、`checkedStatementCount`は0。`scope: selected`、`workspace`は`web` |
| `MULTI-076-03` | `MULTI-076-01`と同じ入力（`apps/web`で実行） | context TECH-012 --purpose interpret | failed／1 | 起点ワークスペースの文書の別のメンバーへの`requires`は`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/technical/TECH-012.md, relations.requires}`）。`contextDigest: null`、`documents`は空、`resolution.complete: false`、`unresolvedStrongRelations`は1（向きに反すると判定したエッジを、型の組の不適合と同じく数える。§4.2の2026-12-05の追記）、`workspaces`は`web`だけ |
| `MULTI-076-04` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-101（`MUST`1件）と状態`open`のTASK-102。`platform`のREQ-002が`web::REQ-101`を`refines`し、状態`open`のTASK-003が`web::REQ-101`を`requires`し、TASK-004が`web::TASK-102`を`requires`し、TASK-006が`web::REQ-101:AC-01`を`addresses`し、REQ-007が`web::REQ-101`を`supersedes`する（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | ルートからメンバーへの強い関係は、TASKの`requires`がTASKを指す場合（TASK-004）を除いて`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）。`platform`の`diagnostics`に4件で、`path`の順に`REQ-002`（`relations.refines`）、`REQ-007`（`relations.supersedes`）、`TASK-003`（`relations.requires`）、`TASK-006`（`relations.addresses`）。summaryは「ルートワークスペースからメンバーwebへの関係型<関係型>は許可されません」。件数は`platform`が5・2、`api`が0・0、`web`が2・1 |
| `MULTI-076-05` | `MULTI-076-04`と同じ入力（`.`で実行） | context TASK-003 --purpose interpret | failed／1 | ルートのTASKの`requires`がメンバーのREQを指すのは違反。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, platform, .spec/tasks/TASK-003.md, relations.requires}`、`evidence`は`web::REQ-101`）。`contextDigest: null`、`unresolvedStrongRelations`は1（§4.2の2026-12-05の追記）、`workspaces`は`platform`だけ |
| `MULTI-076-06` | `MULTI-076-04`と同じ入力（`.`で実行） | context TASK-004 --purpose interpret --detail compact | passed／0 | 対照: ルートのTASKの`requires`がメンバーのTASKを指す参照は許す（§4.2）。`documents`は`platform::TASK-004`（`root`）と`web::TASK-102`（`work`、`reachedBy`は`requires:platform::TASK-004`）の2件（関係・トレースモデル §6.1の4.）、`resolution.workspaces`は`platform`、`web`、`crossWorkspaceEdges`は`platform::TASK-004`→`web::TASK-102`（`requires`）の1件。診断は0件、`contextDigest`は2系統の参照計算の値 |
| `MULTI-076-07` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のTECH-010が`platform::REQ-001:AC-01`を`refines`し`platform::TECH-002`を`requires`し、状態`open`のTASK-011が`platform::REQ-001:AC-01`を`addresses`し`platform::TASK-003`を`requires`し、REQ-012が`platform::REQ-005`を`supersedes`し、TECH-013が自ワークスペースを修飾した`web::TECH-010`を`requires`し、REQ-014が別のメンバーの`api::REQ-201`を`related`する。`platform`のREQ-001はメンバーの`web::REQ-014`を`related`する（`.`で実行） | check --all-workspaces --base HEAD | passed／0 | 対照: メンバーからルートへの強い関係（4種とTASKの`requires`）、自身のIDで修飾した参照、どの向きの`related`も許す（§4.2）。診断は0件。件数は`platform`が4・2、`api`が1・1、`web`が5・2 |
| `MULTI-076-08` | `MULTI-076-07`と同じ入力（`apps/web`で実行） | context TECH-010 --purpose interpret --detail compact | passed／0 | 対照: メンバーからルートへのエッジは閉包を構成し、`crossWorkspaceEdges`に入る。`documents`は`web::TECH-010`（`root`）、`platform::REQ-001`（`refinement`、`reachedBy`は`refines:web::TECH-010`）、`platform::TECH-002`（`constraint`、`reachedBy`は`requires:web::TECH-010`）の3件、`crossWorkspaceEdges`は`web::TECH-010`→`platform::REQ-001:AC-01`（`refines`）と`web::TECH-010`→`platform::TECH-002`（`requires`）の2件。診断は0件、`contextDigest`は2系統の参照計算の値 |
| `MULTI-076-09` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のTECH-021が存在しない`api::REQ-999`を`refines`し、TECH-022が状態`proposed`の`api::ADR-201`を`requires`し、REQ-023（`MUST`1件）が`api::TECH-202`を`refines`する（どれも別のメンバーを指す。`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 主診断の順位は、参照先の不在、型の組の不適合、向きの順（関係・トレースモデル §5.1、複合ワークスペース仕様 §4.2）。`web`の`diagnostics`は`path`の順に、`REQ-023`の`CTX-RELATION-TYPE-001`（summary「REQからTECHへの関係型refinesは許可されません」）、`TECH-021`の`SPEC-RELATION-MISSING-001`（`evidence`は`api::REQ-999`）、`TECH-022`の`CTX-RELATION-TYPE-001`（summary「TECHから状態proposedのADRへの関係型requiresは許可されません」）の3件。`SPEC-MULTI-DIRECTION-001`は返さない。件数は`platform`が0・0、`api`が2・0、`web`が3・1 |
| `MULTI-076-10` | `MULTI-076-09`と同じ入力（`apps/web`で実行） | context TECH-022 --purpose interpret | failed／1 | `context`でも型の組の不適合が向きより先。`CTX-RELATION-TYPE-001`の1件（`source`は`{file, web, .spec/technical/TECH-022.md, relations.requires}`、`evidence`は`api::ADR-201`）だけで、`SPEC-MULTI-DIRECTION-001`は返さない。`unresolvedStrongRelations`は1 |
| `MULTI-076-11` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。各文書は規範文1件を持ち、テスト対応1件が自身の規範文と別のワークスペースの参照を`covers`する。`web`のTECH-041は`api::REQ-201:AC-01`（`refines`なし）、TECH-042は`api::REQ-201:AC-01`を`refines`して同じ規範文、TECH-043は存在しない`api::REQ-201:AC-99`、TECH-044は文書ID`api::REQ-201`を`covers`する。`platform`のTECH-006は`web::REQ-101:AC-01`を`covers`する。`web`のREQ-101と`api`のREQ-201は自身の規範文だけを`covers`する（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | `covers`の要素は、不在（文書IDを含む）が`SPEC-TEST-COVERAGE-001`、存在する別のワークスペースの規範文を向きに反して指せば直接の`refines`の有無によらず`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）（診断レジストリの`MULTI-DIRECTION-COVERS`、§4.2）。`platform`はTECH-006の`tests[0].covers`の1件（summary「ルートワークスペースからメンバーwebの規範文をフィールドcoversに指定できません」）。`web`は`path`の順に、TECH-041の`covers`（summary「メンバーから別のメンバーapiの規範文をフィールドcoversに指定できません」）、TECH-042の`relations.refines`と`tests[0].covers`（同じ`path`と`code`なので宣言の順。仕様解釈）、TECH-043とTECH-044の`SPEC-TEST-COVERAGE-001`（`evidence`は`api::REQ-201:AC-99`と`api::REQ-201`）の5件。件数は`platform`が1・1、`api`が1・1、`web`が5・5 |
| `MULTI-076-12` | `MULTI-076-11`と同じ入力（`.`で実行） | verify web::TECH-041 | failed／1 | `verify`は、検証対象が使うテスト対応の`covers`の向きの違反を`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）にする（`MULTI-DIRECTION-COVERS-VERIFY`、`verify` §4の4.）。検証対象は`failed`、`contextDigest`は目的`verify`の参照計算の値（コンテキストは完成する）、`statements`は`web::TECH-041:C-01`、`bindingRefs: []`、`commands: []`でテストを起動しない（`skip-target`） |
| `MULTI-076-13` | `MULTI-076-11`と同じ入力（`.`で実行） | verify web::TECH-042 | failed／1 | 起点の`refines`が向きに反するのでコンテキストを完全解決できず、`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`relations.refines`）だけを返す。`verify` §4の4.はコンテキストとカバレッジが通過状態の検証対象だけのテスト対応を検査するので、`covers`の違反は返さない。`contextDigest: null`、`statements`と`bindingRefs`は空 |
| `MULTI-076-14` | `MULTI-076-11`と同じ入力（`.`で実行） | verify web::TECH-043 | failed／1 | 別のメンバーの不在の規範文を`covers`する要素は、向きより先に`SPEC-TEST-COVERAGE-001`（`VERIFY-TEST-COVERAGE-INVALID`）の1件（`evidence`は`api::REQ-201:AC-99`）。`contextDigest`は参照計算の値、`statements`は`web::TECH-043:C-01`、`bindingRefs: []` |
| `MULTI-076-15` | `MULTI-076-11`と同じ入力（`.`で実行） | verify platform::TECH-006 | failed／1 | ルートの文書のテスト対応がメンバーの規範文を`covers`する違反。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（summary「ルートワークスペースからメンバーwebの規範文をフィールドcoversに指定できません」）。`workspace`は`platform`、`contextDigest`は参照計算の値、`statements`は`platform::TECH-006:C-01`、`bindingRefs: []` |
| `MULTI-076-16` | `MULTI-076-11`の入力からTECH-042を除いた入力（`.`で実行） | verify --all-workspaces | failed／1 | 全体の`verify`でも検証対象ごとに返す。`platform`は`platform::TECH-006`が`failed`（向きの違反）、`api`は`api::REQ-201`が`passed`で`api::backend`を実行、`web`は`web::REQ-101`が`passed`で`web::frontend`（`tests/t101.py`だけ）を実行し、`web::TECH-041`（向きの違反）、`web::TECH-043`、`web::TECH-044`（`SPEC-TEST-COVERAGE-001`）が`failed`。失敗した検証対象は`contextDigest`を持ち、`bindingRefs: []`。ワークスペースの状態は`failed`、`passed`、`failed` |
| `MULTI-076-17` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-050（存在しないTECH-999と`platform::TECH-051`を`requires`）、REQ-053、REQ-060（`platform::TECH-061`を`requires`）、TECH-063。`platform`のTECH-051が`web::REQ-053`を`refines`し、TECH-061が`web::TECH-063`を`requires`する（どちらもルートからメンバーへの向き）。REQの3件は`MUST`1件とテスト対応を持つ（`apps/web`で実行） | check --full --base HEAD | failed／1 | `check`は強い関係の閉包で到達した他のワークスペースの文書も完全検査する（`check` §6）ので、`platform`のTECH-051の`relations.refines`とTECH-061の`relations.requires`の`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）を返す。診断は`platform`の2件と、`web`のREQ-050の`SPEC-RELATION-MISSING-001`（`evidence`は`TECH-999`）の計3件。`checkedDocumentCount`は6（`web`の4文書と`platform`の2文書。`check`の強い関係の閉包は向きに反するエッジの先を辿らない（§4.2の2026-12-05の追記）が、この入力では参照先が作業ワークスペースの文書なので件数は変わらない。辿らないことで件数が変わる形は`MULTI-076-33`）、`checkedStatementCount`は3 |
| `MULTI-076-18` | `MULTI-076-17`と同じ入力（`apps/web`で実行） | context REQ-050 --purpose interpret | failed／1 | `context`は閉包に入った他のワークスペースの文書については閉包を構成する`requires`のエッジの向きだけを検査する（§4.2、関係・トレースモデル §6.3）ので、`platform`のTECH-051の`refines`の違反は返さない。診断は起点の`SPEC-RELATION-MISSING-001`（`evidence`は`TECH-999`）の1件だけ。`unresolvedStrongRelations`は1 |
| `MULTI-076-19` | `MULTI-076-17`と同じ入力（`apps/web`で実行） | context REQ-060 --purpose interpret | failed／1 | 閉包に入った他のワークスペースの文書の、閉包を構成する`requires`は検査する。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, platform, .spec/technical/TECH-061.md, relations.requires}`、summary「ルートワークスペースからメンバーwebへの関係型requiresは許可されません」、`evidence`は`web::TECH-063`）。`unresolvedStrongRelations`は1（§4.2の2026-12-05の追記） |
| `MULTI-076-20` | `MULTI-076-17`と同じ入力（`.`で実行） | verify web::REQ-050 | failed／1 | `verify`も`context`と同じ範囲。検証対象の`diagnostics`は`SPEC-RELATION-MISSING-001`の1件だけで、`platform`のTECH-051の`refines`の違反は返さない。`contextDigest: null`、`bindingRefs: []` |
| `MULTI-076-21` | `MULTI-076-17`と同じ入力（`.`で実行） | verify web::REQ-060 | failed／1 | `MULTI-076-19`と同じ`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件を検証対象の`diagnostics`に返す。`contextDigest: null`、`bindingRefs: []`、テストを起動しない |
| `MULTI-076-22` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-070（`MUST`1件、テスト対応あり）が`api::TECH-271`を`requires`し、`api`のTECH-271が状態`proposed`のADR-272を`requires`する（`apps/web`で実行） | context REQ-070 --purpose interpret | failed／1 | 向きに反するエッジは`skip-edge`で、その先を辿らない（§4.2）。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`relations.requires`、`evidence`は`api::TECH-271`）だけで、辿れば返るTECH-271の`CTX-RELATION-TYPE-001`は返さない。`unresolvedStrongRelations`は1（§4.2の2026-12-05の追記） |
| `MULTI-076-23` | `MULTI-076-22`と同じ入力（`.`で実行） | verify web::REQ-070 | failed／1 | `verify`も同じ。検証対象の`diagnostics`は`SPEC-MULTI-DIRECTION-001`の1件だけ。`contextDigest: null`、`bindingRefs: []` |
| `MULTI-076-24` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`platform`のREQ-030が`api::REQ-130`を`requires`し、`api`のREQ-130が`platform::REQ-030`を`requires`する（どちらも`MUST`1件。`.`で実行） | context REQ-030 --purpose interpret | failed／1 | 向きに反するエッジは循環の検査に含めない（§4.2）。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, platform, .spec/requirements/REQ-030.md, relations.requires}`）だけで、`CTX-CYCLE-001`は返さない。`unresolvedStrongRelations`は1（§4.2の2026-12-05の追記） |
| `MULTI-076-25` | `MULTI-076-24`と同じ入力（`services/api`で実行） | context REQ-130 --purpose interpret | failed／1 | 起点`api::REQ-130`の`requires`は許可される。閉包に入った他のワークスペースの文書`platform::REQ-030`の`requires`は閉包を構成するので向きを検査し、`MULTI-076-24`と同じ`SPEC-MULTI-DIRECTION-001`の1件を返す。そのエッジを介した循環は`CTX-CYCLE-001`にしない。`unresolvedStrongRelations`は1（§4.2の2026-12-05の追記）。`workspace`は`api`（`services/api`） |
| `MULTI-076-26` | `MULTI-076-24`と同じ入力（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | `check`も向きに反するエッジを循環の検査に含めない。`platform`の`diagnostics`は`SPEC-MULTI-DIRECTION-001`の1件だけで、`api`は`passed`。`CTX-CYCLE-001`は返さない。件数は`platform`が1・1、`api`が1・1、`web`が0・0 |
| `MULTI-076-27` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件、テスト対応あり）。`api`のTECH-002が`web::REQ-001`を`refines`し、`web`のTECH-003が`api::TECH-002`を`refines`する（どちらも参照先は存在し、型の組も適合する。`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | 下方向の具体化で、起点ワークスペースの文書が下方向に辿る閉包の文書（`api::TECH-002`は具体化文書）を向きに反して`refines`する場合も向きを検査する（§4.2の2026-12-05の追記）。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/technical/TECH-003.md, relations.refines}`、summary「メンバーから別のメンバーapiへの関係型refinesは許可されません」、`evidence`は`api::TECH-002`）。`web::TECH-003`は具体化文書として閉包に入れない。閉包に入った他のワークスペースの文書`api::TECH-002`の`refines`は検査しない（§4.2、関係・トレースモデル §6.3）ので、その違反は返さない。`contextDigest: null`、`unresolvedStrongRelations`は1、`workspaces`は`web`だけ |
| `MULTI-076-28` | `MULTI-076-27`と同じ入力（`apps/web`で実行） | verify REQ-001 | failed／1 | `verify`も作業ワークスペースの文書の下方向の`refines`を検査する（§4.2の2026-12-05の追記）。検証対象`web::REQ-001`の`diagnostics`は`MULTI-076-27`と同じ`SPEC-MULTI-DIRECTION-001`の1件だけ。`contextDigest: null`、`statements: []`、`bindingRefs: []`、テストを起動しない。`workspace`は`web` |
| `MULTI-076-29` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件、テスト対応あり）、状態`open`のTASK-001（`REQ-001:AC-01`を`addresses`し、TASK-002を`requires`する）、状態`done`のTASK-002（別のメンバーの`api::REQ-900:AC-01`を`addresses`する。向きに反するが、型の組は適合する）。`api`の状態`draft`のREQ-900（`MUST`1件。`apps/web`で実行） | verify TASK-001 | blocked／2 | `verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書は、起点ワークスペースの文書でも`requires`のエッジだけの向きを検査し、そのほかのエッジは辿る（§4.2の2026-12-05の追記、関係・トレースモデル §6.3）。TASK-002の`addresses`は検査せずに辿り、その先の`api::REQ-900`の通常の適用可能性の検査で`CTX-STATE-001`（`error`、`blocked`）の1件（summary「api::REQ-900は状態draftのため目的verifyに適用できません」、`source`は`{file, api, .spec/requirements/REQ-900.md}`）。`SPEC-MULTI-DIRECTION-001`は返さない。検証対象`web::TASK-001`は`blocked`、`contextDigest: null`、`statements: []`、`bindingRefs: []`、テストを起動しない |
| `MULTI-076-30` | `MULTI-076-29`と同じ入力（`apps/web`で実行） | context TASK-001 --purpose verify | blocked／2 | 目的`verify`の`context`も同じ範囲。最上位の`diagnostics`は`MULTI-076-29`と同じ`CTX-STATE-001`の1件だけ。`contextDigest: null`、`documents`は空、`resolution.complete: false`、`unresolvedStrongRelations`は0、`workspaces`は`web`だけ |
| `MULTI-076-31` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件）が別のメンバーの`api::REQ-500`を`refines`し、`api`のREQ-500（`MUST`1件）が`TECH-600`を`requires`する。`api`の`TECH-600`は`TECH-600.md`と`TECH-600-copy.md`の2ファイルにある（`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | 重複を返す範囲の「閉包を作るときに辿るID」（関係・トレースモデル §5.1）に、向きに反すると判定したエッジの参照先を含めない（§4.2の2026-12-05の追記）。診断は`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/requirements/REQ-001.md, relations.refines}`、`evidence`は`api::REQ-500`）だけで、`SPEC-ID-DUPLICATE-001`は返さない。`contextDigest: null`、`unresolvedStrongRelations`は1 |
| `MULTI-076-32` | `MULTI-076-31`と同じ入力（`apps/web`で実行） | check REQ-001 --base HEAD | failed／1 | `check`の閉包で辿る他のワークスペースの重複も同じ（§4.2の2026-12-05の追記）。作業ワークスペース`web`に重複はない。診断は`MULTI-076-31`と同じ`SPEC-MULTI-DIRECTION-001`の1件だけで、`SPEC-ID-DUPLICATE-001`は返さない。`checkedDocumentCount`は1、`checkedStatementCount`は1。`scope: selected`、`workspace`は`web` |
| `MULTI-076-33` | `MULTI-076-01`と同じ入力（`apps/web`で実行） | check --full --base HEAD | failed／1 | `check`の強い関係の閉包（`check` §3）も、向きに反すると判定したエッジの先を辿らない（§4.2の2026-12-05の追記）。`web`の4文書の`SPEC-MULTI-DIRECTION-001`の4件（`MULTI-076-01`の`web`と同じ）を返し、`api::REQ-201`を完全検査の対象に入れない。`checkedDocumentCount`は4、`checkedStatementCount`は1（REQ-014の規範文）。`scope: full`、`workspace`は`web` |
| `MULTI-076-34` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件、テスト対応あり）が`platform::TECH-100`を`requires`し、`platform`のTECH-100が`api::REQ-003`（`MUST`1件）を`refines`する（ルートからメンバーへの違反だが、閉包に入った他のワークスペースの文書の`refines`なので`context`と`verify`は検査せずに辿る。`api::REQ-003`は上方向の参照だけで閉包に入る）。状態`open`のTASK-001が`REQ-001:AC-01`を`addresses`しTASK-002を`requires`し、状態`done`のTASK-002が`REQ-002:AC-01`を`addresses`し、`web`のREQ-002（`MUST`1件）が`api::REQ-003`を`supersedes`する（向きに反し、型の組は適合する。`apps/web`で実行） | verify TASK-001 | blocked／2 | REQ-002は起点のTASKの`requires`で着き、コンテキストへ含めない文書なので、起点ワークスペースの文書でも`requires`のエッジだけの向きを検査し、`supersedes`は検査しない（§4.2の2026-12-05の追記）。REQ-002は閉包の文書`api::REQ-003`の有効な後継で、`CTX-STATE-SUPERSEDED-001`（`error`、`blocked`）の1件（summary「依存先api::REQ-003はweb::REQ-002に置換されています」、`source`は`{file, api, .spec/requirements/REQ-003.md}`）。`SPEC-MULTI-DIRECTION-001`は返さない。検証対象`web::TASK-001`は`blocked`、`contextDigest: null`、`bindingRefs: []` |
| `MULTI-076-35` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件、テスト対応あり）が`platform::TECH-100`を`requires`し、`platform`のTECH-100が`api::REQ-003`（`MUST`1件）を`refines`する（ルートからメンバーへの違反だが、閉包に入った他のワークスペースの文書の`refines`なので`context`と`verify`は検査せずに辿る。`api::REQ-003`は上方向の参照だけで閉包に入る）。閉包の外の`web`のREQ-009（`MUST`1件、状態`approved`）が`api::REQ-003`を`supersedes`する（向きに反し、型の組は適合する。`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | 起点ワークスペースの文書が閉包の文書を向きに反して`supersedes`する参照（置換の後継を逆向きに探す参照）は、閉包の外の文書でも検査する（§4.2の2026-12-05の追記）。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/requirements/REQ-009.md, relations.supersedes}`、summary「メンバーから別のメンバーapiへの関係型supersedesは許可されません」、`evidence`は`api::REQ-003`）。REQ-009を後継として扱わないので、`CTX-STATE-SUPERSEDED-001`は返さない。`contextDigest: null`、`unresolvedStrongRelations`は1 |
| `MULTI-076-36` | `MULTI-076-35`と同じ入力（`apps/web`で実行） | verify REQ-001 | failed／1 | `verify`も同じ。検証対象`web::REQ-001`の`diagnostics`は`MULTI-076-35`と同じ`SPEC-MULTI-DIRECTION-001`の1件だけ。`contextDigest: null`、`bindingRefs: []`、テストを起動しない |
| `MULTI-076-37` | `MULTI-076-35`の入力で、`api`のREQ-003が`web::REQ-009`を`supersedes`する（向きに反するエッジを含めれば`supersedes`の連鎖の循環になる。`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | 向きに反すると判定した`supersedes`は循環の検査にも含めない（§4.2の2026-12-05の追記）ので、循環はない。診断は`MULTI-076-35`と同じ`SPEC-MULTI-DIRECTION-001`の1件だけ。閉包に入った他のワークスペースの文書`api::REQ-003`の`supersedes`は検査しない（§4.2、関係・トレースモデル §6.3）。`unresolvedStrongRelations`は1 |
| `MULTI-076-38` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件）を`api`のTECH-002が`refines`し、`web`の状態`draft`のTECH-004が`api::TECH-002`を`refines`する（`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | 目的`interpret`で状態`draft`の文書を`advisory`として取り込む場合も、下方向に辿る閉包の文書への`refines`の向きを検査する（§4.2の2026-12-05の追記）。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/technical/TECH-004.md, relations.refines}`、`evidence`は`api::TECH-002`）。TECH-004を閉包に含めない。`api::TECH-002`の`refines`は検査しない。`contextDigest: null`、`unresolvedStrongRelations`は1 |
| `MULTI-076-39` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件、テスト対応あり）が`platform::TECH-100`を`requires`し、`platform`のTECH-100が`api::REQ-003`（`MUST`1件）を`refines`する（ルートからメンバーへの違反だが、閉包に入った他のワークスペースの文書の`refines`なので`context`と`verify`は検査せずに辿る。`api::REQ-003`は上方向の参照だけで閉包に入る）。`web`のTECH-005が`api::REQ-003`を`refines`する（向きに反し、型の組は適合する。`apps/web`で実行） | context REQ-001 --purpose interpret --detail compact | passed／0 | 上方向の参照だけで閉包に入った文書は下方向に辿らないので、その文書への`refines`は検査しない（§4.2の2026-12-05の追記）。診断は0件。`documents`は`web::REQ-001`（`root`）、`platform::TECH-100`（`constraint`、`reachedBy`は`requires:web::REQ-001`）、`api::REQ-003`（`refinement`、`reachedBy`は`refines:platform::TECH-100`）の3件で、TECH-005を含めない。`resolution.workspaces`は`web`、`api`、`platform`、`crossWorkspaceEdges`は`platform::TECH-100`→`api::REQ-003`（`refines`。向きを検査しないエッジは従来どおり収録する。§4.2、§6）と`web::REQ-001`→`platform::TECH-100`（`requires`）の2件。`contextDigest`は2系統の参照計算の値 |
| `MULTI-076-40` | `MULTI-076-39`と同じ入力（`apps/web`で実行） | verify REQ-001 | passed／0 | `verify`も同じ。検証対象`web::REQ-001`は`passed`、`statements`は`web::REQ-001:AC-01`、`bindingRefs`は`web::frontend`、`contextDigest`は目的`verify`の2系統の参照計算の値（閉包は`MULTI-076-39`と同じ3件）。`web::frontend`は`tests/t001.py`を実行する |
| `MULTI-076-41` | `MULTI-076-39`と同じ入力（`.`で実行） | check --all-workspaces --base HEAD | failed／1 | 対照: 全体の`check`はすべての文書のエッジを検査するので、`platform`のTECH-100の`refines`（summary「ルートワークスペースからメンバーapiへの関係型refinesは許可されません」）と`web`のTECH-005の`refines`の`SPEC-MULTI-DIRECTION-001`を各1件返す（`evidence`はどちらも`api::REQ-003`）。件数は`platform`が1・0、`api`が1・1、`web`が2・1 |
| `MULTI-076-42` | `MULTI-076-34`の入力で、`api`のREQ-003が`web::REQ-002`を`supersedes`する（どちらの`supersedes`も向きを検査しないので、`supersedes`の連鎖の循環になる。`apps/web`で実行） | verify TASK-001 | failed／1 | 起点のTASKの`requires`で着く文書の`supersedes`は検査せずに辿る（§4.2の2026-12-05の追記）ので、循環の検査に含める。`supersedes`の連鎖の循環は禁止される（関係・トレースモデル §4）。コンテキストへ含める閉包の文書`api::REQ-003`の宣言に`CTX-CYCLE-001`（`error`、`failed`、summary「関係型supersedesに禁止された循環があります」、`source`は`{file, api, .spec/requirements/REQ-003.md, relations.supersedes}`）の1件。コンテキストへ含めない`web::REQ-002`の宣言には返さない（関係・トレースモデル §6.3）。`api::REQ-003`と`web::REQ-002`は互いの有効な後継なので、`CTX-STATE-SUPERSEDED-001`（`error`、`blocked`）を2件（「依存先api::REQ-003はweb::REQ-002に置換されています」の`source`は`{file, api, .spec/requirements/REQ-003.md}`、「依存先web::REQ-002はapi::REQ-003に置換されています」の`source`は`{file, web, .spec/requirements/REQ-002.md}`）。検証対象`web::TASK-001`は`failed`、`contextDigest: null`、`bindingRefs: []` |
| `MULTI-076-43` | ルート`platform`（`.`）、メンバー`web`（`apps/web`）、`api`（`services/api`）。`web`のREQ-001（`MUST`1件、テスト対応あり）が`platform::TECH-100`を`requires`し、`platform`のTECH-100が`api::REQ-003`（`MUST`1件）を`refines`する（`api::REQ-003`は上方向の参照だけで閉包に入る）。閉包の外の`web`の状態`draft`のREQ-009（`MUST`1件）が`api::REQ-003`を`supersedes`する（向きに反し、型の組は適合する。`apps/web`で実行） | verify REQ-001 | failed／1 | 閉包の外の起点ワークスペースの文書の向きに反する`supersedes`の検査は、宣言そのものに対して行い、宣言した文書の状態を問わない（§4.2の2026-12-05の追記）。許可された向きでも置換の後継にならない`draft`の文書でも返す。検証対象`web::REQ-001`の`diagnostics`は`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/requirements/REQ-009.md, relations.supersedes}`、summary「メンバーから別のメンバーapiへの関係型supersedesは許可されません」、`evidence`は`api::REQ-003`）だけ。`contextDigest: null`、`statements`と`bindingRefs`は空、テストを起動しない |
| `MULTI-076-44` | `MULTI-076-43`の入力で、REQ-009の状態を`rejected`にする（`apps/web`で実行） | context REQ-001 --purpose interpret | failed／1 | `MULTI-076-43`と同じく、宣言した文書の状態を問わない（状態`rejected`）。`SPEC-MULTI-DIRECTION-001`（`error`、`failed`、`suggestedAction`は「ワークスペースをまたぐ契約はルートワークスペースのREQまたはTECHに置き、メンバーの文書からrefinesまたはrequiresで参照してください」）の1件（`source`は`{file, web, .spec/requirements/REQ-009.md, relations.supersedes}`、summary「メンバーから別のメンバーapiへの関係型supersedesは許可されません」、`evidence`は`api::REQ-003`）だけ。`contextDigest: null`、`documents`は空、`unresolvedStrongRelations`は1 |

`MULTI-012`では、不正な文書を所有するメンバーを`failed`、それを必要とする検証対象を
`SPEC-MULTI-DEPENDENCY-001`／`blocked`、独立した検証対象を通過とし、最上位は最悪値の`failed`に固定する。

## 8. 性能fixture

性能は適合fixtureとは別に、[品質属性と安全境界 §4](../../02.設計書/02_品質属性と安全境界.md#4-性能予算)の
基準fixtureと環境マニフェストで測定する。測定条件は、クリーンな作業ツリー、マニフェストに固定したストレージの種類（`storageClass`）、
ネットワークなし、`--report`なし、JSON出力、Coreの永続キャッシュなし、OSのファイルキャッシュを1回暖機した後の5回の中央値とする。
WSL2では、仮想ディスクを、ゲストから観測できない物理SSDとして推定しない。
性能fixtureはmatrixへ含めず、回帰検査として独立に運用する。

基準入力は、リポジトリのルートの[`fixtures/core/performance`](../../../fixtures/core/performance/README.md)に置く。バージョン管理した
データセットのマニフェスト、生成器のバージョン、期待する木構造のハッシュ値の3つが一致した生成した木構造だけを測定へ使用する。単一ワークスペースは
300 SPEC／1,000規範文／5,000関係、複合ワークスペースは20ワークスペース／1,000 SPEC／20,000関係とする。
測定するケース、固定したSLO、基準となる環境、観測結果のフィールドは、同じディレクトリのJSONを正とする。基準の比較キーと
一致しない実行は`not_comparable`であり、性能ゲートの成功または失敗へ数えない。

人間による完了時間、仕様記述時間、レビュー時間、欠陥検出数は、
[`fixtures/core/comparison`](../../../fixtures/core/comparison/README.md)のプロトコル、5件の比較タスク、非公開の正解表で
任意に測定できる。この測定はCoreのプロセスの実時間またはメモリの結果へ混ぜず、Core 1.0のGate Cまたは
リリースの条件にしない。有効な結果を取得するまでは、人の生産性に対する優位性を主張しない
（[ADR-058](../../02.設計書/10_決定記録/ADR-058_Gate-Cから比較タスクの実測を外す.md)）。

`limit + 1`の絶対上限のfixtureは性能SLOの対象ではなく、安全な停止だけを検査する。
