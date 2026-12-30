---
id: "TASK-141"
title: "bitz-sdd の環境変数 BITZ_SDD_CORE で引用符を解釈して起動できるようにする"
status: "done"
relations:
  addresses:
    - REQ-042:AC-01
    - REQ-042:AC-02
    - REQ-042:AC-03
    - REQ-042:AC-04
  requires:
    - TASK-140
changes:
  - "plugins/bitz-sdd/spec/01_共通契約.md"
  - "plugins/bitz-sdd/src/bitz_sdd/"
  - "tests/unit/bitz-sdd/"
  - "tests/bitz-sdd/"
  - "tests/tools/arch-config.json"
  - ".spec/requirements/REQ-042.md"
  - ".spec/extensions/bitz-sdd/TASK-141/"
  - ".spec/extensions/bitz-quality/TASK-141/"
x-plan: PLAN-033
x-phase: P2
x-risk: Q2
---

# TASK-141 bitz-sdd の環境変数 BITZ_SDD_CORE で引用符を解釈して起動できるようにする

## Objective

`REQ-042` に沿って、`BITZ_SDD_CORE` の引数列分割を POSIX 引用符解釈（`shlex.split(..., posix=True)`）へ改め、空白を含むパスや引用符付き引数を安全に起動できるようにし、構文誤り時は `EXT-CORE-UNAVAILABLE`（終了コード 3）で返す。

構造メモ:

- 責務: 新設または分離した純粋核（`bitz_sdd.core_argv` 等）は環境変数文字列を受け取り、`shlex.split(..., posix=True)` による分割と空・先頭空・構文誤りの判定を行う。外殻の `bitz_sdd.core` はその結果を使って `subprocess.run` でシェルを介さず起動し、分割不能時は `EXT-CORE-UNAVAILABLE` を報告する。`bitz_sdd.cli` は `--help` の説明文を更新する。
- 境界: 純粋核は標準ライブラリ（`shlex` 等の I/O なし）のみに依存し、`tests/tools/arch-config.json` の `pureCore` へ登録する。プロセス起動と環境変数参照は外殻 `bitz_sdd.core` に留める。
- 試験の層: `REQ-042:AC-01`〜`AC-03` の全境界ケース（未設定・空白のみ・単一/二重引用符・空白含むパス・エスケープ・シェルメタ文字・未閉鎖引用符・空引用符）は `unit` 層（`tests/unit/bitz-sdd/test_core_argv.py`、`UnitRunner`）で検証する。実プロセス起動・`EXT-CORE-UNAVAILABLE`（終了コード 3）・`--help` 文言は `integration` 層（`tests/bitz-sdd/test_cli.py`）で検証する。

## Completion Criteria

- `01_共通契約.md`・純粋核・`core.py`・`cli.py`・単体試験・結合試験が実装され、`ArchCheck` 違反 0 件・`BranchCoverageCheck` 確認・全 `bitz-sdd` 試験が通過している
- `REQ-042.md` の `tests` に試験を登録し、`bitz-sdd record verify TASK-141` が `passed` で記録されている
- 品質計画（`plan.json`）・不変所見ファイル（`round-<回>.md`）・独立品質レビュー（`review.json`）が #638・#639 新運用に沿って記録され、`critical`・`major` が残っていない
