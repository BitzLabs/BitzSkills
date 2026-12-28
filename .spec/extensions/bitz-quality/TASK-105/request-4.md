種類: 最終の証拠（段階の通過の前の、品質の証拠の採り直し）
回: 4。担当: 新しい（前の担当の文脈が長くなったため）
読む資料: agents/reviewer.md
作業場所: .worktrees/task-108、ブランチ docs/task-108-published-install
対象のコミット: 5e912195578c95231c5bb79c7a2fec2f320ad072。前の review.json の対象: 58b6f1e3601ca753212d5f2beebc7b7198d13a38
起点: TASK-105。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-105/plan.json。作った担当: 頼む側が作った
証拠: 必須は品質計画のとおり。TASK-105 は、前のレビューの後に完了した。その後の、同じ段階の作業（TASK-106、TASK-108）で、関係するパスが変わったので、証拠が古くなった
変えたもの: git diff 58b6f1e3601ca753212d5f2beebc7b7198d13a38 5e912195578c95231c5bb79c7a2fec2f320ad072 -- <TASK-105 の changes のパス> で見る。どの変更も、それぞれの TASK のレビューを受けている

してほしいこと:
- 前の回の証拠が、今の対象でも成り立つかを確かめ、review.json を今の対象に合わせて書き直す。使える証拠は採り直すか、.agents/skills/sdd-converge/references/evidence-record.md の「品質証拠の再確認」の条件に合えば revalidated を付ける。どちらにするかは担当が決める
- 前の回に残った条件と所見が、今どうなっているかを書く
- TASK-105 の changes の fixtures/ と tests/bitz-sdd/ は、plugins/bitz-sdd の版が変わっていないので、差がなければ、その証拠を再実行しなくてよいかを判断する
特に疑ってほしい所: 後の作業で、TASK-105 の完了条件を満たさなくなった所
選んだ見方: 前の版と比べる、自分で再現する
場面: なし
前の回の所見と処置: diff-review.md と rounds.md
実行する検査: bitz check TASK-105、bitz-sdd lint、bitz-sdd doc build --check、品質計画の試験（きれいな複製で実行してよい）、bitz-sdd plan status PLAN-030（TASK-105 の証拠に、古さや不足が残らないこと）
使ってよい外の読み取り: git ls-remote origin、gh run view 52208153394（main の CI）
書いてよい場所と成果物: .venv/probe-review-TASK-105-final/（使い捨て）、.spec/extensions/bitz-quality/TASK-105/diff-review.md（「最終の証拠」の見出しで書き足す。前の文は変えない）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。手元の絶対パスを入れない。claude、codex、agy の CLI は起動しない。~/.codex の下は読まない
並行: ほかの2つの担当が、同じ作業場所で、別の TASK の記録を書いている。その置き場に触れない
