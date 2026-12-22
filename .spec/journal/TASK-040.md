# TASK-040 経過の記録

## 2026-12-22T08:59:18+00:00
- 状態: 進行中
- 行ったこと: c9ee75f38 で実装した（ci.yml、test_repo_wiring.py、REQ-013 の tests は implementer、AGENTS.md は司令塔）。検収で、(1) main（47fbdfd00）へのマージコミットを手元の worktree に作り、手順のシェルを pull_request の形で動かした。(2) 純粋核の bitz.cliargs に bitz.cli の import を入れた。(3) bitz-sdd の unit の層に失敗する試験を入れた。(4) mutation-probe: 使い捨てのクローンの ci.yml を、計画の (a)〜(j) の12通りに崩して test_repo_wiring.py を実行した（d は || true と pipefail なしの2通り、f は PR の2番目の親と push の HEAD の2通り）
- 検証と結果: (1) 終了コード0、2つの検査の基準版は 47fbdfd00abe（1番目の親）、約5秒。(2) 終了コード1。純粋核の違反と循環を報告し、BranchCoverageCheck も実行した。(3) 終了コード1。BranchCoverageCheck は実行しなかった。(4) 12通りともすべて失敗し、正本は25件 OK。tests/tools の全件は OK
- 再開の条件: 独立の検分を受け、PR の CI のログで基準版を確かめる

## 2026-12-22T09:39:44+00:00
- 状態: 進行中
- 行ったこと: 独立の検分（12d56e145）は PASS（重大0件、中0件、軽微3件）。軽微の L1（集約のジョブを無条件に通す変更を試験が見つけない）と L2（CI の起動の種類の変更を試験が見つけない）を 299dfa8e で直し、L3（控えを作れないときに原因の ::error:: が出ない）は必ず失敗の側に倒れるので残した。PR #538 の CI（実行 51023593521、ジョブ core-unit 157529492553、対象 5579acc1）のログを読んだ
- 検証と結果: チェックアウトは「Merge 5579acc1… into 47fbdfd0…」のマージコミット e232a861。手順は「起動の種類: pull_request、基準版: HEAD^1（47fbdfd00abe57823d8609002f7661a6747500b0）」と書き、1番目の親（main の先頭）と一致した。ArchCheck は違反0件、警告0件（基準版 47fbdfd00abe）。データの採取は340件と17件が OK。BranchCoverageCheck は変えた行に分岐なし（基準版 47fbdfd00abe）。手順は約4秒、ジョブは4分25秒。core-unit と「Coreの単体試験」は成功し、ほかのジョブも、PR では実行しない Gate A 認定を除いてすべて成功した。L1 と L2 の直しは、ci.yml を5通りに崩した写しがすべて失敗することで確かめた
- 再開の条件: 品質レビューを記録し、利用者の判断で done にする。main への push の基準版は TASK-041 で確かめる
