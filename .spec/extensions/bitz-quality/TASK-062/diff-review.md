# TASK-062 独立品質レビュー（実装・回 1）

## 1. 対象 commit と判定

- **対象 commit**: `42eed206ed805631aeb90240a07f1204872bdf38`（ブランチ `feat/prop50-w6-lint-diff-warnings`、基準 `4932882d3188451a5ac712b6c310f501128b4b22`）
- **起点**: `REQ-029`、`PLAN-020`、`TASK-062`（品質の帯: `Q2`）
- **判定**: **`ready`**（`advisory: true`、`humanDecisionPending: true`）
- **件数**: `critical`: 0、`major`: 0、`minor`: 0、`info`: 2
- **必須証拠**: 10 / 10 充足（`missingEvidenceIds: []`）
- **独立性**: 成立（`independent: true`、`freshContext: true`、実装担当実行 ID `08bf897d-e90e-470a-ab53-ca1577a35815`、レビュー担当実行 ID `9d639704-ac17-4001-8d16-f744dd637e23`）

### 読んだ手順の blob ID

| 文書 | blob ID |
|---|---|
| `AGENTS.md` | `0b47ba8cb360253dea53ce9dc6d4a6bab141c7ca` |
| `agents/reviewer.md` | `eaf79804e143a9f71617dce69b55884aaa72a550` |
| `agents/review-process.md` | `a1b361da6fedfdf6dbe7b44b2214ca234bae6b9d` |
| `.agents/skills/quality-review/SKILL.md` | `a8cde48262e48cabd8b2dff774acc3ac75dba05c` |
| `.agents/skills/quality-review/references/independence-and-evidence.md` | `532e0e49752cf633d885265493dfa656fd847b9f` |
| `.agents/skills/quality-plan/references/structure-and-tests.md` | `17b0ab9011ded84d832b1f05051a1325f8cbf84f` |

### 依頼文・記録の照合

- `request-1.md` は `agents/review-process.md` §6 の全項目を満たしており、合格を誘導する記載はない。
- `.spec/journal/TASK-062.md` には `sdd-implement` と `quality-plan` の使用記録が明記されており、試験件数・結果の記録も実測と一致した。
- `.worktrees/prop50-w6` に未追跡の `request-1.md` が置かれていたため、同 worktree 上の `bitz check` は `dirty: true` となる。対象コミット `42eed206ed805631aeb90240a07f1204872bdf38` の clean な隔離クローンでも `bitz context TASK-062`・`bitz check TASK-062`・`bitz check --full`・`bitz verify TASK-062` を実行し、すべて `dirty: false`・`passed`（終了コード 0）を確認した。

### 評価を依頼された解釈の確認結果

1. **基準版からの文書内容系 11 種警告算出（`15_lint_diff.md` §3〜§5）**: 妥当。`BaseSnapshot.glossary` は `.spec/glossary/` 直下の通常ファイル（`glossary_file_re` 一致）のみを読み、`lint.py` の `_baseline_diff_items` は `bitz index` を一切起動せず、現行 `EXT-CORE-CHECK-FAILED` 時（`check=False`）は基準版側でも Core 文書を読まず、フロントマターの `status` と `relations.supersedes` から `superseded_ids_from_core_documents` で置換済み ID を算出している。`GLOSSARY-FORBID-TERM` は `forbid_struct_key` により `(termId, matchedWord)` のコードポイント辞書順最小から `(matchedWord, termId)` を決定論的に算出している。
2. **`--only-new-warnings` 未指定時の後方互換・既存スキーマ適合**: 妥当。基準コミット `4932882d` のツリーに対し旧版（`0.16.0`）と新版（`0.17.0`）を実行比較し、終了コード・`status`・全 69 件の `(code, severity, path, line)` が完全一致することを確認した（自然文 `message` 1 件の差異は所見 I2 に記録）。`lint-result.schema.json` は未変更で適合している。
3. **ArchCheck 警告 4 件据え置きと新規純粋核の分離**: 妥当。新規純粋核 `bitz_sdd.lint_diff` は `tests/tools/arch-config.json` の `bitz_sdd.pureCore` に登録され、違反 0 件・警告 0 件・分岐カバレッジ 18/18（100.00%）。既存関数 3 件への警告 4 件（`basever.load_base`・`cli.run`・`GlossaryRules.__init__`）は最小差分追記による既存超過であり、据え置き理由が `arch.md` に明記されている。

## 2. 指摘（重大度順）

### [I1] `info`: 品質計画 `plan.json` にひな形生成時の `openQuestions` TODO 文言が残存

- **場所**: `.spec/extensions/bitz-quality/TASK-062/plan.json:409-411`
- **影響**: `subjectCommit`・`risk.areas`・`evidencePlan` はすべて確定済みであり品質計画の実質や形式検証には影響しないが、未解決の課題が残っているように見える。
- **根拠・再現手順**: `.spec/extensions/bitz-quality/TASK-062/plan.json` の 409〜411 行に `"openQuestions": ["TODO: 対象コミット・リスク観点・必須証拠を確定する"]` が残っている。

### [I2] `info`: `--only-new-warnings` 未指定時の 1 行複数禁止語一致における `message` 自然文の変化（1 件）

- **場所**: `plugins/bitz-sdd/src/bitz_sdd/glossary_rules.py:444-469`
- **影響**: `GLOSSARY-FORBID-TERM` で 1 行に複数禁止語が一致した場合の選択をコードポイント辞書順最小（`forbid_struct_key`）に統一したことで、基準コミット `4932882d` の通常 `lint` 出力で `.spec/technical/TECH-001.md:171` の 1 件のみ `message` が旧版「ケイパビリティ」から新版「Capability」へ変化する。ただし `01_共通契約.md` §6.1 により `message` の自然文は契約の対象外であり、全 69 件の `(code, severity, path, line)`・`status`・終了コードは完全一致している。現行側と基準版側の構造キー一致および決定論性を保証するための正当な動作である。
- **根拠・再現手順**: 基準コミット `4932882d` の隔離クローンに対して旧版（`0.16.0`）と新版（`0.17.0`）の `bitz-sdd lint --format json` を実行比較したところ、69 件の `(code, severity, path, line)` と `status`（`passed_with_warnings`）・終了コード（`0`）は完全一致し、48 番目の `.spec/technical/TECH-001.md:171` のみ `message` が「ケイパビリティ」→「Capability」に変化した。

## 3. 再実行したコマンドとその出力

### 3.1 `unit` 層（UnitRunner）

```text
$ cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py
遮断に当たった試験: 0件、試験ファイル: 0件
----------------------------------------------------------------------
Ran 63 tests in 0.024s

OK
(exit 0)
```

### 3.2 `integration` 層（`tests/bitz-sdd`）

```text
$ cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'
Ran 438 tests in 62.332s

OK
(exit 0)
```

### 3.3 `conformance` 層（受入れ fixture 全件・既定および `--hash-seed 12345`）

```text
$ cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6
1098 件中 1098 件が一致した
(exit 0)

$ cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 12345
1098 件中 1098 件が一致した
(exit 0)
```

### 3.4 `arch`（ArchCheck・BranchCoverageCheck）

```text
$ cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 4932882d3188451a5ac712b6c310f501128b4b22 --config tests/tools/arch-config.json
警告: plugins/bitz-sdd/src/bitz_sdd/basever.py:79 load_base の循環的複雑度が 13 で、10 を超えています
警告: plugins/bitz-sdd/src/bitz_sdd/cli.py:688 run の循環的複雑度が 19 で、10 を超えています。15 を超えているので、関数の分割を検討してください
警告: plugins/bitz-sdd/src/bitz_sdd/cli.py:688 run の引数の数が 6 です（6 以上）
警告: plugins/bitz-sdd/src/bitz_sdd/glossary_rules.py:258 GlossaryRules.__init__ の引数の数が 8 です（6 以上）
ArchCheck: 違反 0 件、警告 4 件（基準版 4932882d3188）
(exit 0)

$ # UnitRunner（bitz-core 340 tests + bitz-sdd 63 tests）で分岐カバレッジ採取後に実行
$ UV_OFFLINE=1 uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base 4932882d3188451a5ac712b6c310f501128b4b22 --config tests/tools/arch-config.json --data <probe>/rev1.coverage
bitz_sdd.lint_diff（plugins/bitz-sdd/src/bitz_sdd/lint_diff.py）: 通った 18 / 全体 18
BranchCoverageCheck: 変えた行の分岐 通った 18 / 全体 18、割合 100.00%（基準版 4932882d3188）
(exit 0)
```

### 3.5 Core `context`・`check`・`verify` および `doc build --check`

- `.worktrees/prop50-w6` 上での `doc build --check`: `status: "passed"`、`written: []`、`diagnostics: []`（exit 0）
- `.worktrees/prop50-w6` 上での `bitz check TASK-062` / `bitz check --full --base 4932882d...`: ともに `status: "passed"`、`diagnostics: []`（ただし未追跡 `request-1.md` により `dirty: true`）
- 対象コミット `42eed206ed805631aeb90240a07f1204872bdf38` の clean 隔離クローン（`.venv/probe-w6-t062-rev1/clean-repo`）での実測:
  - `bitz context TASK-062 --purpose interpret --format json`: `status: "passed"`、`dirty: false`、`resolution.complete: true`、`contextDigest: "sha256:1e0fbfe03028dc6b53ea0b90411fb304fb94238c9d6d0f1df9fc9b473c25952a"`（exit 0）
  - `bitz check TASK-062 --format json`: `status: "passed"`、`dirty: false`、`diagnostics: []`（exit 0）
  - `bitz check --full --base 4932882d3188451a5ac712b6c310f501128b4b22 --format json`: `status: "passed"`、`dirty: false`、`checkedDocumentCount: 232`、`diagnostics: []`（exit 0）
  - `bitz verify TASK-062 --format json`: `status: "passed"`、`dirty: false`、`bitz-sdd`・`unit-sdd` ともに `passed`（exit 0）

### 3.6 追加の見方（自分で再現する・壊して確かめる・前の版と比べる）

- **隔離実地確認（`live-check` 再現）**:
  - `42eed206` vs `4932882d`: 通常 `lint` は 70 件（`passed_with_warnings`）、`--only-new-warnings` は常に残す警告 `PLAN-CHECK-CHANGED`（`.spec/plans/PLAN-020.md`）の 1 件のみ（既存 69 件非表示）。
  - `.spec/decisions/ADR-113.md` 末尾へ禁止語「強い依存」を含む 1 行を追加し `--base HEAD --only-new-warnings` を実行: 新規追加の `GLOSSARY-FORBID-TERM`（`.spec/decisions/ADR-113.md:66`）1 件のみ検出、既存 69 件はすべて非表示。実行前後で `git status --porcelain=v1` と `git rev-parse HEAD` は不変（AC-06）。
- **壊して確かめる（`lint_diff.py` への変異注入 3 件）**:
  - `M1_skip_stage1_exact`（第 1 段完全一致をスキップ）: `test_lint_diff.py` が失敗（exit 1、検出成功）
  - `M2_forbid_first_instead_of_min`（辞書順最小でなく先頭要素を選択）: `test_lint_diff.py` が失敗（exit 1、検出成功）
  - `M3_ignore_path_none`（`path is not None` 判定を削除）: `test_lint_diff.py` が失敗（exit 1、検出成功）
- **前の版と比べる**:
  - 基準コミット `4932882d` に対し旧版（`0.16.0`）と新版（`0.17.0`）の `--only-new-warnings` なし `lint` を比較: `status`・終了コード・全 69 件の `(code, severity, path, line)` が完全一致（自然文 1 件差は所見 I2）。

## 4. 確認できなかった範囲

- GitHub Actions の CI 実行ログ（PR 作成前のため未取得。PR 作成後の最終の証拠で確認する）。
- 利用者による受入れ・統合の最終承認（`humanDecisionPending: true`）。

## 5. 直す案の文

- **I1（任意）**: `.spec/extensions/bitz-quality/TASK-062/plan.json` の `openQuestions` を `[]` に整理する（具体例: 将来 `plan.json` を参照した際に未確定事項が残っていると誤認されるのを防ぐ）。本案は形式上単純な編集であり、レビュー中はリポジトリ内ファイルを変更しない原則のため未適用。
- **I2（対応不要）**: `01_共通契約.md` §6.1 および `15_lint_diff.md` §5 に適合する意図どおりの動作であり、修正は不要。
