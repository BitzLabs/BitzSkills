# 評価用 JSON Schema (`evals/skills/schemas/`)

スキル評価のケース・構造化判断・実行記録・集計報告・独立検分の形式を定義する JSON Schema（Draft 2020-12）です。

## 一覧

| ファイル | 用途 |
|---|---|
| `case.schema.json` | 発火・安全評価ケース（`../cases/*.json` および保持ケース）の形式 |
| `decision.schema.json` | 発火評価でモデルが返す構造化判断の形式（`suites/routing.py` が参照） |
| `run.schema.json` | 1 枠の観測結果の形式 |
| `report.schema.json` | 集計レポートの形式 |
| `handoff.schema.json` | SDD から品質管理への公開引渡し形式 |
| `independent-review.schema.json` | 独立検分の受領・成立条件の形式 |
| `protocol.schema.json` | 評価プロトコル定義の形式 |

## 3 エージェント互換の記述規約（提案38 §4.3）

Codex・Claude Code・Antigravity の 3 CLI で構造化出力 Schema を共通利用するため、以下を守ります。

1. **nullable 項目は `type` 配列で明示する**:
   - `{"enum": [null, "bitz-core"]}` のように `type` を省略すると、`agy --json-schema` が非 null 列挙と解釈する場合があります。
   - 必ず `{"type": ["string", "null"], "enum": [null, "bitz-core"]}` のように明示します（`AgyDriver` 側でも安全網として `normalize_nullable_schema` を適用します）。
2. **`$schema` 宣言は Draft 2020-12 を維持する**:
   - ローカル検証（`Draft202012Validator`）の正本として `"$schema": "https://json-schema.org/draft/2020-12/schema"` を残します。
   - `ClaudeDriver` は `claude --json-schema` 呼び出し時に自動で `$schema` キーを除去して渡します。
3. **`additionalProperties: false` と `required` を明示する**:
   - 構造化出力の余剰フィールド混入を防ぎ、機械採点の決定性を保ちます。

## 変更・追加時の検証

Schema を変更すると実行契約の `schemaSha256`（ひいては `conditionSha256`）が変わるため、進行中の台帳の途中では変更しません。変更後は必ず監査を実行してください。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit
```
