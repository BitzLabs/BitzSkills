# bitz-sdd の規範

SDD の拡張の CLI `bitz-sdd` の規範である（ADR-091）。設計の経緯は提案35〜37にあり、規範と食い違う場合は規範を正とする。

| 文書 | 内容 |
|---|---|
| [01_共通契約.md](01_共通契約.md) | ワークスペース、コマンド、Core の呼び出し、YAML の読み方、結果、診断の一覧、拡張の設定、基準版 |
| [02_note.md](02_note.md) | note の置き場、フロントマター、本文、添付、規則、ADR と TASK の規則、`report --stale` |
| [03_fixtureの形式.md](03_fixtureの形式.md) | 受入れの fixture の形と、実行と監査の道具の契約 |

機械が読む形は `../schemas/` の JSON Schema（Draft 2020-12）を正本とする。

| スキーマ | 対象 |
|---|---|
| `note-frontmatter.schema.json` | note のフロントマター。`$defs/noteIdArray` は ADR の `x-derived-from` にも使う |
| `config.schema.json` | 拡張の設定 `.spec/extensions/bitz-sdd.yaml` |
| `lint-result.schema.json` | `bitz-sdd lint --format json` の結果と、診断コードの一覧 |
| `report-stale.schema.json` | `bitz-sdd report --stale --format json` の結果 |

- 実装は、規則の定数（状態と種類の語彙、遷移、必須の節、字句の正規表現、添付の種類と上限、診断コードと重大度、設定の既定の値）を
  スキーマ（`note-frontmatter.schema.json` の `$defs/rules`、`lint-result.schema.json` の `$defs/severityByCode`、`config.schema.json` の `default` と `$defs/limits`）
  から読み、別に持たない（ADR-091 の Decision 1）。本文の表とスキーマが食い違う場合は、誤りとして両方を直す。
- 検証は Draft 2020-12 で行う。`report-stale.schema.json` は `lint-result.schema.json` の `$defs/diagnostic` を参照するので、両方を同じ登録簿に入れて検証する。
- スキーマの検証の違反から診断コードを決める方法は、02_note §4.1 による（キーワード `x-diagnostic`）。

第1段の範囲は note と、その検査に要る共通の部分である。MS、PLAN、JOURNAL、spike、`links`、`graph` は、後の段でそれぞれ規範から加える。
