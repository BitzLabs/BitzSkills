# TASK-066 隔離クローン実地確認（`PLAN-022` P2 `manual` 条件）

- 隔離場所: `.venv/probe-w3-live/`（一時 Git リポジトリを作成し、確認後に削除済み）
- 構成: `PLAN-001`（P1 `exit: [quality: {scope: phase}]`）・`TASK-001`（`changes: ["src/"]`, `x-risk: Q2`）に対し、`C0` で品質証拠（`quality-plan`, `diff-review`）と実 `bitz check` / `bitz context` を収集した `review.json` を作成。

## 実測結果
1. **`C1` で無関係ファイル `src/b.py` を追加した直後の `bitz-sdd plan status PLAN-001`**:
   - `quality` 条件の結果: **`stale`**（`src/` 配下にファイルが増えたため既存証拠が古いと判定）
2. **`quality_doc.py revalidate-evidence` を実行**:
   - コマンド: `quality_doc.py revalidate-evidence review.json --evidence-id quality-plan --evidence-id diff-review --commit <C1> --by Reviewer --reason "src/b.py is unrelated to TASK-001" --checked-path src/b.py`
   - 終了コード: `0`、`status: "ok"`、`revalidatedEvidenceIds: ["quality-plan", "diff-review"]`、`certifiesQuality: false`、`errors: []`
3. **再確認後の `bitz-sdd plan status PLAN-001`**:
   - `quality` 条件の結果: **`passed`**（`stale` から回復）
4. **`C2` で `src/c.py` を追加した後の `bitz-sdd plan status PLAN-001`**:
   - `quality` 条件の結果: **`stale`**（`C1` 以降の再変更を検出して再び `stale`）
