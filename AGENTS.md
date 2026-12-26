# AGENTS.md — BitzSkills 共通ルール

このファイルが全エージェント（Claude Code / Codex / Antigravity）共通ルールの唯一の正。
Claude Code は `CLAUDE.md` のインポート経由で、Codex と Antigravity は本ファイルを直接読む。
Codex は作業開始前に、専用の補足 `.codex/instructions.md` も読む。
SPECの状態遷移やSDDフローなどの規範は該当する仕様書・ADRを正とし、本ファイルは上書きしない。
齟齬を見つけた場合は仕様書に従い、差異を報告する。

## リポジトリの役割

BitzSkills 2 系の開発リポジトリ。Core 1.0（CLI `bitz`: doctor / context / check / verify、
要件記述言語 EARS-AI）を、ADR と適合 fixture で仕様を先に固めてから実装し、2026-12-07 に `v1.0.0` として
GitHub Release で公開した（ADR-090）。PyPI には登録していない（PyPI の `bitz` は別のプロジェクト）。
あわせて、Core を使うスキル（SDD、品質管理）の試作と、その評価を進めている。

- Core の計画: `docs/04.提案資料/12_Core-1.0実装計画.md`
- Core の変更の記録と公開の手順: `plugins/bitz-core/CHANGELOG.md`、`plugins/bitz-core/README.md`
- スキルの計画と進捗: `docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md`
- 現在の論点と、1.0 と 1.1 の振り分け: `docs/04.提案資料/34_Coreと評価処理の現状整理と今後の方向性.md`
- 決定記録: `.spec/decisions/ADR-*.md`（正本。閲覧用は `docs/book/decisions.md`・`docs/specs/ADR-*.md`・`docs/archive/ADR-*.md`）
- 用語: `.spec/glossary/*.yaml`（用語の意味と日本語名の正本。閲覧用は `docs/glossary.md`）、`.spec/technical/TECH-001.md`（多義語の書き分け・訳語の決定・改訂履歴・識別子の改名表）、`docs/表記規則.md`（書き方の規則・§11 用語集の使い方）
- 前バージョン（1 系: bitz-sdd / bitz-flow ほか）はブランチ `archive/v1`・tag `v1-final` に凍結している。
  参照は読み取りのみとし、1 系のルール・スクリプトをこのリポジトリへ持ち込まない。
  tag `v1-final` は 1 系の最終形で、Core 1.0 の版のタグ（`v1.0.0` など。ADR-090）とは別のものである

## 構成

```
docs/                # 生成した仕様書（bitz-sdd doc build）と検討資料・提案資料・表記規則
schemas/core/        # Core の契約 JSON Schema 4 件の正本（ADR-113）
fixtures/            # 全系統の fixture と監査・実行基盤（core / bitz-sdd / quality。ADR-049・ADR-099）
fixtures/core/       # Core 1.0 の適合・性能・比較 fixture と参照適合 harness
fixtures/bitz-sdd/   # bitz-sdd の受入れ fixture と監査・実行道具
fixtures/quality/    # 品質管理スキル評価の合成ワークスペース fixture
plugins/bitz-core/   # Core 1.0 の実装（uv project、CPython 3.12 以上）
plugins/bitz-sdd/    # SDD のスキル（試作版）と SDD の拡張の CLI `bitz-sdd`（ADR-091）
plugins/bitz-quality/ # 品質管理のスキル（試作版）
plugins/bitz-github/ # Git と GitHub の支援のスキルと道具（試作版。ADR-110）
tests/bitz-core/     # Core の単体試験（unit の層の外）と Gate B・Gate C 認定
tests/bitz-sdd/      # bitz-sdd の単体試験（unit の層の外）
tests/bitz-github/   # bitz-github の integration の層の試験（偽の gh を使い、GitHub と通信しない）
tests/unit/          # unit の層の単体試験（bitz-core / bitz-sdd / bitz-github。UnitRunner で実行する。REQ-007）
tests/tools/         # UnitRunner とその試験、CI・Gate C・.spec/bitz.yaml の配線の試験
tests/skills/        # スキルの評価器とスキルの接続の単体試験
evals/skills/        # スキルの評価の実行器、ケース、契約、結果
.spec/               # bitz-core 自身の要件・タスク（自己適用）
.agents/skills/      # 試行中のスキルの固定した複製（「スキルの利用」の節。.claude/ と .codex/ からリンク）
.venv/probe-*/       # 使い捨ての検証（Git で管理しない。「使い捨ての検証」の節）
.worktrees/          # 並行作業用の git worktree（Git で管理しない。「並行開発と worktree 運用」の節）
```

## ガードレール

### 禁止（実行しない）

- `rm -rf` / `git push --force`（`--force-with-lease`・`+refspec`を含む） / `git reset --hard` / `git clean -f` / `sudo`
- `main` への直接コミットと直接push（変更時は必ずブランチを切る）
- リモートのブランチ・タグの削除、push済みの履歴の書換え。PR の統合の後に GitHub の設定が作業ブランチを自動で削除することは、
  この禁止に当たらない。エージェントは、統合済みでも自分では削除しない（`gh pr merge --delete-branch`も使わない）
- 認証情報・トークン類（`~/.claude/.credentials.json`・`.env` 等）の読み取り・出力

### 事前確認が必要（ユーザーの明示承認なしに実行しない）

- リポジトリ外への書き込み・上書き・削除
- 承認済み（`approved`）のREQまたはTECHの意味の変更。ユーザーの明示承認を得てから、
  `.spec/technical/TECH-004.md`（閲覧用: `docs/specs/TECH-004.md`）に従い、変更と同じ作業で先に`draft`または`outdated`へ戻す。
  戻した状態は、再承認の前にコミットする（ADR-072）
- ADR の`proposed`から`accepted`への変更。起票は`proposed`で行い、利用者の承認を得てから変える
- 版のタグの作成と push、GitHub Release の作成と変更。タグは Gate C を採り直したコミットに付け、
  公開物はそのコミットから作る（ADR-090、`plugins/bitz-core/README.md`のリリースの手順）
- `gate-c-minimum.yml`などの手動で起動するワークフローの起動
- 未コミット変更が残っている worktree の強制解除（`git worktree remove --force`）や、未統合コミットがあるローカルブランチの削除

### Git操作の承認

次はユーザーが許可済みで、都度の確認は不要とする。上の「禁止」に当たる操作は含まない。

- 作業ブランチの作成、add / commit / merge、まだpushしていないコミットのrebase
- fetch / pull
- 作業ブランチを同じ名前のリモートへ送るpush（`git push`、`git push origin HEAD`、`git push -u origin HEAD`）
- `.worktrees/` 配下への `git worktree add`、および自分が作成した clean な worktree の `git worktree remove`
- `origin/main` に統合済みと確認できたローカルブランチの削除

`main`の保護はGitHubのブランチ保護でも強制する。

### 検証義務

- 他エージェントの「成功しました」という自己申告を信用せず、下記の検証コマンドを自分で再実行する
- Step の完了判定・Gate 判定・是正後の「解消済み」判定は、作業者と独立したコンテキストで検分する
  （自己レビューは甘く出る）

## 検証コマンド

| 目的 | コマンド |
|---|---|
| 全 fixture の一括監査 | `uv run fixtures/validate_all.py`（core / bitz-sdd / quality の静的監査を一括実行。`--target`・`--jobs N` 指定可） |
| 全 fixture 道具の単体試験 | `uv run fixtures/run_fixture_tests.py`（`fixtures/core/tests/` と `fixtures/bitz-sdd/tests/` を一括実行。`--target` 指定可） |
| 適合 fixture の監査（Core） | `uv run fixtures/core/validate_conformance.py`（`exit 0`、`pending: []` が正常。`--jobs N` で並列化可能） |
| 適合 fixture 基盤の単体試験（Core） | `uv run fixtures/core/run_fixture_tests.py`（`fixtures/core/tests/test_*.py` を一括実行） |
| Core の適合試験 | `uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step N` |
| Core の単体試験 | `uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/bitz-core/test_*.py` |
| Core の unit の層の単体試験 | `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py`（UnitRunner。プロセスの起動とソケットの接続と名前の解決を遮断して実行する。REQ-007） |
| Gate A 認定 | `uv run fixtures/core/certify_gate_a.py`（clean tree 必須） |
| Gate B 認定 | `uv run tests/bitz-core/certify_gate_b.py --step N`（clean tree 必須） |
| Gate C の証拠（基準） | `uv run tests/bitz-core/certify_gate_c.py run --role reference --environment-id core-1-linux-wsl2-ryzen-9-9900x --python 3.12 --output <path>`（基準環境の機械だけ。clean tree 必須） |
| Gate C の証拠（下限） | `.github/workflows/gate-c-minimum.yml`を対象のコミットで手動で起動し、成果物を取得する |
| Gate C の集約 | `uv run tests/bitz-core/certify_gate_c.py collect --input <minimum> --input <reference> --commit <sha>` |
| 性能の測定 | `uv run fixtures/core/performance/run_benchmarks.py run --output <path>`（基準環境の機械だけ。先に`probe`で環境を確かめる。clean tree 必須） |
| 性能のベースラインの監査 | `uv run fixtures/core/validate_benchmarks.py` |
| スキルの評価契約の監査 | `uv run evals/skills/validate.py audit` |
| bitz-sdd の単体試験 | `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'` |
| bitz-sdd の unit の層の単体試験 | `uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py`（UnitRunner） |
| bitz-github の unit の層の単体試験 | `uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py`（UnitRunner） |
| bitz-github の integration の層の試験 | `uv run --project plugins/bitz-core --with jsonschema==4.23.0 python tests/bitz-core/run_test_files.py tests/bitz-github/test_*.py` |
| bitz-github の arch と分岐カバレッジの検査 | 下の ArchCheck と BranchCoverageCheck の行の`--config`を`tests/tools/arch-config-github.json`に替える。データは`mkdir -p .venv/coverage && uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-github/skills/github-setup/scripts/bitz_github --data-file=.venv/coverage/github.coverage tests/tools/unit_runner.py tests/unit/bitz-github/test_*.py`で採る |
| UnitRunner と配線の試験 | `uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py tests/tools/test_*.py`（子のプロセスを起動するので UnitRunner では実行しない。ArchCheck の試験が ruff と coverage を使う） |
| arch の検査 | `uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base <基準版> --config tests/tools/arch-config.json`（ArchCheck。REQ-008。`--base`は必須で既定の値を持たない。違反が0件なら終了コード0、1件以上なら1、異常なら2） |
| 分岐カバレッジのデータの採取（Core） | `mkdir -p .venv/coverage && uv run --project plugins/bitz-core --with coverage==7.18.0 python -m coverage run --branch --source=plugins/bitz-core/src/bitz --data-file=.venv/coverage/unit.coverage tests/tools/unit_runner.py tests/unit/bitz-core/test_*.py`（unit の層の試験を、分岐を記録する coverage の下で UnitRunner で実行する。データは前の内容を消して作り直す） |
| 分岐カバレッジのデータの採取（bitz-sdd） | `uv run --project plugins/bitz-sdd --with coverage==7.18.0 python -m coverage run --branch --append --source=plugins/bitz-sdd/src/bitz_sdd --data-file=.venv/coverage/unit.coverage tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py`（Core の行の後に実行し、同じデータに加える。設定は`bitz_sdd`の純粋核も列挙しているので、加えないと`bitz_sdd`の変えた行で終了コード2になる） |
| 分岐カバレッジの検査 | `uv run --project plugins/bitz-core --with coverage==7.18.0 python tests/tools/branch_coverage_check.py --base <基準版> --config tests/tools/arch-config.json --data <データのファイル> [--threshold <0〜100>]`（BranchCoverageCheck。REQ-008。`--base`は必須で既定の値を持たない。データは上の2行で採った`.venv/coverage/unit.coverage`。割合を丸める前の値が閾値を下回れば終了コード1、閾値がないか閾値以上か、変えた行に分岐がなければ0、異常なら2。作業ツリーと違うソースで採った古いデータは検出しないので、ソースか試験を変えたら、検査の前に上の2行でデータを採り直す） |
| bitz-sdd の fixture の監査 | `uv run fixtures/bitz-sdd/validate_fixtures.py` |
| bitz-sdd の fixture の実行 | `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6`（`--hash-seed <値>` で種を変えて確かめる） |
| 変えたファイルと TASK の変更範囲の比較 | `git fetch origin && uv run --project plugins/bitz-sdd bitz-sdd scope --base "$(git merge-base origin/main HEAD)"`（範囲の外があれば終了コード1、比べられなければ3。使い方は「コミット・PR 規約」） |
| quality の fixture の静的監査 | `uv run fixtures/quality/validate_fixtures.py` |
| スキルの単体試験 | `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'` |

- CI（`.github/workflows/ci.yml`）は PR と main への push で監査・単体試験・適合試験を、
  main への push・週次・手動で Gate A / Gate B 認定を実行する。適合試験は5分割し（ADR-088）、main等では独立2組の
  全件結果とParser出力を集約してGate Bを判定する（ADR-056）。適合試験の分割と集約は、digestで固定した
  CI用のコンテナで実行する（ADR-069）。ただし、`.spec/bitz.yaml` を除く `.spec/` 配下および
  `doc build` 管理対象パス 9 種（`docs/.bitz-doc-manifest.json`・`docs/README.md`・`docs/glossary.md`・
  `docs/traceability.md`・`docs/roadmap.md`・`docs/review-dashboard.md`・`docs/book/*.md`・`docs/specs/*.md`・
  `docs/archive/*.md`）のみを変更する PR では、重い試験・監査を省略し、リポジトリ自身に対する自己適用 3 検査
  （`bitz check --full`・`bitz-sdd lint`・`bitz-sdd doc build --check`）と自己適用の試験
  （`tests/tools/test_self_*_spec.py`）の軽量整合検査（`spec-check`）を
  実行する（ADR-107・ADR-109・ADR-112）。通常経路（`core-unit`）でも、`ArchCheck と BranchCoverageCheck` の前に
  同じ自己適用 3 検査を実行する（ADR-109・REQ-015）。
  CI の通過はローカル検証の代わりにならない
- CI は unit の層を UnitRunner で実行し、終了コードに加えて、標準出力の最後の行が`OK`で始まることを確かめる
  （試験の中の`os._exit(0)`などで報告なしに終了コード0になる場合に備える）。Gate C の認定の単体試験は、
  `tests/bitz-core/`と`tests/unit/bitz-core/`の試験ファイルを`run_test_files.py`の1回の実行でまとめて実行する（REQ-007 AC-12、AC-13）
- CI のジョブ`core-unit`は、最後の手順で、ArchCheck、分岐カバレッジのデータの採取、BranchCoverageCheck を実行する（REQ-013）。
  基準版は、PR ではマージコミットの1番目の親、`main`への push では push の前のコミット、定期と手動ではチェックアウトしたコミットとする。
  依存の向きの違反、循環、異常（終了コード2）、データを採る試験の失敗は、必須のチェック「Coreの単体試験」を落とす。
  複雑度と引数の数の警告と、分岐カバレッジの割合では落とさない。結果は CI のログで見る
- CI のジョブ`bitz-github`は、`plugins/bitz-github`の unit と integration の試験、ArchCheck、BranchCoverageCheck を専用の設定で実行する。GitHub の必須のチェックに含む（方針は`.github/bitz-github.toml`）
- CI のジョブ`task-scope`は、PR で`bitz-sdd scope`を実行し、結果をジョブの要約に示す（REQ-027）。範囲の外のファイルがあっても落とさず、比べられなかった時だけ失敗する。必須のチェックには加えていない
- fixture を変更したら Gate A を再認定する（ADR-051）
- fixture の期待値は、仕様だけを根拠に決める。Core の実装を読んで期待値を合わせない（ADR-049）
- `fixtures/core/conformance/diagnostic-coverage.json`は、診断レジストリ（`05_診断レジストリ.md`）の構造化表との1対1の網羅と根拠文書の実在を検査する（ADR-094）。
  診断条件や意味を改めた場合は、網羅表のレビュー・fixtureの変更・Gate Aの再認定を同じPRで行う
- fixture の監査と Gate の認定は数分かかる。既定の制限時間で打ち切られる環境では、制限時間を延ばすか、
  バックグラウンドで実行する。出力を`tail`などへパイプすると終了コードを取れないので、終了コードは別に確かめる
- 対象環境は Linux / macOS、CPython 3.12 以上（ADR-053 / ADR-055）
- 性能の測定と Gate C の証拠は CI で採らない。基準環境は`fixtures/core/performance/environments/core-1-reference.json`の機械
  （WSL2、AMD Ryzen 9 9900X）で、`run_benchmarks.py probe`が`comparable`を返す場合だけ使う
- 複合ワークスペースの規則や閉包の求め方を変えたら、性能のデータセットがその規則の下で`passed`になるかを基準環境で確かめる
  （ADR-073 の後に性能のデータセットが`failed`になり、ADR-089 で作り直した）
- Gate C を最終集約する前に、実寸上限（生成 fixture 28 件）の監査（`uv run fixtures/core/validate_scale.py`）と
  実行（`uv run fixtures/core/run_conformance.py --core plugins/bitz-core --suite scale`）を実施し結果を記録する（ADR-076 `Decision` 8）

## 使い捨ての検証

fixture に現れない挙動を、実際の Git リポジトリで確かめるときの規則。

- 置き場は、リポジトリの中の`.venv/probe-<名前>/`とする（`.venv/`は Git で管理しない）。リポジトリの外には作らない
- 検証用のリポジトリの中でも、`git add -A`を使わず、パスを指定する
- 試験の出力の控えや作業用のスクリプトなどの一時ファイルも、同じ置き場に置く。OS の一時ディレクトリ（`/tmp` など）に書かない。
  試験と fixture の道具が自分で作り、終わると消す一時ディレクトリ（`tempfile` など）は除く
- 終わったら、自分が作った`.venv/probe-<名前>/`だけを削除する。削除は
  `python3 -c "import shutil; shutil.rmtree('.venv/probe-<名前>')"`で行う。この方法をほかのパスに使わない
- 結果を残す必要がある検証は、提案資料または ADR の`Notes`に、手順と実際の出力を書く。
  ADR-074 の実装の後は、`sandbox/<名前>/`に独立のワークスペースを作り、仕様文書と結果をコミットする

## 文書の作法

- 表記は`docs/表記規則.md`、用語は`.spec/glossary/*.yaml`（閲覧用は`docs/glossary.md`）および`.spec/technical/TECH-001.md`に従う
- 提案資料を加えたら`docs/04.提案資料/README.md`の一覧へ行を足す。ADR（ADR-112 以降）は`.spec/decisions/ADR-<番号>.md`へ置き、`## Decision`配下に`- [DECISION]`と`- [RATIONALE]`の要約を添える（`x-derived-from`で`comparison`か`architecture`の NOTE を参照する場合は`- [REJECTED]`も添える）。承認した（`accepted`）ADR は`.spec/extensions/bitz-doc.yaml`の`decisions`章へ加える。起票（`proposed`）や状態変更などで ADR を追加・更新したら、`bitz-sdd doc build`で生成文書を更新する
- 既存の決定を変えるときは、新しい ADR で部分改訂する（ADR-033）。裁定済みの提案資料と ADR の本文は書き換えない
- 実行して確かめた事実と、文書やコードを読んで推測した内容を区別して書く

## サブエージェントへの委譲

司令塔（ユーザーが起動したモデル）は計画・タスク分解・仕様の解釈・検収・最終判断に徹し、
実作業はサブエージェントへ委譲する。委譲先は役割で選ぶ。モデルやツールの設定は各 CLI の専用定義に置く。
サブエージェントは委譲された作業を実行し、司令塔から指示された場合だけ再委譲する。

| 役割 | 委譲先 | 共通役割定義 |
|---|---|---|
| 仕様から適合 fixture を作る、期待値を改める | `fixture-author` | `agents/fixture-author.md` |
| fixture を通す Core の実装と修正、Core の単体試験 | `implementer` | `agents/implementer.md` |
| 試験の実行と結果の整理、索引の更新、機械的な置換などの定型作業 | `worker` | `agents/worker.md` |
| Step 完了・Gate 判定・「解消済み」主張の独立検分 | `reviewer` | `agents/reviewer.md` |

- ADR、仕様、提案資料の文言は司令塔が書く。仕様の解釈を含むためである
- fixture と Core の実装は、別のサブエージェントへ、別の指示で委譲する。`fixture-author`には Core のソースを
  読ませない。fixture が実装に合わせて作られるのを防ぐ（AGENTS.md の検証コマンドの節、ADR-049）
- 順序は、仕様の改訂（司令塔）→ fixture（`fixture-author`）→ fixture の検収と Gate A → 実装（`implementer`）→
  検収と Gate B とする。`implementer`へは、確定した fixture を渡す
- 1 ファイルの軽微な作業は委譲せず司令塔が行う（往復コストが節約分を上回る）
- 委譲時は目的・対象範囲・編集の可否・期待する成果物・報告形式・検証方法を指示に含める。使い捨ての検証の置き場の名前（`.venv/probe-<名前>/`）も指示する
- コードの動作か構造を変える作業を`implementer`へ委譲するときは、構造メモの3点（変えるモジュールの責務、純粋核と外殻の境界、規範文ごとの試験の層）と、
  リスク帯に応じて必要な証拠を指示に書く。基準の正本は、`quality-plan`スキルの`references/structure-and-tests.md`である（ADR-108）。
  Core の実装でも同じとする。基準を指示で渡すもので、`implementer`にスキルの手順を使わせることではない
- 各サブエージェントは作業開始前に本ファイルと対応する共通役割定義を読む
- 同じファイルを複数のエージェントに同時編集させない。並行する作業は担当範囲を分ける
- 検収は司令塔が行う。サブエージェントの報告を信用せず、fixture に現れない欠陥を probe・
  `PYTHONHASHSEED` の変更・実 Git repository での抜き取りで確かめる。抜き取りの置き場と後始末は、
  AGENTS.md の「使い捨ての検証」に従う
- 仕様解釈が必要な点はサブエージェントに決めさせず、司令塔がユーザーへ上げる
- サブエージェントの同時起動は最大6体とする。利用環境の上限がこれより低い場合は、その上限に従う

コードベースの広範な探索は、各 CLI の専用指示にある探索用エージェントへ委譲する。

### レビューの実施

レビューの要否、深さ、担当、渡し方、記録は[`agents/review-process.md`](agents/review-process.md)に従う。Core の作業と、PLAN で管理しない作業にも当てはまる。

- 統合する変更は、すべてレビューを受ける。例外は同書 §1 にあるものだけで、迷えば受ける
- レビューの後に対象を変えたら、指摘の直しでも、ほかの理由でも、変えた所のレビューを受ける。回数の上限はない。例外は同書 §3 にあるものだけである
- 同じ案件は同じ担当が続けてよい。別の案件には、必ず別の担当を使う
- 後に回すのは、利用者が選んだ場合だけとする。同書 §1 が後に回さないと決めたものは、選択肢にしない
- 依頼に、結論の見込みを書かない

## スキルの利用（試行中）

7つのスキル（`bitz-core`、`sdd-plan`、`sdd-implement`、`sdd-track`、`sdd-converge`、`quality-plan`、`quality-review`）を、
このリポジトリの作業で試している（PLAN-003。方針は`docs/04.提案資料/48_スキルのこのリポジトリへの反映.md`）。
試行の結果は評価の認定に数えない。

### 置き場と版

- スキルは`.agents/skills/`に、`quality-plan`と`quality-review`が参照するスキーマと例は`.agents/schemas/`と`.agents/examples/`に置く。
  `.claude/`と`.codex/`の下の`skills`、`schemas`、`examples`は、これらを指すシンボリックリンクである
- 内容は`.agents/skills-pin.json`に記録したコミットの`plugins/*/`に固定している。`.agents/`の下の複製を直接編集しない。
  直すのは正本の`plugins/*/`で、複製を新しいコミットへ更新するときは別の TASK とし、記録を改めて
  `tests/skills/test_repo_skills.py`で一致を確かめる。導入のコマンド（下の「実行体」）も同じ版へ改め、更新したコミットを提案48に記録する（提案48 §7）

### 使う範囲

- 使うのは、`.spec`の PLAN で管理する作業だけとする。次の4つは範囲の外で、スキルが選ばれてもその手順に従わない
  1. Core の fixture と実装
  2. Gate の認定
  3. 版のタグと公開
  4. スキルの評価と実操作の試行の実行
- 本ファイルが優先する。スキルの手順と本ファイルが食い違えば本ファイルに従い、食い違いと、範囲の外でスキルが選ばれた場面を提案48に記録する
- 範囲の中でも、本ファイルの役割の分担は変えない。ADR、仕様、提案資料の文言は司令塔が書き、`sdd-plan`は草案と検分の手順として使う。
  独立の検分は`reviewer`が行い、`quality-review`の記録には作業者と別の実行であることを書く
- `fixture-author`と`implementer`は、対象（Core か`bitz-sdd`か）を問わずスキルを使わない。範囲の中の fixture と実装の作業でも、
  `sdd-implement`は司令塔が委譲の前後の確認（`plan next`、`context`、TASK の境界の検査）にだけ使い、実装と試験は
  「サブエージェントへの委譲」の節の順序で委譲する。これは行動の原則で、機械では制限できない
- REQ の承認、TASK を`done`にすること、段階の通過（`plan pass`）は利用者が決める。エージェントは`plan pass`の`--by`を利用者の判断なしに付けない

### 呼ぶ時点

範囲の中の作業では、次の時点で呼ぶ。呼ぶとは、Skill ツールで起動するか、`SKILL.md`と、そこで求める参照文書を読み、その手順に従うことをいう。
同じ会話で読んだ後は、会話が要約されるまで読み直さなくてよい。同じコマンドを自分で実行しただけでは、呼んだことにしない。

| 時点 | スキル | 呼ぶ者 |
|---|---|---|
| REQ・PLAN・TASK の草案を書く前 | `sdd-plan` | 司令塔 |
| TASK の着手の時と、委譲した作業を受け取った時 | `sdd-implement`（確認だけ） | 司令塔 |
| Q2 以上の TASK の品質計画を作る時 | `quality-plan` | 司令塔 |
| TASK の独立のレビュー | `quality-review` | `reviewer`（本文を読む） |
| TASK を`done`にする前と、段階の通過の下見の時 | `sdd-converge` | 司令塔 |

- TASK の経過（JOURNAL）の`行ったこと`に、使ったスキルを書く。使わなければ理由を書く。草案の時は、最初の TASK の最初の記録に、
  段階の下見の時は、`plan pass`の結果の文かコミットの本文に書く
- 会話が要約された後は、次の作業の前に、この表を読み直す

### `github-pr`、`github-setup`、`github-issue`

`plugins/bitz-github/skills/`の3つのスキルは、上の7つと別に、このリポジトリの Git と GitHub の作業で試す（PLAN-015、PLAN-017、ADR-110、ADR-111）。
`.agents/skills/`には複製を置かず、正本の`SKILL.md`を読んで使う。

- `github-pr`は、作業ブランチの開始、コミット、プッシュ、PR、統合、片付けに使う。PLAN で管理しない作業でも使ってよい
- `github-setup`は、GitHub の設定と方針ファイルのチェックに使う。設定は変えない
- `github-issue`は、Issue の作成、受付と分類、返信、ラベルの付け外し、クローズに使う。PLAN で管理しない作業でも使ってよい。方針では書き込みがすべて`ask`なので、
  文面の全文を示して、利用者の承認を得る。ひな形は`.github/ISSUE_TEMPLATE/`にあり、スキルのひな形と一緒に直す
- Issue は必須にしない。内部の作業は TASK から直接始めてよい。Issue のクローズと TASK の完了は、互いの根拠にしない
- 版のタグと公開、Gate の認定、手動で起動するワークフローには使わない
- 本ファイルと、これらのスキルの手順が食い違えば、厳しい方に従う。`merge-check`と`cleanup-check`が人の承認か確認を求めれば、「Git操作の承認」で
  都度の確認を不要とした操作でも、確認を得る。`github-pr`で片付けるときは、`git cherry`の結果を`git branch -D`の根拠にしない
- 統合の方法は「コミット・PR 規約」による。コミットの ID を記録する PR と、push した後に`main`を取り込んだ PR は、`merge-check`が rebase をすすめてもマージコミットで統合する
- サブエージェントには、この3つのスキルを使わせない。プッシュ、PR、Issue への書き込み、統合、片付けは司令塔が行う

### 実行体

スキルは Core の`bitz`と`bitz-sdd`を呼ぶ。導入はリポジトリの外への書き込みなので、エージェントは実行せず、利用者が各自の環境で行う。
版は固定の記録に合わせる（REQ-006 AC-04。`tests/skills/test_repo_skills.py`が確かめる）。

```
uv tool install "git+https://github.com/BitzLabs/BitzSkills@v1.1.0#subdirectory=plugins/bitz-core"
uv tool install "git+https://github.com/BitzLabs/BitzSkills@bfb43a71541929a9260b03eb71831a993d3eb568#subdirectory=plugins/bitz-sdd"
```

- 導入の後、`bitz --version`が`bitz 1.1.0`を、`bitz-sdd --version`が`bitz-sdd 0.15.0`を示すことを確かめる
- `bitz`が`PATH`にないと、Core を呼ぶ`bitz-sdd`のコマンド（`lint`など）は`EXT-CORE-UNAVAILABLE`（終了コード3）で止まる
- 浅いクローンでは、`bitz-sdd plan pass`が`EXT-GIT-UNAVAILABLE`で止まる。固定したコミットが履歴の外にあれば、`tests/skills/test_repo_skills.py`も失敗する。
  `git fetch --unshallow`で履歴を取ってから実行する

### 評価の作業場所

スキルの評価と実操作の試行の作業場所は、このリポジトリの外に置く。出力先の下に作業場所を作る実行器では、出力先も外に置く。
リポジトリの外への書き込みには、ガードレールのとおり利用者の明示承認を得る。

PLAN-003 の P2 では、WSL 上の Claude Code、Codex、Antigravity のすべてで、リポジトリ内の通常の子ディレクトリから
親の7つのスキルが一覧に現れた。子ディレクトリ内で `git init` した作業場所では親のスキルは一覧に現れなかった。
確認した版と場所は [TASK-013 の経過の記録](.spec/journal/TASK-013.md) にある（提案48 §6）。

## 並行開発と worktree 運用

メインの作業ツリーは共有され、複数のエージェントやセッションが worktree で並行作業する前提で扱う。

### 置き場と命名

- 手動・エージェント（Codex / Antigravity 等）で作る worktree の置き場は、リポジトリ内の `.worktrees/<短い作業名>/` とする（`.gitignore` で Git 管理外とする）
- Claude Code の組み込み機能で作られる `.claude/worktrees/` はそのまま許容する
- `.venv/` には worktree を置かない（`.venv/` は Python 環境、使い捨て検証 `.venv/probe-<名前>/`、分岐カバレッジのデータ `.venv/coverage/` のみに使う）
- リポジトリの外には作らない（ガードレールに従う）

### 作成

- 1 worktree = 1 関心事（1 PR）とする
- 作業用ブランチを切る場合は、最新の `origin/main` から明示的に作る:
  `git fetch origin && git worktree add -b <branch> .worktrees/<作業名> origin/main`
- メインの作業ツリーで直接ブランチを切る場合も、`origin/main` から明示的に切る:
  `git checkout -b <name> origin/main`
- 読み取り・一時確認のみでブランチ不要な場合は `--detach` で作り、用途が終わったら必ず解除する:
  `git worktree add --detach .worktrees/<確認名> <ref>`

### 作業中のルール

- 他のセッション・エージェントが使っている worktree には触らない（編集・ブランチ切替・削除をしない）
- `git add -A` と広いパス指定を使わない。自分が触れたファイルだけを個別に指定する
- コミット直前に `git diff --cached --name-only` を確認し、関心事以外のファイルを除く
- 成果物へ記録する事実（件数・hash 等）は、作業ツリーではなく確定した ref か clean な状態で測る

### 終了と後片付け

PR の統合または一時確認が終わったら、作成した側が後片付けを行う。

1. 対象 worktree に未コミット変更・未 push コミットが残っていないことを確認する（`git -C <path> status`）
2. `git worktree remove <path>` で解除する（ディレクトリを直接削除しない）
3. `origin/main` に統合済みのローカルブランチを削除する
   - 通常マージ済み: `git branch -d <branch>`
   - rebase merge 済み（`git cherry origin/main <branch>` で未統合 `+` が 0 件を確認後）: `git branch -D <branch>`
4. 未コミット変更が残っている worktree の強制解除（`--force`）や、未統合コミットがあるブランチの削除は、ユーザーの明示確認なしに行わない

## コミット・PR 規約

- **コミットタイトル**: `<type>: <説明>`。type は `feat` / `fix` / `spec` / `test` / `docs` / `chore`
  （`spec` は規範文書・ADR の変更）。説明は日本語で、何をするかを文で書く
- **fixture の変更と Core の実装は別コミットにする**
- **PR の統合は rebase merge**。squash merge は上の規則を崩すため使わない。
  ただし、他のブランチの作業を取り込んだ長いブランチなど、push済みの履歴を書き換えずに rebase できない PR は、
  マージコミットで統合してよい
- **push した後に`main`を取り込んだ PR は、マージコミットで統合する**。取り込みは`git merge origin/main`で行い、rebase しない
  （push済みの履歴の書換えになる）。取り込みのマージコミットを含む PR を rebase merge すると、取り込みで解決した競合が
  もう一度起きるおそれがあるためである。取り込んだ後は、検証コマンドを実行し直す（提案49 §7.4）
- **コミットの ID を成果物へ記録する PR はマージコミットで統合する**。性能のベースラインのように、記録したコミットが
  `main`の祖先であることを検査が求める成果物は、rebase merge でコミットの ID が変わると検査が通らなくなる
  （2026-12-07、利用者の決定。PR #459）
- **1 PR = 1 関心事**。PR 本文には目的・変更点・検証結果（上記コマンドの実出力）を含める
- **範囲の外の変更を示す**。PR を作る前と、統合の承認を求める前に、「検証コマンド」の`bitz-sdd scope`を実行する。導入済みの`bitz-sdd`は固定した版で`scope`がないので、このリポジトリのものを使う。TASK のない PR でも実行する
  - 範囲の外のファイルがあれば、PR の本文に、ファイルと理由を書く。TASK の作業なら、`changes`を見直すか、別の PR に分けるかを先に考える。
    TASK の作業を1つも含まない PR では、「TASK なし」と、変えた理由を1文書けばよく、ファイルを並べなくてよい（CI の要約に出る）
  - 終了コードが0でも1でも、範囲の中のファイルが、この PR の作業の TASK のものか、`changes`に加えた項目が妥当かを見る。並行する別の TASK の範囲に偶然入った変更は、範囲の外にならないので、
    範囲の外のファイルと同じに扱い、PR の本文に書く。TASK の作業では、TASK の ID を付けて実行すると、その TASK だけと比べられる
  - 比較の結果が出なかった場合（終了コード3と4、結果のない終了コード1、CI のジョブ`task-scope`の失敗）は、範囲の外がないとは扱わず、理由を直してから、もう一度実行する。
    この PR では直せない場合（基準版の文書が読めず、それを直す PR など。`plugins/bitz-sdd/spec/14_scope.md` §7）は、比べられなかったことと理由、`git diff --name-only --no-renames <基準版>`のファイルを PR の本文に書き、統合の承認を求める時に利用者に示す
  - フォークの PR では、手元で実行せず、CI の要約と PR の差分を見る。要約は、その PR のコードが書いたものなので、いつも差分のファイルの一覧と照らす。範囲の外のファイルは、統合の承認を求める時に利用者に示す
