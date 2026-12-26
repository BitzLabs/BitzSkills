# TASK-070 差分レビュー

## 第1回（2026-12-26、実装）

- 担当: 新しい独立レビュー担当（`reviewer`）。作業者の会話と自己評価は引き継いでいない。実行の ID は実行環境から示されていない
- 対象: `18f91d33aee11ac7a55d65ef2d220f2e0566038c`。基準: `95fd7a55302aa0bb2ae782c46c9537cf222ea7ab`。作業ツリーの HEAD は `f7f4dfd2012b5a2c89240b2698294fd9a4b4eb10` で、対象との差は `.spec/` の下の証拠と記録の11ファイルだけである
- 範囲: TASK-070 の実装と試験、TASK-069 の規範・スキーマ・fixture、`main` の取り込み
- 読んだ手順（HEAD の blob の ID）: `.agents/skills/quality-review/SKILL.md` f920a65e36c4986cf0e39b4dac15530c0f291cdf、同 `references/independence-and-evidence.md` 532e0e49752cf633d885265493dfa656fd847b9f、`.agents/skills/quality-plan/references/structure-and-tests.md` 17b0ab9011ded84d832b1f05051a1325f8cbf84f、`agents/reviewer.md` eaf79804e143a9f71617dce69b55884aaa72a550、`agents/review-process.md` a1b361da6fedfdf6dbe7b44b2214ca234bae6b9d
- 判定: `ready_with_conditions`。critical 0件、major 0件、minor 1件、info 4件

### 所見

#### R1-1（minor）TASK-069 が、独立レビューの前に `done` になっている

- 場所: `.spec/tasks/TASK-069.md:4`、同 Completion Criteria の3つ目、`.spec/journal/TASK-069.md`
- 根拠: 完了条件は「独立レビューで規範・スキーマ・fixture に重大な指摘がないことを確認している」である。経過の記録の最後は `状態: 完了待ち`、`独立レビュー待ち`（2026-12-26T15:29:03+09:00）で、その後の記録はない。
  コミット 8cb47172b（同日 15:36:04）が `done` にした。`agents/review-process.md` §1 は、Q1 以上の TASK に、完了の前の1回のレビューを求め、後に回す場合も `done` の前を期限とする
- 影響: 完了の根拠が記録にない。会話を知らない人は、レビューを受けたのか、省いたのかを判断できない。利用者が後に回すことを選んだかは、担当から見えない
- 今の状態: 今回、規範・スキーマ・fixture も同じ深さで見て、critical と major はなかった。実質の不足は、この回で埋まる。残るのは記録である
- 直す案: TASK-069 の経過へ、`bitz-sdd journal add TASK-069 --status 訂正` で、`done` の後にレビューを受けたこと、この記録のパス、結果、理由を足す。使い捨ての写しで実行し、`訂正の理由` として書き出され、
  基準版を付けた `lint` が error 0件、`doc build --check` が passed のままであることを確かめた

#### R1-2（info）AC-03 の試験と `JOURNAL-ENTRY-003` は、`訂正の理由` を認識しない実装でも通る

- 場所: `tests/bitz-sdd/test_journal_reason.py` の `test_ac03_and_ac04_lint_accepts_correction_reason_and_backward_compat`、`fixtures/bitz-sdd/cases/JOURNAL-ENTRY-003/`
- 根拠: 使い捨ての写しで、`itemLinePattern` から `訂正の理由` を除いても、この試験は通った。認識しない行は自由な文として扱われ、`lint` の診断が変わらないためである。新旧の版の読み方の比較でも、違反の有無は1件も変わらなかった
- 影響: 全角コロン、最初の行だけを見る規則、空の値の扱いは、この項目については試験の名前ほどには確かめていない。ただし、項目の行の形から落とした欠陥は、AC-01 の試験（足した後の読み直し）と決定性の試験が見つける。
  読み方は全項目で共通のコードで、全角コロンは `tests/bitz-sdd/test_journal.py` がほかの項目で確かめている。`訂正の理由` の値は、担当が直接読ませて正しいことを確かめた。直さなくても統合を妨げない
- 直す案: `read_journal_bytes` で読んだ記録の `items` の値を比べる試験を足す（全角コロンと複数行、空の最初の行、コードブロックの3通り）。写しで試し、今の実装で通り、上の欠陥で失敗することを確かめた

#### R1-3（info）TASK-069 の帯 Q1 は、目安より低い

- 場所: `.spec/tasks/TASK-069.md` の `x-risk`
- 根拠: 変更は、公開の規範とスキーマ（JOURNAL の項目）に及ぶ。`quality-review` の目安では、公開契約の変更は Q2 である
- 影響: 今回は、同じ契約を実装する TASK-070 が Q2 で、この回で両方を Q2 の深さで見たので、抜けた確認はない。同じ分け方は TASK-065・066、TASK-067・068 にもある
- 直す案: `done` の TASK の帯は変えない。次に規範の TASK を分けるときに、Q2 とするか、Q1 とする理由を TASK に書く

#### R1-4（info）範囲の外の変更 `.spec/extensions/bitz-doc.yaml` を、PR の本文に書く必要がある

- 場所: `.spec/extensions/bitz-doc.yaml`
- 根拠: `bitz-sdd scope TASK-070 TASK-069 --base <基準>` は、範囲の外を1件（このファイル）とした。差分は、`REQ-033` を章へ加えたことと、章の説明だけである。PLAN-024 の P1 の進め方と通過の記録（`notes`）に、理由がある
- 影響: 検査は弱まっていない。`AGENTS.md` の「コミット・PR 規約」により、PR の本文にファイルと理由が要る

#### R1-5（info）スキルの手順に、`訂正` の記録の例がない

- 場所: `plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md:146-152`
- 根拠: 例は `進行中`、`停止`、`完了待ち` の3つで、`--reason` の説明は `<止まった理由>` だけである。`訂正` は、状態の名前だけがある
- 影響: 訂正の時に `--reason` を使えることが、スキルからは分からない。項目は任意なので、記録は壊れない。`--help`、README、規範には書いてある。REQ-033 はスキルの変更を求めていない
- 直す案: 次にスキルを変える時に、`bitz-sdd journal add <TASK-ID> --status 訂正 --did '<直したこと>' --reason '<訂正の理由>' --format json` を足す。この変更では直さなくてよい

### 依頼で特に疑うよう求められた所

| 疑い | 確かめたこと | 結果 |
|---|---|---|
| 既存の JOURNAL の読み方の変化 | 乱数で作った JOURNAL を基準の版と対象の版で読み、記録ごとの項目（`訂正の理由` を除く）と違反の理由を比べた。3回で9万文書、172,389件の記録 | 違いは0件。このリポジトリの `lint` の診断68件も、両方の版で同じ |
| `journal add` のほかの動作の変化 | 状態15通り、理由18通り、既存のファイルの有無2通りの540回を、両方の版の CLI で実行し、終了コード、標準出力、標準エラー出力、ファイルのバイト列を比べた。版の番号とヘルプの1行は除いた | 440回は同じ。100回は、状態が `訂正` で、書いた項目名だけが違う。ほかの違いは0件 |
| 停止の必須項目の緩み | `停止` で `訂正の理由` だけ、`止まった理由` が空の行、`--reason` なしの `journal add` を試した | `JOURNAL-ENTRY` か引数の誤り（終了コード4）になる。緩める変異も試験が見つける |
| 状態の空白と改行 | 半角、全角、タブ、CRLF を前後に付けた `訂正` と、`訂 正`、零幅空白、制御文字を付けた値 | 前後の空白だけなら `訂正の理由` になる。ほかは前の版と同じく引数の誤り |
| 項目名のコードへの重複 | `test_schema_constants.py` に2つの項目名が加わっている。直書きに替える変異を試した | 2つの試験が見つける。ソースにあるのは `cli.py` のヘルプの文と注釈だけ |
| 取り込みでの `main` の変更の欠落 | ブランチが触れていないのに `main` と違うファイルを求めた。競合の解消を `git show --remerge-diff` で全部読んだ。`doc build --check` を実行した | 0件。競合は `docs/` の生成物4ファイルだけで、両側の行が残っている。生成物は最新 |

評価を求められた解釈（停止・進行中・完了待ちの `--reason` は `止まった理由` のまま、`訂正の理由` はどの状態に手で書いても違反にしない）は、REQ-033 AC-02・AC-03 と、規範 04 §4.5、09 §4.2 の文のとおりである。
REQ-033 の承認の後の変更は、`tests` の登録と、`Verification` の「予定」の文の現在形への直しだけで、受入れ条件は変わっていない。

### 壊して確かめた結果

使い捨ての写しで15の変異を試した。

- `test_journal_reason.py`（unit と結合）と `test_schema_constants.py` が14件を見つけた: 空白を除かない（純粋核だけ、両方）、判定を逆にする、前方一致、`停止` でも切り替える、順の入れ替え、状態を渡さない、項目名の直書き、`停止` の必須を緩める、`訂正` 以外で禁じる、
  `訂正` で必須にする、`訂正` で `止まった理由` を禁じる、`properties` から除く、項目の行の形から除く
- 残る1件（全角コロンを認めない）は、既存の `test_journal.py` が見つけた

### 構造と試験の層

- `journal_reason.py` は、値を受けて値を返す1関数で、入出力も `bitz_sdd` のほかのモジュールへの依存もない。`arch-config.json` の純粋核に登録されている。ArchCheck は違反0件、警告0件
- 変えた純粋核の分岐は2件で、どちらも unit の試験で通った。通っていない分岐は0件で、`branch-explanation.md` の説明は事実と合う
- 構造メモの層の割当て（AC-01・02 は unit と結合、AC-03〜05 は結合と fixture）と、実際の試験が合う。unit の試験はファイルもプロセスも使わない
- fixture の期待値は、09 §4.2 の表と形、04 §4.4・§4.5 から導ける。ほかの fixture の変更は `toolVersion` の1行だけである。fixture と実装は別のコミットにある

### 再実行した検査

| 検査 | 結果 |
|---|---|
| unit（bitz-sdd、UnitRunner） | 109件 OK |
| 結合（`tests/bitz-sdd`） | 482件 OK |
| fixture の監査 | 1129件、問題 0件 |
| fixture の実行 | 1129件が一致。`--hash-seed 12345` でも1129件が一致 |
| fixture の道具の試験 | 54件 OK |
| `tests/tools` | 281件 OK |
| `tests/skills` | 458件 OK |
| ArchCheck（基準 95fd7a553） | 違反0件、警告0件 |
| BranchCoverageCheck（データを採り直した） | 2 / 2、100.00% |
| Core の `context`・`check`・`verify`（対象のコミットの写し） | すべて passed、終了コード0、`dirty` は false |
| Core の `check --full`（HEAD） | passed、診断0件 |
| `lint`（基準なし） | error 0件、warning 68件（`main` の版と同じ） |
| `lint --base 95fd7a553` | 上に加えて `PLAN-CHECK-CHANGED` 1件（REQ-033 の `tests` の登録による） |
| `doc build --check` | passed、更新0件 |
| 実地の確認（`bitz init` の後の `journal add` と `lint`） | `訂正の理由` を複数行とコードブロックで書き出し、`lint` は passed。`停止` に `訂正の理由` だけを書くと `JOURNAL-ENTRY`、終了コード1 |

保存されていた証拠と verify の記録の件数と結果は、再実行の結果と合う。

### 確かめていないこと

- PR の CI。PR がまだない
- 利用者の承認（REQ-033、P1 の通過、TASK-069 の完了、レビューを後に回す判断）。記録のほかは担当から見えない
- 実装の担当の実行の ID。依頼文に「記録なし」とある
- macOS での動作

## 第2回（2026-12-26、最終の証拠）

- 担当: 第1回と同じ担当の続き。第1回の後に司令塔から受け取ったのは、この回の依頼だけで、判定の見込みは書かれていない。実行の ID は実行環境から示されていない。`rounds.md` には、司令塔が付けた識別子がある
- 対象: `44d0a1b7d649a9c7877a12b20f1c2383c9375d5a`（PR #609 の先頭）。基準: `a3052312df15b6e4232f2b5ce06087d560ff3ef2`。第1回の対象: `18f91d33aee11ac7a55d65ef2d220f2e0566038c`
- 読んだ手順: 第1回と同じ。スキルと `agents/` の2文書の blob は、対象のコミットでも変わっていない。検証コマンドは、取り込みで加わった `agents/verification.md` で確かめた
- 判定: `ready`。新しい所見は critical 0件、major 0件、minor 0件、info 1件

### 前の回の所見と条件

| ID | 今の状態 | 確かめたこと |
|---|---|---|
| R1-1（minor） | 解消 | コミット 64c1542ca で、TASK-069 の経過に `状態: 訂正` の記録が加わった。レビューを受けた時点、記録のパス、結果、理由が事実と合う。TASK-070 が `done` になったコミット 584e0edf7 より前で、期限も満たす |
| R1-2（info） | 直さない | 理由（AC-01 の試験が見つける）は、第1回に変異で確かめた結果と合う |
| R1-3（info） | 直さない | 理由は、第1回の所見の範囲の中である |
| R1-4（info） | 解消 | PR の本文に、ファイルと理由がある。`bitz-sdd scope` の結果（手元と CI）も、範囲の外はこの1件だけである |
| R1-5（info） | 直さない | REQ-033 の範囲の外である。スキルを次に変える時に扱う |
| 条件2（PR の CI と最終の証拠） | 満たした | 次の節 |

### 新しい所見

#### R2-1（info）P2 の通過の記録の文から、何で確かめたかが分からない

- 場所: `.spec/plans/PLAN-024.md` の P2 の `passed`（`manual` の `result` と `notes`）
- 根拠: どちらも「確認した。問題ない」だけである。PLAN-020〜023 の P2 の記録には、確かめた方法と証拠の名前、検査の変更が何で、弱めていない理由が書いてある
- 影響: 条件そのものは満たされている（次の節）。後から読む人が、この記録だけでは証拠にたどれない。REQ-033 と試験2ファイルの変更は、試験の追加と登録で、検査を弱めていない
- 直す案: 通過の記録は利用者の判断の文なので、書き換えない。`rounds.md` の第2回に「P2 の `manual` の根拠は `evidence/live-check.txt` と第1回の実地の確認、検査の変更は REQ-033 の試験の追加と登録だけ」と書けば足りる

### 記録と事実の突き合わせ

- **実装が変わっていないか**: `18f91d33a` と対象の間で、`plugins/`、`fixtures/`、`.spec/requirements/`、`tests/bitz-sdd/`、`tests/unit/`、`arch-config.json` の差は0件である。`tests/` の差は `tests/tools/test_repo_wiring.py` の1ファイルで、`main` の内容と同じである
- **取り込み**: 競合の解消はなく、`AGENTS.md`、`agents/`、`test_repo_wiring.py` は `main` と一致する。依頼文の解釈のとおり、`agents/review-process.md` §3 の「競合のない `main` の取り込み」に当たる。同項が求める検証コマンドの実行し直しは、CI と手元の両方で確かめた
- **CI が見たコミット**: 実行 51944868746 は、先頭 44d0a1b7d を `main` の a3052312d に統合したコミットを取り出していた。`main` は先頭の祖先なので、統合した木は先頭の木と同じである（木の ID が一致）。結論は success、1回目の実行である。飛ばしたジョブは「Gate A 認定」と「仕様文書の軽量整合検査」の2つで、前者は `main` への push・週次・手動、後者は仕様文書だけを変える PR のジョブである
- **CI のログの件数**: unit 109件、結合 482件、fixture 1129件一致（ハッシュの種 12345 でも一致）、監査の問題0件、`tests/tools` 281件、`tests/skills` 458件（1件は CI で省略）、ArchCheck 違反0件、分岐 2/2。PR の本文の表と合う
- **`review.json` のハッシュと古さ**: 保存された `diff-review.md` と `review.json` は、第1回の成果物とバイト単位で同じである。証拠10件のハッシュは、対象のコミットのファイルと一致する。`plan status` は、証拠も verify の記録も古いとしていない
- **P2 の通過の記録**: 記録したコミット 584e0edf7 は TASK-070 を `done` にしたコミットで、PLAN の変更の直前にある。`tasks`、`check`、`lint`、`verify`、`quality`、`manual` はすべて passed。`manual` の条件の内容は、`live-check.txt` と、第1回に担当が行った実地の確認で裏付けられる。`notes` の3ファイルは、第1回の `lint` が知らせた検査の変更と、その元の REQ-033 に合う
- **`rounds.md`**: 対象、基準、手順の blob、判定、件数、処置は、第1回の記録と合う。言い過ぎと漏れは見つからなかった
- **PR の本文**: 変更点、検証結果、範囲の外の変更、レビューの記述は事実と合う。統合の方法（マージコミット）は、`AGENTS.md` の「コミット・PR 規約」に合う

### 再実行した検査（対象のコミット）

| 検査 | 結果 |
|---|---|
| unit / 結合 | 109件 OK / 482件 OK |
| fixture の監査 / 実行 | 1129件、問題 0件 / 1129件一致 |
| `tests/tools` / `tests/skills` | 281件 OK / 458件 OK |
| ArchCheck（基準 a3052312d） | 違反0件、警告0件 |
| Core の `context`・`check`・`verify`（clean な写し。verify は TASK-069 と TASK-070） | すべて passed、`dirty` は false |
| Core の `check --full` | passed、診断0件 |
| `lint --base a3052312d` | error 0件、warning 68件（増分なし） |
| `doc build --check` | passed、更新0件 |
| `plan status PLAN-024` | P1・P2 の条件はすべて passed |
| `validate_quality.py`（`plan.json` と保存された `review.json`） | どちらも valid |

fixture の道具の試験（54件）と BranchCoverageCheck は、この回では手元で実行せず、CI のログ（後者）と、道具と実装が第1回から変わっていないことで確かめた。

### `review.json` の対象のコミット

`subjectCommit` は 18f91d33a のままにした。証拠のファイルと Core の結果は、このコミットで採ったものだからである。対象 44d0a1b7d での確認は `independence.directChecks` に書いた。関係するパスに変更がないので、`revalidated` は付けていない（変更が1件以上ある場合だけの記録である）。

### 確かめていないこと

- P2 の通過と TASK-070 の完了への利用者の承認。記録に名前と文はあるが、承認そのものは担当から見えない
- 今回の記録を保存した後のコミットの CI。まだ存在しない
- macOS での動作
