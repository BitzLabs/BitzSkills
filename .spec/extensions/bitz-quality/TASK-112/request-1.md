種類: 実装（TASK-112 の前半 PR: 定義・README・REQ-038:AC-09 試験の統合前レビュー）
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/task-112-publish、ブランチ docs/task-112-skills-v011、PR なし
対象のコミット: d9f48381bde12df03fd4c57de57643e6f0712f86。基準: 3233f9c06a5bcda809d1b96fc1988c1e0c00cceb（origin/main、skills-v0.1.1 タグ対象）。後のコミットは、verify の記録とこの依頼文だけである
起点: TASK-112、REQ-038:AC-09。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-112/plan.json。作った担当: 頼む側が作った
証拠: この PR の範囲では requirements（REQ-038:AC-09）、release-check（skills_release_check.py checked）、ac09-tests（test_standing_rules・test_plugin_distribution・test_skills_release_check 計49件通過、record verify passed）。
  ※ 統合後の更新確認（upgrade-and-settings）と P3/P4 stale 採り直し（stale-refresh）は、この PR を main に統合した後に別作業として実施する（TASK-112 Objective 手順 2→3〜5）。
変えたもの:
- .claude-plugin/marketplace.json の4プラグインすべての ref を skills-v0.1.0 から skills-v0.1.1 へ進めた
- README.md の公開の状況・Antigravity 導入・bitz-sdd CLI 導入を skills-v0.1.1 / bitz-sdd 0.22.2 へ進め、REQ-038:AC-09 に沿って「常に守る決まりの囲み（導入・更新・取り除く時）」節と3つの standing-rules-setup.md へのリンクを追加した
- tests/skills/test_standing_rules.py に REQ-038:AC-09 の検査（readme_problems と負例）を追加し、.spec/requirements/REQ-038.md に AC-09 の試験を登録して生成文書を更新した

評価してほしい解釈:
- TASK-112 Objective の手順 2（定義と README を新しいタグに進める PR）と手順 3〜5（統合後に書いた手順で更新確認・利用者設定登録・stale 採り直し）を分けるため、本 PR では手順 2 のみを統合対象としている点が妥当か
- README.md の「常に守る決まりの囲み（導入・更新・取り除く時）」節と3つの standing-rules-setup.md へのリンクが REQ-038:AC-09 を満たしているか

特に疑ってほしい所:
- marketplace.json の ref（skills-v0.1.1）が実在のタグを指し、README.md の全タグ参照・版表示（bitz-sdd 0.22.2、bitz 1.1.0）に食い違いや古い版の残存がないか
- test_standing_rules.py の AC-09 試験が緩すぎないか、負例が適切か
- REQ-038.md の変更が tests と Verification のみで、承認済み AC 本文の意味を変えていないか

実行する検査: bitz check TASK-112、bitz-sdd doc build --check、tests/skills/test_standing_rules.py、tests/skills/test_plugin_distribution.py、tests/tools/test_skills_release_check.py、skills_release_check.py --base origin/main --target d9f48381b、validate_quality.py plan。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task112/（使い捨て。Python の shutil.rmtree を使用し rm -rf は使わない）、.spec/extensions/bitz-quality/TASK-112/diff-review.md（所見の全文。「第1回」の見出し）。※ review.json は統合後の残作業（手順 3〜5）完了時の最終レビューで作成する
型のある品質レビューの記録: 第1回（前半 PR の統合前レビュー）では diff-review.md のみとし、review.json は TASK-112 完了前の最終レビューで求める
