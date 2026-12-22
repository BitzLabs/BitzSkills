# TASK-045 独立品質レビュー差分・検証記録（diff-review）

- **対象コミット（HEAD）**: `4ab9eb4b7613458dd77cd96fdf26e52df53cef88`
- **対象 TASK / REQ / PLAN / ADR**: `TASK-045` / `REQ-015`（AC-01〜AC-06） / `PLAN-011`（P2） / `ADR-109`（既存契約: `REQ-007`・`REQ-013`・`ADR-107`・`ADR-056`・`ADR-108`）
- **レビュー実行 ID**: `review-045-final`（作業者 `implement-045` と独立した新規文脈で検分）
- **リスク帯**: `Q2`（品質計画 `plan.json` の帯を維持、無断降格なし）
- **判定**: `CONDITIONAL_PASS`（`review.json` の `decision`: `ready_with_conditions`、未解決 `critical` / `major` / `minor`: 0 件、非重大条件: 1 件）

## 1. コミット境界と差分の確認

`git status`（clean tree）および `git log --first-parent --no-merges dc9e1c352..4ab9eb4b7 --oneline --stat`、`git diff --name-status 285a7e0c5..4ab9eb4b7` を直接確認した。

- **TASK-045 の `changes` 境界遵守**:
  - 実装・修正・証拠記録の各コミット（`da3685d76`・`d72db9897`・`53f7f160e`・`74ea23b83`・`906a0e4a3`・`bc07488a8`・`9f90db6f6`・`b1d5aad4d`・`4ab9eb4b7`）の変更ファイルは、いずれも `TASK-045` の `changes`（`.spec/extensions/bitz-doc.yaml`・`.github/workflows/ci.yml`・`tests/tools/ci_changes.py`・`tests/tools/test_ci_changes.py`・`tests/tools/test_repo_wiring.py`・`tests/tools/test_self_doc_spec.py`・`AGENTS.md`・`.spec/requirements/REQ-015.md`・`.spec/extensions/bitz-sdd/TASK-045/`・`.spec/extensions/bitz-quality/TASK-045/`）および作業経過ログ `.spec/journal/TASK-045.md` の範囲に収まっている。
  - `REQ-015.md` は承認済み（`approved`）の本文・AC を一切改変せず、フロントマターの `tests` 登録（AC-01〜AC-06）のみを追加している。
- **`docs/` 生成物の独立コミット分離**:
  - 初版生成（`e7ab3d28c`: 77 ファイル）および `origin/main` 取り込み＋`REQ-014` 収録後の再生成（`52b62474d`: 11 ファイル）は、いずれも `docs/` の `doc build` 管理対象パス 9 種のみを含む独立コミットとして分離されている。
  - `285a7e0c5..4ab9eb4b7` の `docs/` 変更 82 ファイルは全件 `ci_changes.is_doc_build_managed_path()` に一致し、`docs/.bitz-doc-manifest.json` 記載の 81 ファイルと実在ファイルが 1 対 1 で一致する。
- **共存対象の手書き資産 6 項目の無変更**:
  - `git diff --name-status 285a7e0c5..4ab9eb4b7 -- docs/01.検討資料 docs/02.設計書 docs/03.詳細設計 docs/04.提案資料 docs/表記規則.md docs/用語集.md` は出力 0 件（無変更）であることを直接確認した。
- **Core / bitz-sdd 本体の無変更（構造と試験の層）**:
  - `git diff --name-status 285a7e0c5..4ab9eb4b7 -- plugins/bitz-core/src plugins/bitz-sdd/src` は出力 0 件であり、`tests/tools/arch-config.json` が管理する純粋核モジュールへの変更はない（`arch_check.py --base 285a7e0c5` も違反 0 件・警告 0 件）。
  - 変更したコードである `tests/tools/ci_changes.py` の追加・変更関数（`_safe_relative_parts`・`is_doc_build_managed_path`・`is_spec_only_path`）は入出力を持たない純粋関数として外殻から分離されており、変更行の全分岐が `tests/tools/test_ci_changes.py` の単体試験で網羅されている。
  - 試験 3 ファイル（`test_ci_changes.py`・`test_repo_wiring.py`・`test_self_doc_spec.py`）はいずれも子プロセス（`git`・`bash`・`bitz-sdd`）を起動するため `tests/unit/` ではなく `tests/tools/` に配置されており、`REQ-007` の unit 層遮断契約を逸脱しない。

## 2. 要求整合・安全境界・試験実効性の確認

- **AC-01（`.spec/extensions/bitz-doc.yaml` と `bitz-sdd lint`）**:
  - `outputDir: "docs"`、`chapters` 4 章に全承認済み REQ 15 件（`REQ-001`〜`REQ-015`、`origin/main` 統合分の `REQ-014` を含む）を重複なく収録、`appendices` に `docs/表記規則.md` と `docs/03.詳細設計/schemas/` 配下の 4 JSON Schema 全件を定義。
  - `test_self_doc_spec.py` は構成・ID 書式・付録実在・シンボリックリンク非該当・`bitz-sdd lint --format json` 終了コード 0・`EXT-CORE-*` および `DOC-CONFIG-*` error 0 件を実証している。
- **AC-02（隔離コピーでの `doc build`・`--check` と手書き 6 項目保護）**:
  - `test_self_doc_spec.py` は `.git/`・`.venv/`・`.worktrees/`・`plugins/*/.venv` を除外した一時隔離コピーを作成し、共存対象手書き資産 6 項目の全ファイル SHA-256 を前後採取して `doc build` → `doc build --check` の終了コード 0、管理マニフェストからの手書き資産除外、管理対象パス 9 種との全件一致、手書き資産の集合・内容無変更、本体 `docs/` への非書込みを実証している。
  - 観察事項（`info`）: 初版 `docs/` 生成後の現状態では隔離コピーに最新 `docs/` が含まれるため `doc build` は全件 `unchanged`（`written: []`）で完了する。AC-02 の要件は満たしており、`bitz-sdd` 側の受入れ試験が新規書込み経路を別途担保している。
- **AC-03（`tests/tools/ci_changes.py` の軽量経路対象判定）**:
  - `DOC_BUILD_FIXED_FILES` 6 種と `DOC_BUILD_MD_DIRS`（`book`・`specs`・`archive`）直下の単一 `.md`（`.md` のみ不可）の計 9 種を実装。`_safe_relative_parts` が空文字・先頭 `/`・`\`・制御文字・`.`・`..`・空成分を拒否し、`is_spec_only_entry` が前後ファイルモードを `000000`・`100644`・`100755` に限定する。
  - `test_ci_changes.py` は 9 種全件の許可、手書き 6 項目・未知ファイル・サブディレクトリ・`.md` のみ・大文字 `.MD`・非 `.md`・制御文字・パストラバーサル・シンボリックリンク（`120000`）・サブモジュール（`160000`）・非 `pull_request` イベントの除外を単体試験および一時 Git リポジトリのマージ PR 統合試験で実証している。
- **AC-04・AC-05・AC-06（`.github/workflows/ci.yml` の `spec-check`・`core-unit` と安全境界）**:
  - ワークフロー権限は `permissions: contents: read` のまま変更なし（`stopConditions` 遵守）。
  - `spec-check`（64〜86 行目）は `git rev-parse --verify --end-of-options "HEAD^1^{commit}"` で基準版を解決し、失敗・空・先頭 `-` で 3 検査へ進まず即失敗。解決時は `bitz check --full --base "$base_sha"`・`bitz-sdd lint --base "$base_sha"`・`bitz-sdd doc build --check` を `|| *_status=$?` で捕捉して途中失敗時も 3 検査すべて実行し、いずれか非 0 で失敗する。
  - `core-unit`（171〜208 行目）は `EVENT_NAME`・`PUSH_BEFORE` を `env:` 経由で渡し（シェル内に `${{` なし）、4 起動種別ごとの基準版（`pull_request`=`HEAD^1`、`push`=`PUSH_BEFORE`、`schedule`/`workflow_dispatch`=`HEAD`）について空・先頭 `-`・非コミット・解決不能を拒否したうえで、`Core 1.1 の拡張用ディレクトリと文書索引の適合試験` の後・`ArchCheck と BranchCoverageCheck`（最後の手順）の前に自己適用 3 検査を実行する。既存の `REQ-007`（UnitRunner）および `REQ-013`（最後の手順契約）は一切弱められていない。
  - `test_repo_wiring.py` は上記配線の静的検査に加え、`spec-check` と `core-unit` の `run` シェルを抽出して合成 Git リポジトリで `bash -e` 実実行し、全起動種別・全失敗組合せ（異常終了コード 2/3/4 含む）・不正/解決不能基準版での 0 回実行を実証している。

## 3. 再実行した検証コマンドと実測結果（`tools-regression` 証拠を含む）

対象コミット `4ab9eb4b7613458dd77cd96fdf26e52df53cef88`（clean tree）で以下を独立再実行した。

| コマンド | 終了コード | 実測結果の要約 |
|---|---|---|
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz context TASK-045 --purpose verify --format json` | `0` | `status: "passed"`, `revision.commit: "4ab9eb4b7613458dd77cd96fdf26e52df53cef88"`, `dirty: false`, `resolution.complete: true`, `contextDigest: "sha256:ca90aeff7fc5c05af78efca9669bddfe9f6faae04444a1feb8e68557c77a02d5"`（公式 verify 記録と完全一致）, `must.unaddressed: []`, `must.untested: []`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check TASK-045 --format json` | `0` | `status: "passed"`, `scope: "selected"`, `checkedDocumentCount: 2`, `checkedStatementCount: 6`, `dirty: false`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check --full --format json` | `0` | `status: "passed"`, `scope: "full"`, `checkedDocumentCount: 60`, `checkedStatementCount: 120`, `dirty: false`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check --full --base 285a7e0c5 --format json` | `0` | `status: "passed"`, `checkedDocumentCount: 60`, `checkedStatementCount: 120`, `diagnostics: []` |
| `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" UV_OFFLINE=1 uv run --project plugins/bitz-sdd bitz-sdd lint --format json` | `0` | `status: "passed"`, `diagnostics: []` |
| `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" UV_OFFLINE=1 uv run --project plugins/bitz-sdd bitz-sdd lint --base 285a7e0c5 --format json` | `0` | `status: "passed_with_warnings"`, `PLAN-CHECK-CHANGED` 警告 1 件のみ（`EXT-CORE-*` / `DOC-CONFIG-*` 診断 0 件） |
| `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" UV_OFFLINE=1 uv run --project plugins/bitz-sdd bitz-sdd doc build --check --format json` | `0` | `status: "passed"`, `checkOnly: true`, `outputDir: "docs"`, `written: []`, `unchanged: 81 files`, `deleted: []`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py` | `0` | `Ran 231 tests in 42.889s` / `OK`（`test_ci_changes.py`・`test_repo_wiring.py`・`test_self_doc_spec.py`・既存 `UnitRunner`・`ArchCheck`・`BranchCoverageCheck` 配線試験を全件通過） |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 285a7e0c5 --config tests/tools/arch-config.json` | `0` | `ArchCheck: 違反 0 件、警告 0 件（基準版 285a7e0c57af）` |
| `python3 plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-045/plan.json` | `0` | `{"status": "valid", "scope": "format-and-declared-consistency", "certifiesQuality": false, "errors": []}` |

## 4. 公式 verify 記録・PR CI ログ記録の照合と確認できなかった範囲

- **公式 verify 記録（`verify-52b62474d2687533ae2bf6f49cde58194e66ff2b.json`）**:
  - 採取対象コミットは `52b62474d2687533ae2bf6f49cde58194e66ff2b`（`status: "passed"`, `exitCode: 0`, `dirty: false`, `Ran 68 tests in 20.035s OK`）。
  - `52b62474d..4ab9eb4b7` の差分は公式 verify 記録・`.spec/journal/TASK-045.md`・`pr-ci-log.md` の追加のみであり、実装・試験・仕様・CI 定義・`docs/` の変更は 0 件、かつ `contextDigest`（`sha256:ca90aeff7fc5c05af78efca9669bddfe9f6faae04444a1feb8e68557c77a02d5`）も `4ab9eb4b7` の再実行結果と完全一致している（`bitz-sdd plan status PLAN-011` でも `verify` 条件は `passed`）。
- **PR #548 CI 実行ログ記録（`pr-ci-log.md`）および確認できなかった範囲**:
  1. 本レビュー実行環境はオフライン・サンドボックス環境のため、GitHub Actions（Run `51088286570` および `51085833126`）の原本ログへ直接接続して `pr-ci-log.md` の転記の真正性を独立照合することはできていない。ただし記録内の数値（`checkedDocumentCount: 60`・`checkedStatementCount: 120`・`unchanged: 81 files`・`Ran 231 tests`）はローカル独立実測値と完全に整合している。
  2. `pr-ci-log.md` の記録対象は 1 コミット前の `b1d5aad4db3abb2777df9ba7a7a29022e6f385d5`（差分は `pr-ci-log.md` 追加のみ）である。本レビュー記録（`diff-review.md`・`review.json`）追加・push 後の最終 CI 通過は、PR #548 マージ前に利用者が確認する必要がある。
  3. PR #548 は `.github/workflows/ci.yml`・`tests/tools/`・`AGENTS.md` を含む通常経路 PR（`run_full=true`）であるため、GitHub Actions 上で実稼働したのは `core-unit` 側の自己適用 3 検査であり、軽量経路ジョブ `spec-check`（`skipped`）および `push`（`main`）・`schedule`・`workflow_dispatch` イベントでの GitHub Actions 実稼働は未発生である（ローカルの `test_repo_wiring.py` による `bash -e` シェル試験で代替検証済み）。
