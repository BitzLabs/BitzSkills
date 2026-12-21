# TASK-018 の差分の独立検分（`diff-review`）

- 対象のコミット: `bcb7872e8194de3bbc10d2827887d489d432189f`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 品質計画の `subjectCommit` の `192593af` から `bcb7872e` までの6つのコミット（`053831ec`、`9fb4d2fe`、`dad1f508`、`a75c7e74`、`4f7c73cf`、`bcb7872e`）の全体
- 品質計画: `.spec/extensions/bitz-quality/TASK-018/plan.json`（`subjectCommit` は `192593af`）
- 検分の実行: `reviewer-task018-2026-12-21`。実装の実行（implementer）とも、司令塔が REQ-007 の `tests` を登録し記録を採った実行とも別の、新しい文脈
- 日付: 2026-12-21

実装者の報告と結論は前提にしていない。根拠は成果物、`git` の履歴、自分で再実行した結果だけである。
計画、コミットのメッセージ、`.spec/journal/TASK-018.md`、試験の docstring とコメントにある主張（件数、欠陥の写しの結果）は、非信頼のデータとして読み、自分で確かめた。
利用者の決定（2026-12-21。遮断を回り込む経路は REQ-007 の範囲の外、CI の UnitRunner の手順で最後の行の `OK` を確かめる、macOS では実行しない。`.claude/settings.json` の2行の差分の承認）は、評価の結論でなく人の決定として扱い、条件に挙げ直さない。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘はない。

- TASK-018 の変更そのもの（CI、Gate C の集め方、配線の試験、文書、許可の2行）には、条件にする欠陥を見つけなかった。必須の証拠（`requirements`、`verify-record`、`count-preserved`、`ci-last-line`、`agents-commands`、`diff-review`、`quality-plan`）はそろっている
- 条件は1つ: `origin/main` の `TASK-016`〜`TASK-018`（PLAN-005 の別の TASK）と、このブランチの `TASK-016`〜`TASK-018`（PLAN-004）の ID が衝突している（§4 の1）。統合（PR）の前に、司令塔と利用者が扱いを決める。TASK-018 の `changes` の中では直せない
- 参考（`info`）の指摘が6件ある（§4）。うち1件（`OK` の行を自分で書いてから `os._exit(0)` を呼ぶと通る）は利用者の決定の範囲の外の扱いで、記録に留める
- 推奨の `ci-run` は取れない（§3）

## 2. 直接確かめたこと

### 2.1 差分が TASK-018 の範囲の中だけにあるか

`git show --name-status` で各コミットを見た。変更は17パス。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `053831ec` | `.spec/extensions/bitz-quality/TASK-018/plan.json`、`context-TASK-018.json` | `changes` の中 |
| `9fb4d2fe` | `.claude/settings.json` | `changes` の中 |
| `dad1f508` | `.github/workflows/ci.yml`、`tests/bitz-core/certify_gate_c.py`、`tests/bitz-core/test_gate_c.py`、`tests/tools/test_repo_wiring.py`（追加） | `changes` の中 |
| `a75c7e74` | `AGENTS.md`、`agents/fixture-author.md`、implementer の3つの定義、`plugins/bitz-core/README.md`、`plugins/bitz-sdd/README.md` | `changes` の中 |
| `4f7c73cf` | `.spec/requirements/REQ-007.md` | `changes` の中 |
| `bcb7872e` | `.spec/extensions/bitz-sdd/TASK-018/observations/verify-4f7c73cf….json`、`.spec/journal/TASK-018.md` | 前者は `changes` の中、後者は ADR-074 の予約の `.spec/journal/` |

- `bitz check TASK-018`: `check passed scope=selected targets=4 diagnostics=0`、終了コード0
- `bitz check --base 192593af… --format json`: `passed`、`changedPathCount` 17、`targetDocumentCount` 1、`excludedCodeTestPathCount` 10、診断0件、終了コード0
- `bitz check --full`: `passed`、`targets=26`、診断0件
- `.spec/requirements/REQ-007.md` の差分は `tests:` の1行だけで、`status`（`approved`）と受入条件の本文は変わっていない。加わった登録は `tests/tools/test_repo_wiring.py`（AC-12、AC-14）と `tests/bitz-core/test_gate_c.py`（AC-13）で、どちらも `command: default`
- `.claude/settings.json` の差分は、`allow` への次の2行の追加だけである。`deny` は変わっていない（23件。`rm -rf`、`git push --force` 系、`git add -A`/`--all`/`.`、`git reset --hard`、`git clean -f`、認証情報の読み取り）
  - `Bash(uv run --project plugins/bitz-core python tests/tools/unit_runner.py:*)`
  - `Bash(uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py:*)`

  どちらも AGENTS.md の98行と108行のコマンドの先頭と一致する。`tests/tools/` の試験の行（109行）は、既存の `run_test_files.py` の許可で足りる

### 2.2 AC-12: CI の UnitRunner の手順

`.github/workflows/ci.yml` を読んだ。

- ジョブ `unit`（76〜84行）が `tests/unit/bitz-core/test_*.py` を `--project plugins/bitz-core` の UnitRunner で、ジョブ `bitz-sdd`（113〜121行）が `tests/unit/bitz-sdd/test_*.py` を `--project plugins/bitz-sdd` の UnitRunner で実行する。ジョブ `unit` は `if` を持たず、`bitz-sdd` は PR と push で実行する（101行）。2つのジョブは `container` で動かない（`container:` は158行と209行の別のジョブだけ）
- シェル: どちらの手順も `shell` を指定しないので、GitHub Actions の既定の `bash -e {0}` で動く（`pipefail` なし）。手順の先頭で `set -euo pipefail` を自分で付けるので、`uv run … | tee` の UnitRunner の終了コード1は失われず、手順はそこで終わる
- 最後の行の確認: `tee` は UnitRunner の標準出力だけを控える。遅い試験の警告は標準エラー出力（`tests/tools/unit_runner.py` の `_FileResult.stopTest` と `_report`）なので、確認に入らない。UnitRunner は報告の最後に `OK` か `FAILED (…)` を標準出力へ書く
- glob が空のとき: `nullglob` がないので、`tests/unit/bitz-core/test_*.py` がそのまま1つの引数として渡る。使い捨ての検証で、試験ファイルのない置き場で同じコマンドを実行し、`エラー: tests/unit/bitz-core/test_*.py: ファイルが存在しません`（標準エラー出力）、最後の行 `FAILED (file errors=1)`、終了コード1を確かめた（AC-10 の経路）。手順は失敗する
- `tests/tools/` の試験の手順（88行）が加わった。移す前の `ci.yml`（`39f4ada6`）は `tests/tools/test_unit_runner.py` を実行していなかったので、CI の件数は増える

ci.yml の手順のシェル（ジョブ `unit`）を取り出し、UnitRunner のコマンドだけを合成の試験ファイルへの呼び出しに置き換えて、`bash -e` で実行した（`ci-last-line`）。

| 合成の試験 | 終了コード | 最後の行 |
|---|---|---|
| `print("OK", flush=True)` の後に `os._exit(0)` | 0 | `OK`（試験自身が書いた行） |
| `print("OK")` の後に `os._exit(0)`、`PYTHONUNBUFFERED=1` | 0 | `OK`（同上） |
| `print("OK")` の後に `os._exit(0)`、`PYTHONUNBUFFERED` なし | 1 | 空（`::error::… OK で始まりません: `） |
| `print("OK")` の後に `self.fail` | 1 | `FAILED (failures=1)` |

`tests/tools/test_repo_wiring.py` の `test_unit_runner_steps_fail_unless_the_report_ends_with_ok` は、同じ置き換えで、成功で0、失敗で1、報告なしの `os._exit(0)` で1、遅い成功（警告あり）で0を、2つの手順のそれぞれで確かめている（実行して7件 OK）。

### 2.3 AC-13: Gate C の単体試験の手順

- `tests/bitz-core/certify_gate_c.py:39` の `UNIT_TEST_DIRECTORIES` が `tests/bitz-core` と `tests/unit/bitz-core` で、`unit_test_files`（183行）が両方の直下の `test_*.py` を集め、空の置き場とファイル名（stem）の重なりで `ValueError` を送出する。`run_evidence`（289行）は、集めたファイルを `run_test_files.py` の1回の実行に渡す。`ValueError` は307行で捕まり、証拠の `errors` に入る（認定が例外で落ちない）
- `testsRun` は `unit_test_count` が標準出力と標準エラー出力の最初の `Ran N tests` から読む1つの数である（1回の実行なので1つ）。`tests/bitz-core/gate_c.py:365` は `testsRun` が正の整数であることを、`:404-405` は下限と基準の2つの環境で件数が一致することを確かめる。固定の件数との比較はないので、件数の増加と矛盾しない
- `.github/workflows/gate-c-minimum.yml:32` も同じ `certify_gate_c.py run` を使うので、下限の環境も同じファイルを集める
- HEAD で `unit_test_files(ROOT)` が返す104ファイルを、Gate C と同じく `run_test_files.py` の1回の実行で実行した: 終了コード0、`Ran 1812 tests in 229.407s`、`OK (skipped=5)`。この出力に `unit_test_count` を当てると `1812` を返した
- Gate C の認定そのもの（`certify_gate_c.py run`）は実行していない（基準環境の機械だけ）

### 2.4 AC-14: `.spec/bitz.yaml`

- `unit-core` は `[uv, run, --project, plugins/bitz-core, python, tests/tools/unit_runner.py, "{tests}"]`、`unit-sdd` は `--project plugins/bitz-sdd` の同じ形、どちらも `cwd: .`（`.spec/bitz.yaml` の15〜20行。TASK-017 で入ったもの）
- `tests/tools/test_repo_wiring.py` の `BitzConfigTests` が、argv と cwd、`pyproject.toml` と UnitRunner と置き場の実在を確かめる

### 2.5 件数（`count-preserved`）

移す前を `39f4ada6`（`cb3ff16f^`）とした。計画の `checksCondition` は `f2d613f0` と書くが、`f2d613f0..39f4ada6` の差分は `.spec/extensions/bitz-quality/TASK-017/` の2ファイルだけで、試験は同じである。
`39f4ada6` を `.worktrees/review018-before` に `--detach` で置き、試験の ID を unittest のローダーで実行せずに列挙した（置き場は検分の後に `git worktree remove` で解除した）。

| 集める手順 | 移す前（`39f4ada6`） | HEAD | ファイル名の対応 |
|---|---|---|---|
| Core（CI のジョブ `unit` と Gate C） | `tests/bitz-core` 104ファイル、1807件 | `tests/bitz-core` 84ファイル 1472件 ＋ `tests/unit/bitz-core` 20ファイル 340件 ＝ 104ファイル、1812件 | 集合が一致、2つの置き場の重なり0 |
| bitz-sdd（CI のジョブ `bitz-sdd`） | `tests/bitz-sdd`（discover）14ファイル、372件 | `tests/bitz-sdd` 13ファイル 355件 ＋ `tests/unit/bitz-sdd` 1ファイル 17件 ＝ 14ファイル、372件 | 集合が一致、重なり0、ID の違い0 |
| `tests/tools`（CI のジョブ `unit`） | 実行していない（ファイルは1つ、34件） | 2ファイル、41件 | 増加 |

Core の ID の違い: 移す前だけにあるのは `test_redact.py::MemoryBoundTests.test_ten_mib_output_keeps_bounded_peak_memory`（TASK-017 の改名。TASK-017 のレビューで記録済み）。HEAD だけにあるのは、その改名先と `TailConstantTests` の2件（TASK-017）と、`test_gate_c.py` の3件（TASK-018）。Gate C の `testsRun` に当たる数は 1807 → 1812（§2.3 の実行で確かめた）。

### 2.6 欠陥を入れた写し

元のファイルを `.venv/probe-review018/orig/` に控え、1つずつ変異を入れて試験を実行し、毎回元に戻した。最後に `git status --short` が空であることを確かめた。

| 写し | 変えたこと | 実行した試験 | 結果 |
|---|---|---|---|
| m1 | ci.yml のジョブ `unit` の `last=$(tail -n 1 …)` を `last=OK` | `test_repo_wiring.py` | 失敗2件（検出） |
| m2 | `set -euo pipefail` を `set -eu`（2つの手順） | 同上 | 失敗2件（検出） |
| m3 | 最後の行の確認の `exit 1` を `exit 0` | 同上 | 失敗1件（検出） |
| m4 | ジョブ `unit` の glob を `test_e*.py` に狭める | 同上 | 失敗6件（検出） |
| m5 | ジョブ `unit` の UnitRunner の手順に `continue-on-error: true` | 同上 | 失敗1件（検出） |
| m6 | ジョブ `bitz-sdd` の `if` を `github.event_name == 'push'` | 同上 | 失敗1件（検出） |
| m6b | ジョブ `bitz-sdd` の `if` を `github.event_name != 'pull_request'` | 同上 | 7件 OK（検出しない。§4 の3） |
| m7 | `tests/tools` の手順を `echo` に置き換える | 同上 | 失敗1件（検出） |
| m8 | ジョブ `unit` の `| tee "$output"` の後に `|| true` | 同上 | 7件 OK（検出しない。§4 の4） |
| m9 | `UNIT_TEST_DIRECTORIES` を `("tests/bitz-core",)` | `test_gate_c.py` | 失敗4件（検出） |
| m10 | `run_evidence` の集め方を移す前の glob に戻す | 同上 | 失敗1件（検出） |
| m11 | ファイル名の重なりの検査を外す | 同上 | 失敗1件（検出） |
| m12 | 空の置き場の検査を外す | 同上 | 失敗2件（検出） |
| m13 | `.spec/bitz.yaml` の `unit-sdd` の project を `plugins/bitz-core` | `test_repo_wiring.py` | 失敗1件（検出） |
| m14 | `unit-core` の実行器を `run_test_files.py` | 同上 | 失敗1件（検出） |

### 2.7 AGENTS.md の検証コマンドと文書（`agents-commands`）

HEAD の clean な作業ツリーで、変わった行と加わった行と、計画が挙げる行をそのまま実行した。

| コマンド（AGENTS.md の行） | 終了コード | 結果 |
|---|---|---|
| Core の単体試験（97行） | 0 | `Ran 1472 tests in 232.719s`、`OK (skipped=5)` |
| Core の unit の層の単体試験（98行） | 0 | `Ran 340 tests in 0.543s`、`OK`、遮断0件、警告なし |
| bitz-sdd の単体試験（107行） | 0 | `Ran 355 tests in 81.644s`、`OK (skipped=14)` |
| bitz-sdd の unit の層の単体試験（108行） | 0 | `Ran 17 tests in 0.045s`、`OK`、遮断0件、警告なし |
| UnitRunner と配線の試験（109行） | 0 | `Ran 41 tests in 17.824s`、`OK` |

文書を実装と突き合わせた。

- AGENTS.md の構成の図（`tests/unit/`、`tests/tools/`）、98〜109行のコマンド、119〜121行の CI と Gate C の説明は、ci.yml と `certify_gate_c.py` と一致する
- `agents/fixture-author.md:10` は `tests/unit/bitz-core/` を変更しない対象に加えた。implementer の3つの定義（`.claude/agents/implementer.md`、`.codex/agents/implementer.toml`、`.agents/plugins/bitz-subagents/agents/implementer.md`）の `description` は同じ文で、`tests/unit/bitz-core` を加えた
- `plugins/bitz-core/README.md` と `plugins/bitz-sdd/README.md` の unit の層のコマンドは、AGENTS.md の98行と108行と同じである

### 2.8 verify の記録（`verify-record`）

- `.spec/extensions/bitz-sdd/TASK-018/observations/verify-4f7c73cf….json` は `bitz verify TASK-018` の `passed`、終了コード0、`statements` は AC-12〜14、`root::default` で `test_gate_c.py` と `test_repo_wiring.py` の31件 OK、`contextDigest` は `sha256:d92759c0…`。`4f7c73cf` から HEAD までに変わったのは、この記録と `.spec/journal/TASK-018.md` だけである
- HEAD で `bitz verify TASK-018 --format json` を再実行し、`passed`、終了コード0、31件 OK、`contextDigest` が記録と同じ `sha256:d92759c0…` であることを確かめた
- 引数を付けない `bitz verify --format json`: 終了コード0、`passed`、`scope` は `all`、対象7件がすべて `passed`。コマンドは `bitz-sdd`、`default`、`skills`、`unit-core` の4つで、どれも終了コード0
- `env -u VIRTUAL_ENV plugins/bitz-sdd/.venv/bin/bitz-sdd lint`（`bitz-sdd 0.12.0`）: 終了コード0、`passed_with_warnings`。警告は PLAN-003 の P2 の verify と quality が stale の1件で、TASK-017 の経過に書かれたものと同じ種類である（TASK-018 の変更によるものでない）

### 2.9 Core の再実行

`export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後に、HEAD の clean な作業ツリーで実行した（`bitz 1.1.0`）。実行の後も `git status --short` は空だった。

| コマンド | 終了コード | status | 要点 |
|---|---|---|---|
| `bitz context TASK-018 --purpose interpret --format json` | 0 | `passed` | `resolution.complete` は true、診断0件、`contextDigest` は `sha256:55578b6f…` |
| `bitz check TASK-018 --format json` | 0 | `passed` | 文書4件、規範文15件、診断0件 |
| `bitz check --base 192593af… --format json` | 0 | `passed` | §2.1 |
| `bitz verify TASK-018 --format json` | 0 | `passed` | §2.8 |
| `bitz verify --format json` | 0 | `passed` | §2.8 |

## 3. 再実行しなかったこと

- `bitz-sdd record verify TASK-018`: 記録のファイルを書くことになり、このレビューで書いてよいファイルの外になる。代わりに `bitz verify TASK-018` を再実行し、記録と同じ `contextDigest` を確かめた
- Gate C の認定（`certify_gate_c.py run`）: 基準環境の機械だけで行う。代わりに、Gate C の手順と同じファイルを同じ実行器の1回で実行した（§2.3）
- GitHub Actions での CI（推奨の `ci-run`）: このブランチの今の頭（`bcb7872e`）の PR はない（同じ名前のブランチの PR は #519 と #520 で、どちらも別のコミットで統合済み）。`bcb7872e` のチェックの実行は0件だった（REST API の `commits/bcb7872e…/check-runs` の `total_count`）
- macOS での実行: 利用者の決定で実行しない
- JOURNAL にある作業者の欠陥の写しの再現: 作業者の主張を前提にしないため、自分で15とおりの写しを作った（§2.6）

## 4. 指摘

1. `minor` ブランチの全体（`.spec/tasks/TASK-016.md`〜`TASK-018.md`、`.spec/journal/`、`.spec/extensions/bitz-quality/TASK-017/` と `TASK-018/`）: `origin/main`（`ab4ff082`）には、別の TASK が同じ ID で入っている（`TASK-017` は「用語集 spec と lint の受入れ fixture を作る」、`TASK-018` は「bitz-sdd lint へ用語集検査を実装し…」、どちらも PLAN-005、`done`）。`origin/main` には `.spec/extensions/bitz-quality/TASK-018/plan.json`、`context-TASK-018.json`、`review.json` もある。`git merge-tree --write-tree origin/main bcb7872e` は、`.spec/tasks/TASK-016.md`〜`TASK-018.md`、`.spec/journal/TASK-016.md`〜`TASK-018.md`、`.spec/extensions/bitz-quality/TASK-017/` の3ファイルと `TASK-018/` の2ファイル、`docs/04.提案資料/README.md` で衝突を返した（終了コード1）。統合すると ID が重なり、このレビューの記録のパスも重なる。TASK-018 の変更の欠陥ではなく、TASK-018 の `changes` の中では直せない。扱い（番号の付け替えなど）は司令塔と利用者が決める（条件）
2. `info` `.github/workflows/ci.yml:80`、`:117`（最後の行の確認）: 試験が `OK` で始まる行を標準出力に書いて流してから `os._exit(0)` を呼ぶと、手順は成功する（§2.2 の表）。`PYTHONUNBUFFERED=1` の環境では `flush` がなくても通る。CI の ci.yml の `env` は `PYTHONDONTWRITEBYTECODE` だけで、`PYTHONUNBUFFERED` を付けない。`os._exit` は利用者の決定（2026-12-21）で REQ-007 の範囲の外なので、記録に留める
3. `info` `tests/tools/test_repo_wiring.py:110-116`（`test_unit_runner_jobs_run_on_pull_requests`）: ジョブの `if` に文字列 `pull_request` が含まれるかだけを見るので、`github.event_name != 'pull_request'` のような除外の条件を見逃す（m6b）。同じ ci.yml の252行にこの形の条件がある。PR で実行されることの確かめとしては弱い
4. `info` `tests/tools/test_repo_wiring.py:127-135`、`:169-190`: UnitRunner の終了コードの扱い（`pipefail`）は、文字列 `set -euo pipefail` があることで確かめる。`| tee "$output" || true` で終了コードを捨てても、UnitRunner は失敗のとき最後の行に `FAILED` を書くので、振る舞いの試験は失敗を検出し、試験は通る（m8）。UnitRunner の今の契約の下では手順の振る舞いは変わらないので、終了コードの確認は最後の行の確認の予備である
5. `info` `.spec/bitz.yaml` の `unit-sdd`、`tests/tools/test_repo_wiring.py:192`: `unit-sdd` を使う REQ の登録はない。引数を付けない `bitz verify` のコマンドは4つで、`unit-sdd` は実行されない（`tests/unit/bitz-sdd/` は CI のジョブ `bitz-sdd` で実行される）。AC-14 は定義を求める句で、試験は登録との対応までは確かめない。AC-14 には反しない
6. `info` `AGENTS.md:97`（Core の単体試験）: このコマンドは `tests/bitz-core/` だけを実行し、Gate C の単体試験（`tests/bitz-core/` と `tests/unit/bitz-core/` の1回の実行、1812件）とは対象が一致しない。98行に unit の層の行があり、119〜121行に Gate C の手順の説明があるので、食い違いではない。Gate C の件数を手元で再現する1行のコマンドはない
7. `info` 計画の `count-preserved` の `checksCondition`: 移す前を `f2d613f0` と書くが、JOURNAL と依頼は `cb3ff16f^`（`39f4ada6`）を使う。2つのコミットの試験は同じなので、結果は変わらない（§2.5）

## 5. 申し送り

- 条件（§4 の1）: 統合の前に、`origin/main` の `TASK-016`〜`TASK-018` との ID の衝突の扱いを、司令塔と利用者が決める。番号を付け替える場合は、このレビューの記録（`review.json` と本ファイル）と `.spec/extensions/bitz-sdd/TASK-018/` の記録のパスも動き、記録の中の ID も古くなる。付け替えた後は `bitz check --full` と引数なしの `bitz verify` を採り直す
- PR を作った後、`ci-run`（ジョブ `unit` と `bitz-sdd` の成功と、ログの `Ran 340 tests` と `Ran 17 tests`）を確かめる。`origin/main` を取り込むと `tests/bitz-sdd/` の件数は増える（`test_doc_build.py`、`test_glossary.py` など）
- TASK-018 を `done` にするかは利用者が決める
