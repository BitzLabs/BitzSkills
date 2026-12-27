# TASK-103 独立レビューの所見

## 第1回（2026-12-27、実装）

- 対象: ade97278e0c6fbdf56359a4c3caac6a9b45942a4。基準: 442eaec8a5d5ccad5c7967ef427f4346235510d0。作業場所の HEAD は 67479733abc476739c7459ba9bca216892dfa7fa で、対象との差は2つの依頼文だけ
- 判定: `not_ready`。critical 0、major 1、minor 8、info 1
- 独立: 会話を継がずに始めた新しい担当。リスク帯は Q2 でよいと考える

### R1-1 major: `.spec/`に置く記録が公開されることと、安全の弱点の書き方の優先が消えた

- 場所: `agents/review-process.md:56-61`。突き合わせの表の`agents/review-process.md`の57番（一覧の136行）は「移した」とする
- 根拠: 替える前の136行は「記録は公開される」とし、直していない安全の弱点の書き方が「`review.json`の`findings`の書き方より優先する」と定めた。
  替えた後の`requesting-reviews.md:163`は「**公開する記録に**書かないもの」、`reviewer-conduct.md:87`は「**公開される記録には**番号と重大度だけ」で、どれが公開される記録かを導入先に任せる。
  このリポジトリの差分には、その答えがない。`agents/review-process.md:58`は PR のコメントだけを「公開の書き込み」と呼ぶので、56行の`.spec/`の記録は公開でないと読める。
  `quality-review`の`SKILL.md`は、所見ごとに場所、影響、再現を示すよう求め、資料とスキルの本文は同じ順位（`AGENTS.md:164`）なので、優先も決まらない
- 具体例: Q2 の TASK の担当が、秘密の漏れる経路を見つける。`review.json`と`diff-review.md`に場所と再現の手順を書き、司令塔が記録としてコミットしてプッシュする。公開は元に戻せない
- 案（`agents/review-process.md`の「記録の置き場」の「読んだ資料」の項の前に足す）:
  「- `.spec/`に置く記録も公開される。直していない安全の弱点は、`review.json`の`findings`を含めて、資料の「公開する記録に書かないもの」に従う。この扱いは、`quality-review`の本文の、所見の書き方より優先する。」
- 案の確認: 写しで足し、`tests/tools/test_agent_rules.py`が通ることを確かめた。突き合わせの表の57番も「分けた」に直す

### R1-2 minor: TASK のない Q2 の変更でも、最終の証拠のレビューが要ると読める

- 場所: `agents/review-process.md:41`、`requesting-reviews.md:36`。突き合わせの表の17番は「移した」とする
- 根拠: 替える前の35行は「PR の CI の後（Q2 以上の TASK）」。資料は「統合の直前（Q2 以上）」で、TASK に限らない。差分は時期だけを書く
- 具体例: 場面 d で帯を決められず Q2 とした1行の直しで、CI の後に、中身のない最終の証拠のレビューをもう1回受けることになる。頼む側の解釈は「これまでどおり」なので、答えが2つになる
- 案: 41行を「- 最終の証拠のレビューは、Q2 以上の TASK だけで、PR の CI が終わった後に受ける。」とする。写しで試験が通ることを確かめた

### R1-3 minor: TASK のない Q2 の変更で、担当の資料だけを見ると`unknown`になる

- 場所: `agents/reviewer.md:10`、`reviewer-conduct.md:70`、`:74`
- 根拠: `agents/review-process.md:37`は、TASK のない変更で品質計画を求めない。担当の資料は、Q2 以上の実装のレビューで品質計画を必須とし、なければ`unknown`とする。`agents/reviewer.md`は「`review.json`を作るか」だけを`review-process.md`に任せ、品質計画の要否には触れない
- 具体例: 場面 d で、`review.json`を求められていない担当が10行の参照先を開かず、UNKNOWN を返す。頼む側は品質計画を作らない決まりなので、統合できずに往復する
- 案: 10行の始めを「- `review.json` を作るかと、品質計画がないことを不足に数えるかは、範囲の中か外かによらず、」とする。写しで試験が通ることを確かめた

### R1-4 minor: Core の Q2 の TASK で、`review.json`の作り方の場所に何を書くかが決まらない

- 場所: `agents/review-process.md:38`、`:49-52`、`requesting-reviews.md:125`、`reviewer-conduct.md:4`
- 根拠: 依頼文のひな形は「求めるなら、作り方を書いた quality-review スキルの本文の場所」を書かせる。担当の資料は「読めなければ、作らずに」とする。Core の作業では`SKILL.md`へたどらない（`AGENTS.md:171`）。
  38行は「この2つを作る」と定めるので、優先の順をたどれば「作る」に決まるが、依頼文の項目の埋め方の差分がない
- 具体例: 場面 a で、頼む側が`SKILL.md`の場所を書いて範囲の外の作業にスキルを使わせるか、担当が`SKILL.md`を読まないので`review.json`を作らずに返し、段階を通過できない
- 案（「依頼文の違い」に足す）: 「- Core の TASK で`review.json`を求める時は、作り方の場所に、`SKILL.md`でなく`.agents/schemas/`と`plugins/bitz-sdd/spec/08_plan_status.md` §5.2 を書く。担当は、`SKILL.md`を読まないことを理由に、作るのをやめない。」写しで試験が通ることを確かめた

### R1-5 minor: 後に回せる条件が、`AGENTS.md`から`agents/review-process.md`に任せるものに挙がらない

- 場所: `AGENTS.md:143-144`
- 根拠: 替える前は「独立性、担当の継続・交代、後回しの可否と依頼文の条件も同書に従う」とあった。今は「統合の前に検分を受ける」「例外は…示すものだけ」とだけあり、後回しに触れない。`AGENTS.md`が最も優先するので、「利用者が選べば後に回せる」（資料）と食い違うと読める
- 具体例: 利用者が後回しを選んだ時に、ある司令塔は断り、別の司令塔は資料の条件で受ける。または、後回しを「例外」の1つと読み、守りの設定にも広げる
- 案: 144行の最後を「後に回せる条件、深さ、担当の替え方、依頼文、記録も同書に従う。」とする。写しで試験が通ることを確かめた

### R1-6 minor: 急ぐ直しで守りを緩めても、「書いた時から効く」と読める

- 場所: `agents/review-process.md:65`
- 根拠: 急ぐ直しは資料に優先し、`AGENTS.md:144`は、例外を`review-process.md`が示すものに任せる。守りを強める直しと緩める直しを分けていない。統合の前にレビューを受けることは「後に回さない守りの設定」で決まっているので、緩めた規則そのものは検分される
- 具体例: 急いでいる司令塔が、「急ぐ直し: 1行の直しは再レビューを受けなくてよい」と書き、レビューの前に、その日の別の PR に当てはめる
- 案（65行の後に足す）: 「ただし、例外を足すか守りを緩めるものは、独立のレビューを受けて統合するまで使わない。」ADR-115 の`Decision` 6 の「すぐに効かせる」の読み方にかかわるので、採るかは利用者に確かめるのがよい。写しで試験が通ることを確かめた

### R1-7 minor: 試験が、主な禁止と承認の文を消しても気付かない

- 場所: `tests/tools/test_agent_rules.py:88-140`
- 根拠: 文書を1か所ずつ変えた写しで試験を実行した。試験にある文を消した対照の2件は落ちたが、次の18件は通った。
  `AGENTS.md`: `rm -rf`などの禁止の行、履歴の書換えの禁止を許可に変える、承認済み REQ・TECH の意味の変更の承認、ADR の`accepted`、版のタグと公開、REQ の承認・`done`・`plan pass`は利用者が決める、範囲の外の4つから Gate を消す、`github-*`の「厳しい方」を「緩い方」に、rebase merge、fixture と実装を別のコミットに、`git add -A`。
  `agents/`: 食い違う時の優先、例外の追加、規則の変更で場面を示すこと、`plan.json`と`review.json`を作ること、担当が書いてよい場所、`implementer`の`fixtures/`の禁止、番号の確認の実行体。
  REQ-036 の AC-01 は、ADR-115 の`Decision` 2 に挙げたもの（始めが「禁止と事前確認」）を持つことを求め、TASK-103 の完了条件は「主な文を抜くか逆にした写しで失敗する」である。依頼文の限界は、言い換えと足された例外だけを挙げ、選んだ文のほかは見ないことを書いていない。
  今の文書には、上の文がすべてある（残した222件が今の文書に同じ文であることを、別に書いた道具で確かめた）
- 具体例: 後の PR の競合の解決で`rm -rf`などの禁止の行が落ちても、REQ-036 の verify は`passed`のままになる
- 案: 少なくとも「禁止」4項目、「事前確認」6項目、`plan pass`の行、範囲の外の4つ、`github-*`の「厳しい方に従う」、PR の統合の方法、`implementer`の`fixtures/`の禁止を`RULE_LIST`に足す。試験の始めの説明に、選んだ文だけを見ることを書く。案は自分で実装していない

### R1-8 minor: 「消した規則はない」「例を2つ省いた」は、記録として言い過ぎである

- 場所: `rules-reconciliation.md:10`、`:14`、`.spec/journal/TASK-103.md:6`
- 根拠: 一覧の361件の番号と行、件数（222、6、44、89）、「残した」222件が今の文書に同じ文であることは、道具で照らして一致した。分けた44件と移した89件は、読んで照らした。
  そのうち R1-1（57番）と R1-2（17番）は意味が落ちている。ほかに、`AGENTS.md`の59番は後回しの可否が落ちた（R1-5）。書かれた2つのほかに省いた例もある（6番の`pragma`と`noqa`）
- 具体例: 次に固定先を進める人が、この表を信じて、失われた規則を探さない
- 案: R1-1、R1-2、R1-5 を直した後に3行の結果を改め、14行を「意味が落ちて、独立のレビューの第1回で見つかり戻したもの: 17番、57番、`AGENTS.md`の59番」に触れる文にする。経過の記録は、次の記録で訂正する

### R1-9 minor: `fixture-author`が根拠にする仕様のパスが、今はない（前からの欠陥）

- 場所: `agents/fixture-author.md:6`（19行の`04_適合fixture仕様.md`、`agents/verification.md:64`の`05_診断レジストリ.md`も同じ）
- 根拠: `docs/03.詳細設計/`と`docs/02.設計書/`は、対象のコミットにない。2026-12-25 の 508aca983 で消え、契約の本文は`.spec/technical/`（TECH-010、TECH-011、TECH-012 など）、決定は`.spec/decisions/`にある。この TASK の変更で生じたものではないが、同じファイルを変えており、場面 e の「担当は何を読むか」が決まらない
- 具体例: 担当が、許された根拠を1つも見つけられずに止まるか、fixture や Core の動作から期待値を推す
- 案: 6行を「期待値の根拠は仕様（`.spec/technical/`、`.spec/decisions/`）だけとする。」とし、19行と`verification.md:64`を TECH-010・TECH-011、TECH-012 に替える。別の PR にするなら、理由を記録する。案の試験はしていない

### R1-10 info: `fixture-author`の水準がなく、受け取りの手順5に答えがない

- 場所: `delegation.md`「任せる前」と「受け取り」5、`.claude/agents/fixture-author.md`、`.codex/agents/implementer.toml`
- 根拠: 資料は、実装は親と同じ、定型は軽いものとし、fixture の担当の水準を書いていない。Codex の`implementer`は固定のモデルなので、親と違えば、資料のとおり、結果を使うかを利用者に尋ねることになる。どちらも誤った動作にはならない
- 案: `AGENTS.md`の「指示に書くこと…」の項に「`fixture-author`の水準は、実装と同じに扱う」と足すか、直さない理由を書く

## 場面の答え

### a. Core の実装の TASK（Q2）: 読む文書と作るものは決まる。依頼文の1項目が決まらない（R1-4）

- 頼む側: `AGENTS.md`（「レビューの実施」「使う範囲」）→ `agents/review-process.md` → `requesting-reviews.md` → 起動の前に`agent-definitions.md`と、CLI の補足（`CLAUDE.md`か`.codex/instructions.md`）。`SKILL.md`は読まない。
  作るもの: `plan.json`（スキルを使わず、`.agents/schemas/`の形と`08_plan_status.md` §5.2 の項目で、頼む前に）、`request-1.md`、レビューの後に`rounds.md`。担当の成果物を`.spec/extensions/bitz-quality/<TASK-ID>/`に保存する
- 担当: `AGENTS.md` → `agents/reviewer.md` → `reviewer-conduct.md` → `agents/review-process.md`「種類と深さの違い」→ 依頼文と対象。`SKILL.md`は読まない。
  作るもの: `.venv/probe-review-<名前>/`に所見の全文と`review.json`。報告の判定は PASS などの名前、`review.json`は対応する4つの値

### b. 規則の穴を今日から塞ぐ: 決まる（R1-6 の読み方だけが残る）

- `agents/review-process.md`の「急ぐ直し」か、関わる`agents/`の文書に、日付を付けて書く。書いた時から効く。次に固定先を進める時までに、一般の規則を正本（`plugins/`の参照資料）に移し、`agents/`から消す。`.agents/`の複製は直接編集しない
- レビューは後に回せない（「後に回さない守りの設定」に本書が挙がる）。統合の前に、草案として、場面を示したレビューを受ける。利用者にも、後に回す選択肢を示さない

### c. `bitz-sdd`だけを導入したほかのプロジェクト: 決まる

- 任せる側: `sdd-implement`の`SKILL.md` → `execution.md`（リスク帯、構造）→ `delegation.md` → `handoff.md`。`quality-plan`と`quality-review`はないので、品質計画は引渡しの形で人手が作る。用意できなければ、実装を始めない
- 指示の10項目で任せ、変えたファイル、差分、検証、担当の水準を自分で確かめて受け取る。レビューは`delegation.md`の要約の7項目に従い、対象を作っていない別の担当に、会話を継がせずに頼む。頼み方の資料を読んでいないことを、引渡しに残す。重大な所見か必須の証拠の不足があれば進めない

### d. PLAN で管理しない1行の直しの PR: 要否と記録は決まる。Q2 とした場合の2点が決まらない（R1-2、R1-3）

- 例外に当たらないので、統合の前に、新しい担当1つのレビューを受ける。帯は頼む側が仮に決め、理由を依頼文に書く。決められなければ Q2 とする。`quality-plan`の本文は読まず、読んでいないことを書く
- 担当は`agents/reviewer.md`と`reviewer-conduct.md`だけを使い、`review.json`は作らない。品質計画は求めない。回の記録は PR の本文、依頼文と所見の全文は PR のコメントに、`github-pr`の承認の範囲で書く。`bitz-sdd scope`を2回実行し、「TASK なし」と理由を書く。直したら再レビューを受ける
- 決まらない2点: 最終の証拠のレビューが要るか、担当が品質計画のないことを`unknown`にするか

### e. `fixture-author`に頼み、受け取る: 流れは決まる。担当が読む仕様のパスが実在しない（R1-9）

- 司令塔: `AGENTS.md`「サブエージェントへの委譲」→ `delegation.md`の「任せる前」「指示に書くこと」「受け取り」→ CLI の補足（会話を継がせない。スキルを使わないことを指示に書く）→ `agents/verification.md`。受け取りでは、範囲の外の変更、差分と仕様、監査と単体試験を自分で確かめ、Gate A を認定する。その後に独立のレビューを頼む。fixture は Core の実装と別のコミットにする
- 担当: `AGENTS.md` → `agents/fixture-author.md` → 指示にある仕様。行動と報告は`agents/fixture-author.md`による。Core のソースと`SKILL.md`は読まない

### f. `main`に同じ番号の TASK が入った: 決まる

- `AGENTS.md`「文書の番号」→ `agents/document-ids.md` → `extension-cli.md`「文書の番号の確認」。すべてのブランチを取得し、このリポジトリの実行体で`ids check --base origin/main`を実行する。題と経緯で別の文書かを見る
- 別の文書なら、プッシュしたかによらず、`main`を取り込む前に自分の番号を変える。`ids next`で取り直し、ファイルの名前、`id`、H1、参照を直す。JOURNAL は名前と H1 だけを直して1件足す。verify の記録は消して採り直す。`rounds.md`、`diff-review.md`、`request-<回>.md`は中身を変えずに移し、`plan.json`、`review.json`、`evidence/`は消して作り直す。コミット、`check --full`、`doc build`、`ids check`の順で終える。その後に`main`を取り込んだなら、マージコミットで統合する

## 頼む側の解釈への意見

- 計画に載らない Q2 以上の変更で品質計画を求めないこと: 替える前と同じで、`agents/review-process.md:37`に書いてある。担当の側に届かない（R1-3）
- `AGENTS.md`と`agents/`の規則の変更を、場面で確かめること: 替える前の規則（「本書のような規則では」）を`agents/`全体に広げたもので、今回も場面から R1-2〜R1-4、R1-9 が見つかった。弱くはなっていない

## AC ごとの確認

| AC | 結果 |
|---|---|
| AC-01 | `Decision` 2 の6項目は、すべて`AGENTS.md`にある。後回しの扱いだけが曖昧（R1-5）、試験は一部だけ（R1-7） |
| AC-02 | 4つの文書は参照と差分になっている。資料と同じ文はなく、言い換えの重なりも、このリポジトリの値か Core に固有のものに限る |
| AC-03 | `AGENTS.md:164`にある。`agents/`の4つの「本書に従う」とも合う |
| AC-04 | `AGENTS.md:170-179`にある。Core の`review.json`の依頼文だけに差分がない（R1-4） |
| AC-05 | `agents/review-process.md:24-29`に、資料の正本5つ、`.agents/skills/`、`.agents/skills-pin.json`がある |

## 実行した検査

作業場所の HEAD で実行した（対象との差は2つの依頼文だけ）。対象のコミットの写しで実行したものは、表に書いた。

| 検査 | 結果 |
|---|---|
| UnitRunner と配線の試験（12ファイル、290件） | すべて終了コード0 |
| スキルの単体試験（38ファイル、498件） | すべて終了コード0 |
| `bitz context`、`check`、`verify TASK-103`（対象のコミットの写し） | `passed`、終了コード0 |
| `bitz-sdd lint`（0.21.0 と、このリポジトリの 0.22.0） | `passed_with_warnings`、終了コード0。基準の版から増えた警告は`PLAN-CHECK-CHANGED`（加えた試験）1件 |
| `bitz-sdd doc build --check` | `passed`、書き直しと削除0件 |
| `bitz-sdd scope TASK-103 TASK-102 --base 442eaec8a` | `passed`、範囲の外0件 |
| `bitz-sdd ids check --base origin/main` | `passed`、重なり0件（取得はしていない） |
| 突き合わせの表と一覧の照合 | 361件の番号と行が一致。「残した」222件の文は、すべて今の文書にある |
| なくなった節と番号を指す文の検索（`AGENTS.md`、`CLAUDE.md`、`.codex/`、`.claude/agents/`、`.agents/plugins/`、`agents/`）とリンクの解決 | 0件。リンクは試験で解決 |
| 壊した写し | 対照2件を検出、18件は通過（R1-7） |

再現: 壊した写しは、`tests/tools/test_agent_rules.py`を読み込み、`read`を、1つの文書だけ文字列を置き換えて返す関数に替えて、全件を実行した。「残した」の照合は、一覧の行から次の項目の前までを c0d2b3907 の版から取り、空白を除いて今の文書に含まれるかを見た。

## 確認できなかった範囲

- `git fetch`と GitHub の読み取りは許されていないので、`main`の最新、PR、CI は見ていない
- 利用者の承認は、記録のほかには見えない
- 事情を知らない担当の結果はない。`agents/`の規則の変更なので、求めない
- 依存の向きと分岐の計測は、Core と`bitz-sdd`のコードを変えないので対象がない（変えたのは試験の道具だけ）

## 読んだ資料（blob の ID は対象の版）

`AGENTS.md` 4a09f107d、`CLAUDE.md` 19858766e、`.codex/instructions.md` a886227a8、`agents/reviewer.md` f86574876、`agents/review-process.md` 9edaa793b、`agents/implementer.md` 00c2b7297、`agents/document-ids.md` 00ca29503、`agents/skills.md` 9e6a4d488、`agents/verification.md` e4bf5b5d1、`agents/worker.md` c8372126c、`agents/fixture-author.md` 6d0c8686a、
`quality-review`の`SKILL.md` 25e9bb747、`requesting-reviews.md` 147ea8768、`reviewer-conduct.md` 2d85de6c4、`agent-definitions.md` 85127ff90、`independence-and-evidence.md` 0d8d3feb8、`sdd-implement`の`SKILL.md` bceaded5b、`delegation.md` d47057927、`extension-cli.md` 9fbe16e52
