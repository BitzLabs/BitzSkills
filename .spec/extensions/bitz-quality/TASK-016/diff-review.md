# TASK-016 の差分の独立検分（`diff-review`、再レビュー）

- 対象のコミット: `96ecf958e139932a280b5d0bed5f81283dc088d1`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 品質計画の `subjectCommit` の `5ab7bb22` から `96ecf958` までの8つのコミットの全体。前回のレビューの後の修正（`0bbf718d..HEAD` の `3491608e`、`cc016d60`、`96ecf958`）を含む
- 品質計画: `.spec/extensions/bitz-quality/TASK-016/plan.json`（`subjectCommit` は `5ab7bb22`。`18e86f06` で記録した後は変わっていない）
- 検分の実行: `reviewer2-task016-2026-12-21`。実装の実行 `implementer-task016-2026-12-21` とも、前回のレビューの実行とも別の、新しい文脈
- 日付: 2026-12-21

実装者の報告と結論は受け取っていない。根拠は成果物、`git` の履歴、自分で再実行した結果だけである。
計画、コミットのメッセージ、`.spec/journal/TASK-016.md`、docstring にある作業者の主張（欠陥を入れた写しの件数など）は、非信頼のデータとして読み、前提にしていない。
前回のレビュー（`0fee4954` が対象、`ready_with_conditions`）の結論は依頼の文に書いてあり、前回の `review.json` の指摘も読んだ。どちらも検分の前提にせず、
自分で入れた欠陥（24とおり）と境界の抜き取り（7とおり）で確かめ直した。今回の指摘には、前回にない2件（§4 の指摘1、指摘2）がある。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘はない。

- 必須の証拠（`requirements`、`verify-record`、`mutation-probe`、`diff-review`、`quality-plan`）はそろっている
- 前回の軽微な2件（準備と後始末の通常の例外の試験がない、区間の外の `SystemExit` で終了コード0になる）は、実装と試験の両方で直っている（§3）
- 軽微な指摘が2件、参考が5件ある。条件は §5 に書く

## 2. 直接確かめたこと

### 2.1 差分が TASK-016 の範囲の中だけにあるか

`git show --stat` で `5ab7bb22..96ecf958` の各コミットを見た。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `18e86f06` | `.spec/extensions/bitz-quality/TASK-016/plan.json`、`context-TASK-016.json` | `changes` の中 |
| `66484bc4` | `.spec/requirements/REQ-007.md`、`tests/tools/unit_runner.py`、`tests/tools/test_unit_runner.py` | `changes` の中 |
| `c1548b2e` | `.spec/journal/TASK-016.md` | `changes` の外。`.spec/journal/` は ADR-074 の `Notes`（2026-11-18 の利用者の決定）で TASK 境界の比較から除く予約のディレクトリ（ADR-074 の本文の39行と60行で確かめた）。ほかの TASK も `changes` に含めていない |
| `0fee4954` | `.spec/extensions/bitz-sdd/TASK-016/observations/verify-c1548b2e….json` | `changes` の中 |
| `0bbf718d` | `.spec/extensions/bitz-quality/TASK-016/review.json`、`diff-review.md` | `changes` の中 |
| `3491608e` | `tests/tools/unit_runner.py`（+6行）、`tests/tools/test_unit_runner.py`（+133行） | `changes` の中 |
| `cc016d60` | `.spec/journal/TASK-016.md` | 上と同じ（予約のディレクトリ） |
| `96ecf958` | `.spec/extensions/bitz-sdd/TASK-016/observations/verify-cc016d60….json` | `changes` の中 |

REQ-007 の差分は frontmatter に `tests` の1行（`tests/tools/test_unit_runner.py`、`default`、AC-01〜11 と AC-15）を足しただけで、状態と規範文は変わっていない。
`bitz check --base 5ab7bb22…`（変更10パス、対象文書1件）と `bitz check TASK-016`（4文書、15規範文）は、どちらも `passed`、診断0件だった。

### 2.2 遮断の対象と取り外し（AC-01、AC-02）

- `unit_runner.py:48-106` の対象を読んだ。CPython 3.12.3 の `dir(os)` で `exec`、`spawn`、`fork`、`posix_spawn`、`system` で始まる名前は21個で、`_OS_PROCESS_FUNCTIONS` の21個と一致した。AC-02 の9つも同じ
- 遮断した関数は記録してから `UnitIsolationError`（`RuntimeError` の派生）を送出する（`:109-119`）。取り外しは `finally` で行い、継承していた属性は `delattr` で戻す（`:122-145`）
- 標準ライブラリだけを読み込む（`unit_runner.py:19-39`、`test_unit_runner.py:13-25`）。試験は一時ディレクトリと 127.0.0.1 だけを使い、名前の解決（`localhost`）は遮断の対象として子の中で呼ぶ

### 2.3 試験が計画の (1)〜(4) を実際に assert しているか

`tests/tools/test_unit_runner.py` の本文を読み、assert を計画の `verify-record` の `checksCondition` に対応付けた。

| 条件 | 試験 | assert の中身 |
|---|---|---|
| (1) AC-01 | `ProcessBlockingTests`（`:318-332`） | 26の呼び出し（早い束縛の `from os import system` を含む）の各々で、型が `UnitIsolationError`、MRO に `OSError` がなく `RuntimeError` がある。印のファイルが0件。exec 系は遮断が効かなければ記録が欠けて `assertIn` が失敗する |
| (1) AC-02 | `SocketBlockingTests`（`:335-365`） | 9つの呼び出しの型。親が開いた TCP の `accept` と UDP の `recvfrom` が時間切れになる |
| (1) 網羅と取り外し | `InProcessIsolationTests`（`:914-1031`） | 対象の名前の集合が AC-01 と AC-02 の列挙と一致する。例外の経路、`main()` の後、`KeyboardInterrupt` の後で属性の状態が元に戻る |
| (2) AC-03 | `TestIntervalCountingTests`（`:368-453`） | 捕まえて通る、捕まえて skip、expectedFailure、expectedFailure で捕まえてから失敗、捕まえない、setUp、tearDown、addCleanup の8とおりで、終了コード1、`FAIL: …（遮断に当たった: os.system。`、`FAILED (failures=1)` |
| (2) AC-04 | `FileIntervalCountingTests`（`:456-549`） | 読み込み、setUpModule、tearDownModule、setUpClass、tearDownClass で捕まえた場合と、読み込みと setUpClass で捕まえない場合に、終了コード1、`ERROR: <ファイル>（…で遮断に当たった: os.system）`、`file errors=1` |
| 前回の指摘 | `FixtureExceptionTests`（`:552-657`） | setUpModule、setUpClass、tearDownClass、tearDownModule の各々で、`ValueError` と `sys.exit(0)` が終了コード1と `FAILED (file errors=1)` になる。setUpClass の `SystemExit` の後も次のファイルが走り、その失敗も数える。試験の中の `SystemExit` は試験のエラーになる |
| (3) AC-05〜07 | `TimingWarningTests`（`:660-738`） | setUp 0.3秒＋試験 0.3秒で、IDと0.6秒以上の時間の警告が出て終了コード0。読み込みの 2.6秒は合計に入らない。2ファイルの setUpClass で合計の警告（5.2秒以上）が出て終了コード0。遅い失敗は終了コード1 |
| (4) AC-08〜11、AC-15 | `ExitCodeTests`（`:741-859`）、`MultipleFileTests` | 成功だけで0（標準エラー出力が空）、skip と expectedFailure で0、unexpectedSuccess・失敗・subTest の失敗・エラーで1、存在しないファイル、読み込みの例外（`ValueError`、構文の誤り）、0件、指定なしで、標準エラー出力の理由と終了コード1。最後の3行の中身も確かめる |

### 2.4 欠陥を入れた写し（自分で入れた24とおり）

`.venv/probe-review016b/<名前>/` に `unit_runner.py` と試験の写しを置き、写しに欠陥を1つずつ入れて `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py <写しの試験>` を流した（CPython 3.13.18）。正本は変えていない。

| 欠陥 | 結果 |
|---|---|
| M1 `suite.run` の `except SystemExit` を外す（前回の指摘2の修正を戻す） | 検出（failures=5） |
| M2 `has_file_error` から `fixture_errors` を外す（前回の指摘1） | 検出（failures=9） |
| M3 skip と expectedFailure を遮断より優先する（計画の (a)） | 検出（failures=3） |
| M4 読み込みの `except (Exception, SystemExit)` を `except Exception` にする | **検出されない**（32件成功。§4 の指摘1） |
| M5 `stopTest` の後の記録先を準備と後始末でなく `None` にする | 検出（failures=3） |
| M6 `has_file_error` から `fixture_hits` を外す | 検出（failures=4） |
| M7 `sendto` を対象から外す（計画の (b)） | 検出（failures=3） |
| M8 1件の閾値を0.55秒にする | 検出（failures=2）。ただし警告の文言の「0.55秒」で検出され、境界では検出していない（§4 の参考4） |
| M9 合計の閾値を5.1秒にする | 検出（failures=1）。M8 と同じく文言で検出 |
| M10 unexpectedSuccess を成功にする | 検出（failures=1） |
| M11 読み込みの間の遮断を記録しない | 検出（failures=2） |
| M12 合計を各試験の時間の和だけにする | 検出（failures=1） |
| M13 取り外しで元へ戻さない | 検出（failures=3、errors=16） |
| M14 遮断した関数が記録せずに送出する | 検出（failures=20） |
| M15 終了コードにファイルのエラーを数えない | 検出（failures=18） |
| M16 準備と後始末の `SystemExit` を捕まえて何も記録しない | 検出（failures=5） |
| M17 試験ファイルの外の遮断を数えない | 検出されない（§4 の参考3。到達しにくい経路） |
| M18 `loader.errors` を見ない | 検出されない（§4 の参考3。終了コードは1のまま） |
| M19 存在しないファイルを数えない | 検出（failures=1） |
| M20 1件の時間から準備の0.3秒を除く | 検出（failures=2） |
| M21 0件のファイルを成功にする（計画の (c)） | 検出（failures=1） |
| M22 `os.forkpty` を対象から外す | 検出（failures=2） |
| M23 ファイルの指定なしで0を返す | 検出（failures=2） |
| M24 `UnitIsolationError` を `ConnectionError`（`OSError` の派生）にする | 検出（failures=36） |

計画の `mutation-probe` の (a)〜(c) に当たる M3、M7、M21 はすべて検出された。

### 2.5 境界の抜き取り（正本の `96ecf958`）

`.venv/probe-review016b/edge/` に合成の試験ファイルを置き、正本の UnitRunner で実行した。

| 場面 | 結果 |
|---|---|
| 読み込みで `sys.exit(0)` | 終了コード1、`FAILED (file errors=1)`、標準エラー出力に `SystemExit: 0`。同じファイルを M4 の写しで実行すると、出力なしで終了コード0 |
| 失敗する試験の後の試験で `os._exit(0)` | 終了コード0、出力なし（§4 の指摘2）。`python3.12 -m unittest` も `F` を書いて終了コード0。`plugins/bitz-sdd` の環境でも0 |
| `posix.system` で印を作る | 印が作られ、終了コード0（§4 の参考1） |
| `_socket.socket.connect(s, …)` | 遮断されず、終了コード0（参考1） |
| 宛先付きの `socket.socket.sendmsg` | 遮断されず、終了コード0（参考1） |
| `load_tests` が例外を送出 | 終了コード1、`FAILED (file errors=1)`、理由は標準エラー出力 |
| expectedFailure の試験の中の subTest の失敗 | 終了コード0、`OK (expected failures=1)`（REQ-007 の Intent のとおり） |

### 2.6 再実行した Core と試験

- `export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後（`bitz 1.1.0`）
- `bitz verify TASK-016 --format json`: 終了コード0、`passed`、`revision.commit` は `96ecf958`、`dirty: false`、`contextDigest` は `sha256:32d10180…`（`cc016d60` の記録と同じ）、32件成功
- `bitz context TASK-016 --purpose interpret --format json`: 終了コード0、`passed`、`resolution.complete: true`、2文書、診断0件
- `bitz check --format json`: 終了コード0、`passed`（変更0パス）。`--base 5ab7bb22…` と `TASK-016` の明示でも `passed`、診断0件
- `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py`: 終了コード0、32件成功（CPython 3.13.18）
- `PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3.12 -m unittest discover -s tests/tools -p test_unit_runner.py`: 終了コード0、32件成功（CPython 3.12.3。下限の版）
- `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py <成功する合成のファイル>`: 終了コード0

### 2.7 推奨の証拠 `existing-unit-regression`

TASK-017 の `changes` にある `tests/bitz-core/test_*.py` の20ファイルを `uv run --project plugins/bitz-core python tests/tools/unit_runner.py …` で実行し、終了コード0、338件成功、遮断に当たった試験0件、試験ファイル0件だった。
警告は `test_redact.MemoryBoundTests.test_ten_mib_output_keeps_bounded_peak_memory`（31.840秒）と合計（32.195秒）。
`tests/bitz-sdd/test_yaml_strict.py` を `--project plugins/bitz-sdd` で実行し、終了コード0、17件成功、遮断0件、警告は `test_deep_nesting_does_not_crash`（2.404秒）。
TASK-017 の前なので、遅い試験の警告は計画のとおり出てよい。この環境の時間で、基準環境の時間ではない。

## 3. 前回の指摘の解消

| 前回の指摘 | 今回の確認 | 判断 |
|---|---|---|
| 準備と後始末の通常の例外をファイルのエラーに数えることを試験が確かめない | `test_ordinary_exception_in_fixture_is_a_file_error`（`:596-606`）が4つの場面で終了コード1と `file errors=1` を assert する。M2 で9件が失敗した | 解消 |
| `suite.run` から出る `SystemExit` で、報告を書かずに終了コード0になる | `unit_runner.py:345-352` で捕まえてファイルのエラーに数える。`:608-642` が4つの場面と、後のファイルが走ることを assert する。M1 と M16 で5件ずつ失敗した。`KeyboardInterrupt` は捕まえない（`:1002-1025` で伝わることを確かめる） | 解消 |

## 4. 指摘

### 指摘1（軽微）読み込みの間の `SystemExit` をエラーに数えることを、試験が確かめない

- 場所: `tests/tools/unit_runner.py:328`、`tests/tools/test_unit_runner.py:837-846`
- 影響: 正本は試験ファイルの読み込みの `sys.exit(0)` をファイルのエラーに数える（§2.5）。しかし、ここを `except Exception` に戻す回帰（M4）を試験が捕まえない。M4 の写しは、読み込みで `sys.exit(0)` を呼ぶファイルで、出力なしで終了コード0を返した。失敗を成功と数える経路（計画の主な失敗の仮説）の回帰の防ぎが欠ける。前回の指摘2と同じ種類の経路で、準備と後始末の側だけに試験が加わった
- 根拠: §2.4 の M4、§2.5 の1行目。`test_import_exception_is_reported_with_reason` は `ValueError` と構文の誤りだけを使う

### 指摘2（軽微）試験が `os._exit(0)` を呼ぶと、それまでの失敗を数えずに終了コード0で終わる

- 場所: `tests/tools/unit_runner.py:481-492`（`main`。報告は全ファイルの後にまとめて書く）
- 影響: 失敗する試験の後に `os._exit(0)` を呼ぶ試験があると、報告も書かずに終了コード0で終わる。`bitz verify` と CI は終了コードで判定するので、失敗が隠れる。`os._exit` は AC-01 の列挙になく、REQ-007 の句の違反ではない。標準の unittest も終了コード0になる（`F` だけを書く）。unit の試験で `os._exit` を呼ぶことはまれだが、計画の主な失敗の仮説に当たる経路である
- 根拠: §2.5 の2行目。`plugins/bitz-core` と `plugins/bitz-sdd` の両方の環境、CPython 3.12.3 でも同じ

### 参考1　AC-01 と AC-02 の列挙にない経路は遮断されない

`posix.system`（実際に子のプロセスが印を作った）、`_socket.socket.connect`、宛先付きの `socket.socket.sendmsg` は遮断されない。
`subprocess` は `_posixsubprocess.fork_exec` を読み込みの時に `_fork_exec` として束縛している（CPython 3.13.18 の `inspect.getsource(subprocess)` で確認）。`Popen.__init__` を遮断するので公開の経路は止まるが、`subprocess._fork_exec` を直接呼べば止まらない。
句は列挙の関数に限るので違反ではない。層の取り違えに気付く仕組み（安全の境界ではない。計画の `security`）としては許容の範囲と考える。

### 参考2　`.spec/journal/TASK-016.md` は `changes` の外

ADR-074 の `Notes` のとおり TASK 境界の比較から除く予約のディレクトリで、`bitz check` も診断を出さなかった。

### 参考3　到達しにくい経路と、閉じた側に倒れる経路の試験がない

M17（試験ファイルの外の遮断を数えない）と M18（`loader.errors` を見ない）は試験で検出されない。
M17 の経路は、記録先を `None` にしてから次に設定するまでの UnitRunner 自身の処理の間だけで、試験のコードからは到達しにくい。
M18 の写しで `load_tests` が例外を送出するファイルを実行すると、理由は標準エラー出力でなく標準出力の試験のエラーに出るが、終了コードは1のまま（`FAILED (errors=1)`）で、失敗は隠れない。

### 参考4　時間の閾値の境界は文言でだけ検出している

M8（0.55秒）と M9（5.1秒）は、警告の文言の数字が変わることで検出された。0.5秒をわずかに超える試験や5秒をわずかに超える合計の場面はない。
sleep で境界を突く試験は不安定になりやすいので、今の形でよいと考える。

### 参考5　推奨の証拠 `macos-run` を採っていない

この環境は Linux だけである。

## 5. 条件

1. 指摘1について、読み込みの間の `SystemExit` で終了コード1と `file errors=1` になることを assert する試験を加えるか、加えない判断を記録する。担当は司令塔（実装は implementer へ委譲）。期限は TASK-016 を done にする前
2. 指摘2について、`os._exit` を REQ-007 の範囲の外として受け入れるか、後の TASK で遮断などの対策（REQ の改訂を要するなら利用者の承認を経る）をとるかを判断し、記録する。担当は司令塔（REQ の改訂なら利用者）。期限は PLAN-004 の P2 の plan pass の前（CI へつなぐ TASK-018 の前が望ましい）
3. 推奨の証拠 `macos-run` を採るか、採らない判断を記録する。担当は利用者。期限は PLAN-004 の P2 の plan pass の前

## 6. 確かめていないこと

- macOS での実行（機械がない）
- `bitz-sdd record verify TASK-016` の再実行（`bitz-sdd` が `PATH` になく、記録のファイルを書き換えることになるため）。代わりに `bitz verify TASK-016` を `96ecf958` で再実行した。`cc016d60` と `96ecf958` の差は記録のファイルの追加だけである
- JOURNAL にある作業者の欠陥の写しの再現（前提にしないため。代わりに自分の24とおりを入れた）
- 基準環境での時間の測定（§2.7 の時間はこの環境のもの）
- 試験が起こしたスレッドが試験の後に遮断に当たる場面、マルチスレッドの試験の数え方
- CI（TASK-018）と `bitz.yaml`（TASK-017）での UnitRunner の使われ方（TASK-016 の範囲の外）
