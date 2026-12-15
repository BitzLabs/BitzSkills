# SDDの拡張の文書の種類と関係

> **更新区分**　履歴保存（通常は更新不要）
>
> **位置づけ**　Core 1.0 の上に載せる SDD の拡張（NOTE、MS、PLAN、JOURNAL、spike）の種類、置き場、関係、共通の規則、拡張の管理
>
> **判断理由**　**`Closed`**（論点はすべて利用者が決定し、独立検分で承認された。拡張の規範（`plugins/bitz-sdd/spec/`）と ADR-091 へ反映し、bitz-sdd 0.9.0 までで実装した。`links`、`graph`、Core 1.1 の候補、複合ワークスペースが残る。進捗は[提案40](40_SDDの拡張の開発計画と進捗.md)）
>
> **参照先**　[決定記録](../02.設計書/10_決定記録/README.md)、[提案34](34_Coreと評価処理の現状整理と今後の方向性.md)、[提案42](42_Core-1.1開発計画と進捗.md)（Core 1.1 の計画と進捗）
>
> **更新・再確認条件**　原文の訂正が必要なとき。後続の決定は決定記録に残す
>
> **確認日**　2026-12-15

- 状態: `Closed`（全項目を決定済み。規範、ADR、実装への反映は[提案40](40_SDDの拡張の開発計画と進捗.md)。規範と食い違う場合は規範を正とする）
- 起草日: 2026-12-07
- 前提: Core 1.0（`v1.0.0`）の詳細設計（[03.詳細設計](../03.詳細設計/)）を正とする
- 関連する提案: [提案35（一覧案）](35_SDDの拡張の文書の種類と関係.md)、[提案36（note の設計案）](36_SDDの拡張のnoteの設計.md)、[提案37（MS・PLAN・JOURNAL・spike の設計案）](37_SDDの拡張のMS・PLAN・JOURNAL・spikeの設計.md)
- 経緯: 利用者との対話で論点を1つずつ決め、作業者と独立した検分を3回受けて承認された（2026-12-07）。本文中の「独立検分で実測」は、その検分で使い捨てのリポジトリを作って Core 1.0 を実行し、確かめた事実を指す
- 位置付け: 非規範の検討資料。規範、ADR、Core の仕様は変更しない。採用した内容は、拡張の規範（`plugins/bitz-sdd/spec/`）と ADR へ書き直す

## 1. 前提

- 既存の定義は、BitzSkills の Core 1.0 の詳細設計（`docs/03.詳細設計/`）を正とする。特に「文書・フロントマター・状態仕様」「文書種別・本文テンプレート」
  「関係・トレースモデル」「ワークスペース・設定仕様」「EARS-AI言語・意味中間表現仕様 §5」である。
- 本案は、note、MS、PLAN、JOURNAL、spike を、**Core 1.0 の仕様を変えずに**加える形を基本とする。Core の変更が要る点は §8 にまとめる。
- 先に作った「note の設計案」と「MS・PLAN・JOURNAL・spike の設計案」は、`.specs/`、`type` フィールド、Issue などの用語で書いていた。
  これらを本案に合わせて直す点は §9 にまとめる。

## 2. 文書の種類

| 種類 | ID | 置き場 | 所有 | 規範か | Core 1.0 での扱い |
|---|---|---|---|---|---|
| REQ | `REQ-[0-9]{3,}` | `.spec/requirements/` | Core | 規範 | 仕様文書として検査する |
| TECH | `TECH-[0-9]{3,}` | `.spec/technical/` | Core | 規範 | 仕様文書として検査する |
| ADR | `ADR-[0-9]{3,}` | `.spec/decisions/` | Core | 規範 | 仕様文書として検査する |
| TASK | `TASK-[0-9]{3,}` | `.spec/tasks/` | Core | 規範 | 仕様文書として検査する |
| PLAN | `PLAN-[0-9]{3,}` | `.spec/plans/` | SDD の拡張 | 規範（順序と通過の条件） | 予約済み。探索せず、中身を読まず、TASK の境界の検査から除く（ADR-074） |
| MS | `MS-[0-9]{3,}` | `.spec/plans/`（PLAN と同じ置き場。§10） | SDD の拡張 | 規範（外への約束） | 同上 |
| JOURNAL | 対象の TASK の ID | `.spec/journal/<TASK-ID>.md` | SDD の拡張 | 規範ではない | 予約済み。探索せず、中身を読まず、TASK の境界の検査から除く（ADR-074） |
| NOTE | `NOTE-[0-9]{3,}` | `.spec/notes/` | SDD の拡張 | 規範ではない | 未知のエントリとして警告する（`SPEC-WORKSPACE-UNKNOWN-001`）。TASK の境界の検査の対象になる（§8） |
| spike | 名前 | `sandbox/<名前>/` | 規約だけ | 規範ではない | `.spec/bitz.yaml` を置けば、単一ワークスペースでは入れ子のワークスペースになり、親の TASK の境界の検査から除かれる（ADR-074。`SPEC-TASK-BOUNDARY-003` の warning が出る） |

- 種別は、置いたディレクトリで決める。フロントマターに `type` を持たない（文書・フロントマター・状態仕様 §3）。
- 「SDD の拡張」の文書は、Core ではなく SDD のスキルと CLI（以下、SDD の拡張）が読み、検査する。Core は中身を読まないので、コンテキストのハッシュ値には影響しない
  （独立検分で実測）。ただし、Core 1.0 では、`.spec/notes/` と `.spec/extensions/` が未知のエントリの警告と TASK の境界の違反になり、Core の結果に影響する（§8）。
- Issue（GitHub の Issue）は、文書の種類にしない。TASK は「進行中の作業の一時的な分割であり、要求や Issue の代替ではない」（文書種別・本文テンプレート §5）。
  Issue との対応は、TASK の `x-issue` で表す（§12）。
- 先の設計案の「Issue」は、すべて TASK と読み替える。

## 3. 共通の規則

すべての種類に、Core の仕様文書と同じ規則を当てる。SDD の拡張の文書も、Core の規則に揃えておけば、後で Core へ移しやすい。
JOURNAL だけは例外とし、フロントマター、`status`、`# <id> <title>` の形の H1 を持たない（MS・PLAN・JOURNAL・spike の設計案 §4.1）。

| 規則 | 内容 | 根拠 |
|---|---|---|
| ファイル名 | `<ID>.md` または `<ID>-<slug>.md`。先頭の ID とフロントマターの `id` を一致させる | 文書・フロントマター・状態仕様 §1 |
| 必須のフィールド | `id`、`title`（1〜120文字の1行）、`status` | 同 §3 |
| 種別 | ディレクトリで決める。`type` を持たない | 同 §3 |
| 拡張のフィールド | 決まっていないフィールドは `x-<name>` とする。Core は保持するが、合否に使わない | 同 §10 |
| 値がないこと | 条件付きのフィールドに値がないときは書かない（省略する）。`null`、`~`、空文字列で表さない | 同 §3.1 |
| 大きさ | フロントマター 32 KiB 以下、文書全体 1 MiB 以下（安全の上限） | 同 §11 |
| H1 | フロントマターの直後の最初の行を `# <id> <title>` とする | 文書種別・本文テンプレート §1 |
| 日時 | `created_at` などの日時のフィールドを Core の仕様文書に足さない。日時と変更者は Git を正とする | 同 §1（`Revision History` を要求しない理由） |

最後の行に伴い、先の設計案の `created_at`、`updated_at` は持たないことを勧める。note の放置の報告（note の設計案 §9.5）は、
`updated_at` ではなく、そのファイルを最後に変更したコミットの日時（`git log -1 --format=%cI -- <file>`）で数える。

## 4. 関係の一覧

### 4.1 Core の関係（変えない）

`relations` は閉じたオブジェクトで、語彙は `requires`、`refines`、`addresses`、`supersedes`、`related` だけである（文書・フロントマター・状態仕様 §4）。

| 関係 | 強弱 | 宣言する種類 → 参照先 | 意味 |
|---|---|---|---|
| `requires` | 強い | REQ・TECH・ADR → REQ、TECH、`accepted` の ADR。TASK → REQ、TECH、TASK、`accepted` の ADR | 解釈・実行の前提 |
| `refines` | 強い | REQ → REQ（規範文）。TECH → REQ、TECH（規範文） | 具体化・制約 |
| `addresses` | 強い | TASK → REQ・TECH の規範文、規範文のない TECH | TASK が実装する対象 |
| `supersedes` | 強い | 同じ種類どうし（REQ、TECH、ADR） | 置換 |
| `related` | 弱い | 全種類 → 任意の文書 | 閲覧のための関連。閉包を増やさない |

Core の仕様文書のフィールドの `implements` は、**実装ファイルのパス**であり、文書の関係ではない（文書・フロントマター・状態仕様 §3）。

### 4.2 先の設計案の関係の置き換え

| 先の設計案の名前 | 宣言する種類 → 参照先 | 置き換え | 理由 |
|---|---|---|---|
| `constrained_by` | REQ・TECH → ADR | **`requires`** | Core の型制約がそのまま表す（REQ・TECH の `requires` は `accepted` の ADR を参照できる） |
| `informs` | ADR → REQ・TECH | **持たない** | `requires` の逆引きで求める。関係を両側に書かない |
| `implements`（Issue → TECH） | TASK → TECH | **`addresses`** | TASK の作業の対象は `addresses`。名前が `implements`（実装ファイル）と衝突する |
| `derived_from` | ADR → NOTE | **`x-derived-from`** | Core の `relations` に足すと Core の変更になる。拡張のフィールドなら Core 1.0 のまま使え、SDD の拡張が検査する |
| `plan`、`phase` | TASK → PLAN の段階 | **`x-plan`、`x-phase`** | 同上 |
| `risk` | TASK | **`x-risk`**、引き下げの記録は **`x-risk-downgrade`** | 同上。Core の仕様にも `x-risk` が拡張の例として載っている。`x-risk-downgrade` の項目は品質計画のスキーマの `downgradeApproval` に揃える |
| `about` | JOURNAL → TASK | **持たない** | ファイル名（`<TASK-ID>.md`）で決まる。フィールドに重ねて書かない |
| `analyzes`、`follows`、`related` | NOTE → 各種 | NOTE の `relations` に置く（§4.3） | NOTE は SDD の拡張の文書で、スキーマを SDD の拡張が持つ |
| `spike` | NOTE → sandbox | NOTE のフロントマター直下に置く（§4.3） | 参照先が文書ではなくパスなので、`relations` に入れない |
| `serves` | PLAN → MS | PLAN の `relations` に置く（§4.3） | 同上 |
| `after` | MS → MS | MS の `relations` に置く（§4.3） | 同上 |

### 4.3 SDD の拡張の関係

| 関係 | 置き場 | 強弱 | 宣言する種類 → 参照先 | 循環 | 閉包・注入 |
|---|---|---|---|---|---|
| `x-derived-from` | ADR のフロントマター直下 | 弱い（根拠） | ADR → NOTE | — | 辿らない |
| `x-plan` / `x-phase` | TASK のフロントマター直下 | 所属 | TASK → PLAN とその段階の ID | — | 辿らない。`sdd plan` が逆引きする |
| `x-risk` / `x-risk-downgrade` | TASK のフロントマター直下 | 属性 | TASK（Q0〜Q3 と、引き下げの記録） | — | — |
| `x-issue` | TASK のフロントマター直下 | 弱い（外部の参照） | TASK → GitHub の Issue（§12） | — | 辿らない |
| `serves` | PLAN の `relations` | 強い（SDD の拡張の中） | PLAN → MS | —（起こらない） | 辿らない（Core の閉包の外） |
| `after` | MS の `relations` | 強い（順序） | MS → MS | 禁止 | 辿らない |
| `analyzes` | NOTE の `relations` | 弱い | NOTE → REQ、TECH、ADR、TASK | — | 辿らない |
| `follows` | NOTE の `relations` | 弱い（時系列） | NOTE → NOTE | 禁止 | 辿らない |
| `related` | NOTE、PLAN、MS の `relations` | 弱い | 任意 → 任意 | 許可 | 辿らない |
| `spike` | NOTE のフロントマター直下 | 弱い | NOTE（`kind: spike`）→ `sandbox/<名前>/` | — | 辿らない |

規則:

1. **規範の文書（REQ、TECH、ADR、TASK、PLAN、MS）は、規範でない文書（NOTE、JOURNAL、sandbox の中）を強い関係で参照しない**。ADR の `x-derived-from` は根拠の記録で、弱い関係である。
2. **関係は、依存する側（または記録する側）が宣言する**。逆向きの一覧（ADR から蒸留元の NOTE、MS から PLAN、PLAN から TASK、TASK から JOURNAL）は、CLI が逆引きで求める。
3. **Core の閉包（`context` の対象展開）は、SDD の拡張の関係を辿らない**。Core の結果とコンテキストのハッシュ値は、SDD の拡張の文書を足しても変わらない。

### 4.4 関係の図

```mermaid
graph LR
  subgraph Core の仕様文書
    TASK -- addresses --> TECH
    TASK -- addresses --> REQ
    TECH -- refines --> REQ
    REQ -- requires --> ADR
    TECH -- requires --> ADR
  end
  subgraph SDD の拡張
    PLAN -- serves --> MS
    MS -- after --> MSP[MS（先行）]
    NOTE
    JOURNAL
  end
  TASK -. x-plan / x-phase .-> PLAN
  ADR -. x-derived-from .-> NOTE
  NOTE -. analyzes .-> TECH
  JOURNAL -. ファイル名 .-> TASK
  NOTE -. spike .-> SANDBOX[sandbox/名前]
```

実線は強い関係、点線は弱い関係、所属、記録を表す。

## 5. 状態の語彙

| 種類 | 状態 | 作成するときの状態 | 根拠 |
|---|---|---|---|
| REQ、TECH | `draft`、`approved`、`outdated`、`rejected` | `draft`、`approved`、`rejected` | 文書・フロントマター・状態仕様 §6.1 |
| ADR | `proposed`、`accepted`、`rejected`、`superseded` | `proposed`、`accepted`、`rejected` | 同 §6.2 |
| TASK | `open`、`done`、`cancelled` | `open` | 同 §6.3 |
| PLAN | `draft`、`active`、`done`、`cancelled` | `draft` | 本案 |
| MS | `planned`、`active`、`done`、`cancelled` | `planned` | 本案 |
| NOTE | `open`、`concluded`、`archived`、`abandoned` | `open` | 本案 |
| JOURNAL | 持たない（記録ごとに `進行中`、`停止`、`完了待ち`、`訂正`） | — | 本案 |

SDD の拡張の文書の「作成するときの状態」は規約であり、Core と同じく合否に使わない。基準版にない文書は、状態の語彙が妥当かだけを検査し、遷移の検査は基準版にある文書だけに行う
（文書・フロントマター・状態仕様 §6.3 と同じ原則）。

先の設計案で ADR に `deprecated` を使った箇所があれば、Core の語彙に合わせて `superseded`（置換）か `rejected`（不採用）にする。Core には「廃止」の状態はない。

## 6. 循環の禁止

| 範囲 | 規則 | 検査する側 |
|---|---|---|
| `requires` と `refines` の依存グラフ、`supersedes` の連鎖、TASK どうしの `requires` | 禁止 | Core（関係・トレースモデル §4） |
| `related` | 許可（探索しない） | Core |
| MS の `after`、NOTE の `follows` | 禁止 | SDD の拡張 |
| PLAN の段階の順序と、TASK の `requires` | 前の段階の TASK が後の段階の TASK を `requires` したら error | SDD の拡張 |

PLAN の `serves` は PLAN から MS への辺だけで、MS は `serves` を宣言しないので、循環は起こらない。

## 7. 本文のタグと EARS-AI の規範文の候補

Core の走査器は、行が `- [` で始まり、角括弧の中が次のどれかに当たると、**規範文の候補**として扱う（EARS-AI言語・意味中間表現仕様 §5）。

1. `REQ`、`TECH`、`ADR`、`TASK` で始まる
2. ASCII の大文字で始まり、`-` か `:` を1個以上含む
3. `ACTOR`、`WHEN`、`MUST` などの Core のタグで始まる
4. 小文字の接頭辞と `:` で始まる（拡張タグ）

候補になった行は、Core が規範文として構文を検査する。独立検分の実測では、次のとおりだった。

- 字句が規範文 ID として不正な候補（`- [FACT:measured]`、`- [NOTE-012](...)`、`[MAYBE]`、`[TASKS]`、`[WHENCE]` など）は `EAI-CORE-ID-001`（error）になる。
- 妥当な規範文（`- [ADR-002:D-01] ...`）を ADR や TASK の本文に置くと `SPEC-STYLE-PLACEMENT-001`（`failed`）になる。

そのため、本文の記述のタグは、次の3つをすべて満たす大文字の1語にする。

1. `-` と `:` を含まない（規則2）
2. `REQ`、`TECH`、`ADR`、`TASK` で始まらない（規則1。`[TASKS]` も当たる）
3. Core のタグの13語（`ACTOR`、`ALWAYS`、`WHEN`、`WHILE`、`WHERE`、`IF_ERROR`、`MUST`、`SHOULD`、`MAY`、`REASON`、`THEN`、`GENERATE`、`CONSTRAINT`）で始まらない
   （規則3は前方一致なので、`[MAYBE]`、`[WHENCE]` も当たる）

| タグ | 候補になるか | 判断 |
|---|---|---|
| `[DECISION]`、`[REJECTED]`、`[RATIONALE]`、`[TRADEOFF]`、`[HYPOTHESIS]` | ならない | ADR でそのまま使える |
| `[OPTION]`、`[ASSUMPTION]`、`[RECOMMENDATION]`、`[OPEN]`、`[FACT]` | ならない | NOTE でそのまま使える |
| `[FACT:measured]`、`[FACT:code]`、`[FACT:source]` | **なる**（規則2。`EAI-CORE-ID-001`） | `[FACT]` にし、根拠の種類は本文に書く（例: `- [FACT] 実測: p99 は 420 ms（NOTE-012/bench.json）`） |

本文のリンクにも同じ注意が要る。`- [NOTE-012](../notes/NOTE-012.md)` のようにリスト項目の先頭に ID のリンクを置くと、角括弧の中が `NOTE-012`
（大文字で始まり `-` を含む）なので候補になり、`EAI-CORE-ID-001` になる。リスト項目では `- 詳しくは [NOTE-012](...)` のように、リンクの前に語を置く。

NOTE は Core が読まないので、今は診断にならない。それでも、NOTE を後で Core の仕様文書へ移す場合や、ADR へ蒸留するときに写す場合に備えて、同じ規則に揃える。

## 8. Core 1.0 のままでできること、Core の変更が要ること

| 項目 | Core 1.0 のまま | Core の変更が要る場合 |
|---|---|---|
| PLAN、MS、JOURNAL の置き場 | できる（`.spec/plans/`、`.spec/journal/` は予約済み） | — |
| TASK の `x-plan`、`x-phase`、`x-risk`、ADR の `x-derived-from` | できる（拡張のフィールドは保持され、合否に使われない） | 関係として Core に検査させたいなら、Core の語彙の追加（1.1 の候補） |
| NOTE の置き場 `.spec/notes/` | 警告（`SPEC-WORKSPACE-UNKNOWN-001`）が出る。TASK の作業の中で変えると TASK の境界の違反（`SPEC-TASK-BOUNDARY-001`）になるので、TASK の `changes` に入れる | `journal` と `plans` と同じく、予約し、TASK の境界の検査から除く（1.1 の候補） |
| 拡張の設定と記録の置き場 `.spec/extensions/` | ファイルを置くと警告が出る（設定は、置かなければ既定の値で動く）。TASK の作業の中で記録を足すと TASK の境界の違反になるので、TASK の `changes` に入れる | `.spec/notes/` と同じく、予約し、TASK の境界の検査から除く（1.1 の候補） |
| `sdd plan`、`sdd links`、`sdd lint` の拡張の検査 | SDD の拡張の CLI で実装できる | Core に取り込むなら 1.1 の候補（提案34 §13.2 の「PLAN と一覧の操作」「経過の記録」） |
| `context` で JOURNAL の最新の記録を添える | できない（Core は `.spec/journal/` を読まない） | Core の変更（1.1 の候補。提案34 §12.3） |
| 拡張が Core の仕様文書のフロントマター（`x-plan` など）を読む | 拡張が自分で読む（`check --full` の通過を前提にする。§11.2）。`context` の結果は `x-` のフィールドを返さない（独立検分で実測） | 文書の一覧（索引）を、`x-` のフィールドも含めて JSON で返す読取りの操作を加える（1.1 の候補。提案34 §12.2 の「一覧の操作」） |
| 変えたパスの一覧（検査の保護に使う） | 拡張が `git diff` で求め、Core の TASK の境界の検査と同じ除外を当てる | `check <TASK>` の結果に、変えたパスの一覧を含める（1.1 の候補） |
| NOTE を既定で注入しない | そのまま（Core は NOTE を読まない） | — |

NOTE の置き場は `.spec/notes/` に決めた（§10）。Core 1.1 で予約するまでは、警告が出る。

## 9. 先の設計案への修正点

2026-12-07 に、次の修正を2つの設計案へ反映した。

| 設計案 | 修正 |
|---|---|
| 両方 | `.specs/` を `.spec/` に、Issue を TASK に、`technical_specs/` を `technical/` に、`milestones/` を `plans/`（§10）に改める |
| 両方 | フロントマターの `type` を外す（種別はディレクトリで決める） |
| 両方 | `created_at`、`updated_at` を外し、日時は Git から求める（§3） |
| 両方 | 関係の名前を §4.2 のとおり置き換える。PLAN の `scope: phase` の対象は「段階の TASK と、その `addresses` の参照先（規範文の所有文書）」とする |
| note | H1 を `# NOTE-012 <title>` にする（`# [NOTE-012] ...` ではない） |
| note | `[FACT:measured]` などを `[FACT]` に改め、根拠の種類を本文に書く（§7）。lint の `NOTE-FACT-EVIDENCE` もこの形で検査する |
| note | ADR の状態に `deprecated` を使わない（§5） |
| MS・PLAN | TASK の `plan`、`phase`、`risk` を `x-plan`、`x-phase`、`x-risk` にする |
| MS・PLAN | JOURNAL の `about` を外す（ファイル名で決まる） |

## 10. 決める必要があること

未決: なし

決定済み:

| 項目 | 決定 |
|---|---|
| NOTE の置き場 | `.spec/notes/`。Core 1.0 では未知のエントリの警告（`SPEC-WORKSPACE-UNKNOWN-001`）が出る。Core 1.1 で `journal`、`plans` と同じく予約することを求める（§8） |
| MS の置き場 | `.spec/plans/` に PLAN と並べる。Core 1.0 で警告が出ない |
| 所有 | 段階的に移す。SDD の拡張で始め、§11.4 の条件を満たした部分だけを、ADR を立てて Core 1.1 へ移す |
| 拡張の置き場 | 新しいプラグインを作らず、`plugins/bitz-sdd` に入れる（§11.1） |
| Core 1.1 の候補 | `.spec/notes/` と `.spec/extensions/` の予約、`context` での JOURNAL の最新の記録の表示、文書の一覧（索引）を返す読取りの操作（§8） |
| Issue との対応 | TASK の任意の `x-issue` で GitHub の Issue を参照する。同期はしない。食い違いの報告（`sdd report --issues`）を用意する（§12） |
| 対象とする Issue の置き場 | GitHub だけ（§12.1） |
| GitHub の Milestone、Project との対応 | 対応しない（§12.4） |
| GitHub の自動リンク（autolink references） | 使わない（§12.4） |

## 11. 拡張の管理

### 11.1 置き場

```text
plugins/bitz-sdd/
├── plugin.json              # 版（SemVer）
├── pyproject.toml           # CLI の配布物（Core と同じく uv で作る）
├── core-compatibility.json  # 使う Core の操作。Core の API の範囲（coreApi）を足す
├── spec/                    # 拡張の規範（NOTE・MS・PLAN・JOURNAL の仕様）
├── schemas/                 # フロントマターの JSON Schema（拡張の規則の唯一の正本）
├── src/                     # 検査と CLI（sdd lint、sdd plan、sdd links、sdd report）
└── skills/                  # 既存のスキル（sdd-plan、sdd-implement、sdd-converge）
```

- 拡張の規範は `spec/`、機械が読む形は `schemas/` に置く。CLI は `schemas/` を読んで検査し、規則の定数を別に持たない。
- 設計の判断は、Core と同じ決定記録（`docs/02.設計書/10_決定記録/`）の ADR に残す。
- 本案、note の設計案、MS・PLAN・JOURNAL・spike の設計案は、合意の後に `spec/` の規範へ書き直す。

### 11.2 Core との境界

| 規則 | 内容 |
|---|---|
| Core の結果を変えない | 拡張は、Core の仕様文書の合否、コンテキスト、ハッシュ値に影響しない。Core が読む場所（REQ、TECH、ADR、TASK）には `x-` のフィールドだけを書く。例外として、Core 1.0 の TASK の境界の違反を避けるため、TASK のひな形は `changes` に記録の置き場を入れる（MS・PLAN・JOURNAL・spike の設計案 §3.6.3） |
| Core の内部に依存しない | Core の公開の CLI と JSON の結果だけを使う |
| Core の検査を先に通す | `sdd lint` は最初に `bitz check --full` を実行し、通過状態の場合だけ Core の仕様文書のフロントマターを読む。Core が禁じる構文（タグ、アンカー、重複したキーなど）が無いことは、Core の検査で保証される |
| 拡張の文書は拡張が読む | `.spec/notes/`、`.spec/plans/`、`.spec/journal/`、`.spec/extensions/` は拡張が読む。YAML の読み方は §11.6 による |

Core 1.1 で文書の一覧（索引）を返す読取りの操作が入れば、3つ目の規則の「拡張が Core の仕様文書を自分で読む」部分は、その操作の結果を読む形に置き換える。

「Core の結果を変えない」は、Core 1.0 では `.spec/notes/` と `.spec/extensions/` について成り立たない（§8）。Core 1.1 で予約されるまでは、
TASK の `changes` に入れる運用で TASK の境界の違反を避け、未知のエントリの警告は受け入れる。

### 11.3 版、試験、配布

| 項目 | 内容 |
|---|---|
| 版 | 拡張は Core と別の SemVer で管理する。必要な Core の API の範囲（例: `^1.0`）を `core-compatibility.json` の `coreApi` に宣言し（既存の `bitz-quality` の形にはこの項目がないので足す）、CLI の起動時に `bitz doctor --plugin bitz-sdd --plugin-version <版> --require-core-api ^1.0` で確かめる（ADR-061） |
| 文書の形式の版 | 拡張の設定（§13）に `schemaVersion` を置く。形式を壊す変更はメジャーの版を上げる |
| 試験 | 規則を仕様と fixture（入力の `.spec/` と、期待する検査の結果の JSON）で先に固め、実装はそれに合わせる。Gate A・B の認定までは求めず、CI で単体試験と fixture を回す |
| 出力 | 検査の結果は、決定的な JSON で出す |
| スキルの認定 | 既存の Skill Gate 0〜4 の枠組みで扱う |
| 配布 | GitHub Release（ADR-090 の形）。タグは Core の `v<版>` と区別して `bitz-sdd-v<版>` とする。ADR-090 は Core のタグだけを決めているので、拡張のタグの形は別の ADR で決める |

### 11.4 Core へ移す条件と手順

移す条件（すべてを満たす）:

1. Core の結果（`check`、`context`、`verify`）に関わるか、どのエージェントからも同じ結果になる保証が要る
2. 実地で使い、スキーマを変えずに一定の期間（例: 1つの MS の間）運用できた
3. 決定的に定義できる（日時や AI の判定に依存しない）

手順:

1. ADR を起票する。
2. 拡張の `spec/` と `schemas/` の該当部分を、Core の `docs/03.詳細設計/` へ**移す**（写さない）。
3. Core の fixture と実装を作り、Gate A・B を認定し直す。
4. 拡張の側は、その部分の検査を外し、Core の結果を読む形に切り替える。

### 11.5 拡張の lint の共通の規則

| 規則 | 重大度 | 内容 |
|---|---|---|
| EXT-ID-DUPLICATE | error | NOTE、MS、PLAN の ID が、同じ種類の中で重複している（並行するブランチの統合で起こる。Core の `SPEC-ID-DUPLICATE-001` に当たる） |
| EXT-SCHEMA | error | 拡張の設定（§13）が、拡張のスキーマに合わない。`schemaVersion` のメジャーの版を知らない |
| LINK-BROKEN | error | 本文の相対リンクや画像の参照先がない（全種類の文書。note の設計案 §10） |
| DOC-ORPHAN | info | 型のある関係も本文のリンクも、出入りがない文書（全種類） |
| EXT-RELATED-MISSING | warning | NOTE、PLAN、MS の `related` の参照先がない（Core の `SPEC-RELATION-ADVISORY-MISSING-001` に当たる） |

**基準版の決め方**: 基準版と比べる規則（`NOTE-TRANSITION`、`MS-TRANSITION`、`PLAN-TRANSITION`、`JOURNAL-APPEND-ONLY`、`JOURNAL-CLOSED`、
`TASK-RISK-LOWERED`、`ADR-ACCEPT-*`、検査の保護）は、Core の `check` と同じく `sdd lint --base <リビジョン>` で基準版を受け取る。既定は `HEAD`
（作業ツリーの変更だけを見る）とする。PR の CI では、統合先の先端との merge base を指定する。Core の `check` と同じ基準版を渡すことで、両者の判定の範囲を揃える。

### 11.6 YAML の読み方

拡張が読む YAML（拡張の文書のフロントマター、拡張の設定、Core の仕様文書の `x-` のフィールド）は、次の規則で読む。

- ライブラリは Core と同じ `ruamel.yaml==0.19.1` を使う。ただし、ライブラリの既定の型の変換に頼らない。独立検分の実測では、既定の読み方で、
  `2027-03-31` と `at: 2027-01-20` が日付に、`2027` が整数に、`commit: 0123456` が整数の 123456 に変わった。
- **スカラーはすべて文字列として読み**（暗黙の型の変換をしない読み方）、型はスキーマで決める。数値として扱う項目（設定の日数や件数など）は、スキーマで整数に変換する。
- この読み方では、`null`、`~`、`true` も文字列になる。そのため、値がないことは省略で表し（§3）、真偽値の項目は設けないか、スキーマで `"true"`・`"false"` の文字列として扱う。
- Core が禁じる構文（カスタムタグ、アンカー、エイリアス、マージキー、重複したキー、複数のドキュメント）は、拡張の文書でも禁じる（ワークスペース・設定仕様 §8 と同じ規則）。
- コミットの ID は40桁の16進数、日付は `YYYY-MM-DD` の文字列とする。例の YAML では、取り違えを避けるため引用符を付ける。

## 12. Issue との対応

### 12.1 書き方

```yaml
---
id: TASK-031
title: 購読側で在庫更新のイベントを冪等に処理する
status: open
x-issue: [BitzLabs/shop#12]      # 1件以上。同じリポジトリなら "#12" も可
---
```

- 対象は GitHub の Issue だけとする。
- 形式は `owner/repo#番号`、同じリポジトリなら `#番号` とする。URL は書かない（表記の揺れを防ぐため）。
- 配列とする。1つの TASK が複数の Issue に応えることがあるため。
- 任意とする。内部の整理など、Issue のない TASK もあるため。

### 12.2 向きと状態

- 宣言は TASK の側だけが行う。Issue から TASK への一覧は、CLI が逆引きで求める。Issue の本文やコメントへ、自動では書き込まない。
- 状態は同期しない。Issue を閉じても TASK は `done` にならない。TASK の完了は、人が検証の結果を見て決める。
- PR の本文には「TASK: TASK-031」と「Closes #12」の両方を書く。Issue はマージで閉じ、TASK は PR の中で `done` にする。

### 12.3 検査と報告

| 規則 | 重大度 | 判定 | 内容 |
|---|---|---|---|
| TASK-ISSUE-FORMAT | error | 決定的（ネットワークを使わない） | `x-issue` の形式が `owner/repo#番号` または `#番号` でない。配列の重複 |
| `sdd report --issues` | 終了コードを非0にしない | ネットワークを使う（`gh` の認証を使う） | Issue が存在しない、Issue は閉じたのに TASK が `open`、TASK は `done` なのに Issue が開いている、などの食い違いを一覧にする |

- Issue の実在と状態はネットワークに依存するので、lint に入れない。日時に依存する検査を報告に回したのと同じ考え方である。
- `sdd report --issues` は、`gh` が使えない、または認証がない場合は、その旨を表示して終わる。lint の結果には影響しない。

### 12.4 範囲の外

- GitHub の Milestone と Project には対応しない。MS と PLAN は、リポジトリの中の文書だけで完結させる。
- GitHub の自動リンク（autolink references）は使わない。TASK のファイル名に slug を付けてよい（一覧案 §3 のファイル名の規則のまま）。

### 12.5 AI への渡し方

Issue の本文とコメントは、外部の人が書いた**信頼できない入力**として扱う。

- Core の `context` にも、SDD のスキルの既定のコンテキストにも、Issue の本文を入れない。
- 必要なときだけ、スキルが明示して取得し、信頼できない入力であることを示してから渡す（本文に紛れ込ませた指示への対策）。
- 規範として使うのは、Issue から書き起こした REQ、TECH、ADR、TASK だけとする。

## 13. 拡張の設定

- 置き場は `.spec/extensions/<プラグイン ID>.yaml` とする。SDD の拡張は `.spec/extensions/bitz-sdd.yaml` を使う。
  品質管理のプラグインなど、ほかのプラグインも同じ形で置ける。
- プラグインが保存するデータ（品質計画やレビューの結果など）は、`.spec/extensions/<プラグイン ID>/` に置く
  （例: `.spec/extensions/bitz-quality/TASK-031/plan.json`。MS・PLAN・JOURNAL・spike の設計案 §3.6.2）。
- Core の `.spec/bitz.yaml` には書かない。Core の知らないキーは警告（`SPEC-CONFIG-UNKNOWN-001`）になる。
- すべての項目に既定の値を持たせ、ファイルがなくても動くようにする。変えたいときだけ置く。
- Core 1.1 で `.spec/extensions/` を予約する（中身を読まない）ことを求める。それまでは、ファイルを置くと警告（`SPEC-WORKSPACE-UNKNOWN-001`）が出る。
- 複合ワークスペースでは、各ワークスペースの `.spec/extensions/` に置く（`bitz.yaml` と同じ単位）。

```yaml
schemaVersion: "1.0"
sizeGuidelines:
  adr: {chars: 5000, lines: 120}
  note: {chars: 20000, lines: 600}
  task: {chars: 3000, lines: 80}
stale:
  noteDays: 60
  taskDays: 14
riskFloors:                    # パスごとの最低帯（MS・PLAN・JOURNAL・spike の設計案 §3.2.1）
  - paths: [src/auth/]
    band: Q3
    aspect: security
protectedChecks:               # 検査の保護で足すパス（同 §3.7）
  paths: [tests/fixtures/]
selfRepair:                    # 自己修復の上限（同 §3.10.1）
  sameFailureLimit: 3
  totalLimit: 10
journal:                       # JOURNAL の長さの目安と、渡す量（同 §4）
  entriesSinceSummary: 20
  chars: 30000
  contextEntries: 5
```

項目は、各設計案で決めたものを順に足す。

## 14. 範囲の外（後で決める）

- **複合ワークスペース**: 本案と2つの設計案は、単一ワークスペースを対象とする。複合ワークスペースでの扱い（`analyzes` や `x-plan` の修飾 ID、
  ADR-073 のワークスペースをまたぐ参照の向きとの関係、入れ子のワークスペースの規則が複合ワークスペースには当たらないこと）は、後で決める。

