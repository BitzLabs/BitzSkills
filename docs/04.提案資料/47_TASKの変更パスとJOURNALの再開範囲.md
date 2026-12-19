# TASK の変更パスと JOURNAL の再開範囲

> **更新区分**　継続更新
>
> **位置づけ**　Core 1.1 の残る移管候補2件について、現行の利用先と実測から採否を検討する非規範の資料
>
> **判断理由**　**`Draft`**（ADR-105 で 1.1.0 への移管は保留。実地利用の計画は検討中）
>
> **参照先**　[提案40 E03・E05](40_SDDの拡張の開発計画と進捗.md)、[提案42 §2.2](42_Core-1.1開発計画と進捗.md)
>
> **更新・再確認条件**　実地での引き渡し・再開時に差が出たとき、利用側の契約や Core の採否が変わったとき
>
> **確認日**　2026-12-19

## 1. 推奨する扱い

[ADR-105](../02.設計書/10_決定記録/ADR-105_Core-1.1の採用範囲と公開前の受入条件を定める.md) により、今回の2件は Core 1.1.0 の公開条件への追加を保留した。実地の結果を §4 に沿って集め、個別に再判定する。

- `check <TASK-ID>` の境界検査で比較したパスは、違反理由の説明に使える。引き渡しに必要な変更全体や、PLAN の証拠が古くなったかを判定するための差分とは範囲が異なる。
- JOURNAL の再開範囲は既存の SDD 設定で決まる。まず拡張の共通手順に設定を反映し、Core の `context` とそのハッシュ値は維持する。

## 2. 変更パスを誰が使うか

| 利用先 | 比較するもの | 一覧を共用するときの注意 |
|---|---|---|
| [Core の check §5・7](../03.詳細設計/03_操作仕様/02_check.md) | 基準版からインデックス、インデックスから作業ツリー、無視されない未追跡の和集合。改名は削除と追加 | ワークスペース相対。TASK 自身、明示したレポート、plans・journal などを除く。notes・extensions・glossary は比較する |
| [実装の引き渡し](../../plugins/bitz-sdd/skills/sdd-implement/references/handoff.md) | 対象の変更を `changedPaths` に記録 | リポジトリ相対で重複を除く。所有者と対象の版を確認し、確定した版に結び付ける。TASK 自身の編集など、境界の比較から外れた変更も確認する |
| [PLAN の記録の古さ](../../plugins/bitz-sdd/spec/08_plan_status.md) | 証拠を採ったコミットごとに、当時と現在の関係するパスを照合 | `.spec/extensions/<名前>/` 配下を除く。入れ子の設定が両時点にある場合だけ除く。単一構成の Core は片方だけでも除く |

**一覧を追加する場合の受入案**　明示した TASK ごとに所有者、基準コミット、パスの起点を特定する。
許可範囲内と範囲外の両方を対象にし、違反があっても比較できたパスを確認できるようにする。
空集合と、Git の読取り失敗などで比較できない場合を区別する。複数 TASK、サブディレクトリをルートとする構成、
削除・改名、入れ子の追加と消失、予約名、件数上限を試す。途中までの一覧で引き渡しを確定しない。

## 3. 履歴の再現と追加試験

2026-12-19、`main` の `d374735c` の CLI を使用した。一時クローンで過去の TASK を復元し、
`BITZ_SDD_CORE` に検証する `bitz` の絶対パスを指定した。当時の CLI の試験や継続運用の実績には数えない。

### 3.1 実際の TASK の完了時点

`ce75f5fb` をチェックアウトし、`git diff --name-only HEAD^` で次の3件を得た。

```text
.spec/tasks/TASK-001-report-safety.md
plugins/bitz-core/src/bitz/reportio.py
tests/bitz-core/test_reportio.py
```

`bitz check TASK-001 --base HEAD^ --format json` は終了0、`passed`、`diagnostics: []`。結果に `changedPaths` はない。
§2 の比較対象は TASK 自身を除いた実装と試験の2件となる。診断だけからこの2件を復元することはできない。

### 3.2 作業中の変更

親コミット `15e3de51`（TASK が `open`）に戻し、`bitz-sdd plan new --title 'レポート保存の確認' --single-phase` と
§3.3 の先頭の例で PLAN と JOURNAL を作成した。両方とも未追跡のまま `bitz check TASK-001 --base HEAD --format json` は終了0、`passed`。

次に `.spec/extensions/bitz-sdd/test.json` を内容 `{}` で新規作成し、このファイルだけをステージした後、
作業ツリーから同じファイルを取り除いた。

| 操作 | 実測 |
|---|---|
| `git diff HEAD --name-only` | 出力なし |
| `git diff --cached --name-only`、`git diff --name-only` | それぞれ `.spec/extensions/bitz-sdd/test.json` |
| 上記と同じ `check` | 終了1、`failed`。同じパスに `SPEC-TASK-BOUNDARY-001` が1件 |

最終状態だけの差分ではこの違反が見えない。さらに、このファイルは PLAN の記録の古さを判定するときには除かれる。

### 3.3 再開の記録

各例を `15e3de51` から個別に始め、同じ PLAN のひな形を作った。
`bitz-sdd journal add TASK-001 --status 進行中 --did 確認1 --next 検証 --at 2026-12-18T10:00Z` の
確認番号を順に増やした。以下の右端は[記録の仕様](../../plugins/bitz-sdd/spec/04_journal.md)と
[再開の手順](../../plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md)から求めた期待値である。
`lint` は抜粋を生成しない。

| 入力 | 実測 | 再開時に読む記録 |
|---|---|---|
| 2件目だけ `--summary 対象を確認`。時刻は順に 10:00Z、10:00Z、09:30Z | 3回とも終了0。3回目と `bitz-sdd lint` は `passed_with_warnings`、`JOURNAL-ORDER` 1件 | 2、3件目。要約以降の追記を時刻で落とさない |
| 要約なし、同時刻6件 | `lint` は終了0、`passed` | 既定で2〜6件目 |
| 同じ6件、`.spec/extensions/bitz-sdd.yaml` に `schemaVersion: "1.0"` と `journal: {contextEntries: 2}` | `lint` は終了0、`passed` | 5、6件目 |

各例で作成前後の `bitz context TASK-001 --format json` はともに `passed`。
`contextDigest` は `sha256:bcf42f2b065853cdb05105eaff507f2a3dad13c7a1d71280d3958d60a7887cb1` のまま。
過去の記録を現在の承認や検証結果として扱わない。未作成、空、読取不能、本文不備は区別して記録する。

## 4. 実地利用の計画（提案40 E03）

対象案は提案40 E04 の文書の参照一覧を扱う最初の TASK とする。PLAN と JOURNAL を使うことが決まった場合に、
着手から引き渡しまでの1段階で次を記録する。今回の再現試験で E04 の着手や新規導入を決めない。

1. 着手時に所有者、TASK、基準コミット、期間、拡張の版と設定を控える。
2. 作業中に引き渡しの変更一覧と境界検査の比較対象を照合し、片方だけにあるパスと理由を記録する。
3. 中断時に要約を残し、再開時に選んだ記録の位置、必要な情報の不足、現在の検査結果との相違を記録する。
   単独照会では試験・書込みを行わない。再開が発生しなければ未評価とする。
4. 終了時にスキーマ変更の有無、重複した処理、誤判定や見落としをまとめる。
   [移管条件](42_Core-1.1開発計画と進捗.md)の共通判定の必要性、運用の安定性、結果の一意性を項目別に評価する。
   境界検査の内訳が必要なら Core の出力案を、再開範囲の選び方に差が出るなら拡張側の読取り操作を先に検討する。
