"""Gate B・C 共通の追加 CLI 適合試験（ADR-105）。"""
import json
import os
from pathlib import Path
import subprocess
import sys

CORE_SOURCE = "plugins/bitz-core"
SUITES = ("write", "verify_aux", "index")


def parse_json(text):
    return json.loads(text, object_pairs_hook=_unique_fields)


def _unique_fields(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError("JSONのキーが重複しています")
        fields[key] = value
    return fields


def run_cli_suites(uv, directory, timeout, *, python_spec=None):
    """当該クローンに一度だけ導入した CLI を、同じクローンの各試験へ渡す。"""
    python = ["--python", python_spec] if python_spec else []
    project_env = directory.absolute() / CORE_SOURCE / ".venv"
    bitz = project_env / "bin" / "bitz"
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(project_env)}
    env.pop("PYTHONPATH", None)
    install = subprocess.run([uv, "sync", "--locked", *python, "--project", CORE_SOURCE], cwd=directory,
                             capture_output=True, timeout=timeout, env=env)
    if install.returncode != 0:
        failure = {"exitCode": None, "error": f"Coreの導入が終了コード{install.returncode}で失敗しました"}
        return failure, failure, failure

    def run(suite):
        completed = subprocess.run([uv, "run", *python, f"fixtures/core/{suite}/runner.py", "--bitz", str(bitz)],
                                   cwd=directory, capture_output=True, timeout=timeout, env=env)
        try:
            report = parse_json(completed.stdout.decode("utf-8"))
        except (ValueError, RecursionError):
            return {"exitCode": completed.returncode, "error": "試験の結果JSONの形式が不正です"}
        return {"exitCode": completed.returncode, "report": report}

    return tuple(run(suite) for suite in SUITES)


def suite_count(root, suite):
    path = root / "fixtures/core" / suite / "vectors.json"
    vectors = parse_json(path.read_text(encoding="utf-8"))
    if not isinstance(vectors, list) or not vectors:
        raise ValueError(f"{suite} の試験一覧が不正です")
    if suite != "write":
        return len(vectors)
    from write import additional
    if errors := additional.validate():
        raise ValueError(errors[0])
    return len(vectors) + sum(1 for _ in additional.cases())


def validate_result(suite, result, expected):
    if not isinstance(result, dict) or set(result) != {"exitCode", "report"}:
        if isinstance(result, dict) and result.get("error"):
            raise ValueError(f"{suite}: {result['error']}")
        raise ValueError(f"{suite} の証跡の形式が不正です")
    if type(result["exitCode"]) is not int or result["exitCode"] != 0:
        raise ValueError(f"{suite} の終了コードが整数の0ではありません")
    count, failures, empty = (("count", "failures", {}) if suite == "write"
                              else ("cases", "errors", []))
    report = result["report"]
    if not (type(expected) is int and expected > 0 and isinstance(report, dict)
            and set(report) == {"status", count, failures} and report["status"] == "Passed"
            and type(report[count]) is int and report[count] == expected and report[failures] == empty):
        raise ValueError(f"{suite} の{expected}件すべての合格を確認できません")


if __name__ == "__main__":
    # Gate C の対象コミットの定義だけを別プロセスで読み込む。
    root = Path.cwd()
    sys.path.insert(0, str(root / "fixtures/core"))
    from conformance.selection import step_ids
    print(json.dumps({"fixtureIds": step_ids(5),
                      "cliCounts": {suite: suite_count(root, suite) for suite in SUITES}}))
