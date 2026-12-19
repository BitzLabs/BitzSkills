#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "ruamel.yaml==0.19.1", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""ADR-103・104 の予約先と文書索引 を独立した Git リポジトリで照合する。"""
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
INDEX = read_json(SCHEMAS / "index.schema.json")
VALIDATOR = Draft202012Validator(
    INDEX, registry=Registry().with_resource("result.schema.json", Resource.from_contents(RESULT))
)
RESERVED = (".spec/notes", ".spec/extensions", ".spec/glossary")
SIMILAR = (".spec/Notes", ".spec/extensions-old", ".spec/glossaries")
CHANGED = (*RESERVED, ".spec/journal", ".spec/plans", "docs", "src")
OWNERS = {"root": ".", "api": "services/api", "web": "clients/web"}
CATALOG = """multiWorkspace:
  members:
    - {id: web, path: clients/web}
    - {id: api, path: services/api}
"""
REQ = ".spec/requirements/REQ-001.md"
TECH = ".spec/technical/TECH-001.md"
ADR = ".spec/decisions/ADR-001.md"
TASK = ".spec/tasks/TASK-001.md"
RAW2 = "- [REQ-001:AC-02] [ACTOR:Store] [WHEN] 受信時 [MUST] [THEN] 記録する。"
RAW1 = "- [REQ-001:AC-01] [ACTOR:Store] [ALWAYS] [MAY] [CONSTRAINT] 通知する。"
META = """x-doc: {tags: [試験, 登録], visible: true}
x-order: 2
implements: [z.py, a.py]
relations:
  requires: [ADR-999, ADR-001]
  related: [REQ-999]
verify: unit
tests:
  - {path: z.py, covers: [REQ-001:AC-02, REQ-001:AC-01]}
  - {path: a.py, covers: [REQ-001:AC-02]}
  - {path: a.py, command: integration, covers: [REQ-001:AC-01]}
"""
CROSS = """relations:
  refines: [root::REQ-001:AC-02]
tests:
  - path: test.py
    covers: [root::REQ-001:AC-02, TECH-001]
"""


def put(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def spec(root, path, title, status, fields="", body=""):
    key = Path(path).stem
    if path == REQ:
        body = f"## Intent\n\n登録する。\n\n## Acceptance Criteria\n\n{body}\n## Verification\n\n試験する。\n"
    put(root, path, f"---\nid: {key}\ntitle: {title}\nstatus: {status}\n{fields}---\n# {key} {title}\n\n{body}")


def workspace(root, owner, setup, catalog, allow):
    put(root, ".spec/bitz.yaml", f"""schemaVersion: "1.0"
earsAi: "1.0"
workspace:
  id: {owner}
{catalog}verify:
  commands:
    unit: [python3, run.py]
    integration: [python3, run.py]
""")
    put(root, "run.py", "from pathlib import Path\nPath('ran').touch()\n")
    put(root, ".spec/reports/keep.json", "{}")
    put(root, "docs/keep.md", "保存\n")
    if setup in ("directory", "link", "similar", "file"):
        for name in SIMILAR if setup == "similar" else RESERVED:
            if setup == "file":
                put(root, name, "不正")
            elif setup == "link":
                put(root, "junk/REQ-001.md", "---\ninvalid: [")
                (root / name).symlink_to("../junk", target_is_directory=True)
            else:
                put(root, f"{name}/REQ-001.md", "---\ninvalid: [")
        return
    if setup == "empty":
        return
    if owner == "web":
        spec(root, ADR, "判断", "proposed")
        return
    if setup in ("invalid", "duplicate", "oversize", "syntax") or (setup == "multi-invalid" and owner == "api"):
        spec(root, ADR, "判断", "accepted")
        if setup == "duplicate":
            spec(root, REQ, "登録", "draft")
            original = root / REQ
            put(root, REQ.replace(".md", "-b.md"), original.read_text(encoding="utf-8"))
            original.rename(root / REQ.replace(".md", "-a.md"))
        elif setup == "oversize":
            spec(root, REQ, "登録", "draft", body="a" * 1048576)
        elif setup == "syntax":
            spec(root, REQ, "登録", "approved", body=RAW1 + "\n" + RAW2[:-1] + "\n")
        else:
            put(root, REQ, "---\nid: REQ-001\nstatus: draft\n---\n# タイトル欠落\n")
        return
    if setup == "draft":
        spec(root, REQ, "登録", "draft", body=RAW2 + "\n" + RAW1[:-1] + "\n")
        return
    if setup == "rich":
        spec(root, ADR, "判断", "superseded")
        spec(root, TASK, "作業", "cancelled", "changes: [src/, docs/a.md]\n")
        spec(root, TECH, "設計", "outdated", "tests:\n  - {path: test.py, covers: [TECH-001]}\n")
        spec(root, REQ, "登録", "approved", META, RAW2 + "\n" + RAW1 + "\n")
        return
    if owner == "api":
        spec(root, TECH, "詳細", "approved", CROSS)
        spec(root, REQ, "別件", "rejected")
        return
    spec(root, REQ, "登録", "approved", body=RAW2 + "\n")
    if setup in ("staged", "unstaged"):
        changes = "[.spec/notes/, .spec/extensions/, .spec/glossary/, docs/, src/]" if allow else "[other.py]"
        spec(root, TASK, "作業", "open", f"relations:\n  addresses: [REQ-001:AC-02]\nchanges: {changes}\n")


def prepare(root, case):
    setup = case["setup"]
    multi = case.get("multi") or setup in ("multi", "multi-invalid", "unregistered")
    git(root, "init", "--initial-branch=fixture")
    for owner in OWNERS if multi else ("root",):
        catalog = CATALOG if multi and owner == "root" else ""
        workspace(root / OWNERS[owner], owner, setup, catalog, case.get("allow"))
    if setup == "unregistered":
        put(root, ".spec/notes/extra/.spec/bitz.yaml", 'schemaVersion: "1.0"\nearsAi: "1.0"\n')
    paths = [f"{d}/item.{suffix}" for d in CHANGED for suffix in ("md", "yaml")]
    if setup == "unstaged":
        for path in paths:
            put(root, path, "before\n")
    git(root, "add", "--", *sorted(p.name for p in root.iterdir() if p.name != ".git"))
    git(root, "commit", "-qm", "fixture")
    if setup in ("staged", "unstaged"):
        for path in paths:
            put(root, path, "after\n")
        if setup == "staged":
            git(root, "add", "--", *paths)
    if setup == "rich":
        # 基準版や Git の index ではなく現在の文書を読む。
        spec(root, ADR, "現在", "accepted")


def document(owner, path, title, status, **fields):
    return dict({"workspaceId": owner, "id": Path(path).stem, "path": path, "title": title,
                 "status": status, "extensions": {}, "statements": [], "relations": [],
                 "implements": [], "changes": [], "tests": []}, **fields)


def statement(number, line):
    second = number == 2
    local = f"AC-{number:02}"
    return {"schemaVersion": "1.0", "id": "REQ-001:" + local, "documentId": "REQ-001",
            "localId": local, "source": {"path": REQ, "line": line, "column": 3}, "actor": "Store",
            "activation": {"kind": "WHEN", "text": "受信時"} if second else {"kind": "ALWAYS"},
            "modality": "MUST" if second else "MAY", "reason": None,
            "operation": {"kind": "THEN", "text": "記録する"} if second else {"kind": "CONSTRAINT", "text": "通知する"},
            "extensions": [], "unknownExtensions": [], "untrustedText": True, "raw": RAW2 if second else RAW1}


def target(key, owner="root"):
    return {"workspaceId": owner, "target": key}


def documents(setup, owner):
    """07_index §4。入力の配列を使い回さず、原文順と各キーの順序を固定する。"""
    ac1, ac2 = target("REQ-001:AC-01"), target("REQ-001:AC-02")
    if setup == "rich":
        return [
            document(owner, ADR, "現在", "accepted"),
            document(owner, REQ, "登録", "approved",
                     extensions={"x-doc": {"tags": ["試験", "登録"], "visible": True}, "x-order": 2},
                     statements=[statement(2, 25), statement(1, 26)], implements=["a.py", "z.py"],
                     relations=[{"type": "related", **target("REQ-999")},
                                {"type": "requires", **target("ADR-001")},
                                {"type": "requires", **target("ADR-999")}],
                     tests=[{"path": "a.py", "command": "integration", "covers": [ac1]},
                            {"path": "a.py", "command": "unit", "covers": [ac2]},
                            {"path": "z.py", "command": "unit", "covers": [ac1, ac2]}]),
            document(owner, TASK, "作業", "cancelled", changes=["docs/a.md", "src/"]),
            document(owner, TECH, "設計", "outdated",
                     tests=[{"path": "test.py", "command": None, "covers": [target("TECH-001")]}]),
        ]
    if setup == "draft":
        return [document(owner, REQ, "登録", "draft", statements=[statement(2, 14)])]
    if setup != "multi":
        return []
    if owner == "web":
        return [document(owner, ADR, "判断", "proposed")]
    if owner == "api":
        return [document(owner, REQ, "別件", "rejected"),
                document(owner, TECH, "詳細", "approved", relations=[{"type": "refines", **ac2}],
                         tests=[{"path": "test.py", "command": None, "covers": [target("TECH-001", owner), ac2]}])]
    return [document(owner, REQ, "登録", "approved", statements=[statement(2, 14)])]


def equal(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: expected {expected!r}, got {actual!r}")


def diagnostics(case, items, owners):
    setup, status = case["setup"], case["status"]
    wanted = []
    if setup in ("file", "link", "similar"):
        names = SIMILAR if setup == "similar" else RESERVED
        wanted = [(owner, name, "SPEC-WORKSPACE-UNKNOWN-001") for owner in owners for name in names]
    elif setup in ("staged", "unstaged") and status == "failed":
        wanted = [("root", f"{name}/item.{suffix}", "SPEC-TASK-BOUNDARY-001")
                  for name in (*RESERVED, "docs", "src") for suffix in ("md", "yaml")]
    elif status != "passed":
        wanted = [{
            "duplicate": ("root", REQ.replace(".md", "-a.md"), "SPEC-ID-DUPLICATE-001"),
            "draft": ("root", REQ, "EAI-CORE-SYNTAX-006"),
            "syntax": ("root", REQ, "EAI-CORE-SYNTAX-006"),
            "invalid": ("root", REQ, "SPEC-FM-REQUIRED-001"),
            "multi-invalid": ("api", REQ, "SPEC-FM-REQUIRED-001"),
            "oversize": ("root", REQ, "SPEC-INPUT-LIMIT-001"),
            "unregistered": (None, ".spec/notes/extra/.spec/bitz.yaml", "SPEC-MULTI-UNREGISTERED-001"),
        }[setup]]
    actual = []
    for item in items:
        source = item["source"]
        equal("発生元", source["kind"], "file")
        equal("診断状態", item["resultStatus"], status)
        equal("重大度", item["severity"], "warning" if status == "passed_with_warnings" else "error")
        actual.append((source["workspaceId"], source["path"], item["code"]))
    equal("診断", actual, sorted(wanted))


def check_result(case, data):
    args = case["args"]
    equal("操作", data["operation"], args[0])
    equal("状態", data["status"], case["status"])
    all_owners = "--all-workspaces" in args
    owners = list(OWNERS) if all_owners else ["root"]
    if "--workspace" in args:
        owners = [args[args.index("--workspace") + 1]]
    elif not all_owners and case.get("cwd"):
        owners = ["api"]
    if args[0] == "check":
        Draft202012Validator(RESULT).validate(data)
        if all_owners:
            equal("全体診断", data["diagnostics"], [])
            equal("所有者", [w["id"] for w in data["workspaces"]], owners)
            for w in data["workspaces"]:
                equal("個別の状態", w["status"], case["status"])
                diagnostics(case, w["diagnostics"], [w["id"]])
        else:
            diagnostics(case, data["diagnostics"], owners)
        return
    VALIDATOR.validate(data)
    equal("範囲", data["scope"], "all-workspaces" if all_owners else "workspace")
    if case["setup"] != "unregistered" or data["workspaces"]:
        equal("所有者", data["workspaces"], [{"id": key, "path": OWNERS[key]} for key in owners])
    diagnostics(case, data["diagnostics"], owners)
    if case["exit"] == 0:
        expected = [doc for key in owners for doc in documents(case["setup"], key)]
        equal("件数", data["documentCount"], len(expected))
        equal("配列長", len(data["documents"]), len(expected))
        for actual, doc in zip(data["documents"], expected):
            for key, value in doc.items():
                # 拡張値では真偽値と数値を区別する。
                if key == "extensions":
                    equal(key, json.dumps(actual[key], sort_keys=True), json.dumps(value, sort_keys=True))
                else:
                    equal(f"{doc['id']} {key}", actual[key], value)


def run(case, bitz):
    with TemporaryDirectory(prefix="bitz-index-") as tmp:
        root = Path(tmp) / "repo"
        root.mkdir()
        prepare(root, case)
        env = dict(PATH=os.environ["PATH"], HOME=tmp, GIT_CONFIG_NOSYSTEM="1",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=tmp, LC_ALL="C",
                   GIT_OPTIONAL_LOCKS="0")
        before = snapshot(root)
        metadata = snapshot(root / ".git")
        proc = subprocess.run([bitz, *case["args"]], env=env, cwd=root / case.get("cwd", "."),
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=45)
        equal("作業ツリーの変更", differences(before, snapshot(root)), [])
        if case["args"][0] == "index":
            equal("Git の変更", differences(metadata, snapshot(root / ".git")), [])
        equal("終了コード", proc.returncode, case["exit"])
        if case["exit"] == 4:
            equal("引数不正", proc.stdout, b"")
        elif case["status"] == "help":
            equal("ヘルプ", proc.stdout.decode("utf-8").endswith("\n"), True)
            equal("標準エラー", proc.stderr, b"")
        else:
            check_result(case, json.loads(proc.stdout.decode("utf-8")))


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
