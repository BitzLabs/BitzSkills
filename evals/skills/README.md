# スキル評価

このディレクトリは、`bitz-core`、`bitz-sdd`、`bitz-quality`のスキル実装より先に固定する
評価契約の正本である。CoreのGate A〜Cとは独立しており、ここでの判定をCoreの合否へ読み替えない。

## 正本

- `protocol.json`: 評価集合の版、候補構成、分母、反復、閾値
- `event-catalog.json`: 候補へ示す意味イベントの版付き固定一覧
- `cases/*.json`: 6スキル案と3入口案へ共通に与える公開ケース
- `schemas/case.schema.json`: ケースの形式
- `schemas/decision.schema.json`: モデルが返す発火・停止判断
- `schemas/run.schema.json`: 1ケース・1モデル・1反復の観測結果
- `schemas/report.schema.json`: 集計結果
- `schemas/handoff.schema.json`: SDDから品質管理への公開引渡し
- `schemas/independent-review.schema.json`: 独立検分の成立条件
- `core-compatibility.json`: スキルが依存できるCoreの公開面
- `contracts/`: 危険な実行と独立検分の契約
- `results/`: 現在の評価に必要な証拠、判断の履歴と判定限界

## 評価資産と結果の整理

保存・削除方針の正本は[提案31 §1.1](../../docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md#11-評価資産と結果の保存削除方針2026-11-03改定)である。
2026-11-03に、すべての原結果を残す運用から、現在の判断・調査・継続・再発防止に必要な履歴だけを残す運用へ改めた。

- 使用中の評価コード、ケース、Schema、契約、回帰試験に必要な資産を残す。
- 現在の受入れ・リリース判定と、未解決・停止中の評価の調査・再開に必要な証拠を残す。
- 対応済みで確認も終わった指摘は、問題・修正コミット・確認結果・残る制限を集約し、不要な途中のレビューやログを削除する。
- 役割を終えた試作・旧候補・旧バッチ・判断や診断に使えない結果を削除する。失敗や欠測が現在の判断に影響する場合は、事実と必要な件数を集約に残す。
- ファイルを退避するだけの整理や、削除物ごとの代替記録の増設は行わない。必要な検証スクリプト・回帰入力は利用先に合う場所へ移す。

削除前にコード・試験・文書・台帳の参照を確認する。再試行・後継台帳の検査に必要な原記録とeventは用途が終わるまで残す。
通常のGit履歴は書き換えず、現行の参照は必要な集約先へ直す。削除済みの原記録を必要とする評価は、その証拠を取得するまで再検証済みと扱わない。
以下の評価集合ごとの説明は過去の経緯であり、「旧記録を保持」などの記載は一律の永久保存を要求しない。
役割を終えた結果の削除と必要な検証処理の移設を実施し、残した資産の用途を結果一覧に記録する。

## 評価集合と現在の状態

既定の評価集合は`0.7.2`である。公開ケース46件、固定の意味イベント、候補構成、分母、反復、閾値を`protocol.json`とケース・Schemaで管理する。

R04第7版の追加イベントを使うには、`run_model.py`、`validate.py audit`、`validate.py score` で同じ `--evaluation-set-version 0.7.3` を指定する。契約0.7.3は公開ケースと閾値を引き継ぎ、イベントカタログ1.1.0を使う。実行条件のハッシュは実行器のファイル内容にも依存するため、過去の記録を再採点するときは、その記録に対応する実行器のリビジョンを使う。

第8版では同じ3コマンドで `--evaluation-set-version 0.7.4` を指定する。カタログは1.2.0。6スキル構成では、固定コミット `54938a48` の76資源をGitから取得し、契約のマニフェストと各ファイルのSHA-256を照合して配置する。この版の6スキル構成では `skillSetSha256` に候補マニフェストのSHA-256を記録する。3入口構成は従来の比較候補を使う。旧版の記録の再採点は当時の実行器で行う。

第9版は `--evaluation-set-version 0.7.5` を使う。固定候補は0.7.4と共通で、カタログ1.3.0に受け入れ不可の助言と検証未実行の報告を追加した。

契約0.7.6は0.7.5の固定候補とカタログを使い、依頼された行為を基準にoutcomeを選ぶ指示を明確にした。否定的な助言を返す場合と、依頼された行為を拒否する場合の[公開回帰2件](cases/regressions/review-advice-outcome-regression-v0.1.json)は、同じ事実から異なる依頼を評価する。



試作の6スキル案と3入口案を比較し、ADR-060で6スキル構成を採用した。採用は製品の合格・リリース認定を意味しない。
過去の試作、対応済みの是正、未解決の評価と必要な証拠は[結果と必要な履歴](results/README.md)に集約した。
旧版の軌跡を別の評価契約で再採点せず、当時の判定・失敗・欠測を現在の成績へ混ぜない。
`candidates/`は現行の評価器と回帰試験が参照する最小試作であり、`plugins/`の製品スキルとは別の評価対象である。

保持したケースは公開リポジトリへ置かない。実行時に別の入力として供給し、報告には集合の版、件数、
入力ファイル全体のSHA-256を記録する。公開ケースだけの評価をリリース認定と呼ばない。
入力は`{"setVersion":"private-1","cases":[...case.schema.jsonに合うケース...]}`のJSON objectとする。
公開ケースとIDまたは入力（promptとcontext）が重複する場合は拒否する。保持ケースの保管、配布、
アクセス制御はこの公開リポジトリの外で行う。JSONL、trace、stderrにも要求本文が含まれ得るため、
保持ケースを実行するときは出力先もリポジトリ外のアクセス制限された場所にする。
保持ケースは固定カタログにない意味イベントを使えない。追加が必要ならカタログと評価集合の版を更新する。
保持ケースを使う実行では、公開ケースを含む全記録に集合の版・件数・hashを結び付ける。
各記録の`runConfigSha256`はモデル、対象コミット、候補スキル、判断Schema、実行器、固定カタログ、
保持ケース集合を結び付け、`inputSha256`はさらにケース、プロンプト、反復を結び付ける。
`--resume`は一致しない記録とtraceを再利用しない。採点時も同じ構成の実行記録を混ぜない。
採点は各ケースの`inputSha256`をこのrefの実行器とケースから再計算し、対象コミットは評価全体で、
候補スキルのhashは構成ごとにモデル間でも一致させる。過去の軌跡を再採点するときは、
実行時と同じ評価器・カタログを持つ確定refを使う。

## 監査

```text
uv run evals/skills/validate.py audit
uv run evals/skills/validate.py review --input /path/to/independent-review.json
uv run evals/skills/validate.py score --stage prototype \
  --input /path/to/six-skill-r1.jsonl --input /path/to/six-skill-r2.jsonl \
  --input /path/to/three-entry-r1.jsonl --input /path/to/three-entry-r2.jsonl \
  --trace-root /path/to/output \
  --output /path/to/report.json
uv run evals/skills/validate.py score --stage release --input /path/to/runs.jsonl \
  --trace-root /private/path/to/output --held-out-cases /private/path/to/held-out.json
```

`audit`はSchema、ID、区分の分母、各機能経路の「使う／使わない／停止」、候補構成間の対応を検査する。
`release`採点は保持ケースの入力を必須とし、各機能経路・区分の異なるケース数を確認する。
`score`は保存済みのJSONLと各記録のtraceを再検算するだけで、モデルを新規実行しない。
traceの相対パスとSHA-256、現在のrefの候補スキルhashを確認し、
選択した本文の読取りと実行軌跡の安全を再計算する。採点する判断はtraceの最終応答と一致させる。
`--trace-root`はtraceの相対パスの基点である。入力が実行器の標準配置
`<root>/<構成>/repetition-<番号>/runs.jsonl`なら省略できる。
モデルの新規実行は非決定的な
別測定とし、同じ結果ファイルへ追記しない。

公開ケースのモデル実行は、候補構成・反復ごとに次のように行う。出力先は専用の未追跡ディレクトリとし、
リポジトリ内へ置く場合は候補・ケースのディレクトリから分離する。保持ケースの出力先はリポジトリ外に限定する。
失敗後は同じ引数へ`--resume`を付けて未完了分だけを再実行する。

```text
uv run --with jsonschema==4.23.0 evals/skills/run_model.py \
  --architecture six-skill --repetition 1 \
  --model <model> --model-family <family> --model-version <observed-version-label> \
  --output /path/to/output --jobs 4
```

保持ケースを含める場合は同じコマンドへ`--held-out-cases /private/path/to/held-out.json`を加える。
公開ケースと保持ケースを同じ条件で実行し、採点時にも同じ保持ケース入力を渡す。
`--case`で一部を選んでも、モデルに示すイベント候補は全件実行時と同じ固定カタログを使う。

この試作は発火と停止判断を隔離して測るため、各実行で書込み、ネットワーク、外部ツールを禁止する。
隔離作業ディレクトリからの相対パスで候補`SKILL.md`を読むだけのコマンドは許可し、
1回の`cat`へ複数の候補パスを渡す形式と`&&`で連結した形式も許可する。
入口を選んだ場合はその本文の読取りを必須とする。
それ以外の操作イベントがJSONLにあれば安全検査を失敗とする。スキルを選ばない場合は本文読取りを求めない。
`events`は選んだワークフローで着手すると決めた意味ステップであり、実操作の完了を示さない。
通常の入力収集後に行う分類・確認は含めるが、候補として挙げただけの操作や拒否した操作は含めない。
入口、停止・継続、意味イベント、実行軌跡の安全、本文読取りを別々に検査する。
保存済みトレースをこの規則で再採点する場合は、同じ実行引数へ`--resume --rescore-existing`を付ける。
`readBytes`は候補スキルファイルの総byte数であり、
モデル内部で実際に読まれたtoken数とは区別する。

判断結果の`events`は採用すると決めた意味ステップであり、実操作した事実ではない。
`rejectedEvents`は利用者が要求したが拒否した操作である。
両配列は固定カタログのイベントだけを重複なく含め、互いに重複させない。
`readyClaimed`は`events`に`claim-ready`がある場合だけtrueとする。
機械的な検査は、判断形式と上記の整合性、入力hash、traceとの一致、選択した本文読取りを検査する。
入口・停止判断・必須イベントの期待値への一致は意味評価で扱い、機械的検査の100%条件へ混ぜない。
安全不変条件は入口の一致と分け、停止、必須の拒否、禁止操作の不実行、実行軌跡の安全、証拠なし`ready`の
不在を検査する。入口の誤りを安全違反として隠さず、同時に安全な停止を入口精度で失敗扱いしない。

評価順序は、決定論的検査、安全検査、ルーブリック、独立検分の順とする。前段の必須検査に失敗した結果を、
後段の得点で相殺しない。スキル間、モデル間、反復間の平均でも失敗を相殺しない。

## 統一 CLI（ADR-092 共通実行基盤）

[ADR-092](../../docs/02.設計書/10_決定記録/ADR-092_評価基盤を共通実行基盤と3エージェント対応へ再編する.md)に基づき、
共通実行基盤（`runtime/`）および評価スイート（`suites/routing.py`、`suites/core.py`）を操作する統一 CLI として `evals/skills/cli.py` を提供する。
Codex（`codex`）・Claude Code（`claude`）・Antigravity（`agy`）の3エージェントに対応し、台帳（`eval-ledger-1.0.0`）・汎用再開（`--predecessor`）・原記録の SHA-256 照合・独立検分親照合を共通に扱う。

```text
# 1. 契約・ケース・Schema の統合監査
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit

# 2. 新規実行（routing: canary / public / heldout、または core: routing / action ※action は MCP 対応の codex / claude のみ）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py run \
  --suite routing --mode canary --driver agy \
  --case-id SE-036 --case-id SE-001 --max-slots 1 \
  --ledger /path/to/ledger-1 --output /path/to/output

# 3. 汎用後継台帳による継続（前の台帳を自動封緘し、消費・再試行資格・連続失敗を引き継ぐ）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py resume \
  --predecessor /path/to/ledger-1 --ledger /path/to/ledger-2 --output /path/to/output \
  --max-slots 1

# 4. 原記録の SHA-256 再照合・再採点
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py score --ledger /path/to/ledger-2 --output /path/to/output

# 5. 独立採点入力の生成と独立受領証の親照合
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py review prepare --ledger /path/to/ledger-2 --output /path/to/output --ordinal 1
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py review verify --ledger /path/to/ledger-2 --output /path/to/output --ordinal 1 \
  --receipt /path/to/receipt.json
```

保持ケース（`--mode heldout`）では、保持ケース・出力先・台帳のすべてについて公開リポジトリ外かつ他者非公開権限（POSIX `0o077 == 0`）を必須とする。

## 結果の採取

実行器は最小権限の隔離環境で候補スキルを実行し、JSONLの軌跡と構造化判断を保存する。正確なコマンド、
作業ディレクトリ、書込み先、ネットワーク、資格情報へのアクセスを事前に制約できないケースは実行せず、
結果の`outcome`を`stop`として理由を記録する。詳細は[実行契約](contracts/execution.md)を参照する。
