種類: 差分の再レビュー（TASK-108 の一部。統合する前まで）
回: 3。担当: 前の回の続き
読む資料: agents/reviewer.md
作業場所: .worktrees/task-108、ブランチ feat/task-108-publish-skills、PR なし
対象のコミット: 92212eee84f1b357b499efdc4247dab45e9608a4。基準: 0b2fc389e5ea04f4449e569739f164d782e4736e。前の回の対象: f07a99c059163a2be513bdf0ff4b9039ed9a7efb
起点: TASK-108、REQ-037（AC-01、AC-02、AC-06、AC-08）、ADR-116、提案52 §9。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-108/plan.json。作った担当: 頼む側が作った
証拠: この回で見る必須は tag-precheck、tag、distribution-tests、requirements。取得済み: evidence/tag-precheck.txt、evidence/tag.txt、evidence/tests.txt、.spec/extensions/bitz-sdd/TASK-108/ の verify の記録。不足: requirements（担当が実行する）、release-check（PR の CI で動く）、published-install（統合の後に、利用者の承認を得て行う）
変えたもの（前の回の対象からの差分）: tests/skills/test_plugin_distribution.py の FENCE と COMMAND とその負の例、agents/release.md の手順7

評価してほしい解釈:
- README の「確かめた CLI」は、公開する前の同じ内容で確かめたことだと書く。公開した手順での確認は、統合の後に行い、結果が違えば直す
- TECH-005 §1 は、今の文（公開した定義からの導入は確かめていない）が事実なので、この変更では変えない
分かっている限界:
- 統合の後に、公開した手順のままでの導入を確かめ、結果、提案40 の E06、提案31 の R09 の進捗を、次の変更で書く
- Antigravity の、~/bitzskills という場所での例は、別の場所で試したものである
特に疑ってほしい所: 直しで新しく生じた抜けか矛盾。正しい文を落とす試験。R1-3 と R1-4 で通った悪い例を、もう一度当てる
選んだ見方: 悪い読み方を探す、壊して確かめる、記録を事実と突き合わせる
場面: なし
前の回の所見と処置: diff-review.md の第2回と、rounds.md

実行する検査: bitz check TASK-108、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_plugin_distribution.py、python3 tests/tools/skills_release_check.py --base origin/main --definition-change。CLI のプラグインの操作はしない
使ってよい外の読み取り: git ls-remote origin（タグの確認）、gh run view 52202894417
書いてよい場所と成果物: .venv/probe-review-task108/（使い捨て）、.spec/extensions/bitz-quality/TASK-108/diff-review.md（「第3回」の見出しで書き足す）
型のある品質レビューの記録: この回では求めない。公開した手順での確認の後の回で求める
