#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Gate Cの実行・集約コマンド。

`run`はコミット済みHEADから新しいチェックアウトを作り、指定した環境のロールで全適合fixtureとCore単体試験を実行する。
`collect`は`minimum`と`reference`の2つの証跡を、失敗時に通さない扱いで照合し、対象コミットの新しいチェックアウトで
受入済みの性能ベースラインと固定SLO、および提案25のP0/P1 11件の個別の証跡を再監査する。
すべてが通過した場合だけGate Cを`Passed`とする。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests/bitz-core"))
sys.path.insert(0, str(ROOT / "fixtures/core"))

import gate_c
from cli_suites import SUITES, parse_json, run_cli_suites

CORE = "plugins/bitz-core"
UNIT_RUNNER = "tests/bitz-core/run_test_files.py"
# Core単体試験の手順が集める試験ファイルの置き場。unit の層（REQ-007 AC-13）も含め、`UNIT_RUNNER`の1回の実行で
# まとめて実行し、`testsRun`を1つの数として出す。各置き場の直下の`test_*.py`を集める（再帰しない）。
UNIT_TEST_DIRECTORIES = ("tests/bitz-core", "tests/unit/bitz-core")
REFERENCE_MANIFEST = Path("fixtures/core/performance/environments/core-1-reference.json")
BENCHMARK_AUDIT = "fixtures/core/validate_benchmarks.py"
PRIORITY_CLOSURE_AUDIT = "tests/bitz-core/priority_closure.py"


def git(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120)


def clean(cwd: Path) -> bool:
    result = git("status", "--porcelain", "--untracked-files=all", cwd=cwd)
    return result.returncode == 0 and result.stdout == ""


def checkout(commit: str, directory: Path) -> None:
    for args, cwd in ((("clone", "--quiet", "--no-checkout", str(ROOT), str(directory)), ROOT),
                      (("checkout", "--quiet", "--detach", commit), directory)):
        result = git(*args, cwd=cwd)
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or f"`git {args[0]}`が失敗しました")


def sha256(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_reference_manifest(cwd: Path) -> dict:
    return json.loads((cwd / REFERENCE_MANIFEST).read_text(encoding="utf-8"))


def load_definitions(directory: Path) -> dict:
    """実行元の import キャッシュを使わず、対象のクローンから試験定義を得る。"""
    result = subprocess.run(
        [sys.executable, "-I", "-B", str(Path(__file__).resolve().with_name("cli_suites.py"))],
        cwd=directory, capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError("対象コミットの試験定義を取得できません: " + result.stderr.strip().split("\n")[-1])
    definitions = parse_json(result.stdout)
    if not (isinstance(definitions, dict) and isinstance(definitions.get("fixtureIds"), list)
            and definitions["fixtureIds"] and isinstance(definitions.get("cliCounts"), dict)):
        raise ValueError("対象コミットの試験定義が不正です")
    return definitions


def load_target(commit: str) -> tuple[dict, dict]:
    with tempfile.TemporaryDirectory(prefix="bitz-gate-c-definitions-") as temporary:
        directory = Path(temporary) / "checkout"
        checkout(commit, directory)
        return load_reference_manifest(directory), load_definitions(directory)


def command_output(argv: list[str]) -> str:
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def platform_class(kernel: str) -> str:
    lowered = kernel.lower()
    if "microsoft" in lowered and "wsl2" in lowered:
        return "WSL2"
    return "native-linux"


def storage_class(source: str, host_platform_class: str) -> str:
    if host_platform_class == "WSL2":
        return "wsl2-virtual-disk"
    if not source.startswith("/dev/"):
        return "unknown"
    values = command_output(["lsblk", "-no", "ROTA", source]).split()
    if values and set(values) == {"0"}:
        return "local-ssd"
    if "1" in values:
        return "local-hdd"
    return "unknown"


def observed_host_environment(cwd: Path) -> dict:
    source = command_output(["findmnt", "-n", "-o", "SOURCE", "-T", str(cwd)])
    filesystem = command_output(["findmnt", "-n", "-o", "FSTYPE", "-T", str(cwd)])
    kernel = platform.release()
    host_platform_class = platform_class(kernel)
    try:
        ram_bytes = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (OSError, ValueError):
        ram_bytes = 0
    cgroup_v2 = (Path("/sys/fs/cgroup/cgroup.controllers").is_file()
                 and Path("/sys/fs/cgroup/cgroup.procs").is_file())
    return {
        "kernel": kernel,
        "cpuModel": cpu_model(),
        "logicalCores": os.cpu_count() or 0,
        "ramBytes": ram_bytes,
        "platformClass": host_platform_class,
        "storageClass": storage_class(source, host_platform_class),
        "filesystem": filesystem or "unknown",
        "memoryAccounting": "cgroup-v2-process-tree" if cgroup_v2 else "unsupported",
    }


def python_environment(uv: str, python_spec: str, cwd: Path) -> dict:
    program = (
        "import json,platform,sys;"
        "print(json.dumps({'python':platform.python_version(),"
        "'implementation':platform.python_implementation(),"
        "'system':platform.system(),'machine':platform.machine(),"
        "'executable':sys.executable},sort_keys=True))"
    )
    result = subprocess.run(
        [uv, "run", "--python", python_spec, "--no-project", "python", "-c", program],
        cwd=cwd, capture_output=True, text=True, timeout=120,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Python環境の観測に失敗しました")
    return json.loads(result.stdout)


def run_command(argv: list[str], cwd: Path, timeout: int) -> dict:
    environment = dict(os.environ)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    completed = subprocess.run(argv, cwd=cwd, env=environment, capture_output=True, timeout=timeout)
    return {"exitCode": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr}


def unit_test_count(stdout: bytes, stderr: bytes) -> int | None:
    text = (stdout + b"\n" + stderr).decode("utf-8", errors="replace")
    matched = re.search(r"Ran (\d+) tests? in ", text)
    return int(matched.group(1)) if matched else None


def unit_test_files(directory: Path) -> list[str]:
    """Core単体試験の手順が実行する試験ファイルを、`directory`からの相対パスで集める（REQ-007 AC-13）。

    `UNIT_TEST_DIRECTORIES`の各置き場の直下の`test_*.py`をすべて集め、パスの順に並べる。
    置き場に試験ファイルが1つもない場合と、ファイル名（stem）が置き場をまたいで重なる場合は`ValueError`を送出する。
    `UNIT_RUNNER`はモジュール名をファイルの stem から作るので、重なりを許すと試験の名前が区別できなくなる。
    """
    files: list[Path] = []
    for relative in UNIT_TEST_DIRECTORIES:
        found = sorted((directory / relative).glob("test_*.py"))
        if not found:
            raise ValueError(f"Core単体試験の試験ファイルが`{relative}`にありません")
        files.extend(found)
    seen: dict[str, Path] = {}
    for path in files:
        if path.stem in seen:
            raise ValueError(
                f"Core単体試験のファイル名が重なっています: "
                f"{seen[path.stem].relative_to(directory).as_posix()}、{path.relative_to(directory).as_posix()}")
        seen[path.stem] = path
    return sorted(path.relative_to(directory).as_posix() for path in files)


def run_evidence(role: str, environment_id: str, python_spec: str) -> tuple[dict, list[str]]:
    errors: list[str] = []
    uv = shutil.which("uv")
    head = git("rev-parse", "--verify", "HEAD")
    commit = head.stdout.strip() if head.returncode == 0 else None
    if not clean(ROOT):
        errors.append("作業ツリーにコミットされていない変更があります")
    if uv is None:
        errors.append("`uv`が見つかりません")
    if commit is None:
        errors.append("`HEAD`のコミットがありません")

    evidence = {
        "schemaVersion": 1,
        "commit": commit,
        "role": role,
        "environmentId": environment_id,
        "referenceManifestSha256": None,
        "requestedPython": python_spec,
        "checkoutId": uuid.uuid4().hex,
        "cleanBefore": False,
        "cleanAfter": False,
        "environment": {},
        "conformance": {},
        "cliSuites": {},
        "unit": {},
        "errors": errors,
    }
    if errors:
        return evidence, errors

    try:
        with tempfile.TemporaryDirectory(prefix=f"bitz-gate-c-{role}-") as temporary:
            directory = Path(temporary) / "checkout"
            checkout(commit, directory)
            evidence["cleanBefore"] = clean(directory)
            evidence["environment"] = python_environment(uv, python_spec, directory)
            evidence["environment"]["git"] = subprocess.check_output(
                ["git", "--version"], text=True, timeout=30).strip()
            evidence["environment"].update(observed_host_environment(directory))

            if role == "reference":
                manifest = load_reference_manifest(directory)
                evidence["referenceManifestSha256"] = gate_c.manifest_digest(manifest)
                if environment_id != manifest.get("environmentId"):
                    errors.append("`environmentId`が基準環境のマニフェストと一致しません")
                try:
                    gate_c.validate_reference_environment(evidence["environment"], manifest)
                except ValueError as error:
                    errors.append(str(error))
                if errors:
                    evidence["cleanAfter"] = clean(directory)
                    if not evidence["cleanBefore"] or not evidence["cleanAfter"]:
                        errors.append("新しいチェックアウトが実行前後でクリーンではありません")
                    evidence["errors"] = errors
                    return evidence, errors

            conformance = run_command(
                [uv, "run", "--python", python_spec, "fixtures/core/run_conformance.py",
                 "--core", CORE, "--step", "5"],
                directory, 1200,
            )
            try:
                report = json.loads(conformance["stdout"])
            except (ValueError, UnicodeDecodeError):
                report = None
                errors.append("適合試験の標準出力がJSONではありません")
            evidence["conformance"] = {
                "exitCode": conformance["exitCode"],
                "report": report,
                "stderrSha256": sha256(conformance["stderr"]),
            }
            if conformance["exitCode"] != 0:
                errors.append("適合試験が成功しませんでした")

            definitions = load_definitions(directory)
            results = run_cli_suites(uv, directory, 900, python_spec=python_spec)
            evidence["cliSuites"] = dict(zip(SUITES, results, strict=True))
            try:
                gate_c.validate_cli_suites(evidence["cliSuites"], definitions["cliCounts"])
            except ValueError as error:
                errors.append(str(error))

            tests = unit_test_files(directory)
            unit = run_command(
                [uv, "run", "--python", python_spec, "--project", CORE, "python",
                 UNIT_RUNNER, *tests],
                directory, 900,
            )
            count = unit_test_count(unit["stdout"], unit["stderr"])
            evidence["unit"] = {
                "exitCode": unit["exitCode"],
                "testsRun": count,
                "stdoutSha256": sha256(unit["stdout"]),
                "stderrSha256": sha256(unit["stderr"]),
            }
            if unit["exitCode"] != 0 or count is None:
                errors.append("Core単体試験が成功しませんでした")
            evidence["cleanAfter"] = clean(directory)
            if not evidence["cleanBefore"] or not evidence["cleanAfter"]:
                errors.append("新しいチェックアウトが実行前後でクリーンではありません")
    except (OSError, RuntimeError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        errors.append(str(error).split("\n")[0])
    evidence["errors"] = errors
    return evidence, errors


def run_performance_evidence(commit: str) -> tuple[dict, list[str]]:
    """対象コミットの新しいチェックアウトで受入済みの性能ベースラインを再監査する。"""
    errors: list[str] = []
    uv = shutil.which("uv")
    evidence = {
        "schemaVersion": 1,
        "commit": commit,
        "checkoutId": uuid.uuid4().hex,
        "cleanBefore": False,
        "cleanAfter": False,
        "exitCode": None,
        "report": None,
        "stdoutSha256": None,
        "stderrSha256": None,
        "errors": errors,
    }
    if uv is None:
        errors.append("`uv`が見つかりません")
        return evidence, errors
    try:
        with tempfile.TemporaryDirectory(prefix="bitz-gate-c-performance-") as temporary:
            directory = Path(temporary) / "checkout"
            checkout(commit, directory)
            evidence["cleanBefore"] = clean(directory)
            audit = run_command([uv, "run", BENCHMARK_AUDIT], directory, 600)
            evidence["exitCode"] = audit["exitCode"]
            evidence["stdoutSha256"] = sha256(audit["stdout"])
            evidence["stderrSha256"] = sha256(audit["stderr"])
            try:
                evidence["report"] = json.loads(audit["stdout"])
            except (ValueError, UnicodeDecodeError):
                errors.append("性能ベースラインの監査の標準出力がJSONではありません")
            if audit["exitCode"] != 0:
                errors.append("性能ベースラインの監査が成功しませんでした")
            evidence["cleanAfter"] = clean(directory)
            if not evidence["cleanBefore"] or not evidence["cleanAfter"]:
                errors.append("性能ベースラインの監査の新しいチェックアウトが実行前後でクリーンではありません")
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        errors.append(str(error).split("\n")[0])
    evidence["errors"] = errors
    return evidence, errors


def run_priority_closure_evidence(commit: str) -> tuple[dict, list[str]]:
    """対象コミットの新しいチェックアウトでP0/P1 11件の対応の証跡を再監査する。"""
    errors: list[str] = []
    uv = shutil.which("uv")
    evidence = {
        "schemaVersion": 1,
        "commit": commit,
        "checkoutId": uuid.uuid4().hex,
        "cleanBefore": False,
        "cleanAfter": False,
        "exitCode": None,
        "report": None,
        "stdoutSha256": None,
        "stderrSha256": None,
        "errors": errors,
    }
    if uv is None:
        errors.append("`uv`が見つかりません")
        return evidence, errors
    try:
        with tempfile.TemporaryDirectory(prefix="bitz-gate-c-priority-") as temporary:
            directory = Path(temporary) / "checkout"
            checkout(commit, directory)
            evidence["cleanBefore"] = clean(directory)
            audit = run_command([uv, "run", PRIORITY_CLOSURE_AUDIT], directory, 300)
            evidence["exitCode"] = audit["exitCode"]
            evidence["stdoutSha256"] = sha256(audit["stdout"])
            evidence["stderrSha256"] = sha256(audit["stderr"])
            try:
                evidence["report"] = json.loads(audit["stdout"])
            except (ValueError, UnicodeDecodeError):
                errors.append("P0/P1閉包監査の標準出力がJSONではありません")
            if audit["exitCode"] != 0:
                errors.append("P0/P1閉包監査が成功しませんでした")
            evidence["cleanAfter"] = clean(directory)
            if not evidence["cleanBefore"] or not evidence["cleanAfter"]:
                errors.append("P0/P1閉包監査の新しいチェックアウトが実行前後でクリーンではありません")
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        errors.append(str(error).split("\n")[0])
    evidence["errors"] = errors
    return evidence, errors


def write_json(value: dict, output: str | None) -> None:
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if output:
        Path(output).write_text(text, encoding="utf-8")
    else:
        print(text, end="")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Gate Cの実行・集約コマンド。")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="1環境の新しいチェックアウトの証跡を作る")
    run.add_argument("--role", required=True, choices=gate_c.ROLES)
    run.add_argument("--environment-id", required=True)
    run.add_argument("--python", required=True, dest="python_spec")
    run.add_argument("--output")
    collect = commands.add_parser(
        "collect", help="`minimum`・`reference`と受入済みの性能ベースラインの証跡を集約する")
    collect.add_argument("--input", required=True, action="append")
    collect.add_argument("--commit")
    collect.add_argument("--output")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.command == "run":
        evidence, errors = run_evidence(args.role, args.environment_id, args.python_spec)
        write_json(evidence, args.output)
        return 0 if not errors else 1

    commit = args.commit
    if commit is None:
        head = git("rev-parse", "--verify", "HEAD")
        commit = head.stdout.strip() if head.returncode == 0 else ""
    try:
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ValueError("対象コミットが40桁SHAではありません")
        rows = [parse_json(Path(path).read_text(encoding="utf-8")) for path in args.input]
        manifest, definitions = load_target(commit)
        performance, performance_errors = run_performance_evidence(commit)
        if performance_errors:
            raise RuntimeError(performance_errors[0])
        priority_closure, priority_errors = run_priority_closure_evidence(commit)
        if priority_errors:
            raise RuntimeError(priority_errors[0])
        report = gate_c.collect(rows, commit=commit, fixture_ids=definitions["fixtureIds"],
                                cli_counts=definitions["cliCounts"],
                                reference_manifest=manifest,
                                performance_evidence=performance,
                                priority_closure_evidence=priority_closure)
    except (OSError, RuntimeError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        report = {"schemaVersion": 1, "commit": commit, "gateC": "Failed",
                  "gateCFoundation": "Failed", "gateCPerformance": "Failed",
                  "gateCPriorityClosure": "Failed",
                  "errors": [str(error).split("\n")[0]]}
        write_json(report, args.output)
        return 1
    write_json(report, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
