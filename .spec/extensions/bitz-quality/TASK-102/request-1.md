# TASK-102 レビュー依頼 第1回

種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md（作業場所の版）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR なし
対象のコミット: ade97278e0c6fbdf56359a4c3caac6a9b45942a4。基準: 442eaec8a5d5ccad5c7967ef427f4346235510d0（P2 を通過したコミット）
起点: REQ-006 の AC-01〜AC-04、ADR-115 の Decision 5、PLAN-029、TASK-102。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-102/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、skill-tests、source-identity、cli-version。取得済み: 後の3つは .spec/extensions/bitz-quality/TASK-102/evidence/（対象は 78e25a8f68670faa52c58006338cd258e40140e2。その後は記録だけのコミット）、verify は .spec/extensions/bitz-sdd/TASK-102/observations/。不足: requirements（担当が実行する）
変えたもの:
- d5a556a74: .agents/skills/ の複製9ファイル、.agents/skills-pin.json、AGENTS.md の導入のコマンドと版の表示
- その次のコミット: 提案48 の冒頭と §7、提案資料の一覧
- 同じ範囲にある AGENTS.md の節の書き換え、CLAUDE.md、.codex/instructions.md、agents/、tests/tools/test_agent_rules.py、REQ-036 は TASK-103 のもので、別の担当が見る。このレビューの対象ではない

評価してほしい解釈: 固定先は main の統合コミットではなく、このブランチのコミットとする（ADR-115 の Decision 5。マージコミットで統合する）
分かっている限界:
- bitz-sdd 0.22.0 の導入は、統合の後に利用者の指示で行う。導入のコマンドは、固定先のコミットが GitHub にないので、まだ実行できない
- 提案48 の「訂正での --reason の例」は、今回も加えていない
特に疑ってほしい所:
- 複製に、固定先のコミットと違う所か、余分なファイルか、足りないファイルがないか
- 複製の中のリンクと、別のスキルの資料の名前が、.agents/、.claude/、.codex/ のどの入口からも使えるか
- 提案48 の記録が、事実と違わないか
選んだ見方: 自分で再現する、記録を事実と突き合わせる、前の版と比べる
前の回の所見と処置: なし

実行する検査: agents/verification.md の「スキルの単体試験」（ファイルごとに分けて並列にすると約20秒）、bitz check TASK-102、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task102/（使い捨て）。成果物は、その中の diff-review.md（所見の全文）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md。diff-review.md を指すパスは .spec/extensions/bitz-quality/TASK-102/diff-review.md とする
