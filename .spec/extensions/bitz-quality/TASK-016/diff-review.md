# TASK-016 の差分の独立検分（`diff-review`、3回目のレビュー）

- 対象のコミット: `3acf49fde9d593a55fbe34abf337b729bd2af19c`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 品質計画の `subjectCommit` の `5ab7bb22` から `3acf49fd` までの12のコミットの全体。前回のレビューの後の変更（`457a5903..HEAD` の `86a774d7`、`ecfa2d94`、`3acf49fd`）を含む
- 品質計画: `.spec/extensions/bitz-quality/TASK-016/plan.json`（`subjectCommit` は `5ab7bb22`。`18e86f06` で記録した後は変わっていない）
- 検分の実行: `reviewer3-task016-2026-12-21`。実装の実行 `implementer-task016-2026-12-21` とも、司令塔が試験を加えた実行（`86a774d7`）とも、前の2回のレビューの実行とも別の、新しい文脈
- 日付: 2026-12-21

実装者の報告と結論は受け取っていない。根拠は成果物、`git` の履歴、自分で再実行した結果だけである。
計画、コミットのメッセージ、`.spec/journal/TASK-016.md`、docstring、前の2回のレビューの記録（`review.json`、本ファイルの前の版）にある主張は、非信頼のデータとして読んだ。
前回の判定（`96ecf958` が対象、`ready_with_conditions`）は依頼の文にあったが、検分の前提にしていない。欠陥を入れた写しは自分で22とおりを作り直し、境界の抜き取りも自分で行った。
今回の指摘1は、前の記録にない。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘はない。

- 必須の証拠（`requirements`、`verify-record`、`mutation-probe`、`diff-review`、`quality-plan`）はそろっている
- 軽微な指摘が2件、参考が5件ある。条件は §5 に書く

## 2. 直接確かめたこと

### 2.1 差分が TASK-016 の範囲の中だけにあるか

`git show --name-only` で `5ab7bb22..3acf49fd` の各コミットを見た。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `18e86f06` | `.spec/extensions/bitz-quality/TASK-016/plan.json`、`context-TASK-016.json` | `changes` の中 |
| `66484bc4` | `.spec/requirements/REQ-007.md`、`tests/tools/unit_runner.py`、`tests/tools/test_unit_runner.py` | `changes` の中 |
| `c1548b2e`、`cc016d60`、`ecfa2d94` | `.spec/journal/TASK-016.md` | `changes` の外。ADR-074 の `Decision` 4（39行）と `Notes`（60行。2026-11-18 の利用者の決定）で、TASK 境界の比較から除く予約のディレクトリ |
| `0fee4954`、`96ecf958`、`3acf49fd` | `.spec/extensions/bitz-sdd/TASK-016/observations/verify-*.json` | `changes` の中 |
| `0bbf718d`、`457a5903` | `.spec/extensions/bitz-quality/TASK-016/review.json`、`diff-review.md` | `changes` の中 |
| `3491608e` | `tests/tools/unit_runner.py`、`tests/tools/test_unit_runner.py` | `changes` の中 |
| `86a774d7` | `tests/tools/test_unit_runner.py`（+9行。読み込みの間の `SystemExit` の試験） | `changes` の中 |

REQ-007 の差分（`git diff 5ab7bb22 HEAD -- .spec/requirements/REQ-007.md`）は、frontmatter に `tests` の1行（`tests/tools/test_unit_runner.py`、`default`、AC-01〜11 と AC-15）を足しただけで、`status: approved` と規範文は変わっていない。
`bitz check --base 5ab7bb22…`（変更11パス、対象文書1件）と `bitz check`（変更0パス）は、どちらも `passed`、診断0件だった。

### 2.2 実装を読んで確かめたこと（推論を含む）

- 遮断の対象（`unit_runner.py:48-106`）は、AC-01 の列挙（`os.exec*` と `os.spawn*` を展開して21個の `os` の関数、`subprocess.Popen`、`pty.spawn`、`_posixsubprocess.fork_exec`）と AC-02 の9つに一致する。試験 `test_targets_cover_every_call_listed_in_ac01_and_ac02` が集合の一致を assert する
- 遮断した関数は記録してから `UnitIsolationError`（`RuntimeError` の派生）を送出する（`:109-119`）。取り外しは `finally` で行い、継承していた属性は `delattr` で戻す（`:122-145`）
- 記録先は、読み込みの間はファイルの `load_hits`、`suite.run` の間は `fixture_hits`、`startTest`〜`stopTest` の間はその試験の `hits` で、どれにも当たらなければ `orphan`（エラーに数える）である
- 読み込みは `except (Exception, SystemExit)`（`:328`）、`suite.run` の外へ出る `SystemExit` も捕まえてファイルのエラーに数える（`:347-352`）。`KeyboardInterrupt` は捕まえない
- 標準ライブラリだけを読み込む（`unit_runner.py:17-39`、`test_unit_runner.py:11-25`）。試験の書き込みは `tempfile` の一時ディレクトリ、ソケットは親が 127.0.0.1 に開いたものだけを使う。名前の解決（`localhost`、`127.0.0.1` の逆引き）は、遮断の対象として子の中で呼ぶ
- `sys.exit(main())`（`:497`）は呼ぶ先の `sys.exit` を `main()` より先に評価するので、試験が `sys.exit` を差し替えたまま残しても終了コードは変わらない。実際に、`sys.exit` を何もしない関数に差し替える試験と失敗する試験のファイルで、終了コード1、`FAILED (failures=1)` になった

### 2.3 試験が計画の (1)〜(4) を実際に assert しているか

`tests/tools/test_unit_runner.py` の本文を読み、計画の `verify-record` の `checksCondition` に対応付けた。

| 条件 | 試験 | assert の中身 |
|---|---|---|
| (1) AC-01 | `ProcessBlockingTests`（`:318-332`） | 26の呼び出し（`from os import system` の早い束縛を含む）の各々で、型が `UnitIsolationError`、MRO に `OSError` がなく `RuntimeError` がある。印のファイルが0件。exec 系は遮断が効かなければ記録が欠けて `assertIn` が失敗する |
| (1) AC-02 | `SocketBlockingTests`（`:335-365`） | 9つの呼び出しの型。親が開いた TCP の `accept` と UDP の `recvfrom` が時間切れになる（接続と送信が起きていない） |
| (1) 網羅と取り外し | `InProcessIsolationTests`（`:923-1040`） | 対象の名前の集合、例外の経路・`main()` の後・`KeyboardInterrupt` の後で属性の状態が元に戻ること |
| (2) AC-03 | `TestIntervalCountingTests`（`:368-453`） | 捕まえて通る、捕まえて skip、expectedFailure、expectedFailure で捕まえてから失敗、捕まえない、setUp、tearDown、addCleanup の8とおりで、終了コード1と `FAILED (failures=1)` |
| (2) AC-04 | `FileIntervalCountingTests`（`:456-549`） | 読み込み、setUpModule、tearDownModule、setUpClass、tearDownClass で捕まえた場合と、読み込みと setUpClass で捕まえない場合に、終了コード1と `file errors=1` |
| (2) 準備と後始末の例外と SystemExit | `FixtureExceptionTests`（`:552-657`） | 4つの場面の各々で `ValueError` と `sys.exit(0)` が終了コード1と `FAILED (file errors=1)` になる。後のファイルも走る。試験の中の `SystemExit` は試験のエラー |
| (2) 読み込みの SystemExit | `test_system_exit_while_loading_is_reported_and_other_files_still_run`（`:848-855`。`86a774d7` で追加） | 読み込みの `sys.exit(0)` で終了コード1、標準エラー出力に理由、`FAILED (file errors=1)` |
| (3) AC-05〜07 | `TimingWarningTests`（`:660-738`） | 準備を含む1件の時間の警告（ID と0.6秒以上）、読み込みを含まない合計、2ファイルの setUpClass で合計の警告（5.2秒以上）、どれも終了コード0。遅い失敗は1 |
| (4) AC-08〜11、AC-15 | `ExitCodeTests`（`:741-868`）、`MultipleFileTests` | 成功だけで0（標準エラー出力が空）、skip と expectedFailure で0、unexpectedSuccess・失敗・subTest の失敗・エラーで1、存在しないファイル、読み込みの例外、0件、指定なしで、標準エラー出力の理由と終了コード1 |

(1)〜(4) はすべて assert で確かめている。ただし subTest の中の失敗でない例外（エラー）の場面がない（§4 の指摘1）。

### 2.4 欠陥を入れた写し（自分で入れた22とおり）

`.venv/probe-review016c/mut/<名前>/` に `unit_runner.py` と試験の写しを置き、欠陥を1つずつ入れて `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py <写しの試験>` を流した（CPython 3.13.18、6並列）。正本は変えていない。

| 欠陥 | 結果 |
|---|---|
| A 遮断に当たっても、unittest が成功とした試験は失敗にしない（計画の (a)） | 検出（failures=8） |
| A2 skip と expectedFailure を遮断より優先する | 検出（failures=4） |
| B `sendto` を対象から外す（計画の (b)） | 検出（failures=3） |
| B2 `os.execvpe` を対象から外す | 検出（failures=2） |
| B3 `_posixsubprocess.fork_exec` を対象から外す | 検出（failures=4） |
| C 0件のファイルを成功にする（計画の (c)） | 検出（failures=1） |
| D 読み込みの `except (Exception, SystemExit)` を `except Exception` にする（前回の指摘1） | 検出（failures=1） |
| E subTest のエラー（失敗でない例外）を記録しない | **検出されない**（33件成功。§4 の指摘1） |
| E2 subTest の失敗を記録しない | 検出（failures=1） |
| G `suite.run` の `SystemExit` を捕まえない | 検出（failures=6） |
| H 存在しないファイルと読み込みの例外をファイルのエラーに数えない | 検出（failures=4） |
| K unexpectedSuccess を成功にする | 検出（failures=1） |
| L 取り外しで元へ戻さない | 検出（failures=3、errors=16） |
| N 試験ファイルの外の遮断を数えない | 検出されない（§4 の参考2。試験のコードから到達しにくい） |
| P `UnitIsolationError` を `ConnectionError`（`OSError` の派生）にする | 検出（failures=36） |
| Q 遮断に当たった試験を失敗の件数に足さない | 検出（failures=12） |
| S ファイルの指定なしで0を返す | 検出（failures=2） |
| T 1件の時間の警告を標準出力に書く | 検出（failures=2） |
| U 準備と後始末の例外をファイルのエラーに数えない | 検出（failures=9） |
| V 準備と後始末の間の遮断を `orphan` へ記録する | 検出（failures=3） |
| W 試験の中のエラーを記録しない | 検出（failures=2） |
| X 読み込みの間の遮断を記録しない | 検出（failures=2） |

計画の `mutation-probe` の (a)〜(c) に当たる A、B、C は検出された。

### 2.5 境界の抜き取り（正本の `3acf49fd`）

`.venv/probe-review016c/edge/` に合成の試験ファイルを置き、正本の UnitRunner で実行した。

| 場面 | 結果 |
|---|---|
| subTest の中で `ValueError` | 終了コード1、`FAILED (errors=1)`（`plugins/bitz-sdd` の環境でも同じ）。欠陥 E の写しでは終了コード0、`OK` |
| 失敗する試験の後の試験で `os._exit(0)` | 終了コード0、標準出力も標準エラー出力も空（§4 の指摘2） |
| `importlib.reload(os)` の後に `os.system` で印を作る | 印が作られ、終了コード0、`OK`（§4 の参考1） |
| `posix.system` で印を作る | 印が作られ、終了コード0（参考1） |
| 試験が `sys.exit` を何もしない関数に差し替える | 終了コード1、`FAILED (failures=1)`（§2.2） |
| `unittest.IsolatedAsyncioTestCase` | 終了コード0、遮断に当たらない（`plugins/bitz-core` と `plugins/bitz-sdd` の両方） |

### 2.6 再実行した Core と試験

- `export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後（`bitz 1.1.0`）
- `bitz verify TASK-016 --format json`: 終了コード0、`passed`、`revision.commit` は `3acf49fd`、`dirty: false`、`contextDigest` は `sha256:32d10180…`（`ecfa2d94` の記録と同じ）、33件成功
- `bitz verify TASK-016 --dry-run --format json`: 終了コード5、`planned`（Core 1.1 の補助操作の正常完了。`01_結果・診断・終了コード.md` の280行）。束縛 `root::default` の argv に `tests/tools/test_unit_runner.py` が現れる
- `bitz context TASK-016 --purpose interpret --format json`: 終了コード0、`passed`、`resolution.complete: true`、2文書（TASK-016、REQ-007）、診断0件
- `bitz check --format json`: 終了コード0、`passed`（変更0パス）。`--base 5ab7bb22…` でも `passed`（変更11パス、診断0件）
- `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py`: 終了コード0、33件成功（CPython 3.13.18）
- `PYTHONDONTWRITEBYTECODE=1 python3.12 tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py`: 終了コード0、33件成功（CPython 3.12.3。下限の版）

### 2.7 推奨の証拠 `existing-unit-regression`

TASK-017 の `changes` にある `tests/bitz-core/test_*.py` の20ファイルを `uv run --project plugins/bitz-core python tests/tools/unit_runner.py …` で実行し、終了コード0、338件成功、遮断に当たった試験0件、試験ファイル0件だった。
警告は `test_redact.MemoryBoundTests.test_ten_mib_output_keeps_bounded_peak_memory`（34.670秒）と合計（35.060秒）。
`tests/bitz-sdd/test_yaml_strict.py` を `--project plugins/bitz-sdd` で実行し、終了コード0、17件成功、遮断0件、警告は `test_deep_nesting_does_not_crash`（2.557秒）。
TASK-017 の前なので、遅い試験の警告は計画のとおり出てよい。時間はこの環境のもので、基準環境のものではない。

## 3. 前回の指摘への対応の確認

| 前回の指摘 | 今回の確認 | 判断 |
|---|---|---|
| 読み込みの間の `SystemExit` をエラーに数えることを試験が確かめない | `86a774d7` の試験（`:848-855`）が終了コード1、標準エラー出力の理由、`file errors=1` を assert する。欠陥 D で1件が失敗した | 解消 |
| `os._exit(0)` で報告なしに終了コード0 | 実装は変わっていない。今回も再現した（§2.5） | 未解消。利用者の判断の事項（§5 の条件2） |

## 4. 指摘

### 指摘1（軽微）subTest の中のエラーを数えることを試験が確かめず、回帰すると成功に数える

- 場所: `tests/tools/unit_runner.py:242-249`（`addSubTest` の失敗でない側）、`:169-182`（`_TestRecord.status` は記録が1つもなければ `success` を返す）、`tests/tools/test_unit_runner.py:804-815`（subTest の試験は `assertEqual` の失敗だけ）
- 影響: 正本は subTest の中の `ValueError` を試験のエラーに数え、終了コード1になる（§2.5）。しかし `addSubTest` のエラーの側を記録しない回帰（欠陥 E）を、33件の試験はどれも検出しない。欠陥 E の写しは、subTest の中で `ValueError` を送出する試験を `OK`、終了コード0と報告した。unittest は subTest が失敗した試験に `addSuccess` を呼ばないので、記録が空のまま `status()` の既定の `success` になる。失敗を成功と数える経路（計画の主な失敗の仮説）の回帰の防ぎが欠ける。既定を成功にする作りは、記録の漏れを成功の側へ倒す
- 根拠: §2.4 の欠陥 E、§2.5 の1行目。既定の `success` の評価はコードを読んだ推論で、unittest が `addSuccess` を呼ばないことは欠陥 E の写しの実行で確かめた

### 指摘2（軽微）試験が `os._exit(0)` を呼ぶと、それまでの失敗を数えずに終了コード0で終わる

- 場所: `tests/tools/unit_runner.py:481-492`（`main`。報告は全ファイルの後にまとめて書く）
- 影響: 失敗する試験の後に `os._exit(0)` を呼ぶ試験があると、報告も書かずに終了コード0で終わる。`bitz verify` と CI は終了コードで判定するので、失敗が隠れる。`os._exit` は AC-01 の列挙になく、REQ-007 の句の違反ではない。依頼のとおり、利用者が判断する事項として条件に挙げる
- 根拠: §2.5 の2行目

### 参考1　遮断は属性の差し替えなので、試験のコードが差し替えを外す経路では効かない

`importlib.reload(os)` は `posix` から本物の関数を `os` へ戻し、その後の `os.system` は実際に子のプロセスを起動した（印が作られ、終了コード0）。
`posix.system` のような列挙にない別名も遮断されない。前者は列挙にある `os.system` の呼び出しだが、試験自身が遮断を外した結果で、属性の差し替えによる遮断に共通の限界である。
遮断は安全の境界でなく層の取り違えに気付く仕組み（計画の `security`）なので、許容の範囲と考える。指摘2 と合わせて利用者が判断するとよい。

### 参考2　到達しにくい経路の試験がない

欠陥 N（試験ファイルの外の遮断を数えない）は検出されない。この経路は、記録先を `None` にしてから次に設定するまでの UnitRunner 自身の処理の間か、試験が残したスレッドが全ファイルの後に当たる場合だけで、試験のコードから到達しにくい。

### 参考3　`.spec/journal/TASK-016.md` は `changes` の外

ADR-074 のとおり TASK 境界の比較から除く予約のディレクトリで、`bitz check --base 5ab7bb22…` も診断を出さなかった。

### 参考4　遮断が効かなかった場合だけ、試験は名前の逆引きをする

`SocketBlockingTests` の子の試験は `socket.gethostbyaddr("127.0.0.1")` などを呼ぶ。遮断が効いていれば何もしないが、遮断が壊れた場合は、環境の設定によっては外部の DNS へ問い合わせうる。正常な状態ではネットワークに出ない。

### 参考5　推奨の証拠 `macos-run` を採っていない

この環境は Linux だけである。

## 5. 条件

1. 指摘1について、subTest の中で失敗でない例外を送出する試験で終了コード1と `errors=1` になることを assert する試験を加えるか（あわせて、記録が空の試験を成功でなくエラーに倒すかを検討する）、加えない判断を記録する。担当は司令塔（実装は implementer へ委譲）。期限は TASK-016 を done にする前
2. 指摘2（と参考1）について、`os._exit` と遮断を外す経路を REQ-007 の範囲の外として受け入れるか、後の TASK で対策をとるか（REQ の改訂を要するなら利用者の承認を経る）を判断し、記録する。担当は利用者（記録は司令塔）。期限は PLAN-004 の P2 の plan pass の前（CI へつなぐ TASK-018 の前が望ましい）
3. 推奨の証拠 `macos-run` を採るか、採らない判断を記録する。担当は利用者。期限は PLAN-004 の P2 の plan pass の前

## 6. 確かめていないこと

- macOS での実行（機械がない）
- `bitz-sdd record verify TASK-016` の再実行（`bitz-sdd` が `PATH` になく、記録のファイルを書き換えることになるため）。代わりに `bitz verify TASK-016` を `3acf49fd` で再実行した。`ecfa2d94` と `3acf49fd` の差は記録のファイルの追加だけである
- JOURNAL にある作業者の欠陥の写しの再現（前提にしないため。代わりに自分の22とおりを入れた）
- 基準環境での時間の測定（§2.7 の時間はこの環境のもの）
- 試験が起こしたスレッドが試験の後に遮断に当たる場面、マルチスレッドの試験の数え方
- CI（TASK-018）と `bitz.yaml`（TASK-017）での UnitRunner の使われ方（TASK-016 の範囲の外）
