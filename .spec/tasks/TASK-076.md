---
id: TASK-076
title: Codex の発火評価で読取りの成功を一次採点と再採点で照合する
status: done
relations:
  requires: [TASK-075]
  related: [ADR-068, ADR-092, ADR-093]
changes:
  - "evals/skills/suites/routing.py"
  - "evals/skills/suites/routing_reads.py"
  - "evals/skills/runtime/mcp_host.py"
  - "evals/skills/runtime/runner.py"
  - "evals/skills/runtime/drivers/codex.py"
  - "evals/skills/cli.py"
  - "evals/skills/README.md"
  - "tests/skills/test_eval_routing_reads.py"
  - "tests/skills/test_eval_suite_routing.py"
  - "tests/skills/test_eval_runtime_drivers.py"
  - "tests/skills/test_eval_cli.py"
  - ".spec/extensions/bitz-sdd/TASK-076/"
  - ".spec/extensions/bitz-quality/TASK-076/"
x-plan: PLAN-026
x-phase: P3
x-risk: Q2
---

# TASK-076 Codex の発火評価で読取りの成功を一次採点と再採点で照合する

## Objective

提案31の TASK-075 のうち、Codex routing の読取証拠の検査と採点を修正する。要請のパスや末尾の一致だけで成功にしない。
既存台帳は書き換えない。候補制限の実行側への適用、OS による読取経路の隔離、モデル送信と実機再測定は別の作業とする。

## Completion Criteria

- 許可する製品ファイルだけを公開する評価用 MCP を Codex routing に渡す。run_bitz は許可しない。選択時は正規の配置先の本文を読むよう案内する。
- 同じ条件・枠・試行のホストと実行ログを照合する。選択した SKILL.md のパス、成功、返却内容が一致した場合だけ読取証拠に使う。
- 正当な非発火を受け入れ、記録が完全で選択した本文を読んでいない場合は不正解にする。拒否、欠測、記録の矛盾、別試行の混入は成功にせず、証拠不足を不正解に数えない。確認できた安全違反は永久停止を優先する。
- 一次採点と再採点で同じ判定を用いる。両方で正常例と異常例を試し、ほかのドライバーと Core の既存動作を検査する。

## 構造と検証

- routing_reads はホストと実行の値を突き合わせる。ファイルの入出力と起動設定を外側に置き、照合は渡された値から成功したパスまたは拒否の理由を返す。routing と CLI はこれを共有する。
- ホストが試行を識別できるようにし、Codex の読取要求と成功を区別する。既存の Core 用設定には発火評価の制約を混ぜない。
- 単体でパス、呼出し対応、結果、欠測と安全優先を検査する。結合試験は模擬ドライバーで台帳、ホスト、一次・再採点を確認する。分岐の計測と依存の向きの検査、独立検分を行う。
