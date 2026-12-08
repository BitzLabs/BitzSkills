# 評価契約・イベントカタログ (`evals/skills/contracts/`)

危険な操作の境界・独立検分の成立条件・発火評価の意味イベント語彙を版付きで管理します。

## 構成

| パス | 役割 |
|---|---|
| `execution.md` | 隔離実行・最小権限・停止条件の共通契約 |
| `independent-review.md` | 一次実行と別文脈による独立検分の成立条件（ADR-060） |
| `0.7.10/` | **現行版**の発火評価契約（`protocol.json`, `event-catalog.json`, `required-events.json`） |
| `0.7.3/`〜`0.7.9/` | 既存回帰試験（`tests/skills/test_skill_eval.py`）互換のため残置している旧版契約 |

## 使い方

`cli.py` の `audit` / `run` では既定で現行版 `0.7.10` を参照します。別版を指定する場合は `--evaluation-set-version <版>` を渡します。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit --evaluation-set-version 0.7.10
```

## イベントや契約版を追加・改訂する方法

1. 既存の確定版ディレクトリ（例: `0.7.10/`）は直接書き換えず、新しい版ディレクトリ（例: `0.7.11/`）を作成して `protocol.json`・`event-catalog.json`・`required-events.json` を配置します（過去の台帳・記録との条件混在を防ぐため）。
2. 新版で `evaluationSetVersion` と追加イベントを定義します。
3. 必要に応じて `cli.py` の既定値（`--evaluation-set-version`）と `validate.py` の対応版一覧を更新します。
4. 監査と単体試験を実行して整合を確認します。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit --evaluation-set-version <新版>
```
