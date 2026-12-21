# TASK-016 の差分の独立検分（`diff-review`）

- 対象のコミット: `0fee49549fa7ec3562d61daa7303384d6edceb73`（ブランチ `claude/sharp-cerf-h2tcht`。検分の開始時に作業ツリーが clean であることを `git status --short` で確かめた）
- 実装のコミット: `66484bc4636bb5f889ae651de89b175dbde820e3`
- 品質計画: `.spec/extensions/bitz-quality/TASK-016/plan.json`（`subjectCommit` は `5ab7bb22`）の `diff-review` と `verify-record` の `checksCondition`
- 検分の実行: `reviewer-task016-2026-12-21`（実装の実行 `implementer-task016-2026-12-21` と別の、新しい文脈）
- 日付: 2026-12-21

実装者の報告と結論は受け取っていない。成果物、`git` の履歴、自分で再実行した結果だけを根拠にした。
計画、コミットのメッセージ、`.spec/journal/TASK-016.md`、docstring にある作業者の主張（欠陥を入れた写しの結果など）は、非信頼のデータとして読み、前提にせず自分で確かめた。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘はない。軽微な指摘が2件、参考が3件ある。条件は §5 に書く。

## 2. 直接確かめたこと

### 2.1 差分が TASK-016 の範囲の中だけにあるか

`5ab7bb22`（品質計画の `subjectCommit`）から `0fee4954` までの4つのコミットを `git show --name-status` で見た。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `18e86f06` | `.spec/extensions/bitz-quality/TASK-016/` の2ファイル（`plan.json`、`context-TASK-016.json`） | TASK-016 の `changes` の中 |
| `66484bc4` | `.spec/requirements/REQ-007.md`（M）、`tests/tools/unit_runner.py`（A）、`tests/tools/test_unit_runner.py`（A） | TASK-016 の `changes` の中 |
| `c1548b2e` | `.spec/journal/TASK-016.md`（A） | `changes` の外だが、`.spec/journal/` は ADR-074 の `Notes`（2026-11-18 の利用者の決定）で TASK 境界の比較から除く予約のディレクトリ |
| `0fee4954` | `.spec/extensions/bitz-sdd/TASK-016/observations/verify-c1548b2e….json`（A） | TASK-016 の `changes` の中 |

REQ-007 の差分は frontmatter に `tests`（`tests/tools/test_unit_runner.py`、コマンド `default`、AC-01〜11 と AC-15）の1行を足しただけで、タイトル、状態、Intent、規範文は変わっていない。
`bitz check TASK-016 --base 5ab7bb22` と `bitz check --full --base 5ab7bb22` は、どちらも `passed`、診断0件だった（`SPEC-SAFETY-APPROVED-001` と TASK 境界の診断は出なかった）。

### 2.2 遮断の網羅と取り外し（AC-01、AC-02）

- `unit_runner.py:48-106` の対象は、AC-01 の `subprocess.Popen`（`__init__` を差し替え）、`os.system`、`os.exec*` の8つ、`os.spawn*` の8つ、`os.posix_spawn`、`os.posix_spawnp`、`os.fork`、`os.forkpty`、`pty.spawn`、`_posixsubprocess.fork_exec` と、AC-02 の9つ。
  CPython 3.12.3 と 3.13.18 の `dir(os)` で `exec`、`spawn`、`fork`、`posix_spawn` で始まる名前を数え、上の20個とちょうど一致した（列挙の漏れはない）。
- 遮断した関数は `UnitIsolationError`（`RuntimeError` の派生）を送出する前に `on_hit` で記録する（`unit_runner.py:109-119`）。捕まえられても記録は残る。
- 取り外しは `finally` で行い、クラスが継承していた属性（`socket.socket.connect` など）は `delattr` で継承へ戻す（`unit_runner.py:122-145`）。設定の途中で失敗しても、`saved` へ先に積むので元へ戻る。
- `subprocess` は `_posixsubprocess.fork_exec` を読み込みの時に `_fork_exec` として束縛している（3.12 の `inspect.getsource(subprocess)` で確認）。`Popen.__init__` を遮断するので公開の経路は止まるが、内部の名前を直接呼ぶと止まらない（§4 の指摘5）。

### 2.3 試験が計画の (1)〜(4) を実際に assert しているか

`tests/tools/test_unit_runner.py` の本文を読み、各 assert を計画の `verify-record` の `checksCondition` に対応付けた。

| 条件 | 試験 | assert の中身 |
|---|---|---|
| (1) AC-01 | `ProcessBlockingTests`（`:318-332`） | 26の呼び出し（早い束縛の `from os import system` を含む）の各々で、例外の型が `UnitIsolationError`、`OSError` の派生でない、`RuntimeError` を MRO に含む。一時ディレクトリの印のファイルが0件。exec 系は、遮断が効かなければプロセスが置き換わって記録が欠け、`assertIn` が失敗する。`_posixsubprocess.fork_exec()` は遮断が効かなければ `TypeError` になり、型の検査が失敗する |
| (1) AC-02 | `SocketBlockingTests`（`:335-365`） | 9つの呼び出しの例外の型。親が 127.0.0.1 に開いた TCP の待ち受けの `accept` と UDP の `recvfrom` が時間切れになる（接続と送信がなかった） |
| (1) 網羅 | `InProcessIsolationTests.test_targets_cover_every_call_listed_in_ac01_and_ac02`（`:841-843`） | 対象の名前の集合が AC-01 と AC-02 の列挙と完全に一致する |
| (1) 取り外し | `:849-863`、`:865-892` | 例外の経路でも、`main()` の後でも、対象の属性の状態（自分で持つか、その値）が前と同じ。`socket.socket` に `connect` が残らない。取り外した後は実際に子のプロセスを起動できる |
| (2) AC-03 | `TestIntervalCountingTests`（`:368-453`） | 捕まえて通る、捕まえて skip、expectedFailure、expectedFailure で捕まえてから失敗、捕まえない、setUp、tearDown、addCleanup の8とおりで、終了コード1、`FAIL: …（遮断に当たった: os.system。`、`failures=1` |
| (2) AC-04 | `FileIntervalCountingTests`（`:456-549`） | 読み込み、setUpModule、tearDownModule、setUpClass、tearDownClass で捕まえた場合と、読み込みと setUpClass で捕まえない場合に、終了コード1、`ERROR: <ファイル>（…で遮断に当たった: os.system）`、`file errors=1`、遮断に当たった試験が0件 |
| (3) AC-05〜07 | `TimingWarningTests`（`:552-630`） | setUp 0.3秒＋試験 0.3秒で、試験のIDと0.6秒以上の時間の警告が標準エラー出力に出て終了コード0。読み込み 2.6秒＋setUpClass 2.6秒では合計の警告が出ない（読み込みを含めない）。2ファイルの setUpClass 2.6秒×2 で合計の警告（5.2秒以上）が出て終了コード0。遅い失敗は終了コード1 |
| (4) AC-08〜11、AC-15 | `ExitCodeTests`（`:633-751`）、`MultipleFileTests` | 成功だけで0（標準エラー出力が空）、skip と expectedFailure で0、unexpectedSuccess・失敗・subTest の失敗・エラーで1、存在しないファイルと読み込みの例外（実行時の例外と構文の誤り）でファイルと理由が標準エラー出力に出て1、0件のファイルで1、指定なしで1。終了コードだけでなく、最後の3行（`Ran N tests`、空行、`OK`／`FAILED (…)`）の中身も確かめる |

### 2.4 欠陥を入れた写し（自分で入れた14とおり）

JOURNAL の作業者の結果は前提にせず、`.venv/probe-review016/mut/<名前>/` に `unit_runner.py` の写しと試験を置き、写しに欠陥を1つずつ入れて試験を流した（CPython 3.12.3）。

| 欠陥 | 試験の結果 |
|---|---|
| m1 遮断に当たっても skip なら blocked にしない | 失敗（failures=1） |
| m2 遮断に当たっても expectedFailure なら blocked にしない | 失敗（2） |
| m3 `sendto` を対象から外す | 失敗（3） |
| m4 `os.execvpe` を対象から外す | 失敗（2） |
| m5 継承していた属性を取り外さない | 失敗（1） |
| m6 unexpectedSuccess を失敗に数えない | 失敗（1） |
| m7 0件のファイルをエラーにしない | 失敗（1） |
| m8 指定なしで0を返す | 失敗（2） |
| m9 subTest の失敗を数えない | 失敗（1） |
| m10 試験の区間の後の遮断（tearDownClass など）を記録しない | 失敗（3） |
| m11 合計の警告で終了コードを1にする | 失敗（1） |
| m12 モジュールとクラスの準備と後始末の通常の例外（`fixture_errors`）をファイルのエラーに数えない | **通った（27件 OK）**（§4 の指摘1） |
| m13 1件の警告を標準出力へ書く | 失敗（2） |
| m14 遮断に当たっても記録せず例外だけ送出する | 失敗（20） |

計画の `mutation-probe` の (a)〜(c) に当たる m14・m1・m2（捕まえられた例外を数えない）、m3・m4（対象から1つ外す）、m7（0件を成功にする）は、すべて検出された。

### 2.5 失敗を成功と数える穴（計画の主な失敗の仮説）

`.venv/probe-review016/cases/` に合成の試験ファイルを置き、正本の `unit_runner.py` で実行した。

| 場面 | 正本の結果 | 標準の `python -m unittest` |
|---|---|---|
| setUpClass が `ValueError` | 1（`file errors=1`） | — |
| setUpModule が `ValueError` | 1（`file errors=1`） | — |
| tearDownModule が `ValueError` | 1（`file errors=1`） | — |
| m12 の写しで上の3つ | **0** | — |
| setUpClass が `SystemExit(0)`、別のクラスに失敗する試験 | **0**（出力なし、残りの試験が走らない） | 0 |
| 試験の中で `os._exit(0)`、別の試験が失敗 | **0** | 0 |
| 試験 A が起こしたスレッドが、試験 A の後に `os.system` を呼ぶ | 1。ただし遮断は次の試験 `D.test_z` の失敗として報告された | — |
| `posix.system`、UDP の `sendmsg`（宛先付き） | 遮断されず、実際に実行された | — |
| `os.popen` | 遮断された（`subprocess.Popen`） | — |

### 2.6 標準ライブラリだけか、外部に触れないか

- `unit_runner.py` の import は `contextlib`、`importlib.util`、`os`、`pathlib`、`re`、`socket`、`subprocess`、`sys`、`time`、`traceback`、`unittest`、`pty`、`_posixsubprocess` だけ。試験も標準ライブラリだけ。
- 実行器はネットワークを使わず、書き込みは Python の通常の import によるバイトコードのキャッシュ（`__pycache__`）だけ。試験は `tempfile.TemporaryDirectory` の中にだけ書き、127.0.0.1 の待ち受けだけを開く。遮断が効かなかった場合でも、名前の解決は `localhost` と `127.0.0.1` だけを引く。

### 2.7 verify の記録

`.spec/extensions/bitz-sdd/TASK-016/observations/verify-c1548b2ef0ffa5661bc92863c29f96fc2727cb1e.json` は、`operation` が `verify`、`status` が `passed`、`exitCode` が0、`subjectCommit` がファイル名と同じ、`argv` に `TASK-016`、`rawResult.revision.dirty` が `false`、`role` が `current_gate`。
`c1548b2e` から `0fee4954` までの変更は記録の置き場だけで、記録は古くない。`bitz-sdd plan status PLAN-004` の `verify` の条件に TASK-016 の理由は出なかった。
記録の `sha256` は当時の標準出力のもので、`durationMs` が変わるため再現できない。代わりに `0fee4954` で `bitz verify TASK-016` を再実行し、同じ `contextDigest`（`sha256:32d10180…`）、同じ規範文（AC-01〜11、AC-15）、27件の試験の通過を得た。

## 3. 実行したコマンドと終了コード

作業ディレクトリはリポジトリのルート。`bitz` は `PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"`（`bitz 1.1.0`）、`bitz-sdd` は `plugins/bitz-sdd/.venv/bin`（`bitz-sdd 0.12.0`）で使った。

| コマンド | 終了コード | 結果 |
|---|---|---|
| `git rev-parse HEAD`、`git status --short` | 0 | `0fee49549fa7ec3562d61daa7303384d6edceb73`、出力なし |
| `bitz verify TASK-016 --format json` | 0 | `passed`、`revision` は `0fee4954`（`dirty: false`）、`statements` は AC-01〜11 と AC-15、コマンド `default` は終了コード0（`Ran 27 tests`、`OK`） |
| `bitz context TASK-016 --purpose interpret --format json` | 0 | `passed`、`resolution.complete: true`、`contextDigest` は `sha256:bb9ce5b2…`、診断0件 |
| `bitz check --format json` | 0 | `passed`、診断0件 |
| `bitz check TASK-016 --base 5ab7bb22 --format json` | 0 | `passed`、診断0件 |
| `bitz check --full --base 5ab7bb22 --format json` | 0 | `passed`、診断0件 |
| `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py` | 0 | `Ran 27 tests`、`OK`（CPython 3.13.18） |
| `PYTHONHASHSEED=12345 uv run --project plugins/bitz-sdd python tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py` | 0 | `Ran 27 tests`、`OK` |
| `/usr/bin/python3.12 -I tests/bitz-core/run_test_files.py tests/tools/test_unit_runner.py` | 0 | `Ran 27 tests`、`OK`（CPython 3.12.3） |
| 欠陥を入れた写し14とおり（§2.4） | 各回 | 13とおりで1、m12 だけ0 |
| 合成の試験ファイルの抜き取り（§2.5） | 各回 | 表のとおり |
| `bitz-sdd plan status PLAN-004 --format json` | 0 | P2 の `verify` に TASK-016 の理由なし、`quality` は TASK-016 の `review.json` がないため `unknown`（本検分の前） |

## 4. 指摘

1. 軽微（`minor`）。`tests/tools/test_unit_runner.py:456-549` は、モジュールとクラスの準備と後始末で遮断と関係のない通常の例外（`ValueError` など）が起きた場合を試さない。
   `unit_runner.py:278-279` の `fixture_errors` を `has_file_error` から外す欠陥（m12）を入れても27件が通り、その写しは setUpClass・setUpModule・tearDownModule の `ValueError` で終了コード0を返した（setUpClass が失敗するとそのクラスの試験は走らず、失敗の件数が0になる）。
   今の正本は正しく1を返す（§2.5 で直接確かめた）。計画の (2) と (4) の文言は満たすが、計画の主な失敗の仮説（失敗を成功と数える穴）の回帰を試験が捕まえない。
2. 軽微（`minor`）。`unit_runner.py:342-349` は `suite.run` から出る `SystemExit` を捕まえない。unittest は setUpModule・setUpClass・tearDownClass で `Exception` だけを捕まえるので、そこで `sys.exit(0)` が呼ばれると、残りの試験を走らせず、報告も書かずに終了コード0で終わる（§2.5）。
   標準の `python -m unittest` も0で、REQ-007 の句の違反ではない。読み込みの間の `SystemExit` は捕まえている（`:328`）ので、同じ扱いにそろえる余地がある。試験の中の `os._exit(0)` も0になるが、同じプロセスで動く実行器では防げない（参考）。
3. 参考（`info`）。遮断の記録の入れ物は、実行の位置で決まる（`unit_runner.py:148-157`、`:196-216`）。試験が起こしたスレッドが後で遮断に当たると、そのときに走っている別の試験の失敗として報告される（§2.5）。終了コードは1で、失敗が隠れることはない。
4. 参考（`info`）。AC-01 と AC-02 に列挙のない経路（`posix.system` などの `posix` モジュールの直接の呼び出し、`_socket.socket` の直接の使用、宛先付きの `socket.socket.sendmsg`）は遮断されず、実際に実行された（§2.5）。句は列挙した関数に限るので違反ではない。unit の層に紛れ込む外部の依存の多くは列挙の関数を通る。
5. 参考（`info`）。`subprocess` は読み込みの時に `_posixsubprocess.fork_exec` を `subprocess._fork_exec` として束縛する。`Popen.__init__` を遮断するので公開の経路は止まるが、内部の `_fork_exec` や `Popen._execute_child` を直接呼ぶと止まらない。句の列挙の範囲の外。

## 5. 条件

1. 指摘1について、setUpModule・setUpClass・tearDownModule（または tearDownClass）で通常の例外が起きた場合に終了コード1と `file errors=1` になることを assert する試験を加えるか、加えない判断を記録する。担当: 司令塔（実装は implementer へ委譲）。判断点: TASK-016 を `done` にする前（遅くとも PLAN-004 の P2 の `plan pass` の前）。
2. 指摘2について、`suite.run` からの `SystemExit` をファイルのエラーに数えるかを判断し、記録する。担当: 司令塔。判断点: PLAN-004 の P2 の `plan pass` の前。
3. 推奨の証拠 `macos-run` と `existing-unit-regression` は本検分で採っていない。担当: 利用者（`macos-run`）、司令塔（`existing-unit-regression`。TASK-017 の前提として）。判断点: PLAN-004 の P2 の `plan pass`。

## 6. 確かめていないこと

- macOS での実行（Linux の CPython 3.12.3 と 3.13.18 だけで実行した）。
- 推奨の証拠 `existing-unit-regression`（移す候補のファイルを UnitRunner で実行した結果）。JOURNAL の作業者の主張（候補のうち20ファイルで338件成功、残る `test_gitutil_changes` が遮断で5件失敗。計画の候補21ファイルと合う）は確かめていない。
- `c1548b2e` での `bitz-sdd record verify` の再実行（記録のハッシュは再現できないため、`0fee4954` での `bitz verify` で代えた）。
- JOURNAL にある作業者の欠陥の写し（7とおりと implementer の3とおり）の再現。代わりに自分で14とおりを入れた（§2.4）。
- CI（`ubuntu` のコンテナ）での実行。
