# 構造と分岐

対象 e72e9ed7c534dc430d4c2596a5f659fe082b6884。

arch（dependency-check）は evals/skills の cli.py、runtime、suites の24モジュールについて ast の Import と ImportFrom を列挙し相対参照を解決。graphlib.TopologicalSorter で24件の順序を取得。runtime から suites・cli と suites から cli への逆依存なし。追加の routing_reads は runtime.contract のみに依存し、cli と suites.routing から使う。動的参照は対象外。

branch（branch-measurement、branch-explanation）は tests.md の評価試験を coverage 7.18.0 の run --branch で実行。json 出力で evals/skills/suites/routing_reads.py は文185/185、分岐50/50。照合の純粋関数を含む同ファイルの未通過分岐は0。全基盤の網羅率は対象外。
