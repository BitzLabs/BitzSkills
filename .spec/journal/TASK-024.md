# TASK-024 経過の記録

## 2026-12-21T08:55:23+00:00
- 状態: 進行中
- 行ったこと: implementer が ci.yml に UnitRunner の2つの手順（tests/unit/bitz-core はジョブ unit、tests/unit/bitz-sdd はジョブ bitz-sdd。set -euo pipefail と tee の後に標準出力の最後の行が OK で始まるかを case で確かめる）と tests/tools の試験の手順を足し、certify_gate_c.py の単体試験の集め方を unit_test_files（tests/bitz-core と tests/unit/bitz-core の直下、空の置き場とファイル名の重なりで ValueError）に切り出し、tests/tools/test_repo_wiring.py（AC-12、AC-14。7件）と test_gate_c.py の3件（AC-13）を加え、AGENTS.md、fixture-author と implementer の定義、2つの README を改めた。司令塔が REQ-007 の tests に AC-12〜14 を登録した
- 検証と結果: 件数（ファイル名で対応付け）: 移す前（cb3ff16f^）の CI と Gate C の Core の104ファイルは、移した後の tests/bitz-core 84 と tests/unit/bitz-core 20 の104ファイルと集合が一致（重なり0）。bitz-sdd の14ファイルも移した後の14ファイルと一致。Gate C の手順の集める104ファイルを run_test_files.py の1回で実行して Ran 1812 tests、OK (skipped=5)、終了コード0（移す前 1807、TASK-023 で 1809、本 TASK の test_gate_c の3件で 1812）。CI の bitz-sdd は 355件と unit の17件で計372件（移す前 372）。tests/tools は41件。最後の行の確認: test_repo_wiring.py が ci.yml の手順のシェルを取り出して bash -e で実行し、成功0、失敗1、os._exit(0) で1、遅い成功（警告あり）で0を確かめる。司令塔の欠陥の写し: sdd の手順の last を固定の OK にすると2件、Gate C の置き場から tests/unit/bitz-core を外すと4件失敗。引数を付けない bitz verify は passed、終了コード0（default、bitz-sdd、skills、unit-core）。record verify TASK-024 は passed（4f7c73cf、31件）。bitz check TASK-024 診断0件
- 次に行うこと: lint を確かめ、独立品質レビューを頼む

## 2026-12-21T09:59:35+00:00
- 状態: 進行中
- 行ったこと: origin/main の PLAN-005 が TASK-016〜018 を使っていたため（TASK-024 の付け替えの前の独立品質レビューが git merge-tree で検出）、利用者の決定で TASK-018 を TASK-024 に付け替えた（6f794fe7）。TASK の文書と JOURNAL と PLAN-004 の ID を改め、付け替えの前の品質の記録と検証記録は内容を変えずに .spec/extensions/bitz-quality/TASK-024/history/before-renumber/ と .spec/extensions/bitz-sdd/TASK-024/history/before-renumber/ へ移した。この JOURNAL の前の項の TASK-016〜018 も TASK-022〜024 に読み替えて改めた。その後 origin/main（ab4ff082）を取り込んだ（5fa3f642。衝突は docs/04.提案資料/README.md の提案43と44の行だけで、43 は main の版、44 はこのブランチの版を採った）
- 検証と結果: 付け替えと取り込みの後に、品質の計画を採り直し（context は 5fa3f642、clean）、record verify TASK-024 を 8dd2610c で採り直して passed。取り込んだ後の木で UnitRunner（340件、17件）、tests/tools（41件）、bitz-sdd の単体試験（372件）がすべて終了コード0。bitz check --full は診断0件
- 次に行うこと: 付け替えと取り込みについての独立品質レビューを頼む

## 2026-12-21T10:15:21+00:00
- 状態: 完了待ち
- 行ったこと: 付け替えと取り込みについての独立品質レビュー（reviewer-renumber-2026-12-21、対象 7b0c4370）が、TASK-022〜024 の3件とも ready を出した。TASK-024 の付け替えの前の条件（origin/main との ID の衝突）は、git merge-tree --write-tree origin/main HEAD が終了コード0で解消を確かめた。参考の R1（TASK-022 の JOURNAL の前の項で、範囲の置き換えが漏れて「TASK-022〜018」になった）と R2（TASK-022 と TASK-023 の plan.json の risk の rationale に古い ID が残る）は、成果物と証拠に影響しないので直さず、ここに記録する。正しくはどちらも TASK-022〜024 を指す
- 検証と結果: review.json をコミットした後の plan status PLAN-004 の P2 は、check、lint、verify、quality が passed、tasks は TASK-024 が open なので failed、manual の2件は人の確認を待つ
- 次に行うこと: 利用者の判断で TASK-024 を done にし、P2 の manual の確認を受けて P2 の通過を記録する

## 2026-12-21T10:16:39+00:00
- 状態: 完了待ち
- 行ったこと: PLAN-004 の P2 の manual の1件目のコマンドを 7592346a（clean）で実行した
- 検証と結果: bitz verify --dry-run は status planned、終了コード5（default、bitz-sdd、skills、unit-core の4つの束）。bitz verify --command unit-core は selected_passed、終了コード5。bitz verify --command unit-sdd は blocked、終了コード2、診断 SPEC-VERIFY-UNASSIGNED-001（unit-sdd を使う試験の登録がない。tests/unit/bitz-sdd/test_yaml_strict.py は bitz-sdd の spec/01 §5 の試験で、.spec の REQ の受入条件に対応しない）。引数を付けない bitz verify は passed、終了コード0（bitz-sdd、default、skills、unit-core）。manual の文の「unit の2つのコマンドをそれぞれ指定した bitz verify --command（終了コード5）」は unit-sdd では満たされない
- 次に行うこと: manual の扱い（PLAN-004 の文を実際に合わせて改めるか、unit-sdd の試験を登録するか）を利用者に決めてもらう
