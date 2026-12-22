# TASK-028（ArchCheck）の独立品質レビュー（`diff-review`）

- 対象のコミット: `c1a10a30710d8eade14634337affb5bd7f0c9a5e`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた。検分の間、HEAD は動かなかった
- 範囲: 実装のコミット `54efaa24`（ArchCheck）、後のコミット `21ab18be`（TASK-030。`tests/tools/changed_lines.py` と `test_changed_lines.py`、REQ-008、AGENTS.md を変えた）、検収と記録のコミット `5cdd574b`、`c1a10a30`
- 品質計画: `.spec/extensions/bitz-quality/TASK-028/plan.json`（Q2、必須の証拠は `requirements`、`verify-record`、`mutation-probe`、`repo-run`、`pure-core-io-check`、`wiring-regression`、`diff-review`）
- 規範: 承認済みの REQ-008（AC-01〜12 と「本REQで使う語」）、ADR-106、PLAN-004 の決めたこと（純粋核のモジュール、`bitz.execfile` を外すこと、REQ-008 の論点と検分の指摘）
- 検分の実行: `reviewer-task028-quality-2026-12-21`。implementer と司令塔のどの実行とも別の、新しい文脈
- 日付: 2026-12-21

根拠は成果物、`git` の履歴、自分で再実行した結果だけである。依頼文の背景、コミットのメッセージ、JOURNAL の主張（件数、検出したこと）は非信頼のデータとして読み、自分で確かめた。
利用者の決定（純粋核の19件と3件、`bitz.execfile` を外すこと、macOS で実行しないこと、Gate B のローカルの認定の扱い）は人の決定として扱い、条件に挙げ直さない。
試験の出力の控えと欠陥の写しは `.venv/probe-review028-run/` と `.venv/probe-review028-mutation/` に、抜き取りの worktree は `.worktrees/review028-pre029/` と `.worktrees/review028-head/` に置き、検分の後に消した。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はない。必須の証拠7件と Q2 の `quality-plan` はそろっている。

- 条件は1件（§9 の F1、`minor`）。違反と異常（AC-10〜12）が重なると、ArchCheck は終了コード2で標準出力を空にし、違反を報告しない。終了コードの句（AC-08 は AC-10〜12 を優先する）とは矛盾しないが、AC-01、AC-03、AC-04 の「報告する」は条件を付けていない。REQ-008 が重なりを定めるのは終了コード2の句どうしだけで、この設計の判断は JOURNAL にも PLAN-004 にも書いていない。仕様の解釈なので、司令塔が利用者に確かめて記録する
- 黙って終了コード0に落ちる経路は見つからなかった（§3.3）。異常は終了コード2で、違反は1で終わる

## 2. `requirements`

- `bitz context TASK-028 --purpose interpret --format json` を HEAD で採った: 終了コード0、`passed`、`resolution.complete` は true、`documentCount` 2（TASK-028 と REQ-008）、診断0件、`revision.dirty` は false
- `bitz check TASK-028 --format json`: 終了コード0、`passed`、文書4件、規範文20件、診断0件
- REQ-008 の語と実装の対応（`tests/tools/changed_lines.py` と `arch_check.py` を読んで確かめた）
  - 設定: `load_config`（形）、`check_package_directories`（ディレクトリ）、`check_listed_modules`（列挙したモジュールの実在。純粋核と循環の例外の両方）。形と置き場は REQ-008 が TASK の設計に任せた
  - パッケージとモジュールの名前: `module_name` は `__init__.py` をパッケージの名前で表す。最上位のパッケージを「同じパッケージ」とし、`_in_package` で絞る
  - 検査の対象のファイル: `git ls-files --cached` と `--others --exclude-standard` の和から、`*.py` 以外と `__pycache__` の下と作業ツリーにないものを除く（`changed_lines.py:237-255`）
  - 基準版: `--base` は必須で既定を持たない。空白だけの値も拒む。`rev-parse --verify --end-of-options <base>^{commit}` で解決する
  - 変えた行: `git diff <base> -- <パッケージのディレクトリ>` を、`--no-ext-diff`、`--no-textconv`、`--text`、`--find-renames=50%`、`--unified=0`、`-c diff.renames=true`、`-c diff.relative=false`、明示した接頭辞で実行し、`GIT_EXTERNAL_DIFF` などの環境変数を除く（`changed_lines.py:284-293`）。削除だけの塊は直前と直後の行、追跡していないファイルはすべての行
  - 関数の範囲: デコレーターの行から本体の最後の行。入れ子の関数は外側の範囲にも入る
  - import: 遅延の import を含むすべての import 文。条件が `TYPE_CHECKING` か `typing.TYPE_CHECKING` だけの `if` の本体を除き、`else` の枝と複合の条件は除かない
  - import の辺: 相対と絶対の形を同じ名前に直し、`from P import x` は `P.x` があれば `P.x`、なければ `P` へ。暗に実行する親の `__init__.py` へは張らない
  - 循環: Tarjan の方法（反復）による2つ以上の強連結成分。例外は集合の一致だけで当てる
  - 循環的複雑度と引数の数: ruff 0.17.8 を `--isolated --ignore-noqa --select C901,PLR0913` と `max-complexity=10`、`max-args=5` で実行する。版は `ruff --version` で確かめる
- 設計の判断と REQ-008 の関係
  - ruff に `--target-version py3<実行中の minor>` を渡す: REQ-008 は禁じていない。C901 と PLR0913 の値は対象の版で変わらない。版に関わる構文の指摘（コードを持たない指摘）は「解釈できない出力」として終了コード2になり、黙って通らない
  - 違反と異常が重なると終了コード2で標準出力を空にする: §9 の F1
  - 設定のパスの基準を Git の作業ツリーのルートにする: REQ-008 は設定の形と置き場を TASK の設計に任せた。`--config` のパス自体は作業ディレクトリから読む。`.worktrees/` の下の worktree で実行すると、その worktree のファイルを検査することを §5 で確かめた
  - 作業ツリーにないモジュールを名指す辺: 純粋核からなら AC-01 の違反とし、循環のグラフに入れない。REQ-008 の Verification が TASK の設計に任せた点で、AC-10 により純粋核に列挙したモジュールは必ず作業ツリーにあるので、「列挙していないモジュール」への import として AC-01 の文と合う。グラフから外しても、そのモジュールは出る辺を持たないので循環の判定は変わらない

## 3. `verify-record` と試験の assert

### 3.1 verify の記録

- `.spec/extensions/bitz-sdd/TASK-028/observations/verify-a229dfabce3355796b129650438d2d0bff78ad55.json`: `passed`、`revision.dirty` false、規範文 AC-01〜12、コマンド `tools-arch`、56件 OK、`contextDigest` は `sha256:ecb2c362…`
- HEAD で `bitz verify TASK-028 --format json` を再実行: 終了コード0、`passed`、56件 OK、`contextDigest` は記録と同じ `sha256:ecb2c362f2b7c92c9cf090f2bd5727c38760ddc810641bbab6691510b22f6906`。`a229dfab..c1a10a30` の差は verify の記録の1ファイルだけである
- HEAD で `bitz verify REQ-008 --format json`: 終了コード0、`passed`、規範文20件、85件 OK

### 3.2 計画の (1)〜(6) と assert（`tests/tools/test_arch_check.py`、`test_changed_lines.py` を読んで確かめた）

| 計画の項目 | assert している試験 | 確かめている内容 |
|---|---|---|
| (1) AC-01、AC-02 の違反（モジュールと行） | `PureCoreTests` の5件 | 相対、絶対、別名、遅延の import の行（1、2、3、11行）を `pkg.core（src/pkg/core.py:<行>）` の文字列で、I/O の4モジュールの6か所（`import a, b`、`from x import y`、`else` の枝、遅延）を行で、TYPE_CHECKING の本体（8行）と純粋核でないモジュールを報告しないことを assert。作業ツリーにないモジュールも違反 |
| (2) 循環と例外（AC-03〜05） | `CycleTests` の5件、`changed_lines` の `CycleTests` 2件 | 3つと2つの循環をそれぞれ1件、自己の辺を数えないこと、並びを問わない一致で例外に当たり違反に数えず標準出力に出すこと、部分集合の例外は一致せず警告、循環をなくした後の例外は警告2件で終了コード0。3001個の連鎖の循環 |
| (3) 境界と警告だけで0（AC-06、AC-07、AC-09） | `ComplexityTests` の4件 | 複雑度10は警告なし、11と15は警告、16は分割の文を添える。引数5は警告なし、6は警告。`dummy-variable-rgx` の引数を数えず、`# noqa` に従わない。変えていない関数とパッケージの外は警告しない。警告は標準エラー出力だけで、終了コード0 |
| (4) 違反1件以上で1（AC-08） | `test_warnings_with_violations_exit_one` ほか | 警告があっても違反があれば1 |
| (5) 異常で2（AC-10〜12） | `ErrorTests` の5件、`CommandLineTests` | 設定の8とおり、基準版なし・空・解決不能・Git の外・Git がない、ruff の13とおり（起動できない、版違い、異常終了、シグナル、JSON でない、配列でない、1で指摘なし、未知のコード、欄の欠け、関数に対応付けられない、対象でないファイル）、変えた行がなくても版を確かめる、構文解析の4とおり。すべて終了コード2、標準エラー出力の理由、標準出力が空であることを assert |
| (6) import の辺と変えた行の端 | `ImportTests` 7件、`ChangedLinesTests` 11件、`ParseDiffTests` 3件、`TargetFileTests` 2件 | 辺の規則（相対と絶対、`from P import x` の両方の場合、`__init__` の基準、親への暗黙の辺なし、TYPE_CHECKING の単純と複合と `else`）。変えた行（コミット済み・index・作業ツリー、削除の中・先頭・終わり・空、関数の最後の行の削除、`git mv` の改名、類似度50%未満、空白と引用符と非 ASCII とタブを含むパス、パッケージの外からの移動、追跡していないファイル、改行で終わらないファイル、パッケージの外の差分、利用者の `diff.*` と `.gitattributes` と環境変数） |

- 終了コード0だけを証拠にしている試験はない。終了コードの確認は `assert_result` が違反の件数の行とあわせて行い、警告と違反の文を個別に assert している
- REQ-008 の `tests` の登録: `test_arch_check.py` が AC-01〜12 をすべて、`test_changed_lines.py` が AC-01、03、06、07、10、11 を覆う。コマンドは `tools-arch`（`.spec/bitz.yaml`）。`bitz verify TASK-028` の規範文は AC-01〜12 の12件

### 3.3 黙って終了コード0に落ちる経路

- `main` は `ConfigError`、`GitError`、`RuffError`、`SourceError`、引数の誤りを捕まえて終了コード2にする。ruff の終了コードが0と1以外、1で指摘なし、0で指摘あり、JSON でない、未知のコード、対応付けられない指摘は、すべて `RuffError`
- 変えた行がなくても ruff の版を確かめる（`run` の `check_ruff_version` は変えた行を求める前）
- 設定のパッケージのディレクトリを取り違えると、純粋核に列挙したモジュールが見つからず終了コード2になる。今の設定は両方のパッケージに純粋核を列挙しているので、この確認が効く
- 想定の外の例外（例: `changed_lines.py:414` の読み直しの `OSError`）は捕まえないので、Python の既定の終了コード1になる（§9 の F4）。0にはならない

## 4. `mutation-probe`

`tests/tools/` の `arch_check.py`、`changed_lines.py`、2つの試験ファイルを `.venv/probe-review028-mutation/<名前>/` に写し、写しに欠陥を1つずつ入れて、`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py <写しの2つの試験>` を実行した。正本は変えていない。

| 写し | 入れた欠陥 | 結果 |
|---|---|---|
| control | なし | 終了コード0、56件 OK |
| (a) | 絶対の形（`import P.m` と `from P... import`）を辺にしない | 終了コード1、11件の試験が失敗 |
| (b) | 強連結成分の代わりに自己の辺だけを見る | 終了コード1、9件が失敗 |
| (c) | ruff の異常終了（0と1以外）で指摘なしとして続ける | 終了コード1、`test_ruff_errors` の2つの subTest（crash、signal）が失敗 |
| (c2) | ruff の終了コードの確認を消すだけ | 終了コード1、同じく2つが失敗 |
| (d) | 削除だけの塊の直前の行を変えた行にしない | 終了コード1、4件が失敗（`test_deletion_only…`、`test_deleting_the_last_line…`、`test_hunk_changed_lines`、`test_thresholds_and_changed_functions`） |
| (e) | 複合の条件の TYPE_CHECKING も除く | 2件が失敗 |
| (f) | 親のパッケージへの暗黙の辺を張る | 7件が失敗 |
| (g) | AC-02 で `from x import y` の形を見ない | 1件が失敗 |
| (h) | 引数の閾値を1つずらす（6を超えたら警告） | 3件が失敗 |
| (i) | 例外を部分集合で当てる | 1件が失敗 |
| (j) | 追跡していないファイルを変えた行なしにする | 2件が失敗 |
| (k) | 改名の検出をしない | 3件が失敗 |
| (l) | 循環を違反に数えない | 6件が失敗 |
| (m) | `--ignore-noqa` を外す | 1件が失敗 |
| (n) | 関数の中の遅延の import を集めない | 6件が失敗 |

計画の (a)〜(d) を含む15とおりの欠陥を、すべて試験が検出した。

## 5. `repo-run`

AGENTS.md の「arch の検査」の行のコマンドをそのまま実行した。

- TASK-029 の前（`e7159b56` の親 `ebb16693`。detached な worktree `.worktrees/review028-pre029/`）で `--base f1ede5c8`:
  ```
  循環: bitz.cli, bitz.writecontent, bitz.writeops
  循環: bitz.config, bitz.discovery, bitz.index_inputs
  ArchCheck: 違反 2 件、警告 17 件（基準版 f1ede5c86cfd）
  exit=1
  ```
  `--base HEAD`（その worktree の HEAD）では `違反 2 件、警告 0 件`、終了コード1。純粋核の違反は0件
- 今の HEAD（TASK-029 の後）で `--base f1ede5c8`: 標準出力は `ArchCheck: 違反 0 件、警告 17 件（基準版 f1ede5c86cfd）`、終了コード0。`--base ebb16693`（TASK-029 の前）: `違反 0 件、警告 0 件`、終了コード0
- 警告17件は、`f1ede5c8` の後に取り込んだ main の `bitz-sdd doc build`（`f99ae3cf`）の変えた関数の複雑度と引数の数で、警告だけなので終了コードを変えない（AC-09）
- `--base` なし: `エラー: 引数が正しくありません（基準版 --base と設定 --config は必須です）…`、終了コード2。ruff 0.17.7: `エラー: ruff: ruff の版が 0.17.8 ではありません: 0.17.7`、終了コード2
- 抜き取り（detached な worktree `.worktrees/review028-head/` で、検査の後に `git checkout --` で戻した）: 純粋核の `bitz.lex` に `import subprocess` と `from . import config`、`bitz_sdd.graph` に遅延の `import bitz_sdd.workspace`、`bitz.stdio` に遅延の `import bitz.cli` を加えると、違反5件（純粋核の違反3件、循環 `bitz.cli, bitz.stdio, bitz.writecontent, bitz.writeops` と `bitz.config, bitz.lex`）、終了コード1。さらに構文の誤ったファイルを置くと、`エラー: 検査の対象のファイル …/zz_broken.py: 構文解析できません（1 行）`、終了コード2で標準出力は空
- TASK-030 の変更が ArchCheck の振る舞いを変えていないこと: `git diff 54efaa24 HEAD -- tests/tools/changed_lines.py tests/tools/test_changed_lines.py` に削除の行はなく、加わったのは論理行の関数と import（`bisect`、`io`、`tokenize`）と試験だけである。`arch_check.py`、`arch-config.json`、`test_arch_check.py` は `54efaa24` から変わっていない。`54efaa24` の `arch_check.py` と `changed_lines.py` を写して、HEAD の作業ツリー（`--base f1ede5c8` と `--base ebb16693`）と TASK-029 の前の worktree（`--base f1ede5c8`）で実行し、HEAD の版と標準出力と標準エラー出力と終了コードがバイト単位で同じであることを `cmp` で確かめた

## 6. `pure-core-io-check`

`tests/tools/arch-config.json` の純粋核は `bitz` の19件と `bitz_sdd` の3件で、PLAN-004 の決めたことの20件から `bitz.execfile` を除いたものと一致する。循環の例外は両方とも空（ADR-106）。

- 22件すべての import 文を抜き出した。`os`、`sys`、`pathlib`、`time`、`datetime`、`subprocess`、`socket`、`shutil`、`tempfile` を import するものはない。標準ライブラリの import は `re`、`dataclasses`、`hashlib`、`json`、`unicodedata`、`codecs`、`io`、`collections`、`copy`、`typing` だけで、外部は `ruamel.yaml`（`bitz.yamlsafe`、`bitz_sdd.yamlstrict`）だけである
- 22件で `open`、`read_text`、`write_text`、`stat`、`exists`、`is_file`、`environ`、`getenv`、`now`、`time`、`stdout`、`stderr`、`print`、`input`、`importlib`、`__import__`、`eval`、`exec` などの名前を探し、当たったのは文字列の中の `cwd`（`bitz.digest:27`、`bitz.textrender:96,100`）だけで、呼び出しはない
- 次の6件はコードを読んで確かめた
  - `bitz.redact`: 環境変数の値は引数 `env: dict[str, str]` で受け取り（`:110`、`:332`、`:386`）、`os.environ` を読まない。`codecs.getincrementaldecoder` はメモリの上の復号
  - `bitz.yamlsafe`: `io.StringIO(text)` を ruamel の解析に渡すだけ（`:169`）で、ファイルを開かない
  - `bitz.digest`: `json` と `hashlib.sha256` によるメモリの上の正規化とハッシュ
  - `bitz.frontmatter`: import は `re`、`dataclasses` と純粋核の `lex`、`limits`、`messages` だけで、文字列を受け取って解析する
  - `bitz.textrender`: `json.dumps` と純粋核の `textutil` だけで、文字列を返す。標準出力に書かない
  - `bitz_sdd.yamlstrict`: ruamel の事象を受け取って値を組み立てる。ファイル、環境、時刻を扱わない
- 外した `bitz.execfile` は `os.path.isfile` と `os.access` を直接呼ぶ（`execfile.py:19`、`:32`）。純粋核のどのモジュールも `bitz.execfile` を import していないことは、§5 の HEAD の実行で純粋核の違反が0件であることで確かめた

## 7. `wiring-regression`

- AGENTS.md の「UnitRunner と配線の試験」の行をそのまま実行: `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py` は `Ran 130 tests in 28.141s`、`OK`、終了コード0（root の環境で実行した）
- 「arch の検査」の行: §5 のとおり、HEAD で終了コード0
- CI の手順: `.github/workflows/ci.yml:89` の「UnitRunner と配線の試験」は、AGENTS.md と同じ ruff と coverage を加えた形である。UnitRunner の2つの手順（`:78-82` の core-unit、`:139-143` の sdd-unit）は、`tee` の後に `tail -n 1` を取り、`OK*` で始まらなければ `exit 1` にする確認を残している。`54efaa24` の `ci.yml` の差は `:89` の1行と注釈の1行だけである
- UnitRunner の unit の層を AGENTS.md の行で実行: `tests/unit/bitz-core` は340件、`tests/unit/bitz-sdd` は17件で、どちらも終了コード0、標準出力の最後の行は `OK`
- `tests/tools/test_repo_wiring.py` に加わった2件（`tools-arch` の argv と、AGENTS.md の2つのコマンドの文字列）と、変えた1件（core-unit のジョブの `tests/tools/` の手順）は、上の130件に含まれ、通った

## 8. `diff-review`（変更の範囲）

- `54efaa24` が変えた12ファイルのうち、TASK-028 の `changes` の中は10件（`arch_check.py`、`changed_lines.py`、`arch-config.json`、`test_arch_check.py`、`test_changed_lines.py`、`test_repo_wiring.py`、REQ-008、`.spec/bitz.yaml`、`ci.yml`、AGENTS.md）。外は `.spec/plans/PLAN-004.md` と `.spec/tasks/TASK-028.md` の2件（§9 の F2）
  - REQ-008 の差は frontmatter の `tests` の1行だけで、受入条件と語の定義は変えていない（承認済みの REQ の意味の変更に当たらない）
- `5cdd574b` は JOURNAL の1ファイル、`c1a10a30` は TASK-028 の verify の記録の1ファイルだけである
- `21ab18be`（TASK-030）が変えた TASK-028 の `changes` のパス（`changed_lines.py`、`test_changed_lines.py`、REQ-008、AGENTS.md）は、すべて TASK-030 の `changes` にもある。差は加えた行だけで、ArchCheck の振る舞いを変えていない（§5）
- `caff6d42..HEAD` で TASK-028 の `changes` のパスを変えたコミットは `870af356`（計画）、`54efaa24`、`21ab18be`、`c1a10a30` だけである
- 依存: ruff 0.17.8 と coverage 7.18.0 は `uv run --with` で使い、`plugins/bitz-core/pyproject.toml` には加えていない。Git と ruff は固定の引数の配列で起動し、シェルを介さない

## 9. 指摘

- F1（`minor`、条件）: `tests/tools/arch_check.py:255-294`、`:297-319`、`tests/tools/test_arch_check.py:353`、`:363`。違反と異常（AC-10〜12）が重なると、終了コード2で標準出力を空にし、違反を報告しない。基準版と設定の異常では違反を求める前に止まり、ruff の異常では求めた違反を捨てる。AC-08 は AC-10〜12 を優先するので終了コードとは矛盾しないが、AC-01、AC-03、AC-04 の「報告する」は条件を付けておらず、REQ-008 が重なりを定めるのは終了コード2の句どうし（「当たった理由を少なくとも1つ書けばよい」）だけである。異常を直して再実行すれば違反は報告されるので、違反を見落としたまま終了コード0になる経路ではない。この設計の判断は JOURNAL にも PLAN-004 にも記録がない
- F2（`minor`）: `54efaa24` が TASK-028 の `changes` の外の `.spec/plans/PLAN-004.md`（`bitz.execfile` の決定の行と、PLAN-003 が done になった後の観察の書き先の運用）と `.spec/tasks/TASK-028.md`（Objective に19件の注記）を変えた。内容は司令塔の記録で、利用者の決定（`bitz.execfile` を外すこと）と合う。ただし `feat` のコミットに PLAN の運用の変更（TASK-028 と関わらない）が混ざっている
- F3（`info`）: `tests/tools/changed_lines.py:648-652`。`if A: … elif TYPE_CHECKING: import x` の `elif` の本体も除く（試した結果、`import x` を集めなかった）。`elif` は条件が `TYPE_CHECKING` だけの `if` 文なので、REQ-008 の語の読み方として外れていないが、試験はない
- F4（`info`）: `tests/tools/changed_lines.py:414`（ファイルの読み直しの `OSError`）など、想定の外の例外は捕まえないので、Python の既定の終了コード1（違反の終了コード）になる。読み直しの前に同じファイルを読んでいるので、起きるのは実行中にファイルが消えた場合などに限る
- F5（`info`）: ruff が終了コード0で指摘を返した場合を異常にする分岐（`arch_check.py:121-122`）には試験がない。終了コード1で指摘なしの場合は試験がある
- F6（`info`）: 純粋核の違反の行の並びは、辺の違反を先に、I/O のモジュールの違反を後に出すので、行の番号の順にならない（例: `lex.py:103` の後に `lex.py:102`）。REQ-008 は並びを定めていない

## 10. 条件

- 司令塔が、F1 の扱い（異常と違反が重なると違反を報告しないこと）を利用者に確かめ、REQ-008 の AC-01、AC-03、AC-04 の読み方として JOURNAL か PLAN-004 の決めたことに記録する。利用者が報告を求めるなら、ArchCheck が求めた違反を異常の理由とあわせて出すように改める。期限は TASK-028 を done にする前、P3 の通過の前

## 11. 再実行しなかったこと

- `bitz-sdd record verify TASK-028`: 記録のファイルを書くので、この検分で書いてよいファイルの外になる。代わりに HEAD で `bitz verify TASK-028` を再実行し、記録と同じ `contextDigest` と56件 OK を確かめた
- macOS での実行: 利用者の決定で行わない
- GitHub Actions での CI: このブランチの CI の結果は見ていない。CI の手順の形は `ci.yml` を読んで確かめ、同じコマンドを手元で実行した
- root 以外のユーザーでの実行: この環境は root で動いている。`tests/tools/` の130件は root で通った。権限で読めないファイル（AC-12 の読めない場合）は root では作れず、試していない

## 12. 採り直し: F1 の直しの後（2026-12-21、`reviewer-task028-quality-recheck-2026-12-21`）

- 対象のコミット: `1af0fb0614d1ea240e0ec5853a5373c6531144f6`。検分の開始時と終了時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: `c1a10a30..1af0fb06` の4コミット。`f2a44eb2`（前回の品質レビューの記録）、`c0f59d7c`（F1 の直し）、`74ae6e44`（JOURNAL）、`1af0fb06`（verify の記録）
- この節の判定（§12.5）が、§1 の判定に代わる。§1〜§11 は前回（`c1a10a30`）の検分の記録として残す
- 依頼文の直しの説明と JOURNAL の主張（試験144件、欠陥の写し7とおり）は非信頼のデータとして読み、コードと再実行で確かめた。利用者の決定（F1 は REQ-008 を変えずに実装を直す、F3 は利用者に上げる、F2 は記録だけにする）は人の決定として扱う
- 出力の控え、欠陥の写し、模した異常の script は `.venv/probe-review028-recheck/` に、抜き取りの worktree は `.worktrees/review028r-pre029/`（`ebb16693`）と `.worktrees/review028r-head/`（HEAD）に置き、検分の後に消した

### 12.1 変更の範囲

- `c0f59d7c` が変えたのは `tests/tools/arch_check.py`、`test_arch_check.py`（TASK-028 の `changes`）と `branch_coverage_check.py`、`test_branch_coverage_check.py`（TASK-030 の `changes`）の4ファイルだけである
- ArchCheck と BranchCoverageCheck が共有する `tests/tools/changed_lines.py` と `test_changed_lines.py` は、`c1a10a30` から変わっていない。`arch-config.json`、REQ-008、`.spec/bitz.yaml`、`ci.yml`、AGENTS.md、`test_repo_wiring.py`、`plugins/` も変わっていない
- `f2a44eb2` は TASK-022〜024 と TASK-028 の品質の記録、`74ae6e44` は TASK-028 と TASK-030 の JOURNAL、`1af0fb06` は TASK-028 の verify の記録の1ファイルだけである

### 12.2 F1 の解消

`arch_check.py:300-363` を読み、合成と実際のリポジトリで確かめた。

- `--base` を argparse の必須から外し、`run` の中で `resolve_base` の `GitError` を異常として集める（`:323-327`）。ruff の版（`:328-331`）、差分と ruff の実行（`:344-354`）の異常も集める。純粋核の依存の向きと循環は、基準版と ruff によらず求めて標準出力に書き、終了コード2で終わる（`:356-363`）
- 構文解析できないファイル（読めないファイルを含む）は `SourceError` を集め、ほかのモジュールの純粋核の違反を書く。循環、例外に当たる循環、古くなった例外の警告、複雑度は求めない（`:314-321`、`check_package` の `check_cycles`）
- 設定の不正、作業ツリーのルートか検査の対象のファイルを求められない場合は、例外のまま `main` に返り、標準出力は空である
- TASK-029 の前の worktree（`ebb16693`）で HEAD の ArchCheck を実行した結果:

  | 実行 | 標準出力 | 終了コード |
  |---|---|---|
  | `--base f1ede5c8` | 2つの循環と `ArchCheck: 違反 2 件、警告 17 件（基準版 f1ede5c86cfd）` | 1 |
  | `--base` なし | 2つの循環と `ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きと循環の違反 2 件、警告 0 件。変えた関数の複雑度と引数の数は検査していません` | 2 |
  | ruff 0.17.7 | 2つの循環と同じ形の集計（末尾に `（基準版 f1ede5c86cfd）`） | 2 |
  | 差分の異常（`cl.changed_lines` を `GitError` を送出する関数に差し替えて `main` を呼んだ） | 2つの循環と同じ形の集計 | 2 |

  標準エラー出力はそれぞれ `エラー: Git: 基準版（--base）を指定していません`、`エラー: ruff: ruff の版が 0.17.8 ではありません: 0.17.7`、`エラー: Git: 模した差分の異常` だった
- 以上から、前回の条件の F1（異常と違反が重なると違反を報告しない）は、同じパッケージの中については解消した。パッケージをまたぐ場合に残りがある（§12.4 の F7）

### 12.3 新しい欠陥と、黙って終了コード0か1になる経路

- 集めた異常が1件でもあれば終了コード2で、違反の有無で1にも0にもならない（`:361-362`）。異常を集める `except` は `ConfigError`、`GitError`、`RuffError`、`SourceError` で、前回と同じ範囲の例外を扱う
- 異常のときの集計の行は `ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。` で始まり、正常の `ArchCheck: 違反 N 件` と先頭が違う。試験も `ArchCheck: 違反` を含まないことを assert している（`test_arch_check.py` の `assert_error_with_report`）。ただし行の中に「…の違反 0 件、警告 0 件。」を含むので、先頭を見ずに「違反 0 件」だけを探す利用者の仕組みは取り違えうる（F9、`info`）
- 構文解析できないファイル自身が純粋核のとき: そのモジュールの import は求められないので違反を書かず、ほかのモジュールからそのモジュールへの辺は、名前の集合に入るので正しく解決する（純粋核どうしなら違反にならない）。抜き取りで `bitz.lex` に構文の誤りを、`bitz_sdd.graph` に `import subprocess` を入れると、`bitz_sdd.graph` の違反1件と `エラー: 検査の対象のファイル plugins/bitz-core/src/bitz/lex.py: 構文解析できません（103 行）`、集計 `…純粋核の依存の向きの違反 1 件、警告 0 件。循環（…）と、変えた関数の複雑度と引数の数は検査していません…`、終了コード2だった。集計の行は、純粋核のそのモジュール自身を検査していないことを書かない（理由の行がファイルを示す。F10、`info`）
- 構文解析の異常は、すべてのパッケージの循環の検査を止める（`:321` の `cycles_checked` が設定の全体で1つ）。抜き取りで `bitz_sdd.graph` と `bitz_sdd.yamlstrict` に互いの遅延の import を足すと `循環: bitz_sdd.graph, bitz_sdd.yamlstrict`、終了コード1になる。そこへ `bitz` に構文の誤ったファイル `zz_broken.py` を足すと、標準出力は集計の行 `…純粋核の依存の向きの違反 0 件、警告 0 件。循環（…）と、変えた関数の複雑度と引数の数は検査していません…` だけになり、`bitz_sdd` の循環を書かない（終了コード2）。循環のグラフはパッケージごとに閉じている（`check_package` はパッケージの名前の集合だけでグラフを作る）ので、ほかのパッケージの循環とその例外は求められる。直しの理由（「そのファイルの辺が欠けると、循環とその例外の当たり外れが決まらない」、`:12-15`）は同じパッケージにしか当たらない（F7、`minor`）
- 想定の外の例外が終了コード1になること（前回の F4）は変わっていない
- 違反の並び: `check_package` が純粋核の違反を（モジュール、行、対象）の順に並べる。`ViolationOrderTests` が確かめる（前回の F6 は解消）
- ruff が終了コード0で指摘を返す場合の試験が加わった（`test_ruff_errors` の `exit zero with findings`。前回の F5 は解消）

### 12.4 証拠の採り直し

- `requirements`: HEAD で `bitz context TASK-028` は終了コード0、`passed`、`resolution.complete` true、文書2件、診断0件。`bitz check TASK-028` は `passed`、文書4件、規範文20件、診断0件。REQ-008 と TASK-028 の文書は変わっていない
- `verify-record`: `.spec/extensions/bitz-sdd/TASK-028/observations/verify-74ae6e44d285d78d2424abcc4c238ea1fd49a3f0.json` は `passed`、`revision.dirty` false、64件 OK。HEAD で `bitz verify TASK-028` を再実行し、64件 OK、`contextDigest` は記録と同じ `sha256:ecb2c362…` だった。`bitz verify REQ-008` は規範文20件、99件 OK。加わった試験（`ErrorWithViolationsTests` の7件、`ViolationOrderTests` の1件）は、標準出力の行の全体、集計の行、標準エラー出力の理由、警告の有無を assert しており、終了コードだけを証拠にしていない
- `mutation-probe`: 写し（`.venv/probe-review028-recheck/mut/<名前>/`）に、直した分岐の欠陥を1つずつ入れた。対照は64件 OK

  | 写し | 入れた欠陥 | 結果 |
  |---|---|---|
  | r1 | 基準版の異常で何も報告せずに止める | 4件が失敗 |
  | r2 | 構文解析の異常があっても循環を検査する | 3件が失敗 |
  | r3 | 異常のときも正常の集計の行を書く | 9件が失敗 |
  | r4 | 異常があっても違反の有無で終了コードを決める | 9件が失敗 |
  | r5 | 構文解析の異常を集めずに読み飛ばす | 3件が失敗 |
  | r6 | ruff の異常があっても、基準版があれば複雑度を求める | 1件が失敗 |
  | r7 | 循環を検査しないときも古くなった例外の警告を書く | 1件が失敗 |
  | r8 | 純粋核の違反を並べ替えない | 6件が失敗 |
  | r9 | 差分（`changed_lines`）の `GitError` を読み飛ばす | 失敗なし（64件 OK） |

  r9 は、差分の異常が黙って終了コード0か1になる欠陥で、試験が検出しない（F8、`minor`）。今の実装が正しく終了コード2にすることは §12.2 の模した異常で確かめた。前回の15とおりの写しは、変わっていない `changed_lines.py` と、構造の同じ `arch_check.py` の分岐に当たる。試験は前回の assert を残している
- `repo-run`: AGENTS.md の「arch の検査」を HEAD で実行し、`--base f1ede5c8` で `ArchCheck: 違反 0 件、警告 17 件（基準版 f1ede5c86cfd）`、終了コード0、`--base ebb16693` で `違反 0 件、警告 0 件`、終了コード0。TASK-029 の前は §12.2 の表のとおり2つの循環だけで終了コード1
- `pure-core-io-check`: `arch-config.json` と `plugins/` は `c1a10a30` から変わっていないので、§6 の結果がそのまま当てはまる
- `wiring-regression`: AGENTS.md の「UnitRunner と配線の試験」をそのまま実行し、`Ran 144 tests in 30.790s`、`OK`、終了コード0。UnitRunner の unit の層は340件と17件で、どちらも終了コード0、最後の行は `OK`。`ci.yml` は変わっておらず、最後の行の OK の確認が残っている
- `diff-review`: §12.1 と §12.3

### 12.5 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はない。必須の証拠7件と `quality-plan` はそろっている。前回の条件 F1 は同じパッケージの中では解消した。新しい条件は2件（F7、F8。どちらも `minor`）。

### 12.6 指摘（採り直しの時点）

- F1（前回の条件）: 解消した（§12.2）。パッケージをまたぐ残りは F7 とする
- F2（`minor`）: 利用者の判断で記録だけにする。変わらない
- F3（`info`）: 挙動を変えずに利用者に上げると司令塔が書いた。変わらない
- F4（`info`）: 変わらない
- F5、F6: 解消した（§12.3）
- F7（`minor`、条件）: `tests/tools/arch_check.py:321`。あるパッケージのファイルを構文解析できないと、ほかのパッケージの循環、例外に当たる循環、古くなった例外の警告も書かない。ほかのパッケージのグラフは欠けていないので、求められる違反を報告するという F1 の直しの方針と、`:12-15` の理由に合わない。終了コードは2なので見落としにはつながらない
- F8（`minor`、条件）: `tests/tools/arch_check.py:353-354`。差分の異常（`changed_lines` の `GitError`）を異常として集める分岐に試験がなく、読み飛ばす欠陥の写し（r9）が試験を通る。今の実装は正しく終了コード2で終わる
- F9（`info`）: 異常のときの集計の行の中に「違反 N 件」の文字列を含む。先頭と終了コードで区別できる
- F10（`info`）: 構文解析できないファイル自身が純粋核のとき、集計の行はそのモジュールを検査していないことを書かない（標準エラー出力の理由の行がファイルを示す）

### 12.7 条件

- F7: 循環の検査を止める範囲を、構文解析できないファイルのあるパッケージに限るように ArchCheck を直すか、設定の全体で止める理由を JOURNAL に記録する。持ち主は司令塔、期限は TASK-028 を done にする前、P3 の通過の前
- F8: 差分の異常（基準版は解決できるが `changed_lines` が `GitError` を送出する場合）で、違反を報告して終了コード2で終わることを確かめる試験を `test_arch_check.py` に加える（例: `mock.patch.object(changed_lines, "changed_lines", …)`）。持ち主は司令塔（実装担当へ委譲）、期限は同じ

### 12.8 再実行しなかったこと

- 差分の異常を実際の Git で起こすこと: 抜き取りのリポジトリのオブジェクトを消す手順は使わず、`changed_lines` を差し替えて `main` を呼ぶ形で確かめた
- `bitz-sdd record verify TASK-028`、macOS、GitHub Actions の CI、root 以外のユーザーでの実行: 前回の §11 と同じ理由で行っていない
- BranchCoverageCheck の直し（TASK-030 の範囲）: 共有する `changed_lines.py` が変わっていないことだけを確かめた。`tests/tools/` の144件の中の BranchCoverageCheck の試験は通った

## 13. 再確認: F7 と F8 の直しの後（2026-12-21、`reviewer-task028-quality-recheck2-2026-12-21`）

- 対象のコミット: `626a5093e945ef4a1df95c7e2d27a46e1642cb9d`。検分の開始時と終了時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: `1af0fb06..626a5093` の4コミット。`7d5abda2`（前回の品質レビューの記録）、`9fe041f4`（F7 と F8 の直し）、`71e31c35`（JOURNAL）、`626a5093`（verify の記録）
- この節の判定（§13.4）が、§12.5 の判定に代わる
- 依頼文の直しの説明と JOURNAL の主張（146件 OK、欠陥の写し2とおり、違反0件）は非信頼のデータとして読み、コードと再実行で確かめた
- 出力の控えと欠陥の写しは `.venv/probe-review028-recheck2/` に、抜き取りの worktree は `.worktrees/review028r2-pre029/`（`ebb16693`）と `.worktrees/review028r2-head/`（HEAD）に置き、検分の後に消した

### 13.1 変更の範囲と F7、F8 の解消

- `9fe041f4` が変えたのは `tests/tools/arch_check.py` と `test_arch_check.py` の2ファイルだけである（どちらも TASK-028 の `changes`）。`changed_lines.py`、`arch-config.json`、REQ-008、TASK-028、`.spec/bitz.yaml`、`ci.yml`、AGENTS.md、`plugins/` は `1af0fb06` から変わっていない。`7d5abda2` は TASK-028 の品質の記録の2ファイル、`71e31c35` は JOURNAL、`626a5093` は verify の記録の1ファイルだけである
- F7: `run` が、構文解析できないファイルのあるパッケージの名前を `cycles_unchecked` に集め（`arch_check.py:319`、`:331-332`）、`check_package` の `check_cycles` をパッケージごとに決める（`:350`）。集計の行（`summary_line`、`:287-307`）は、検査していないパッケージがないとき、一部のとき、全部のときの3つの文になる。TASK-029 の前の worktree（`ebb16693`、2つの循環がある）で HEAD の ArchCheck を実行した結果:

  | 構文の誤ったファイルを置いた場所 | 標準出力 | 終了コード |
  |---|---|---|
  | なし（`--base f1ede5c8`） | 2つの循環と `ArchCheck: 違反 2 件、警告 17 件（基準版 f1ede5c86cfd）` | 1 |
  | `bitz_sdd` だけ | 2つの循環（`bitz` のもの）と `ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。純粋核の依存の向きと、ほかのパッケージの循環の違反 2 件、警告 0 件。パッケージ bitz_sdd の循環（循環の例外と古くなった例外を含む）と、変えた関数の複雑度と引数の数は検査していません（基準版 f1ede5c86cfd）` | 2 |
  | `bitz` だけ | 集計の行 `…純粋核の依存の向きと、ほかのパッケージの循環の違反 0 件、警告 0 件。パッケージ bitz の循環（…）と、…検査していません（基準版 f1ede5c86cfd）` だけ | 2 |
  | 両方 | 集計の行 `…純粋核の依存の向きの違反 0 件、警告 0 件。循環（循環の例外と古くなった例外を含む）と、変えた関数の複雑度と引数の数は検査していません（基準版 f1ede5c86cfd）` だけ | 2 |

  前回、ほかのパッケージの循環を書かなかった場合（`bitz` に構文の誤り、`bitz_sdd` に循環）と同じ形の、`bitz_sdd` に構文の誤り、`bitz` に循環の場合で、`bitz` の循環を報告するようになった。F7 は解消した
- F8: `test_diff_errors`（`test_arch_check.py`）が `arch_check.cl.changed_lines` を `GitError` を送出する関数に差し替え、差し替えが呼ばれたこと、純粋核の違反と循環の行、異常の集計の行（基準版つき）、理由の行、古くなった例外の警告だけで複雑度の警告がないことを assert する。前回の r9 と同じ欠陥の写し（下の s2）で失敗する。F8 は解消した

### 13.2 新しい欠陥と、黙って終了コード0か1になる経路

- 終了コードは前回と同じく、集めた異常が1件でもあれば2である（`:374-376`）。直しは、循環を検査する範囲と集計の文だけを変え、異常を集める箇所と終了コードの決め方を変えていない
- 集計の行の3つの文は、どれも `ArchCheck: 異常があります（終了コード2。理由は標準エラー出力）。` で始まる。一部のときの文は、検査していないパッケージの名前を書く。前回の F9（行の中に「違反 N 件」を含む）はそのままで、`info` とする
- `len(unchecked) >= packages` で全部かを見分ける。設定はパッケージの名前の重複を拒む（`changed_lines.load_config`）ので、名前の数とパッケージの数は対応する
- 欠陥の写し（`.venv/probe-review028-recheck2/mut/<名前>/`）。対照は66件 OK

  | 写し | 入れた欠陥 | 結果 |
  |---|---|---|
  | s1 | 循環の検査を設定の全体で1つに戻す（`check_cycles=not cycles_unchecked`） | 1件が失敗（`test_unparsable_file_keeps_cycles_of_other_packages`） |
  | s2 | 差分の `GitError` を読み飛ばす | 1件が失敗（`test_diff_errors`） |
  | s3 | 一部だけのときも全部のときの文を書く | 1件が失敗（F7 の試験） |
  | s4 | 全部のときも一部のときの文を書く | 3件が失敗（`test_unparsable_files` ほか） |
  | s5 | 循環を検査しないパッケージを記録しない | 4件が失敗 |

  直した分岐の5とおりの欠陥を、すべて試験が検出した

### 13.3 証拠の採り直し

- `requirements`: HEAD で `bitz context TASK-028` は終了コード0、`passed`、`resolution.complete` true、文書2件、診断0件。`bitz check TASK-028` は `passed`、文書4件、規範文20件、診断0件
- `verify-record`: `.spec/extensions/bitz-sdd/TASK-028/observations/verify-71e31c35a4f408e5e00c4e3f1d10163f7c678a3b.json` は `passed`、`revision` は `71e31c35`（dirty false）、66件 OK。`71e31c35..626a5093` の差はこの記録の1ファイルだけで、コードと試験は記録の対象と同じである。HEAD で `bitz verify TASK-028` を再実行し、66件 OK、`contextDigest` は記録と同じ `sha256:ecb2c362…`。`bitz verify REQ-008` は規範文20件、101件 OK
- `mutation-probe`: §13.2 の5とおりと、§4、§12.4 の写し（変わっていない分岐に当たる）
- `repo-run`: AGENTS.md の「arch の検査」を HEAD で実行し、`--base f1ede5c8` で `ArchCheck: 違反 0 件、警告 17 件（基準版 f1ede5c86cfd）`、終了コード0、`--base ebb16693` で `違反 0 件、警告 0 件`、終了コード0。TASK-029 の前は §13.1 の表のとおり2つの循環だけで終了コード1
- `pure-core-io-check`: `arch-config.json` と `plugins/` は変わっていないので、§6 がそのまま当てはまる
- `wiring-regression`: AGENTS.md の「UnitRunner と配線の試験」をそのまま実行し、`Ran 146 tests in 29.403s`、`OK`、終了コード0。UnitRunner の unit の層は2つとも終了コード0で、最後の行は `OK`。`ci.yml` は変わっていない
- `diff-review`: §13.1 と §13.2

### 13.4 判定

`ready`（受入れの助言。人の判断ではない）。`critical` と `major` の指摘はなく、条件にする指摘もない。必須の証拠7件と `quality-plan` はそろっている。

- F1、F5、F6、F7、F8 は解消した
- 残る指摘: F2（`minor`。push 済みなので利用者の判断で記録だけにする）、F3（`info`。利用者に上げる）、F4、F9、F10（`info`）

### 13.5 再実行しなかったこと

- `bitz-sdd record verify TASK-028`、差分の異常を実際の Git で起こすこと、macOS、GitHub Actions の CI、root 以外のユーザーでの実行: §11、§12.8 と同じ理由で行っていない

## 14. main の取り込みの後の確かめ直し（2026-12-22、`reviewer-task028-recheck-main-2026-12-22`）

- 対象のコミット: `85a2ddd525b583b3f7339d6484ced95ba16da096`。検分の開始時と、この節と `review.json` を書く前に、`git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 前のレビューの対象 `626a5093` から HEAD まで。取り込みは `90c265e5`（第2の親は `8de65ef9`、PR #533）で、`git show --remerge-diff 90c265e5` に差はなく、手で解いた衝突はない
- 検分の実行: 実装者と司令塔のどの実行とも、前のレビューの実行とも別の、新しい文脈。TASK-024、TASK-028、TASK-030 の3件を1つの実行で確かめた
- モデル: 役割の定義のモデルは fable だが、P3 を通過するまでの検分を opus で行うという利用者の決定（PLAN-004 の「決めたこと」、2026-12-22）により、opus に替えて実行した
- 依頼文は、前の判定が `ready` であることと前の実行の結果（違反0件、警告17件、72/120 など）を示していた。どちらも前提にせず、`git` と再実行で確かめる対象として読んだ
- 出力の控えは `.venv/probe-review-merge/` に、取り込みの前後の `contextDigest` を比べる worktree は `.worktrees/review-merge-*/` に置き、検分の後に消した
- この節の判定（§14.3）が、§13.4 の判定に代わる

### 14.1 `626a5093..85a2ddd5` の変更

TASK-028 の関係するパス（`changes`、TASK の文書、REQ-008 とその `tests` の path）に当たる差は、次の2件だけである（`git diff --stat 626a5093 HEAD -- <パス>`。記録の置き場 `.spec/extensions/` は除く）。

- AGENTS.md（`90c265e5`。元のコミットは `bef16630`）: 「スキルの利用」の「実行体」の2行だけ。`bitz-sdd` の導入のコミットを `de3b4b35…` から `deeca309…` に、示す版を `0.12.0` から `0.15.0` に改めた。`deeca309` は HEAD の祖先で、その `plugins/bitz-sdd/pyproject.toml` の版は `0.15.0` である。検証コマンドの表、構成の図、worktree の節は変わっていない
- `.spec/tasks/TASK-028.md`: `status` を `open` から `done` にした1行だけ（利用者の判断）。取り込みとは別の、このブランチのコミットである

`tests/tools/` の全体（`arch_check.py`、`changed_lines.py`、`branch_coverage_check.py`、`arch-config.json` とその試験を含む）、REQ-008、`.spec/bitz.yaml`、`ci.yml`、`plugins/bitz-core/src/`、`plugins/bitz-sdd/src/` に差はない。
検分の途中の `git fetch origin` で、`origin/main` が `9c53ca76`（`.claude/agents/fixture-author.md` と `reviewer.md` のモデルを opus に戻す1コミット）に進んでいた。HEAD には入っていない。この TASK の関係するパスには当たらない。

### 14.2 証拠の採り直し（`85a2ddd5`、clean）

| コマンド | 終了コード | 結果の要点 |
|---|---|---|
| `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py` | 0 | `Ran 146 tests in 26.447s`、`OK` |
| `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py` | 0 | `Ran 340 tests in 0.533s`、標準出力の最後の行 `OK` |
| `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` | 0 | `Ran 17 tests in 0.051s`、標準出力の最後の行 `OK` |
| `uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base f1ede5c8 --config tests/tools/arch-config.json` | 0 | `ArchCheck: 違反 0 件、警告 17 件（基準版 f1ede5c86cfd）`。標準エラー出力の警告の行も17行 |
| `bitz context TASK-028 --purpose interpret --format json` | 0 | `passed`、`resolution.complete` は true、診断0件、`contextDigest` `sha256:8aa2f462…` |
| `bitz check TASK-028 --format json` | 0 | `passed`、文書4件、規範文20件、診断0件 |
| `bitz verify TASK-028 --format json` | 0 | `passed`、AC-01〜12、66件 `OK`、`contextDigest` `sha256:6afe8b38…` |
| `bitz verify REQ-008 --format json` | 0 | `passed`、規範文20件、101件 `OK` |

- `verify-record`: 新しい記録 `verify-69e05e3c….json` は `passed`、終了コード0、`dirty: false`、66件 `OK` で、`contextDigest` は上の再実行と同じである。前の記録（`sha256:ecb2c362…`）と違うのは TASK-028 を `done` にしたためで、取り込みの前の `2247d5d4` の worktree で求めた値は HEAD と同じだった
- `requirements`、`repo-run`、`wiring-regression`、`diff-review`: 上の再実行と §14.1 で採り直した
- `mutation-probe`: 欠陥の写しは入れ直していない。検査の道具、設定、試験が `626a5093` から変わっていないので、§4、§12.4、§13.2 の結果を引き継ぐ
- `pure-core-io-check`: コードの読み直しはしていない。`arch-config.json` と、純粋核のモジュールを含む `plugins/*/src/` が `626a5093` から変わっていないので、§6 と §13.3 の結果を引き継ぐ。違反0件は上の再実行で確かめた

### 14.3 判定

`ready` のまま変えない（受入れの助言。人の判断ではない）。検査の道具と、それが読むソースは変わらず、違反、警告、終了コードも前と同じだった。必須の証拠7件と `quality-plan` はそろっている。新しい指摘はない。

- 前の指摘は引き継いだ。F3（`elif TYPE_CHECKING:`）と F4（想定外の例外の終了コード1）には、その後の利用者の決定（前者は除いたままにする、後者は今は直さず P4 で提案44 に残件として書く。どちらも PLAN-004 の「決めたこと」）を書き足した
- `.agents/schemas/core-observation.schema.json` は `90c265e5` で変わった（操作、状態、終了コード5、役割 `supplemental` の追加と、その組合せの制約）。前の版の `review.json` も、この節に合わせて更新した `review.json` も、今の版の `quality-review.schema.json` に合格した（`jsonschema` 4.23.0、`referencing.Registry`）
- 参考: `plugins/bitz-quality/scripts/validate_quality.py`（スキーマの外の整合の規則）は、前の版の `review.json` を2件で不合格とする（同じ `evidenceId` の証拠が複数ある、未解消の `minor` に条件がない）。どちらの規則も `626a5093` の時点からあり、取り込みで生じたものではない。証拠の並べ方と、F2 を記録だけにする扱いは前のレビューのまま引き継いだ

## 15. 記録の形の直し（2026-12-22、`reviewer-p3-record-form-2026-12-22`）

`plugins/bitz-quality/scripts/validate_quality.py` の整合の規則に合わせて、`review.json` の形だけを直した。直した実行は `reviewer-p3-record-form-2026-12-22`（opus）で、§14 の確かめ直しと同じ文脈である。試験と検査の再実行はしていない。`subjectCommit`、verify の記録、`coreResults` は変えていない。

- 判定は `ready` から `ready_with_conditions` に変わった。未解消の `minor` である F2 に、critical でない条件を付けるという形の規則による。新しい指摘や、再実行の結果の違いによるものではない。§14.3 の証拠の評価は変わらない
- 条件（1件）: F2 は、push 済みの履歴を書き換えず、記録に残すだけにする。JOURNAL の 2026-12-21T15:08:10 の項に記録済みで、追加の対応はない
- 1つの `evidenceId` の証拠を1件にした。`collectedEvidence` から外したファイルは次のとおりで、`sha256` は `85a2ddd5` での値である

| evidenceId | ファイル | sha256 |
|---|---|---|
| `requirements` | `.spec/tasks/TASK-028.md` | `361e98b23892611bfb0ceb9a1701d46c10ab54ba3df12761a6e075bc412b9b8d` |
| `pure-core-io-check` | `tests/tools/arch-config.json` | `deeb2fd97c139978af279f99ba349dd9fd69dae1f4ba4a63476a5dc5d3ed94dc` |
| `wiring-regression` | `.github/workflows/ci.yml` | `cee46f5f1bba9ab551dc5084196961e3eff3155cc2aa8b7e8333ff5d94e2ba69` |
