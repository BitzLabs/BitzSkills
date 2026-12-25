---
id: PLAN-020
title: "bitz-sdd lint に基準版から増えた警告だけを示す --only-new-warnings を加える（提案50 W6）"
status: active
relations:
  related:
    - REQ-029
phases:
  - id: P1
    title: "要求"
    exit:
      - spec: {id: REQ-029, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で REQ-029・PLAN-020・TASK-061・TASK-062 に重大な指摘が残っていないことを確かめた"
    passed:
      commit: "5a10a4aab01b98150db734fd160c6b6403892f24"
      at: "2026-12-25"
      by: "Hide"
      manual:
        - condition: "独立の検分で REQ-029・PLAN-020・TASK-061・TASK-062 に重大な指摘が残っていないことを確かめた"
          result: "独立レビュー回1（major 2 件）をすべて修正し、新しい担当による回2で PASS（critical 0・major 0・minor 1・info 1）を確認した。minor 1 件（Verification 旧記述）も反映済み（sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 生成する仕様書の sdd-extension 章に REQ-029 を加え、章の説明を合わせただけで、検査は弱めていない"
  - id: P2
    title: "規範・fixture・実装"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "このリポジトリで bitz-sdd lint --only-new-warnings を実行し、既存の警告（2026-12-25 時点で 69 件）がすべて隠れて新規に追加した警告だけが示されることを隔離確認で確かめた"
    passed:
      commit: "9bde8b83090931d998babc9e7a73798c261ca395"
      at: "2026-12-25"
      by: "Hide"
      manual:
        - condition: "このリポジトリで bitz-sdd lint --only-new-warnings を実行し、既存の警告（2026-12-25 時点で 69 件）がすべて隠れて新規に追加した警告だけが示されることを隔離確認で確かめた"
          result: "このリポジトリおよび隔離クローンで bitz-sdd lint --only-new-warnings を実行し、既存の警告 69 件がすべて隠れて新規追加した禁止語警告 1 件（および基準版固有警告）だけが示されることを確かめた（live-check.md および独立レビューで再現済み。sdd-converge で下見）"
      notes:
        - "検査の変更（.spec/requirements/REQ-029.md、tests/bitz-sdd/test_lint_diff.py、tests/unit/bitz-sdd/test_lint_diff.py）: REQ-029 の AC-01〜AC-06 に新規試験 test_lint_diff.py（unit と integration）を追加・登録しただけで、既存の検査は弱めていない"
---

# PLAN-020 bitz-sdd lint に基準版から増えた警告だけを示す --only-new-warnings を加える（提案50 W6）

## 目的

[提案50](../../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md) §3.2 の W6 を実装する（`REQ-029`）。
`bitz-sdd lint` に読み取り専用オプション `--only-new-warnings` を加え（`0.17.0`）、既存出力との後方互換を保ったまま基準版から増えた警告だけを確認できるようにする。

## 非目標

- `--only-new-warnings` 未指定時の既定挙動の変更
- `lint-result.schema.json` の出力形式変更
- CI（`.github/workflows/ci.yml`）の `spec-check` / `core-unit` の `lint` コマンド変更（CI では引き続き全件検査を維持する）
- `.agents/skills/` の複製更新（提案48 §7 により別 TASK とする）

## 決めたこと（2026-12-25、利用者）

| # | 論点 | 決定 | 理由 |
|---|---|---|---|
| 1 | CLI の形 | 新オプション `--only-new-warnings` を追加し、既定は全件表示を維持する | 既存の fixture・試験・CI との後方互換を 100% 保つ |
| 2 | 絞り込み対象 | `error` と `info` は常に全件表示し、`warning` 全般について基準版からの増加分のみ表示する（基準版が読めない場合は安全側で全件表示） | 用語警告だけでなくサイズ警告等の既存ノイズも一括で抑え、重大な `error` や基準版エラーを見落とさない |

## 進め方

- **ADR**: 起こさない。ADR-091 の範囲の中で、`bitz-sdd lint` に読み取り専用の表示絞り込みオプションを追加する。
- **P1**: `REQ-029`・`PLAN-020`・`TASK-061`・`TASK-062` を独立に検分し、利用者が承認する。承認と同じ作業で `REQ-029` を `.spec/extensions/bitz-doc.yaml` の `sdd-extension` 章へ加え、`PLAN-020` を `active` にし、`bitz-sdd doc build` で生成し直す。
- **P2**: 規範は司令塔、受入れ fixture は `fixture-author`（`TASK-061`）、実装と単体・結合試験は `implementer`（`TASK-062`）が受け持つ。2 つの TASK は 1 つの PR で統合する（fixture は実装まで通らないため）。
- `record verify` と `plan pass` の記録を含む PR は、マージコミットで統合する。
