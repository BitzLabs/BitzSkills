# TASK-038 経過の記録

## 2026-12-22T08:01:46+00:00
- 状態: 進行中
- 行ったこと: 079f5f917 で実装した（implementer）。main の全体を except Exception で囲み、共通の write_unexpected_error で traceback を書いて終了コード2を返す。検収で REQ-008 の文に合わない3点（読めないファイルでモジュールの名前が出ない、ast.parse の RecursionError と MemoryError、UTF-8 でない ruff の出力と文字列でない code）を見つけ、同じコミットの中で直した。mutation-probe: tests/tools の写しを .venv/probe-task038/ に置き、(a) 想定外の例外を捕まえない、(b) 捕まえて終了コード0、または1、(c) BaseException を捕まえる、(d) 起きた場所を書かない、(e) 集計の行を書く、の6つの写しで test_arch_check.py と test_branch_coverage_check.py を実行した
- 検証と結果: 崩した写しはすべて失敗した（ArchCheck の試験40件のうち a は失敗1とエラー10、b0、b1、d、e は失敗11、c は失敗3。BranchCoverageCheck の試験48件のうち a は失敗1とエラー12、b0、b1、d、e は失敗13、c は失敗3）。正本は40件と48件が OK。tests/tools の全件は174件 OK。このリポジトリで基準版 HEAD、v1.0.0、解決できない版の3通りを変更の前（47fbdfd00）の道具と比べ、2つの検査とも出力と終了コードが一致した。独立の検分（5ef435c8d）は PASS（軽微あり）
- 再開の条件: 品質レビューを記録し、利用者の判断で done にする。直さなかった残件は TASK-041 で提案44 に書く

## 2026-12-22T08:22:28+00:00
- 状態: 訂正
- 行ったこと: 利用者の判断（2026-12-22）で TASK-038 を done にした
- 再開の条件: TASK-040 で2つの検査を CI に加える
