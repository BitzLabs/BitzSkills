---
id: PLAN-002
title: "実地の利用で見つけた使いにくさを直す（E03の発見、0.12.0）"
status: active
phases:
  - id: P1
    title: "要件と規範"
    exit:
      - tasks: done
      - spec: {id: REQ-005, status: approved}
      - check: clean
      - lint: clean
      - manual: 規範を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "5a1d664577811d718ea7da3b7eca391321a2859d"
      at: "2026-12-20"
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
      - manual: 通過の記録の後の表示と、記録が古くなったときの案内を、このリポジトリの PLAN で確かめた
      - manual: 実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "3a3844d9cc71906b67447ef1a49fcdf13a3efa54"
      at: "2026-12-20"
      by: "hide"
      manual:
        - condition: "通過の記録の後の表示と、記録が古くなったときの案内を、このリポジトリの PLAN で確かめた"
          result: "使い捨ての複製で、記録の後の manual の passed、done の案内、PLAN-REGRESSION の採り直しのコマンドが表示されることを確かめた"
        - condition: "実装を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立の検分で PASS。指摘を直した後の再検分も PASS で、重大な指摘は残っていない"
      notes:
        - "検査の変更（.spec/requirements/REQ-005.md、tests/bitz-sdd/test_e03_fixes.py）: 検査の変更は追加だけで、REQ-005 の試験の登録と新しい試験である"
---

# PLAN-002 実地の利用で見つけた使いにくさを直す（E03の発見、0.12.0）

## 目的

提案40 §3.4のE03の発見のうち、`bitz-sdd`で直せる4件を、0.12.0として直す（REQ-005）。

| 発見 | 直すこと |
|---|---|
| 3 | `plan pass`で記録した後の結果に、受け付けた確認を反映する |
| 6 | 新しい記録で足りるTASKについて、古い記録の理由を示さない |
| 7 | `record verify`の記録に手元の絶対パスが入れば、warningで知らせる |
| 8 | 記録が古くなった回帰に、採り直すコマンドを示す。すべての段階を通過した`active`のPLANに、`done`にすることを示す。`main`を取り込んだ後の採り直しを、スキルの手順に書く |

発見1・4（CoreのTASKの境界）はE05へ回す。発見5（担当の一時ファイル）は、担当の役割定義を直す別のPRとする。

## 進め方

- P1で、要件（REQ-005）の承認を得て、規範を書き、独立の検分を受ける。
- P2で、fixture、実装、独立の検分、案内の順に進める。`verify`の記録は、P2のTASKがすべて終わってからまとめて採る。
- 発見8の案内のとおり、`main`を取り込んだら記録を採り直し、すべての段階を通過したらPLANを`done`にする。
- 段階の通過は利用者が判断する。記録を含むので、PRはマージコミットで統合する。
