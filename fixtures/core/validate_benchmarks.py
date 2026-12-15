#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""Core実行体なしで、性能基準と比較タスクの入力・受入ベースラインを検証する。`uv run`で実行する。"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

ROOT = Path(__file__).resolve().parent

RUNNER_SPEC = importlib.util.spec_from_file_location(
    "performance_runner_for_audit", ROOT / "performance/run_benchmarks.py")
PERFORMANCE_RUNNER = importlib.util.module_from_spec(RUNNER_SPEC)
sys.modules[RUNNER_SPEC.name] = PERFORMANCE_RUNNER
RUNNER_SPEC.loader.exec_module(PERFORMANCE_RUNNER)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit_comparison(root=ROOT):
    """fixtures/comparison/ のスキーマ・プロトコル・タスク・正解表の整合を検証する（ADR-058 維持）。"""
    errors = []
    schemas = sorted(root.glob("comparison/*.schema.json"))
    for path in schemas:
        try:
            Draft202012Validator.check_schema(read(path))
        except Exception as error:
            errors.append(f"{path.relative_to(root)}: スキーマが不正です: {error}")

    pairs = [
        ("comparison/tasks/*.json", "comparison/task.schema.json"),
        ("comparison/protocol.json", "comparison/protocol.schema.json"),
        ("comparison/answer-key.json", "comparison/answer-key.schema.json"),
    ]
    validated = 0
    for pattern, schema_rel in pairs:
        paths = sorted(root.glob(pattern))
        if not paths:
            errors.append(f"{pattern}: 対象ファイルがありません")
            continue
        validator = Draft202012Validator(read(root / schema_rel))
        for path in paths:
            try:
                validator.validate(read(path))
                validated += 1
            except (ValueError, ValidationError) as error:
                errors.append(f"{path.relative_to(root)}: {str(error).splitlines()[0]}")

    try:
        protocol = read(root / "comparison/protocol.json")
        task_paths = sorted(root.glob("comparison/tasks/*.json"))
        if sorted(protocol["taskIds"]) != sorted(p.stem for p in task_paths):
            errors.append("comparison/protocol.json: taskIds と tasks/*.json が一致しません")
        for path in task_paths:
            task = read(path)
            if task.get("taskId") != path.stem:
                errors.append(f"{path.relative_to(root)}: taskId がファイル名と一致しません")
        answer_key = read(root / "comparison/answer-key.json")
        defects_by_task = answer_key.get("defects", {})
        if sorted(defects_by_task.keys()) != sorted(protocol["taskIds"]):
            errors.append("comparison/answer-key.json: キー集合が protocol.taskIds と一致しません")
        seen_defects = set()
        for task_id, defects in sorted(defects_by_task.items()):
            for defect in defects:
                defect_id = defect.get("id", "")
                if not defect_id.startswith(f"{task_id}:"):
                    errors.append(f"comparison/answer-key.json: 欠陥ID {defect_id!r} が {task_id}: で始まりません")
                if defect_id in seen_defects:
                    errors.append(f"comparison/answer-key.json: 欠陥ID {defect_id!r} が重複しています")
                seen_defects.add(defect_id)
    except (OSError, ValueError, KeyError, TypeError) as error:
        errors.append(f"comparison: {str(error).splitlines()[0]}")

    return {
        "status": "Passed" if not errors else "Failed",
        "schemas": len(schemas),
        "inputs": validated,
        "errors": errors,
    }


def audit_performance(root=ROOT, *, check_git_history=True):
    """fixtures/performance/ のスキーマ・データセット・ベースライン・生成決定性を検証する。"""
    errors = []
    schemas = sorted(root.glob("performance/schemas/*.json"))
    for path in schemas:
        try:
            Draft202012Validator.check_schema(read(path))
        except Exception as error:
            errors.append(f"{path.relative_to(root)}: スキーマが不正です: {error}")

    pairs = [
        ("performance/datasets/*.json", "performance/schemas/dataset.schema.json"),
        ("performance/environments/*.json", "performance/schemas/environment.schema.json"),
        ("performance/benchmark-plan.json", "performance/schemas/benchmark-plan.schema.json"),
    ]
    validated = 0
    for pattern, schema_rel in pairs:
        paths = sorted(root.glob(pattern))
        if not paths:
            errors.append(f"{pattern}: 対象ファイルがありません")
            continue
        validator = Draft202012Validator(read(root / schema_rel))
        for path in paths:
            try:
                validator.validate(read(path))
                validated += 1
            except (ValueError, ValidationError) as error:
                errors.append(f"{path.relative_to(root)}: {str(error).splitlines()[0]}")

    datasets = {read(p)["datasetId"]: p for p in root.glob("performance/datasets/*.json")}
    plan = read(root / "performance/benchmark-plan.json")
    if not (root / "performance" / plan["environment"]).is_file():
        errors.append(f"環境マニフェストが存在しません: {plan['environment']}")
    if len({case["id"] for case in plan["cases"]}) != len(plan["cases"]):
        errors.append("benchmark-plan.json のケースIDが重複しています")
    if not all(case["dataset"] in datasets for case in plan["cases"]):
        errors.append("benchmark-plan.json に未定義のデータセット参照があります")

    environment = read(root / "performance" / plan["environment"])
    baseline_paths = sorted(root.glob("performance/baselines/*/*.json"))
    if not baseline_paths:
        errors.append("受入済みベースラインが存在しません: performance/baselines/*/*.json")
    result_validator = Draft202012Validator(
        read(root / "performance/schemas/run-result.schema.json"),
        format_checker=FormatChecker(),
    )
    baseline_summaries = []
    for path in baseline_paths:
        try:
            result = read(path)
            result_validator.validate(result)
            if path.parent.name != result["environmentId"]:
                raise ValueError(f"ディレクトリ名と environmentId が一致しません: {path}")
            if path.stem != result["coreCommit"]:
                raise ValueError(f"ファイル名と coreCommit が一致しません: {path}")
            commit = result["coreCommit"]
            if check_git_history:
                exists = subprocess.run(
                    ["git", "cat-file", "-e", f"{commit}^{{commit}}"],
                    cwd=root.parent, capture_output=True,
                )
                if exists.returncode != 0:
                    raise ValueError(f"ベースラインのコミットが存在しません: {commit}")
                ancestor = subprocess.run(
                    ["git", "merge-base", "--is-ancestor", commit, "HEAD"],
                    cwd=root.parent, capture_output=True,
                )
                if ancestor.returncode != 0:
                    raise ValueError(f"ベースラインのコミットが`HEAD`の祖先ではありません: {commit}")
            summary = PERFORMANCE_RUNNER.validate_accepted_baseline(
                result, plan, environment,
                {identifier: read(p) for identifier, p in datasets.items()},
            )
            summary["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            baseline_summaries.append(summary)
            validated += 1
        except (OSError, ValueError, KeyError, ValidationError, PERFORMANCE_RUNNER.BenchmarkError) as error:
            errors.append(f"{path.relative_to(root)}: {str(error).splitlines()[0]}")

    results = []
    with tempfile.TemporaryDirectory(prefix="bitz-benchmarks-") as temporary:
        for identifier, manifest in sorted(datasets.items()):
            runs = []
            try:
                for index in range(2):
                    command = [
                        sys.executable,
                        str(root / "performance/scripts/generate_fixture.py"),
                        str(manifest),
                        str(Path(temporary) / f"{identifier}-{index}"),
                    ]
                    runs.append(subprocess.check_output(command, text=True))
                if runs[0] != runs[1]:
                    errors.append(f"{identifier}: 2回の生成結果が一致しません")
                results.append(json.loads(runs[0]))
                mutated = copy.deepcopy(read(manifest))
                mutated["shape"]["specBytes"] += 1
                bad_manifest = Path(temporary) / f"{identifier}-bad.json"
                bad_manifest.write_text(json.dumps(mutated), encoding="utf-8")
                command = [
                    sys.executable,
                    str(root / "performance/scripts/generate_fixture.py"),
                    str(bad_manifest),
                    str(Path(temporary) / f"{identifier}-bad"),
                ]
                rejected = subprocess.run(command, capture_output=True, text=True)
                if rejected.returncode == 0 or "形状が一致しません" not in rejected.stderr:
                    errors.append(f"{identifier}: 壊した形状の期待値が拒否されませんでした")
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                errors.append(f"{identifier}: {str(error).splitlines()[0]}")

    return {
        "status": "Passed" if not errors else "Failed",
        "schemas": len(schemas),
        "inputs": validated,
        "datasets": results,
        "baselines": baseline_summaries,
        "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="性能基準と比較タスクの入力・受入ベースラインを検証する。")
    parser.parse_args(argv)
    perf = audit_performance(ROOT)
    comp = audit_comparison(ROOT)
    all_errors = perf["errors"] + comp["errors"]
    report = {
        "status": "Passed" if not all_errors else "Failed",
        "schemas": perf["schemas"] + comp["schemas"],
        "inputs": perf["inputs"] + comp["inputs"],
        "generationRunsPerDataset": 2,
        "shapeRejectionChecks": len(perf["datasets"]),
        "datasets": perf["datasets"],
        "baselines": perf["baselines"],
        "performance": {
            "status": perf["status"],
            "schemas": perf["schemas"],
            "inputs": perf["inputs"],
            "errors": perf["errors"],
        },
        "comparison": comp,
    }
    if all_errors:
        report["errors"] = all_errors
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if not all_errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
