# TASK-082 レビュー依頼 第4回

種類: 最終の証拠
回: 4。担当: 前の回の続き
作業場所: .worktrees/prop50-w7-id-check、ブランチ feat/prop50-w7-id-check、PR #612
対象のコミット: f4835646a155e0750034c83b0af274dc217282e4。基準: b27f316f3f6a354c0973f3f9bf1f8822c3198fc2。前の回の対象: bf01c2017f9764c662c8b66c6265c64236e37e21
起点・帯・品質計画: 前の回と同じ
証拠: 前の回の review.json と diff-review.md、PR の CI の実行 52049613105。不足 なし
変えたもの（前の回の後）: 記録、TASK-083 の文書、TASK と PLAN-028 の完了、P2 の通過の記録、docs/ の生成物。この TASK の成果物（規範、スキーマ、fixture、実装、試験）は変えていない
特に疑ってほしい所: rounds.md の言い過ぎと漏れ、証拠のハッシュと対象の古さ、CI が見たコミット、P2 の通過の記録と実際の条件、PR の本文のうち実装・検証・範囲の外の部分と事実の違い
選んだ見方: 記録を事実と突き合わせる、前の版と比べる
実行する検査: ハッシュの照合、plan status PLAN-028、check --full、lint、doc build --check。試験の全件は任意
使ってよい外の読み取り: PR #612 と CI の実行 52049613105 の GET（gh pr view、gh pr checks、gh run view）
成果物: .venv/probe-review-task082/ の diff-review.md（書き足す）と review.json（改める）
