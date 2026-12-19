---
id: PLAN-001
title: "文書のつながりを調べるコマンドを加える（E04）"
status: active
phases:
  - id: P1
    title: "要件と規範"
    exit:
      - tasks: done
      - spec: {id: REQ-004, status: approved}
      - check: clean
      - lint: clean
      - manual: 規範を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "e2b8d0ad11790c198ed59605db882bdd3110c179"
      at: "2026-12-19"
      by: "hide"
      manual:
        - condition: "規範を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立の検分を2回受け、2回目は PASS。重大な指摘は残っていない"
  - id: P2
    title: "実装と案内"
    exit:
      - tasks: done
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: 実際の文書で links と graph を使い、欲しい情報が得られることを確かめた
      - manual: 実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "57b401f8b0c30ea795e6250addf16c6ba46a5689"
      at: "2026-12-19"
      by: "hide"
      manual:
        - condition: "実際の文書で links と graph を使い、欲しい情報が得られることを確かめた"
          result: "REQ-004 と PLAN-001 で links と graph を使い、関係・言及・図が期待どおりに得られた"
        - condition: "実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立の検分で PASS。重大な指摘は残っていない"
      notes:
        - "検査の変更（.spec/bitz.yaml、.spec/requirements/REQ-004-document-links.md、tests/bitz-sdd/test_links.py）: 検査の変更は追加だけで、bitz-sdd の試験の登録と新しい試験である"
---

# PLAN-001 文書のつながりを調べるコマンドを加える（E04）

## 目的

`bitz-sdd`に、文書のつながりを調べる`links`と`graph`と、切れたリンクの正しいパスの提示を加える（提案40のE04）。
あわせて、この作業をPLAN、TASK、JOURNALで進め、拡張の使いにくさと誤りを集める（提案40のE03）。

## 進め方

- P1で、要件（REQ-004）の承認を得て、規範を書き、独立の検分を受ける。
- P2で、fixture、実装、独立の検分、案内の順に進める。`verify`の記録は、P2のTASKがすべて終わってからまとめて採る。
- 段階の通過は利用者が判断する。記録を含むので、PRはマージコミットで統合する。
