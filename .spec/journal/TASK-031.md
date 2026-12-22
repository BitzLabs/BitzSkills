# TASK-031 経過の記録

## 2026-12-22T03:36:04+00:00
- 状態: 進行中
- 行ったこと: b499a85d の clean な作業ツリーで、AGENTS.md の表の形で実行した。(1) ArchCheck（--base f1ede5c8）: 循環0件、純粋核の違反0件、警告17件、終了コード0。警告はすべて bitz_sdd で、複雑度13件（うち15を超えるもの9件、最大24の doc_build._apply_or_check_output）と引数の数4件。f1ede5c8 の後に main から取り込んだ変更によるもので、PLAN-004 の変更ではない。bitz の警告は0件。(2) 分岐カバレッジのデータ（coverage 7.18.0、UnitRunner）: unit の層は Core 340件 OK、bitz-sdd 17件 OK。(3) BranchCoverageCheck（--base f1ede5c8、閾値なし）: bitz と bitz_sdd のどちらも、純粋核のモジュールの変えた行に分岐がない（通った0 / 全体0、割合なし）。終了コード0。f1ede5c8 の後に変わった純粋核のモジュールは bitz_sdd の __init__ の版の行だけで、循環の除去で変えた config や cli などは純粋核に入らないため。(4) 割合が出ることの参考として、上限の値の変更の前（--base bae330887~1、063ad673）でも実行した: 全体 72/120、60.00%、終了コード0。bitz は 37/60（cliargs 23/26、frontmatter 6/10、limits 0/10、messages 2/6、textrender 5/6、yamlsafe 1/2）、bitz_sdd は 35/60（graph 0/22、yamlstrict 35/38）。unit の層の試験だけで採った値で、tests/bitz-core と tests/bitz-sdd の試験が通す分岐は数えていない。(5) データを .venv/probe-task031/ と AGENTS.md の表の .venv/coverage/ の2か所で採り、どちらの基準版でも標準出力が一致した。.claude/settings.json は変えていない
- 次に行うこと: verify を記録し、独立品質レビューを受ける

## 2026-12-22T03:44:25+00:00
- 状態: 訂正
- 行ったこと: 独立品質レビュー（1f18e082、opus）は ready、条件なし。記録した件数、割合、終了コードはすべて再実行と一致した。利用者の判断で TASK-031 を done にした。本文の P3 の manual の番号の誤り（2件目）を3件目に直した（F3）
- 次に行うこと: main を取り込み、P3 の変更を PR で統合する
