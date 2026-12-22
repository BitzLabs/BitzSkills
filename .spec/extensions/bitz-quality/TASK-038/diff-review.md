# TASK-038（2つの検査の想定外の例外）の独立品質レビュー（`diff-review`）

- 対象のコミット: `fab38b46ba51fe659f4c22996384c8f07a8c8696`
- 検分の経過: 差分、試験、欠陥の写し、境界の入力は `5ef435c8d` で確かめた。その後の差分（§8）を読み、`fab38b46b` で Core の一次結果と回帰の試験を採り直して、この記録にした。
  `tests/`、`plugins/`、`fixtures/`、`.spec/requirements/` の tree は2つのコミットで同じである（`git rev-parse <コミット>:<パス>` で比べた）。`tests/` は実装のコミット `079f5f917` とも同じである
- 範囲: 実装のコミット `079f5f917`（`tests/tools/` の道具3件と試験3件、REQ-008 の `tests`）と、計画（`ae9860657`）、verify の記録（`39e913fe4`）、指摘への対応（`c414e2f3a`、`fab38b46b`）
- 品質計画: `.spec/extensions/bitz-quality/TASK-038/plan.json`（Q2。必須の証拠は `requirements`、`verify-record`、`mutation-probe`、`regression`、`diff-review`、`quality-plan`）
- 規範: 承認済みの REQ-008（語「想定外の例外」、AC-08〜12、AC-14〜22）
- 検分の実行: `reviewer-task038-quality-2026-12-22`。implementer と司令塔のどの実行とも別の実行である
- 日付: 2026-12-22

根拠は成果物、`git` の履歴、自分で再実行した結果である。依頼文と JOURNAL の主張は確かめる対象として読んだ。
一時ファイルは `.venv/probe-rev038/` に置き、検分の後に消した。写しと使い捨てのクローンもその中に作り、正本の `tests/tools/` は変えていない。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はなく、必須の証拠6件はそろっている。
条件は、直さなかった `minor` 3件（F1〜F3）を提案44 の残件に書くことである。TASK-041 の Completion Criteria に入っている。

## 2. `requirements`

- `fab38b46b` で `bitz context TASK-038 --purpose interpret`: 終了コード0、`passed`、`resolution.complete` は true、文書2件、診断0件。`bitz check TASK-038`: 終了コード0、文書6件、規範文22件、診断0件
- REQ-008 の変更は、frontmatter の `tests` に AC-21 と AC-22 を足しただけで、受入条件と語の文は変わっていない
- 捕まえる範囲: `main` の一番外側の `except Exception`（`arch_check.py:415`、`branch_coverage_check.py:361`）だけで、引数の解析器の組立てから集計まで（`_parse_and_run`）を囲む。
  `SystemExit`（`--help`）と `KeyboardInterrupt` は `Exception` の派生でないので捕まえない
- 出力: `changed_lines.py:63` の `write_unexpected_error` が traceback の形で、例外の型と文、起きたファイルと行の番号を標準エラー出力に書く。集計の行は書かない。
  BranchCoverageCheck は、それまでに集めた異常の理由も1回だけ書く
- 今の異常の扱い: `079f5f917` は、AC-11、AC-12、AC-18 に当たるのに想定外の例外になっていたもの（変えた行を求めるときに読めないファイル、`ast.parse` の `RecursionError` と `MemoryError`、UTF-8 でない ruff の出力、
  文字列でない `code`）を、理由を書く異常に移した。もとからある異常の理由と報告は変わっていない（§5）

## 3. `verify-record` と試験の assert

- 記録 `.spec/extensions/bitz-sdd/TASK-038/observations/verify-079f5f91718155722cc71b2e2a4cec5973baec17.json`: `passed`、`revision.dirty` は false、AC-21 と AC-22、88件 OK
- `fab38b46b` で `bitz verify TASK-038`: 終了コード0、`passed`、88件 OK。`contextDigest`（`sha256:e1c6c002…`）は記録と同じ。`bitz verify REQ-008`: 終了コード0、`passed`、129件 OK

| 計画の項目 | assert している試験 | 確かめている内容 |
|---|---|---|
| (1) 途中の関数を差し替える（AC-21、AC-22） | 2つの道具の `UnexpectedErrorTests`、`CommandLineTests.test_unexpected_exception_exits_two` | 道具ごとに9つの関数を差し替え、終了コード2、`explode` のファイルと行の番号と型と文（正規表現 `EXPLODED`）、集計の行がないことを assert。比べる元として、例外がなければ終了コード1になる状態で行う。差し替えずに起こせる例外（作業ディレクトリが消えている）で、プロセスの終了コードも2 |
| (2) `--help` | `CommandLineTests.test_help_exits_zero` | プロセスの終了コード0、標準エラー出力が空 |
| (3) 利用者の中断 | `UnexpectedErrorTests.test_interrupt_is_not_caught` | `main` の外へ `KeyboardInterrupt` が出る |
| (4) AC-11、AC-12、AC-17〜19 に加えた理由 | 2つの道具の `ErrorTests` の `test_argument_errors`、`test_uninterpretable_git_output`、ArchCheck の `test_unreadable_file`、`test_file_unreadable_when_finding_changed_lines`、BranchCoverageCheck の `test_coverage_cannot_be_imported`、`test_unreadable_module`、`test_module_coverage_cannot_analyze` など | 終了コード2と、理由の文、対象のファイルかモジュールの名前。読めないファイルの試験は「想定外の例外」と書かないことも assert |

既存の試験の assert は、消えても緩んでもいない（`git diff 47fbdfd00 fab38b46b -- tests` の消えた行は、import、docstring、事例の追加に伴うものだけ）。
新しい試験を変更の前（`47fbdfd00`）の道具に当てると、129件の実行で失敗2、エラー38（subTest を含む）になった。

## 4. `mutation-probe`

`tests/tools/` の写しを `.venv/probe-rev038/mut/<写し>/tests/tools/` に作り、1つずつ欠陥を入れて次を実行した（`5ef435c8d`。`tests/` の tree は `fab38b46b` と同じ）。

```
uv run -q --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py \
  <写し>/test_arch_check.py <写し>/test_branch_coverage_check.py <写し>/test_changed_lines.py
```

欠陥の写しは32種で、30種で試験が失敗し、2種では失敗しなかった。

| 計画 | 入れた欠陥 | 結果 |
|---|---|---|
| (a) | `except Exception` を `except ZeroDivisionError` にする（想定外の例外を捕まえない） | ArchCheck: 失敗1、エラー10。BranchCoverageCheck: 失敗1、エラー12 |
| (b) | 書いた後に終了コード1（ArchCheck）、0（BranchCoverageCheck）を返す | 失敗11、失敗13 |
| (c) | `except BaseException` にする | どちらも失敗3（`test_help_exits_zero`、`test_interrupt_is_not_caught`） |
| (c) | `except (Exception, SystemExit)` にする | どちらも失敗1（`test_help_exits_zero`） |
| (d) | traceback を書かず、型と文だけを書く | 失敗26 |
| (e) | 例外のときも集計の行を書く | 失敗11、失敗13 |
| 追加 | 理由を標準出力に書く。見出しの行を書かない。集めた異常の理由を書かない | 失敗11、失敗1、失敗2 |
| 追加 | 作業ディレクトリを求める処理を捕まえる範囲の外に出す | 失敗1（`test_unexpected_exception_exits_two`） |
| 追加 | 変えた行を求めるときの `SourceError` を異常として扱わない（2つの道具）。`read_source` を通さず直接読む | 失敗1、失敗2。失敗3とエラー2 |
| 追加 | `ast.parse` の `RecursionError` と `MemoryError` を扱わない | 失敗3、エラー2 |
| 追加 | `code` の型を見ない。ruff の出力の UTF-8 の異常を扱わない。異常終了の理由の復号で `replace` を使わない | 失敗1、失敗2、失敗1 |
| 追加 | coverage の解析の `OSError` と coverage の例外を扱わない。coverage の読み込みの失敗を扱わない | 失敗2、失敗1 |
| 追加 | ArchCheck の引数の誤りで1を返す。解釈できない差分を読み飛ばす。基準版の ID の形を見ない | 失敗5、失敗3、失敗2 |
| 追加 | 複雑度の検査の途中の `Exception` を握りつぶす | 失敗3 |
| 追加 | プロセスの終了コードを1に変える（2つの道具） | どちらも失敗2 |
| 追加 | ruff の版の確認の失敗の理由の復号で `replace` を使わない | **失敗なし**（F6） |
| 追加 | 複雑度の検査の途中の `KeyError` だけを握りつぶす | **失敗なし**。特定の型だけを捕まえる人工的な欠陥で、ありうる型のすべては試せない。指摘にしない |

(b) は道具ごとに片方の値だけを試した。もう片方は、司令塔が JOURNAL に「失敗した」と記録しているが、この検分では実行していない。

## 5. `regression`

- UnitRunner と配線の試験（AGENTS.md の検証コマンド）を `fab38b46b` で実行: 174件 OK、終了コード0
- `fab38b46b` で `--base HEAD` の2つの検査: ArchCheck は違反0件、警告0件、終了コード0。分岐のデータを AGENTS.md の2行で採り直し（340件、17件、どちらも OK）、BranchCoverageCheck は「変えた行に分岐がありません」、終了コード0
- 変更の前（`47fbdfd00`）と後（`5ef435c8d`）のクローンで、同じ基準版の結果を比べた

| 基準版 | 検査 | 終了コード（前後で同じ） | 出力 |
|---|---|---|---|
| `HEAD` | 2つとも。BranchCoverageCheck は閾値なしと100 | 0 | コミットの ID を除いて同じ |
| `27ffb7815` | 同上 | 0 | 同じ（ArchCheck の警告32件） |
| `97cb844e8` | ArchCheck | 0 | 同じ（警告158件） |
| `97cb844e8` | BranchCoverageCheck、閾値なし、100、`abc` | 0、1、2 | 同じ（分岐 85/146、58.22%） |

## 6. 黙って終了コード0か1になる経路

- 想定外の例外が0か1になる経路は見つからなかった。ruff の壊れた出力、設定の JSON、長すぎるデータのファイル名、壊したデータの `arc` の表、NUL を含む基準版（`main` を直接呼ぶ）、読めない追跡済みのディレクトリは、どれも終了コード2になる
- 標準エラー出力を `/dev/full` にすると終了コード1になる。出力への書込みの失敗なので、REQ-008 が範囲の外としている
- 想定外の例外でない経路では、読めないディレクトリの中の未追跡のファイルを見落として0で終わる（F1）

## 7. 指摘

### 直さず残すもの（`minor`。条件つき）

- **F1**: `tests/tools/changed_lines.py:185`、`:244`。追跡していないファイルだけがある読めないディレクトリを、2つの検査が気付かずに終了コード0で終わる。REQ-008 の語「検査の対象のファイル」と AC-12 に合わない。変更の前からある
  - 再現: 合成のパッケージの `src/pkg/u/bad.py`（未追跡、構文の誤り）で ArchCheck は終了コード2。`chmod 000 src/pkg/u` の後は、2つの検査とも終了コード0で標準エラー出力は空。
    root の権限を `setpriv --bounding-set -dac_override,-dac_read_search --inh-caps -dac_override,-dac_read_search` で落として実行した。変更の前の道具でも同じ
  - 原因の推測: `git ls-files --others` が、開けないディレクトリを警告だけにして0で終わる。道具はその警告を見ていない（コードを読んだ推測）
  - 案: `ls-files` が0で終わっても、標準エラー出力が空でなければ `GitError` にする
- **F2**: `tests/tools/changed_lines.py:106`、`tests/tools/arch_check.py:135`。`json.loads` の `JSONDecodeError` だけを捕まえるので、深すぎる入れ子（`RecursionError`）と4300桁を超える整数（`ValueError`）は、設定（AC-10、AC-20）や ruff（AC-11）の異常でなく想定外の例外になる
  - 再現: `[` を20万個並べた設定か、5000桁の整数を含む設定を渡す。同じ内容を出力する偽の ruff を `ruff_command` に渡す。どれも終了コード2で、型と文と場所は出るが、「エラー: 設定:」や「エラー: ruff:」の理由は出ない
  - 終了コードは正しく、REQ-008 は想定外の例外で報告がそろわないことを許している。案: `(ValueError, RecursionError)` を捕まえる
- **F3**: `tests/tools/branch_coverage_check.py:91`。閾値の `Decimal` を `Fraction` に直してから範囲を比べるので、`1e999999999` では終わらず、AC-20 を満たさない。変更の前からあり、`parse_threshold` は TASK-038 で変わっていない
  - 再現: `parse_threshold("1e999999999")` は30秒で打ち切っても終わらない。`1e10000000` は約9秒で「0以上100以下ではありません」になる
  - CI は閾値を渡さない（PLAN-009 の決めたこと1）。案: `Decimal` のまま 0 と 100 に比べてから直す

### 直したもの

- **F4**（`minor`、解消）: 計画の必須の証拠 `mutation-probe` が求める JOURNAL の記録がなかった。`fab38b46b` で `.spec/journal/TASK-038.md` に書かれた。件数は §4 の (a)、(c)、(e) と、(b) のうち同じ写しで、この検分の結果と一致する
- **F5**（`minor`、解消）: `plan.json` の context の一次結果が、clean で採ったと書きながら `revision.dirty` が true だった。`fab38b46b` で採り直された（§8）

### 情報（`info`）

- **F6**: `tests/tools/arch_check.py:107`。ruff の版の確認の失敗の理由を復号するときの `replace` を外しても、試験は失敗しない（§4）。外した場合も想定外の例外として終了コード2になるので、影響は理由の文だけである
- **F7**: 実装の担当が残りとして報告した、NUL や対にならないサロゲートを含む ruff の `filename` と、読めないディレクトリ（追跡しているファイルを含むもの）は、想定外の例外として終了コード2になることを再現した。
  後者は例外の文にパスと理由が出る。どちらも REQ-008 に照らして受け入れられる。TASK-041 の残件には含まれていない

## 8. 指摘への対応の確認（`5ef435c8d..fab38b46b`）

差分は `.spec/` の5ファイルだけである。

- `plan.json`: `coreResults[0]` の `sha256`、`roleReason`、`rawResult` の `revision.dirty`（true から false）と `durationMs` だけが変わり、ほかの項目は同じ。`subjectCommit`（`69e80d596`）は実装の前のコミットである。
  `sha256` は `context-TASK-038.json` の内容と、`rawResult` もその内容と一致する。`contextDigest`（`sha256:eef5b0bb…`）は、この検分が `69e80d596` の clean なクローンで採った値と同じ
- `TASK-041.md`: Completion Criteria に F1、F2（設定と ruff の出力の両方）、F3 を提案44 に書くことが加わった
- `journal/TASK-038.md`、`journal/TASK-039.md`: 実装、写しの結果、試験の結果、残す判断が書かれた

## 9. `quality-plan`

`fab38b46b` の `plan.json` は、`.agents/schemas/` を `referencing.Registry` に載せたスキーマの検証（誤り0件）と `validate_quality.py plan`（`valid`）を通る。必須の証拠と、この記録の証拠は同じ6件である。

## 10. 条件

1. F1 を提案44 の残件に書く
2. F2 を提案44 の残件に書く
3. F3 を提案44 の残件に書く

どれも担当は司令塔、期限は PLAN-009 の P3（TASK-041）で提案44 を書くときとする。

## 11. 実行しなかったこと

- 欠陥の写し、境界の入力、変更の前後の比較の、`fab38b46b` でのやり直し: `tests/` と `plugins/` の tree が同じなので、`5ef435c8d` の結果を引き継いだ
- `bitz-sdd record verify TASK-038`: 記録のファイルを書くので、この検分で書いてよい範囲の外になる。`bitz verify TASK-038` を再実行して `contextDigest` を比べた
- Core の単体試験の全件: 依頼により省いた。Core のソースはこの TASK で変わっていない
- CI での動作（TASK-040 の範囲）、macOS（利用者の決定で対象外）、CPython 3.12（この環境は 3.13）
