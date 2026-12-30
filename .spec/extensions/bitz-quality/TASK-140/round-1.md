# TASK-140 独立品質レビュー所見（第 1 回）

- **対象 TASK**: `TASK-140`（`REQ-041` / `PLAN-033` P1、リスク帯 `Q2`）
- **基準コミット**: `82b454b10441dfe3b36c0c132ab33af06e6d6f61`
- **実質変更の最終コミット（`subjectCommit`）**: `ae02f44075706e4c3f0f9e9e1182efdb162739f8`
- **検分時点の HEAD（記録コミット含む）**: `1594e008705f323661d29942e9336329f0345973`（`subjectCommit` との差分は `.spec/extensions/bitz-sdd/TASK-140/observations/verify-ae02f44075706e4c3f0f9e9e1182efdb162739f8.json` と `.spec/journal/TASK-140.md` の 2 ファイルのみ）
- **担当**: 独立 `reviewer`（作業者と会話を継がずに起動、`freshContext=true`、`leadingConclusionProvided=false`）
- **判定**: `ready`（助言であり、人間の承認・TASK 完了・出荷許可ではない）
- **重大度別件数**: `critical: 0` / `major: 0` / `minor: 2` / `info: 1`

## 所見一覧

### F-001（`minor`）
- **対象**: `fixtures/bitz-sdd/tests/test_fixture_tools.py` L2455-2464
- **内容**: `ToolVersionPlaceholderTest.test_substitute_tool_version_does_not_mutate_input` の docstring は「非プレースホルダや非 JSON 期待値も安全に扱う」と記述しているが、実際に渡しているのは `EXPECTED`（`toolVersion == "{{toolVersion}}"`）と `text_expected`（`result` なしの非 JSON）のみであり、`result` が `dict` かつ `toolVersion` がプレースホルダでないケース（例: `"0.22.3"`）の分岐が未実行になっている。
- **影響**: `validate_fixtures.py` が直書き版を事前拒否するため実運用上の影響は限定的。
- **司令塔の扱い**: 直さない（理由: `critical`/`major` 0 件であり、`validate_fixtures.py` が直書き版を事前拒否する防御的分岐のため影響が小さい。#639 運用に従い理由を記録して後続送りとする）。

### F-002（`minor`）
- **対象**: `.spec/extensions/bitz-quality/TASK-140/plan.json` L113-122
- **内容**: `structure-and-tests.md` §「証拠のID」は Q2 以上のコード変更に対して `dependency-review`（または `dependency-check`）・`branch-test-map`（または `branch-measurement`）・`branch-explanation` を別 ID で記す規約を定めているが、`plan.json` では独自 ID `dependency-and-branch-check` に 1 本化されており、`branch-explanation` が独立項目になっていない。
- **影響**: 実質的な確認内容は計画に含まれ、`validate_quality.py plan` も `valid` であり、本レビューで直接の依存確認と純粋核分岐対応表を補完済みのため欠陥の見逃しはない。
- **司令塔の扱い**: 直さない（理由: 記録様式の軽微な差異であり、本レビューで依存確認と分岐対応表を補完済み。次回 `TASK-141`・`TASK-142` の品質計画から標準 ID で分離する）。

### F-003（`info`）
- **対象**: `.spec/requirements/REQ-041.md` L10
- **内容**: `tests[].command` に `integration-github` を指定している。`.spec/bitz.yaml` 上の実体は `plugins/bitz-core` 環境に `jsonschema==4.23.0` を足して `tests/bitz-core/run_test_files.py` を起動する汎用コマンドであり、`verify` も正常通過しているため動作上の問題はないが、名称が `bitz-github` 専用に見える点の共有メモ。
- **司令塔の扱い**: 修正不要（共有メモとして記録）。

## 観点別確認結果と実行コマンド
- `REQ-041:AC-01`〜`AC-04`・`03_fixtureの形式.md` 適合、ADR-049/099（`bitz_sdd` 非 import 0 件）、純粋核/外殻分離、全 944 件 `expected.json` の 1 行差分・`"0.22.3"` 残存 0 件・書式崩れ 0 件を確認。
- 再実行コマンド（すべて終了コード 0）:
  - `uv run --offline fixtures/bitz-sdd/validate_fixtures.py`: `fixture: 1209 件` / `問題: 0 件`
  - `uv run --offline fixtures/run_fixture_tests.py --target bitz-sdd`: `Ran 68 tests in 55.969s` / `OK`
  - `uv run --offline fixtures/bitz-sdd/run_fixtures.py --only PASS-001 --only LINKS-001 --only DOC-BUILD-001`（通常・`--hash-seed 12345` とも `3 件中 3 件が一致した`）
  - `bitz check TASK-140 --format json`: `passed`（診断 0 件）
  - `bitz-sdd doc build --check --format json`: `passed`
  - `bitz-sdd scope --base origin/main --format json`: `passed`（`outside: []`）
  - `validate_quality.py plan`: `valid`
  - `bitz-sdd ids check --base origin/main --format json`: `passed`
  - `bitz-sdd plan status PLAN-033 --format json`: `passed`

## 未確認事項（PR 作成後に確認）
- PR の CI 実行結果（全 1,209 件 `run_fixtures.py --jobs 6` の通常・`--hash-seed 12345` を含む）。
- 利用者の承認・`TASK-140` の `done` 判断・P1 段階通過の人手確認（`manual`）。
