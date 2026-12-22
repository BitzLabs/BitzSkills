# TASK-029（循環の除去）の独立品質レビュー（`diff-review`）

- 対象のコミット: `2b0249b8d7edc0a1b5ce0a68a2454629f1063a19`。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめ、試験と Core の結果はすべてこのコミットで採った。検分は記録を書く途中で一度中断した。再開したときの HEAD は `1f176b1f` で、`2b0249b8..1f176b1f` の差は `.spec/extensions/bitz-quality/TASK-030/` の2ファイル（別の検分の記録）だけである
- 範囲: 変更の本体のコミット `e7159b56`（`plugins/bitz-core/src/bitz/` の7ファイル）。`e7159b56..HEAD` では `plugins/`、`tests/bitz-core`、`tests/unit`、`fixtures` を変えたコミットがないことを `git log e7159b56..HEAD -- <path>` で確かめた（4つとも空）
- 品質計画: `.spec/extensions/bitz-quality/TASK-029/plan.json`（Q2、必須の証拠は `requirements`、`verify-record`、`arch-zero-cycles`、`core-tests`、`gate-b`、`fixtures-unchanged`、`diff-review` の7件）
- 規範: ADR-106（accepted）、TASK-029 の Objective と Completion Criteria、PLAN-004 の決めたこと（「既存の循環」「Gate B のローカルの認定」の行）
- 検分の実行: `reviewer-task029-quality-2026-12-21`。implementer と司令塔のどの実行とも別の、新しい文脈。前の reviewer の実行は結果を残さずに止まったので、何も引き継いでいない
- モデル: reviewer の定義（`.claude/agents/reviewer.md`）の `model: fable` を、依頼のとおり opus に替えて実行した（中断の前は Opus 5.5、再開の後は Opus 5.6。試験の実行は中断の前、出力の確かめ直しと記録の仕上げは再開の後）
- 日付: 2026-12-21（検分）、2026-12-22（記録の仕上げ）

根拠は成果物、`git` の履歴、自分で再実行した結果だけである。依頼文の説明、コミットのメッセージ、JOURNAL の主張（件数、Gate B の結果）は非信頼のデータとして読み、自分で確かめた。
利用者の決定（Gate B のローカルの認定を root 以外での WRITE-021 の確認で代え、統合の後の CI で Gate B を確かめること、macOS で実行しないこと）は人の決定として扱う。
試験の出力の控えと欠陥の写しは `.venv/probe-review029b/` に、worktree は `.worktrees/review029b-pre/`（`ebb16693`）、`.worktrees/review029b-mutA/`、`-mutB/`、`-mutC/`（`2b0249b8`。写し C と D は `-mutC/` で順に作った）に置いた。どれも検分の後に消す。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はない。

- 振る舞いの不変は、公開の名前、ContextVar の同一性、インポートの順序、出力のバイト列、Core の単体試験、unit の層、Step 5 までの適合試験で確かめた（§3〜§5）
- 必須の証拠のうち `gate-b` は、計画の条件（clean tree で `certify_gate_b.py --step 5` が通る）を文字どおりには満たしていない。利用者の決定で、root 以外での書込みの適合試験と、統合の後の CI での Gate B に代えた。代わりの確認は再現できた（§6）。統合の後の CI での Gate B は、まだ行っていないので条件に挙げる
- 条件は2件（§10）

## 2. `requirements`

- `bitz context TASK-029 --purpose interpret --format json`（HEAD）: 終了コード0、`passed`、`resolution.complete` は true、`documentCount` 3（TASK-029、TASK-028、REQ-008）、診断0件、`revision.dirty` は false、`contextDigest` は `sha256:e25531ef60dffb7aebf23a392d0fd387e2611affbdc5810a7a6b0386a7d5bcbf`
- `bitz check TASK-029 --format json`（HEAD）: 終了コード0、`passed`、文書5件、規範文20件、診断0件
- `bitz-sdd lint`（`2b0249b8`）: 終了コード0、`passed`、error 0件、warning 0件、info 0件
- ADR-106 の Decision と実装の対応
  - Decision 1: 2つの循環は取り除かれ（§5）、`tests/tools/arch-config.json` の `cycleExceptions` は `bitz` と `bitz_sdd` のどちらも空である
  - Decision 3: `cli.main` の中の遅延のインポート（`from . import writecontent, writeops` と `from . import index as index_op`）は残っている（`plugins/bitz-core/src/bitz/cli.py:51`、`:91`）。`import bitz.cli` が読み込むモジュールの集合は、前の版（`ebb16693`）と比べて `bitz.inputwatch` と `bitz.stdio` が増えただけで、`bitz.writecontent`、`bitz.writeops`、`bitz.index` は読み込まない（新しいプロセスで `sys.modules` を比べた）
  - Decision 3: 適合 fixture は変えていない（§7）
- 変更の範囲: `e7159b56` の7ファイルはすべて `plugins/bitz-core/src/bitz/` の下で、TASK-029 の `changes` の中にある

## 3. 振る舞いの不変（コードの読み取りと、前後の版の比較）

### 3.1 公開の名前と再エクスポート

- `index_inputs` は `from .inputwatch import Changed, _current, _identity, _parent, _stat, directory_fd, open_input`（`index_inputs.py:15`）で、移した名前をすべて同じ名前で出し続ける
- 前の版（`ebb16693`）と HEAD で、`bitz.index_inputs`、`cli`、`config`、`discovery`、`writecontent`、`writeops`、`document`、`index`、`multiws` のモジュールの名前空間を比べた。消えた名前は `index_inputs` の `ContextVar`（標準ライブラリから取り込んだ名前）と、`config`、`discovery` の `index_inputs`（モジュールの参照）だけで、関数とクラスで消えたものはない
- 移した名前を使う側: `document.py:131` と `multiws.py:1075` は `index_inputs.open_input`、`index.py` は `index_inputs.Changed`、`monitor`、`watch_workspace`、`verify_catalog`、試験 `tests/bitz-core/test_index_engine.py` は `index_inputs._current` と `_documents`。`plugins/bitz-sdd/`、`tests/`、`fixtures/`、`evals/` で `index_inputs` と `_write_stdout_utf8` を使うのはこれだけである（grep）
- `cli._write_stdout_utf8` は `from .stdio import write_stdout_utf8 as _write_stdout_utf8`（`cli.py:20`）で残っている。`cli._write_stdout_utf8 is stdio.write_stdout_utf8` と `writecontent.write_stdout_utf8 is stdio.write_stdout_utf8` は true

### 3.2 ContextVar の同一性

- `_current` を定義するのは `inputwatch.py:49` の1か所だけで、`index_inputs` はそれを取り込む。`index_inputs._current is inputwatch._current` は true
- `index_inputs.monitor()` の中では、`inputwatch._current.get()` と `index_inputs._current.get()` が同じ `Inputs` を返し、抜けた後は `None` に戻ることを確かめた
- `Changed`、`_identity`、`_parent`、`_stat`、`directory_fd`、`open_input` も、2つのモジュールで同じ物である（`is` で確かめた）

### 3.3 初期化の順序

- `index_inputs` は先頭で `discovery` を取り込むようになった。`discovery` は `config` と `inputwatch` を、`config` は `inputwatch` を取り込み、どれも `index_inputs` を取り込まない
- 13のモジュール（`index_inputs`、`config`、`discovery`、`writecontent`、`writeops`、`cli`、`index`、`document`、`multiws`、`check`、`context`、`verify`、`doctor`）を、それぞれ新しいプロセスで最初に取り込み、すべて終了コード0であることを前後の版で確かめた
- 起動の時間: `python -X importtime -c "import bitz.cli"` の累計の中央値（15回）は HEAD 54.9ms、前の版 58.9ms で、悪化していない（ゆらぎの範囲）

### 3.4 出力のバイト列

前の版と HEAD で、`LC_ALL=C` と `LC_ALL=C.UTF-8` の2とおり、16の呼び出し（`--help`、`--version`、`init`/`new`/`edit`/`status`/`check`/`context`/`index` の `--help`、`check TASK-029` の JSON と text、`context TASK-029 --purpose interpret --format json`、`verify TASK-029 --format json`、`index`、`doctor --format json`、引数の誤った `status`）の標準出力、標準エラー出力、終了コードを比べた。

- 96ファイルのうち86ファイルはバイト列が一致した。残る10ファイルは、`durationMs` と text の `(NNNms)` の値だけが違った
- 書込みの操作の `--help`（`init`、`new`、`edit`、`status`）を `LC_ALL=C PYTHONIOENCODING=ascii PYTHONUTF8=0` で実行し、前後の版で sha256 が一致し、終了コード0であることを確かめた（UTF-8 のバイト列をバイナリの層へ書く経路）

## 4. `verify-record` と `core-tests`

- verify の記録 `.spec/extensions/bitz-sdd/TASK-029/observations/verify-f16c8513….json`: `passed`、`revision.dirty` false、`targetResults` は TASK-029 の1件で規範文なし、コマンドなし、`contextDigest` は `sha256:ad72764525319b0d4e2037de20e0c89654456670528e648580d016b1caae91ac`。TASK-029 は `addresses` を持たないので、対象なしの passed である
- HEAD で `bitz verify TASK-029 --format json` を再実行: 終了コード0、`passed`、`contextDigest` は記録と同じ。記録の `f16c8513` と HEAD の間で `plugins/` は変わっていない
- Core の単体試験（AGENTS.md のとおり）: `Ran 1472 tests in 180.218s`、`OK (skipped=5)`、終了コード0
- unit の層（UnitRunner）: `Ran 340 tests in 0.422s`、最後の行は `OK`、終了コード0
- Step 5 までの適合試験: `allPassed: true`、`passed 1042`、`failed 0`、`error 0`、終了コード0
- 件数: `5cdd574b..HEAD` で `tests/bitz-core`、`tests/unit`、`fixtures` は変わっていないので、試験の件数は変更の前と同じである。JOURNAL の件数（1472、340、1042）と一致する

## 5. `arch-zero-cycles`

- HEAD で `uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 5cdd574b --config tests/tools/arch-config.json`: 標準出力は `ArchCheck: 違反 0 件、警告 0 件（基準版 5cdd574b4c90）` の1行、終了コード0
- TASK-029 の前の `ebb16693` の worktree で、HEAD の `arch_check.py` と設定を同じ引数で実行: 標準出力は `循環: bitz.cli, bitz.writecontent, bitz.writeops`、`循環: bitz.config, bitz.discovery, bitz.index_inputs`、`ArchCheck: 違反 2 件、警告 0 件（基準版 5cdd574b4c90）`、終了コード1
- JOURNAL は `--base 6104dd22` で実行したと書いている。計画のコマンドは `--base 5cdd574b` で、`5cdd574b..ebb16693` で `plugins/` は変わっていないので、どちらの基準版でも結果は同じになる（F5）

## 6. `gate-b`

- 計画の条件は「clean tree で `uv run tests/bitz-core/certify_gate_b.py --step 5` が通ること」である。JOURNAL（14:35:49）は、`e7159b56` で終了コード1、書込みの適合試験の WRITE-021 だけが2組とも「親の作成禁止を再現できない環境」で失敗し、前の `ebb16693` でも同じと書いている
- 利用者の決定は JOURNAL（14:36:56）と PLAN-004 の決めたことの「Gate B のローカルの認定（2026-12-21）」の行にあり、両者は食い違わない。PLAN-004 の行は、これで P3 の manual と ADR-106 の Decision 3 の「Gate B をローカルで通す」に代えると書いている
- 自分で確かめたこと（Gate B の全体は再実行していない）
  - HEAD の Core で、書込みの適合試験 `fixtures/core/write/runner.py` を root のまま実行: `"status": "Failed"`、`count 21`、失敗は `WRITE-021 親の作成禁止を再現できない環境` だけ、終了コード1
  - 同じものを `setpriv --reuid=65534 --regid=65534 --clear-groups` で権限を下げて実行（`HOME` と `TMPDIR` は 65534 が所有する `.venv/probe-review029b/home` の下）: `"status": "Passed"`、`count 21`、`failures {}`、終了コード0
  - `ebb16693` の Core（同じ実行環境で `PYTHONPATH` を前の版のソースに向けた包み）でも、root で WRITE-021 だけが失敗し、uid 65534 で21件 Passed だった。WRITE-021 の失敗は TASK-029 の変更によるものではなく、root の環境によるものである
- 計画の `gate-b` の条件は文字どおりには満たしておらず、`plan.json` の `gate-b` の条件、TASK-029 の Completion Criteria の「clean tree で Gate B 認定をローカルで実行して通り」、ADR-106 の Decision 3 の本文は、そのまま残っている（F1）。統合の後の CI での Gate B の認定は、まだ行われていない（条件1）
- CI の配線（`.github/workflows/ci.yml` を読んだ）: Gate B の集約はジョブ「Coreの適合試験」の `ci_gate_b.py collect` で、適合試験と構文解析器の出力だけを判定する。WRITE-021 を含む書込みの適合試験と、verify の補助、index の適合試験は、別のジョブ「Coreの単体試験と拡張機能の適合試験」で実行する。統合の後は両方のジョブを見ないと、ローカルで通らなかった部分を確かめたことにならない（F7）。直近の main の CI（実行 50808914762、`2ed84890`。TASK-029 を含まない）では、両方のジョブが success だった

## 7. `fixtures-unchanged`

- `git diff --name-only 5cdd574b..HEAD -- fixtures/`: 出力なし、終了コード0

## 8. 欠陥を入れた写し

HEAD の worktree に1つずつ欠陥を入れ、試験が検出するかを確かめた。

| 写し | 入れた欠陥 | 実行した試験 | 結果 |
|---|---|---|---|
| A | `index_inputs` に2つ目の `_current = ContextVar("index_inputs", default=None)` を定義する（`monitor` と `inputwatch.open_input`、`directory_fd` が別の物を見る） | `tests/bitz-core/test_index_engine.py` | `Ran 19 tests`、`FAILED (failures=6)`。失敗したのは `test_config_link`、`test_config_modified`、`test_link_substitution_*` の3件の計5件（`during_open` は subTest 2つ）で、監視が効かず変更を検出しない。検出した |
| B | `index_inputs` の再エクスポートから `open_input` を消す | `tests/bitz-core/test_index_engine.py` | `FAILED (failures=1, errors=17)`、`AttributeError: module 'bitz.index_inputs' has no attribute 'open_input'`。検出した |
| C | `stdio.write_stdout_utf8` がバイナリの層を使わず、テキストの層へ書く | `test_cli_help_version.py`、`test_writeops.py`、`test_output_text_semantics.py` | `test_stdout_is_utf8_regardless_of_locale_encoding` の `--help` と `check --help` の2件が失敗。検出した |
| D | `writecontent._help` だけが `write_stdout_utf8` を使わず、`sys.stdout.write` で書く | Core の単体試験の全件、unit の層、Step 5 までの適合試験、書込みの適合試験（uid 65534） | 1472件 OK（skipped 5）、340件 OK、passed 1042、21件 Passed。検出しなかった（F2）。`PYTHONIOENCODING=ascii` では `init --help` が `UnicodeEncodeError` で終了コード1になる |

## 9. 指摘

| ID | 重大度 | 場所 | 内容 | 状態 |
|---|---|---|---|---|
| F1 | minor | `.spec/extensions/bitz-quality/TASK-029/plan.json` の `gate-b`、`.spec/tasks/TASK-029.md` の Completion Criteria、ADR-106 の Decision 3 | Gate B のローカルの認定は通っていない。利用者の決定で代わりの確認にしたことは、JOURNAL と PLAN-004 に食い違いなく書いてあり、代わりの確認は再現できた。PLAN-004 の行は ADR-106 の Decision 3 と P3 の manual を名指しているが、TASK-029 の Completion Criteria と計画の `gate-b` には触れていない。accepted の ADR の Decision 3 の確かめ方を PLAN の記録で代えたことを、ADR の側（AGENTS.md の「既存の決定を変えるときは、新しい ADR で部分改訂する」）に残すかは、仕様の扱いなので司令塔が利用者に確かめる | 未解消 |
| F2 | minor | `plugins/bitz-core/src/bitz/writecontent.py:85`、`tests/bitz-core/test_cli_help_version.py:271-275` | 書込みの操作の `--help` が UTF-8 のバイト列をバイナリの層へ書くことを、試験も適合試験も確かめていない（写し D）。locale の試験は `--help`、`check --help`、`--version` だけを見る。TASK-029 で移した経路だが、前の版から同じ欠けで、HEAD の出力は前の版と一致することを手で確かめた（§3.4）。後の TASK で `init --help` などを locale の試験に加えることを勧める | 未解消 |
| F3 | info | `plugins/bitz-core/src/bitz/inputwatch.py:48-49` | `_current` の型の注記は `_Opener`（`opener` だけを持つ Protocol）だが、`index_inputs` は `watch`、`documents` も使う。実行時の影響はない | 未解消 |
| F4 | info | `plugins/bitz-core/src/bitz/index_inputs.py:15` | 再エクスポートは同じ物を指すので呼び出しの結果は変わらないが、`index_inputs.open_input` や `index_inputs._stat` を `patch` で差し替えても、`config`、`discovery`、`inputwatch.directory_fd` には効かなくなった。今の試験と `bitz-sdd` にそうした差し替えはない（grep） | 未解消 |
| F5 | info | `.spec/journal/TASK-029.md`（14:35:49） | JOURNAL の ArchCheck は `--base 6104dd22`、計画のコマンドは `--base 5cdd574b`。両者の間で `plugins/` は変わらず、`5cdd574b` でも違反0件を確かめた | 未解消 |
| F6 | info | `plugins/bitz-core/src/bitz/cli.py:20` | `cli._write_stdout_utf8` は `stdio.write_stdout_utf8` の別名になり、`__module__` と `__name__` が変わった。利用者に届く振る舞いには影響しない | 未解消 |
| F7 | minor | `.github/workflows/ci.yml:62-95`、`:260-298`、PLAN-004 の「Gate B のローカルの認定」の行 | CI で「Gate B」と呼ぶ集約（ジョブ「Coreの適合試験」）は書込みの適合試験を含まない。その成功だけでは、ローカルで失敗した WRITE-021 を確かめたことにならない。条件1で、両方のジョブを見ることにした | 未解消 |

## 10. 条件

1. main へ統合した後の main への push の CI で、ジョブ「Coreの適合試験」（Gate B の集約）と「Coreの単体試験と拡張機能の適合試験」（WRITE-021 を含む書込み、verify の補助、index）の両方が通ることを確かめ、JOURNAL に書く（担当: 司令塔。時点: main への統合の後、P3 を通過する前）
2. F1 について、Gate B のローカルの認定を代えたことを、TASK-029 の Completion Criteria と ADR-106 の Decision 3 の側にどう残すか（PLAN-004 の記録だけでよいか、新しい ADR で部分改訂するか）を利用者に確かめる（担当: 司令塔が利用者へ上げる。時点: TASK-029 を done にする前）

## 11. 再実行しなかったこと、確かめていないこと

- Gate B の認定の全体（`certify_gate_b.py --step 5`）。依頼で求められておらず、JOURNAL の「適合試験の2組の報告は一致し、index 47件と verify の補助 40件は passed」も確かめていない。確かめたのは書込みの適合試験（root と uid 65534、前後の版）だけである
- 統合の後の CI での Gate B（まだ行われていない）
- `bitz-sdd record verify TASK-029` の再実行（書いてよいファイルの外に記録を書くため）。代わりに `bitz verify TASK-029` を再実行し、記録と同じ `contextDigest` を確かめた
- macOS での実行（利用者の決定で行わない）
- CPython 3.12 での実行。この検分の試験は CPython 3.13.18 で行った
- 写し A と B では、Core の単体試験の全件と適合試験を流していない（`test_index_engine.py` で検出したので止めた）

## 12. 記録の形の直し（2026-12-22、`reviewer-p3-record-form-2026-12-22`）

`plugins/bitz-quality/scripts/validate_quality.py` の整合の規則に合わせて、`review.json` の形だけを直した。直した実行は `reviewer-p3-record-form-2026-12-22`（opus）で、この節より前の検分の実行とは別である。試験と検査の再実行はしていない。`subjectCommit`、verify の記録、`coreResults` は変えていない。

- 判定は `ready_with_conditions` のまま変わらない
- F1 と §10 の条件2は、解消したものとして扱った。根拠は次の文を読んで確かめたことである。TASK-029 の Completion Criteria と PLAN-004 の P3 の manual は、`a2a67b3f` で代わりの確認の文に改めてある。PLAN-004 の「Gate B の条件の文（2026-12-22）」の行は、ADR-106 の本文を変えないことと、ADR-106 の Decision 3 の「ローカルで実行して通る」を文字どおりには満たしていないことを残している。条件2が求めたのは、どこに残すかを利用者が決めることなので、これで満たす。`plan.json` の `gate-b` の文は計画の時点のままである
- 条件（2件）: §10 の条件1（統合の後の CI で両方のジョブを確かめる。F7 もこれに当たる）はそのまま残る。F2 を P4 で残件として書くことを加えた（JOURNAL の 2026-12-22T03:33:42 の項）
- `gate-b` は、計画の条件（`certify_gate_b.py --step 5` が通る）を文字どおりには満たしていない。集めた証拠は、利用者の決定による代わりの確認（§6。root では WRITE-021 だけが失敗し、uid 65534 で21件 Passed）である
- `notRerun` の2件の `evidenceIds` を空にした。「統合の後の CI での Gate B」と「CPython 3.12 での実行」の結果は手に入っておらず（`evidenceAvailable` は false のまま）、集めた `gate-b`（代わりの確認）と `core-tests`（CPython 3.13.18 での実行）とは別の証拠である。前の記録は、これらを同じ ID で指していたので、集めた証拠が手に入らないと読めた
- 1つの `evidenceId` の証拠を1件にした。`collectedEvidence` から外したファイルは次のとおりで、`sha256` は `2b0249b8` での値である

| evidenceId | ファイル | sha256 |
|---|---|---|
| `requirements` | `.spec/tasks/TASK-029.md` | `6270d778cacb857da01bcf9c8d66019a22ea7feb22cd590a8923e0bfc9a69d5f` |
| `arch-zero-cycles` | `tests/tools/arch-config.json` | `deeb2fd97c139978af279f99ba349dd9fd69dae1f4ba4a63476a5dc5d3ed94dc` |
| `gate-b` | `.spec/journal/TASK-029.md` | `bd63817c94d0255648abcc7b9705011d129809d89f15060d7533c04a7034d29c` |
| `gate-b` | `.spec/plans/PLAN-004.md` | `f98107eb5ba01b87b7d98c73a4059f17855e0d8df25f3ff3a8d71a7ce1998a94` |
| `diff-review` | `plugins/bitz-core/src/bitz/index_inputs.py` | `3aa50b5404fcb1889589e6de10fd5796ff5092c5802647ef98f4a738a9e43f58` |
| `diff-review` | `plugins/bitz-core/src/bitz/inputwatch.py` | `57cc519f843e4c526cb4fc68463ea4301f1b1a8f82d9d28f0bf1884fae20a0c9` |
| `diff-review` | `plugins/bitz-core/src/bitz/stdio.py` | `49270b1cd5ee48ccd1abbaec23e83ddaf8234045cfa12c2cc09b6c1963fcb420` |
