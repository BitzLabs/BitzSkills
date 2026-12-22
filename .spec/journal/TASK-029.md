# TASK-029 経過の記録

## 2026-12-21T14:04:04+00:00
- 状態: 進行中
- 行ったこと: 品質の計画（Q2、必須の証拠: requirements、verify-record、arch-zero-cycles、core-tests、gate-b、fixtures-unchanged、diff-review）を作り、context を 5cdd574b で採った。Core の実装はスキルの範囲の外なので、計画はスキルを使わずに作った
- 次に行うこと: implementer に循環の除去を委譲する（スキルを使わない、fixture を変えない、cli.main の遅延のインポートを残す）

## 2026-12-21T14:35:49+00:00
- 状態: 進行中
- 行ったこと: implementer が循環を取り除き（新しい inputwatch と stdio へ移した）、司令塔が検収して e7159b56 でコミットした。ArchCheck（--base 6104dd22）は違反0件、警告0件、終了コード0。clean tree で Core の単体試験 1472件 OK（skipped 5）、Step 5 までの適合試験 passed 1042、failed 0、error 0、unit の層 340件 OK。fixtures/ の差分なし。Gate B 認定（--step 5）は終了コード1: 適合試験の2組の報告は一致し、index 47件と verify の補助 40件は passed だが、書込みの適合試験の WRITE-021 が2組とも「親の作成禁止を再現できない環境」で失敗した。この環境は uid 0（root）で実行するので、書込みを禁じたディレクトリを作れない。TASK-029 の前の ebb16693 でも同じ失敗になった。uid 65534 に権限を下げて書込みの適合試験だけを e7159b56 で実行すると 21件 Passed。Gate B の全体は、uv と CA の証明書が /root の下にあるので root 以外では実行できない
- 次に行うこと: Gate B のローカルの認定の扱いを利用者に確かめる

## 2026-12-21T14:36:56+00:00
- 状態: 進行中
- 行ったこと: 利用者が、Gate B のローカルの認定を、root で再現できない WRITE-021 を root 以外で確かめた結果で代え、main への統合の後の CI で Gate B を確かめることに決めた（PLAN-004 の決めたこと）
- 次に行うこと: verify の記録と品質の証拠を集め、独立品質レビューを受ける

## 2026-12-22T03:33:42+00:00
- 状態: 訂正
- 行ったこと: 独立品質レビュー（2b0249b8、opus）は ready_with_conditions。critical と major はなく、Core の振る舞いは変わっていない。欠陥の写し A〜C を検出し、D（書込みの操作の --help だけをテキストの層へ書く）は検出しなかった（F2。前の版からの試験の欠け）。利用者の決定で、Gate B の完了条件の文を代わりの確認に合わせて改め、TASK-029 を done にした。Gate B の認定（--step 5）の結果は 2026-12-21 の項目のとおりで、WRITE-021 のほかに失敗はない
- 次に行うこと: main への統合の後の CI で、Coreの適合試験と、Coreの単体試験と拡張機能の適合試験の両方が通ることを確かめる。F2 は P4 で残件として書く
