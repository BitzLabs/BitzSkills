---
id: "TASK-067"
title: "TASK-SIZE 本文カウントの規範改訂と受入れ fixture を作成する"
status: "done"
relations:
  addresses:
    - REQ-032:AC-01
    - REQ-032:AC-02
    - REQ-032:AC-03
    - REQ-032:AC-04
    - REQ-032:AC-05
    - REQ-032:AC-06
changes:
  - "plugins/bitz-sdd/spec/"
  - "fixtures/bitz-sdd/"
  - ".spec/extensions/bitz-sdd/TASK-067/"
x-plan: PLAN-023
x-phase: P2
x-risk: Q1
---

# TASK-067 TASK-SIZE 本文カウントの規範改訂と受入れ fixture を作成する

## Objective

`REQ-032` に基づき、`plugins/bitz-sdd/spec/02_note.md` §10.3（および `01_共通契約.md`・`spec/README.md` の版 `0.20.0`）の規範を改訂し、受入れ fixture（`fixtures/bitz-sdd/cases/TASK-SIZE-*` および `0.20.0` の `toolVersion` 整合）を作成する。

- 規範の文言は司令塔が書き、受入れ fixture の改訂・追加は `fixture-author` へ委譲する（実装コードを読ませない）。
- 既存 `TASK-SIZE-001`〜`003` を本文カウント仕様に合わせて更新し、フロントマターが長大でも本文が目安以下なら `TASK-SIZE` にならない陰性ケースおよび空本文ケースを含めて網羅する。

## Completion Criteria

- `plugins/bitz-sdd/spec/02_note.md` §10.3 に `TASK-SIZE` の本文定義（フロントマターと終了 `---` 直後の LF 1 つを除外、空本文は 0 字・0 行）と `NOTE-SIZE`/`ADR-SIZE` 不変が明記されている
- `fixtures/bitz-sdd/cases/TASK-SIZE-*` が `REQ-032:AC-01`〜`AC-06` の陽性・陰性・境界条件を網羅し、`fixtures/bitz-sdd/validate_fixtures.py` の `TOOL_VERSION` を `0.20.0` に更新したうえで、`uv run fixtures/bitz-sdd/validate_fixtures.py`（問題 0 件）および `uv run fixtures/run_fixture_tests.py --target bitz-sdd` が通過する
- 独立レビューで規範と fixture に重大な指摘がないことを確認している
