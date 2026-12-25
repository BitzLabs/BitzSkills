# TASK-062 隔離実地確認結果（`live-check`）

## 目的

`PLAN-020` P2 の `manual` 条件:
> このリポジトリで `bitz-sdd lint --only-new-warnings` を実行し、既存の警告（2026-12-25 時点で 69 件）がすべて隠れて新規に追加した警告だけが示されることを隔離確認で確かめた

## 実施内容と実測結果（2026-12-25）

1. 作業ツリー（`.worktrees/prop50-w6`）で通常実行と `--only-new-warnings` を比較:
   - `bitz-sdd lint --base origin/main --format json`: `status: "passed_with_warnings"`、警告 **70 件**（既存の 69 件 + 今回の新規試験登録による `PLAN-CHECK-CHANGED` 1 件）
   - `bitz-sdd lint --base origin/main --only-new-warnings --format json`: `status: "passed_with_warnings"`、既存の警告 69 件はすべて隠れ、常に残す基準版固有警告 `PLAN-CHECK-CHANGED`（`.spec/plans/PLAN-020.md`）の **1 件のみ**が出力された。
2. 隔離クローン（`.venv/probe-w6-live/`、確認後に削除）で `.spec/decisions/ADR-113.md` の末尾へ禁止語を含む 1 行（`- 隔離確認: 強い依存のテスト。`）を追加し、`bitz-sdd lint --base HEAD --only-new-warnings --format json` を実行:
   - `status: "passed_with_warnings"`
   - 出力された診断は新規追加した 1 件のみ:
     - `GLOSSARY-FORBID-TERM` / `.spec/decisions/ADR-113.md:66` / `禁止語「強い依存」が含まれている（正式名: 強い関係、TERM-REL-003）`
   - 既存の警告 69 件はすべて隠れた。
