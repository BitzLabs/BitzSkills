種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p5、ブランチ spec/plan-030-p5-tasks
対象のコミット: aafc919146383d1322f63dc93dd1016620930875。基準: df309b27638aa452eac4027f8ec9ca27a7e76b2f
起点: TASK-131、REQ-006:AC-01、REQ-006:AC-03、REQ-006:AC-04、REQ-038:AC-07。リスク帯: Q2（TASK-131 の x-risk および plan.json による）
品質計画: .spec/extensions/bitz-quality/TASK-131/plan.json。作った担当: 頼む側が作った
証拠:
- 必須: quality-plan、requirements、pin-and-rules-tests
- 取得済み:
  - quality-plan: .spec/extensions/bitz-quality/TASK-131/plan.json（validate_quality.py plan: valid）
  - pin-and-rules-tests: .spec/extensions/bitz-sdd/TASK-131/observations/verify-aafc919146383d1322f63dc93dd1016620930875.json（bitz-sdd record verify TASK-131、対象コミット aafc91914）。あわせて test_repo_skills・test_standing_rules・test_agent_rules 計 28 件 OK（終了 0）
- 不足: requirements（担当が一次文書・差分・固定先コミットを直接検分して diff-review.md に記録する）
変えたもの:
- .agents/skills-pin.json: commit を b44cc93e932bf35e69563ac8d035ef063b559ff6 から 74228961063e3993f53c4bb5c29981c69ff533d8 へ更新
- .agents/skills/sdd-converge/SKILL.md、.agents/skills/sdd-implement/SKILL.md、.agents/skills/sdd-implement/references/extension-cli.md、.agents/skills/sdd-implement/references/standing-rules.md: 固定先コミット 742289610 の正本内容へ同期
- AGENTS.md: 利用者の事前承認を得た 3 行のみ更新（bitz-sdd 囲み開始目印 0.22.2→0.22.3、bitz-sdd 導入コマンドのコミットハッシュを 742289610 へ、版表示例 0.22.2→0.22.3）
- docs/04.提案資料/48_スキルのこのリポジトリへの反映.md: §7 に 2026-12-29 PLAN-030 P5（TASK-131）の固定先更新記録を追記
- .spec/extensions/bitz-quality/TASK-131/plan.json、.spec/journal/TASK-131.md、.spec/extensions/bitz-sdd/TASK-131/observations/verify-aafc919146383d1322f63dc93dd1016620930875.json: 品質計画・経過・検証記録

評価してほしい解釈:
- 固定複製（.agents/skills/）、.agents/skills-pin.json、AGENTS.md の 3 行、提案48 §7 が固定先コミット 74228961063e3993f53c4bb5c29981c69ff533d8 と完全に整合し、REQ-006:AC-01・AC-03・AC-04、REQ-038:AC-07、agents/skills.md を満たしているか。
- 固定先コミット 742289610 と HEAD の間で複製する正本（plugins/）に差分がなく、AGENTS.md の守りの文言が意図せず変わったり弱まったりしていないか。
分かっている限界:
- 利用者環境への bitz-sdd 0.22.3 導入は統合後に行う。
- P3〜P5 の古くなった verify・品質証拠の再確認およびタグ公開（skills-v0.1.2）は次段 TASK-133 で行う。
特に疑ってほしい所:
- AGENTS.md の差分が承認済みの 3 行（囲み開始目印の版、導入コマンドのコミット、版表示例）のみに限定されており、Codex 読み込み上限（32 KiB）にも収まっているか。
- .agents/ 配下の固定複製が 742289610 の正本と 1 バイトも違わず、シンボリックリンク（.claude/skills 等）が維持されているか。
選んだ見方: 悪い読み方を探す、壊して確かめる、前の版と比べる
前の回の所見と処置: なし

実行する検査:
- cd .worktrees/plan-030-p5 && bitz check TASK-131 --format json
- cd .worktrees/plan-030-p5 && bitz-sdd lint --only-new-warnings --base df309b27638aa452eac4027f8ec9ca27a7e76b2f --format json
- cd .worktrees/plan-030-p5 && UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src:$PWD/plugins/bitz-sdd/src:$PWD/tests/skills:$PWD/tests/tools" uv run --offline --project plugins/bitz-sdd python -m unittest test_repo_skills test_standing_rules test_agent_rules
- cd .worktrees/plan-030-p5 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-131/plan.json
- cd .worktrees/plan-030-p5 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py review .spec/extensions/bitz-quality/TASK-131/review.json
使ってよい外の読み取り: なし
書いてよい場所と成果物:
- 使い捨ての置き場: .venv/probe-review-task-131/（終了時に削除）
- 所見の全文: .worktrees/plan-030-p5/.spec/extensions/bitz-quality/TASK-131/diff-review.md
- 型のある品質レビューの記録: .worktrees/plan-030-p5/.spec/extensions/bitz-quality/TASK-131/review.json（diff-review.md を書いてから SHA-256 を採り、review.json を作成・validate_quality.py review で検証する。subjectCommit は aafc919146383d1322f63dc93dd1016620930875 とする）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md による。
