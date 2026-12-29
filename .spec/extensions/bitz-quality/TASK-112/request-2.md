種類: 最終の品質レビュー（TASK-112 の完了前レビュー ＋ P3/P4 前7 TASK の stale 品質証拠の再確認）
回: 2。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/task-112-finish、ブランチ docs/task-112-finish、PR なし
対象のコミット: 9719b212db0e3e4caec9e0032bfa55921ba9e55f。基準: 3233f9c06a5bcda809d1b96fc1988c1e0c00cceb（TASK-112 着手前、skills-v0.1.1 タグ対象）。後のコミットは、全8 TASK の verify 記録とこの依頼文だけである
起点: TASK-112、REQ-038:AC-09（および PLAN-030 P3/P4 の TASK-105〜TASK-111 の品質証拠再確認）。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-112/plan.json（R1-1 是正済み）
証拠:
  必須 requirements、release-check、ac09-tests、upgrade-and-settings、stale-refresh（unit-and-branch は not_applicable）。
  取得済み: evidence/publish-and-settings.md、docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md §12、README.md、tests/skills/test_standing_rules.py（R1-2 是正済み）、.spec/extensions/bitz-sdd/TASK-105〜TASK-112/observations/verify-9719b212db0e3e4caec9e0032bfa55921ba9e55f.json（全8件 passed）。
  不足: requirements の独立照合および TASK-105〜TASK-111 の stale 品質証拠の再確認（revalidated の判断・記録を本レビューで担当が行う）

変えたもの（後半作業: 40fb17f23..9719b212d）:
- 提案52 §12 と evidence/publish-and-settings.md に、skills-v0.1.0 → skills-v0.1.1 の 3 CLI＋bitz-sdd CLI 更新・取り除き結果、今の main 写しでの両方ある時の結果、3 CLI とも利用者設定に登録しない利用者決定と理由、Codex 1 系控え削除と前後設定非変更を記録した
- README.md の「確かめた CLI」を 2026-12-29 の更新確認結果に合わせて更新した
- 第1回レビューの R1-1（plan.json の openQuestions 残置 TODO 削除・notRun 追記）と R1-2（test_standing_rules.py の readme_problems を ## 導入 節限定・Markdown リンク記法検証・負例2件追加・docstring AC-09 追記）を是正した
- bitz-sdd record verify --plan PLAN-030 --all-phases をコミット 9719b212d で実行し、TASK-105〜TASK-112 全8件の verify 記録（passed）を取得した

前の回の所見と処置:
- R1-1（minor）: 3157a1c87 で是正
- R1-2（minor）: 3157a1c87 で是正

特に確認・実施してほしいこと:
1. TASK-112 の完了条件7項目と R1-1・R1-2 の解消、および README.md・TECH-005・提案52 §12・evidence/publish-and-settings.md の整合
2. P3/P4 の前 7 TASK（TASK-105〜TASK-111）の `review.json` について、`revalidated` の規則（`.agents/skills/sdd-converge/references/evidence-record.md` の「品質証拠の再確認」および `plugins/bitz-sdd/spec/08_plan_status.md`）に従い、元の `subjectCommit` から `9719b212db0e3e4caec9e0032bfa55921ba9e55f` までの関係パス差分を検分し、元の証拠が引き続き有効と判断できる項目に `revalidated` を記録すること（`TASK-111` の `requirements` などファイルハッシュが変わった証拠がある場合は、`REQ-038.md` への AC-09 試験登録のみであること等を確認し、`review.json` が `validate_quality.py review` および `bitz-sdd plan status PLAN-030` で stale 0 件になるように整えること）

実行する検査: bitz check TASK-112、bitz check --full、bitz-sdd doc build --check、bitz-sdd plan status PLAN-030、tests/skills/test_standing_rules.py、tests/skills/test_plugin_distribution.py、tests/tools/test_agent_rules.py、tests/tools/test_skills_release_check.py、validate_quality.py plan / review（TASK-105〜TASK-112）。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task112-final/（使い捨て。Python の shutil.rmtree を使用し rm -rf は使わない）、.spec/extensions/bitz-quality/TASK-112/diff-review.md（`## 第2回` で追記）、.spec/extensions/bitz-quality/TASK-112/review.json（9719b212d 対象）、および .spec/extensions/bitz-quality/TASK-105〜TASK-111/review.json（revalidated 追記分、TASK-112 の changes の中）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-112 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
