# SDDの拡張のMS・PLAN・JOURNAL・spikeの設計

> **更新区分**　履歴保存（通常は更新不要）
>
> **位置づけ**　マイルストーン、計画と通過の条件、経過の記録、使い捨ての検証の設計
>
> **判断理由**　**`Closed`**（論点はすべて利用者が決定し、独立検分で承認された。拡張の規範（`plugins/bitz-sdd/spec/`）と ADR-091 へ反映し、bitz-sdd 0.9.0 までで実装した。設計から変えた点は提案40 §4。自己修復の上限は ADR-096 で採り、`selfRepair` の設定は作らない。進捗は[提案40](40_SDDの拡張の開発計画と進捗.md)）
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

本案は[提案35](35_SDDの拡張の文書の種類と関係.md)（以下、一覧案）を前提とする。種類、置き場、共通の規則、関係の名前、YAML の読み方、基準版の決め方は一覧案に従う。

## 1. 全体像

文書の種類の一覧は一覧案 §2、関係の一覧と図は一覧案 §4 を正とし、本案では繰り返さない。本案が扱うのは次の4つである。

| 種類 | 置き場 | 区切り | 規範か |
|---|---|---|---|
| MS（マイルストーン） | `.spec/plans/MS-<番号>-<slug>.md` | 外に約束する節目 | 規範 |
| PLAN（計画） | `.spec/plans/PLAN-<番号>-<slug>.md` | 内部の進め方 | 規範（順序と通過の条件） |
| JOURNAL（経過の記録） | `.spec/journal/<TASK-ID>.md` | 作業の単位（TASK）と時間 | 規範ではない |
| spike（使い捨ての検証） | `sandbox/<名前>/` | 実験 | 規範ではない |

- MS と PLAN と JOURNAL は SDD の拡張の文書で、Core 1.0 は中身を読まない。`.spec/plans/` と `.spec/journal/` は予約済みで、TASK の境界の検査からも除かれる（ADR-074）。
- 作業の単位は Core の TASK である。Issue（GitHub の Issue）は文書の種類にしない（一覧案 §2、§12）。
- 本案は、単一ワークスペースを対象とする。複合ワークスペースでの扱いは、後で決める（一覧案 §14）。

### 1.1 関係の向きの原則

一覧案 §4.3 の3つの規則に従う。

1. 規範の文書は、規範でない文書（NOTE、JOURNAL、sandbox の中）を強い関係で参照しない。
2. 関係は、依存する側（または記録する側）が宣言する。逆向きの一覧（MS に仕える PLAN、PLAN に属する TASK、TASK の JOURNAL）は、CLI が逆引きで求める。
3. Core の閉包は、SDD の拡張の関係を辿らない。

### 1.2 規模に応じた使い分け

| 規模 | 使う文書 |
|---|---|
| 小さい作業 | TASK だけ。PLAN にも MS にも属さなくてよい |
| まとまった機能 | MS（任意）と、1段階の PLAN（§3.4）、TASK |
| 段階を踏む変更 | MS と、複数の段階の PLAN、TASK |

- MS には段階を持たせない。段階と通過の条件の置き場は PLAN だけとする（置き場を2か所にすると、検査と CLI が2通り要るため）。
- PLAN のない MS も許す。MS を外への約束の記録にだけ使う場合で、`done` は人の判断で付ける。

## 2. MS（マイルストーン）

### 2.1 フロントマター

```yaml
---
id: MS-002
title: 注文処理の非同期化の公開
status: planned            # planned | active | done | cancelled
target: "2027-Q1"          # 任意。§2.2 の形
target_label: 在庫サービスの移行の後   # 任意。期日を数値で言えないときの表示
relations:
  after: [MS-001]          # 先に達成する MS（強い関係。順序の依存）
---

# MS-002 注文処理の非同期化の公開
```

| フィールド | 必須 | 内容 |
|---|---|---|
| `id` / `title` / `status` | ○ | 一覧案 §3 の共通の規則。`status` は §2.3 の4つの状態 |
| `target` | 任意 | 目標の時期。§2.2 の形のどれかの文字列 |
| `target_label` | 任意 | 人が読む目安。`target` がないときの表示に使う。`target` と併用してもよい |
| `relations.after` | 任意 | 先に達成する MS。期日がなくても、順序で並べられる |

本文には、範囲（含むもの、含まないもの）と完了条件を書く。完了条件は、仕える PLAN の最後の段階の通過の条件と対応させる。

### 2.2 目標の時期の書き方

期日は任意で、おおよその表示を許す。機械が並べ替えと矛盾の検査に使えるよう、形を決めて書く。値は文字列として読む（一覧案 §11.6 の YAML の読み方）。

| 精度 | 形 | 例 | 期間 |
|---|---|---|---|
| 日 | `YYYY-MM-DD` | `2027-03-31` | その日 |
| 月 | `YYYY-MM` | `2027-03` | その月 |
| 四半期 | `YYYY-Qn` | `2027-Q1` | 1〜3月など |
| 半期 | `YYYY-Hn` | `2027-H1` | 1〜6月、7〜12月 |
| 年 | `YYYY` | `2027` | その年 |
| なし | （書かない） | — | `target_label` と `after` の順序だけで表示する |

- 表示は精度のまま行う（`2027-Q1` を `2027-03-31` に変えて表示しない）。
- 並べ替えは、期間の終わりの日、同じなら精度の細かい順、期日のない MS は `after` の順で、期日のある MS の後に並べる。
- 年度の形（`FY2027-Q1` など）は、今は入れない。年度で言いたいときは、`target_label` に年度の言い方（例: `2027年度上期`）を書き、
  `target` に暦年の期間（例: `2027-09`）を併記する。形を足すのは既存の解釈を変えない追加なので、必要になってから足す。
  足すときは、年度を**始まる年**で呼ぶ（日本の「2027年度」＝2027年4月〜2028年3月）。始まりの月は拡張の設定で決める。

### 2.3 状態と遷移

| 状態 | 意味 | 遷移 |
|---|---|---|
| `planned` | 予定。範囲と完了条件を書いた | `active` か `cancelled` へ |
| `active` | 取り組み中 | `done` か `cancelled` へ |
| `done` | 達成した | 終端。仕える PLAN の最後の段階が通過を記録していること（`MS-DONE`） |
| `cancelled` | 取りやめた | 終端。理由は本文に書く（Core の TASK と同じく、必須の節にはしない） |

- 作成するときは `planned` で作ることを規約とする。ただし、Core と同じく、作成時の規約は合否に使わない。基準版にない MS は、状態の語彙が妥当かだけを検査する
  （文書・フロントマター・状態仕様 §6.3 と同じ原則）。
- 遷移の検査（`MS-TRANSITION`）は、基準版にある MS だけに行う。
- 終わりの状態の言葉は、TASK と PLAN と同じ `done`・`cancelled` に揃える。作業の系統（TASK、PLAN、MS）で語彙を1つにし、CLI の表示と検査の規則を共通にする。
- 時期を変えるときは `target` を書き換え、状態は戻さない（`active` から `planned` へは戻さない）。
- note の `concluded`・`archived`・`abandoned` は、作業の完了ではなく検討の結論を表すので、別の言葉のままにする。

### 2.4 MS の検査と報告

| 規則 | 重大度 | 内容 |
|---|---|---|
| MS-SCHEMA | error | 必須のフィールド、`status` の語彙、ID とファイル名の一致、H1 の一致 |
| MS-TARGET-FORMAT | error | `target` が §2.2 の形でない |
| MS-AFTER-MISSING | error | `after` の参照先の MS がない |
| MS-ORDER-CYCLE | error | `after` が循環している |
| MS-ORDER-TARGET | warning | 先行の MS の期間の始まりが、後続の MS の期間の終わりより後にある（順序と期日の矛盾） |
| MS-TRANSITION | error | 基準版にある MS で、§2.3 にない遷移 |
| MS-DONE | error | `done` なのに、仕える PLAN の最後の段階が通過を記録していない。仕える PLAN がない MS には行わない |

ID の重複は、一覧案 §11.5 の共通の規則（`EXT-ID-DUPLICATE`）で検査する。

期日を過ぎたかどうかは、日時に依存するので lint に入れない。`sdd report --overdue` で一覧を出す。基準の日は、既定で HEAD のコミットの日時とし、
期間の終わりの日と比べる（`2027-Q1` なら 2027-03-31）。

## 3. PLAN（計画）

### 3.1 判定の原則

1 系の検討資料の Gate 1〜5 は、変更ごとに5つの関門を順に通す形で、AI による意味の突合（Gate 4）を止める関門にし、
文書の状態を自動で `verified` に変えていた（Gate 5）。Core 1.0 の状態の語彙には `verified` がなく、状態は人が宣言する（ADR-024）。
1 系の実績（出口条件が3周回しても動かなかったこと、自己レビューが独立したレビューより約1.3点甘かったこと）と、外部の知見
（DORA 2025、METR の実験、LLM による判定の研究、Thoughtworks の Radar）から、PLAN の通過の条件は次の原則で決める。

1. **止める条件は、決定的な機械検査と、人の承認だけにする**。同じコミットなら、誰がいつ判定しても同じ結果になるものに限る。
2. **AI のレビューは止める条件にしない**。独立した文脈で行い、観点を決め、指摘を証拠として残す。AI の判定は、人に確かめさせるきっかけとして使う。
   採点はプロンプトに敏感で、自己の生成物をひいきする傾向も報告されている。
3. **求める厳しさは、TASK のリスクの帯（Q0〜Q3）で決める**。すべての変更に同じ手続きを課さない。1 系の「縮退フロー」（Gate を飛ばす規則）は、帯で一般化する。
4. **検査を保護する**。止める条件の検査（試験、lint の規則、検査の設定、通過の条件そのもの）は、判定される変更の中で書き換えられないようにする（§3.7）。
5. **`sdd plan status` は自分では実行せず、状態とコミットした記録を読む**。Git で管理しない手元の結果は読まない。実行は、明示したときだけ行う。
6. **段階の通過は記録する（ラッチ）**。毎回計算し直さない。記録の後の回帰は知らせるが、通過は取り消さない。

### 3.2 リスクの帯（Q0〜Q3）

TASK は、リスクの帯を拡張のフィールド `x-risk` で宣言する（一覧案 §4.2）。帯は、その TASK に求める証拠を決める。

| 帯 | 例 | 求める証拠 |
|---|---|---|
| Q0 | 文言、コメント、動作を変えない整理 | 機械検査（Core の `check` と `sdd lint`）が通る |
| Q1 | 局所的で、元に戻せる。既存の契約の範囲内 | Q0 に加えて、対象の `verify` の記録（§3.6.1） |
| Q2 | 公開の契約、永続データ、複数のモジュール、性能 | Q1 に加えて、品質計画（必要な証拠の一覧）と、その証拠、独立した文脈の AI のレビューの記録 |
| Q3 | セキュリティ、不可逆、法令、大きな影響 | Q2 に加えて、人の明示の承認、復旧または攻撃の観点の証拠 |

```yaml
---
id: TASK-031
title: 購読側で在庫更新のイベントを冪等に処理する
status: open
relations:
  addresses: [TECH-004:C-03]
  requires: [TASK-028]
changes:
  - src/inventory/consumer/
  - tests/inventory/consumer/
  - .spec/extensions/bitz-sdd/TASK-031/
  - .spec/extensions/bitz-quality/TASK-031/
x-risk: Q2                 # Q0 | Q1 | Q2 | Q3
x-plan: PLAN-001
x-phase: P2
---
```

`changes` の最後の2行は、Core 1.0 で TASK の境界の違反を避けるためのものである（§3.6.3）。

#### 3.2.1 帯の決め方

判断の目安は、BitzSkills の提案30 と品質計画のスキル（`quality-plan`）の定義に揃える。8つの観点ごとに判断し、総合点や平均では決めない。
1つでも重大な観点があれば上の帯にする。判断できないときは、帯を書かずに人に戻す。観点の名前は、品質計画のスキーマのキーを使う。

| 観点 | キー |
|---|---|
| 機能と要求 | `function` |
| データ | `data` |
| セキュリティ | `security` |
| 互換性 | `compatibility` |
| 信頼性 | `reliability` |
| 性能 | `performance` |
| 供給網 | `supply-chain` |
| 運用 | `operations` |

| 誰が | 何をするか | 性質 |
|---|---|---|
| 機械（`sdd lint`） | TASK の `changes` と、拡張の設定の「パスごとの最低帯」（`riskFloors`）から、最低帯を求める | 決定的 |
| TASK を書く人かエージェント | 品質計画のスキルで帯を判断し、`x-risk` に書く。最低帯より上なら自由に上げてよい | 判断。根拠は品質計画に残す |

```yaml
# .spec/extensions/bitz-sdd.yaml
riskFloors:
  - paths: [src/auth/, src/payment/]
    band: Q3
    aspect: security
  - paths: [migrations/]
    band: Q2
    aspect: data
```

- `riskFloors` の `paths` と TASK の `changes` の照合は、**重なり**で判定する。`changes` の要素と `paths` の要素の一方が、他方の接頭辞
  （ディレクトリの区切りの境界で一致するもの）であれば、その最低帯を当てる。たとえば `changes: [src/]` は `src/auth/` の最低帯に当たる。
  比較は、Core のパスの字句の規則（ワークスペース・設定仕様 §9）に揃え、大文字と小文字を区別する。
- `x-risk` は、PLAN に属する TASK では必須とする（`PLAN-RISK`）。PLAN に属さない TASK では任意だが、`changes` が最低帯のパスに重なる場合は必須とする（`TASK-RISK-REQUIRED`）。

帯を下げるとき（最低帯より下にするとき、または基準版より下げるとき）は、提案30 と品質計画のスキルの規則のとおり、理由と承認者を記録し、
人の PR のレビューを経る。フィールドの形は、品質計画のスキーマの `risk.downgradeApproval` に揃える。

```yaml
x-risk: Q1
x-risk-downgrade:
  reason: 認証の処理には触れず、ログの文言だけを変える
  approvedBy: hide
  approvalReference: BitzLabs/shop#45    # 承認の PR かコメント
```

| 規則 | 重大度 | 内容 |
|---|---|---|
| TASK-RISK-REQUIRED | error | PLAN に属さない TASK の `changes` が最低帯のパスに重なるのに、`x-risk` がない |
| TASK-RISK-FLOOR | error | `x-risk` が `changes` から求めた最低帯より低く、`x-risk-downgrade` の3つの項目がそろっていない |
| TASK-RISK-LOWERED | error | 基準版より `x-risk` が下がっていて、`x-risk-downgrade` の3つの項目がそろっていない |

`approvedBy` と `approvalReference` は承認の**記録**であり、承認そのものではない（エージェントも書けるため）。実際の承認は、人がその PR をレビューしてマージすることである。
lint は記録の有無を検査し、PR のレビューで中身を確かめる。

### 3.3 フロントマター

```yaml
---
id: PLAN-001
title: 注文処理の非同期化
status: active             # draft | active | done | cancelled
relations:
  serves: [MS-002]         # 仕える MS（強い関係）
phases:
  - id: P1
    title: 並行の送信
    exit:
      - tasks: done
      - quality: {scope: phase}
  - id: P2
    title: 購読側の切替
    exit:
      - tasks: done
      - quality: {scope: phase}
      - spec: {id: TECH-004, status: approved}
  - id: P3
    title: 同期呼出しの削除
    exit:
      - tasks: done
      - quality: {scope: phase}
      - manual: 本番の監視で1週間、エラーの率が基準以内
---

# PLAN-001 注文処理の非同期化
```

- 段階は、`phases` の並びの順に進む。
- 本文には、段階ごとの目的、リスクと対策、変えない範囲を書く。
- 段階は、小さな TASK の集まりにする。大きな変更を1つの TASK に詰めない（DORA 2025 の「小さな単位で進めること」）。

#### 3.3.1 状態と遷移

| 状態 | 意味 | 遷移 |
|---|---|---|
| `draft` | 計画を書いている。段階の通過を記録しない | `active` か `cancelled` へ |
| `active` | 進めている | `done` か `cancelled` へ |
| `done` | すべての段階が通過を記録した | 終端 |
| `cancelled` | 取りやめた | 終端。理由は本文に書く |

作成するときは `draft` で作ることを規約とするが、MS と同じく合否には使わない。基準版にない PLAN は、状態の語彙が妥当かだけを検査する。

### 3.4 1段階の PLAN

小さなプロジェクトや、まとまった機能1つだけの場合は、段階が1つの PLAN で足りる。`sdd plan new --single-phase` で次のひな形を作る。

```yaml
---
id: PLAN-001
title: ログイン機能の公開
status: draft
relations:
  serves: [MS-001]
phases:
  - id: P1
    title: 実装と検証
    exit:
      - tasks: done
      - quality: {scope: phase}
---

# PLAN-001 ログイン機能の公開
```

### 3.5 通過の条件の種類

| 種類 | 区分 | 書き方 | 判定 | 止めるか |
|---|---|---|---|---|
| `tasks` | 静的 | `done`（段階の全件）または `{ids, status}` | TASK の状態 | 止める |
| `spec` | 静的 | `{id, status}` | 文書の状態（ADR の `accepted`、REQ と TECH の `approved` など）。人の承認を表す | 止める |
| `check` | 静的 | `clean` | 通過を記録するコミットで、Core の `check --full` が `passed` または `passed_with_warnings` | 止める |
| `lint` | 静的 | `clean` | 通過を記録するコミットで、`sdd lint` に error がない | 止める |
| `verify` | 記録 | `{scope: phase}` または `{ids}` | コミットした `verify` の記録（§3.6.1）が通過状態で、古くない | 止める |
| `quality` | 記録 | `{scope: phase}` | 段階の各 TASK が、自分の帯（§3.2）で求める証拠をそろえている（§3.6.2） | 止める（条件の結果が `unknown` のときも通さない。§3.9） |
| `review` | 記録 | `{scope: phase}` | AI のレビューの判定と指摘の記録を表示する | **止めない** |
| `phase` | 静的 | `{plan, phase}` | ほかの PLAN の段階が、通過を記録している | 止める |
| `manual` | 人 | 文 | 通過の記録に、人が確かめた結果を書く（§3.8） | 止める |

- `scope: phase` の対象は、段階に属する TASK（`x-plan` と `x-phase` で宣言したもの）と、それらの TASK の `addresses` の参照先の規範文、
  およびその規範文を所有する文書である。TASK の側の宣言から機械的に求めるので、PLAN に一覧を書かない。
- 「1週間」のような時間の条件は、時計で判定せず、`manual` として扱う。

### 3.6 記録の読み方

#### 3.6.1 `verify` の記録

Core の `verify --report` のレポート（`.spec/reports/`）は、Git で管理せず、ファイル名が実行の時刻で決まり、仕様でも「次回の合否判定への入力にしない」と
されている（結果・診断・終了コード §8）。そのため、PLAN の条件には使わない。

代わりに、`sdd record verify <TASK-ID>` が Core の `verify --format json` を実行し、その結果を `bitz-quality` の `core-observation` の形
（コマンド、対象のコミット `subjectCommit`（40桁）、結果の JSON、`sha256`）で、次の場所に保存してコミットする。

```text
.spec/extensions/bitz-sdd/TASK-031/observations/verify-<subjectCommit>.json
```

記録の置き場は、どのプラグインも `.spec/extensions/<プラグイン ID>/<TASK-ID>/` の形に揃える（§3.6.2 の `bitz-quality` と同じ）。

| 判定 | 内容 |
|---|---|
| 通過状態 | 記録の結果の `status` が `passed` か `passed_with_warnings` |
| 古い（`stale`） | 記録の `subjectCommit` から、判定するコミットまでの間に、TASK の `changes` のパス、`scope` の文書、その文書の `implements` と `tests[].path` のどれかが変わった。ただし、記録の置き場（`.spec/extensions/<プラグイン ID>/` の下）の変更は数えない。記録をコミットしたことで、記録自身が古くならないようにするためである |
| 受け付けない（`unknown`） | 記録の結果の `revision.dirty` が `true`（作業ツリーに未コミットの変更がある状態で採った） |

#### 3.6.2 `quality` の記録

`quality` の条件は、品質管理のプラグイン（`bitz-quality`）の既存のスキーマ（`quality-plan.schema.json`、`quality-review.schema.json`、
`core-observation.schema.json`）を読む。新しい形は作らない。どれも助言（`advisory`）の扱いで、品質の合格を認定しない。

止める条件は、機械で確かめられる部分だけとする。AI のレビューの判定（`decision`）は止める条件にせず、人に確かめさせるきっかけとして使う（原則2）。

| 帯 | 止める条件（決定的） |
|---|---|
| Q0 | Core の `check` と `sdd lint` が通っている |
| Q1 | Q0 に加えて、対象の `verify` の記録（§3.6.1）が通過状態で、古くない |
| Q2、Q3 | Q1 に加えて、(1) 品質計画（`plan.json`）がある、(2) 計画の `evidencePlan` のうち `priority: required` のすべての `evidenceId` について、レビューの記録の `collectedEvidence` に同じ `evidenceId` の項目があり、その `source` のファイルの SHA-256 が `sha256` と一致し、`subjectCommit` が §3.6.1 の意味で古くない、(3) 独立したレビューの記録（`review.json`）がある。`source` は、リポジトリの中の相対パスに限る。URL など、リポジトリの外を指す `source` は、ネットワークを使わずに確かめられないので、その証拠は集まっていないとみなす |

(2) は、レビューの記録の `missingEvidenceIds` を使わない。`missingEvidenceIds` は AI のレビュー担当が書く値なので、拡張が計画と集めた証拠を突き合わせて求める。

AI のレビューの判定の扱い:

| レビューの判定 | 扱い |
|---|---|
| `ready`、`ready_with_conditions` | 止める条件が満たされていれば `passed`。条件は段階の通過のときに表示する |
| `not_ready`、`unknown`（レビューの判定の値） | 止める条件が満たされていても、段階の通過の記録に、人が判定を確かめた結果（直した、または受け入れる理由）を書かなければ通さない |

品質計画とレビューの記録は、TASK ごとに次の場所に置き、Git で管理する。

```text
.spec/extensions/bitz-quality/
└── TASK-031/
    ├── plan.json                 # 品質計画
    ├── review.json               # 独立したレビューの記録
    └── observations/             # Core の結果の記録（core-observation）
```

品質管理のプラグインがない場合、Q2 と Q3 の TASK の `quality` は `unknown` になる。

#### 3.6.3 Core 1.0 の TASK の境界との関係

Core 1.0 の `check <TASK>` は、`.spec/plans/` と `.spec/journal/` の変更を TASK の境界の検査から除くが、`.spec/notes/` と `.spec/extensions/` の変更は除かない
（独立検分で実測）。そのため、TASK の作業の中で記録をコミットすると、`SPEC-TASK-BOUNDARY-001`（error）になる。

- Core 1.0 では、TASK の `changes` に、その TASK の記録の置き場（`.spec/extensions/bitz-sdd/<TASK-ID>/` と
  `.spec/extensions/bitz-quality/<TASK-ID>/`）を入れる。`sdd plan new` と TASK のひな形は、これを自動で入れる。
- Core 1.1 で、`.spec/notes/` と `.spec/extensions/` を `.spec/plans/` と同じ扱い（中身を読まず、TASK の境界の検査から除く）にすることを求める（一覧案 §8）。

### 3.7 検査の保護

止める条件の検査を、判定される変更の中で書き換えると、条件は形だけ通る（1 系では、恒真の試験で出口条件が空回りした）。
そのため、次の変更を「検査の変更」として検出する。

| 出どころ | 対象 |
|---|---|
| Core の仕様文書から自動で導く | 承認済みの REQ・TECH の `tests[].path`（規範文に対応づけた試験のファイル） |
| 既定で含める | `.spec/bitz.yaml`（`verify.commands` を含む）、`.spec/extensions/*.yaml`（拡張の設定のファイル。記録の置き場のディレクトリは含めない）、`.github/workflows/`（CI の定義） |
| PLAN から自動で導く | 今の段階と、通過を記録した段階の `exit`（通過の条件そのもの） |
| 拡張の設定で足す | lint の規則のファイル、試験のデータ（fixture）など |

```yaml
# .spec/extensions/bitz-sdd.yaml
protectedChecks:
  paths:                     # 自動と既定の分に、足すもの
    - pyproject.toml
    - tests/fixtures/
```

- 記録の置き場（`.spec/extensions/<プラグイン ID>/`）は、TASK ごとに記録を足す場所なので、保護の対象にしない。
- 変えたパスは、Core の `check <TASK>` の TASK の境界の検査と同じ集合とする。すなわち、基準版（一覧案 §11.5）と**作業ツリー**の差で、
  未追跡のファイルを含め、Core と同じ除外（`.spec/plans/`、`.spec/journal/`、入れ子のワークスペース）を当てる（独立検分で、Core が作業ツリーと
  未追跡のファイルを見ることを実測）。PR の CI では、きれいなチェックアウトで統合先との merge base を基準版にするので、作業ツリーの差はコミットの差と同じになる。
- Core 1.0 の `check` は変えたパスの一覧を返さないので、拡張が同じ規則で求める。`check` が一覧を返すようにするのは、Core 1.1 の候補とする（一覧案 §8）。

| 帯 | 検査の変更を含む TASK の扱い |
|---|---|
| Q0、Q1 | 警告を出し、通過の記録に「検査の変更あり」と残す |
| Q2、Q3 | 段階の通過の記録に、人が変更を確かめた結果を書かなければ、`quality` を `unknown` にする |

検査を変えるだけの TASK（例: 試験を先に足す TASK）を、実装の TASK と分けることを勧める。TASK の `changes` に検査のパスが入っているかで、事前に見分けられる。

### 3.8 段階の通過の記録

`sdd plan pass PLAN-001 P1` は、段階の条件をすべて評価し、すべて満たしていれば PLAN に通過を記録する。`manual` の条件と、人が確かめる事項
（§3.6.2 の `not_ready`・`unknown`、§3.7 の検査の変更）は、このときに結果を入力する。

```yaml
phases:
  - id: P3
    exit: [...]
    passed:
      commit: "e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3"   # 40桁
      at: "2027-01-20"
      by: hide
      manual:
        - condition: 本番の監視で1週間、エラーの率が基準以内
          result: 確認した。エラーの率 0.02%（基準 0.1%）
      notes:
        - 検査の変更あり（TASK-033 が tests/inventory/consumer/ を変更。内容を確認済み）
```

- 段階は、前の段階が通過を記録してから、次の段階へ進む。PLAN の状態が `active` のときだけ記録できる。
- `sdd plan pass` は、作業ツリーがきれいなとき（未コミットの変更と未追跡のファイルがないとき）だけ通過を記録する。判定の対象は `HEAD` のコミットで、
  `passed.commit` には `HEAD` のコミットの ID を書く。これで、`stale` の判定（コミットどうしの差）、検査の保護（作業ツリーとの差）、`check` と `lint` の条件が、
  同じ状態を見る。
- 通過の記録の後に条件が満たされなくなった場合（例: 文書の状態が戻った）、`sdd plan status` は警告を出すが、記録は取り消さない。
- 段階の通過は「次へ進む」という人の判断なので、`by` は必須とする。エージェントが代わりに記録しない。
- 通過の記録は PLAN のファイルに書く。Core は `.spec/plans/` を読まないので、記録を書いても Core の結果とハッシュ値は変わらない。

### 3.9 条件の結果

| 結果 | 意味 |
|---|---|
| `passed` | 満たしている |
| `failed` | 満たしていない（記録の結果が失敗、TASK が未完了など） |
| `unknown` | 判定できる材料がない（記録がない、品質計画がない、品質管理の仕組みがない、未コミットの状態で採った記録） |
| `stale` | 記録はあるが、その後に対象が変わった。通過とは認めない |

段階は、止める条件がすべて `passed` のときだけ通過できる。「一部だけ通過」は作らない。

### 3.10 TASK と CLI

TASK の側が、属する PLAN、段階、リスクの帯を宣言する（§3.2 の例）。PLAN の段階の一覧に TASK を書かない（§1.1）。

| コマンド | 内容 |
|---|---|
| `sdd plan status PLAN-001` | 段階ごとに、属する TASK（§4.3 の表示）、各条件の結果、AI のレビューの判定と未対応の指摘の件数、今の段階を表示する |
| `sdd plan status PLAN-001 --run-verify` | `verify` を実行して記録を作ってから判定する。既定では実行せず、記録を読む |
| `sdd plan next PLAN-001` | 着手できる TASK（今の段階に属し、`requires` の先行が完了したもの）を一覧にする |
| `sdd plan pass PLAN-001 P1` | 段階の条件を評価し、すべて満たしていれば通過を記録する（§3.8） |
| `sdd plan new [--single-phase]` | PLAN のひな形を作る。`--single-phase` で1段階の PLAN にする（§3.4） |
| `sdd record verify <TASK-ID>` | Core の `verify` を実行し、記録を保存する（§3.6.1） |

- 後の段階の TASK は、前の段階が通過を記録するまで着手しない。Core の `context` は PLAN を読まないので、この確認は SDD のスキルが、
  Core の `context <TASK> --purpose implement` を呼ぶ前に行う。TASK の `requires` の先行が未完了の場合は、Core 1.0 がすでに
  `CTX-TASK-DEPENDENCY-001`（`blocked`）で止める（独立検分で実測）。
- エージェントが試験を回して直すこと（1 系の Gate 3 の自己修復）は、TASK の中の作業として行い、通過の条件にはしない。

#### 3.10.1 自己修復の上限

| 項目 | 既定 | 内容 |
|---|---|---|
| 同じ失敗の連続 | 3回 | 同じ失敗（同じ試験、同じ診断のコード）が3回続いたら止める。失敗の内容が変わったら（進んでいれば）数え直す |
| 合計 | 10回 | 進んでいても、1つの TASK での実行が合計10回に達したら止める。TASK が大きすぎる兆しなので、分割を促す |
| 検査の書き換えの禁止 | — | 自己修復の中で、保護する検査（§3.7）を変えない。試験の側が誤っていると判断したら、直さずに止めて人に上げる |

```yaml
# .spec/extensions/bitz-sdd.yaml
selfRepair:
  sameFailureLimit: 3
  totalLimit: 10
```

- 止まったときは、JOURNAL に「停止」の記録を書く。最後の失敗の内容（コマンド、失敗した試験、診断）、試したこと、再開の条件を残す。
- 人が判断して再開したら、数は0から数え直す。
- この上限はエージェントの振る舞いの規則で、lint では検査できない。SDD のスキル（`sdd-implement`）の指示として守らせ、事後に JOURNAL の
  「検証と結果」の並びから、守られたかを確かめる。

### 3.11 PLAN の検査

| 規則 | 重大度 | 内容 |
|---|---|---|
| PLAN-SCHEMA | error | 必須のフィールド、`status` の語彙、ID とファイル名の一致、H1 の一致、`phases` の形（段階の ID の重複を含む） |
| PLAN-TRANSITION | error | 基準版にある PLAN で、§3.3.1 にない遷移 |
| PLAN-SERVES-MISSING | error | `serves` の参照先の MS がない |
| TASK-PLAN-MISSING | error | TASK の `x-plan` の参照先の PLAN がない |
| PLAN-PHASE-UNKNOWN | error | TASK の `x-phase` が、`x-plan` の PLAN にない |
| PLAN-RISK | error | `x-plan` を持つ TASK に、`x-risk` がない |
| PLAN-EXIT-REF | error | 通過の条件が参照する文書がない |
| PLAN-ORDER | error | 前の段階の TASK が、後の段階の TASK を `requires` している（順序の逆転） |
| PLAN-PASS-ORDER | error | 前の段階が通過を記録していないのに、後の段階が通過を記録している |
| PLAN-PASS-BY | error | 通過の記録に `by` がない。`commit` が40桁の16進数でない |
| PLAN-DONE | error | `done` なのに、通過を記録していない段階がある |
| PLAN-REGRESSION | warning | 通過を記録した段階の条件が、今は満たされていない |
| PLAN-CHECK-CHANGED | warning | 段階の TASK が検査を変更している（§3.7）。今の段階か、通過を記録した段階の `exit` が変わった場合も含む |

`serves` は PLAN から MS への辺だけで、MS は `serves` を宣言しないので、循環は起こらない。循環の検査は置かない。

## 4. JOURNAL（経過の記録）

### 4.1 置き場と形

- 1つの TASK に1ファイル。`.spec/journal/TASK-031.md`。対象の TASK はファイル名で決まり、フロントマターに重ねて書かない（一覧案 §4.2）。
- 追記だけを行う。過去の記録は書き換えない（誤りは、新しい記録で訂正する）。
- 規範ではない。TASK の本文に経過を書かない。TASK は実装のコンテキストに入るので、追記のたびにコンテキストのハッシュ値が変わり、
  `--expect-digest` の照合が `CTX-STALE-001` で止まる（BitzSkills の提案34 §12.3 で実測）。
- フロントマターと `status` を持たない。H1 は `# TASK-031 経過の記録` とする。この3点は、一覧案 §3 の共通の規則の例外である。

```markdown
# TASK-031 経過の記録

## 2026-12-07T14:20+09:00
- 状態: 進行中
- 行ったこと: 購読側の冪等性のキーを、注文 ID とイベントの版の組にした
- 検証と結果: `sdd record verify TASK-031` で passed（コミット a1b2c3d）
- 次に行うこと: 再送のときの重複の試験を足す

## 2026-12-08T10:05+09:00
- 状態: 停止
- 止まった理由: キューの再送の間隔の既定値が、TECH-004 の想定と違う
- 再開の条件: NOTE-015 で再送の方針を決める
```

### 4.2 記録の項目

1件の記録は、日時の見出し（H2）と、その下の項目の箇条書きである。

| 項目 | 必須 | 内容 |
|---|---|---|
| 見出しの日時 | ○ | ISO 8601、時差を含む。`sdd journal add` が書く |
| 状態 | ○ | `進行中`、`停止`、`完了待ち`（レビューなど）、`訂正` のいずれか。`訂正` は TASK の完了の後に誤りを直すときだけ使う |
| 行ったこと | ○（`訂正` では任意） | 短く |
| 検証と結果 | 任意 | 実行したコマンドと結果、コミット |
| 止まった理由、再開の条件 | 状態が `停止` のとき必須 | 再開の条件は、ほかの文書（NOTE、TASK）へのリンクで書けるとよい |
| 次に行うこと | 任意 | 再開する人（またはエージェント）への引継ぎ |
| 要約 | 任意 | それまでの経過、今の状態、未解決の点のまとめ。この項目を持つ記録を「要約の記録」と呼ぶ。古い記録は消さない |

### 4.3 使い道

- SDD のスキルは、Core の `context <TASK>` の結果に、**最新の要約の記録と、それより後の記録だけ**を「再開の情報」として添えてエージェントへ渡す。
  要約の記録がないときは、最新の記録を既定で5件まで渡す。全部を読むときは、ファイルを直接開く。
  Core は `.spec/journal/` を読まないので、コンテキストのハッシュ値には含まれない。Core の `context` が自分で添えるようにするのは、Core 1.1 の候補である（一覧案 §8）。
- TASK の表示の状態は、TASK の状態（`open`、`done`、`cancelled`）を増やさずに、次のように導く。

| TASK の状態 | JOURNAL | 表示 |
|---|---|---|
| `open` | 記録がない | 未着手 |
| `open` | 最後の記録の状態が `進行中`、`停止`、`完了待ち` | その状態 |
| `done` | — | 完了 |
| `cancelled` | — | 取りやめ |

### 4.4 JOURNAL の検査

| 規則 | 重大度 | 内容 |
|---|---|---|
| JOURNAL-TASK | error | ファイル名の TASK がない |
| JOURNAL-APPEND-ONLY | error | 基準版にある記録が変更または削除されている（基準版との比較で検査する） |
| JOURNAL-ENTRY | error | 必須の項目がない。`停止` で止まった理由か再開の条件がない |
| JOURNAL-ORDER | warning | 見出しの日時が、前の記録より前になっている |
| JOURNAL-CLOSED | error | TASK が `done` か `cancelled` になった後に、状態が `訂正` でない記録が追記されている |
| JOURNAL-SIZE | warning | 最後の要約の記録の後の記録が20件を超えた、またはファイル全体が30,000字を超えた。要約の追記か、TASK の分割を促す |

```yaml
# .spec/extensions/bitz-sdd.yaml
journal:
  entriesSinceSummary: 20     # 最後の要約の記録の後の記録の件数の目安
  chars: 30000                # ファイル全体の文字数の目安
  contextEntries: 5           # 要約の記録がないときに渡す最新の記録の件数
```

記録が長くなっても、古い記録を別のファイルへ移さない。移すことは基準版にある記録の削除になり、`JOURNAL-APPEND-ONLY` と矛盾するためである。
JOURNAL が長くなるのは、TASK が大きすぎる兆しでもある。

## 5. spike（使い捨ての検証）

### 5.1 置き場と規約

```text
sandbox/
└── event-queue-retry/
    ├── .spec/bitz.yaml  # 任意。置けば独立のワークスペースになる
    ├── README.md        # 問い、手順、結果の要約、NOTE へのリンク
    └── ...              # 検証のコード、設定、データ
```

- `.spec/` の外に置く。本体の lint、試験、カバレッジの対象から外す。
- `sandbox/<名前>/` に `.spec/bitz.yaml` を置くと、単一ワークスペースでは、Core はそこを入れ子のワークスペースとして扱い、親の TASK の境界の検査から外す
  （ADR-074 の Decision 1 と 2）。このとき、親の `check <TASK>` は `SPEC-TASK-BOUNDARY-003`（warning）で、除いたことを知らせる（独立検分で実測）。
  複合ワークスペースには、この規則は当たらない（ADR-074 の Decision 3。§1 のとおり、本案は単一ワークスペースを対象とする）。
- sandbox の中では、REQ、TASK、ADR を使って検証を進められる。sandbox の文書は本体の索引に入らない。本体に同じ ID の文書があると、本体の文書の参照は
  本体の文書に解決されるので、本体の文書から sandbox の文書を参照しようとしてはならない。
- 1つの spike に1つの note（`kind: spike`）を対応させる。note のフロントマターに `spike: sandbox/event-queue-retry` を書く（弱い関係）。
- 本体のコードは sandbox を参照しない。本体の規範の文書（ADR、REQ、TECH、TASK）は、sandbox の中の文書を参照しない。
- 結論を本体へ取り込むときは、note から ADR、TECH、TASK として書き直す。sandbox のコードをそのまま本体へ移さない。

#### 5.1.1 後始末

1. 結論の根拠になる計測のデータを、note の添付（`.spec/notes/NOTE-xxx/`）へ写す。
2. note の本文に、消す直前のコミットを書く（例: 「検証のコードは `sandbox/event-queue-retry/`（コミット `a1b2c3d` で削除）」）。
   後から `git checkout a1b2c3d -- sandbox/event-queue-retry` などで取り出せる。
3. 既定では、note を `concluded` にするのと同じ PR で sandbox を消す。note が `abandoned` になった場合も、同じく消す。
4. 残すときは、note のフロントマターの `spike_retained` に理由を書く（例: 次の版の検討で、同じ条件の計測を繰り返すため）。

消す理由は、使われない実験のコードがたまり、本体のコードと取り違えられ、古い依存がセキュリティの警告やビルドの対象に入り続けるためである。
Git の履歴には残るので、再現はできる。

BitzSkills の `AGENTS.md`（使い捨ての検証）と提案34 §12.4 は、結果を残す必要がある検証について、`sandbox/<名前>/` に仕様文書と結果をコミットして残すとしている。
本案を BitzSkills 自身に当てるときは、この規則との扱いの違いを揃える必要がある（§6）。

### 5.2 spike の検査

| 規則 | 重大度 | 内容 |
|---|---|---|
| SPIKE-NOTE | warning | `sandbox/` の下のディレクトリに、対応する note（`spike:` で参照するもの）がない |
| SPIKE-REF | error | 本体の規範の文書の本文のリンクが、`sandbox/` の中を指している |
| SPIKE-LEFTOVER | warning | note が `concluded`、`archived`、`abandoned` なのに sandbox が残っていて、`spike_retained` がない |

## 6. 決める必要があること

未決: なし

独立検分（2026-12-07、3回）の指摘を反映した際に、決めた内容に触れた7項目は、利用者が直し方のとおりで確認した（下の表の「検分による改め」の行）。

決定済み:

| 項目 | 決定 |
|---|---|
| MS の期日 | 任意。おおよその表示（月、四半期、半期、年、文の目安）を許す（§2.2） |
| MS の状態 | `planned`、`active`、`done`、`cancelled`。終わりの状態は TASK・PLAN と揃える。作成時の状態は規約で、合否に使わない（§2.3） |
| 拡張の設定の置き場 | `.spec/extensions/bitz-sdd.yaml`（一覧案 §13） |
| 年度の形 | 今は入れない。入れるときは始まる年で呼ぶ（§2.2） |
| 検査の保護（検分による改め） | 対象は、承認済みの REQ・TECH の `tests[].path`、既定の3つ（拡張は設定のファイルだけ）、PLAN の `exit`、設定の `protectedChecks.paths`。Q0・Q1 は止めずに記録し、Q2・Q3 は段階の通過で人が確かめた結果を要する（§3.7） |
| 自己修復の上限 | 同じ失敗が3回続いたら停止、合計10回で停止、自己修復では保護する検査を書き換えない（§3.10.1） |
| 品質計画と証跡（検分による改め） | 既存の `bitz-quality` のスキーマを読む。止めるのは計画の有無、必要な証拠の充足（拡張が突き合わせる）と古さ、レビューの有無だけ。置き場は `.spec/extensions/bitz-quality/<TASK-ID>/`（§3.6.2） |
| `verify` の記録（検分による改め） | Core のレポートは使わず、`sdd record verify` がコミットする `core-observation` の形の記録を読む（§3.6.1） |
| 規模に応じた使い分け | MS に段階は持たせない。小さい場合は1段階の PLAN のひな形を使う。PLAN のない MS と、TASK だけの運用も許す（§1.2、§3.4） |
| JOURNAL が長くなったとき | 要約の記録を追記し、古い記録は消さない。渡すのは最新の要約の記録とその後の記録だけ。長さの警告を出す。TASK の完了の後は `訂正` だけ追記できる（§4） |
| spike の後始末 | 既定は、note を `concluded` にする PR で消す。消す直前のコミットを note に書く。残すときは `spike_retained` に理由を書く（§5.1.1） |
| リスクの帯の決め方 | 提案30 の8つの観点と Q0〜Q3 に揃える。機械がパスから最低帯を求め、人かエージェントがそれより上で判断する。下げるときは、`x-risk-downgrade`（品質計画の `downgradeApproval` と同じ3項目）に記録し、人の PR のレビューを経る（§3.2.1） |
| MS と PLAN の置き場 | どちらも `.spec/plans/`（一覧案 §10） |
| JOURNAL の単位 | TASK ごと（§4） |
| PLAN と MS の境界 | MS は外への約束、PLAN は内部の進め方（§1） |
| PLAN の通過の条件 | 止めるのは機械検査と人の承認だけ。AI のレビューは記録で、人に確かめさせるきっかけ。厳しさはリスクの帯で決める。通過は記録する（§3） |
| `quality` の AI の判定（検分による改め） | レビューの判定が `not_ready` でも `unknown` でも、人が確かめた結果を通過の記録に書けば通す（§3.6.2） |
| Core 1.0 の TASK の境界（検分による改め） | 記録の置き場と note を TASK の `changes` に入れる。Core 1.1 で `.spec/notes/` と `.spec/extensions/` を境界の検査から除くことを求める（§3.6.3） |
| 対象の範囲（検分による改め） | 単一ワークスペースに限る。複合ワークスペースは後で決める（§1、一覧案 §14） |
| sandbox の後始末と BitzSkills の `AGENTS.md`（検分による改め） | 本案を BitzSkills 自身に当てるときに、`AGENTS.md` の規則と揃える（§5.1.1） |
| Gate 1〜5 | そのままは採らない。Gate 1・2 の出口は文書の状態（`spec`）、Gate 3 は試験の記録（`verify`、`quality`）、Gate 4 の構造の突合は機械検査（`check`、`lint`）、意味の突合は止めない `review` に取り込む。Gate 5 の状態の自動の変更は行わない（§3.1、§3.5） |
