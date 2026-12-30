"""Core の呼び出し（spec/01_共通契約.md §4）。Core の公開の CLI と JSON の結果だけを使い、Core を import しない。"""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import __version__
from bitz_sdd.core_argv import DEFAULT_CORE, parse_core_argv
from bitz_sdd.diagnostics import Collector

CORE_ENVIRONMENT = "BITZ_SDD_CORE"
PLUGIN_NAME = "bitz-sdd"
# 必要な Core の API の範囲（plugins/bitz-sdd/core-compatibility.json の coreApi と同じ。ADR-091 の Decision 6）
REQUIRED_CORE_API = "^1.0"
PASSING_CHECK_STATUSES = ("passed", "passed_with_warnings")


def core_argv(environment: Mapping[str, str]) -> list[str] | None:
    """`BITZ_SDD_CORE` が空白以外の文字を含めば POSIX 規則で分割した argv、未設定・空白のみなら PATH の `bitz`、構文誤り等は None（§4.1）。"""
    result = parse_core_argv(environment.get(CORE_ENVIRONMENT))
    return None if result.argv is None else list(result.argv)


@dataclass(frozen=True)
class CoreOutput:
    """Core の終了コードと、標準出力と標準エラー出力のバイト列。"""

    exit_code: int  # シグナルで終わった場合は負
    stdout: bytes
    stderr: bytes


def run_core(argv: list[str], cwd: Path) -> CoreOutput | None:
    """シェルを介さずに起動する。起動できなければ None。"""
    try:
        result = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True)
    except (OSError, ValueError):
        return None
    return CoreOutput(result.returncode, result.stdout, result.stderr)


def _run_json(argv: list[str], cwd: Path) -> dict[str, Any] | None:
    """起動して、標準出力を JSON のオブジェクトとして読む。起動できないか読めなければ None。"""
    output = run_core(argv, cwd)
    if output is None:
        return None
    try:
        data = json.loads(output.stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def doctor_ok(argv: list[str], cwd: Path) -> bool:
    """`doctor --plugin` の `checks` の `plugin` の項目が `passed` か（§4.2 の1）。doctor の終了コードは見ない。"""
    data = _run_json(
        argv
        + [
            "doctor",
            "--plugin",
            PLUGIN_NAME,
            "--plugin-version",
            __version__,
            "--require-core-api",
            REQUIRED_CORE_API,
            "--format",
            "json",
        ],
        cwd,
    )
    if data is None:
        return False
    checks = data.get("checks")
    if not isinstance(checks, list):
        return False
    plugin_checks = [item for item in checks if isinstance(item, dict) and item.get("name") == "plugin"]
    return bool(plugin_checks) and all(item.get("status") == "passed" for item in plugin_checks)


def compatible_core(environment: Mapping[str, str], root: Path, collector: Collector) -> list[str] | None:
    """互換の Core の argv（§4.2 の1）。構文誤り・起動不能・非互換なら、診断を加えて None を返す。"""
    result = parse_core_argv(environment.get(CORE_ENVIRONMENT))
    if result.argv is None:
        collector.add("EXT-CORE-UNAVAILABLE", None, result.error or "BITZ_SDD_CORE を解釈できない")
        return None
    argv = list(result.argv)
    if not doctor_ok(argv, root):
        collector.add("EXT-CORE-UNAVAILABLE", None, "Core を起動できないか、Core が bitz-sdd と互換でない")
        return None
    return argv


def check_result(argv: list[str], cwd: Path, base: str | None) -> bool | None:
    """`check --full` の状態が通過状態なら True、そうでなければ False。起動できないか JSON を読めなければ None（§4.2 の2、08 §5）。"""
    command = argv + ["check", "--full", "--format", "json"]
    if base is not None:
        command += ["--base", base]
    data = _run_json(command, cwd)
    return None if data is None else data.get("status") in PASSING_CHECK_STATUSES


def check_all_workspaces_result(argv: list[str], cwd: Path) -> bool | None:
    """`check --all-workspaces` の状態が通過状態なら True、そうでなければ False。起動できないか JSON を読めなければ None（13_doc_build §7.2 の2）。"""
    command = argv + ["check", "--all-workspaces", "--format", "json"]
    data = _run_json(command, cwd)
    return None if data is None else data.get("status") in PASSING_CHECK_STATUSES


def run_json(argv: list[str], cwd: Path) -> dict[str, Any] | None:
    """Core コマンドを起動して、標準出力を JSON のオブジェクトとして読む。起動できないか読めなければ None。"""
    return _run_json(argv, cwd)
