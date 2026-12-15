#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""全 fixture 系統（core / bitz-sdd / quality）の読取り専用監査を一括実行する統一入口。

いずれの監査も実装（bitz / bitz-sdd / モデル）を起動せず、fixture データと契約の整合性だけを検証する。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

TARGETS = ("core", "bitz-sdd", "quality")


def _command_for(uv: str, target: str, jobs: int | None) -> list[str]:
    if target == "core":
        cmd = [uv, "run", "fixtures/core/validate_conformance.py"]
        if jobs is not None:
            cmd.extend(["--jobs", str(jobs)])
        return cmd
    if target == "bitz-sdd":
        cmd = [uv, "run", "fixtures/bitz-sdd/validate_fixtures.py"]
        if jobs is not None:
            cmd.extend(["--jobs", str(jobs)])
        return cmd
    if target == "quality":
        return [uv, "run", "fixtures/quality/validate_fixtures.py"]
    raise ValueError(f"unknown target: {target}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="fixtures/ 配下の全系統（core / bitz-sdd / quality）の静的監査を一括実行する。")
    parser.add_argument(
        "--target",
        choices=("all", *TARGETS),
        default="all",
        help="実行対象（既定: all）",
    )
    parser.add_argument("--jobs", type=int, default=None, help="並列ワーカー数（core / bitz-sdd へ転送）")
    args = parser.parse_args(argv)

    uv = shutil.which("uv")
    if uv is None:
        print(json.dumps({"status": "Failed", "errors": ["`uv` が見つかりません"]}, ensure_ascii=False, indent=2))
        return 1

    selected = TARGETS if args.target == "all" else (args.target,)
    results: dict[str, dict] = {}
    overall_ok = True

    for target in selected:
        cmd = _command_for(uv, target, args.jobs)
        completed = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, timeout=600)
        ok = completed.returncode == 0
        if not ok:
            overall_ok = False
        entry: dict = {"exitCode": completed.returncode, "status": "Passed" if ok else "Failed"}
        if not ok:
            stderr_tail = completed.stderr.strip().splitlines()[-10:] if completed.stderr else []
            stdout_tail = completed.stdout.strip().splitlines()[-10:] if completed.stdout else []
            if stderr_tail:
                entry["stderrTail"] = stderr_tail
            if stdout_tail:
                entry["stdoutTail"] = stdout_tail
        results[target] = entry

    summary = {
        "status": "Passed" if overall_ok else "Failed",
        "targets": results,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
