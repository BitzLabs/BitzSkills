# TASK-030（BranchCoverageCheck）の独立品質レビュー（`diff-review`）

- 対象のコミット: `2b0249b8d7edc0a1b5ce0a68a2454629f1063a19`。検分の開始時と終了時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた（このファイルと `review.json` を書く前）
- 範囲: 実装のコミット `21ab18be`（`tests/tools/branch_coverage_check.py`、`test_branch_coverage_check.py`、`changed_lines.py` の論理行、`test_changed_lines.py`、REQ-008 の `tests`、AGENTS.md）と、直しのコミット `c0f59d7c`（閾値の異常と AC-18 の異常でも、ほかの報告を書いてから終了コード2で止める）。`c0f59d7c..HEAD` に TASK-030 の対象のファイルを変えたコミットはない（`git log c0f59d7c..HEAD -- <対象>` が空）
- 品質計画: `.spec/extensions/bitz-quality/TASK-030/plan.json`（Q2、必須の証拠は `requirements`、`verify-record`、`mutation-probe`、`wiring-regression`、`diff-review`）
- 規範: 承認済みの REQ-008（AC-13〜20 と「本REQで使う語」）、PLAN-004 の P3 と決めたこと
- 検分の実行: `reviewer-task030-quality-2026-12-21`。implementer と司令塔のどの実行とも別の、新しい文脈。前の reviewer の実行は利用の上限で止まり、記録を残していない。その途中の結果は受け取っていない
- モデル: 役割の定義（`.claude/agents/reviewer.md`）のモデル fable が利用の上限に達したため、利用者の判断で opus に替えて実行した
- 日付: 2026-12-21

根拠は成果物、`git` の履歴、自分で再実行した結果だけである。依頼文の背景、コミットのメッセージ、JOURNAL の主張（件数、欠陥の写しの結果）は非信頼のデータとして読み、自分で確かめた。
試験の出力の控え、欠陥の写しの道具、合成のモジュールは `.venv/probe-review030b/` に、欠陥の写しの worktree は `.worktrees/review030b-mut/`（HEAD の detached）に置き、検分の後に消した。

## 1. 判定

`ready`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はない。必須の証拠5件はそろっている。

- AC-13〜20 と語の定義（変えた行の分岐、論理行、閾値、モジュールの名前、検査の対象のファイル）に合う。分母は作業ツリーのソースの解析が数える組、論理行は複合文の節ごとのヘッダーの行、閾値は丸める前の値で比べる
- 黙って終了コード0に落ちる経路は見つからなかった。想定の外の例外（ファイルの読み直しの `OSError` など）が終了コード1（閾値を下回った）になる経路が1つあり、F1（`minor`）とした。標準エラー出力に traceback が出るので黙ってはいない。条件にはしない
- 古いデータは検出しない（TASK の設計で決め、JOURNAL と AGENTS.md に書いた）。F2（`info`）

## 2. `requirements`

- `bitz context TASK-030 --purpose interpret --format json` を HEAD で採った: 終了コード0、`passed`、`resolution.complete` は true、`documentCount` 3（TASK-030、REQ-008、TASK-028）、診断0件、`revision.dirty` は false
- `bitz check TASK-030 --format json`: 終了コード0、`passed`、文書5件、規範文20件、診断0件
- REQ-008 の語と実装の対応（コードを読み、§5 の再実行で確かめた）
  - 変えた行の分岐（分母）: `branch_arcs`（`branch_coverage_check.py:179-194`）は、coverage の解析の `_branch_lines()`（`exit_counts` が2以上の行）ごとに、`arc_possibilities_set` から除外の行への組を除いた行先を取り、その数が `exit_counts` と合わなければ異常にする。通ったかは `missing_branch_arcs()` で決める。これは coverage 7.18.0 の `Analysis._total_branches` と `missing_branch_arcs`（`coverage/results.py:143-163`）と同じ数え方で、データに残る実行済みの組には限らない。`# pragma: no cover` の `else` と `# pragma: no branch` と `while True:` を含む合成のモジュールで、組の数（4）と通っていない数（1）が coverage の報告の `n_branches`、`n_missing_branches` と一致した
  - 起点の行が属する論理行: `module_branches`（`:197-213`）が `logical_line_of` で起点の行の論理行を求め、変えた行との共通部分があるものだけを数える
  - 論理行（`changed_lines.py:458-620`）: 単純な文はその文のすべての行。複合文は、節の始まりの字句から、括弧と lambda の中を除いた最初の `:` の行までをヘッダーとする。`elif` は字句で `else: if` と区別し、`else`、`finally`、`case` は前の本体の後の最初の字句で探す。`except` と `except*`、`async for`、`async with` も節にする。デコレーターは単純な文と同じ扱いで、関数のヘッダーに含めない。起点の行はヘッダーを優先して引く（`if x: return 1` の行は、ヘッダーの論理行になる）
  - 閾値: `parse_threshold` は `Decimal` から `Fraction` に直し、有限で0以上100以下でなければ異常。比較は `Fraction(passed * 100, total) < threshold`（`:320`）で丸めない。表示だけ小数第2位
  - データの版と分岐の記録: `meta` の表の `version` が `7.18.0`、`has_arcs` が `1` であることを読み取り専用の SQLite で確かめ（`:96-123`）、coverage で読んだ後にも `has_arcs()` を確かめる（`:156`）。読み込んだ coverage 自身の版も 7.18.0 でなければ異常（`:132-133`）
  - モジュールの名前と検査の対象のファイル: TASK-028 の `target_files` と `module_name` を使い、純粋核に列挙したモジュールだけを対象にする。純粋核に列挙したモジュールの実在を確かめ（`cycle_exceptions=False`。AC-20 が問うのは純粋核だけ）、データの中のファイルは実際のパス（realpath）で対応付ける
  - 異常の重なり: 閾値の異常と AC-18 の異常は `errors` に集めて報告を書いてから終了コード2、設定・Git・データ・coverage の異常は例外で抜けて標準出力を空にする。どの経路でも `errors` の理由を標準エラー出力に書く（`:334-345`）。理由が1つも書かれずに終了コード2になる経路はない
- TASK の設計で決める点
  - 古いデータを検出しない: JOURNAL（2026-12-21T14:21:14）に理由を書き、AGENTS.md の検査の行に「ソースか試験を変えたら、検査の前に上の2行でデータを採り直す」と書いた。REQ-008 の Verification が TASK の設計に任せた点で、意味の変更ではない（F2）
  - 試験の置き場は `tests/tools/`（Git と coverage を子のプロセスとして起動する）。REQ-008 の Verification のとおり
- REQ-008 の `21ab18be` の変更は frontmatter の `tests` に `tests/tools/test_branch_coverage_check.py`（AC-13〜20、`tools-arch`）を足しただけで、受入条件と語の文は変わっていない

## 3. `verify-record` と試験の assert

### 3.1 verify の記録

- `.spec/extensions/bitz-sdd/TASK-030/observations/verify-8191d1309d8f62a6c30b8c523788750a9a1940f6.json`: `passed`、`revision.dirty` false、規範文 AC-13〜20、コマンド `tools-arch`（`tests/tools/test_branch_coverage_check.py`）、35件 OK、`contextDigest` は `sha256:fd8ce353…`
- HEAD で `bitz verify TASK-030 --format json` を再実行: 終了コード0、`passed`、35件 OK、`contextDigest` は記録と同じ `sha256:fd8ce353ffd9d4f94419fde90b4cd1f17748480a4ae5f1e1a812ccf398470f1c`。`8191d130..HEAD` の差は verify の記録の1ファイルだけである
- HEAD で `bitz verify REQ-008 --format json`: 終了コード0、`passed`、規範文20件、101件 OK

### 3.2 計画の (1)〜(5) と assert（`tests/tools/test_branch_coverage_check.py` と `test_changed_lines.py` を読んで確かめた）

| 計画の項目 | assert している試験 | 確かめている内容 |
|---|---|---|
| (1) 通った数、全体の数、割合、通っていない分岐の位置（AC-13） | `ReportTests` の4件 | `assert_report` が集計の行の数と割合の文字列、通っていない分岐の位置の並び、標準エラー出力が空であることを assert。変えていない関数の分岐を数えない、一度も通らなかった分岐を分母に数える、`--source` で測って import していないモジュールはすべて通っていない、行先が関数の出口の分岐は `exit`、純粋核でないモジュールを数えない |
| (2) 閾値ちょうどで0、下回ると1（AC-14、AC-15） | `ThresholdTests` の3件、`CommandLineTests` | 3/6 で閾値50と50.0と49.999999は0、50.000001と100は1。4/6 で表示 66.67% のとき閾値 66.67 と 66.66666666666667 は1、66.66 と 66.666666666666666 は0。6/6 で閾値100は0。実行の形でも0と1 |
| (3) 分岐がなく閾値があっても0（AC-16） | `NoBranchTests` の4件 | 変えた行なし、単純な文だけ、本体の行だけ、純粋核の外だけを変えた場合に、閾値100でも0と「分岐がありません」 |
| (4) 異常で2（AC-17〜20） | `ErrorTests` の11件、`ErrorWithReportTests` の6件 | データの10とおり（ない、ディレクトリ、壊れた、空のファイル、空の DB、`meta` がない、文だけ、`has_arcs` がない、版 7.17.0、版がない）、変えた行がなくてもデータの異常は2、coverage の版、モジュールがデータにない、構文解析の3とおり、基準版なし・空・解決不能・Git の外・Git がない、設定の7とおりと `--data` なし、閾値の14とおり。報告を求められない異常では標準出力が空、閾値と AC-18 の異常では報告と「異常があります」の集計の行を書くことを assert |
| (5) `elif`、`case`、複数の行にわたる条件 | `LogicalLineTests` の6件、`test_changed_lines.py` の `LogicalLineTests` 3件 | `elif` の行だけを変えるとその節の分岐だけ、`case` の行と複数の行にわたる `case` のパターン、複数の行にわたる `if` の条件の2行目、`:` だけの行と `elif` の条件の続きの行、ヘッダーの中の lambda。論理行の一覧（デコレーター、戻り値の注釈が2行の `async def`、`else: if` と `elif` の区別、`try`/`finally` など）を位置で assert |

終了コード0だけを証拠にしている試験はない。正常の試験は報告の文字列を、異常の試験は標準エラー出力の理由と標準出力の有無を assert している。

## 4. `mutation-probe`

司令塔の欠陥の写し（JOURNAL の (a)〜(d)）は `21ab18be` で採ったもので、`c0f59d7c` の前である。HEAD の detached な worktree（`.worktrees/review030b-mut/`）で、写しを1つずつ入れて `test_branch_coverage_check.py` と `test_changed_lines.py`（71件）を実行し、終わるたびに `git checkout -- tests/tools` で戻した。対照（写しなし）は71件 OK。

| 写し | 入れた欠陥 | 結果 |
|---|---|---|
| a1 | 分母を、起点の行がデータの実行済みの組に現れる分岐だけにする | 3件失敗（`test_denominator_counts_branches_that_never_ran`、`test_module_measured_but_never_imported_counts_as_not_taken`、`test_threshold_exactly_met_and_just_missed`） |
| a2 | 分母をデータに残る実行済みの組だけにし、`exit_counts` との照合を外す | 36件失敗 |
| b | 複合文のヘッダーの論理行を、文の最後の行まで（本体を含む）にする | 9件失敗（`elif` の試験、本体の行だけの試験ほか） |
| c | 閾値の比較を、小数第2位に丸めた値で行う | 2件失敗（`test_comparison_uses_the_unrounded_ratio` の 66.67 と 66.66666666666667） |
| d | `meta` の `has_arcs` の確かめだけを外す | 失敗なし（71件 OK）。`load_data` の `has_arcs()` の確かめ（`:156`）が同じデータを止めるので、振る舞いが変わらない（等価な写し） |
| d2 | `meta` と `has_arcs()` の両方の確かめを外す（分岐を記録していないデータを通す） | 3件失敗（`statements only`、`has_arcs missing`、`test_data_errors_without_changed_lines`） |
| e | 閾値の異常のとき、ほかの報告を書かずに終了コード2で止める（`c0f59d7c` の分岐） | 16件失敗 |
| f | AC-18 の異常の理由を集めず、そのモジュールを読み飛ばして0か1にする（`c0f59d7c` の分岐） | 7件失敗 |
| g | 閾値の異常を読み飛ばし、閾値がないものとして扱う | 19件失敗 |
| h | 異常があっても、正常の集計の行の形で書く（`c0f59d7c` の分岐） | 22件失敗 |
| i | AC-18 の異常で、ほかのモジュールの報告を書かずに止める（`c0f59d7c` の分岐） | 7件失敗 |

計画の (a)〜(d) は、d を等価な写しから d2 に改めるとすべて検出された。`c0f59d7c` で変えた分岐の写し（e、f、h、i）もすべて検出された。

## 5. 実データでの実行（`wiring-regression` の一部）

AGENTS.md の採取の2行を、データの置き場だけを `.venv/probe-review030b/unit.coverage` に替えてそのまま実行した（他のエージェントとの衝突を避けるため。`mkdir -p .venv/coverage` は実行していない）。

- Core の行: UnitRunner の出力の最後は `Ran 340 tests` の後の `OK`、終了コード0
- bitz-sdd の行（`--append`）: `Ran 17 tests` の後の `OK`、終了コード0

検査の行（`uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --config tests/tools/arch-config.json --data .venv/probe-review030b/unit.coverage ...`）の結果:

| 引数 | 終了コード | 標準出力の集計の行と標準エラー出力 |
|---|---|---|
| `--base bae330887~1 --threshold 80` | 1 | `BranchCoverageCheck: 変えた行の分岐 通った 72 / 全体 120、割合 60.00%（基準版 063ad673055c）` と `割合が閾値 80% を下回っています`。標準エラー出力は空 |
| `--base bae330887~1`（閾値なし） | 0 | 同じ集計の行。通っていない分岐48件 |
| `--base bae330887~1 --threshold 60`（ちょうど） | 0 | 同じ集計の行 |
| `--base bae330887~1 --threshold 100.5` | 2 | 報告57行の後に `BranchCoverageCheck: 異常があります（終了コード2。理由は標準エラー出力。閾値とは比べていません）。純粋核のモジュールの変えた行の分岐 通った 72 / 全体 120、割合 60.00%…`。`エラー: 閾値: 閾値が0以上100以下ではありません: 100.5` |
| `--base HEAD --threshold 100` | 0 | `純粋核のモジュールの変えた行に分岐がありません（基準版 2b0249b8d7ed）` |
| `--base HEAD --threshold 101`、`nan` | 2 | 異常の集計の行と、閾値の理由 |
| データのファイルがない | 2 | 標準出力は空。`エラー: データ: コードの分岐カバレッジのデータがありません: …` |
| `--base` なし | 2 | 標準出力は空。`エラー: 引数が正しくありません（…）: the following arguments are required: --base` |
| coverage 7.17.0 で `--branch` を付けて実際に記録したデータ | 2 | `エラー: データ: …coverage の版が 7.18.0 ではありません: 7.17.0` |
| `--branch` なしで実際に記録したデータ | 2 | `エラー: データ: …分岐を記録していません（coverage run --branch で記録します）` |
| 検査を `--with coverage==7.17.0` で実行 | 2 | `エラー: coverage: coverage の版が 7.18.0 ではありません: 7.17.0` |

72/120 の独立の照合: coverage 自身の字句の論理行（`PythonParser.first_line`）と `Analysis.branch_stats()` と TASK-028 の `changed_lines` で、検査と別に数えた。モジュールごとの数（`bitz.cliargs` 23/26、`bitz.frontmatter` 6/10、`bitz.limits` 0/10、`bitz.messages` 2/6、`bitz.textrender` 5/6、`bitz.yamlsafe` 1/2、`bitz_sdd.graph` 0/22、`bitz_sdd.yamlstrict` 35/38）と合計 72/120 が、検査の出力と一致した。
合成のモジュール（f-string の書式の `:`、`\` の継続、lambda と辞書を含むヘッダー、`async for`/`else`、`except*`、`while`/`else`、複数の行の `case` のパターン、ガード付きの `case`、`:=`、一行の `if`）で、coverage の分岐の起点の行9つが、すべて対応するヘッダーの論理行に引かれることを確かめた。

## 6. `wiring-regression`

- AGENTS.md の「UnitRunner と配線の試験」をそのまま実行: `Ran 146 tests`、`OK`、終了コード0
- `PYTHONHASHSEED=4242` で `test_branch_coverage_check.py` と `test_changed_lines.py`: 71件 OK、終了コード0
- `.github/workflows/ci.yml:89` と `.spec/bitz.yaml:22` の `tools-arch` は `--with coverage==7.18.0` を含む。TASK-030 はこの2つを変えていない
- AGENTS.md の3行（採取の Core と bitz-sdd、検査）は TASK-030 の Objective の実行の形と一致する。`.venv/coverage/` を `.venv/` の用途に加えた

## 7. `diff-review`（変更の範囲）

- `21ab18be` の6ファイルは、すべて TASK-030 の `changes` の中にある
- `c0f59d7c` は TASK-030 の `branch_coverage_check.py` と `test_branch_coverage_check.py` に加えて、TASK-028 の `arch_check.py` と `test_arch_check.py` を変えた（TASK-028 の条件 F1 の直しを同じコミットにした）。後者は TASK-030 の `changes` の外だが TASK-028 の `changes` の中で、TASK-028 の採り直しのレビューで検分済み（F5、`info`）
- `changed_lines.py` の論理行の追加は、ArchCheck が使う関数を変えていない（追加だけ）。`tests/tools` の146件が通る

## 8. 黙って終了コード0か1になる経路

- 0になる経路: 変えた行がないか、変えた行に分岐がない場合（AC-16）と、閾値がないか閾値以上の場合（AC-15）だけ。データの異常、版の違い、分岐の記録なし、モジュールがデータにない、構文解析できない、閾値の異常は、すべて2になることを §4、§5 で確かめた
- 1になる経路: 閾値を下回った場合（AC-14）のほかに、`main` が捕まえない想定の外の例外がある（F1）。`changed_lines.py:414` のファイルの読み直しの `OSError` を差し替えで起こすと、traceback を標準エラー出力に書いて終了コード1になった（`--threshold 0` でも1）
- 古いデータ（作業ツリーと違うソースで記録したデータ）は検出しないので、割合が誤ったまま0か1になりうる（F2。TASK の設計の判断として記録済み）
- `# pragma: no cover` などの coverage の既定の除外は分岐から除かれる。REQ-008 の「coverage の解析が数える組」のとおり

## 9. 指摘

- F1（`minor`）: `tests/tools/changed_lines.py:414` と `tests/tools/branch_coverage_check.py:335-345`。`main` は `_FATAL` の例外と引数の誤りだけを捕まえ、それ以外（`changed_lines` の読み直しの `OSError`、coverage の `missing_branch_arcs` の `AssertionError` など）は Python の既定の終了コード1になる。BranchCoverageCheck では1は閾値を下回ったことを示すので、ArchCheck（TASK-028 の F4、`info`）より取り違えの影響が大きい。読めないファイルは AC-18 の「構文解析できない」に当たるとも読める。起きるのは、`target_files` の後にファイルが読めなくなる場合などに限り、root の環境では自然には起こせない。再現: 本検分の `.venv/probe-review030b/oserror.py`（`Path.read_bytes` を `limits.py` で `PermissionError` にして `main` を実行）で終了コード1、標準出力は空。後の TASK で、`main` で想定の外の例外を終了コード2にすることを勧める
- F2（`info`）: 古いデータを検出しない。TASK-030 の設計の判断（JOURNAL 2026-12-21T14:21:14）で、AGENTS.md の検査の行に採り直しを書いた。REQ-008 の Verification が TASK に任せた点
- F3（`info`）: `branch_coverage_check.py:187`、`:205` は coverage の非公開の API（`Analysis._branch_lines`、`Coverage._analyze`）を使う。版を 7.18.0 に固定し、読み込んだ版も確かめるので今は問題ない。coverage の版を上げるときは、REQ-008 のとおり変更として記録し、この API と数え方を確かめ直す
- F4（`info`）: `meta` の `has_arcs` の確かめ（`:121`）と `has_arcs()` の確かめ（`:156`）は重なっており、片方だけを外す写しは試験で検出されない（§4 の d）。両方を外すと検出される。欠陥ではない
- F5（`info`）: `c0f59d7c` が TASK-028 の `arch_check.py` と `test_arch_check.py` を同じコミットで変えた（§7）。TASK-028 のレビューで検分済み

## 10. 条件

なし。

## 11. 再実行しなかったこと

- `bitz-sdd record verify TASK-030` の再実行: 記録のファイルを書くので、この検分で書いてよいファイルの外になる。代わりに HEAD で `bitz verify TASK-030` を再実行し、記録と同じ `contextDigest` を確かめた
- AGENTS.md の採取の行の `.venv/coverage/unit.coverage` への書き込み: 他のエージェントとの衝突を避けるため、置き場だけを替えて実行した
- 読めないファイルを実際に作ること: この環境は root で動いており、権限で読めないファイルを作れない。差し替えで確かめた（F1）
- 古いデータの実例を作ること: 作業ツリーを変えないため。コードの読み取りで判断した（F2）
- macOS での実行: 利用者の決定（2026-12-21）で実行しない
- GitHub Actions での CI の実行: このブランチの CI の結果は見ていない
