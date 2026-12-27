種類: 実装（TASK-107 の一部。導入の確認と、1系の取り外しの予行まで）
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p3、ブランチ spec/plan-030-p3-tasks、PR #620
対象のコミット: 2f04a0a0b79f2293fd57ceac8760552a80235b07。基準: 41695f94d9761ebfdf21c83c26f0c3306aaafd4e（TASK-106 の完了の後）
起点: TASK-107、REQ-037 AC-07、提案52 §6.5。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-107/plan.json。作った担当: 頼む側が作った
証拠: この回で見る必須は install-trial、installed-content、cli-install、user-settings-unchanged、requirements。
  取得済み: evidence/install-trial.txt、evidence/installed-content.txt（照合の道具は evidence/compare.py）、evidence/cli-install.txt、evidence/user-settings.txt、evidence/v1-rehearsal.txt。不足: requirements（担当が実行する）、v1-removal（利用者が Codex を閉じるのを待っている。この回では見ない）
変えたもの:
- 提案52 §9（導入の確認の結果と、1系の取り外しの手順）、上の証拠、TASK-107 の経過
- 同じ PR の TASK-105 と TASK-106 は、別の担当が検分した。この回の対象でない

評価してほしい解釈:
- TASK-107 は「定義の写しの sha に作業ブランチのコミットを書く」とするが、写しの中にタグを作り、公開の時と同じ ref の形で確かめた
- 更新は、版と README を変えた写しで確かめた
- 写しは、ブランチの 397fe66db などから作った。その後のコミットは plugins/ を変えていない（担当が確かめる）
分かっている限界:
- GitHub の URL は、Git の設定で手元の写しに向けた。実際の GitHub からの登録は TASK-108 で確かめる
- 起動したのは CLI の操作だけで、モデルは呼んでいない。スキルが選ばれるかは P4 で確かめる
- 利用者の設定の比べ方は、設定ファイルのハッシュと、置き場のファイルの名前と大きさである
特に疑ってほしい所:
- 提案52 §9 が、証拠にないことを事実として書いていないか。後の README の手順にすると、利用者が困る所
- 1系を外す手順と戻し方の抜け。控えの扱いの危険
選んだ見方: 記録を事実と突き合わせる、悪い読み方を探す
場面:
- a. 利用者が Claude Code で、登録の更新だけをして、プラグインの更新をしなかった
- b. 1系を外した後で、bitz-env だけを使い続けたくなった
前の回の所見と処置: なし

実行する検査: bitz check TASK-107、bitz-sdd lint、bitz-sdd doc build --check。CLI のプラグインの操作はしない（利用者の承認の範囲に、担当の起動は入っていない）
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task107/（使い捨て）、.spec/extensions/bitz-quality/TASK-107/diff-review.md（所見の全文。「第1回」の見出し）
型のある品質レビューの記録: この回では求めない。1系を外した後の回で求める
