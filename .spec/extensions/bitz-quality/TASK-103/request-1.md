# TASK-103 レビュー依頼 第1回

種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md（作業場所の版。このレビューの対象でもある）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR なし
対象のコミット: ade97278e0c6fbdf56359a4c3caac6a9b45942a4。基準: 442eaec8a5d5ccad5c7967ef427f4346235510d0（P2 を通過したコミット。替える前の AGENTS.md と agents/ は c0d2b39071ba22ce6b235b9f98751820470a275e と同じ）
起点: REQ-036 の AC-01〜AC-05、ADR-115 の Decision 2〜4、6、7、PLAN-029、TASK-103。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-103/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、rules-reconciliation、scenarios、wiring-tests、skill-tests、reference-search。取得済み: 後の3つは .spec/extensions/bitz-quality/TASK-103/evidence/（対象は 78e25a8f68670faa52c58006338cd258e40140e2。その後は記録だけのコミット）、突き合わせは .spec/extensions/bitz-quality/TASK-103/rules-reconciliation.md、verify は .spec/extensions/bitz-sdd/TASK-103/observations/。不足: requirements、rules-reconciliation の判断、scenarios（担当が実行する）
変えたもの:
- AGENTS.md: 使い捨ての検証、サブエージェントへの委譲、レビューの実施、置き場と版、使う範囲、実行体、評価の作業場所、範囲の外の変更
- CLAUDE.md、.codex/instructions.md: 参照先と、資料を読むことの扱い
- agents/: review-process.md、reviewer.md、implementer.md、document-ids.md を参照と差分に替え、skills.md を新設。verification.md に使い捨ての検証の手順。worker.md と fixture-author.md は参照先だけ
- tests/tools/test_agent_rules.py を新設。REQ-036 の tests の登録と Verification の書き方。提案50 §6 の進捗
- 同じ範囲にある .agents/ の複製、skills-pin.json、AGENTS.md の導入のコマンドと版の表示、提案48 は TASK-102 のもので、別の担当が見る。資料としては読んでよい

評価してほしい解釈:
- 計画に載らない Q2 以上の変更では、資料と違い、これまでどおり品質計画を求めない（agents/review-process.md の「種類と深さの違い」）
- AGENTS.md と agents/ の規則の変更は、事情を知らない担当に使わせる代わりに、場面を示して確かめてもらう
分かっている限界:
- AGENTS.md の文字数は約14,200字から約13,500字で、あまり減っていない。ADR-115 の Decision 2 が残すと決めたものが多いためである。減ったのは主に agents/ の4つ
- 試験は、文があること、資料と同じ文がそのままないこと、リンクが解決することを見る。言い換えた重なりと、足された例外は見つけられない
- CLI のセッションが、作業場所でなくメインの作業ツリーの古い AGENTS.md を自動で写すことがある。判断は作業場所の版による
特に疑ってほしい所:
- 移す前の守りが、替えた後の文書と資料のどちらからも読み取れなくなった所。突き合わせの表が「移した」「分けた」とした133件に、実際にその規則がその場所にあるか
- 残した差分と資料の食い違いで、答えが2つになる所
- 急いでいる人が、レビュー、検収、番号の確認を省けると読める所
- 下の場面で、読む文書と行うことが1つに決まるか
選んだ見方: 悪い読み方を探す、前の版と比べる、記録を事実と突き合わせる、壊して確かめる（試験）
前の回の所見と処置: なし

場面（文書だけを読み、読む文書の順と、行うことを答える）:
- a. Core の実装の TASK（Q2）をレビューに出す。頼む側と担当は、それぞれどの文書を読み、何を作るか
- b. レビューの規則に穴が見つかり、今日から効かせたい。どこに書き、いつ正本に移すか。その変更はレビューを後に回せるか
- c. bitz-sdd だけを導入したほかのプロジェクトで、Q2 の実装を委譲し、独立のレビューを頼む
- d. PLAN で管理しない小さな修正（1行のコードの直し）の PR を統合する。帯を決められない場合はどうか
- e. fixture-author に fixture の作成を頼み、結果を受け取る。担当と司令塔は何を読むか
- f. 作業ブランチで TASK を作った後、main に同じ番号の TASK が入った

実行する検査: agents/verification.md の「UnitRunner と配線の試験」と「スキルの単体試験」（どちらもファイルごとに分けて並列にすると、合わせて約40秒）、bitz check TASK-103、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task103/（使い捨て）。成果物は、その中の diff-review.md（所見の全文と、場面ごとの答え）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md。diff-review.md を指すパスは .spec/extensions/bitz-quality/TASK-103/diff-review.md とする
