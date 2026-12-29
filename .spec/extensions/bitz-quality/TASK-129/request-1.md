種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p5、ブランチ spec/plan-030-p5-tasks
対象のコミット: 3e5e469505c720d4bd7ba596602b233748dae328。基準: c2c1ebab2c549e9e2d6c212794bd3aa5a4e1bc93
起点: TASK-129、REQ-039:AC-03、REQ-039:AC-04。リスク帯: Q2（TASK-129 の x-risk および plan.json による）
品質計画: .spec/extensions/bitz-quality/TASK-129/plan.json。作った担当: 頼む側が作った
証拠:
- 必須: quality-plan、requirements、feedback-tests、naive-use、sdd-regression
- 取得済み:
  - quality-plan: .spec/extensions/bitz-quality/TASK-129/plan.json（validate_quality.py plan: valid）
  - feedback-tests: .spec/extensions/bitz-sdd/TASK-129/observations/verify-3e5e469505c720d4bd7ba596602b233748dae328.json（bitz-sdd record verify TASK-129、対象コミット 3e5e46950、終了0、5件通過）。あわせて tests/skills/ 全567件通過（対象コミット 3e5e46950、終了0）
  - naive-use: .spec/extensions/bitz-quality/TASK-129/evidence/naive-use.md（事情を知らない担当 worker による試行結果と迷い12件の処置。元ログは .venv/probe-task-129/naive-use-1.md）
  - sdd-regression: tests/bitz-sdd/ 545件通過（うち test_wheel.py 4件は UV_OFFLINE=1 で確認、終了0）、fixtures/bitz-sdd/validate_fixtures.py（1209件・問題0件、終了0）、fixtures/bitz-sdd/tests/（60件通過、終了0）、fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 42（1209件中1209件一致、終了0）
- 不足: requirements（担当が一次文書と差分を直接検分して diff-review.md に記録する）
変えたもの:
- plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md: 「段階を通過させる」手順2に気付き収集への案内を加え、「気付きを集めて仕分ける」（AC-03・TASK-106の段階のまとめの扱い）と「気付きを作り手に送る」（AC-04）を新設
- plugins/bitz-sdd/skills/sdd-converge/SKILL.md: 段階の下見・通過の2か所に気付き収集・仕分けへの入口を追加し、metadata.version を 0.1.7・updated を 2026-12-29 へ更新
- plugins/bitz-sdd/skills/sdd-implement/SKILL.md: metadata.version を 0.1.11・updated を 2026-12-29 へ更新
- plugins/bitz-sdd/ の版ファイル群（plugin.json、.claude-plugin/plugin.json、standing-rules.md、pyproject.toml、uv.lock、core-compatibility.json、src/bitz_sdd/__init__.py、spec/01_共通契約.md）: 0.22.2 → 0.22.3 に版上げ（動作変更なし）
- tests/skills/test_feedback_guidance.py: REQ-039:AC-03・AC-04 の全文一致検査・入口検査・負の例（抜く・逆にする・例外を足す）を追加
- tests/bitz-sdd/test_cli.py、tests/bitz-sdd/test_schema_constants.py: 期待版を 0.22.3 へ更新
- .spec/requirements/REQ-039.md: tests の covers に AC-03・AC-04 を登録し、Verification の事実を更新（意味変更なし）
- fixtures/bitz-sdd/（946ファイル、別コミット 3e5e46950）: fixture-author が toolVersion・TOOL_VERSION・cases/README.md を 0.22.3 へ更新
- .spec/extensions/bitz-quality/TASK-129/plan.json、evidence/naive-use.md、.spec/journal/TASK-129.md、.spec/extensions/bitz-sdd/TASK-129/observations/verify-3e5e469505c720d4bd7ba596602b233748dae328.json: 品質計画・試行証拠・経過・検証記録

評価してほしい解釈:
- extension-cli.md に新設した「気付きを集めて仕分ける」と「気付きを作り手に送る」および sdd-converge/SKILL.md の入口が、REQ-039:AC-03・AC-04 と TASK-106 の気付き（段階のまとめの見出し・途中で書いてよいか）を過不足なく満たし、弱体化や抜けがないか。
- 事情を知らない担当の試行（naive-use.md）で挙がった迷い 12 件のうち 4 件（#2・#5・#8・#9）を反映し、残り 8 件を直さないとした判断が妥当か。
- bitz-sdd 0.22.3 への版上げが agents/release.md ステップ 1 の全対象を網羅し、動作・スキルの数・description を変えていないか。
分かっている限界:
- リポジトリ外の見本プロジェクトでの実運用確認は次段の TASK-130 で行う。
- 固定した複製（.agents/skills/）と AGENTS.md の囲みの版の更新は TASK-131 で行う。
- 事情を知らない担当の試行後に 4 点の補足（TASK の特定方法、3区分の括弧説明、確定結果の残し先、作り手リポジトリ URL）を extension-cli.md に加えたが、守りの意味を変えるものではないため再試行は行っていない。
特に疑ってほしい所:
- test_feedback_guidance.py の負の例が、AC-03・AC-04 の重要な守り（承認前作成禁止、除外 6 種、安全の弱点の非公開報告、無断確定禁止）の弱体化を確実に検出できるか。
- REQ-039.md の変更が承認済み REQ の意味変更に当たっていないか。
- extension-cli.md に追記した URL（https://github.com/BitzLabs/BitzSkills）や相対リンクが、配布物の外参照検査（test_plugin_distribution.py 等）と整合しているか。
選んだ見方: 悪い読み方を探す、壊して確かめる、前の版と比べる
前の回の所見と処置: なし

実行する検査:
- cd .worktrees/plan-030-p5 && bitz check TASK-129 --format json
- cd .worktrees/plan-030-p5 && bitz-sdd lint --only-new-warnings --base c2c1ebab2c549e9e2d6c212794bd3aa5a4e1bc93 --format json
- cd .worktrees/plan-030-p5 && UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src:$PWD/plugins/bitz-sdd/src:$PWD/tests/skills" uv run --offline --project plugins/bitz-sdd python -m unittest test_feedback_guidance test_sdd_converge_connection test_plugin_distribution test_standing_rules
- cd .worktrees/plan-030-p5 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-129/plan.json
- cd .worktrees/plan-030-p5 && uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py review .spec/extensions/bitz-quality/TASK-129/review.json
使ってよい外の読み取り: なし
書いてよい場所と成果物:
- 使い捨ての置き場: .venv/probe-review-task-129/（終了時に削除）
- 所見の全文: .worktrees/plan-030-p5/.spec/extensions/bitz-quality/TASK-129/diff-review.md
- 型のある品質レビューの記録: .worktrees/plan-030-p5/.spec/extensions/bitz-quality/TASK-129/review.json（diff-review.md を書いてから SHA-256 を採り、review.json を作成・validate_quality.py review で検証する。subjectCommit は 3e5e469505c720d4bd7ba596602b233748dae328 とする）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md による。
