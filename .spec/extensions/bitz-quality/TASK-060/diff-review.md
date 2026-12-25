# TASK-060 実装レビュー（回 1）

## 1. 対象 commit と判定

- 対象 commit: `1cd50460117a61cf4bf7981917fa4c73572d950e`（基準: `2ed074c1fb590e1645b7f4f58b283c8dae763a36`、ブランチ: `spec/prop50-w4-quality-helper`）
- 起点: `REQ-028`（approved）、`PLAN-019`（active / P2）、`TASK-060`（open / Q2）
- 判定: **`ready_with_conditions`**（`critical`: 0、`major`: 0、`minor`: 3、`info`: 1）
- 実行 ID: `ef5d3751-ff87-415d-99eb-5bba48c10c3a`（新しい独立担当。作業者の非公開会話履歴・自己評価を継承していない）

### 読んだ手順と blob ID（`HEAD` = `2ed074c1fb590e1645b7f4f58b283c8dae763a36`）

- `.agents/skills/quality-review/SKILL.md`: `a8cde48262e48cabd8b2dff774acc3ac75dba05c`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `532e0e49752cf633d885265493dfa656fd847b9f`
- `.agents/skills/quality-plan/references/structure-and-tests.md`: `17b0ab9011ded84d832b1f05051a1325f8cbf84f`
- `agents/reviewer.md`: `eaf79804e143a9f71617dce69b55884aaa72a550`
- `agents/review-process.md`: `a1b361da6fedfdf6dbe7b44b2214ca234bae6b9d`

### 依頼文・プロセスの確認

- 依頼文 `.spec/extensions/bitz-quality/TASK-060/request-1.md` は `agents/review-process.md` §6 の項目を満たしており、合格を期待させる誘導文言はない（`leadingConclusionProvided: false`）。
- `.spec/journal/TASK-060.md` には `sdd-plan`、`sdd-converge`、`sdd-implement`、`quality-plan` の使用記録が揃っている。

### 評価を求められた解釈への回答

1. **`update-evidence` で `review.json` の `subjectCommit` が `null` のときに `--commit <40hex>` をトップレベルにも設定する挙動**:
   妥当（`AC-04`・`AC-06`・`AC-07` と整合）。`validate_quality.py` は `collectedEvidence[].subjectCommit != document.subjectCommit` をエラーとするため、`null` のままでは証拠整合を満たせない。既存と別コミットなら不一致エラーで無変更終了し、既存の `current_gate` Core 観測と矛盾する場合も保存前検証で拒否される。
2. **`add-core` の `--argv` 前処理**:
   現行の `bitz` 公開サブコマンドの通常オプション（`--format`, `--purpose`, `--base`, `--full`, `--dry-run`, `--command` 等）では問題なく動作するが、`_ADD_CORE_KNOWN_FLAGS` との衝突・他オプション値の誤認・位置引数順序の制約がある（下記 `m2`）。
3. **`AC-07` の `decision`・`planningStatus` 自動非変更と `validate_quality.py` 連携**:
   妥当。`quality_core.py` の `_STATUS_OR_DECISION_EXACT_ERRORS`（3 件）と `_DECISION_MISMATCH_PREFIX` は `validate_quality.py` の全エラー文言と 1 対 1 で整合しており、ステータス/判定追従遅れのみを `validationErrors` として返し、それ以外のスキーマ・Core 契約・証拠整合違反は保存前に拒否している。
4. **`REQ-028:AC-08` の検証構成**:
   妥当。`git diff` で `validate_quality.py`・`schemas/*.json`・`examples/*.json` の無変更を確認し、`test_quality_doc_cli.py` および `tests/skills/test_quality_contracts.py` を含む `tests/skills` 全 394 件が通過している。

### 実施した見方

依頼文で選ばれた 4 観点（自分で再現する、壊して確かめる、悪い読み方を探す、記録を事実と突き合わせる）をすべて実施し、加えて構造基準に基づく AST 解析・`ruff` C901（循環的複雑度）計測・`bitz-sdd plan status` / `scope` 確認を実施した。

---

## 2. 指摘（重大度順）

### [m1] minor: 循環的複雑度・引数数の目安を超過した関数が残っているが、分割も残す理由の記録もない

- 場所:
  - `plugins/bitz-quality/scripts/quality_core.py:377`（`add_core_observation`: 循環的複雑度 37、引数 12 個）
  - `plugins/bitz-quality/scripts/quality_core.py:554`（`update_review_evidence`: 循環的複雑度 18）
  - `plugins/bitz-quality/scripts/quality_doc.py:243`（`_handle_update_evidence`: 循環的複雑度 11）
  - `.spec/extensions/bitz-quality/TASK-060/arch-and-branch.md`
- 影響: `quality-plan/references/structure-and-tests.md` の「警告の目安」（循環的複雑度 10 超で警告・15 超で原則分割、引数 5 個超）は「超えただけでは不合格にしない。変えた関数が超えたまま残るなら、理由を記録する」と定めている。`add_core_observation` は特に大きく超過しており保守性が低下するうえ、`arch-and-branch.md` に計測値と残す理由の記載がない。
- 再現手順・根拠:
  - `UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 ruff check --select C901 --config "lint.mccabe.max-complexity=10" plugins/bitz-quality/scripts/quality_core.py plugins/bitz-quality/scripts/quality_doc.py` で上記 3 関数が C901 検出。
  - AST 解析で `add_core_observation` の引数数が 12 個であることを確認。

### [m2] minor: `add-core` の `--argv` 前処理に既知フラグ衝突・他オプション値誤認・位置引数順序の抜けがある

- 場所: `plugins/bitz-quality/scripts/quality_doc.py:354-397`
- 影響: `--argv` に `_ADD_CORE_KNOWN_FLAGS` と同名のフラグ（`--cwd`, `--input`, `--help` 等）を含めると途中で打ち切られ `add-core` 側のフラグとして誤解釈される。また、別オプションの値として `--argv` を渡した場合や、位置引数 `document` を `--argv` より後ろに置いた場合に引数解析が失敗する。
- 再現手順・根拠（`.venv/probe-w4-impl-rev1/` で実測）:
  - `add-core review.json --input check.json --argv bitz check --cwd /tmp` → 終了 0 で `argv: ["bitz", "check"]`, `cwd: "/tmp"` として誤記録。
  - `add-core review.json --input check.json --role-reason --argv --argv bitz check` → 終了 2 (`--argv requires at least one value`)。
  - `add-core --input check.json --argv bitz check --format json review.json` → 終了 2 (`the following arguments are required: document`)。

### [m3] minor: `test-results.md` の `bitz check TASK-060` 記録が中間コミット・`dirty: true` の出力のままになっている

- 場所: `.spec/extensions/bitz-quality/TASK-060/test-results.md:25-28`
- 影響: 記録された JSON は `"commit": "4a2b35646477d1192930f2b97e26104b87c6c488", "dirty": true` であり、対象コミット `1cd50460117a61cf4bf7981917fa4c73572d950e` の clean な実行結果ではない（`AGENTS.md` の「確定した ref か clean な状態で測る」に照らし鮮度が古い）。本レビューで clean な `1cd50460...` 上での `bitz check TASK-060`（`passed`, `dirty: false`）を独立確認済みのため動作上の問題はないが、証拠の一貫性のため更新または注記が望ましい。
- 再現手順・根拠: `test-results.md` 27 行目と、`1cd50460...` の clean クローンで再実行した `bitz check TASK-060 --format json` の比較。

### [i1] info: `test_quality_doc_cli.py` に壊れたシンボリックリンクおよび `--refresh` 時のシンボリックリンク差し替えの試験がない

- 場所: `tests/skills/test_quality_doc_cli.py:394-456`
- 影響: 実装（`quality_doc.py:56-97` の `os.lstat` 検査）は双方とも正しく拒否して対象ファイルを無変更に保つことを Probe A・B で実測確認済みだが、回帰試験としてケースがあると将来の変更に対する防御が強まる。
- 再現手順・根拠: `test_update_evidence_rejects_unsafe_paths_and_symlinks` には実在ファイルへのシンボリックリンク `sym.txt` とディレクトリリンク `sym_dir/ok.txt` のみがある。

---

## 3. 再実行したコマンドとその出力

### 3.1 依頼文指定の検査（`.worktrees/prop50-w4`）

1. `UV_OFFLINE=1 uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/skills/test_quality_doc_core.py`
   - 終了コード: `0`
   - 出力要約: `遮断に当たった試験: 0件、試験ファイル: 0件` / `Ran 15 tests in 0.001s` / `OK`
2. `UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest tests/skills/test_quality_doc_core.py tests/skills/test_quality_doc_cli.py tests/skills/test_quality_contracts.py`
   - 終了コード: `0`
   - 出力要約: `Ran 65 tests in 0.640s` / `OK`
3. `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check TASK-060 --format json`
   - 終了コード: `0`
   - 出力要約: `status: "passed"`, `checkedDocumentCount: 2`, `checkedStatementCount: 8`, `diagnostics: []`（未追跡 `request-1.md` のため `dirty: true`）
4. `UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check --full --base 2ed074c1fb590e1645b7f4f58b283c8dae763a36 --format json`
   - 終了コード: `0`
   - 出力要約: `status: "passed"`, `checkedDocumentCount: 229`, `checkedStatementCount: 292`, `diagnostics: []`
5. `UV_OFFLINE=1 BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd lint --base 2ed074c1fb590e1645b7f4f58b283c8dae763a36 --format json`
   - 終了コード: `0`
   - 出力要約: `status: "passed_with_warnings"`, `errors: 0`（既存 ADR/TECH の警告 69 件 + `PLAN-019` の `PLAN-CHECK-CHANGED` 警告 1 件）
6. `UV_OFFLINE=1 BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd doc build --check --format json`
   - 終了コード: `0`
   - 出力要約: `diagnostics: []`（差分なし）

### 3.2 追加で再実行した検査・プローブ

1. `tests/skills` 全件（`unittest discover -s tests/skills -p 'test_*.py'`）: 終了コード `0`、`Ran 394 tests in 47.438s` / `OK`。
2. `git diff 2ed074c1..1cd50460 -- plugins/bitz-quality/scripts/validate_quality.py plugins/bitz-quality/schemas plugins/bitz-quality/examples`: 空（AC-08 準拠）。
3. 分岐カバレッジ再計測（`coverage run --branch` + `unit_runner.py tests/skills/test_quality_doc_core.py`）:
   - `quality_core.py`: `311 Stmts, 0 Miss, 184 Branch, 1 BrPart, 99%, Missing: 616->615`（`arch-and-branch.md` の記録と一致。`616->615` は防御分岐で事実と合致）。
4. AST 依存確認:
   - `quality_core.py`: `['__future__:annotations', 'copy', 'hashlib', 'json', 're', 'typing:Any']`（標準ライブラリのみ、I/O・外殻依存・循環なし）。
   - `quality_doc.py`: 外殻 → `quality_core`, `validate_quality` の一方向のみ。
5. `ruff check --select C901 --config "lint.mccabe.max-complexity=10"`: `add_core_observation` (37)、`update_review_evidence` (18)、`_handle_update_evidence` (11) を検出（所見 `m1`）。
6. `validate_quality.py plan .spec/extensions/bitz-quality/TASK-060/plan.json`: `errors: []`（valid）。
7. clean な `1cd50460117a61cf4bf7981917fa4c73572d950e`（`.venv/probe-w4-impl-rev1/clean-repo`）での Core 一次結果取得:
   - `bitz context TASK-060 --purpose interpret --format json`: 終了 `0`, `status: "passed"`, `revision: {commit: "1cd50460...", dirty: false}`, `resolution.complete: true`, SHA-256 `398276e7da5b7e7e3890b956acd201e17bf5f308c341f92b729f0543c42eb53b`
   - `bitz check TASK-060 --format json`: 終了 `0`, `status: "passed"`, `revision: {base: "1cd50460...", commit: "1cd50460...", dirty: false}`, SHA-256 `a29bba273d6ba982a630cd30e131fbc893e85680e9ff4e91dba8deba56585700`
8. 壊して確かめる（Probe E: `.venv/probe-w4-impl-rev1/mut/` で `quality_core.py` の写しへ欠陥を注入し `test_quality_doc_core.py` を実行）:
   - `mut1`（`..` 脱出許可）: 失敗 3 件で検出（exit 1）
   - `mut2`（`exit_code == 4` で空 `stderr` 許可）: 失敗 1 件で検出（exit 1）
   - `mut3`（`update_review_evidence` で `decision = "ready"` 自動昇格）: 失敗 1 件で検出（exit 1）
9. 実地確認の独立再現（Probe F: `.venv/probe-w4-impl-rev1/ws_f/` に `TASK-058` 一次資料を複製し 4 サブコマンドを実行）:
   - 全 5 コマンド終了 `0`、`validate_quality.py` で plan・review とも `errors: []`、`context-TASK-058.json` の SHA-256 一致、`decision: "unknown"`、`qualityPlanPresent: true`、`notRerun: []` を確認。
10. エッジケース確認（Probe A・B・C・D）:
    - Probe A（末尾の壊れたシンボリックリンク）: 終了 1、対象ファイル無変更。
    - Probe B（`--refresh` 時の途中ディレクトリ symlink 差し替え）: 終了 1、対象ファイル無変更。
    - Probe C1〜C3（`--argv` 衝突・値誤認・位置引数順序）: 所見 `m2` のとおり再現。
    - Probe D（`init-review --plan Q2 --band Q0`）: `plan.risk.band` (`Q2`) が優先されることを確認。

---

## 4. 確認できなかった範囲

- GitHub Actions 上の CI 実行ログ（PR 作成前のため未実行。PR 作成後・統合前に確認が必要）。
- macOS 環境での実行（本環境は Linux / WSL2）。
- 利用者の最終受入れ承認および `PLAN-019` P2 の `manual`・`checkChanges` 確認（人間の判断事項）。

---

## 5. 直す案の文

### [m1] への直す案
- 具体例: `add_core_observation` は引数 12 個・複雑度 37 の単一関数で、`exit_code == 4` 経路・JSON 解析と公開契約検証・`--replace` 置換が混在しており、将来の Core 契約追加時に回帰を生みやすい。
- 案:
  - 案 A（推奨）: `quality_core.py` 内で `_build_exit4_core_entry`・`_parse_and_validate_core_json`・`_apply_core_result` のように責務ごとのプライベート関数へ分割し、`update_review_evidence` もエントリ正規化と `notRerun` 同期をヘルパーへ分離して複雑度 10 以下に収める。
  - 案 B（今回分割しない場合）: `.spec/extensions/bitz-quality/TASK-060/arch-and-branch.md` に C901 と引数数の実測値（37 / 12、18、11）と残す理由を追記する。
- 案の確認状況: 未適用（レビュー中はリポジトリ内ファイルを変更しないためコード適用は未実施）。

### [m2] への直す案
- 具体例: `quality_doc.py add-core review.json --input out.json --argv bitz check --cwd /tmp` のように、`add-core` のオプション名と同名のフラグを `--argv` 内に渡すと、そこで `--argv` の収集が打ち切られて `cwd` へ誤代入される。
- 案:
  - 案 A: `--argv` の終端として `--` を認識するか、JSON 配列文字列を受け取る `--argv-json` オプションを追加する。また `_extract_add_core_argv` では値を受け取る既知フラグの直後のトークンをフラグとして誤認しないよう 1 トークン読み飛ばす。
  - 案 B（今回 CLI 変更を見送る場合）: `plugins/bitz-quality/README.md` に「`add-core` では `<document>` を先頭に置き、`--argv` に `add-core` 自身のフラグ名を含めない」制約を明記する。
- 案の確認状況: 問題の再現は Probe C1〜C3 で確認済み。修正案のコード適用は未実施。

### [m3] への直す案
- 具体例: `.spec/extensions/bitz-quality/TASK-060/test-results.md` §3 の `bitz check TASK-060` 出力が `"commit": "4a2b3564..."`, `"dirty": true` のままで、対象コミット `1cd50460...` の clean な検査記録と食い違っている。
- 案: 確定コミット上の clean tree で実行した `bitz check TASK-060 --format json` 出力へ差し替えるか、実装途中の中間チェック記録である旨を明記する。
- 案の確認状況: clean な `1cd50460...` での `bitz check TASK-060` 通過（`dirty: false`）は本レビューで確認済み。文書更新は未実施。

### [i1] への直す案
- 具体例: 将来 `quality_doc.py` の `os.lstat` 検査を誤って `Path.exists()` / `Path.is_file()` 等へ書き換えた場合、壊れたシンボリックリンクや `--refresh` 時の差し替えの回帰を見落とす可能性がある。
- 案: `tests/skills/test_quality_doc_cli.py` の `test_update_evidence_rejects_unsafe_paths_and_symlinks` に、dangling symlink と `--refresh` 時の途中ディレクトリ symlink 差し替えの 2 ケースを追加する。
- 案の確認状況: 現行コードが両方とも正しく拒否することは Probe A・B で確認済み。テスト追記は未実施。
