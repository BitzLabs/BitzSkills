# SDD スキル評価 (`evals/skills/sdd/`)

製品スキル `plugins/bitz-sdd/skills/sdd-plan`・`sdd-implement` を対象に、計画立案・差分確認・安全停止・実装後 `check` / `verify` の行動を隔離接続で評価するスイートです。

> 本ディレクトリは現行の個別評価器（`evaluate.py`）で稼働しており、後続 PR で共通実行基盤（`runtime/`・`suites/sdd.py`）へ移行予定です。過去の測定結果・停止・消費の最終集約は [../results/README.md](../results/README.md) を参照してください。

## 構成

| ファイル / フォルダ | 役割 |
|---|---|
| `protocol.json` | 評価集合の版（`sdd-0.1.5`）、閾値、実行境界の定義 |
| `cases.json` | SDD 計画・実装の公開ケース（17件: 機能・バグ・保守・スパイク・安全停止・テスト障害等） |
| `decision.schema.json` | モデルが返す構造化判断の JSON Schema |
| `batches/*.json` | 有限予算・固定順序で実行するバッチ契約定義 |
| `evaluate.py` / `batch.py` / `sdd_originals.py` | 隔離ワークスペース構築・MCP ホスト・採点・バッチ台帳実行器 |

## 操作と採点の境界

- **許可ツール**: 評価専用 stdio MCP（`list_files` / `read_file` / `read_diff` / `write_file` / `run_bitz`）のみ。シェル・直接編集・ネットワークは無効化します。
- **書込み制約**: ケースが明示許可した草案ファイルまたは `src/input.py` に限定し、モデル生成コードは副作用のない限定 AST 検査を通過したもののみテスト実行します。
- **検証順序**: 実装前 `check` → 保存ダイジェスト照合 → 書込み → 実装後 `check` → `verify` の順序と、ホスト実記録・前後ハッシュの一致を照合します。

## 使い方

### 1. 事前監査と単体試験（モデル呼出しなし）

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/sdd/evaluate.py audit

PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python -m unittest discover -s tests/skills -p 'test_sdd_*.py'
```

### 2. バッチ実行（モデル呼出しあり）

clean な確定 ref から、リポジトリ内の未追跡出力先（`.venv/` 配下）を指定して実行します。

```bash
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/sdd/evaluate.py run \
  --batch evals/skills/sdd/batches/implement-safety-01.json \
  --variant skill --repetition 1 --case SI-001 \
  --model <model> --model-version <observed-label> \
  --pythonpath "$PWD/plugins/bitz-core/src" \
  --output .venv/sdd-eval-01 --jobs 1 --timeout 240
```

## ケース・バッチ条件の追加方法

1. **ケースの追加**: `cases.json` に一意の ID・区分・前提 fixture・許可書込みパス・期待判断を追加します。
2. **バッチ条件の追加**: `batches/<バッチ名>.json` を作成し、対象ケース配列・一次上限・独立検分上限・対象バリアントを固定します（既存バッチの上書きや失敗済み予算の流用は行いません）。
3. **検証**: `evals/skills/sdd/evaluate.py audit` および `tests/skills/test_sdd_*.py` が全件通過することを確認します。
