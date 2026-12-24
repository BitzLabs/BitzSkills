# bitz-github の規範

Git と GitHub の支援のプラグイン `bitz-github` の規範である（[ADR-110](../../../docs/02.設計書/10_決定記録/ADR-110_GitとGitHubの支援をbitz-githubで始め方針ファイルと設定のチェックを先に作る.md)）。
設計の経緯は[提案49](../../../docs/04.提案資料/49_GitとGitHubの開発の流れを支援するスキルの設計案.md)にある。食い違う場合は、要求（REQ-016、REQ-017）、本規範、提案の順に優先する。

| 文書 | 内容 |
|---|---|
| [01_policy.md](01_policy.md) | 方針ファイルの置き場、キー、検証、対象のリポジトリと読む版の決め方、コマンド `policy` の結果 |
| [02_check.md](02_check.md) | 設定のチェックの読み取り、項目、比べ方、結果、コマンド `check` |
| [03_start_check.md](03_start_check.md) | 開始の前の確認の読み取り、名前・起点・始める場所の規則、コマンド `start-check` |
| [04_merge_check.md](04_merge_check.md) | 統合の前の確認の読み取り、条件、人の承認が要る場合、コマンド `merge-check` |
| [05_cleanup_check.md](05_cleanup_check.md) | 片付けの前の確認の読み取り、統合の証拠、使うワークツリー、コマンド `cleanup-check` |

`../schemas/policy.schema.json` は、方針ファイルの形を機械が読む写しである。編集の支援と試験に使い、実行時には読まない。
JSON Schema で表せない規則は、規範だけにある。§4 の「組合せ」と、`1.0` のような小数を整数と認めないことである。
