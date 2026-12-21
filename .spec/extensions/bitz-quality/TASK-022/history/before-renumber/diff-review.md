# TASK-016 の差分の独立検分（`diff-review`、4回目のレビュー）

- 対象のコミット: `5251e4680aed3127d8b7584b66a1347f8ef297be`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 品質計画の `subjectCommit` の `5ab7bb22` から `5251e468` までの18のコミットの全体。前回のレビューの後の変更（`c1cc1cf7`、`dc6671cd`、`db874d19`、`d8940e60`、`5251e468`）を含む
- 品質計画: `.spec/extensions/bitz-quality/TASK-016/plan.json`（`subjectCommit` は `5ab7bb22`。`git log` で、`18e86f06` で記録した後は変わっていないことを確かめた）
- 検分の実行: `reviewer4-task016-2026-12-21`。実装の実行 `implementer-task016-2026-12-21` とも、司令塔が試験を加えた実行（`86a774d7`、`c1cc1cf7`）とも、前の3回のレビューの実行とも別の、新しい文脈
- 日付: 2026-12-21

実装者の報告と結論は受け取っていない。根拠は成果物、`git` の履歴、自分で再実行した結果だけである。
計画、コミットのメッセージ、`.spec/journal/TASK-016.md`、docstring、前の3回のレビューの記録（`review.json`、本ファイルの前の版）にある主張は、非信頼のデータとして読んだ。
前回の判定（`3acf49fd` が対象、`ready_with_conditions`）は依頼の文にあったが、検分の前提にしていない。欠陥を入れた写しは自分で37とおりを作り直し、境界の抜き取りも自分で行った。

## 1. 判定

`ready`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）と軽微（`minor`）な指摘はない。条件もない。

- 必須の証拠（`requirements`、`verify-record`、`mutation-probe`、`diff-review`、`quality-plan`）はそろっている
- 参考（`info`）の指摘が5件ある（§4）。どれも、いまの実装が失敗を成功と数えることを示すものではない。直すかどうかは任意である
- 前回の条件1（subTest の中のエラーの試験）は `c1cc1cf7` で解消した。自分で欠陥を入れた写し（§2.4 の D）で、加えた試験が失敗することを確かめた
- 前回の条件2と3（遮断を回り込む経路、macOS）は、2026-12-21 に利用者が決めた。決定が記録されていることだけを確かめた（§2.6）。条件に挙げ直さない

## 2. 直接確かめたこと

### 2.1 差分が TASK-016 の範囲の中だけにあるか

`git show --name-only` で `5ab7bb22..5251e468` の各コミットを見た。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `18e86f06` | `.spec/extensions/bitz-quality/TASK-016/plan.json`、`context-TASK-016.json` | `changes` の中 |
| `66484bc4` | `.spec/requirements/REQ-007.md`、`tests/tools/unit_runner.py`、`tests/tools/test_unit_runner.py` | `changes` の中 |
| `3491608e` | `tests/tools/unit_runner.py`、`tests/tools/test_unit_runner.py` | `changes` の中 |
| `86a774d7`、`c1cc1cf7` | `tests/tools/test_unit_runner.py` | `changes` の中 |
| `0fee4954`、`96ecf958`、`3acf49fd`、`db874d19` | `.spec/extensions/bitz-sdd/TASK-016/observations/verify-*.json` | `changes` の中 |
| `0bbf718d`、`457a5903`、`a8dbfbd0` | `.spec/extensions/bitz-quality/TASK-016/review.json`、`diff-review.md` | `changes` の中 |
| `c1548b2e`、`cc016d60`、`ecfa2d94`、`dc6671cd`、`5251e468` | `.spec/journal/TASK-016.md` | `changes` の外。ADR-074 の `Decision` 4（39行）と `Notes`（60行。2026-11-18 の利用者の決定）で、TASK 境界の比較から除く予約のディレクトリ |
| `d8940e60` | `.spec/plans/PLAN-004.md`（+1行）、`.spec/tasks/TASK-018.md`（+2行） | `changes` の外。依頼のとおり TASK 文書の管理として扱う。中身は利用者の決定の記録で、TASK-016 の実装と試験に触れない |

REQ-007 の差分（`git diff 5ab7bb22 HEAD -- .spec/requirements/REQ-007.md`）は、frontmatter に `tests` の1行（`tests/tools/test_unit_runner.py`、`default`、AC-01〜11 と AC-15）を足しただけで、`status: approved` と規範文は変わっていない。
`bitz check --base 5ab7bb22…` は `passed`（変更14パス、対象文書2件、診断0件）、`bitz check` は `passed`（変更0パス）だった。

### 2.2 実装を読んで確かめたこと（推論を含む）

- 遮断の対象（`tests/tools/unit_runner.py:48-106`）は、AC-01 の列挙（`os.exec*` と `os.spawn*` を展開した21個の `os` の関数、`subprocess.Popen`、`pty.spawn`、`_posixsubprocess.fork_exec`）と AC-02 の9つに一致する。試験 `test_targets_cover_every_call_listed_in_ac01_and_ac02` が名前の集合の一致を assert する
- 遮断した関数は、記録してから `UnitIsolationError`（`RuntimeError` の派生で、`OSError` の派生でない）を送出する（`:82-119`）。取り外しは `finally` で行い、クラスが継承していた属性は `delattr` で戻す（`:122-145`）
- 記録先は、読み込みの間はファイルの `load_hits`、`suite.run` の間は `fixture_hits`、`startTest`〜`stopTest` の間はその試験の `hits` で、どれにも当たらなければ `orphan`（エラーに数える）である（`:148-158`、`:196-216`、`:323-355`、`:439-442`）
- 試験の状態は、遮断に当たったことを unittest の結果より先に見る（`:169-182`）。skip と expectedFailure は成功、unexpectedSuccess は失敗に数える
- 読み込みは `except (Exception, SystemExit)`（`:328`）、`suite.run` の外へ出る `SystemExit` も捕まえてファイルのエラーに数える（`:347-352`）。`KeyboardInterrupt` は捕まえない
- 終了コードは、失敗、エラー、ファイルのエラーの合計が1件以上なら1、そうでなければ0（`:456-470`）。時間の警告はこの合計に入らない（AC-07）
- 読み込むのは標準ライブラリだけである（`unit_runner.py:17-39`、`test_unit_runner.py:11-25`、合成の試験の本文の `import`）

### 2.3 試験が計画の (1)〜(4) を実際に assert しているか

`tests/tools/test_unit_runner.py` の本文を読み、計画の `verify-record` の `checksCondition` に対応付けた。

| 条件 | 試験 | assert の中身 |
|---|---|---|
| (1) AC-01 | `ProcessBlockingTests`（`:318-332`） | 26の呼び出し（`from os import system` の早い束縛を含む）の各々で、型が `UnitIsolationError`、MRO に `OSError` がなく `RuntimeError` がある。印のファイルが0件。exec 系は遮断が効かなければプロセスが置き換わり、記録が欠けて `assertIn` が失敗する。fork 系は子で印を作って `os._exit` する |
| (1) AC-02 | `SocketBlockingTests`（`:335-365`） | 9つの呼び出しの型。親が 127.0.0.1 に開いた TCP の `accept` と UDP の `recvfrom` が時間切れになる（接続と送信が起きていない） |
| (1) 網羅と取り外し | `InProcessIsolationTests`（`:938-1055`） | 対象の名前の集合。例外の経路、`main()` の後、`KeyboardInterrupt` の後で、属性の状態が元に戻る |
| (2) AC-03 | `TestIntervalCountingTests`（`:368-453`） | 捕まえて通る、捕まえて skip、expectedFailure、expectedFailure で捕まえてから失敗、捕まえない、setUp、tearDown、addCleanup の8とおりで、終了コード1と `FAILED (failures=1)` |
| (2) AC-04 | `FileIntervalCountingTests`（`:456-549`） | 読み込み、setUpModule、tearDownModule、setUpClass、tearDownClass で捕まえた場合と、読み込みと setUpClass で捕まえない場合に、終了コード1と `file errors=1` |
| (2) 準備と後始末の例外と SystemExit | `FixtureExceptionTests`（`:552-657`） | 4つの場面の各々で `ValueError` と `sys.exit(0)` が終了コード1と `FAILED (file errors=1)` になる。後のファイルも走る。試験の中の `SystemExit` は試験のエラー |
| (3) AC-05〜07 | `TimingWarningTests`（`:660-738`） | 準備を含む1件の時間の警告（ID と0.6秒以上）、読み込みを含まない合計、2ファイルの setUpClass で合計の警告（5.2秒以上）、どれも終了コード0。遅い失敗は1 |
| (4) AC-08〜11、AC-15 | `ExitCodeTests`（`:741-883`）、`MultipleFileTests`（`:886-935`） | 成功だけで0（標準エラー出力が空）、skip と expectedFailure で0、unexpectedSuccess・失敗・subTest の失敗・subTest のエラー（`c1cc1cf7`）・エラーで1、存在しないファイル、読み込みの例外と SystemExit、0件、指定なしで、標準エラー出力の理由と終了コード1 |

(1)〜(4) はすべて assert で確かめている。終了コードだけでなく、出力の最後の3行（`Ran N tests`、空行、`OK` か `FAILED (...)`）と件数も assert している。

### 2.4 欠陥を入れた写し（自分で入れた37とおり）

`.venv/probe-review016d/mut/<名前>/` に `unit_runner.py` と試験の写しを置き、欠陥を1つずつ入れて `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py <写しの試験>` を流した（CPython 3.13.18、6並列）。置換の対象が1箇所だけであることを確かめてから入れた。正本は変えていない。

| 欠陥 | 結果 |
|---|---|
| A1 遮断に当たっても skip を優先する | 検出（failures=1） |
| A2 遮断に当たっても expectedFailure を優先する | 検出（failures=2） |
| A3 遮断に当たっても unittest が成功とした試験は失敗にしない（計画の (a)） | 検出（failures=8） |
| B1 `sendto` を対象から外す（計画の (b)） | 検出（failures=3） |
| B2 `os.forkpty` を対象から外す | 検出（failures=2） |
| B3 `pty.spawn` を対象から外す | 検出（failures=2） |
| B4 `socket.gethostbyaddr` を対象から外す | 検出（failures=4） |
| B5 `os.spawnvpe` を対象から外す | 検出（failures=2） |
| C 0件のファイルを成功にする（計画の (c)） | 検出（failures=1） |
| D subTest のエラーを記録しない（前回の条件1） | 検出（failures=1） |
| D2 subTest の失敗を記録しない | 検出（failures=1） |
| E 準備と後始末の例外（`addError`）をファイルのエラーに数えない | 検出（failures=5） |
| E2 試験の区間の外の `addFailure` をファイルのエラーに数えない | **検出されない**（§4 の参考3。標準の unittest からは到達しない） |
| F 試験ファイルの外の遮断（`orphan`）を数えない | **検出されない**（§4 の参考1） |
| G 読み込みの間の遮断をファイルのエラーに数えない | 検出（failures=1） |
| H 準備と後始末の間の遮断をファイルのエラーに数えない | 検出（failures=4） |
| H2 存在しないファイルなどの入力のエラーを数えない | 検出（failures=4） |
| I `stopTest` の後の記録先を `fixture_hits` でなく `None` にする | 検出（failures=3） |
| J unexpectedSuccess を成功にする | 検出（failures=1） |
| K ファイルのエラーを終了コードに入れない | 検出（failures=19） |
| L 1件の閾値を0.7秒にする | 検出（failures=2） |
| L2 合計の閾値を5.5秒にする | 検出（failures=1） |
| M 合計からクラスの準備の時間を除く | 検出（failures=1） |
| N 合計の警告を標準出力に書く | 検出（failures=1） |
| O 合計の警告でファイルのエラーを足す | 検出（failures=1） |
| O2 遅い試験を失敗にする | 検出（failures=1） |
| P ファイルの指定なしで0を返す | 検出（failures=2） |
| Q `UnitIsolationError` を `ConnectionError`（`OSError` の派生）にする | 検出（failures=36） |
| R 遮断した関数が例外を送出せずに `None` を返す | 検出（failures=38） |
| S 取り外しで継承の属性を消さない | 検出（failures=1） |
| S2 例外の経路で取り外さない | 検出（failures=2、errors=17） |
| T `suite.run` の外へ出る `SystemExit` を捕まえない | 検出（failures=6） |
| U 読み込みの `SystemExit` を捕まえない | 検出（failures=1） |
| W 試験の中のエラーを記録しない | 検出（failures=2） |
| X `loader.errors`（`load_tests` の例外）を見ない | **検出されない**（§4 の参考2。終了コードは1のまま） |
| Y 遮断に当たった試験を失敗の件数に足さない | 検出（failures=12） |
| Z 1件の時間の計測を、準備の後から始める | 検出（failures=2） |

計画の `mutation-probe` の (a)〜(c) に当たる A3、B1、C は検出された。検出されない3つは §4 で扱う。

### 2.5 境界の抜き取り（正本の `5251e468`）

`.venv/probe-review016d/edge/` に合成の試験ファイルを置き、正本の UnitRunner（`uv run --project plugins/bitz-core python tests/tools/unit_runner.py`）で実行した。

| 場面 | 結果 |
|---|---|
| `load_tests` が返した独自の TestSuite の `countTestCases` の中で、`os.system` を呼んで捕まえる（`orphan` の経路） | 終了コード1、`ERROR: 試験ファイルの外で遮断に当たった: os.system`、`FAILED (file errors=1)`。欠陥 F の写しでは終了コード0、`OK` |
| `load_tests` が `ValueError` を送出する | 終了コード1、標準エラー出力に `読み込みで例外が起きました` と理由。欠陥 X の写しでは終了コード1のまま、理由は標準出力の `ERROR: unittest.loader._FailedTest...` に出て、標準エラー出力は空 |
| `setUpModule` が `unittest.SkipTest` を送出する | 終了コード0、`Ran 0 tests`、`OK`（`skipped=` が出ない。§4 の参考4） |
| TestCase が `run` を何もしないものに差し替える | 終了コード0、`Ran 0 tests`、`OK`（§4 の参考5） |
| 試験の中で `multiprocessing.Process` を起動して例外を捕まえる | 終了コード1、`os.fork` の遮断で失敗に数える |
| `IsolatedAsyncioTestCase` で `asyncio.create_subprocess_exec` を呼んで捕まえる | 終了コード1、`subprocess.Popen` の遮断で失敗に数える |
| 遮断に当たらない `IsolatedAsyncioTestCase` | 終了コード0（`plugins/bitz-core` と `plugins/bitz-sdd` の両方） |
| `urllib.request.urlopen("http://127.0.0.1:9/")` を捕まえる | 終了コード1、`socket.create_connection` の遮断で失敗に数える |
| `mock.patch("os.system")` の後に、もう1つの試験で `os.system` を呼ぶ | mock を使った試験は成功、後の試験は遮断で失敗に数える（mock が戻すのは遮断した関数） |
| 試験が起動したスレッドの中で `os.system` を呼んで捕まえる | 終了コード1、その試験を失敗に数える |

### 2.6 利用者の決定の記録（確かめたのは記録の有無だけ）

- `.spec/plans/PLAN-004.md` の「決めたこと」の表の79行に、「遮断を回り込む経路（2026-12-21）」の行がある。差し替えていない下の層の関数、試験自身が差し替えを戻すこと、`os._exit` を REQ-007 の範囲の外として受け入れ、REQ-007 を変えないこと、TASK-018 で出力の最後の行が `OK` で始まることの確認を加えること、macOS では実行しないことが書いてある
- `.spec/tasks/TASK-018.md` の Objective（+1行）と Completion Criteria（+1行）に、最後の行の確認が加わっている
- `.spec/journal/TASK-016.md` の `2026-12-21T05:40:41+00:00` の節に、同じ決定が書いてある
- REQ-007 は、`5ab7bb22` からの差分が `tests` の1行だけで、規範文は変わっていない

### 2.7 再実行した Core と試験

- `export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後（`bitz 1.1.0`）
- `bitz verify TASK-016 --format json`: 終了コード0、`passed`、`revision.commit` は `5251e468`、`dirty: false`、`contextDigest` は `sha256:32d10180…`（`dc6671cd` の記録と同じ）。束縛 `root::default` の試験が34件成功
- `bitz verify TASK-016 --dry-run --format json`: 終了コード5、`planned`（Core 1.1 の補助操作の正常完了）。束縛 `root::default` の argv に `tests/tools/test_unit_runner.py` が現れる。共通観測形式の `exitCode` は0〜4なので、`coreResults` には入れていない
- `bitz context TASK-016 --purpose interpret --format json`: 終了コード0、`passed`、`resolution.complete: true`、2文書（TASK-016、REQ-007）、診断0件、`contextDigest` は `sha256:bb9ce5b2…`
- `bitz check --format json`: 終了コード0、`passed`（変更0パス）。`--base 5ab7bb22…` でも `passed`（変更14パス、対象文書2件、診断0件）
- `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py`: 終了コード0、34件成功（CPython 3.13.18）
- `PYTHONDONTWRITEBYTECODE=1 python3.12 tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py`: 終了コード0、34件成功（CPython 3.12。下限の版）
- `uv run --project plugins/bitz-sdd python -m unittest tests/tools/test_unit_runner.py`: 終了コード0、34件成功

`verify-record` の記録（`verify-dc6671cd….json`）の対象は `dc6671cd` である。`dc6671cd` と `5251e468` の差は、記録のファイル自身、`.spec/journal/TASK-016.md`、`.spec/plans/PLAN-004.md`、`.spec/tasks/TASK-018.md` だけで、`tests/` と `.spec/requirements/` の差は0行だった。`5251e468` で再実行した `bitz verify` も同じ `contextDigest` で `passed` だった。

## 3. 安全と範囲の外への作用

- 試験の書き込みは `tempfile` の一時ディレクトリ（試験が作り、終わると消す）だけである。ソケットは親が 127.0.0.1 に開いたものだけを使う
- 名前の解決（`localhost`、`127.0.0.1` の逆引き）は、遮断の対象として子の中で呼ぶ。遮断が効いていれば解決は起きない。遮断が壊れた写しでは、逆引きが DNS に問い合わせうる（欠陥のある場合だけ）
- 資格情報を読まない。リポジトリの外の固定のパスに書かない。依存を加えない
- 本検分の一時ファイルと写しは `.venv/probe-review016d/` に置き、検分の後に消した

## 4. 指摘

重大、軽微の指摘はない。参考を5件挙げる。どれも、いまの実装が失敗を成功と数えることを示すものではなく、条件にしない。

1. 参考: `orphan`（試験ファイルの外の遮断）の経路を覆う試験がない。場所は `tests/tools/unit_runner.py:439-442` と試験の全体。正本は §2.5 の抜き取りで正しくエラーに数えた。ただし、この経路の数え方を壊しても（欠陥 F）、試験は34件とも成功し、抜き取りのファイルは終了コード0、`OK` になった。経路に入るのは、`load_tests` が返す独自の TestSuite の `countTestCases` や、試験の区間をまたぐスレッドのような、まれなコードだけである。直すなら、§2.5 の1行目のような合成の試験を1つ加える
2. 参考: `load_tests` が例外を送出した場合に、理由を標準エラー出力に書くこと（AC-10）を覆う試験がない。場所は `tests/tools/unit_runner.py:334-337`。正本は正しく書く。欠陥 X でも終了コードは1のままで、失敗を成功と数えることにはならない
3. 参考: `_FileResult.addFailure` の区間の外の分岐（`tests/tools/unit_runner.py:237-238`）は、CPython 3.12 と 3.13 の `unittest/suite.py` に `addFailure` の呼び出しがないので、標準の unittest からは到達しない（欠陥 E2 が検出されないのはこのため）。守りの分岐として残してよい
4. 参考: `setUpModule` か `setUpClass` が `unittest.SkipTest` を送出すると、その試験は `startTest` が呼ばれずに飛ばされ、要約は `Ran 0 tests`、`OK` で、`skipped=` に数えられない（`_note` が区間の外の skip を記録しない。`tests/tools/unit_runner.py:218-222`）。REQ-007 の Intent では skip は成功で、終了コードは句のとおりである。標準の unittest の要約（`OK (skipped=1)`）と見え方が違う
5. 参考: TestCase が `run` を何もしないものに差し替えると、`Ran 0 tests`、`OK` で終了コード0になる。`countTestCases` は1以上なので AC-11 には当たらない。標準の unittest でも同じ結果で、REQ-007 の句の外である

前回までの条件の扱い:

- 条件1（subTest の中のエラー）: `c1cc1cf7` の `test_erroring_subtest_exits_one`（`tests/tools/test_unit_runner.py:817-830`）で解消した。欠陥 D で失敗することを自分で確かめた
- 条件2（遮断を回り込む経路と `os._exit`）と条件3（macOS）: 利用者が決めた（§2.6）。本検分では挙げ直さない

## 5. 条件

なし。

## 6. 確かめていないこと

- macOS での実行（利用者の決定で実行しない）
- 基準環境の機械での時間の測定。時間の値はこの環境のもの
- 計画の推奨の証拠 `existing-unit-regression`（候補の既存の試験を UnitRunner で実行すること）。必須でなく、TASK-017 の範囲に近いので再実行していない
- `bitz-sdd record verify TASK-016` の再実行。`bitz-sdd` が `PATH` になく、再実行すると記録のファイルを書くことになり、本検分で書いてよいファイルの外になる。代わりに `bitz verify TASK-016` を `5251e468` で再実行した
- JOURNAL にある作業者の欠陥の写しの再現。作業者の主張を前提にしないため、自分で37とおりを作り直した
- CI（`.github/workflows/ci.yml`）での実行。CI への接続は TASK-018 の範囲である

## 7. 証拠の記録の注記

`review.json` の `collectedEvidence` の `source` にはファイルのパスだけを書く。各証拠の補足を、ここに書く。

- `requirements`（`.spec/requirements/REQ-007.md`）: `status: approved`。`5ab7bb22` からの差分は、frontmatter の `tests` の1行だけである（§2.1）
- `verify-record`（`.spec/extensions/bitz-sdd/TASK-016/observations/verify-dc6671cd939a4c363e2bce0fc973ef16c3d51749.json`）: 記録の中の `subjectCommit` は `dc6671cd` である。`5251e468` との差に `tests/` と `.spec/requirements/` はない。`5251e468` で再実行した `bitz verify` も、同じ `contextDigest`（`sha256:32d10180…`）で `passed`、34件成功だった（§2.7）
- `mutation-probe`（本ファイル）: §2.4 に書いた、reviewer4 が自分で入れた37とおりの欠陥と結果である。計画の (a)〜(c) は、A3、B1、C で検出した
- `quality-plan`（`.spec/extensions/bitz-quality/TASK-016/plan.json`）: 計画の `subjectCommit` は `5ab7bb22` で、`18e86f06` の後は変わっていない
