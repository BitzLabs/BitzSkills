---
id: TASK-026
title: "複合ワークスペースの doc build / --check の受入れ fixture を作り既存 fixture を更新する"
status: done
relations: {"addresses": ["REQ-011:AC-01", "REQ-011:AC-02", "REQ-011:AC-03", "REQ-011:AC-04", "REQ-011:AC-05", "REQ-011:AC-06", "REQ-011:AC-07"], "requires": ["TASK-025"]}
changes: ["fixtures/bitz-sdd/", "plugins/bitz-sdd/spec/", "plugins/bitz-sdd/schemas/", ".spec/extensions/bitz-sdd/TASK-026/", ".spec/extensions/bitz-quality/TASK-026/"]
x-plan: PLAN-007
x-phase: P2
x-risk: Q2
---

# TASK-026 複合ワークスペースの doc build / --check の受入れ fixture を作り既存 fixture を更新する

## Objective

P1 で確定した規範文書と JSON Schema だけを根拠に（実装コードを読まずに `fixture-author` へ委譲し）、
複合ワークスペースでの `bitz-sdd doc build` / `--check` の受入れ fixture（ルート・メンバー両配下からの全体生成、`<outputDir>/<workspace-id>/` 配置と全体表紙、横断参照リンク・逆引き・メンバー→ルートテスト対応・同名ローカル ID 非誤結合、用語集のワークスペース単位完全独立、`outputDir` ルート設定優先、入れ子複合ワークスペースと除外範囲内単一ワークスペースの独立生成、手書き共存・衝突停止・`--check` 一致/差分/衝突、Core 失敗・メンバーマニフェスト不正・入力変更・空出力保護、決定性、および既存コマンドの `EXT-MULTI-UNSUPPORTED` 維持）を `fixtures/bitz-sdd/` に作成する。
あわせて、`REQ-010:AC-05` 改訂により複合ワークスペース拒否ではなくなった既存 fixture `DOC-MULTI-UNSUPPORTED-001` を新仕様に合わせて更新または置換し、`fixtures/bitz-sdd/run_fixtures.py`・`validate_fixtures.py` に複合ワークスペース fixture 実行対応が必要な場合は整備する。

## Completion Criteria

- `REQ-011:AC-01`〜`AC-07` と規範の全ルールを網羅する受入れ fixture が `fixtures/bitz-sdd/` に追加され、`DOC-MULTI-UNSUPPORTED-001` が新仕様と整合している
- `uv run fixtures/bitz-sdd/validate_fixtures.py` および `uv run fixtures/run_fixture_tests.py --target bitz-sdd` が通過する
- `quality-plan` の計画と、作業者と別の担当（`reviewer`）による `quality-review` の結果が `.spec/extensions/bitz-quality/TASK-026/` に記録されている
