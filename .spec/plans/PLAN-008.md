---
id: PLAN-008
title: "Core 1.1 と SDD 0.15 の操作を7スキルに反映する"
status: done
phases:
  - id: P1
    title: "対応範囲と要件"
    exit:
      - spec: {id: REQ-012, status: approved}
      - check: clean
      - lint: clean
      - manual: 独立検分で対応範囲と要件に重大な指摘が残っていない
    passed:
      commit: "0d478eab2164d01e75b217899ee392f8b0e6cbc6"
      at: "2026-12-21"
      by: "hide"
      manual:
        - condition: "独立検分で対応範囲と要件に重大な指摘が残っていない"
          result: "利用者が独立検分で重大な指摘がなく検査が通ればP1通過と承認。ba1bdb64bの独立検分で重大0件、承認反映後の全自動条件も通過。"
  - id: P2
    title: "Core の操作と結果"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - quality: {scope: phase}
    passed:
      commit: "9d491ca04c89d583c2dc603466278ccbbda17509"
      at: "2026-12-21"
      by: "hide"
      notes:
        - "検査の変更（.spec/requirements/REQ-012.md、tests/skills/test_core_skill_commands.py）: 利用者がREQ-012への試験登録とtest_core_skill_commands.pyへの7例追加を確認項目1として了承し、TASK-032完了とP2通過を承認した。"
  - id: P3
    title: "SDD の計画から完了まで"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - quality: {scope: phase}
    passed:
      commit: "e4bc1d894cf68b1c2eb0b799159970b7f8aaa703"
      at: "2026-12-21"
      by: "hide"
      notes:
        - "検査の変更（.spec/requirements/REQ-012.md、tests/bitz-sdd/test_skill_workflow.py）: 利用者がREQ-012の試験登録とtest_skill_workflow.pyの追加を了承し、TASK-033完了とP3通過を承認した。"
  - id: P4
    title: "品質計画と独立レビュー"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - quality: {scope: phase}
    passed:
      commit: "0ccf1c3cab4ff773b99ac295fbcce39446c58dd0"
      at: "2026-12-22"
      by: "hide"
      notes:
        - "検査の変更（.spec/requirements/REQ-012.md、tests/bitz-sdd/test_quality_observations.py）: 利用者がREQ-012への試験登録とtest_quality_observations.pyの追加を了承し、TASK-034の完了とP4通過を承認した。"
  - id: P5
    title: "回帰試験と実操作"
    exit:
      - manual: 回帰試験と実操作の結果を記録し、正式評価とは分けた
      - tasks: done
      - check: clean
      - lint: clean
      - quality: {scope: phase}
    passed:
      commit: "26c5a9b7e7e9740c50edb8fa3847e24bd9c1cacd"
      at: "2026-12-22"
      by: "hide"
      manual:
        - condition: "回帰試験と実操作の結果を記録し、正式評価とは分けた"
          result: "回帰試験と7場面の実操作結果を開発用として記録し、正式評価と区別したことを示してTASK-035完了とP5通過を確認し、利用者から進めるよう指示を受けた。"
  - id: P6
    title: "固定複製の更新"
    exit:
      - manual: 固定コミットとの一致と導入案内を試験で確認した
      - tasks: done
      - check: clean
      - lint: clean
      - quality: {scope: phase}
    passed:
      commit: "0022f6e1da5c319b9b339e34771f28e575e4a1c4"
      at: "2026-12-22"
      by: "hide"
      manual:
        - condition: "固定コミットとの一致と導入案内を試験で確認した"
          result: "固定コミットと複製27件の一致、導入元と版の検査結果を確認し、利用者がTASK-036完了とP6通過を承認した。"
      notes:
        - "検査の変更（tests/skills/test_repo_skills.py）: 利用者が正本パス、導入先と版、注釈と継続行に関する検査の強化を承認した。"
---

# PLAN-008 Core 1.1 と SDD 0.15 の操作を7スキルに反映する

## 対象と担当

基準は main の 2ed848905。Core 1.1.0 と bitz-sdd 0.15.0 に合わせて plugins 配下の正本を改める。
PLAN-004、CLI の実装、評価の認定、仕様文書の一括移行、公開は対象外とする。

| 段階 | 担当 | REQ-012 | 確認すること |
|---|---|---|---|
| P2 | bitz-core | AC-01〜03 | 書込み4操作の下見と保存、index の範囲、verify の事前表示・選択・全件の結果と安全確認 |
| P3 | sdd-plan | AC-02、04 | 草案の作成と保存、用語集と章立ての lint。承認を代行しない |
| P3 | sdd-implement | AC-02〜05 | plan next、事前表示と試験、許可された文書生成と鮮度の再検査 |
| P3 | sdd-track | AC-05 | 単独照会、転記、正式記録の区別。照会から生成や試験へ進まない |
| P3 | sdd-converge | AC-02〜05 | 全件の証拠、生成対象がある場合の鮮度、段階通過と状態変更の人による判断 |
| P4 | quality-plan | AC-06〜07 | 起動前の安全確認の計画。予定と実績を分ける |
| P4 | quality-review | AC-03、06〜07 | 独立した検分で補助操作の全件合格への混入を検出。共通観測形式の旧記録と新しい正負例を照合 |

## 進め方

- P1 は仕様と計画の検分。REQ-012 の承認と独立検分を条件とする。TASK は実作業を始める P2 からとし、並行作業の TASK-028〜031 を使わない。
- 各段階で作業前に対象ファイルと試験を TASK に明記し、正本と一緒に回帰試験を加える。実行した検査と独立レビューを記録する。
- P5 はスキル単体試験と評価契約の監査を行い、隔離した作業場所で下見、選択、全件、照会、文書の生成と鮮度検査を試す。利用する版を記録し、R05・R06 の認定に数えない。
- P6 は REQ-006 に従う別 TASK とする。確定コミットから7スキル、スキーマ、例を複製し、固定の記録と導入案内を合わせる。提案48に記録し、固定した実行体の版と参照先の一致も試験する。利用者環境にはインストールしない。

## 根拠

- Core の書込み、補助操作、索引は ADR-100、101、104 と Core の操作仕様による。書込みの下見は成功0、verify の補助操作の正常終了は5。選択の失敗や遮断は実際の結果を使う。
- bitz-sdd の用語集は 0.13、単一の生成は 0.14、複合の生成は 0.15 から。plugins/bitz-sdd/spec/12_glossary.md と同 13_doc_build.md を参照する。複合の生成でも lint は単一の範囲に限る。
- 作業開始時の固定版は Core 1.1.0 と bitz-sdd 0.12.0。P6 まで固定複製を直接直さない。旧版で未対応の機能は、対象版の有無を調べてから使う。
