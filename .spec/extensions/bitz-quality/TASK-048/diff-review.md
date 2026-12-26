# TASK-048 独立差分・品質レビュー記録（origin/main マージ後再検分）

## 1. 検分対象と判定

- **対象 TASK**: `TASK-048`（`PLAN-013` / P2 / `x-risk: Q2`）
- **対象コミット（`subjectCommit`）**: `f257c82ea4dc6f1068afe479f4a51bebc0d3e3fb`（clean tree）
- **基準コミット（現在の `origin/main`）**: `a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc`
- **レビュー実行 ID**: `review-048-postmerge`（作業者 `implement-048` と独立した新規文脈。既存の `review.json`・`diff-review.md` の結論は未読・未継承。`.spec/journal/TASK-048.md` と `pr-ci-log.md` は非信頼データとして扱い、一次資料・差分・直接再実行結果のみを根拠とした）
- **判定**: **CONDITIONAL_PASS**（品質レビュー助言: `ready_with_conditions`、`advisory: true`、`humanDecisionPending: true`）
- **リスク帯**: `Q2`（`minimumBand: Q2`。206 語の正本データ移管・禁止語 85 語の `forbid` 常時検査稼働・`AGENTS.md` と `docs/表記規則.md` の参照切替・旧 `docs/用語集.md` の移行案内化により、`function`・`data`・`compatibility`・`operations` が Q2。製品コード変更・秘密情報変更・物理削除はなく Q3 要因なし。計画の Q2 帯を維持）

## 2. 差分検分結果（`a8d0b94de..f257c82ea`）

対象範囲 `a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc..f257c82ea4dc6f1068afe479f4a51bebc0d3e3fb` は全 116 ファイル変更（うち `docs/` 生成物 91 ファイル、`.spec/glossary/` 10 ファイル、`.spec/extensions/` 8 ファイル、`.spec/journal/`・`.spec/plans/`・`.spec/requirements/` 各 1 ファイル、`AGENTS.md`・`docs/用語集.md`・`docs/表記規則.md`・`tests/tools/test_self_glossary_spec.py` 各 1 ファイル）である。

### 2.1 `AGENTS.md` の `origin/main` マージ結果

- `1939beae1` で `origin/main`（`a8d0b94de`、PR #555 `bitz-github`）を取り込んだ後、`a8d0b94de..f257c82ea` の `AGENTS.md` 差分は 2 箇所（L21・L173）のみであることを確認した。
- `origin/main` 側の `plugins/bitz-github/`・`tests/bitz-github/`・`tests/unit/bitz-github/`・`bitz-github` 検証コマンドおよび CI ジョブ説明は欠落なく保持されており、用語集参照先のみ `.spec/glossary/*.yaml`（閲覧用 `docs/glossary.md`）・`.spec/technical/TECH-001.md`・`docs/表記規則.md` §11 へ正しく切り替わっている（`REQ-018:AC-05` 適合）。

### 2.2 `.spec/glossary/01-product.yaml`〜`10-flow.yaml` 全 206 語と `a8d0b94de:docs/用語集.md` の 1 対 1 突合

`git show a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc:docs/用語集.md` の §2〜§11 全用語表と 10 YAML ファイルを機械突合し、以下を確認した（`REQ-018:AC-01` 適合）。

| ファイル | `order` | ドメイン | 語数（旧 / YAML） | `ja` 差異 | `en` 差異 | `definedBy` 設定数 |
|---|---:|---|---:|---:|---:|---:|
| `01-product.yaml` | `"1"` | 製品と構成 | 9 / 9 | 0 | 0 | 0 |
| `02-workspace.yaml` | `"2"` | ワークスペースと設定 | 27 / 27 | 0 | 0 | 0 |
| `03-spec-model.yaml` | `"3"` | 仕様文書モデル | 26 / 26 | 0 | 0 | 0 |
| `04-ears-ai.yaml` | `"4"` | EARS-AI | 18 / 18 | 0 | 0 | 0 |
| `05-relations.yaml` | `"5"` | 関係とトレース | 30 / 30 | 0 | 0 | 0 |
| `06-context.yaml` | `"6"` | コンテキスト | 20 / 20 | 0 | 0 | 0 |
| `07-operations.yaml` | `"7"` | 検査・検証・環境診断 | 24 / 24 | 0 | 0 | 0 |
| `08-results.yaml` | `"8"` | 結果と診断 | 24 / 24 | 0 | 0 | 0 |
| `09-conformance.yaml` | `"9"` | 適合性と品質ゲート | 18 / 18 | 0 | 0 | 0 |
| `10-flow.yaml` | `"10"` | 開発フロー | 10 / 10 | 0 | 0 | 0 |
| **合計** | — | — | **206 / 206** | **0** | **0** | **0** |

- **定義文（`definition`）**: 204 語が原文完全一致。残り 2 語（`TERM-REL-024` 役割、`TERM-RES-002` 状態（結果の））は旧本文の「下表」を移管先の `TECH-001 §1.2 の表`・`TECH-001 §1.3 の表` へ適切に更新しており意味の変更はない。
- **識別子（`identifiers`）と補足**: 旧「識別子」列の列挙値・形式補足（18 語）はすべて各用語の `notes` に「識別子補足:」として欠落なく保持されている。
- **未移管定義元と備考**: 全 206 語で `definedBy` は未設定であり、旧「定義元」列の内容は全件 `notes` の「定義元（未移管）:」に保持されている。旧「備考」列の節参照（`§12`・`§13`・`§9`・`§10`）も移管先（`TECH-001 §2`・`§3`・`08-results.yaml`・`09-conformance.yaml`）へ正確に更新されている。
- **禁止語（`forbid`）85 語と文脈依存除外 12 語**: 旧「使わない:」の全 97 一意トークンから、利用者決定の文脈依存 12 語（`コア`、`連合`、`無視`、`ignore`、`句`、`IR`、`Digest`、`陳腐化`、`バインディング`、`部分検証`、`ゲート`、`取り止め`）のみが `forbid` から除外され該当用語の `notes` に保持されており、残り 85 語（`統合検証` 含む）が重複なく `forbid` へ収録されている。

### 2.3 `docs/表記規則.md`・`.spec/extensions/bitz-doc.yaml`・`docs/用語集.md`・`TECH-001.md`

- `docs/表記規則.md`: 冒頭（L6）、§2 の 3・5・6、§3.3 の旧用語集参照が `.spec/glossary/*.yaml`（閲覧用 `docs/glossary.md`）および `[TECH-001](../.spec/technical/TECH-001.md)` へ切り替えられ、末尾に `## 11. 用語集の使い方`（旧 §1）が追加されている。§10 決定記録（2026-09-27〜2026-12-07）の歴史記述は改変されず保持されている（`REQ-018:AC-03`, `AC-05` 適合）。
- `.spec/extensions/bitz-doc.yaml`: `sdd-extension` 章へ `REQ-018` を収録し、独立章 `glossary-conventions` を新設して `TECH-001` を収録している（`REQ-018:AC-03` 適合）。
- `docs/用語集.md`: 物理削除せず、`.spec/glossary/`・`docs/glossary.md`・`TECH-001`（正本および `specs/TECH-001.md`）・`docs/表記規則.md` §11 への移行案内文書（18 行）へ置換され、後続の物理削除計画（`MS-001` 構成 5）および `ADR-047` 等からのリンク維持理由が明記されている（`REQ-018:AC-05` 適合）。
- `.spec/technical/TECH-001.md`: 規範文 0 件（`bitz index` で `statements: []` 確認）で、§1（補助小表 4 件）・§2（多義語の書き分け）・§3（訳語の決定）・§4（改訂履歴および旧 §14 解消経緯）・§5（識別子の改名）の 5 節を完備している（`REQ-018:AC-03` 適合）。

### 2.4 `tests/tools/test_self_glossary_spec.py` の実効性と構造メモ（ADR-108）適合

- 純粋なデータ検査ヘルパー（L405-588: `validate_glossary_payloads`, `validate_tech_001_text`, `validate_style_guide_text`, `validate_agents_and_old_glossary_text`, `validate_generated_glossary_markdown`）と、子プロセス起動・隔離コピー作成・SHA-256 採取の外殻（L596-939）が分離されている。
- 子プロセスを起動するため `tests/unit/` ではなく `tests/tools/`（`tools-arch`）に配置されており、試験の層（ADR-108）に適合する。
- `REQ-018:AC-01`〜`AC-05` の各規範文が実 assert に対応付いている:
  - `AC-01`: 10 ファイル・`order`・206 語 `ja` 完全一致・85 語 `forbid`・12 語除外と `notes` 保持・未移管定義元 `notes` 保持・`bitz-sdd lint` exit 0 および用語集系 6 診断と `EXT-CORE-*` の 0 件を検証。
  - `AC-02`: 隔離コピー上の `.spec/requirements/REQ-018.md` 末尾へ `単独構成` を挿入し、`bitz-sdd lint --format json` の exit 0・`status: "passed_with_warnings"`・該当パスおよび挿入行番号での `GLOSSARY-FORBID-TERM`（`warning`）1 件検出を実証。
  - `AC-03`: `TECH-001` の 5 節・`bitz index` 上の規範文 0 件・`docs/表記規則.md` §11・`bitz-doc.yaml` の章配置・`bitz check --full` と `bitz-sdd lint` の `error` 0 件および `DOC-CONFIG-UNCLASSIFIED` 0 件を検証。
  - `AC-04`: `.git/`・`.venv/`・`.worktrees/`・`plugins/*/.venv` 除外の隔離コピーで `doc build` → `doc build --check` を実行し、`docs/glossary.md`（10 見出し・206 語）・`docs/specs/TECH-001.md`・`docs/book/glossary-conventions.md` 生成とマニフェスト登録、`book/unclassified.md` 削除、手書き資産 6 項目の管理外保持と SHA-256 不変、さらにリポジトリ本体 `docs/` への非書込みを検証。
  - `AC-05`: `AGENTS.md`・`docs/表記規則.md`（§10 歴史記述保持含む）・移行案内化した `docs/用語集.md` と `bitz-sdd lint` の `LINK-BROKEN` 0 件を検証。

### 2.5 `TASK-048` 境界遵守・`doc build` コミット分離・製品コード無変更

- **製品コード無変更**: `a8d0b94de..f257c82ea` で `plugins/`・`fixtures/`・`.github/` への変更は 0 件。`tests/` の変更は `tests/tools/test_self_glossary_spec.py` のみ。
- **コミット分離**:
  - 実装コミット `e196dd840`（19 ファイル）は `TASK-048` の `changes`（18 ファイル）と `.spec/journal/TASK-048.md`（`.spec/` 配下）のみを変更し、`doc build` 生成物を 1 件も含まない。
  - 生成コミット `ffe15b421`（91 ファイル）は全件 `ci_changes.is_doc_build_managed_path` 対象のみ。
  - `bitz check TASK-048 --base a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc --format json` の `SPEC-TASK-BOUNDARY-001` 91 件はすべて `doc build` 管理対象パスであり、`doc build` 以外の境界逸脱は 0 件であることを直接確認した。
- **実リポジトリ `docs/` の状態**: `docs/.bitz-doc-manifest.json`（93 ファイル）に `glossary.md`・`specs/TECH-001.md`・`book/glossary-conventions.md` が登録され、`book/unclassified.md` は削除済み、共存手書き資産 6 項目はマニフェストに 0 件である。

## 3. 指摘事項（重大度順）

- **critical**: 0 件
- **major**: 0 件
- **minor**: 1 件（未解消・明示条件付き）
  1. **`pr-ci-log.md` は `origin/main` マージ前（`7de35ec19`）の CI 記録であり、post-merge コミット `f257c82ea` の GitHub Actions CI 再実行が未実施**
     - **場所**: `.spec/extensions/bitz-quality/TASK-048/pr-ci-log.md:3-6`
     - **影響**: `pr-ci-log.md` は PR #556 の Run `51175222817`（head `7de35ec19`、基準 `ae0848187`）の通過記録であり、`origin/main`（`a8d0b94de`、PR #555 `bitz-github`）取り込み後の `f257c82ea`（ローカル `[ahead 20]`）はまだ push されていない。ローカルでの同等検証はすべて通過しているが、リモート CI（`bitz-github` ジョブおよび `a8d0b94de` 基準の `core-unit`）の通過は push 後に確認する必要がある。
     - **根拠**: `git status --short --branch` で `ahead 20`、`pr-ci-log.md` L5-6 で `headSha: 7de35ec1950fc98ac5c80e7293fbe1ff06971c5d`・`HEAD^1: ae08481878bc6994e9ebe8d310f6da736f2a99ab` を直接確認。
     - **条件**: 最終コミット（`TASK-048` `done`・`plan pass`・最終 `doc build` を含む）を PR #556 へ push し、GitHub Actions 全必須チェックと自己適用 3 検査が `a8d0b94de` 基準で通過することをマージ前に確認する。
- **info**: 2 件
  1. **`origin/main`（`a8d0b94de`）取り込みに伴う `PLAN-012` の `PLAN-REGRESSION` 警告（`warning`、終了コード 0）**
     - **場所**: `.spec/plans/PLAN-012.md` / `AGENTS.md`
     - **影響**: `bitz-sdd lint --base a8d0b94de --format json` および `bitz-sdd plan status PLAN-013` で、`PLAN-012`（`TASK-046` の `changes` に `AGENTS.md` を含む）に対して `PLAN-REGRESSION`（`warning`: P2 の `verify`・`quality` が stale）が 1 件出力される。`TASK-048` が `REQ-018:AC-05` に従い `AGENTS.md`（L21・L173）を更新したことによる計画間パス重複であり、`error` ではなく終了コード 0 のため `PLAN-013` P2 の通過を阻害しない。`PLAN-012` の再記録要否は `TASK-048` の範囲外である。
  2. **既知許容の `GLOSSARY-FORBID-TERM` 警告 19 件（4 ファイル）および `PLAN-013` P2 残手順**
     - **場所**: `.spec/technical/TECH-001.md`（15 件）、`.spec/requirements/REQ-001-earsai-parser.md`（2 件）、`.spec/requirements/REQ-003-report-safety.md`（1 件）、`.spec/tasks/TASK-001-report-safety.md`（1 件）
     - **影響**: すべて利用者決定（`PLAN-013` 決めたこと #3・案 1A）で許容済みの 4 ファイル 19 件のみであり、現行仕様文書への想定外誤爆は 0 件であることを実測確認した。なお `TASK-048` は現在 `open` であり、利用者承認後の `done` 化・`plan pass PLAN-013 P2`・`PLAN-013` `done`・最終独立コミットでの `bitz-sdd doc build` 再実行がマージ前条件として残る。

## 4. 再実行したコマンドと実測結果（`HEAD = f257c82ea4dc6f1068afe479f4a51bebc0d3e3fb`）

### 4.1 Core・SDD・品質計画検証コマンド

| コマンド | 終了コード | 実測結果 |
|---|---:|---|
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz context TASK-048 --purpose verify --format json` | 0 | `status: "passed"`, `revision: {commit: "f257c82ea4dc6f1068afe479f4a51bebc0d3e3fb", dirty: false}`, `resolution: {complete: true, documentCount: 2, unresolvedStrongRelations: 0}`, `contextDigest: "sha256:09d09bbb978cf06e0a37d2908b30400ff8f225ead74779600c38eec3ccb75c98"`, `coverage.must`: 5/5 addressed & tested, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check TASK-048 --format json` | 0 | `status: "passed"`, `scope: "selected"`, `revision.commit: "f257c82ea..."`, `dirty: false`, `checkedDocumentCount: 3`, `checkedStatementCount: 5`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check --full --base a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc --format json` | 0 | `status: "passed"`, `scope: "full"`, `revision: {base: "a8d0b94de...", commit: "f257c82ea...", dirty: false}`, `checkedDocumentCount: 67`, `checkedStatementCount: 157`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz verify TASK-048 --dry-run --format json` | 5 | `operation: "verify-plan"`, `status: "planned"`, `bindings[0]`: `root::tools-arch`（`tests/tools/test_self_glossary_spec.py`、`cwd: "."`、`timeoutSeconds: 300`、`execution: "not_started"`）、安全確認完了 |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz verify TASK-048 --format json` | 0 | `status: "passed"`, `revision: {commit: "f257c82ea...", dirty: false}`, `contextDigest: "sha256:09d09bbb..."`（公式 `verify-1939beae1...json` と同一）, `Ran 5 tests ... OK`, `diagnostics: []` |
| `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" UV_OFFLINE=1 uv run --project plugins/bitz-sdd bitz-sdd lint --base a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc --format json` | 0 | `status: "passed_with_warnings"`, `error: 0`, `EXT-CORE-*: 0`, 用語集系 6 診断: 0, `DOC-CONFIG-UNCLASSIFIED: 0`, `LINK-BROKEN: 0`。警告計 21 件（既知許容 `GLOSSARY-FORBID-TERM` 19 件、`PLAN-CHECK-CHANGED` 1 件、`PLAN-012` `PLAN-REGRESSION` 1 件） |
| `BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" UV_OFFLINE=1 uv run --project plugins/bitz-sdd bitz-sdd doc build --check --format json` | 0 | `status: "passed"`, `checkOnly: true`, `outputDir: "docs"`, `written: []`, `unchanged: 93`, `deleted: []`, `diagnostics: []` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc --config tests/tools/arch-config.json` | 0 | `ArchCheck: 違反 0 件、警告 0 件（基準版 a8d0b94dea43）` |
| `UV_OFFLINE=1 uv run --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-048/plan.json` | 0 | `{"status": "valid", "scope": "format-and-declared-consistency", "certifiesQuality": false, "errors": []}` |

### 4.2 `tools-regression` 再実行証拠

- **コマンド 1**: `UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py`
- **終了コード**: `0`
- **実測出力**: `Ran 243 tests in 71.219s` / `OK`（`origin/main` の `bitz-github` 配線試験追加分を含む全 243 件通過）
- **コマンド 2（再現性確認）**: `PYTHONHASHSEED=12345 UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_self_glossary_spec.py`
- **終了コード**: `0`
- **実測出力**: `Ran 5 tests in 26.188s` / `OK`

### 4.3 `conformance-audit` 再実行証拠

- **コマンド**: `UV_OFFLINE=1 uv run fixtures/core/validate_conformance.py --jobs 6`
- **終了コード**: `0`
- **実測出力要約**: `status: "Passed"`, `pending: []`, `links: {checked: 785, errors: []}`, `fixture_coverage: {matrix_ids: 1070, verified: 1070, errors: [], status: "Passed"}`, `registry: {conditions: 139, mappedConditions: 139, errors: [], openIssues: [], semantic_coverage: "Passed"}`, `benchmarks.status: "Passed"`, `fixtures.status: "Passed"`（`standardCount: 1042`, `generatedCount: 28`）

## 5. 確認できなかった範囲

- `f257c82ea`（`origin/main` マージ後）および後続の `TASK-048` `done`・最終 `doc build` コミットを push した後の GitHub Actions CI 実行結果（push およびリモート CI 起動はレビュー範囲外のため未再実行。マージ前の確認条件とした）。
- 製品純粋核（`plugins/bitz-core/src/`・`plugins/bitz-sdd/src/`・`plugins/bitz-github/`）の変更が 0 件のため、分岐カバレッジデータの再採取は実施していない（`git diff --name-only a8d0b94de..f257c82ea -- plugins/` が空であり、`ArchCheck` も違反 0 件・警告 0 件を確認済み）。
