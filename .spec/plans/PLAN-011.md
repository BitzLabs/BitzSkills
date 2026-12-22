---
id: PLAN-011
title: "リポジトリ自身の doc build 生成土台と CI 鮮度検査（提案43 第4段・第1計画）"
status: active
relations:
  serves:
    - MS-001
  related:
    - REQ-009
    - REQ-010
    - REQ-013
    - REQ-015
phases:
  - id: P1
    title: "要件と計画"
    exit:
      - spec: {id: REQ-015, status: approved}
      - check: clean
      - lint: clean
      - manual: 利用者が ADR-109 を承認して accepted とし、ADR-033 に従い ADR-107 および ADR-056 へ部分改訂の 3 点記録を反映した
      - manual: 独立の検分で ADR-109・MS-001・MS-002・REQ-015・PLAN-011・TASK-045 に重大な指摘が残っていないことを確かめた
    passed:
      commit: "f802703a4a7f08e6d751d555e8863fd564fd3694"
      at: "2026-12-22"
      by: "HIDE"
      manual:
        - condition: "利用者が ADR-109 を承認して accepted とし、ADR-033 に従い ADR-107 および ADR-056 へ部分改訂の 3 点記録を反映した"
          result: "PR #543（f802703a4）で ADR-109 を承認し accepted へ変更、ADR-107 と ADR-056 へ ADR-033 の 3 点記録を反映済みであることを確認した"
        - condition: "独立の検分で ADR-109・MS-001・MS-002・REQ-015・PLAN-011・TASK-045 に重大な指摘が残っていないことを確かめた"
          result: "独立 reviewer の再検分で CONDITIONAL_PASS（重大指摘 0 件）を確認し、条件の中 2 件・軽微 3 件をすべて反映済みであることを確認した"
  - id: P2
    title: "生成土台と CI 鮮度検査"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: TASK-045 完了後の独立コミットで bitz-sdd doc build を実行し、docs/ への安全共存生成と --check 通過、および共存対象の手書き資産 6 項目の無変更を確かめた
      - manual: PR の CI ログで自己適用 3 検査（check / lint / doc build --check）が実行されて成功したことを確かめた
    passed:
      commit: "38d2c1b7ffdbbdc32b48927bef9626ce0fecc37a"
      at: "2026-12-23"
      by: "HIDE"
      manual:
        - condition: "TASK-045 完了後の独立コミットで bitz-sdd doc build を実行し、docs/ への安全共存生成と --check 通過、および共存対象の手書き資産 6 項目の無変更を確かめた"
          result: "独立コミット（e7ab3d28c・52b62474d）で bitz-sdd doc build を実行し、doc build --check 通過（81 ファイル）と共存対象の手書き資産 6 項目の無変更（git diff 0 件）を確認した"
        - condition: "PR の CI ログで自己適用 3 検査（check / lint / doc build --check）が実行されて成功したことを確かめた"
          result: "PR #548 の GitHub Actions Run 51088286570（Job 157751373469）で core-unit の自己適用 3 検査および全 17 チェックの成功と Contents: read 権限維持を確認した"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/bitz.yaml、.spec/extensions/bitz-doc.yaml、ほか 6 件）: 検査関連の変更のうち .spec/bitz.yaml・REQ-014・test_structure_rules.py は origin/main（PLAN-010）の取り込みによるもの、.github/workflows/ci.yml・.spec/extensions/bitz-doc.yaml・REQ-015 の tests 登録・test_ci_changes.py・test_repo_wiring.py・test_self_doc_spec.py は TASK-045 による ADR-109・REQ-015 の実装と試験追加であり既存契約を弱めていないことを独立レビューと利用者承認で確認した"
---

# PLAN-011 リポジトリ自身の doc build 生成土台と CI 鮮度検査（提案43 第4段・第1計画）

## 目的

[提案43](../../docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md) 第4段の最初の実行計画（`MS-001` 構成 1）として、
[ADR-109](../../docs/02.設計書/10_決定記録/ADR-109_軽量整合検査の対象にdoc-build生成物を含め鮮度検査を追加する.md) の裁定と、
リポジトリ自身の `.spec/extensions/bitz-doc.yaml`・初版 `doc build` 生成・CI 自己適用 3 検査の常時実行を完了させ、本 PLAN を短期に `done` へ閉じる。

## 非目標

- `docs/用語集.md` の `.spec/glossary/*.yaml` 移管（`MS-001` 構成 2。本 PLAN 完了後に別 REQ・別 PLAN として起票する）
- `docs/02.設計書/`・`docs/03.詳細設計/`・`docs/02.設計書/10_決定記録/`（ADR 107 件）の正本移管（`MS-001` 構成 3〜4）
- `docs/03.詳細設計/schemas/` の `schemas/core/` 移設・`ADR-050` 部分改訂・Core 適合監査切替・Gate A 再認定・旧 `docs/` 物理削除（`MS-001` 構成 5、スキル試行範囲外の別 PR）
- ドメイン別の厳密 Spec 化と実装・テストのリファイン（`MS-002`）
- `bitz-core` および `bitz-sdd` の機能追加

## 進め方

- **ID 選定の経緯**: 着手時点（`0d74a73bf`）で並行ブランチ `origin/claude/laughing-clarke-dxk19y`（提案44 Step 3）が `ADR-108`・`PLAN-010`・`REQ-014`・`TASK-042`・`TASK-043` を使用中のため、衝突を避けて `ADR-109`・`PLAN-011`・`REQ-015`・`TASK-045` を採番した。`TASK-044` は、`PLAN-010` の P3 で作る予定の TASK のために空けた。
- **P1（要件と計画）**: 草案（`ADR-109`、`MS-001`、`MS-002`、`REQ-015`、`PLAN-011`、`TASK-045`）を独立 `reviewer` が検分し、利用者の承認により `ADR-109` を `accepted`（あわせて `ADR-107` および `ADR-056` へ `ADR-033` の 3 点記録を反映）、`REQ-015` を `approved`、`PLAN-011` を `active`（および必要に応じ `MS-001` を `active`）にする。
- **P2（生成土台と CI 鮮度検査）**: `TASK-045`（Q2）で `.spec/extensions/bitz-doc.yaml`・`ci_changes.py`・`ci.yml`・試験・`AGENTS.md` を実装し、`record verify` と独立品質レビューを経て利用者判断で `done` にした後、**独立コミットで `bitz-sdd doc build` を実行**して初版 `docs/` を生成する（提案43 §8.2 の4: 実装 TASK の `changes` に `docs/` を含めない）。
- **`plan pass` および `PLAN-011` 状態変更後の鮮度維持**: `plan pass PLAN-011 P2` の記録や `PLAN-011` の `done` 変更は `.spec/plans/PLAN-011.md` を更新して `docs/` を陳腐化させるため、これらのコミット後（PR 統合前）にも独立コミットで `bitz-sdd doc build` を再実行し、`--check` 通過と CI 成功を確認してから統合する（`docs/` は `TASK-045` の関係パスに含まれないため、再生成しても `verify`・`quality` 記録は陳腐化しない）。
- **提案資料の進捗更新**: 提案43 の進捗欄の更新は `TASK-045` の `changes` に含めず、本 PLAN を `done` にした後の別コミットで行う（提案40 発見13）。
- **統合規約**: `record verify` と `plan pass` を含む PR はマージコミットで統合する。ADR・REQ の承認、PLAN の `active` / `done`、TASK の `done`、段階の通過（`plan pass`）はすべて利用者が判断する。
