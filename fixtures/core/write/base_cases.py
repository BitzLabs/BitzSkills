"""書込み操作 §2・4〜6、適合fixture仕様 §1.3 の Git 基準版と採番。"""
from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from write import audit


@dataclass(frozen=True)
class Case:
    head: int
    current: tuple[int, ...]
    explicit_base: bool
    created: int | None  # None は削除検出による終了1


CASES = {
    "WRITE-017": Case(999, (999,), False, 1000),
    "WRITE-018": Case(7, (7, 9), True, 10),
    "WRITE-019": Case(9, (8,), True, None),
}
TITLE = "保存"


def validate() -> list[str]:
    errors = []
    inputs = {
        "WRITE-017": (999, (999,), False),
        "WRITE-018": (7, (7, 9), True),
        "WRITE-019": (9, (8,), True),
    }
    if CASES.keys() != inputs.keys():
        errors.append("基準版の採番試験には WRITE-017〜019 が必要です")
    for name, (head, current, explicit) in inputs.items():
        case = CASES.get(name)
        if not isinstance(case, Case) or case.head != head or case.current != current or case.explicit_base is not explicit:
            errors.append(f"{name} の基準版・現在版・引数が仕様と一致しません")
            continue
        expected = max(head, *current) + 1 if head in current else None
        if case.created != expected or type(case.created) is not type(expected):
            errors.append(f"{name} の採番結果が不正です")
    return errors


def _path(number):
    return f".spec/tasks/TASK-{number:03d}.md"


def _prepare(root, case):
    from conformance.harness import git

    def put(number):
        key = f"TASK-{number:03d}"
        (root / _path(number)).write_text(
            f"---\nid: {key}\ntitle: 既存\nstatus: open\n---\n\n# {key} 既存\n\n"
            "## Objective\n\n## Completion Criteria\n", encoding="utf-8")

    git(root, "init", "--initial-branch=fixture")
    (root / ".spec/tasks").mkdir(parents=True)
    (root / audit.CONFIG).write_text('schemaVersion: "1.0"\nearsAi: "1.0"\nlanguage: ja\n', encoding="utf-8")
    put(case.head)
    git(root, "add", "--", ".spec")
    git(root, "commit", "-m", "基準版")
    if case.head not in case.current:
        (root / _path(case.head)).unlink()
    for number in case.current:
        if number != case.head:
            put(number)


def _check(root, case, executable):
    from write.runner import _snapshot, _require, _check_content

    _prepare(root, case)
    before = _snapshot(root)
    args = [executable, "new", "task", "--title", TITLE]
    if case.explicit_base:
        args.extend(["--base", "HEAD"])
    env = dict(PATH=os.environ["PATH"], HOME=str(root.parent), LC_ALL="C", GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=str(root.parent))
    proc = subprocess.run([*args, "--format", "json"], cwd=root, env=env, capture_output=True,
                          stdin=subprocess.DEVNULL, timeout=30)
    after = _snapshot(root)
    written = [] if case.created is None else [_path(case.created)]
    modified = {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}
    _require(modified == set(written), f"基準版試験の変更パス不一致 {sorted(modified)}")
    _require(proc.returncode == (1 if case.created is None else 0), f"終了コード不一致 {proc.returncode}")
    report = audit.loads(proc.stdout.decode())
    _require(report["operation"] == "new" and report["dryRun"] is False, "操作情報の不一致")
    _require(report["writtenPaths"] == written, "書込み先の不一致")
    diff = report["diff"]
    if case.created is None:
        _require(diff == [], "削除検出時に差分を返しています")
        return
    path = written[0]
    _require(isinstance(after[path][1], bytes), "新設した文書がファイルではありません")
    text = after[path][1].decode()
    _require(isinstance(diff, list) and len(diff) == 1 and diff[0]["path"] == path
             and diff[0]["before"] is None and diff[0]["after"] == text, "作成差分の不一致")
    key = f"TASK-{case.created:03d}"
    _check_content({"expect": {"fields": {"id": key, "title": TITLE, "status": "open"},
                               "h1": f"{key} {TITLE}",
                               "sections": [["Objective", ""], ["Completion Criteria", ""]]}}, None, text)


def run_case(identifier, executable) -> list[str]:
    from ruamel import yaml

    if errors := validate():
        return errors
    try:
        if not Path(executable).is_absolute():
            return ["bitz の絶対パスが必要"]
        with TemporaryDirectory(prefix="bitz-write-base-") as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            _check(root, CASES[identifier], executable)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, yaml.YAMLError) as exc:
        return [str(exc)]
    return []
