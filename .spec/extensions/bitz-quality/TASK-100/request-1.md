# TASK-100 レビュー依頼 第1回

種類: 実装
回: 1。担当: 新しい（草案を見た担当とも、TASK-101 の担当とも別）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR なし
対象のコミット: 5065a6dde2ca16dac77192f932224bf522a80f87。基準: c0d2b39071ba22ce6b235b9f98751820470a275e（草案は 1e3bead4c5af7201b752f7794ee4372f38b89b87 までで、別にレビューを受けた）
起点: REQ-035、ADR-115、PLAN-029、TASK-100。TASK-101（Q1）も同時に見る。品質の帯: TASK-100 は Q2、TASK-101 は Q1
品質計画: .spec/extensions/bitz-quality/TASK-100/plan.json。実装の担当の実行 ID: 試験は a8b53c21ddbc37c62（後の書き足しは司令塔）。文書とスキルの本文は司令塔が書いた
証拠: 必須は plan.json の evidencePlan（requirements、rules-inventory、skill-tests、github-tests、naive-use）。取得済み:
- skill-tests、github-tests: .spec/extensions/bitz-quality/TASK-100/evidence/（対象は 0c23495cf4fea7407de0b967388f0735849b1399。その後は記録だけのコミット）
- rules-inventory: .spec/extensions/bitz-quality/TASK-100/rules-inventory.md
- naive-use: .spec/extensions/bitz-quality/TASK-101/（summary.md、materials.md、result-*.md）
- verify: .spec/extensions/bitz-sdd/TASK-100/observations/、同 TASK-101/observations/
- requirements と rules-inventory の判断は、このレビューで行う
変えたもの:
- plugins/bitz-quality/skills/quality-review/: references/ に requesting-reviews.md、reviewer-conduct.md、agent-definitions.md を新設。SKILL.md と independence-and-evidence.md を変更
- plugins/bitz-sdd/skills/sdd-implement/: references/delegation.md を新設。extension-cli.md に「文書の番号の確認」を追加。SKILL.md を変更
- plugins/bitz-sdd/skills/sdd-plan/SKILL.md、plugins/bitz-github/skills/github-pr/SKILL.md、2つのプラグインの README、plugins/bitz-quality/plugin.json
- tests/skills/test_review_delegation.py を新設。tests/bitz-github/ の test_pr_skill.py と pr_skill_rules.py を変更
- .spec/requirements/REQ-035.md の tests の登録
- .spec/extensions/bitz-quality/TASK-100/、同 TASK-101/、JOURNAL、verify の記録

評価してほしい解釈:
- REQ-035 の「固有の内容」に、ひな形の一般の役割の名前と、説明のための例の番号は当たらない
- 7つのスキルの description と数は変えない（PLAN-029 の決まり）ので、新しい資料の入口は SKILL.md の本文に置いた
分かっている限界:
- 試験は、資料の文があることと、抜くか逆にした写しで失敗することを見る。許す言い方の一覧にない言い方で例外を足す変更は見つけられない（試験の始めの説明にある）
- TASK-101 の summary.md の 13〜16、21、22 の直しの後の文は、事情を知らない担当に試していない。CLI の起動の承認の回数（Claude Code 6回、Codex 2回）を使い切った
- 委譲の担当の側と、初めの指示を書く場面、Antigravity は試していない
- このリポジトリの AGENTS.md と agents/ は、まだ前の規則のままで、固定した複製（.agents/）も前の版である。どちらも PLAN-029 の P3 で替える
特に疑ってほしい所:
- 移す前の規則（agents/review-process.md、agents/reviewer.md、agents/implementer.md、agents/document-ids.md、AGENTS.md、CLAUDE.md、.codex/instructions.md）にある守りが、一般の部分なのに新しい資料になく、一覧にも理由がないもの
- 資料どうし、前からある SKILL.md と参照資料との食い違い
- 急いでいる人が、都合よく読んでレビューか検証を省ける文
- 片方のプラグインだけを入れた場合に、行き止まりになる所
- TASK-101 の summary.md が、結果の全文と違うことを書いている所
選んだ見方: 悪い読み方を探す、壊して確かめる、記録を事実と突き合わせる、前の版と比べる。TASK-101 の結果は、全文を読んで判定する
前の回の所見と処置: なし

実行する検査: agents/verification.md の「スキルの単体試験」（約1分）と「bitz-github の integration の層の試験」（約2分）。並列でよい。bitz check TASK-100、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-review-task100/
成果物: .venv/probe-review-task100/ の下に diff-review.md（所見の全文）と review.json（TASK-100 の品質レビュー）
