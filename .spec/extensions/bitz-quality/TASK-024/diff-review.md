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

## 12. 追記: origin/main の取り込み（`1a24ddfd`）の後の確かめ直し（2026-12-21、`reviewer-plan004-p2-refresh-2026-12-21`）

origin/main の取り込み（マージコミット `1a24ddfd`）で TASK-024 の `changes` のパスが変わり、`bitz-sdd plan status PLAN-004` が P2 の quality を `stale` とした（必須の証拠4件が「集めた後に、関係するパスが変わった」）。対象を `518bda441b6036fda38536253d955591ed60aa7e` に移して確かめ直した。
検分の実行は `reviewer-plan004-p2-refresh-2026-12-21` で、実装者、司令塔、これまでのレビューのどの実行とも別の、新しい文脈である。依頼文の背景とコミットのメッセージは非信頼のデータとして読み、`git` と再実行で確かめた。§1〜§11 は前のレビューの記録で、前提にせず、変わったパスを自分で確かめる対象として読んだ。

- 開始時に `git rev-parse HEAD` が `518bda44…`、`git status --short` が空であることを確かめた
- 検分の途中で、司令塔のコミット `caff6d42` と `870af356` で HEAD が `870af356` に進んだ。変えたパスは `.spec/tasks/TASK-028.md`〜`TASK-031.md`、`.spec/plans/PLAN-004.md`、`.spec/journal/TASK-028.md`、`.spec/extensions/bitz-quality/TASK-028/` の2件の計8件で、TASK-024 の関係するパスに当たらない。コードと試験と CI の定義は変わっていない。`bitz verify` は、`518bda44` の detached な worktree（`.worktrees/p2-refresh-518`。clean なまま解除した）で実行した

### 12.1 `92dbeccb..518bda44` の変更

- 範囲のコミット: このブランチの記録のコミット `f69a2782`、PR #530 の統合を含む origin/main、取り込み `1a24ddfd`（親は `f1ede5c8` と origin/main の `476ea154`）、verify の記録の `518bda44`。`git fetch origin` の後の `origin/main` は `476ea154` で、HEAD の祖先である。`git show --remerge-diff 1a24ddfd` は空で、手で解いた衝突はない
- TASK-024 の関係するパス（`changes` と REQ-007 の文書と `tests` の path）の差は、次の3件と記録の置き場（`.spec/extensions/`。古さの判定から除く）だけである。`tests/bitz-core/certify_gate_c.py`、`test_gate_c.py`、`run_test_files.py`、`.spec/requirements/REQ-007.md`、`.spec/tasks/TASK-024.md`、`AGENTS.md`、`agents/fixture-author.md`、3つの implementer の定義、`plugins/bitz-core/README.md`、`.claude/settings.json`、`.spec/bitz.yaml`、`tests/unit/`、`tests/tools/unit_runner.py` には差がない
  - `.github/workflows/ci.yml`（main の `476ea154`、CI の並列化）: ジョブ `unit` を、`core-unit`（UnitRunner の手順、`run_test_files.py`、`tests/tools/` の試験、Core 1.1 の3つの適合試験）と `fixture-unit`（`fixtures/run_fixture_tests.py`）に分け、`unit` を両方の `needs` と `if: always()` で結果を確かめる集約のジョブにした。ジョブ `bitz-sdd` も、`sdd-unit`（UnitRunner の手順、`validate_fixtures.py`、`tests/bitz-sdd` の単体試験）、`sdd-acceptance`、`sdd-acceptance-seed` と、集約の `bitz-sdd` に分けた。UnitRunner の2つの手順の `run` のシェル（`set -euo pipefail`、`| tee`、`tail -n 1`、`OK*)` の確認）は、置かれたジョブが変わっただけで、文字のとおり同じである。`core-unit` は `if` を持たず、`sdd-unit` の `if` は前と同じ `pull_request` と `push` の条件である
  - `tests/tools/test_repo_wiring.py`（同じ `476ea154`）: `UNIT_LAYERS` のジョブの名前を `core-unit` と `sdd-unit` に改め、`tests/tools/` の試験を実行するジョブを `core-unit` として確かめるように改名し、集約の `needs` と、fixture のコマンドが別のジョブで1回ずつ実行されることの試験を2件足した。AC-12 の試験（各 unit の層をちょうど1回、正しい `--project` の UnitRunner で実行する、PR で実行される、glob が全ファイルに届く、最後の行の確認の文字、合成の試験での成功と失敗と `os._exit(0)`）と AC-14 の試験は、残っており、新しいジョブの名前に当てている
  - `plugins/bitz-sdd/README.md`（main の `f99ae3cf`）: 版が `0.15.0` になり、doc build の複合ワークスペースの説明が加わった。TASK-024 が改めた unit の層のコマンドの行（`:95`）は残っており、`AGENTS.md:108` と同じである
- main は、自分の TASK-022〜024（PLAN-007、doc build）をこのブランチとの衝突のために `1660ea3a` で TASK-025〜027 に付け替えていた（`f99ae3cf` が `.spec/extensions/bitz-quality/TASK-024/` に書いた計画は、`TASK-027/history/before-renumber/` へ移っている）。HEAD の `.spec/extensions/bitz-quality/TASK-024/` は、このブランチの `f69a2782` と同じで（`git diff --stat f69a2782 518bda44` は `bitz-sdd/TASK-024` の新しい verify の記録1件だけ）、`id: TASK-024` の文書は `.spec/tasks/TASK-024.md` の1つだけである
- 新しい verify の記録 `.spec/extensions/bitz-sdd/TASK-024/observations/verify-1a24ddfdd5805f9aee9d83a7330b34cbc5274b8e.json`: `passed`、終了コード0、`subjectCommit` と `revision.commit` は `1a24ddfd`・`dirty: false`、AC-12〜14、`test_gate_c.py` と `test_repo_wiring.py` の33件 `OK`（前の31件に配線の試験2件）、`contextDigest` は `92dbeccb` で採ったものと同じ `sha256:3827ad8a…`。`1a24ddfd..518bda44` の変更は記録の2件だけである

### 12.2 受入条件（AC-12〜14）への影響

- AC-12: `ci.yml` の `core-unit` が `tests/unit/bitz-core/test_*.py` を、`sdd-unit` が `tests/unit/bitz-sdd/test_*.py` を、それぞれ正しい `--project` の UnitRunner で1回ずつ実行し、最後の行が `OK` で始まることを確かめる。満たしている。2つの手順のシェルを取り出し、そのまま `bash -e` で実行して、どちらも最後の行 `OK`、終了コード0であることを確かめた。`test_repo_wiring.py` の合成の試験（`os._exit(0)` で失敗すること）も通った
- 欠陥の写しを5とおり作り、`test_repo_wiring.py` の `CiWorkflowTests`（8件）を当てた（`CI_WORKFLOW` だけを差し替え、控えの置き場で実行）。UnitRunner の手順を `core-unit` から `fixture-unit` へ移す（6件失敗）、`core-unit` に `if: github.event_name == 'push'` を付ける（1件失敗）、集約の `unit` の `needs` から `core-unit` を外す（1件失敗）、`sdd-unit` の手順から最後の行の確認を消す（2件失敗）、`sdd-unit` の glob を `test_a*.py` に狭める（6件失敗）。どれも検出された。書き換えない写し（対照）は8件とも通った
- AC-13: `certify_gate_c.py` と `test_gate_c.py` は変わっていない。`UNIT_TEST_DIRECTORIES` は `tests/bitz-core` と `tests/unit/bitz-core` のままで、104ファイルを1回で実行して1812件 `OK`（前と同じ）。`test_gate_c.py` は24件 `OK`
- AC-14: `.spec/bitz.yaml` の `unit-core` と `unit-sdd` は変わっていない。`BitzConfigTests` は通った
- 参考（`info`）: 集約のジョブ `unit` と `bitz-sdd` の手順（`test "${{ needs.<ジョブ>.result }}" = success`）は、`test_repo_wiring.py` が確かめていない。`needs` の並びは確かめるので、`core-unit` を外す写しは検出されたが、確認の行を消すか `true` に替える写しは検出されない。main の CI の並列化が足した形で、REQ-007 の AC-12（unit の層を UnitRunner で実行すること）の範囲の外である。ブランチの保護が求めるチェックの名前（`unit` と `bitz-sdd` の `name`）が同じであることは、GitHub の設定を見ておらず、確かめていない

### 12.3 再実行（`518bda44`。試験は、コードと試験の同じ `870af356` を含む）

`export PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"` の後に実行した（`bitz 1.1.0`、`bitz-sdd 0.15.0`）。出力の控えは `.venv/probe-p2-refresh/` に置き、検分の後に削除した。

| コマンド | 終了コード | 結果の要点 |
|---|---|---|
| `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_*.py` | 0 | `Ran 43 tests in 17.661s`、最後の行 `OK` |
| `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py` | 0 | `Ran 340 tests in 0.556s`、標準出力の最後の行 `OK` |
| `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` | 0 | `Ran 17 tests in 0.072s`、最後の行 `OK` |
| `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/bitz-core/test_gate_c.py` | 0 | `Ran 24 tests in 1.302s`、`OK` |
| Gate C の集め方の104ファイルを `run_test_files.py` の1回で実行 | 0 | `Ran 1812 tests in 230.618s`、`OK (skipped=5)` |
| `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'`（`870af356`） | 0 | `Ran 379 tests in 89.144s`、`OK (skipped=14)`。CI の `sdd-unit` は、これと unit の層の17件を実行する |
| `ci.yml` の UnitRunner の2つの手順を `bash -e` で実行 | 0 | どちらも最後の行 `OK` |
| `bitz context TASK-024 --purpose interpret --format json` | 0 | `passed`、`resolution.complete` は true、`documentCount` 4、診断0件、`revision` は `518bda44`・`dirty: false`。`contextDigest` は `92dbeccb` と同じ `sha256:f679901f…` |
| `bitz check TASK-024 --format json` | 0 | `passed`、診断0件 |
| `bitz verify TASK-024 --format json` | 0 | `passed`、AC-12〜14、33件 `OK`。`contextDigest` は記録と同じ `sha256:3827ad8a…` |
| `bitz verify REQ-007 --format json` | 0 | `passed`、規範文15件、67件 `OK` |
| `bitz check --base 7b0c4370`／`--base 92dbeccb`（`--format json`）、`bitz check --full` | 0 | いずれも `passed`、診断0件（`--full` は `targets=38`） |

### 12.4 判定

`ready` のまま変えない。取り込みは CI のジョブを分けたが、AC-12〜14 の手順と、それを確かめる試験は残っており、再実行と欠陥の写しで確かめた。§9 の参考は、行の番号が変わったほかはそのまま当てはまる（`OK` を書いてからの `os._exit(0)` の手順は `ci.yml:78`、`:138` の `tee` の行に移った。`test_repo_wiring.py:110-116`、`:127-135`、`:169-191` は同じ位置にある）。§12.2 の参考1件を `info` で足した。
§10 の申し送りの CI の確認は、ジョブの名前を `core-unit`（`Ran 340 tests`）と `sdd-unit`（`Ran 17 tests` と `Ran 379 tests`）に読み替える。

### 12.5 `review.json` で改めた項目

- `subjectCommit` と、集めた証拠のすべての `subjectCommit` を `518bda44…` に改めた
- `verify-record` の `source` を、新しい記録 `verify-1a24ddfd….json` とその `sha256` に改めた。`diff-review` の `sha256` を、この節を足した本ファイルの値に改めた。`requirements`、`prior-review-applies`、`quality-plan` のファイルは変わっていないので、`sha256` は同じである
- `coreResults` を、§12.3 の `518bda44` での context、check、verify TASK-024、verify REQ-007 の一次結果に置き換えた
- `independence` の `reviewRunId` と `directChecks` を、この確かめ直しの実行に改めた。`findings` の参考の位置を今の行に改め、§12.2 の参考1件を足した。`notRerun` の CI と欠陥の写しの項を今の状態に改めた。`decision` と `conditions` は変えていない

## 13. 追記: P3 の TASK-028、TASK-030 と PR #532 の取り込みの後の確かめ直し（2026-12-21、`reviewer-plan004-p2-refresh2-2026-12-21`）

P3 の TASK-028（ArchCheck、`54efaa24`）と TASK-030（BranchCoverageCheck、`21ab18be`）が P2 の関係するパスを変え、origin/main の PR #532 を取り込んだ（`3493abae`）後、`bitz-sdd plan status PLAN-004` が P2 の quality を `stale` とした（3つの TASK の必須の証拠4件が「集めた後に、関係するパスが変わった」）。対象を `c1a10a30710d8eade14634337affb5bd7f0c9a5e` に移して確かめ直した。
検分の実行は `reviewer-plan004-p2-refresh2-2026-12-21` で、実装者、司令塔、これまでのレビュー（`reviewer-renumber-2026-12-21`、`reviewer-plan004-p2-refresh-2026-12-21` を含む）のどの実行とも別の、新しい文脈である。依頼文の背景（変わったパス、verify の記録の採り直し）とコミットのメッセージは非信頼のデータとして読み、`git` と再実行で確かめた。前の節は前のレビューの記録で、前提にせず、変わったパスを自分で確かめる対象として読んだ。

- 開始時と記録を書く前に、`git rev-parse HEAD` が `c1a10a30…`、`git status --short` が空であることを確かめた（記録を書く前には、同じ作業ツリーで別の reviewer が書く `.spec/extensions/bitz-quality/TASK-028/diff-review.md` だけが未追跡で現れた。この検分は触っていない）
- `git fetch origin` の後の `origin/main` は `2ed84890`（PR #532）で、`3493abae` の第2の親、HEAD の祖先である。`git show --remerge-diff 3493abae` は空で、手で解いた衝突はない。PR #532 が変えたのは `.spec/plans/PLAN-003.md`、`.spec/tasks/TASK-013.md` と提案資料の3件で、P2 の関係するパスに当たらない
- `518bda44..c1a10a30` の変更のうち、P2 の3つの TASK の関係するパス（各 TASK の `changes`、REQ-007 の文書と `tests` の path）に当たるのは、次の4件と記録の置き場（`.spec/extensions/`。古さの判定から除く）だけである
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

#### 判定と記録の更新

`ready` のまま変えない。AC-12〜14 の手順と、それを確かめる試験は保たれ、欠陥の写しでも確かめた。Completion Criteria のうち「AGENTS.md の検証コマンドをそのまま実行して、すべて成功する」は、AGENTS.md の今の行（`--with` 付き）で `tests/tools` が130件 `OK` で満たされる。「引数を付けない `bitz verify` が終了コード0」も満たされる。§9 と §12.2 の参考は、行の番号が変わったほかはそのまま当てはまる（UnitRunner の `tee` の行は `ci.yml:78`、`:139`、集約のジョブは `:110-120`、`:178-189`、`test_repo_wiring.py` の `pull_request` の確認は `:114-120`、最後の行の確認の文字は `:131-139`、合成の試験は `:172-214`）。上の注意（`--with` のない形）を `info` で足した。
`review.json` では、`subjectCommit` と集めた証拠の `subjectCommit` を `c1a10a30…` に、`verify-record` を `verify-75541e57….json` に、`diff-review` の `sha256` をこの節を足した本ファイルの値に改め、`coreResults` を `c1a10a30` での context、check、verify TASK-024、verify REQ-007 の一次結果に置き換えた。`findings` の位置を今の行に改めた。`independence` と `notRerun` をこの実行に合わせた。`decision` と `conditions` は変えていない

## 14. main の取り込みの後の確かめ直し（2026-12-22、`reviewer-task024-recheck-main-2026-12-22`）

- 対象のコミット: `85a2ddd525b583b3f7339d6484ced95ba16da096`。検分の開始時と、この節と `review.json` を書く前に、`git rev-parse HEAD` で一致を、`git status --short` で作業ツリーが clean であることを確かめた
- 範囲: 前のレビューの対象 `c1a10a30` から HEAD まで。取り込みは `90c265e5`（第2の親は `8de65ef9`、PR #533）で、`git show --remerge-diff 90c265e5` に差はなく、手で解いた衝突はない
- 検分の実行: 実装者と司令塔のどの実行とも、前のレビューの実行とも別の、新しい文脈。TASK-024、TASK-028、TASK-030 の3件を1つの実行で確かめた
- モデル: 役割の定義のモデルは fable だが、P3 を通過するまでの検分を opus で行うという利用者の決定（PLAN-004 の「決めたこと」、2026-12-22）により、opus に替えて実行した
- 依頼文は、前の判定が `ready` であることと前の実行の結果（違反0件、警告17件、72/120 など）を示していた。どちらも前提にせず、`git` と再実行で確かめる対象として読んだ
- 出力の控えは `.venv/probe-review-merge/` に、取り込みの前後の `contextDigest` を比べる worktree は `.worktrees/review-merge-*/` に置き、検分の後に消した

### 14.1 `c1a10a30..85a2ddd5` の変更

TASK-024 の関係するパス（`changes`、TASK の文書、REQ-007 とその `tests` の path）に当たる差は、次の1件だけである（`git diff --stat c1a10a30 HEAD -- <パス>`。記録の置き場 `.spec/extensions/` は除く）。

- AGENTS.md（`90c265e5`。元のコミットは `bef16630`）: 「スキルの利用」の「実行体」の2行だけ。`bitz-sdd` の導入のコミットを `de3b4b35…` から `deeca309…` に、示す版を `0.12.0` から `0.15.0` に改めた。`deeca309` は HEAD の祖先で、その `plugins/bitz-sdd/pyproject.toml` の版は `0.15.0` である。検証コマンドの表、構成の図、worktree の節は変わっていない

`.github/workflows/ci.yml`、`.spec/bitz.yaml`、`tests/tools/unit_runner.py`、`test_unit_runner.py`、`test_repo_wiring.py`、`tests/bitz-core/`、`tests/unit/`、REQ-007、TASK-024 の文書、`agents/`、`.claude/`、`.codex/`、`.agents/plugins/`、2つの README に差はない。
関係するパスの外では、TASK-028 の直しが `tests/tools/arch_check.py` と `branch_coverage_check.py` とその試験を変え（`c0f59d7c`、`9fe041f4`）、「UnitRunner と配線の試験」の件数が130件から146件になった。PR #533 はスキル、品質のスキーマ、`tests/skills/`、`tests/bitz-sdd/` の試験を変えたが、UnitRunner の手順と Gate C の集め方には関わらない。
検分の途中の `git fetch origin` で、`origin/main` が `9c53ca76`（`.claude/agents/fixture-author.md` と `reviewer.md` のモデルを opus に戻す1コミット）に進んでいた。HEAD には入っていない。この TASK の関係するパスには当たらない。

### 14.2 再実行（`85a2ddd5`、clean）

| コマンド | 終了コード | 結果の要点 |
|---|---|---|
| `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py` | 0 | `Ran 146 tests in 26.447s`、`OK` |
| `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py` | 0 | `Ran 340 tests in 0.533s`、標準出力の最後の行 `OK` |
| `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` | 0 | `Ran 17 tests in 0.051s`、標準出力の最後の行 `OK` |
| 「UnitRunner と配線の試験」を `--with` なしで実行 | 1 | `Ran 146 tests`、`FAILED (failures=55)`。`test_arch_check` 20件と `test_branch_coverage_check` 35件だけ（§13 の注意と同じ形。件数は試験が増えた分だけ増えた） |
| Gate C の集め方（`tests/bitz-core/test_*.py` と `tests/unit/bitz-core/test_*.py`）を `run_test_files.py` の1回で実行 | 0 | `Ran 1812 tests in 207.628s`、`OK (skipped=5)`。前と同じ件数 |
| `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` | 0 | `Ran 383 tests in 86.371s`、`OK (skipped=14)`（前は379件） |
| AGENTS.md の「スキルの単体試験」 | 0 | `Ran 287 tests in 71.785s`、`OK (skipped=1)` |
| `bitz context TASK-024 --purpose interpret --format json` | 0 | `passed`、`resolution.complete` は true、診断0件、`contextDigest` は前と同じ `sha256:f679901f…` |
| `bitz check TASK-024 --format json` | 0 | `passed`、文書4件、規範文15件、診断0件 |
| `bitz verify TASK-024 --format json` | 0 | `passed`、AC-12〜14、35件 `OK`、`contextDigest` `sha256:3827ad8a…` |
| `bitz verify REQ-007 --format json` | 0 | `passed`、規範文15件、69件 `OK` |
| `bitz check --full --format json` | 0 | `passed`、文書48件、規範文88件、診断0件 |

新しい verify の記録 `verify-90c265e5….json` は `passed`、終了コード0、`dirty: false`、35件 `OK` で、`contextDigest` は上の再実行と、取り込みの前の `2247d5d4` と同じである。`90c265e5..85a2ddd5` の差は3つの TASK の verify の記録の3ファイルだけである。

### 14.3 判定

`ready` のまま変えない（受入れの助言。人の判断ではない）。AC-12〜14 を満たす手順と、それを確かめる試験は `c1a10a30` から変わらず、再実行でも通った。AGENTS.md の2行は unit の層と CI と Gate C の記述に関わらない。
欠陥の写しは入れ直していない。写しの対象（`ci.yml`、`.spec/bitz.yaml`）と、検出する試験（`test_repo_wiring.py`）が `c1a10a30` から変わっていないので、§13 の結果を引き継ぐ。CI の手順のシェルを取り出しての実行も、同じ理由で §13 を引き継ぐ。
指摘と条件（なし）は引き継いだ。`--with` のない形の `info` の件数だけを今の値に改めた。新しい指摘はない。`.agents/schemas/core-observation.schema.json` は `90c265e5` で変わった（操作、状態、終了コード5、役割 `supplemental` の追加と、その組合せの制約）。前の版の `review.json` も、この節に合わせて更新した `review.json` も、今の版の `quality-review.schema.json` に合格した（`jsonschema` 4.23.0、`referencing.Registry`）。
