#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema==4.23.0", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""適合fixtureの読取り専用の監査。証拠の欠落を合格として数えない。"""
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

from jsonschema import Draft202012Validator, ValidationError
sys.dont_write_bytecode = True
from conformance import parser_expectations
from conformance.schemas import CONTRACT as CONTRACT_SCHEMAS, schema_path
from conformance.diagnostic_coverage import validate as validate_diagnostic_coverage
from conformance.target_vectors import validate as validate_target_vectors
from conformance.step_assignment import validate as validate_step_assignment
from conformance.initial_fixtures import validate as validate_initial_fixtures
from conformance.ears_fixtures import validate as validate_ears_fixtures
from conformance.document_fixtures import validate as validate_document_fixtures
from conformance.trace_fixtures import validate as validate_trace_fixtures
from conformance.graph_fixtures import validate as validate_graph_fixtures
from conformance.git_fixtures import validate as validate_git_fixtures
from conformance.task_fixtures import validate as validate_task_fixtures
from conformance.selection_fixtures import validate as validate_selection_fixtures
from conformance.git_environment_fixtures import validate as validate_git_environment_fixtures
from conformance.context_failure_fixtures import validate as validate_context_failure_fixtures
from conformance.context_config_fixtures import validate as validate_context_config_fixtures
from conformance.digest_fixtures import validate as validate_digest_fixtures
from conformance.digest_command_fixtures import validate as validate_digest_command_fixtures
from conformance.context_limit_fixtures import validate as validate_context_limit_fixtures
from conformance.context_coverage_fixtures import validate as validate_context_coverage_fixtures
from conformance.projection_limit_fixtures import validate as validate_projection_limit_fixtures
from conformance.verify_fixtures import validate as validate_verify_fixtures
from conformance.verify_binding_fixtures import validate as validate_verify_binding_fixtures
from conformance.verify_process_fixtures import validate as validate_verify_process_fixtures
from conformance.verify_output_fixtures import validate as validate_verify_output_fixtures
from conformance.verify_document_fixtures import validate as validate_verify_document_fixtures
from conformance.verify_task_root_fixtures import validate as validate_verify_task_root_fixtures
from conformance.verify_task_tech_fixtures import validate as validate_verify_task_tech_fixtures
from conformance.report_absent_fixtures import validate as validate_report_absent_fixtures
from conformance.cli_error_fixtures import validate as validate_cli_error_fixtures
from conformance.report_write_fixtures import validate as validate_report_write_fixtures
from conformance.text_fixtures import validate as validate_text_fixtures
from conformance.frontmatter_fixtures import validate as validate_frontmatter_fixtures
from conformance.frontmatter_boundary_fixtures import validate as validate_frontmatter_boundaries
from conformance.side_effect_fixtures import validate as validate_side_effect_fixtures
from conformance.verify_argv_fixtures import validate as validate_verify_argv_fixtures
from conformance.verify_stream_fixtures import validate as validate_verify_stream_fixtures
from conformance.verify_argv_limit_fixtures import validate as validate_verify_argv_limit_fixtures
from conformance.input_limit_fixtures import validate as validate_input_limit_fixtures
from conformance.registry_closure_fixtures import validate as validate_registry_closure_fixtures
from conformance.scanner_fixtures import validate as validate_scanner_fixtures
from conformance.presentation_fixtures import validate as validate_presentation_fixtures
from conformance.target_root_fixtures import validate as validate_target_root_fixtures
from conformance.expansion_fixtures import validate as validate_expansion_fixtures
from conformance.ordering_fixtures import validate as validate_ordering_fixtures
from conformance.environment_fixtures import validate as validate_environment_fixtures
from conformance.multi_digest_fixtures import validate as validate_multi_digest_fixtures
from conformance.multi_identity_fixtures import validate as validate_multi_identity_fixtures
from conformance.multi_catalog_fixtures import validate as validate_multi_catalog_fixtures
from conformance.multi_doctor_fixtures import validate as validate_multi_doctor_fixtures
from conformance.multi_ownership_fixtures import validate as validate_multi_ownership_fixtures
from conformance.multi_member_fixtures import validate as validate_multi_member_fixtures
from conformance.multi_verify_fixtures import validate as validate_multi_verify_fixtures
from conformance.multi_report_fixtures import validate as validate_multi_report_fixtures
from conformance.multi_compat_fixtures import validate as validate_multi_compat_fixtures
from conformance.multi_limit_fixtures import validate as validate_multi_limit_fixtures
from conformance.multi_single_verify_limit_fixtures import validate as validate_multi_single_verify_limit_fixtures
from conformance.multi_relation_type_fixtures import validate as validate_multi_relation_type_fixtures
from conformance.multi_check_fixtures import validate as validate_multi_check_fixtures
from conformance.repo_root_fixtures import validate as validate_repo_root_fixtures
from conformance.multi_workspace_option_fixtures import validate as validate_multi_workspace_option_fixtures
from conformance.multi_active_workspace_fixtures import validate as validate_multi_active_workspace_fixtures
from conformance.multi_single_precheck_fixtures import validate as validate_multi_single_precheck_fixtures
from conformance.multi_exclude_fixtures import validate as validate_multi_exclude_fixtures
from conformance.multi_closure_alias_fixtures import validate as validate_multi_closure_alias_fixtures
from conformance.multi_binding_missing_fixtures import validate as validate_multi_binding_missing_fixtures
from conformance.multi_doctor_git_fixtures import validate as validate_multi_doctor_git_fixtures
from conformance.doctor_plugin_fixtures import validate as validate_doctor_plugin_fixtures
from conformance.verify_stop_revision_fixtures import validate as validate_verify_stop_revision_fixtures
from conformance.context_stop_revision_fixtures import validate as validate_context_stop_revision_fixtures
from conformance.multi_context_order_fixtures import validate as validate_multi_context_order_fixtures
from conformance.multi_verify_order_fixtures import validate as validate_multi_verify_order_fixtures
from conformance.multi_early_report_fixtures import validate as validate_multi_early_report_fixtures
from conformance.multi_workspace_id_fixtures import validate as validate_multi_workspace_id_fixtures
from conformance.multi_self_qualified_covers_fixtures import validate as validate_multi_self_qualified_covers_fixtures
from conformance.multi_qualified_summary_fixtures import validate as validate_multi_qualified_summary_fixtures
from conformance.multi_null_declaration_fixtures import validate as validate_multi_null_declaration_fixtures
from conformance.multi_null_base_fixtures import validate as validate_multi_null_base_fixtures
from conformance.multi_unreadable_config_fixtures import validate as validate_multi_unreadable_config_fixtures
from conformance.multi_cross_cycle_fixtures import validate as validate_multi_cross_cycle_fixtures
from conformance.command_cwd_fixtures import validate as validate_command_cwd_fixtures
from conformance.multi_command_cwd_fixtures import validate as validate_multi_command_cwd_fixtures
from conformance.multi_binding_order_fixtures import validate as validate_multi_binding_order_fixtures
from conformance.multi_config_warning_fixtures import validate as validate_multi_config_warning_fixtures
from conformance.related_advisory_fixtures import validate as validate_related_advisory_fixtures
from conformance.multi_related_advisory_fixtures import validate as validate_multi_related_advisory_fixtures
from conformance.document_refines_fixtures import validate as validate_document_refines_fixtures
from conformance.multi_document_refines_fixtures import validate as validate_multi_document_refines_fixtures
from conformance.multi_check_qualified_summary_fixtures import validate as validate_multi_check_qualified_summary_fixtures
from conformance.multi_member_config_source_fixtures import validate as validate_multi_member_config_source_fixtures
from conformance.workspace_selection_fixtures import validate as validate_workspace_selection_fixtures
from conformance.multi_doctor_git_catalog_fixtures import validate as validate_multi_doctor_git_catalog_fixtures
from conformance.frontmatter_glob_fixtures import validate as validate_frontmatter_glob_fixtures
from conformance.path_lexical_fixtures import validate as validate_path_lexical_fixtures
from conformance.multi_closure_origin_fixtures import validate as validate_multi_closure_origin_fixtures
from conformance.real_path_ownership_fixtures import validate as validate_real_path_ownership_fixtures
from conformance.verify_test_check_fixtures import validate as validate_verify_test_check_fixtures
from conformance.multi_all_workspaces_output_fixtures import validate as validate_multi_all_workspaces_output_fixtures
from conformance.verify_closure_limit_fixtures import validate as validate_verify_closure_limit_fixtures
from conformance.duplicate_closure_fixtures import validate as validate_duplicate_closure_fixtures
from conformance.closure_reachability_fixtures import validate as validate_closure_reachability_fixtures
from conformance.strict_path_fixtures import validate as validate_strict_path_fixtures
from conformance.limits_single_fixtures import validate as validate_limits_single_fixtures
from conformance.limits_multi_fixtures import validate as validate_limits_multi_fixtures
from conformance.help_version_fixtures import validate as validate_help_version_fixtures
from conformance.nested_workspace_fixtures import validate as validate_nested_workspace_fixtures
from conformance.approved_history_fixtures import validate as validate_approved_history_fixtures
from conformance.change_set_fixtures import validate as validate_change_set_fixtures
from conformance.object_format_fixtures import validate as validate_object_format_fixtures
from conformance.git_read_fixtures import validate as validate_git_read_fixtures
from conformance.multi_direction_fixtures import validate as validate_multi_direction_fixtures

ROOT = Path(__file__).resolve().parents[1]
DETAIL = ROOT / "docs/03.詳細設計"
COMMON = DETAIL / "00_共通契約"
FIXTURES = ROOT / "fixtures/conformance"


def blocks(path, language):
    return re.findall(r"^```" + language + r"\s*\n(.*?)^```\s*$", path.read_text(), re.M | re.S)


def slug(heading):
    heading = heading.replace("`", "").lower()
    return "".join(c for c in heading if not unicodedata.category(c).startswith("P") or c in "-_").replace(" ", "-")


def links():
    paths = list(DETAIL.rglob("*.md"))
    paths += list((ROOT / "docs/02.設計書").glob("*.md"))
    paths += [p for p in (ROOT / "docs/02.設計書/10_決定記録").glob("*.md") if re.search(r"^status: accepted\s*$", p.read_text(), re.M | re.I)]
    errors = []
    checked = 0
    for path in sorted(set(paths)):
        for link in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", path.read_text()):
            if re.match(r"[a-z]+://", link):
                continue
            target, _, anchor = unquote(link.strip("<>")).partition("#")
            destination = (path.parent / target).resolve() if target else path
            checked += 1
            if not destination.exists():
                errors.append(f"{path.relative_to(ROOT)}: リンク先がありません {link}")
            elif anchor and destination.suffix == ".md":
                headings = re.findall(r"^#{1,6}\s+(.+)$", destination.read_text(), re.M)
                if anchor not in {slug(h) for h in headings}:
                    errors.append(f"{path.relative_to(ROOT)}: アンカーがありません {link}")
    return {"checked": checked, "errors": errors}


def public_json():
    schema = json.loads(schema_path(FIXTURES, "result").read_text())
    for path in sorted(FIXTURES.glob("*.schema.json")) + sorted(CONTRACT_SCHEMAS.glob("*.schema.json")):
        Draft202012Validator.check_schema(json.loads(path.read_text()))
    validators = {
        "result": Draft202012Validator(schema),
        "diagnostic": Draft202012Validator({"$ref": "#/$defs/diagnostic", "$defs": schema["$defs"]}),
        "manifest": Draft202012Validator(json.loads((FIXTURES / "manifest.schema.json").read_text())),
    }
    checked, other, errors = [], [], []
    for path in sorted(DETAIL.rglob("*.md")):
        for index, source in enumerate(blocks(path, "json"), 1):
            label = f"{path.relative_to(ROOT)}:json-{index}"
            try:
                value = json.loads(source)
                kind = "result" if isinstance(value.get("operation"), str) else "diagnostic" if "code" in value else "manifest" if "fixtureId" in value else None
                if kind:
                    validators[kind].validate(value)
                    checked.append(label)
                else:
                    other.append(label)
            except (ValueError, ValidationError) as error:
                errors.append({"example": label, "error": str(error).split("\n")[0]})
    return {"checked": checked, "non_public_result_examples": other, "errors": errors}


def grammar():
    path = DETAIL / "01_EARS-AI/01_EARS-AI言語・意味中間表現仕様.md"
    source = "\n".join(blocks(path, "ebnf"))
    definitions = re.findall(r"^([A-Za-z][A-Za-z0-9-]*)\s*=", source, re.M)
    # EBNFの引用符付き終端記号はC言語風のバックスラッシュのエスケープを使わない。
    unquoted = re.sub(r'"[^"]*"|\x27[^\x27]*\x27', "", source)
    references = set(re.findall(r"[A-Za-z][A-Za-z0-9-]*", unquoted))
    lexical = {"plain-char", "qchar", "code-char"}
    errors = sorted(references - set(definitions) - lexical)
    if len(definitions) != len(set(definitions)):
        errors.append("定義が重複しています")
    return {"definitions": len(definitions), "prose_lexical_definitions": sorted(lexical), "errors": errors}


def matrix_rows():
    text = (COMMON / "04_適合fixture仕様.md").read_text()
    return re.findall(r"^\| `(SINGLE-\d{3}(?:-\d{2})?|MULTI-\d{3}(?:-\d{2})?)` \|(.*)$", text, re.M)


# `--base`の省略（基準版を`HEAD`とする。`check` §5）そのものを確かめるfixture。適合fixture仕様 §3がIDで列挙する例外である。
BASE_OMISSION_EXCEPTIONS = frozenset({"SINGLE-188-10"})


def base_option_errors(manifest):
    """コミットを作るfixtureの`check`に、明示の`--base`を求める（適合fixture仕様 §3）。

    コミットは`setup.baseCommit`と準備の処理`commit`のどちらでも作れるので、両方を数える。`--base`を省く例外は
    `BASE_OMISSION_EXCEPTIONS`のIDだけで、最初のコミットを`setup.baseCommit`で作る（準備の処理`commit`で代えない）。
    """
    setup, argv = manifest["setup"], manifest["invocation"]["argv"]
    commits = "baseCommit" in setup or any(operation.get("op") == "commit" for operation in setup["operations"])
    if manifest["fixtureId"] in BASE_OMISSION_EXCEPTIONS:
        if argv[0] != "check" or "--base" in argv or "baseCommit" not in setup:
            return ["`--base`を省く例外のfixtureは、`setup.baseCommit`で最初のコミットを作り、`--base`なしの`check`を起動する必要があります"]
        return []
    if argv[0] == "check" and commits and "--base" not in argv:
        return ["コミット済みのfixtureには明示の`--base`が必要です"]
    return []


def merge_sequence_errors(operations):
    """マージの途中（`merge`の後、`commit`の前）の`branch`、`checkout`、`merge`、`shallow`と、最後に残るマージの途中を拒否する。

    適合fixture仕様 §3.2（ADR-080）。harnessも準備の手順で同じ誤りを拒否するが、Gitを実行せずにマニフェストだけで判定できるので、監査でも検査する。
    """
    errors, merging = [], False
    for index, operation in enumerate(operations):
        kind = operation.get("op")
        if kind == "commit":
            merging = False
        elif merging and kind in {"branch", "checkout", "merge", "shallow"}:
            errors.append(f"準備の処理{index}: マージの途中に`{kind}`は使えません")
        elif kind == "merge":
            merging = True
    if merging:
        errors.append("準備の処理の最後でマージの途中です")
    return errors


def matrix():
    rows = matrix_rows()
    ids = [identifier for identifier, _ in rows]
    errors = []
    if len(ids) != len(set(ids)):
        errors.append("matrixのIDが重複しています")
    for identifier, row in rows:
        if identifier.rsplit("-", 1)[0] in ids:
            errors.append(f"{identifier}: ファミリーのIDと接尾辞付きのIDが併存しています")
        if re.search(r"元status|passed/0、failed/1", row):
            errors.append(f"{identifier}: 期待結果が曖昧です")
    found = {p.parent.name for p in FIXTURES.glob("*/*/manifest.json")}
    without_effects = sorted(p.parent.name for p in FIXTURES.glob("*/*/manifest.json")
                             if not (p.parent / "side-effects.json").is_file())
    missing = sorted(set(ids) - found)
    for identifier in sorted(found - set(ids)):
        errors.append(f"{identifier}: matrixに行がありません")
    validator = Draft202012Validator(json.loads((FIXTURES / "manifest.schema.json").read_text()))
    result_validator = Draft202012Validator(json.loads(schema_path(FIXTURES, "result").read_text()))
    for path in sorted(FIXTURES.glob("*/*/manifest.json")):
        try:
            manifest = json.loads(path.read_text())
            validator.validate(manifest)
            argv = manifest["invocation"]["argv"]
            # `--base`を受け付けるのは`check`だけで、`context`、`verify`、`doctor`は基準版のオプションを持たない。
            errors += [f"{path}: {error}" for error in base_option_errors(manifest)]
            if not manifest["setup"]["git"] and "--base" in argv:
                errors.append(f"{path}: Git不在のfixtureでは`--base`を使えません")
            errors += [f"{path}: {error}" for error in merge_sequence_errors(manifest["setup"]["operations"])]
            if manifest["fixtureId"] != path.parent.name:
                errors.append(f"{path}: `fixtureId`がディレクトリ名と異なります")
            generated = "generate" in manifest["setup"]
            if generated:
                # 生成fixtureは`repo/`を持たず、データセットのマニフェストから入力を作る（ADR-048）。
                dataset = path.parent / manifest["setup"]["generate"]["dataset"]
                if (path.parent / "repo").exists() or not dataset.is_file():
                    errors.append(f"{path}: 生成fixtureにデータセットのマニフェストがありません")
                if "resultFile" in manifest["expect"]:
                    errors.append(f"{path}: 生成fixtureの期待結果はハッシュ値で固定します")
            elif not (path.parent / "repo").is_dir():
                errors.append(f"{path}: `repo`ディレクトリがありません")
            referenced = set()
            for key in ("resultFile", "textFile"):
                if key not in manifest["expect"]:
                    continue
                expected = (path.parent / manifest["expect"][key]).resolve()
                if not expected.is_relative_to((path.parent / "expected").resolve()) or not expected.is_file():
                    errors.append(f"{path}: {key}が存在しないか安全ではありません")
                    continue
                referenced.add(expected)
                if key == "resultFile" and manifest["invocation"]["runner"] == "bitz":
                    result = json.loads(expected.read_text())
                    result_validator.validate(result)
                    status_exit = {"passed": 0, "passed_with_warnings": 0, "failed": 1, "blocked": 2, "error": 3}
                    if (result["operation"] != manifest["invocation"]["argv"][0]
                            or result["status"] != manifest["expect"].get("status")
                            or status_exit[result["status"]] != manifest["expect"]["exitCode"]):
                        errors.append(f"{path}: マニフェストと結果の操作、`status`、終了コードが一致しません")
                elif key == "resultFile":
                    # `bitz`以外のランナーの標準出力は`outcome`だけを持つオブジェクトである（ADR-046）。
                    outcome = manifest["expect"]["outcome"]
                    if (json.loads(expected.read_text()) != {"outcome": outcome}
                            or manifest["expect"]["exitCode"] != (1 if outcome == "rejected" else 0)):
                        errors.append(f"{path}: `outcome`の出力または終了コードが規定と異なります")
            for _, expected_ir in parser_expectations.files(path.parent, manifest):
                value = json.loads(expected_ir.read_text())
                if not isinstance(value, list):
                    errors.append(f"{path}: 構文解析器の期待値は完全な意味中間表現の配列である必要があります")
                referenced.add(expected_ir.resolve())
            unreferenced = {p.resolve() for p in (path.parent / "expected").glob("*") if p.is_file()} - referenced
            # 正規JSONのバイト列は、goldenのハッシュ値の検査で別に比べる。
            unreferenced = {p for p in unreferenced if p.name != "context.canonical.json"}
            if unreferenced:
                errors.append(f"{path}: 参照されていない期待値があります")
        except (ValueError, ValidationError) as error:
            errors.append(f"{path.relative_to(ROOT)}: {str(error).split(chr(10))[0]}")
    return {"matrix_ids": len(ids), "missing_fixtures": missing,
            "fixtures_without_side_effects": without_effects, "errors": errors}


def fixture_coverage(checks):
    """matrixの全IDについて、入力と期待値の検証に成功したfixture群の検査があることを確かめる。

    fixture群の検査は、入力・期待値・隔離した準備手順の検証に成功したIDだけを`prepared`へ入れる。
    fixtureのディレクトリが存在するだけでは、どの検査も入力と期待値を見ていない可能性が残る。
    Coreの実行結果との照合はGate Bで行い、ここでは扱わない。
    """
    ids = {identifier for identifier, _ in matrix_rows()}
    verified = {identifier for result in checks.values() for identifier in result.get("prepared", [])}
    errors = [f"{identifier}: 入力と期待値を検証したfixture群の検査がありません" for identifier in sorted(ids - verified)]
    errors += [f"{identifier}: matrixに行がありません" for identifier in sorted(verified - ids)]
    return {"matrix_ids": len(ids), "verified": len(ids & verified),
            "status": "Passed" if ids and not errors else "Failed", "errors": errors}


def executable_bits():
    """fixtureの入力の実行ビットが、Gitのインデックスと副作用の期待値で一致することを確かめる。

    `core.fileMode=false`のリポジトリでは、作業ツリーの実行ビットがインデックスへ入らないことがある。その場合、
    新しいチェックアウトで入力が変わり、監査だけが通ってしまう。
    """
    expected, errors = {}, []
    for path in sorted(FIXTURES.glob("*/*/side-effects.json")):
        effects = json.loads(path.read_text())
        if "before" not in effects:
            continue
        for relative, entry in effects["before"]["repository"].items():
            # `before`は準備手順の後の状態なので、`operations`が作ったファイルも含む。`repo/`にある入力だけを見る。
            source = path.parent / "repo" / relative
            if entry.get("kind") == "file" and source.is_file():
                expected[str(source.relative_to(ROOT))] = entry["executable"]
    listing = subprocess.run(["git", "ls-files", "-s", "--", str(FIXTURES.relative_to(ROOT))],
                             cwd=ROOT, capture_output=True, text=True, timeout=60)
    if listing.returncode != 0:
        return {"checked": 0, "errors": [listing.stderr.strip() or "`git ls-files`が失敗しました"]}
    modes = {}
    for line in listing.stdout.splitlines():
        mode, _, _, name = line.replace("\t", " ").split(None, 3)
        modes[name] = mode
    for name, executable in sorted(expected.items()):
        if name not in modes:
            errors.append(f"{name}: fixtureの入力がバージョン管理されていません")
        elif (modes[name] == "100755") != executable:
            errors.append(f"{name}: Gitのインデックスの実行ビットが副作用の期待値と異なります")
    return {"checked": len(expected), "errors": errors}


def registry():
    path = COMMON / "05_診断レジストリ.md"
    rows = re.findall(r"^\| `([^`]+)` \| ([^|]+) \| `([^`]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \| `([^`]+)` \| (\d+) \| (.*)\|$", path.read_text(), re.M)
    ids = [r[0] for r in rows]
    errors = []
    if not rows or len(ids) != len(set(ids)):
        errors.append("診断レジストリが空か、`conditionId`が重複しています")
    for row in rows:
        if row[3].strip() not in {"info", "warning", "error"} or row[4].strip() not in {"passed", "passed_with_warnings", "failed", "blocked", "error"}:
            errors.append(f"{row[0]}: 語彙が不正です")
    coverage = validate_diagnostic_coverage()
    coverage["errors"] = errors + coverage["errors"]
    return coverage


SKIP_SELF_TESTS = "--skip-self-tests"


def run_audit_self_tests(skip):
    # `--skip-self-tests`は、Gate Aの認定の2つ目のチェックアウトだけが使う（ADR-077）。実行しなかったことを`NotRun`で明示する。
    if skip:
        return {"status": "NotRun", "errors": []}
    audit_tests = subprocess.run([sys.executable, "-B", str(ROOT / "fixtures/test_conformance_audit.py")], capture_output=True, text=True, timeout=1200)
    return {"status": "Passed" if audit_tests.returncode == 0 else "Failed", "errors": [] if audit_tests.returncode == 0 else [audit_tests.stderr]}


def main():
    unknown = [arg for arg in sys.argv[1:] if arg != SKIP_SELF_TESTS]
    if unknown:
        raise SystemExit(f"未知の引数です: {unknown[0]}")
    checks = {"public_json": public_json(), "grammar": grammar(), "matrix": matrix(), "registry": registry(), "links": links(), "target_vectors": validate_target_vectors(), "initial_fixtures": validate_initial_fixtures(), "ears_fixtures": validate_ears_fixtures(), "document_fixtures": validate_document_fixtures(), "trace_fixtures": validate_trace_fixtures()}
    checks["graph_fixtures"] = validate_graph_fixtures()
    checks["git_fixtures"] = validate_git_fixtures()
    checks["task_fixtures"] = validate_task_fixtures()
    checks["selection_fixtures"] = validate_selection_fixtures()
    checks["git_environment_fixtures"] = validate_git_environment_fixtures()
    checks["context_failure_fixtures"] = validate_context_failure_fixtures()
    checks["context_config_fixtures"] = validate_context_config_fixtures()
    checks["digest_fixtures"] = validate_digest_fixtures()
    checks["digest_command_fixtures"] = validate_digest_command_fixtures()
    checks["context_limit_fixtures"] = validate_context_limit_fixtures()
    checks["context_coverage_fixtures"] = validate_context_coverage_fixtures()
    checks["projection_limit_fixtures"] = validate_projection_limit_fixtures()
    checks["verify_fixtures"] = validate_verify_fixtures()
    checks["verify_binding_fixtures"] = validate_verify_binding_fixtures()
    checks["verify_process_fixtures"] = validate_verify_process_fixtures()
    checks["verify_output_fixtures"] = validate_verify_output_fixtures()
    checks["verify_document_fixtures"] = validate_verify_document_fixtures()
    checks["verify_task_root_fixtures"] = validate_verify_task_root_fixtures()
    checks["verify_task_tech_fixtures"] = validate_verify_task_tech_fixtures()
    checks["report_absent_fixtures"] = validate_report_absent_fixtures()
    checks["cli_error_fixtures"] = validate_cli_error_fixtures()
    checks["report_write_fixtures"] = validate_report_write_fixtures()
    checks["text_fixtures"] = validate_text_fixtures()
    checks["frontmatter_fixtures"] = validate_frontmatter_fixtures()
    checks["frontmatter_boundary_fixtures"] = validate_frontmatter_boundaries()
    checks["side_effect_fixtures"] = validate_side_effect_fixtures()
    checks["verify_argv_fixtures"] = validate_verify_argv_fixtures()
    checks["verify_stream_fixtures"] = validate_verify_stream_fixtures()
    checks["verify_argv_limit_fixtures"] = validate_verify_argv_limit_fixtures()
    checks["input_limit_fixtures"] = validate_input_limit_fixtures()
    checks["registry_closure_fixtures"] = validate_registry_closure_fixtures()
    checks["scanner_fixtures"] = validate_scanner_fixtures()
    checks["presentation_fixtures"] = validate_presentation_fixtures()
    checks["target_root_fixtures"] = validate_target_root_fixtures()
    checks["expansion_fixtures"] = validate_expansion_fixtures()
    checks["ordering_fixtures"] = validate_ordering_fixtures()
    checks["environment_fixtures"] = validate_environment_fixtures()
    checks["multi_digest_fixtures"] = validate_multi_digest_fixtures()
    checks["multi_identity_fixtures"] = validate_multi_identity_fixtures()
    checks["multi_catalog_fixtures"] = validate_multi_catalog_fixtures()
    checks["multi_doctor_fixtures"] = validate_multi_doctor_fixtures()
    checks["multi_ownership_fixtures"] = validate_multi_ownership_fixtures()
    checks["multi_member_fixtures"] = validate_multi_member_fixtures()
    checks["multi_verify_fixtures"] = validate_multi_verify_fixtures()
    checks["multi_report_fixtures"] = validate_multi_report_fixtures()
    checks["multi_compat_fixtures"] = validate_multi_compat_fixtures()
    checks["multi_limit_fixtures"] = validate_multi_limit_fixtures()
    checks["multi_single_verify_limit_fixtures"] = validate_multi_single_verify_limit_fixtures()
    checks["multi_relation_type_fixtures"] = validate_multi_relation_type_fixtures()
    checks["multi_check_fixtures"] = validate_multi_check_fixtures()
    checks["repo_root_fixtures"] = validate_repo_root_fixtures()
    checks["multi_workspace_option_fixtures"] = validate_multi_workspace_option_fixtures()
    checks["multi_active_workspace_fixtures"] = validate_multi_active_workspace_fixtures()
    checks["multi_single_precheck_fixtures"] = validate_multi_single_precheck_fixtures()
    checks["multi_exclude_fixtures"] = validate_multi_exclude_fixtures()
    checks["multi_closure_alias_fixtures"] = validate_multi_closure_alias_fixtures()
    checks["multi_binding_missing_fixtures"] = validate_multi_binding_missing_fixtures()
    checks["multi_doctor_git_fixtures"] = validate_multi_doctor_git_fixtures()
    checks["doctor_plugin_fixtures"] = validate_doctor_plugin_fixtures()
    checks["verify_stop_revision_fixtures"] = validate_verify_stop_revision_fixtures()
    checks["context_stop_revision_fixtures"] = validate_context_stop_revision_fixtures()
    checks["multi_context_order_fixtures"] = validate_multi_context_order_fixtures()
    checks["multi_verify_order_fixtures"] = validate_multi_verify_order_fixtures()
    checks["multi_early_report_fixtures"] = validate_multi_early_report_fixtures()
    checks["multi_workspace_id_fixtures"] = validate_multi_workspace_id_fixtures()
    checks["multi_self_qualified_covers_fixtures"] = validate_multi_self_qualified_covers_fixtures()
    checks["multi_qualified_summary_fixtures"] = validate_multi_qualified_summary_fixtures()
    checks["multi_null_declaration_fixtures"] = validate_multi_null_declaration_fixtures()
    checks["multi_null_base_fixtures"] = validate_multi_null_base_fixtures()
    checks["multi_unreadable_config_fixtures"] = validate_multi_unreadable_config_fixtures()
    checks["multi_cross_cycle_fixtures"] = validate_multi_cross_cycle_fixtures()
    checks["command_cwd_fixtures"] = validate_command_cwd_fixtures()
    checks["multi_command_cwd_fixtures"] = validate_multi_command_cwd_fixtures()
    checks["multi_binding_order_fixtures"] = validate_multi_binding_order_fixtures()
    checks["multi_config_warning_fixtures"] = validate_multi_config_warning_fixtures()
    checks["related_advisory_fixtures"] = validate_related_advisory_fixtures()
    checks["multi_related_advisory_fixtures"] = validate_multi_related_advisory_fixtures()
    checks["document_refines_fixtures"] = validate_document_refines_fixtures()
    checks["multi_document_refines_fixtures"] = validate_multi_document_refines_fixtures()
    checks["multi_check_qualified_summary_fixtures"] = validate_multi_check_qualified_summary_fixtures()
    checks["multi_member_config_source_fixtures"] = validate_multi_member_config_source_fixtures()
    checks["workspace_selection_fixtures"] = validate_workspace_selection_fixtures()
    checks["multi_doctor_git_catalog_fixtures"] = validate_multi_doctor_git_catalog_fixtures()
    checks["frontmatter_glob_fixtures"] = validate_frontmatter_glob_fixtures()
    checks["path_lexical_fixtures"] = validate_path_lexical_fixtures()
    checks["multi_closure_origin_fixtures"] = validate_multi_closure_origin_fixtures()
    checks["real_path_ownership_fixtures"] = validate_real_path_ownership_fixtures()
    checks["verify_test_check_fixtures"] = validate_verify_test_check_fixtures()
    checks["multi_all_workspaces_output_fixtures"] = validate_multi_all_workspaces_output_fixtures()
    checks["verify_closure_limit_fixtures"] = validate_verify_closure_limit_fixtures()
    checks["duplicate_closure_fixtures"] = validate_duplicate_closure_fixtures()
    checks["closure_reachability_fixtures"] = validate_closure_reachability_fixtures()
    checks["strict_path_fixtures"] = validate_strict_path_fixtures()
    checks["limits_single_fixtures"] = validate_limits_single_fixtures()
    checks["limits_multi_fixtures"] = validate_limits_multi_fixtures()
    checks["help_version_fixtures"] = validate_help_version_fixtures()
    checks["nested_workspace_fixtures"] = validate_nested_workspace_fixtures()
    checks["approved_history_fixtures"] = validate_approved_history_fixtures()
    checks["change_set_fixtures"] = validate_change_set_fixtures()
    checks["object_format_fixtures"] = validate_object_format_fixtures()
    checks["git_read_fixtures"] = validate_git_read_fixtures()
    checks["multi_direction_fixtures"] = validate_multi_direction_fixtures()
    checks["executable_bits"] = executable_bits()
    perf = subprocess.run([sys.executable, str(ROOT / "fixtures/validate_benchmarks.py")], capture_output=True, text=True, timeout=60)
    checks["benchmarks"] = json.loads(perf.stdout) if perf.returncode == 0 else {"errors": [perf.stderr]}
    helpers = subprocess.run([sys.executable, "-B", str(FIXTURES / "test_harness.py")], capture_output=True, text=True, timeout=30)
    checks["infrastructure_self_tests"] = {"status": "Passed" if helpers.returncode == 0 else "Failed", "errors": [] if helpers.returncode == 0 else [helpers.stderr]}
    # 監査試験は群の追加とともに増え、2026-10-27には負荷なしで約170秒かかったため、上限を600秒へ広げた（確認事項C70）。
    # 自己試験は増え続け、遅い実行環境では1回が600秒に近づいた。上限はハングを止めるためで、合否の条件ではない。
    checks["audit_self_tests"] = run_audit_self_tests(SKIP_SELF_TESTS in sys.argv[1:])
    checks["fixture_coverage"] = fixture_coverage(checks)
    checks["step_assignment"] = validate_step_assignment()
    # これらの検査は、構造の検査やヘルパーの試験では意図して保証しない。
    # 各項目は、実際のレビュー済みの証拠の検査でだけ置き換える。
    # このコマンドは自分が新しいチェックアウトで動いているかを判定できない。
    # この項目は`certify_gate_a.py`が、独立したチェックアウトでの再実行によって判定する。
    pending = ["full Gate A fresh-checkout repeatability"]
    if checks["fixture_coverage"]["status"] != "Passed":
        pending.insert(0, "conformance inputs and expectations")
    if checks["matrix"]["missing_fixtures"] or checks["matrix"]["fixtures_without_side_effects"]:
        pending.insert(0, "per-fixture side-effect expectations")
    if checks["multi_digest_fixtures"]["status"] != "Passed":
        pending.insert(0, "independent multi-workspace golden Context Digest")
    if checks["digest_fixtures"]["status"] != "Passed":
        pending.insert(0, "independent single-workspace golden Context Digest")
    if checks["registry"]["semantic_coverage"] != "Passed":
        pending.insert(0, "Diagnostic semantic coverage")
    if checks["target_vectors"]["status"] != "Passed":
        pending.insert(0, "target expansion vectors")
    passed = not pending and all(not result.get("errors") for result in checks.values())
    report = {"gateA": "Allowed" if passed else "Blocked", "checks": checks, "pending": pending}
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
