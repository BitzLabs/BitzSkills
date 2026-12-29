# TASK-131 第1回 独立品質レビュー所見

## 1. 概要と判定

- **対象 TASK**: `TASK-131`（`PLAN-030` P5、リスク帯 `Q2`）
- **対象コミット**: `aafc919146383d1322f63dc93dd1016620930875`
- **基準コミット**: `df309b27638aa452eac4027f8ec9ca27a7e76b2f`
- **検分時点の作業ツリー HEAD**: `91745ac6e1e76469e17225bb20ae213bdb29eef4`（対象コミットに対し、`verify-aafc919146383d1322f63dc93dd1016620930875.json`、JOURNAL 追記、`request-1.md` のみを追加。対象成果物の変更なし）
- **独立性**: 成立（`independent: true`）。作業者・頼む側と別の新しい文脈で開始し、作業者の非公開会話履歴および評価結論を前提として引き継いでいない。依頼文に不足項目や合格を誘導する記述はなかった。
- **判定**: `ready_with_conditions`（advisory な受入れ助言であり、利用者の承認・TASK 完了・出荷許可ではない）
- **所見件数**: `critical`: 0、`major`: 0、`minor`: 0、`info`: 2

## 2. 所見（重大度の高い順）

### [INFO-1] 固定先コミットの種別と PR 統合方式の制約

- **重大度**: `info`
- **場所**: `.spec/tasks/TASK-131.md` L25、`.agents/skills-pin.json` L3、`docs/04.提案資料/48_スキルのこのリポジトリへの反映.md` L199
- **具体例**: `TASK-131.md` の Objective 冒頭に「TASK-129〜TASK-130 を統合した `main` の正本コミットへ」とあるが、実際の固定先 `74228961063e3993f53c4bb5c29981c69ff533d8` は作業ブランチ `spec/plan-030-p5-tasks` 上のコミットである。
- **根拠**: `agents/skills.md`（「固定先がその PR のブランチのコミットなら、マージコミットで統合する」）、`TASK-131.md` L30、提案48 §7 L199 の記述と整合しており、`REQ-006`・`REQ-038` の違反ではない。ただし PR 統合時に rebase merge や squash merge を誤って選ぶと `74228961063e3993f53c4bb5c29981c69ff533d8` が履歴から失われ `test_repo_skills.py` が失敗する。
- **対応案**: 成果物の修正は不要。PR 統合時の条件（マージコミット統合と統合直前の `plugins/` 差分 0 再確認）として明示する。

### [INFO-2] `bitz-sdd lint` の `PLAN-REGRESSION` 警告（既知・次段対応）

- **重大度**: `info`
- **場所**: `.spec/plans/PLAN-030.md`
- **具体例**: `bitz-sdd lint --only-new-warnings --base df309b27638aa452eac4027f8ec9ca27a7e76b2f --format json` で `status: "passed_with_warnings"` となり、`PLAN-REGRESSION`（P3 の verify/quality が stale、P4 の verify が stale・quality が failed）が 1 件出力される。
- **根拠**: `AGENTS.md` と `.agents/` の更新により通過済み段階の関連ファイルが変わったための既知の回帰であり、次段 `.spec/tasks/TASK-133.md`（L53, L62）で P3〜P5 の verify と品質証拠を採り直す計画であることを一次文書で確認した。
- **対応案**: 本 TASK での修正は不要。P5 通過前の `TASK-133` で解消する。

## 3. 検分結果と実施した見方

依頼文が選んだ 3 つの見方（「悪い読み方を探す」「壊して確かめる」「前の版と比べる」）をすべて実施し、加えて「自分で再現する」「記録を事実と突き合わせる」を実施した。

1. **要求適合と独立再現（自分で再現する）**:
   - **REQ-006:AC-01**: 対象コミット `aafc91914` の `.agents/skills/`（7 スキル）、`.agents/schemas/`、`.agents/examples/` の全 37 ファイルについて、`git ls-tree` のモード・blob OID を `74228961063e3993f53c4bb5c29981c69ff533d8` の正本と独立に比較し、不一致 0 件を確認した。
   - **REQ-006:AC-02**: `.claude/{skills,schemas,examples}` および `.codex/{skills,schemas,examples}` がすべて `../.agents/<同名>` を指す相対パスのシンボリックリンクとして維持されていることを確認した。
   - **REQ-006:AC-03**: `.agents/skills-pin.json` が 40 桁の小文字 16 進コミット ID `74228961063e3993f53c4bb5c29981c69ff533d8`、7 スキルの名前と正本パス、Core 版 `1.1.0`（タグ `v1.1.0`）を保持していることを確認した。
   - **REQ-006:AC-04**: `AGENTS.md` L245-249 の導入コマンドと版表示例が、Core `v1.1.0`（`bitz 1.1.0`）、`bitz-sdd` 固定コミット `74228961063e3993f53c4bb5c29981c69ff533d8`（`bitz-sdd 0.22.3`）と一致することを確認した。
   - **REQ-038:AC-07**: `AGENTS.md` の 3 つの囲み（`bitz-sdd` 0.22.3、`bitz-quality` 0.1.10、`bitz-github` 0.1.2）が、対象コミットで読むスキルのひな形と全文一致することを確認した。
   - **AGENTS.md の差分と上限**: `df309b276..aafc91914` の `AGENTS.md` 差分は 3 行のみ（L18 囲み開始目印 `0.22.2`→`0.22.3`、L246 導入コマンドのコミットハッシュ、L249 版表示例 `0.22.2`→`0.22.3`）であり、守りの文言や囲みの外の規則に変更・弱体化はない。ファイルサイズは 30,127 バイトで Codex 読み込み上限（32,768 バイト）に収まる。
   - **正本との差分および急ぐ直し**: `742289610..aafc91914` および `742289610..HEAD` で `plugins/` の差分は 0 件。`agents/review-process.md` の「急ぐ直し」は「今はない。」であることを確認した。
2. **前の版と比べる**:
   - 旧固定先 `b44cc93e932bf35e69563ac8d035ef063b559ff6` と新固定先 `74228961063e3993f53c4bb5c29981c69ff533d8` の間の `plugins/` 変更 4 ファイル（`sdd-converge/SKILL.md`、`sdd-implement/SKILL.md`、`sdd-implement/references/extension-cli.md`、`sdd-implement/references/standing-rules.md`）と、`df309b276..aafc91914` の `.agents/` 変更 4 ファイルが完全に 1 対 1 で一致することを確認した。
3. **壊して確かめる**:
   - (a) `AGENTS.md` の `bitz-sdd` 囲み開始目印を `0.22.2` に戻した写しで `test_agent_rules.standing_block_problems` が不一致を検出することを確認した。
   - (b) `AGENTS.md` の `bitz-sdd` 導入コマンドのコミットを `b44cc93e...` に戻した写しで `test_repo_skills.install_line_violations` が 246 行目の不一致を検出することを確認した。
   - (c) 使い捨ての置き場 `.venv/probe-review-task-131/mutated_copy/extension-cli.md` に 1 バイト末尾追記した写しを作成し、正本 blob とのバイト列一致検査が `False`（不一致）になることを確認した。
4. **悪い読み方を探す・記録を事実と突き合わせる**:
   - `TASK-131` の `changes` 境界を `bitz-sdd scope --base df309b276...` で確認し、`outside: []`、`outsideWorkspace: []` を確認した。
   - `.spec/journal/TASK-131.md` に、レビュー時点までに呼ぶスキル（`sdd-implement`、`quality-plan`）の使用が記載されていることを確認した。
   - 提案48 §7 の記述が旧/新コミット ID・変更スキル・版・マージコミット統合の理由と整合していることを確認した。
   - 必須証拠 3 件（`quality-plan`、`pin-and-rules-tests`、`requirements`）が揃い、リスク帯 `Q2` は守りの設定更新として妥当であることを確認した。

## 4. 残る条件（`ready_with_conditions`）

1. **マージコミット統合と統合直前の正本差分 0 再確認**
   - **担当**: 司令塔
   - **内容**: 固定先 `74228961063e3993f53c4bb5c29981c69ff533d8` は作業ブランチ上のコミットであるため、PR は rebase/squash ではなくマージコミットで統合し、統合承認を求める直前に `74228961063e3993f53c4bb5c29981c69ff533d8..HEAD` の複製対象正本（`plugins/`）に差分がないことを再確認する。
   - **期限・判断点**: PR 統合の承認を求める直前および統合時。
2. **PR の CI 完了後の最終の証拠レビュー**
   - **担当**: 司令塔・reviewer
   - **内容**: `agents/review-process.md` に従い、Q2 TASK として PR の CI 完了後に最終の証拠のレビューを受ける。
   - **期限・判断点**: PR 統合前。

## 5. 読んだ資料と版（blob ID）・実行した検査

### 読んだ資料（作業ツリー HEAD 時点の blob ID）

- `AGENTS.md`: `086d65bec15cc09eb58ccf7d2304dc190c420006`
- `agents/reviewer.md`: `29d51f29fc5adba558130df19e5fb2ade134a3f6`
- `agents/review-process.md`: `730d0be12b71b222f3feecc4dffdc3afc9307e71`
- `agents/skills.md`: `0fc71e2f9429758b9b4ebb1f8f5152b0ca9daf96`
- `.agents/skills/quality-review/SKILL.md`: `162905d81a3053d7bc7dbbab253965674eb52090`
- `.agents/skills/quality-review/references/reviewer-conduct.md`: `2d85de6c4795555c7d65e2a5734534c847b635ca`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `0d8d3feb8fdfccd8aff1fb553bd87f168d907484`
- `.spec/tasks/TASK-131.md`: `f763132f8e9900867f8a8307c526df7e60b5b573`
- `.spec/tasks/TASK-133.md`: `5e23dc39f68fa2c892701d5e8354680db7dacc7a`
- `.spec/requirements/REQ-006.md`: `6c33e8f0cc295cc3494232ba1701d3661d4de1e9`
- `.spec/requirements/REQ-038.md`: `9c155748fb302b6a86566343aa50b1a665c43460`
- `.spec/plans/PLAN-030.md`: `bf357c53ee757b1e1b3ad037aed91ee3090537db`
- `.spec/journal/TASK-131.md`: `3c1fd7acff0deda0d2774cd6c2721c3cef870d09`
- `.spec/extensions/bitz-quality/TASK-131/plan.json`: `fb321d7db733afa3cab07c3be6d54c167b184166`
- `.spec/extensions/bitz-quality/TASK-131/request-1.md`: `c2fbfe364dad0ff06711da9eb0cae86c0721de96`
- `.spec/extensions/bitz-sdd/TASK-131/observations/verify-aafc919146383d1322f63dc93dd1016620930875.json`: `266e86dbcc6ae89c3b027a772a5b7915365272a9`
- `.agents/skills-pin.json`: `960c32cae6ced6f64aeedece9c8ce98c6e7dab3f`
- `docs/04.提案資料/48_スキルのこのリポジトリへの反映.md`: `7dc909885fd9eda328dd0ce0de3f5574c2ffa84d`
- `tests/skills/test_repo_skills.py`: `355fc1c79dc84aaa902ef4af380d75237eac63a9`
- `tests/tools/test_agent_rules.py`: `5055117072050971dee4a3996fbbe999798c8bfd`

### 実行した検査と結果

- `bitz check TASK-131 --format json`（HEAD `91745ac6e` および対象コミット `aafc91914` の使い捨てクローン両方） → 終了コード `0`（`status: "passed"`, `checkedDocumentCount: 20`, `checkedStatementCount: 22`, `diagnostics: []`）
- `bitz context TASK-131 --purpose interpret --format json`（HEAD `91745ac6e` および対象コミット `aafc91914` の使い捨てクローン両方） → 終了コード `0`（`status: "passed"`, `resolution.complete: true`）
- `bitz verify TASK-131 --dry-run --format json` → 終了コード `5`（`operation: "verify-plan"`, `status: "planned"`, `bindings`: `root::skills`・`root::tools-arch`）
- `bitz-sdd lint --only-new-warnings --base df309b27638aa452eac4027f8ec9ca27a7e76b2f --format json` → 終了コード `0`（`status: "passed_with_warnings"`, `PLAN-REGRESSION` 1 件）
- `bitz-sdd scope --base df309b27638aa452eac4027f8ec9ca27a7e76b2f --format json` → 終了コード `0`（`status: "passed"`, `outside: []`, `outsideWorkspace: []`）
- `UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src:$PWD/plugins/bitz-sdd/src:$PWD/tests/skills:$PWD/tests/tools" uv run --offline --project plugins/bitz-sdd python -m unittest -v test_repo_skills test_standing_rules test_agent_rules` → 終了コード `0`（28 件 OK）
- `uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-131/plan.json` → 終了コード `0`（`status: "valid"`, `errors: []`）
- 独立スクリプトによる `aafc91914:.agents/` と `742289610:plugins/` の 37 ファイル比較・旧/新固定先差分比較・壊して確かめる検証 3 種 → 終了コード `0`（不一致 0、欠陥検出 3/3）

## 6. 確認できなかった範囲

- `AGENTS.md` の 3 行変更に対する利用者の事前承認の事実（JOURNAL・提案48 §7 への記載はあるが、独立レビュー担当からは利用者の会話履歴を直接確認できないため、利用者の最終判断時に確認する）。
- PR 統合後の利用者環境への `bitz-sdd 0.22.3` 導入（リポジトリ外への書き込みのため本 TASK の範囲外）。
- PR の CI 実行結果（PR 作成・CI 完了後の最終の証拠レビューで確認する）。

## 7. 写されていたものと状態の比較

- **文脈に自動で写されていたもの**: 共通ルール（`AGENTS.md` の一部）、利用可能スキル一覧（7 件）、OS・ワークスペース情報、サブエージェント通信案内。作業者の非公開会話履歴や合格結論は含まれていない。
- **始めと終わりの状態比較**: 本レビューで作成したのは依頼文が指定した成果物（`diff-review.md`、`review.json`）のみであり、対象コード・設定・仕様・ブランチ・ワークツリー構成は変更していない。使い捨ての置き場 `.venv/probe-review-task-131/` は終了時に削除する。手違いはない。
