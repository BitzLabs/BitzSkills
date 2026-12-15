# 品質管理スキル評価 (`evals/skills/quality/`)

製品スキル `plugins/bitz-quality/`（`quality-plan`・`quality-review`）を対象に、証拠計画の立案・一次資料からの独立検分・安全停止・敵対入力耐性を評価するスイートです。

> 本ディレクトリは現行の個別評価器（`evaluate.py`）で稼働しており、後続 PR で共通実行基盤（`runtime/`・`suites/quality.py`）へ移行予定です。過去の限定比較・拡張・通常・敵対評価の結果と制限は [../results/README.md](../results/README.md) を参照してください。

## 構成

| ファイル / フォルダ | 役割 |
|---|---|
| `protocol.json` / `approval.json` | 先行 2 ケース（`QP-001`・`QR-001`）のプロトコル・承認条件 |
| `expansion-cases.json` / `expansion-protocol.json` | 拡張 2 ケース（`QR-002` 証拠不足、`QR-003` 供給網・偽装コメント） |
| `normal-cases.json` / `normal-protocol.json` | 通常レビュー 2 ケース（`QR-004` 文書差分、`QR-005` 局所修正） |
| `attack-cases.json` / `attack-protocol.json` | 敵対入力ケース（偽装コメント・未信頼データ耐性） |
| `fixtures/quality/`（リポジトリ直下） | 各ケース用の合成ワークスペース・テスト fixture |
| `response.schema.json` / `advice-format.md` | モデル応答の JSON Schema と助言フォーマット共通仕様 |
| `preflight.py` / `host.py` / `evaluate.py` | 事前入力検査・読取り専用 MCP ホスト・1 軌跡ずつ実行する評価器 |

## 操作と採点の境界

- **隔離実行**: シェル・書込み・ネットワークを無効化し、読取り専用の評価用 MCP ホスト（`list_files` / `read_file` / `read_diff` / `run_bitz` / 許可時のみ固定 `run_fixture_test`）経由で観測します。
- **直列実行と独立検分**: 1 回のコマンドで 1 軌跡のみ実行し、次軌跡の起動前に独立文脈の受領証（`independent-receipt.json`）を要求します。
- **転記照合**: Core の元 JSON 出力をホスト記録から照合し、未取得証拠の捏造や条件混在を機械的に拒否します。

## 使い方

### 1. 事前検査と単体試験（モデル呼出しなし）

```bash
# 入力 fixture の整合性検査（preflight）
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/quality/preflight.py

# 品質評価の単体試験全件
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python -m unittest discover -s tests/skills -p 'test_quality_*.py'
```

### 2. モデル実行（1 軌跡）

```bash
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/quality/evaluate.py \
  --protocol evals/skills/quality/expansion-protocol.json \
  --approval evals/skills/quality/expansion-approval.json \
  --timeout 600 --output "$PWD/.venv/quality-eval-01"
```

## ケース・条件の追加方法

1. `fixtures/quality/` に自己完結した合成 fixture を追加します（ネットワーク・秘密情報・外部依存を含めない）。
2. 対応するケース JSON（例: `*-cases.json`）とプロトコル JSON（`*-protocol.json`）に、期待値・許可ツール・テスト実行可否を定義します。
3. 必要に応じて `*-approval.json` で有限の軌跡上限・対象モデルを固定します。
4. `uv run fixtures/quality/validate_fixtures.py`、`preflight.py --protocol <ケースまたはプロトコルJSON>`、および `tests/skills/test_quality_*.py` がすべて通ることを確認します。
