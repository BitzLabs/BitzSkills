# PLAN-008 P5　7スキルの回帰試験と実操作

2026-12-22。TASK-035 の開発用の確認。R05・R06、Skill Gate、配布の認定には数えない。

## 対象

配布元は `deeca3090e2a3f8e2964d23d5068f908c02232f0` の `plugins/`。
bitz-core 0.1.8、sdd-plan 0.1.9、sdd-implement 0.1.5、sdd-track 0.1.1、
sdd-converge 0.1.4、quality-plan 0.1.5、quality-review 0.1.5。
固定複製の更新は P6 で扱う。

## 回帰試験

| 検査 | 結果 |
|---|---|
| `uv run evals/skills/validate.py audit` | 終了0。評価セット 0.7.10、スキーマ7件、エラー0件 |
| `tests/skills` の単体試験 | Python 3.12、285件中284件成功、1件スキップ、失敗0件、終了0 |

単体試験はリポジトリのルートで次のように実行した。試験中に TASK-035 の文書を追加した。
試験開始時から試行条件の確定時点（`e834219f9`）まで、plugins、tests、監査スクリプトの差分はない。

```sh
UV_PYTHON=3.12 UV_PROJECT_ENVIRONMENT="$PWD/.venv/skills312" PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'
```

## 実操作

[7場面の依頼と判定項目](cases.json) を試行前に確定した。実操作は未実施。
単体試験の成功だけでは、モデルによる担当の選択、操作の順序、依頼範囲の順守は判定できない。
