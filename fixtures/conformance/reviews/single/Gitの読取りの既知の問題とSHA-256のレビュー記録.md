# Gitの読取りの既知の問題とSHA-256のレビュー記録

## 2026-11-28: ADR-084のfixture（ADR-051の追加）

[ADR-084](../../../../docs/02.設計書/10_決定記録/ADR-084_Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応する.md)の決定1〜5について、
仕様だけから期待値を決められる部分のfixtureを加えた。決められない部分は、下の「置いていないもの」に挙げ、司令塔の判断を待つ。

### 準備の入力

- `setup.objectFormat`（`sha1`、`sha256`。既定は`sha1`）を、harness、マニフェストのスキーマ、監査の自己試験に加えた（適合fixture仕様 §3.1）。
  harnessは`git init --object-format`へ渡し、サブモジュールのリポジトリも親と同じ形式で作る。2回の準備で同じコミットIDになること、
  `sha256`で64桁、既定と`sha1`で40桁になることを自己試験で確かめる。
- `setup.git: false`で`objectFormat`を持つマニフェストは、スキーマとharnessで拒否する（Gitのリポジトリを作らないので形式を指定できない。§3.1は明記していない。解釈）。

### 加えたfixture

| ID | 入力 | 期待 | 根拠 |
|---|---|---|---|
| SINGLE-191-01 | `SINGLE-001`の入力を`objectFormat: sha256`のリポジトリにコミットする。`doctor` | `SINGLE-001`と同じ（`passed`／0） | Core実行環境・CLI基盤契約 §4、`doctor` §6（コミットのあるリポジトリでGitの読取りが成功する）、ADR-084の決定5 |
| MULTI-073-01 | `MULTI-026-01`の入力を`objectFormat: sha256`のリポジトリにコミットする。`doctor --all-workspaces`（`apps/web`で実行） | `MULTI-026-01`と同じ（`passed`／0） | 同上 |

監査は`object_format_fixtures.py`が行い、入力と期待結果が基のfixtureと同じこと、リポジトリが`sha256`でコミットIDが64桁であることを確かめる。

### 既存のfixtureの見直し

- 結果のJSON Schemaの`revision`のコミットIDは40桁または64桁を受け付けるように広がった。既存の期待結果はどれも40桁の`0`なので、引き続き適合する（監査の公開JSONの検査）。
- `doctor`の検査項目`git`がGitの読取りも確かめるようになったが、既存の`doctor`のfixtureはどれもGitの読取りが成功する状態か、Git不在、コミットのないリポジトリ、
  リポジトリの外であり、失敗としない（`doctor` §6）。期待値は変わらない（推測を含む。Gitの読取りの失敗は準備の処理で作れないので、既存のfixtureにも現れない）。

### Coreの単体試験で確かめるもの（fixtureを置かない）

- `context`と`verify`で、リポジトリのルート、`HEAD`、作業ツリーの状態をGitから読めない場合の`revision: null`（決定3）。
- `doctor`の`DOCTOR-GIT-READ`（単一ワークスペースの`SPEC-DOCTOR-GIT-001`）と、複合ワークスペースの`SPEC-MULTI-GIT-001`（決定4）。
- どれもGitの読取りの失敗を準備の処理（適合fixture仕様 §3.2の閉じた集合）で作れないためである（ADR-082、ADR-083と同じ扱い）。

### 置いていないもの（司令塔の判断を待つ）

1. **`revision`を持つ操作のSHA-256のfixture**（`check`、`check --base`、途中のコミットを読む保護、`context`、`verify`、複合ワークスペース）:
   適合fixture仕様 §4の共通正規化器は、`revision.base`と`revision.commit`を「40桁の小文字16進」であることだけを検査する。64桁のコミットIDの扱い
   （桁数を検査するか、期待値に何を置くか）が決まっていないので、期待値を書けない。
2. **UTF-8でないパスの名前**（決定1、`CHECK-PATH-NOT-UTF8`）: 未追跡のパスの名前をUTF-8でないバイト列にする準備の入力がない。`setup.materialize`の`to`はJSONの文字列で、
   UTF-8でないバイトを表せない（JSONの`\u`エスケープはUnicodeの文字だけを表す）。準備の入力の拡張が要る（ADR-048の部分改訂）。
3. **比べるリビジョンの壊れたルートの設定**（決定2、`MULTI-REVISION-ROOT-CONFIG-INVALID`）: 準備の処理では作れる（基準版または`HEAD`のコミットに構文の不正な設定、
   またはシンボリックリンクを置き、作業ツリーで直す）。しかし診断の`source`（`workspaceId`を現在版のルートのIDとするか`null`とするか、`path`、`key`の有無）を、仕様が定めていないので、期待値を書けない。

## 2026-11-28の追加（ADR-085。ADR-051の追加）

前の節で判断を待つとした3点を、[ADR-085](../../../../docs/02.設計書/10_決定記録/ADR-085_適合harnessでUTF-8でない名前とSHA-256のコミットIDを扱い、壊れたリビジョンの設定の診断の形を定める.md)が決めた
（`setup.materialize`の`toBytes`、`setup.objectFormat`に応じたコミットIDの桁数の正規化、壊れたリビジョンの設定の診断の`source`）。前の節の「置いていないもの」の1〜3は、この節で解消した
（`--all-workspaces`のUTF-8でないパスの名前を除く。下の最後の項目）。

### 準備の入力と正規化器

- harnessとマニフェストのスキーマに`toBytes`（付け替えた後のパスのバイト列の小文字の16進。`2f`はセグメントの区切り。`to`と排他）を加えた。harnessはバイト列を
  ファイルシステムの名前へ変え、`to`と同じく安全なパスの規則（`.`、`..`、`.git`、NUL）を当てる。自己試験で、UTF-8でない名前を作り、2回の準備で同じスナップショットになることを確かめる。
- 参照harnessの共通正規化器（`runner.py`）は、`setup.objectFormat`に応じた40桁または64桁の小文字16進であることだけを検査し、同じ桁数の`0`へ置き換える（適合fixture仕様 §4）。
  桁数が合わなければ置き換えずに差分として報告する。自己試験（`test_runner.py`）を加えた。
- UTF-8でない名前は、副作用の期待値のスナップショットにファイルシステムの符号化（surrogateescape）の文字として現れるので、その`side-effects.json`はASCIIのエスケープで書く。

### 加えたfixture

| ID | 入力 | 操作 | 期待 |
|---|---|---|---|
| SINGLE-191-02 | `SINGLE-041`を`sha256`で | 引数なしの`check --base HEAD` | `SINGLE-041`と同じで、`revision`は64桁の`0` |
| SINGLE-191-03 | `SINGLE-031`を`sha256`で | `check --full --base HEAD` | `SINGLE-031`と同じ（`failed`）で、64桁の`0` |
| SINGLE-191-04 | `SINGLE-187-01`を`sha256`で | `check --full --base base` | `SINGLE-187-01`と同じ（途中のコミットを読む） |
| SINGLE-191-05 | `SINGLE-105-01`を`sha256`で | `context REQ-001 --purpose verify` | `SINGLE-105-01`と同じで、`revision.commit`は64桁の`0` |
| SINGLE-191-06 | `SINGLE-055`の入力を`sha256`のリポジトリにコミット | `verify REQ-001` | `revision`は`{commit: 64桁の0, dirty: false}`、ほかは`SINGLE-055`と同じ |
| MULTI-073-02 | `MULTI-001`を`sha256`で | `check --all-workspaces --base HEAD` | `MULTI-001`と同じで、64桁の`0` |
| SINGLE-192-01 | 未追跡の`notes/<0xff>.txt`（`toBytes`）。基準版のコミットは`.spec/`だけ | 引数なしの`check --base HEAD` | `failed`／1。`SPEC-PATH-INVALID-001`（「パスnotes/\xff.txtの名前をUTF-8として読めません」、`source.path`は`notes/\xff.txt`）。`selection`は1・0・1 |
| MULTI-074-01 | 基準版のルートの設定のYAMLの構文が不正、作業ツリーで直す | `check --all-workspaces --base HEAD` | `failed`／1。`SPEC-MULTI-CONFIG-001`（「比べるリビジョンのルートワークスペースの設定が不正です」、`source`は`{file, platform, .spec/bitz.yaml}`で`key`なし）。`workspaces: []` |
| MULTI-074-02 | 同じ入力 | `doctor --all-workspaces` | `MULTI-048-02`と同じ形（検査項目`catalog`が`failed`）で、診断は同じ1件 |
| MULTI-074-03 | 基準版のルートの設定がシンボリックリンク、作業ツリーで通常のファイルにする | `check --all-workspaces --base HEAD` | `MULTI-074-01`と同じ |

- 期待値の根拠: SHA-256は適合fixture仕様 §4と結果・診断・終了コード §2（ほかの規則はオブジェクトの形式によらず同じ。ADR-084の決定5）。`SINGLE-191-06`は、基の`SINGLE-055`が
  コミットのないリポジトリ（`revision: null`）なので、入力をコミットして`revision`を`{commit, dirty: false}`にした（`SINGLE-055`の`stage`はコミットに含まれる。§2）。
  UTF-8でないパスは安全な入出力・互換性 §6と`check` §5・§9。壊れたリビジョンの設定は複合ワークスペース仕様 §2・§8（`check`は基準版、`doctor`は`HEAD`のスナップショット）と
  ADR-085の決定3。停止の結果の形は、全体事前検査の`SPEC-MULTI-CONFIG-001`で止まる既存の`MULTI-037-15`（`check`）と`MULTI-048-02`（`doctor`）に倣った。
- 監査は`object_format_fixtures.py`（SHA-256。基のfixtureの入力、期待値、`git status`と照合する）と`git_read_fixtures.py`（UTF-8でない名前と壊れたリビジョンの設定）が行う。

### 置いていないもの（判断を待つ）

- **`--all-workspaces`のUTF-8でないパスの名前**: 全体事前検査で読むGitのパスの一覧にUTF-8でないパスがある場合の診断を、結果のどこに置くか（最上位の`diagnostics`か、
  そのパスを所有するワークスペースの`diagnostics`か）、`source.workspaceId`と`source.path`の基準（リポジトリのルートからか、ワークスペースのルートからか）、
  `failed`の診断が全体事前検査を非成功にしてワークスペースの処理を止めるか（継続単位は`continue`だが、§8は全体事前検査が非成功なら処理を始めない）を、仕様が定めていない。

## 2026-11-28の追加（ADR-086。ADR-051の追加）

前の節で判断を待つとした`--all-workspaces`のUTF-8でないパスの名前を、[ADR-086](../../../../docs/02.設計書/10_決定記録/ADR-086_複合ワークスペースでUTF-8でないパスの名前の診断の置き場と、設定の候補の扱いを定める.md)が決めた。
どれも`toBytes`で名前を作り、Linux専用である。複合ワークスペースのcorpusは`MULTI-071-01`と同じ（ルート`platform`は仕様文書を持たず、`web`にREQ-010、`api`にTECH-020）で、
基準版のコミットは設定と仕様文書だけを含め、UTF-8でない名前の入力を未追跡のまま残す。

| ID | 入力 | 操作 | 期待 |
|---|---|---|---|
| MULTI-075-01 | `apps/web/notes/<0xff>.txt`（`web`の配下） | `check --all-workspaces --base HEAD` | `failed`／1。`web`の`diagnostics`に`SPEC-PATH-INVALID-001`（`source`は`{file, web, notes/\xff.txt}`）。最上位は空 |
| MULTI-075-02 | `notes/<0xff>.txt`（メンバーの外） | 同上 | `failed`／1。`platform`の`diagnostics`に1件 |
| MULTI-075-03 | `apps/<0xff>/x.txt`（メンバーのパスの親の直下） | 同上 | `failed`／1。`platform`の`diagnostics`に1件（`source.path`は`apps/\xff/x.txt`） |
| MULTI-075-04 | 設定の候補`tools/<0xff>/.spec/bitz.yaml` | 同上 | `blocked`／2。`SPEC-MULTI-UNREGISTERED-001`の1件（`workspaceId: null`）、`workspaces: []` |
| MULTI-075-05 | 同じ入力 | `doctor --all-workspaces` | `blocked`／2。同じ1件、検査項目`catalog`は`blocked` |
| SINGLE-192-02 | 基準版にコミットした入れ子の設定`sandbox/<0xff>/.spec/bitz.yaml`。TASKの`changes`の中の`src/inside.py`を変える | `check TASK-001 --base HEAD` | `failed`／1。`SPEC-PATH-INVALID-001`の1件（`source.path`は`sandbox/\xff/.spec/bitz.yaml`）。境界の外の変更はない |

- 期待値の根拠: 安全な入出力・互換性 §6（所有するワークスペースに、そのルートからのパスで置く）、複合ワークスペース仕様 §5（UTF-8として復号できないセグメントはどのメンバーのパスとも一致しない）、
  §8（設定の候補の一覧のUTF-8でないパスは未登録の設定）、`check` §7（入れ子の判定に使う設定のパスの一覧）。停止の結果の形は、未登録の設定で止まる`MULTI-030-02`（`check`）と、
  全体事前検査で止まる`MULTI-048-02`（`doctor --all-workspaces`）に、未登録の設定の`catalog`の状態`blocked`（`MULTI-036-10`）を合わせた。
- 作らなかったもの: submoduleとworktreeのUTF-8でないパス（ADR-086の決定3）。準備の処理`submodule`と`worktree`の`path`はJSONの文字列で、`setup.materialize`はGitの準備の前に行うので、
  UTF-8でない名前のsubmoduleとworktreeを作れない。対照（診断を返さずに除き、検査の結果が変わらない）も、同じ理由で置いていない。
- 解釈を含む点（期待値に影響しないと判断した）: `MULTI-075-01`〜`03`の未追跡のファイルは、名前が`.spec/bitz.yaml`で終わらないので、設定の候補の一覧に入らないとした。
  `SINGLE-192-02`の設定のパスは、基準版と作業ツリーの両方の一覧に現れるが、1つの元の原因なので診断を1件とした（診断レジストリ §2）。
- `setup.objectFormat`は`setup.git: true`を要する（ADR-086の決定4）。前の節で解釈としてスキーマとharnessで拒否していた扱いが、仕様と一致した。

## 2026-11-28の追加（独立した検収の指摘。ADR-051の追加）

独立した検収の指摘により、次を加えた。期待値の根拠は、安全な入出力・互換性 §6（`b1b5d1ce`で単独の`check`の範囲の1文を足した）、`check` §5〜§7・§9、複合ワークスペース仕様 §2・§5・§8である。

| ID | 入力 | 操作 | 期待 |
|---|---|---|---|
| SINGLE-192-03 | `SINGLE-192-01`の名前をステージする（基準版とインデックスの差分） | `check --base HEAD` | `SINGLE-192-01`と同じ |
| SINGLE-192-04 | 名前を基準版にコミットし、作業ツリーで`notes`を削除する（インデックスと作業ツリーの差分） | 同上 | `SINGLE-192-01`と同じ |
| SINGLE-192-05 | TASK-001（`changes: [src/]`）と、変更許可パスの外の未追跡の`docs/<0xff>.txt` | `check TASK-001 --base HEAD` | `failed`／1。`SPEC-PATH-INVALID-001`だけ（一覧から除くので`SPEC-TASK-BOUNDARY-001`を返さない） |
| SINGLE-192-06 | `SINGLE-192-01`の入力 | `check --full --base HEAD` | `failed`／1。同じ診断、`scope: full` |
| SINGLE-192-07 | 同上 | `check REQ-001 --base HEAD` | `failed`／1。同じ診断、`scope: selected` |
| SINGLE-192-08 | 名前のバイト列が`notes/caf` `c3 a9` `ff` `.txt` | `check --base HEAD` | `failed`／1。`source.path`は`notes/café\xff.txt`（éはそのまま） |
| MULTI-074-04 | 基準版のルートの設定がマッピングでないYAML（最上位がシーケンス） | `check --all-workspaces --base HEAD` | `MULTI-074-01`と同じ |
| MULTI-074-05 | 基準版のルートの設定のパスがディレクトリ | 同上 | `MULTI-074-01`と同じ |
| MULTI-075-06 | UTF-8でない名前の設定の候補が基準版のスナップショットにだけある | 同上 | `MULTI-075-04`と同じ（`blocked`／2） |
| MULTI-075-07 | `apps/web`で、`api`の配下の未追跡の`services/api/notes/<0xff>.txt` | `check --base HEAD` | `passed`／0。診断なし、`selection`は0・0・0 |
| MULTI-075-08 | `apps/web`で、ルートの未追跡の`notes/<0xff>.txt` | 同上 | `passed`／0。`MULTI-075-07`と同じ |
| MULTI-075-09 | `apps/web`で、`web`の配下の未追跡の`apps/web/notes/<0xff>.txt` | 同上 | `failed`／1。`source`は`{file, web, notes/\xff.txt}`、`selection`は1・0・1 |

- harnessは、`toBytes`の準備でファイルシステムの名前の符号化がUTF-8であることを確かめ、そうでなければ準備の誤りとする（適合fixture仕様 §3.1の1.5）。UTF-8の環境での準備の結果は変わらない。
  参照harnessの使われない40桁のパターン（`COMMIT_PATTERN`）を除いた。
- 解釈を含む点（期待値は規範文から導いた）:
  - `MULTI-075-07`・`08`の`selection`は、複合ワークスペースの単独の`check`が作業ワークスペースの所有する変更されたパスだけを出発点にする（`check` §6）ことと、既存の`MULTI-037-23`
    （作業ワークスペースの配下の2件だけを数える）に倣い、0件とした。安全な入出力・互換性 §6の「件数に数える」は、作業ワークスペースの変更集合の中の名前に当てると読んだ。
  - `SINGLE-192-04`の名前は、基準版の木構造とインデックスと作業ツリーの差分に現れるが、1つの元の原因なので診断を1件とした（診断レジストリ §2）。
  - `SINGLE-192-08`のéは合成済みの文字（U+00E9、NFC）で、正規化の前後で変わらない。

## 2026-11-28の改訂（ADR-087。ADR-051の期待値の訂正）

[ADR-087](../../../../docs/02.設計書/10_決定記録/ADR-087_入れ子の判定の設定の一覧のUTF-8でないパスを除き、Gitの読取りの失敗のdoctorの形を定める.md)の決定1（ADR-084の決定1の部分改訂）により、
入れ子のワークスペースの判定に使う設定のパスの一覧（基準版と作業ツリー）のUTF-8でないパスは、`CHECK-PATH-NOT-UTF8`を返さずに一覧から除く
（安全な入出力・互換性 §6、診断レジストリの`CHECK-PATH-NOT-UTF8`の説明。仕様の変更は`d09323e2`）。

| ID | 入力 | 操作 | 改める前 | 改めた後 |
|---|---|---|---|---|
| SINGLE-192-02 | 基準版にコミットした入れ子の設定`sandbox/<0xff>/.spec/bitz.yaml`。TASKの`changes`の中の`src/inside.py`を変える | `check TASK-001 --base HEAD` | `failed`／1。`SPEC-PATH-INVALID-001`の1件 | `passed`／0。診断なし |

- 期待値の根拠: 設定は基準版にコミットして変えていないので、変更集合に入らない（`check` §5）。入れ子の判定の一覧からは診断せずに除く（安全な入出力・互換性 §6）。
  変更`src/inside.py`はTASK-001の`changes: [src/]`の中なので`SPEC-TASK-BOUNDARY-001`を返さず、入れ子のルートの配下の変更がないので`SPEC-TASK-BOUNDARY-003`も返さない（`check` §7）。
  結果の形は、診断のない明示したTASKの`check`の`SINGLE-184-21`と同じ（`scope: selected`、検査文書1、規範文0、`dirty: true`）。
- 入力、準備の手順、副作用の期待値は変えていない。マニフェストは`description`と`expect`の`status`・`exitCode`だけを、期待結果は`status`と`diagnostics`だけを変えた。
  生成器`git_read_fixtures.py`のリテラルを改め、隔離した場所への再生成がコミットした内容と一致することを確かめた。Coreを実行して期待値を作っていない。
- 監査の回帰試験（`test_conformance_audit.py`）に、改める前の期待値（`SPEC-PATH-INVALID-001`の1件、`failed`／1）へ戻す変異を足した。
- 前の節（ADR-086）の「`SINGLE-192-02`の設定のパスは、基準版と作業ツリーの両方の一覧に現れるが、1つの元の原因なので診断を1件とした」という解釈は、この改訂で当たらなくなった。
- 決定2（`DOCTOR-GIT-READ`の`suggestedAction`）と決定3（複合ワークスペースの`doctor`のGitの読取りの失敗の形）は、Gitの読取りの失敗を準備の処理で作れないので、
  適合fixtureを置かない（2026-11-28のADR-084の節の「Coreの単体試験で確かめるもの」と同じ扱い）。`suggestedAction`の文言は、Coreの出力文言のレビュー記録のADR-087の節に記録した。
