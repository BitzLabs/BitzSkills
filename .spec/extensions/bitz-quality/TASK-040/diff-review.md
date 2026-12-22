# TASK-040（2つの検査を CI の手順に加える）の独立品質レビュー（`diff-review`）

- 対象のコミット: `6ea08f884a292136ce44686a4e8dae4c5ad70632`
- 検分の経過: 1回目は `12d56e145`（実装は `c9ee75f38`）で行い、軽微3件（L1〜L3）を報告した。その後の差分（§9）を読み、`6ea08f884` で Core の一次結果、試験、崩した写し、手順の実行をやり直し、
  PR #538 の CI のログを読んで、この記録にした。`tests/`、`.github/`、`plugins/`、`fixtures/`、`AGENTS.md`、`.spec/requirements/` の内容は、
  `299dfa8ec`、CI が実行した PR の先頭 `5579acc1e`、`6ea08f884` で同じである（`git rev-parse <コミット>:<パス>` で比べた）
- 範囲: 実装 `c9ee75f38`（`ci.yml`、`test_repo_wiring.py`、`AGENTS.md`、REQ-013 の `tests`）、計画 `f1e9ec842`、軽微の直し `299dfa8ec`、verify の記録 `b4fdc9855` と `5579acc1e`、JOURNAL `12d56e145` と `6ea08f884`
- 品質計画: `.spec/extensions/bitz-quality/TASK-040/plan.json`（Q2。必須の証拠は `requirements`、`verify-record`、`mutation-probe`、`wiring-regression`、`pr-ci-log`、`diff-review`、`quality-plan`）
- 規範: 承認済みの REQ-013（AC-01〜07）、REQ-007 の AC-12、PLAN-009 の「CI の手順」
- 検分の実行: `reviewer-task040-quality-2026-12-22`。implementer と司令塔のどの実行とも別の実行である
- 日付: 2026-12-22

根拠は成果物、`git` の履歴、GitHub の API の読み取り、自分で再実行した結果である。依頼文と JOURNAL の主張は確かめる対象として読んだ。
一時ファイルと使い捨てのクローンは `.venv/probe-rev040/` に置き、検分の後に消した。正本の `ci.yml` は変えていない。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はなく、必須の証拠7件はそろっている。
条件は、直さなかった `minor` 1件（L3）の扱いを決めることと、この記録を加えた PR の最終の先頭で必須のチェックを確かめることの2件である（§11）。

## 2. `requirements`

- `6ea08f884` で `bitz context TASK-040 --purpose interpret`: 終了コード0、`passed`、`resolution.complete` は true、文書4件、診断0件。`bitz check TASK-040`: 終了コード0、文書7件、規範文29件、診断0件
- 差分の範囲: `c9ee75f38` は TASK-040 の `changes` の中の4ファイルだけを変えた。REQ-013 の差分は `tests` の1行の追加だけで、受入条件の文は変わっていない。
  `ci.yml` の差分は、ジョブ `core-unit` の `fetch-depth: 0` と最後の手順の追加だけで、既存の手順、`permissions`、action は変わっていない。
  JOURNAL は `changes` にないが、`.spec/journal` の変更は TASK 境界の比較から除かれる（ADR-074 の Notes）

| AC | 手順の形 | 確かめた方法 |
|---|---|---|
| AC-01 | ジョブにも手順にも `if` がなく、最後の手順の最初に ArchCheck を実行する | 試験、手順の実行（§6）、CI のログ（§7） |
| AC-02 | ArchCheck の終了コードを `\|\| code=$?` で控えて続ける | 違反（1）と異常（2）の後も BranchCoverageCheck を実行した（§6） |
| AC-03 | PR は `HEAD^1`、push は `github.event.before`、それ以外は `HEAD` | 試験、手順の実行（§6）。PR は CI のログ（§7）。push の GitHub の上の値は未確認（§12） |
| AC-04 | どちらかが0以外なら `failed=1` とし、`exit "$failed"` で終わる | 手順の実行（§6）、崩した写し（§4） |
| AC-05 | 同じ手順で2つの層を UnitRunner で実行し、`$RUNNER_TEMP/unit.coverage` に採って渡す | CI のログの340件と17件（§7） |
| AC-06 | `--threshold` を渡さない | 割合0.00%の変更でも、BranchCoverageCheck は手順を失敗させる理由にならなかった（§6。手順の失敗は ArchCheck の違反による） |
| AC-07 | 採取の終了コードと、標準出力の最後の行を確かめる | 手順の実行（§6）、崩した写し（§4） |

- `AGENTS.md` の CI の説明は、基準版、落とす条件、落とさない条件とも、実際の動きと合う

## 3. `verify-record` と試験の assert

- 記録 `.spec/extensions/bitz-sdd/TASK-040/observations/verify-299dfa8ec3709626c1dbb5b8da8821f35e98d3fc.json`: `passed`、`revision.dirty` は false、AC-01〜07、26件 OK
- `6ea08f884` で `bitz verify TASK-040`: 終了コード0、`passed`、26件 OK。`contextDigest`（`sha256:7834df1b…`）は記録と同じ。`bitz verify REQ-007`: 終了コード0、`passed`、84件 OK（ruff と coverage を加えない `default` のコマンド）

| 計画の項目 | assert している試験（`CoreUnitCheckStepRunTests`、`CoreUnitCheckStepTests`） |
|---|---|
| (1) 違反なしで成功 | `test_pull_request_compares_with_the_first_parent`、`test_push_compares_with_the_commit_before_the_push`、`test_schedule_and_dispatch_compare_with_the_checked_out_commit`。終了コード0、`::error::` なし、実行したコマンドと順序 |
| (2) 違反で失敗し、BranchCoverageCheck も実行 | `test_arch_violation_fails_after_running_branch_coverage` |
| (3) 異常（終了コード2）で失敗 | `test_abnormal_exit_of_each_check_fails`（検査ごとに片方だけ） |
| (4) 採取の失敗と報告なしの終了で失敗し、検査を実行しない | `test_failed_collection_fails_without_running_branch_coverage`（2つの層のそれぞれで、最後の行が OK のまま終了コード3と、`os._exit(0)`） |
| (5) 両方の失敗 | `test_failures_of_both_checks_are_reported`、`test_violation_and_failed_collection_are_both_reported` |
| (6) 閾値を渡さず、割合が低くても成功 | push の試験（62.50%）と `test_step_runs_the_pinned_commands_once` |
| (7) 4つの起動の種類の基準版 | (1) の3つの試験。集計の行の基準版のコミットと、分岐の数の両方で見分ける |
| 手順の置き場と条件 | `test_last_step_runs_both_checks_without_conditions`（最後の手順、`if` と `continue-on-error` がない） |

- 偽の `uv` は、`--project` をこのリポジトリの絶対パスに直して本物へ渡すだけで、検査の道具、UnitRunner、ruff、coverage は本物が動く。相対パスの解決を隠す点は、コマンドの文字列の照合と §6 の実行で補える
- 安定性（1回目の検分、`12d56e145`）: `PYTHONHASHSEED` を0、1、12345で順に、2〜5で4つ同時に実行し、7回とも OK。uv のキャッシュと `plugins/bitz-sdd/.venv` がない状態でも2回とも OK

## 4. `mutation-probe`

`6ea08f884` の使い捨てのクローンの `ci.yml` に欠陥を1つずつ入れ、次を実行した。

```
uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_repo_wiring.py
```

写しは48通りで、43通りで試験が失敗し、5通りでは失敗しなかった。計画の (a)〜(j) は12通りともすべて失敗した。

| 区分 | 入れた欠陥 | 結果 |
|---|---|---|
| (a) | 手順を欠く | 失敗 |
| (b)、(c) | ArchCheck か BranchCoverageCheck の `\|\| code=$?` を `\|\| true` にする | どちらも失敗 |
| (d) | 採取に `\|\| true` を付ける。`pipefail` を外す | どちらも失敗 |
| (e) | 最後の行の確認を外す | 失敗 |
| (f) | PR で2番目の親。push で `HEAD` | どちらも失敗 |
| (g) | ArchCheck の違反でその場で止まる | 失敗 |
| (h) | bitz-sdd の試験を採らない | 失敗 |
| (i) | `--threshold 85` を渡す | 失敗 |
| (j) | `fetch-depth: 0` を外す | 失敗 |
| 終了コード | `exit 0` にする。`exit` を消す。検査ごとに終了コード2を見逃す（2通り）。採取の終了コード3を見逃す。採取の失敗を通す。採取に失敗しても検査を実行する | 7通りとも失敗 |
| 基準版 | push で直前のコミット。定期と手動で直前のコミット。定期では何もせず成功する。解決できない基準版で成功する。`fetch-depth: 2` | 5通りとも失敗 |
| 条件と置き場 | 手順の `if`、`continue-on-error`。ジョブの `if`。手順を最後でなくする。ArchCheck が失敗したら BranchCoverageCheck を飛ばす | 5通りとも失敗 |
| コマンド | `--append` を外す。ruff の版を変える | どちらも失敗 |
| 元の UnitRunner の手順（REQ-007 AC-12） | 手順を消す。glob を狭める。`pipefail` を外す | 3通りとも失敗 |
| 集約のジョブ `unit`（L1） | `core-unit` の行に `\|\| true` を付ける。前に `exit 0`。前に `set +e`。`fixture-unit` の行を消す | 4通りとも失敗。`exit 0` と `set +e` は、直す前（`12d56e145`）には**失敗なし**だった |
| 起動の種類（L2） | PR に `paths-ignore`。PR に `branches`。`push` の `branches` を増やす。`schedule` を消す。`workflow_dispatch` を消す | 5通りとも失敗。`paths-ignore` と `schedule` は、直す前には**失敗なし**だった |
| 検出しないもの | 最後の行の確認を `*OK*)` に緩める。`permissions` を `contents: write` にする。検査の手順の前に `git checkout HEAD^2` の手順を加える。`cron` の曜日を変える。`"${EVENT_NAME}"` と書く | **失敗なし**（L4）。最後の1つは意味が同じで、欠陥ではない |

## 5. `wiring-regression`

- UnitRunner と配線の試験（AGENTS.md の検証コマンド）を `6ea08f884` で実行: 189件 OK、終了コード0
- REQ-007 AC-12 の試験は弱まっていない。以前は UnitRunner の手順だけを見たが、今は unit の層の置き場に触れるすべての手順を見て、決まった形に一致する採取の手順1つだけを除く。
  元の手順を崩した写しは3通りとも検出した（§4）
- AGENTS.md の表のコマンドと CI のコマンドが同じ形であることを、`test_agents_md_lists_the_tools_commands` と `test_agents_md_lists_the_same_branch_coverage_commands_as_ci` が確かめている

## 6. 手順のシェルの実行

`6ea08f884` のクローンで、`ci.yml` から取り出した最後の手順を `bash -e` で実行した（CPython 3.12.3、偽の `uv` は使わない）。

| 場面 | 終了コード | 結果 |
|---|---|---|
| push、`before` は `47fbdfd00` | 0 | 2つの検査の基準版は `47fbdfd00abe` |
| 定期、`before` は空 | 0 | 基準版は `6ea08f884a29`（HEAD） |
| PR の形、1番目の親は `47fbdfd00`（CI のときの `main`） | 0 | 基準版は `47fbdfd00abe` |
| PR の形、1番目の親は `9f725453e`（検分のときの `main`） | 0 | 基準版は `9f725453e029` |
| push、`before` が空 | 1 | 2つの検査とも終了コード2。基準版の指定がないと報告 |
| `bitz.cliargs` に `bitz.cli` の import と分岐2件を加える | 1 | ArchCheck は終了コード1（依存の向きと循環の2件）。BranchCoverageCheck も実行し「通った 0 / 全体 2、割合 0.00%」 |
| bitz-sdd の unit の層に失敗する試験を加える | 1 | 採取の失敗を2行で報告し、BranchCoverageCheck を実行しない |
| `RUNNER_TEMP` が実在しない | 1 | `tail: cannot open …` で止まり、原因の `::error::` は出ない（L3） |

純粋核でないモジュールの構文の誤り（ArchCheck だけが終了コード2）は、1回目の検分（`12d56e145`）で実行し、終了コード1で、BranchCoverageCheck も実行した。
黙って通る経路と、誤って落ちる経路は見つからなかった。

## 7. `pr-ci-log`

PR #538 の CI の実行 51023593521（`pull_request`、PR の先頭 `5579acc1e`、結果は `success`）のジョブ `core-unit`（157529492553）のログを、GitHub の API で自分で読んだ。時刻を除いた抜粋を示す。

```
HEAD is now at e232a8613 Merge 5579acc1e8c6fcc3af01fecea349eab6bbd2e337 into 47fbdfd00abe57823d8609002f7661a6747500b0
…
shell: /usr/bin/bash -e {0}
  UV_PYTHON: 3.12
  EVENT_NAME: pull_request
  PUSH_BEFORE:
起動の種類: pull_request、基準版: HEAD^1（47fbdfd00abe57823d8609002f7661a6747500b0）
--- ArchCheck
ArchCheck: 違反 0 件、警告 0 件（基準版 47fbdfd00abe）
--- 分岐カバレッジのデータの採取（bitz-core）
Ran 340 tests in 2.028s
OK
--- 分岐カバレッジのデータの採取（bitz-sdd）
Ran 17 tests in 0.182s
OK
--- BranchCoverageCheck
BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 47fbdfd00abe）
```

1. 手順は、起動の種類を `pull_request`、基準版を `HEAD^1`（`47fbdfd00abe…`）と書いた
2. この ID は、チェックアウトの行の `into` の後のコミットと同じである。API で読んだ `e232a8613` の1番目の親も `47fbdfd00`、2番目の親は `5579acc1e` だった
3. 2つの検査の集計の行はどちらも正常の形で、基準版は `47fbdfd00abe`。ログに `##[error]` の行はない
4. ジョブ `core-unit`（4分25秒）と、必須のチェック「Coreの単体試験」（157532437720）は `success`。必須のチェックの残り2件も `success`。PR では実行しない「Gate A 認定」だけが `skipped`

CI が実行したのは `5579acc1e` で、`6ea08f884` ではない。`6ea08f884` の差分は JOURNAL の6行の追加だけなので、この結果を引き継いだ。
この PR は純粋核のモジュールを変えないので、GitHub の上で、分岐を数えた報告と、違反でジョブが落ちることは見ていない。どちらも §6 の実行で確かめた。

## 8. 指摘

### 直さず残すもの（`minor`。条件つき）

- **L3**: `.github/workflows/ci.yml` の `check_collected`。標準出力の控えを作れないと、`last=$(tail -n 1 "$3")` の失敗で `bash -e` がその場で止まり、原因の `::error::` とまとめの判定が出ない
  - 再現: `RUNNER_TEMP` を実在しない場所にして手順を実行する。終了コードは1
  - 必ず失敗の側に倒れるので、AC-04 と AC-07 に反しない。影響は、原因を `tail` の文から読むことになる点だけである。案: `last=$(tail -n 1 "$3") || last=''`

### 直したもの

- **L1**（`minor`、解消）: 集約のジョブ `unit` の行の前に `exit 0` か `set +e` を加えても、試験が失敗しなかった。`299dfa8ec` で行の全体を比べるようになり、4通りの写しがすべて失敗する（§4）
- **L2**（`minor`、解消）: `on` から `schedule` を消しても、`pull_request` に絞り込みを加えても、試験が失敗しなかった。`299dfa8ec` で `test_workflow_starts_on_the_four_events_without_filters` が加わり、5通りの写しがすべて失敗する（§4）

### 情報（`info`）

- **L4**: `*OK*)` への緩和、`contents: write`、検査の手順の前の `git checkout`、`cron` の変更は、試験が見つけない（§4）。
  `*OK*)` に緩めても、UnitRunner の失敗の最後の行は `FAILED` で始まり、終了コードも別に確かめる。ほかの3つは REQ-013 も計画も試験を求めていない。今の `ci.yml` にはどれもない

## 9. 1回目の検分の後の差分（`12d56e145..6ea08f884`）

- `299dfa8ec`: `tests/tools/test_repo_wiring.py` だけ（11行の追加、1行の削除）。L1 の `assertIn` を行の全体の `assertEqual` に強め、L2 の試験を1件加えた。緩めた assert はない
- `5579acc1e`: verify の記録1件の追加だけ。前の記録（`c9ee75f38`）は残っている
- `6ea08f884`: `.spec/journal/TASK-040.md` の6行の追加だけ。CI の実行の番号、基準版、件数、ジョブの時間は、自分で読んだログと一致する。「`main` の先頭」は CI のときの先頭で、その後の `main` は `9f725453e`（PR #539）に進んだ。
  PR #539 の変更は `evals/`、`tests/skills/`、提案資料だけで、この PR の変更と重ならず、手元のマージで手順は終了コード0、`test_repo_wiring.py` は26件 OK だった

## 10. `quality-plan`

`6ea08f884` の `plan.json` は、`.agents/schemas/` を `referencing.Registry` に載せたスキーマの検証（誤り0件）と `validate_quality.py plan`（`valid`）を通る。`subjectCommit`（`ecc2d46e1`）は実装の前のコミットで、
context の一次結果の `sha256` は `context-TASK-040.json` の内容と一致する。必須の証拠と、この記録の証拠は同じ7件である。

## 11. 条件

1. L3 を残すと決めるか、直す。残す場合は提案44 の残件に書く。担当は司令塔、判断は TASK-040 を `done` にするかを利用者が決めるとき、記載の期限は PLAN-009 の P3（TASK-041）。今の TASK-041 の Completion Criteria には L3 が入っていない
2. この記録を加えた PR の最終の先頭で、必須のチェック3件が成功し、検査の手順の基準版がそのマージコミットの1番目の親であることを確かめる。担当は司令塔、期限は PR #538 の統合の前

## 12. 実行しなかったことと、確かめていないこと

- `main` への push の `github.event.before` の実際の値: 統合の後でなければ確かめられない。計画の `main-ci-log`（推奨）で、PLAN-009 の P3（TASK-041）で確かめる
- 定期と手動の、GitHub の上での起動: REQ-013 は手順のシェルの試験だけで確かめると定めている。手動の起動はしていない
- fork からの PR: 実行していない。`pull_request` の起動で秘密を使わないことを、`ci.yml` を読んで確かめただけである
- `bitz-sdd record verify TASK-040`: 記録のファイルを書くので、この検分で書いてよい範囲の外になる。`bitz verify TASK-040` を再実行して `contextDigest` を比べた
- Core の単体試験の全件、適合試験、Gate の認定: 依頼により手元では省いた。CI のログでは、Core の単体試験1473件が OK で、「Coreの適合試験」が `success` だった
- macOS: 利用者の決定で対象外
