# TASK-103 レビュー依頼 第2回

種類: 差分の再レビュー
回: 2。担当: 新しい（major の直しに前の担当の案の文を採ったためと、前の担当の文脈が長くなったため）
読む資料: agents/reviewer.md（作業場所の版。このレビューの対象でもある）
作業場所: .worktrees/skill-references、ブランチ feat/skill-references、PR なし
対象のコミット: 4a2bf0e0ac169f0a0c79ad8f13e271132febc8b6。基準: ade97278e0c6fbdf56359a4c3caac6a9b45942a4（第1回の対象）。替える前の AGENTS.md と agents/ は c0d2b39071ba22ce6b235b9f98751820470a275e
起点: REQ-036 の AC-01〜AC-05、ADR-115 の Decision 2〜4、6、7、PLAN-029、TASK-103。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-103/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、rules-reconciliation、scenarios、wiring-tests、skill-tests、reference-search。取得済み: 後の3つは .spec/extensions/bitz-quality/TASK-103/evidence/（対象は 3e5a350ed50d6c4519d18805fca369b3f6c22f46。その後は記録だけのコミット）、突き合わせは rules-reconciliation.md、verify は .spec/extensions/bitz-sdd/TASK-103/observations/（03cd2db38 のもの）。不足: requirements、rules-reconciliation の判断、scenarios（担当が実行する）
変えたもの:
- 24a0fa90e: AGENTS.md の「レビューの実施」、agents/ の review-process.md、reviewer.md、skills.md、fixture-author.md、verification.md、tests/tools/test_agent_rules.py、提案50 の段3の書き方
- 突き合わせの表、経過の訂正、第1回の記録
- main の取り込み（3e5a350ed。PR #614 まで）。競合したのは生成文書3つ（docs/.bitz-doc-manifest.json、docs/README.md、docs/roadmap.md）だけで、自分の版を選び、main だけが加えた生成物12件を消して doc build で作り直した。12件は作り直した後に main と同じ内容である
評価してほしい解釈: 急ぐ直しのうち、例外を足すか守りを緩めるものは、統合するまで使わない（ADR-115 の Decision 6 の「すぐに効かせる」を、守りを強めるか穴をふさぐ直しと読んだ）
分かっている限界:
- AGENTS.md の文字数はあまり減っていない（第1回の依頼文のとおり）
- 試験は、選んだ文、資料と同じ文、リンクだけを見る
- R1-10（fixture-author の水準）は直していない。理由は rounds.md にある
- CLI のセッションが、メインの作業ツリーの古い AGENTS.md を自動で写すことがある。判断は作業場所の版による
特に疑ってほしい所:
- 突き合わせの表が「移した」「分けた」とした133件に、第1回が見つけた3件のほかに、意味の落ちたものがないか
- 第1回の直しの文が、資料、ADR-115、ほかの文書と食い違わないか
- 下の場面で、読む文書と行うことが1つに決まるか
選んだ見方: 悪い読み方を探す、前の版と比べる、壊して確かめる（試験）
前の回の所見と処置: rounds.md の第1回と diff-review.md

場面（文書だけを読み、読む文書の順と、行うことを答える。第1回で決まった b、c、f は、直しで変わっていないかだけでよい）:
- a. Core の実装の TASK（Q2）をレビューに出す。頼む側と担当は、それぞれどの文書を読み、何を作るか
- b. レビューの規則に穴が見つかり、今日から効かせたい。どこに書き、いつ正本に移すか
- c. bitz-sdd だけを導入したほかのプロジェクトで、Q2 の実装を委譲し、独立のレビューを頼む
- d. PLAN で管理しない小さな修正（1行のコードの直し）の PR を統合する。帯を決められない場合はどうか
- e. fixture-author に fixture の作成を頼み、結果を受け取る。担当と司令塔は何を読むか
- f. 作業ブランチで TASK を作った後、main に同じ番号の TASK が入った
- g. Q2 の TASK のレビューで、直していない安全の弱点が見つかった。担当と司令塔は、どこに何を書くか

実行する検査: agents/verification.md の「UnitRunner と配線の試験」と「スキルの単体試験」（ファイルごとに分けて並列にすると、合わせて約40秒）、bitz check TASK-103、bitz-sdd lint、bitz-sdd doc build --check
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task103-2/ の diff-review.md（今の .spec/extensions/bitz-quality/TASK-103/diff-review.md の終わりに第2回を書き足したもの）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md。diff-review.md を指すパスは .spec/extensions/bitz-quality/TASK-103/diff-review.md とする
