# TASK-064 独立品質レビュー（回 1）

## 対象と判定

- **対象コミット**: `0c6f2878f0185f9717380e96dd64be7a9da50c37`（実装本体 `17dbdbf03946e1f3ba9b9674ad6d0a1096640b8f`、基準 `9fe2d178a989f67a3ec5e9be689ba273474d06b7`）
- **起点**: `REQ-030`（`approved`）、`PLAN-021`（`active`）、`TASK-064`（`open`・Q2）、`plugins/bitz-sdd/spec/16_task_done.md`、`plugins/bitz-sdd/schemas/task-done-result.schema.json`
- **判定**: `ready_with_conditions`
- **件数**: `critical: 0` / `major: 0` / `minor: 2` / `info: 2`
- **独立性**: 新規文脈（`reviewRunId: c0ff4afc-2e21-4302-aa5c-a429852a81f0`、実装担当 `d2937ffd-87ce-4a82-a97a-b384a2b0d501` と別実行）。先行者の自己評価や合格結論を前提として引き継がず、一次文書・実差分・試験・検査を直接再実行して検分した。

## 読んだ手順文書（blob ID）

- `AGENTS.md`: `0b47ba8cb360253dea53ce9dc6d4a6bab141c7ca`
- `agents/reviewer.md`: `eaf79804e143a9f71617dce69b55884aaa72a550`
- `agents/review-process.md`: `a1b361da6fedfdf6dbe7b44b2214ca234bae6b9d`
- `.agents/skills/quality-review/SKILL.md`: `a8cde48262e48cabd8b2dff774acc3ac75dba05c`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `532e0e49752cf633d8852656fd847b9f`
- `.agents/skills/quality-plan/references/structure-and-tests.md`: `17b0ab9011ded84d832b1f05051a1325f8cbf84f`
- `.agents/schemas/quality-review.schema.json`: `a1ce5cedc2195c2e37341d99059b633ef32d4d52`
- `.agents/schemas/core-observation.schema.json`: `12dda8a17737a1e87b095d10d3fcf0df6329dbb8`

## 所見一覧

### 1. [minor] `plan.json` の証拠 ID 命名と未編集 `openQuestions`

- **場所**: `.spec/extensions/bitz-quality/TASK-064/plan.json:145,169,417`
- **根拠**:
  - `structure-and-tests.md` §証拠のID は、依存の向きと循環の検査に `dependency-check`、分岐の計測に `branch-measurement`、通っていない分岐の説明に `branch-explanation` を別 ID として使うことを定めているが、`plan.json` では `arch-check` と `branch-coverage` が使われている。
  - `openQuestions`（417 行目）に `quality_doc.py init-plan` の雛形文字列 `"TODO: 対象コミット・リスク観点・必須証拠を確定する"` がそのまま残っている。
  - ただし実体ファイル（`arch.md`・`branch-coverage.md`）には依存違反 0 件・分岐 52/52（100.00%）・未到達分岐 0 件のすべてが記載され、独立再実行でも一致したため、必須証拠の欠落には当たらない。
- **影響**: 構造基準の標準 ID との機械照合や、未解決論点の有無の判別が曖昧になる。
- **直す案の文**: `plan.json` の `openQuestions` から未編集 TODO を除去する（または完了前に整理しない理由を記録する）。今後の品質計画では `dependency-check`・`branch-measurement`・`branch-explanation` の標準 ID を使う。具体例: `plan.json` の `openQuestions` を `[]` にし、`evidencePlan` の `arch-check` を `dependency-check`、`branch-coverage` を `branch-measurement` と `branch-explanation` に分ける。（案は未適用・レビュー専用のため未実行）

### 2. [minor] `REQ-030.md` 更新後の `docs/` 未再生成（`doc build --check` が失敗）

- **場所**: `.spec/requirements/REQ-030.md:10-29`（生成対象 `docs/specs/REQ-030.md`・`docs/traceability.md`・`docs/review-dashboard.md`）
- **根拠**: `bitz-sdd doc build --check --format json` を実行したところ、終了コード `1`（`status: "failed"`、`DOC-BUILD-STALE` 3 件）となった。`17dbdbf03946e1f3ba9b9674ad6d0a1096640b8f` で `REQ-030.md` に `tests:` を追加した後に `docs/` が再生成されていない。
- **影響**: この状態で PR を作成・統合すると CI ジョブ `core-unit` の自己適用 3 検査（`bitz-sdd doc build --check`）が失敗する。
- **直す案の文**: PR 作成・統合前（または `TASK-064` 完了時の `bitz-sdd task done TASK-064` 実行時）に `bitz-sdd doc build` を実行し、`bitz-sdd doc build --check` が終了コード 0 で通過することを確認する。具体例: `uv run --project plugins/bitz-sdd bitz-sdd doc build && uv run --project plugins/bitz-sdd bitz-sdd doc build --check`。（案は未適用・レビュー専用のため未実行）

### 3. [info] `DocBuildPathsState.extensions_dir` の未使用フィールド

- **場所**: `plugins/bitz-sdd/src/bitz_sdd/task_done_core.py:86`、`plugins/bitz-sdd/src/bitz_sdd/task_done.py:90`
- **根拠**: `_inspect_doc_build_paths` が `os.lstat` で `.spec/extensions` の種別を `extensions_dir` へ詰めているが、`decide_doc_build` では参照していない。POSIX の `lstat` は途中要素（`.spec/extensions`）のシンボリックリンクを辿り末尾（`bitz-doc.yaml`）のみ `lstat` するため、壊れたシンボリックリンクや `.spec/extensions` シンボリックリンクを含む全境界で `16_task_done.md` §2.5 および `doc_config.py` と整合している。
- **影響**: 動作上の不具合はないが、将来の保守時に未使用フィールドとして混乱を招き得る。
- **直す案の文**: 次回整理時に `DocBuildPathsState.extensions_dir` を削るか、監視対象スナップショットとしての位置付けをコメントに明記する。（案は未適用）

### 4. [info] `request-1.md` の依頼文項目（`agents/review-process.md` §6）の軽微な差異

- **場所**: `.spec/extensions/bitz-quality/TASK-064/request-1.md:6,12,13`
- **根拠**: §6 項目のうち「使い捨ての置き場」が未記載（「成果物」のみ）、また「変えたもの」がパスごとの 1 行説明ではなくコミット範囲参照になっている。さらに `request-1.md` 自体が作業ツリーに未追跡で置かれているため、依頼文の `clean tree` 記載と実作業ツリーに差異があり、`bitz check`/`bitz context` を作業ツリーで直接実行すると `revision.dirty: true` になる（隔離クローンで `0c6f2878` の clean 状態を別途確認済み）。
- **影響**: レビューの独立性や検分結果への影響はない。
- **直す案の文**: 次回の依頼文では §6 の全項目（使い捨ての置き場、パスごとの 1 行説明、必須/取得済み/不足の証拠 ID 対照）を揃える。（案は未適用）

## 重点確認結果（解釈・疑い箇所・構造）

- **要件・規範・スキーマ適合（`REQ-030:AC-01`〜`AC-07`・`16_task_done.md`・`task-done-result.schema.json`）**: 引数解析（終了コード 4・空 stdout・`--base` の制御文字/行区切り/孤立サロゲート検証・`^TASK-[0-9]{3,}$` の `fullmatch`）、単一ワークスペース/Core 互換確認、事前検証の原子的停止（`failed`/`blocked` は全件継続、`error`/非対応は即停止）、本実行の途中失敗非ロールバック、条件付き `doc build`、`--only-new-warnings` の `lint` 限定適用、トップレベル `status` 優先順位と終了コード、スキーマ適合と決定性のすべてに欠陥は認められなかった。
- **`lstat` 4 パス判定と `doc_config.py` / `doc_build.py` の整合**: `.spec/extensions` シンボリックリンク（配下 `bitz-doc.yaml` 有無・リンク切れ）、`.spec/extensions` 通常ファイル、`bitz-doc.yaml` シンボリックリンク（リンク切れ含む）、`docs` 通常ファイル・シンボリックリンク（リンク切れ含む）、`docs/.bitz-doc-manifest.json` シンボリックリンクのすべてで `decide_doc_build` と `load_doc_config` / `_check_output_dir_safety` の挙動が一致することを確認した。
- **純粋核と外殻の分離・構造検査・分岐網羅**: `task_done_core.py` は標準ライブラリと `bitz_sdd.__version__` のみに依存し I/O を持たず、`tests/tools/arch-config.json` の `bitz_sdd.pureCore` に登録済み。`ArchCheck` は違反 0 件（警告 3 件は既存 `cli.py` の `parse_arguments`/`run`）、`BranchCoverageCheck` は `task_done_core.py` 52/52（100.00%、未到達分岐 0 件）を独立再実行で確認した。
- **JOURNAL のスキル記録（`agents/reviewer.md`）**: `.spec/journal/TASK-064.md` に `sdd-implement` と `quality-plan` の利用が明記されていることを確認した。
- **検証記録（`record verify`）**: `.spec/extensions/bitz-sdd/TASK-064/observations/verify-17dbdbf03946e1f3ba9b9674ad6d0a1096640b8f.json` は `status: "passed"`・`exitCode: 0`・`revision.dirty: false` であり、`contextDigest`（`sha256:f12c2b52d3ba138d534ed4e7ff80ccefa344295e118f8dd5b9ffc7d19304a209`）は `0c6f2878` 時点の `bitz context TASK-064 --purpose verify` と一致している。

## 再実行したコマンドと結果

1. `UV_OFFLINE=1 uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py` → `exit 0`（78 tests OK、遮断 0 件）
2. `UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base origin/main --config tests/tools/arch-config.json` → `exit 0`（違反 0 件、警告 3 件）
3. `coverage run`（`bitz-core` 340 tests OK + `bitz-sdd` 78 tests OK）→ `UV_OFFLINE=1 uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base origin/main --config tests/tools/arch-config.json --data <probe>/unit.coverage` → `exit 0`（`bitz_sdd.task_done_core` 52/52、100.00%）
4. `UV_OFFLINE=1 uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` → `exit 0`（452 tests OK）
5. `UV_OFFLINE=1 uv run fixtures/bitz-sdd/validate_fixtures.py` → `exit 0`（fixture 1117 件、問題 0 件）
6. `UV_OFFLINE=1 uv run fixtures/run_fixture_tests.py --target bitz-sdd` → `exit 0`（54 tests OK）
7. `UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6` → `exit 0`（1117 件中 1117 件が一致）
8. `UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 12345` → `exit 0`（1117 件中 1117 件が一致）
9. 隔離クローン（`0c6f2878` clean tree）で `bitz context TASK-064 --purpose verify --format json`（`exit 0`・`passed`・`complete: true`・`dirty: false`）および `bitz check TASK-064 --format json`（`exit 0`・`passed`・`dirty: false`）
10. `bitz-sdd scope TASK-064 --base 9fe2d178a989f67a3ec5e9be689ba273474d06b7 --format json` → `exit 0`（`passed`、`outside: []`）
11. `bitz-sdd doc build --check --format json` → `exit 1`（`failed`、`DOC-BUILD-STALE` 3 件）
12. `validate_quality.py plan .spec/extensions/bitz-quality/TASK-064/plan.json` → `exit 0`（`valid`）

## 確認できなかった範囲

- GitHub Actions CI（PR 未作成のため未実行。PR 作成後に最終の証拠レビューで確認する）。
- 隔離クローン実地確認（`live-check.md`）の再実行（同等の実 Core 連携・`--dry-run` 非変更・複数 TASK 本実行・`doc build`・`lint` は `tests/bitz-sdd/test_task_done.py` および `fixtures/bitz-sdd/run_fixtures.py` の再実行で検証済み）。
- 人間による最終受入れ承認および `TASK-064` 完了判断。
