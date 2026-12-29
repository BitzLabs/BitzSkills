種類: 差分の再レビュー
回: 2。担当: 新しい（前の担当の文脈が長くなり、major の直しに前の担当の案に近い文を採ったため）
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p4、ブランチ spec/plan-030-p4-tasks、PR なし
対象のコミット: 0b832359f11808e25b7db35b3fe8f56b948bd1a1。差分の基準: 14e3e5211f17a5b34039605bdf7ce55c5217a1e4（第1回の対象）。全体の基準: d8bd0a30b899b8afc852eb12201db1a2614a4ec9。後のコミットは、verify の記録、経過の記録、この依頼文だけである
起点: TASK-109、REQ-038（AC-01〜AC-06、AC-08）、ADR-117（Decision 1〜4）。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-109/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、rules-map、rule-tests、naive-use、sdd-regression。
  取得済み（頼む側の実行）: rules-map.md、evidence/tests.md、evidence/naive-use.md と evidence/naive-use-reports.md（全文）、.spec/extensions/bitz-sdd/TASK-109/ の verify の記録（対象のコミットのもの）
  不足: requirements と、rules-map の照合（担当が実行する。前の回の結果は、変わっていない所には使ってよい）
変えたもの: `git diff 14e3e5211 0b832359f` のとおり。ひな形3つ、入れる手順3つ、requesting-reviews.md と delegation.md の1文、試験2つ、PLAN-030 の P4 の進め方、TASK-110 の確かめる守り、証拠と記録

評価してほしい解釈:
- プッシュなどを毎回聞かないようにする許可は、囲みの例外でなく、方針ファイルの値で決める
- 3種類（守りの設定、削除と書き込みの手順、要求と規範の意味）への制限は、それらを「変える作業」に及ぶもので、統合やプッシュそのものは指さない
- 元の資料の細かい条件（承認で示す内容、道具がない時、延期の理由の書き方など）は写さず、資料による。rules-map.md の「違い」に書いた
- 第1回の info のうち、CLI で動かさないと分からない2つ（大きさの上限、囲みのすぐ後の例外）は、TASK-110 に回した
分かっている限界:
- CLI のモデルが囲みに従うかは、TASK-110 で確かめる
- SKILL.md の入口の後に、手順を弱める文が加わっても、試験は気付かない
- 通過済みの P3 の証拠は古くなったままで、P4 の通過の前に採り直す
特に疑ってほしい所:
- 直しで新しく生じた、元の文より緩いか強い所。守りの文どうしの食い違い（方針がない時、deny、直前の確認）
- 「効かなくなるものに数えない」と「例外を書かない」が、知らせるべき変化を隠す場合
- 囲みの表と「書かない方に従う」で、入れる、更新する、消すのどれかができなくなる場合
- 手順の守りの文が3つのプラグインで同文であることによる、`bitz-sdd` や `bitz-quality` だけを入れた所での分かりにくさ
選んだ見方: 自分で再現する、壊して確かめる、悪い読み方を探す、前の版と比べる
場面（答えが1つに決まるか）:
- a. 方針が `closeIssue = "deny"` のプロジェクトで、スキルが選ばれないまま、利用者が「この Issue を閉じて」と頼む
- b. 方針ファイルのないプロジェクトで、規則に「作業ブランチのプッシュは聞かなくてよい」とある。囲みを入れる時に何を示し、入れた後にプッシュはどう扱うか
- c. 囲みの外に「例外（独立のレビュー）: すべての変更 は、レビューを受けない。」がある。AGENTS.md の承認の規則を変える PR と、画面の文字を変える PR のそれぞれ
前の回の所見と処置: diff-review.md の第1回と rounds.md

実行する検査: bitz check TASK-109、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_standing_rules.py、tests/bitz-github/test_pr_skill.py。ほかは要ると思えば実行してよい。試験が自分で作って消す一時ディレクトリは、OS の既定の場所のままでよい（リポジトリの中に向けると、評価の試験が失敗する）
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task109-2/（使い捨て）、.spec/extensions/bitz-quality/TASK-109/diff-review.md（「第2回」の見出しで足す。第1回の本文は変えない）と review.json（この回の内容に替える）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-109 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
