#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "ruamel.yaml==0.19.1", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""ADR-101・102 の補助操作と通常の verify を独立した Git リポジトリで照合する。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parent))
from conformance.harness import differences, git, snapshot


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


VECTORS = read_json(HERE / "vectors.json")
SCHEMAS = HERE.parents[2] / "docs/03.詳細設計/schemas"
RESULT = read_json(SCHEMAS / "result.schema.json")
AUX = read_json(SCHEMAS / "verify-aux.schema.json")
VALIDATOR = Draft202012Validator(
    AUX, registry=Registry().with_resource("result.schema.json", Resource.from_contents(RESULT))
)
# テスト側の記録。コマンド結果を信用せず、起動順と実引数を観測する。
RECORDER = """import json
from pathlib import Path
import sys
root = Path.cwd()
while not (root / ".git").is_dir():
    if root == root.parent:
        raise RuntimeError("outside fixture")
    root = root.parent
with (root / "runs").open("a") as log:
    print(json.dumps([str(Path.cwd().relative_to(root)), *sys.argv[1:]]), file=log)
if sys.argv[2] == "signal":
    import signal
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    signal.raise_signal(signal.SIGTERM)
sys.exit(int(sys.argv[2]))
"""


def put(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


PARTIAL = {"partial-pass", "partial-fail", "partial-signal", "partial-none", "partial-shared", "partial-multi"}


def workspace(root, owner, setup):
    """03_verify §4・5・7・10。対象ごとの割当てと所有者を変えて継続単位を観測する。"""
    catalog = ""
    if setup in ("multi", "partial-multi") and owner == "root":
        catalog = "multiWorkspace:\n  members:\n    - id: api\n      path: api\n"
    executable = "./absent" if setup == "missing-exe" or setup in PARTIAL else "python3"
    unit = "./absent-unit" if setup == "partial-none" else "python3"
    outcome = {"partial-fail": "1", "partial-signal": "signal"}.get(setup, "0")
    code = 0 if setup == "green" else 1
    put(root, ".spec/bitz.yaml", f"""schemaVersion: "1.0"
earsAi: "1.0"
workspace:
  id: {owner}
{catalog}verify:
  timeoutSeconds: 20
  commands:
    unit: ["{unit}", run.py, "{owner}::unit", "{outcome}", "{{tests}}"]
    integration:
      cwd: project
      argv: ["{executable}", run.py, "{owner}::integration", "{code}"]
    unused: [python3, run.py]
""")
    put(root, ".spec/reports/keep.json", "{}")
    put(root, "run.py", RECORDER)
    put(root, "project/run.py", RECORDER)
    if setup == "empty":
        return
    assignments = {
        "REQ-001": [("integration", "project/test.cs"), ("integration", "project/other.cs")],
        "REQ-002": [("unit", "z.py"), ("unit", "a.py")],
    }
    if setup in PARTIAL:
        assignments = {"REQ-001": [("integration", "project/test.cs"), ("unit", "a.py")]}
        if setup == "partial-shared":
            assignments["REQ-002"] = [("integration", "project/other.cs"), ("unit", "z.py")]
        if setup == "partial-multi" and owner == "root":
            assignments["REQ-001"] = []
    if setup == "uncovered":
        assignments["REQ-001"] = []
    for req, entries in assignments.items():
        statement = ("root::" if setup == "partial-multi" else "") + req + ":AC-01"
        tests = "tests:\n" if entries else ""
        for name, path in entries:
            put(root, path, "")
            tests += f"  - path: {path}\n    covers: [{statement}]\n    command: {name}\n"
        if setup == "partial-multi" and owner == "api":
            put(root, ".spec/technical/TECH-001.md", f"""---
id: TECH-001
title: API側の認証
status: approved
relations:
  refines: [{statement}]
{tests}---
# TECH-001 API側の認証

## Context

API側の認証方針を定める。
""")
            continue
        put(root, f".spec/requirements/{req}-login.md", f"""---
id: {req}
title: ログイン
status: approved
{tests}---
# {req} ログイン

## Intent

登録済み利用者がログインできる。

## Acceptance Criteria

- [{req}:AC-01] [ACTOR:AuthService] [WHEN] 有効な認証情報を受信した場合 [MUST] [THEN] access tokenを1件発行する。

## Verification

自動試験で確認する。
""")


def expected_run(binding, setup):
    owner, name = binding.split("::")
    base = Path("." if owner == "root" else owner)
    if setup in PARTIAL and name == "unit":
        code = {"partial-signal": "signal", "partial-fail": "1"}.get(setup, "0")
        return [str(base), binding, code, "a.py"] + (["z.py"] if setup == "partial-shared" else [])
    if name == "unit":
        return [str(base), binding, "0", "a.py", "z.py"]
    return [str(base / "project"), binding, "0" if setup == "green" else "1"]


def equal(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: {actual!r} != {expected!r}")


def check_aux(case, data):
    """06_verifyの補助操作 §1〜3。ベクトルの起動期待値と全割当てを別々に照合する。"""
    error = next(VALIDATOR.iter_errors(data), None)
    if error:
        raise ValueError(error.message)
    args, setup = case["args"], case.get("setup")
    names = sorted({args[i+1] for i, arg in enumerate(args) if arg == "--command"})
    equal("operation", data["operation"], "verify-plan" if "--dry-run" in args else "verify-selected")
    equal("requestedCommands", data["requestedCommands"], names)
    scope = "all-workspaces" if "--all-workspaces" in args else "selected" if "REQ-002" in args else "all"
    equal("scope", data["scope"], scope)
    owners = ["root", "api"] if scope == "all-workspaces" else ["api"] if "--workspace" in args else ["root"]
    targets = {}
    ids = []
    for owner in owners:
        for req, name in (("REQ-001", "integration"), ("REQ-002", "unit")):
            if setup == "empty" or (scope == "selected" and req != "REQ-002"):
                continue
            key = owner + "::" + req if setup == "multi" else req
            binding = owner + "::" + name
            targets[key] = [] if name == "integration" and setup in ("missing-exe", "uncovered") else [binding]
            if name != "integration" or setup != "uncovered":
                ids.append(binding)
    actual = data["targetResults"]
    equal("target count", len(actual), len(targets))
    equal("targetResults", {t["target"]: t["bindingRefs"] for t in actual}, targets)
    equal("bindings", [b["id"] for b in data["bindings"]], ids)
    equal("commands", [c["bindingId"] for c in data["commands"]], case["runs"])
    for b in data["bindings"]:
        binding = b["id"]
        unit = binding.endswith("::unit")
        equal("selected", b["selected"], not names or binding.split("::")[1] in names)
        run = expected_run(binding, setup)
        status = "passed" if run[2] == "0" else "failed"
        equal("execution", b["execution"], status if binding in case["runs"] else "not_started")
        equal("cwd", b["cwd"], "." if unit else "project")
        exe = "./absent" if setup == "missing-exe" and not unit else "python3"
        equal("argv", b["argv"], [exe, "run.py", *run[1:]])
        equal("timeout", b["timeoutSeconds"], 7 if "--timeout" in args else 20)
    for cmd in data["commands"]:
        equal("termination", cmd["termination"], "exit")
        code = int(expected_run(cmd["bindingId"], setup)[2])
        equal("exitCode", cmd["exitCode"], code)
        equal("status", cmd["status"], "failed" if code else "passed")
    codes = [d["code"] for d in data["diagnostics"]]
    if "diagnostic" in case and case["diagnostic"] not in codes:
        raise ValueError(f"期待した診断がない {codes}")
    selection = [d for d in data["diagnostics"] if d["code"] in
                 ("SPEC-VERIFY-UNKNOWN-001", "SPEC-VERIFY-UNASSIGNED-001")]
    expected = {"U07": "missing", "U08": "unused"}.get(case["id"])
    equal("選択診断件数", len(selection), int(expected is not None))
    if expected and expected not in selection[0]["summary"]:
        raise ValueError("選択診断に名前がない")


def check_partial(case, data):
    """ADR-102。参照、計画、実行、診断の各一覧を独立に照合する。"""
    setup, args = case["setup"], case["args"]
    multi = setup == "partial-multi"
    owner = "api" if multi else "root"
    unit = owner + "::unit"
    scope = "all-workspaces" if "--all-workspaces" in args else "selected" if "REQ-001" in args else "all"
    plan = "--dry-run" in args
    aux = plan or "--command" in args
    (VALIDATOR if aux else Draft202012Validator(RESULT)).validate(data)
    equal("scope", data["scope"], scope)
    equal("operation", data["operation"], "verify-plan" if plan else "verify-selected" if aux else "verify")
    equal("status", data["status"], case["status"])

    # 全体操作では依頼側の REQ と所有側の TECH が同じ二つの割当てを共有する。
    targets = ["root::REQ-001" if multi else "REQ-001"]
    if scope == "all-workspaces":
        targets.append("api::TECH-001")
    if setup == "partial-shared":
        targets.append("REQ-002")
    refs = [] if setup == "partial-none" else [unit]
    groups = [data]
    if not aux and scope == "all-workspaces":
        groups = data["workspaces"]
        equal("所有者", [w["id"] for w in groups], ["root", "api"])
        equal("全体診断", data["diagnostics"], [])
        equal("依頼側診断", groups[0]["diagnostics"], [])
        equal("依頼側コマンド", groups[0]["commands"], [])
    for i, group in enumerate(groups):
        wanted = targets if len(groups) == 1 else [targets[i]]
        equal("対象", sorted(t["target"] for t in group["targetResults"]), sorted(wanted))
        equal("所有者の状態", group["status"], case["status"])
        for target in group["targetResults"]:
            equal("bindingRefs", target["bindingRefs"], refs)
            if not aux:
                equal("対象の状態", target["status"], case["status"])
                equal("対象の診断", target["diagnostics"], [])

    result = groups[-1]
    expected = [("SPEC-VERIFY-BLOCKED-001", "blocked")] * (2 if not refs else 1)
    if setup == "partial-signal" and case["runs"]:
        expected.append(("SPEC-VERIFY-COMMAND-001", "error"))
    diagnostics = result["diagnostics"]
    equal("診断と件数", sorted((d["code"], d["resultStatus"]) for d in diagnostics), expected)
    for d in diagnostics:
        equal("発生元", (d["severity"], d["source"]["kind"]), ("error", "environment"))

    run = expected_run(unit, setup)
    status = {"0": "passed", "1": "failed", "signal": "error"}[run[2]]
    argv = ["python3" if refs else "./absent-unit", "run.py", *run[1:]]
    if aux:
        names = [args[args.index("--command")+1]] if "--command" in args else []
        equal("requestedCommands", data["requestedCommands"], names)
        blocked = owner + "::integration"
        equal("全割当て", data["bindings"], [
            {"id": blocked, "selected": not names or "integration" in names,
             "execution": "not_started", "argv": ["./absent", "run.py", blocked, "1"],
             "cwd": "project", "timeoutSeconds": 20},
            {"id": unit, "selected": not names or "unit" in names,
             "execution": status if case["runs"] else "not_started", "argv": argv,
             "cwd": ".", "timeoutSeconds": 20},
        ])
    equal("commands", [c["bindingId"] for c in result["commands"]], case["runs"])
    for cmd in result["commands"]:
        signal = run[2] == "signal"
        fields = {"workspaceId": owner, "name": "unit", "status": status, "cwd": ".", "argv": argv,
                  "timeoutSeconds": 20, "tests": run[3:], "termination": "signal" if signal else "exit",
                  "exitCode": None if signal else int(run[2]),
                  "covers": [t + ":AC-01" for t in targets if "REQ-" in t]}
        for field, value in fields.items():
            equal(field, cmd[field], value)


def run(case, bitz):
    setup, args = case.get("setup"), case["args"]
    with TemporaryDirectory(prefix="bitz-aux-") as tmp:
        root = Path(tmp) / "repo"
        root.mkdir()
        git(root, "init", "--initial-branch=fixture")
        workspace(root, "root", setup)
        paths = [".spec", "project", "run.py"]
        paths.extend(name for name in ("a.py", "z.py") if (root / name).exists())
        if setup in ("multi", "partial-multi"):
            workspace(root / "api", "api", setup)
            paths.append("api")
        git(root, "add", "--", *paths)
        git(root, "commit", "-qm", "fixture")
        before = snapshot(root)
        env = dict(PATH=os.environ["PATH"], HOME=tmp, GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=tmp, LC_ALL="C")
        fmt = case.get("format", "json")
        proc = subprocess.run([bitz, "verify", *args, "--format", fmt], env=env, cwd=root,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        equal("終了コード", proc.returncode, case["exit"])
        log = root / "runs"
        runs = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
        equal("起動履歴", runs, [expected_run(b, setup) for b in case["runs"]])
        changes = set(differences(before, snapshot(root))) - {"runs"}
        report = "--report" in args and case["exit"] != 4
        if not report:
            equal("副作用", changes, set())
        if case["exit"] == 4:
            equal("引数不正", proc.stdout, b"")
        elif fmt == "text":
            text = proc.stdout.decode()
            for token in ("事前表示" if "--dry-run" in args else "絞り込み実行",
                          "全件判定には使用不可", "root::unit", "root::integration", case["status"]):
                if token not in text:
                    raise ValueError(f"テキストに {token} がない")
        else:
            data = json.loads(proc.stdout)
            equal("状態", data["status"], case["status"])
            if setup in PARTIAL:
                check_partial(case, data)
            elif "--dry-run" in args or "--command" in args:
                check_aux(case, data)
            else:
                Draft202012Validator(RESULT).validate(data)
                equal("通常の全件実行", data["operation"], "verify")
                if report:
                    saved, = changes
                    if not saved.startswith(".spec/reports/") or saved in before:
                        raise ValueError("レポートの保存先が不正")
                    equal("レポート", read_json(root / saved), data)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bitz", type=Path, required=True)
    bitz = parser.parse_args().bitz.absolute()
    errors = []
    for case in VECTORS:
        try:
            run(case, bitz)
        except Exception as exc:
            errors.append(f"{case['id']}: {type(exc).__name__}: {str(exc)[:500]}")
    print(json.dumps({"status": "Failed" if errors else "Passed", "cases": len(VECTORS),
                      "errors": errors}, ensure_ascii=False))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
