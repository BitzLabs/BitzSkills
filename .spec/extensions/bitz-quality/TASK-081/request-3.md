# TASK-081 レビュー依頼 第3回

種類: 差分の再レビュー
回: 3。担当: 新しい（前の担当の文脈が長くなったため）
作業場所: .worktrees/prop50-w7-id-check、ブランチ feat/prop50-w7-id-check、PR なし
対象のコミット: 82d7814b98891a09090d467afcc7afae0b187bc8。前の回の対象: db5231efe8a85abae8708134f68b8aeb133c3b89。基準: b27f316f3f6a354c0973f3f9bf1f8822c3198fc2
起点: REQ-034、ADR-114、PLAN-028、TASK-081。品質の帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-081/plan.json。実装の担当の実行 ID: fixture は af1e6592c906c700e、規範とスキーマは司令塔
証拠: .spec/extensions/bitz-quality/TASK-081/evidence/（82d7814b98891a09090d467afcc7afae0b187bc8 で採り直した）。requirements と fixture-provenance の判断はレビューで行う。不足: verify の記録（試験の登録は TASK-082 で行うため、段階の通過の前に採る）
変えたもの: plugins/bitz-sdd/spec/17_ids.md（差分は前の回の対象から。新しい担当なので、全文も読む）
評価してほしい解釈: 浅いクローンでは ids check を常に止める（REQ-034 AC-10 の「正しく求められない場合を含む」を、止まる側に広く取る）
分かっている限界: 17_ids §7
特に疑ってほしい所: 規範の全体で、重なりを見落として passed になる読み方が残っていないか。取り除いた §4.5 の跡や、節の間の矛盾がないか。fixture 80件の期待値と合うか
選んだ見方: 自分で再現する、悪い読み方を探す
前の回の所見と処置: rounds.md と diff-review.md
実行する検査: 使い捨ての計算での fixture 80件の照合、check --full、lint。監査と道具の試験は採り直した結果があるので任意
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-review-task081b/
成果物: .venv/probe-review-task081b/ の下に diff-review.md（.spec/extensions/bitz-quality/TASK-081/diff-review.md の全文に第3回の見出しで書き足したもの）と review.json（新しく書く）
