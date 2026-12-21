# TASK-017 経過の記録

## 2026-12-21T06:19:13+00:00
- 状態: 進行中
- 行ったこと: implementer が21ファイルを git mv で tests/unit/ へ移し、parents の段数を直し、遅い2件を軽くし、.spec/bitz.yaml に unit-core と unit-sdd を加えた。司令塔が REQ-001 の登録を利用者の承認した差分で書き換えた。利用者の決定で、test_redact に差し替える2つの定数の実際の値と関係を確かめる試験2件を加えた（ADR-076 の小さい上限と既定値の確認に対応する形）
- 検証と結果: 試験の ID（ファイル名とクラス名.メソッド名）を移す前と後で比べ、bitz-core 1807件と bitz-sdd 372件が一致（違いは test_redact の1件の名前の変更だけ。その後に2件を追加）。UnitRunner で tests/unit/bitz-core 340件 0.52秒、tests/unit/bitz-sdd 17件 0.05秒、どちらも終了コード0、最後の行 OK、遮断0件、時間の警告なし。欠陥の写し: redact の間引きを外すと MemoryBoundTests が失敗、間引きの閾値を 100 MiB にすると TailConstantTests が失敗、yamlstrict の結果を深さを確かめずに再帰で写し直すと深い入れ子の試験が RecursionError で失敗。bitz check --full 診断0件。bitz-sdd lint は PLAN-003 の P2 の verify と quality が stale の警告（.spec/bitz.yaml が TASK-011 の changes に入るため。提案40 の発見13 と同じ種類）
- 次に行うこと: record verify を採り、独立品質レビューを頼む
