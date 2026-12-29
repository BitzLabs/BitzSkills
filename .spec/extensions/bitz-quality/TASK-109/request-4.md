種類: 最終の証拠（あわせて、前の担当の案に近い文と、第3回の後の差分の再レビュー）
回: 4。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p4、ブランチ spec/plan-030-p4-tasks、PR なし
対象のコミット: f854022c2c2845bdbd942f597bd3bd43e636e5c9。全体の基準: d8bd0a30b899b8afc852eb12201db1a2614a4ec9。第3回の対象: 150f7cf608ccb45b1a45dc106217f67c028ff535。後のコミットは、verify の記録、経過の記録、この依頼文だけである
起点: TASK-109、REQ-038（AC-01〜AC-06、AC-08）、ADR-117（Decision 1〜4）。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-109/plan.json。必須の証拠: requirements、rules-map、rule-tests、naive-use、sdd-regression
証拠（頼む側の実行）: evidence/tests.md、evidence/naive-use.md、evidence/naive-use-reports.md（全文）、.spec/extensions/bitz-sdd/TASK-109/ の verify の記録（対象のコミットのもの）。requirements と rules-map の照合は、前の回の担当の記録（diff-review.md）がある
見るもの:
1. 前の担当の案に近い、次の文だけを、元の決まり（github-pr と quality-review の本文と資料、ADR-110、ADR-111、ADR-117）と照らす
   - github-pr の references/standing-rules.md: 「書き込みの承認」の deny などの文、「直前の確認」の「次の2つの時だけは…」、「公開の前の点検」。3つのひな形の「読み方」の3つ目
   - quality-review の references/standing-rules.md: 「レビューの延期」の期限
   - 3つの standing-rules-setup.md: 「1」のリンクと、コードの書式の中の @、「2」の「尋ねた後は…続きへ進む」、「3」の、囲みが指す資料と方針の値を読む項、「5」の、囲みの外の1文
2. 第3回の後の差分（git diff 150f7cf60 f854022c2c2845bdbd942f597bd3bd43e636e5c9）
3. 最終の証拠: 記録のハッシュ、対象のコミット、件数が合うか。前の回の所見の処置に漏れがないか
分かっている限界と後に回したもの: rounds.md の処置の列。CLI のモデルが囲みに従うかは TASK-110 で確かめる。通過済みの P3 の証拠の採り直しは TASK-112 で行う
実行する検査: bitz check TASK-109、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_standing_rules.py、tests/skills/test_review_delegation.py、validate_quality.py plan と review
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task109-4/（使い捨て）、.spec/extensions/bitz-quality/TASK-109/diff-review.md（「第4回」の見出しで足す。前の回の本文は変えない）と review.json（この回の内容に替える）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。証拠に、依頼文と rounds.md を数えない
