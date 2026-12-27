# TASK-081 レビュー依頼 第1回

種類: 実装（規範、スキーマ、受入れ fixture）
回: 1。担当: 新しい（草案のレビューとは別の担当）
作業場所: .worktrees/prop50-w7-id-check、ブランチ feat/prop50-w7-id-check、PR なし
対象のコミット: c261cada700525d3d3470dad475e0b4259cf47fa。基準: b27f316f3f6a354c0973f3f9bf1f8822c3198fc2
起点: REQ-034、ADR-114、PLAN-028、TASK-081。品質の帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-081/plan.json。実装の担当の実行 ID: fixture は af1e6592c906c700e、規範とスキーマは司令塔
証拠: 必須は plan.json の evidencePlan。取得済みは .spec/extensions/bitz-quality/TASK-081/evidence/。requirements と fixture-provenance の判断はこのレビューで行う。不足: verify の記録（試験の登録は TASK-082 で行うため、段階の通過の前に採る）
変えたもの:
- plugins/bitz-sdd/spec/17_ids.md（新設）、01・03・09・README、schemas/ids-result.schema.json（新設）
- fixtures/bitz-sdd/: 新しい80件、既存893件の版、run_fixtures.py・validate_fixtures.py・tests、cases/README.md
（同じ範囲にある .spec と docs の草案と承認は、レビュー済み）
評価してほしい解釈: サブモジュールなどで場所を決められなければ止まる。浅いクローンは、要る merge base が1つもない時だけ止まる。Core を呼ばない。中身は CRLF だけを揃えて比べる
分かっている限界: 複数のブランチとワークツリーの場面は fixture で表せず、TASK-082 の結合試験で確かめる。17_ids §7
特に疑ってほしい所: 重なりを見落として passed になる読み方、規範どおりに実装できない所（Git の実際の出力との食い違い）、REQ-034 の AC との食い違い、ほかの規範との矛盾、fixture の期待値の誤りと、規範にない前提
選んだ見方: 自分で再現する（規範だけから書いた使い捨ての計算を、実際の Git で動かす）、悪い読み方を探す、記録を事実と突き合わせる
前の回の所見と処置: なし
実行する検査: fixture の監査、道具の試験（各約1分。並列）、check --full、lint
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-review-task081/
成果物: .venv/probe-review-task081/ の下に diff-review.md と review.json
