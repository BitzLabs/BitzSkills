種類: 差分の再レビュー
回: 2。担当: 続き（第1回 54d38117-48ad-4668-908d-c4cfcda0c3fd）
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p4、ブランチ spec/plan-030-p4-tasks、PR なし
対象のコミット: bbdb926e55d4007bb3cb790841bf9af4e18ce35a。基準: 5174d91d63c83a191f19020c6c650008d532c1dd（第1回対象）。後のコミットは、第1回レビュー記録、verify の記録、この依頼文だけである
起点: TASK-111、REQ-038:AC-07、REQ-036（AC-01〜AC-05）、ADR-115、ADR-117（Decision 5〜7）。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-111/plan.json（bbdb926e5 で確定記入済み）
証拠: 必須 requirements、rules-inventory、agent-rules-tests、size-and-pin、req036-reapproval（unit-and-branch は not_applicable）。
  更新した証拠: .spec/extensions/bitz-sdd/TASK-111/observations/verify-bbdb926e55d4007bb3cb790841bf9af4e18ce35a.json（bbdb926e5 で passed）、plan.json（確定記入・validate_quality.py plan valid）、evidence/rules-inventory.md、JOURNAL 追記。

変えたもの（bbdb926e5）:
- F-1 是正: `.spec/extensions/bitz-quality/TASK-111/plan.json` を `planningStatus: "proposed"`、`risk.band: "Q2"`、8観点、`flow: "full"`、`independentReviewPlanned: true`、必須証拠ID一覧（requirements、rules-inventory、agent-rules-tests、size-and-pin、req036-reapproval、unit-and-branch=not_applicable）へ確定記入し、`validate_quality.py plan` 通過と `bitz-sdd plan status PLAN-030` での未記入指摘解消を確認した。JOURNAL にも作り直した事実を記録した
- F-2 是正: `AGENTS.md` の `### 禁止（実行しない）` に「リモートのタグの削除。」を戻し、`evidence/rules-inventory.md` と `tests/tools/test_agent_rules.py`（`RULE_LIST` の負例付き検査）を更新した
- F-3 是正: `AGENTS.md` へ脱落していた 4 点（「表は書込みや試験の許可を与えない。」「草案の時は最初の TASK の最初の記録に、段階の下見の時は `plan pass` の結果の文かコミットの本文に書く」「ひな形は `.github/ISSUE_TEMPLATE/` にあり、スキルのひな形と一緒に直す」「PR 本文には目的・変更点・検証結果（上記コマンドの実出力）を含める」）を戻した（30,127 bytes < 32,768 bytes）

前の回の所見と処置:
- F-1（major）: bbdb926e5 で是正
- F-2（major）: bbdb926e5 で是正
- F-3（minor）: bbdb926e5 で是正

特に疑ってほしい所:
- F-1〜F-3 がすべて完全に解消されているか、`plan.json` の各必須証拠 ID が `review.json` と `bitz-sdd plan status PLAN-030` で整合するか
- `AGENTS.md` の再修正後も3つの囲み一致・32 KiB 上限・リンク整合が保たれているか
- 前版 `aacc404e7` との突合でほかに落ちた規則がないか

実行する検査: bitz check TASK-111、bitz-sdd plan status PLAN-030、tests/tools/test_agent_rules.py、tests/skills/test_repo_skills.py、tests/skills/test_standing_rules.py、validate_quality.py plan / review。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task111/（使い捨て。Python の shutil.rmtree を使用し rm -rf は使わない）、.spec/extensions/bitz-quality/TASK-111/diff-review.md（`## 第2回` の見出しで追記）と review.json（bbdb926e5 を対象に更新）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-111 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
