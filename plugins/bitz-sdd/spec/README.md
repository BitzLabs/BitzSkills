# bitz-sdd の規範

SDD の拡張の CLI `bitz-sdd` の規範である（ADR-091）。設計の経緯は提案35〜37にあり、規範と食い違う場合は規範を正とする。

| 文書 | 内容 |
|---|---|
| [01_共通契約.md](01_共通契約.md) | ワークスペース、コマンド、Core の呼び出し、YAML の読み方、結果、診断の一覧、拡張の設定、基準版 |
| [02_note.md](02_note.md) | note の置き場、フロントマター、本文、添付、規則、ADR と TASK の規則、`report --stale` |
| [03_fixtureの形式.md](03_fixtureの形式.md) | 受入れの fixture の形と、実行と監査の道具の契約 |
| [04_journal.md](04_journal.md) | JOURNAL の置き場、形、規則、放置した TASK の報告（第2段） |
| [05_spike.md](05_spike.md) | spike の置き場と規則（第2段） |
| [06_ms.md](06_ms.md) | MS の形、規則、期日を過ぎた MS の報告（第3段） |
| [07_plan.md](07_plan.md) | MS と PLAN の置き場、PLAN の形と静的な規則、TASK のリスクの帯（第3段） |
| [08_plan_status.md](08_plan_status.md) | PLAN の通過の条件の評価、記録の読み方と古さ、検査の保護（第4段） |
| [09_write_commands.md](09_write_commands.md) | 書くコマンド `record verify`、`journal add`、`plan new`（第5段の前半） |
| [10_plan_pass.md](10_plan_pass.md) | 段階の通過の記録 `plan pass` と、`record verify --plan`（第5段の後半） |
| [11_links.md](11_links.md) | 文書のつながり `links` と `graph`、切れたリンクの正しいパスの提示（0.11.0） |
| [12_glossary.md](12_glossary.md) | 用語集 spec（`.spec/glossary/*.yaml`）の置き場・形と `lint` の用語集検査（0.13.0） |
| [13_doc_build.md](13_doc_build.md) | 単一・複合ワークスペースのドキュメント生成 `doc build` / `--check` と章立てマニフェスト（0.14.0・0.15.0） |
| [14_scope.md](14_scope.md) | 変えたファイルと TASK の変更範囲の比較 `scope`（0.16.0） |
| [15_lint_diff.md](15_lint_diff.md) | `lint --only-new-warnings` による基準版からの差分警告表示（0.17.0） |
| [16_task_done.md](16_task_done.md) | TASK の完了処理をまとめる `task done`（0.18.0） |
| [17_ids.md](17_ids.md) | ほかのブランチとワークツリーも見た、文書の番号の空きと重なりの確認 `ids`（0.22.0） |
| [18_record_separation.md](18_record_separation.md) | 仕様から記録への参照と、記録の中のパスを見つける、仕様と記録の分離の検査（0.24.0） |

機械が読む形は `../schemas/` の JSON Schema（Draft 2020-12）を正本とする。

| スキーマ | 対象 |
|---|---|
| `note-frontmatter.schema.json` | note のフロントマター。`$defs/noteIdArray` は ADR の `x-derived-from` にも使う |
| `config.schema.json` | 拡張の設定 `.spec/extensions/bitz-sdd.yaml`。`$defs/recordSeparationRules` は分離の検査の定数（0.24.0） |
| `lint-result.schema.json` | `bitz-sdd lint --format json` の結果と、診断コードの一覧 |
| `report-stale.schema.json` | `bitz-sdd report --stale --format json` の結果 |
| `journal-entry.schema.json` | JOURNAL の1件の記録の項目（第2段）。`$defs/rules` は JOURNAL の規則の定数 |
| `ms-frontmatter.schema.json`、`plan-frontmatter.schema.json` | MS と PLAN のフロントマター（第3段）。`$defs/rules` は各規則の定数 |
| `task-extension.schema.json` | TASK の `x-plan`、`x-phase`、`x-risk`、`x-risk-downgrade`（第3段）。`$defs/rules` はリスクの帯の定数 |
| `report-overdue.schema.json` | `bitz-sdd report --overdue --format json` の結果（第3段） |
| `plan-status.schema.json` | `bitz-sdd plan status` と `plan next` の結果（第4段）。`$defs/rules` は記録の置き場と読み方の定数。記録の形は `bitz-quality` のスキーマを正本とする |
| `write-result.schema.json` | 書くコマンドの結果（第5段の前半）。`$defs/rules` は書くコマンドの定数 |
| `plan-pass-result.schema.json` | `bitz-sdd plan pass` の結果（第5段の後半）。`$defs/rules` は `plan pass` の定数 |
| `links-result.schema.json`、`graph-result.schema.json` | `bitz-sdd links` と `bitz-sdd graph` の結果（0.11.0）。`links-result` の `$defs/rules` は、つながりの定数 |
| `glossary.schema.json` | 用語集 spec（`.spec/glossary/*.yaml`、0.13.0）。`$defs/rules` は用語集検査の定数 |
| `doc-config.schema.json`、`doc-manifest.schema.json`、`doc-build-result.schema.json` | 章立てマニフェスト、生成管理マニフェスト、`bitz-sdd doc build` の結果（0.14.0・0.15.0）。`doc-config` の `$defs/rules` はドキュメント生成の定数 |
| `scope-result.schema.json` | `bitz-sdd scope` の結果（0.16.0） |
| `task-done-result.schema.json` | `bitz-sdd task done` の結果（0.18.0） |
| `ids-result.schema.json` | `bitz-sdd ids next` と `bitz-sdd ids check` の結果（0.22.0）。`$defs/rules` は `ids` の定数 |

- 実装は、規則の定数（状態と種類の語彙、遷移、必須の節、字句の正規表現、添付の種類と上限、診断コードと重大度、設定の既定の値）を
  スキーマ（各フロントマターのスキーマと `journal-entry.schema.json`、`task-extension.schema.json` の `$defs/rules`、`lint-result.schema.json` の `$defs/severityByCode`、`config.schema.json` の `default`、`$defs/limits`、`$defs/recordSeparationRules`）
  から読み、別に持たない（ADR-091 の Decision 1）。本文の表とスキーマが食い違う場合は、誤りとして両方を直す。
- 検証は Draft 2020-12 で行う。`report-stale.schema.json`、`report-overdue.schema.json`、`plan-status.schema.json`、`write-result.schema.json`、`plan-pass-result.schema.json`、`links-result.schema.json`、`graph-result.schema.json`、`doc-build-result.schema.json`、`scope-result.schema.json`、`task-done-result.schema.json`、`ids-result.schema.json` は `lint-result.schema.json` の `$defs/diagnostic` を参照するので、同じ登録簿に入れて検証する。
- スキーマの検証の違反から診断コードを決める方法は、02_note §4.1 による（キーワード `x-diagnostic`）。

## 既知の制限（第1段から）

- 見出しとリンクの正規表現（`$defs/rules` の `headingPattern`、`linkPattern`）は、Python の `re` で、行の長さの2乗の時間がかかる入力がある
  （実測: 空白が4万個続く見出しの行で約6秒、`[` が4万個続く行で約1.2秒）。普通の note では起きない。
- YAML の流れの形の深い入れ子は、`ruamel.yaml` の構文の解析が遅い（実測: 深さ16,000で約28秒）。フロントマターの大きさの判定（02_note §3 の4）は
  YAML を読んだ後なので、1 MiB までの入れ子を解析しうる。
- どちらも悪意のある入力か特殊な入力でだけ起きる。後の段で、正規表現と読み込みの段の順を規範で改める。
- 品質の記録の、数と文字列を混ぜた長い配列は、スキーマの検証（`uniqueItems`）が件数の2乗の時間になる（実測: 2万件、130 KB で約40秒。第4段）。
- パスは Unicode の正規化をせずに比べる。TASK の `changes` と Git のパスで正規化の形（NFC と NFD）が違うと、変更に気付かない（第4段）。
- `skip-worktree` か `assume-unchanged` を付けたファイルの変更は、Git が出さないので見えない（Core も同じ。第4段）。
- `x-phase` だけがあり `x-plan` がない TASK と、`x-plan` の値の字句が誤っている TASK は、どの PLAN にも結び付けられないので、`plan status` の条件に現れない。
  lint の `TASK-EXT-INVALID` で見つかるので、段階の `exit` に `lint: clean` を入れることを勧める（第4段）。
- `exit` を変えずに、Q2 か Q3 の TASK の `x-plan` と `x-phase` を消して段階から外す変更は、取りやめの手順と同じ形なので、どの規則でも知らせない。
  PR のレビューで確かめる（第4段）。
- まだ始まっていない後の段階の `exit` の変更は、知らせない（提案37 §3.7 の対象は、今の段階と通過した段階）。そのため、先の PR で後の段階の `exit` を弱めておくと、
  その段階が今の段階になったときには、基準版の `exit` がすでに弱いので、exit の変更に当たらない。PR のレビューで確かめる。`plan pass` は、
  PLAN が `active` になってからのその段階の `exit` の変更をすべて示すので、通過の時点では見える（第5段）。
- 第4段の評価は、次のことを確かめない。`plan status` は、通過できない理由を見つける道具で、通過の判断は人が行う。
  - **比べるのは、基準版か記録のコミットとの差だけである。** 前の変更で検査の保護を外す、入れ子のワークスペースを置く、範囲を変えるなどしておけば、後の変更では検出しない。
    `--base` を指定しなければ基準版は `HEAD` なので、同じ PR の前のコミットの変更も見ない。CI では `--base` に統合先との merge base を渡す。
  - **TASK の範囲の書き方が正しいかは見ない。** 範囲が、実在しない、関係がない、無視の設定に当たるパスだけなら、変更に気付かない。範囲の外の変更は `bitz check <TASK-ID>` で確かめる。
    範囲の REQ を具体化する TECH の `implements` の変更も、`addresses` にその TECH がなければ見ない。
  - **範囲のディレクトリの中にあるリンクの先**の変更は見ない（`changes: [src/]` の `src/lib -> ../shared` など）。見るのは、範囲に書いたパス自身とその途中のリンクだけである。
  - **前からある入れ子のワークスペースの中の変更**は、それを含む範囲の TASK でも数えない（`reasons` に書く）。
  - **どの TASK の範囲（`changes` と、`addresses` から求めた範囲。08 §2.2）にも入らない検査の変更**は知らせない。PLAN を消して、新しい TASK だけで別の PLAN を作った場合も、比べる相手がないので知らせない。
  - **記録の中身が本物かは見ない。** 記録と品質計画は手で書ける。証拠はファイルの SHA-256 だけを照合する。`required` を `recommended` に変えたことと、
    失敗の記録を消したことは検出しない。
  - 重大な指摘が未解決でも、レビューの `decision` が `ready` なら通す（件数は `review` の条件で見える）。
  - 通過した段階の回帰（`PLAN-REGRESSION`）は、今の段階が通過できるかに影響しない（通過は取り消さない。提案37 §3.1）。
- rebase merge か squash merge で統合すると、コミットの ID が変わるので、前の PR で採った verify の記録とレビューの証拠は「古さを判定できない」になり、採り直しが要る（第4段）。
  記録を含む PR は、マージコミットで統合する（09_write_commands §3.6）。
- `.gitmodules` に `ignore = all` があると、Core の `dirty` がサブモジュールの変更を含まないので、変更したまま採った verify の記録を受け付ける（第4段）。
  `record verify` は自分でもサブモジュールを見るので、この記録を作らない（第5段）。
- `record verify` は、`blocked` と `error` の結果を記録しない。1つの TASK の試験に、失敗と、時間切れかシグナルの両方があると、
  Core の全体の `status` が `error` になるので、失敗も記録されない（コマンドは終了コード3で知らせる）。失敗の記録を消して採り直したことは検出しない。理由を JOURNAL に書く決まりとする（第5段）。
- `record verify` の作業ツリーの確認は、無視の設定に当たるファイルと、`skip-worktree` か `assume-unchanged` を付けたファイルの変更を見ない。試験がそれらに依存していると、
  記録のコミットだけでは同じ結果を再現できない（第5段）。
- `record verify` の `rawResult` と `stderr` には、Core の伏せ字を通らない文字（絶対パスなど）が入りうる。コミットの前に確かめる（第5段）。0.12.0 で、ワークスペースのルートと `HOME` の絶対パスは `EXT-RECORD-LOCAL-PATH` で知らせるようにしたが、それ以外の絶対パス（`/usr/…`、`HOME` の外の仮想環境など）は見つけない。部分文字列で比べるので、ルートが `/a/ws` なら `/a/ws2` に、`HOME` が短い値なら関係のないパスにも当たる。
- 記録の置き場が無視の設定に当たっていても、`record verify` は記録を書いて通過とする。コミットできないので、`git status` で確かめる（第5段）。
- `plan new` の番号は、別のブランチの PLAN と重なりうる。統合の後に lint の `EXT-ID-DUPLICATE` で見つかる（第5段）。
- `plan pass` は、`--by` の名前の人が本当に確かめたかと、手で書いた通過の記録を検査できない（第5段）。
- `plan pass` が見せる検査の変更は、保護するパス（08 §6.1）のものだけである。保護するパスの外の設定（`protectedChecks` に書いていない試験の補助のファイルなど）を変えて試験を緩めても、示さない。
  `approved` の REQ と TECH の `tests[].path` にない試験の変更も示さない。REQ か TECH を別の ID で作り直して、前からある甘い試験へ結び付けた場合も示さない。途中のコミットでだけ保護されたパスと、一時的に付け替えて戻した同じ ID の文書の `tests` も、10 §3.3 の条件に従って示す（第5段）。
- PLAN の ID を変えると、`plan pass` の履歴は、変えたコミットから始まる。同じコミットで前の `active` の PLAN を消せば `plan-replaced` として示すが、2つ以上のコミットに分けると示さず、
  変える前の検査の変更も見えない（第5段）。
- 部分クローンや浅いクローンでは、記録と基準版を判定できず `unknown` や警告になりやすい。CI で `plan status` を使うときは、全部の履歴と内容を取る（第4段）。

第1段の範囲は note と、その検査に要る共通の部分である。第2段で JOURNAL と spike を、第3段で MS と PLAN の静的な検査とリスクの帯を、第4段で PLAN の通過の条件の評価を、第5段の前半で書くコマンド（`record verify`、`journal add`、`plan new`）を、後半で段階の通過の記録（`plan pass`）を加えた。0.11.0 で文書のつながりを加えた。0.12.0 で実地の利用で見つけた使いにくさを直した（01_共通契約の冒頭）。0.13.0 で用語集 spec と lint の用語集検査を加えた（12_glossary）。0.14.0 で単一ワークスペースのドキュメント生成と章立てマニフェストを加えた（13_doc_build）。0.15.0 で `doc build` / `--check` の複合ワークスペース対応を加えた（13_doc_build §7）。0.16.0 で変えたファイルと TASK の変更範囲の比較を加えた（14_scope）。0.17.0 で `lint --only-new-warnings` による差分警告表示を加えた（15_lint_diff）。0.18.0 で TASK の完了処理をまとめる `task done` を加えた（16_task_done）。0.19.0 で品質証拠の再確認記録 `revalidated` の評価を加えた（08_plan_status §3.2、10_plan_pass §3.3）。0.19.1 で Git が標準エラー出力に警告を出した場合に変えたパスの集合を求められないものとして扱うように改めた（08_plan_status §2.3）。0.20.0 で `TASK-SIZE` の字数・行数を本文だけで数えるように改めた（02_note §10.3）。0.21.0 で JOURNAL の `訂正` 記録の理由項目を `訂正の理由` として分離した（04_journal §4、09_write_commands §4.2）。0.22.0 で文書の番号の空きと重なりの確認 `ids` を加えた（17_ids）。0.23.0 で `BITZ_SDD_CORE` の引用符の解釈と JOURNAL の `再確認` の状態を加えた（01_共通契約 §4.1、04_journal §4）。0.24.0 で仕様と記録の分離の検査を加えた（18_record_separation）。ほかは、後の段で規範から加える。
