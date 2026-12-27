# bitz-sdd 0.22.0

BitzSkills 2系の仕様計画・進捗管理・実装・収束を支援する日本語スキルの試作版。1系とは別の実装である。
計画の入口は `skills/sdd-plan/SKILL.md`、実装の入口は `skills/sdd-implement/SKILL.md`、
進捗管理の入口は `skills/sdd-track/SKILL.md`、収束の入口は `skills/sdd-converge/SKILL.md`。4スキル全体のモデル行動とSkill Gateは未認定。

## 依頼の選び方

| 依頼 | 担当 | どこまで行うか |
|---|---|---|
| 実装前に仕様をレビューして | [sdd-plan](skills/sdd-plan/SKILL.md) | 矛盾・抜け・受入条件の検証可能性を理由とともに返す。承認は人が行う |
| 次のTASKや、進めない理由だけ教えて | [sdd-track](skills/sdd-track/SKILL.md) | `plan next` または `plan status` で調べて返す。着手しない |
| 前回の続きから実装して | [sdd-implement](skills/sdd-implement/SKILL.md) | 経過と現在の着手条件を確認し、許可された範囲で実装・検証する |
| 試験結果を残して | sdd-track | 既存結果のJOURNALへの転記と、登録試験を実行する `record verify` を区別する。不明なら実行・保存前に確認する |
| TASKの完了を検討して、段階の通過を下見して | [sdd-converge](skills/sdd-converge/SKILL.md) | 完了条件や確認項目を示す。TASKの状態変更と段階の通過記録はそれぞれ許可と人の判断を要する |

Coreの結果の説明だけなら `bitz-core`、実装前の品質計画なら `quality-plan`、実装後の独立した検分なら `quality-review` を使う。

### 進捗管理の依頼例

- `$sdd-track PLAN-001 の進捗と次に着手できる TASK を教えて` — 読み取りだけで終了する。
- `$sdd-track TASK-012 の既存の試験結果を JOURNAL に追記して` — 指定された結果を転記し、試験は再実行しない。
- `$sdd-track TASK-012 の登録試験を実行し、検証記録を保存して` — 実行と保存の許可、安全条件を確認してから進める。

実装中に必要な照会・記録は `sdd-implement` が行う。記録後に自動で TASK を完了したり段階を進めたりしない。

### 計画・実装・収束の範囲

機能、バグ修正、保守、スパイクの相談を既存仕様に結び付く計画へ整理する。
計画だけの依頼は会話への提案、文書作成も依頼された場合は必要な草案の保存までを担当する。
要求の承認、コード実装、テスト実行、外部公開は計画と区別する。

実装は承認済みの起点から、完全なcontext、実装前check、書込み直前のdigest再照合を経て進める。
変更後のcheckと安全なverifyの実結果を人手レビューへ渡す。人手レビュー未実施は不足として残し、
Core通過をTASK完了や出荷許可に置き換えない。

収束は規範文と確定差分・実assert・Core一次結果・品質計画の必須証拠・レビューを照合する。
過去の前checkや書込み直前のdigest照合を、現在の成功から後付けせず、未実施の人手確認を残す。
Q2／Q3の独立品質検分と、SDDの人手レビュー・TASK状態変更・Git記録は個別に確認する。
収束担当は独立品質レビューを自己認定しない。

bitz-core 1.0.0の公開CLI、Linux / macOS、CPython 3.12以上が必要である（CLIの `links` と `graph`、`.spec/glossary/` の用語集検査、および `doc build`・章立てマニフェスト検査は Core 1.1 以上の文書索引 `bitz index` が、`task done` は Core 1.1 以上の状態変更 `bitz status` が要る）。
Core実行体は別途導入する。スキルの正本はリポジトリのSDDフロー、SPECモデル、EARS-AI、ADR-060。本文と参照はそれらの利用手順である。

## SDDの拡張のCLI `bitz-sdd`

0.4.0から、SDDの拡張（NOTE、MS、PLAN、JOURNAL、spike）の検査を行うCLI `bitz-sdd` を同梱する（ADR-091）。
第1段（0.4.0）は、検討・調査の記録（NOTE、`.spec/notes/`）の検査と、ADRの承認の前の確認、ADRとTASKの大きさの目安、放置したNOTEの報告である。
第2段（0.5.0）で、TASKごとの経過の記録（JOURNAL、`.spec/journal/<TASK-ID>.md`）の検査と、使い捨ての検証（spike、`sandbox/<名前>/`）の検査、放置したTASKの報告を加えた。
第3段（0.6.0）で、マイルストーン（MS）と計画（PLAN、`.spec/plans/`）の静的な検査、TASKのリスクの帯（`x-risk`、`riskFloors`）の検査、期日を過ぎたMSの報告を加えた。
第4段（0.7.0）で、PLANの通過の条件の評価（`plan status`、`plan next`）と、通過の後の回帰と検査の変更の警告を加えた。verifyと品質の記録（`bitz-quality`）は読むだけである。
第5段の前半（0.8.0）で、verifyの記録（`record verify`）、JOURNALの記録（`journal add`）、PLANのひな形（`plan new`）を書くコマンドを加えた。
第5段の後半（0.9.0）で、PLANの段階の通過の記録（`plan pass`）と、段階のTASKをまとめて確かめる `record verify --plan` を加えた。
0.10.0で、止まった理由と次に行うことを、`plan next` と `plan pass` の結果から読めるようにした。前の段階のTASKの記録もまとめて採り直す `record verify --plan --all-phases` も加えた。
0.11.0で、文書のつながりを調べる `links` と `graph` と、切れたリンクの正しいパスの提示（lintの `LINK-BROKEN` の `suggestions`）を加えた。
0.12.0で、実地の利用で見つけた使いにくさを直した（提案40 §3.4 の発見3・6・7・8）。`plan pass` で記録した後の結果は、`manual` の条件を満たしたものとして示す。
新しいverifyの記録があるTASKは、古い記録の理由を `verify` と `quality` の条件の理由に書かない。`PLAN-REGRESSION` は、古いverifyの記録を採り直すコマンドを示す。
すべての段階を通過した `active` のPLANでは、`plan status` と `plan next` のtextの形で、PLANを `done` にすることを示す。
`record verify` は、書いた記録にワークスペースのルートか `HOME` の絶対パスが入っていれば、`EXT-RECORD-LOCAL-PATH`（warning）で知らせる。
0.13.0で、用語集 spec（`.spec/glossary/*.yaml`）と `lint` の用語集検査（構文・一意性・定義元の照合・関連用語・禁止語の検出。規範は [`spec/12_glossary.md`](spec/12_glossary.md)）を加えた。
0.14.0で、単一ワークスペースの仕様文書から GFM ドキュメントを安全・決定論的に生成し鮮度を検査する `doc build` / `--check` と、章立てマニフェスト（`.spec/extensions/bitz-doc.yaml`）の `lint` 検査（規範は [`spec/13_doc_build.md`](spec/13_doc_build.md)）を加えた。
0.15.0で、`doc build` / `--check` の複合ワークスペース対応（ルートと全メンバーの `<workspace-id>/` 出力、全体表紙、横断リンク・逆引き・テスト対応、用語集のワークスペース単位完全独立、`exclude` 配下の入れ子複合ワークスペースと独立単一ワークスペース。規範は [`spec/13_doc_build.md`](spec/13_doc_build.md) §7）を加えた。
0.16.0で、変えたファイルをTASKの変更範囲（`changes`）と比べ、範囲の外のものを示す `scope`（規範は [`spec/14_scope.md`](spec/14_scope.md)）を加えた。
0.17.0で、`lint` に基準版から増えた警告だけを表示する `--only-new-warnings` オプション（規範は [`spec/15_lint_diff.md`](spec/15_lint_diff.md)）を加えた。
0.18.0で、承認済みの 1 件以上の TASK の `done` 変更・条件付き `doc build`・最終確認（`lint`）を 1 コマンドにまとめる `task done`（規範は [`spec/16_task_done.md`](spec/16_task_done.md)）を加えた。
0.19.0で、`review.json` の `collectedEvidence[]` に付与された品質証拠の再確認記録 `revalidated` を `plan status`・`plan next`・`plan pass`・`lint` で安全条件付きで評価できるようにした（規範は [`spec/08_plan_status.md`](spec/08_plan_status.md) §3.2、[`spec/10_plan_pass.md`](spec/10_plan_pass.md) §3.3）。
0.19.1で、中を調べられないディレクトリなどでGitが標準エラー出力に警告を出した場合に変えたパスの集合を求められないものとして扱うように改めた（規範は [`spec/08_plan_status.md`](spec/08_plan_status.md) §2.3）。
0.20.0で、`lint` の `TASK-SIZE` の字数・行数をフロントマターを除いた本文だけで数えるように改めた（規範は [`spec/02_note.md`](spec/02_note.md) §10.3）。
0.21.0で、`journal add` の状態が `訂正` のときの `--reason` の出力項目名を `訂正の理由` に分離し、`lint` で `訂正の理由` を任意項目として認識するように改めた（規範は [`spec/04_journal.md`](spec/04_journal.md) §4、[`spec/09_write_commands.md`](spec/09_write_commands.md) §4.2）。
0.22.0で、ほかのブランチ、追跡参照、ワークツリーも見て、文書の空き番号を示す `ids next` と、番号の重なりを調べる `ids check`（規範は [`spec/17_ids.md`](spec/17_ids.md)）を加えた。Coreを呼ばないので、Coreの `check` が失敗している時も使える。
CLIはCoreの公開のCLIとJSONの結果だけを使い（`bitz doctor`、`bitz check --full`・`bitz check --all-workspaces` と、`record verify`での`bitz verify`、`links`・`graph`・用語集検査・`doc build`・章立てマニフェスト検査での `bitz index`・`bitz index --all-workspaces`、`task done` での `bitz status`）、Coreの内部APIに依存しない。
Coreの仕様文書を直接書き換えず（`task done` の状態変更も Core の公開CLI `bitz status` へ委ねる）、Coreの結果を変えない。

```text
bitz-sdd lint [--workspace <パス>] [--base <リビジョン>] [--only-new-warnings] [--format json|text]
bitz-sdd report --stale [--workspace <パス>] [--note-days <日数>] [--task-days <日数>] [--now] [--format json|text]
bitz-sdd report --overdue [--workspace <パス>] [--now] [--format json|text]
bitz-sdd plan status <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
bitz-sdd plan next <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
bitz-sdd plan pass <PLAN-ID> <段階のID> [--workspace <パス>] [--format json|text]
bitz-sdd plan pass <PLAN-ID> <段階のID> --by <名前> --commit <コミットのID> [--confirm <番号>=<文>]... [--at <日>]
                   [--workspace <パス>] [--format json|text]
bitz-sdd record verify (<TASK-ID>... | --plan <PLAN-ID> [--all-phases]) [--workspace <パス>] [--timeout <秒>] [--format json|text]
bitz-sdd journal add <TASK-ID> --status <状態> [--did <文>] [--result <文>] [--reason <文>] [--resume <文>]
                     [--next <文>] [--summary <文>] [--at <日時>] [--workspace <パス>] [--format json|text]
bitz-sdd plan new --title <題> (--single-phase | --phase <題>...) [--serves <MS-ID>]... [--workspace <パス>] [--format json|text]
bitz-sdd links <ID> [--workspace <パス>] [--format json|text]
bitz-sdd graph <ID> [--depth <深さ>] [--workspace <パス>] [--format json|text]
bitz-sdd doc build [--workspace <パス>] [--check] [--format json|text]
bitz-sdd scope [<TASK-ID>...] --base <リビジョン> [--workspace <パス>] [--format json|text]
bitz-sdd task done <TASK-ID>... [--base <リビジョン>] [--only-new-warnings] [--dry-run] [--no-doc-build] [--workspace <パス>] [--format json|text]
bitz-sdd ids next <種別> [--count <個数>] [--workspace <パス>] [--format json|text]
bitz-sdd ids check --base <リビジョン> [--workspace <パス>] [--format json|text]
```

- 規範は [`spec/`](spec/README.md)、機械が読む形は `schemas/` のJSON Schemaを正本とする。
- 必要なCoreのAPIの範囲は [`core-compatibility.json`](core-compatibility.json) の `coreApi` に書く。
- Core 1.0は `.spec/notes/` と `.spec/extensions/` を未知のエントリとして警告する。TASKの作業でNOTEを変えるときは、
  TASKの `changes` にそのファイルを入れる（Core 1.1で予約する候補。提案35 §8）。
- `plan status` は、段階を通過できない理由を見つける道具で、通過の判断は人が行い、`plan pass` で記録する。CIで使うときは、履歴と内容を全部取り（浅いクローンと部分クローンでは判定できない）、
  `--base` に統合先とのmerge baseを渡す。確かめないことは、規範の[既知の制限](spec/README.md)に書く。
- `plan status` と `plan next` は、Coreの `check --full` が失敗していると、状態を `failed`、終了コードを1にする（0.9.0までは `passed` と0だった。TASKとCoreの文書を読めず、評価が欠けているため）。
  通過できない段階、lintのほかのerror、`EXT-BASE-UNAVAILABLE` では、終了コードを非0にしない。
- `plan next` は、着手できるTASKがなければ、理由を `nextTasksReason` に返す。着手できないTASKと、待っている先行のTASKは `otherTasks` に返す。textの形では、次に行うことも示す。
- 拡張の版はCoreと別に管理し、タグは `bitz-sdd-v<版>` とする。ライセンスはMIT（`LICENSE`）。
- 試験: 単体試験は `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'`、
  unit の層の単体試験は `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py`（UnitRunner。REQ-007）、
  受入れの fixture は `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6`（形の監査は同じく `validate_fixtures.py`、道具の試験は `uv run fixtures/run_fixture_tests.py --target bitz-sdd`）。
- 0.4.0〜0.22.0はCLIを足すか改めた版である。4つのスキルの本文の版は、各 `SKILL.md` の `metadata.version` で管理する。`evals/skills/sdd/batches/` の測定条件は0.3.0で測った記録で、
  候補の版がplugin.jsonと一致しないので、0.4.0以降の下では起動しない（`evals/skills/sdd/batch.py`）。スキルを測り直すときは、新しい測定条件を今の版で作る。

### 導入とスキルからの使い方

CLIは、リポジトリのルートで `uv tool install ./plugins/bitz-sdd` を実行して入れる（`bitz-quality` の記録の形を同梱するので、プラグインのディレクトリだけを取り出した場所からは作れない）。
Coreの `bitz` が `PATH` にないときは、環境変数 `BITZ_SDD_CORE` にCoreの起動のコマンドを書く。

4つのスキルは、対象のワークスペースがPLAN・JOURNAL・NOTEなどを使っている場合だけ、このCLIを使う。使う場面は
[`skills/sdd-implement/references/extension-cli.md`](skills/sdd-implement/references/extension-cli.md) にまとめた。作業をサブエージェントに任せる時の指示と受け取りは [`delegation.md`](skills/sdd-implement/references/delegation.md) にある。この接続の後のスキルのモデル行動は、まだ測っていない。

### 文書のつながりの調べ方

`links` と `graph` は、REQ、TECH、ADR、TASK、NOTE、MS、PLANのIDを1つ取り、ファイルを書かない。規範は [`spec/11_links.md`](spec/11_links.md) にある。

- **Core 1.1以上の文書索引（`bitz index`）が要る。** Coreの文書の一覧と関係は索引から読み、Core 1.0のように `index` がないCoreでは `EXT-CORE-INDEX-UNAVAILABLE` で止まる（終了コード3）。
  索引が通過しない（Coreの文書に誤りがある）と、Coreの文書を含まない欠けた結果を返し、`EXT-CORE-INDEX-FAILED` で終了コード1にする。理由は `bitz index` で見る。
  Coreの `check` と拡張の `lint` は行わない。
- `links` は、その文書から出るつながりと、その文書へ入るつながりを、型のある関係（Coreの `relations`、ADRの `x-derived-from`、TASKの `x-plan`、NOTE・MS・PLANの `relations`、PLANの通過の条件の参照先、JOURNALとTASK）、
  本文のリンク、本文での言及（リンクにしていない `REQ-001` などのID）に分けて返す。文書を変えたときに影響する文書と、根拠になった文書を探すのに使う。
- `graph` は、`--depth`（1〜9、既定は1）までの型のある関係を、Mermaidの図にする。textの形では図の文字列だけを標準出力へ書くので、そのまま文書へ貼れる。診断は標準エラー出力へ書く。JOURNALは図に入れない。

```text
bitz-sdd links REQ-004 --format json
bitz-sdd graph PLAN-001 --depth 2 > plan-001.mmd
```

lintは、切れたリンクの参照先のファイル名にあるID（`NOTE-002.md` の `NOTE-002` など）の文書が別のパスにちょうど1つあれば、`LINK-BROKEN` の診断の `suggestions` に、リンクを書いた文書からの正しい相対パスを示す。
lintはCoreの索引を使わないので、Coreの文書は `check --full` が通過したときだけ候補にする。

### `lint` で基準版から増えた警告だけを見る

既存の警告が多数残っているワークスペースで、今回の変更で新しく増えた警告だけを確認するには、`lint` に `--only-new-warnings` を付ける。ファイルや Git の状態は変更しない。規範は [`spec/15_lint_diff.md`](spec/15_lint_diff.md) にある。

```text
bitz-sdd lint --only-new-warnings                                          # HEAD からの増加分だけを表示する
bitz-sdd lint --base "$(git merge-base origin/main HEAD)" --only-new-warnings  # PR の基準版からの増加分だけを表示する
```

- `--only-new-warnings` を付けない既定の `lint` は従来どおり全件を表示する。
- `error`・`info` と常に残す警告（基準版固有の警告・`path` が `null` の警告・作業ツリー構造依存の警告 8 種）はすべて残し、文書内容系の警告 11 種だけ基準版の既存在警告と構造キーで 2 段階相殺する（行番号ずれ・既存サイズ超過文書の文字数・行数変動・用語の正式名変更だけでは新規警告にしない）。
- 基準版を解決できないか読めない場合（`EXT-BASE-UNAVAILABLE`）は安全側として絞り込みを行わず全件を返す。

### 変えたファイルとTASKの変更範囲の比べ方

`scope` は、基準版から今の作業ツリーまでに変えたファイル（コミットしていないものと、未追跡のものを含む）を、TASKの `changes` と比べる。
PRを作る前と統合する前に、変更がTASKの範囲の外へ出ていないかを見るのに使う。ファイルを書かない。規範は [`spec/14_scope.md`](spec/14_scope.md) にある。

```text
bitz-sdd scope --base "$(git merge-base origin/main HEAD)"            # 進行中のTASKのすべてと比べる
bitz-sdd scope TASK-012 --base "$(git merge-base origin/main HEAD)"   # 指定したTASKだけと比べる
```

- `--base` は必須である。統合先の先端をそのまま渡すと、枝に取り込んでいない統合先の変更まで変えたファイルになるので、merge baseを渡す。
- IDを指定しなければ、基準版か今の版で `open` のTASKと、この変更の中で作って `done` にしたTASKと比べる。先行のTASKが終わっていないTASKとは比べず、`waiting` に示す。
- JOURNAL、PLAN、`.spec/extensions/<名前>/` の記録、TASK自身の文書、`doc build` の生成物は比べず、`excluded` に理由ごとに示す。比べるTASKのものでない記録も、分けて示す。
- 範囲の外のファイル（`outside`）か、ワークスペースの外のファイル（`outsideWorkspace`）があれば終了コード1、なければ0である。
  基準版、TASK、変えたファイル、生成物の一覧のどれかを読めないか、Coreの `check --full` が通過しなければ、比較の結果を示さずに3で終わる。
- 範囲を後から広げれば外のファイルはなくなるので、`added`（基準版になかった項目）も見る。Coreの `check <TASK-ID>` の代わりにはならない。

### TASKの完了処理をまとめる（`task done`）

`task done` は、承認済みの 1 件以上の TASK に対する `done` への状態変更（Core の `bitz status`）、条件付きのドキュメント再生成（`doc build`）、および最終確認（`lint`）を 1 コマンドで実行する。規範は [`spec/16_task_done.md`](spec/16_task_done.md) にある。

```text
bitz-sdd task done TASK-001 --dry-run                                        # ファイルを変えずに事前検証・doc build 予定・lint を確かめる
bitz-sdd task done TASK-001 TASK-002 --base "$(git merge-base origin/main HEAD)" --only-new-warnings
bitz-sdd task done TASK-001 --no-doc-build                                   # doc build を省いて状態変更と lint だけを実行する
```

- **Core 1.1 以上の `bitz status` が要る。** Core 1.0 など `status` がない Core では `EXT-CORE-UNAVAILABLE` で止まる（終了コード 3）。
- 先に指定された全 TASK に対して `bitz status <TASK-ID> done --dry-run` を実行する。1 件でも通過しない TASK がある場合は、いずれの TASK も書き換えずに停止する。
- `--dry-run` を指定するとファイルおよび Git の状態を一切変更せず、事前検証結果、`doc build` の予定（対象なら `planned`、対象外なら `skipped`）、および現行ワークスペースに対する `lint` の結果を返す。
- `--no-doc-build` が未指定で、`.spec/extensions/bitz-doc.yaml` または `docs/.bitz-doc-manifest.json` が存在するか、`docs` がシンボリックリンク／通常ファイルであれば `doc build` を実行し、対象外なら `skipped`（`not-configured`）とする。
- `--base` と `--only-new-warnings` は最終確認の `lint` へ引き継ぐ（`--only-new-warnings` は `lint` にのみ適用され、`doc build` や `bitz status` の警告は絞り込まない）。
- 複数の TASK を順次書き換える途中で失敗した場合は、完了済みの変更を自動ロールバックせずに停止する。ステージとコミットは行わない。

### 書くコマンドの使い方

`record verify`、`journal add`、`plan new` は、新しいファイルを作るか、JOURNALの末尾へ足すだけで、既にあるファイルを上書きしない。`plan pass` は、PLANに通過の記録だけを足し、ほかのバイトを変えない。
どのコマンドもステージとコミットをしない。書けないときは何も書かずに、理由の診断を返す。
規範は [`spec/09_write_commands.md`](spec/09_write_commands.md) と [`spec/10_plan_pass.md`](spec/10_plan_pass.md) にある。

`record verify` は、TASKごとにCoreの `verify` を実行し、結果を `.spec/extensions/bitz-sdd/<TASK-ID>/observations/verify-<コミットのID>.json` に書く。
PLANの通過の条件の `verify` と、Q1以上の `quality` は、この記録を読む。

```text
git commit …                                       # 確かめる変更を先にコミットする
bitz-sdd record verify TASK-001 TASK-002 --timeout 600
git add -- .spec/extensions/bitz-sdd/TASK-001 .spec/extensions/bitz-sdd/TASK-002
git commit …                                       # 記録をコミットする
```

- **作業ツリーに変更があると実行しない**。前の記録をコミットしていない場合も同じである。1回で複数のTASKを指定すれば、まとめて書く。
- **試験が作るファイルは `.gitignore` に入れる**（`__pycache__/`、`.pytest_cache/`、カバレッジの結果など）。無視の設定に当たらないファイルを試験が作るか、追跡しているファイルを変えると、
  通過していても記録を書かない。試験が変えたファイルは元へ戻さない。
- **記録をコミットする前に、中身を確かめる**。`rawResult` と `stderr` に、Coreが伏せ字にした試験の出力の抜粋が入る。公開してよい内容かは、人が確かめる。
  書いた記録にワークスペースのルートか `HOME` の絶対パスが入っていれば、記録はそのまま書き、`EXT-RECORD-LOCAL-PATH`（warning）を返して、結果の `status` を `passed_with_warnings` にする（失敗の記録があれば `failed`）。
  公開してよくなければ、記録を消し、原因（試験の出力や環境変数の誤りなど）を直してから採り直す。失敗の記録を消すときは、理由をJOURNALに書く。
  既知の制限: 部分文字列で比べるので、ルートが `/a/ws` なら `/a/ws2` にも、`HOME` が短い値なら関係のないパス（`HOME` が `/u` なら `/usr/…`）にも当たる。
  それ以外の絶対パス（`/usr/…`、`HOME` の外の仮想環境など）は見つけない。
- **TASKの `changes` に、記録の置き場 `.spec/extensions/bitz-sdd/<TASK-ID>/` を入れる**。入れないと、Coreの `check <TASK-ID>` が記録を境界の外の変更とする。結果の `inChanges` が `false` なら、入っていない。
- **記録を含むPRは、マージコミットで統合する**。記録は確かめたコミットのIDを持つので、rebase mergeとsquash mergeでIDが変わると、記録の古さを判定できず、使えなくなる。
- TASKの `relations.addresses` で検証対象を追加・削除・置換したら、verifyの記録と品質の証拠を採り直す。順序を入れ替えただけなら採り直す必要はない。
- Q2・Q3の独立レビューでは、実装とレビューの実行IDを確かめる。同じ実行で行ったレビューは独立性の条件を満たさない。
- 試験が失敗した結果（`failed`）も記録し、終了コードは1になる。失敗の記録も消さずにコミットする。範囲の中を直せば、古い記録として使われなくなる。不安定な試験などで採り直すために消すときは、理由をJOURNALに書く。
- 実行ファイルがない、時間切れ、REQが `draft` など、試験の合否を示さない結果は記録しない。
- `--plan <PLAN-ID>` を使うと、PLANの今の段階の `verify` と `quality` の条件に要るTASKのうち、新しい通過の記録が足りないものだけを選んで記録する。
  取りやめたTASKは実行対象から除く。実行対象がなければ何も記録せずに終わる。
  取りやめたTASKが検証条件に残っていると、過去の記録があっても条件を満たせない。段階への割当てと `verify.ids` を見直す。
- `--all-phases` も付けると、最初の段階から今の段階まで（すべての段階を通過していれば、すべての段階）から選ぶ。後の段階の変更で古くなり、`PLAN-REGRESSION` が出た前の段階のverifyの記録を、
  まとめて採り直すときに使う（`PLAN-REGRESSION` の診断が、このコマンドを示す）。`main` の取り込みなど、自分の変更でない変更でも記録は古くなる。レビューの記録が古いことによる `PLAN-REGRESSION` は、これでは解消しない。

`plan pass` は、PLANの今の段階を次へ進めてよいかを人が判断し、その記録をPLANに残すためのコマンドである。段階の間に検査や通過の条件が変わっていれば、途中で元へ戻していても示す。
普通の流れは次のとおり。

```text
# 1. PLANの status を active にしてコミットし、段階のTASKを進めて、done にしたものをコミットする
bitz-sdd record verify --plan PLAN-001             # 2. 足りないverifyの記録をまとめて採る
git add -- .spec/extensions/bitz-sdd && git commit …
bitz-sdd plan pass PLAN-001 P1                     # 3. 下見。条件の結果と、人の確認が要る項目を番号付きで見る（書かない）
bitz-sdd plan pass PLAN-001 P1 --by <名前> --commit <下見のコミットのID> \
    --confirm '1=画面で確かめた' --confirm '2=試験の時間切れを延ばしただけ'   # 4. 番号ごとに結果の文を付けて記録する
git add -- .spec/plans/PLAN-001.md && git commit … # 5. 記録をコミットして、次の段階へ進む
```

- **先に下見をする**。一覧を見てから記録するように、`--commit` には、下見が示したコミットのIDを省略せずに渡す。下見の後に `HEAD` が変わっていれば記録しないので、下見からやり直す。
- **エージェントは、人が示した判断なしに `--by` を付けて実行しない**。段階の通過は人の判断である。下見までを行い、一覧を人に見せて、名前と、番号ごとの結果の文を受け取ってから記録する。
  コマンドは、本当に人が確かめたかを検査できない。
- **確認が要る項目**は、`manual` の条件、`not_ready` か `unknown` のレビュー、検査の変更、通過の条件の変更、段階に入ったか外れたか帯を下げたTASKである。リスクの帯によらない。
  1つでも `--confirm` がなければ記録せず、足りない番号を `EXT-CONFIRM-MISSING` で示す。検査の変更の中身は、下見が示す `git log` と `git diff` を、ワークスペースのルートで実行して見る
  （JSONでは `changeCommands` のargvの配列、textではシェルの引用符で囲んだ同じコマンド）。
- **記録を含むPRは、マージコミットで統合する**。通過の記録もコミットのIDを持つ。IDが変わると、次の段階の始まりを決められず、PLANが `active` になってからの変更をすべて示すことになる。
- 作業ツリーに変更があると実行しない。履歴をすべて使うので、浅いクローンでは実行できない。
- 最後の段階を記録しても、PLANの `status` は変えない。`done` にするのは人が行う。`active` のままだと、後の変更で記録が古くなるたびに `PLAN-REGRESSION` が出るので、
  `plan status` と `plan next` のtextの形が `done` にすることを示す（回帰があれば、先に直すことを示す）。
- 終了コードは、記録したか、下見で準備ができていれば0、条件が未達か、確認が不足または無効なら1、実行できないか書けなければ3である。

`journal add` は、TASKの経過の記録を1件、`.spec/journal/<TASK-ID>.md` の末尾へ書く。ファイルがなければ作る。

```text
bitz-sdd journal add TASK-001 --status 進行中 --did '購読側の冪等性のキーを決めた' --next '再送の試験を足す'
bitz-sdd journal add TASK-001 --status 停止 --did '再送の間隔を調べた' --reason '既定値がTECH-004と違う' --resume 'NOTE-015で方針を決める'
```

- 状態は `進行中`、`停止`、`完了待ち`、`訂正` のいずれかである。記録は後から直せないので、誤りは新しい記録（完了したTASKでは `訂正`）で直す。
  値は単一引用符で囲む。二重引用符では、値の中のバッククォートと `$` をシェルが実行・置換する。
- 日時は `--at` で指定でき、省けば実行した時点になる。値の中の切れたリンクと、閉じていないコードブロックは、書く前に止める。

`plan new` は、次の番号の `.spec/plans/PLAN-<番号>.md` に、`status: draft` のひな形を書く。通過の条件は `tasks: done` と `quality: {scope: phase}` なので、ほかの条件は `draft` の間に書き足す。

```text
bitz-sdd plan new --title 'ログイン機能の公開' --phase '実装' --phase '切替' --serves MS-001
bitz-sdd plan new --title '設定の整理' --single-phase
```

配布例のローカル検査:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=plugins/bitz-core/src:<ruamel.yaml-0.19.1のパス> \
  python3 tests/skills/test_sdd_plan_examples.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=plugins/bitz-core/src:<ruamel.yaml-0.19.1のパス> \
  python3 tests/skills/test_sdd_implement_connection.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=plugins/bitz-core/src:<ruamel.yaml-0.19.1のパス> \
  python3 tests/skills/test_sdd_converge_connection.py
```

計画の検査は公開CLIで構文・状態・境界を確認する。接続の検査は合成workspace内のPythonテストも実行し、
静的検査と実テスト、contextと差分、不足する人手レビューを区別する。
モデル行動や製品要求の実証・認定とは別の検査である。
