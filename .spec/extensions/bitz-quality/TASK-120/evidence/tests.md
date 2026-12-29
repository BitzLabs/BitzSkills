# TASK-120 の試験の記録

対象のコミット: `13df0ed0f637efa08eab2a816a7bf3f010444508`（2026-12-28。第1回のレビューの直しの後に採り直した）。司令塔が手元で実行した。担当の報告を写したものではない。

## tools-tests、route-tests、audit-paths、link-tests

`uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py <ファイル>` を、1ファイルずつ、6つまで並行で実行した。14ファイル、329件が通過した。

```text
終了 0 test_agent_rules.py Ran 9 tests in 0.017s OK 
終了 0 test_arch_check.py Ran 40 tests in 3.605s OK 
終了 0 test_branch_coverage_check.py Ran 48 tests in 6.920s OK 
終了 0 test_changed_lines.py Ran 41 tests in 0.493s OK 
終了 0 test_ci_changes.py Ran 39 tests in 4.443s OK 
終了 0 test_repo_wiring.py Ran 46 tests in 6.410s OK 
終了 0 test_scope_report.py Ran 24 tests in 4.895s OK 
終了 0 test_self_adr_baseline_spec.py Ran 5 tests in 43.234s OK 
終了 0 test_self_doc_spec.py Ran 3 tests in 18.816s OK 
終了 0 test_self_glossary_spec.py Ran 5 tests in 39.188s OK 
終了 0 test_self_spec_links_spec.py Ran 11 tests in 0.115s OK 
終了 0 test_self_tech_baseline_spec.py Ran 5 tests in 25.548s OK 
終了 0 test_skills_release_check.py Ran 19 tests in 1.367s OK 
終了 0 test_unit_runner.py Ran 34 tests in 14.218s OK
```

## 直す前の判定での失敗（route-tests、audit-paths）

使い捨ての複製で、`ci_changes.py` だけを `6bbb5b7d9` の版に戻して `test_ci_changes.py` を実行した。この結果は `78eb0774c` で採った。その後、この2つのファイルは変えていない。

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
