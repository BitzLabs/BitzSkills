# 文書の番号の手順

仕様文書（REQ、TECH、ADR、TASK、PLAN、MS、NOTE）の番号が、並行する作業と重ならないようにする。
確かめ方、結果の扱い、重なりが示された時、番号の変え方は、[文書の番号の確認](../.agents/skills/sdd-implement/references/extension-cli.md#文書の番号の確認)（以下「資料」）に従う。
確かめる時点は[共通ルール](../AGENTS.md#文書の番号)、コマンドの動作と制限は[規範](../plugins/bitz-sdd/spec/17_ids.md)、方法を選んだ理由は ADR-114 にある。

本書には、このリポジトリだけの違いを書く。食い違えば本書に従う。

- 導入済みの`bitz-sdd`は固定した版なので、このリポジトリの実行体で実行する。

  ```text
  uv run --project plugins/bitz-sdd bitz-sdd ids next <種別>
  uv run --project plugins/bitz-sdd bitz-sdd ids check --base origin/main
  ```

- 資料の「統合先」は`origin/main`、「送る」は`git push`とする。
- 品質の記録のうち、中身を変えずに移すものは`rounds.md`、`round-<回>.md`（既存の`diff-review.md`を含む）、`request-<回>.md`、消して作り直すものは`plan.json`、`review.json`、`evidence/`である。番号を変えたことは`rounds.md`に書き足す。
