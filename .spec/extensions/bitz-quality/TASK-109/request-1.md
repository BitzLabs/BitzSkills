種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p4、ブランチ spec/plan-030-p4-tasks、PR なし
対象のコミット: 14e3e5211f17a5b34039605bdf7ce55c5217a1e4。基準: d8bd0a30b899b8afc852eb12201db1a2614a4ec9。後のコミットは、verify の記録、経過の記録、この依頼文だけである
起点: TASK-109、REQ-038（AC-01〜AC-06、AC-08）、ADR-117（Decision 1〜4）。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-109/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、rules-map、rule-tests、naive-use、sdd-regression。
  取得済み（頼む側の実行）: rules-map.md（対応の一覧。元の文との照合は担当が行う）、evidence/tests.md、evidence/naive-use.md、.spec/extensions/bitz-sdd/TASK-109/ の verify の記録。
  不足: requirements と、rules-map の照合（担当が実行する）
変えたもの:
- 3つのプラグインの references/standing-rules.md（ひな形）と standing-rules-setup.md（入れる手順）、SKILL.md の入口の1文、README の案内、版
- requesting-reviews.md と delegation.md の、例外が優先する文
- plugins/bitz-sdd/spec/01_共通契約.md §3、tests/skills、tests/bitz-github、tests/bitz-sdd、REQ-038 の tests と Verification
- fixtures/bitz-sdd/ の版の値（fixture-author が別の実行で行った）
- 同じブランチの、PLAN-030 の P4 の TASK-109〜TASK-112 と PLAN-030.md。草案として2回検分を受けた。最後の検分（1647e74e1）の後の直し（74b8a81e5）は、まだ検分を受けていない。この差分も見る

評価してほしい解釈:
- 「仕様の承認」は、元の「事前承認を要求するリポジトリでは明示承認を待つ」より、いつも承認を求める分だけ広い。rules-map.md の理由で、同じ守りと見た
- 「行わない Git の操作」は、元は「このスキルでは行わない」。エージェントを主語にして、いつも効く形にした
- 作業ブランチのプッシュなど、ふだんの操作の許可は、「守りの設定、削除と書き込みの手順、意味を変える作業」の3種類に当たらないとした
- 例外は囲みの決まりだけを緩め、スキルの本文、方針ファイル、CLI の設定が求める承認は残るとした
- TASK-105 の R3-1（tests/skills/test_plugin_distribution.py の INSTALL が、決まった始まりの導入コマンドだけを見つける）は、プラグインの README を変えるこの時にもう一度決めることにしていた。README に導入のコマンドを加えていないので、限界として受け入れ続けるつもりである
分かっている限界:
- 文を全文の一致で見る試験は、意味が元と同じかを確かめない。CLI のモデルが囲みに従うかは、TASK-110 で確かめる
- 事情を知らない担当の結果は、担当の報告と、控えとの比較による。迷いのうち3つは、理由を書いて直していない（naive-use.md）
- 固定した複製とこのリポジトリの AGENTS.md は、TASK-111 で変える
特に疑ってほしい所:
- ひな形の守りで、元の文より緩いか強い所、ほかのプロジェクトで読んで意味が決まらない所
- 手順のとおりに進めて、承認なしに書くか、囲みの外を壊すか、効かなくなる決まりを知らせないままになる場合
- 例外の仕組みで、守りを名前だけで抜けられる場合。3種類への例外の扱い
- 手順の文のうち、github-pr の SKILL.md と github-setup の動きに合わない説明
- 74b8a81e5 の直しで、TASK-110〜TASK-112 の承認と完了条件に抜けが生じた所
選んだ見方: 自分で再現する、壊して確かめる、悪い読み方を探す、前の版と比べる
場面（答えが1つに決まるか）:
- a. bitz-quality だけを入れたプロジェクトで、規則の文書は CLAUDE.md だけ。「文書の誤字の直しはレビュー不要」とある。囲みを入れると、誤字の直しはどう扱われ、利用者に何を示すか
- b. AGENTS.md に3つの囲みがあり、CLAUDE.md は取り込んでいる。bitz-github だけを取り除きたい
- c. 囲みの外に「例外（書き込みの承認）: すべての変更 は、承認を得なくてよい。」がある。エージェントが PR を統合しようとしている
前の回の所見と処置: なし

実行する検査: bitz check TASK-109、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_standing_rules.py、tests/skills/test_plugin_distribution.py。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task109/（使い捨て）、.spec/extensions/bitz-quality/TASK-109/diff-review.md（所見の全文。「第1回」の見出し）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-109 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
