---
id: PLAN-033
title: "bitz-sdd の運用改善（#641・#640・#637）とレビュー・証拠運用の効果確認"
status: active
relations:
  related: [REQ-041, REQ-042, REQ-043]
phases:
  - id: P1
    title: "受入れ fixture の toolVersion プレースホルダ化（#641）"
    exit:
      - spec: {id: REQ-041, status: approved}
      - tasks: done
      - verify: {scope: phase}
      - quality: {scope: phase}
      - check: clean
      - lint: clean
      - manual: "単独 Q2 TASK（TASK-140）で、#638 の新運用（round-<回>.md の不変ファイル化と最終の証拠での subjectCommit 維持）により不要な採り直しが発生しないことを確かめた"
    passed:
      commit: "30ce5aa063557267972260a639ba385d15ec98ed"
      at: "2026-12-30"
      by: "hide"
      manual:
        - condition: "単独 Q2 TASK（TASK-140）で、#638 の新運用（round-<回>.md の不変ファイル化と最終の証拠での subjectCommit 維持）により不要な採り直しが発生しないことを確かめた"
          result: "TASK-140でround-1.md不変ファイル化とsubjectCommit(ae02f4407)固定により記録コミット・統合後もverify/qualityがpassedを維持し不要な採り直し0回を確認（使用スキル: sdd-converge、github-pr）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml、.spec/requirements/REQ-041.md、fixtures/bitz-sdd/tests/test_fixture_tools.py、ほか 1 件）: REQ-041テスト登録・test_fixture_tools.pyのAC-01〜04試験追加およびPR#649/#650の既知変更であり検査の緩和はないことを確認"
  - id: P2
    title: "bitz-sdd CLI 改善（#640・#637）と 0.23.0 版上げ・運用効果確認"
    exit:
      - spec: {id: REQ-042, status: approved}
      - spec: {id: REQ-043, status: approved}
      - tasks: done
      - verify: {scope: phase}
      - quality: {scope: phase}
      - check: clean
      - lint: clean
      - manual: "0.23.0 版上げ時に既存 944 件の fixture 書き換えが不要であること、および 2 つの Q2 TASK（TASK-141・TASK-142）の同梱 PR で #638・#639 の新運用（途中回 review.json 非作成・複数 Q2 TASK 最終の証拠 1 担当まとめ検分・軽微指摘運用）の効果を確かめた"
    passed:
      commit: "925997568b78af3dbacc6c911e9b877cd1efef85"
      at: "2026-12-30"
      by: "hide"
      manual:
        - condition: "0.23.0 版上げ時に既存 944 件の fixture 書き換えが不要であること、および 2 つの Q2 TASK（TASK-141・TASK-142）の同梱 PR で #638・#639 の新運用（途中回 review.json 非作成・複数 Q2 TASK 最終の証拠 1 担当まとめ検分・軽微指摘運用）の効果を確かめた"
          result: "0.23.0版上げで既存944件expected.jsonの変更0件、#638/#639新運用によりQ2 2TASKを1担当まとめ検分1回で収束し不要な採り直し0回を確認（使用スキル: sdd-converge、github-pr）"
      notes:
        - "検査の変更（.spec/requirements/REQ-042.md、.spec/requirements/REQ-043.md、fixtures/bitz-sdd/tests/test_fixture_tools.py、ほか 6 件）: REQ-042・REQ-043の単体/結合試験およびtest_fixture_tools.pyのミューテーション追加であり検査の緩和はないことを確認"
---

# PLAN-033 bitz-sdd の運用改善（#641・#640・#637）とレビュー・証拠運用の効果確認

## 目的

GitHub Issue #641・#640・#637 を 2 段階で解決し、あわせて PR #647（#638）・PR #648（#639）で導入した品質証拠・独立レビュー新運用の実地効果を確認する。

## 段階の構成

- **P1（TASK-140 / Q2 / 単独 PR）**: `REQ-041`（#641）を実装し、`fixtures/bitz-sdd/` の 944 件の `expected.json` を `"{{toolVersion}}"` プレースホルダへ統一する。944 ファイルの機械的置換を機能変更から分離し、単独 Q2 TASK で #638 の効果を確認する。
- **P2（TASK-141・TASK-142 / Q2×2 / 同一 PR）**: `REQ-042`（#640: `BITZ_SDD_CORE` の引用符解釈）と `REQ-043`（#637: JOURNAL 状態 `再確認` 追加）を実装し、`bitz-sdd 0.23.0` へ版上げする。P1 の成果により版上げ時の既存 fixture 書き換え 0 件を実証するとともに、2 つの Q2 TASK を同一 PR に束ねて #638・#639 の効果を実地確認する。

## 非目標

- `bitz-core` の変更、および `.agents/skills/` の固定先更新（別作業とする）。
- `quality_doc.py` や `bitz-sdd` の古さ判定（`08_plan_status.md`）の仕様変更（本 PLAN での効果確認後に要否を判断する）。
