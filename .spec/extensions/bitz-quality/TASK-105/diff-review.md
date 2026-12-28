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

## 第2回（2026-12-28、差分の再レビュー）

- 対象: 05fc2f04b3be488f06136ebff381994450f694f6。基準: 448e3ed8ff722c66bc66cc4e74716e2b470f6d56。前の回の対象: f07e27106145d1c2db1b8552ef103173ed84e769。作業ツリーの未追跡は、この回の依頼文だけ
- 判定: `not_ready`。critical 0、major 2、minor 4、info 3
- 独立: 会話を継がずに始めた新しい担当。リスク帯は Q2 でよいと考える
- 今の文書に、別のものを入れさせる手順と、外を指す参照は見つからなかった。major の2件は、どちらも AC-08 の試験の見逃しで、前の版の試験が見つけた悪い手順を、直した試験が通す

### R2-1 major: 日本語の直後に続く導入のコマンドを、見つけなくなった（AC-08、前の版からの後退）

- 場所: `tests/skills/test_plugin_distribution.py`の`INSTALL`の先頭の`\b`
- 根拠: Python の`\b`は、日本語の文字も語の文字として扱う。日本語の直後の`uv`や`pip`の前には境目がないので、コマンドの始まりに当たらない。第1回の R1-1 と同じ原因が、直した別の式に入った。
  README の写しへ1行ずつ足し、前の版と今の版の`install_problems`を比べた。次はどれも、前の版は見つけ、今の版は0件だった
  - `導入はuv tool install bitzで行う`、`次にpip install bitzを実行します`
  - `導入するにはuv tool install "git+https://github.com/BitzLabs/BitzSkills@main#subdirectory=plugins/bitz-core"を実行します`（`plugins/bitz-core/README.md`に足しても同じ）
- 具体例: TASK-108 で README に手順を書く時、引用符を付けずに上の形で書くと、`main`の先端か PyPI の別のプロジェクトを入れさせる手順が、CI を通って配られる
- 案: 先頭の`\b`を`(?<![A-Za-z0-9_-])`に替え、上の例を`test_ac08_detects_bad_commands`の形（引用符のない文）に足す
- 案の確認: R2-2 の案と合わせた写しで試した。上の例を見つけ、今の文書は0件、この試験のファイルの16件は通った

### R2-2 major: 同じ行の後ろに「実行しない。」があると、どの導入のコマンドも通る（AC-08、前の版からの後退）

- 場所: 同じファイルの`install_commands`（`re.search(r"実行しない(?:でください)?。", line[match.end():])`）
- 根拠: 注意かどうかを、行の残りの全体から探し、コマンドの形も見ない。文書は1つの段落を1行で書くので、導入の文の後に別の注意の文が続くと、導入のコマンドまで注意とみなす。次はどれも、前の版は見つけ、今の版は0件だった
  - `` `uv tool install "git+https://github.com/BitzLabs/BitzSkills@main#subdirectory=plugins/bitz-core"`で入れます。PyPI の `pip install bitz` を実行しないでください。 ``
  - 同じ形で、ほかの所有者の URL、`uv tool install bitz-sdd`、定義がない時の`claude plugin install bitz-sdd@bitzskills`
- 具体例: ルートの README の「CLI `bitz`」の段落は、1行の終わりが「実行しないでください。」である。その行の前の方に導入の手順を足すと、何を指していても試験は通る
- 案: 注意とするのは、コマンドが`(?:pip install|uv tool install) bitz(?:-sdd)?`に完全に一致し、同じ文の中（`[^。]*実行しない(?:でください)?。`）で打ち消している時だけにする。上の例を`test_ac08_warnings_are_not_instructions`に足す
- 案の確認: R2-1 の案と合わせた写しで試した。上の例と、「…で入れ、`pip install bitz`は実行しない。」のように1つの文に並ぶ形も見つけた。今の文書は0件、16件は通った

### R2-3 minor: コマンドの始まりの一覧と、調べるファイルに、必要なものが足りない（AC-08）

- 場所: 同じファイルの`INSTALL`、`install_problems`の先頭の条件
- 根拠: 依頼文は、一覧にない道具を見つけられないことを限界とする。考え方はよいが、次は身近で、一覧に要る
  - `pip3 install bitz`、`uv run --with bitz bitz check`、空白が2つの`uv  tool install bitz`は0件だった（前の版も同じ）
  - `git clone --branch main https://github.com/BitzLabs/BitzSkills`も0件だった。ADR-116 の`Decision` 2 は、定義を読めない CLI（Antigravity）に、タグを取り出したディレクトリを指す手順を示すとする。
    この経路のタグが定義と同じかを、今の試験は見ない。`agy plugin install <ディレクトリ>`は許す形にもないので、TASK-108 で必ず足すことになる
  - AC-08 の終わりの文は「プラグインの中のファイル」に版を書いた手順を置かないとするが、試験は`spec/`と、`.yml`、`.txt`、`.sh`を見ない。`plugins/bitz-sdd/spec/README.md`に`@main`の手順を足した写しは0件だった
- 影響: 今の配布物の全ファイルを探し、当たるものは0件だった。この変更では抜けにとどまる
- 案: `pipx?`を`pip(?:3|x)?`にし、`uv run --with`、`git clone`を足し、空白を` +`で受ける。`plugins/`の中では、`read_at_run_time`によらず、すべての文章のファイルを見る。Antigravity の許す形は TASK-108 で足すと、TASK-108 に書く。`pip3`だけ、写しで確かめた

### R2-4 minor: Core の公開の後に改める所の一覧に漏れがあり、修正版とプラグインの版の関係が1つに読めない（場面 b、R1-4 の残り）

- 場所: `agents/release.md`の「Core の CLI」の最後の段落と箇条書き
- 根拠: 版の数字を`plugins/`の全体から探して、一覧と比べた
  - 一覧にないもの: `plugins/bitz-sdd/README.md:42`（「bitz-core 1.0.0の公開CLI」）、`plugins/bitz-core/`の2つの`plugin.json`の説明（「Bitz Core 1.1 CLI」）、`plugins/bitz-core/skills/bitz-core/references/operations.md:5`（「Core 1.1の公開CLIを利用する手順」）
  - 「3番目の数字だけの修正版では変えない」は、文の並びから、プラグインの版も上げないと読める。しかし、Core の 1.1.2 は`plugins/bitz-core/`の`pyproject.toml`などを変えるので、次の組合せのタグでは、`bitz-core`のプラグインの版を上げないと検査が失敗する（複製で、`pyproject.toml`の版だけを変えて確かめた。終了1）
  - `plugins/bitz-core/README.md`は wheel の説明に入る。1.1.2 の wheel も「Core 1.1.0 の CLI」と名乗る
  - 1.2.0 では、README は`main`に入った時に 1.2.0 を示すが、導入済みのスキルは、次の組合せのタグまで「対応範囲はCore 1.1」のままである。組合せのタグで公開することが書かれていない
- 具体例: 1.2.0 を公開し、一覧のとおりに直す。配る`bitz-core`の説明は「Core 1.1 CLI」のまま残り、利用者は README の 1.2.0 と、手元のスキルの 1.1 の食い違いを見る
- 案: 一覧に上の3つを足す。段落の終わりを「3番目の数字だけの修正版では、使える範囲の文を変えない。どの版でも、`plugins/bitz-core/`のファイルが変わるので、次の組合せのタグまでにプラグイン`bitz-core`の版を上げる。使える範囲を改めたら、組合せのタグで公開する。」とする。
  `plugins/bitz-core/README.md`の3行と19行は、「Core 1.1」と書けば修正版ごとの直しが要らない。案の文は試していない

### R2-5 minor: TECH-005 が、`bitz-sdd`の Git の下限を ADR-091 に従うとするが、ADR-091 に書かれていない（R1-9 の直しで生じた）

- 場所: `.spec/technical/TECH-005.md` §1 の最後の段落
- 根拠: 「対応する実行環境、配布物名、Gitの下限のバージョンは、…`bitz-sdd`では ADR-091 に従う」とある。ADR-091 の`Decision` 2 には、CPython、OS、配布物名、依存があるが、Git の記述は全文に1つもない。`plugins/bitz-sdd`の README と`01_共通契約.md`にも下限は見つからなかった
- 具体例: 導入する人が`bitz-sdd`に要る Git の版を調べると、示された先に答えがない
- 案: 「対応する実行環境と配布物名は、`bitz`では ADR-045、`bitz-sdd`では ADR-091 に従う。Gitの下限のバージョンは ADR-045 に従う。」とする。`bitz-sdd`の下限を Core と同じとしてよいかは、司令塔が確かめる。再承認を求める前に直すと、承認が1回で済む

### R2-6 minor: 最上位のファイルと、リンクでない形の隣のプラグインへの参照を見つけない（AC-04）

- 場所: 同じ試験の`REPOSITORY_PATH`と`LINK`
- 根拠: 次を`plugins/bitz-core/README.md`に足した写しは、どれも0件だった（前の版も同じ）。`` `../../../AGENTS.md` ``、`[x](../../../AGENTS.md "t")`、`[x]: ../../../README.md`、`` `../bitz-quality/README.md` ``、`` `.github/ISSUE_TEMPLATE/bug.md` ``
- 影響: 今の配布物では、`../`でプラグインの外へ出るパスを試験と別に全ファイルで探し、0件だった
- 案: `(?:\.\./)+`で始まるパスを、置き場の名前によらず取り出し、`LINK`と同じ計算で、プラグインの外に出れば問題にする。試していない

### info（直さなくてよい）

- R2-7: 正しい文も落とす。`` `pip install bitz` を使わないでください。 ``、「。」のない`実行しないでください`、2つの注意を途中で折り返した文、`` `uv tool install`は版を指して使います。 ``、`--force`を付けた正しいコマンド、終わりに注釈の付いたコマンドは、どれも失敗になる。
  落ちる時は文が示され、書き方を替えれば済むので、見逃すより安全である。失敗の文に、通る注意の書き方を添えると迷わない
- R2-8: `plugins/bitz-core/README.md:71`の「対応範囲はCore 1.0」は、同じ README の13行（CLI 1.1.0）と、スキルの本文（Core 1.1）に合わない。基準版からある
- R2-9: `procedures-inventory.md`に、`plugins/bitz-core/README.md`の「詳細な規範」の行がまだない（R1-12 の2つのうちの1つ）。`rounds.md`は直したとする。行き先はある。また、`WITHOUT_CLI`のスキルに`bitz-sdd`の使用を足した写しは0件で、CLI を使わないことを試験は確かめない。今の3つのスキルは、どちらも使っていない

## 第1回の所見の確認（第2回）

| 所見 | 結果 |
|---|---|
| R1-1 | 解消。基準版の実物を見つける。前の版が見つけたもので、見つけなくなったものは、基準版の全ファイルで0件 |
| R1-2 | 挙げた例はすべて見つける。直しで、R2-1 と R2-2 の見逃しが生じた |
| R1-3 | 解消。案内の文を1つずつ取り除いた写しで、CLI ごとに失敗する |
| R1-4 | 一部が残る（R2-4） |
| R1-5、R1-6、R1-7、R1-10、R1-11、R1-13 | 解消。`plugin.json`を消した複製は終了2。3つの README の見出しに版はない。挙げた版の置き場は、この変更で実際に替えた所と一致する |
| R1-8 | 登録していないことを書いた。解消とする |
| R1-9 | 起動するコマンドは直った。Git の下限で R2-5 が生じた。Antigravity の範囲は、提案52 §6.2 の「独立の担当が4つとも導入できることを確かめた」と合うので、変えない扱いでよい |
| R1-12 | 1行が残る（R2-9） |
| R1-14 | ADR-116 の`Decision` 5 のとおりで、変えない扱いでよい |

## 依頼文の解釈への答え（第2回）

許す形だけを通す作りはよい。前の版より、見つける悪い形は大きく増えた。始まりの一覧にない道具を見つけられないことも、限界として受け入れられる。
ただし、一覧に当たるはずのコマンドを見つけない（R2-1）、見つけたコマンドを注意とみなして通す（R2-2）は、この限界に入らない。一覧に足すものは R2-3 に書いた。

## 場面の答え（第2回）

- a. 1つに決まる。`sdd-track`は`bitz-sdd plan status`を実行し、`EXT-CORE-UNAVAILABLE`と終了3を受ける。`extension-cli.md`の手順2により、Core の`bitz`がないか版が合わないことと、ルートの README の導入の手順を示し、進捗は未実施と伝える。README には今、`bitz`の手順がある。
  Core をない場所に向けて、`plan status`、`plan next`、`lint`、`links`、`doc build --check`、`scope`、`task done`を動かし、どれも同じ診断になった。`ids next`と`report --stale`は Core なしで動いた
- b. ルートの README を改めることは、どちらも決まる
  - 1.1.2: README の版とコマンドだけを改める。使える範囲の文と、このリポジトリの作業に使う版は変えない。プラグイン`bitz-core`の版を上げるかは、文だけでは1つに決まらない（上げる必要がある。R2-4）
  - 1.2.0: README、使える範囲と版の一覧、固定した複製と`AGENTS.md`の実行体の節を改め、変えたプラグインの版を上げる。一覧に3か所の漏れがあり、組合せのタグで公開することが書かれていない（R2-4）。
    README だけを 1.2.0 にした写しは、AC-08 の試験が失敗し、スキル`bitz-core`の範囲の直しと一緒なら通った

## 要求との照合（証拠 `requirements`、第2回）

| 句 | 結果 | 根拠 |
|---|---|---|
| AC-03、AC-05 | 満たす | 試験が通り、前の回から版と説明の変更はない |
| AC-04 | 今の文書は満たす。試験に見逃しがある（R2-6） | 試験と別の走査で、外を指すものは0件 |
| AC-06 | 満たす | 下の複製の結果 |
| AC-07 | 満たす | 12の組の案内を読み、`sdd-track`の動きを実行して確かめた |
| AC-08 | 今の文書は満たす。試験に見逃しがある（R2-1、R2-2、R2-3） | 導入のコマンドは、ルートの README の2つと、TECH-005 の手元の wheel の例だけ。タグ`v1.1.0`は手元にある |

- ADR-116 の`Decision` 3〜6 と 9 に反するものは見つからなかった
- 移した手順（証拠 `procedures-inventory`）: 前の回からの差は、確認と承認を足したものだけで、緩んだ条件はない
- 依存の向き（証拠 `arch-direction`）: `skills_release_rules.py`が読み込むのは`collections.abc`、`dataclasses`、`re`だけ。外殻から純粋核への一方向で、循環なし。複雑度10超と引数の数の警告は0件
- 分岐（証拠 `branch-explanation`）: `RulesTests`だけで測り直し、51文、16分岐、通っていないもの0件

## 実行したもの（第2回）

対象のコミットで実行した。断りのないものは終了0。きれいな複製と書いたものは、対象のコミットを取り出した使い捨ての複製で実行した。

- 作業ツリーで、`bitz check TASK-105`と`check --full`（278文書）は`passed`。`bitz-sdd lint`は`passed_with_warnings`（警告68件。用語56、ADR の大きさ12）。`doc build --check`は`passed`。`scope --base <基準>`は範囲の外0件
- 作業ツリーで、`test_plugin_distribution.py`は16件 OK、`test_skills_release_check.py`は OK
- きれいな複製で、`bitz context`、`check`、`verify TASK-105`はどれも`passed`、診断0件
- きれいな複製で、`tests/skills/`は548件 OK。`tests/bitz-sdd/`は545件 OK。`tests/tools/`は309件、終了1で、失敗は TECH-005 が`draft`であることの1件だけ
- きれいな複製で、`fixtures/bitz-sdd`の監査は問題0件、受入れは1209件が一致
- 版の検査を、タグと定義を置いた使い捨ての複製で: 変更なしは`checked`、Core の版だけの変更は失敗（終了1）、`plugin.json`の削除は比べられない（終了2）
- 前の版と今の版の試験を、同じ入力で比べた（導入のコマンド33種、参照28種、基準版の全ファイル）

## 確認できなかった範囲（第2回）

- 外の読み取りを使っていないので、`#readme`などの URL、GitHub の Release、リモートのタグ、PyPI は見ていない
- AI の CLI への導入（TASK-107）と、CI の実行（PR がまだない）
- TECH-005 の再承認と、`draft`に戻す承認は、利用者のもので、記録でしか見ていない
- 選ばなかった見方のうち、「記録を事実と突き合わせる」は、処置と試験の件数だけを見た。「悪い読み方を探す」は、`agents/release.md`と TECH-005 §1 だけで行った

## 読んだ資料と独立性（第2回）

- 版（blob）: `agents/reviewer.md` c5fa837f5、`agents/review-process.md` 0957c0406、`reviewer-conduct.md` 2d85de6c4、`quality-review`の`SKILL.md` 25e9bb747、`independence-and-evidence.md` 0d8d3feb8、`structure-and-tests.md` 17b0ab901、`plan.json` 56efc0b92。
  ほかに、TASK-105、TASK-108、REQ-037、ADR-045 と ADR-091 の`Decision`、ADR-116、提案52 §6.2 と §6.3、前の回の所見、前の回の対象からの差分の全体
- 写されていたもの: 利用者の短い発言4件、出所の決まらない文1件、個人とプロジェクトの規則、メモの一覧、Git の状態とコミットの題名。対象が合格だという評価はない

## 第3回（2026-12-28、差分の再レビュー）

- 対象: 58b6f1e3601ca753212d5f2beebc7b7198d13a38。基準: 448e3ed8ff722c66bc66cc4e74716e2b470f6d56。前の回の対象: 05fc2f04b3be488f06136ebff381994450f694f6。作業ツリーの未追跡は、この回の依頼文だけ
- 判定: `ready_with_conditions`。critical 0、major 0、minor 1、info 1
- 担当: 第2回の続き。頼む側と作業者の会話は継いでいない。R2-1 の案（始まりの条件）はそのまま採られ、R2-2 は担当の案と違う、より狭い形で直された。自分の案も、作った側の案と同じ入力で確かめた

### 条件

| 担当 | 内容 | いつまでに |
|---|---|---|
| 司令塔と利用者 | TECH-005 の直した文について利用者の再承認を得て`approved`に戻し、`tests/tools`を実行して、今失敗している1件が通ることを確かめる | `main`に統合する前（TASK-105 の完了条件） |

### R3-1 minor: 導入のコマンドの始まりに、まだ見つけない書き方がある（AC-08、R2-3 の残り）

- 場所: `tests/skills/test_plugin_distribution.py`の`INSTALL`
- 根拠: ルートの README と`plugins/bitz-core/README.md`へ1つずつ足した写しで、次は0件だった
  - 空白が2つかタブの`uv  tool install bitz`、`` `uv tool ``と`` install bitz` ``の間で改行した形、`uv run --with bitz bitz check`、`claude plugins install …`、`pip3.12 install bitz`、`gh repo clone …`。前の2つの版も同じ
  - 引用符を付けず、強調の`_`で囲んだ`_uv tool install bitz_`。第1回の対象の版は見つけたが、先頭の条件に`_`が入って見つけなくなった。`major`としないのは、この書き方で手順を書くことがまずないためである
- 影響: 今の配布物に当たるものはない。普通に書く形（コードの囲み、引用符、日本語の直後、表、箇条書き）は、下のとおりすべて見つける
- 案: 先頭の条件を`(?<![A-Za-z0-9])`にし、`uv`の中の空白を`\s+`で受け、`run\s[^\n`]*--with[ =]bitz`を足す
- 案の確認: 写しで試した。空白、改行、`--with bitz`、`_`の4つを見つけ、今の文書は0件、このファイルの16件は通った。`--with`だけでは、`plugins/bitz-quality/README.md`の`--with jsonschema`の5つに当たるので、`bitz`まで含める

### R3-2 info: 修正版の wheel の説明とスキルの本文は、1.1.0 と書いたまま残る

- 場所: `plugins/bitz-core/README.md`の3行、13行、19行、SDD の3つのスキルの本文（「bitz-core 1.1.0の公開CLI」）
- 根拠: `agents/release.md`は、3番目の数字だけの修正版では、使える範囲の文を改めさせない。答えは1つに決まるので、直さなくてよい。1.1.2 の wheel も「Core 1.1.0 の CLI」と名乗ることだけを知らせる。「Core 1.1」と書けばなくなる

## 第2回の所見の確認（第3回）

| 所見 | 結果 |
|---|---|
| R2-1 | 解消。日本語の直後のコマンドを見つける |
| R2-2 | 解消。注意として除くのは、実在する2つの文の全体だけになった。同じ行に注意が続く形も、打ち消しの文を付けた形も見つける |
| R2-3 | ほぼ解消。`pip3`、`git clone`、`spec/`、`.yml`、`.sh`、`pyproject.toml`を見る。残りは R3-1。Antigravity の手順は、今は必ず失敗するので、TASK-108 で許す形を足すまで見逃さない |
| R2-4 | 解消。下の場面 b |
| R2-5 | 解消。`bitz-sdd`の Git の下限を書かない。ADR-091 には実行環境と配布物名があり、示した先と合う |
| R2-6 | 解消。親のディレクトリをたどる参照を、リンクでない形でも見つける。プラグインの中の`../`は通る。`` `.github/ISSUE_TEMPLATE/bug.md` ``は見つけないが、導入先のファイルとしても使う名前なので、このままでよい |
| R2-7 | 変えない扱いでよい。落ちる時は文が示され、書き方を替えれば済む |
| R2-8、R2-9 | 解消。スキルの対応範囲は、スキルの本文と同じ「Core 1.1」になった。一覧に行が足された。`github-pr`に`bitz-sdd scope`か`bitz check`を足した写しは失敗する |

## 前の版との比較（第3回）

悪い導入のコマンド15種を21の書き方に入れた315件と、ほかの12件を、2つの README へ1つずつ足し、第1回、第2回、この回の対象の試験で比べた。

- 315件のうち、この回の版が通したのは、強調の`_`の形（R3-1）と、実在する注意の文そのものになった1件（正しい）だけである
- 第1回か第2回の対象の版が見つけて、この回の版が見つけないものは、`_`の形だけである
- 参照15種では、前の版が見つけて、この回の版が見つけないものは0件

## 場面 b の答え（第3回）

1つに決まる。どちらも、公開の後に別の変更で改め、組合せのタグで公開する。

- 1.1.2: ルートの README の`bitz`の版とコマンドを改め、プラグイン`bitz-core`の版を上げる。使える範囲の文と、このリポジトリの作業に使う版は変えない
- 1.2.0: 上の2つに加え、示された`grep`で版を書いた所を挙げ、使える範囲を示すものを改め、変えたプラグインの版を上げる。このリポジトリの作業に使う版は、`agents/skills.md`の「版と更新」に従って別の TASK で進める。
  `grep`を実行し、73行が出た。第2回で漏れを示した3か所を含む。`1.1`か`1.1.0`と書く所を別に全部探して比べ、`plugins/`の文書とスキルで漏れた所は、版の値そのものと、結果の形の版だけだった。
  ルートの README の3行は出ないが、「どの版でも」の項で改める。「Core 1.1 以上」のように機能の下限を示す所は、使える範囲ではないので変えないと読める

## 要求との照合（証拠 `requirements`、第3回）

- AC-03〜AC-08 を、今の文書はすべて満たす。前の回からの配布物の差は`plugins/bitz-core/README.md`の2行だけで、`plugin.json`、`LICENSE`、ほかのプラグインは変わっていない
- AC-08 の試験は、普通に書く形の悪い手順を見つける（残りは R3-1）。AC-04 と AC-07 の試験に、新しい見逃しは見つからなかった
- ADR-116 の`Decision` 3〜6 と 9 に反するものは見つからなかった
- 移した手順（証拠 `procedures-inventory`）: 行き先のない手順と、緩んだ条件はない。この回の`agents/release.md`の変更は、公開の後の段落だけである
- 依存の向き（証拠 `arch-direction`）: 版の検査の道具と純粋核は、前の回から変わっていない。純粋核が読み込むのは標準の3つのモジュールだけで、循環なし
- 分岐（証拠 `branch-explanation`）: `RulesTests`だけで測り直し、51文、16分岐、通っていないもの0件

## 実行したもの（第3回）

断りのないものは終了0。

- 作業ツリーで、`bitz check TASK-105`と`check --full`は`passed`。`bitz-sdd lint`はエラー0件、警告68件（前の回と同じ数）。`doc build --check`は`passed`。`scope --base <基準>`は範囲の外0件
- 作業ツリーで、`test_plugin_distribution.py`は16件 OK、`test_skills_release_check.py`は19件 OK
- 対象のコミットのきれいな複製で、`bitz context`、`check`、`verify TASK-105`はどれも`passed`。`tests/skills/`は548件 OK、`tests/bitz-sdd/`は545件 OK、`fixtures/bitz-sdd`は監査の問題0件と1209件の一致
- 同じ複製で、`tests/tools/`は309件、終了1。失敗は TECH-005 が`draft`であることの1件だけ

## 確認できなかった範囲と独立性（第3回）

- 外の読み取りを使っていないので、URL、GitHub の Release、リモートのタグ、PyPI は見ていない。AI の CLI への導入（TASK-107）と CI の実行も、まだない
- TECH-005 についての利用者の承認は、記録でしか見ていない
- 選ばれなかった見方のうち、「悪い読み方を探す」は`agents/release.md`の直した段落だけで行い、「記録を事実と突き合わせる」は、第2回の処置と`evidence/tests.txt`だけを見た
- 読んだ手順の版は、第2回と同じである（`agents/reviewer.md`、`agents/review-process.md`、固定した複製、`plan.json`に差がないことを確かめた）
- 写されていたもの: 利用者の短い発言4件と、出所の決まらない文1件（第2回と同じもの）。対象が合格だという評価はない

## 最終の証拠（2026-12-28、第4回）

- 対象: 5e912195578c95231c5bb79c7a2fec2f320ad072。前の`review.json`の対象: 58b6f1e3601ca753212d5f2beebc7b7198d13a38
- 判定: `ready_with_conditions`。critical 0、major 0、minor 1、info 1（どちらも第3回から残るもので、新しい所見はない）。条件は R3-1 の1件で、段階の通過を止めない
- 担当: 新しい担当。前の担当の会話も、頼む側と作業者の会話も継いでいない

### 条件

| 担当 | 内容 | いつまでに |
|---|---|---|
| 司令塔 | R3-1 を限界として受け入れる扱いを続けるか、第3回の案で`INSTALL`を直すかを決める。直すまでは、プラグインの README の導入の文を変える時に、人が読んで確かめる | 次にプラグインの README か`INSTALL`を変える時。今の公開と段階の通過の前には要らない |

`review.json`の検査が、未解決の`minor`に条件を求めるので、`ready`とせず条件に書いた。

### 前の回に残ったもの

| もの | 今 |
|---|---|
| 条件（TECH-005 の再承認と`tests/tools`の再実行） | 満たされた。2f3be7886 で、状態の1行だけが`approved`に変わった。`main`の統合の3つのコミット（4dbb406fa、0b2fc389e、2140aaced）で、どれも`approved`である。対象のコミットで`tests/tools`の309件が通った。その後の改訂（1f35c9493 で`draft`、59237ba60 で`approved`）は TASK-108 のもので、変わったのは確かめた CLI の2文だけである |
| R3-1 minor | 一部が解消した。下の節 |
| R3-2 info | 変わらない。`plugins/bitz-core/`に差がない。直さなくてよい |

### R3-1 minor: 導入のコマンドの始まりに、まだ見つけない書き方がある（AC-08、第3回から）

- 場所: `tests/skills/test_plugin_distribution.py`の`INSTALL`（第3回から変わっていない）
- 今の状態: 残った書き方8つを、ルートの README と`plugins/bitz-core/README.md`へ1つずつ足した写しで確かめた。
  - ルートの README: `install_problems`はどれも0件だが、TASK-108 で加わった AC-01 の試験（`guide_problems`）が6つを見つける。残るのは、引用符で囲んだ`pip3.12 install bitz`と、強調の`_`で囲んだ形の2つである
  - プラグインの README: 8つとも見つけない
- 影響: 今の配布物に当たるものはない。`rounds.md`の第3回の処置は、限界として受け入れるとしている
- 案: 第3回の案のままでよい（この回では案を試していない）

### 完了条件との照合

| TASK-105 の完了条件 | 今の対象での結果 |
|---|---|
| AC-03〜AC-08 の試験の登録と検証の記録 | 満たす。REQ-037 の`tests`から消えた AC はなく、AC-01 と AC-02 が加わった。きれいな複製の`bitz verify TASK-105`は`passed`（23件と19件）。3f83ed482 の検証の記録も`passed`で、そこから対象までの差は検証の記録4つだけである |
| どの試験も、違反を1つ入れた写しで失敗する | 満たす。実際のファイルを1か所ずつ変えた写しで、AC-03（版の不一致）、AC-04（新しい「気付きを残す」の節に`docs/`への参照）、AC-05（`LICENSE`の最後の行）、AC-07（案内の URL）、AC-08（`@main`）のどれも失敗し、変えない写しは23件が通った。AC-06 は下の節 |
| 行き先のない手順がない | 満たす。`agents/`の差は、`agents/release.md`の手順7に1文が加わっただけで、消えた条件はない。行き先の一覧で「公開した時に書く」とした`bitz-sdd`の CLI の手順は、ルートの README にある |
| TECH-005 が`approved` | 満たす |
| Core のソースに変更がなく、`bitz-sdd`のソースは版の値だけ | 満たす。TASK の基準 448e3ed8f との差は`plugins/bitz-sdd/src/bitz_sdd/__init__.py`の1行だけで、`.agents/`の差もない |
| 前からある試験と fixture | 満たす。下の「実行したもの」 |
| `critical`と`major`が残っていない | 満たす |

### 後の作業で壊れた所がないか

- `plugins/`の差は、気付きの書き方の3か所（`extension-cli.md`、`sdd-track`の本文と版）だけである。外を指す参照はなく、CLI がない時の案内も変わっていない。プラグインの版は 0.22.1 のままだが、変えたのは最初の組合せのタグ（0b2fc389e）の前なので、上げ忘れではない。タグと対象の間で`plugins/`の差は0である
- AC-08 の許す形に、Antigravity の2つの形（公開したタグの`git clone --branch`と、取り出した場所の`agy plugin install`）が加わった。悪いコマンド31種を21の書き方にし、3つの文書へ1つずつ足した1953件で、第3回の試験と今の試験を比べた。見つけないものは、どちらも強調の`_`の形の66件だけで、今の試験だけが見逃すものは0件だった。許す形7種は、ルートの README では通り、プラグインの README では問題になる
- 試験の土台は「今の文書の問題が0件」であることを先に確かめる形になり、公開の後も負の例が空振りしない
- `tests/bitz-sdd/test_skill_commands.py`のコマンドの取り出し方が変わった。`plugins/bitz-sdd/skills/`のすべての文書で前の式と比べ、取り出す位置に差はなかった
- 文書に「まだ公開していない」という古い文は残っていない（`plugins/`、`agents/`、`AGENTS.md`、ルートの README、TECH-005、関わる ADR を検索した）

### 版の検査を、実際のタグで動かした結果（AC-06）

定義とタグが置かれ、初めて実物で確かめられるようになった。使い捨ての複製で、実際の`skills-v0.1.0`と比べた。

| 場面 | 結果 |
|---|---|
| 対象のコミット（変更なし） | `checked`、終了0 |
| `plugins/bitz-quality/schemas/`だけを変えた | `failed`、終了1。`bitz-quality`と`bitz-sdd`の上げ忘れを示す |
| 上げ忘れたまま、定義を新しいタグに進めた（`--definition-change`） | `failed`、終了1。前のタグから比べている |
| 2つの版を上げた | `checked`、終了0 |
| 定義が、ないタグを指す | `error`、終了2 |
| `bitz-github`の README だけを変えた | `failed`、終了1 |

最初の公開の変更（基準版に定義がない）は`skipped`、終了0で、REQ-037 の AC-06 のとおりである。

### 証拠の扱い

前の証拠は`revalidated`とせず、すべて今の対象で採り直した。関係する試験と要件の文書が変わり、「影響がない」場合に当たらないためである。

- `requirements`: AC-03〜AC-08 と ADR-116 の`Decision` 3〜6 と 9 に照らして差分をすべて読んだ。反するものはない
- `procedures-inventory`: 上の照合のとおり。元の README の行と`agents/release.md`を読み比べた
- `distribution-tests`、`release-check-tests`、`sdd-regression`: 下の実行
- `arch-direction`: `tests/tools/`に差はない。純粋核が読み込むのは`collections.abc`、`dataclasses`、`re`だけで、循環はない
- `branch-explanation`: `RulesTests`だけで測り直し、51文、16分岐、通っていないもの0件。`evidence/branch-coverage.txt`の純粋核の行と同じである
- `quality-plan`: 前の対象の時と同じ内容で、今の対象にも当てはまる

`fixtures/bitz-sdd/`、`plugins/bitz-sdd/src/`、`plugins/bitz-core/`、版の値には差がないので、受入れの fixture は再実行しなくてよいと判断した。ただし、安く実行できるので実行した。`tests/bitz-sdd/`には差が1件ある（上の取り出し方）ので、「差がない」とは言えず、再実行が要る。全件を実行した。

### 実行したもの（最終の証拠）

対象のコミットのきれいな複製で実行した。断りのないものは終了0。

- `bitz context`、`check`、`verify TASK-105`、`check --full`: どれも`passed`、診断0件
- `bitz-sdd lint`: エラー0件、警告68件（第3回と同じ数）。`doc build --check`: `passed`、更新0件。導入済みの 0.22.0 と、このリポジトリの 0.22.1 の両方で同じ
- `tests/skills/` 558件、`tests/tools/` 309件、`tests/bitz-sdd/` 545件: すべて OK。`fixtures/bitz-sdd`: 監査の問題0件、1209件が一致
- 作業ツリーで、`bitz-sdd scope`は範囲の外0件
- 作業ツリーの`bitz check TASK-105`は`failed`になる（始めの状態では調べていない）。診断は`SPEC-TASK-BOUNDARY-001`だけで（調べた時は5件。ほかの担当が書くと増える）、どれもコミットしていない TASK-107 と TASK-108 の記録を指す。
  TASK-105 の問題ではなく、対象のコミットのきれいな複製では`passed`である。`check --full`は作業ツリーでも`passed`
- `git ls-remote origin`: `skills-v0.1.0`は 0b2fc389e、`v1.1.0`は 2fc12ceb6 を指し、手元のタグと同じ
- `gh run view 52208153394`: `main`の 2140aaced への push で`success`。対象のコミットの CI ではない。2140aaced と対象の間に、`plugins/`、`tests/`、`fixtures/`の差はない

### 確認できなかった範囲と独立性（最終の証拠）

- TECH-005 の2回の再承認と、タグの承認は、記録とコミットの文でしか見ていない
- 許された外の読み取りは2つだけなので、README の URL、Release、PyPI は開いていない。AI の CLI への導入は TASK-107 と TASK-108 の範囲で、この回では見ていない
- 対象のコミットの CI はまだない
- 選んだ見方は、前の版と比べる、自分で再現する、の2つ。「壊して確かめる」を、AC ごとに1つ加えた。「悪い読み方を探す」と「記録を事実と突き合わせる」は、手順7と完了条件の照合に限った
- 写されていたもの: 利用者の短い発言8件、出所の決まらない文1件、規則、メモの一覧、Git の状態とコミットの題。対象が合格だという評価はない。依頼文に、合格を期待させる書き方はない
- 読んだ手順の版: `agents/reviewer.md` c5fa837f5、`agents/review-process.md` 0957c0406、`agents/verification.md` 78d3b0224、`quality-review`の`SKILL.md` 25e9bb747、`reviewer-conduct.md` 2d85de6c4、`independence-and-evidence.md` 0d8d3feb8、`evidence-record.md` d13ce6956
