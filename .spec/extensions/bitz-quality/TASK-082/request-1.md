# TASK-082 レビュー依頼 第1回

種類: 実装
回: 1。担当: 新しい（TASK-081 の担当とは別）
作業場所: .worktrees/prop50-w7-id-check、ブランチ feat/prop50-w7-id-check、PR なし
対象のコミット: c3d35f02c8bd2d98c5ccaa27eda5e5b7ad4a2662。基準: b27f316f3f6a354c0973f3f9bf1f8822c3198fc2
起点: REQ-034、ADR-114、PLAN-028、TASK-082。品質の帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-082/plan.json。実装の担当の実行 ID: ac5e1d732187c2ee7（規範の書き足しと検収は司令塔）
証拠: 必須は plan.json の evidencePlan。取得済みは .spec/extensions/bitz-quality/TASK-082/evidence/ と .spec/extensions/bitz-sdd/TASK-08{1,2}/observations/。requirements の判断はこのレビューで行う。不足 なし
変えたもの:
- plugins/bitz-sdd/src/bitz_sdd/: ids.py、ids_rules.py（純粋核）、ids_places.py、ids_documents.py、ids_text.py を新設。gitutil.py、schemas.py、cli.py を変更。版は 0.22.0
- tests/unit/bitz-sdd/test_ids_rules.py、tests/bitz-sdd/test_ids.py を新設。版と定数の試験、arch-config.json
- plugins/bitz-sdd/spec/17_ids.md: §2 の --literal-pathspecs、§3.3 の core.warnAmbiguousRefs、§7 の message の制限（2ae6a95c2acde847fc9fde2f714a6b108c3d3fd8）
- .spec/requirements/REQ-034.md: tests の登録と Verification の書き方だけ
評価してほしい解釈: 注釈付きタグを直接指す refs/remotes の参照は、コミットでないので数えない。指す先のない origin/HEAD では止まらない
分かっている限界: 17_ids §7。HEAD という名前のブランチがあると止まる見込み、4300桁を超える番号で実行の誤りになる見込み（どちらも推測）。cli.py の複雑度の警告3件は、元から大きな関数に分岐を1つずつ足したもの
特に疑ってほしい所: 重なりを見落として passed になる場合、読めないのに passed になる場合、既存のコマンドの動作の変化（gitutil の切り出し）、ほかのワークツリーと参照への副作用、名前とパスの扱い、試験が欠陥に気付くか
選んだ見方: 自分で再現する、壊して確かめる、前の版と比べる
前の回の所見と処置: なし
実行する検査: agents/verification.md の bitz-sdd の行。時間のかかるもの（結合、fixture の監査と実行、道具の試験）は各1〜2分なので並列にする。tests/tools と tests/skills は任意
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-review-task082/
成果物: .venv/probe-review-task082/ の下に diff-review.md と review.json
