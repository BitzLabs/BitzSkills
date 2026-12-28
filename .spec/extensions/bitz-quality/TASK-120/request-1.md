# TASK-120 品質レビューの依頼（第1回）

```text
種類: 実装
回: 1。担当: 新しい
読む資料: AGENTS.md、agents/reviewer.md と、そこから示す .agents/skills/quality-review/references/reviewer-conduct.md。型のある記録の作り方は .agents/skills/quality-review/SKILL.md と、そこで求める参照資料
作業場所: .worktrees/spec-self-contained、ブランチ spec/ci-light-path-specs
対象のコミット: bef3fa65f7f445874f4e0cdcfc40f233e1271eab。基準: 6bbb5b7d9cc5d3695e0849d1b9d1191b20d96aeb
起点: REQ-015（AC-03、AC-07、AC-08、AC-09）、ADR-119、PLAN-032 の P2、TASK-120。リスク帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-120/plan.json。作った担当: 頼む側（司令塔）。実装の担当: a67313859127478df
証拠:
- 必須 route-tests、audit-paths、link-tests、tools-tests: evidence/tests.md（取得済み）
- 必須 reproduction: evidence/reproduction.md（取得済み）
- 必須 branch-measurement、branch-explanation、dependency-review: evidence/branches.md（取得済み）
- 必須 requirements: 不足。担当がレビューの中で行う
- verify の記録: .spec/extensions/bitz-sdd/TASK-120/observations/（passed）
変えたもの:
- tests/tools/ci_changes.py: 軽い経路の対象から .spec/technical/ と .spec/decisions/ を外した
- tests/tools/test_ci_changes.py: AC-03 と AC-07 の試験を加えた
- tests/tools/test_self_spec_links_spec.py: AC-09 の試験（新規）
- .github/workflows/ci.yml（注釈だけ）、agents/verification.md（説明）
- .spec/requirements/REQ-015.md: tests に AC-07 と AC-09 を登録した
- P1 の分（草案の検分を3回受けて承認済み）: ADR-119、REQ-015 の改訂、ADR-056・107・109・112 の改訂の記録、章立ての設定、PLAN-032 の P1 の通過
- 生成文書、JOURNAL、証拠

評価してほしい解釈:
- リンクの試験は、決定記録の状態が引用符付きの場合も承認済みとみなす（監査は引用符なしだけ）
- AC-07 の取出しは、docstring を数えず、.spec だけが取れた時は .spec/ の全体を読むとみなして違反にする
分かっている限界:
- 途中でつないだ文字列と、ほかのモジュールから受け取った置き場は、AC-07 の試験で拾えない
- GitHub の上で、2つの置き場だけを変えた PR が通常経路になることは、この PR では確かめられない
特に疑ってほしい所:
- AC-08: 自己適用でない試験と道具が中身を読む .spec/ の文書が、軽い経路の対象に残っていないか（自分で調べる）
- 判定が、必要な検査を省く向きに誤る場合が残っていないか。軽くてよい PR まで重くなる場合がないか
- リンクの試験の誤検出（正しい文書で失敗する）と見逃し。監査の拾い方との違い
- 証拠の記録と、実際の実行の結果が合うか
選んだ見方: 要求との照合、境界値と異常の場合、監査との一致、証拠の再実行
実行する検査: 必要な試験の再実行（tests/tools は1ファイルずつ、6つまで並行）、`validate_conformance.py --check links`、文書の検査、小さな再現。`uv run` に `--python` を付けない。Gate の認定と適合試験の全件は動かさない
使ってよい外の読み取り: なし
書いてよい場所と成果物: 使い捨ての置き場 .venv/probe-review-task120/（findings.md に所見の全文）と、.spec/extensions/bitz-quality/TASK-120/review.json。ほかの追跡ファイルを変えず、コミットもしない
型のある品質レビューの記録: 求める（review.json）。証拠は、対象のコミットで集めたものか、対象との差が記録だけであることを確かめて書く
```
