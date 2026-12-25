---
id: "TECH-018"
title: "文書・フロントマター・状態仕様"
status: "approved"
relations:
  related:
    - REQ-019
---

# TECH-018 文書・フロントマター・状態仕様

## 1. 文書IDとファイル名

仕様文書は、ワークスペースの`.spec/requirements/`、`.spec/technical/`、`.spec/decisions/`、`.spec/tasks/`の配下にある
Markdownファイル（`.md`）の総称である。種別（REQ、TECH、ADR、TASK）は置いたディレクトリで決まる。フロントマターやファイル名が
不正なものも仕様文書として数え、診断する。`.spec/bitz.yaml`、`.spec/reports/`、それ以外の`.spec/`内のファイルとシンボリックリンクは
仕様文書ではない。

| 種別 | ID | ディレクトリ |
|---|---|---|
| REQ | `REQ-[0-9]{3,}` | `requirements/` |
| TECH | `TECH-[0-9]{3,}` | `technical/` |
| ADR | `ADR-[0-9]{3,}` | `decisions/` |
| TASK | `TASK-[0-9]{3,}` | `tasks/` |

文書ID（document ID）は、ワークスペースの中で大文字と小文字を区別して一意とし、意味を持たない安定した識別子とする。欠番は正常であり、削除したIDを
別の意味へ再利用しない。

ファイル名は`<ID>.md`または`<ID>-<slug>.md`とする。先頭のIDとフロントマター（Frontmatter）の`id`が異なる場合は、診断
`SPEC-FILE-NAME-001`（`failed`）とする。参照の解決には、フロントマターのIDを使う。

Coreは現在集合の重複を診断`SPEC-ID-DUPLICATE-001`（`failed`）として検出するが、勝敗、新ID、書換え箇所を提案しない。

## 2. フロントマター

すべての仕様文書のMarkdownは、ファイルの先頭に1つのYAMLフロントマターを持つ。前にBOM、空行、コメントを置かない。
解析した後の構造は、Draft 2020-12の
[`schemas/frontmatter.schema.json`](../../schemas/core/frontmatter.schema.json)に従う。
Coreは配置したディレクトリから文書種別（document kind）を決め、同じスキーマの`reqFrontmatter`、`techFrontmatter`、`adrFrontmatter`、
`taskFrontmatter`の対応する定義と同じ判定で検証する。Coreがスキーマファイルを実行時に読むことは要求しない。スキーマのルートの`oneOf`は独立した検証プログラム用であり、ディレクトリによる
種別の決定を置き換えない。

```yaml
---
id: REQ-001
title: ユーザーログイン
status: approved
relations:
  requires: [ADR-001]
implements:
  - src/auth/service.py
tests:
  - path: tests/auth/test_service.py
    covers: [REQ-001:AC-01]
    command: default
verify: default
---
```

## 3. 共通フィールド

| キー | 型 | 必須 | 意味 |
|---|---|:--:|---|
| `id` | 文字列 | ○ | 安定した文書ID |
| `title` | 文字列 | ○ | 1〜120文字の1行のタイトル |
| `status` | 文字列 | ○ | 種別ごとの状態 |
| `relations` | マッピング | — | 型付きの仕様文書の関係 |
| `implements` | 文字列の配列 | — | 実装ファイルのパス |
| `tests` | オブジェクトの配列 | — | テストのパスとカバレッジ |
| `verify` | 文字列 | — | 文書既定のコマンド名 |
| `changes` | 文字列の配列 | —（TASKだけで使用可） | 許可する変更パス。省略と`[]`は許可パスなし |

文書種別はディレクトリから決め、`type`を重複して持たない。配列は重複を許さない。

- REQとTECH: `relations`、`implements`、`tests`、`verify`
- ADR: `relations`
- TASK: `relations`、`changes`

文書種別で利用できないCoreのフィールドは、型と値域が妥当であれば、診断`SPEC-FM-UNAVAILABLE-001`（重大度`warning`）とする。
型または値域が不正であれば、先に診断`SPEC-FM-SCHEMA-001`を返し、利用不能の警告を重ねない。

### 3.1 `null`、空、文字数

Coreの標準フィールドは、すべて`null`を禁止する。`id`、`title`、`status`、`verify`、`tests[].path`、
`tests[].command`は空文字列を禁止する。`title`は、改行を含まない1〜120個のUnicodeコードポイントとし、少なくとも
1コードポイントの非空白文字を含める。測定の前のトリム、Unicode正規化、大文字と小文字の変換を行わない。

`relations`の空のマッピングと、`relations.*`、`implements`、`tests`、`changes`の空配列は許可する。
`tests[].covers`は1件以上を必要とする。任意のフィールドの省略は許可するが、空文字列や`null`を省略の代用にしない。
TASKの`changes`を省略または`[]`にした場合、TASKを明示した`check`で許可される変更パスは0件であり、変更差分があれば
境界の外として扱う。

### 3.2 未知キーと拡張値

フロントマター直下の`x-`で始まるフィールドは許可して保持し、それ以外の未知のフィールドはスキーマを通過させたうえで、
診断`SPEC-FM-UNKNOWN-001`（重大度`warning`）とする。`relations`と`tests[]`は閉じたオブジェクトであり、定義されていない内部のキーは、
診断`SPEC-FM-SCHEMA-001`とする。`refs`は既存の専用の規則により、診断`SPEC-RELATION-LEGACY-001`を返す。

拡張フィールド（extension field）と未知のフィールドの値は、共通のYAML部分集合のスカラー、スカラーの配列、または文字列キーのマッピングに限る。
その内部でオブジェクトの配列は使用できない。Coreは値を変更せずに保持するが、合否、コンテキスト、コマンド、権限へは使わない。

## 4. 関係フィールド

```yaml
relations:
  requires: [REQ-010, ADR-001]
  refines: [REQ-001]
  addresses: []
  supersedes: []
  related: [TECH-009]
```

Coreの語彙は、`requires`、`refines`、`addresses`、`supersedes`、`related`だけとする。意味と型は
[関係・トレースモデル](TECH-020.md)が定義する。旧`refs`は曖昧であるため、重大度`error`とし、自動変換しない。

## 5. テスト対応

`tests`の要素は次を持つ。

| キー | 型 | 必須 | 意味 |
|---|---|:--:|---|
| `path` | 文字列 | ○ | ワークスペース相対のテストファイル |
| `covers` | 文字列の配列 | ○ | 対応する規範文ID |
| `command` | 文字列 | — | `bitz.yaml`のコマンド名 |

`covers`に指定できる値は、次のいずれかに限る。

(a) 宣言する文書自身の規範文ID
(b) 宣言する文書が規範文を持たない場合の、その文書自身の文書ID
(c) 宣言する文書が`relations.refines`で直接参照する文書の規範文ID、または直接参照する規範文そのもの

存在しない規範文（`SPEC-TEST-COVERAGE-001`）と同じ対応の重複（§11の配列の重複。`SPEC-FM-SCHEMA-001`）は、重大度`error`とする。複合ワークスペースで(c)の参照先が別のワークスペースの文書または規範文である
場合、その参照先を修飾IDで`covers`に指定できる。ただし、宣言する文書がメンバーの文書で、参照先がルートワークスペースのものである場合に限る。
向きに反する要素は`SPEC-MULTI-DIRECTION-001`とする（複合ワークスペース仕様 §4.2）。ワークスペースをまたぐカバレッジの詳細は
[複合ワークスペース仕様](TECH-021.md)に従う。

コマンド名は、`tests[].command`、文書の`verify`の順で解決する。どちらもない場合、または解決したコマンド名が
`bitz.yaml`に存在しない場合、`verify`は診断`SPEC-VERIFY-BLOCKED-001`（`blocked`）とする。

テスト対応（test mapping）は対象の宣言であり、アサーションの十分性を証明しない。

## 6. 状態

### 6.1 REQとTECH

| 状態 | 意味 |
|---|---|
| `draft` | 編集中。構文の一部の警告を許容 |
| `approved` | 人間が意味を確認した適用可能な契約 |
| `outdated` | 再確認が必要で実装・検証に適用不能 |
| `rejected` | 不採用の終端履歴 |

許可する遷移は`draft -> approved|rejected`、`approved -> draft|outdated`、`outdated -> draft|approved`である。
`rejected`は終端とする。同一状態の維持を許可する。

### 6.2 ADR

状態は`proposed`、`accepted`、`rejected`、`superseded`とする。許可する遷移は
`proposed -> accepted|rejected`、`accepted -> superseded`で、`rejected`と`superseded`は終端とする。

### 6.3 TASK

状態は`open`、`done`、`cancelled`とする。許可する遷移は`open -> done|cancelled`で、`done`と`cancelled`は終端とする。

禁止された遷移は、診断`SPEC-STATE-TRANSITION-001`（重大度`error`、結果への効果`failed`）とする。基準版がない場合は、現在の語彙だけを検査し、
過去の状態を推測しない。基準版に存在しない新規文書は、現在の状態が種別の語彙として妥当であれば許可する。

文書を新しく作るときは、REQとTECHを`draft`、`approved`、`rejected`のいずれか、ADRを`proposed`、`accepted`、`rejected`のいずれか、
TASKを`open`で作る（[ADR-024](../../docs/specs/ADR-024.md)、[ADR-036](../../docs/specs/ADR-036.md)）。
Coreはこの作成時の規約を合否の判定に使わず、基準版に存在しない文書は、上のとおり現在の状態が種別の語彙として妥当かだけを検査する。
たとえば、ブランチの中で作って完了させたTASKは、基準版から見ると`done`で初めて現れる。

## 7. 適用可能性

- 規範的な強い関係の参照先にできるのは、`approved`のREQとTECH、`accepted`のADRだけである。
- `draft`は、目的が`interpret`のとき`advisory`とし、目的が`implement`または`verify`で起点にした場合は`blocked`とする。
- `outdated`と`rejected`は、強い関係の参照先にした場合と、目的が`implement`または`verify`で起点にした場合は、`blocked`とする。
- `approved`の有効な後継から`supersedes`されたREQまたはTECHは、適用できなくなる。旧文書の`status`は自動変更せず、
  Coreは起点を後継へ暗黙に差し替えない。
- `done`のTASKは、`verify`の再実行と`interpret`を許し、目的が`implement`で起点にした場合は`blocked`とする。
- `cancelled`のTASKは`interpret`だけを許す。
- ADRを起点にした`interpret`は、ADRの状態（`proposed`、`accepted`、`rejected`、`superseded`）によらず許す。強い関係の参照先にできるのが`accepted`のADRだけであること（上の1つ目）は変わらない。

有効な後継とは、旧文書を`relations.supersedes`で参照する同じ種別の文書のうち、適用可能な状態（REQとTECHは`approved`）にあるものである。

## 8. 承認済み要求の保護

承認済み要求の保護（approved requirement protection）が有効なとき、`check`は基準版の`approved`のREQとTECHを現在版と比較する。`title`、EARS-AIの規範文、強い関係を
変更しながら`status`を`draft`または`outdated`へ戻していない場合は、§8.1の途中の状態がない限り、診断`SPEC-SAFETY-APPROVED-001`（`failed`）とする
（[ADR-072](../../docs/specs/ADR-072.md)）。
基準版と現在版のどちらにも規範文がないTECHは、`title`と強い関係だけを比べる。

保護は、基準版と現在版の作業ワークスペースの設定のどちらかで有効なら有効とし、どちらの設定でも`safety.protectApprovedRequirements: false`と
明示した場合だけ無効とする。基準版に設定がない場合と、基準版の設定を読めないかスキーマに適合しない場合は、基準版の側を有効とみなす。
`--all-workspaces`では、各ワークスペースについて、そのワークスペース自身の基準版と現在版の設定で判定する（[ADR-082](../../docs/specs/ADR-082.md)）。

ここで比較する「EARS-AIの規範文」は、意味中間表現の意味フィールド（semantic fields）を指す。規範文は`id`で基準版と現在版を対応付け、
意味フィールドである`actor`、`activation`、`modality`、`reason`、`operation`、`extensions`を比べる。規範文の追加、削除、`id`の変更も意味の変更とする。
意味フィールドは、[コンテキストのハッシュ値の正規化仕様 §3.1.3](TECH-009.md#313-規範文)が保持するキーから`id`を除いたものと
同じ集合である。`source`や`raw`などの位置の情報や原文の字面は含めない。

`implements`、`tests`、`verify`、`related`、`x-`拡張、説明文だけの変更は、意味の変更に含めない。
基準版に存在しない新規のREQとTECHは、比較の対象外とする。`accepted`のADRの本文は、保護の対象にしない。

### 8.1 途中の状態

途中のコミット（intermediate commit）とは、`HEAD`から到達でき、基準版から到達できないコミットである。基準版と現在版がどちらも`approved`で意味が変わっている文書について、
途中のコミットのうち少なくとも1つが、同じIDの文書の状態を`draft`または`outdated`へ変えていれば、保護の違反としない
（[ADR-078](../../docs/specs/ADR-078.md)、[ADR-081](../../docs/specs/ADR-081.md)）。

- 途中の状態として認めるのは、コミットされた版だけとする。インデックスと作業ツリーの内容は現在版であり、途中の状態としない。
- 途中のコミットの集合が空であるとGitの履歴から確定する場合（基準版が`HEAD`と同じ場合と、`HEAD`が基準版の祖先の場合）は、下のシャロークローンの条件を見ず、
  端点の比較だけで判定する（[ADR-079](../../docs/specs/ADR-079.md)）。
- コミットが文書の状態を`draft`または`outdated`へ変えたとは、そのコミットの版の`status`が`draft`または`outdated`で、そのコミットの親の少なくとも1つで、
  同じIDの文書が存在しないか、その`status`が`draft`でも`outdated`でもないことをいう。親のないコミットでは、すべての文書の状態を変えたものとする。
  どの親でも同じIDの文書の状態が`draft`または`outdated`である版（状態を戻した後の編集、承認の前に分かれた枝の編集を含む）は、途中の状態として認めない。
- 途中のコミットとその親の文書は、現在版の作業ワークスペースのルートの配下の仕様文書を列挙し、IDで対応付ける。複合ワークスペースでは、
  現在版のカタログのメンバーのルートを使い、途中のコミットのカタログは読まない。途中のコミットの間にメンバーのルートを移した場合は、
  移す前のコミットの文書を対応付けない（違反のままになる側に倒す）。移す前のコミットを親とするコミットでは、その親に同じIDの文書が存在しないので、
  上の定義により、その版の状態が`draft`または`outdated`なら、そのメンバーの文書の状態を変えたものとなる。パスだけの変更は同じ文書とする。
- IDを読めない版は、[`check` §5](TECH-023.md#5-git基準版と変更集合)の索引に入らない版と同じとし（フロントマターの不正、
  ファイルごとの上限の超過を含む）、`draft`または`outdated`の版としない。途中のコミットまたはその親に同じIDの文書が2つ以上ある場合は、
  そのコミットのその文書の版を途中の状態として認めない。そのコミットを親とするコミットでは、その親との比較ではその文書の状態を変えたとせず、ほかの親との比較で状態を変えたと判定できる場合だけ、それによる（[ADR-079](../../docs/specs/ADR-079.md)）。
- 途中のコミットを読むのは、端点の比較（基準版と現在版だけの比較）で違反になった文書（違反の候補）がある場合だけとする。

次のどれかに当たる場合は、途中のコミットの集合を完全に得られないとし、読めた範囲で見つかった版によらず、違反のままとする
（診断レジストリ`CHECK-APPROVED-MEANING-HISTORY`）。判定のために、途中のコミットとその親のすべてについて、作業ワークスペースのルートの配下の
仕様文書のファイルを読む。ルートの外のオブジェクトが欠けていても、完全に読めないとはしない（[ADR-079](../../docs/specs/ADR-079.md)）。

- シャロークローンの境界のコミットのいずれかが、`HEAD`または基準版から到達できる。境界のコミットがどちらからも到達できない場合は、通常どおり判定する。
- 途中のコミット、その親、またはそれらの仕様文書のファイルの内容を、Gitから読めない（部分クローンで欠けたオブジェクトなど）。
- 途中のコミットの数が、`limits.historyCommitCount`を超える（[安全な入出力・互換性 §4.1](TECH-008.md#41-上限の設定)）。

### 8.2 診断の形

`SPEC-SAFETY-APPROVED-001`は、意味が変わった1文書に1件とし、`source`は現在版のその文書のファイルを指す。`source.key`は、変わった項目のうち最初のものとし、
順は`title`、強い関係（`relations.<関係型>`。関係型は[関係・トレースモデル §3](TECH-020.md#3-関係)の表の順で、`requires`、`refines`、`addresses`、
`supersedes`）、規範文（`statements`）とする。`evidence`は持たない。REQとTECHで同じとし、途中のコミットを完全には読めない場合も同じ形とする（[ADR-079](../../docs/specs/ADR-079.md)）。

`summary`は次の2つとする（[ADR-078](../../docs/specs/ADR-078.md)の決定5。`{種別}`は`REQ`または`TECH`）。

- 通常: `状態approvedの{種別}の意味変更時に文書の状態が戻されていません`
- 途中のコミットを完全には読めない場合: `状態approvedの{種別}の意味変更時に文書の状態が戻されていません（途中のコミットを完全には読めません）`

## 9. 管理済み文書の削除

基準版と現在版は`documentId`で対応付け、パスだけの変更はリネームとして同じ文書とする。基準版のIDが現在版に
存在しない場合は、種別や状態を問わず、診断`SPEC-STATE-TRANSITION-001`（`failed`）とする。基準版のIDが現在版のどこにもなく、基準版と同じパスに、現在版でIDを読めないファイルが
存在する場合は削除としない（[`check` §5](TECH-023.md#5-git基準版と変更集合)）。

Core検査を迂回した、過去に削除した後の再利用を、Gitの全履歴から検出することは保証しない。

「削除したIDを別の意味へ再利用しない」は規範として維持するが、Core 1.0はこれを機械検査しない。
Coreが保証するのは、現在の集合における重複検出（`SPEC-ID-DUPLICATE-001`）と、基準版から現在版への
管理済みの仕様文書の削除の検出（`SPEC-STATE-TRANSITION-001`）までであり、2時点の比較では、同一文書の改訂と
別の意味での再出現を区別できない。基準版より前の履歴における再利用の禁止は、Gitのレビューの責務とする。
[ADR-032](../../docs/archive/ADR-032.md)が定義していた
`EAI-CORE-ID-003`は、[ADR-037](../../docs/specs/ADR-037.md)に
よる置換に伴いCore 1.0の公開する診断から外し、コードを予約済みとする。

## 10. 拡張

プロジェクト固有のフィールドは`x-<name>`とする。Coreは保持するが、合否、コンテキスト、コマンド、権限へは使わない。

```yaml
x-owners: [auth-team]
x-risk: medium
```

`x-`で始まらない未知のフィールドは、診断`SPEC-FM-UNKNOWN-001`（重大度`warning`）とする。

## 11. YAML制約

- 構文の層は[ワークスペース・設定仕様 §8](TECH-017.md#8-yaml制約)の共通のYAML 1.2部分集合とする
- フロントマターは32 KiB以下、文書全体は1 MiB以下とする。フロントマターの大きさは、改行を正規化した後（CRLFとCRをLFへ置き換えた後）の本文で、
  開始の区切りの行と終了の区切りの行の間にある各行を、その行の改行（1バイト）を含めて数えたUTF-8のバイト数の合計とする。区切りの行自身は含めない。
  間に行がなければ0バイトとする。この2つの値は、`limits.frontmatterBytes`と`limits.specBytes`で小さくできる（[安全な入出力・互換性 §4.1](TECH-008.md#41-上限の設定)）
- 標準フィールドの構造はフロントマターのスキーマを正とし、`tests`だけオブジェクトの配列を許可する
- マッピングキーの同値性は、YAMLを解釈した後の文字列のコードポイントの完全一致で判定する
- フロントマター内のすべての配列は、フィールドごとに次の重複の規則を適用する

スカラーの配列の重複は、YAMLを解釈した後の値と型の完全一致で判定し、Unicode正規化、大文字と小文字の変換、パスの補正を行わない。
`tests`の要素は`(path, commandの有無と値, covers集合)`をキーのタプルとする。`covers`の集合は、値のコードポイント辞書順で
比較するため、記述順だけが異なる要素も重複である。マッピングキーの記述順は同値性へ影響しない。
同じ`path`でも`command`または`covers`が異なる要素は許可する。重複する配列は、フィールドの値域不正として
診断`SPEC-FM-SCHEMA-001`を返す。
この重複の規則は、参照の解決より前に、YAMLを解釈した後の値どうしの完全一致で判定する。複合ワークスペースで修飾の有無だけが異なる値
（`web`の文書の`REQ-002:AC-01`と`web::REQ-002:AC-01`）は、[複合ワークスペース仕様](TECH-021.md) §4により同じ対象を指すが、
重複とみなさず受理する。コンテキストのハッシュ値の材料では、修飾IDへ変換した後に重複排除する
（[コンテキストのハッシュ値の正規化仕様](TECH-009.md) §3.1.1）。

フロントマターのYAMLの構文不正、禁止された構文、キーの重複、フィールドの型・値域不正は
診断`SPEC-FM-SCHEMA-001`（重大度`error`、結果への効果`failed`）とする。必須のフィールドの欠如だけは
診断`SPEC-FM-REQUIRED-001`（重大度`error`、結果への効果`failed`）とする。同じ元の原因へ両方のコードを返さない。
