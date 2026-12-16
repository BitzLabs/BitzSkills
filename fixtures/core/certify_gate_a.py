#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Gate A の認定コマンド（ADR-094）。

コミット済みの `HEAD` から独立したクローンを 2 つ作り、双方で
`uv run fixtures/core/validate_conformance.py`（終了コード 0・エラー 0・レポート完全一致）および
`uv run fixtures/core/run_fixture_tests.py`（終了コード 0）を検証する。
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CERTIFIED = "full Gate A fresh-checkout repeatability"
CHECKOUTS = 2
CONFORMANCE = ["fixtures/core/validate_conformance.py"]
FIXTURE_TESTS = ["fixtures/core/run_fixture_tests.py"]


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd or ROOT, capture_output=True, text=True, timeout=120)


def worktree_errors():
    """作業ツリーが `HEAD` と同じであることを確かめる。未追跡のファイルも変更として数える。"""
    status = git("status", "--porcelain", "--untracked-files=all")
    if status.returncode != 0:
        return [status.stderr.strip() or "`git status`が失敗しました"]
    return ["作業ツリーにコミットされていない変更があります"] if status.stdout else []


def checkout(commit, directory):
    for args, cwd in (
        (("clone", "--quiet", "--no-checkout", str(ROOT), str(directory)), ROOT),
        (("checkout", "--quiet", "--detach", commit), directory),
    ):
        completed = git(*args, cwd=cwd)
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or f"`git {args[0]}`が失敗しました")


def run(uv, script, cwd, timeout):
    completed = subprocess.run([uv, "run", *script], cwd=cwd, capture_output=True, timeout=timeout)
    return {"exitCode": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr}


def stderr_tail(result):
    lines = [line.strip() for line in (result.get("stderr") or b"").decode("utf-8", "replace").splitlines() if line.strip()]
    return f"（{lines[-1]}）" if lines else ""


def judge(conformance, fixture_tests):
    """独立 2 クローンでの監査レポート一致と単体試験通過を判定する。空なら認定できる。"""
    errors = []
    if len(conformance) != CHECKOUTS or len(fixture_tests) != CHECKOUTS:
        return [f"チェックアウトは{CHECKOUTS}つ必要です"]
    compared = []
    for index, result in enumerate(conformance, 1):
        try:
            report = json.loads(result["stdout"])
            failed = sorted(name for name, check in report["checks"].items() if check.get("errors"))
            pending = report["pending"]
            status = report["status"]
        except (ValueError, KeyError, TypeError, AttributeError):
            errors.append(f"監査{index}: レポートの形式が不正です{stderr_tail(result)}")
            continue
        compared.append(json.dumps(report, ensure_ascii=False, sort_keys=True))
        writes = report["checks"].get("write_vectors", {})
        if (
            writes.get("status") != "Passed"
            or writes.get("errors") != []
            or type(writes.get("cases")) is not int
            or writes["cases"] < 21
        ):
            errors.append(f"監査{index}: 書込み操作の試験ベクトル21件以上の合格を確認できません")
        if failed:
            errors.append(f"監査{index}: エラーのある検査があります（{', '.join(failed)}）")
        if pending:
            errors.append(f"監査{index}: 未完了の証拠があります（{', '.join(pending)}）")
        if status != "Passed":
            errors.append(f"監査{index}: status が Passed ではありません（{status}）")
        if result["exitCode"] != 0:
            errors.append(f"監査{index}: 終了コードが0ではありません（{result['exitCode']}）")
    if len(compared) == CHECKOUTS and len(set(compared)) != 1:
        errors.append("監査のレポートがチェックアウト間で一致しません")
    for index, test_result in enumerate(fixture_tests, 1):
        if test_result["exitCode"] != 0:
            errors.append(f"単体試験{index}: 終了コードが0ではありません{stderr_tail(test_result)}")
    return errors


def version(argv):
    completed = subprocess.run(argv, capture_output=True, text=True, timeout=30)
    return completed.stdout.strip() if completed.returncode == 0 else None


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Gate A の認定コマンド（独立 2 クローン再現性検証）。")
    parser.parse_args(argv)
    uv = shutil.which("uv")
    errors = worktree_errors()
    if uv is None:
        errors.append("`uv`が見つかりません")
    head = git("rev-parse", "--verify", "HEAD")
    if head.returncode != 0:
        errors.append("`HEAD`のコミットがありません")
    commit = head.stdout.strip() or None
    conformance = []
    fixture_tests = []
    if not errors:
        try:
            with tempfile.TemporaryDirectory(prefix="bitz-gate-a-") as temporary:
                for index in range(CHECKOUTS):
                    directory = Path(temporary) / f"checkout{index}"
                    checkout(commit, directory)
                    conformance.append(run(uv, CONFORMANCE, directory, 600))
                    fixture_tests.append(run(uv, FIXTURE_TESTS, directory, 300))
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            errors.append(str(error).split("\n")[0])
        else:
            errors = judge(conformance, fixture_tests)
    report = {
        "commit": commit,
        "gateA": "Allowed" if not errors else "Blocked",
        "certifies": CERTIFIED,
        "coreExecution": "Not run",
        "conformance": [{"exitCode": result["exitCode"], "reportSha256": sha256(result["stdout"])} for result in conformance],
        "fixtureTests": [{"exitCode": result["exitCode"]} for result in fixture_tests],
        "environment": {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "uv": version([uv, "--version"]) if uv else None,
            "git": version(["git", "--version"]),
            "system": f"{platform.system()} {platform.machine()}",
        },
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
