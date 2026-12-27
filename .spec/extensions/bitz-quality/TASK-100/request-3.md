# TASK-100 レビュー依頼 第3回

種類: 差分の再レビュー
回: 3。担当: 新しい（第2回の担当の文脈が長くなったためと、その案の文を major の直しに採ったため）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR なし
対象のコミット: 77c638acd0419c768131c3dde3bc50bc6a27afbf。基準: 6c07db2e3588bf434bbd8785c7d947c5e2477cfd（第2回の対象）
起点: REQ-035、ADR-115、PLAN-029、TASK-100。TASK-101（Q1）も同時に見る。品質の帯: TASK-100 は Q2、TASK-101 は Q1
品質計画: .spec/extensions/bitz-quality/TASK-100/plan.json。実装の担当の実行 ID: 試験は a8b53c21ddbc37c62（後の書き足しは司令塔）。文書とスキルの本文は司令塔が書いた
証拠: 必須は plan.json の evidencePlan（requirements、rules-inventory、skill-tests、github-tests、naive-use）。取得済み:
- skill-tests、github-tests: .spec/extensions/bitz-quality/TASK-100/evidence/（対象は 8d1afaaa07ba0926a5986ca6977ca6c6f6642d8e。その後は記録だけのコミット）
- rules-inventory: .spec/extensions/bitz-quality/TASK-100/rules-inventory.md
- naive-use: .spec/extensions/bitz-quality/TASK-101/（summary.md、materials.md、materials-2.md、result-*.md。今回加わったのは materials-2.md、result-entry.md、result-task-1.md、result-task-2.md と summary.md の「2場面の再確認」）
- verify: .spec/extensions/bitz-sdd/TASK-100/observations/、同 TASK-101/observations/（c7a6d91c2 のもの）
- requirements と rules-inventory の判断は、このレビューで行う
変えたもの: git diff 6c07db2e3 77c638acd のとおり
- 59acee87d と b7e5b24e3: quality-review の SKILL.md と参照資料2つ、sdd-implement の delegation.md と extension-cli.md、tests/skills/test_review_delegation.py
- ほかは、規則の一覧、TASK-101 の記録、経過、証拠、verify、回の記録

評価してほしい解釈: 計画に載らない Q2 以上の変更でも、実装のレビューでは品質計画を求める（移す前の規則では TASK の時だけ。差分として一覧に書いた）
分かっている限界:
- 試験の限界と P3 で替えるものは、第1回の依頼文と同じ
- R2-5 で任意とされた2文は、試験に加えていない
- 番号の手順、記録の項目、弱点の扱い、証拠の書き方の直しは、事情を知らない担当に試していない
特に疑ってほしい所:
- 品質計画を求める条件が、草案、実装、再レビュー、最終の証拠のそれぞれで、頼む側の資料、担当の資料、SKILL.md、前からある参照資料の間で食い違わないか
- 委譲の資料の要約に加えた例外（統合する変更、記録と状態だけの変更）で、検分されない変更が通る読み方がないか
- summary.md の「2場面の再確認」が、結果の全文と違うことを書いていないか
選んだ見方: 悪い読み方を探す、記録を事実と突き合わせる、壊して確かめる（変えた文だけ）
前の回の所見と処置: rounds.md の第2回と、diff-review.md

実行する検査: 「スキルの単体試験」は、ファイルごとに分けて並列にすると約20秒。「bitz-github の integration の層の試験」は、同じく約1分。bitz check TASK-100、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-review-task100-3/
成果物: .venv/probe-review-task100-3/ の下に、diff-review.md（今の .spec/extensions/bitz-quality/TASK-100/diff-review.md の終わりに、第3回の見出しと所見の全文を書き足したもの）と、review.json（TASK-100 の品質レビュー。前の回から残る所見があれば含める。diff-review.md を指すパスは .spec/extensions/bitz-quality/TASK-100/diff-review.md とする）
