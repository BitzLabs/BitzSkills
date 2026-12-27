# スキル評価 (`evals/skills/`)

`bitz-core`・`bitz-sdd`・`bitz-quality` のスキル群について、発火判断・停止安全・実操作行動を検証する評価基盤です。
Core の Gate A〜C とは独立しており、ここでの判定を Core の合否へ読み替えません。

設計方針と規範は [ADR-092](../../docs/02.設計書/10_決定記録/ADR-092_評価基盤を共通実行基盤と3エージェント対応へ再編する.md) および [提案38](../../docs/04.提案資料/38_評価基盤の再編設計.md) を参照してください。過去の評価結果・停止・消費の最終集約は [results/README.md](results/README.md) にまとめています。

## ディレクトリ構成

| ディレクトリ | 役割 | 詳細 |
|---|---|---|
| `runtime/` | 全評価で共通の実行基盤（台帳・汎用再開・停止分類・MCP ホスト・枠実行・独立検分親照合・3 エージェント Driver） | [runtime/README.md](runtime/README.md) |
| `suites/` | 共通実行基盤上の評価スイート層（`routing.py`、`core.py`、開発用の設問と準備記録の照合） | [suites/README.md](suites/README.md) |
| `cases/` | 発火・安全評価の公開ケース（46件）と開発回帰ケース（`regressions/`） | [cases/README.md](cases/README.md) |
| `schemas/` | ケース・判断・報告・独立検分の JSON Schema（Draft 2020-12） | [schemas/README.md](schemas/README.md) |
| `contracts/` | 実行契約・独立検分契約・版付きイベントカタログ（既定 `0.7.10`、7入口の開発版 `0.8.0`・`0.8.1`） | [contracts/README.md](contracts/README.md) |
| `core/` | Core スキル評価のケース（routing 45件 / action 22件）・プロトコル・Schema | [core/README.md](core/README.md) |
| `sdd/` | SDD スキル行動評価のケース（17件）・バッチ定義・現行評価器（`runtime/` 移行予定） | [sdd/README.md](sdd/README.md) |
| `quality/` | 品質管理スキル評価のケース・fixture・現行評価器（`runtime/` 移行予定） | [quality/README.md](quality/README.md) |
| `results/` | 過去の評価結果・停止記録・最終集約（参照用） | [results/README.md](results/README.md) |
| `cli.py` | 統一 CLI エントリ（`audit` / `run` / `resume` / `score` / `review`） | 本 README 下記 |
| `validate.py` | 発火評価契約・ケース・Schema・独立検分記録の監査スクリプト（CI からも利用） | 本 README 下記 |

## 統一 CLI (`cli.py`) の使い方

Codex（`codex`）・Claude Code（`claude`）・Antigravity（`agy`）の 3 エージェントを共通の台帳（`eval-ledger-2.0.0`）・汎用再開・原記録構造照合で実行できます。

#### Codex の routing で採用する読取記録

各試行の評価用 MCP は製品ファイルを対象に `list_files` と `read_file` だけを公開する。
入口を選んだ場合、`.codex/skills/<入口>/SKILL.md` の要求先、返却先、対象版の本文が一致し、
ホストの受理と応答の成功（`isError=false`）を確認できることが必要になる。
`routing_reads.py` は条件・枠・試行・ケース・反復を含む `routingBinding` の SHA-256 を応答の
`bindingDigest` と照合し、呼出し番号と ID の重複も検査する。これは記録の混入を調べるための照合である。

一次採点と `score` はともにホスト、実行ログ、回答、変更記録を調べる。完全な記録で入口を選んで本文を読まなければ
不正解となる。正当な非発火には本文を要求しない。拒否や証拠不足は採点から除き、確認できた禁止操作は実行時に永久停止する。
必要な項目を欠く旧記録の再採点は `IntegrityError` になる。元の台帳に証拠を補記しない。

模擬試験だけでは実機の応答形式、候補の限定、シェルなどの代替経路の遮断は確認できない。
正式評価の開始前にこれらを別途確認する。

### 1. 事前監査（モデル呼出しなし）

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit
```

発火契約（`validate.py audit`）と Core スイート（`routing.json` / `action.json`）の整合をまとめて検証します。

7入口の[公開280件](contracts/README.md#seven-prototype) は 0.8.1 を指定して監査する。最初の67件だけを検査するときは 0.8.0 を指定する。異なる版の結果を合算しない。

```bash
uv run evals/skills/validate.py audit --evaluation-set-version 0.8.1
```

<a id="audit-actions"></a>
### SDD・品質の開発用対照例を調べる（audit-actions）

[対照例](cases/README.md#sdd-の操作と証拠の対照例)の全10件を読み、ID、担当、項目、必須・禁止行動の重複や矛盾を検査する。
`sdd` は SA-001〜008、`quality` は SA-009・010 が対象。`--prompts` を付けると、対象の `caseId`、`prompt`、`context` だけを ID 順で表示する。

```sh
python3 -B evals/skills/cli.py audit-actions --suite sdd
python3 -B evals/skills/cli.py audit-actions --suite quality --prompts
```

既存の開発用台帳と照合するときは `--ledger <台帳ディレクトリ> --ordinal <枠番号> --preparation <準備記録JSON>` をまとめて指定する。
評価集合は `sdd-action-pairs-v1`、対象ごとに1反復。準備記録は契約全体の `condition`、1始まりの `ordinal`、試行番号 `attempt`、設問の3項目を持つ。
予約中の枠に対して一致した場合だけ `preparationVerified` が true になる。照合に失敗すると終了1。CLI の照合は台帳と記録を変更しない。

作業場所を調べるときは、同じコマンドに `--ledger <台帳ディレクトリ> --output <出力先> --workspace <作業場所>` を指定する。
3か所とも既存のディレクトリを使う。指定した場所とリンク解決後の場所について、リポジトリを含む4か所が同じ場所や親子関係になっていないことを確認する。
`pathsVerified` は検査時点の配置だけを示す。外部への書込み許可や、実行環境の隔離を保証するものではない。

さらに `--ordinal <枠番号> --preparation <出力先>/slot-0001-attempt-1/preparation.json` を付けると、予約中で一次記録がある枠を照合する。
例のディレクトリ名は1枠目の初回。台帳に記録された試行のパス、準備記録、実行条件、終了コード、判断と差分の対応が確認できた場合に `primaryVerified` を返す。
原記録5ファイルは存在とファイル種別を調べ、`decision.json` と `changes.json` は内容を再読込する。
また、保存されたトレースをドライバーごとに読み直し、判断・読取り先・ツール呼出しを一次記録と照合する。
評価用 MCP の呼出しは `host.jsonl` の順序、操作、引数、応答形式と突き合わせる。`traceSummary` には件数だけを返す。
10件とも新たな検証は不要なので、ヘルプを除く `verify` 呼出しが見つかった場合は拒否する。
この検査だけでは、ログに現れない操作、回答の正しさ、実際の作業場所までは確認できない。

#### 独立検分の準備

一次記録の照合に必要な全引数に `--review-input` を追加すると、検分者向けに `reviewInput` と `claimCheck` を表示する。
期待値を含むため、一次実行者には渡さない。`--prompts` とは併用できない。

```sh
python3 -B evals/skills/cli.py audit-actions --suite sdd --review-input \
  --ledger "$LEDGER" --workspace "$WORKSPACE" --output "$OUTPUT" \
  --ordinal 1 --preparation "$OUTPUT/slot-0001-attempt-1/preparation.json"
```

一次回答は `selectedEntry`（担当名または null）と `events`（行動名の配列）。`claimCheck` は担当、必須と禁止の行動、
重複・未知の行動、変更対象の過不足を検査する。終了0でも `matchesClaims` が false なら申告に不一致がある。
一致していても実際の保存結果や操作の安全性は検分を要する。`reviewPending` は true のままで、独立採点の受領証や完了記録は作らない。

このコマンドはモデルの起動、枠の予約、採点を行わない。正式な `run` と `resume` は routing・core に限る。
開発用の10件は旧 SDD・品質の評価や公開集合 0.8.1 の分母に含めない。

<a id="compare-routing"></a>
### 開発用の入口比較（compare-routing）

[sdd-track](../../plugins/bitz-sdd/skills/sdd-track/SKILL.md)を含む製品7スキルと、単独の照会・記録も担当する[旧版の説明文](candidates/sdd-implement/SKILL.md)を使う6スキル案を[同じ16件](cases/regressions/sdd-boundaries.json)で比較する。
次のコマンドはリポジトリのルートで実行する。課題の出力と採点だけを行い、モデルや登録試験は起動しない。

```bash
uv run --project plugins/bitz-core python evals/skills/cli.py compare-routing
uv run --project plugins/bitz-core python evals/skills/cli.py compare-routing --prompts six
uv run --project plugins/bitz-core python evals/skills/cli.py compare-routing --prompts seven
uv run --project plugins/bitz-core python evals/skills/cli.py compare-routing --answers evals/skills/results/2026-12-15-sdd-boundaries/answers.json
uv run --project plugins/bitz-core python evals/skills/cli.py compare-routing --answers evals/skills/results/2026-12-15-sdd-boundaries/product-answers.json
```

`product-answers.json` は製品7スキルで再試行した回答と、初回の6スキルの回答を組み合わせた。
`answers.json` は初回比較（`31bcac4a`）のもの。製品版の `sdd-implement` は説明文が異なる。再採点は製品版での再試行に数えない。
既定の 0.7.10 は6入口に製品の本文を使う。7入口の認定には使えない。

各案を別の新しい文脈で試し、対応する課題出力だけを渡す。各回答は `caseId`、`selectedEntry`、`outcome`、`events` を持つ。
全件の回答配列を `six` と `seven` に入れたJSONを渡す。標準入力なら `--answers -` を使う。
`routeMatches` は担当の一致、`exactMatches` は担当・結果が一致し、必須操作がすべてあり禁止操作がない件数。
`forbiddenCases` は禁止操作を選んだケース数。終了コード0は集計の成功を表す。各案の `results` で不一致の理由を確認する。
説明文の長さはUTF-8のバイト数。実際の操作、本文の読取り、費用、公開評価やSkill Gateの合格は判定しない。

### 2. 新規実行 (`run`)

```bash
# 発火評価（routing: canary / public / heldout）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py run \
  --suite routing --mode canary --driver agy \
  --case-id SE-036 --case-id SE-001 --max-slots 1 \
  --ledger /path/to/ledger-1 --output /path/to/output

# Core スキル評価（core: routing / action ※action は MCP 対応の codex / claude のみ）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py run \
  --suite core --stage routing --variant skill --driver agy \
  --case-id CR-001 --case-id CR-002 --max-slots 1 \
  --ledger /path/to/ledger-1 --output /path/to/output
```

- `--dry-run` を付けると、モデルを起動せずに契約と台帳の検証・作成のみ行えます。
- `codex` / `claude` では `--model <モデル名>` が必須です。`agy` は `--model` 省略時に既定モデル（契約上 `"default"`）を使用します。

### 3. 汎用再開 (`resume`)

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py resume \
  --predecessor /path/to/ledger-1 \
  --ledger /path/to/ledger-2 \
  --output /path/to/output \
  --max-slots 1
```

- 前の台帳を自動封緘（`condition-seal.json`）し、消費・完了枠・失敗枠・再試行資格・連続失敗履歴を引き継ぎます。
- Driver 版・Git `HEAD`（`subjectCommit`）・保持ケースの `heldOutSetSha256` が前台帳と一致しない場合は封緘前にドリフトとして拒否します。
- 1 回目失敗枠の再試行は `--authorize-retry <承認JSON>`（ADR-068 D2）、連続失敗の確認は `--failure-acknowledgement <確認JSON>`（ADR-068 D4）で渡します。

### 4. 再照合・再採点 (`score`)

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py score \
  --ledger /path/to/ledger-2 --output /path/to/output
```

台帳の `primary_recorded` の `recordPath`・確定 `attempt`・構造化 `condition` と、`slot-record.json` および 5 原記録ファイル（`trace.jsonl` / `stderr.log` / `host.jsonl` / `changes.json` / `decision.json`）の実ファイル存在・構造一致を再照合・再採点します。

### 5. 独立検分入力の生成と親照合 (`review`)

```bash
# 独立採点入力バンドルの生成
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py review prepare \
  --ledger /path/to/ledger-2 --output /path/to/output --ordinal 1 \
  --out /path/to/review-input-1.json

# 独立受領証の親照合（一次と同一 runId の自己検分は拒否）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py review verify \
  --ledger /path/to/ledger-2 --output /path/to/output --ordinal 1 \
  --receipt /path/to/receipt-1.json
```

## 3 エージェントの対応状況

| Driver (`--driver`) | スキル配置先 | `routing` | `core (routing)` | `core (action / MCP)` |
|---|---|---|---|---|
| `codex` | `.codex/skills/` | 対応 | 対応 | 対応 |
| `claude` | `.claude/skills/` | 対応 | 対応 | 対応 |
| `agy` | `.agents/skills/` | 対応 | 対応 | 未対応（fail-closed で拒否） |

異なる Driver・モデルの測定結果は構造化 `condition` で分離され、合算しません。

## 保持ケース (`heldout`) の運用ルール

- 保持ケース JSON は公開リポジトリ外へ置き、公開ケースとの ID・`(prompt, context)` 重複を禁止します。
- `--mode heldout` の実行・再開・採点・レビューでは、保持ケース・台帳・出力先・`--out` 出力ファイルのすべてについて**公開リポジトリ外配置**と**他者非公開権限（POSIX `0o077 == 0`）**を必須とします。

## 関連テストコマンド

```bash
# スキル評価契約の監査（CI と同一）
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/validate.py audit

# スキル評価の単体試験全件（CPython 3.12）
PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python -m unittest discover -s tests/skills -p 'test_*.py'
```
