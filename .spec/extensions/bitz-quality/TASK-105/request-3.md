種類: 差分の再レビュー
回: 3。担当: 前の回の続き
読む資料: agents/reviewer.md
作業場所: .worktrees/plan-030-p3、ブランチ spec/plan-030-p3-tasks、PR なし
対象のコミット: 58b6f1e3601ca753212d5f2beebc7b7198d13a38。基準: 448e3ed8ff722c66bc66cc4e74716e2b470f6d56。前の回の対象: 05fc2f04b3be488f06136ebff381994450f694f6
起点: TASK-105、REQ-037（AC-03〜AC-08）、ADR-116。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-105/plan.json。作った担当: 頼む側が作った
証拠: 必須 requirements、procedures-inventory、distribution-tests、release-check-tests、sdd-regression、arch-direction、branch-explanation。
  取得済み: procedures-inventory（procedures-inventory.md）、distribution-tests・release-check-tests・sdd-regression（evidence/tests.txt と .spec/extensions/bitz-sdd/TASK-105/ の verify の記録）、branch-explanation（evidence/branch-coverage.txt）。不足: requirements と arch-direction（担当が実行する）
変えたもの（前の回の対象からの差分）:
- tests/skills/test_plugin_distribution.py: 注意の文を、実在する2つの文の全体だけに限った。始まりの条件、調べるファイル、親のディレクトリを指すパス、CLI を使わないスキルの確認を直した
- agents/release.md の Core の公開の後に改める所、TECH-005 §1 の最後の文、plugins/bitz-core/README.md の対応範囲、手順の行き先の一覧

評価してほしい解釈:
- R2-7（使わないでください、折り返した注意など、正しい文も落とす）は、書き方を替えれば済むので変えない
分かっている限界:
- TECH-005 が draft なので、tests/tools/test_self_tech_baseline_spec.py の1件が失敗する
- AI の CLI への導入は、まだ試していない（TASK-107）
特に疑ってほしい所: 直しで新しく生じた抜けか矛盾。前の版の試験が見つけた悪い手順を通さないか
選んだ見方: 自分で再現する、壊して確かめる、前の版と比べる
場面:
- b. Core の 1.1.2（修正版）と 1.2.0 を公開した後に、それぞれ何を改めるか
前の回の所見と処置: diff-review.md の第2回と、rounds.md

実行する検査: bitz check TASK-105、bitz-sdd lint、bitz-sdd doc build --check、tests/skills/test_plugin_distribution.py、tests/tools/test_skills_release_check.py。ほかは要ると思えば実行してよい
使ってよい外の読み取り: なし
書いてよい場所と成果物: .venv/probe-review-task105/（使い捨て）、.spec/extensions/bitz-quality/TASK-105/diff-review.md（「第3回」の見出しで書き足す。前の回の文は変えない）と review.json（この回の結果に書き直す）
型のある品質レビューの記録: 求める。作り方は .agents/skills/quality-review/SKILL.md にある。証拠に、依頼文と rounds.md を数えない
