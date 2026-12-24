# 1回目の依頼文

- 種類: 実装（TASK の途中。規範とスキーマだけ。fixture はこの後に作る）。回: 1。担当: 新しい
- 作業場所: `.worktrees/task-057-scope`、ブランチ `feat/task-057-scope`、PR なし
- 対象のコミット: `41e095378b8e488379c2566f387e77cc369bd690`。基準: `6cffd7fbd02216292c7851c9aa1bd2049cd9e78c`
- 起点: TASK-057、REQ-027 AC-01〜AC-08、PLAN-018。品質の帯: Q2。品質計画: `plan.json`。司令塔が規範とスキーマを書いた
- 証拠: 取得済みは context だけ。最終の証拠の回ではないので、`review.json` は作らない
- 変えたもの: `14_scope.md`（新規）、`01_共通契約.md`、`03_fixtureの形式.md`、`README.md`、`scope-result.schema.json`（新規）、`lint-result.schema.json`（診断コードの追加）
- 評価してほしい解釈: Core の `check` が通過状態でなければ止まり、`--base` を渡さない。照合だけ NFC にする。`EXT-BASE-UNAVAILABLE` でも `error` とする。`failed` でも診断は0件とする。分類は最初に当たる1つだけとする
- 分かっている限界: 規範 §7。全 fixture の `toolVersion` と監査の網羅は、fixture の作成で合わせる
- 特に疑ってほしい所: 期待値が1つに決まらない文、規範とスキーマと REQ-027 の食い違い。範囲の外の変更がどこにも現れない道。Git と Core の実際の動作との食い違い。既にあるコマンドの規範の意味を変えていないか
- 選んだ見方: 自分で再現する、悪い読み方を探す。前の回の所見と処置: なし
- 実行する検査: `bitz check TASK-057`、`bitz-sdd lint`。外の読み取り: なし
