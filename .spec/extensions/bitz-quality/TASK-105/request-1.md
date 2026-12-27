種類: 実装
回: 1。担当: 新しい
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p3、ブランチ spec/plan-030-p3-tasks、PR なし
対象のコミット: f07e27106145d1c2db1b8552ef103173ed84e769。基準: 448e3ed8ff722c66bc66cc4e74716e2b470f6d56
起点: TASK-105、REQ-037（AC-03〜AC-08）、ADR-116。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-105/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、procedures-inventory、distribution-tests、release-check-tests、sdd-regression、arch-direction、branch-explanation。
  取得済み: procedures-inventory（procedures-inventory.md）、distribution-tests・release-check-tests・sdd-regression の頼む側の実行の結果（evidence/tests.txt と、.spec/extensions/bitz-sdd/TASK-105/ の verify の記録）、branch-explanation（evidence/branch-coverage.txt。純粋核 skills_release_rules.py は分岐16のすべてを通った。外殻は子のプロセスで動くので、計測に出ない）、evidence/unchanged-sources.txt、evidence/readme-commands.txt。
  不足: requirements と arch-direction（担当が実行する）
変えたもの:
- README.md（新設）、4つのプラグインの LICENSE・.claude-plugin/plugin.json・README・版、スキルの導入の案内、引渡しのスキーマの写し
- agents/release.md（新設）、agents/verification.md、agents/skills.md、AGENTS.md の公開の手順の場所と版のタグの規則
- .spec/technical/TECH-005.md §1（draft。利用者の再承認を待つ）、ADR-016・ADR-090・ADR-091 の Notes と Revision History、REQ-037 の tests と Verification
- tests/skills/test_plugin_distribution.py、tests/tools/skills_release_check.py・skills_release_rules.py とその試験、ci.yml
- fixtures/bitz-sdd/（版の値だけ。fixture-author が別の実行で行った）、既存の試験の追随
- 同じブランチの、PLAN-030 の P3 の TASK-105〜TASK-108。草案として3回検分を受けた。最後の検分の後に、TASK-107 の「入れ直した1系を外す時点」と、TASK-108 の「最後に導入を確かめたコミット」の2文を直した。この2文も見る

評価してほしい解釈:
- 作り手向けの spec/ と、開発の実行だけで使うパスは、外を指す参照の検査から外し、残りの例は KNOWN_PATHS に理由を付けて挙げる
- REQ-035 AC-18 の試験で、製品の導入の手順の URL の全体だけを、固有の内容と数えない
- tests/tools/test_self_adr_baseline_spec.py のリンクの件数を 447 から 448 に替える（ADR-091 などの追記による）
- bitz-sdd は動作を変えないので、修正版として 0.22.1 とする
分かっている限界:
- TECH-005 が draft なので、tests/tools/test_self_tech_baseline_spec.py の1件が失敗する。再承認で通る見込み
- AI の CLI への導入は、まだ試していない（TASK-107）。README にスキルと bitz-sdd の手順がないのは、まだ公開していないためである
- 文を機械で確かめる試験は、意味の抜けを全部は見つけられない
特に疑ってほしい所:
- 移した公開の手順で、承認か Gate C の条件が緩んだ所、行き先のない手順
- 版の検査が、比べられないのに通る場合、上げ忘れを見逃す場合
- 外を指す参照で、検査が見逃しているもの。導入先で動かないコマンド
- README と TECH-005 の、事実と違う記述。利用者が別のものを入れてしまう読み方
選んだ見方: 自分で再現する、壊して確かめる、悪い読み方を探す、前の版と比べる
場面（答えが1つに決まるか）:
- a. bitz-sdd だけを導入したプロジェクトで、bitz も bitz-sdd もない。スキルはどこを案内するか
- b. bitz-quality のスキーマを1行変えて公開したい。何の版を上げ、どの検査が何を見るか
- c. Core の 1.1.1 を公開する。agents/release.md のとおりに進めて、版の一致と承認に抜けがないか
前の回の所見と処置: なし

実行する検査: bitz check TASK-105、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_plugin_distribution.py、tests/tools/test_skills_release_check.py。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task105/（使い捨て）、.spec/extensions/bitz-quality/TASK-105/diff-review.md（所見の全文。「第1回」の見出し）と review.json
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。TASK-105 の changes の中に置く。証拠に、依頼文と rounds.md を数えない
