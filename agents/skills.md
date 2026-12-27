# スキルの置き場、版、評価の作業場所

使う範囲、呼ぶ時点、優先の順は[共通ルール](../AGENTS.md#スキルの利用試行中)にある。本書は、このリポジトリの設定の説明で、配布しない。

## 置き場

- スキルは`.agents/skills/`に、`quality-plan`と`quality-review`が参照するスキーマと例は`.agents/schemas/`と`.agents/examples/`に置く。
  `.claude/`と`.codex/`の下の`skills`、`schemas`、`examples`は、これらを指すシンボリックリンクである
- `quality-plan`と`quality-review`の本文が示す`../../scripts/`の道具は複製に含めない。このリポジトリでは`plugins/bitz-quality/scripts/`を使う
- `plugins/bitz-github/skills/`の3つは複製を置かず、正本を読む

## 版と更新

- 内容は`.agents/skills-pin.json`に記録したコミットの`plugins/*/`に固定している。一致は`tests/skills/test_repo_skills.py`が確かめる
- 直すのは正本の`plugins/*/`である。複製を新しいコミットへ進める時は別の TASK とし、複製、`.agents/skills-pin.json`、`AGENTS.md`の導入のコマンドと版の表示を同じコミットにそろえ、更新したコミットを提案48 §7 に記録する
- 固定先がその PR のブランチのコミットなら、マージコミットで統合する。統合の承認を求める直前に、固定先と HEAD の間で、複製する正本に差がないことを確かめる
- 固定先を進める時は、`agents/`に書いた急ぐ直し（[レビューの進め方](review-process.md#急ぐ直し)）のうち、一般の規則を正本に移してから進める

## 実行体の補足

- 導入のコマンドの版は、固定の記録に合わせる（REQ-006 AC-04。`tests/skills/test_repo_skills.py`が確かめる）
- `bitz`が`PATH`にないと、Core を呼ぶ`bitz-sdd`のコマンド（`lint`など）は`EXT-CORE-UNAVAILABLE`（終了コード3）で止まる
- 浅いクローンでは、`bitz-sdd plan pass`が`EXT-GIT-UNAVAILABLE`で止まる。固定したコミットが履歴の外にあれば、`tests/skills/test_repo_skills.py`も失敗する。
  `git fetch --unshallow`で履歴を取ってから実行する

## 評価の作業場所

`evals/skills/sdd/batches/`の測定条件は、`bitz-sdd` 0.3.0 で測った記録である。候補の版が`plugin.json`と一致しないので、0.4.0 以降の下では起動しない（`evals/skills/sdd/batch.py`）。測り直す時は、新しい測定条件を今の版で作る。

スキルの評価と実操作の試行の作業場所は、このリポジトリの外に置く。出力先の下に作業場所を作る実行器では、出力先も外に置く。
リポジトリの外への書き込みには、ガードレールのとおり利用者の明示承認を得る。

PLAN-003 の P2 では、WSL 上の Claude Code、Codex、Antigravity のすべてで、リポジトリ内の通常の子ディレクトリから
親の7つのスキルが一覧に現れた。子ディレクトリ内で `git init` した作業場所では親のスキルは一覧に現れなかった。
確認した版と場所は [TASK-013 の経過の記録](../.spec/journal/TASK-013.md) にある（提案48 §6）。
