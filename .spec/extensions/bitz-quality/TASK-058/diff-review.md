# TASK-058 レビューの所見

担当の言葉のまま写し、手元の絶対パスだけを、リポジトリからの相対パスに直した。

## 1回目

# TASK-058 実装のレビュー（1回目）

- 対象: `9ae29deaeb86edba7a76d7c5d7f984ea071719a1`（作業ツリーの変更なし）。基準: `05fa5d7e1d9b615ef724d1ea34b217780974f4f9`
- 担当: 新しい担当。作業者の会話は引き継いでいない。起動の時に、利用者から司令塔への短い指示の写しが付いていたが、判定の根拠にしていない
- 読んだ手順（blob の ID）: `.agents/skills/quality-review/SKILL.md`（`a8cde48262e48cabd8b2dff774acc3ac75dba05c`）、`.agents/skills/quality-review/references/independence-and-evidence.md`（`532e0e49752cf633d885265493dfa656fd847b9f`）、`.agents/skills/quality-plan/references/structure-and-tests.md`（`17b0ab9011ded84d832b1f05051a1325f8cbf84f`）
- 判定: **unknown**。理由は、必須の証拠の verify-record と pr-ci-log がまだないことだけである（依頼文に書いてある不足。最終の証拠の回ではない）
- 件数: critical 0、major 0、minor 2、info 6
- 依頼文: 足りない項目はない。合格を期待させる書き方もない

#### 所見

### R1-01（minor）AC-08 の試験が、`failed` と2つの `error` の後の状態を比べていない

- 場所: `tests/bitz-sdd/test_scope.py` の `LeavesNoTrace.test_every_status`。`other.txt` を書いた後の `before = self.state()` は、一度も比べられず、`MANIFEST` を壊した後の `before = self.state()` で上書きされる
- 起きる具体例: 指定した TASK がない時に、ワークスペースへ `trace.txt` を書く欠陥を入れても、`test_scope.py` と `test_scope_rules.py` はすべて通った。`failed` の時に書く欠陥は、別の試験が偶然に落ちるだけで、この試験は通った
- 同じ所で、指定した TASK がない場合は状態が `error` であることだけを見ている。診断のコードを替えても、`message` から ID を消しても、この2つのファイルは通る。書き込みと診断のコードの欠陥は、fixture の `EXT-TARGET-UNAVAILABLE-014` が見付けた。`message` は fixture でも見ない（03_fixtureの形式 は `message` を比べない）。AC-07 の「理由を示し」と、14_scope §3.2 の「ない ID をすべて `message` に書く」を確かめる試験がない
- 製品のコードには、この欠陥はない（自分の実行と fixture の書き換えの検査で確かめた）
- 直す案（自分の写しで、今のコードは通り、上の欠陥はどれも落ちることを確かめた）。`failed` の行の次からの2行を、次に替える

```python
        self.assertEqual(self.state(), before)
        self.assert_error("no-such-revision", ("EXT-BASE-UNAVAILABLE", None))
        self.assertEqual(self.state(), before)
        result = self.assert_error(base, ("EXT-TARGET-UNAVAILABLE", None), ids=("TASK-009", "TASK-001", "TASK-008"))
        message = result["diagnostics"][0]["message"]
        self.assertTrue("TASK-008" in message and "TASK-009" in message and "TASK-001" not in message, message)
        self.assertEqual(self.state(), before)
```

### R1-02（minor）JOURNAL に、委譲した作業を受け取った時のスキルの記録がない

- 場所: `.spec/journal/TASK-058.md` の 2026-12-24T18:35:43 の記録
- 具体例: `AGENTS.md` の「呼ぶ時点」は、委譲した作業を受け取った時に `sdd-implement`（確認だけ）を呼び、`行ったこと` に使ったスキルか、使わない理由を書くと決めている。着手の時の記録には書いてあるが、受け取った後の記録には、どちらもない
- 直す案: 次の記録の `行ったこと` に、事実のとおりに1文を書く。使ったなら「implementer の作業を受け取った時に、sdd-implement（確認だけ）に従って TASK の境界を確かめた」、使わなかったなら「受け取った時には sdd-implement を使わなかった。理由は…」。どちらが事実かは、担当からは分からない

### R1-03（info）`git diff --cached` の警告で止まることを確かめる試験がない

- 場所: `plugins/bitz-sdd/src/bitz_sdd/changes.py` の `repository_changes`、14_scope §4「3つの Git のどれかが」
- 具体例: 3つ目の呼び出しだけを、警告を無視する `run_git` に替えても、単体試験と、`scope` を実行する fixture 59件がすべて通った
- 直す案（自分の写しで、今のコードは通り、この欠陥は落ちることを確かめた）。`Changed` に次を加える

```python
    def test_warning_of_the_committed_difference(self) -> None:
        """基準版の ID と同じ名前の参照があると、`git diff --cached` だけが警告を書く。"""
        base = self.start()
        self.ws.git("update-ref", f"refs/heads/{base}", base)
        self.assert_error(base, ("EXT-GIT-UNAVAILABLE", None))
```

### R1-04（info）基準版の生成物の場所に別の Git のリポジトリを置くと、終了コード0になる

- 場所: `plugins/bitz-sdd/src/bitz_sdd/scope_generated.py` の `_present`、14_scope §5.1 の2
- 具体例: 基準版の一覧にある `docs/gone.md` を消し、`git init docs/gone.md` をして中に `evil.txt` を置く。今の一覧から `gone.md` を外しても、`passed`、`outside` は空、`excluded.generated` に `docs/gone.md` だけが出る。中のファイルは出ない
- 規範の字面（ファイルもシンボリックリンクもない）には合う。普通のディレクトリに替えた場合は、中のファイルが `outside` に出るので隠れない。起きにくく、`excluded` には出るので info とする
- 直す案: どちらかでよい
  - §7 に「基準版の生成物の場所に、別の Git のリポジトリかサブモジュールを置くと、その場所は生成物に数える。`excluded.generated` には出る」と書く
  - §5.1 の2に「中に `.git` という名前の項目があるディレクトリは、あるものとして比べる」と加え、`_present` でディレクトリの場合に `lstat_or_none(current / name / ".git") is not None` を返す。自分の写しで、この例が `outside` に出て、`scope` を実行する fixture 59件と、もとからの `test_scope.py` が通ることを確かめた。取得していないサブモジュールは、この案でも残る

### R1-05（info）既知の制限に書いていない、変更が見えない設定と、害のない警告で止まる場合がある

- 場所: 14_scope §7
- 見えない例（どちらも標準エラー出力は空で、終了コード0）: `core.fileMode=false` で、範囲の外の `other.txt` に実行の権限を付けた場合。`core.ignoreCase=true` で、追跡している `other.txt` と綴りの違う `OTHER.txt` を加えた場合。Git 自身が変更と見ないもので、§7 の `skip-worktree` と同じ種類である
- 止まる例（終了コード3）: `.gitattributes` に `!foo text` のような否定のパターンがある、clean フィルターが標準エラー出力に何かを書く、`GIT_TRACE=1` がある。前の2つは、日時の変わったファイルがある時だけ起きるので、同じ内容でも止まる時と止まらない時がある
- 解釈の評価: 何かを書けば止まる規則は、見逃しを防ぐ側で、理由の1行目も示すので、妥当と考える。害のない警告の一覧を持つ案は勧めない
- 直す案: §7 の `skip-worktree` の行を、「`skip-worktree` か `assume-unchanged` を付けたファイルの変更も見えない。`core.fileMode=false` での権限だけの変更、`core.ignoreCase=true` での綴りだけが違う未追跡のファイルのように、Git の設定のために Git が変更と見ないものも見えない。」とし、次の行を加える。
  「Git が害のない警告を書く場合（`.gitattributes` の否定のパターン、標準エラー出力に書く clean フィルター、`GIT_TRACE` など）も、状態は `error` になる。理由は `message` に出る。」

### R1-06（info）`ChangeSets` の同じ穴は実際にある。JOURNAL のほかに、残す場所が要る

- 場所: `plugins/bitz-sdd/src/bitz_sdd/changes.py` の `_worktree_changes` と `_compute`（この TASK の前からの動作）
- 具体例: 追跡している `d/f` を変え、`d` の権限を `0600` にすると、`ChangeSets.since` は `('d/f',)` から `()` に変わり、失敗にもならない。依頼文は「見込み」と書いているが、実測した。記録の後の変更を見落とすので、`plan status` と `plan pass` が古い記録を今のものと扱うおそれがある（コマンド全体では試していない）
- この TASK で直さないことに異論はない
- 直す案: 続きの TASK か Issue に「`ChangeSets` の2つの `git diff` も、標準エラー出力に何かがあれば失敗とする（`_run_silent` と `NO_NEWLINE_WARNINGS` を使う）。08_plan_status §2.3 を先に改める」と残し、JOURNAL にその番号を書く

### R1-07（info）今の版では `doc build --check` が失敗する

- 場所: `docs/` の生成物
- 具体例: 自分の実行で終了コード1（更新8件、削除1件）。基準の `05fa5d7e1` でも更新7件、削除1件なので、この TASK の実装による失敗ではない。このまま PR を作ると、CI の「自己適用 3 検査」が落ちる
- 直す案: PR の前に `bitz-sdd doc build` を実行し、生成物をコミットしてから、`doc build --check` の結果を記録する

### R1-08（info）診断の一覧の条件が、加えた場合を含んでいない

- 場所: `plugins/bitz-sdd/spec/01_共通契約.md` の `SCOPE-TASK-UNREADABLE` の行
- 具体例: `.spec/tasks/deep` の一覧を取れない場合と、`.spec/tasks` がファイルの場合に、このコードが出る。一覧の条件には、文書を読めない、同じ `id`、リンク、別のリポジトリだけがある
- 直す案: 条件の終わりを「…TASK の置き場にシンボリックリンクか別の Git のリポジトリがあるか、置き場がディレクトリでないか、その中の一覧を取れない」とする

#### 評価してほしいと書かれた解釈

- 標準エラー出力で止まる規則: 妥当（R1-05）。`git diff` の2つに `core.safecrlf=false` を付けることも、変えたファイルの集合を変えず、警告だけを消すので妥当
- 一覧を取れない TASK のディレクトリを `SCOPE-TASK-UNREADABLE` とすること: 妥当。場所が示され、残りの場所の調べも続く。実際の並び（Core の `check` が先）では、`EXT-CORE-CHECK-FAILED` が先に出ることがある

#### 選んだ見方の結果

- 自分で再現する: 実物の Core 1.1.0 で、範囲の外、競合の途中、読めないファイル、インデックスのロック、リンクした worktree、読めない `docs` と `.spec/extensions`、記録の置き場の入れ子のリポジトリを試した。R1-04、R1-05 のほかに、範囲の外の変更があるのに0で終わる道は見つからなかった
- 壊して確かめる: 欠陥を1つずつ入れた写し60個で、試験が気付くかを見た。単体試験も fixture も気付かなかったのは5つである。R1-01 の `message`、R1-03、`EXT-GIT-UNAVAILABLE` の `message` から Git の理由を消したもの、ルートの位置を求められない場合の分岐を外したもの、`--cached` の側の `core.safecrlf=false` を外したもの。後の3つは、起きる入力を見つけていないか、文言だけなので所見にしない
- 前の版と比べる: `05fa5d7e1` と今の版で、`lint`（4通り）、`plan status`、`report`、`links`、`graph`、`doc build --check`、引数の誤り16通りを実行した。違いは、版の番号と、使い方の表示に加わった `scope` の文だけだった。`basever.py`、`doc_config.py`、`doc_build.py`、`changes.py` の切り出しは、読んでも同じ動作である
- 記録との突き合わせ: PR #580（`77e995946`）、#564、#552、#542、#544 を当て直し、`live-check.md` の件数と TASK に一致した。残りの14件は当て直していない。`arch.md` の「1つ足した」は、前の版の 29 と 18 から 30 と 19 で合う

#### 再実行した検査

| 検査 | 結果 |
|---|---|
| fixture の全件（`--jobs 8 --hash-seed 31`） | 終了コード0。1090件すべて一致 |
| `validate_fixtures.py` | 問題0件 |
| `tests/bitz-sdd` の19ファイル | すべて終了コード0、429件 |
| `tests/unit/bitz-sdd`（UnitRunner） | 50件 OK |
| `tests/tools`、`tests/skills` | 終了コード0、248件と371件 |
| ArchCheck（基準 `05fa5d7e1`） | 違反0件、警告6件 |
| 分岐カバレッジ（データも採り直した） | 54 / 54 |
| `bitz check --full`、`bitz check TASK-058 --base 05fa5d7e1` | どちらも passed |
| `bitz-sdd scope`（このブランチ） | passed、範囲の外0件 |
| `bitz-sdd lint` | passed_with_warnings（終了コード0） |
| `bitz-sdd doc build --check` | failed（R1-07） |

構造と試験の層: 純粋核 `scope_rules.py` は値だけを扱い、外殻への依存はない。凝集度と結合度の劣化は見つからなかった。

#### 確かめていないこと

- macOS と、root での実行。ほかの版の Git と、大きいリポジトリでの時間
- verify-record、pr-ci-log（まだない）、利用者の承認
- `doc build --check` が、一覧に書き足した今もある手書きのファイルを見つけること（TASK-057 の範囲）
- 作業ツリー、参照、worktree の一覧は、始めと終わりで同じだった。外のサービスは使っていない

## 2回目

# TASK-058 差分の再レビュー（2回目）

- 対象: `96b9f817625836e2b3a71804f20e8748a141aa81`（作業ツリーの変更なし）。前の回の対象: `9ae29deaeb86edba7a76d7c5d7f984ea071719a1`
- 担当: 1回目の続き。読んだ手順は1回目と同じ（同じ blob）
- 判定: **unknown**。理由は、必須の証拠の verify-record と pr-ci-log がまだないことだけである
- 件数: critical 0、major 0、minor 0、info 1
- R1-01 と R1-03 の試験、R1-04、R1-05、R1-08 の文は、担当の案が採られたものである。`major` の直しにも、削除と書き込みの手順にも当たらないので、別の担当による確認は要らないと考える

#### 前の回の所見

| 所見 | 結果 |
|---|---|
| R1-01、R1-03 | 直った。欠陥を入れた写し6個（`failed`、2つの `error` の時に書く、診断のコード、`message` の ID、`--cached` の警告を無視する）は、どれも、直した試験で落ちた。欠陥のない写しは通った |
| R1-02 | 直った。受け取った時の扱いが JOURNAL に書いてある。その内容が事実かは、担当からは確かめられない |
| R1-04 | 既知の制限に書く扱いは妥当。文は動作と合う。未追跡のリポジトリ、コミットしたサブモジュール、取得していないサブモジュールの3つで、`passed` になり、`excluded.generated` に出た |
| R1-05 | 文は動作と合う（残りは R2-01）。3つの警告の例は、どれも `error` になり、`message` に理由が出た |
| R1-06、R1-07 | 処置（続きの作業として示す、PR の前に生成する）は妥当。まだ行われていないので、PR の前に確かめる |
| R1-08 | 直った。14_scope §3.1 の条件と合う |

#### 所見

### R2-01（info）「権限だけの変更」は、ステージした後なら見える

- 場所: `plugins/bitz-sdd/spec/14_scope.md` §7 の `core.fileMode=false` の文。1回目の担当の案の書き方による
- 具体例: `core.fileMode=false` で `other.txt` に実行の権限を付けただけなら `passed` だが、`git update-index --chmod=+x other.txt` の後と、それをコミットした後は、`outside` に出て `failed` になる。文の終わりの「Git が変更と見ないもの」で意味は通るが、例だけを読むと、コミットした権限の変更も見えないと読める
- 直す案: 「`core.fileMode=false` での、ステージしていない権限だけの変更、」とする。見逃しを増やさない向きの読み違いなので、直さなくてもよい

#### 記録との突き合わせ

- `diff-review.md` の1回目の写しは、見出しの段と前書きのほかは `review-1.md` と同じである。`rounds.md` の判定、件数、担当、処置も合う
- 製品のコードと fixture は変わっていない（差分は7ファイルで、依頼文のとおり）
- JOURNAL の「test_scope の47件は OK」と「着手のコミットからの bitz check TASK-058 は passed」は、自分の実行と合う

#### 実行した検査

| 検査 | 結果 |
|---|---|
| `test_scope.py` | 47件 OK |
| `bitz check TASK-058`（基準 `05fa5d7e1` と `9ae29deae`） | どちらも passed、診断0件 |
| `bitz check --full` | passed |
| `bitz-sdd lint --base 05fa5d7e1` | 終了コード0 |
| `bitz-sdd scope TASK-058 --base 9ae29deae` | passed、範囲の外0件 |
| `validate_fixtures.py` | 問題0件 |

fixture の全件、`tests/tools`、`tests/skills`、ArchCheck は、製品のコードが変わっていないので再実行していない。

#### 確かめていないこと

- verify-record、pr-ci-log、生成物の更新（まだない）、利用者の承認。macOS と root での実行

## 3回目

# TASK-058 差分の再レビューと、最終の証拠のレビュー（3回目）

- 対象: `7355bce9e038dcd68cf9642b7ca3a4f245cf8435`（PR #587 の CI の対象）。作業ツリーの先頭は `60c801ff6d64ac9a4de373df864738f8aad81e22` で、2つの違いは、TASK-057 と TASK-058 の `pr-ci-log.md` と依頼文だけである
- 担当: 1回目からの続き。読んだ手順は1回目と同じ（同じ blob）。レビューの形式は `.agents/schemas/quality-review.schema.json`
- 判定: **ready_with_conditions**
- 件数: critical 0、major 0、minor 0、info 1
- 条件: TASK-058 を `done` にする前に、司令塔が、完了条件にある提案50 §5.7 の項目（所見の数と処置、回数、時間、使用量）を記録する。3回目の前の時点では、所見と処置と回数は `rounds.md` にあるが、時間と使用量の記録はない

#### 検分した文書

- `plugins/bitz-sdd/spec/14_scope.md`: `c1a86b8e6da42e30e0714ec5c87661128db1448f`
- `plugins/bitz-sdd/spec/01_共通契約.md`: `6f285da81642c5cc7dd7d7ebdc9d8f8b21760db0`
- `plugins/bitz-sdd/spec/03_fixtureの形式.md`: `2f6c35eb9af700f7182b41722efcf6a4a32feb2a`
- `.spec/requirements/REQ-027.md`: `66fc342a7d36c4d93f8585e75a1f3c8cd66c3334`
- `plugins/bitz-sdd/src/bitz_sdd/scope_rules.py`: `ab2affa22ff2fe60b764d76646558145c2b11367`
- `plugins/bitz-sdd/src/bitz_sdd/scope.py`: `e5c13f0d2e22829a8e08b08e2d1f50526d0f4ab3`
- `plugins/bitz-sdd/src/bitz_sdd/scope_tasks.py`: `794726fcfa6c5c6e3bb8bbef8ecfba43263d30aa`
- `plugins/bitz-sdd/src/bitz_sdd/scope_generated.py`: `76399842b2fa2e8d9352ef8d1fed3f0d5c2a71c0`
- `plugins/bitz-sdd/src/bitz_sdd/changes.py`: `9a86bb3041ec1b47fafe52d9e1a9e19e335c6aa2`
- `tests/bitz-sdd/test_scope.py`: `20962e50e4e4422d252fc27f1c506047fb1cf5ce`
- `tests/unit/bitz-sdd/test_scope_rules.py`: `569119d931f0544a9dbdb4a8ee85443ed36cdaf2`
- `fixtures/bitz-sdd/run_fixtures.py`: `ad159707f0d9d27abfa8cc491a58e68beff85897`

#### 前の回の所見

| 所見 | 結果 |
|---|---|
| R2-01 | 直った（`04bfdb038`）。文は、2回目に実測した動作と合う |
| R1-06 | この TASK では直さない。Issue 588 があることと、その内容が1回目の実測と合うことを確かめた |
| R1-07 | 直った。`doc build --check` は passed（更新0件） |

1回目と2回目の、ほかの所見はすべて直っている（2回目の表のとおり）。

#### 変えた所

- 製品のコード（`plugins/bitz-sdd/src/`）は、2回目の対象から変わっていない
- `delete` の規範と道具: 並びの順に消し、空になったディレクトリだけを消す。空でないディレクトリは失敗し、シンボリックリンクはリンクだけを消す。加えた3つの試験の assert は、規範の文に対応する
- `SCOPE-TASK-UNREADABLE-008` と `012`: 期待値は変わっていない。`scope_tasks.py` の、基準版のサブモジュールを拒む条件を外した写しでは、この2件だけが不一致になった。作り直した後も、確かめる規則は同じである
- 1回目の CI の失敗は、ログの `expected submodule path '.spec' not to be a symbolic link` で確かめた。`scope` を実行する前の、道具の `git status` の失敗で、製品の欠陥ではない
- `main` の取り込みは、提案50、提案51 と、その一覧だけで、競合の解決はない

#### 所見

### R3-01（info）fixture の README の「ほかの版では確かめていない」が、CI の結果より古い

- 場所: `fixtures/bitz-sdd/cases/README.md` の `EXT-GIT-UNAVAILABLE-010` の項目
- 具体例: 「Git 2.43.0 で確かめた。ほかの版では確かめていない」とあるが、この fixture を含む1090件が、CI の Git 2.56.1 で一致した
- 直す案: 「Git 2.43.0 と、CI の 2.56.1 で確かめた。ほかの版では確かめていない。」とする。結果を狭く見せる向きの古さなので、この PR では直さなくてよい。`fixtures/bitz-sdd/` は TASK-058 の `changes` に入るので、直すと、`review.json` の証拠が古くなる

#### 証拠の突き合わせ

- `pr-ci-log.md`: `gh` で読んだ実行 `51564911063`（試行1回目、`pull_request`、`head_sha` は `7355bce9e`、`success`）と、20件のジョブの名前、ID、結果がすべて合う。成功18件、省略2件。「（必須）」の6件は、`main` のルールの必須のチェックと合う
- ログ: 受入れ試験の2つのジョブは、どちらも1090件中1090件の一致で、Git 2.56.1。単体試験は430件と unit の層50件が OK、監査は問題0件。記録と合う。429件から430件への1件の増加は、R1-03 の試験である
- 前の実行 `51561870292`: `head_sha` は `f2b97e79e`、`failure`、不一致は 008 と 012 で、記録と合う
- `verify-2d9f388a0b8672df842fd62410756888b5133e9a.json`: `passed`、作業ツリーの変更なし。`test_scope.py` の47件と `test_scope_rules.py` が、AC-01〜AC-08 を覆う。`2d9f388a0` の後の変更は、記録と依頼文だけである
- `conformance.md`: 道具の試験52件と監査の問題0件は、自分の実行と合う。fixture の全件は、2つの種とも CI のログで確かめた
- `arch.md`、`branch-coverage.md`、`live-check.md`: 製品のコードが変わっていないので、1回目の確認が今も当てはまる。live-check は、19件のうち5件（#580、#564、#552、#542、#544）だけを当て直した
- `fixture-audit.md` の「確かめていないこと」の各項目に、`test_scope.py` か `test_scope_rules.py` の試験があることを、1回目に読んで確かめた

#### 実行した検査

| 検査 | 結果 |
|---|---|
| `bitz context`、`check`、`verify`（TASK-058。`7355bce9e` を取り出した、変更のない複製） | すべて passed |
| `bitz check --full` | passed |
| `bitz-sdd lint --base 05fa5d7e1` | 終了コード0 |
| `bitz-sdd doc build --check` | passed |
| `bitz-sdd scope`（`main` との merge base から） | passed、範囲の外0件、比べる TASK のものでない記録0件 |
| `fixtures/bitz-sdd` の道具の試験、監査 | 52件 OK、問題0件 |
| `SCOPE-*` の fixture | 35件すべて一致 |

`bitz check TASK-058 --base 05fa5d7e1` は `failed` になる。範囲の外とされたのは、同じ PR の TASK-057 の記録、`doc build` の生成物、`main` から取り込んだ提案資料だけで、TASK-058 の作業が範囲を出たものではない（`scope` を作った理由の1つである）。

#### 確かめていないこと

- 利用者の承認、macOS と root での実行
- TASK-057 の記録（別の担当が見る）
- fixture の全件は、手元では再実行していない（CI のログで確かめた）
