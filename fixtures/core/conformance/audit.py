"""全 1,070 件の適合 fixture に対する汎用データ駆動監査（ADR-094）。

Core の公開操作は実行しない（ADR-049 Decision 6）。コミット済みのデータファイルを唯一の正本とし、
スキーマ適合、マニフェスト・期待値・副作用の構造整合、隔離 2 回準備の再現性（並列実行対応）、
独立オラクル（Context Digest 2 系統／系統 B 導出、Markdown 参照描画、parser-ir、生成縮小計画）、
および表記規則 §8.4 の仕様文書照合を一貫して検査する。
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from jsonschema import Draft202012Validator, ValidationError

from . import (
    digest_crosscheck,
    digest_reference,
    markdown_reference,
    multi_crosscheck,
    multi_reference,
    parser_expectations,
    scale_audit,
)
from .canonical import digest as sha256_digest
from .harness import compare_state, observe, safe_path, setup
from .schemas import schema_path

HERE = Path(__file__).resolve().parent
BASE_OMISSION_EXCEPTIONS = frozenset({"SINGLE-188-10"})
STATUS_EXIT = {"passed": 0, "passed_with_warnings": 0, "failed": 1, "blocked": 2, "error": 3}
SUMMARY_PATTERN = re.compile(
    r"^(?P<operation>check|verify|doctor) (?P<status>passed|passed_with_warnings|failed|blocked|error)"
    r"(?: scope=(?P<scope>changed|full|selected|all-workspaces))?"
    r" targets=(?P<targets>\d+) diagnostics=(?P<diagnostics>\d+) \(0ms\)$"
)
PACKAGE_CASES = {"SINGLE-127-17": "metadata", "SINGLE-127-18": "dependencies"}


def base_option_errors(manifest):
    """コミットを作る fixture の `check` に明示の `--base` を求める（適合fixture仕様 §3）。"""
    setup_cfg, argv = manifest["setup"], manifest["invocation"]["argv"]
    commits = "baseCommit" in setup_cfg or any(op.get("op") == "commit" for op in setup_cfg["operations"])
    if manifest["fixtureId"] in BASE_OMISSION_EXCEPTIONS:
        if argv[0] != "check" or "--base" in argv or "baseCommit" not in setup_cfg:
            return ["`--base`を省く例外のfixtureは、`setup.baseCommit`で最初のコミットを作り、`--base`なしの`check`を起動する必要があります"]
        return []
    if argv[0] == "check" and commits and "--base" not in argv:
        return ["コミット済みのfixtureには明示の`--base`が必要です"]
    return []


def merge_sequence_errors(operations):
    """マージ途中の不正な準備操作と、最後に残るマージ途中を拒否する（適合fixture仕様 §3.2、ADR-080）。"""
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


def _parse_context_invocation(manifest):
    argv = manifest["invocation"]["argv"]
    purpose = "verify" if argv[0] == "verify" else "interpret"
    workspace = None
    positional = []
    index = 1
    while index < len(argv):
        token = argv[index]
        if token == "--purpose":
            purpose = argv[index + 1]
            index += 2
        elif token == "--workspace":
            workspace = argv[index + 1]
            index += 2
        elif token in ("--detail", "--format", "--expand", "--base", "--timeout", "--expect-digest"):
            index += 2
        elif token.startswith("--"):
            index += 1
        else:
            positional.append(token)
            index += 1
    target = positional[0] if positional else None
    return target, purpose, workspace


def _check_text_summary(identifier, result, text_bytes):
    text = text_bytes.decode("utf-8")
    lines = text.splitlines()
    if not lines:
        raise ValueError("テキスト期待値が空です")
    match = SUMMARY_PATTERN.match(lines[0])
    if match is None:
        raise ValueError("要約行が規定の形に従っていません")
    operation = result["operation"]
    if match["operation"] != operation or match["status"] != result["status"]:
        raise ValueError("要約行の操作または状態がJSON結果と異なります")
    if (match["scope"] is None) != (operation == "doctor"):
        raise ValueError("`doctor`は`scope=`を省略し、他の操作はこれを表示する必要があります")
    if match["scope"] is not None and match["scope"] != result.get("scope"):
        raise ValueError("要約行の`scope`がJSON結果と異なります")
    if "workspaces" in result:
        # 複合ワークスペース形式
        if operation == "check":
            targets = sum(ws.get("checkedDocumentCount", 0) for ws in result["workspaces"])
            diagnostics = len(result["diagnostics"]) + sum(len(ws.get("diagnostics", [])) for ws in result["workspaces"])
        elif operation == "verify":
            targets = sum(len(ws.get("targetResults", [])) for ws in result["workspaces"])
            diagnostics = len(result["diagnostics"]) + sum(
                len(ws.get("diagnostics", [])) + sum(len(t.get("diagnostics", [])) for t in ws.get("targetResults", []))
                for ws in result["workspaces"]
            )
        else:
            targets = len(result.get("checks", [])) + sum(len(ws.get("checks", [])) for ws in result["workspaces"])
            diagnostics = len(result["diagnostics"]) + sum(len(ws.get("diagnostics", [])) for ws in result["workspaces"])
    else:
        targets = {
            "check": lambda: result.get("checkedDocumentCount"),
            "verify": lambda: len(result.get("targetResults", [])),
            "doctor": lambda: len(result.get("checks", [])),
        }[operation]()
        diagnostics = len(result["diagnostics"]) + sum(
            len(target.get("diagnostics", [])) for target in result.get("targetResults", [])
        )
    if int(match["targets"]) != targets or int(match["diagnostics"]) != diagnostics:
        raise ValueError("要約行の件数がJSONからの導出と異なります")


def _check_canonical_oracle(fixture_dir, identifier, kind, manifest, result):
    canonical_path = fixture_dir / "expected" / "context.canonical.json"
    if not canonical_path.is_file():
        return
    expected_bytes = canonical_path.read_bytes()
    if expected_bytes.startswith(b"\xef\xbb\xbf") or expected_bytes.endswith(b"\n"):
        raise ValueError("`context.canonical.json`はBOMなし・末尾改行なしの正規JSONである必要があります")
    target, purpose, workspace = _parse_context_invocation(manifest)
    if target is None:
        raise ValueError("`context.canonical.json`を持つfixtureに起点がありません")
    if kind == "single":
        derived_b = digest_crosscheck.canonical_bytes(
            digest_crosscheck.build(fixture_dir / "repo", target, purpose=purpose)
        )
        if identifier in digest_reference.CASES:
            derived_a = digest_reference.canonical_bytes(digest_reference.reviewed_digest_input(identifier))
            if derived_a != derived_b:
                raise ValueError("単一Context Digestの2系統独立参照計算（A/B）が一致しません")
        if derived_b != expected_bytes:
            raise ValueError("`context.canonical.json`が独立参照計算のバイト列と一致しません")
    else:
        qualified = f"{workspace}::{target}" if workspace and "::" not in target else target
        derived_b = multi_crosscheck.canonical_bytes(
            multi_crosscheck.build(fixture_dir / "repo", qualified, purpose=purpose)
        )
        if identifier in {"MULTI-002-01", "MULTI-002-02"}:
            derived_a = multi_reference.canonical_bytes(multi_reference.reviewed_digest_input())
            if derived_a != derived_b:
                raise ValueError("複合Context Digestの2系統独立参照計算（A/B）が一致しません")
        if derived_b != expected_bytes:
            raise ValueError("`context.canonical.json`が複合独立参照計算のバイト列と一致しません")
    expected_digest = sha256_digest(expected_bytes)
    if result is not None:
        if result["operation"] == "context" and result.get("contextDigest") != expected_digest:
            raise ValueError("期待結果の`contextDigest`が`context.canonical.json`のハッシュ値と一致しません")
        if result["operation"] == "verify":
            targets = result.get("targetResults", [])
            if targets and targets[0].get("contextDigest") != expected_digest:
                raise ValueError("期待結果の`targetResults[0].contextDigest`がハッシュ値と一致しません")


def _validate_standard_fixture(fixture_dir, kind, validators):
    identifier = fixture_dir.name
    manifest_path = fixture_dir / "manifest.json"
    effects_path = fixture_dir / "side-effects.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    validators["manifest"].validate(manifest)
    if manifest["fixtureId"] != identifier:
        raise ValueError("`fixtureId`がディレクトリ名と異なります")
    base_errs = base_option_errors(manifest)
    if base_errs:
        raise ValueError(base_errs[0])
    argv = manifest["invocation"]["argv"]
    if not manifest["setup"]["git"] and "--base" in argv:
        raise ValueError("Git不在のfixtureでは`--base`を使えません")
    merge_errs = merge_sequence_errors(manifest["setup"]["operations"])
    if merge_errs:
        raise ValueError(merge_errs[0])
    if not (fixture_dir / "repo").is_dir():
        raise ValueError("`repo`ディレクトリがありません")
    if not effects_path.is_file():
        raise ValueError("`side-effects.json`がありません")
    effects = json.loads(effects_path.read_text(encoding="utf-8"))
    validators["side-effects"].validate(effects)

    expect = manifest["expect"]
    referenced = set()
    result = None
    if "resultFile" in expect:
        expected_result_path = safe_path(fixture_dir, expect["resultFile"])
        if not expected_result_path.is_relative_to((fixture_dir / "expected").resolve()) or not expected_result_path.is_file():
            raise ValueError("`resultFile`が存在しないか安全ではありません")
        referenced.add(expected_result_path.resolve())
        result = json.loads(expected_result_path.read_text(encoding="utf-8"))
        if manifest["invocation"]["runner"] == "bitz":
            validators["result"].validate(result)
            if (
                result["operation"] != argv[0]
                or result["status"] != expect.get("status")
                or STATUS_EXIT[result["status"]] != expect["exitCode"]
            ):
                raise ValueError("マニフェストと結果の操作、`status`、終了コードが一致しません")
        else:
            outcome = expect["outcome"]
            if result != {"outcome": outcome} or expect["exitCode"] != (1 if outcome == "rejected" else 0):
                raise ValueError("`outcome`の出力または終了コードが規定と異なります")

    if "textFile" in expect:
        expected_text_path = safe_path(fixture_dir, expect["textFile"])
        if not expected_text_path.is_relative_to((fixture_dir / "expected").resolve()) or not expected_text_path.is_file():
            raise ValueError("`textFile`が存在しないか安全ではありません")
        referenced.add(expected_text_path.resolve())
        text_bytes = expected_text_path.read_bytes()
        if expect["stdout"] == "markdown":
            if result is not None:
                rendered = markdown_reference.render(result)
                rendered_bytes = rendered.encode("utf-8") if isinstance(rendered, str) else rendered
                if text_bytes != rendered_bytes:
                    raise ValueError("Markdown期待値が`markdown_reference.render`の参照出力と一致しません")
        elif expect["stdout"] == "text" and result is not None:
            _check_text_summary(identifier, result, text_bytes)

    cli_output_path = fixture_dir / "cli-output.json"
    if expect["stdout"] == "none":
        if not cli_output_path.is_file():
            raise ValueError("`stdout: none`のfixtureには`cli-output.json`が必要です")
        cli_output = json.loads(cli_output_path.read_text(encoding="utf-8"))
        if cli_output.get("exitCode") != expect["exitCode"]:
            raise ValueError("`cli-output.json`の終了コードがマニフェストと一致しません")
    elif cli_output_path.is_file():
        raise ValueError("結果を返すfixtureは`cli-output.json`を持ちません")

    for _, expected_ir in parser_expectations.files(fixture_dir, manifest):
        value = json.loads(expected_ir.read_text(encoding="utf-8"))
        if not isinstance(value, list):
            raise ValueError("構文解析器の期待値は完全な意味中間表現の配列である必要があります")
        referenced.add(expected_ir.resolve())
    if manifest.get("parserChecks"):
        parser_expectations.validate_checks(fixture_dir, manifest, fixture_dir / "repo")

    expected_dir = fixture_dir / "expected"
    if expected_dir.is_dir():
        unreferenced = {p.resolve() for p in expected_dir.glob("*") if p.is_file()} - referenced
        unreferenced = {p for p in unreferenced if p.name != "context.canonical.json"}
        if unreferenced:
            raise ValueError("参照されていない期待値があります")

    _check_canonical_oracle(fixture_dir, identifier, kind, manifest, result)

    if identifier == "SINGLE-006-02":
        executable = Path("/bin/true")
        if not executable.is_file() or not os.access(executable, os.X_OK):
            raise ValueError("作業ディレクトリのケースにはLinuxのfixture環境に実行可能な`/bin/true`が必要です")

    # 隔離 2 回準備の決定性と副作用スナップショット照合
    if "before" in effects:
        if "after" in effects and effects["before"] != effects["after"]:
            raise ValueError("副作用の`before`と`after`が一致しません")
        previous = None
        with tempfile.TemporaryDirectory(prefix=f"bitz-audit-{identifier}-") as temporary:
            for run_idx in range(2):
                sandbox = Path(temporary) / str(run_idx)
                sandbox.mkdir()
                repository = setup(fixture_dir, manifest, sandbox / "repo")
                external = {name: sandbox / name for name in ("home", "cache", "temporary")}
                for path in external.values():
                    path.mkdir()
                observed = observe(repository, external, use_git=manifest["setup"]["git"])
                if compare_state(effects["before"], observed):
                    raise ValueError("隔離した準備手順が固定した`side-effects.json`の`before`と異なります")
                if previous is not None and previous != observed:
                    raise ValueError("隔離した準備手順の結果が2回で一致しません")
                previous = observed
    elif "stateDigest" in effects:
        from .canonical import canonical_digest

        previous = None
        with tempfile.TemporaryDirectory(prefix=f"bitz-audit-{identifier}-") as temporary:
            for run_idx in range(2):
                sandbox = Path(temporary) / str(run_idx)
                sandbox.mkdir()
                repository = setup(fixture_dir, manifest, sandbox / "repo")
                external = {name: sandbox / name for name in ("home", "cache", "temporary")}
                for path in external.values():
                    path.mkdir()
                observed = observe(repository, external, use_git=manifest["setup"]["git"])
                if canonical_digest(observed) != effects["stateDigest"]:
                    raise ValueError("隔離した準備手順が固定した`side-effects.json`の`stateDigest`と異なります")
                if previous is not None and previous != observed:
                    raise ValueError("隔離した準備手順の結果が2回で一致しません")
                previous = observed


def check_environment_contract(repo_root):
    """表記規則 §8.4 の仕様本文照合（実行環境契約の下限バージョン・package test 行）。"""
    errors = []
    contract = repo_root / ".spec/technical/TECH-013.md"
    runner_spec = repo_root / ".spec/technical/TECH-010.md"
    matrix_spec = repo_root / ".spec/technical/TECH-011.md"
    text = contract.read_text(encoding="utf-8")
    python_ver = re.findall(r"Core 1\.0はCPython (\d+)\.(\d+)以上を対象とする", text)
    git_ver = re.findall(r"Gitは(\d+)\.(\d+)以上を対象とし", text)
    if len(python_ver) != 1 or len(git_ver) != 1:
        errors.append("実行環境契約から下限のバージョンを一意に読み取れません")
    if "`git --version`" not in text:
        errors.append("実行環境契約にGit版の取得方法がありません")
    runner_text = runner_spec.read_text(encoding="utf-8")
    matrix_text = matrix_spec.read_text(encoding="utf-8")
    for identifier, case_name in PACKAGE_CASES.items():
        if f"| `package` | `{case_name}` |" not in runner_text:
            errors.append(f"{identifier}: `package`のケースが適合fixture仕様のランナーの表にありません")
        if not re.search(rf"^\| `{identifier}` \| [^|]+ \| package test \| accepted／0 \|", matrix_text, re.M):
            errors.append(f"{identifier}: matrixの行が`package test`ではありません")
    return {"status": "Passed" if not errors else "Failed", "errors": errors}


def validate_all(root=HERE, jobs=None):
    """全 1,070 件の適合 fixture（通常 1,042 件並列＋生成 28 件縮小照合）を検証する。"""
    validators = {
        name: Draft202012Validator(json.loads(schema_path(root, name).read_text(encoding="utf-8")))
        for name in ("manifest", "result", "side-effects")
    }
    standard_targets = []
    for kind in ("single", "multi"):
        kind_dir = root / kind
        if not kind_dir.is_dir():
            continue
        for manifest_path in sorted(kind_dir.glob("*/manifest.json")):
            fixture_dir = manifest_path.parent
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                if "generate" in manifest.get("setup", {}):
                    continue
            except ValueError:
                pass
            standard_targets.append((fixture_dir, kind))

    max_workers = jobs if jobs is not None else min(8, os.cpu_count() or 4)
    max_workers = max(1, int(max_workers))

    def _run_one(item):
        fixture_dir, kind = item
        identifier = fixture_dir.name
        try:
            _validate_standard_fixture(fixture_dir, kind, validators)
            return identifier, None
        except (OSError, ValueError, KeyError, TypeError, ValidationError, subprocess.SubprocessError) as error:
            return identifier, f"{identifier}: {str(error).split(chr(10))[0]}"

    prepared = []
    errors = []
    if max_workers == 1:
        results = [_run_one(item) for item in standard_targets]
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            results = list(executor.map(_run_one, standard_targets))
    for identifier, err in results:
        if err is None:
            prepared.append(identifier)
        else:
            errors.append(err)

    scale_result = scale_audit.validate_scaled(root=root)
    prepared.extend(scale_result["prepared"])
    errors.extend(scale_result["errors"])

    return {
        "standardCount": len(standard_targets),
        "generatedCount": len(scale_result["prepared"]),
        "prepared": sorted(prepared),
        "setupsPerFixture": 2,
        "coreExecution": "Not run",
        "status": "Passed" if not errors else "Failed",
        "errors": sorted(errors),
    }
