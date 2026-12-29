# TASK-112 独立レビュー所見

## 第1回

- 対象: `TASK-112` 前半 PR（導入定義・`README.md`・`REQ-038:AC-09` 試験の統合前レビュー）
- 対象コミット: `d9f48381bde12df03fd4c57de57643e6f0712f86`（基準: `3233f9c06a5bcda809d1b96fc1988c1e0c00cceb`、`origin/main`・`skills-v0.1.1` タグ対象。後続コミット `b9255aba5a703a72fc708f061fa4cddc3130a6e0` は verify 記録と第1回依頼文のみ）
- 判定: `ready_with_conditions`
- 件数: `critical: 0` / `major: 0` / `minor: 2` / `info: 0`
- 独立性: 成立（新規の独立文脈で開始。依頼文中の試験件数・通過の記述は検分データとして扱い、一次資料と実実行で独立に確認した）

### 解釈の評価

1. **前半 PR として手順 2 のみを統合対象とする分割**: 妥当。`claude plugin marketplace` / `codex plugin marketplace` は既定ブランチ（`main`）の `.claude-plugin/marketplace.json` を参照するため、手順 2 を統合しなければ手順 3 の「書いた手順のままでの更新確認」を実施できない。`agents/release.md`（手順 6→7）および `TASK-112` Objective（手順 2→3〜5）の順序と一致しており、`TASK-112` の `status` も `open` のままである。
2. **`README.md` の `REQ-038:AC-09` 適合**: 適合。`## 導入` 配下の `### 常に守る決まりの囲み（導入・更新・取り除く時）` に、導入の後・更新の後・取り除く時の3場面と、3つのプラグイン（`bitz-sdd`・`bitz-quality`・`bitz-github`）それぞれの実在する `standing-rules-setup.md` へのリンクが明記されている。
3. **版・タグ参照と承認済み REQ の整合**:
   - `.claude-plugin/marketplace.json` の4プラグインすべてが実在の注釈付きタグ `skills-v0.1.1`（`3233f9c06a5bcda809d1b96fc1988c1e0c00cceb`）を指している。
   - `README.md` の公開の状況・Antigravity 導入・`bitz-sdd` CLI 導入はすべて `skills-v0.1.1` / `bitz-sdd 0.22.2` / `bitz 1.1.0` に揃っており、古い版（`skills-v0.1.0`、`0.22.1`、`1.0.`）の残存はない。
   - `.spec/requirements/REQ-038.md` の変更は `tests[0].covers` への `REQ-038:AC-09` 追加と `## Verification` の記述更新のみで、承認済み `Intent` と `Acceptance Criteria` の意味は変わっていない。
   - `.spec/journal/TASK-112.md` には着手時の `sdd-implement` と品質計画作成時の `quality-plan` の利用が記載されている。

### 条件

- **条件1**（担当: 司令塔 / 内容: 所見 `R1-1` の `plan.json` の `openQuestions` に残存するテンプレート `TODO` を解消する / 期限: 本 PR の統合前、または `TASK-112` 最終レビュー前まで）
- **条件2**（担当: 司令塔 / 内容: 本 PR では `TASK-112` を `done` にせず、`main` 統合後に Objective 手順 3〜5・P3/P4 の stale 採り直しを実施し、`review.json` を含む最終独立レビューを受ける / 期限: `TASK-112` 完了判断の前まで）

### 所見一覧

#### R1-1（`minor`）: `plan.json` の `openQuestions` にテンプレートの `TODO` が残存している

- **場所**: `.spec/extensions/bitz-quality/TASK-112/plan.json` 570–572行（および 560–569行）
- **起きる具体例**: 対象コミット・リスク観点・必須証拠がすでに確定・記入されているにもかかわらず、`openQuestions` に `"TODO: 対象コミット・リスク観点・必須証拠を確定する"` が残っている。また、`evidencePlan` で `priority: "required"` の `stale-refresh` は `notRun` に未記載（`upgrade-and-settings` のみ記載）。
- **根拠**: `.spec/extensions/bitz-quality/TASK-112/plan.json` の直接確認。`validate_quality.py plan` は形式上 `valid` を返すが、一次記録として未確定と誤読される余地がある。
- **直す案**: `openQuestions` の `TODO` を削除して `[]`（または実際の未決事項）に更新する。必要に応じ `notRun` に `stale-refresh`（統合後に実施）も追記する。（案の適用確認は未実施。対象ファイルを変更しない規則のため）

#### R1-2（`minor`）: `test_standing_rules.py` の `readme_problems()` が節の位置と Markdown リンク形式を検査していない

- **場所**: `tests/skills/test_standing_rules.py` 1行、256–265行、319–324行
- **起きる具体例**: `readme_problems()` が `README.md` 全体に対する部分文字列一致のみを行っているため、(a) 囲み手順の節が `## 導入` の外へ移動した場合や、(b) `standing-rules-setup.md` の Markdown リンク記法が壊れてパス文字列だけが残った場合でも試験が通る。また、1行目のモジュール docstring が `AC-01〜AC-06、AC-08` のままで `AC-09` が抜けている。
- **再現手順と根拠**: `.venv/probe-review-task112/` で `README.md` の写しを改変して `readme_problems()` を実行し、以下を確認した（実行後に `.venv/probe-review-task112/` は削除済み）。
  - 6語句・3パスの欠落はすべて検出（`detected=True`）。
  - `[sdd-implement/references/standing-rules-setup.md](plugins/bitz-sdd/skills/sdd-implement/references/standing-rules-setup.md)` をプレーンなパス文字列のみへ置換しても `readme_problems()` は `[]` を返した。
  - `### 常に守る決まりの囲み（導入・更新・取り除く時）` 節を `## 導入` の外（文書末尾）へ移しても `readme_problems()` は `[]` を返した。
- **直す案**: `readme_problems()` で検査対象を `## 導入` 節（次の `## ` まで）に絞り、資料参照は `f"]({ref})"` の存在を確認する（対応する負例を `test_ac09_readme_documents_standing_rules` に追加）。あわせて 1行目の docstring に `AC-09` を追記する。（案の適用確認は未実施。対象ファイルを変更しない規則のため）

### 読んだ資料と版（blob ID）

- `AGENTS.md`: `538bf30f97d394ac4b300daecfb95dd94c3bad99`
- `agents/reviewer.md`: `29d51f29fc5adba558130df19e5fb2ade134a3f6`
- `agents/review-process.md`: `730d0be12b71b222f3feecc4dffdc3afc9307e71`
- `.agents/skills/quality-review/SKILL.md`: `162905d81a3053d7bc7dbbab253965674eb52090`
- `.agents/skills/quality-review/references/reviewer-conduct.md`: `2d85de6c4795555c7d65e2a5734534c847b635ca`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `0d8d3feb8fdfccd8aff1fb553bd87f168d907484`
- `.spec/extensions/bitz-quality/TASK-112/request-1.md`: `8e1664cd1866b3439534a104e81926ed8168a1f9`

### 実行した検査と結果

| コマンド | 終了コード | 結果の要約 |
|---|---:|---|
| `bitz check TASK-112 --format json` | 0 | `passed`（checkedDocumentCount: 12、diagnostics: `[]`） |
| `bitz check --full --format json` | 0 | `passed`（checkedDocumentCount: 296、diagnostics: `[]`） |
| `bitz verify TASK-112 --dry-run --format json` | 5 | `planned`（`root::skills`、`test_standing_rules.py`、安全確認後に実実行） |
| `bitz verify TASK-112 --format json` | 0 | `passed`（7 tests OK、`contextDigest` が `verify-d9f48381b...json` と一致） |
| `bitz-sdd doc build --check`（導入済み `bitz-sdd 0.22.0`） | 0 | `passed`（更新 0 件、変更なし 360 件、削除 0 件） |
| `bitz-sdd scope --base 3233f9c06a5bcda809d1b96fc1988c1e0c00cceb` | 0 | `passed`（範囲外のファイル 0 件） |
| `bitz-sdd lint` | 0 | `passed_with_warnings`（error 0 件、既存の warning 69 件） |
| `tests/skills/test_standing_rules.py` | 0 | 7 tests OK |
| `tests/skills/test_plugin_distribution.py` | 0 | 23 tests OK |
| `tests/tools/test_skills_release_check.py` | 0 | 19 tests OK |
| `python3 tests/tools/skills_release_check.py --base origin/main --target d9f48381bde12df03fd4c57de57643e6f0712f86` | 0 | `status: "checked"`、`from: skills-v0.1.0`、`missed: []` |
| `plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-112/plan.json` | 0 | `status: "valid"`、`errors: []` |
| `.venv/probe-review-task112/` での `readme_problems()` 改変試験 | 0 | 欠落 4 件検出、リンク記法崩れ・節移動の 2 件は未検出（所見 `R1-2`） |

### 確認できなかった範囲

- `skills-v0.1.1` タグ作成・push に関する利用者の明示承認の有無、および GitHub リモート上のタグ実在・CI 結果（オフライン環境のためリモート参照なし）。
- 統合後の `skills-v0.1.0` → `skills-v0.1.1` 更新確認、利用者設定への登録判断、P3/P4 の stale 採り直し（いずれも本 PR 統合後の残作業）。
- `uv run --project plugins/bitz-sdd` 経由の実行および `tests/tools/test_self_*_spec.py`（オフライン環境で `hatchling` の取得ができず失敗したため、導入済み `bitz-sdd 0.22.0` で `doc build --check`・`scope`・`lint` を実行した）。
## 第2回

- 対象: `TASK-112` 完了前最終独立品質レビュー ＋ PLAN-030 P3/P4 前 7 TASK（`TASK-105`〜`TASK-111`）の `stale` 品質証拠再確認
- 対象コミット: `9719b212db0e3e4caec9e0032bfa55921ba9e55f`（基準: `3233f9c06a5bcda809d1b96fc1988c1e0c00cceb`、`skills-v0.1.1` タグ対象。後続コミット `934651a31` は全 8 TASK の `verify-9719b212d.json` 記録と第2回依頼文 `request-2.md` のみ）
- 判定: `ready`
- 件数: `critical: 0` / `major: 0` / `minor: 0` / `info: 0`
- 独立性: 成立（新規の独立文脈で開始。依頼文の記述は検分データとして扱い、一次資料・差分・実実行で独立に確認した）

### 第1回所見の解消確認

1. **R1-1（`minor`、解消済み）**: `.spec/extensions/bitz-quality/TASK-112/plan.json` の `openQuestions` からテンプレート `TODO` が削除されて `[]` となり、`notRun` に `stale-refresh` が追記され、`validate_quality.py plan` が `valid`（`errors: []`）であることを確認した。
2. **R1-2（`minor`、解消済み）**: `tests/skills/test_standing_rules.py` 1行目のモジュール docstring に `AC-09` が追記され、`intro_section()` で `## 導入` 節（次の `## ` まで）へ検査範囲を限定し、`f"]({ref})"` で Markdown リンク記法を検証、負例 2 件（`broken-markdown-link`, `moved-outside-install-section`）が追加されたことを確認した。使い捨てプローブで改変 4 例（見出し欠落・節外移動・リンク崩れ・語句欠落）を投入し、全件検出されることを実測した。

### 完了条件7項目の照合

1. **AC-09 試験登録と `record verify` 通過**: `.spec/requirements/REQ-038.md` に `REQ-038:AC-09` が登録され、`tests/skills/test_standing_rules.py`（7 tests OK）および `verify-9719b212d.json`（`passed`、`dirty: false`）を確認。
2. **P3/P4 前 TASK の verify・品質証拠の採り直し**: `TASK-105`〜`TASK-112` 全 8 件の `verify-9719b212d.json` が `passed`（`dirty: false`）。品質証拠は下記のとおり `TASK-105`, `107`, `108`, `109`, `110`, `111` を独立検分し `revalidated` を記録（`TASK-106` は `x-risk: Q1` のため `review.json` 対象外）、`bitz-sdd plan status PLAN-030` で P3・P4 の `verify`・`quality` とも `stale` 0 件を確認。
3. **版の検査（`checked`）**: `skills_release_check.py --base origin/main --tag skills-v0.1.0 --target 3233f9c06...` および `--base origin/main --target 9719b212d...` がいずれも `status: "checked"`, `missed: []`（exit 0）であることを独立再実行で確認。
4. **前タグから新タグへの更新確認結果**: 提案52 §12 と `evidence/publish-and-settings.md` に、Claude Code 2.1.355・Codex 0.177.4・Antigravity 1.6.4・`bitz-sdd` CLI の `skills-v0.1.0` → `skills-v0.1.1` 更新と取り除き結果（実施経路の違いを含む）が記録されている。
5. **利用者設定登録・1系控えの扱い**: 併存確認結果（未確認の実行時優先順位を含む）、3 CLI とも利用者設定に登録しない利用者決定と理由、Codex 1系控え `~/.codex/backup-bitzskills-v1/` 削除、前後ハッシュ差分 0 件が提案52 §12 と `evidence/publish-and-settings.md` に記録されている。
6. **README と TECH-005 の整合**: `README.md`「確かめた CLI」（2026-12-29 の更新確認、3 CLI の版と未確認 CLI）と `TECH-005.md`（2026-12-28 の導入確認、同一の 3 CLI の版と未確認 CLI）が事実と整合し、`test_plugin_distribution.py`（23 tests OK）を通過している。
7. **品質計画・証拠・独立品質レビュー**: `plan.json`・`diff-review.md`・`review.json` が揃い、`critical`・`major` 指摘 0 件。`.spec/journal/TASK-112.md` に `sdd-implement`・`quality-plan` 利用記録がある。

### P3/P4 前 7 TASK（`TASK-105`〜`TASK-111`）の品質証拠再確認結果

| TASK | リスク帯 | 元 `subjectCommit`（C0） | 関係パス差分件数 | 処置 | 結果 |
|---|---|---|---:|---|---|
| `TASK-105` | Q2 | `5e9121955` | 988 | 946 件は `fixtures/bitz-sdd/` の `0.22.1`→`0.22.2` 版置換のみ、残余は P4 変更。全 8 証拠に `revalidated` 記録（592,867 bytes < 1 MiB） | 有効（`valid`） |
| `TASK-106` | Q1 | — | — | `x-risk: Q1` のため `review.json` 対象外（`verify-9719b212d.json` `passed`） | 対象外 |
| `TASK-107` | Q2 | `5e9121955` | 29 | P4 ひな形追加・版上げ・README/提案52 追記のみ。全 8 証拠に `revalidated` 記録 | 有効（`valid`） |
| `TASK-108` | Q2 | `5e9121955` | 8 | P4 次版公開・`AGENTS.md` 囲み移行・提案52 追記・AC-09 試験追加のみ。全 7 証拠に `revalidated` 記録 | 有効（`valid`） |
| `TASK-109` | Q2 | `35c5b5e04` | 6 | `TASK-110` での `standing-rules.md` 3件補強と `TASK-111`/`112` の AC-07/09 試験登録のみ（レビュー・試験済）。全 6 証拠に `revalidated` 記録 | 有効（`valid`） |
| `TASK-110` | Q2 | `b44cc93e9` | 4 | `REQ-038.md` AC-07/09 試験登録・試験追加・提案52 §12 追記のみ。全 7 証拠に `revalidated` 記録 | 有効（`valid`） |
| `TASK-111` | Q2 | `bbdb926e5` | 2 | `REQ-038.md` AC-09 試験登録と `test_standing_rules.py` AC-09 追加のみ。`requirements` はハッシュ変動した `REQ-038.md` から不変の独立検分記録 `TASK-111/diff-review.md` へ揃えた上で全 7 証拠に `revalidated` 記録 | 有効（`valid`） |

### 読んだ資料と版（blob ID）

- `AGENTS.md`: `538bf30f97d394ac4b300daecfb95dd94c3bad99`
- `agents/reviewer.md`: `29d51f29fc5adba558130df19e5fb2ade134a3f6`
- `.agents/skills/quality-review/SKILL.md`: `162905d81a3053d7bc7dbbab253965674eb52090`
- `.agents/skills/quality-review/references/reviewer-conduct.md`: `2d85de6c4795555c7d65e2a5734534c847b635ca`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `0d8d3feb8fdfccd8aff1fb553bd87f168d907484`
- `.agents/skills/sdd-converge/references/evidence-record.md`: `d13ce6956a72a0dc1cf323b60112e55ab3939063`

### 実行した検査と結果

| コマンド | 終了コード | 結果の要約 |
|---|---:|---|
| `bitz context TASK-112 --purpose interpret --format json`（`9719b212d` clean 写し） | 0 | `passed`（`dirty: false`, `diagnostics: []`） |
| `bitz check TASK-112 --format json`（`9719b212d` clean 写し） | 0 | `passed`（`dirty: false`, `diagnostics: []`） |
| `bitz check TASK-112 --format json` / `bitz check --full --format json`（HEAD `934651a31`） | 0 | いずれも `passed`（`diagnostics: []`） |
| `bitz verify TASK-112 --dry-run --format json` | 5 | `planned`（`root::skills`, `test_standing_rules.py`） |
| `bitz verify TASK-112 --format json` | 0 | `passed`（`diagnostics: []`） |
| `bitz-sdd doc build --check`（`bitz-sdd 0.22.0`） | 0 | `passed`（更新 0 件、変更なし 360 件、削除 0 件） |
| `bitz-sdd scope --base 3233f9c06a5bcda809d1b96fc1988c1e0c00cceb` | 0 | `passed`（範囲外のファイル 0 件） |
| `bitz-sdd lint --format json` | 0 | `passed_with_warnings`（error 0 件、warning 69 件） |
| `tests/skills/test_standing_rules.py` + `test_plugin_distribution.py` + `tests/tools/test_agent_rules.py` | 0 | 42 tests OK |
| `uv run --project plugins/bitz-core python -m unittest -v tests/tools/test_skills_release_check.py` | 0 | 19 tests OK |
| `skills_release_check.py --base origin/main --tag skills-v0.1.0 --target 3233f9c06...` | 0 | `status: "checked"`, `missed: []` |
| `skills_release_check.py --base origin/main --target 9719b212d...` | 0 | `status: "checked"`, `missed: []` |
| `validate_quality.py plan` / `review`（`TASK-105`, `107`〜`112`） | 0 | 全件 `valid`（`errors: []`） |
| `bitz-sdd plan status PLAN-030`（全記録更新後） | 0 | P3 `passed=True passable=True`（全条件 `passed`）、P4 `verify: passed`, `quality: passed`（`stale` 0 件） |

### 確認できなかった範囲

- `skills-v0.1.1` タグ push・3 CLI の更新確認・Codex 1系控え削除に関する利用者の明示承認の有無、および実機での 3 CLI 更新・併存確認・控え削除の再実行（本レビューでは一次記録と差分・自動試験のみを独立確認）。
- GitHub リモート上のタグ実在と CI 実行結果。
