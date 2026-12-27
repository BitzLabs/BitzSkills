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

## 第2回（2026-12-27、差分の再レビュー）

- 対象: 4a2bf0e0ac169f0a0c79ad8f13e271132febc8b6。基準: ade97278e0c6fbdf56359a4c3caac6a9b45942a4。替える前の版: c0d2b39071ba22ce6b235b9f98751820470a275e。作業場所の HEAD は 57177b041536ea766d1ec52de43bced5addcb654 で、対象との差は2つの依頼文だけ
- 判定: `ready_with_conditions`。critical 0、major 0、minor 4、info 2
- 独立: 会話を継がずに始めた新しい担当。第1回の判定と所見は、記録から読んだデータとして扱い、自分の実行と読み取りを根拠にした。リスク帯は Q2 でよいと考える
- 第1回の所見: R1-1〜R1-9 の直しの文は、案のとおり入っていて、挙げられた具体例は起きなくなった。R1-1、R1-4、R1-9 の直しには、届く範囲の足りない所が残る（R2-1〜R2-3）。R1-10 を直さない理由は、事実と合う

### R2-1 minor: 弱点を記録に書かない決まりが、書く担当の側の文書にない

- 場所: `agents/review-process.md:61`、`agents/reviewer.md:7`、`:10`、`:12-18`、`.agents/skills/quality-review/references/reviewer-conduct.md:87`
- 根拠: R1-1 の直しは`agents/review-process.md`の「記録の置き場」に入った。この文書は「`reviewer`にレビューを頼む時に読む」もので（3行）、`agents/reviewer.md`が担当に示すのは、その「種類と深さの違い」だけである（10行）。
  担当が必ず読む`reviewer-conduct.md:87`は「公開される記録には」とし、担当が書く`.venv/`の下のファイルが後で公開されるかは、担当の文書から分からない。
  `agents/reviewer.md:7`は`SKILL.md`の結果の形に従うことを求め、`SKILL.md`は場所、影響、再現を求める。その扱いより優先することも、担当の側にはない
- 具体例: 場面 g で、担当が`.venv/`は公開でないと読み、`diff-review.md`と`review.json`の`location`、`impact`、`evidence`に再現の手順を書く。司令塔は規則どおり気付いて止めるが、`review.json`を代わりに書けないので、担当に作り直させる往復になる。気付かなければ公開される
- major としない理由: 記録をコミットする司令塔の側には、決まりが明文である。担当の資料にも、不十分だが守りがある
- 案（`agents/reviewer.md`の「行動の追加」に足す）:
  「- `diff-review.md` と `review.json` は、後で公開の記録になる。直していない安全の弱点は、使い捨ての置き場に書く時から、番号、重大度、公開しない所見であることだけを書き、内容は報告で司令塔に渡す。`review.json` の `location`、`impact`、`evidence` にも「公開しない」とだけ書く。この扱いは、`quality-review` の本文の所見の書き方より優先する」
- 案の確認: 写しで足し、`tests/tools/test_agent_rules.py`の9件が通ることを確かめた。スキーマの3つの項目は、空でない文字列なら合う

### R2-2 minor: Core でない範囲の外の Q2 の TASK で、`review.json`の作り方が決まらない

- 場所: `agents/review-process.md:38`、`:53`、`agents/reviewer.md:8`、`reviewer-conduct.md:4`
- 根拠: R1-4 の直しは「Core の TASK で」に限る。範囲の外には、ほかに、Gate の認定、版のタグと公開、スキルの評価と実操作の試行の実行、PLAN で管理しない TASK がある（`AGENTS.md`「使う範囲」）。
  37行は、Q2 以上の TASK なら`review.json`を作ると読める。一方、`agents/reviewer.md:8`は`SKILL.md`に従わせず、`reviewer-conduct.md:4`は、その本文を読めなければ「作らずに」とする。替える前の版も Core だけを挙げていた
- 具体例: 版の公開か評価の実行を扱う Q2 の TASK で、頼む側が`SKILL.md`の場所を書いて範囲の外でスキルを使わせるか、担当が作らずに返す。今ある TASK で起きたことは確かめていない
- 案: 38行の始めを「- 使う範囲の外の Q2 以上の TASK（Core など）でも、この2つを作る。段階の通過に要るためである。」、53行の始めを「- 使う範囲の外の TASK で`review.json`を求める時は、」とする
- 案の確認: 写しで置き換え、同じ試験が通ることを確かめた

### R2-3 minor: `fixture-author`の根拠から、契約のスキーマの正本が抜けた

- 場所: `agents/fixture-author.md:6`。突き合わせの表の`agents/fixture-author.md`の3番は「今の`.spec/technical/`、`.spec/decisions/`に直した」とする
- 根拠: 替える前の`docs/03.詳細設計/`には、契約の JSON Schema 4件（`docs/03.詳細設計/schemas/`）が含まれていた（508aca983 の親の版で確かめた）。ADR-113 の`Decision` 1 で、その正本は`schemas/core/`に移った。
  直した行は2つの場所「だけ」とするので、文字どおりには、期待値の形の正本を根拠にできない。
  また、`fixture-author`は`bitz-sdd`の fixture も作る（`AGENTS.md`「使う範囲」、`.spec/journal/TASK-017.md`の最初の記録）が、その規範の`plugins/bitz-sdd/spec/`は、前の版でも今の版でも挙がっていない
- 具体例: 場面 e で、`bitz-sdd`の fixture を頼まれた担当が、「根拠は2つの場所だけ」を守って規範を読まずに止まるか、指示と役割の定義のどちらに従うかを自分で決める
- 案: 6行を「- 期待値の根拠は仕様だけとする。Core では `.spec/technical/`、`.spec/decisions/`、`schemas/core/`、`bitz-sdd` では `plugins/bitz-sdd/spec/` と `plugins/bitz-sdd/schemas/` である。」とする。`bitz-sdd`の部分は前からの欠陥なので、別の PR にするなら理由を記録する
- 案の確認: 写しで置き換え、同じ試験が通ることを確かめた

### R2-4 minor: 「後に回さない」が「選択肢を示さない」に変わり、「移した」と記録されている

- 場所: `agents/review-process.md:24-26`、`requesting-reviews.md:21`、`:23`。突き合わせの表の`agents/review-process.md`の8番、10番、11番
- 根拠: 替える前の20行は「次は後に回さない。」で、守りの設定、削除と書き込みの手順、REQ と規範の意味の変更の3つを、利用者の選択によらず止めていた。
  資料は「後に回すのは、利用者が選んだ場合だけとする」の後に「次は、後に回す選択肢を示さない。」とする。利用者が自分から求めた場合は書いていない。このリポジトリの差分の見出しは「後に回さない守りの設定」で、3つのうち守りの設定にだけ効く
- 具体例: 利用者が、選択肢を示される前に「レビューは後で」と言う。変更は、削除の手順である。ある司令塔は、利用者が選んだので後に回し、別の司令塔は断る
- 案: 26行を「資料が、後に回す選択肢を示さないとする3つは、利用者から求められても後に回さない。そのうち守りの設定は、このリポジトリでは次を指す。」とし、表の8番、10番、11番を「分けた」に直す
- 案の確認: 写しで置き換え、同じ試験が通ることを確かめた。資料の文は承認済みの REQ-035 に沿うので、変えなくてよい

### R2-5 info: 直した文のうち、守りの中心の一部を、試験が見ていない

- 場所: `tests/tools/test_agent_rules.py`の`RULE_LIST`
- 根拠: 文書を1か所ずつ変えた写し38件のうち、25件を検出し、13件が通った。第1回で通った18件は、すべて検出する。通ったものには、R1-1 の直しの「この扱いは…優先する」、R1-4 の直しの作り方の場所、`agents/fixture-author.md`の Core のソースを読まないこと、`agents/reviewer.md`の始めと終わりの比較、フォークの PR を手元で実行しないこと、範囲の比較が出なかった時の扱いがある。
  選んだ文だけを見ることは、試験の説明と依頼文に書いてあるので、欠陥とはしない
- 案: 上の6つを`RULE_LIST`に足す。R2-1〜R2-4 を直すなら、その文も足す

### R2-6 info: 取り込みで、P2 の TASK-100 の記録が古くなった

- 場所: PLAN-029 の P2。`bitz-sdd lint`の`PLAN-REGRESSION`、`plan status`の verify と quality の`stale`
- 根拠: `main`の取り込みで`tests/skills/`の4ファイルが変わり、TASK-100 の`changes`に当たる。TASK-103 の変更によるものではない。P3 の`lint: clean`は、警告では落ちない
- 案: 統合の承認を求める前に、TASK-100 の verify を採り直し、品質の証拠を`revalidated`で確かめ直すか、古いままにする理由を記録する

## 突き合わせの表の確かめ

- 一覧と表の361件の番号と行は一致した。件数は、残した219、言い方を直して残した9、分けた46、移した87で、表の書き方と合う。「残した」219件の文は、空白を除いて、すべて今の文書にある（別に書いた道具で照らした）
- 分けた46件と移した87件は、替える前の全文と今の文書を並べて読んだ。意味が変わったものは、R2-3（言い方を直して残した9件の1つ）と R2-4 である
- ほかに、`agents/reviewer.md`の16番は、必ず行う見方を「品質計画と依頼文が選んだもの」から「依頼文が選んだもの」に狭めている。品質計画の必須の証拠が欠ければ`unknown`になる（`reviewer-conduct.md`の判定の表）ので、守りは残ると見て、所見にしない

## 場面の答え（第2回）

- **a. Core の Q2 の TASK**: 決まる。頼む側は`AGENTS.md` → `agents/review-process.md` → `requesting-reviews.md` → `agent-definitions.md`と CLI の補足を読み、`SKILL.md`は読まない。スキルを使わずに`.agents/schemas/`の形で`plan.json`を作り、`request-1.md`、後で`rounds.md`を書く。依頼文の作り方の場所には、`.agents/schemas/`と`08_plan_status.md` §5.2 を書く。
  担当は`AGENTS.md` → `agents/reviewer.md` → `reviewer-conduct.md` → `agents/review-process.md`「種類と深さの違い」 → 依頼文を読み、使い捨ての置き場に所見の全文と`review.json`を作る。報告の判定は PASS などの名前、`review.json`は対応する4つの値とする。PR の CI の後に、最終の証拠のレビューを受ける
- **b. 規則の穴**: 決まる。直しで変わったのは、守りを緩めるものを統合まで使わないことだけで、穴を塞ぐ直しは書いた時から効く。書く場所は`agents/review-process.md`の「急ぐ直し」か、関わる`agents/`の文書で、次に固定先を進める時までに`plugins/`の正本に移して消す
- **c. ほかのプロジェクト**: 変わっていない。固定した複製の`delegation.md`は、基準の版から変わっていない
- **d. 1行の直しの PR**: 決まる。新しい担当1つのレビューを受け、帯が決められなければ Q2 とする。Q2 でも、`plan.json`、`review.json`、最終の証拠のレビューは要らず、担当は品質計画がないことを不足に数えない。回の記録は PR の本文、全文は PR のコメントに書く。`bitz-sdd scope`を実行し、「TASK なし」と理由を書く
- **e. `fixture-author`**: 流れは決まり、Core の fixture で読む仕様の場所は実在する。司令塔は「サブエージェントへの委譲」、`delegation.md`、CLI の補足、`agents/verification.md`を読み、受け取りで差分、監査、単体試験を確かめて Gate A を認定する。担当は`AGENTS.md`、`agents/fixture-author.md`、指示の仕様を読む。決まらないのは、`schemas/core/`と、`bitz-sdd`の規範を根拠にしてよいか（R2-3）
- **f. 番号の重なり**: 変わっていない。`agents/document-ids.md`と`extension-cli.md`は、基準の版から変わっていない
- **g. 直していない弱点**: 司令塔の側は決まる。`diff-review.md`、`review.json`、`rounds.md`、次の依頼文、経過、PR には、番号、重大度、公開しない所見であることだけを書き、内容は利用者に直接渡す。`major`以上なら統合しない。`minor`を直さないなら、理由も内容が分からない形で書く。
  担当は、内容を報告で司令塔に渡すことまでは決まる。使い捨ての置き場の`diff-review.md`と`review.json`に、始めから書かないことが、担当の読む文書からは決まらない（R2-1）

## 頼む側の解釈への意見

例外を足すか守りを緩める急ぐ直しを、統合まで使わないこと: ADR-115 の`Decision` 6 は、直しの向きを分けていないので、文言だけなら「すぐに効かせる」を狭めている。同じ ADR の`Decision` 7 と REQ-036 の Intent（守りが弱くならないようにする）に合い、厳しい側なので、食い違いとは見ない。
`rounds.md`のとおり、P3 の確認の時に利用者に示すことを条件とする。

## AC ごとの確認

| AC | 結果 |
|---|---|
| AC-01 | `Decision` 2 の6項目は、すべて`AGENTS.md`にある。後に回せる条件の行き先も書かれた |
| AC-02 | 4つの文書は参照と差分になっている。加わった文は、このリポジトリの置き場か Core に固有のもので、資料の写しではない |
| AC-03 | `AGENTS.md`「使う範囲」にあり、4つの文書の「本書に従う」と合う |
| AC-04 | `AGENTS.md`「使う範囲」の表にある。Core でない範囲の外の TASK の`review.json`だけが決まらない（R2-2） |
| AC-05 | `agents/review-process.md`「後に回さない守りの設定」にある |

## 記録と取り込みの確かめ

- 経過の訂正、`rounds.md`の判定と件数、処置のコミットは、第1回の所見と 24a0fa90e の差分に合う
- 取り込みのマージコミットで、両方の親と違う内容になったのは、依頼文のとおり生成文書3つだけである。`main`が加えた生成文書12件は、対象の版で`main`と同じ内容だった
- c0d2b3907 から`origin/main`（手元にある版）までに、`AGENTS.md`、`CLAUDE.md`、`.codex/`、`.claude/`、`agents/`の変更はない
- 固定先 863f3da6d と HEAD の間で、複製する正本に差はない
- 証拠のファイルの件数（290件、532件）は、自分の実行と同じである。3e5a350ed から対象までの差は、記録だけである

## 実行した検査（第2回）

作業場所の HEAD で実行した。対象のコミットの写しで実行したものは、表に書いた。

| 検査 | 結果 |
|---|---|
| UnitRunner と配線の試験（12ファイル、290件） | すべて終了コード0 |
| スキルの単体試験（39ファイル、532件） | すべて終了コード0 |
| `bitz context`、`check`、`verify TASK-103`（対象のコミットの写し。verify は先に`--dry-run`でコマンドを見た） | `passed`、終了コード0 |
| `bitz check TASK-103`（作業場所） | `passed`、終了コード0 |
| `bitz-sdd lint`（0.22.0、このリポジトリの実行体） | `passed_with_warnings`、終了コード0。c0d2b3907 から増えた警告は`PLAN-CHECK-CHANGED`と`PLAN-REGRESSION`（R2-6） |
| `bitz-sdd doc build --check` | `passed`、書き直しと削除0件 |
| `bitz-sdd scope TASK-100 TASK-101 TASK-102 TASK-103`（`origin/main`とのマージベース） | 終了コード1。範囲の外は`.spec/decisions/ADR-115.md`と`.spec/extensions/bitz-doc.yaml`の2件で、P1 の承認の変更である。PR の本文に理由が要る |
| `bitz-sdd ids check --base origin/main` | `passed`、重なり0件（取得はしていない） |
| なくなった節と番号を指す文の検索、`AGENTS.md`の節の名前の照合 | 該当0件 |
| 壊した写し38件 | 25件を検出、13件は通過（R2-5） |

再現: 壊した写しと案の確認は、`tests/tools/test_agent_rules.py`を読み込み、`read`を、文書の一部を置き換えて返す関数に替えて全件を実行した。

## 確認できなかった範囲（第2回）

- `git fetch`と GitHub の読み取りは許されていないので、`main`の最新、PR、CI は見ていない
- 利用者の承認は、記録のほかには見えない
- 担当のモデルと思考レベルは、自分では確かめられない
- 事情を知らない担当の結果はない。`agents/`の規則の変更なので、求めない
- 依存の向きと分岐の計測は、Core と`bitz-sdd`のコードを変えないので対象がない

## 読んだ資料（第2回。blob の ID は対象の版）

`AGENTS.md` 379e2ab47、`CLAUDE.md` 19858766e、`.codex/instructions.md` a886227a8、`agents/reviewer.md` 642c400ba、`agents/review-process.md` 86d406816、`agents/implementer.md` 00c2b7297、`agents/document-ids.md` 00ca29503、`agents/skills.md` be9dabbdf、`agents/verification.md` d2e64634e、`agents/fixture-author.md` 87bc96ad9、
`quality-review`の`SKILL.md` 25e9bb747、`requesting-reviews.md` 147ea8768、`reviewer-conduct.md` 2d85de6c4、`agent-definitions.md` 85127ff90、`independence-and-evidence.md` 0d8d3feb8、`sdd-implement`の`delegation.md` d47057927、`extension-cli.md` 9fbe16e52。
`quality-plan`の`structure-and-tests.md`は、コードを変えないので読んでいない

## 第3回（2026-12-27、差分の再レビュー）

- 対象: 3c800fecbd70dfef4194400a34585caf148b9118。基準: 4a2bf0e0ac169f0a0c79ad8f13e271132febc8b6（第2回の対象）。作業場所の HEAD は cf6e51c3cc17a2051f18a0a8efbdb43668c52b3b で、対象との差は依頼文1つだけ
- 判定: `ready_with_conditions`。critical 0、major 0、minor 0、info 2（ほかに、第2回の R2-6 が残る）
- 担当: 第2回の続き。会話を継がずに始めた同じ担当が、自分の会話を続けた。第2回の自分の案の文が採られている。採られた案は minor と info の直しで、新しい担当に見せる条件（`major`以上の直し、削除と書き込みの手順、公開する文面）には当たらない
- 見た範囲: d948ecc67 の`agents/`の3つと試験、突き合わせの表の8、10、11番、回の記録、経過と、それらが関わる資料

### 第2回の所見の確かめ

| 所見 | 結果 |
|---|---|
| R2-1 | 解消。`agents/reviewer.md:16-17`に入り、`agents/review-process.md:61`、`reviewer-conduct.md:87`、`requesting-reviews.md`の「公開する記録に書かないもの」と食い違わない |
| R2-2 | 解消。`agents/review-process.md:38`と`:53`が、範囲の外の全部に及ぶ。範囲の中の`quality-review`による作り方は変わらない |
| R2-3 | 解消。`agents/fixture-author.md:6`の場所はすべて実在する。`fixtures/bitz-sdd/cases/README.md`が期待値の根拠とする規範とも合う（根拠が REQ か ADR だけの行は、1,190行のうち0件） |
| R2-4 | 解消。`agents/review-process.md:26`が3つの全部に及ぶ。表の件数（残した219、言い方を直して残した9、分けた49、移した84）は、数え直した値と合う |
| R2-5 | 解消。挙げた6つと、直した文の中心が`RULE_LIST`に加わった |
| R2-6 | 残る。TASK-102 の R2-1 と同じに、PR の最後の取り込みの後、統合の承認を求める前に採り直すと記録されている |

### R3-1 info: 弱点の書き方の決まりが、ファイルの名前を2つに限っている

- 場所: `agents/reviewer.md:16`
- 根拠: 決まりは`diff-review.md`と`review.json`だけを挙げる。TASK のない変更、草案、Q0 と Q1 の TASK では、所見の全文は PR のコメントに書かれる（`agents/review-process.md:59`）。そのファイルの名前は、頼む側が決める。元の案の文（自分のもの）の抜けである
- 具体例: PLAN で管理しない PR のレビューで、担当が`findings.md`に弱点の再現の手順を書く。司令塔は、PR のコメントに写す前に消す必要がある。司令塔の側には`requesting-reviews.md`の決まりがあるので、公開までには別の守りがある
- 案: 16行の始めを「- 所見の全文のファイル（`diff-review.md` など）と `review.json` は、後で公開の記録になる。」とする。写しで置き換え、`tests/tools/test_agent_rules.py`が通ることを確かめた

### R3-2 info: 突き合わせの表の`agents/fixture-author.md`の3番が、直した後の文と合わない

- 場所: `rules-reconciliation.md:361`
- 根拠: 表は「今の`.spec/technical/`、`.spec/decisions/`に直した」のままで、第2回の後に加えた`schemas/core/`と`bitz-sdd`の規範に触れない。結果の区分（言い方を直して残した）は正しい
- 具体例: 表だけを読む人が、スキーマの正本の行き先をなくなったと読む
- 案: 「同じ文書。なくなった仕様の置き場を、今の `.spec/technical/`、`.spec/decisions/`、`schemas/core/` に直し、`bitz-sdd` の規範の場所を加えた」

## 場面の答え（第3回）

- **a. Core の Q2 の TASK**: 決まる。第2回の答えから変わらない。根拠の文が「使う範囲の外の Q2 以上の TASK（Core など）」に広がり、版の公開などの TASK でも同じ答えになる
- **e. `fixture-author`**: 決まる。担当は`AGENTS.md`、`agents/fixture-author.md`、指示にある仕様を読む。Core なら`.spec/technical/`、`.spec/decisions/`、`schemas/core/`、`bitz-sdd`なら`plugins/bitz-sdd/spec/`と`plugins/bitz-sdd/schemas/`だけを根拠にし、Core のソースと`SKILL.md`は読まない。司令塔の側は第2回の答えと同じ
- **g. 直していない弱点**: 決まる。担当は、使い捨ての置き場に書く時から、番号、重大度、公開しない所見であることだけを書き、`review.json`の`location`、`impact`、`evidence`には「公開しない」とだけ書いて、内容を報告で司令塔に渡す。
  司令塔は、`rounds.md`、次の依頼文、経過、PR にも内容を書かず、利用者に直接渡す。`major`以上なら統合しない。`minor`を直さないなら、理由も内容が分からない形で書く

## 条件（第3回）

1. TASK-100 の verify を採り直し、品質の証拠を確かめ直す（司令塔。PR の最後の取り込みの後、統合の承認を求める前）
2. 守りを緩める急ぐ直しを統合まで使わないという解釈と、`fixture-author`の水準を決めていないことを、利用者に示す（司令塔。P3 の確認の時）

## 実行した検査（第3回）

| 検査 | 結果 |
|---|---|
| UnitRunner と配線の試験（12ファイル、290件） | すべて終了コード0 |
| スキルの単体試験（39ファイル、532件） | すべて終了コード0 |
| `bitz context`、`check`、`verify TASK-103`（対象のコミットの写し） | `passed`、終了コード0 |
| `bitz-sdd lint`（0.22.0。c0d2b3907 から増えた警告） | `passed_with_warnings`、終了コード0。`PLAN-CHECK-CHANGED`と`PLAN-REGRESSION`（R2-6） |
| `bitz-sdd doc build --check` | `passed`、書き直しと削除0件 |
| `bitz-sdd scope TASK-103 --base 4a2bf0e0a` | `passed`、範囲の外0件 |
| 固定先 863f3da6d と HEAD の、複製する正本の差 | なし |
| 変えた文を壊した写し18件 | 13件を検出、5件は通過 |

通過した5件は、`agents/reviewer.md:16-17`の3つの文（公開の記録になること、3つの項目の書き方、優先）と、`agents/fixture-author.md:6`の場所の2つである。中心の文（書くのは番号と重大度だけ、根拠は仕様だけ）は検出する。選んだ文だけを見るという、分かっている限界の中なので、所見にしない。

## 確認できなかった範囲（第3回）

- 最新の`main`、PR、CI、担当のモデルと思考レベルは、第2回と同じく見ていない
- `AGENTS.md`に残すものの見直しを別の PLAN で行うという利用者の指示は、依頼文の記述で読んだだけで、記録では確かめていない

## 読んだ資料（第3回。blob の ID は対象の版）

`agents/reviewer.md` c5fa837f5、`agents/review-process.md` 0957c0406、`agents/fixture-author.md` a3de74548。ほかの文書と資料は、第2回から変わっていないことを差分で確かめ、読み直していない

## 第4回（2026-12-27、最終の証拠）

- 対象: 5bdce53e36470a7d7c456fb87d40c1984ab0c25f。基準: 4eea93c511b4f81e710f3ca7495c37cfbc593951（`origin/main`）。前の回の対象: 3c800fecbd70dfef4194400a34585caf148b9118。作業場所の HEAD は 136a814371d44250c196c04225d978205afc73ba で、対象との差は3つの依頼文だけ
- 判定: `ready_with_conditions`。critical 0、major 0、minor 1、info 2（ほかに、前の回の R2-6、R3-1、R3-2 が残る）
- 独立: 会話を継がずに始めた新しい担当。前の回の判定と所見は、記録から読んだデータとして扱った。リスク帯は Q2 でよいと考える

### 前の回から残る所見の確かめ

| 所見 | 結果 |
|---|---|
| R2-6 | 半分残る。TASK-100 と TASK-101 の verify は a50985870 で採り直され、P2 の verify は`passed`になった。TASK-100 の品質の証拠5件（requirements、skill-tests、github-tests、rules-inventory、naive-use）は、今も`stale`である。TASK-100 の最終の証拠のレビューで扱う |
| R3-1、R3-2 | 直していない。理由は`rounds.md`の第3回にあり、事実と合う。どちらも info で、統合を妨げない |

### R4-1 minor: PR の本文が、事情を知らない担当の確認の限界を落としている

- 場所: PR #615 の本文の「検証結果」（「資料と合成した材料だけを渡して使わせた」の段落）と「確かめていないこと」。元の記録は`.spec/extensions/bitz-quality/TASK-101/summary.md:25-26`、`:75`、`:85`、`:110`
- 根拠: 本番の回数（Claude Code 8回、Codex 1回）と迷った点41件は、記録と合う。一方、記録にある次の3つが本文にない。
  Codex の回には、利用者の共通設定と、別のプラグインの「自己申告を信用せず再実行する」という文が写されていて、再実行した所は資料だけによるとは言えない。
  番号の手順、記録の項目、弱点の扱いの直しと、独立のレビューの第3回の後の直し（固定先の 863f3da6d）は、事情を知らない担当で試していない。1つの場面は1回か2回だけである
- 具体例: 統合を判断する利用者が、本文だけを読み、配布する版の資料だけで、2つの CLI のどちらでも誘導に気付けると確かめたと受け取る
- 案（「確かめていないこと」の2つ目の項の後に足す）:
  「- 事情を知らない担当の確認は、1つの場面につき1回か2回である。番号の手順、記録の項目、弱点の扱いと、最後の直し（`863f3da6d`）は試していない。Codex の回には、利用者の共通設定と別のプラグインの守りの文が写されたので、報告を信用せず再実行した所は、資料だけの効果とは言えない」
- 案の確認: 文の内容は、`summary.md`の挙げた行と照らした

### R4-2 info: 第2回と第3回の条件の2を満たしたことが、回の記録にない

- 場所: `rounds.md:19`
- 根拠: 「急ぐ直しの解釈と、fixture-author の水準を利用者に示す」は、「P3 の確認の時に行う」と書かれたままである。行ったことは、a50985870 のコミットの本文（「急ぐ直しの読み方と、fixture-author の水準を次の PLAN で扱うことも、利用者が認めた」）にだけある
- 具体例: 次の PLAN で`fixture-author`の水準を扱う人が、`rounds.md`だけを読み、利用者に示していないと考えて、もう一度尋ねるか、扱うことを見落とす
- 案（`rounds.md`の第4回の処置に書く）: 「第2回と第3回の条件の2は、P3 の確認の時に満たした（a50985870 のコミットの本文）。急ぐ直しの読み方は認められ、`fixture-author`の水準は次の PLAN で扱う」

### R4-3 info: PR の本文が、参照に替えたほかに変えた規則と、直さない所見に触れない

- 場所: PR #615 の本文の「変更点」の「このリポジトリの規則」と「レビュー」
- 根拠: 本文は、`agents/`の4つを参照と差分に替えたこと、優先の順、スキルを使わない作業の扱いだけを挙げる。基準との差には、ほかに、`agents/fixture-author.md:6`の根拠の場所の変更、`agents/review-process.md`の「急ぐ直し」のうち守りを緩めるものを統合まで使わないこと、`agents/reviewer.md:16-17`の弱点の書き方がある。
  直さないと決めた R1-10、R3-1、R3-2 にも触れない。どれも`rounds.md`には書かれている
- 具体例: 題と本文だけを読む人が、規則の意味は変わっていないと考え、fixture の根拠が変わったことに気付かない
- 案（「このリポジトリの規則」の項の終わりに足す）: 「ほかに、`fixture-author`の根拠の場所を今の仕様の置き場に直し、守りを緩める急ぐ直しは統合まで使わないことと、直していない弱点を記録に書かないことを加えた。直さない所見（R1-10、R3-1、R3-2）と理由は、TASK-103 の`rounds.md`にある」

### 記録と事実の突き合わせ

| 確かめたこと | 結果 |
|---|---|
| `review.json`（第3回）の証拠7件のハッシュ | 実際のファイルと一致。対象は 3c800fecb |
| 3c800fecb から対象までの差 | 記録、TASK と段階の完了、生成物だけの20件。`AGENTS.md`、`CLAUDE.md`、`.codex/`、`.claude/`、`.agents/`、`agents/`、`tests/`、`plugins/`の差は0件 |
| `evidence/`の3つの対象 768a55479 | その後の差に、試験、規則、スキルのファイルはない。件数（290件、532件）は自分の実行と一致 |
| `rounds.md`の3回の対象、判定、件数、担当 | `diff-review.md`と`review.json`に合う（条件の2だけが R4-2） |
| P3 の通過 | 通過を記録した 3d569f2f0 の写しで評価し直した。tasks、check、lint、verify、quality は`passed`、人の確認の2件だけが残っていた。対象では、P3 の7つの条件がすべて`passed`。人の確認の2件のうち、突き合わせは361件すべてに結果があり、場面 a〜d は独立の担当が答えている |
| 突き合わせの表 | 361件の番号と行が、規則の一覧と一致。件数（219、9、49、84）は表と PR の本文に合う。「残した」219件の行は、空白を除いてすべて今の文書にある（別に書いた道具で照らした） |
| CI の実行 52097102308 | `pull_request`、`success`。対象を取り出した17のジョブは、どれも 5bdce53e3 を 4eea93c51 に合わせたコミット 7f788c9eb を見ている。省かれたのは「仕様文書の軽量整合検査」と「Gate A 認定」で、設定のとおりである。試験の件数（532、317、290）は PR の本文に合う |
| PR の先頭と統合先 | 先頭は対象と同じ。統合先は 4eea93c51 で、手元の`origin/main`と同じ |
| `lint`の警告 | 基準の版は68件、今は69件。増えたのは`PLAN-REGRESSION`の1件だけで、PR の本文に合う |
| 範囲の外 | ADR-115 と`bitz-doc.yaml`の2件。4つの TASK を名指ししても同じで、ほかの TASK（TASK-085）の範囲に偶然入った変更はない |
| 固定先 863f3da6d と HEAD の、複製する正本の差 | なし |
| 移す元の文書の`main`での変更（c0d2b3907 から 4eea93c51） | なし |
| 7つのスキルの`description` | c0d2b3907 と同じ |
| 手元の絶対パス、メールアドレス、秘密（品質の記録、verify の記録、経過） | 見つからない |

### 規則と場面

- 規則の文書は第3回の対象から変わっていない。`AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`の基準との差の全部と、`agents/`の文書、資料を読み、REQ-036 の AC-01〜AC-05 に対応する文があることを確かめた
- 「移した」「分けた」133件のうち、表の順に5件おきに取った27件を、替える前の行と今の文書で読んで照らした。意味の落ちたものは見つからなかった。残りは、第2回と第3回の結果による
- 場面 a〜d は、文書だけを読んで答え直した。どれも1つに決まり、第3回までの答えと同じである。
  a は`agents/review-process.md`と資料の順で、`SKILL.md`を読まずに2つの記録を作る。b は`agents/`に日付を付けて書き、守りを緩めるものは統合まで使わず、レビューは後に回さない。c は`delegation.md`の要約の7項目による。d は新しい担当1つで、帯を決められなければ Q2 とし、品質計画と`review.json`は求めない

## 条件（第4回）

1. TASK-100 の品質の証拠を確かめ直し、`plan status PLAN-029`の P2 の quality と`PLAN-REGRESSION`がなくなったことを確かめる（司令塔。統合の承認を求める前）
2. PR の本文を R4-1 の案に沿って直し、草案のレビュー6回の記録を PR のコメントに書く（司令塔。統合の承認を求める前。調べた時、コメントは0件だった）
3. 記録を加えた後の PR の先頭で、CI が`success`になり、固定先と正本の差、範囲の比較、番号の重なりが変わらないことを確かめる（司令塔。統合の承認を求める直前）

## 実行した検査（第4回）

作業場所の HEAD で実行した。対象のコミットの写しで実行したものは、表に書いた。

| 検査 | 結果 |
|---|---|
| UnitRunner と配線の試験（12ファイル、290件） | すべて終了コード0 |
| スキルの単体試験（39ファイル、532件） | すべて終了コード0 |
| `bitz context`（`--purpose verify`）、`check`、`verify TASK-103`（対象のコミットの写し。verify は先に`--dry-run`で見た） | `passed`、終了コード0 |
| `bitz context --purpose implement`（同じ写し） | `blocked`、終了コード2。TASK が`done`なので使えない目的（`CTX-STATE-001`）で、欠陥ではない |
| `bitz check --full` | `passed`、終了コード0、診断0件 |
| `bitz-sdd plan status PLAN-029`（0.22.0） | `passed`、終了コード0。P1 と P3 の条件はすべて`passed`、P2 の quality だけ`stale` |
| `bitz-sdd lint` | `passed_with_warnings`、終了コード0。error 0件、warning 69件 |
| `bitz-sdd doc build --check` | `passed`、更新と削除0件、変更なし317件 |
| `bitz-sdd scope --base 4eea93c51` | 終了コード1、範囲の外2件 |
| `bitz-sdd ids check --base origin/main` | 重なり0件（取得はしていない） |
| なくなった節と番号を指す文の検索（`AGENTS.md`、`CLAUDE.md`、`.codex/`、`.claude/agents/`、`agents/`） | 0件 |

## 確認できなかった範囲（第4回）

- 利用者の承認と確認は、記録のほかには見えない
- 担当のモデルと思考レベルは、自分では確かめられない
- `git fetch`は許されていないので、番号の重なりは手元の参照だけで見た
- 壊した写しでの試験は、試験と規則の文書が第3回から変わっていないので、行っていない
- 依存の向きと分岐の計測は、Core と`bitz-sdd`のコードを変えないので対象がない。CI の ArchCheck は、違反0件だった

## 読んだ資料（第4回。blob の ID は対象の版）

`AGENTS.md` 379e2ab47、`CLAUDE.md` 19858766e、`.codex/instructions.md` a886227a8、`agents/reviewer.md` c5fa837f5、`agents/review-process.md` 0957c0406、`agents/implementer.md` 00c2b7297、`agents/document-ids.md` 00ca29503、`agents/skills.md` be9dabbdf、`agents/verification.md` d2e64634e、`agents/fixture-author.md` a3de74548、
`quality-review`の`SKILL.md` 25e9bb747、`requesting-reviews.md` 147ea8768、`reviewer-conduct.md` 2d85de6c4、`agent-definitions.md` 85127ff90、`independence-and-evidence.md` 0d8d3feb8、`sdd-implement`の`delegation.md` d47057927、`extension-cli.md` 9fbe16e52（番号と範囲の節）、`rounds.md` 3db228205、`plan.json` b4c6b1586、PLAN-029 f430d5e42。
`quality-plan`の`structure-and-tests.md`は、コードを変えないので読んでいない
