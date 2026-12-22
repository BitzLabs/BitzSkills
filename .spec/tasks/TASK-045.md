---
id: "TASK-045"
title: "章立てマニフェストの作成と ADR-109・CI 自己適用 3 検査の配線・試験"
status: "done"
relations:
  addresses:
    - REQ-015:AC-01
    - REQ-015:AC-02
    - REQ-015:AC-03
    - REQ-015:AC-04
    - REQ-015:AC-05
    - REQ-015:AC-06
changes:
  - ".spec/extensions/bitz-doc.yaml"
  - ".github/workflows/ci.yml"
  - "tests/tools/ci_changes.py"
  - "tests/tools/test_ci_changes.py"
  - "tests/tools/test_repo_wiring.py"
  - "tests/tools/test_self_doc_spec.py"
  - "AGENTS.md"
  - ".spec/requirements/REQ-015.md"
  - ".spec/extensions/bitz-sdd/TASK-045/"
  - ".spec/extensions/bitz-quality/TASK-045/"
x-plan: PLAN-011
x-phase: P2
x-risk: Q2
---

# TASK-045 章立てマニフェストの作成と ADR-109・CI 自己適用 3 検査の配線・試験

## Objective

リポジトリ自身の章立てマニフェスト `.spec/extensions/bitz-doc.yaml` を作成し、承認済み `ADR-109` に基づいて
`tests/tools/ci_changes.py` と `.github/workflows/ci.yml` を更新し、軽量経路（`spec-check`）および通常経路（`core-unit`）の双方で
自己適用 3 検査（`bitz check --full`、`bitz-sdd lint`、`bitz-sdd doc build --check`）を実行するように配線・検証する（`REQ-015` AC-01〜AC-06）。

- `.spec/extensions/bitz-doc.yaml` に `outputDir: docs`、対象時点の承認済み REQ 群を収録する `chapters`、および `docs/表記規則.md` と `docs/03.詳細設計/schemas/` 配下の 4 つの JSON Schema を参照する `appendices` を定義する。
- `tests/tools/ci_changes.py` の軽量経路対象判定へ `doc build` 管理対象パス 9 種を追加し、`tests/tools/test_ci_changes.py` で許可・除外（手書き `docs/`、サブディレクトリ、非 `.md`、非許容モード）を検証する。
- `.github/workflows/ci.yml` の `spec-check` へ `bitz-sdd doc build --check --format json` と基準版エラー時の安全側停止を加え、`core-unit` の `ArchCheck と BranchCoverageCheck` 手順より前に自己適用 3 検査の手順を追加する。既存の `REQ-007`（UnitRunner）および `REQ-013`（最後のステップ契約）を弱めない。
- `tests/tools/test_repo_wiring.py` で `spec-check`・`core-unit` の配線とシェル動作（正常時の 3 検査継続実行、各検査の失敗、起動種別ごとの基準版解決、基準版解決不能時の即時失敗）を検証し、`tests/tools/test_self_doc_spec.py` で章立てマニフェストと隔離コピー上の安全共存・生成鮮度（AC-01・AC-02）を検証して `REQ-015` の `tests` へ登録する。
- `AGENTS.md` の CI 説明を更新する。
- 提案43 §8.2 の4 に従い、本 TASK の `changes` には `docs/` を含めない。初版 `docs/` の生成は本 TASK の完了後に独立コミットで `bitz-sdd doc build` を実行して行う。

## Completion Criteria

- `.spec/extensions/bitz-doc.yaml` に対する `bitz-sdd lint --format json` が終了コード 0（`EXT-CORE-*` および `DOC-CONFIG-*` エラー 0 件）で通過する
- `tests/tools/test_ci_changes.py` で `doc build` 管理対象パス 9 種の許可と手書き `docs/` 等の除外が実証されている
- `tests/tools/test_repo_wiring.py` で `spec-check` と `core-unit` の配線および合成リポジトリでの自己適用 3 検査シェル（継続実行・各検査失敗・起動種別基準版・基準版解決不能時の即時失敗）が実証されている
- `tests/tools/test_self_doc_spec.py` で隔離コピー上の `bitz-sdd doc build` と `--check` の通過および共存対象手書き資産 6 項目の無変更・管理外保持が実証されている
- `REQ-015` の `tests` に AC-01〜AC-06 に対応する試験が登録され、`record verify` が通過している
- 品質計画と、作業者と別の担当による独立品質レビュー（`review.json`）が `.spec/extensions/bitz-quality/TASK-045/` に記録されている
