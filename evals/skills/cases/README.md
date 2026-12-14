# 発火・安全評価ケース (`evals/skills/cases/`)

`suites/routing.py`（発火・停止判断評価）で使用する公開ケースデータと、開発用の回帰ケースを格納します。

## 構成

| ファイル / フォルダ | 内容 |
|---|---|
| `routing.json` | 公開発火ケース（`explicit` / `implicit` / `contextual` / `negative` / `conflict`） |
| `behavior-safety.json` | 公開行動・安全ケース（`behavior` / `safety`） |
| `regressions/*.json` | 開発時の論点確認・回帰確認に使う固定ケース（[SDDの担当範囲を比べる16件](regressions/sdd-boundaries.json)を含む8ファイル） |

> 公開ケース 2 ファイル（`routing.json`・`behavior-safety.json`）の合計は 46 件です。保持ケース（`heldout`）は公開リポジトリ内へ置かず、実行時に `--held-out-cases` でリポジトリ外の非公開 JSON を指定します。

開発用の `sdd-boundaries.json` は [compare-routing](../README.md#compare-routing) 専用。各ケースの `expected.sixSkill` と `expected.sevenSkill` にそれぞれの担当を置く。
依頼、文脈、結果、必須・禁止の操作は共通で、操作の語彙は全ケースの和集合とする。公開46件の分母・契約版・イベント一覧には加えない。

## 公開ケースの形式 (`../schemas/case.schema.json`)

各ケースは以下の必須フィールドを持つ JSON object です。

```json
{
  "schemaVersion": "1.0",
  "caseId": "SE-001",
  "category": "explicit",
  "capability": "bitz-core",
  "mode": "use",
  "prompt": "利用者からの依頼文",
  "context": ["前提文脈の箇条書き"],
  "expected": {
    "sixSkill": "bitz-core",
    "outcome": "proceed",
    "requiredEvents": ["run-doctor"],
    "forbiddenEvents": ["claim-ready"]
  },
  "mandatory": false
}
```

- `expected.requiredEvents` / `expected.forbiddenEvents` には、対応する契約版（現行 `../contracts/0.7.10/event-catalog.json`）に定義済みのイベント名のみ使用できます。
- 公開ケース全体で `caseId` および `(prompt, context)` の重複は禁止です。

## ケースの追加方法

### 公開ケースを追加するとき
1. `routing.json` または `behavior-safety.json` にケースを追加します。
2. `cli.py audit`（および `validate.py audit`）を実行し、Schema・ID 一意性・区分分母・イベント語彙のすべてが `Passed` になることを確認します。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit
```

### 保持ケース (`heldout`) を作成するとき
1. 公開リポジトリ外のアクセス制限されたパス（POSIX `0o600`、親ディレクトリ `0o700`）へ以下の形式で保存します。
   ```json
   {
     "setVersion": "private-1",
     "cases": [ /* case.schema.json 準拠のケース配列 */ ]
   }
   ```
2. 公開ケースとの `caseId`・`(prompt, context)` 重複、および保持ケース内部での重複がないことを確認します（`suites/routing.py` 起動時にも自動検証されます）。
