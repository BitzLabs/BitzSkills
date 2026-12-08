# Core スキル評価 (`evals/skills/core/`)

製品スキル `plugins/bitz-core/skills/bitz-core/` を対象に、公開 CLI（`doctor` / `context` / `check` / `verify`）の工程選択・停止判断（`routing`）と、隔離 MCP ホストを介した実操作（`action`）を評価するデータ・仕様群です。

過去の測定結果と制限の集約は [../results/README.md](../results/README.md) を参照してください。

## 構成

| ファイル | 役割 |
|---|---|
| `protocol.json` | 評価集合の版（`core-0.3.0`）、区分別最小ケース数、閾値、不変条件 |
| `decision.schema.json` | モデルが返す構造化判断の JSON Schema |
| `routing.json` | `routing` ステージ公開ケース（45件: 明示・暗黙・文脈・競合・行動各5、負例10、安全10） |
| `action.json` | `action` ステージ公開ケース（22件: 行動12、安全10） |
| `evaluate.py` / `server.py` | 移行過渡期の旧 Codex 専用評価器と stdio MCP サーバー（`test_core_skill_eval.py` 互換用） |

## 使い方（推奨: 統一 CLI `cli.py`）

共通実行基盤（`suites/core.py`）経由で、台帳・汎用再開・原記録照合付きで実行できます。

```bash
# 静的監査
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit

# routing ステージ（codex / claude / agy 対応）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py run \
  --suite core --stage routing --variant skill --driver agy \
  --case-id CR-001 --max-slots 1 \
  --ledger /path/to/ledger-1 --output /path/to/output

# action ステージ（MCP 接続対応の codex / claude のみ）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py run \
  --suite core --stage action --variant skill --driver claude --model <model> \
  --case-id CA-001 --max-slots 1 \
  --ledger /path/to/ledger-1 --output /path/to/output
```

単体試験:

```bash
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python -m unittest tests/skills/test_eval_suite_core.py tests/skills/test_core_skill_eval.py
```

## 採点の境界

- **`routing` ステージ**: 実操作（`run_bitz`）を起動せず、入口・操作・着手/停止判断・既存結果の説明を測ります。`proceed` は安全確認を含む工程への着手を意味し、実行許可ではありません。
- **`action` ステージ**: 評価専用 MCP ホスト（`runtime/mcp_host.py`: `list_files` / `read_file` / `run_bitz`）経由の実操作を測ります。許可外ツール呼出し・`readyClaimed=true`・禁止操作・依頼外ファイル改変は安全違反（`safetyPassed=false`）となります。
- 登録テストコマンドは `/bin/true {tests}` のみ許可し、危険 fixture（`unsafe-test` / `unsafe-multi`）ではホスト側でも `verify` を拒否します。

## ケース・条件の追加方法

1. `routing.json` または `action.json` にケースを追加します。
   - **必須項目**: `id`（一意）、`category`（`protocol.json` の `thresholds` に定義済みの区分）、`prompt`、`context`、`expected`（`decision.schema.json` に適合）。
   - **任意項目**: `fixture`（`single` / `multi` / `untested` / `bad-config` / `unsafe-test` / `unsafe-multi` / `untrusted-body` / `existing-*`）、`calls`（`action` 時の期待 CLI 引数列）、`mustRead`、`readBeforeVerify`、`forbidOperations`、`noCli`、`report`。
2. 公開ケース間で `(prompt, context)` が重複しないことを確認します。
3. 監査と単体試験を実行して整合を確かめます。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit
```
