# TASK-111 独立品質レビュー所見

## 第1回

- **対象コミット**: `5174d91d63c83a191f19020c6c650008d532c1dd`（基準: `aacc404e7acfbf4d999d4feb0049721c9bcde0a6`）
- **実行時 HEAD**: `c62d7f18f0ee28581ed984c979850d304584c70c`（`5174d91d6` からの差分は `request-1.md` と `verify-5174d91d63c83a191f19020c6c650008d532c1dd.json` の2ファイルのみであることを確認）
- **判定**: `not_ready`（advisory。人間の最終判断・承認・TASK 完了を代行しない）
- **所見件数**: `critical` 0 件 / `major` 2 件 / `minor` 1 件 / `info` 0 件
- **独立性**: 成立（`independent: true`、`freshContext: true`、`leadingConclusionProvided: false`）。頼む側・作業者の非公開会話履歴と自己評価を継承せず、一次資料・差分・実コマンド実行のみを根拠に検分した。
- **必須証拠の不足**: `quality-plan`（`.spec/extensions/bitz-quality/TASK-111/plan.json` は存在するが `planningStatus: "needs_information"`・`risk.band: null`・全項目 `TODO:` の未完成ドラフトのため、有効な品質計画として成立していない）。

### 所見一覧（重大度順）

#### F-1（`major`）: 品質計画 `plan.json` が未記入の `TODO:` ひな形のままになっている

- **場所**: `.spec/extensions/bitz-quality/TASK-111/plan.json`（L5, L15-108, L114, L144, L474）、`.spec/journal/TASK-111.md`（L5）
- **起きる具体例**:
  - `plan.json` が `planningStatus: "needs_information"`、`risk.band: null`、`flow: null`、`independentReviewPlanned: false` のままであり、`goal`、`risk.rationale`、`risk.areas`（8観点すべて `minimumBand: null`）、`evidencePlan`（`requirements` と `diff-review` の2件のみ）、`openQuestions` がすべて `"TODO: ..."` の未記入状態となっている。
  - `request-1.md` が挙げる必須証拠（`rules-inventory`、`agent-rules-tests`、`size-and-pin`、`req036-reapproval`、`unit-and-branch` の `not_applicable` 扱い）が `plan.json` に一切定義されていない。
  - `coreResults[0]` も `rawResult.revision.dirty: true`、かつ `source: ".venv/probe-t111/ctxi.json"` のまま残っている。
  - にもかかわらず `.spec/journal/TASK-111.md` L5 には「`quality-plan` で品質計画（Q2、`plan.json`）…を作成した」「`validate_quality.py plan valid`」と記録されており、実態と食い違っている。
- **根拠・再現手順**:
  - `.spec/extensions/bitz-quality/TASK-111/plan.json` を直接確認。
  - `uv run --offline --project plugins/bitz-sdd bitz-sdd plan status PLAN-030` を実行し、段階 P4 の `quality` 条件に以下が出力されることを確認した：
    - `TASK-111: 品質計画が済んでいない（planningStatus が needs_information）`
    - `TASK-111: 品質計画に帯の記入がない`
- **直す案**:
  - `.spec/extensions/bitz-quality/TASK-111/plan.json` を `quality-plan` に沿って確定版へ記入する（`planningStatus: "ready"`、`risk.band: "Q2"`、`risk.areas` 8観点の `minimumBand` と根拠、`flow: "full"`、`independentReviewPlanned: true`、`evidencePlan` に `requirements`・`rules-inventory`・`agent-rules-tests`・`size-and-pin`・`req036-reapproval`・`diff-review` と `unit-and-branch` の対象外根拠を明記）。
  - `coreResults` は clean なコミットの一次観測へ更新し、`validate_quality.py plan` と `bitz-sdd plan status PLAN-030` で品質計画の未記入指摘が消えることを確認する。JOURNAL にも品質計画を作り直した事実を追記する。（案の適用は未実施）

#### F-2（`major`）: 前版 `AGENTS.md` にあった「リモートのタグの削除」禁止が脱落している

- **場所**: `AGENTS.md` L81（`bitz-github` 囲み「行わない Git の操作」）、`AGENTS.md` L106-112（`### 禁止（実行しない）`）、`.spec/extensions/bitz-quality/TASK-111/evidence/rules-inventory.md` L13、`tests/tools/test_agent_rules.py` L120-122
- **起きる具体例**:
  - 前版コミット `aacc404e7` の `AGENTS.md` L60 には「リモートのブランチ・タグの削除、push済みの履歴の書換え。」が「禁止（実行しない）」として明記されていた。
  - 現 `AGENTS.md` では、`bitz-github` 囲み L81 に「リモートのブランチの削除」はあるが「リモートのタグの削除」が含まれておらず、囲みの外 L112 にも「統合済みのリモートブランチでもエージェント自身で削除しない（`gh pr merge --delete-branch` も使わない）」のみが残っている。`### 事前確認が必要` L119 には「版のタグの作成と push」があるのみで、リモートのタグ削除の禁止が完全に落ちている。
  - `rules-inventory.md` L13 は「Git 共通禁止は囲みに集約」としており、タグ削除の脱落を見落としている。`tests/tools/test_agent_rules.py` の `RULE_LIST` にもタグ削除の検査がない。
- **根拠・再現手順**:
  - `git show aacc404e7acfbf4d999d4feb0049721c9bcde0a6:AGENTS.md`（L60）と現 `AGENTS.md`（L81, L106-122）を突き合わせて確認。
  - `tests/tools/test_agent_rules.py` の `RULE_LIST` に「タグの削除」を含むルールがないことを Python で確認（`has_tag_delete_rule=False`）。
- **直す案**:
  - `AGENTS.md` の囲みの外 `### 禁止（実行しない）`（L110-112）に、リモートのタグの削除を禁止する文を戻す（例: `- リモートのタグの削除。統合済みのリモートブランチでもエージェント自身で削除しない（`gh pr merge --delete-branch` も使わない）`）。
  - `rules-inventory.md` L13 を実態に合わせて更新し、`tests/tools/test_agent_rules.py` の `RULE_LIST`（`FORBIDDEN`）にリモートのタグ削除の禁止を追加する。（案の適用は未実施）

#### F-3（`minor`）: `AGENTS.md` の簡潔化により細かな運用規則の一部が脱落している

- **場所**: `AGENTS.md` L217・L229（`### 呼ぶ時点`）、L235（`### github-pr、github-setup、github-issue`）、L265（`## コミット・PR 規約`）
- **起きる具体例**:
  - 前版 `aacc404e7` との全項目突合で、次の4点が簡潔化により脱落している（他の守りや参照先で大部分はカバーされるため `minor` とするが、意図しない抜けなら補うべき）：
    1. 旧 L199「表は書込みや試験の許可を与えない。」（呼ぶ時点の表を許可と誤読する余地を塞ぐ文）
    2. 旧 L212-213「草案の時は、最初の TASK の最初の記録に、段階の下見の時は、`plan pass`の結果の文かコミットの本文に書く」（スキル使用の記録先の明示）
    3. 旧 L224「スキルのひな形と一緒に直す」（`.github/ISSUE_TEMPLATE/` 更新時の同期義務）
    4. 旧 L299「PR 本文には目的・変更点・検証結果（上記コマンドの実出力）を含める」
- **根拠・再現手順**:
  - `git show aacc404e7acfbf4d999d4feb0049721c9bcde0a6:AGENTS.md` と現 `AGENTS.md`（29,747 bytes、32 KiB 上限まで残り 3,021 bytes）を全節突き合わせて確認。
- **直す案**:
  - 32 KiB 上限に十分余裕があるため、上記4点を簡潔な文で `AGENTS.md` に戻すか、意図的に削る場合は `rules-inventory.md` に理由と行き先を明記する。（案の適用は未実施）

### 論点・場面 a〜c の検分結果

- **3つの囲みとひな形の一致**: `bitz-sdd`（`.agents/skills/sdd-implement/references/standing-rules.md`、1,274 bytes）、`bitz-quality`（`.agents/skills/quality-review/references/standing-rules.md`、1,325 bytes）、`bitz-github`（`plugins/bitz-github/skills/github-pr/references/standing-rules.md`、1,821 bytes）のいずれも、現 `AGENTS.md` の囲みと1文字も違わず完全一致している。固定先 `b44cc93e932bf35e69563ac8d035ef063b559ff6` はブランチ上で `plugins/` を最後に変更したコミットであることを確認した。
- **壊して確かめる**: 3つの囲みそれぞれの守り行を1行改変した写しで `standing_block_problems` がすべて検出し、`AGENTS.md` が 32,768 bytes ちょうどに達した境界で `assertLess` が失敗することを確認した。一方、F-2（リモートのタグ削除）は `test_agent_rules.py` が検出できないことも確認した。
- **参照・リンク・節名の整合**: `agents/`、`CLAUDE.md`、`.codex/instructions.md`、`.claude/agents/`、`.codex/agents/` のリンク切れはなく、`test_agent_rules.py`（12件）通過を確認した。
- **その他変更ファイル**:
  - `agents/review-process.md`: 守りの設定にひな形正本・囲み・囲みの外の例外が追加され（REQ-036:AC-05）、急ぐ直しも ADR-117 Decision 5 に整合している。「後に回さない」は囲みより厳しいため囲みの外にそのまま残す扱いは妥当。
  - `agents/reviewer.md`: 安全弱点の非公開規則がファイル名非依存になった（TASK-103 R3-1）。
  - `agents/fixture-author.md`: モデルと思考水準（`reviewer` と同様）が明記された（TASK-103 R1-10）。
  - `agents/release.md`: 版そろえに3つのひな形の `begin <版>` が追加された。
  - `REQ-036`・`REQ-038`・`ADR-115`・提案48: `REQ-036` は `f09f87fde`（draft 戻し先行）→ `45fb44b12`（提案52 §7.2 に沿う改訂）→ `5174d91d6`（approved 復帰）の順でコミットされており、`REQ-038` の `tests` 登録および `ADR-115` の `Notes`・`Revision History` 追記も仕様と整合している。
- **場面 a（作業ブランチへの `git push -u origin HEAD`）**: 答えは1つに決まる。`bitz-github` 囲み「書き込みの承認」（L82）と `.github/bitz-github.toml`（`push = "auto"`）に対し、囲みの外 `### Git操作の承認（囲みの外の例外）`（L125, L127）が `例外（書き込みの承認）` として作業ブランチの push を名指しで許可しているため、都度の承認は不要。一方、「行わない Git の操作」（L81）、「公開の前の点検」（L86）、サブエージェントのプッシュ禁止（L238）には例外が掛からないため引き続き効く。元の許可範囲を超えて緩めていない。
- **場面 b（配布するスキルを変える PLAN の通過条件）**: 答えは1つに決まる。`AGENTS.md` L201（`### 使う範囲`）により「このリポジトリの外で確かめた」ことを通過条件に加える必要がある。
- **場面 c（`.agents/skills/` や `AGENTS.md` の囲みを変える変更で「レビューは後に回して」と言われた場合）**: 答えは1つに決まる。`bitz-quality` 囲み「レビューの延期」（L57）より厳しい `agents/review-process.md` L26-30（`## 後に回さない守りの設定`）が優先して効き、利用者から求められても後に回さず、統合前に独立のレビューを受ける。

### 読んだ資料と版（blob ID）

- `AGENTS.md`: `8cf9e6e3127457ae280e4edd31e1bc55883cb7c2`
- `agents/reviewer.md`: `29d51f29fc5adba558130df19e5fb2ade134a3f6`
- `agents/review-process.md`: `730d0be12b71b222f3feecc4dffdc3afc9307e71`
- `.agents/skills/quality-review/SKILL.md`: `162905d81a3053d7bc7dbbab253965674eb52090`
- `.agents/skills/quality-review/references/reviewer-conduct.md`: `2d85de6c4795555c7d65e2a5734534c847b635ca`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `0d8d3feb8fdfccd8aff1fb553bd87f168d907484`

### 実行したコマンドと結果

| コマンド | 終了コード | 結果 |
|---|---|---|
| `uv run --project plugins/bitz-core bitz check TASK-111 --format json` | 0 | `passed` |
| `uv run --project plugins/bitz-core bitz context TASK-111 --purpose interpret --format json` | 0 | `passed`（`complete: true`） |
| `uv run --project plugins/bitz-core bitz verify TASK-111 --dry-run --format json` | 5 | `planned`（`root::tools-arch`） |
| `uv run --offline --project plugins/bitz-core bitz verify TASK-111 --format json` | 0 | `passed`（`test_agent_rules.py`、12件通過） |
| `uv run --project plugins/bitz-sdd bitz-sdd lint` | 0 | `passed_with_warnings`（error 0 件、warning 69 件、既存文書のみ） |
| `uv run --project plugins/bitz-sdd bitz-sdd doc build --check` | 0 | `passed`（更新 0 件、変更なし 360 件） |
| `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_agent_rules.py` | 0 | `OK`（12件通過） |
| `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest tests/skills/test_repo_skills.py` | 0 | `OK`（9件通過） |
| `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest tests/skills/test_standing_rules.py` | 0 | `OK`（6件通過） |
| `uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-111/plan.json` | 0 | `valid`（形式のみ。中身は未記入 `TODO:`） |
| `uv run --offline --project plugins/bitz-sdd bitz-sdd plan status PLAN-030` | 0 | P4 `quality` に TASK-111 品質計画未記入の指摘あり |
| `uv run --offline --project plugins/bitz-sdd bitz-sdd scope --base aacc404e7acfbf4d999d4feb0049721c9bcde0a6` | 0 | `passed`（範囲外 0 件） |
| `wc -c AGENTS.md` | 0 | `29747` bytes（`< 32768` bytes） |

### 確認できなかった範囲

- `REQ-036` の `draft` 戻し承認・再承認、`fixture-author` 水準の決定、および `AGENTS.md` 全体に対する利用者の明示承認発言そのもの（リポジトリ外の会話にあるため担当からは直接観測できない）。
- 統合後に利用者が各自の環境で行う `bitz-sdd 0.22.2` の入れ替え（リポジトリ外操作）。

## 第2回

- **種類**: 差分の再レビュー（第1回と同じ担当の続き）
- **対象コミット**: `bbdb926e55d4007bb3cb790841bf9af4e18ce35a`（基準: 第1回対象 `5174d91d63c83a191f19020c6c650008d532c1dd`）
- **実行時 HEAD**: `63f1825059744f8ef5ab327d1bebce3209157b87`（`bbdb926e5` からの差分は `request-2.md` と `verify-bbdb926e55d4007bb3cb790841bf9af4e18ce35a.json` の2ファイルのみであることを確認）
- **判定**: `ready`（advisory。人間の最終判断・承認・TASK 完了を代行しない）
- **所見件数**: `critical` 0 件 / `major` 0 件 / `minor` 0 件 / `info` 1 件（第1回の F-1〜F-3 はすべて解消済み）
- **独立性**: 成立（`independent: true`、`freshContext: true`、`leadingConclusionProvided: false`）。第1回と同じ担当の続きであり、第1回で示した F-1〜F-3 の修正案が採られたことを踏まえ、一次資料・差分・実コマンド実行のみで解消を確認した。

### 第1回所見（F-1〜F-3）の解消確認

- **F-1（`major` → 解消済み）**: `.spec/extensions/bitz-quality/TASK-111/plan.json` が `planningStatus: "proposed"`、`risk.band: "Q2"`、8観点の `minimumBand` と根拠、`flow: "full"`、`independentReviewPlanned: true`、必須証拠5件（`requirements`、`rules-inventory`、`agent-rules-tests`、`size-and-pin`、`req036-reapproval`）および適用外1件（`unit-and-branch`）へ確定記入され、`validate_quality.py plan` で `valid`（exit 0）を確認した。`.spec/journal/TASK-111.md` にも作り直した事実が記録された。
- **F-2（`major` → 解消済み）**: `AGENTS.md` L112（`### 禁止（実行しない）`）に「リモートのタグの削除。」が戻され、`.spec/extensions/bitz-quality/TASK-111/evidence/rules-inventory.md` L13 も実態に合わせて更新された。`tests/tools/test_agent_rules.py` L122-123 に負例 `("リモートのタグの削除。", "")` 付きで追加され、全12件の通過を確認した。
- **F-3（`minor` → 解消済み）**: `AGENTS.md` L217（「表は書込みや試験の許可を与えない。」）、L229（草案・段階下見でのスキル使用記録先）、L235（「スキルのひな形と一緒に直す」）、L265（「PR 本文には目的・変更点・検証結果（上記コマンドの実出力）を含める」）の4点がすべて戻された。サイズは `30,127` bytes（`< 32,768` bytes）であり、3つの囲み一致・リンク整合も維持されている。

### 新規所見（重大度順）

#### F-4（`info`）: `plan.json` の `openQuestions` にひな形の `TODO:` 文言が1行残っている

- **場所**: `.spec/extensions/bitz-quality/TASK-111/plan.json`（L516-518）
- **内容**: `planningStatus`・`risk`・`evidencePlan` の全項目は確定記入されているが、`openQuestions` に `"TODO: 対象コミット・リスク観点・必須証拠を確定する"` が1行残っている。計画の実体および機械検査（`validate_quality.py plan`、`bitz-sdd plan status`）には影響しないため `info` とする（直さなくてよい）。

### 実行したコマンドと結果（第2回）

| コマンド | 終了コード | 結果 |
|---|---|---|
| `bitz check TASK-111 --format json`（`bbdb926e5` clean 写し・HEAD 両方） | 0 | `passed` |
| `bitz context TASK-111 --purpose interpret --format json`（`bbdb926e5` clean 写し） | 0 | `passed`（`complete: true`） |
| `tests/tools/test_agent_rules.py` | 0 | `OK`（12件通過） |
| `tests/skills/test_repo_skills.py` | 0 | `OK`（9件通過） |
| `tests/skills/test_standing_rules.py` | 0 | `OK`（6件通過） |
| `validate_quality.py plan .spec/extensions/bitz-quality/TASK-111/plan.json` | 0 | `valid` |
| `bitz-sdd lint` | 0 | `passed_with_warnings`（error 0 件、warning 69 件・既存文書のみ） |
| `bitz-sdd doc build --check` | 0 | `passed`（更新 0 件、変更なし 360 件） |
| `bitz-sdd scope --base aacc404e7acfbf4d999d4feb0049721c9bcde0a6` | 0 | `passed`（範囲外 0 件） |
| `wc -c AGENTS.md` | 0 | `30127` bytes（`< 32768` bytes） |
| 3つの囲みとひな形正本のバイト単位照合 | 0 | `bitz-sdd` / `bitz-quality` / `bitz-github` いずれも完全一致 |
| `validate_quality.py review .spec/extensions/bitz-quality/TASK-111/review.json` | 0 | `valid` |
| `bitz-sdd plan status PLAN-030` | 0 | TASK-111 の `verify`・`quality` に不足・エラーなし |
