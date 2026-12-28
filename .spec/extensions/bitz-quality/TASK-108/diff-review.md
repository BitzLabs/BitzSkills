# TASK-108 独立レビューの所見

## 第1回（2026-12-28、実装の一部。導入の定義と README を統合する前まで）

- 対象: 61c4d48b3c121374e587c6472a983ab723d97a0b。基準: 0b2fc389e5ea04f4449e569739f164d782e4736e。作業ツリーの未追跡は、依頼文と`rounds.md`だけ
- 判定: `ready_with_conditions`（この回の範囲だけ）。critical 0、major 0、minor 5、info 5。
  `release-check`と`published-install`は、この回の必須に入らず、まだない。TASK-108 の全体の受入れは判定していない
- 独立: 頼む側と作業者の会話を継がずに始めた新しい担当。リスク帯は Q2 でよいと考える
- 定義の`source`の形（`git-subdir`、`.git`付きの URL、`path`、`ref`）は、`install-trial.txt`で動いた形と同じである。タグは承認されたコミットを指し、導入を確かめたコミットとの`plugins/`の差は0だった。
  README のコマンドは、提案52 §9 で動いた形と一致する。CLI のプラグインの操作と`uv tool install`は、この回では実行していない

### 条件

| 担当 | 内容 | いつまでに |
|---|---|---|
| 頼む側 | R1-1、R1-2、R1-5 の文を直すか、直さない理由を書く | この変更の統合の前 |
| 頼む側 | R1-3、R1-4 の試験を直すか、直さない理由を書く | 次の組合せのタグに定義を進める前 |

直した箇所は、統合の前に検分を受ける。

### R1-1 minor: Codex の「取り除く」を写すと、`bitz-core`を残したまま登録が外れる

- 場所: `README.md` 68〜73行
- 具体例: 63〜64行のとおりに`bitz-core`と`bitz-sdd`を入れた人が、70〜73行の囲みを写して実行すると、`bitz-sdd`だけを外して登録を外す。`bitz-sdd`だけをやめたい人が写しても、同じことが起きる
- 根拠: 囲みには`remove`が`bitz-sdd`の1行しかなく、続けて`marketplace remove`がある。「1つずつ外してから」と文にはあるが、いつ登録を外すかの条件は書かれていない（Claude Code の節にはある）。
  提案52 §6.5 には、Codex で登録だけを外すと、行と写しが残り、次に同じ名前で登録した時に、古いものが有効と示されたとある。CLI で再現はしていない
- 案:

  ```text
  - **取り除く**: 次を、外すプラグインごとに実行します。

    codex plugin remove bitz-sdd@bitzskills

    入れたプラグインをすべて外したら、`codex plugin marketplace remove bitzskills` で登録を外します。先に登録を外すと、プラグインが残ります。
  ```

- 案の確認: コマンドを囲みと文に分けた形で、AC-01、AC-02、AC-08 の肯定の試験4つが通ることを確かめた。最後の1文は、その後に加えたもので、試していない

### R1-2 minor: Antigravity の更新で、取り出した場所の README を見ると、いつも1つ前の版になる

- 場所: `README.md` 85行（「`<タグ>`は、上の「公開の状況」の版に替えます」）、111行（「この README にある、新しい版のコマンド」）
- 具体例: Antigravity の利用者の手元には`~/bitzskills/README.md`がある。それを開いて「公開の状況」を見ると、`skills-v0.1.0`のタグの README には「まだ公開していません」とあり、手順もない。
  次の`skills-v0.1.1`に切り替えた後も、手元の README が示すのは`skills-v0.1.0`で、`bitz-sdd`の導入のコマンドも古いタグを指す
- 根拠: `git show skills-v0.1.0:README.md`で確かめた。README はタグを付けた後の別の変更で進める（ADR-116 の`Decision` 4）ので、どのタグの README も、そのタグより前の版を示す
- 案: 85行の終わりに「版は、[GitHub の README](https://github.com/BitzLabs/BitzSkills#readme)で確かめてください。取り出した場所の`README.md`には、1つ前の版が書かれています。」と足す
- 案の確認: 文は試験にかけていない。次のタグでも1つ前になることは、写しで次のタグを作って確かめた

### R1-3 minor: 次の版に正しく進めても、試験が13件失敗する

- 場所: `tests/skills/test_plugin_distribution.py`の`test_ac01_detects_missing_guides`、`test_ac08_detects_bad_commands`、`test_ac08_with_a_definition`
- 具体例: `skills-v0.1.1`のタグを付け、定義の4つの`ref`と README の4か所を正しく進めると、3つの試験の13件が失敗する。`agents/release.md`の手順6には、試験を直すことが書かれていない。公開する人は、正しい変更が赤くなり、急いで試験を変えることになる
- 根拠: 使い捨ての写しで、`bitz-sdd`を0.22.2 に上げてタグ`skills-v0.1.1`を付け、定義と README を進めて実行した（`Ran 22 tests`、`failures=13`）。原因は、試験に書かれた次の値である
  - 公開の状況の置き換え元の`` `skills-v0.1.0` | ``
  - 「公開していないタグ」として使う`skills-v0.1.1`
  - `test_ac08_with_a_definition`の定義の`skills-v0.1.0`（README は新しいタグを指すので合わない）
- あわせて: `| Codex | 0.177.4 |`も固定なので、確かめた版を直すと`test_ac01_detects_missing_guides`が失敗する（コードを読んで判断した）
- 案: 今の版は`definition_ref(self.files)`から取り、公開していないタグには`skills-v99.0.0`のような、使わない版を使う。`test_ac08_with_a_definition`は、実際の定義を使う。Codex の版は、正規表現で空に置き換える
- 案の確認: Codex の版のほかを直した写しで、`skills-v0.1.0`のままと、`skills-v0.1.1`に進めた後の両方で、22件が通った

### R1-4 minor: 試験が見逃す、悪い定義と悪い手順がある

- 場所: 同じ試験の`GUIDES`、`guide_problems`、`definition_problems`、`INSTALL`、`test_ac01_shown_versions_match_the_published_tag`
- 根拠: README か定義に欠陥を1つ入れ、`test_ac01_root_readme_has_every_guide`、`test_ac01_shown_versions_match_the_published_tag`、`test_ac02_definition`、`test_ac08_install_commands_are_allowed_forms`を実行した。
  対照の4つ（Claude Code の更新の行がない、`ref`が`main`、`main`からの`bitz-sdd`、表示の版の違い）は見つけた。次は、どれも通った

  | 分類 | 入れた欠陥 |
  |---|---|
  | 手順の抜け（AC-01） | Antigravity の`git clone`の行がない（続く`agy plugin install`が失敗する）。3つの CLI の`bitz-core`を入れる行がない。Claude Code の再起動の説明がない |
  | 版の直し忘れ | 「公開の状況」の`bitz`が1.0.1。`bitz`の wheel が1.1.0 で、Git のコマンドが`v1.1.9`（タグがあるとした場合） |
  | 先端からの導入（AC-08） | Antigravity の更新に`git -C ~/bitzskills checkout main`か`git -C ~/bitzskills pull origin main`を足す |
  | 別の書き方 | `gh repo clone BitzLabs/BitzSkills`、`git  clone`（空白2つ）、`uv -q tool install bitz` |
  | 定義の余分な項目 | プラグインの項目に`version`、`strict`、`hooks`、`mcpServers`を足す。最上位に`metadata.pluginRoot`を足す |

- 影響: 今の README と定義に、この欠陥はない。組合せのタグと`bitz-sdd`の版の直し忘れは見つかる（下の場面 c）。公開の後の人による確認もあるので minor とした。
  定義の余分な項目は、`plugins/`の中身とタグを変えずに、導入される動作を変えうる。CLI がどう扱うかは試していない
- 案: `GUIDES`の Antigravity の導入に`git clone --branch`を足し、導入の部分では`bitz-core`の行も求める。「公開の状況」の`bitz`と、wheel と Git の2つの版が同じことを確かめる。
  定義は、最上位が`name`、`description`、`owner`、`plugins`だけ、プラグインが`name`、`description`、`source`だけであることを確かめる。`~/bitzskills`への`checkout`は`<タグ>`だけを許し、`pull`を許さない
- 案の確認: していない

### R1-5 minor: REQ-037 の`Verification`に、済んだことを予定とする文が残っている

- 場所: `.spec/requirements/REQ-037.md` 49行、51行。生成した`docs/specs/REQ-037.md`も同じ
- 根拠: 49行は「AC-01〜AC-06、AC-08 は、このリポジトリの試験で確かめる予定」とするが、52行は「AC-01〜AC-08 の試験は`tests`に登録した」とし、検証の記録も`passed`である。
  51行の「定義を置くまで」は、この変更で定義を置くので、当てはまる時がなくなる
- 影響: 確かめたのか、これからなのかが、同じ節の中で分かれる。受入条件の意味は変わらない
- 案: 49行を「AC-01〜AC-06、AC-08 は、このリポジトリの試験で確かめる。AC-07 は、文の試験で確かめ、見本のプロジェクトでも確かめる予定（PLAN-030 の P4）。」とし、51行を消す。`doc build`をやり直す。
  `approved`の要求なので、意味を変えない直しとして扱ってよいかは、頼む側が TECH-004 に照らして決める

### R1-6 info: スキルを1つだけは入れられないことが、書かれていない

- 場所: `README.md` 29〜30行
- 「計画のスキルだけを使いたい」人は、表の「仕様の計画、実装、進捗、完了の確認のスキル」から`bitz-sdd`を選べるが、1つだけ入れる方法を探しうる。「品質計画」の`bitz-quality`と迷うおそれもある
- 案: 29行に「導入の単位はプラグインで、スキルを1つだけ入れることはできません。」と足す

### R1-7 info: Codex が「どのプロジェクトでも使える」は、推した内容である

- 場所: `README.md` 59行。提案52 §9 には「すべてのプロジェクトで効く見込みである（設定の場所から推した）」とある
- 案: `published-install`の時に、2つのディレクトリで`codex plugin list`を見て確かめ、記録する。それまでの文は変えなくてよい

### R1-8 info: `--scope project`で、プロジェクトの中のファイルが変わることが書かれていない

- 場所: `README.md` 34〜40行
- Claude Code の`--scope project`は、プロジェクトの`.claude/settings.json`に書くと担当は理解している。コミットすると、共同の開発者にも及ぶ。登録は利用者の設定に入る（`install-trial.txt`の`declared in user settings`）ので、ほかの人には登録がない。この回では試しておらず、記録にもない
- 案: `published-install`の時に、プロジェクトの差分を見て、変わるファイルを README に1文で書く

### R1-9 info: `AGENTS.md`の「版を書く唯一の場所」は、そのまま読むと事実と違う

- 場所: `AGENTS.md` 29行。版は`plugin.json`にもあり、同じ`AGENTS.md`の「実行体」の節にも、版を書いた導入のコマンドがある（このリポジトリの中での導入。ADR-116 の`Decision` 3）
- 案: 「導入先に示す、版を書いた導入の手順を置く唯一の場所」とする

### R1-10 info: README の進める所が、公開の手順に並んでいない

- 場所: `agents/release.md`の手順6、`README.md` 17、80、105、108、118〜124行
- 組合せのタグを進める時に直すのは、17、80、108行のタグと、105行の`bitz-sdd`の版である。1つずつ直し忘れた写しでは、4つとも試験が見つけた。「確かめた CLI」の日付と「公開する前の同じ内容で」は、直し忘れても通る（日付を2020-01-01 にしても通った）
- 案: 手順6か7に「導入を確かめ直したら、README の『確かめた CLI』の日付、版、確かめ方も改める」と足す。`agents/release.md`は TASK-108 の`changes`にないので、次の変更でよい

### 場面

- a. **1つに決まる**。計画のスキルは`bitz-sdd`にある。Claude Code では使うプロジェクトごとに、Codex では1度だけ、`bitz-core`と`bitz-sdd`を入れ、CLI の`bitz`と`bitz-sdd`は共通で1度だけ入れる。計画のスキルだけを入れる方法がないことは、読み取るしかない（R1-6）
- b. **1つに決まる**。`claude plugin marketplace update bitzskills`、導入したプロジェクトごとに`claude plugin update bitz-sdd@bitzskills --scope project`（入れてあれば`bitz-core`なども1つずつ）、再起動、GitHub の README の`skills-v0.1.3`を指す`uv tool install`、`bitz-sdd --version`の確認。
  `bitz`は、README の版と`bitz --version`が違う時だけ入れ直す。手元に取り出した README を見ると古い版になる（R1-2）
- c. **README だけでは決まらず、試験の失敗と合わせて決まる**。直すのは17、80、108行のタグと、105行の`bitz-sdd`の版で、`bitz`の版は変えない。定義の4つの`ref`も同じ変更で進める。
  「確かめた CLI」を直すかは、どこにも書かれていない（R1-10）。今のままでは、正しく直しても試験が失敗する（R1-3）

### 評価を求められた解釈

- README の「公開する前の同じ内容で確かめた」: 妥当である。導入を確かめたコミットとタグの`plugins/`の差は0で、範囲をプラグインの導入、更新、取り除きに限っている。
- TECH-005 §1 を変えないこと: 妥当である。「公開した定義からの導入は、確かめていない」は、今の事実と合う。`published-install`の後に改める時は、承認済みの TECH の扱いに従う

### 必須の証拠

| 証拠 | 確かめたこと |
|---|---|
| `tag-precheck` | CI の実行 52202894417 は、ワークフロー CI、対象は 0b2fc389e、`success`。飛ばされたのは2つのジョブだけ。397fe66db とタグの`plugins/`、`README.md`、`LICENSE`の差は0。付ける前に同名のタグがなかったことは、今からは確かめられない |
| `tag` | `git ls-remote`で、注釈付きのタグ a78540184 が 0b2fc389e を指す。`main`も同じコミット |
| `distribution-tests` | `tests/skills`の557件と、`test_skills_release_check.py`の19件を実行し直し、通った |
| `requirements` | AC-01、AC-02、AC-08 は、今の内容で満たす。AC-06 は、版の検査が CI の配線にあり、今回は基準版に定義がないので`skipped`になる。TASK-108 の`Objective`の3までと、公開したものは合う |

### 実行した検査

| 検査 | 結果 |
|---|---|
| `bitz check TASK-108` | `passed`、終了0 |
| `bitz-sdd lint`（リポジトリの中の版） | error 0、warning 68（うち用語の警告が56。残りの12の中身は見ていない）、終了0 |
| `bitz-sdd doc build --check` | `passed`、終了0 |
| `test_plugin_distribution.py` | 22件、終了0 |
| `skills_release_check.py --base origin/main --definition-change` | `skipped`（基準版に定義がない）、終了0 |
| `bitz-sdd scope --base origin/main` | `passed`、範囲の外のファイル0件、終了0 |

### 見方と、確かめていないこと

- 行った見方: 悪い読み方を探す、壊して確かめる、記録を事実と突き合わせる。前の版と比べる見方は、最初の公開なので行わなかった
- 確かめていないこと: 公開した定義からの導入、GitHub の URL からの`uv tool install`と wheel の取得、スキルが案内する URL、タグの前の利用者の承認（記録の文だけを見た）

### 読んだ資料

`AGENTS.md` 14e2b4dec5bc、`agents/reviewer.md` c5fa837f5ec0、`agents/review-process.md` 0957c0406e0a、`agents/release.md` a6cbea43bd9c、`quality-review`の`SKILL.md` 25e9bb74743a、`reviewer-conduct.md` 2d85de6c4795、
`independence-and-evidence.md` 0d8d3feb8fdf、REQ-037 51c5d0a7b02c、TASK-108 5460234350fc、ADR-116 c3923c3b99e9、TECH-005 §1 cc8cbd360ad4、提案52 §6〜§9 の関わる所 c610841f3e22、TASK-107 と TASK-108 の`evidence/`、TASK-108 の JOURNAL、`plan.json`、検証の記録

## 第2回（2026-12-28、差分の再レビュー。統合する前まで）

- 対象: f07a99c059163a2be513bdf0ff4b9039ed9a7efb。前の回の対象: 61c4d48b3。基準は同じ。作業ツリーの未追跡は、第2回の依頼文だけ
- 判定: `ready_with_conditions`（この回の範囲だけ）。critical 0、major 0、minor 2、info 1。TASK-108 の全体の受入れは、第1回と同じく判定していない
- 担当: 第1回の続き。第1回の自分の案の多くが採られているので、案の文も検分の対象とした
- 前の回からの差分に、`plugins/`と`.claude-plugin/`の変更はない

### 条件

| 担当 | 内容 | いつまでに |
|---|---|---|
| 頼む側 | R2-1 の文を、実際の動作で確かめて記録する。確かめられなければ文を消す | `published-install`の時 |
| 頼む側 | R2-2 を直すか、直さない理由を書く | 次の組合せのタグに定義を進める前 |

### 前の回の所見

| 所見 | 結果 |
|---|---|
| R1-1 | 解消。囲みは`remove`だけになり、登録を外す条件と、先に外した時に起きることが書かれた。提案52 §6.5 と合う |
| R1-2 | 解消。更新の2か所が GitHub の README を指し、手元の README が1つ前の版であることも書かれた |
| R1-3 | 解消。写しで`skills-v0.1.1`のタグを付け、定義、README の版、Codex の版、日付を進めて、23件が通った。続けて Core を`1.1.1`に進めても23件が通った。`bitz-sdd`の表示の版だけを古くすると失敗した |
| R1-4 | ほぼ解消。手順の抜けは再起動の説明のほか、版の直し忘れ、`checkout main`、`git pull`、定義の余分な項目を見つけるようになった。残りは R2-2 |
| R1-5 | 解消。受入条件の文は変わらず、`Verification`の古い予定だけが消えた。意味の変更ではないと考える |
| R1-6、R1-7、R1-9 | 解消 |
| R1-8 | 文は足されたが、確かめた記録がない（R2-1） |
| R1-10 | 手順7に足された。残りは R2-3 |

### R2-1 minor: `.claude/settings.json`に記録されることを、確かめた記録がないまま、事実として書いている

- 場所: `README.md` 34行
- 根拠: 第1回の R1-8 は、担当の理解であり試していないこと、`published-install`の時に差分を見て書くことを示した。TASK-107 と TASK-108 の証拠と提案52 に、導入の前後でプロジェクトのファイルを比べた記録は見つからない
- 影響: 正しい見込みは高いが、違えば、利用者がコミットするファイルを取り違える
- 案: `published-install`で、導入の前後に見本のプロジェクトの`git status --short`と、増えたファイルの名前を記録する。違えば文を直す

### R2-2 minor: 「過不足なく」比べる試験が、`text`でない囲みと、`gh`などのコマンドを見ない

- 場所: `tests/skills/test_plugin_distribution.py`の`FENCE`、`COMMAND`、`guide_problems`の説明の文
- 根拠: README の「Codex」の見出しの前に次を1つずつ足し、肯定の試験4つを実行した。どれも通った
  - 言語が`sh`の囲みに`git -C ~/bitzskills checkout main`
  - 言語のない囲みに`git -C ~/bitzskills pull`
  - 文の中の`` `gh repo clone BitzLabs/BitzSkills` ``
- 影響: 今の README にはない。`main`の先端に替える手順（AC-08）が、囲みの言語を変えただけで通る。`uv tool install`などの導入のコマンドは、囲みによらず`INSTALL`が見つける。
  囲みでも印でもない地の文のコマンド（`gh repo clone`、`git  clone`、`uv -q tool install`など）も通るが、そこまで求めなくてよいと考える
- 案: `FENCE`の始まりを`` ```[^\n]*\n ``にし、`COMMAND`の名前に`gh`、`uvx`、`pipx`を足す
- 案の確認: 写しで直すと、今の README では23件が通り、上の3つを見つけた

### R2-3 info: 「確かめた CLI」の文が、次の版に進めた直後に事実と違う

- 場所: `README.md` 119行、`agents/release.md`の手順6と7
- 具体例: 手順6で README を`skills-v0.1.1`に進めると、手順7で直すまで、0.1.0 を確かめた日の「公開する前の同じ内容で」が、0.1.1 を確かめたように読める。手順7は「日付と版」だけを挙げるので、公開した手順で確かめた後も「公開する前の」が残りうる
- 案: README を「2026-12-28 に、`skills-v0.1.0` と同じ内容で、公開する前に、…」とし、手順7を「日付、版、確かめ方」とする。ただし、今の`test_next_release_passes_only_when_everything_moves`は README のタグをすべて置き換えるので、この文にタグを書くなら、試験もそろえる
- 案の確認: していない

### 場面

- b. **1つに決まる**。第1回の答えと同じで、版とコマンドを見る場所が GitHub の README に定まった
- c. **1つに決まる**。README の17行、81行、109行のタグと、106行の`bitz-sdd`の版を直し、定義の4つの`ref`を同じ変更で進める。統合の後に導入を確かめ、「確かめた CLI」の日付と版を次の変更で直す（`agents/release.md`の手順6、7）。
  1か所でもタグか`bitz-sdd`の版を直し忘れると、試験が失敗する

### 実行した検査

| 検査 | 結果 |
|---|---|
| `bitz check TASK-108` | `passed`、終了0 |
| `bitz-sdd lint` | error 0、warning 68（第1回と同じ数）、終了0 |
| `bitz-sdd doc build --check` | 更新0件、終了0 |
| `tests/skills`の全件（`test_plugin_distribution.py`の23件を含む） | 558件、終了0 |
| `skills_release_check.py --base origin/main --definition-change` | `skipped`（基準版に定義がない）、終了0 |
| `bitz-sdd scope --base origin/main` | `passed`、範囲の外0件 |
| `git ls-remote` | タグと`main`は、第1回と同じ |

検証の記録は 089ef7b82 で`passed`。その後の変更は、記録と JOURNAL だけである。

### 確かめていないこと

- 公開した定義からの導入、GitHub からの CLI の取得、案内の URL（`published-install`）
- 評価を求められた2つの解釈は、第1回から変わらず妥当と考える（1つ目は R2-3 を添える）

### 読んだ資料

第1回から変わったもの: README 76b80e7d9d9e、`agents/release.md` af1d836df9c0、`AGENTS.md` 9a525e5cf404、REQ-037 ffab0f1a9ceb、TASK-108 104c14e4fc89、試験 79b510720bb8 の差分、`rounds.md`、JOURNAL、`tests.txt`

## 第3回（2026-12-28、差分の再レビュー。統合する前まで）

- 対象: 92212eee84f1b357b499efdc4247dab45e9608a4。前の回の対象: f07a99c05。基準は同じ。作業ツリーの未追跡は、第3回の依頼文だけ
- 判定: `ready_with_conditions`（この回の範囲だけ）。critical 0、major 0、minor 1（第2回から残る R2-1）、info 1（新しい R3-1）。TASK-108 の全体の受入れは判定していない
- 担当: 第1回と第2回の続き。R2-2 の直しは担当の案とほぼ同じなので、案にない形の囲みも当てた

### 条件

| 担当 | 内容 | いつまでに |
|---|---|---|
| 頼む側 | R2-1: `.claude/settings.json`に記録されることを、導入の前後の差分で確かめて記録する。確かめられなければ文を消す | `published-install`の時 |

統合の前までの条件はない。

### 前の回の所見

| 所見 | 結果 |
|---|---|
| R2-1 | 残る。`published-install`で記録を採ると`rounds.md`に書かれている |
| R2-2 | 解消。`sh`の囲み、言語のない囲み、文の中の`gh repo clone`を見つける。属性の付いた囲み、字下げした囲み、文の中の`uvx`と`pipx`も見つける。今の README は通る |
| R2-3 | 手順7に確かめ方が足され、「公開する前の」が残る点は解消。README にタグを書く案は採らないので、手順6から7までの間、前の版を確かめた文が残る。手順7で直るので、所見として残さない |

第1回の R1-4 で通った悪い例のうち、手順の行の抜け4つ、版の直し忘れ2つ、`checkout main`、`git pull`、定義の余分な項目3つを当て直し、すべて見つけた。
`skills-v0.1.1`に正しく進めた写しで23件が通った（R1-3）。

### R3-1 info: `~~~`の囲みと、閉じる行の後に空白がある囲みは見ない

- 場所: `tests/skills/test_plugin_distribution.py`の`FENCE`
- 根拠: README の「Codex」の見出しの前に、`~~~sh`の囲みの`git pull`と、閉じる行の終わりに空白を付けた囲みの`git pull`を足すと、どちらも通った
- 今の README にはなく、この書き方もしていない。導入のコマンドは`INSTALL`が囲みによらず見つけるので、直さなくてよい

### 実行した検査

| 検査 | 結果 |
|---|---|
| `bitz check TASK-108` | `passed`、終了0 |
| `bitz-sdd lint` | error 0、warning 68（前の回と同じ数）、終了0 |
| `bitz-sdd doc build --check` | 更新0件、終了0 |
| `test_plugin_distribution.py` | 23件、終了0。`tests/skills`の全件は、変えたのがこの試験だけなので実行し直していない |
| `skills_release_check.py --base origin/main --definition-change` | `skipped`（基準版に定義がない）、終了0 |
| `git ls-remote` | タグと`main`は、前の回と同じ |

検証の記録は e8d0560e7 で`passed`。その後の変更は、その記録だけである。
評価を求められた2つの解釈は、変わらず妥当と考える。
読んだ資料のうち変わったもの: 試験 b5553f38b1f8、`agents/release.md` 4d4e7349e955、`rounds.md`

## 第4回（2026-12-28、TASK-108 の全体の判定）

- 対象: 2358a928c57259fc18fa6905dc4ade1c0d9cbd50。基準: 2140aacedd5a24fb6e40adbb18166910217065fd。前の回の対象: 92212eee8。作業ツリーの未追跡は、第4回の依頼文だけ
- 判定: `ready_with_conditions`。critical 0、major 0、minor 1、info 4（うち1件は第3回から残る R3-1）。必須の証拠はすべてそろった
- 担当: 第1回から第3回の続き。頼む側と作業者の会話は継いでいない。自分の案の多くが採られている
- 前の回の対象から`main`の 2140aaced までの差は、レビューの記録だけである。タグ`skills-v0.1.0`から対象まで、`plugins/`に差はない

### 条件

| 担当 | 内容 | いつまでに |
|---|---|---|
| 頼む側 | R4-1 の文を直す。提案31 は TASK-108 の`changes`にあるので、直すと証拠が古くなる。直した後に、担当の再確認を受ける | TASK-108 を`done`にする前 |

### R4-1 minor: 提案31 の R09 は、Core がない時の表示を「3つの CLI で確認」したとするが、証拠と違う

- 場所: `docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md` 108行
- 根拠: 文は「公開した`skills-v0.1.0`の導入と取り除き、同じ内容での更新、Core不在の表示を3つの CLI で確認し」とある。証拠にある Core がない時の結果は、CLI`bitz-sdd`を直接動かしたもの（TASK-107 の`installed-content.txt`の`plan status`、`cli-install.txt`の`lint`）だけである。
  Claude Code、Codex、Antigravity の中で、スキルが Core の不在を示すことは確かめていない。提案52 §9 は「`bitz-sdd`の操作」と正しく書いている
- 影響: R09 の「Core不在」が、スキルの動作まで済んだと読まれ、残る確認が漏れうる
- 案: 「公開した`skills-v0.1.0`の導入と取り除き、同じ内容での更新を3つの CLI で確認し、Core不在の時の表示は CLI の`bitz-sdd`で確認した。どちらも独立検分を受けた。」とし、残件に「スキルが Core の不在を示すこと」を足す

### R4-2 info: `ci.txt`のジョブの一覧は、全部ではない

- 場所: `evidence/ci.txt`。実行 52208153394 のジョブは26件あり、書かれているのは15件。省いたことが書かれていない
- 残りの11件（適合試験の分割と分割の計画）を含め、飛ばされた2件のほかはすべて`success`であることを、担当が確かめた。結論は変わらないので、直さなくてよい

### R4-3 info: 利用者の設定の比較から、Antigravity の置き場の1つが抜けている

- 場所: `evidence/published-install.txt`の終わり、提案52 §10 の「利用者の設定は、前後で同じだった」
- TASK-107 の比較にあった`.gemini/antigravity-cli`が、今回の一覧にない。プラグインの置き場の`.gemini/config`は同じだった。実行は、設定を一時の場所に向けている
- 次に確かめる時は、同じ一覧で比べる。今の記録は直さなくてよい

### R4-4 info: P4 に回した作業の行き先が、提案52 の文だけにある

- 場所: 提案52 §10 の終わり、`PLAN-030`の P4
- 2系の利用者の設定への登録、固定した複製と両方がある時の動き、1系の控えの削除は、P4 の通過の条件にない。P4 の TASK を作る時に、完了条件に入れるとよい

### 前の回から残っていた所見

- **R2-1 解消**: `published-install.txt`で、導入の後に加わったのは`.claude/settings.json`だけで、中身は`enabledPlugins`の2つだった。README の文と合う
- **R3-1（info）**: 直さないと頼む側が決めた。妥当である

### 完了条件

| 条件 | 結果 |
|---|---|
| 4つの受入条件の試験が登録され、`record verify`が`passed` | 満たす。記録は 6ab3e011c で`passed`、その後の変更は記録だけ。担当も対象のコミットのきれいな複製で`verify`を実行し、`passed`だった |
| タグが、CI の通った`main`のコミットを指す | 満たす。タグは 0b2fc389e を指し、実行 52202894417 は`success`（第1回で確認） |
| README の手順のままで、CLI ごとにスキルを、また2つの CLI を導入でき、案内の URL を開けた結果が、版と日を付けて提案52 にある | 満たす。§10 は`published-install.txt`と合う。タグの`plugins/`（`spec/`を除く）が示す、このリポジトリの URL の種類は、開けた一覧にすべて含まれる |
| 確かめていない CLI が、README と TECH-005 にある | 満たす |
| 品質計画、証拠、独立のレビューが記録され、`critical`と`major`が残っていない | 満たす。`rounds.md`への今回の記録は、頼む側が行う |

### 必須の証拠

| 証拠 | 確かめたこと |
|---|---|
| `tag-precheck`、`tag` | 第1回のとおり。タグの対象は今も同じ |
| `distribution-tests` | 対象のコミットのきれいな複製で、`tests/skills`の558件が通った |
| `release-check` | PR #622 の CI（実行 52207240827、コミット 968bf63a9）のログで、版の検査が動き、`skipped`（基準版に定義がない）を示したことを確かめた。上げ忘れを見つける動作は、`test_skills_release_check.py`の19件で確かめている |
| `published-install` | 記録を読み、README のコマンド、版、写しの照合、取り除きを突き合わせた。導入のコマンドと順は README と同じ。CLI は起動していない |
| `requirements` | AC-01、AC-02、AC-06、AC-08 を満たす。PR #622 は統合され、統合の後の`main`の CI（実行 52208153394）は`success` |

### 評価を求められた解釈

- 利用者の設定への登録を P4 で行うこと: 妥当である。TASK-108 の手順4は、登録する時の承認を求めるもので、完了条件に登録はない。ただし R4-4 を添える
- 公開したタグ同士の更新は、次の公開まで確かめられないこと: 妥当である。README は、更新を「公開する前の同じ内容で」確かめたと分けて書き、提案52 §10 も未確認と書いている
- TECH-005 の変更は、`draft`に戻すコミット（1f35c9493）と、`approved`にするコミット（59237ba60）に分かれている。利用者の承認は、記録の文だけを見た

### 実行した検査

| 検査 | 結果 |
|---|---|
| きれいな複製での`bitz context`、`check`、`verify`（TASK-108） | どれも`passed`、終了0。`dirty`は`false` |
| `bitz-sdd lint` | error 0、warning 68（前の回と同じ数）、終了0 |
| `bitz-sdd doc build --check` | 更新0件、終了0 |
| `test_plugin_distribution.py` | 23件、終了0 |
| `bitz-sdd scope --base origin/main` | `passed`、範囲の外0件 |
| `bitz-sdd plan status PLAN-030` | TASK-105〜TASK-107 の証拠は`stale`。段階の通過の前に採り直す（TASK-108 の`Objective`にもある） |

### 確かめていないこと

- CLI のプラグインの操作、`uv tool install`、URL を開くことは、担当は行っていない。頼む側の記録による
- 利用者の承認（タグ、公開した手順での確認、TECH-005、登録を P4 に回すこと）は、記録の文だけを見た

### 読んだ資料

`agents/reviewer.md` c5fa837f5ec0、`quality-review`の`SKILL.md` 25e9bb74743a、`reviewer-conduct.md` 2d85de6c4795、`independence-and-evidence.md` 0d8d3feb8fdf（第1回で読んだ版）、PLAN-030、対象の差分、`evidence/`の5つ、JOURNAL

## 第5回（2026-12-28、差分の再レビューと、TASK-108 の全体の判定の採り直し）

- 対象: 5e912195578c95231c5bb79c7a2fec2f320ad072。基準: 2140aacedd5a24fb6e40adbb18166910217065fd。前の回の対象: 2358a928c
- 判定: `ready`。critical 0、major 0、minor 0、info 3（前の回から残る R3-1、R4-2、R4-3。どれも直さなくてよい）。新しい所見と条件はない
- 担当: 第1回から第4回の続き。頼む側と作業者の会話は継いでいない
- 作業ツリーの未追跡は、この回の依頼文と、並行するほかの担当への依頼文2つ（TASK-105、TASK-107）

### 前の回の所見

| 所見 | 結果 |
|---|---|
| R4-1 | 解消。3つの CLI で確かめたことと、CLI の`bitz-sdd`で確かめたことが分かれ、スキルの動作は確かめていないと書かれた。証拠と合う |
| R4-4 | 解消。`PLAN-030`の P4 の進め方に、両方がある時の動き、登録、控えの削除の3つが、この順と承認の要る所と一緒に書かれた。提案52 §10 と合う |
| R4-2、R4-3、R3-1 | info のまま残る。直さない判断は妥当である |

### 前の回の証拠が、今の対象でも成り立つか

- 前の回の対象からの差分は、提案31 の1文、`PLAN-030`の1項とその生成物、レビューと検証の記録だけである。`README.md`、`.claude-plugin/`、`tests/`、`plugins/`、REQ、TECH、TASK、`plan.json`、`evidence/`に差はない
- タグの対象と`main`は、前の回と同じである。第4回の完了条件と必須の証拠の結果は、今の対象にも当てはまる。`requirements`の結果も変わらない
- 評価を求められた2つの解釈は、変わらず妥当と考える

### 実行した検査

| 検査 | 結果 |
|---|---|
| きれいな複製での`bitz context`、`check`、`verify`（TASK-108） | どれも`passed`、終了0、`dirty`は`false`。`verify`で`test_plugin_distribution.py`の23件と`test_skills_release_check.py`の19件が通った |
| 作業ツリーでの`bitz check TASK-108` | `failed`、終了1。診断の2件は、並行する担当への未追跡の依頼文（TASK-105 と TASK-107）が変更許可パスの外にあることだけである。対象のコミットの問題ではない |
| `bitz-sdd lint` | error 0、warning 68（前の回と同じ数）、終了0 |
| `bitz-sdd doc build --check` | 更新0件、終了0 |
| `bitz-sdd scope --base origin/main` | `passed`、範囲の外0件、終了0 |
| `tests/skills`の全件 | 実行し直していない。第4回の後に、試験と、試験が読むスキルと README が変わっていない |

### 確かめていないこと

第4回と同じである。
