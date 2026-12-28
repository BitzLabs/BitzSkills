種類: 実装（TASK-107 の全体の判定。1系の取り外しを含む）
回: 4。担当: 前の回の続き
読む資料: agents/reviewer.md
作業場所: .worktrees/task-107、ブランチ docs/task-107-v1-removal、PR なし（前の部分は PR #620 で統合した）
対象のコミット: 8b8e0cde29b32ab1401f27fc9459afc1c5f11d6e。基準: 4dbb406fa3ca8a7aa87fb829e378423db1a00a9b（main）。前の回の対象: 68c124476d1c55126e2b6c5db4b254258f71058d
起点: TASK-107、REQ-037 AC-07、提案52 §6.5・§9.1。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-107/plan.json。作った担当: 頼む側が作った
証拠: 必須は品質計画の7つ。取得済み: evidence/ の9つ（v1-removal.txt と distribution-tests.txt を加えた）、.spec/extensions/bitz-sdd/TASK-107/ の verify の記録。不足: requirements（担当が実行する）
変えたもの: 提案52 §9.1 の終わり、証拠2つ、TASK-107 の経過と verify の記録

評価してほしい解釈:
- 導入の確認の証拠は、397fe66db などの写しで採った。その後、plugins/ は変わっていない（PR #620 の統合の後を含む。担当が確かめる）
- codex plugin list の「前」は、外す前に始めたコマンドが、2分ほど遅れて書き終えたものである
分かっている限界:
- 利用者の環境は、担当からは見えない範囲として、記録だけで見る。~/.codex/ の下を読まない（設定に秘密が含まれうる）
- 2系の利用者の設定への登録と、控えを消すことは、TASK-108 で行う
特に疑ってほしい所: 完了条件のうち、証拠が足りないもの。記録に、公開できない内容がないか
選んだ見方: 記録を事実と突き合わせる
場面: なし
前の回の所見と処置: diff-review.md の第3回と、rounds.md
実行する検査: bitz check TASK-107、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: gh run view 52191660806（main の CI の結果。読み取りだけ）
書いてよい場所と成果物: .venv/probe-review-task107/（使い捨て）、.spec/extensions/bitz-quality/TASK-107/diff-review.md（「第4回」の見出しで書き足す）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。証拠に、依頼文と rounds.md を数えない
