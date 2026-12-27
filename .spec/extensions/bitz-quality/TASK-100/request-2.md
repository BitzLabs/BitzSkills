# TASK-100 レビュー依頼 第2回

種類: 差分の再レビュー
回: 2。担当: 新しい（第1回の担当の文脈が長くなったため）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR なし
対象のコミット: 6c07db2e3588bf434bbd8785c7d947c5e2477cfd。基準: 5065a6dde2ca16dac77192f932224bf522a80f87（第1回の対象）
起点: REQ-035、ADR-115、PLAN-029、TASK-100。TASK-101（Q1）も同時に見る。品質の帯: TASK-100 は Q2、TASK-101 は Q1
品質計画: .spec/extensions/bitz-quality/TASK-100/plan.json。実装の担当の実行 ID: 試験は a8b53c21ddbc37c62（後の書き足しは司令塔）。文書とスキルの本文は司令塔が書いた
証拠: 必須は plan.json の evidencePlan（requirements、rules-inventory、skill-tests、github-tests、naive-use）。取得済み:
- skill-tests、github-tests: .spec/extensions/bitz-quality/TASK-100/evidence/（対象は 21b2a2b292601c9ebc94570dd720a5b58b51ce90。その後は記録だけのコミット）
- rules-inventory: .spec/extensions/bitz-quality/TASK-100/rules-inventory.md
- naive-use: .spec/extensions/bitz-quality/TASK-101/（summary.md、materials.md、result-*.md）
- verify: .spec/extensions/bitz-sdd/TASK-100/observations/、同 TASK-101/observations/（831d3ef1 のもの）
- requirements と rules-inventory の判断は、このレビューで行う
変えたもの: git diff 5065a6dde..6c07db2e3 のとおり
- 6e49b8918: quality-review の SKILL.md と参照資料3つ、sdd-implement の delegation.md と extension-cli.md、tests/skills/test_review_delegation.py
- 21b2a2b29: 規則の一覧の行き先、TASK-101 のまとめと材料、経過の記録、第1回の所見
- その後: 証拠、verify、回の記録

評価してほしい解釈: 規則の一覧で、一般の部分がなく全部をこのリポジトリに残す規則は、「分ける」から「残す」に替えた
分かっている限界:
- 第1回の依頼文（request-1.md）の「分かっている限界」のうち、P3 で替えるものと、試験の限界は、そのままである
- 第1回の後に直した文は、事情を知らない担当に試していない。CLI の起動の承認の回数を使い切った。直した文だけをもう一度試す必要があるか、この回で判定してほしい
特に疑ってほしい所:
- 第1回の担当の案の文をそのまま採った所（delegation.md の再レビューの条件、requesting-reviews.md と reviewer-conduct.md に加えた文）が、ほかの文や REQ-035 と食い違わないか
- 規則の一覧の行き先に書いた節に、その規則の一般の部分が実際にあるか（1件ずつ）
- SKILL.md の立場の決め方に、独立でないレビューを独立と数えられる読み方が残っていないか
選んだ見方: 悪い読み方を探す、記録を事実と突き合わせる、壊して確かめる（変えた文だけ）
前の回の所見と処置: rounds.md の第1回と、diff-review.md

実行する検査: agents/verification.md の「スキルの単体試験」（約1分）。「bitz-github の integration の層の試験」（約2分）は、第1回から tests/bitz-github と plugins/bitz-github が変わっていないので、証拠として対象のコミットの結果が要る場合だけ。bitz check TASK-100、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-review-task100-2/
成果物: .venv/probe-review-task100-2/ の下に、diff-review.md（今の .spec/extensions/bitz-quality/TASK-100/diff-review.md の終わりに、第2回の見出しと所見の全文を書き足したもの）と、review.json（TASK-100 の品質レビュー。第1回から残る所見があれば含める）
