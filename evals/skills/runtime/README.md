# 共通実行基盤 (`evals/skills/runtime/`)

すべての評価スイート（`routing` / `core` 等）と 3 エージェント（Codex / Claude Code / Antigravity）で共有する、エージェント非依存の評価実行基盤です（[ADR-092](../../../docs/02.設計書/10_決定記録/ADR-092_評価基盤を共通実行基盤と3エージェント対応へ再編する.md)）。

## モジュール構成

| モジュール | 役割 |
|---|---|
| `contract.py` | 実行契約（`ExecutionContract`, `DriverSpec`）、構造化 `condition` 比較（`diff_conditions`, `require_matching_condition`）、厳密 JSON・非公開保持ケース用 SHA-256 ユーティリティ |
| `ledger.py` | 追記専用台帳（`eval-ledger-2.0.0`）、`inspect_ledger`、排他封緘付き汎用後継台帳 `open_successor_ledger`（ADR-068 D3、ADR-093） |
| `stop_policy.py` | 停止 3 区分（`safety` / `evidence` / `harness`）、承認付き再試行（D2）、同型失敗 2 枠連続停止（D4）、`HarnessFault` |
| `mcp_host.py` | エージェント非依存の stdio MCP 評価ホスト（`list_files` / `read_file` / `run_bitz`、全祖先 symlink 拒否、`host.jsonl` 記録） |
| `runner.py` | 隔離ワークスペース準備、枠実行 `execute_slot`、前後差分スナップショット、5 原記録ファイル（`trace.jsonl` / `stderr.log` / `host.jsonl` / `changes.json` / `decision.json`）の保存・照合 |
| `review.py` | 独立採点入力生成 `build_independent_review_input`、受領証検証（自己検分拒否）、親照合 `parent_verify` |
| `drivers/` | エージェント固有アダプタ層（`base.py`, `codex.py`, `claude.py`, `agy.py`） |

## 新しいエージェント Driver の追加方法

1. `drivers/<agent>.py` を作成し、`drivers/base.py` の `AgentDriver` を継承して以下を実装します。
   - `name`（一意の識別子）と `skill_dir_relpath`（例: `.agents/skills`）
   - `probe()`：CLI の存在とバージョン文字列を `DriverProbe` で返す
   - `build_command(...)`：隔離オプション・構造化出力 Schema・MCP 設定を含む起動コマンド列を組み立てる（`cwd=workspace` で起動されるため、外部ファイルパスは `.resolve()` で絶対パス化する）
   - `parse_trace(...)`：生出力から `ParsedTrace`（構造化判断・読取りパス・ツール呼出し・トークン統計・`HarnessFault`）へ正規化する
2. `contract.py` の `VALID_DRIVERS` と `drivers/__init__.py` の `get_driver` へ登録します。
3. `cli.py` の `DEFAULT_MODEL_FAMILY` と `--driver` 選択肢へ追加します。
4. `tests/skills/test_eval_runtime_drivers.py` にコマンド構築・トレース解析・利用上限/認証エラー分類の単体試験を追加します。

## 単体試験

```bash
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python -m unittest discover -s tests/skills -p 'test_eval_runtime_*.py'
```
