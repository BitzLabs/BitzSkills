種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p5、ブランチ spec/plan-030-p5-tasks
対象のコミット: 19acdc8e50a436cfa2cbc8a68621ae5c049e9369。基準: 575d7ed19b956de07a26223173b2973a7fc2e6d4
起点: TASK-130、REQ-039:AC-03、REQ-039:AC-04、PLAN-030（P5）。リスク帯: Q2（TASK-130 の x-risk および plan.json による）
品質計画: .spec/extensions/bitz-quality/TASK-130/plan.json。作った担当: 頼む側が作った
証拠:
- 必須: quality-plan、requirements、sample-project-run、feedback-triage、verify-record
- 取得済み:
  - quality-plan: .spec/extensions/bitz-quality/TASK-130/plan.json（validate_quality.py plan: valid）
  - sample-project-run: .spec/extensions/bitz-quality/TASK-130/evidence/sample-project-run.md（リポジトリ外の一時的な見本プロジェクトでの Claude Code 2.1.355 / Sonnet 2回実行結果、利用者設定の前後ハッシュ完全一致、一時ディレクトリ削除確認）
  - feedback-triage: .spec/extensions/bitz-quality/TASK-130/evidence/feedback-triage.md（P1〜P5 延べ40件の収集・仕分け・GitHub Issue #635〜#641 起票結果・CLI集計見送り判定）
  - verify-record: .spec/extensions/bitz-sdd/TASK-130/observations/verify-19acdc8e50a436cfa2cbc8a68621ae5c049e9369.json（bitz-sdd record verify TASK-130、対象コミット 19acdc8e5）
- 不足: requirements（担当が一次文書・JOURNAL 全件・提案52・証拠を直接突き合わせて diff-review.md に記録する）
変えたもの:
- docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md: 確認日を 2026-12-29 に更新し、§13（見本プロジェクト確認結果、P3〜P5 気付き仕分け結果と行き先 #635〜#641、CLI集計要否判定）を追記
- .spec/extensions/bitz-quality/TASK-130/plan.json、evidence/sample-project-run.md、evidence/feedback-triage.md、.spec/journal/TASK-130.md、.spec/extensions/bitz-sdd/TASK-130/observations/verify-19acdc8e50a436cfa2cbc8a68621ae5c049e9369.json: 品質計画・証拠・経過・検証記録

評価してほしい解釈:
- 提案52 §13.2 および feedback-triage.md の件数・出典（JOURNAL 32件＋提案52 §4.3・§11 の8件＝延べ40件 → 直す 7項目・元8件、続ける 8項目・元18件、見送る 13項目・元14件）が、実際の JOURNAL ファイル（TASK-104〜112、TASK-129）および提案52 §4.3・§11 と漏れなく一致しているか。
- 見本プロジェクトでの確認結果（sample-project-run.md、提案52 §13.1）が、PLAN-030 P5 の手動条件「見本のプロジェクトで、スキルに書いた集め方のとおりに、気付きを集められた」および提案52 Q2 の根拠として妥当か。
- CLI 集計（bitz-sdd report 等）の提案を見送る判定（提案52 §13.3）が、提案52 §4.2 の基準と整合しているか。
分かっている限界:
- 見本プロジェクトの確認は Claude Code 2.1.355（Sonnet）で各 1 回ずつの実行であり、他 CLI（Codex・Antigravity）でのモデル呼出し確認は行っていない。また、一時的な見本プロジェクト自体は終了後に削除済みである。
- 起票した GitHub Issue #635〜#641 の実在は外部（GitHub）の読み取りを伴うため、担当からはリポジトリ内記録のみの確認となる（使ってよい外の読み取りは「なし」）。
特に疑ってほしい所:
- JOURNAL（TASK-104〜112、TASK-129）の `- 気付き:` 行の件数・内容に集計漏れや計算誤りがないか。
- 提案52 §13 と evidence/ の記述に、秘密情報・個人情報・手元の絶対パスが紛れ込んでいないか。
- `TASK-130` の完了条件をすべて満たしているか。
選んだ見方: 記録を事実と突き合わせる、悪い読み方を探す
前の回の所見と処置: なし

実行する検査:
- cd .worktrees/plan-030-p5 && bitz check TASK-130 --format json
- cd .worktrees/plan-030-p5 && bitz-sdd lint --only-new-warnings --base 575d7ed19b956de07a26223173b2973a7fc2e6d4 --format json
- cd .worktrees/plan-030-p5 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-130/plan.json
- cd .worktrees/plan-030-p5 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py review .spec/extensions/bitz-quality/TASK-130/review.json
使ってよい外の読み取り: なし
書いてよい場所と成果物:
- 使い捨ての置き場: .venv/probe-review-task-130/（終了時に削除）
- 所見の全文: .worktrees/plan-030-p5/.spec/extensions/bitz-quality/TASK-130/diff-review.md
- 型のある品質レビューの記録: .worktrees/plan-030-p5/.spec/extensions/bitz-quality/TASK-130/review.json（diff-review.md を書いてから SHA-256 を採り、review.json を作成・validate_quality.py review で検証する。subjectCommit は 19acdc8e50a436cfa2cbc8a68621ae5c049e9369 とする）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md による。
