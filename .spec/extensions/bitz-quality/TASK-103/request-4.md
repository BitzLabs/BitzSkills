# TASK-103 レビュー依頼 第4回

種類: 最終の証拠
回: 4。担当: 新しい（前の担当の文脈が長くなったため）
読む資料: agents/reviewer.md（作業場所の版）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR #615
対象のコミット: 5bdce53e36470a7d7c456fb87d40c1984ab0c25f。基準: 4eea93c511b4f81e710f3ca7495c37cfbc593951（origin/main）。前の回の対象: 3c800fecbd70dfef4194400a34585caf148b9118
起点、リスク帯、品質計画: 第1回の依頼文と同じ（request-1.md、plan.json）
証拠: 必須は plan.json の evidencePlan。取得済み: 前の回の review.json と diff-review.md、evidence/、verify の記録、PR の CI の実行 52097102308（対象のコミット、success）。不足: なし
変えたもの（前の回の後）: 記録、TASK と段階の完了、生成物。AGENTS.md、CLAUDE.md、.codex/、agents/、この TASK の試験は変えていない
評価してほしい解釈: なし
分かっている限界: 前の回までと同じ
特に疑ってほしい所: rounds.md と PR の本文の言い過ぎと漏れ、証拠のハッシュと対象の古さ、CI が見たコミット、段階の通過の記録と実際の条件
選んだ見方: 記録を事実と突き合わせる、前の版と比べる
前の回の所見と処置: rounds.md
実行する検査: ハッシュの照合、plan status PLAN-029、bitz check --full、bitz-sdd lint、doc build --check。「UnitRunner と配線の試験」（ファイルごとに分けて並列にすると約40秒）
使ってよい外の読み取り: PR #615 と CI の実行 52097102308 の GET（gh pr view、gh pr checks、gh run view）
書いてよい場所と成果物: .venv/probe-review-task103-final/ の diff-review.md（今の版の終わりに書き足す）と review.json（改める。パスは .spec/extensions/bitz-quality/TASK-103/ に置く前提で書く）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md
