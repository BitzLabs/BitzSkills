---
id: TASK-034
title: "品質計画と独立レビューでCore 1.1の観測と全件合格の根拠を区別する"
status: done
relations:
  addresses: ["REQ-012:AC-03", "REQ-012:AC-06", "REQ-012:AC-07"]
  requires: ["TASK-033"]
changes: ["plugins/bitz-quality/skills/", "plugins/bitz-quality/README.md", "plugins/bitz-quality/core-compatibility.json", "plugins/bitz-quality/schemas/core-observation.schema.json", "plugins/bitz-quality/scripts/validate_quality.py", "tests/skills/test_quality_contracts.py", "tests/bitz-sdd/test_quality_observations.py", ".spec/requirements/REQ-012.md", ".spec/extensions/bitz-sdd/TASK-034/", ".spec/extensions/bitz-quality/TASK-034/"]
x-plan: PLAN-008
x-phase: P4
x-risk: Q2
---

# TASK-034 品質計画と独立レビューでCore 1.1の観測と全件合格の根拠を区別する

## Objective

Core 1.1.0 の結果を品質の共通観測形式で保持し、計画だけの依頼で試験を起動せず、レビューで事前表示や選択結果の誤用を防ぐ。
既存の正しい観測の読み取りと通常の検証記録を維持する。過去の評価条件と固定複製は変えない。

## Completion Criteria

- 2スキルと互換性の案内で、下見・絞り込み・通常の検証の許可と証拠を区別する。
- 追加5操作と補助操作の正負例をスキーマと形式検査で確かめ、SDD が補助操作を正式な verify の記録に数えないことを調べる。
- 品質の契約試験、実際の CLI の結果、既存の観測例を照合し、独立レビューを記録する。
