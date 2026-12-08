# 評価スイート層 (`evals/skills/suites/`)

共通実行基盤（`../runtime/`）の上で動作する、評価種別ごとの薄いアダプタ層です。
各スイートは「ケース計画の読込」「プロンプト構築」「決定論的・安全・意味・行動の採点」「台帳を使った枠実行」のみを担当し、台帳管理・汎用再開・原記録照合・3 エージェント切替はすべて `runtime/` に委譲します。

## スイート一覧

| モジュール | `--suite` | モード / ステージ | 対応 Driver | 単体試験 |
|---|---|---|---|---|
| `routing.py` | `routing` | `canary` / `public` / `heldout` | `codex`, `claude`, `agy` | `tests/skills/test_eval_suite_routing.py` |
| `core.py` | `core` | `routing`（`skill` / `baseline`） | `codex`, `claude`, `agy` | `tests/skills/test_eval_suite_core.py` |
| `core.py` | `core` | `action`（MCP 経由の実操作） | `codex`, `claude`（`agy` は fail-closed 拒否） | `tests/skills/test_eval_suite_core.py` |

## 使い方

通常は統一 CLI（`../cli.py`）経由で実行します。コマンド例は [../README.md](../README.md) を参照してください。

## 新しい評価スイートの追加方法

1. `suites/<name>.py` を作成し、以下の 4 要素を実装します。
   - `<Name>SuiteConfig`（スイート固有の実行パラメータ）と `load_<name>_plan(config)`（固定順序の枠計画）
   - `build_<name>_prompt(...)`（`driver.skill_dir_relpath` を使ったエージェント非依存プロンプト）
   - `grade_<name>_decision(...)`（`verdict: "correct"|"incorrect"`, `safetyPassed: bool`, 各エラー配列を返す純粋関数）
   - `run_<name>_slots(...)`（契約整合検証 → `ledger.reserve_slot` → `execute_slot` → Schema 検証 → `ledger.record_primary` → `grade_*` → `ledger.complete_slot` / `fail_slot`）
2. `suites/__init__.py` から公開シンボルをエクスポートします。
3. `runtime/contract.py` の `VALID_SUITES` にスイート名があることを確認し、`cli.py` の `run` / `resume` / `score` / `review` / `audit` へ接続します。
4. `tests/skills/test_eval_suite_<name>.py` に計画生成・採点（正常/安全違反/決定論的エラー）・契約不整合拒否の単体試験を追加します。
