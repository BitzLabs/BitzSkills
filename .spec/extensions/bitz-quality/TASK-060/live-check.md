# TASK-060 実地確認記録（`live-check`）

## 目的

`PLAN-019` P2 の `manual` 条件:
> 既存の `TASK-058` の一次資料を隔離環境へ写し、`init-plan`・`init-review`・`add-core`・`update-evidence` で生成・更新した文書が `validate_quality.py` を通過し、SHA-256 と `rawResult` が一次資料と一致することを確かめた

## 実施手順（2026-12-25）

1. 隔離環境 `.venv/probe-w4-live/` へ `.spec/extensions/bitz-quality/TASK-058/` の一次資料（`context-TASK-058.json`、`diff-review.md`、`arch.md`、`branch-coverage.md`、`conformance.md`、`live-check.md`、`pr-ci-log.md`）を複製した。
2. 隔離環境上で `plugins/bitz-quality/scripts/quality_doc.py` の 4 サブコマンドを順に実行した:
   - `init-plan --output ... --commit 05fa5d7e1d9b615ef724d1ea34b217780974f4f9 --band Q2 --origin REQ-027:AC-01 --goal "TASK-058 実地確認"`
   - `add-core <plan.json> --input .../context-TASK-058.json --source .spec/extensions/bitz-quality/TASK-058/context-TASK-058.json --role current_gate --role-reason "TASK-058 interpret context" --argv bitz context TASK-058 --purpose interpret --format json`
   - `init-review --output <review.json> --commit 05fa5d7e1d9b615ef724d1ea34b217780974f4f9 --plan <plan.json>`
   - `add-core <review.json> --input .../context-TASK-058.json ...`
   - `update-evidence <review.json> --workspace <probe> --evidence quality-plan=.spec/extensions/bitz-quality/TASK-058/plan.json --evidence requirements=.spec/extensions/bitz-quality/TASK-058/diff-review.md`
3. `plugins/bitz-quality/scripts/validate_quality.py` で生成した `plan.json`・`review.json` の双方を検証し、SHA-256 と `rawResult` を一次資料と突合した。
4. 完了後、`.venv/probe-w4-live/` を削除した。

## 実測結果

- `init-plan` / `add-core`（plan） / `init-review` / `add-core`（review） / `update-evidence`: すべて `status: "ok"`、終了コード `0`
- `validate_quality.py plan`: `{"status": "valid", "scope": "format-and-declared-consistency", "certifiesQuality": false, "errors": []}`
- `validate_quality.py review`: `{"status": "valid", "scope": "format-and-declared-consistency", "certifiesQuality": false, "errors": []}`
- 一次資料との完全一致:
  - `context-TASK-058.json` SHA-256: `f235730eb15bfe89a13299b6853b8e291105a01284fa3906da2c0fd5d2696ee6`（`plan.json`・`review.json` の `coreResults[0].sha256` と一致、`rawResult` も一次 JSON と完全一致）
  - 生成 `plan.json` SHA-256: `92a24d2fe23b6e54753981a879a99d38883387ecc27c68991bcd40652e775acf`（`review.json` の `collectedEvidence` `quality-plan` と一致）
  - `diff-review.md` SHA-256: `d3ea183997b0808a1829fc768920a74b8d4a8086bc6404f5cf468431dfff83d0`（`review.json` の `collectedEvidence` `requirements` と一致）
- 安全不変条件:
  - `review.json` の `qualityPlanPresent` が `true`、`notRerun` が `[]`（`"quality-plan"` 収集に伴う同期）
  - `review.json` の `decision` は `"unknown"` のまま（自動昇格なし）
