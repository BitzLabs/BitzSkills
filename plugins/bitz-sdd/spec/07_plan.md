# PLAN とリスクの帯の規則（静的な検査）

本書は、計画（PLAN）の置き場、形、静的な検査と、TASK のリスクの帯の検査を定める（第3段）。設計の経緯は提案37 §3
（`docs/04.提案資料/37_SDDの拡張のMS・PLAN・JOURNAL・spikeの設計.md`）にある。用語は [02_note.md](02_note.md) §1 による。

第3段は、PLAN と TASK のフロントマターを読む静的な検査だけを行う。通過の条件の評価（`plan status`、記録の読み方、古さ、検査の保護、`PLAN-REGRESSION`、
`PLAN-CHECK-CHANGED`）は第4段（[08_plan_status.md](08_plan_status.md)）、`record verify` と `plan new` は第5段の前半（[09_write_commands.md](09_write_commands.md)）で加え、`plan pass` は第5段の後半（[10_plan_pass.md](10_plan_pass.md)）で加えた。

## 1. 置き場と探索（MS と PLAN に共通）

`.spec/plans/` の直下のエントリを、名前のコードポイントの辞書順に調べる。Core 1.0 は `.spec/plans/` を予約し、探索せず、TASK の境界の検査から除く。

| エントリ | 条件 | 扱い |
|---|---|---|
| MS ファイル | シンボリックリンクでない通常のファイルで、名前が `^MS-[0-9]{3,}(-.+)?\.md$` に合う | MS として検査する（[06_ms.md](06_ms.md)） |
| PLAN ファイル | 同じく、名前が `^PLAN-[0-9]{3,}(-.+)?\.md$` に合う | PLAN として検査する |
| それ以外 | 上に当たらない | `PLANS-FILE-UNKNOWN`（warning、パスはそのエントリ） |

- `.spec/plans` がなければ、MS と PLAN は0件とする。`.spec/plans` がシンボリックリンクでないディレクトリでなければ、0件とし、`.spec/plans` に `PLANS-FILE-UNKNOWN` を返す。
- ID は、note と同じくファイル名の先頭から決める（`MS-<数字>`、`PLAN-<数字>`）。同じ種類の中で同じ ID のファイルが2つ以上あれば、そのすべてに `EXT-ID-DUPLICATE` を返す。

## 2. 読み込み（MS と PLAN に共通）

02_note §3 の4つの段（1 MiB、UTF-8、フロントマター、32 KiB）で読む。止まったファイルには、ファイル名で決まること（§1 の規則、参照先としての存在）だけを当てる。
通ったファイルを「読めた MS」「読めた PLAN」と呼ぶ。本文の相対リンクには、02_note §9.1 の `LINK-BROKEN` を当てる（読めたファイルだけ）。

**値を使える PLAN** は、読めた PLAN のうち、スキーマの検証と §3.2 の2つ目と3つ目（段階の ID の重複、`at` の実在）の検査で `PLAN-SCHEMA` になる違反がないものとする
（`PLAN-PASS-BY` だけ、または §3.2 の1つ目の H1 とファイル名との ID の不一致だけなら値を使える。02_note §1、06_ms §2 と同じ）。

**通過の記録がある段階**は、段階のマッピングに `passed` のキーがあるものとする。`passed` の中身の誤りは `PLAN-PASS-BY` と `PLAN-SCHEMA` で見て、記録の有無には影響しない。

## 3. PLAN のフロントマター

形は [`schemas/plan-frontmatter.schema.json`](../schemas/plan-frontmatter.schema.json) による。

```yaml
---
id: PLAN-001
title: 注文処理の非同期化
status: active
relations:
  serves: [MS-002]
phases:
  - id: P1
    title: 並行の送信
    exit:
      - tasks: done
      - quality: {scope: phase}
    passed:
      commit: "e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e2f3"
      at: "2027-01-20"
      by: hide
  - id: P2
    title: 購読側の切替
    exit:
      - tasks: done
      - spec: {id: TECH-004, status: approved}
---
```

| フィールド | 必須 | 内容 |
|---|---|---|
| `id` | ○ | `PLAN-[0-9]{3,}` |
| `title` | ○ | note と同じ |
| `status` | ○ | `draft`、`active`、`done`、`cancelled` |
| `relations.serves` | — | 仕える MS の ID の配列（重複なし） |
| `relations.related` | — | note、MS、PLAN、Core の文書の ID の配列 |
| `phases` | ○ | 1件以上の段階の配列 |
| `phases[].id` | ○ | `^P[1-9][0-9]*$`。PLAN の中で重複しない |
| `phases[].title` | ○ | 空でない1行の文字列 |
| `phases[].exit` | ○ | 1件以上の通過の条件の配列（§3.1） |
| `phases[].passed` | — | 通過の記録（§3.3） |
| `x-<名前>` | — | 拡張のフィールド |

### 3.1 通過の条件の形

各条件は、キーが1つのマッピングとする。

| キー | 値 | 参照 |
|---|---|---|
| `tasks` | `done`、または `{ids: [TASK の ID, …], status: done か cancelled}`（`ids` は1件以上、重複なし） | `ids` の TASK |
| `spec` | `{id: Core の文書の ID, status: その種別の状態}`。状態は、REQ と TECH が `draft`・`approved`・`outdated`・`rejected`、ADR が `proposed`・`accepted`・`rejected`・`superseded`、TASK が `open`・`done`・`cancelled` | `id` の文書 |
| `check` | `clean` | — |
| `lint` | `clean` | — |
| `verify` | `{scope: phase}`、または `{ids: [TASK の ID, …]}` | `ids` の TASK |
| `quality` | `{scope: phase}` | — |
| `review` | `{scope: phase}` | — |
| `phase` | `{plan: PLAN の ID, phase: 段階の ID}` | その PLAN とその段階 |
| `manual` | 空でない1行の文字列 | — |

第3段は条件の形と参照先だけを検査し、条件を評価しない。

仕様と記録の分離を採るワークスペース（18_record_separation §2.1）では、条件を次のとおり書く。条件の形は変えず、lint も `plan status` も、これに反する条件を知らせない（PLAN のレビューで確かめる）。

- どの段階の条件にも、ADR の状態（`spec` の `id` に ADR を書くもの）を使わない。
- 決定の段階では、守る内容を持つ仕様（REQ か TECH）の承認を `spec` で条件にする。
- 守る内容を運用の規則に書く決定では、その規則に書かれたことの、人の確認を `manual` で条件にする。
- 守る内容がない決定では、決定の内容の、人の確認を `manual` で条件にする。

### 3.2 スキーマのほかの `PLAN-SCHEMA` の条件

- H1 とファイル名との ID の一致（02_note §5.1 と同じ規則）。
- `phases[].id` の重複。
- `phases[].passed.at` が実在する日でない（形はスキーマで検査する）。年は 0001〜9999、月と日はグレゴリオ暦で判定する（06_ms §3 と同じ。スキーマの `$defs/rules` の `yearRange`）。

### 3.3 通過の記録

| フィールド | 必須 | 内容 |
|---|---|---|
| `commit` | ○ | 40桁か64桁の小文字の16進数 |
| `at` | ○ | `YYYY-MM-DD` の実在する日（§3.2） |
| `by` | ○ | 空でない1行の文字列。段階の通過は人の判断なので、エージェントが代わりに書かない（規約。lint は検査できない） |
| `manual` | — | `{condition: 文字列, result: 文字列}` の配列 |
| `notes` | — | 空でない1行の文字列の配列 |

`commit` の字句の違反と `by` の欠けと `by` の値の違反は、スキーマの `x-diagnostic` により `PLAN-PASS-BY` とし、ほかの違反（`commit` と `at` の欠けを含む）は `PLAN-SCHEMA` とする。

## 4. PLAN の状態と遷移

| 基準版の状態 | 許す今の状態 |
|---|---|
| `draft` | `draft`、`active`、`cancelled` |
| `active` | `active`、`done`、`cancelled` |
| `done` | `done` |
| `cancelled` | `cancelled` |

遷移の検査の条件は、06_ms §4 と同じとする（基準版にちょうど1つあり、読めて、語彙に合う場合だけ）。

## 5. TASK の拡張のフィールド

PLAN とリスクの帯に関わる TASK のフィールドは、Core の TASK の文書のフロントマターの `x-` のフィールドとして書く。形は
[`schemas/task-extension.schema.json`](../schemas/task-extension.schema.json) による（Core のフィールドと、ほかの `x-` のフィールドは検査しない）。

| フィールド | 内容 |
|---|---|
| `x-plan` | 属する PLAN の ID |
| `x-phase` | 属する段階の ID（`^P[1-9][0-9]*$`）。`x-plan` と `x-phase` は、両方を書くか、両方を書かない |
| `x-risk` | リスクの帯。`Q0`、`Q1`、`Q2`、`Q3` |
| `x-risk-downgrade` | 帯を下げる記録。`reason`、`approvedBy`、`approvalReference` だけを持つマッピングで、各値は空でない1行の文字列。3つが**そろっている**とは、3つのキーがすべてあることをいう |

スキーマに合わない TASK には `TASK-EXT-INVALID`（error）を返し、その TASK の拡張のフィールドを、本書のほかの規則で使わない。

拡張は、Core の TASK の文書から、01_共通契約 §4.3 の `id`、`status`、`x-` のフィールドに加えて、`changes`（文字列の配列）と `relations.requires`
（`^TASK-[0-9]{3,}$` に合う値だけ）を読む。Core の `check` が通過状態のときに読むので、これらの形は Core が保証する。

## 6. リスクの帯

### 6.1 最低帯

拡張の設定の `riskFloors`（01_共通契約 §8）は、`{paths: [パス, …], band: Q0〜Q3, aspect: 観点}` の配列である。観点は、`function`、`data`、`security`、
`compatibility`、`reliability`、`performance`、`supply-chain`、`operations` のいずれかとする（品質計画のスキーマのキー）。

TASK の**最低帯**は、TASK の `changes` の要素と `riskFloors[].paths` の要素が**重なる**項目の `band` のうち、最も高いものとする。重なる項目がなければ、最低帯はない。

**重なり**: 2つのパスから、末尾の `/` を1つずつ除いた文字列を a と b とする。a と b が等しいか、a が `b + "/"` で始まるか、b が `a + "/"` で始まれば重なる。
比較は、大文字と小文字を区別し、Unicode の正規化をしない（01_共通契約 §1。提案37 §3.2.1 の「Core の字句の規則に揃える」のうち、正規化は行わない）。
末尾に `/` のない `changes: [src]`（Core ではファイルの完全一致）も `src/auth/` に重なると判定する（安全側に倒す）。

帯の高さは `Q0` < `Q1` < `Q2` < `Q3` とする。

### 6.2 規則

| 規則 | 重大度 | 条件 | 基準版 |
|---|---|---|---|
| `TASK-RISK-REQUIRED` | error | `status` が `open` で `x-plan` を持たない TASK に最低帯があり、`x-risk` がない | — |
| `TASK-RISK-FLOOR` | error | `status` が `open` の TASK の `x-risk` が最低帯より低く、`x-risk-downgrade` がそろっていない | — |
| `TASK-RISK-LOWERED` | error | 基準版の TASK（04_journal §6 の読み方）のうち同じ `id` のものがちょうど1つあり、その `x-risk` の値が `Q0`〜`Q3` のどれかで（基準版の TASK のほかのフィールドの妥当性は問わない）、今の TASK の `x-risk` がない（消した）か、それより低く、今の `x-risk-downgrade` がそろっていない。TASK の `status` によらず当てる。今の TASK が `TASK-EXT-INVALID` なら当てない（§5） | はい |

`approvedBy` と `approvalReference` は承認の記録で、承認そのものではない。lint は記録の有無だけを検査し、中身は人が PR のレビューで確かめる。

## 7. PLAN と TASK の規則

いずれも、パスは規則の主語の文書、行は `null` とする。「値を使う」は値を使える PLAN（と、`TASK-EXT-INVALID` でない TASK）だけを使うことを表す。
「Core」は Core の文書を読めた場合だけ行う（「一部」は Core の文書を使う判定だけを限る）。

| 規則 | 重大度 | 主語 | 条件 | 値を使う | Core | 基準版 |
|---|---|---|---|---|---|---|
| `PLANS-FILE-UNKNOWN` | warning | エントリ | §1 | — | — | — |
| `PLAN-SCHEMA` | error | PLAN | §3、§3.2 | — | — | — |
| `PLAN-PASS-BY` | error | PLAN | §3.3 | — | — | — |
| `PLAN-TRANSITION` | error | PLAN | §4 | はい | — | はい |
| `PLAN-SERVES-MISSING` | error | PLAN | `relations.serves` の値の ID の MS ファイルがない | はい | — | — |
| `PLAN-EXIT-REF` | error | PLAN | 通過の条件の参照先（§3.1 の「参照」）がない。TASK と Core の文書は Core の文書の `id` で、PLAN はファイル名の ID で探し、`phase` の段階は、その ID の値を使える PLAN のどれかの `phases[].id` にあるかで判定する（その ID の PLAN が値を使えなければ、段階は判定しない） | はい | 一部 | — |
| `PLAN-PASS-ORDER` | error | PLAN | 通過の記録を持つ段階より前の段階に、通過の記録がないものがある | はい | — | — |
| `PLAN-DONE` | error | PLAN | `status` が `done` で、通過の記録がない段階がある | はい | — | — |
| `EXT-RELATED-MISSING` | warning | PLAN | `relations.related` の値の ID の文書がない（06_ms §5 と同じ） | はい | 一部 | — |
| `TASK-EXT-INVALID` | error | TASK | §5 | — | はい | — |
| `TASK-PLAN-MISSING` | error | TASK | `x-plan` の値の ID の PLAN ファイルがない | はい | はい | — |
| `PLAN-PHASE-UNKNOWN` | error | TASK | `x-plan` の ID の値を使える PLAN がちょうど1つあり、その `phases[].id` に `x-phase` がない | はい | はい | — |
| `PLAN-RISK` | error | TASK | `status` が `open` で、`x-plan` があり、`x-risk` がない | はい | はい | — |
| `PLAN-ORDER` | error | TASK | `relations.requires` の値の ID を `id` に持ち、`TASK-EXT-INVALID` でなく、自分と同じ `x-plan` を持つ TASK B のどれかについて、その PLAN（値を使える PLAN がちょうど1つの場合）の `phases` の並びで、B の `x-phase` が自分の `x-phase` より後にある。B か自分の `x-phase` がその PLAN の `phases` にない場合、B の文書がない場合は当たらない | はい | はい | — |
| `TASK-RISK-REQUIRED`、`TASK-RISK-FLOOR`、`TASK-RISK-LOWERED` | error | TASK | §6.2 | はい | はい | `LOWERED` だけ |

- TASK の主語のパスは、その TASK の文書のパスとする。同じ `id` の TASK の文書が2つ以上あれば、それぞれを主語にする（Core が `SPEC-ID-DUPLICATE-001` で止めるので、通常は起こらない）。
- `PLAN-ORDER` の「B の文書がない場合」は、Core 1.0 が TASK の `relations.requires` の参照先の欠けを `SPEC-RELATION-MISSING-001` で先に拒否するので、通常は `EXT-CORE-CHECK-FAILED` になり、本節の TASK の規則は行わない（02_note §10.1 の `x-derived-from` と同じ）。
- PLAN から MS への辺は `serves` だけで、MS は PLAN を参照しないので、PLAN と MS の間に循環は起こらない。
