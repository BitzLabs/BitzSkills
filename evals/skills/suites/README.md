# 評価スイート層 (`evals/skills/suites/`)

共通実行基盤（`../runtime/`）の上で動作する、評価種別ごとの薄いアダプタ層です。
各スイートは「ケース計画の読込」「プロンプト構築」「決定論的・安全・意味・行動の採点」「台帳を使った枠実行」のみを担当し、台帳管理・汎用再開・原記録照合・3 エージェント切替はすべて `runtime/` に委譲します。

## スイート一覧

| モジュール | `--suite` | モード / ステージ | 対応 Driver | 単体試験 |
|---|---|---|---|---|
| `routing.py` | `routing` | `canary` / `public` / `heldout` | `codex`, `claude`, `agy` | `tests/skills/test_eval_suite_routing.py` |
| `core.py` | `core` | `routing`（`skill` / `baseline`） | `codex`, `claude`, `agy` | `tests/skills/test_eval_suite_core.py` |
| `core.py` | `core` | `action`（MCP 経由の実操作） | `codex`, `claude`（`agy` は fail-closed 拒否） | `tests/skills/test_eval_suite_core.py` |

## SDD・品質の開発用対照例

[`audit-actions`](../README.md#audit-actions) は読取専用。`actions.py` が公開の対照例を検査し、指定した担当の設問を返す。
`action_preparation.py` の `verify_action_preparation` は予約中の枠の契約、枠番号、試行番号、設問をディスク上の準備記録と照合する。
記録の一致は、実際にモデルが設問を受け取ったことや操作が成功したことまでは示さない。

開発用の合成試験では `reserve_and_prepare_action` が予約した後で準備関数を呼び、同じ照合を行う。
準備が失敗した場合は `evidence_invalid` として一次消費と失敗を台帳に残し、呼出元に例外を返す。
成功時は予約中のまま照合済みの内容を返す。正式実行、採点、旧台帳の引継ぎには接続していない。

`action_primary.py` の `run_action_primary` は開発用の1枠を担当する。呼出元が渡した作業場所、出力先、台帳を
`action_paths.py` で検査し、予約後に準備記録を作る。共通実行器には設問の3項目だけを渡す。実行後に準備記録を再確認し、
共通実行器の戻り値全体とディスクの記録を照合してから `record_primary` へ相対パスを渡す。
ここでは枠を完了させない。合成試験では模擬ドライバーを使う。正式な実行器の権限設定、操作履歴の内容照合、独立採点は今後の対象。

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
