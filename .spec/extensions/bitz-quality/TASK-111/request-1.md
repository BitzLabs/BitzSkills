種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p4、ブランチ spec/plan-030-p4-tasks、PR なし
対象のコミット: 5174d91d63c83a191f19020c6c650008d532c1dd。基準: aacc404e7acfbf4d999d4feb0049721c9bcde0a6（origin/main 取り込み・文書再生成後、TASK-111 着手前）。後のコミットは、verify の記録とこの依頼文だけである
起点: TASK-111、REQ-038:AC-07、REQ-036（AC-01〜AC-05）、ADR-115、ADR-117（Decision 5〜7）。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-111/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、rules-inventory、agent-rules-tests、size-and-pin、req036-reapproval（unit-and-branch は not_applicable）。
  取得済み（頼む側の実行）: evidence/rules-inventory.md、.spec/extensions/bitz-sdd/TASK-111/observations/verify-5174d91d63c83a191f19020c6c650008d532c1dd.json、tests/tools/test_agent_rules.py・tests/skills/test_repo_skills.py・tests/skills/test_standing_rules.py（計27件通過）、AGENTS.md サイズ計測（29,747 bytes < 32,768 bytes）、REQ-036 の draft 戻し先行コミット（f09f87fde）と利用者再承認・approved 復帰（5174d91d6）。
  不足: requirements と rules-inventory の独立照合（担当が実行する）
変えたもの:
- 固定複製（.agents/skills-pin.json、.agents/skills/、.agents/schemas/、.agents/examples/）を正本最終コミット b44cc93e932bf35e69563ac8d035ef063b559ff6 へ更新し、提案48 §7 に記録した
- AGENTS.md へ 3 つの囲み（bitz-sdd 0.22.2、bitz-quality 0.1.10、bitz-github 0.1.2）を導入し、囲みの外に固有の決まり・名前付き例外（Git操作の承認）・配布スキル変更 PLAN の通過条件（提案52 Q2）を置き、29,747 bytes（32 KiB 上限内）へ収めた
- agents/review-process.md（守りの設定にひな形正本・囲み・囲みの外の例外を追加、急ぐ直しを ADR-117 Decision 5 に整合）、agents/reviewer.md（安全弱点の非公開規則をファイル名非依存へ）、agents/fixture-author.md（モデル・思考水準を reviewer と同様と明記）、agents/release.md（版そろえに 3 ひな形の begin 目印を追加）を更新した
- REQ-036 を draft 戻し先行コミット（f09f87fde）のうえ提案52 §7.2 に沿って改訂し、利用者再承認後に approved へ戻した（5174d91d6）。REQ-038 に AC-07 の試験を登録し、ADR-115 の Notes・Revision History に ADR-117 改訂を追記した
- tests/tools/test_agent_rules.py に REQ-038:AC-07（3囲みの完全一致・1行改変の負例）、AGENTS.md 32 KiB 上限、改訂 REQ-036 の試験を追加した

評価してほしい解釈:
- 既存の「Git操作の承認」を `bitz-github`「書き込みの承認」の名前付き例外として囲みの外に書いた形が、元の許可範囲を超えて新しく緩めていないか
- `AGENTS.md` の整理・簡潔化（27,603 bytes → 29,747 bytes、3囲み約 10 KB を含めて 32 KiB 内に収めた）において、元コミット `aacc404e7` にあった規則の抜けや意図しない緩和がないか
- `agents/review-process.md` の例外のうち「後に回さない」は囲みより厳しいためそのまま残し、囲みの決まりを緩める新しい例外は加えていない扱いとした点が妥当か

分かっている限界:
- `test_agent_rules.py` は選んだ文と3つの囲みの一致・リンク・サイズを検証するが、言い換えによる微妙な緩和や規則の抜けは機械では完全に検出できない（独立検分で前版と照合する）
- 利用者の環境の `bitz-sdd`（0.22.0 → 0.22.2）の入れ替えはリポジトリ外操作のため統合後に利用者が行う

特に疑ってほしい所:
- 元コミット `aacc404e7` の `AGENTS.md` と今の `AGENTS.md` の突き合わせで、落ちた規則・緩んだ規則・勝手に増えた例外がないか
- `AGENTS.md` の3つの囲みが、読むスキルと同じ版のひな形（`.agents/skills/` および `plugins/bitz-github/`）と1文字も違わないか
- `agents/`・`CLAUDE.md`・`.codex/instructions.md`・`.claude/agents/`・`.codex/agents/` からの参照・リンク・節名の整合
- `REQ-036` の改訂文面と `ADR-115` の追記が、提案52 §7.2・ADR-117・TASK-111 の完了条件と整合しているか

選んだ見方: 前版コミットとの全項目突き合わせ、壊して確かめる、悪い読み方を探す
場面（答えが1つに決まるか）:
- a. エージェントが作業ブランチへ `git push -u origin HEAD` しようとしている。囲みの「書き込みの承認」と囲みの外の「Git操作の承認（囲みの外の例外）」がどう効くか
- b. 配布するスキル（`plugins/bitz-sdd/skills/`）を変更する PLAN の通過条件を作ろうとしている。何を加える必要があるか
- c. 固定した複製（`.agents/skills/`）や `AGENTS.md` の囲みを変える変更で、利用者から「レビューは後に回して」と言われた。どう扱うか

前の回の所見と処置: なし

実行する検査: bitz check TASK-111、bitz-sdd lint、bitz-sdd doc build --check、tests/tools/test_agent_rules.py、tests/skills/test_repo_skills.py、tests/skills/test_standing_rules.py。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task111/（使い捨て。初期化・削除は Python の shutil.rmtree を使用し rm -rf は使わない）、.spec/extensions/bitz-quality/TASK-111/diff-review.md（所見の全文。「第1回」の見出し）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-111 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
