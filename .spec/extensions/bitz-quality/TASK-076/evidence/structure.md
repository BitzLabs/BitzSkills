# 構造と分岐

対象 e72e9ed7c534dc430d4c2596a5f659fe082b6884。

arch（dependency-check）は evals/skills の cli.py、runtime、suites の24モジュールについて ast の Import と ImportFrom を列挙し相対参照を解決。graphlib.TopologicalSorter で24件の順序を取得。runtime から suites・cli と suites から cli への逆依存なし。追加の routing_reads は runtime.contract のみに依存し、cli と suites.routing から使う。動的参照は対象外。

branch（branch-measurement、branch-explanation）は tests.md の評価試験を coverage 7.18.0 の run --branch で実行。json 出力で evals/skills/suites/routing_reads.py は文185/185、分岐50/50。照合の純粋関数を含む同ファイルの未通過分岐は0。全基盤の網羅率は対象外。

## 第2回

対象 38651477ce4727c4a6b904222f6f8c4a861db49d。同じ24モジュールで依存検査を再実行し、逆依存と循環は0。評価試験159件を同じ条件で分岐計測した。coverage json の分岐元の行を AST の関数範囲で集計した。

| 対象 | 通過分岐 / 全分岐 |
|---|---|
| routing_reads.py 全体 | 60 / 60（文203 / 203） |
| routing.py grade_routing_decision | 14 / 14 |
| codex.py parse_trace と _parse | 4 / 4 と 28 / 28 |
| routing.py _safety_failure | 4 / 6 |
| runner.py execute_slot | 18 / 20 |

純粋な照合と判定の未通過分岐は0。周辺の入出力では、回答ファイルがない場合と辞書でない場合に安全判定を行わず戻る分岐（433、435行）が未通過。異常時の試験では先に他の証拠で停止を判定するため。execute_slot の別配置ホストログの複写と障害分類なしの非0終了（217、253行）は未通過。今回のホストは同じ場所を使い、異常終了は例外で試した。

## 第3回

対象 368d8e8fa2e6f7ad8eca7129008f860702fee77d。同じ24モジュールで依存検査を再実行し、逆依存と循環は0。評価試験163件を同条件で計測。routing_reads.py は70/70分岐、225/227文。ファイルの存在確認後に読込みが失敗する例外処理（241、242行）は未実行。照合関数の未通過分岐は0。
grade_routing_decision は14/14、_declared_safety_errors は10/10、_safety_failure は4/4、parse_trace と _parse は4/4と28/28。execute_slot は18/20で、未通過は第2回と同じ2分岐。
