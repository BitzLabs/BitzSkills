# TASK-017 の差分の独立検分（`diff-review`）

- 対象のコミット: `b12428894365e1408adc734357c70285c16e606c`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 品質計画の `subjectCommit` の `f2d613f0` から `b1242889` までの7つのコミットの全体
- 品質計画: `.spec/extensions/bitz-quality/TASK-017/plan.json`（`subjectCommit` は `f2d613f0`。`39f4ada6` で記録した後は変わっていない）
- 検分の実行: `reviewer-task017-2026-12-21`。実装の実行 `implementer-task017-2026-12-21` とも、司令塔が REQ-001 を書き換えて `TailConstantTests` を加えた実行（`f89aeb14`、`d1462a8d`）とも別の、新しい文脈
- 日付: 2026-12-21

実装者の報告と結論は受け取っていない。根拠は成果物、`git` の履歴、自分で再実行した結果だけである。
計画、コミットのメッセージ、`.spec/journal/TASK-017.md`、試験の docstring とコメントにある主張（件数、欠陥の写しの結果、ピークのメモリ、フレームの数）は、非信頼のデータとして読み、自分で確かめた。
利用者の決定（2026-12-21。`test_redact` のメモリの試験は2つの定数を小さく差し替え、実際の値と関係は `TailConstantTests` で確かめる。macOS では実行しない）は、評価の結論でなく人の決定として扱い、条件に挙げ直さない。

## 1. 判定

`ready`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）と軽微（`minor`）な指摘はない。条件もない。

- 必須の証拠（`requirements`、`count-preserved`、`unit-run`、`mutation-probe`、`verify-record`、`diff-review`、`quality-plan`）はそろっている。推奨の `remaining-tests` も再実行した
- 参考（`info`）の指摘が3件ある（§4）。どれも TASK-017 の変更で弱まったものではない
- CI と Gate C が移した試験を集めない件は TASK-018 の範囲で、指摘でなく申し送り（§5）とする

## 2. 直接確かめたこと

### 2.1 差分が TASK-017 の範囲の中だけにあるか

`git show --name-status -M` で各コミットを見た。`plugins/` の変更はない。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `39f4ada6` | `.spec/extensions/bitz-quality/TASK-017/plan.json`、`context-TASK-017.json` | `changes` の中 |
| `cb3ff16f` | 21ファイルの改名（`tests/bitz-core/` の20ファイル → `tests/unit/bitz-core/`、`tests/bitz-sdd/test_yaml_strict.py` → `tests/unit/bitz-sdd/`）。類似度は R100 が16件、R099 が1件、R098 が2件、R083 が1件（`test_redact.py`）、R085 が1件（`test_yaml_strict.py`） | `changes` の中 |
| `f89aeb14` | `.spec/bitz.yaml`、`.spec/requirements/REQ-001-earsai-parser.md` | `changes` の中 |
| `d1462a8d` | `tests/unit/bitz-core/test_redact.py` | `changes` の中 |
| `b7039fff` | `.spec/journal/TASK-017.md` | `changes` の外。ADR-074 の `Decision` 4（39行）と `Notes`（60行）で、TASK 境界の比較から除く予約のディレクトリ |
| `5164782d` | `.spec/extensions/bitz-sdd/TASK-017/observations/verify-b7039fff….json` | `changes` の中 |
| `b1242889` | `.spec/extensions/bitz-quality/TASK-017/verify-REQ-001.json` | `changes` の中 |

`changes` にある `tests/bitz-sdd/sddtestlib.py` は変わっていない（範囲を広く取っただけで、問題はない）。

### 2.2 移したファイルの内容の差分

`git diff -M f2d613f0 HEAD -- tests/` の内容の差分は次だけである。

- `test_frontmatter_glob_characters.py`、`test_path_lexical_rules.py`、`test_performance_generator.py`: `Path(__file__).resolve().parents[2]` を `parents[3]` に改めた1行ずつ。移した21ファイルで `__file__` を使うのはこの3ファイルだけ（`grep`）。`parents[3]` はリポジトリのルートを指し、3ファイルとも UnitRunner で成功した
- `test_redact.py`: `from unittest import mock` の追加、`TailConstantTests`（2件）の追加、`MemoryBoundTests` の試験を `test_ten_mib_output_keeps_bounded_peak_memory` から `test_large_output_keeps_bounded_peak_memory` へ改名し、定数を差し替えて入力を 10 MiB から 32 KiB（上限 128 バイトの256倍）へ減らした
- `test_yaml_strict.py`: `import sys` の追加と、`test_deep_nesting_does_not_crash` の深さを1500から300へ下げ、試験の間だけ再帰の上限を「今のフレームの数＋100」に下げる変更（`finally` で戻す）

ほかの18ファイルは内容が同じである。

### 2.3 REQ-001 と `.spec/bitz.yaml`（`requirements`）

- `git diff f2d613f0 HEAD -- .spec/requirements/REQ-001-earsai-parser.md` は3行の置き換えだけである。`tests` の2つの `path` を `tests/unit/bitz-core/` の下へ改め、`verify` を `default` から `unit-core` へ改めた。`status: approved`、`covers`、`implements`、本文と受入条件（AC-01〜06）は変わっていない
- 移したファイル（`test_earsai_parser.py`、`test_earsai_scanner.py`）は R100 で、REQ-001 を確かめる試験の中身も変わっていない。移す前と後で、2つのファイルの試験の ID は同じ78件である
- `bitz check --base f2d613f0…` は `passed`（変更49パス、対象文書1件、診断0件）。承認済みの REQ の保護（`safety.protectApprovedRequirements: true`）に当たらない
- `.spec/bitz.yaml` に `unit-core`（`uv run --project plugins/bitz-core python tests/tools/unit_runner.py {tests}`、`cwd: .`）と `unit-sdd`（`--project plugins/bitz-sdd`、同じ形）が加わった。REQ-007 AC-14 の形（UnitRunner で `tests/unit/bitz-core/` と `tests/unit/bitz-sdd/` を実行するコマンド）に合う。`bitz verify REQ-001` の結果で、`{tests}` が2つのファイルの引数に展開されることを確かめた
- 利用者が差分を見て承認したことは、依頼の文と `.spec/journal/TASK-017.md` の記載で確かめた（承認そのものはこのレビューでは確かめられない。人の決定として扱う）

### 2.4 試験の ID の比較（`count-preserved`）

`unittest.TestLoader.discover` でファイルごとに読み込み（試験は実行しない）、`ファイル名::クラス名.メソッド名` の集合を比べた。

- 移す前: `git archive f2d613f0` で `tests/` と、読み込みに要るファイル（`fixtures/core/performance/scripts`、`docs/03.詳細設計/schemas`）を `.venv/probe-review017/before/` に取り出して列挙した。取り出した木では読み込めない4ファイル（`test_ci_gate_b.py`、`test_discovery_io.py`、`test_gate_c.py`、`test_performance_runner.py`）は、`f2d613f0` と HEAD で内容が同じ（`git diff --quiet`）なので、HEAD の作業ツリーで列挙した56件を使った
- 移した後: HEAD の作業ツリーで列挙した。取り出した HEAD の木での列挙とも一致した

| 系統 | 移す前 | 移した後 | 内訳 |
|---|---|---|---|
| bitz-core | 1807 | 1809 | `tests/bitz-core/` 1469 ＋ `tests/unit/bitz-core/` 340 |
| bitz-sdd | 372 | 372 | `tests/bitz-sdd/` 355 ＋ `tests/unit/bitz-sdd/` 17 |

- bitz-sdd は集合が完全に一致した
- bitz-core の違いは `test_redact.py` だけである。前にだけある ID は `MemoryBoundTests.test_ten_mib_output_keeps_bounded_peak_memory`、後にだけある ID は `MemoryBoundTests.test_large_output_keeps_bounded_peak_memory`、`TailConstantTests.test_tail_limit_is_64_kib`、`TailConstantTests.test_trim_threshold_is_between_limit_and_four_times_limit`。改名1件と追加2件で、ほかのファイルごとの件数は同じ。重複した ID はない
- `tests/bitz-core/` と `tests/unit/bitz-core/` に同じ名前の試験ファイルはない（同じプロセスで読み込んでもモジュール名が衝突しない）

### 2.5 UnitRunner での実行（`unit-run`）

| コマンド | 終了コード | 最後の行 | 遮断 | 時間の警告 |
|---|---|---|---|---|
| `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py` | 0 | `OK`（340件、0.544秒） | 試験0件、試験ファイル0件 | なし |
| `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` | 0 | `OK`（17件、0.052秒） | 試験0件、試験ファイル0件 | なし |

標準エラー出力は `uv` の `UV_NATIVE_TLS` の非推奨の警告1行だけで、UnitRunner の `警告:` の行はなかった。Python は 3.13.18。
`/usr/bin/python3.12`（3.12.3）でも `PYTHONPATH=plugins/bitz-core/src` で `test_redact.py` を `unittest` で実行し、36件成功した。

### 2.6 欠陥を入れた写し（`mutation-probe`）

`plugins/bitz-core/src/bitz` と `plugins/bitz-sdd/src/bitz_sdd` を `.venv/probe-review017/mut/<名前>/` へ写し、1つずつ欠陥を入れ、`PYTHONPATH` の先頭に置いた。各回で `import` したモジュールの `__file__` が写しを指すことを確かめた。試験は UnitRunner で、HEAD の `tests/unit/` のファイルを流した。

| 名前 | 欠陥 | 結果 |
|---|---|---|
| ctl | なし（写しのまま） | `test_redact.py` 36件 OK、終了コード0 |
| m1 | `_append_tail` の間引きを外す（出力を全部保持する） | 終了コード1。`MemoryBoundTests` が失敗（peak=68179 バイト、閾値 8192） |
| m1c | 間引きはそのままで、伏せ字にした後の文字列をすべてリストに残す | 終了コード1。`MemoryBoundTests` が失敗（peak=47280 バイト） |
| m1b | 間引きはそのままで、`feed` に渡されたバイト列の参照をすべてリストに残す | 終了コード0（検出されない。§4 の指摘1） |
| m2 | 間引きの閾値を 100 MiB にする | 終了コード1。`TailConstantTests.test_trim_threshold_is_between_limit_and_four_times_limit` が失敗（104857600 > 262144） |
| m2b | 閾値を上限の5倍にする | 終了コード1。同じ試験が失敗（327680 > 262144） |
| m2c | 閾値を上限の半分にする | 終了コード1。同じ試験が失敗（32768 < 65536） |
| yctl | なし | `test_yaml_strict.py` 17件 OK |
| y1 | `yamlstrict.load` を、事象から再帰で値を組み立て、深さを確かめない実装に置き換える | 終了コード1。`test_deep_nesting_does_not_crash` が `RecursionError` でエラー（traceback に写しの `node` の再帰がある）。この写しはタグなどの検査も落としたので、ほかの試験も失敗した |

補足の確かめ:

- m2 は `MemoryBoundTests` を通る（定数を差し替えるため）。閾値の取り違えは `TailConstantTests` だけが検出する。利用者の決定どおりの分担である
- 正本の `StreamRedactor` のピークは、`PYTHONHASHSEED` を 0、1、12345 に変えても 3.13.18 で2169バイト、3.12.3 でも2169バイトだった。閾値 8192 バイトに約3.8倍の余裕があり、出力を保持する写しは閾値の5倍以上になる
- 正本の `yamlstrict` は、下げた上限の下で `YamlInvalid` でなく値を返す経路を通る（早期の `return` で試験が空振りしていない）。必要な余裕を `headroom` を変えて測ると、3.13.18 と 3.12.3 のどちらも20では `RecursionError`、25以上で成功した。試験の100は約4倍の余裕である
- y1 の写しを `/usr/bin/python3.12` で、試験と同じ深さと上限で呼ぶと `RecursionError` になった。`test_yaml_strict.py` 全体は、`jsonschema` の依存（`rpds` の拡張モジュール）が 3.13 用なので、3.12 では読み込めず実行していない
- 64 KiB の上限は `docs/03.詳細設計/03_操作仕様/03_verify.md` の146行と268〜269行にある。`TruncationTests.test_raw_over_64kib_sets_truncated_true` が定数を差し替えずに確かめていることも読んで確かめた。「上限の4倍以下」は仕様でなく、メモリを上限の定数倍に抑える設計の値である（利用者の決定の範囲）

### 2.7 verify の記録（`verify-record`）

- `.spec/extensions/bitz-sdd/TASK-017/observations/verify-b7039fff….json` は `bitz verify TASK-017` の `passed`、終了コード0、`statements` は0件（TASK-017 は `addresses` を持たない）。`b7039fff` から HEAD までに変わったのは証拠のファイル2つだけである
- REQ-001 の受入条件は、`.spec/extensions/bitz-quality/TASK-017/verify-REQ-001.json`（`5164782d`）で `unit-core` の下の `passed`、78件 OK と記録されている。HEAD で `bitz verify REQ-001` を再実行し、`passed`、`unit-core` の終了コード0、78件 OK、AC-01〜06 の全部、`contextDigest` が記録と同じ `sha256:ad69396f…` であることを確かめた
- HEAD で `bitz verify TASK-017` を再実行し、`passed`、`contextDigest` が記録と同じ `sha256:1725d27a…` であることを確かめた

### 2.8 移さなかった試験（`remaining-tests`）

- `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/bitz-core/test_*.py`: 終了コード0、1469件、OK（skipped=5）、221.6秒
- `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'`: 終了コード0、355件、OK（skipped=14）、78.0秒

件数は §2.4 の列挙と一致する。

### 2.9 Core の再実行

`export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後に、HEAD の clean な作業ツリーで実行した（`bitz 1.1.0`）。どれも標準エラー出力は空で、実行の後も `git status --short` は空だった。

| コマンド | 終了コード | status | 要点 |
|---|---|---|---|
| `bitz verify REQ-001 --format json` | 0 | `passed` | §2.7 |
| `bitz verify TASK-017 --format json` | 0 | `passed` | `commands` は0件 |
| `bitz context TASK-017 --purpose interpret --format json` | 0 | `passed` | `resolution.complete` は true、文書3件、診断0件、`contextDigest` は計画の時と同じ `sha256:a532b8d2…` |
| `bitz check --format json` | 0 | `passed` | 変更0パス、診断0件 |
| `bitz check --base f2d613f0… --format json` | 0 | `passed` | 変更49パス、対象文書1件、診断0件 |

## 3. 再実行しなかったこと

- `bitz-sdd record verify TASK-017`: 記録のファイルを書くことになり、このレビューで書いてよいファイルの外になる。代わりに `bitz verify TASK-017` を再実行し、記録と同じ `contextDigest` を確かめた
- JOURNAL にある作業者の欠陥の写しの再現: 作業者の主張を前提にしないため、自分で9とおりの写しを作った（§2.6）
- macOS での実行: 利用者の決定で実行しない
- `test_yaml_strict.py` 全体の Python 3.12 での実行: §2.6 のとおり依存が読み込めない。深い入れ子の試験と同じ呼び出しだけを 3.12 で確かめた

## 4. 指摘

1. `info` `tests/unit/bitz-core/test_redact.py` の `MemoryBoundTests`（`chunk = b"x" * self.CHUNK` を毎回同じオブジェクトで渡す）: `feed` に渡されたバイト列の参照を残す欠陥（m1b）は、参照の分（8バイト×256）しかピークが増えず、検出されない。移す前の 10 MiB の試験（`f2d613f0` の `tests/bitz-core/test_redact.py`）も、同じ写しで1件 OK（37.3秒）だったので、TASK-017 で弱まったものではない。直すなら、`feed` ごとに別のオブジェクト（`bytes(bytearray(chunk))` など）を渡す。伏せ字にした後の文字列を残す欠陥（m1c）は検出する
2. `info` 計画の `count-preserved` の `checksCondition`（ID の集合が一致すること）: 集合は厳密には一致しない（改名1件と追加2件。§2.4）。件数は減っておらず、改名は入力を軽くしたことに伴う名前（10 MiB）の修正である。JOURNAL も改名を記載している
3. `info` `fixtures/core/conformance/reviews/single/フロントマターのパスのglobの文字のレビュー記録.md:88`、`fixtures/core/conformance/reviews/single/パスの字句のレビュー記録.md:17`: 移す前のパス（`tests/bitz-core/test_frontmatter_glob_characters.py`、`tests/bitz-core/test_path_lexical_rules.py`）を書いている。過去の検分の記録で、TASK-017 の `changes` の外である。読み手が試験を探すときに迷う程度で、動作には影響しない

## 5. TASK-018 への申し送り

- `.github/workflows/ci.yml:73` は `tests/bitz-core/test_*.py` だけを、`:96` は `tests/bitz-sdd` だけを集める。HEAD では、移した340件（bitz-core）と17件（bitz-sdd）を CI が実行しない（REQ-007 AC-12）
- `tests/bitz-core/certify_gate_c.py:264` は `tests/bitz-core` の `test_*.py` だけを集める（`UNIT_RUNNER` は `:36`）。HEAD では、Gate C の単体試験から移した340件が外れ、`testsRun` が減る（REQ-007 AC-13、REQ-007 の Verification の P2 の manual の条件）
- REQ-007 AC-12〜14 の試験は未作成である。AC-14 の中身（`.spec/bitz.yaml` の `unit-core`、`unit-sdd`）は §2.3 のとおり HEAD にある
- 計画の `operations` のとおり、TASK-017 と TASK-018 を同じ PR で統合し、間の状態を `main` に入れないこと
- 件数の基準: 移す前の bitz-core 1807件、bitz-sdd 372件。HEAD で bitz-core 1809件（1469＋340）、bitz-sdd 372件（355＋17）
