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
