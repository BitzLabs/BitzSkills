---
id: PLAN-025
title: "PR #606 のスキルと SDD 0.20.0 を作業環境の固定版に反映する"
status: done
relations:
  related: [REQ-006]
phases:
  - id: P1
    title: "固定版の更新と照合"
    exit:
      - spec: {id: REQ-006, status: approved}
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "固定先と導入案内が一致し、独立検分で重大な指摘が残っていないことを確認した"
    passed:
      commit: "bafa093b7161b5f0dcc7f73e5480e17b9a223a1a"
      at: "2026-12-26"
      by: "Hide"
      manual:
        - condition: "固定先と導入案内が一致し、独立検分で重大な指摘が残っていないことを確認した"
          result: "固定先と導入案内が一致し、独立検分で重大な指摘が残っていないことを確認した"
---

# PLAN-025 PR #606 のスキルと SDD 0.20.0 を作業環境の固定版に反映する

## 目的

[提案48 §7](../../docs/04.提案資料/48_スキルのこのリポジトリへの反映.md) に従い、統合済みの
`7577cebfb08d7af0cb4871fb1fd2a932c8b3d9d3` を固定先にする。7スキルと品質のスキーマ・例を同じ版で照合する。

## 非目標

製品の変更、GitHub 支援の3スキルの複製、利用者の環境への導入、実モデル評価は含めない。
AGENTS.md の役割分担や検証コマンドの整理は別の PR で行う。
