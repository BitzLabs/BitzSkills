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
