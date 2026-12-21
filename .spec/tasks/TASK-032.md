---
id: TASK-032
title: "bitz-core に書込みと索引と検証の補助操作を反映する"
status: open
relations:
  addresses: ["REQ-012:AC-01", "REQ-012:AC-02", "REQ-012:AC-03"]
changes: ["plugins/bitz-core/skills/bitz-core/", "tests/skills/test_core_skill_commands.py", ".spec/requirements/REQ-012.md", ".spec/extensions/bitz-sdd/TASK-032/", ".spec/extensions/bitz-quality/TASK-032/"]
x-plan: PLAN-008
x-phase: P2
x-risk: Q2
---

# TASK-032 bitz-core に書込みと索引と検証の補助操作を反映する

## Objective

Core 1.1.0 の公開 CLI に従い、操作の選択、事前の安全確認、結果の説明を更新する。CLI 本体と固定複製は変更しない。

## Completion Criteria

- 追加5操作と補助操作について、依頼の範囲、対応版、書込みの許可、実行の有無と結果を正本で説明できる。
- 隔離した試験で既存例と追加例を実行し、下見で保存や試験起動がないこと、選択成功と全件成功の区別を確認する。
- 試験を登録し、正式な検証記録と独立した品質レビューを残す。
