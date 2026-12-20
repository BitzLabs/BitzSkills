# TASK-012 独立再検分

対象は `855d0b774e7a3c9bfe754344af84e90cd5ed6cbe`。判定は **CONDITIONAL_PASS（ready_with_conditions）**。今回の改訂に重大な指摘はない。残る条件は、利用者が先送りを認めた AC-04 の試験補強1件である。

## 指摘と条件

軽微1件。tests/skills/test_repo_skills.py:127 の検査は1行ごとの部分文字列照合で、誤った導入先を見落とす形がある。実際の案内2行で検出は0件。メモリ上で SDD の参照を main にした場合と Core の版を main にした場合は各1件を検出した。同じ誤った SDD の行について、取得元を example/project に変える、行末コメントに正しいコミットを書く、install の後でバックスラッシュ改行する、の3通りでは各0件だった。導入は実行していない。

現在の AGENTS.md:214–215 の URL、タグ、コミット、subdirectory は固定の記録どおりである。PLAN-003.md:86 と提案48 §7 に基づき、次に複製を更新する TASK の担当者がこの3通りを検出する試験に改める。先送りの承認は記録済みで、改修は未実施である。

## 対象と差分

実装実行は `codex-resume-411097371`、レビュー実行の識別子は `codex-review-task012-855d0b774-r1`。実装の非公開履歴を受け取っていない。旧レビューは前回の指摘を特定するために読み、結論は要件、差分、当該 HEAD の実測から決めた。

- `git log --name-status b4ff289a..855d0b774` で9コミットを照合した。1aa8274a1 は旧レビューの反映、1b027ba50 と abcf4a37f は先送り承認の記録と PLAN への移動、50ef29d93 は利用者判断による TASK の done 化。5cea625cf、225d18559、eb176ed12 の3件は TASK-013 の JOURNAL。TASK-012 の案内改訂と、並行する PLAN・JOURNAL の更新をコミット単位で区別した。前回対象と HEAD で REQ、提案48、固定の記録、配置試験の内容は同じ。
- `git diff eb176ed12..855d0b774` は4ファイル、91行追加・8行削除。411097371 が AGENTS.md、CLAUDE.md、.codex/instructions.md を改め、855d0b774 が TASK-012 の verify 観測1件を追加した。すべて TASK-012 の frontmatter の changes 内にある。重点区間の `git diff --check` は終了0。
- TASK-012 は REQ-006:AC-04 を addresses、TASK-011 を requires とし、PLAN-003 の P2、Q2、状態 done。REQ-006 は approved。AC-04 は導入コマンドを記載した場合の版を規定する。AGENTS.md:189–220 の更新手順、対象外4項目、担当、承認、導入主体、版確認を提案48 §4・§7 と照合した。登録試験で見落とし得る行の存在と取得先の正しさは、実際の2行でも確かめた。
- AGENTS.md:225–230 は評価と実操作の試行の作業場所、そこに作業場所を生成する実行器の出力先をリポジトリ外に限り、外部書き込みに利用者の明示承認を求める。提案48 §6 の分岐と一致する。.spec/journal/TASK-013.md:18–19 の WSL での観察は、3 CLI ともリポジトリ直下7、通常の子7、入れ子の Git 作業場所では親のスキル0。CLAUDE.md:19 と .codex/instructions.md:21 の版、列挙方法、件数はこの記録と一致する。記録が示すのは一覧への出現までである。
- 品質計画は proposed、Q2。3 CLI の共通作業規則が変わる運用上の影響が最大である。取得元、外部書き込みの承認、委譲順序を維持している。実行時コード、依存、永続データ、性能経路に重点区間の差分はない。計画の必須証拠 requirements、verify-record、diff-review と Q2 の quality-plan の取得先・実バイトの SHA-256 は review.json に記録した。

## 再実行と一次結果

開始時の `git status --porcelain` は空。ルートで bitz 1.1.0 と bitz-sdd 0.12.0 を使用した。Core の全 JSON、終了コード、標準エラー、標準出力の SHA-256 は review.json の coreResults にある。

| コマンド | 実際の結果 |
|---|---|
| `python3 -B tests/skills/test_repo_skills.py -v` | 7件、OK、終了0。固定コミットからファイル集合とバイト列を照合し、相対シンボリックリンクのリンク先、3起点からの相対参照、pin の構造、導入行の正例・誤版を検査した |
| `bitz context TASK-012 --purpose interpret --format json` | passed、終了0、complete=true、診断0。contextDigest は sha256:24f9ba4fece3f52f356fdb10932832954d15698da01a2d640aaf8f7d32d1a170 |
| `bitz check TASK-012 --format json` および `--base eb176ed12` 付き | 両方 passed_with_warnings、終了0。SPEC-WORKSPACE-UNKNOWN-001 が各1件。対象は Git 管理外のディレクトリ .spec/.transactions。両方 dirty=false |
| `bitz verify TASK-012 --format json` | passed、終了0、dirty=false、診断0。REQ-006:AC-04、root::skills、7件 OK。verify の contextDigest は sha256:2ccec17e6ba475cfeeb72c10a9b2eba9369fba62f39cf84b710ed0641371fec5 |
| `python3 -B plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-012/plan.json` | valid、終了0 |
| `bitz-sdd plan status PLAN-003 --format json`（元の作業ツリー） | 終了0。P2 の tasks、check、lint、verify は passed。旧レビューを参照する quality は stale、manual 3件は unknown |

verify の既存記録は verify-411097371ad25f900561920a6e20e64ec4f25276.json。ファイル名・subjectCommit・rawResult.revision.commit が一致し、role=current_gate、dirty=false、TASK-012 の AC-04 が passed、終了0。411097371 から HEAD までの変更はこの記録の追加だけである。現 HEAD で再実行した verify の対象、binding、digest も一致した。登録済みの試験本文と cwd・argv を読み、uv はオフライン、同期なしで既設環境を使用した。

## 確認の範囲

3 CLI の起動・モデルによるスキル実行、外部への導入は再実行していない。観察との照合には TASK-013 の JOURNAL を使用した。配置試験は CLI のスキル認識そのものを検査しない。人による P2 の manual の判断は別途残る。

## 成果物の検証

現行の validate_quality.py で review は valid、errors は空、終了0。同じ HEAD の独立したローカル複製へ2ファイルを正規の相対パスで配置し、bitz-sdd plan status PLAN-003 を実行した。P2 の tasks、check、lint、verify、quality はすべて passed、manual 3件は unknown、終了0。証拠4件は参照先の実バイトの SHA-256 と一致した。元の作業ツリーでは旧レビューが残る。
