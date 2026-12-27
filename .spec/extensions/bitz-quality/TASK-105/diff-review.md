# TASK-105 独立レビューの所見

## 第1回（2026-12-28、実装）

- 対象: f07e27106145d1c2db1b8552ef103173ed84e769。基準: 448e3ed8ff722c66bc66cc4e74716e2b470f6d56。作業ツリーの未追跡は、依頼文と`rounds.md`だけ
- 判定: `not_ready`。critical 0、major 3、minor 6、info 5
- 独立: 会話を継がずに始めた新しい担当。リスク帯は Q2 でよいと考える
- 今の文書と配布の形に、外を指す参照と、別のものを入れさせる手順は見つからなかった。major の2件（R1-1、R1-2）は、それを守る試験の見逃し、1件（R1-3）は、スキルの案内の抜けである

### R1-1 major: 外を指す参照の試験が、日本語の直後に続くパスを見逃す（AC-04）

- 場所: `tests/skills/test_plugin_distribution.py`の`REPOSITORY_PATH`（先頭の`(?<![\w./<>~-])`）
- 根拠: Python の`\w`は日本語の文字も含む。空白も引用符も置かずに書いたパスは、直前の文字で外れる。
  この TASK が取り除いた実物の1つ、基準版の`plugins/bitz-quality/README.md`の「入力は既存のevals/skills/schemas/handoff.schema.jsonを使い」を、試験は見つけない。基準版の全ファイルに同じ判定をかけて確かめた
- 具体例: 次の変更で「正本はdocs/02.設計書/03_SDDフロー.md」と書いても、CI は通り、導入先で開けない参照が配られる。このリポジトリの配布文書には、日本語とパスの間を空けない文が多い。
  完了条件の「違反を1つ入れた写しで失敗する」も、この形では成り立たない
- 案: 直前の条件を`(?<![A-Za-z0-9_./<>~-])`に替える。`test_ac04_detects_outside_reference`の例に`正本はdocs/x.md`と`既存のevals/skills/schemas/handoff.schema.jsonを使い`を足す
- 案の確認: 写しの式で、上の実物を見つけた。今の文書で新しく当たるのは、`sdd-plan`の見本`registered-tests/REQ-001.md`の「tests/test_input.pyが実在し」の1件だけである。
  後ろに日本語が付いて値が変わるので、`KNOWN_PATHS`へ足すか、一致の終わりを ASCII の文字で切るかが要る

### R1-2 major: 導入の手順の試験が、PyPI の別のプロジェクトと、ほかの所有者のリポジトリを通す（AC-08）

- 場所: 同じファイルの`WARNING`、`INSTALL`、`install_problems`
- 根拠: 文書へ1行ずつ足した写しで`install_problems`を呼んだ。次はどれも、問題0件だった
  - ルートの README のコードの囲みに`uv tool install bitz`、本文に`pip install bitz`。行の終わりが`bitz`なら、注意の文かどうかを見ずに除くためである
  - `uv tool install "git+https://github.com/someone/BitzSkills@v1.1.0#subdirectory=plugins/bitz-core"`と、ほかの所有者、ほかのホストの`/releases/download/v1.1.0/bitz-1.1.0-py3-none-any.whl`
  - 定義がある時の`claude plugin marketplace add someone/Other`
  - プラグインの README に、`uvx bitz check`、`pip install bitz==1.1.0`、`pipx install bitz`、タグのない`git+`の URL、`\`で折り返した次の行の`@main`
- 具体例: TASK-108 で README の手順を書き直す時に`@v1.1.0`の行を`uv tool install bitz`と縮めても、CI は通る。利用者は PyPI の別のプロジェクトを入れる。ADR-090 の`Decision` 2 が禁じ、品質計画の`supply-chain`が守るとした、最も避けたい誤りである
- 案: (1) `WARNING`で除くのは、同じ行に「実行しない」がある時だけにする。(2) 導入のコマンドの中の URL と`marketplace add`の対象が、`https://github.com/BitzLabs/BitzSkills`か`BitzLabs/BitzSkills`であることを確かめる。
  (3) プラグインの中のファイルは、注意のほかの導入のコマンドを、版の有無によらず問題にする。(4) 折り返しをつないでから調べる。上の例を`test_ac08_detects_bad_commands`に足す
- 案の確認: (1)と URL の確認を写しで試し、今の文書は0件、足した2つの例は見つかった。(3)と(4)、`marketplace add`は試していない

### R1-3 major: `bitz-sdd`はあるが`bitz`がない時、`sdd-track`は導入の手順を示さない（AC-07）

- 場所: `plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md:26-28`、`plugins/bitz-sdd/skills/sdd-track/SKILL.md`。`plugins/bitz-quality/skills/quality-review/SKILL.md:69`にも、逆の形がある
- 根拠: AC-07 は、スキルが使う`bitz`か`bitz-sdd`がない場合に、開ける手順を示すことを求める。`sdd-track`の`plan status`、`plan next`、`record verify`は Core も使う。
  案内は`bitz-sdd --version`が動かない時だけにあり、次の項は「起動できなければ、拡張の検査と記録を未実施として残す」で終わる。
  Core の置き場をない場所に向けて`bitz-sdd plan status PLAN-030`を実行すると、`EXT-CORE-UNAVAILABLE`、「Core を起動できないか、Core が bitz-sdd と互換でない」、終了3で、導入の場所は出ない。
  試験は、スキルごとに案内が1つあるかだけを見るので、どちらの CLI の案内かを区別しない。
  `quality-review`は`bitz-sdd`の`plan status`を使わせるが、案内は「Coreの操作の再実行が要るのにCLIがなければ」だけである
- 具体例: 導入先の利用者が、プラグイン`bitz-sdd`と CLI`bitz-sdd`だけを入れて進捗を尋ねる。スキルは「未実施」と理由だけを返し、利用者は`bitz`を別に入れることと、入れ方が分からない。`bitz`を PyPI から入れるおそれもある
- 案（`extension-cli.md`の手順2の始めに足す）: 「`EXT-CORE-UNAVAILABLE`なら、Coreの`bitz`がないか、版が合わない。[ルートの README](https://github.com/BitzLabs/BitzSkills#readme)の導入の手順を示す。」
  `quality-review`は「Coreの操作の再実行か`plan status`が要るのに`bitz`か`bitz-sdd`がなければ、」とする。試験の表は、スキルと CLI の組ごとに持つ。文を足した写しは試していない

### R1-4 minor: Core を公開した後に改める所が足りず、修正版で何を改めるかが決まらない（場面 c）

- 場所: `agents/release.md`の「Core の CLI」の最後の段落
- 根拠: 挙げるのは、ルートの README と、スキル`bitz-core`の本文の使える範囲だけである。1.1.0 と書く所は、ほかに`plugins/bitz-core/README.md`の3行、13行、19行、`plugins/bitz-quality/README.md`の27行と`core-compatibility.json`の`cliVersion`、SDD の3つのスキルの本文、`AGENTS.md`の実行体の節にある。
  `plugins/bitz-core/README.md`は wheel の説明にも入るが、版の一致を確かめる手順1にもない
- 具体例: 1.1.1 を出すと、使える範囲は「Core 1.1」のままでよいのに「改める」と書いてある。反対に、`cliVersion`とプラグインの README は 1.1.0 のまま残る
- 案: 「公開の後に、別の変更で、ルートの README の`bitz`の版とコマンドを改める。`git grep`で前の版の数字を探し、プラグインの文書、`bitz-quality`の`cliVersion`、`AGENTS.md`の実行体の節も、合わせるかを決める。
  スキル`bitz-core`の本文の使える範囲は、メジャーかマイナーを上げた時だけ改める。プラグインを変えたら、組合せのタグで公開する。」手順1には`plugins/bitz-core/README.md`の版を足す

### R1-5 minor: 公開の手順だけを読むと、Gate C のワークフローの起動に承認が要ることが分からない（場面 c）

- 場所: `agents/release.md`の始めの段落と、「Core の CLI」の手順2、3
- 根拠: 始めの段落が承認の対象として挙げるのは、タグの作成と push、Release だけである。`gate-c-minimum.yml`の起動にも`AGENTS.md`のガードレールで承認が要る。移す前の文にもなかったので、緩んではいない。
  組合せのタグの節にある「CI の成功」「同じ名前のタグがないこと」の確認も、Core の節にはない
- 案: 手順2の「手動で起動し」の前に「利用者の承認を得て」を足す。手順3の前に「CI の成功と、同じ名前のタグが手元とリモートにないことを確かめる」を足す

### R1-6 minor: `bitz-sdd`の版を上げる所の一覧が足りない（場面 b）

- 場所: `agents/release.md`の「プラグインと`bitz-sdd`」の手順1
- 根拠: この TASK で実際に替えたもののうち、`plugins/bitz-sdd/spec/01_共通契約.md` §3 の版の一覧、`fixtures/bitz-sdd/validate_fixtures.py`の`TOOL_VERSION`と`fixtures/bitz-sdd/README.md`、`tests/bitz-sdd/`の版の値、README の見出し（`# bitz-sdd 0.22.1`など）が一覧にない。
  README の見出しの版は、どの試験も見ない（`bitz-quality`と`bitz-github`も同じ）。fixture を`fixture-author`が別のコミットで替えることも書いていない
- 具体例: 手順のとおりに版を上げ、見出しだけ古い README を配る。版の検査は`plugin.json`だけを見るので通る
- 案: 上の4つを手順1に足す。README の見出しと`plugin.json`の版の一致を、AC-03 の試験の隣で確かめる

### R1-7 minor: `plugin.json`を消すと、版の検査が`checked`で通る

- 場所: `tests/tools/skills_release_check.py`の`versions_at`と`check`（新しい版にある名前だけを調べる）
- 根拠: 使い捨ての複製で、`skills-v0.1.0`を付けて定義を置き、`plugins/bitz-github/plugin.json`だけを消してコミットした。`--base base`は`checked`、終了0、`missed`は空だった。ディレクトリのほかのファイルは残っている
- 影響: 比べられないのに通る。CI では AC-03 の試験が止めるので、影響は、手順3を単独で使う場合に限られる
- 案: `plugins/<名前>/`のファイルが残るのに`plugin.json`がなければ、`ReleaseCheckError`にする。写しは試していない

### R1-8 minor: `bitz-sdd`も PyPI にないことを書いていない

- 場所: `README.md`の「公開の状況」と「CLI `bitz`」、`.spec/technical/TECH-005.md` §1
- 根拠: PyPI の注意は`bitz`だけにある。スキルは、`bitz-sdd`がない時にルートの README を案内するが、そこには「まだ公開していません」とだけある。`uv tool install bitz-sdd`を試す読み方を止める文がない。PyPI に同じ名前のものがあるかは、外の読み取りを使えないので確かめていない
- 案: 「公開の状況」に「`bitz-sdd`も PyPI に登録していません。`pip install bitz-sdd`や`uv tool install bitz-sdd`を実行しないでください。」を足す。R1-2 の(1)の直しと合わせないと、今の試験はこの注意を問題にする

### R1-9 minor: TECH-005 の「起動するコマンドは`bitz`」が、`bitz-sdd`を含む節に残る

- 場所: `.spec/technical/TECH-005.md` §1 の最後の段落
- 根拠: 直した§1 は`bitz`と`bitz-sdd`の両方の導入を扱うが、「どの経路でも、起動するコマンドは`bitz`とする」のままで、`bitz-sdd`も`bitz`で起動すると読める。
  確かめた事実の文も、Antigravity では4つのうち2つだけを導入した（提案52 §6.2 の表）ことを書いていない
- 案: 「Core の CLI は、どの経路でも、起動するコマンドを`bitz`とする。」とし、確かめた事実に「（Antigravity は4つのうち2つ）」を足す。再承認を求める前に直すと、承認が1回で済む

### info（直さなくてよい）

- R1-10: `definition_tag`は`ref`だけを見る。定義に`sha`があり、`ref`と違うコミットを指しても`checked`になる（複製で確かめた）。TASK-107 では`sha`を使うので、TASK-108 の AC-02 の試験で、`sha`を残していないことを見るとよい
- R1-11: `skills-v`のタグがあるのに定義がまだない時、`--tag`を忘れると`skipped`、終了0になる。手順3と TASK-108 に使い分けは書いてある
- R1-12: `procedures-inventory.md`に、替えた「正本はADR-060、…提案30の…」（`plugins/bitz-quality/README.md`）と「詳細な規範は`.spec/technical/`」（`plugins/bitz-core/README.md`）の行がない。どちらも仕様書の URL に替わり、行き先はある
- R1-13: `plan.json`の`release-check-tests`の引数列は`tests/tools/test_*.py`を展開せずに持つ。シェルを通さずにそのまま実行すると、ファイルがないとして失敗した
- R1-14: 利用者に2つの版が見える。プラグイン`bitz-core`は 1.1.1、CLI は 1.1.0 である。README に説明はある。次に CLI の 1.1.1 を出すと、数字だけがそろい、中身は対応しない

## 依頼文の解釈への答え

- `spec/`と開発だけのパスを外し、残りを`KNOWN_PATHS`に挙げる: REQ-037 の Intent と ADR-116 の`Decision` 6 のとおりで、よい。13件を1つずつ見て、理由はどれも合っていた。`schemas.py`の2件は、wheel で同梱したファイルを読む
- REQ-035 AC-18 で、導入の手順の URL の全体だけを数えない: よい。`(…/BitzSkills#readme)`の完全な形だけを除き、ほかの URL は見つける例もある。AC-07 と両立させる最も狭い例外である
- リンクの件数を 447 から 448 に替える: よい。件数は、後から足した改訂の行を除いて数える。切れたリンクは別の検査で0件だった
- `bitz-sdd`を 0.22.1 とする: よい。`src/`の差は`__version__`の1行だけで、受入れの1209件が一致した
- TASK-107 の「入れ直した1系を外す時点」と、TASK-108 の「最後に導入を確かめたコミット」: どちらも1つに読める。ADR-116 の`Decision` 8 と`Decision` 4 に合う

## 場面の答え

- a. 1つに決まる。どのスキルも`https://github.com/BitzLabs/BitzSkills#readme`を案内する。Core が要る操作は止まり、`sdd-track`は未実施として残す。今の README には`bitz`の手順だけがあり、`bitz-sdd`は「まだ公開していない」と出る（TASK-108 で解ける）。
  ただし、`bitz-sdd`だけを入れた後は、`sdd-track`の案内が切れる（R1-3）
- b. 上げる版は1つに決まる。`bitz-quality`と`bitz-sdd`の両方で、2つの定義をそろえる。タグの前は`--target`が今の定義のタグと比べ、定義を進める PR では CI が前のタグと新しいタグの中身を比べる。
  複製で、版を上げない、`bitz-quality`だけを上げる、両方を上げる、を試し、2件の失敗、`bitz-sdd`の失敗、`checked`になった。`bitz-sdd`で直す所の一覧は足りない（R1-6）
- c. 版の一致は、`pyproject.toml`、`__init__.py`、`doctor.py`、`uv.lock`、`CHANGELOG.md`に決まり、`plugin.json`は入らない。タグの作成と push、Release は、対象のコミットを示した承認が要ると始めの段落で決まり、Gate C の条件も移す前と同じである。
  ワークフローの起動の承認は`AGENTS.md`を見ないと分からず（R1-5）、公開の後に改める所は1つに決まらない（R1-4）

## 要求との照合（証拠 `requirements`）

| 句 | 結果 | 根拠 |
|---|---|---|
| AC-03 | 満たす | 4つの組の名前、版、説明が一致。値を変えた写しで失敗する |
| AC-04 | 今の文書は満たす。試験に見逃しがある（R1-1） | 試験と別に、リポジトリに実在するパスとの一致を全ファイルで探し、外を指すものは0件。配布物だけを取り出して`quality_doc.py`の4つの操作と`github_setup.py --help`が動いた |
| AC-05 | 満たす | 4つとも、ルートの`LICENSE`と同じ |
| AC-06 | 満たす | 下の複製の結果。例外は R1-7 |
| AC-07 | 一部を満たさない（R1-3） | 7つのスキルに URL がある。`sdd-track`の`bitz`、`quality-review`の`bitz-sdd`がない |
| AC-08 | 今の文書は満たす。試験に見逃しがある（R1-2） | README の2つのコマンドは`v1.1.0`を指し、タグは手元にある |

- ADR-116 の`Decision` 3〜6 と 9 に反するものは見つからなかった。ADR-016、ADR-090、ADR-091 の`Notes`の範囲は、ADR-116 が挙げる範囲と一致する
- 移した公開の手順（証拠 `procedures-inventory`）: 移す前と後を機械で比べた。差は、`plugin.json`の版を外したこと、置き場の補い、リンクの階層、最後の1段落だけである。Gate C と承認の条件は緩んでいない。`AGENTS.md`も、どのタグにも承認が要ることを保つ。行き先のない手順はない
- 依存の向き（証拠 `arch-direction`）: `skills_release_rules.py`が読み込むのは`collections.abc`、`dataclasses`、`re`だけで、外殻から純粋核への一方向、循環なし。複雑度10超と引数の数の警告も0件
- 分岐（証拠 `branch-explanation`）: `RulesTests`だけで測り直し、51文、16分岐、通っていないもの0件

## 実行したもの

対象のコミットで実行した。断りのないものは終了0。

- `bitz context`、`check`、`verify TASK-105`: 対象のコミットのきれいな複製で、どれも`passed`、診断0件。作業ツリーでも`check TASK-105`と`check --full`（278文書）は`passed`
- `bitz-sdd lint`: `passed_with_warnings`（警告68件。用語56、ADR の大きさ12）。`doc build --check`: `passed`。`scope --base <基準>`: 範囲の外0件
- `tests/skills/`の全件: 546件 OK。`test_plugin_distribution.py`は14件 OK
- `tests/tools/`の全件: 309件、終了1。失敗は、TECH-005 が`draft`であることの1件だけ。`test_skills_release_check.py`は19件 OK
- `tests/bitz-sdd/`: 545件 OK。`fixtures/bitz-sdd`: 監査は問題0件、受入れは1209件が一致。fixture の差は版の値だけ（`expected.json`の944件と、道具と README の1行ずつ）
- 版の検査を、使い捨ての複製で: 定義なしは`skipped`。モードだけの変更と、前のタグへの後退は失敗。CI と同じマージコミットの`HEAD^1`は、定義の変更を見つけて`checked`。
- README の導入: `v1.0.1`と`v1.1.0`から手元で作った wheel を、一時の置き場に入れた。`--force`なしで版が替わり、`uv tool upgrade`では替わらず、取り除けた。`bitz-sdd`は、プラグインのディレクトリだけからは wheel を作れず、README の記述と合う

始めの1回は、一時ファイルの場所をリポジトリの中に向けたため、`tests/skills`、`tests/bitz-sdd`、受入れの2件が失敗した。作業場所がリポジトリの中にあることによるもので、対象の欠陥ではない。登録されたとおりの既定の場所で実行し直した結果が上の値である。

## 確認できなかった範囲

- 外の読み取りを使っていないので、`#readme`などの URL、GitHub の Release、リモートのタグ、Security のページで非公開の報告を受けられること、PyPI は見ていない
- AI の CLI への導入（TASK-107）と、CI の実行（PR がまだない）
- TECH-005 の再承認と、`draft`に戻す承認は、利用者のもので、記録（JOURNAL）でしか見ていない
- unit と arch の CI の検査（`plugins/bitz-core/src`に変更がなく、`bitz_sdd`は版の値だけ）は実行していない

## 読んだ資料と独立性

- 版（blob）: `agents/reviewer.md` c5fa837f5、`agents/review-process.md` 0957c0406、`reviewer-conduct.md` 2d85de6c4、`quality-review`の`SKILL.md` 25e9bb747、`independence-and-evidence.md` 0d8d3feb8、`structure-and-tests.md` 17b0ab901、`plan.json` 56bcc092b。
  ほかに、TASK-105〜TASK-108、REQ-037、ADR-016、ADR-090、ADR-091、ADR-116、提案52 §6〜§8、差分の全体（fixture の期待値は集計）
- 写されていたもの: 利用者の短い発言4件、出所の決まらない文1件、個人とプロジェクトの規則、メモの一覧、Git の状態とコミットの題名。対象が合格だという評価はない
- 依頼文の「再承認で通る見込み」は合格を期待させる書き方だが、範囲は TECH-005 の1件だけで、自分で実行して確かめた
