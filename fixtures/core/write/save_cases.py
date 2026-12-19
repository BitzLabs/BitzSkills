"""書込み操作 §2・4〜6、適合fixture仕様 §1.3。並行作成と保存前の失敗を観測する。"""

from concurrent.futures import ThreadPoolExecutor
import errno
import os
from pathlib import Path
import stat
import subprocess
from tempfile import TemporaryDirectory
from threading import Barrier, BrokenBarrierError

from write import audit

CASES = {
    "WRITE-020": {
        "invocations": (("new", "task", "--title", "保存甲"), ("new", "task", "--title", "保存乙")),
        "outcomes": {(0, 0): ("TASK-001", "TASK-002"), (0, 2): ("TASK-001",)},
    },
    "WRITE-021": {
        "invocation": ("status", "TASK-001", "done"),
        "parentMode": 0o555,
        "exitCode": 3,
    },
}
CONFIG = 'schemaVersion: "1.0"\nearsAi: "1.0"\nlanguage: ja\n'
TASKS = ".spec/tasks"
OPEN_TASK = """---
id: TASK-001
title: 保存
status: open
---

# TASK-001 保存

## Objective

## Completion Criteria
"""


def validate() -> list[str]:
    errors = []
    if set(CASES) != {"WRITE-020", "WRITE-021"}:
        errors.append("保存試験の ID が不一致")
    try:
        pair = CASES["WRITE-020"]
        first, second = pair["invocations"]
        if not all(args[:3] == ("new", "task", "--title") and len(args) == 4
                   and isinstance(args[3], str) and args[3].strip() and len(args[3].splitlines()) == 1
                   for args in (first, second)) or first == second:
            errors.append("WRITE-020 異なる題の new task が2件必要")
        if pair["outcomes"] != {(0, 0): ("TASK-001", "TASK-002"), (0, 2): ("TASK-001",)}:
            errors.append("WRITE-020 並行作成の許可結果が不一致")
        failure = CASES["WRITE-021"]
        if (failure["invocation"] != ("status", "TASK-001", "done")
                or failure["parentMode"] != 0o555 or failure["exitCode"] != 3):
            errors.append("WRITE-021 保存失敗の条件が不一致")
        audit._document(OPEN_TASK, "TASK-001", "open", ("Objective", "Completion Criteria"))
    except (KeyError, TypeError, ValueError) as exc:
        errors.append(f"保存試験の定義が不正 {exc}")
    return errors


def _invoke(root, executable, args):
    env = dict(PATH=os.environ["PATH"], HOME=str(root.parent), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=str(root.parent), LC_ALL="C")
    proc = subprocess.run([executable, *args, "--format", "json"], cwd=root, env=env,
                          capture_output=True, stdin=subprocess.DEVNULL, timeout=30)
    report = audit.loads(proc.stdout.decode())
    if report["operation"] != args[0] or report["dryRun"] is not False:
        raise ValueError("操作または下見の不一致")
    if proc.returncode and (report["writtenPaths"] != [] or report["diff"] != []):
        raise ValueError("拒否時に書込みまたは差分あり")
    return proc.returncode, report


def _parallel(root, executable, case):
    from write.runner import _check_content, _require, _snapshot

    ready = Barrier(2, timeout=10)

    def launch(args):
        ready.wait()
        return _invoke(root, executable, args)

    before = _snapshot(root)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(launch, case["invocations"]))
    after = _snapshot(root)
    codes = tuple(sorted(code for code, report in results))
    _require(codes in case["outcomes"], f"並行作成の終了コード不一致 {codes}")
    remaining = {f"{TASKS}/{identifier}.md": identifier for identifier in case["outcomes"][codes]}
    modified = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    _require(modified == {TASKS, *remaining}, "変更パスまたは採番の不一致")
    for args, (code, report) in zip(case["invocations"], results, strict=True):
        if code:
            continue
        diff = report["diff"]
        _require(isinstance(diff, list) and len(diff) == 1, "差分件数の不一致")
        path = diff[0]["path"]
        _require(report["writtenPaths"] == [path] and path in remaining, "書込み先の重複または不一致")
        identifier = remaining.pop(path)
        text = diff[0]["after"]
        _require(diff[0]["before"] is None and isinstance(text, str)
                 and after[path][1] == text.encode(), "保存結果と差分が不一致")
        title = args[-1]
        _check_content({"expect": {
            "fields": {"id": identifier, "title": title, "status": "open"},
            "h1": f"{identifier} {title}", "sections": [["Objective", ""], ["Completion Criteria", ""]],
        }}, None, text)


def _check_denied(directory):
    probe = directory / ".write-probe"
    try:
        probe.touch(exist_ok=False)
    except PermissionError as exc:
        if exc.errno != errno.EACCES:
            raise
    else:
        probe.unlink()
        raise ValueError("親の作成禁止を再現できない環境")


def _save_failure(root, executable, case):
    from write.runner import _require, _snapshot

    directory = root / TASKS
    directory.mkdir()
    (directory / "TASK-001.md").write_text(OPEN_TASK, encoding="utf-8")
    # 試験後に同じディレクトリの権限を復元する。
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        mode = stat.S_IMODE(os.fstat(fd).st_mode)
        try:
            os.fchmod(fd, case["parentMode"])
            _require(stat.S_IMODE(os.fstat(fd).st_mode) == case["parentMode"], "親のモードが不一致")
            _check_denied(directory)
            before = _snapshot(root)
            code, report = _invoke(root, executable, case["invocation"])
            _require(code == case["exitCode"], f"保存失敗の終了コード不一致 {code}")
            _require(_snapshot(root) == before, "保存失敗時に原本・権限または他のパスが変化")
        finally:
            os.fchmod(fd, mode)
    finally:
        os.close(fd)


def run_case(identifier, executable) -> list[str]:
    from ruamel import yaml
    from conformance.harness import git

    if errors := validate():
        return errors
    if identifier not in CASES or not Path(executable).is_absolute():
        return ["保存試験の ID または実行パスが不正"]
    try:
        with TemporaryDirectory(prefix="bitz-save-") as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            git(root, "init", "--initial-branch=fixture")
            (root / ".spec").mkdir()
            (root / audit.CONFIG).write_text(CONFIG, encoding="utf-8")
            run = _parallel if identifier == "WRITE-020" else _save_failure
            run(root, executable, CASES[identifier])
    except (ValueError, KeyError, TypeError, OSError, BrokenBarrierError,
            subprocess.SubprocessError, yaml.YAMLError) as exc:
        return [f"{identifier} {exc}"]
    return []
