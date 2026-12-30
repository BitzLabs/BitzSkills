# 公開の手順

保守者向けの手順で、配布しない。版のタグの作成と push、GitHub Release の作成と変更は、どれも、対象のコミットを示して利用者の承認を得てから行う（[共通ルール](../AGENTS.md#事前確認が必要ユーザーの明示承認なしに実行しない)）。
付けたタグは動かさず、付け直さない。直す時も戻す時も、新しい版で出す。

| 公開するもの | タグ | Gate C |
|---|---|---|
| Core の CLI `bitz` | `v<major>.<minor>.<patch>` | 要る（ADR-090） |
| 4つのプラグインと、CLI `bitz-sdd` | `skills-v<major>.<minor>.<patch>` | 要らない（ADR-116） |

## Core の CLI

始める前に、CI の成功と、同じ名前のタグが手元とリモート（`git ls-remote --tags origin`）にないことを確かめる。手順2のワークフローの起動にも、利用者の承認が要る。

プラグイン`bitz-core`の版（`plugin.json`）は、CLI の版と別に進める（ADR-116 の`Decision` 5）。一致を求めない。

1. 版の値が、`plugins/bitz-core/`の`pyproject.toml`の`version`、`src/bitz/__init__.py`の`__version__`、`src/bitz/doctor.py`の`CORE_VERSION`、
   `uv.lock`の`bitz`、`CHANGELOG.md`の見出しで一致していることを確かめる。`CHANGELOG.md`の日付はタグを付ける日にする。
   `doctor` の期待値と `--version` のメジャー・マイナーの一致を確認し、期待値の変更後は Gate A と Gate B を採り直す。
2. `main`の確定したコミットで、Gate Cの2環境の証拠を採り直して集約し、`gateC: "Passed"`を得る（ADR-090の5番目の項目）。
   下限の環境は`.github/workflows/gate-c-minimum.yml`を対象のコミットで手動で起動し、基準の環境は基準の機械で
   `uv run tests/bitz-core/certify_gate_c.py run --role reference ...`を実行し、`certify_gate_c.py collect`で集約する
   （[提案12 §9.1](../docs/04.提案資料/12_Core-1.0実装計画.md#91-gate-c-core-10のリリース受入)）。結果は
   [Gate C認定記録](../tests/bitz-core/Gate-C認定記録.md)に書く。
   Core 1.1.0 では各環境の `cliSuites` の `write`、`verify_aux`、`index` について終了0、全件合格と
   対象コミットの試験定義との件数の一致を確認する（[ADR-105](../docs/specs/ADR-105.md)）。
   最終集約前に `uv run fixtures/core/validate_scale.py` と
   `uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5 --suite scale` で実寸上限を確認する。
3. そのコミットに注釈付きのタグ`v<major>.<minor>.<patch>`を付けて、`git push origin v<major>.<minor>.<patch>`で送る。
   タグのpushは、`AGENTS.md`で許可したpushの形に入らないので、利用者の確認を得てから行う。
4. タグのクリーンなチェックアウトで`uv build --project plugins/bitz-core --out-dir <出力先>`を実行し、wheelとsdistを作る。
5. 出力先で`sha256sum bitz-*.whl bitz-*.tar.gz > SHA256SUMS`を作る。`gh release create v<major>.<minor>.<patch> <3つのファイル>`で、
   `CHANGELOG.md`の該当する版の記述を本文にしてReleaseを作る。
6. Releaseのwheelを隔離した環境へ導入し、`bitz --version`を確かめる。最小の設定（`schemaVersion`、`language`、`earsAi`）を置いたGitのリポジトリで、
   `bitz doctor`が`passed`になることを確かめる。

公開の後に、別の変更で、次を改め、組合せのタグで公開する（下の節）。

- **どの版でも**: ルートの README の`bitz`の版とコマンド。CLI のソースも`plugins/bitz-core/`にあるので、プラグイン`bitz-core`の版を上げる。
- **1番目か2番目の数字が変わったか、スキルが新しい操作を使う時**: `grep -rnE '(Core|bitz-core|CLI|cliVersion|coreApi)[^0-9]{0,8}[0-9]+\.[0-9]' plugins README.md`で、版を書いた所をすべて挙げ、使える範囲を示すものを改める。変えたプラグインの版を上げる。
  このリポジトリの作業に使う版（`.agents/skills-pin.json`と、`AGENTS.md`の実行体の節）は、[版と更新](skills.md#版と更新)による。

## プラグインと`bitz-sdd`（組合せのタグ）

1. 変えたプラグインの版を上げる。`plugin.json`と`.claude-plugin/plugin.json`、および3つのひな形（`standing-rules.md`）の始まりの目印（`<プラグイン>:standing-rules:begin <版>`）の版をそろえる。`bitz-sdd`は、`pyproject.toml`、`src/bitz_sdd/__init__.py`、`core-compatibility.json`、`uv.lock`、
   `spec/01_共通契約.md` §3 の版の一覧、`tests/bitz-sdd/`の期待する版、`fixtures/bitz-sdd/cases/README.md`の規範の版も必要に応じてそろえる（`fixtures/bitz-sdd/cases/*/expected.json` の `toolVersion` は `{{toolVersion}}` プレースホルダのため版上げに伴う一括更新は不要）。`plugins/bitz-quality/schemas/`を変えた時は、`bitz-sdd`の版も上げる。
2. `main`に統合し、CI の成功を確かめる。
3. 上げ忘れがないことを確かめる。`checked`なら検査した。`skipped`は、基準版に定義がなく、比べていないことを示す。最初の公開のほかで`skipped`なら、`--tag`で前のタグを指して、もう一度実行する。

   ```text
   git fetch origin --tags
   python3 tests/tools/skills_release_check.py --base origin/main --target <タグを付けるコミット>
   ```

   定義をまだ進めていないタグと比べる時は、`--tag skills-v<前の版>`を付ける。
4. 導入を確かめたコミットと、タグを付けるコミットの間で、`plugins/`に差がないことを`git diff --stat`で確かめる。同じ名前のタグが、手元とリモート（`git ls-remote --tags origin`）にないことを確かめる。
5. 対象のコミットと1〜4の結果を示して、利用者の承認を得る。注釈付きのタグ`skills-v<major>.<minor>.<patch>`を付けて push する。数字は、公開のたびに3番目を1つ上げる。ほかの数字は、利用者が決めた時だけ上げる。
6. 別の変更で、`.claude-plugin/marketplace.json`と、ルートの README の手順を、新しいタグに進める。CI が、この変更で、前のタグからの上げ忘れを確かめる。
   まだないタグを指すものを`main`に置かない。版を書いた導入の手順は、ルートの README だけに書く。
7. 統合の後、README に書いた手順のままで導入できることを確かめる。結果に合わせて、README の「確かめた CLI」の日付、版、確かめ方（公開する前の内容か、公開した手順か）を改める。
