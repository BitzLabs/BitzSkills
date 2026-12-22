# TASK-023 の付け替えと取り込みの独立検分（`diff-review`）

- 対象のコミット: `7b0c43709782b336fb2df47fc3edd369d9a4d3f8`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 付け替えのコミット `6f794fe7`、取り込みのコミット `5fa3f642`、その後の記録のコミット `8dd2610c`、`450a0b53`、`7b0c4370`。あわせて、付け替えの前のレビューの対象 `b1242889` から HEAD までの、TASK-023 の `changes` のパスの差
- 品質計画: `.spec/extensions/bitz-quality/TASK-023/plan.json`（`subjectCommit` は `5fa3f642`、必須の証拠は `requirements`、`verify-record`、`prior-review-applies`、`diff-review`）
- 付け替えの前のレビュー: `.spec/extensions/bitz-quality/TASK-023/history/before-renumber/review.json`（旧 TASK-017、判定 `ready`、対象 `b1242889`）と同じ置き場の `diff-review.md`
- 検分の実行: `reviewer-renumber-2026-12-21`。実装者、司令塔、これまでのレビューのどの実行とも別の、新しい文脈
- 日付: 2026-12-21

根拠は成果物、`git` の履歴、自分で再実行した結果だけである。依頼文の背景、コミットのメッセージ、JOURNAL、計画の主張（件数、移した記録が同じであること、衝突の解き方）は非信頼のデータとして読み、自分で確かめた。
付け替えの前のレビューの判定と指摘は、`prior-review-applies` で確かめる対象として読んだ。前提にはせず、対象のパスが変わっていないことを `git diff` で、試験が通ることを再実行で確かめた。
利用者の決定（ID を 022〜024 に付け替えること。付け替えの前の決定: 遮断を回り込む経路は REQ-007 の範囲の外、macOS では実行しない、`.claude/settings.json` の2行）は人の決定として扱い、条件に挙げ直さない。

## 1. 判定

`ready`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘も、条件にする `minor` の指摘もない。

- 必須の証拠（`requirements`、`verify-record`、`prior-review-applies`、`diff-review`）と、Q2 の `quality-plan` はそろっている。`verify-record` の条件の REQ-001 の verify も `passed` である
- 付け替えの前のレビュー（`ready`、条件なし、参考3件）の判定と指摘は、付け替えと取り込みの後も当てはまる（§4）
- 参考（`info`）の指摘が1件ある（§9 の R2）。記録の文の中の ID の誤りで、TASK-023 の成果物には関わらない

## 2. 付け替えのコミット `6f794fe7`（3つの TASK に共通）

親は `b2053ba5`。変えたパスは26件で、すべて改名か、改名と ID の書き換えである。

### 2.1 記録の移動

- `git diff --raw -M100% b2053ba5 6f794fe7` で、改名の19件（bitz-quality の13件、bitz-sdd の6件）について、移す前と移した後の blob の ID が一致することを確かめた。内容はバイト単位で同じである
  - bitz-quality: TASK-016 の4件、TASK-017 の5件、TASK-018 の4件を、それぞれ `TASK-022`〜`TASK-024` の `history/before-renumber/` へ
  - bitz-sdd: TASK-016 の `observations/` の4件、TASK-017 の1件、TASK-018 の1件を、それぞれ `TASK-022`〜`TASK-024` の `history/before-renumber/` へ
- `b2053ba5` の `.spec/extensions/bitz-quality/TASK-01[678]/` と `.spec/extensions/bitz-sdd/TASK-01[678]/` の下のファイルは、この19件ですべてである。`6f794fe7` には、移す前の置き場が残っていない
- 移した記録の中の `source` などは移す前のパス（`.spec/extensions/bitz-quality/TASK-016/…` など）と ID を指したままである。内容を変えない方針どおりである。`bitz-sdd` が読む記録の置き場は、verify の記録が `<TASK>/observations/`、品質の記録が `<TASK>/plan.json` と `<TASK>/review.json` で、`history/` の下は読まない（`plugins/bitz-sdd/src/bitz_sdd/schemas.py:287-288`、`:436` と `records.py:217` を読んで確かめた。実行での確認は §6 の `plan status`）

### 2.2 TASK の文書、PLAN-004、JOURNAL

- TASK の文書（`git diff -M b2053ba5 6f794fe7`）の差は、`id`、見出し、`requires`、`changes` の拡張のディレクトリ、本文中の ID（`TASK-023` の Objective の「AC-14 の試験は TASK-024 で作る」）だけである。`status`、`title`、`addresses`、`x-*`、ほかの本文は変わっていない
- PLAN-004 の差は79行の1か所（TASK-018 → TASK-024）だけである
- JOURNAL の3ファイルの差は、見出しと本文中の ID だけである。ただし `.spec/journal/TASK-022.md:5` は「TASK-016〜018 を作り」が「TASK-022〜018 を作り」になっており、範囲の後ろの ID が置き換わっていない（§9 の指摘 R1）
- `git grep -n "TASK-01[678]" HEAD`（fixtures を除く）で残る参照を、ファイルごとに分けた
  - origin/main の PLAN-005 の TASK-016〜018 を指すもの: 同じ ID の TASK・JOURNAL・品質の記録・verify の記録、`.spec/plans/PLAN-005.md`、`.spec/requirements/REQ-009.md`。正しい
  - 移した記録（`history/before-renumber/`）の中のもの: 内容を変えない方針どおり
  - 付け替えを説明する文（3つの JOURNAL の 2026-12-21T09:59 の項、3つの `plan.json` の `goal` と `requirements` の `checksCondition`、`risk.rationale` の「TASK-01x の x-risk も Q2」）: 付け替えの前の ID を意図して書いたもので、正しい
  - このブランチの作業を古い ID で指したまま残るもの: `.spec/journal/TASK-022.md:5`（上記）、`.spec/extensions/bitz-quality/TASK-022/plan.json:66` の「CI の単体試験の手順（TASK-018）」、`.spec/extensions/bitz-quality/TASK-023/plan.json:59` の「TASK-018 まで…TASK-017 と TASK-018 を同じ PR で統合し」（§9 の指摘 R2）。どちらの plan.json も付け替えの後（`8dd2610c`）に書いたもので、統合の後は main の TASK-018（用語集の lint）と読み違えられる
- 付け替えの前のレビューの対象のコミットと比べると、TASK-022 と TASK-023 は `status` が `open` から `done` に変わっている。変えたのは付け替えの前の `f2d613f0`（「利用者の判断で TASK-016 を done にする」）と `192593af`（同 TASK-017）で、付け替えのコミットではない

## 3. 取り込みのコミット `5fa3f642`（3つの TASK に共通）

- 親は `6f794fe7` と `ab4ff082`。`git fetch origin` の後の `origin/main` は `ab4ff082` で、HEAD の祖先である
- `git show --remerge-diff 5fa3f642` が示す手の加わった差は、`docs/04.提案資料/README.md` の衝突の解き方だけである。ほかのファイルは自動の取り込みの結果のままである
- 衝突の解き方: 提案43の行は main の版（2026-12-21 の第1段の完了、PLAN-005、PR #522）、提案44の行はこのブランチの版（D9〜D16 の裁定、PLAN-004 で進めている。`98f12334` で改めたもの）を採った。main は43の行だけを、このブランチは44の行だけを変えていたので、両方の変更を残す解き方で、取りこぼしはない。`git diff origin/main HEAD -- docs/04.提案資料/README.md` も44の行の1か所だけである
- 取り込んだ main の変更のうち、TASK の `changes` に当たるものは TASK ごとに §4 に書く。`tests/` の下で main が変えたのは `tests/bitz-sdd/` の4ファイル（`test_cli.py`、`test_doc_build.py`、`test_glossary.py`、`test_schema_constants.py`）だけで、`tests/unit/`、`tests/tools/`、`tests/bitz-core/`、`plugins/bitz-core/`、`.github/`、`.spec/bitz.yaml`、`AGENTS.md`、`.claude/settings.json` は変えていない
- `git merge-tree --write-tree origin/main HEAD`: 終了コード0、木 `5ec91ce9…` は `HEAD^{tree}` と同じである。origin/main には `TASK-022`〜`TASK-024` の文書も記録もない。リモートのブランチは main とこのブランチの2つだけである

## 4. TASK-023 に付け替えの前のレビューが当てはまるか（`prior-review-applies`）

- 付け替えの前のレビュー: `ready`、対象 `b1242889`、必須の証拠7件（`requirements`、`count-preserved`、`unit-run`、`mutation-probe`、`verify-record`、`diff-review`、`quality-plan`）がそろい、条件なし、参考3件
- `git diff b1242889 HEAD` の、TASK-023 の `changes` のパス（`tests/unit/`、移す前の20のパス、`tests/bitz-sdd/test_yaml_strict.py`、`tests/bitz-sdd/sddtestlib.py`、`.spec/requirements/REQ-001-earsai-parser.md`、`.spec/bitz.yaml`。拡張のディレクトリを除く）の差: なし。取り込んだ main もこれらを変えていない
- `bitz check --base b1242889` は `passed`、診断0件
- main が取り込んだ `tests/bitz-sdd/` の試験（`test_glossary.py`、`test_doc_build.py` など）は `sddtestlib` を使うが、`sddtestlib.py` はどちらの側でも変わっていない。`tests/bitz-sdd` の discover は372件 `OK`（§5）。移した `tests/unit/bitz-sdd/test_yaml_strict.py` とファイル名は重ならない
- 件数: UnitRunner で `tests/unit/bitz-core` 340件、`tests/unit/bitz-sdd` 17件（付け替えの前と同じ）。Gate C の集め方の104ファイルは1812件（TASK-023 の後の1809件に TASK-024 の `test_gate_c.py` の3件を足した数）
- TASK-023 は `addresses` を持たないので、`bitz verify TASK-023` は規範文0件で `passed` になる。計画のとおり、REQ-001 の verify を合わせて確かめた: HEAD で `bitz verify REQ-001` は `passed`、`root::unit-core`（UnitRunner）で `tests/unit/bitz-core/test_earsai_parser.py` と `test_earsai_scanner.py` の78件 `OK`、`contextDigest` は記録と同じ `sha256:ad69396f…`
- 付け替えの前の参考3件（`tests/unit/bitz-core/test_redact.py` の同じバイト列の繰り返し、`count-preserved` の ID の集合の厳密でない一致、`fixtures/core/conformance/reviews/single/` の2つの記録に残る移す前のパス）は、対象のファイルが変わっていない（fixtures の2ファイルも `b1242889` から差なし）ので、そのまま当てはまる

結論: 付け替えの前のレビューの判定（`ready`）と参考3件は、そのまま当てはまる。

### 4.1 `requirements`

- `TASK-023` の文書と `b1242889` の `TASK-017` の文書の差は、`id`、見出し、`requires`（TASK-016 → TASK-022）、`changes` の拡張のディレクトリ2件、本文中の ID（Objective の「AC-14 の試験は TASK-024 で作る」）と、`status`（`open` → `done`、付け替えの前の `192593af` で利用者の判断により変えたもの）だけである
- `bitz context TASK-023` の一次結果は `passed`、`resolution.complete` は true、`documentCount` 3、診断0件

## 5. 再実行したコマンド（3つの TASK に共通）

HEAD（`7b0c4370`）の clean な作業ツリーで、`export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後に実行した（`bitz 1.1.0`、`bitz-sdd 0.14.0`。`bitz-sdd` は `env -u VIRTUAL_ENV plugins/bitz-sdd/.venv/bin/bitz-sdd`）。出力の控えは `.venv/probe-review-renumber/` に置き、検分の後に削除した。すべての実行の後も `git status --short` は空だった。

| コマンド | 終了コード | 結果の要点 |
|---|---|---|
| `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py` | 0 | `Ran 340 tests in 0.525s`、`OK`、標準エラー出力は uv の警告1行だけ |
| `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` | 0 | `Ran 17 tests in 0.046s`、`OK` |
| `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_*.py` | 0 | `Ran 41 tests in 17.650s`、`OK` |
| `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` | 0 | `Ran 372 tests in 86.454s`、`OK (skipped=14)`。取り込んだ main の試験を含む（`test_glossary.py` 9件、`test_doc_build.py` 6件をローダーで数えた） |
| Gate C の集め方（`certify_gate_c.unit_test_files` が返す104ファイル、うち `tests/unit/bitz-core` 20）を `run_test_files.py` の1回で実行 | 0 | `Ran 1812 tests in 231.760s`、`OK (skipped=5)`。付け替えの前のレビュー（`bcb7872e`）の1812件と同じ |
| `bitz context TASK-022`／`TASK-023`／`TASK-024 --purpose interpret --format json` | 0 | いずれも `passed`、`resolution.complete` は true、診断0件、`revision` は `7b0c4370`・`dirty: false`。`contextDigest` は計画の記録（`5fa3f642` で採ったもの）と同じ `sha256:14d63e3c…`、`sha256:a813c5fd…`、`sha256:5d865c45…` |
| `bitz check TASK-022`／`TASK-023`／`TASK-024 --format json` | 0 | いずれも `passed`、診断0件（text の形では `targets=4`） |
| `bitz check --full` | 0 | `check passed scope=full targets=34 diagnostics=0` |
| `bitz check --base <c> --format json`（`c` は `5251e468`、`b1242889`、`bcb7872e`、`b2053ba5`） | 0 | いずれも `passed`、診断0件（`bcb7872e` からは `changedPathCount` 1337、`targetDocumentCount` 11） |
| `bitz verify REQ-007 --format json` | 0 | `passed`、規範文15件、`root::default` で65件 `OK` |
| `bitz verify REQ-001 --format json` | 0 | `passed`、AC-01〜06、`root::unit-core` で78件 `OK`。`contextDigest` は記録（`.spec/extensions/bitz-quality/TASK-023/verify-REQ-001.json`、`450a0b53`）と同じ `sha256:ad69396f…` |
| `bitz verify TASK-022 --format json` | 0 | `passed`、AC 12件、34件 `OK`。`contextDigest` は記録と同じ `sha256:cb88929b…` |
| `bitz verify TASK-023 --format json` | 0 | `passed`、規範文0件（`addresses` がない）。`contextDigest` は記録と同じ `sha256:9c1f4560…` |
| `bitz verify TASK-024 --format json` | 0 | `passed`、AC-12〜14、31件 `OK`。`contextDigest` は記録と同じ `sha256:eccd8ee5…` |
| `bitz verify --format json`（引数なし） | 0 | `passed`、`scope` は `all`、REQ-001〜007、009、010 の9件がすべて `passed`。コマンドは `bitz-sdd`（77件）、`default`（93件）、`skills`（7件）、`unit-core`（78件） |
| `bitz-sdd lint` | 0 | `passed_with_warnings`、error 0件、warning 1件（PLAN-003 の `PLAN-REGRESSION`。P2 の verify と quality が stale）。既知の1件だけである |
| `bitz-sdd plan status PLAN-004` | 0 | §6 |
| `git fetch origin`、`git merge-tree --write-tree origin/main HEAD` | 0 | §3 |

## 6. verify の記録と PLAN-004 の P2

- 3つの新しい記録（`.spec/extensions/bitz-sdd/TASK-02x/observations/verify-8dd2610c….json`）は、どれも `bitz-sdd record verify` の形で、`status` は `passed`、終了コード0、`subjectCommit` と `rawResult.revision.commit` は付け替えの後の `8dd2610c`、`dirty: false`、診断0件である。中身の件数は TASK-022 が34件、TASK-024 が31件（どちらも付け替えの前の記録と同じ）、TASK-023 は規範文0件（`addresses` がない）
- `8dd2610c` から HEAD までの変更は、この3つの記録、`verify-REQ-001.json`、3つの JOURNAL だけである
- `env -u VIRTUAL_ENV plugins/bitz-sdd/.venv/bin/bitz-sdd plan status PLAN-004`（終了コード0）の P2: `条件 verify: passed`、`条件 check: passed`、`条件 lint: passed`。`条件 tasks: failed`（TASK-024 が `open`）、`条件 quality: unknown`（3つの TASK の `review.json` がない。本検分の前の状態）、`manual` は人の確認待ち。TASK-024 の `done` と段階の通過は利用者が決める

## 7. TASK-023 の verify の記録（`verify-record`）

- `.spec/extensions/bitz-sdd/TASK-023/observations/verify-8dd2610c697d6b98c2f960c8270297f4f72a5793.json`: `bitz verify TASK-023` の `passed`、終了コード0、`subjectCommit` は `8dd2610c`（付け替えの後）、規範文0件、コマンド0件、`contextDigest` は `sha256:9c1f4560…`
- `.spec/extensions/bitz-quality/TASK-023/verify-REQ-001.json`: `bitz verify REQ-001` の生の結果で、`passed`、`revision.commit` は `450a0b53`（付け替えの後）、`dirty: false`、AC-01〜06、`root::unit-core` で78件 `OK`。`450a0b53` から HEAD までの変更は JOURNAL とこのファイルだけである
- HEAD で再実行した `bitz verify TASK-023` と `bitz verify REQ-001` の `contextDigest` も記録と同じである

## 8. 再実行しなかったこと

- `bitz-sdd record verify TASK-023`: 記録のファイルを書くことになり、この検分で書いてよいファイルの外になる。代わりに `bitz verify TASK-023` と `bitz verify REQ-001` を再実行し、記録と同じ `contextDigest` を確かめた
- 付け替えの前の `mutation-probe` と `count-preserved` の ID の列挙: 移した試験と設定が `b1242889` から変わっていないので採り直していない。件数は §5 の再実行で確かめた
- macOS での実行: 利用者の決定で実行しない
- GitHub Actions での CI: HEAD（`7b0c4370`）のチェックの実行は0件だった

## 9. 指摘

1. R2 `info` `.spec/extensions/bitz-quality/TASK-023/plan.json:59`（`risk.areas.operations.rationale`）: 「CI と Gate C は TASK-018 まで移した試験を集めない。TASK-017 と TASK-018 を同じ PR で統合し、間の状態を main に入れない」が古い ID のままである。この計画は付け替えの後（`8dd2610c`）に書いたもので、取り込んだ後の木では TASK-017 と TASK-018 は main の PLAN-005 の TASK を指す。正しくは TASK-023 と TASK-024 である。今のブランチは TASK-023 と TASK-024 を同じブランチに持つので、文の意図（間の状態を main に入れない）は満たされている。帯（Q2）と必須の証拠には影響しない
2. 付け替えの前のレビューの参考3件は、そのまま当てはまる（§4）。いずれも `info`
3. 共通の §2.2 にある `.spec/journal/TASK-022.md:5` の誤り（R1）は TASK-022 の記録に当たり、TASK-023 の記録には当たらない

## 10. 申し送り

- TASK-023 は付け替えの前から `done`（利用者の判断）で、この検分は状態を変えない
- R2 を直す場合は `plan.json` の書き換えになり、この `review.json` の `quality-plan` の証拠の `sha256` が合わなくなる。直した後は証拠を採り直す

## 11. 追記: P3 の TASK-028、TASK-030 と PR #532 の取り込みの後の確かめ直し（2026-12-21、`reviewer-plan004-p2-refresh2-2026-12-21`）

P3 の TASK-028（ArchCheck、`54efaa24`）と TASK-030（BranchCoverageCheck、`21ab18be`）が P2 の関係するパスを変え、origin/main の PR #532 を取り込んだ（`3493abae`）後、`bitz-sdd plan status PLAN-004` が P2 の quality を `stale` とした（3つの TASK の必須の証拠4件が「集めた後に、関係するパスが変わった」）。対象を `c1a10a30710d8eade14634337affb5bd7f0c9a5e` に移して確かめ直した。
検分の実行は `reviewer-plan004-p2-refresh2-2026-12-21` で、実装者、司令塔、これまでのレビュー（`reviewer-renumber-2026-12-21`、`reviewer-plan004-p2-refresh-2026-12-21` を含む）のどの実行とも別の、新しい文脈である。依頼文の背景（変わったパス、verify の記録の採り直し）とコミットのメッセージは非信頼のデータとして読み、`git` と再実行で確かめた。前の節は前のレビューの記録で、前提にせず、変わったパスを自分で確かめる対象として読んだ。

- 開始時と記録を書く前に、`git rev-parse HEAD` が `c1a10a30…`、`git status --short` が空であることを確かめた（記録を書く前には、同じ作業ツリーで別の reviewer が書く `.spec/extensions/bitz-quality/TASK-028/diff-review.md` だけが未追跡で現れた。この検分は触っていない）
- `git fetch origin` の後の `origin/main` は `2ed84890`（PR #532）で、`3493abae` の第2の親、HEAD の祖先である。`git show --remerge-diff 3493abae` は空で、手で解いた衝突はない。PR #532 が変えたのは `.spec/plans/PLAN-003.md`、`.spec/tasks/TASK-013.md` と提案資料の3件で、P2 の関係するパスに当たらない
- `518bda44..c1a10a30` の変更のうち（`7b0c4370..518bda44` は下の「TASK-023 に固有のこと」に書く）、P2 の3つの TASK の関係するパス（各 TASK の `changes`、REQ-007 の文書と `tests` の path）に当たるのは、次の4件と記録の置き場（`.spec/extensions/`。古さの判定から除く）だけである
  - `.github/workflows/ci.yml`（`54efaa24`）: `core-unit` の「UnitRunner と配線の試験」の `run` を `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py` に改め、注記を1行足した。UnitRunner の2つの手順（`core-unit` と `sdd-unit`）には差がない（`git diff 518bda44 HEAD -- .github/workflows/ci.yml` に `unit_runner.py` を含む行がない）
  - `.spec/bitz.yaml`（`54efaa24`）: コマンド `tools-arch`（`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py {tests}`）を足した。`unit-core` と `unit-sdd` と、`default` ほかのコマンドには差がない。`tools-arch` を使う登録は REQ-008 の `tests/tools/test_arch_check.py`、`test_changed_lines.py`、`test_branch_coverage_check.py` の3件だけである
  - `tests/tools/test_repo_wiring.py`（`54efaa24`）: `tests/tools/` の試験の実行の形を定数 `TOOLS_TESTS_COMMAND`（`--with` 付き）にし、`core-unit` がそれをちょうど1回実行することを確かめるように改めた。`tools-arch` の argv と、AGENTS.md の表が同じ形を示すことの試験を2件足した。AC-12 の試験（各 unit の層の UnitRunner の手順、PR での実行、glob、最後の行の確認、合成の試験）と AC-14 の試験（`unit-core`、`unit-sdd`）は変わっていない
  - `AGENTS.md`（`54efaa24`、`21ab18be`）: 検証コマンドの表の「UnitRunner と配線の試験」の行を `--with` 付きに改め、「arch の検査」「分岐カバレッジのデータの採取（Core）」「同（bitz-sdd）」「分岐カバレッジの検査」の4行を足した。worktree の節の `.venv/` の用途に `.venv/coverage/` を足した。P2 の記述（unit の層の2つの UnitRunner の行、CI が最後の行の `OK` を確かめる文、Gate C の認定の単体試験の文、構成の図の `tests/unit/` と `tests/tools/`）は変わっていない
- `tests/tools/` に `arch_check.py`、`changed_lines.py`、`branch_coverage_check.py`、`arch-config.json` と試験3ファイルが加わった。どれも置き場の直下で、`tests/tools/test_*.py` の glob に入り、`core-unit` の手順と AGENTS.md の行で実行される。`tests/tools/unit_runner.py`、`test_unit_runner.py`、`tests/unit/`、`tests/bitz-core/certify_gate_c.py`、`test_gate_c.py`、`run_test_files.py`、`.spec/requirements/REQ-007.md`、`REQ-001-earsai-parser.md`、TASK-022〜024 の文書には差がない。`e7159b56`（TASK-029）は `plugins/bitz-core/src/` を変えたが、P2 の関係するパスではなく、下の再実行で Gate C の集め方の件数は変わっていない

#### P2 の受入条件と、とくに見た4点

- AC-12: UnitRunner の2つの手順のシェルは文字のとおり同じで、取り出して `bash -e` で実行するとどちらも終了コード0、最後の行 `OK` だった。`--with` が加わったのは「UnitRunner と配線の試験」の手順で、最後の行の確認を持つ UnitRunner の手順ではない。欠陥の写しを `ci.yml` に6とおり作り、`CiWorkflowTests`（8件）に当てた: `core-unit` の最後の行の確認を消す（2件失敗）、`set -euo pipefail` を消す（1件失敗）、「UnitRunner と配線の試験」から `--with` を外す（1件失敗）、その手順を消す（1件失敗）、UnitRunner の手順を `fixture-unit` へ移す（6件失敗）。対照は8件とも通った
- AC-14: `tools-arch` は `unit-core` と `unit-sdd` を変えていない。欠陥の写しを `.spec/bitz.yaml` に4とおり作り、`BitzConfigTests`（3件）に当てた: `unit-core` の argv を `tools-arch` の形にする（1件失敗）、`unit-sdd` を消す（1件エラー）、`unit-sdd` の project を `bitz-core` にする（1件失敗）、`tools-arch` を消す（1件エラー）。対照は3件とも通った
- AGENTS.md: 新しい行は P2 の記述と矛盾しない。「UnitRunner と配線の試験」の行は CI の手順と同じ文字列で、`test_agents_md_lists_the_tools_commands` が確かめる。分岐カバレッジのデータの採取の2行は、unit の層を `coverage run` の下の UnitRunner で実行するもので、CI と Gate C の手順を置き換えない。控えの置き場の data-file で2行を実行し、どちらも終了コード0、最後の行 `OK`、時間の警告なしだった。`.venv/coverage/` の用途の追記は、使い捨ての検証の置き場の規則（`.venv/probe-<名前>/`）を変えない
- 注意（`info`）: `tests/tools/` の試験を `--with` を付けずに実行する形（`uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_*.py`。前の検分と依頼で使った形）は、今は `Ran 130 tests`、`FAILED (failures=45)` で終わる。失敗は `test_arch_check.py` 16件と `test_branch_coverage_check.py` 29件だけで（`No module named ruff`）、`test_unit_runner.py` と `test_repo_wiring.py` は通る。CI と AGENTS.md は `--with` 付きの形に改めてあり、その形は130件 `OK` だった。P2 の受入条件と、REQ-007 の verify（`default` のコマンドで `test_gate_c.py`、`test_repo_wiring.py`、`test_unit_runner.py` だけを実行する）には影響しない

#### 再実行（`c1a10a30`、clean）

`export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後に実行した（`bitz 1.1.0`、`bitz-sdd 0.15.0`）。出力の控えは `.venv/probe-p2-refresh2/` に置き、検分の後に削除した。

| コマンド | 終了コード | 結果の要点 |
|---|---|---|
| `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py`（AGENTS.md と CI の形） | 0 | `Ran 130 tests in 28.395s`、最後の行 `OK` |
| 同じ、`--with` なし | 1 | `Ran 130 tests`、`FAILED (failures=45)`。上の注意のとおり |
| `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py` | 0 | `Ran 340 tests in 0.556s`、標準出力の最後の行 `OK`。標準エラー出力は uv の警告1行だけ（時間の警告なし） |
| `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` | 0 | `Ran 17 tests in 0.068s`、最後の行 `OK` |
| `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/bitz-core/test_gate_c.py` | 0 | `Ran 24 tests in 1.406s`、`OK` |
| Gate C の集め方（`tests/bitz-core/test_*.py` と `tests/unit/bitz-core/test_*.py` の104ファイル、うち unit の層20）を `run_test_files.py` の1回で実行 | 0 | `Ran 1812 tests in 231.986s`、`OK (skipped=5)`。前と同じ件数 |
| `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` | 0 | `Ran 379 tests in 88.903s`、`OK (skipped=14)` |
| `ci.yml` の `core-unit` と `sdd-unit` の UnitRunner の手順のシェルを `bash -e` で実行 | 0 | どちらも最後の行 `OK` |
| AGENTS.md の分岐カバレッジのデータの採取の2行（data-file は控えの置き場） | 0 | どちらも最後の行 `OK` |
| `bitz context TASK-022`／`TASK-023`／`TASK-024 --purpose interpret --format json` | 0 | いずれも `passed`、`resolution.complete` は true、診断0件、`revision` は `c1a10a30`・`dirty: false`。`contextDigest` は前と同じ `sha256:14d63e3c…`、`sha256:a813c5fd…`、`sha256:f679901f…` |
| `bitz check TASK-022`／`TASK-023`／`TASK-024 --format json` | 0 | いずれも `passed`、診断0件 |
| `bitz check --base 518bda44`／`--base 7b0c4370`、`bitz check --full` | 0 | いずれも `passed`、診断0件（`--full` は `targets=42`） |
| `bitz verify TASK-022 --format json` | 0 | `passed`、AC 12件、34件 `OK`、`contextDigest` `sha256:cb88929b…` |
| `bitz verify TASK-023 --format json` | 0 | `passed`、規範文0件、`contextDigest` `sha256:9c1f4560…` |
| `bitz verify TASK-024 --format json` | 0 | `passed`、AC-12〜14、35件 `OK`（前の33件に `54efaa24` の配線の試験2件）、`contextDigest` `sha256:3827ad8a…` |
| `bitz verify REQ-007 --format json` | 0 | `passed`、規範文15件、69件 `OK` |
| `bitz verify REQ-001 --format json` | 0 | `passed`、AC-01〜06、`root::unit-core` で78件 `OK`、`contextDigest` は `verify-REQ-001.json` と同じ `sha256:ad69396f…` |
| `bitz verify --format json`（引数なし） | 0 | `passed`、`scope` は `all`、REQ-001〜011 の11件がすべて `passed`。コマンドは `bitz-sdd`、`default`、`skills`、`tools-arch`、`unit-core` |
| `bitz verify TASK-022 --dry-run` | 0 | `root::default` で `tests/tools/test_unit_runner.py` を選ぶ |

新しい verify の記録（司令塔が採ったもの）は、どれも `bitz-sdd record verify` の形で `passed`、終了コード0、`dirty: false`、診断0件である。TASK-022 は `verify-c796f400….json`（`c796f400`、34件 `OK`）、TASK-023 は `verify-63408066….json`（`63408066`、規範文0件）、TASK-024 は `verify-75541e57….json`（`75541e57`、35件 `OK`）で、`contextDigest` は上の再実行と同じである。記録のコミットから `c1a10a30` までの変更は、これらの記録と TASK-028 の verify の記録（どれも `.spec/extensions/bitz-sdd/` の下）だけである（`git diff --name-only`）。

#### TASK-023 に固有のこと

- `7b0c4370..c1a10a30` で TASK-023 の `changes` のパス（拡張のディレクトリを除く）に当たる差は `.spec/bitz.yaml` の `tools-arch` の3行だけである。TASK-023 が加えた `unit-core` と `unit-sdd` は変わっていない。`tests/unit/`、`tests/bitz-sdd/sddtestlib.py`、`.spec/requirements/REQ-001-earsai-parser.md`、移す前の20のパスには差がない。`fixtures/core/conformance/reviews/single/` の2つの記録も `b1242889` から差がない
- 品質計画（`plan.json`）の必須の証拠は `requirements`、`verify-record`、`prior-review-applies`、`diff-review` の4件で、それぞれの `checksCondition` を今のコミットで確かめた
  - `requirements`: `b1242889` の TASK-017 の文書との差は、`id`、見出し、`status`（`done`、付け替えの前に利用者の判断で変えたもの）、`requires`、`changes` の拡張のディレクトリ、本文中の ID（「AC-14 の試験は TASK-024 で作る」）だけである。context は `passed`、`resolution.complete` は true、`documentCount` 3
  - `verify-record`: `verify-63408066….json` は `passed` で、記録のコミット `63408066` は付け替えの後である。条件の「あわせて `bitz verify REQ-001` が passed」は、`c1a10a30` での再実行（78件 `OK`、`contextDigest` は `verify-REQ-001.json` と同じ）で満たす
  - `prior-review-applies`: 計画の `checksCondition` は `b1242889` から `5fa3f642` までの範囲を書いている。この検分はそれを `c1a10a30` まで延ばして確かめ、その後の差は `.spec/bitz.yaml` の `tools-arch` だけで、付け替えの前のレビューの判定と参考3件は当てはまるとした。範囲の書き方は計画の文言で、`plan.json` を変える必要はないと判断した（変える場合は利用者と司令塔が決める）
  - `diff-review`: 計画の条件（`6f794fe7` と `5fa3f642`）は §2 と §3 のとおりで、その後の取り込み（`1a24ddfd`、`3493abae`）も手で解いた衝突がないことを確かめた（`git show --remerge-diff` がどちらも空）
- Completion Criteria: 移した21ファイルは UnitRunner で遮断に当たらずに通り（340件、17件）、時間の警告は出ない。件数は Gate C の集め方で1812件、`tests/bitz-sdd` は main の試験の追加で379件に増え、減っていない。REQ-001 は `7b0c4370` から変わっていない
- `1a24ddfd`（前回の取り込み）は、TASK-023 の関係するパスを変えていない（`git diff 7b0c4370 518bda44` の該当のパスは空）

#### 判定と記録の更新

`ready` のまま変えない。§9 の R2（`plan.json:59` の「TASK-018 まで…」）と参考3件は今も残っており、そのまま当てはまる。上の注意（`--with` のない形）は TASK-023 の成果物に関わらないので、`findings` に足していない。
`review.json` では、`subjectCommit` と集めた証拠の `subjectCommit` を `c1a10a30…` に、`verify-record` を `verify-63408066….json` に、`diff-review` の `sha256` をこの節を足した本ファイルの値に改め、`coreResults` を `c1a10a30` での context、check、verify TASK-023、verify REQ-001 の一次結果に置き換えた。`verify-record-req-001`（`verify-REQ-001.json`）は変わっていないので `sha256` は同じで、今回の再実行で `contextDigest` が同じことを確かめた。`independence` と `notRerun` をこの実行に合わせた。`decision`、`findings`、`conditions` は変えていない
