# 検証コマンドと CI

[共通ルール](../AGENTS.md#検証義務)に従い、対象に応じて以下の検査を行う。コマンドはリポジトリのルートから実行する。
手動ワークフローの起動など、事前承認が必要な操作は[ガードレール](../AGENTS.md#ガードレール)に従う。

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
| 文書の空き番号 | `git fetch origin '+refs/heads/*:refs/remotes/origin/*' && uv run --project plugins/bitz-sdd bitz-sdd ids next <種別>`（ほかのブランチとワークツリーも見る。`--count N` で続きの番号も示す。番号は予約しない） |
| 文書の番号の重なり | `git fetch origin '+refs/heads/*:refs/remotes/origin/*' && uv run --project plugins/bitz-sdd bitz-sdd ids check --base origin/main`（重なりがあれば終了コード1、確かめられなければ3。時点と直し方は[文書の番号の手順](document-ids.md)） |
| quality の fixture の静的監査 | `uv run fixtures/quality/validate_fixtures.py` |
| スキルの単体試験 | `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'` |

- CI（`.github/workflows/ci.yml`）は PR と main への push で監査・単体試験・適合試験を、
  main への push・週次・手動で Gate A / Gate B 認定を実行する。適合試験は5分割し（ADR-088）、main等では独立2組の
  全件結果とParser出力を集約してGate Bを判定する（ADR-056）。適合試験の分割と集約は、digestで固定した
  CI用のコンテナで実行する（ADR-069）。ただし、`.spec/bitz.yaml`・`.spec/technical/`・`.spec/decisions/` を除く `.spec/` 配下および
  `doc build` 管理対象パス 9 種（`docs/.bitz-doc-manifest.json`・`docs/README.md`・`docs/glossary.md`・
  `docs/traceability.md`・`docs/roadmap.md`・`docs/review-dashboard.md`・`docs/book/*.md`・`docs/specs/*.md`・
  `docs/archive/*.md`）のみを変更する PR では、重い試験・監査を省略し、リポジトリ自身に対する自己適用 3 検査
  （`bitz check --full`・`bitz-sdd lint`・`bitz-sdd doc build --check`）と自己適用の試験
  （`tests/tools/test_self_*_spec.py`）の軽量整合検査（`spec-check`）を
  実行する（ADR-107・ADR-109・ADR-112・ADR-119）。`.spec/technical/` と `.spec/decisions/` は、適合 fixture の監査と、
  軽量整合検査で動かない試験が読むので、1 件でも変えれば通常経路になる。2つの置き場の文書（決定記録は `accepted` のもの）が
  張るリンクは、先の文書だけを変えた PR でも切れるので、自己適用の試験でも確かめる（REQ-015）。
  通常経路（`core-unit`）でも、`ArchCheck と BranchCoverageCheck` の前に同じ自己適用 3 検査を実行する（ADR-109・REQ-015）。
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
- `fixtures/core/conformance/diagnostic-coverage.json`は、診断レジストリ（TECH-012）の構造化表との1対1の網羅と根拠文書の実在を検査する（ADR-094）。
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
- `tests/skills/`のうち、計画の見本の試験は、公開 CLI で構文、状態、境界を確かめる。接続の試験は、合成したワークスペースの中の Python の試験も実行し、静的な検査と実際の試験、context と差分、人手のレビューの不足を区別する。
  品質の記録の試験は、偽の`ready`、証拠の不足、成り立たない独立性、重大事項の相殺を拒むことを確かめる。どれも、モデルの行動や製品の要求を認定するものではない

## 使い捨ての検証

fixture に現れない挙動を、実際の Git リポジトリで確かめるときと、一時ファイルを置くときの手順。置き場の決まりは[共通ルール](../AGENTS.md#使い捨ての検証)にある。

- 検証用のリポジトリの中でも、`git add -A`を使わず、パスを指定する
- 試験の出力の控えや作業用のスクリプトなどの一時ファイルも、同じ置き場に置く。
  試験と fixture の道具が自分で作り、終わると消す一時ディレクトリ（`tempfile` など）は除く
- 終わったら、自分が作った`.venv/probe-<名前>/`だけを削除する。削除は
  `python3 -c "import shutil; shutil.rmtree('.venv/probe-<名前>')"`で行う。この方法をほかのパスに使わない
- 結果を残す必要がある検証は、提案資料または ADR の`Notes`に、手順と実際の出力を書く。
  ADR-074 の実装の後は、`sandbox/<名前>/`に独立のワークスペースを作り、仕様文書と結果をコミットする
