種類: 差分の再レビューと、review.json の採り直し（TASK-108 の全体）
回: 5。担当: 前の回の続き
読む資料: agents/reviewer.md
作業場所: .worktrees/task-108、ブランチ docs/task-108-published-install、PR なし（前の部分は PR #622 で統合した）
対象のコミット: 5e912195578c95231c5bb79c7a2fec2f320ad072。基準: 2140aacedd5a24fb6e40adbb18166910217065fd（main）。前の回の対象: 2358a928c57259fc18fa6905dc4ade1c0d9cbd50
起点: TASK-108、REQ-037（AC-01、AC-02、AC-06、AC-08）、ADR-116、PLAN-030 の P3。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-108/plan.json。作った担当: 頼む側が作った
証拠: 必須は品質計画の6つ。取得済み: evidence/ の tag-precheck.txt、tag.txt、tests.txt、published-install.txt、ci.txt（release-check を含む）、.spec/extensions/bitz-sdd/TASK-108/ の verify の記録。不足: requirements（担当が実行する）
変えたもの（前の回の対象からの差分）: 提案31 の R09（R4-1）、PLAN-030 の P4 の進め方（R4-4）、検証の記録

評価してほしい解釈:
- 利用者の設定への2系の登録は、利用者が P4 で行うと決めた。TASK-108 の手順4の「登録は、承認を得て行う」は、行わないことを含み、完了条件に反しない
- 公開したタグ同士の更新は、次の公開まで確かめられない。更新は TASK-107 の写しで確かめた
分かっている限界: published-install は、頼む側が利用者の承認の範囲で実行した。担当は CLI を起動しない
特に疑ってほしい所: 直しで新しく生じた抜けか矛盾。前の回の証拠が、今の対象でも成り立つか
選んだ見方: 記録を事実と突き合わせる
場面: なし
前の回の所見と処置: diff-review.md の第4回と、rounds.md
実行する検査: bitz check TASK-108、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_plugin_distribution.py
使ってよい外の読み取り: git ls-remote origin、gh run view 52208153394 と 52207240827、gh pr view 622
書いてよい場所と成果物: .venv/probe-review-task108/（使い捨て）、.spec/extensions/bitz-quality/TASK-108/diff-review.md（「第5回」の見出しで書き足す）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。証拠に、依頼文と rounds.md を数えない
並行: ほかの2つの担当が、同じ作業場所で、TASK-105 と TASK-107 の記録を書いている。その置き場に触れない
