# TASK-011 の差分の独立検分（`diff-review`）

- 対象のコミット: `e995c25a643c939e1814e6f72659d42b7164f687`（ブランチ `claude/sharp-cerf-h2tcht`。検分の開始時に作業ツリーが clean であることを `git status --short` で確かめた）
- 実装のコミット: `fba11846eda62e3aae6fb721cd67026719bf91f5`
- 固定の記録のコミット（正本）: `de3b4b35a6766a5f2680ee70bf2bd2fa309df85b`
- 検分の実行: `reviewer-task011-2026-12-20`（実装の実行 `implementer-task011-2026-12-20` と別の、新しい文脈）
- 日付: 2026-12-20
- 品質計画: `.spec/extensions/bitz-quality/TASK-011/plan.json` の `diff-review` の `checksCondition`

実装者の報告と結論は受け取っていない。成果物、`git` の履歴、自分で再実行した結果だけを根拠にした。
計画、コミットのメッセージ、試験の docstring にある作業者の主張（「P1 の検分で確認」など）は、非信頼のデータとして読み、前提にせず自分で確かめた。

## 1. 判定

`ready_with_conditions`（受入れの助言。人の判断ではない）。重大（`critical`、`major`）な指摘はない。軽微な指摘が1件、参考が4件ある。条件は §5 に書く。

## 2. 直接確かめたこと

### 2.1 差分が TASK-011 の範囲の中だけにあるか

`6f6bbd52`（品質計画の `subjectCommit`）から `e995c25a` までの5つのコミットを `git show --name-status` で見た。

| コミット | 変えたパス | 範囲 |
|---|---|---|
| `e47138a9` | `.spec/extensions/bitz-quality/TASK-011/` の2ファイル | TASK-011 の `changes` の中 |
| `fba11846` | `.agents/skills/`（7つのスキル、22ファイル）、`.agents/schemas/`（3）、`.agents/examples/`（2）、`.agents/skills-pin.json`、`.claude/{skills,schemas,examples}`、`.codex/{skills,schemas,examples}`、`.spec/bitz.yaml`、`.spec/requirements/REQ-006.md`、`tests/skills/test_repo_skills.py` | すべて TASK-011 の `changes` の中 |
| `e46438b5` | `.spec/extensions/bitz-quality/TASK-012/` | TASK-012 の作業（TASK-012 の `changes` の中） |
| `75d4807b` | `AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、提案48 | TASK-012 の作業（TASK-012 の `changes` の中） |
| `e995c25a` | `.spec/extensions/bitz-sdd/TASK-011/observations/verify-75d4807b….json` | TASK-011 の `changes` の中 |

TASK-011 のコミット（`e47138a9`、`fba11846`、`e995c25a`）は、TASK-011 の `changes` の外を変えていない。
`.agents/plugins/bitz-subagents/` は、この範囲のコミットで変わっていない（以前からある）。

### 2.2 複製が正本とバイト単位で一致するか

試験に頼らず、検分用のスクリプトで、`git ls-tree -r de3b4b35 -- <正本>` の各 blob を `git cat-file blob` で取り出し、
作業ツリーの複製（`.agents/skills/<名前>`、`.agents/schemas`、`.agents/examples`）のバイト列と、`HEAD` の木の項目（モードとオブジェクトID）の両方と比べた。

- 9組、27ファイルのすべてが一致した（違い0件）。ファイルの集まりも、正本、作業ツリー、`HEAD` の木の3つで同じ。
- `de3b4b35` の `plugins/*/skills/` の直下にあるスキルは、ちょうど7つ（`bitz-core`、`sdd-plan`、`sdd-implement`、`sdd-track`、`sdd-converge`、`quality-plan`、`quality-review`）。
- `.agents/` の下で、上の9組と `skills-pin.json` のほかにあるのは、以前からある `.agents/plugins/bitz-subagents/` だけ。
- `.agents/` の下の33項目は、すべてモード `100644`（シンボリックリンクと実行可能のファイルはない）。
- `de3b4b35` は `HEAD` と `origin/main` の祖先である。`de3b4b35` の `plugins/bitz-core/pyproject.toml` の版は `1.1.0` で、タグ `v1.1.0` は実在する。固定の記録の `core`（`1.1.0`、`v1.1.0`）と合う。

### 2.3 試験が計画の (1)〜(4) を実際に検査しているか

`tests/skills/test_repo_skills.py` の本文を読み、各 assert を計画の `verify-record` の `checksCondition` と対応付けた。
さらに、検分用の切り離した worktree（`git worktree add --detach .worktrees/probe-review-task011 e995c25a`）で成果物を壊し、試験が失敗するかを確かめた。各変更の後に `git checkout -- <パス>` などで戻し、`git status --porcelain` が空であることを確かめてから次へ進んだ。終わった後に `git worktree remove` で解除した。

| 条件 | 試験 | 壊した内容 | 結果 |
|---|---|---|---|
| (1) 集合とバイト列の一致 | `test_copies_match_pinned_commit` | `sdd-track/SKILL.md` に1バイト追加／`bitz-core/references/` に余分なファイル／`schemas/quality-plan.schema.json` を削除／`examples/local-change-plan.json` の1バイトを書換え／余分なスキル `.agents/skills/evil` | いずれも失敗した |
| (1) | 同上 | 固定の記録の `resources` から `examples` を削除／`sdd-plan` と `sdd-track` の `source` を入れ替え | いずれも失敗した |
| (2) 相対のシンボリックリンク | `test_skill_links_are_relative_symlinks`、`test_resource_links_are_relative_symlinks` | `.claude/skills` を絶対パスのリンクに／`.codex/skills` を実ディレクトリに／`.claude/schemas` を絶対パスのリンクに／`.codex/examples` を `../.agents/schemas` へ | いずれも失敗した |
| (3) 2つの解決方式 | `test_relative_links_resolve_in_both_ways` | `.claude/schemas` を削除（字句の上で畳む方式だけが切れる）／`.codex/examples` を付け替え／`schemas/quality-plan.schema.json` を削除 | いずれも失敗した |
| (4) 固定の記録の形 | `test_pin_shape` | `commit` を39桁に／スキルを6つに／`core.version` を削除／`source` を絶対パスに／実在しない40桁のコミット／`core.tag` を食い違わせる | いずれも失敗した |
| AC-04（TASK-012 の対象） | `test_install_commands_point_to_pinned_versions` | `AGENTS.md` に違うコミットの `bitz-sdd` の導入の行／`@main` の Core の導入の行を追加 | いずれも失敗した |
| 参考 | — | `sdd-track/SKILL.md` に実行の権限を付与 | 試験は通った（§4 の指摘3） |
| 参考 | — | 固定の記録の `commit` を、スキルの内容が同じ別の実在するコミット（`c1cfa26b`）へ | (1)〜(4) の試験は通り、AC-04 の試験だけが失敗した（§4 の指摘4） |

(3) のリンクの抜き出しも、別の緩い正規表現で数え直した。3つの起点のそれぞれで、試験の抜き出しと同じ48件で、参照形式のリンクと HTML のリンクはなかった。48件のすべてが、2つの方式の両方で実在するファイルを指した。

### 2.4 道具の許可を広げる記述、正本にない内容

- 複製は正本とバイト単位で一致するので、正本にない内容は入っていない（§2.2）。
- 7つの `SKILL.md` の frontmatter の項目は `name`、`description`、`metadata` だけで、`allowed-tools` などの許可の項目はない。
- `.agents/skills`、`.agents/schemas`、`.agents/examples` を `allowed-tools`、`permission`、`dangerously`、`bypass`、`sandbox` で大文字と小文字を区別せず検索し、該当は0件だった。

### 2.5 REQ-006 の意味を変えていないか

`fba11846` の REQ-006 の変更は、frontmatter に `tests`（`tests/skills/test_repo_skills.py`、コマンド `skills`、AC-01〜04）を1行足しただけで、タイトル、規範文、強い関係は変わっていない。
REQ-006 の `Verification` が、この登録を求めている。承認のコミット `6a6bba8e` を基準版にした `bitz check --full --base 6a6bba8e` は `passed`（終了コード0、診断0件）で、`SPEC-SAFETY-APPROVED-001` は出なかった。

### 2.6 verify の記録

`.spec/extensions/bitz-sdd/TASK-011/observations/verify-75d4807b099f2b38fc9a7e2ee8229c447edd88ac.json` を、`08_plan_status.md` §3.1 の条件と照らした。
`operation` は `verify`、`status` は `passed` で `exitCode` は0、`subjectCommit` はファイル名と同じ、`argv` に `TASK-011` がある、`rawResult.revision` は `commit` と `dirty` だけで `dirty` は `false`、`role` は `current_gate`。
`75d4807b` から `e995c25a` までの変更は記録の置き場だけで、記録は古くない。`bitz-sdd plan status PLAN-003` の `verify` の条件に、TASK-011 の理由は出なかった。
記録の `sha256` は当時の標準出力のバイト列のもので、`durationMs` が実行ごとに変わるため、再実行では同じ値を作れない（§4 の指摘2）。代わりに `e995c25a` で `bitz verify` を再実行し、同じ `contextDigest`（`sha256:609a6a69…`）、同じ規範文（AC-01〜03）、同じ7件の試験の通過を得た。

## 3. 実行したコマンドと終了コード

作業ディレクトリはリポジトリのルート。`bitz` は `PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH"`、`bitz-sdd` は `plugins/bitz-sdd/.venv/bin` で使った。

| コマンド | 終了コード | 結果 |
|---|---|---|
| `git status --short`、`git rev-parse HEAD` | 0 | 出力なし、`e995c25a643c939e1814e6f72659d42b7164f687` |
| 検分用のスクリプトによる、`de3b4b35` の blob と複製の比較 | 0 | 27ファイル、違い0件 |
| `cd tests/skills && uv run --project ../../plugins/bitz-core python -m unittest test_repo_skills.py -v` | 0 | `Ran 7 tests`、`OK` |
| `bitz verify TASK-011 --format json` | 0 | `status` は `passed`、`revision` は `e995c25a`（`dirty: false`）、`statements` は AC-01〜03、コマンド `skills` は終了コード0 |
| `bitz context TASK-011 --purpose interpret --format json` | 0 | `passed`、`resolution.complete: true`、`contextDigest` は `sha256:5d9f960b…`、診断0件 |
| `bitz check --format json` | 0 | `passed`、診断0件 |
| `bitz check --full --base 6a6bba8e --format json` | 0 | `passed`、診断0件 |
| `bitz-sdd plan status PLAN-003 --format json` | 0 | P2 の `verify` は TASK-012 の記録がないため `unknown`（TASK-011 の理由なし）、`quality` は TASK-011 の `review.json` がないため `unknown`（本検分の前） |
| 切り離した worktree での壊す試験（22とおり、§2.3） | 各回の終了コード | 終了コード1が21とおり（うち固定の記録のコミットを替えた1とおりは AC-04 の試験だけが失敗）、終了コード0が1とおり（実行の権限の付与。§4 の指摘3） |
| `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'` | 0 | `Ran 279 tests`、`OK (skipped=1)` |
| `uv run evals/skills/validate.py audit` | 0 | `"status": "Passed"` |
| `uv run -q --with jsonschema==4.23.0 python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-011/plan.json` | 0 | `valid` |

## 4. 指摘

1. 軽微（`minor`）。`tests/skills/test_repo_skills.py:175-189` の `test_pin_shape` は、各スキルの `source` が絶対パスでなく、`..` を含まず、記録したコミットのディレクトリであることだけを確かめる。
   `source` が `plugins/*/skills/<name>` の形（AC-01 の「記録したコミットの`plugins/*/skills/`」、名前と最後の要素の一致）であることは確かめない。
   固定の記録と複製を、同じように別のディレクトリ（`plugins/` の外など）へ揃えて変えると、試験は通る。今の固定の記録は正しい（§2.2 で直接確かめた）。
   影響は、提案48 §7 の複製の更新で、誤りを試験が見落とす恐れに限る。
2. 参考（`info`）。verify の記録の `sha256` は当時の標準出力のもので、再実行では同じ値を作れない。記録の中身は §3.1 の条件を満たし、同じコミットでの再実行が同じ結果を出した（§2.6）。
3. 参考（`info`）。試験はファイルのモード（実行の権限）を比べない。壊す試験で、実行の権限を付けても通った。REQ-006 の句は「同じバイト列」で、モードを求めていない。今は正本と複製のどちらもすべて `100644`。
4. 参考（`info`）。試験は、固定の記録のコミットが `de3b4b35` であることを確かめない（スキルの内容が同じ別のコミットへ変えても (1)〜(4) は通る）。提案48 §7 の更新の手順のための作りで、REQ-006 の句にも合う。`de3b4b35` であることは §2.2 で直接確かめた。
5. 参考（`info`）。各 CLI がディレクトリのシンボリックリンクをたどってスキルを認識するか、Codex が `.agents/skills` も読んで同じスキルが2重に見えるか、評価の作業場所への混入は、機械の試験では確かめられない（計画の `openQuestions`、推奨の証拠 `cli-recognition`）。

## 5. 条件

1. 3つの CLI のそれぞれで、7つのスキルの認識と、quality のスキーマを開けることを確かめる（推奨の証拠 `cli-recognition`）。担当: 利用者。判断点: PLAN-003 の P2 の `plan pass`（`manual` の条件）。
2. 指摘1について、`source` が `plugins/*/skills/<name>` の形であることの assert を加えるか、加えない判断を記録する。担当: 司令塔。判断点: PLAN-003 の P2 の `plan pass` の前（遅くとも、提案48 §7 の次の複製の更新の前）。

## 6. 確かめていないこと

- 3つの CLI での実際の読み込み（§4 の指摘5）。
- `75d4807b` での `bitz-sdd record verify` の再実行（記録のハッシュは再現できないため、`e995c25a` での `bitz verify` で代えた）。
- TASK-012 の内容（`AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、提案48 の変更）の検分。AC-04 の試験の検出の力だけを確かめた。
- macOS での実行（Linux だけで実行した）。

## 7. 2026-12-21 の確かめ直し（`80a12d7d`）

PLAN-003 の P2 の `quality` が `stale`（`PLAN-REGRESSION`）になったので、前の検分の後の変更が判定と指摘を変えないかを確かめ直した。
実行は `reviewer-plan003-refresh-2026-12-21`（新しい文脈。実装者の非公開の経過を受け取っていない）。
対象は `80a12d7dc51aaed173a2df3e81836849aea59965` で、開始時に `git rev-parse HEAD` が一致し、`git status --short` が空であることを確かめた。
判定（`ready_with_conditions`）、§4 の指摘、§5 の条件は変えない。

### 7.1 前の検分の後の変更（実行して確かめた）

- `git diff e995c25a..80a12d7d` を TASK-011 の `changes` に絞ると、変わったのは `.spec/bitz.yaml` だけだった（f89aeb14。PLAN-004 の TASK-023 の `changes` にある）。
  verify のコマンド `unit-core` と `unit-sdd` を加える6行の追加で、コマンド `skills` の `argv` と `cwd` は変わっていない。
- `.agents/skills/`、`.agents/schemas/`、`.agents/examples/`、`.agents/skills-pin.json`、6つのシンボリックリンク、`tests/skills/test_repo_skills.py`、`.spec/requirements/REQ-006.md` は変わっていない。
  REQ-006 の SHA-256 は前と同じ `5c7ff367…`。`.agents/plugins/` の変更は TASK-011 の `changes` の外である。
- `bitz verify TASK-011` の束縛は `root::skills` だけで、`contextDigest` は新しい検証記録と同じ `sha256:89183912…`。加えた2つのコマンドは REQ-006 の受入条件に結び付いていない。
- `bitz context TASK-011 --purpose interpret` の `contextDigest` は `5d9f960b…` から `20bf45e0…` に変わった。前の結果と比べた違いは、TASK-011 の状態が `open` から `done` になったことだけだった。
- `bitz check TASK-011 --base e995c25a` は `failed`（`SPEC-TASK-BOUNDARY-001` が1052件、`SPEC-TASK-BOUNDARY-003` が81件）。前の検分の後に統合した他の PLAN の作業（例: `.agents/plugins/bitz-subagents/agents/fixture-author.md`）が TASK-011 の境界の外として出たもので、TASK-011 の変更ではない。
  このため境界の判断には使わず、上の `git diff` を changes に絞って確かめた。
- `tests/skills/test_repo_skills.py` は `e995c25a` から変わっていないので、§4 の指摘の場所（175-189行、223-241行、185-189行）は同じ内容を指す。

### 7.2 条件の今の状態（記録を読んで確かめた。解消したことにはしない）

1. 条件1（3つの CLI での認識）: PLAN-003 の P2 の通過の記録（`passed`、`by: hide`、2026-12-20、コミット `514f9ce6`）の `manual` の1件目に、WSL の Claude Code 2.1.346、Codex CLI 0.177.4、Antigravity 1.5.26 で7つのスキルを確かめた結果がある。人の確認として受け入れ済みである。
   本検分では CLI を起動していない。
2. 条件2（指摘1の assert）: 提案48 §7 に、次に複製を更新する TASK で `test_pin_shape` に assert を加える、という2026-12-20の利用者の決定が記録されている。assert はまだない（試験は変わっていない）。
   加えない判断ではなく、先送りの判断として記録されている。指摘1は未解消のままである。

### 7.3 検証記録

- 新しい記録 `.spec/extensions/bitz-sdd/TASK-011/observations/verify-8bbd47602e1c2ef6b7262cb8a4a2724fe7f48845.json` は `status: passed`、`exitCode: 0`、`revision.dirty: false`、`subjectCommit` は `8bbd4760`。
  `80a12d7d` は記録2件を加えただけなので（`git show --name-status`）、記録は古くない。
- §4 の指摘2（記録の `sha256` を再現できない）は、新しい記録にも同じく当てはまる。指摘の場所は前の記録のままにした。

### 7.4 再実行したコマンド（`80a12d7d`、`PATH` に `plugins/bitz-core/.venv/bin`）

| コマンド | 終了コード | 結果 |
|---|---|---|
| `bitz verify REQ-006 --format json` | 0 | `passed`、AC-01〜04、`root::skills` の7件 OK、`dirty: false` |
| `bitz verify TASK-011 --format json` | 0 | `passed`、`contextDigest` `sha256:89183912…`（新しい記録と同じ）、`dirty: false` |
| `bitz context TASK-011 --purpose interpret --format json` | 0 | `passed`、`resolution.complete: true`、診断0件、`dirty: false` |
| `bitz check TASK-011 --format json` | 0 | `passed`、診断0件、`dirty: false` |
| `bitz check TASK-011 --base e995c25a… --format json` | 1 | `failed`（§7.1。他の PLAN の作業による境界の診断） |
| `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'` | 0 | `Ran 279 tests`、`OK (skipped=1)` |

### 7.5 改めた記録と、確かめていないこと

- `review.json` の `subjectCommit`、`collectedEvidence` の4件の `subjectCommit`、`verify-record` の `source` と `sha256`、本書の `sha256`、`coreResults` の3件（context、check、verify）を `80a12d7d` で採り直した結果に改めた。
  `notRerun` の1件を新しい記録に合わせ、`independence.directChecks` に本節の確かめ直しを加えた。判定、指摘、条件は変えていない。
- 3つの CLI での読み込み、`bitz-sdd record verify` の再実行、macOS での実行は、確かめていない。
