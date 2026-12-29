種類: 実装
回: 1（前半 PR：定義と README の skills-v0.1.2 更新）。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/task-133、ブランチ docs/task-133-skills-v012
対象のコミット: 5c6ad42cfc4bb34c6fd158cf704b43ece04324d9。基準: 14c83d7e5088a3fa05cbc91762b6a931e73d69d1
起点: TASK-133、REQ-037:AC-01、REQ-037:AC-02、REQ-037:AC-06、REQ-037:AC-08。リスク帯: Q2（TASK-133 の x-risk および plan.json による）
品質計画: .spec/extensions/bitz-quality/TASK-133/plan.json。作った担当: 頼む側が作った
証拠:
- 必須（前半 PR 範囲）: quality-plan、requirements、release-and-distribution-tests（前半範囲）
- 取得済み:
  - quality-plan: .spec/extensions/bitz-quality/TASK-133/plan.json（validate_quality.py plan: valid）
  - release-and-distribution-tests: test_plugin_distribution・test_standing_rules・test_skills_release_check 計 49 件 OK（終了 0）、skills_release_check.py（skills-v0.1.1 → 14c83d7e5、status: checked、missed: []）、注釈付きタグ skills-v0.1.2（14c83d7e5）push 済み、bitz check TASK-133 passed
- 不足（統合後の後半 PR で取得予定）: upgrade-verification（前半 PR 統合後に公開定義を使って一時置き場で実施）、p3-p5-revalidation（後半 PR で全 12 TASK の record verify と品質証拠再確認を実施）
変えたもの:
- .claude-plugin/marketplace.json: 4 プラグインの ref を skills-v0.1.1 から skills-v0.1.2 へ更新
- README.md: 公開の状況・Antigravity の git clone タグ・bitz-sdd の導入コマンドと版表示例（0.22.3）を skills-v0.1.2 へ更新
- docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md: TASK-130 第1回レビュー所見 F-01・F-02（§13.2 の表記 2 か所）を修正
- .spec/extensions/bitz-quality/TASK-133/plan.json、.spec/journal/TASK-133.md: 品質計画と経過記録

評価してほしい解釈:
- 前半 PR（.claude-plugin/marketplace.json と README.md の skills-v0.1.2 への更新、および提案52 §13.2 の F-01/F-02 修正）が、REQ-037:AC-01・AC-02・AC-06・AC-08 および agents/release.md 手順 6 を満たし、この前半 PR 単独で main へ統合して問題ないか（統合後の更新確認・P3〜P5 証拠再確認は後半 PR で行う前提）。
分かっている限界:
- skills-v0.1.1 → skills-v0.1.2 の実更新確認、README「確かめた CLI」の最終確認、P3〜P5 全 12 TASK の record verify と品質証拠再確認、および TASK-133 の review.json 作成は、この前半 PR を main に統合した後の後半 PR で行う（P4 の TASK-112 PR #633 / #634 と同じ 2 段階構成）。
特に疑ってほしい所:
- marketplace.json と README.md の skills-v0.1.2 / bitz-sdd 0.22.3 の整合に抜け・誤りがないか。
- 提案52 §13.2 の F-01・F-02 修正が TASK-130 第1回レビューの指摘と完全に一致しているか。
選んだ見方: 悪い読み方を探す、壊して確かめる
前の回の所見と処置: なし

実行する検査:
- cd .worktrees/task-133 && bitz check TASK-133 --format json
- cd .worktrees/task-133 && UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src:$PWD/plugins/bitz-sdd/src:$PWD/tests/skills:$PWD/tests/tools" uv run --offline --project plugins/bitz-sdd python -m unittest test_plugin_distribution test_standing_rules test_skills_release_check
- cd .worktrees/task-133 && python3 tests/tools/skills_release_check.py --base origin/main --target skills-v0.1.2
- cd .worktrees/task-133 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-133/plan.json
使ってよい外の読み取り: なし
書いてよい場所と成果物:
- 使い捨ての置き場: .venv/probe-review-task-133/（終了時に削除）
- 所見の全文: .worktrees/task-133/.spec/extensions/bitz-quality/TASK-133/diff-review.md（見出しに「第1回」と明記）
型のある品質レビューの記録: 求めない（前半 PR のため。review.json は後半 PR の最終検分で作成する）
