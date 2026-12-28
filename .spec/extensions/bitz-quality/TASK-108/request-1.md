種類: 実装（TASK-108 の一部。導入の定義と README を統合する前まで）
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/task-108、ブランチ feat/task-108-publish-skills、PR なし
対象のコミット: 61c4d48b3c121374e587c6472a983ab723d97a0b。基準: 0b2fc389e5ea04f4449e569739f164d782e4736e（main。タグ skills-v0.1.0 の対象と同じ）
起点: TASK-108、REQ-037（AC-01、AC-02、AC-06、AC-08）、ADR-116、提案52 §9。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-108/plan.json。作った担当: 頼む側が作った
証拠: この回で見る必須は tag-precheck、tag、distribution-tests、requirements。取得済み: evidence/tag-precheck.txt、evidence/tag.txt、evidence/tests.txt、.spec/extensions/bitz-sdd/TASK-108/ の verify の記録。不足: requirements（担当が実行する）、release-check（PR の CI で動く）、published-install（統合の後に、利用者の承認を得て行う）
変えたもの:
- .claude-plugin/marketplace.json（新設）、README.md の導入の手順、AGENTS.md の構成の2行
- tests/skills/test_plugin_distribution.py（AC-01 と AC-02、許す形に Antigravity の2つを加えた、負の例の見方を直した）、REQ-037 の tests と Verification

評価してほしい解釈:
- README の「確かめた CLI」は、公開する前の同じ内容で確かめたことだと書く。公開した手順での確認は、統合の後に行い、結果が違えば直す
- TECH-005 §1 は、今の文（公開した定義からの導入は確かめていない）が事実なので、この変更では変えない
分かっている限界:
- 統合の後に、公開した手順のままでの導入を確かめ、結果、提案40 の E06、提案31 の R09 の進捗を、次の変更で書く
- Antigravity の、~/bitzskills という場所での例は、別の場所で試したものである
特に疑ってほしい所:
- README のとおりに写して実行すると、失敗するか、別のものか古い版が入る所。初めて読む人が、どれを入れればよいか分からない所
- 定義の形が、evidence/install-trial.txt（TASK-107）で動いた形と違う所
- 試験が見逃す、悪い定義と悪い手順。次の版に進める時に、直し忘れても通る所
- REQ-037 の Verification に、古い文が残っていないか
選んだ見方: 悪い読み方を探す、壊して確かめる、記録を事実と突き合わせる
場面（答えが1つに決まるか）:
- a. Claude Code と Codex の両方を使う人が、計画のスキルだけを使いたい
- b. 半年後に skills-v0.1.3 が公開された。Claude Code で bitz-sdd を使う人が、スキルと CLI を更新する
- c. この README の持ち主が、次の skills-v0.1.1 を公開する。README のどこを直すか
前の回の所見と処置: なし

実行する検査: bitz check TASK-108、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_plugin_distribution.py、python3 tests/tools/skills_release_check.py --base origin/main --definition-change。CLI のプラグインの操作はしない
使ってよい外の読み取り: git ls-remote origin（タグの確認）、gh run view 52202894417
書いてよい場所と成果物: .venv/probe-review-task108/（使い捨て）、.spec/extensions/bitz-quality/TASK-108/diff-review.md（「第1回」の見出し）
型のある品質レビューの記録: この回では求めない。公開した手順での確認の後の回で求める
