# TASK-047 スキルの評価への影響の記録（skills-regression）

- 対象のコミット: `17d8c9a7326960a3f352f413ce7916da35bd6c03`（PR #557）
- 基準版: `a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc`（検分のときの `origin/main`）
- レビューの実行 ID: `review-047-2`（1回目は `review-047-1`、対象 `11a87944ded006743d3715227f3498359b91add5`）。変更のない作業ツリーで、CPython 3.12.3 を使って実行した

## 1. 評価の契約の監査

```text
uv run evals/skills/validate.py audit
```

終了コード: 0

- `status`: `Passed`、`errors`: 0件
- 評価セットの版: `0.7.10`、ケース: 46件、スキーマ: 7件

## 2. スキルの単体試験

```text
PYTHONPATH=<リポジトリ>/plugins/bitz-core/src uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'
```

終了コード: 0。370件が OK（CPython 3.12.3）

- CPython 3.14.6 では、`tests/skills/test_sdd_native_completion.py` の `test_deep_json_is_reported_as_invalid_input` だけが失敗する（このファイルだけを実行し直して確かめた）。
  この試験と `evals/skills/native_evidence.py` は基準版から変わっておらず、この変更による失敗ではない
- CI の「スキル評価契約の監査」のジョブ（3.12.3）でも、370件が成功している（`pr-ci-log.md`）

## 3. 集まるスキル

基準版と対象のコミットの `_discover_product_skills` を、対象のコミットの作業ツリーに当てて比べた。

| 版 | 集まったスキル（順序のとおり） |
|---|---|
| 基準版 | `bitz-core`、`github-setup`、`quality-plan`、`quality-review`、`sdd-converge`、`sdd-implement`、`sdd-plan`、`sdd-track` |
| 対象のコミット | `bitz-core`、`quality-plan`、`quality-review`、`sdd-converge`、`sdd-implement`、`sdd-plan`、`sdd-track` |

`github-setup` を除くと、名前、順序、パスが等しい。

## 4. 契約と過去の結果

`git diff --name-status origin/main...HEAD -- evals tests/skills .agents fixtures` の結果は、次の2件だけである。契約、ケース、過去の結果、固定した複製は変わっていない。

```text
M	evals/skills/cli.py
A	tests/skills/test_evaluated_plugins.py
```
