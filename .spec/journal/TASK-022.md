# TASK-022 経過の記録

## 2026-12-21T03:22:50+00:00
- 状態: 進行中
- 行ったこと: TASK-022〜018 を作り、quality-plan の手順で TASK-022 の品質の計画（Q2）を記録した（18e86f06）。UnitRunner の実装と試験を implementer に委譲した（スキルを使わない指示）
- 次に行うこと: implementer の結果を検収し、欠陥を入れた写しで試験が失敗することを確かめ、REQ-007 の tests に登録する

## 2026-12-21T03:38:50+00:00
- 状態: 進行中
- 行ったこと: implementer の実装（tests/tools/unit_runner.py、test_unit_runner.py の27件）を検収し、REQ-007 の AC-01〜11 と AC-15 を登録した
- 検証と結果: 司令塔が再実行: run_test_files.py で27件成功（終了コード0）。欠陥を入れた写し7つ（ファイルの準備の遮断をエラーに数えない、取り外しをしない、合計に読み込みを含める、存在しないファイル等を数えない、例外を OSError の派生にする、getnameinfo を外す、1件の閾値を4倍にする）で、7つとも試験が失敗した（失敗の件数は4、19、1、3、36、4、2）。implementer の別の3つの欠陥でも失敗した。候補20ファイルは338件成功、遮断0件。test_gitutil_changes は遮断で5件失敗
- 次に行うこと: record verify を採り、reviewer に quality-review を頼む

## 2026-12-21T03:54:41+00:00
- 状態: 進行中
- 行ったこと: 独立品質レビュー（ready_with_conditions、軽微2件）の指摘を implementer が直した。準備と後始末の通常の例外と SystemExit の試験5件を加え、区間の外の SystemExit をファイルのエラーに数える
- 検証と結果: 司令塔が再実行: 32件成功。has_file_error から fixture_errors を外した写しで9件失敗
- 次に行うこと: record verify を採り直し、別の reviewer に再レビューを頼む

## 2026-12-21T05:08:52+00:00
- 状態: 進行中
- 行ったこと: 再レビュー（ready_with_conditions、軽微2件）の軽微1に、読み込みの間の SystemExit の試験を加えた（司令塔。1ファイルの軽微な作業）。軽微2（os._exit で報告なしに終了コード0）と macOS の実行は、利用者に判断を求める
- 検証と結果: 33件成功。except (Exception, SystemExit) を except Exception に戻した写しで、加えた試験が失敗した
- 次に行うこと: record verify を採り直し、別の reviewer に再レビューを頼む

## 2026-12-21T05:27:37+00:00
- 状態: 進行中
- 行ったこと: 3回目のレビュー（ready_with_conditions、軽微2件）の指摘1に、subTest の中のエラーの試験を加えた（司令塔）。指摘2（os._exit と、試験自身が遮断を外す経路）と macOS は利用者の判断を待つ
- 検証と結果: 34件成功。addSubTest のエラーの側を数えない写しで、加えた試験が失敗した
- 次に行うこと: record verify を採り直し、4回目のレビューを頼む

## 2026-12-21T05:40:41+00:00
- 状態: 進行中
- 行ったこと: 3回目のレビューの条件2と3に利用者が答えた。遮断を回り込む経路（posix.system などの下の層の関数、importlib.reload などで差し替えを戻すこと、os._exit）は REQ-007 の範囲の外として受け入れ、REQ-007 を変えない。os._exit への備えとして、TASK-024 で CI の手順に出力の最後の行が OK で始まることの確認を加える。macOS では実行しない
- 次に行うこと: 4回目の独立品質レビューを頼む

## 2026-12-21T05:54:31+00:00
- 状態: 完了待ち
- 行ったこと: 4回目の独立品質レビュー（reviewer4、対象 5251e468）が ready（条件なし、参考5件）を出した。参考の5件（試験ファイルの外の遮断の経路の試験、load_tests の例外の理由の試験、到達しない守りの分岐、準備の SkipTest が要約に出ないこと、run を差し替えた TestCase）は、いまの実装が失敗を成功と数えることを示さないので、直さずに記録だけにする
- 検証と結果: reviewer4 の再実行: verify passed（34件）、欠陥の写し37とおりのうち34とおりを検出
- 次に行うこと: 利用者の判断で done にし、TASK-023 に進む

## 2026-12-21T09:59:53+00:00
- 状態: 訂正
- 行ったこと: origin/main の PLAN-005 が TASK-016〜018 を使っていたため（TASK-024 の付け替えの前の独立品質レビューが git merge-tree で検出）、利用者の決定で TASK-016 を TASK-022 に付け替えた（6f794fe7）。TASK の文書と JOURNAL と PLAN-004 の ID を改め、付け替えの前の品質の記録と検証記録は内容を変えずに .spec/extensions/bitz-quality/TASK-022/history/before-renumber/ と .spec/extensions/bitz-sdd/TASK-022/history/before-renumber/ へ移した。この JOURNAL の前の項の TASK-016〜018 も TASK-022〜024 に読み替えて改めた。その後 origin/main（ab4ff082）を取り込んだ（5fa3f642。衝突は docs/04.提案資料/README.md の提案43と44の行だけで、43 は main の版、44 はこのブランチの版を採った）。TASK の状態（done）は変えていない
- 検証と結果: 付け替えと取り込みの後に、品質の計画を採り直し（context は 5fa3f642、clean）、record verify TASK-022 を 8dd2610c で採り直して passed。取り込んだ後の木で UnitRunner（340件、17件）、tests/tools（41件）、bitz-sdd の単体試験（372件）がすべて終了コード0。bitz check --full は診断0件
- 次に行うこと: 付け替えと取り込みについての独立品質レビューを頼む
