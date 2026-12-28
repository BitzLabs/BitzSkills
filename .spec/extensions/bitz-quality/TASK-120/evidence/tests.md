# TASK-120 の試験の記録

対象のコミット: `78eb0774ca2c30d35a69dcd74a44817e08e85101`（2026-12-28）。司令塔が手元で実行した。担当の報告を写したものではない。

## tools-tests、route-tests、audit-paths、link-tests

`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py <ファイル>` を、1ファイルずつ、6つまで並行で実行した。14ファイル、328件が通過した。

```text
終了 0 test_agent_rules.py Ran 9 tests in 0.016s OK 
終了 0 test_arch_check.py Ran 40 tests in 3.418s OK 
終了 0 test_branch_coverage_check.py Ran 48 tests in 6.353s OK 
終了 0 test_changed_lines.py Ran 41 tests in 0.491s OK 
終了 0 test_ci_changes.py Ran 39 tests in 4.081s OK 
終了 0 test_repo_wiring.py Ran 46 tests in 6.079s OK 
終了 0 test_scope_report.py Ran 24 tests in 4.302s OK 
終了 0 test_self_adr_baseline_spec.py Ran 5 tests in 42.296s OK 
終了 0 test_self_doc_spec.py Ran 3 tests in 18.325s OK 
終了 0 test_self_glossary_spec.py Ran 5 tests in 39.193s OK 
終了 0 test_self_spec_links_spec.py Ran 10 tests in 0.093s OK 
終了 0 test_self_tech_baseline_spec.py Ran 5 tests in 25.211s OK 
終了 0 test_skills_release_check.py Ran 19 tests in 1.377s OK 
終了 0 test_unit_runner.py Ran 34 tests in 14.221s OK 
```

## 直す前の判定での失敗（route-tests、audit-paths）

使い捨ての複製で、`ci_changes.py` だけを `6bbb5b7d9` の版に戻して `test_ci_changes.py` を実行した。

```text
Ran 39 tests in 4.167s
FAILED (failures=67)
終了 1
失敗した試験（subTest の数）:
      5 FAIL: test_audit_tools_do_not_read_light_route_paths
     10 FAIL: test_classify_change_entries_with_technical_or_decisions_runs_full_for_every_status
      8 FAIL: test_classify_changes_with_technical_or_decisions_runs_full
     16 FAIL: test_is_spec_only_path_rejects_technical_and_decisions
     15 FAIL: test_light_route_path_added_to_a_tool_is_reported
      1 FAIL: test_light_route_paths_judges_files_and_directories
     12 FAIL: test_pr_merge_technical_or_decisions_change_triggers_full_run
```

## 監査の件数との比較（link-tests）

```text
監査（validate_conformance.py --check links）: 終了 0、795 件、違反 0
自己適用の試験の確認:
.spec/technical 28 文書 318 件、違反 0
.spec/decisions 108 文書 477 件、違反 0
```

318件と477件の合計は795件で、監査と同じである。

## CI の構成（tools-tests）

`6bbb5b7d9` と比べて、`ci.yml` の変更は注釈の2行だけで、注釈の行を除いた中身は同じだった。
