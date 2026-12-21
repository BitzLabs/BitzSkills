---
id: TASK-033
title: "SDD 4スキルに仕様の保存と検証の補助操作と文書生成を反映する"
status: open
relations:
  addresses: ["REQ-012:AC-02", "REQ-012:AC-03", "REQ-012:AC-04", "REQ-012:AC-05"]
  requires: ["TASK-032"]
changes: ["plugins/bitz-sdd/skills/", "tests/bitz-sdd/test_skill_workflow.py", ".spec/requirements/REQ-012.md", ".spec/extensions/bitz-sdd/TASK-033/", ".spec/extensions/bitz-quality/TASK-033/"]
x-plan: PLAN-008
x-phase: P3
x-risk: Q2
---

# TASK-033 SDD 4スキルに仕様の保存と検証の補助操作と文書生成を反映する

## Objective

計画・実装・単独の照会と記録・完了判断の役割を保ち、Core 1.1 と bitz-sdd 0.15 の操作を既存手順につなぐ。
公開 CLI と配布元の手順を対象とし、CLI 本体、固定複製、実際の設計書は変えない。

## Completion Criteria

- 下見と保存、選択と通常の検証、照会と記録を区別し、承認前に状態変更しない。
- 用語集と章立て、文書の生成・鮮度検査の版、単一・複合の範囲と出力先を明記する。
- 隔離した作業場所で CLI を実行し、鮮度検査と単独照会が書き込まないことを確かめる。試験を登録し、正式な検証と独立レビューを記録する。
