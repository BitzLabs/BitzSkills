# TASK-017 経過の記録

## 2026-12-21T06:19:13+00:00
- 状態: 進行中
- 行ったこと: implementer が21ファイルを git mv で tests/unit/ へ移し、parents の段数を直し、遅い2件を軽くし、.spec/bitz.yaml に unit-core と unit-sdd を加えた。司令塔が REQ-001 の登録を利用者の承認した差分で書き換えた。利用者の決定で、test_redact に差し替える2つの定数の実際の値と関係を確かめる試験2件を加えた（ADR-076 の小さい上限と既定値の確認に対応する形）
- 検証と結果: 試験の ID（ファイル名とクラス名.メソッド名）を移す前と後で比べ、bitz-core 1807件と bitz-sdd 372件が一致（違いは test_redact の1件の名前の変更だけ。その後に2件を追加）。UnitRunner で tests/unit/bitz-core 340件 0.52秒、tests/unit/bitz-sdd 17件 0.05秒、どちらも終了コード0、最後の行 OK、遮断0件、時間の警告なし。欠陥の写し: redact の間引きを外すと MemoryBoundTests が失敗、間引きの閾値を 100 MiB にすると TailConstantTests が失敗、yamlstrict の結果を深さを確かめずに再帰で写し直すと深い入れ子の試験が RecursionError で失敗。bitz check --full 診断0件。bitz-sdd lint は PLAN-003 の P2 の verify と quality が stale の警告（.spec/bitz.yaml が TASK-011 の changes に入るため。提案40 の発見13 と同じ種類）
- 次に行うこと: record verify を採り、独立品質レビューを頼む

## 2026-12-21T06:35:57+00:00
- 状態: 完了待ち
- 行ったこと: 独立品質レビュー（reviewer-task017、対象 b1242889）が ready（条件なし、参考3件）を出した。参考の1件目（同じバイト列を繰り返し feed するので、feed の入力の参照を残す欠陥を見逃す）は移す前の 10 MiB の試験から同じで、TASK-017 で弱まったものではないので直さない。2件目（試験の ID の集合は改名1件と追加2件だけ違う）と3件目（fixtures の過去の検分の記録に移す前のパスが残る）は記録だけにする
- 次に行うこと: 利用者の判断で done にし、TASK-018 に進む。TASK-018 への申し送り: CI と Gate C が移した340件と17件を拾わない、件数の基準は移す前 1807件と372件、移した後 1809件と372件
