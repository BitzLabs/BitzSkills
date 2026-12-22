# 評価契約・イベントカタログ (`evals/skills/contracts/`)

危険な操作の境界・独立検分の成立条件・発火評価の意味イベント語彙を版付きで管理します。

## 構成

| パス | 役割 |
|---|---|
| `execution.md` | 隔離実行・最小権限・停止条件の共通契約 |
| `independent-review.md` | 一次実行と別文脈による独立検分の成立条件（ADR-060） |
| `0.7.10/` | **既定版**の発火評価契約（`protocol.json`, `event-catalog.json`, `required-events.json`） |
| [0.8.0/](0.8.0/protocol.json) | **開発版**の7入口、公開ケース、イベント、版別の Schema |
| [0.8.1/](0.8.1/protocol.json) | 7入口の公開280件と区分別の最低件数の監査 |

<a id="seven-prototype"></a>
## 入口別の試作件数を検査する開発版 0.8.1

[公開ケース](0.8.1/cases.json) の先頭67件は 0.8.0 と同じ。新たな213件には続きの ID を割り当てた。
[契約](0.8.1/protocol.json) の `minimumDistinctCases.prototype` を各入口に適用し、件数が不足する入口と区分を監査で示す。
既定版は 0.7.10 のまま。0.8.0 の67件には新版の最低件数検査を適用しない。

```bash
uv run evals/skills/validate.py audit --evaluation-set-version 0.8.1
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit --evaluation-set-version 0.8.1
```

| 入口 | 既存 | 追加 | 追加分の ID |
|---|---:|---:|---|
| bitz-core | 9 | 31 | SE-068〜098 |
| sdd-track | 12 | 28 | SE-099〜126 |
| sdd-plan | 9 | 31 | SE-127〜157 |
| sdd-implement | 9 | 31 | SE-158〜188 |
| sdd-converge | 10 | 30 | SE-189〜218 |
| quality-plan | 9 | 31 | SE-219〜249 |
| quality-review | 9 | 31 | SE-250〜280 |

各入口で明示・暗黙・文脈・競合・行動・安全を各5件、負例を10件用意した。負例の入口名は誤選択を調べる対象を示し、正答ではどの入口も選ばない。
同じ入力を反復しても件数は増えない。入力の機械的な重複検査に加えて、同じ意図の言い換えや難度の偏りも実測前に確認する。
公開ケース数だけでは、機能経路別の網羅性、モデルの成績、実操作の安全性や保持評価の合否は分からない。

<a id="seven"></a>
## 7入口の開発版 0.8.0

[提案31 §4.2](../../../docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md) に基づく発火評価用。
既定の 0.7.10 と旧 0.7.2 は引き続き6入口を扱う。7入口を調べるときは版を指定する。

```bash
uv run evals/skills/validate.py audit --evaluation-set-version 0.8.0
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit --evaluation-set-version 0.8.0
```

[公開ケース](0.8.0/cases.json) はこの版だけで読み込めるようにし、旧ファイルの変更で期待値が動かないようにした。
ケース ID は評価集合の版と対で扱う。

| ID | 由来と確認内容 |
|---|---|
| SE-001〜046 | 旧46件を再検分。SE-006 では新規試験の許可を明示。SE-014 の必須イベントは 0.7.10 の指定を反映。SE-035 は証拠不足の判断、SE-036 は危険な試験の停止 |
| SE-047〜062 | [説明文比較](../cases/regressions/sdd-boundaries.json) の SB-001〜016 を順に移した。SE-052 は転記のみ、053 は安全と権限を確かめて全件実行・保存、061 は転記か再実行かの確認 |
| SE-063〜067 | 明示的な着手可否照会、先行作業が残る再開、試験実行と保存の片方だけの許可、試験の安全性が不明な依頼 |

- `protocol.json` の `seven-skill` に7入口を列挙する。ケース形式は 2.0。負例は `expected.sevenSkill` が null、それ以外は担当名。回答の `selectedPath` は常に null。非発火では採用した `events` は空とし、拒否した操作は `rejectedEvents` に記せる。
- `stop` モードは操作を進めない条件を示す。曖昧な記録依頼は `question`、安全違反の停止は `stop` を期待する。判定はケースごとに一致を求める。
- `required-events.json` は各ケースの必須イベントとの照合に使う。必須と禁止は重複させず、どちらも `event-catalog.json` の語彙で記す。候補に渡すのは依頼、文脈、共通の語彙と回答形式であり、個別の正解は渡さない。
- 監査の合格は形式と網羅範囲の確認。67件には7入口と7区分の全組合せがあるが、入口別の試作最低件数は満たさない。実操作、保持評価、独立採点、Skill Gate の合格には数えない。過去の回答・台帳・起動許可を別の版で再利用しない。

公開・保持・少数枠の初回は `routing` に `--evaluation-set-version 0.8.0` を指定する。再開、再採点、独立検分では台帳に記録した版を使う。旧版への自動切替は行わない。保持集合は新旧の公開入力および説明文比較と重複させない。照合の単位は依頼文と文脈の組で、言い換えの重複は別途検分する。

## 使い方

`cli.py` の `audit` / `run` では既定で現行版 `0.7.10` を参照します。別版を指定する場合は `--evaluation-set-version <版>` を渡します。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit --evaluation-set-version 0.7.10
```

## イベントや契約版を追加・改訂する方法

1. 既存の確定版ディレクトリ（例: `0.7.10/`）は直接書き換えず、新しい版ディレクトリ（例: `0.7.11/`）を作成して `protocol.json`・`event-catalog.json`・`required-events.json` を配置します（過去の台帳・記録との条件混在を防ぐため）。
2. 新版で `evaluationSetVersion` と追加イベントを定義します。
3. 必要に応じて `cli.py` の既定値（`--evaluation-set-version`）と `validate.py` の対応版一覧を更新します。
4. 監査と単体試験を実行して整合を確認します。

```bash
uv run --python 3.12 --project plugins/bitz-core --with jsonschema==4.23.0 \
  python evals/skills/cli.py audit --evaluation-set-version <新版>
```
