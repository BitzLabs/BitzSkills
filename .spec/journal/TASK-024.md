# TASK-024 経過の記録

## 2026-12-21T08:55:23+00:00
- 状態: 進行中
- 行ったこと: implementer が ci.yml に UnitRunner の2つの手順（tests/unit/bitz-core はジョブ unit、tests/unit/bitz-sdd はジョブ bitz-sdd。set -euo pipefail と tee の後に標準出力の最後の行が OK で始まるかを case で確かめる）と tests/tools の試験の手順を足し、certify_gate_c.py の単体試験の集め方を unit_test_files（tests/bitz-core と tests/unit/bitz-core の直下、空の置き場とファイル名の重なりで ValueError）に切り出し、tests/tools/test_repo_wiring.py（AC-12、AC-14。7件）と test_gate_c.py の3件（AC-13）を加え、AGENTS.md、fixture-author と implementer の定義、2つの README を改めた。司令塔が REQ-007 の tests に AC-12〜14 を登録した
- 検証と結果: 件数（ファイル名で対応付け）: 移す前（cb3ff16f^）の CI と Gate C の Core の104ファイルは、移した後の tests/bitz-core 84 と tests/unit/bitz-core 20 の104ファイルと集合が一致（重なり0）。bitz-sdd の14ファイルも移した後の14ファイルと一致。Gate C の手順の集める104ファイルを run_test_files.py の1回で実行して Ran 1812 tests、OK (skipped=5)、終了コード0（移す前 1807、TASK-023 で 1809、本 TASK の test_gate_c の3件で 1812）。CI の bitz-sdd は 355件と unit の17件で計372件（移す前 372）。tests/tools は41件。最後の行の確認: test_repo_wiring.py が ci.yml の手順のシェルを取り出して bash -e で実行し、成功0、失敗1、os._exit(0) で1、遅い成功（警告あり）で0を確かめる。司令塔の欠陥の写し: sdd の手順の last を固定の OK にすると2件、Gate C の置き場から tests/unit/bitz-core を外すと4件失敗。引数を付けない bitz verify は passed、終了コード0（default、bitz-sdd、skills、unit-core）。record verify TASK-024 は passed（4f7c73cf、31件）。bitz check TASK-024 診断0件
- 次に行うこと: lint を確かめ、独立品質レビューを頼む
