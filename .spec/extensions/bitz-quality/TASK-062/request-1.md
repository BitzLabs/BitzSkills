種類: 実装
回: 1。担当: 新しい
作業場所: .worktrees/prop50-w6、ブランチ feat/prop50-w6-lint-diff-warnings、PR なし
対象のコミット: 42eed206ed805631aeb90240a07f1204872bdf38。基準: 4932882d3188451a5ac712b6c310f501128b4b22
起点: REQ-029、PLAN-020、TASK-062。品質の帯: Q2（TASK-062 の x-risk による）
品質計画: .spec/extensions/bitz-quality/TASK-062/plan.json。実装の担当の実行 ID: 08bf897d-e90e-470a-ab53-ca1577a35815
証拠:
- 必須: requirements、unit-tests、integration-tests、conformance、arch、branch-coverage、live-check、verify-record、diff-review、quality-plan
- 取得済み:
  - requirements: .spec/requirements/REQ-029.md
  - unit-tests / integration-tests: .spec/extensions/bitz-quality/TASK-062/test-results.md
  - conformance: .spec/extensions/bitz-quality/TASK-062/conformance.md
  - arch: .spec/extensions/bitz-quality/TASK-062/arch.md
  - branch-coverage: .spec/extensions/bitz-quality/TASK-062/branch-coverage.md
  - live-check: .spec/extensions/bitz-quality/TASK-062/live-check.md
  - verify-record: .spec/extensions/bitz-sdd/TASK-062/observations/verify-50de25adf74e9a146c1613eb8c3986f1b2074bd5.json
  - quality-plan: .spec/extensions/bitz-quality/TASK-062/plan.json
- 不足: diff-review（本レビューの成果物）
変えたもの:
- plugins/bitz-sdd/src/bitz_sdd/lint_diff.py: 差分警告絞り込み純粋核（対象警告 11 種分類、構造キー算出、2 段階相殺）
- plugins/bitz-sdd/src/bitz_sdd/{basever,config,coredocs,notes,plans,journal,msplan_rules,glossary_rules,lint,cli,__init__}.py: BaseSnapshot.glossary 追加、基準版スナップショットからの文書内容系 11 種警告算出（bitz index 非呼出・フロントマターベース superseded 算出）、--only-new-warnings オプション解析、版 0.17.0 更新
- plugins/bitz-sdd/{pyproject.toml,plugin.json,core-compatibility.json,uv.lock,README.md}: 版 0.17.0 更新と --only-new-warnings の使い方追記
- tests/unit/bitz-sdd/test_lint_diff.py、tests/bitz-sdd/test_lint_diff.py、tests/bitz-sdd/{test_cli,test_schema_constants}.py: 単体・結合試験追加と版追従
- tests/tools/arch-config.json: bitz_sdd.pureCore に bitz_sdd.lint_diff 追加
- .spec/requirements/REQ-029.md: フロントマター tests に新規試験 2 件を登録（本文・AC 未変更）
- .spec/extensions/bitz-quality/TASK-062/*、.spec/extensions/bitz-sdd/TASK-06{1,2}/*、.spec/journal/TASK-062.md、docs/*: 品質計画・証拠・verify 記録・経過記録・生成文書

評価してほしい解釈:
- 基準版スナップショットから文書内容系 11 種の既存在警告を算出する処理が、15_lint_diff.md §3〜§5（特に bitz index 非呼出・フロントマターベース superseded 算出・現行 EXT-CORE-CHECK-FAILED 時の Core 非読込み・GLOSSARY-FORBID-TERM の (termId, matchedWord) 辞書順最小選択）を過不足なく満たしているか
- --only-new-warnings 未指定時の既存 lint 挙動・既存スキーマ（lint-result.schema.json）に意図しない変化がないか
- ArchCheck 警告 4 件（既存関数 basever.load_base / cli.run / GlossaryRules.__init__ の既存在超過）を据え置き、新規純粋核 lint_diff.py を警告 0・分岐カバレッジ 100.00% とした判断の妥当性

分かっている限界:
- PR 作成前のため GitHub Actions の CI 実行ログは未取得（PR 作成後に確認する）
- ネットワーク遮断環境では uv run に UV_OFFLINE=1 を付けて実行する

特に疑ってほしい所:
- 基準版側で GLOSSARY-FORBID-TERM の 1 行複数一致時に (termId, matchedWord) の辞書順最小が正しく選ばれ、PYTHONHASHSEED 非依存で現行側と正確に相殺されるか
- 常に残す警告（path is None、基準版固有 3 種、FS 構造依存 8 種）および error / info がいかなる場合も消えないか
- EXT-BASE-UNAVAILABLE 時および空の基準版（Git リポジトリ外・コミット 0 件）のフォールバックが 15_lint_diff.md §2 どおり動くか
- ワークスペースのファイル・Git の参照・インデックスを変更しないか（AC-06）
- TASK-062 の JOURNAL に必要なスキル使用記録（sdd-implement・quality-plan）が揃っているか

選んだ見方: 自分で再現する、壊して確かめる、悪い読み方を探す、前の版と比べる、記録を事実と突き合わせる
前の回の所見と処置: なし（実装レビュー 1 回目）

実行する検査:
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-sdd python tests/tools/unit_runner.py tests/unit/bitz-sdd/test_*.py
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 4932882d3188451a5ac712b6c310f501128b4b22 --config tests/tools/arch-config.json
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check TASK-062 --format json
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 uv run --project plugins/bitz-core bitz check --full --base 4932882d3188451a5ac712b6c310f501128b4b22 --format json
- cd .worktrees/prop50-w6 && UV_OFFLINE=1 BITZ_SDD_CORE="$PWD/plugins/bitz-core/.venv/bin/bitz" uv run --project plugins/bitz-sdd bitz-sdd doc build --check --format json
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-w6-t062-rev1/
成果物:
- .venv/probe-review-w6-t062/diff-review-1.md
- .venv/probe-review-w6-t062/review-1.json
