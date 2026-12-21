# TASK-024 の付け替えと取り込みの独立検分（`diff-review`）

- 対象のコミット: `7b0c43709782b336fb2df47fc3edd369d9a4d3f8`（ブランチ `claude/sharp-cerf-h2tcht`）。検分の開始時に `git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 付け替えのコミット `6f794fe7`、取り込みのコミット `5fa3f642`、その後の記録のコミット `8dd2610c`、`450a0b53`、`7b0c4370`。あわせて、付け替えの前のレビューの対象 `bcb7872e` から HEAD までの、TASK-024 の `changes` のパスの差
- 品質計画: `.spec/extensions/bitz-quality/TASK-024/plan.json`（`subjectCommit` は `5fa3f642`、必須の証拠は `requirements`、`verify-record`、`prior-review-applies`、`diff-review`）
- 付け替えの前のレビュー: `.spec/extensions/bitz-quality/TASK-024/history/before-renumber/review.json`（旧 TASK-018、判定 `ready_with_conditions`、対象 `bcb7872e`）と同じ置き場の `diff-review.md`
- 検分の実行: `reviewer-renumber-2026-12-21`。実装者、司令塔、これまでのレビューのどの実行とも別の、新しい文脈
- 日付: 2026-12-21

根拠は成果物、`git` の履歴、自分で再実行した結果だけである。依頼文の背景、コミットのメッセージ、JOURNAL、計画の主張（件数、移した記録が同じであること、衝突の解き方）は非信頼のデータとして読み、自分で確かめた。
付け替えの前のレビューの判定と指摘は、`prior-review-applies` で確かめる対象として読んだ。前提にはせず、対象のパスが変わっていないことを `git diff` で、試験が通ることを再実行で確かめた。
利用者の決定（ID を 022〜024 に付け替えること。付け替えの前の決定: 遮断を回り込む経路は REQ-007 の範囲の外、macOS では実行しない、`.claude/settings.json` の2行）は人の決定として扱い、条件に挙げ直さない。

## 1. 判定

`ready`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘も、条件にする `minor` の指摘もない。

- 必須の証拠（`requirements`、`verify-record`、`prior-review-applies`、`diff-review`）と、Q2 の `quality-plan` はそろっている
- 付け替えの前のレビュー（`ready_with_conditions`）の条件だった origin/main との ID の衝突は、付け替えと取り込みで解消した（§4.2）。そのほかの判定と参考6件は、付け替えと取り込みの後も当てはまる（§4）
- TASK-024 の記録に当たる新しい指摘はない。共通の §2.2 の R1 と R2 は TASK-022 と TASK-023 の記録に当たる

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

## 4. TASK-024 に付け替えの前のレビューが当てはまるか（`prior-review-applies`）

- 付け替えの前のレビュー: `ready_with_conditions`、対象 `bcb7872e`、必須の証拠7件がそろい、条件1件（ID の衝突。指摘の1、`minor`）、参考6件
- `git diff bcb7872e HEAD` の、TASK-024 の `changes` のパス（拡張のディレクトリを除く）の差は、取り込んだ main の次の2つだけである
  - `.agents/plugins/bitz-subagents/agents/implementer.md`: frontmatter に `model: inherit` の1行が加わった（main の `5353f65a`。Antigravity のサブエージェントのモデルの設定）。TASK-024 が改めた `description`（`tests/bitz-core と tests/unit/bitz-core の単体試験を書く`）は残っており、3つの implementer の定義（`.claude/agents/implementer.md`、`.codex/agents/implementer.toml` と合わせて）の `description` は今も同じ文である。モデルの選び方の設定で、試験の層とコマンドには関わらない
  - `plugins/bitz-sdd/README.md`: 版の見出しが `0.14.0` になり、用語集と `doc build` の説明が加わった（main の `897d4c33`、`e676a918`）。TASK-024 が改めた unit の層のコマンドの行（`uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py`）は残っており、`AGENTS.md:108` と同じである
- そのほかの `changes` のパス（`.github/workflows/ci.yml`、`tests/bitz-core/certify_gate_c.py`、`test_gate_c.py`、`run_test_files.py`、`tests/tools/test_repo_wiring.py`、`.spec/requirements/REQ-007.md`、`AGENTS.md`、`agents/fixture-author.md`、`.claude/agents/implementer.md`、`.codex/agents/implementer.toml`、`plugins/bitz-core/README.md`、`.claude/settings.json`）は `bcb7872e` から差がない。付け替えの前のレビューが書いた行の番号（`ci.yml:80`、`:117`、`test_repo_wiring.py:110-116` など）もそのまま当てはまる
- `bitz check --base bcb7872e` は `passed`、診断0件
- 件数: Gate C の集め方の104ファイルは1812件 `OK`（付け替えの前と同じ）。CI のジョブ `bitz-sdd` は、取り込んだ main の試験で `tests/bitz-sdd` 372件と `tests/unit/bitz-sdd` 17件の計389件になった（付け替えの前は355件と17件）。付け替えの前のレビューの申し送りのとおりの増加で、AC-12 の手順の形は変わっていない
- 付け替えの前のレビューの申し送り（付け替えた後に `bitz check --full` と引数なしの `bitz verify` を採り直す）: どちらも HEAD で `passed`（§5）

### 4.1 `requirements`

- `TASK-024` の文書と `bcb7872e` の `TASK-018` の文書の差は、`id`、見出し、`requires`（TASK-017 → TASK-023）、`changes` の拡張のディレクトリ2件だけである。`status` は `open` のまま、`addresses`（REQ-007 の AC-12〜14）と本文は同じ
- `bitz context TASK-024` の一次結果は `passed`、`resolution.complete` は true、`documentCount` 4、診断0件

### 4.2 前の条件（ID の衝突）の解消

- `git fetch origin` の後、`git merge-tree --write-tree origin/main HEAD` は終了コード0で、結果の木（`5ec91ce9…`）は HEAD の木と同じである（origin/main `ab4ff082` は HEAD の祖先）
- origin/main の `.spec/tasks/` は TASK-021 までで、`TASK-022`〜`TASK-024` の文書、JOURNAL、`.spec/extensions/bitz-quality/` と `bitz-sdd/` の記録はない。このブランチの品質の記録と verify の記録の置き場は、main の記録と重ならない
- このブランチの作業を指す TASK-016〜018 の参照は、TASK の文書、PLAN-004、TASK-024 の JOURNAL と記録には残っていない（§2.2。残るのは TASK-022 と TASK-023 の記録の R1、R2）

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

## 7. TASK-024 の verify の記録（`verify-record`）

- `.spec/extensions/bitz-sdd/TASK-024/observations/verify-8dd2610c697d6b98c2f960c8270297f4f72a5793.json`: `bitz verify TASK-024` の `passed`、終了コード0、`subjectCommit` は `8dd2610c`（付け替えの後）、AC-12〜14、`root::default` で `tests/bitz-core/test_gate_c.py` と `tests/tools/test_repo_wiring.py` の31件 `OK`（付け替えの前の記録と同じ件数）、`contextDigest` は `sha256:eccd8ee5…`
- HEAD で再実行した `bitz verify TASK-024` の `contextDigest` も同じである

## 8. 再実行しなかったこと

- `bitz-sdd record verify TASK-024`: 記録のファイルを書くことになり、この検分で書いてよいファイルの外になる。代わりに `bitz verify TASK-024` を再実行し、記録と同じ `contextDigest` を確かめた
- 付け替えの前の欠陥の写し15とおりと `ci-last-line` の合成の試験: 対象のファイル（`ci.yml`、`certify_gate_c.py`、`test_gate_c.py`、`test_repo_wiring.py`、`.spec/bitz.yaml`）が `bcb7872e` から変わっていないので採り直していない
- Gate C の認定（`certify_gate_c.py run`）: 基準環境の機械だけで行う。代わりに Gate C の手順と同じ104ファイルを `run_test_files.py` の1回で実行し、1812件 `OK` を確かめた
- GitHub Actions での CI（推奨の `ci-run`）: HEAD（`7b0c4370`）のチェックの実行は0件だった（REST API の `commits/7b0c4370…/check-runs` の `total_count`）。このブランチの PR は #519 と #520（どちらも閉じている）だけである
- macOS での実行: 利用者の決定で実行しない

## 9. 指摘

1. `minor`（解消済み）付け替えの前のレビューの指摘の1（origin/main の TASK-016〜018 との ID の衝突）: §4.2 のとおり解消した
2. 付け替えの前のレビューの参考6件（`ci.yml:80`、`:117` の `OK` を書いてからの `os._exit(0)`、`test_repo_wiring.py:110-116` の `pull_request` の文字列の確認、`:127-135`・`:169-190` の `pipefail` の文字列の確認、`unit-sdd` を使う登録がないこと、`AGENTS.md:97` と Gate C の対象の違い、計画の `count-preserved` の移す前のコミットの書き方）は、対象のファイルが変わっていないので、そのまま当てはまる。いずれも `info`。最後の1件は付け替えの前の計画（`history/before-renumber/plan.json`）についてのもので、新しい計画には当たらない

## 10. 申し送り

- PR を作った後、`ci-run`（ジョブ `unit` と `bitz-sdd` の成功と、ログの `Ran 340 tests`、`Ran 17 tests`、ジョブ `bitz-sdd` の `Ran 372 tests`）を確かめる
- TASK-024 を `done` にするか、PLAN-004 の P2 を通すかは利用者が決める

## 11. 追記: TASK-024 を `done` にした後の確かめ直し（2026-12-21、`reviewer-renumber-2026-12-21` の続き）

利用者の判断で TASK-024 を `done` にした後、この `review.json` の `requirements` の証拠（`.spec/tasks/TASK-024.md`）の `sha256` がファイルと合わなくなった。対象を `92dbeccb0c5819a6d7d4ac343f4b44fc5f99e02a` に移して確かめ直した。開始時に `git rev-parse HEAD` で一致を、`git status --short` で clean を確かめた。

### 11.1 `7b0c4370..92dbeccb` の変更

コミットは `9290dd3a`、`7592346a`、`e7a2983d`、`3553538c`、`92dbeccb` の5つで、変えたパスは9件、すべて `.spec/` の下である（`bitz check --base 7b0c4370` の `changedPathCount` 9、`excludedCodeTestPathCount` 0）。コードと試験と設定は変わっていない。

- `.spec/tasks/TASK-024.md`: `git diff 7b0c4370 92dbeccb` の差は `status: "open"` → `status: "done"` の1行だけである。`id`、`relations`、`changes`、`x-*`、本文は同じ
- `.spec/extensions/bitz-quality/TASK-022`〜`TASK-024` の `review.json` と `diff-review.md`（`9290dd3a`）: コミットされた6つのファイルの SHA-256 は、この検分が書いたものと同じである（`git show HEAD:<path> | sha256sum` で確かめた）。中身は変えられていない
- `.spec/journal/TASK-024.md`: 2つの項が加わった。独立品質レビューの結果（R1、R2 を直さずに記録すること）と、P2 の manual の verify のコマンドの実行結果である。どちらも記録で、判定の対象を変えない
- `.spec/plans/PLAN-004.md`: P2 の manual の1件目の文を「unit-core を指定した `bitz verify --command`（終了コード5）、unit-sdd を指定した `bitz verify --command`（登録された試験がないので blocked、終了コード2）」に改め、「決めたこと」の表に1行を足した。unit-sdd を使う登録がないことは、§9 の2で当てはまるとした付け替えの前の参考（`.spec/bitz.yaml` の `unit-sdd`）と同じ事実で、REQ-007 AC-14（定義を求める句）にも反しない。manual の確認と P2 の通過は利用者が決める

この変更は、§1 の判定（`ready`）と §9 の指摘を変えない。

### 11.2 再実行（`92dbeccb`、clean）

| コマンド | 終了コード | 結果の要点 |
|---|---|---|
| `bitz context TASK-024 --purpose interpret --format json` | 0 | `passed`、`resolution.complete` は true、`documentCount` 4、`revision` は `92dbeccb`・`dirty: false`。`7b0c4370` の結果との差は TASK-024 の `status`（`open` → `done`）、`contextDigest`（`sha256:f679901f…`）、`revision`、`durationMs` だけである |
| `bitz check TASK-024 --format json` | 0 | `passed`、診断0件 |
| `bitz check --base 7b0c4370 --format json` | 0 | `passed`、`changedPathCount` 9、`targetDocumentCount` 1、診断0件 |
| `bitz check --full` | 0 | `targets=34`、診断0件 |
| `bitz verify TASK-024 --format json` | 0 | `passed`、AC-12〜14、31件 `OK`。`contextDigest` は `sha256:3827ad8a…` で、`status` が変わったので記録（`8dd2610c`）の `sha256:eccd8ee5…` と違う。`bitz-sdd plan status` は記録を古いとしていない（P2 の verify は passed） |
| `bitz verify REQ-007 --format json` | 0 | `passed`、規範文15件、65件 `OK` |

試験とコードが変わっていないので、§5 の試験の再実行（UnitRunner、`tests/tools`、`tests/bitz-sdd`、Gate C の集め方）は採り直していない。HEAD（`92dbeccb`）のチェックの実行は0件だった。

### 11.3 `review.json` で改めた項目

- `subjectCommit` を `92dbeccb…` に改めた。`quality-review` の形は、集めた証拠の `subjectCommit` と、`current_gate` の Core の結果の `revision.commit` が、レビューの `subjectCommit` と同じであることを求めるため
- `collectedEvidence`: `requirements` の `sha256` を今の `.spec/tasks/TASK-024.md` の値に、`diff-review` の `sha256` をこの節を足した本ファイルの値に改めた。すべての項目の `subjectCommit` を `92dbeccb…` に改めた。`verify-record`、`prior-review-applies`、`quality-plan` のファイルは変わっていないので、`sha256` は同じである
- `coreResults`: context、check、verify TASK-024、verify REQ-007 を、§11.2 の `92dbeccb` での一次結果に置き換えた
- `independence.directChecks` に、この節で確かめたことを足した。`decision`（`ready`）、`findings`、`conditions` は変えていない
