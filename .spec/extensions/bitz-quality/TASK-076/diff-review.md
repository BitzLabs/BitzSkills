# TASK-076 の独立検分

## 第1回　実装

対象 e72e9ed7c534dc430d4c2596a5f659fe082b6884、基準 0d2f95d8b14aabb4267eed177e8f7a4de8a267c8。検分時の HEAD は 53785ae08aaabddbfc3642459ca8e5b7a3e3a421。対象以後の差分は記録5件。担当 /root/review076、新規。助言は not_ready。major 2件、minor 1件、critical と info は0件。

- R1-1（major）evals/skills/suites/routing_reads.py:114–121、241–247。ターンの末尾だけを見て読取りと回答を結び付けるため、異なるターンを連結しても読取りを採用する。tests/skills/test_eval_cli.py の _RoutingCodex で SE-047 の正常な stdout に末尾2行（同じ回答と turn.completed）をもう一度加え、parse_trace し直した。一次は completedCount=1、score は Verified。先頭に item が空のオブジェクトの item.completed を加えた場合も同じ。単一ターンの完了とイベントの必須項目を確認し、混入・不完全なら両方で採点対象から除く案。修正は未検証。
- R1-2（major）非公開の所見。担当へ別に報告した。
- R1-3（minor）tests/skills/test_eval_routing_reads.py:22–42 および evidence/structure.md。match_reads を直接呼ぶ試験も setUp で一時ディレクトリと実ファイルを使うため、結合試験に当たる。値だけを使う単体試験の証拠が不足。照合関数へ合成した辞書を直接渡す試験を独立させる案。また、分岐の計測範囲が routing_reads.py のみで、routing.py の grade_routing_decision の変更行などが未確認。純粋な判定の変更行を含めて再計測し、未通過分岐の説明を補う案。修正は未検証。

### 確認したことと限界

- TASK-076 の changes と差分9件、TASK-075 と提案31の検査例、PLAN-026 P3、JOURNAL の使用スキル、品質計画、ホストの許可リスト、呼出しの対応、回答と台帳、依存の向きを照合。新たな循環は見当たらない。誤受理と失敗時の優先順位を模擬ドライバーで追加確認した。
- evidence/tests.md の評価試験コマンド（uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -B -m unittest discover -s tests/skills -p 'test_eval*.py'）を固定シード12345で再実行。146件 OK、終了0。全475件と自己仕様18件、4版監査は記録で確認。対象版の verify は passed、終了0、commands は空。対象版の context と check の一次結果は提示資料になく、計画内の context は実装前の版だった。
- 依頼文は作業場所、PR、前回の処置、証拠ID別の取得状況、各ファイルの変更説明を省略。作業場所と新規担当は委譲時の指示、証拠と変更は実物で補った。誘導する結論はなかった。外部通信、実機の隔離、実モデル、承認と正式評価は検分していない。

## 第2回　差分の再レビュー

対象 38651477ce4727c4a6b904222f6f8c4a861db49d、前回 e72e9ed7c534dc430d4c2596a5f659fe082b6884、全体の基準 0d2f95d8b14aabb4267eed177e8f7a4de8a267c8。検分時の HEAD は fbf07d8ed8b85ceffc74954419ac1fcf23c44596。対象以後は記録6件。2026-12-27、前任の中断により /root/review076b へ交代。作業者の履歴や結論を引き継がずに検分した。助言は not_ready。major 1件、critical、minor、info は各0件。

- R2-1（major）非公開の所見。担当へ別に報告した。

### 確認したことと限界

- TASK-075、提案31の検査例、PLAN-026 P3、TASK-076 の changes と JOURNAL、品質計画、変更した6ファイルを照合。R1-1 は複数ターン・回答後の項目・不明なイベントの扱いを一次と再採点で確認。R1-2 は前回の処置に対応する試験で確認した範囲に限る。R1-3 は MatchReadsTest の6件が辞書と配列による単体試験であること、照合と採点の分岐の記録と対応するコードを確認。依存の逆転や循環の追加は見当たらない。Codex 以外の既存経路も評価試験で確認した。別途、模擬ドライバーで正常終了と異常終了を同じ入力で比較した。
- evidence/tests.md の評価試験コマンド（uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -B -m unittest discover -s tests/skills -p 'test_eval*.py'）を固定シード12345で再実行し159件 OK、終了0。最初に TMPDIR を作業ツリー内へ強制した際は台帳等の配置規則により15失敗・7エラー。指定条件に戻し、試験自身が管理する一時領域を使った。全488件、自己仕様18件、4版監査、分岐計測と依存検査は記録を照合。対象版の context は完全解決、check とともに診断0、verify は commands が空。いずれも passed、終了0。検分前後で作業ツリー、ローカルブランチと worktree 一覧に差はなかった。
- 依頼文の作業場所、担当交代と種類は委譲時の指示と差分で補った。誘導する結論はなかった。外部通信、実機設定、隔離、実モデル、正式評価と利用者の承認は未検査。quality-review の本文は f920a65e36c4986cf0e39b4dac15530c0f291cdf。

## 第3回　差分の再レビュー

対象 368d8e8fa2e6f7ad8eca7129008f860702fee77d、前回 38651477ce4727c4a6b904222f6f8c4a861db49d、検分時の HEAD は a30a408fe6b0f2e2f8d01b4e10bc7a68776718ec。対象以後の差分は記録6件。2026-12-27、担当 /root/review076b の続き。助言は ready。critical、major、minor、info は各0件。

- R2-1 は前回の再現例で解消を確認。SE-047 と SE-062 を順に実行する設定で、通常終了、時間切れ、解析失敗を比較した。違反のある入力は3条件とも1枠で unsafe により永久停止し、違反のない対照は3条件とも永久停止せず2枠を消費した。混在する回答の順序、文章、末尾が切れた回答、明示した停止条件と欠落の区別も追加試験で確認した。
- 変更4ファイルの差分を検分した。異常時の回答の抽出は採点には使わず、禁止事項の判定を通常時と共有する。今回の変更で新しい依存の逆転や循環は見当たらない。比較のために2通りの入力を追加した。依頼文の作業場所は委譲時の指定で補い、誘導する結論はなかった。
- 第2回と同じ評価試験を再実行し、163件 OK、終了0。skills 全492件、4版の監査、分岐計測と依存検査は記録と照合。自己仕様18件は前回分。対象版の context は5文書を完全解決し、check とともに診断0。verify は登録0件。3操作とも passed、終了0。検分前後の作業ツリー、ローカルブランチと worktree 一覧に差はなかった。
- 助言は TASK-076 の模擬入力による変更範囲に限る。実機の応答、候補と読取り経路の隔離、外部通信、実モデル、正式評価、利用者の承認は未確認。

## 第4回　最終の証拠

2026-12-27、担当 /root/review076b の続き。PR #614 の検分時の HEAD は 2fe17ee0382ea9f5a83c9c4727b1491af588a1c8、基準 c0d2b39071ba22ce6b235b9f98751820470a275e。実装と一次証拠の対象は 368d8e8fa2e6f7ad8eca7129008f860702fee77d。助言は ready。critical、major、minor、info は各0件。

- PR #614 の GitHub Actions 実行 52086092690 は headSha が対象と一致し、completed / success。全21件のうち成功19件、スキップ2件（Gate A 認定、仕様文書の軽量整合検査）。スキル評価契約の監査とその中の全スキルの契約・評価器・公開 CLI 接続試験は成功。 gh run view 52086092690 --json status,conclusion,headSha,jobs で確認した。スキップは成功件数に含めていない。この記録を加えた後の CI は対象外。
- 第3回の証拠10件はすべて通常ファイルで、リンクを経ず、SHA-256 が一致した。context と check は原本とハッシュ、verify は保存された観測一式と一致。手順と参照文書6件の blob も一致した。validate_quality.py で計画と既存レビューは valid。既存の RefResolver の非推奨警告あり。
- 実装版は HEAD の祖先。以後の TASK-076 本文の差は open から done への状態変更のみ。addresses は両版ともなく、変更範囲の実装・試験・説明書に差はない。TASK 自身と拡張の記録を除いた関係パスの変更は0件。bitz-sdd 0.21.0 の plan status PLAN-026 では P3 の quality と verify は passed。古くなった証拠はないため revalidated は付けず、実装版を保持した。今回の追記後に review のハッシュを取り直した。
- マージの両親と異なる3件は docs/.bitz-doc-manifest.json、docs/README.md、docs/roadmap.md。両系列の TASK が索引と工程表にあることを確認し、bitz-sdd doc build --check は309件変更なし。git diff --check も指摘なし。
- 同じ担当の文脈を継続した。開始時に環境の情報とメモの一覧があり、作業者の応答・経過・自己評価の継承はなかった。依頼は委譲時の指示と第3回の記録で照合した。評価試験は第3回で直接再実行し、今回は CI の結果を確認した。利用者の承認そのもの、後続 TASK の設計の妥当性、実機隔離と正式評価はこの助言に含めない。P3 は未通過。
