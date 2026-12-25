種類: 実装
回: 1。担当: 新しい
作業場所: .worktrees/prop50-w4、ブランチ spec/prop50-w4-quality-helper、PR なし
対象のコミット: 1cd50460117a61cf4bf7981917fa4c73572d950e。基準: 2ed074c1fb590e1645b7f4f58b283c8dae763a36
起点: REQ-028、PLAN-019、TASK-060。品質の帯: Q2（TASK-060 の x-risk による）
品質計画: .spec/extensions/bitz-quality/TASK-060/plan.json。実装の担当の実行 ID: 77bf78a7-e4ea-4ef9-a460-ec27e49a28c8
証拠:
- 必須: requirements、unit-tests、integration-tests、existing-contracts、arch-and-branch、live-check、verify-record、diff-review、quality-plan
- 取得済み:
  - requirements: .spec/requirements/REQ-028.md
  - unit-tests / integration-tests / existing-contracts: .spec/extensions/bitz-quality/TASK-060/test-results.md
  - arch-and-branch: .spec/extensions/bitz-quality/TASK-060/arch-and-branch.md
  - live-check: .spec/extensions/bitz-quality/TASK-060/live-check.md
  - verify-record: .spec/extensions/bitz-sdd/TASK-060/observations/verify-aaf019f5133f3ec3dbbc967e50a43d743128d734.json
  - quality-plan: .spec/extensions/bitz-quality/TASK-060/plan.json
- 不足: diff-review（本レビューの成果物）
変えたもの:
- plugins/bitz-quality/scripts/quality_core.py: plan.json・review.json ひな形構築、Core 観測契約検査、証拠リスト同期、安全な相対パス字句判定を担う純粋核（標準ライブラリのみ・I/O なし）
- plugins/bitz-quality/scripts/quality_doc.py: 4 サブコマンド（init-plan / init-review / add-core / update-evidence）、lstat symlink 拒否、SHA-256 算出、原子的書き込み、validate_quality.py 連携を担う外殻 CLI
- plugins/bitz-quality/README.md: quality_doc.py の使い方セクションを追記
- tests/skills/test_quality_doc_core.py: quality_core.py の unit 層単体試験（15 件）
- tests/skills/test_quality_doc_cli.py: quality_doc.py の integration 層結合試験（8 件）
- .spec/requirements/REQ-028.md: フロントマター tests に上記 2 試験（command: skills、AC-01〜AC-08）を登録
- .spec/extensions/bitz-quality/TASK-060/*、.spec/extensions/bitz-sdd/TASK-060/*、.spec/journal/TASK-060.md、docs/*: 品質計画・証拠・verify 記録・経過記録・生成文書

評価してほしい解釈:
- update-evidence で review.json の subjectCommit が null のときに --commit <40hex> が渡された場合、review.json の subjectCommit にも同じコミットを設定する挙動（既に別コミットがあれば不一致エラー）が AC-04・AC-06・AC-07 と整合しているか
- add-core の --argv でハイフン始まりの引数（--format json 等）を壊さず取り込む前処理に曖昧さや抜けがないか
- AC-07 の decision・planningStatus 自動非変更と validate_quality.py 検査結果の返却、およびそれ以外の違反（スキーマ・Core 契約・証拠整合）を保存前に拒否する境界が正しく守られているか
- REQ-028:AC-08 の検証を test_quality_doc_cli.py の既存 validator/examples 非破壊テスト＋tests/skills 全件の test_quality_contracts.py で担保する構成が妥当か

分かっている限界:
- PR 作成前のため GitHub Actions の CI 実行ログは未取得（PR 作成後に確認する）
- plugins/bitz-quality/scripts/ は tests/tools/arch-config.json の対象外のため、依存の向き・循環は直接読取り（AST）で確認している
- ネットワーク遮断環境では uv run に UV_OFFLINE=1 を付けて実行する

特に疑ってほしい所:
- update-evidence の安全な相対パス検査（ワークスペース外への脱出、途中ディレクトリのシンボリックリンク、末尾の壊れたシンボリックリンク、スキーム、NUL、空パス、相対パス正規化）にすり抜けがないか
- エラー発生時（AC-05・AC-06）に対象ファイルが 1 バイトも変わらないか
- add-core の --exit-code 4（非 JSON 入力・stderr 必須）、--exit-code 5（verify-plan / verify-selected の supplemental）、--replace（0 件追加・1 件置換・2 件以上エラー）、role=current_gate の subjectCommit 一致検査に抜けがないか
- update-evidence の notRerun 同期で evidenceAvailable: true の要素を誤って消さないか
- validate_quality.py・schemas/*.json・examples/*.json に意図しない変更が入っていないか（AC-08）
- TASK-060 の JOURNAL に必要なスキル使用記録（sdd-plan・sdd-converge・sdd-implement・quality-plan）が揃っているか

選んだ見方: 自分で再現する、壊して確かめる、悪い読み方を探す、記録を事実と突き合わせる
前の回の所見と処置: なし（実装レビュー 1 回目）

実行する検査:
- cd .worktrees/prop50-w4 && UV_OFFLINE=1 uv run --project plugins/bitz-core python tests/tools/unit_runner.py tests/skills/test_quality_doc_core.py
- cd .worktrees/prop50-w4 && UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest tests/skills/test_quality_doc_core.py tests/skills/test_quality_doc_cli.py tests/skills/test_quality_contracts.py
- cd .worktrees/prop50-w4 && UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check TASK-060 --format json
- cd .worktrees/prop50-w4 && UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check --full --base 2ed074c1fb590e1645b7f4f58b283c8dae763a36 --format json
- cd .worktrees/prop50-w4 && UV_OFFLINE=1 BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd lint --base 2ed074c1fb590e1645b7f4f58b283c8dae763a36 --format json
- cd .worktrees/prop50-w4 && UV_OFFLINE=1 BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd doc build --check --format json
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-w4-impl-rev1/
成果物:
- .venv/probe-review-w4-impl/diff-review-1.md
- .venv/probe-review-w4-impl/review-1.json
