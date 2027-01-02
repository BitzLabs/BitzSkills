#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "ruamel.yaml==0.19.1", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""bitz-sdd の受入れの fixture の形と網羅を監査する。CLI と Core を呼び出さない。

契約は plugins/bitz-sdd/spec/03_fixtureの形式.md §5 による。§5 の1〜6に加えて、期待値が規範の結果の形
（01_共通契約 §6.1 の重大度、状態、並びとまとめ、行番号、§6.2 の終了コード、02_note §11 と 04_journal §8 の report の一覧、
08_plan_status §1、§4 と §8 の状態・今の段階・passable・着手できる TASK がない理由・並び、09_write_commands の書いたファイルと記録の対応、10_plan_pass §4〜§7 の状態・確認の項目・変更を見るコマンド、
11_links §1、§4〜§6 の状態・診断・並び・図の距離と辺・mermaid の文字列・正しいパスの候補の形、
14_scope §1、§3.2、§5、§6 の状態・止まる手順ごとの診断・並び・分け方の重なり・TASK の対応、
17_ids §1〜§3、§5、§6 の状態・止まる手順の診断・番号の連続・文書のパスと ID・並び・1本の履歴で決まる場所）と食い違わないことも確かめる。

実行の例:
    uv run fixtures/bitz-sdd/validate_fixtures.py
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

import jsonschema
from referencing import Registry, Resource

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
for entry in (str(REPO / "fixtures" / "bitz-sdd"), str(REPO / "fixtures" / "core")):
    if entry not in sys.path:
        sys.path.append(entry)
import plan_reference  # noqa: E402
from conformance import harness  # noqa: E402
from run_fixtures import COMMIT_PLACEHOLDER, FIXTURES, INITIAL_BRANCH, RECORD_KEYS, RESULT_SCHEMAS, TOOL_VERSION_PLACEHOLDER, load_result_schemas, result_conditions  # noqa: E402

ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*-[0-9]{3}$")
MANIFEST_KEYS = {"schemaVersion", "id", "description", "covers", "git", "core", "workspace", "args", "steps"}
MANIFEST_REQUIRED = {"schemaVersion", "id", "description", "covers", "git", "args", "steps"}
STEP_KEYS = {"overlay", "delete", "generate", "symlinks", "commitDate", "stage"}
EXPECTED_KEYS = {"exitCode", "stdout", "result", "stderr", "files", "text"}
FILE_KEYS = {"path", "change", "text", "record"}
RECORD_REQUIRED = {"status", "exitCode", "subjectCommit", "argv"}  # 03 §4.1 の record の2
WRITE_OPERATIONS = ("record-verify", "journal-add", "plan-new", "plan-pass")
NEGATIVE_EXEMPT = {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE", "EXT-GIT-UNAVAILABLE"}
# fixture で作れないので、陽性の例を求めないコード（03 §5 の3 のただし書き。実装の単体試験で確かめる）。
# EXT-CORE-INDEX-UNAVAILABLE は Core 1.0 か壊れた索引の結果で起き（11_links §2.1）、fixture の Core（"real" は索引を持つ Core、"unavailable" は doctor で止まる）では作れない。
# EXT-INPUT-CHANGED は索引を読んだ後の Core の文書の変更で起き（11_links §2.2）、CLI の実行の途中にファイルを変えられない fixture では作れない。
POSITIVE_EXEMPT = {"EXT-CORE-INDEX-UNAVAILABLE", "EXT-INPUT-CHANGED"}
LINE_CODES = {  # 01_共通契約 §6.1 の line の表
    "NOTE-FACT-EVIDENCE",
    "LINK-BROKEN",
    "SPIKE-REF",
    "JOURNAL-FORMAT",
    "JOURNAL-ENTRY",
    "JOURNAL-ORDER",
    "JOURNAL-CLOSED",
    "GLOSSARY-FORBID-TERM",
    "RECORD-REF",
    "RECORD-PATH",
    "RECORD-MARKER-INVALID",
    "RECORD-MARKER-UNUSED",
}
# 01_共通契約 §6.1: 並びとまとめで subject も見る、分離の検査の5つのコード
SUBJECT_CODES = {"RECORD-REF", "RECORD-PATH", "RECORD-MARKER-INVALID", "RECORD-MARKER-UNUSED", "RECORD-NORMATIVE-UNREAD"}
DUMMY_TOOL_VERSION = "0.0.0"  # 03 §5 の1: スキーマ検証時のみ {{toolVersion}} を仮置換する semver
TASK_DONE_INITIAL_ERRORS = {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE"}
DOC_BUILD_ERROR_CODES = {"EXT-WORKSPACE-MISSING", "EXT-CORE-UNAVAILABLE", "EXT-CORE-INDEX-UNAVAILABLE"}
DOC_BUILD_STOP_EARLY = DOC_BUILD_ERROR_CODES | {
    "EXT-CORE-CHECK-FAILED",
    "EXT-CORE-INDEX-FAILED",
    "DOC-CONFIG-SCHEMA",
    "DOC-CONFIG-REF-MISSING",
    "DOC-CONFIG-APPENDIX-MISSING",
}
DOC_BUILD_STOP_LATE = {"EXT-INPUT-CHANGED", "DOC-BUILD-EMPTY", "DOC-MANIFEST-INVALID", "DOC-BUILD-CONFLICT"}
CONNECTION_OPERATIONS = ("links", "graph")
# links と graph で、1件だけで状態を error にする診断（11_links §1 の1と2、§2.1 の1と3。01_共通契約 §4.2 の最後の段落）
CONNECTION_STOPPING = {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE", "EXT-CORE-INDEX-UNAVAILABLE"}
CONNECTION_CODES = CONNECTION_STOPPING | {"EXT-DOCUMENT-UNAVAILABLE", "EXT-CORE-INDEX-FAILED", "EXT-INPUT-CHANGED"}
# scope が止まる手順ごとの診断（14_scope §1）。手順3の2つの組は、先のものがあれば後のものを判定しない。
SCOPE_STOPS = (
    {"EXT-WORKSPACE-MISSING"}, {"EXT-MULTI-UNSUPPORTED"}, {"EXT-CORE-UNAVAILABLE"}, {"EXT-CORE-CHECK-FAILED"},
    {"SCOPE-TASK-UNREADABLE", "EXT-BASE-UNAVAILABLE"}, {"EXT-TARGET-UNAVAILABLE"},
    {"EXT-GIT-UNAVAILABLE"},
    {"DOC-CONFIG-SCHEMA", "DOC-MANIFEST-INVALID", "EXT-BASE-UNAVAILABLE"},
)
SCOPE_RESERVED = {".spec/journal": "journal", ".spec/plans": "plans"}  # 14_scope §5 の1と2
SCOPE_RECORD = re.compile(r"\.spec/extensions/[^/]+/(?:(TASK-[0-9]{3,})/)?.+", re.DOTALL)  # 同 §5 の3と、§6 の excluded.records[] の task。パスは改行を含みうる
IDS_STOPS = {  # ids が止まる診断（17_ids §1 の1、§2、§3.3、§4.1）
    "ids-next": {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-GIT-UNAVAILABLE"},
    "ids-check": {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-GIT-UNAVAILABLE", "EXT-BASE-UNAVAILABLE"},
}
COMMIT_PLACEHOLDER_START = "{{commit:"
EXIT_BY_STATUS = {"passed": 0, "passed_with_warnings": 0, "ready": 0, "failed": 1, "error": 3}
WRITTEN_CHANGES = {"created": "created", "appended": "modified", "modified": "modified"}  # written の change と files の change（03 §5 の1）
CONFIRMATION_KINDS = ("manual", "review", "check-change", "exit-change", "task-change")  # 10_plan_pass §5 の並び
OTHER_REASONS = {  # 08_plan_status §8.2: nextTasksReason ごとの、otherTasks の reason の条件
    "tasks-done": lambda reasons: set(reasons) == {"done"},
    "tasks-closed": lambda reasons: "requires-open" not in reasons and set(reasons) != {"done"},
    "tasks-waiting": lambda reasons: "requires-open" in reasons,
    "no-tasks": lambda reasons: set(reasons) <= {"invalid-extension", "phase-unknown"},
}
CAUSES = ("history", "removed-phase", "plan-replaced", "joined", "left", "risk-lowered")  # 同 §5 の causes の並び


def load_schemas():
    schemas = load_result_schemas()
    registry = Registry().with_resources([(name, Resource.from_contents(body)) for name, body in schemas.items()])
    validators = {op: jsonschema.Draft202012Validator({"$ref": ref}, registry=registry) for op, ref in RESULT_SCHEMAS.items()}
    lint = schemas["lint-result.schema.json"]
    codes = lint["$defs"]["diagnostic"]["properties"]["code"]["enum"]
    severity = lint["$defs"]["severityByCode"]["const"]
    return validators, codes, severity


def relative_path_ok(value: object) -> bool:
    """作業ツリーのルートからの相対パスとして使えるか（準備と同じ検査を使う）。"""
    if not isinstance(value, str):
        return False
    try:
        harness.safe_path(Path("work"), value)
    except ValueError:
        return False
    return True


def check_placeholder(where: str, text: str, allowed: set[int], problems: list[str]) -> None:
    """{{commit:N}} の形と、N が許す段（03 §2）かを確かめる。"""
    for match in COMMIT_PLACEHOLDER.finditer(text):
        if int(match.group(1)) not in allowed:
            problems.append(f"{where}: {match.group(0)} の N が、使える段（commitDate のある段。段の中ではそれより前）でない（§2）")
    if COMMIT_PLACEHOLDER_START in COMMIT_PLACEHOLDER.sub("", text):
        problems.append(f"{where}: {{{{commit:N}}}} の形が誤っている（§2）")


def committed_steps(manifest: dict) -> set[int]:
    steps = manifest.get("steps")
    if not isinstance(steps, list):
        return set()
    return {i for i, step in enumerate(steps, start=1) if isinstance(step, dict) and "commitDate" in step}


def check_placeholders(directory: Path, manifest: dict, problems: list[str]) -> None:
    name = directory.name
    commits = committed_steps(manifest)
    for arg in manifest.get("args") or []:
        if isinstance(arg, str):
            check_placeholder(f"{name}: args", arg, commits, problems)
    for index, step in enumerate(manifest.get("steps") or [], start=1):
        if not isinstance(step, dict):
            continue
        where = f"{name}: steps[{index}]"
        allowed = {n for n in commits if n < index}
        overlay = step.get("overlay")
        if isinstance(overlay, str) and (directory / overlay).is_dir():
            root = directory / overlay
            for path in sorted(root.rglob("*")):
                relative = path.relative_to(root).as_posix()
                check_placeholder(f"{where} の {relative} の名前", relative, allowed, problems)
                if path.is_file():
                    try:
                        text = path.read_bytes().decode("utf-8")
                    except UnicodeDecodeError:
                        continue
                    check_placeholder(f"{where} の {relative}", text, allowed, problems)
        for relative in step.get("delete") or []:
            if isinstance(relative, str):
                check_placeholder(f"{where} の delete", relative, allowed, problems)
        for item in step.get("symlinks") or []:
            if isinstance(item, dict):
                for key in ("path", "target"):
                    if isinstance(item.get(key), str):
                        check_placeholder(f"{where} の symlinks の {key}", item[key], allowed, problems)
        for item in step.get("generate") or []:
            if isinstance(item, dict) and COMMIT_PLACEHOLDER_START in str(item.get("path")):
                problems.append(f"{where}: generate のパスの {{{{commit:N}}}} は置き換えない（§2）")


def check_plan_result(name: str, result: dict, exit_code: object, problems: list[str]) -> None:
    """plan status と plan next の期待値が、08_plan_status §1、§4、§8 の中で食い違わないかを確かめる。"""
    status = result.get("status")
    plan = result.get("plan")
    current = result.get("currentPhase")
    next_tasks = result.get("nextTasks") or []
    if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
        problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（08 §1、01 §6.2）")
    if status != "error" and plan is None:
        problems.append(f"{name}: plan の {status} で plan が null である（08 §8.1）")
    if status == "error":
        if plan is not None or current is not None or result.get("phases", []) != [] or next_tasks != []:
            problems.append(f"{name}: plan の error で plan・currentPhase・phases・nextTasks が空でない（08 §8.1）")
    if next_tasks != sorted(next_tasks, key=lambda t: (t.get("id", ""), t.get("path", ""))):
        problems.append(f"{name}: nextTasks が id、パスの順でない（08 §8.2）")
    if next_tasks and (not isinstance(plan, dict) or plan.get("status") != "active" or current is None):
        problems.append(f"{name}: active でない PLAN か、今の段階がないのに nextTasks がある（08 §8.2）")
    if result.get("operation") == "plan-next":
        check_next_result(name, result, problems)
    if result.get("operation") != "plan-status" or status == "error":
        return
    phases = [p for p in result.get("phases") or [] if isinstance(p, dict)]
    unknown_changes = {p.get("checkChanges") is None for p in phases}
    if len(unknown_changes) > 1:
        problems.append(f"{name}: checkChanges が一部の段階だけ null である（08 §8.1.1）")
    core_failed = any(d.get("code") == "EXT-CORE-CHECK-FAILED" for d in result.get("diagnostics") or [] if isinstance(d, dict))
    for phase in phases:
        target = phase.get("passed") or phase.get("id") == current
        if target and phase.get("checkChanges") is None and phase.get("exitChanged") is not None:
            problems.append(f"{name}: 段階 {phase.get('id')} の checkChanges が null なのに exitChanged が null でない（08 §6.2、§8.1.1）")
        if target and phase.get("exitChanged") is None and phase.get("checkChanges") is not None and not core_failed:
            problems.append(f"{name}: 段階 {phase.get('id')} の exitChanged が、Core の文書を読めて基準版も使えるのに null である（08 §6.2）")
    first = next((p.get("id") for p in phases if p.get("passed") is False), None)
    if current != first:
        problems.append(f"{name}: currentPhase が、通過の記録のない最初の段階 {first!r} でない（08 §4）")
    for phase in phases:
        where = f"{name}: 段階 {phase.get('id')}"
        conditions = [c for c in phase.get("conditions") or [] if isinstance(c, dict)]
        met = all(c.get("result") == "passed" for c in conditions if c.get("blocking"))
        changed = phase.get("exitChanged")
        if phase.get("passable") and not met:
            problems.append(f"{where}: 止める条件に passed でないものがあるのに passable である（08 §4 の1）")
        if not phase.get("passable") and met and (phase.get("passed") or changed is False):
            problems.append(f"{where}: 止める条件がすべて passed で、条件の変更の確認にも当たらないのに passable でない（08 §4）")
        if phase.get("passable") and changed is None and not phase.get("passed"):
            problems.append(f"{where}: exitChanged が null の、通過の記録がない段階が passable である（08 §4.1）")
        if changed is not False and not phase.get("passed") and phase.get("id") != current:
            problems.append(f"{where}: 今の段階でも通過の記録がある段階でもないのに exitChanged が false でない（08 §6.2、§8.1.1）")
        tasks = phase.get("tasks") or []
        if tasks != sorted(tasks, key=lambda t: (t.get("id", ""), t.get("path", ""))):
            problems.append(f"{where}: tasks が id、パスの順でない（08 §8.1.1）")
        changes = [(c.get("task"), c.get("path")) for c in phase.get("checkChanges") or []]
        if changes != sorted(set(changes)):
            problems.append(f"{where}: checkChanges が task、path の順でないか、重複がある（08 §8.1.1）")
        for condition in conditions:
            if condition.get("kind") == "review":
                reviewed = [r.get("task") for r in condition.get("review") or []]
                if reviewed != [t.get("id") for t in tasks]:
                    problems.append(f"{where}: review[] が段階の TASK と合わない（08 §8.1.1）")


def check_next_result(name: str, result: dict, problems: list[str]) -> None:
    """plan next の理由と otherTasks が、08_plan_status §8.2 の中で食い違わないかを確かめる。スキーマが求める形は、ここでは見ない。"""
    reason, plan = result.get("nextTasksReason"), result.get("plan") or {}
    others = [task for task in result.get("otherTasks") or [] if isinstance(task, dict)]
    if others != sorted(others, key=lambda t: (t.get("id", ""), t.get("path", ""))):
        problems.append(f"{name}: otherTasks が id、パスの順でない（08 §8.2）")
    if {task.get("path") for task in others} & {task.get("path") for task in result.get("nextTasks") or []}:
        problems.append(f"{name}: 同じ TASK が nextTasks と otherTasks の両方にある（08 §8.2）")
    for task in others:
        requires = [entry.get("id") for entry in task.get("requires") or []]
        if requires != sorted(set(requires)):
            problems.append(f"{name}: otherTasks の {task.get('id')} の requires が ID の順でないか、重複がある（08 §8.2）")
    if reason in OTHER_REASONS and not OTHER_REASONS[reason]([task.get("reason") for task in others]):
        problems.append(f"{name}: otherTasks の reason が、nextTasksReason の {reason} と合わない（08 §8.2）")
    if reason is not None and reason != "core-check-failed" and (plan.get("status") == "active") == (reason == "plan-not-active"):
        problems.append(f"{name}: nextTasksReason の {reason} が、PLAN の status と合わない（08 §8.2）")


def check_pass_result(name: str, args: list[str], result: dict, problems: list[str]) -> None:
    """plan pass の期待値が、10_plan_pass §4〜§7 の中で食い違わないかを確かめる。スキーマが求める形は、ここでは見ない。"""
    if result.get("status") == "error":
        return
    recording = "--by" in args
    if not recording and result["status"] != ("ready" if result.get("ready") else "failed"):
        problems.append(f"{name}: 下見の status が、ready から決まるものでない（10 §7）")
    if recording and result["status"] == "ready":
        problems.append(f"{name}: --by があるのに、status が下見の ready である（10 §7）")
    conditions = [c for c in result["phase"].get("conditions") or [] if isinstance(c, dict)]
    codes = {d.get("code") for d in result.get("diagnostics") or [] if isinstance(d, dict)}
    met = "EXT-CORE-CHECK-FAILED" not in codes and all(c.get("result") == "passed" for c in conditions if c.get("blocking") and c.get("kind") != "manual")
    if result.get("ready") != met:
        problems.append(f"{name}: ready が、Core の check と、manual のほかの止める条件の結果から決まる {met} でない（10 §4）")
    if result["status"] == "passed":
        if any(c.get("result") != "passed" for c in conditions if c.get("kind") == "manual"):
            problems.append(f"{name}: 記録したのに、manual の条件の結果が passed でない（10 §7。書いた通過の記録で評価し直す）")
    elif any(c.get("result") != "unknown" for c in conditions if c.get("kind") == "manual"):
        problems.append(f"{name}: manual の条件の結果が unknown でない（10 §4）")
    items = [item for item in result.get("confirmations") or [] if isinstance(item, dict)]
    if [item.get("number") for item in items] != list(range(1, len(items) + 1)):
        problems.append(f"{name}: confirmations の番号が、1からの連番でない（10 §5）")
    kinds = [item.get("kind") for item in items]
    if kinds != sorted(kinds, key=CONFIRMATION_KINDS.index) or kinds.count("check-change") > 1 or kinds.count("exit-change") > 1:
        problems.append(f"{name}: confirmations の kind の並びか件数が、10 §5 の表と違う")
    for kind in ("review", "task-change"):
        tasks = [item.get("task") for item in items if item.get("kind") == kind]
        if tasks != sorted(tasks):
            problems.append(f"{name}: confirmations の {kind} が TASK の ID の順でない（10 §5）")
    for item in items:
        causes = [cause.get("cause") for cause in item.get("causes") or []]
        if causes != sorted(set(causes), key=CAUSES.index):
            problems.append(f"{name}: confirmations の {item.get('number')} の causes の並びが、10 §5 の表と違うか、重複がある")
        if item.get("paths") != sorted(item.get("paths") or []):
            problems.append(f"{name}: confirmations の {item.get('number')} の paths がコードポイントの順でない（10 §5）")
    refused = "EXT-CONFIRM-INVALID" in codes
    if (refused or not recording) and any(item.get("result") is not None for item in items):
        problems.append(f"{name}: 確認を受け付けていないのに、confirmations に result がある（10 §6、§7）")
    missing = recording and not refused and any(item.get("result") is None for item in items)
    if missing != ("EXT-CONFIRM-MISSING" in codes):
        problems.append(f"{name}: 確認の足りない項目の有無と、EXT-CONFIRM-MISSING の有無が合わない（10 §6 の3）")
    changed = next((item.get("paths") for item in items if item.get("kind") == "check-change"), [])
    for command in result.get("changeCommands") or []:
        if command[-len(changed) - 1 :] != ["--", *changed]:
            problems.append(f"{name}: changeCommands のパスが、check-change の paths と違う（10 §7）")
    if result["status"] == "passed" and [item.get("path") for item in result.get("written") or []] != [result["plan"].get("path")]:
        problems.append(f"{name}: written が対象の PLAN でない（10 §7）")


def check_files(name: str, files: object, problems: list[str], *, allow_doc_build: bool = False) -> None:
    """expected.json の files の形（03 §4.1、doc-build は deleted と text 省略を許す）を確かめる。"""
    if not isinstance(files, list):
        problems.append(f"{name}: files が配列でない（§4.1）")
        return
    for index, item in enumerate(files):
        where = f"{name}: files[{index}]"
        if not isinstance(item, dict):
            problems.append(f"{where} がオブジェクトでない（§4.1）")
            continue
        unknown = item.keys() - FILE_KEYS
        if unknown:
            problems.append(f"{where} に未知のキーがある: {sorted(unknown)}（§4.1）")
        if not relative_path_ok(item.get("path")):
            problems.append(f"{where}: path が相対パスでない: {item.get('path')!r}（§4.1）")
        change = item.get("change")
        if allow_doc_build:
            if change not in ("created", "modified", "deleted"):
                problems.append(f"{where}: change が created、modified、deleted のどれでもない（§4.1）")
            if change == "deleted" and ("text" in item or "record" in item):
                problems.append(f"{where}: deleted に text か record を書いている（§4.1）")
            if change in ("created", "modified") and "record" in item:
                problems.append(f"{where}: doc-build の files に record は使えない（§4.1）")
        else:
            if change not in ("created", "modified"):
                problems.append(f"{where}: change が created か modified でない（§4.1）")
            if ("text" in item) == ("record" in item):
                problems.append(f"{where}: text と record のどちらか1つだけを書いていない（§4.1）")
        if "text" in item and not isinstance(item["text"], str):
            problems.append(f"{where}: text が文字列でない（§4.1）")
        if "record" in item:
            record = item["record"]
            if not isinstance(record, dict) or not RECORD_REQUIRED <= record.keys() <= set(RECORD_KEYS):
                problems.append(f"{where}: record に必須のキー {sorted(RECORD_REQUIRED)} がないか、記録にないキーがある（§4.1）")
    paths = [item.get("path") for item in files if isinstance(item, dict) and isinstance(item.get("path"), str)]
    if paths != sorted(set(paths)):
        problems.append(f"{name}: files がパスの順でないか、重複がある（§4.1）")


def check_doc_build_result(name: str, args: list[str], result: dict, files: object, exit_code: object, problems: list[str]) -> None:
    """doc build の期待値が、13_doc_build §1.2・§3・§6・§7 の中で食い違わないかを確かめる。"""
    status = result.get("status")
    check_only = result.get("checkOnly")
    output_dir = result.get("outputDir")
    written = result.get("written") or []
    unchanged = result.get("unchanged") or []
    deleted = result.get("deleted") or []
    diagnostics = [d for d in result.get("diagnostics") or [] if isinstance(d, dict)]
    codes = {d.get("code") for d in diagnostics}
    if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
        problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（13 §6、01 §6.2）")
    if check_only != ("--check" in args):
        problems.append(f"{name}: checkOnly が --check の有無と一致しない（13 §6）")
    if status == "error":
        if len(diagnostics) != 1 or not (codes <= DOC_BUILD_ERROR_CODES):
            problems.append(f"{name}: doc-build の error なのに、診断が error 停止コード1件でない（13 §1.2）")
    else:
        severities = {d.get("severity") for d in diagnostics}
        computed = "failed" if ("error" in severities or "EXT-INPUT-CHANGED" in codes) else "passed_with_warnings" if "warning" in severities else "passed"
        if status != computed:
            problems.append(f"{name}: status が診断から決まる {computed} でない（13 §1.2、01 §6.1）")
    for field_name, items in (("written", written), ("unchanged", unchanged), ("deleted", deleted)):
        if items != sorted(set(items)):
            problems.append(f"{name}: {field_name} がコードポイント辞書順でないか、重複がある（13 §6）")
    if (set(written) & set(unchanged)) or (set(written) & set(deleted)) or (set(unchanged) & set(deleted)):
        problems.append(f"{name}: written・unchanged・deleted に重複するパスがある（13 §6）")
    file_items = files if isinstance(files, list) else []
    if codes & DOC_BUILD_STOP_EARLY:
        if output_dir is not None or written or unchanged or deleted:
            problems.append(f"{name}: 手順 1〜5 で停止したのに outputDir が null か written/unchanged/deleted が空でない（13 §6）")
    elif codes & DOC_BUILD_STOP_LATE:
        if not isinstance(output_dir, str) or written or unchanged or deleted:
            problems.append(f"{name}: 手順 6〜8 で停止したのに outputDir が文字列でないか written/unchanged/deleted が空でない（13 §6）")
    else:
        if not isinstance(output_dir, str):
            problems.append(f"{name}: doc-build の手順 9 で outputDir が null である（13 §6）")
    if (check_only or status in ("failed", "error")) and file_items:
        problems.append(f"{name}: checkOnly または failed/error なのに files が空でない（13 §1.2・§3）")
    if check_only and isinstance(output_dir, str) and not (codes & (DOC_BUILD_STOP_EARLY | DOC_BUILD_STOP_LATE)):
        stale_paths = [d.get("path") for d in diagnostics if d.get("code") == "DOC-BUILD-STALE"]
        expected_stale = sorted(f"{output_dir}/{rel}" for rel in (*written, *deleted))
        if stale_paths != expected_stale:
            problems.append(f"{name}: DOC-BUILD-STALE のパス一覧が written + deleted と一致しない（13 §1.2 の9）")
    if not check_only and status in ("passed", "passed_with_warnings") and isinstance(output_dir, str):
        changes = {item["path"]: item.get("change") for item in file_items if isinstance(item, dict) and isinstance(item.get("path"), str)}
        manifest_rel = f"{output_dir}/.bitz-doc-manifest.json"
        expected_rel_paths = [f"{output_dir}/{rel}" for rel in (*written, *deleted)]
        prefixes = {""} | {
            path[: -len(sample)]
            for sample in (expected_rel_paths[:1] or [manifest_rel])
            for path in changes
            if path.endswith("/" + sample)
        }

        def matches_prefix(prefix: str) -> bool:
            w_ok = all(changes.get(prefix + f"{output_dir}/{rel}") in ("created", "modified") for rel in written)
            d_ok = all(changes.get(prefix + f"{output_dir}/{rel}") == "deleted" for rel in deleted)
            allowed = {prefix + f"{output_dir}/{rel}" for rel in (*written, *deleted)} | {prefix + manifest_rel}
            extra_ok = set(changes) <= allowed
            return w_ok and d_ok and extra_ok

        matched = [prefix for prefix in sorted(prefixes) if matches_prefix(prefix)]
        if not matched:
            problems.append(f"{name}: files が written・deleted・.bitz-doc-manifest.json と対応しない（13 §1.2・§6）")
        else:
            manifest_path = matched[0] + manifest_rel
            manifest_entry = next((item for item in file_items if isinstance(item, dict) and item.get("path") == manifest_path), None)
            if manifest_entry and "text" in manifest_entry and isinstance(manifest_entry["text"], str):
                try:
                    manifest_obj = json.loads(manifest_entry["text"])
                except ValueError as error:
                    problems.append(f"{name}: {manifest_path} の text が JSON でない: {error}")
                else:
                    manifest_schema = load_result_schemas()["doc-manifest.schema.json"]
                    m_errors = list(jsonschema.Draft202012Validator(manifest_schema).iter_errors(manifest_obj))
                    if m_errors:
                        problems.append(f"{name}: {manifest_path} が doc-manifest.schema.json に合わない: {m_errors[0].message}")
                    if manifest_entry["text"] != json.dumps(manifest_obj, ensure_ascii=False, indent=2) + "\n":
                        problems.append(f"{name}: {manifest_path} がインデント 2・末尾改行ありの整形でない（13 §3）")
                    if manifest_obj.get("files") != sorted((*written, *unchanged)):
                        problems.append(f"{name}: {manifest_path} の files が written + unchanged の辞書順と一致しない（13 §3）")


def scope_class(path: str) -> str | None:
    """パスだけで決まる、比べないファイルの分類（14_scope §5 の1〜3）。"""
    for root, kind in SCOPE_RESERVED.items():
        if path == root or path.startswith(root + "/"):
            return kind
    return "records" if SCOPE_RECORD.fullmatch(path) else None


def check_scope_result(name: str, args: list[str], result: dict, exit_code: object, problems: list[str]) -> None:
    """scope の期待値が、14_scope §1、§3.2、§5、§6 の中で食い違わないかを確かめる。スキーマが求める形は、ここでは見ない。"""
    if exit_code != EXIT_BY_STATUS[result["status"]]:
        problems.append(f"{name}: 終了コードが status {result['status']} の {EXIT_BY_STATUS[result['status']]} でない（14 §1）")
    excluded = result["excluded"]
    lists = {key: result[key] for key in ("requested", "compared", "waiting", "added", "outside", "outsideWorkspace", "inside")}
    lists |= {f"excluded.{key}": value for key, value in excluded.items()}
    lists |= {f"inside の {item['path']} の tasks": item["tasks"] for item in result["inside"]}
    lists |= {f"waiting の {item['id']} の requires": item["requires"] for item in result["waiting"]}
    lists |= {f"added の {item['id']} の changes": item["changes"] for item in result["added"]}
    for where, items in lists.items():
        keys = [item.get("id", item.get("path")) if isinstance(item, dict) else item for item in items]
        if keys != sorted(set(keys)):
            problems.append(f"{name}: {where} がコードポイントの順でないか、重複がある（14 §6）")
    if result["requested"] != sorted(arg for arg in args if re.fullmatch(r"TASK-[0-9]{3,}", arg)):
        problems.append(f"{name}: requested が args の TASK の ID と一致しない（14 §6）")
    if result["status"] == "error":
        codes = {d.get("code") for d in result["diagnostics"]}
        if not any(codes <= stop for stop in SCOPE_STOPS):
            problems.append(f"{name}: scope の error の診断 {sorted(codes, key=str)} が、1つの手順で返るものでない（14 §1）")
        return
    compared, waiting = {item["id"] for item in result["compared"]}, {item["id"] for item in result["waiting"]}
    if compared & waiting:
        problems.append(f"{name}: compared と waiting の両方にある TASK がある（14 §3.2）")
    if result["requested"] and compared != set(result["requested"]):
        problems.append(f"{name}: 指定した TASK と compared が一致しない（14 §3.2）")
    if not {item["id"] for item in result["added"]} <= compared | waiting:
        problems.append(f"{name}: added に、compared にも waiting にもない TASK がある（14 §3.4）")
    if not {task for item in result["inside"] for task in item["tasks"]} <= compared:
        problems.append(f"{name}: inside の tasks に、比べる TASK でないものがある（14 §6）")
    placed = [(item if isinstance(item, str) else item["path"], kind) for kind, items in {"outside": result["outside"], "inside": result["inside"], **excluded}.items() for item in items]
    if len({path for path, _ in placed}) != len(placed):
        problems.append(f"{name}: 2つ以上の分類に入るファイルがある（14 §5）")
    for path, kind in placed:
        if scope_class(path) != (kind if kind in ("journal", "plans", "records") else None):
            problems.append(f"{name}: {path} の分類が {kind} でない（14 §5 の1〜3）")
    for item in excluded["records"]:
        match = SCOPE_RECORD.fullmatch(item["path"])
        if match and (item["task"] != match.group(1) or item["compared"] != (item["task"] in compared)):
            problems.append(f"{name}: 記録 {item['path']} の task か compared が、パスと比べる TASK から決まるものでない（14 §6）")


def ids_rules() -> dict:
    """ids の定数（ids-result.schema.json の $defs/rules。17_ids）。"""
    return load_result_schemas()["ids-result.schema.json"]["$defs"]["rules"]["const"]


def ids_document(path: str, rules: dict) -> str | None:
    """パスが、種別の置き場にある文書のものなら、その ID（17_ids §2）。"""
    parent, _, file_name = path.rpartition("/")
    match = re.fullmatch(rules["fileNamePattern"], file_name)
    if match is None:
        return None
    place = rules["kinds"][match.group(1)]
    inside = parent == place["directory"] or (place["recursive"] and parent.startswith(place["directory"] + "/"))
    return f"{match.group(1)}-{match.group(2)}" if inside else None


def ids_place_key(place: dict) -> tuple:
    """場所の並びの鍵（17_ids §6。worktree の null を先にする）。"""
    return place["kind"], place["name"], place["worktree"] is not None, place["worktree"] or ""


def check_ids_result(name: str, manifest: dict, args: list[str], result: dict, exit_code: object, problems: list[str]) -> None:
    """ids の期待値が、17_ids §1〜§3、§5、§6 の中で食い違わないかを確かめる。スキーマが求める形は、ここでは見ない。

    fixture はブランチとワークツリーが1つずつの1本の履歴なので（03 §3）、場所の数と名前が決まり、重なりとファイルを見られないワークツリーはない。
    """
    rules = ids_rules()
    if exit_code != EXIT_BY_STATUS[result["status"]]:
        problems.append(f"{name}: 終了コードが status {result['status']} の {EXIT_BY_STATUS[result['status']]} でない（17 §1、01 §6.2）")
    following = result["operation"] == "ids-next"
    if following and args[:3] != ["ids", "next", result["kind"]]:
        problems.append(f"{name}: kind が args の種別と一致しない（17 §6）")
    if result["status"] == "error":
        for diagnostic in result["diagnostics"]:
            if diagnostic["code"] not in IDS_STOPS[result["operation"]]:
                problems.append(f"{name}: {diagnostic['code']} は {result['operation']} が返す診断でない（17 §1〜§4）")
            elif diagnostic["code"] != "EXT-MULTI-UNSUPPORTED" and diagnostic["path"] is not None:
                problems.append(f"{name}: {diagnostic['code']} の path が null でない（17 §3.3、§4.1、01 §7）")
        return
    commits = committed_steps(manifest)
    count = 1 if commits else 0
    if result["places"] != {"refs": count, "worktreeHeads": count, "worktreeFiles": 1}:
        problems.append(f"{name}: places が、1本の履歴の場所の数（コミットが{'ある' if commits else 'ない'}）と一致しない（17 §3）")
    if result["unseen"]:
        problems.append(f"{name}: ワークツリーが1つなのに unseen がある（17 §3.2）")
    if following:
        check_ids_next(name, args, result, rules, bool(commits), problems)
        return
    if len(result["base"]) != 1 or not COMMIT_PLACEHOLDER.fullmatch(result["base"][0]):
        problems.append(f"{name}: base が、1本の履歴の1つのコミット（{{{{commit:N}}}}）でない（17 §4.1）")
    if result["overlaps"]:
        problems.append(f"{name}: 1本の履歴なのに overlaps がある（17 §4.3）")
    identifiers = [item["id"] for item in result["added"]]
    if identifiers != sorted(set(identifiers)):
        problems.append(f"{name}: added がコードポイントの順でないか、重複がある（17 §6）")
    for item in result["added"]:
        if item["paths"] != sorted(set(item["paths"])):
            problems.append(f"{name}: {item['id']} の paths がコードポイントの順でないか、重複がある（17 §6）")
        for path in item["paths"]:
            if ids_document(path, rules) != item["id"]:
                problems.append(f"{name}: {path} が {item['id']} の文書のパスでない（17 §2）")


def check_ids_next(name: str, args: list[str], result: dict, rules: dict, committed: bool, problems: list[str]) -> None:
    """ids next の空き番号と、最大の番号の文書（17_ids §5、§6）。"""
    kind, highest = result["kind"], result["max"]
    count = args[args.index("--count") + 1] if "--count" in args else str(rules["defaultCount"])
    start = 1 if highest is None else highest["number"] + 1
    wanted = [f"{kind}-{number:0{rules['minimumDigits']}d}" for number in range(start, start + int(count))] if re.fullmatch(rules["countPattern"], count) else []
    if result["ids"] != wanted:
        problems.append(f"{name}: ids が、最大の番号の次からの {count} 個の連続した番号でない（17 §5）")
    if highest is None:
        return
    found = highest["found"]
    keys = [(item["id"], ids_place_key(item["place"]), item["path"]) for item in found]
    if keys != sorted(set(keys)):
        problems.append(f"{name}: max.found が id・place・path の順でないか、重複がある（17 §6）")
    places = [{"kind": "worktree-files", "name": INITIAL_BRANCH, "worktree": "."}]
    if committed:
        places += [{"kind": "branch", "name": INITIAL_BRANCH, "worktree": None}, {"kind": "worktree-head", "name": INITIAL_BRANCH, "worktree": "."}]
    for item in found:
        if item["place"] not in places:
            problems.append(f"{name}: max.found の place が、1本の履歴の場所でない: {item['place']}（17 §3）")
        if ids_document(item["path"], rules) != item["id"]:
            problems.append(f"{name}: {item['path']} が {item['id']} の文書のパスでない（17 §2）")
        prefix, _, digits = item["id"].partition("-")
        if prefix != kind or int(digits) != highest["number"]:
            problems.append(f"{name}: max.found の {item['id']} が、{kind} の番号 {highest['number']} の文書でない（17 §6）")
    in_branch, in_head = ({(item["id"], item["path"]) for item in found if item["place"]["kind"] == place} for place in ("branch", "worktree-head"))
    if in_branch != in_head:
        problems.append(f"{name}: 同じコミットを指す branch と worktree-head の文書が一致しない（17 §3）")


def task_done_arg_ids(args: list[str]) -> list[str]:
    """task done の args から、オプションの値を除いた位置引数（TASK ID）を指定順に返す。"""
    ids: list[str] = []
    skip_next = False
    for arg in args[2:]:
        if skip_next:
            skip_next = False
            continue
        if arg in ("--base", "--workspace", "--format"):
            skip_next = True
            continue
        if arg.startswith("-"):
            continue
        ids.append(arg)
    return ids


def check_task_done_result(name: str, args: list[str], result: dict, files: object, exit_code: object, problems: list[str]) -> None:
    """task done の期待値が、16_task_done §1〜§4 の中で食い違わないかを確かめる。"""
    status = result.get("status")
    dry_run = result.get("dryRun")
    tasks = [t for t in result.get("tasks") or [] if isinstance(t, dict)]
    doc_build = result.get("docBuild")
    lint = result.get("lint")
    diagnostics = [d for d in result.get("diagnostics") or [] if isinstance(d, dict)]
    file_items = files if isinstance(files, list) else []

    if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
        problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（16 §3、01 §6.2）")
    if dry_run != ("--dry-run" in args):
        problems.append(f"{name}: dryRun が --dry-run の有無と一致しない（16 §4）")

    # 初期エラー（ワークスペース決定・Core 互換確認）
    if not tasks:
        codes = {d.get("code") for d in diagnostics}
        if status != "error" or doc_build is not None or lint is not None or len(diagnostics) != 1 or not (codes <= TASK_DONE_INITIAL_ERRORS):
            problems.append(f"{name}: tasks が空のときは初期エラー 1 件で status error・docBuild/lint null でなければならない（16 §2 の 1・2）")
        if file_items:
            problems.append(f"{name}: 初期エラーなのに files が空でない（16 §2）")
        return

    expected_ids = task_done_arg_ids(args)
    if [t.get("id") for t in tasks] != expected_ids:
        problems.append(f"{name}: tasks の ID の並びが args の指定順 {expected_ids} と一致しない（16 §1）")

    for task in tasks:
        t_status = task.get("status")
        written_paths = task.get("writtenPaths") or []
        if task.get("changed") != (len(written_paths) > 0):
            problems.append(f"{name}: tasks の {task.get('id')} の changed が writtenPaths の有無と一致しない（16 §2 の 4）")
        if dry_run and (task.get("changed") or written_paths):
            problems.append(f"{name}: --dry-run なのに {task.get('id')} に changed または writtenPaths がある（16 §2 の 4）")
        if t_status in ("failed", "blocked", "error", "not_run") and (task.get("changed") or written_paths):
            problems.append(f"{name}: {task.get('id')} が {t_status} なのに changed または writtenPaths がある（16 §2）")

    all_tasks_passed = all(t.get("status") in ("passed", "passed_with_warnings") for t in tasks)
    if not all_tasks_passed and (doc_build is not None or lint is not None):
        problems.append(f"{name}: 全 TASK が通過していないのに docBuild または lint が null でない（16 §2 の 3・4）")
    if all_tasks_passed and doc_build is None:
        problems.append(f"{name}: 全 TASK が通過したのに docBuild が null である（16 §2 の 5）")
    if doc_build is None and lint is not None:
        problems.append(f"{name}: docBuild が null なのに lint が null でない（16 §2）")

    if isinstance(doc_build, dict):
        db_status = doc_build.get("status")
        db_reason = doc_build.get("reason")
        db_out = doc_build.get("outputDir")
        db_written = doc_build.get("written") or []
        db_unchanged = doc_build.get("unchanged") or []
        db_deleted = doc_build.get("deleted") or []
        if "--no-doc-build" in args and (db_status != "skipped" or db_reason != "no-doc-build"):
            problems.append(f"{name}: --no-doc-build 指定時は docBuild が skipped / no-doc-build でなければならない（16 §2 の 5）")
        if "--no-doc-build" not in args and db_reason == "no-doc-build":
            problems.append(f"{name}: --no-doc-build 未指定なのに docBuild.reason が no-doc-build である（16 §2 の 5）")
        if db_status == "skipped":
            if db_reason not in ("no-doc-build", "not-configured") or db_out is not None or db_written or db_unchanged or db_deleted:
                problems.append(f"{name}: docBuild が skipped なのに reason・outputDir・配列が 16 §2 の 5 と合わない")
        elif db_status == "planned":
            if not dry_run or db_reason is not None or db_out is not None or db_written or db_unchanged or db_deleted:
                problems.append(f"{name}: docBuild が planned なのに dryRun・reason・outputDir・配列が 16 §2 の 5 と合わない")
        elif db_status in ("passed", "passed_with_warnings"):
            if dry_run or db_reason is not None or not isinstance(db_out, str):
                problems.append(f"{name}: docBuild が {db_status} なのに dryRun・reason・outputDir が 16 §2 の 5 と合わない")
            for field_name, items in (("written", db_written), ("unchanged", db_unchanged), ("deleted", db_deleted)):
                if items != sorted(set(items)):
                    problems.append(f"{name}: docBuild.{field_name} がコードポイント辞書順でないか、重複がある（13 §6）")
            if (set(db_written) & set(db_unchanged)) or (set(db_written) & set(db_deleted)) or (set(db_unchanged) & set(db_deleted)):
                problems.append(f"{name}: docBuild の written・unchanged・deleted に重複するパスがある（13 §6）")
        elif db_status in ("failed", "error"):
            if dry_run or db_reason is not None or lint is not None:
                problems.append(f"{name}: docBuild が {db_status} なのに dryRun・reason・lint が 16 §2 の 5 と合わない")
        if db_status in ("passed", "passed_with_warnings", "skipped", "planned") and lint is None:
            problems.append(f"{name}: docBuild が {db_status} なのに lint が null である（16 §2 の 6）")

    if isinstance(lint, dict) and lint.get("onlyNewWarnings") != ("--only-new-warnings" in args):
        problems.append(f"{name}: lint.onlyNewWarnings が --only-new-warnings の有無と一致しない（16 §2 の 6）")

    # 16 §3: トップレベル status 集約規則
    statuses = [t.get("status") for t in tasks]
    if isinstance(doc_build, dict):
        statuses.append(doc_build.get("status"))
    if isinstance(lint, dict):
        statuses.append(lint.get("status"))
    severities = {d.get("severity") for d in diagnostics}
    if "error" in statuses:
        computed = "error"
    elif any(s in ("failed", "blocked") for s in statuses) or "error" in severities:
        computed = "failed"
    elif "passed_with_warnings" in statuses or "warning" in severities:
        computed = "passed_with_warnings"
    else:
        computed = "passed"
    if status != computed:
        problems.append(f"{name}: status が工程結果と診断から決まる {computed} でない（16 §3）")

    # files との整合
    if dry_run and file_items:
        problems.append(f"{name}: --dry-run なのに files が空でない（16 §5）")
        return

    task_written = [p for t in tasks for p in (t.get("writtenPaths") or [])]
    doc_ran = isinstance(doc_build, dict) and doc_build.get("status") in ("passed", "passed_with_warnings") and isinstance(doc_build.get("outputDir"), str)
    if not task_written and not doc_ran:
        if file_items:
            problems.append(f"{name}: TASK 書換えも docBuild 実行もないのに files が空でない（16 §5）")
        return

    changes = {item["path"]: item.get("change") for item in file_items if isinstance(item, dict) and isinstance(item.get("path"), str)}
    doc_out = doc_build["outputDir"] if doc_ran else None
    doc_written = doc_build["written"] if doc_ran else []
    doc_unchanged = doc_build["unchanged"] if doc_ran else []
    doc_deleted = doc_build["deleted"] if doc_ran else []
    manifest_rel = f"{doc_out}/.bitz-doc-manifest.json" if doc_out is not None else None
    samples = task_written[:1] or ([f"{doc_out}/{rel}" for rel in (*doc_written, *doc_deleted)][:1] if doc_out else []) or ([manifest_rel] if manifest_rel else [])
    prefixes = {""} | {path[: -len(sample)] for sample in samples for path in changes if path.endswith("/" + sample)}

    def matches_prefix(prefix: str) -> bool:
        t_ok = all(changes.get(prefix + p) == "modified" for p in task_written)
        allowed = {prefix + p for p in task_written}
        if doc_out is not None and manifest_rel is not None:
            w_ok = all(changes.get(prefix + f"{doc_out}/{rel}") in ("created", "modified") for rel in doc_written)
            d_ok = all(changes.get(prefix + f"{doc_out}/{rel}") == "deleted" for rel in doc_deleted)
            allowed |= {prefix + f"{doc_out}/{rel}" for rel in (*doc_written, *doc_deleted)} | {prefix + manifest_rel}
            return t_ok and w_ok and d_ok and set(changes) <= allowed
        return t_ok and set(changes) == allowed

    matched = [prefix for prefix in sorted(prefixes) if matches_prefix(prefix)]
    if not matched:
        problems.append(f"{name}: files が tasks[].writtenPaths および docBuild の変更と対応しない（16 §2・§5）")
    elif doc_out is not None and manifest_rel is not None:
        manifest_path = matched[0] + manifest_rel
        manifest_entry = next((item for item in file_items if isinstance(item, dict) and item.get("path") == manifest_path), None)
        if manifest_entry and "text" in manifest_entry and isinstance(manifest_entry["text"], str):
            try:
                manifest_obj = json.loads(manifest_entry["text"])
            except ValueError as error:
                problems.append(f"{name}: {manifest_path} の text が JSON でない: {error}")
            else:
                manifest_schema = load_result_schemas()["doc-manifest.schema.json"]
                m_errors = list(jsonschema.Draft202012Validator(manifest_schema).iter_errors(manifest_obj))
                if m_errors:
                    problems.append(f"{name}: {manifest_path} が doc-manifest.schema.json に合わない: {m_errors[0].message}")
                if manifest_entry["text"] != json.dumps(manifest_obj, ensure_ascii=False, indent=2) + "\n":
                    problems.append(f"{name}: {manifest_path} がインデント 2・末尾改行ありの整形でない（13 §3）")
                if manifest_obj.get("files") != sorted((*doc_written, *doc_unchanged)):
                    problems.append(f"{name}: {manifest_path} の files が docBuild の written + unchanged の辞書順と一致しない（13 §3）")


def check_write_result(name: str, result: dict, files: object, exit_code: object, problems: list[str]) -> None:
    """書くコマンドの期待値が、files（03 §5 の1）と 09_write_commands §1.4、§3.5、§4.5、§5.4 の中で食い違わないかを確かめる。"""
    status, operation = result.get("status"), result.get("operation")
    if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
        problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（01 §6.2）")
    written = [item for item in result.get("written") or [] if isinstance(item, dict) and isinstance(item.get("path"), str)]
    paths = [item["path"] for item in written]
    if paths != sorted(set(paths)):
        problems.append(f"{name}: written がパスの順でないか、重複がある（09 §1.4）")
    changes = {item["path"]: item.get("change") for item in files if isinstance(item, dict) and isinstance(item.get("path"), str)} if isinstance(files, list) else {}
    wanted = [(path, WRITTEN_CHANGES.get(item.get("change"))) for path, item in zip(paths, written, strict=True)]
    prefixes = {""} | {path[: -len(paths[0])] for path in changes if paths and path.endswith("/" + paths[0])}
    if not any(all(changes.get(prefix + path) == change for path, change in wanted) for prefix in prefixes):
        problems.append(f"{name}: written の各パスに対応する files がないか、change が対応しない（§5 の1）")
    if status == "error":
        return
    if operation == "record-verify":
        records = [record for record in result.get("records") or [] if isinstance(record, dict)]
        tasks = [record.get("task") for record in records]
        if tasks != sorted(set(tasks), key=str):
            problems.append(f"{name}: records が TASK の ID の順でないか、重複がある（09 §3.5）")
        places = [f".spec/extensions/bitz-sdd/{task}/observations/verify-{result.get('commit')}.json" for task in tasks]
        if [record.get("path") for record in records] != places or sorted(places) != paths:
            problems.append(f"{name}: records のパスが、TASK と commit で決まる記録の置き場か、written と合わない（09 §1.1、§3.5）")
        local = [d.get("path") for d in result.get("diagnostics") or [] if isinstance(d, dict) and d.get("code") == "EXT-RECORD-LOCAL-PATH"]
        if any(path not in places for path in local):
            problems.append(f"{name}: EXT-RECORD-LOCAL-PATH のパスが、書いた記録のパスでない（09 §3.5.1）")
        wanted = "failed" if any(record.get("status") == "failed" for record in records) else "passed_with_warnings" if local else "passed"
        if status != wanted:
            problems.append(f"{name}: status が、記録の status と EXT-RECORD-LOCAL-PATH から決まる {wanted} でない（09 §3.5）")
    elif operation == "journal-add" and paths != [f".spec/journal/{result.get('task')}.md"]:
        problems.append(f"{name}: written が task の JOURNAL でない（09 §1.1、§4.5）")
    elif operation == "plan-new":
        plan = result.get("plan") if isinstance(result.get("plan"), dict) else {}
        if [plan.get("path")] != paths or plan.get("path") != f".spec/plans/{plan.get('id')}.md":
            problems.append(f"{name}: plan のパスが、ID で決まる PLAN の置き場か、written と合わない（09 §1.1、§5.4）")


def connection_rules() -> dict:
    """つながりの定数（links-result.schema.json の $defs/rules。11_links）。"""
    return load_result_schemas()["links-result.schema.json"]["$defs"]["rules"]["const"]


def kind_of(identifier: object, rules: dict) -> str | None:
    """ID の接頭辞で決まる kind（11_links §2.2、§5）。"""
    return rules["kindByPrefix"].get(identifier.split("-")[0]) if isinstance(identifier, str) else None


def check_connection_result(name: str, result: dict, exit_code: object, problems: list[str]) -> None:
    """links と graph の期待値の状態、終了コード、診断が、11_links §1、§2 の中で食い違わないかを確かめる。スキーマが求める形は、ここでは見ない。"""
    status = result.get("status")
    diagnostics = [d for d in result.get("diagnostics") or [] if isinstance(d, dict)]
    codes = [d.get("code") for d in diagnostics]
    if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
        problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（11 §1、01 §6.2）")
    unknown = sorted(set(codes) - CONNECTION_CODES, key=str)
    if unknown:
        problems.append(f"{name}: links と graph が返さない診断がある: {unknown}（11 §1、§2）")
    stopping = set(codes) & (CONNECTION_STOPPING | {"EXT-DOCUMENT-UNAVAILABLE"})
    computed = "error" if stopping else "failed" if "EXT-CORE-INDEX-FAILED" in codes else "passed"
    if status != computed:
        problems.append(f"{name}: status が診断から決まる {computed} でない（11 §1 の3と4）")
    if set(codes) & CONNECTION_STOPPING and len(diagnostics) != 1:
        problems.append(f"{name}: ワークスペース、doctor、索引を使えない error なのに、診断が1件でない（11 §1 の1、§2.1）")
    missing = [d.get("path") for d in diagnostics if d.get("code") == "EXT-DOCUMENT-UNAVAILABLE"]
    if missing and not (missing == [None] or (len(missing) >= 2 and None not in missing)):
        problems.append(f"{name}: EXT-DOCUMENT-UNAVAILABLE のパスが、文書のない1件の null か、2つ以上の文書ごとの1件でない（11 §1 の3）")
    if result.get("operation") == "links":
        check_links_result(name, result, problems)
    elif status != "error":
        check_graph_result(name, result, problems)


def check_links_result(name: str, result: dict, problems: list[str]) -> None:
    """links の期待値が、11_links §3、§4 の中で食い違わないかを確かめる。"""
    rules = connection_rules()
    document = result.get("document")
    if not isinstance(document, dict):
        return
    own, own_path = document.get("id"), document.get("path")
    if document.get("kind") != kind_of(own, rules):
        problems.append(f"{name}: document の kind が、ID の接頭辞で決まる {kind_of(own, rules)} でない（11 §2.2）")
    outgoing, incoming = result.get("outgoing") or {}, result.get("incoming") or {}

    def items(side: dict, key: str) -> list[dict]:
        return [item for item in side.get(key) or [] if isinstance(item, dict)]

    def ordered(values: list, where: str, *, unique: bool = True) -> None:
        if values != (sorted(set(values)) if unique else sorted(values)):
            problems.append(f"{name}: {where}（11 §4）")

    def source_kind(item: dict, where: str) -> None:
        journal = item.get("kind") == "journal"
        if journal and (not str(item.get("id")).startswith("TASK-") or item.get("path") != f".spec/journal/{item.get('id')}.md"):
            problems.append(f"{name}: {where} の journal が、TASK の ID の JOURNAL のファイルでない（11 §2.2）")
        if not journal and item.get("kind") != kind_of(item.get("id"), rules):
            problems.append(f"{name}: {where} の kind が、ID の接頭辞で決まる kind でない（11 §2.2）")
        if item.get("path") == own_path:
            problems.append(f"{name}: {where} に対象の文書自身がある（入るものは対象でない文書から。11 §4）")

    relations = items(outgoing, "relations")
    ordered([(r.get("relation"), r.get("value")) for r in relations], "outgoing.relations が relation、value の順でないか、重複がある")
    for relation in relations:
        if relation.get("id") != str(relation.get("value")).split(":")[0]:
            problems.append(f"{name}: outgoing.relations の id が、value（規範文の ID なら : の前）でない（11 §3.1）")
    relations = items(incoming, "relations")
    ordered([(r.get("relation"), r.get("value"), r.get("path")) for r in relations], "incoming.relations が relation、value、path の順でないか、重複がある")
    for relation in relations:
        source_kind(relation, "incoming.relations")
        if str(relation.get("value")).split(":")[0] != own:
            problems.append(f"{name}: incoming.relations の value が、対象の ID を示さない（11 §3.1）")
        if (relation.get("relation") == "journal") != (relation.get("kind") == "journal"):
            problems.append(f"{name}: incoming.relations の journal の関係が、JOURNAL からのものでない（11 §3.1）")
    ordered([link.get("line") for link in items(outgoing, "links")], "outgoing.links が line の順でない", unique=False)
    links = items(incoming, "links")
    ordered([(link.get("path"), link.get("line")) for link in links], "incoming.links が path、line の順でない", unique=False)
    for link in links:
        source_kind(link, "incoming.links")
    mentions = items(outgoing, "mentions")
    ordered([mention.get("id") for mention in mentions], "outgoing.mentions が id の順でないか、重複がある")
    if own in {mention.get("id") for mention in mentions}:
        problems.append(f"{name}: outgoing.mentions に自分の ID がある（11 §3.3）")
    for side in (mentions, items(incoming, "mentions")):
        for mention in side:
            lines = mention.get("lines") or []
            if lines != sorted(set(lines)):
                problems.append(f"{name}: mentions の lines が昇順でないか、重複がある（11 §3.3、§4）")
    mentions = items(incoming, "mentions")
    ordered([mention.get("path") for mention in mentions], "incoming.mentions が path の順でないか、重複がある")
    for mention in mentions:
        source_kind(mention, "incoming.mentions")
        if mention.get("id") == own:
            problems.append(f"{name}: incoming.mentions に、対象と同じ ID の文書がある（自分の ID への言及は数えない。11 §3.3）")


def mermaid_text(result: dict, rules: dict) -> list[list[str]]:
    """graph の結果から決まる mermaid の行（11_links §5）。path が null の節点は、文書がないか2つ以上あるかを結果から決められないので、2つの候補を持つ。"""

    def escape(title: str) -> str:
        out = []
        for char in title:
            if char in rules["mermaidEscaped"]:
                out.append(f"#{ord(char)};")
            elif unicodedata.category(char) == "Cc" or char in "\u2028\u2029":
                out.append("\ufffd")
            else:
                out.append(char)
        return "".join(out)

    def node_name(identifier: object) -> str:
        return str(identifier).replace("-", "_")

    lines = [["graph LR"]]
    for node in result.get("nodes") or []:
        name, identifier = node_name(node.get("id")), node.get("id")
        if node.get("path") is None:
            lines.append([f'  {name}["{identifier}<br/>{label}"]' for label in (rules["missingLabel"], rules["duplicateLabel"])])
        elif node.get("title") is None:
            lines.append([f'  {name}["{identifier}"]'])
        else:
            lines.append([f'  {name}["{identifier}<br/>{escape(node["title"])}"]'])
    lines += [[f"  {node_name(e.get('from'))} -->|{e.get('relation')}| {node_name(e.get('to'))}"] for e in result.get("edges") or []]
    return [*lines, [f"  style {node_name(result.get('root'))} stroke-width:4px"]]


def check_graph_result(name: str, result: dict, problems: list[str]) -> None:
    """graph の期待値が、11_links §5 の中で食い違わないかを確かめる。"""
    rules = connection_rules()
    nodes = [node for node in result.get("nodes") or [] if isinstance(node, dict)]
    edges = [edge for edge in result.get("edges") or [] if isinstance(edge, dict)]
    keys = [(node.get("distance"), node.get("id")) for node in nodes]
    if keys != sorted(set(keys)) or len({node.get("id") for node in nodes}) != len(nodes):
        problems.append(f"{name}: nodes が距離、ID の順でないか、同じ ID がある（11 §5）")
    distance = {node.get("id"): node.get("distance") for node in nodes}
    if [identifier for identifier, d in distance.items() if d == 0] != [result.get("root")]:
        problems.append(f"{name}: 距離0の節点が、対象の ID の1つだけでない（11 §5 の1）")
    if any(isinstance(d, int) and isinstance(result.get("depth"), int) and d > result["depth"] for d in distance.values()):
        problems.append(f"{name}: 距離が --depth を超える節点がある（11 §5 の1）")
    for node in nodes:
        if node.get("kind") != kind_of(node.get("id"), rules):
            problems.append(f"{name}: 節点 {node.get('id')} の kind が、ID の接頭辞で決まる kind でない（11 §5）")
        if node.get("path") is None and node.get("title") is not None:
            problems.append(f"{name}: 節点 {node.get('id')} の path が null なのに title が null でない（11 §5）")
    keys = [(edge.get("from"), edge.get("to"), edge.get("relation")) for edge in edges]
    if keys != sorted(set(keys)):
        problems.append(f"{name}: edges が from、to、relation の順でないか、重複がある（11 §5）")
    for edge in edges:
        ends = (distance.get(edge.get("from")), distance.get(edge.get("to")))
        if None in ends:
            problems.append(f"{name}: 辺 {edge.get('from')} → {edge.get('to')} の端が、図の節点でない（11 §5 の2）")
        elif abs(ends[0] - ends[1]) > 1:
            problems.append(f"{name}: 辺 {edge.get('from')} → {edge.get('to')} の両端の距離が2以上違う（最短の距離でない。11 §5 の1）")
    for identifier, d in distance.items():
        neighbours = {e.get("to") for e in edges if e.get("from") == identifier} | {e.get("from") for e in edges if e.get("to") == identifier}
        if isinstance(d, int) and d > 0 and not any(distance.get(n) == d - 1 for n in neighbours):
            problems.append(f"{name}: 距離 {d} の節点 {identifier} に、距離 {d - 1} の節点との辺がない（11 §5 の1）")
    mermaid = result.get("mermaid")
    if not isinstance(mermaid, str):
        return
    wanted, actual = mermaid_text(result, rules), mermaid.split("\n")
    if actual[-1:] != [""] or len(actual) - 1 != len(wanted) or any(line not in choices for line, choices in zip(actual, wanted, strict=False)):
        problems.append(f"{name}: mermaid が、root、nodes、edges から決まる文字列でない（11 §5）")


def check_graph_text(name: str, text: str, problems: list[str]) -> None:
    """graph の text の形（mermaid の文字列）の外形（11_links §5）。中身は、JSON の形の fixture の mermaid と同じ規則で決まる。"""
    lines = text.split("\n")
    node = re.compile(r'  [A-Z]+_[0-9]{3,}\[".*"\]')
    edge = re.compile(r"  [A-Z]+_[0-9]{3,} -->\|[a-z-]+\| [A-Z]+_[0-9]{3,}")
    body = lines[1:-2]
    nodes = [line for line in body if node.fullmatch(line)]
    if (
        len(lines) < 4
        or lines[0] != "graph LR"
        or lines[-1] != ""
        or not re.fullmatch(r"  style [A-Z]+_[0-9]{3,} stroke-width:4px", lines[-2])
        or not nodes
        or body != nodes + [line for line in body[len(nodes) :] if edge.fullmatch(line)]
    ):
        problems.append(f"{name}: text が mermaid の文字列の形（graph LR、節点、辺、style の行と、最後の LF）でない（11 §5）")


def text_format(args: list) -> bool:
    """--format の値が text か、--format がない（01 §3 の既定）。"""
    return "--format" not in args or args[args.index("--format") + 1 : args.index("--format") + 2] == ["text"]


def check_manifest(directory: Path, manifest: object, problems: list[str], codes: list[str]) -> None:
    name = directory.name
    if not isinstance(manifest, dict):
        problems.append(f"{name}: manifest.json がオブジェクトでない")
        return
    missing = MANIFEST_REQUIRED - manifest.keys()
    if missing:
        problems.append(f"{name}: manifest.json に必須のキーがない: {sorted(missing)}")
    unknown = manifest.keys() - MANIFEST_KEYS
    if unknown:
        problems.append(f"{name}: manifest.json に未知のキーがある: {sorted(unknown)}")
    if manifest.get("schemaVersion") != "1.0":
        problems.append(f"{name}: schemaVersion が 1.0 でない")
    if manifest.get("id") != name:
        problems.append(f"{name}: id がディレクトリ名と一致しない: {manifest.get('id')!r}")
    description = manifest.get("description")
    if not isinstance(description, str) or not description.strip() or "\n" in description:
        problems.append(f"{name}: description が1行の文字列でない")
    covers = manifest.get("covers")
    if not isinstance(covers, list) or not all(isinstance(c, str) for c in covers):
        problems.append(f"{name}: covers が文字列の配列でない")
    else:
        if len(set(covers)) != len(covers):
            problems.append(f"{name}: covers に重複がある")
        for code in covers:
            if code not in codes:
                problems.append(f"{name}: covers の {code} が診断コードの一覧にない（§5 の2）")
    if not isinstance(manifest.get("git"), bool):
        problems.append(f"{name}: git が真偽値でない")
    if manifest.get("core", "real") not in ("real", "unavailable"):
        problems.append(f"{name}: core が real か unavailable でない")
    workspace = manifest.get("workspace", ".")
    if workspace != "." and not relative_path_ok(workspace):
        problems.append(f"{name}: workspace が相対パスでない: {workspace!r}")
    args = manifest.get("args")
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        problems.append(f"{name}: args が文字列の配列でない")
    elif "--now" in args:
        problems.append(f"{name}: args に --now がある（§2）")
    steps = manifest.get("steps")
    if not isinstance(steps, list) or not steps:
        problems.append(f"{name}: steps が1件以上の配列でない")
        return
    overlays: set[str] = set()
    staged = False
    for index, step in enumerate(steps, start=1):
        where = f"{name}: steps[{index}]"
        if not isinstance(step, dict):
            problems.append(f"{where} がオブジェクトでない")
            continue
        unknown = step.keys() - STEP_KEYS
        if unknown:
            problems.append(f"{where} に未知のキーがある: {sorted(unknown)}")
        if "overlay" in step:
            overlay = step["overlay"]
            if not isinstance(overlay, str) or "/" in overlay or overlay in ("", ".", ".."):
                problems.append(f"{where}: overlay がディレクトリの名前でない")
            elif not (directory / overlay).is_dir():
                problems.append(f"{where}: overlay のディレクトリ {overlay} がない")
            else:
                overlays.add(overlay)
        for item in step.get("delete", []) if isinstance(step.get("delete", []), list) else [None]:
            if not relative_path_ok(item):
                problems.append(f"{where}: delete の要素が相対パスでない: {item!r}")
        generate = step.get("generate", [])
        if not isinstance(generate, list):
            problems.append(f"{where}: generate が配列でない")
            generate = []
        for item in generate:
            if not isinstance(item, dict) or set(item) != {"path", "bytes"} or not relative_path_ok(item.get("path")):
                problems.append(f"{where}: generate の要素の形が誤っている: {item!r}")
            elif not isinstance(item["bytes"], int) or isinstance(item["bytes"], bool) or item["bytes"] < 1:
                problems.append(f"{where}: generate の bytes が正の整数でない: {item!r}")
        symlinks = step.get("symlinks", [])
        if not isinstance(symlinks, list):
            problems.append(f"{where}: symlinks が配列でない")
            symlinks = []
        for item in symlinks:
            if not isinstance(item, dict) or set(item) != {"path", "target"} or not relative_path_ok(item.get("path")):
                problems.append(f"{where}: symlinks の要素の形が誤っている: {item!r}")
            elif not isinstance(item["target"], str) or not item["target"]:
                problems.append(f"{where}: symlinks の target が空でない文字列でない: {item!r}")
        if "stage" in step:
            if step["stage"] is not True:
                problems.append(f"{where}: stage が true でない（§2）")
            if "commitDate" in step:
                problems.append(f"{where}: stage と commitDate を一緒に使っている（§2）")
            if manifest.get("git") is False:
                problems.append(f"{where}: git: false で stage を使っている（§2）")
            staged = True
        if "commitDate" in step:
            if staged and "stage" not in step:
                problems.append(f"{where}: stage の段の後に commitDate の段がある（§2）")
            if manifest.get("git") is False:
                problems.append(f"{where}: git: false で commitDate を使っている（§5 の1）")
            try:
                parsed = datetime.fromisoformat(step["commitDate"])
                if parsed.tzinfo is None:
                    raise ValueError("時差がない")
            except (TypeError, ValueError) as error:
                problems.append(f"{where}: commitDate が時差を含む ISO 8601 でない: {error}")
    # overlay に使わないディレクトリと、大きすぎるファイル（§2 の generate で作る）
    for child in directory.iterdir():
        if child.is_dir() and child.name not in overlays:
            problems.append(f"{name}: どの段の overlay でもないディレクトリ {child.name} がある")
        if child.is_symlink():
            problems.append(f"{name}: fixture のディレクトリにシンボリックリンクがある: {child.name}")
    for path in directory.rglob("*"):
        if path.is_symlink():
            problems.append(f"{name}: overlay にシンボリックリンクを置いている（symlinks を使う）: {path.relative_to(directory)}")
        elif path.is_file() and path.stat().st_size > 1048576:
            problems.append(f"{name}: 1 MiB を超えるファイルを置いている（generate で作る）: {path.relative_to(directory)}")


def subject_key(diagnostic: dict) -> str:
    """並びとまとめで見る subject。分離の検査の5つのコードのほかでは見ない（01_共通契約 §6.1）。"""
    subject = diagnostic.get("subject")
    return subject if diagnostic.get("code") in SUBJECT_CODES and isinstance(subject, str) else ""


def sort_key(diagnostic: dict):
    path = diagnostic.get("path")
    line = diagnostic.get("line")
    return (path is not None, path or "", line is not None, line or 0, diagnostic.get("code", ""), subject_key(diagnostic))


def check_expected(name: str, manifest: dict, expected: object, problems: list[str], validators, severity) -> None:
    if not isinstance(expected, dict):
        problems.append(f"{name}: expected.json がオブジェクトでない")
        return
    unknown = expected.keys() - EXPECTED_KEYS
    if unknown:
        problems.append(f"{name}: expected.json に未知のキーがある: {sorted(unknown)}")
    exit_code = expected.get("exitCode")
    if not isinstance(exit_code, int) or isinstance(exit_code, bool):
        problems.append(f"{name}: exitCode が整数でない")
    files = expected.get("files", [])
    args = manifest.get("args")
    is_doc_build = (isinstance(args, list) and args[:2] == ["doc", "build"]) or (
        isinstance(expected.get("result"), dict) and expected["result"].get("operation") == "doc-build"
    )
    is_task_done = (isinstance(args, list) and args[:2] == ["task", "done"]) or (
        isinstance(expected.get("result"), dict) and expected["result"].get("operation") == "task-done"
    )
    check_files(name, files, problems, allow_doc_build=is_doc_build or is_task_done)
    if isinstance(args, list) and args[:2] == ["journal", "add"] and exit_code != 4 and "--at" not in args:
        problems.append(f"{name}: journal add の args に --at がない（§5 の1）")
    if isinstance(args, list) and args[:2] == ["plan", "pass"] and "--by" in args and exit_code != 4 and "--at" not in args:
        problems.append(f"{name}: --by のある plan pass の args に --at がない（§5 の1）")
    check_placeholder(f"{name}: expected.json", json.dumps(expected, ensure_ascii=False), committed_steps(manifest), problems)
    stdout = expected.get("stdout")
    if stdout not in ("json", "text", "empty"):
        problems.append(f"{name}: stdout が json、text、empty のどれでもない")
    if "stderr" in expected and expected["stderr"] != "nonempty":
        problems.append(f"{name}: stderr が nonempty でない")
    # graph の text の形の error は、終了コード3の empty で、stderr を nonempty とする（03 §5 の5 のただし書き、11_links §5）
    graph_text = isinstance(args, list) and args[:1] == ["graph"] and text_format(args)
    if stdout == "empty" and exit_code != 4 and not (graph_text and exit_code == 3):
        problems.append(f"{name}: stdout が empty なのに終了コードが4でない（§5 の5。graph の text の形の error は終了コード3）")
    if graph_text and stdout == "empty" and exit_code == 3 and expected.get("stderr") != "nonempty":
        problems.append(f"{name}: graph の text の形の error なのに、標準エラー出力（診断）を確かめていない（11 §5）")
    if "text" in expected:
        if not isinstance(expected["text"], str):
            problems.append(f"{name}: text が文字列でない（§4）")
        elif stdout != "text" or not graph_text:
            problems.append(f"{name}: text を、stdout が text の graph の text の形でない fixture に書いている（§4）")
        else:
            check_graph_text(name, expected["text"], problems)
    if stdout != "json":
        if "result" in expected:
            problems.append(f"{name}: stdout が json でないのに result がある")
        return
    result = expected.get("result")
    if not isinstance(result, dict):
        problems.append(f"{name}: stdout が json なのに result がない（§4）")
        return
    operation = result.get("operation")
    if operation not in validators:
        problems.append(f"{name}: result.operation が {'、'.join(RESULT_SCHEMAS)} のどれでもない")
        return
    diagnostics = result.get("diagnostics")
    if not isinstance(diagnostics, list):
        problems.append(f"{name}: result.diagnostics が配列でない")
        return
    for diagnostic in diagnostics:
        if isinstance(diagnostic, dict) and "message" in diagnostic:
            problems.append(f"{name}: diagnostics[] に message を書いている（§4）")
    # message と reasons は比べないので書かない。スキーマは必須とするので、空の文字列と空の配列を補って検証する。
    # {{commit:N}} は、スキーマが求める40桁の16進数の、仮の値に置き換える（§5 の1）。
    # {{toolVersion}} は、スキーマ検証時のみ有効な仮 semver に置き換える（§5 の1）。
    probe = json.loads(COMMIT_PLACEHOLDER.sub("0" * 40, json.dumps(result, ensure_ascii=False)))
    if probe.get("toolVersion") == TOOL_VERSION_PLACEHOLDER:
        probe["toolVersion"] = DUMMY_TOOL_VERSION
    for condition in result_conditions(probe):
        if "reasons" in condition:
            problems.append(f"{name}: conditions[] に reasons を書いている（§4）")
        condition["reasons"] = []
    if operation == "task-done" and isinstance(probe.get("tasks"), list):
        for task in probe["tasks"]:
            if isinstance(task, dict):
                if "message" in task:
                    problems.append(f"{name}: tasks[] に message を書いている（16 §5、03 §4）")
                task["message"] = None
                for core_diag in task.get("coreDiagnostics") or []:
                    if isinstance(core_diag, dict):
                        for forbidden in ("summary", "suggestedAction"):
                            if forbidden in core_diag:
                                problems.append(f"{name}: tasks[].coreDiagnostics[] に自然文 {forbidden} を書いている（16 §5、03 §4）")
    probe["diagnostics"] = [dict(d, message="") if isinstance(d, dict) else d for d in probe["diagnostics"]]
    violations = sorted(validators[operation].iter_errors(probe), key=lambda e: list(e.path))[:5]
    problems += [f"{name}: result がスキーマに合わない（§5 の1）: {list(error.path)}: {error.message}" for error in violations]
    if not all(isinstance(d, dict) for d in diagnostics):
        return
    # 01_共通契約 §6.1: 重大度、行、並びとまとめ
    for d in diagnostics:
        code = d.get("code")
        if code in severity and d.get("severity") != severity[code]:
            problems.append(f"{name}: {code} の severity が {severity[code]} でない")
        if code not in LINE_CODES and d.get("line") is not None:
            problems.append(f"{name}: {code} の line が null でない")
        targets = [item.get("target") for item in d.get("suggestions") or [] if isinstance(item, dict)]
        if len(set(targets)) != len(targets):
            problems.append(f"{name}: suggestions に同じ target が2つ以上ある（11 §6）")
        if any(str(item.get("path")).startswith("./") for item in d.get("suggestions") or [] if isinstance(item, dict)):
            problems.append(f"{name}: suggestions の path が ./ で始まる（11 §6）")
    keys = [(d.get("path"), d.get("line"), d.get("code"), subject_key(d)) for d in diagnostics]
    if len(set(keys)) != len(keys):
        problems.append(f"{name}: 同じ path・line・code（RECORD- で始まる5つのコードでは subject も）の診断が2件以上ある（01 §6.1）")
    if diagnostics != sorted(diagnostics, key=sort_key):
        problems.append(f"{name}: 診断の並びが path・line・code・subject の順でない（01 §6.1。subject は RECORD- で始まる5つのコードだけ）")
    status = result.get("status")
    if operation == "lint":
        if status != "error":
            severities = {d.get("severity") for d in diagnostics}
            computed = "failed" if "error" in severities else "passed_with_warnings" if "warning" in severities else "passed"
            if status != computed:
                problems.append(f"{name}: status が診断から決まる {computed} でない（01 §6.1）")
        elif len(diagnostics) != 1:
            problems.append(f"{name}: status が error なのに診断が1件でない（01 §4.2）")
        if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
            problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（01 §6.2）")
    if result.get("toolVersion") != TOOL_VERSION_PLACEHOLDER:
        problems.append(f"{name}: toolVersion が {TOOL_VERSION_PLACEHOLDER} でない（03 §4、§5 の1）")
    if operation in WRITE_OPERATIONS:
        check_write_result(name, result, files, exit_code, problems)
    if operation == "plan-pass" and not violations:
        check_pass_result(name, [arg for arg in args or [] if isinstance(arg, str)], result, problems)
    if operation in ("plan-status", "plan-next"):
        check_plan_result(name, result, exit_code, problems)
    if operation in CONNECTION_OPERATIONS and not violations:
        check_connection_result(name, result, exit_code, problems)
    if operation == "doc-build" and not violations:
        check_doc_build_result(name, [arg for arg in args or [] if isinstance(arg, str)], result, files, exit_code, problems)
    if operation == "scope" and not violations:
        check_scope_result(name, [arg for arg in args or [] if isinstance(arg, str)], result, exit_code, problems)
    if operation in IDS_STOPS and not violations:
        check_ids_result(name, manifest, [arg for arg in args or [] if isinstance(arg, str)], result, exit_code, problems)
    if operation == "task-done" and not violations:
        check_task_done_result(name, [arg for arg in args or [] if isinstance(arg, str)], result, files, exit_code, problems)
    if operation == "report-overdue":
        if status == "passed" and exit_code != 0:
            problems.append(f"{name}: report の passed の終了コードが0でない（06 §7 の6）")
        if status == "passed" and result.get("diagnostics"):
            problems.append(f"{name}: report --overdue の passed に診断がある（06 §7。設定を読まない）")
        if status == "passed" and result.get("reference") is None:
            problems.append(f"{name}: report の passed で reference が null である（06 §7）")
        if status == "error":
            if exit_code != 3:
                problems.append(f"{name}: report の error の終了コードが3でない（06 §7）")
            if result.get("reference") is not None or result.get("items") != []:
                problems.append(f"{name}: report の error で reference が null か items が空でない（06 §7）")
        items = result.get("items") or []
        order = sorted(items, key=lambda i: (-i.get("daysOverdue", 0), i.get("id", ""), i.get("path", "")))
        if items != order:
            problems.append(f"{name}: items の並びが超過の日数の降順、ID、パスの順でない（06 §7 の5）")
    if operation == "report-stale":
        if status == "passed" and exit_code != 0:
            problems.append(f"{name}: report の passed の終了コードが0でない（02 §11 の8）")
        if status == "error":
            if exit_code != 3:
                problems.append(f"{name}: report の error の終了コードが3でない（02 §11）")
            if result.get("reference") is not None or result.get("items") != []:
                problems.append(f"{name}: report の error で reference が null か items が空でない（02 §11）")
        if status == "passed" and result.get("reference") is None:
            problems.append(f"{name}: report の passed で reference が null である（02 §11）")
        items = result.get("items") or []
        order = sorted(items, key=lambda i: (-i.get("days", 0), i.get("id", ""), i.get("path", "")))
        if items != order:
            problems.append(f"{name}: items の並びが日数の降順、ID、パスの順でない（02 §11 の7）")
        thresholds = {"note": result.get("noteDays"), "task": result.get("taskDays")}
        for item in items:
            limit = thresholds.get(item.get("kind"))
            if isinstance(limit, int) and item.get("days", 0) < limit:
                problems.append(f"{name}: items に閾値より少ない日数の {item.get('id')} がある（02 §11 の6、04 §8 の5）")
        if (result.get("noteDays") is None) != (result.get("taskDays") is None):
            problems.append(f"{name}: noteDays と taskDays の一方だけが null である（02 §11 の結果のフィールド）")
        if status == "passed" and result.get("noteDays") is None:
            problems.append(f"{name}: report の passed で noteDays か taskDays が null である（02 §11）")


def audit_fixture(directory: Path, validators, codes: list[str], severity: dict[str, str], *, reference: bool = True) -> tuple[list[str], set[str], set[str]]:
    """1件の fixture の問題（§5 の1、2、5、6）と、陽性の例と陰性の例になる診断コードを返す。"""
    name = directory.name
    problems: list[str] = []
    if not ID_PATTERN.fullmatch(name):
        problems.append(f"{name}: fixture の ID の形でない（§1）")
    try:
        manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
        expected = json.loads((directory / "expected.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [*problems, f"{name}: manifest.json か expected.json を読めない: {error}"], set(), set()
    check_manifest(directory, manifest, problems, codes)
    if not isinstance(manifest, dict):
        return problems, set(), set()
    check_placeholders(directory, manifest, problems)
    check_expected(name, manifest, expected, problems, validators, severity)
    result = expected.get("result") if isinstance(expected, dict) else None
    if not isinstance(result, dict) or not isinstance(result.get("diagnostics"), list):
        return problems, set(), set()
    if reference and not problems:  # 形の誤った fixture は準備できないことがあるので、先に形を直す
        try:
            problems += [f"{name}: 独立の計算と食い違う（§5 の6）: {line}" for line in plan_reference.check_fixture(directory, manifest, expected)]
        except Exception as error:
            problems.append(f"{name}: 独立の計算のための準備か評価に失敗した（§5 の6）: {error!r}")
    present = {d.get("code") for d in result["diagnostics"] if isinstance(d, dict)}
    covers = {c for c in manifest.get("covers") or [] if isinstance(c, str)} if isinstance(manifest.get("covers"), list) else set()
    return problems, covers & present, covers - present


def audit_coverage(codes: list[str], positive: dict[str, int], negative: dict[str, int]) -> list[str]:
    """診断コードごとの陽性の例と陰性の例があるか（§5 の3と4）。"""
    problems = [
        f"{code}: 陽性の例（covers に持ち、結果に現れる fixture）がない（§5 の3）" for code in codes if code not in POSITIVE_EXEMPT and not positive.get(code)
    ]
    problems += [
        f"{code}: 陰性の例（covers に持ち、結果に現れない fixture）がない（§5 の4）" for code in codes if code not in NEGATIVE_EXEMPT and not negative.get(code)
    ]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="bitz-sdd の fixture の形と網羅を監査する（spec/03 §5）")
    parser.add_argument("--jobs", type=int, default=min(6, os.cpu_count() or 1), help="同時に確かめる fixture の数（既定は6か CPU の数の小さいほう）")
    options = parser.parse_args(argv)
    validators, codes, severity = load_schemas()
    problems: list[str] = []
    if sorted(codes) != sorted(severity):
        problems.append("lint-result.schema.json の code の一覧と severityByCode のキーが一致しない")
    directories = sorted(p for p in FIXTURES.iterdir() if p.is_dir())
    positive, negative = dict.fromkeys(codes, 0), dict.fromkeys(codes, 0)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
        for found, shown, hidden in pool.map(lambda d: audit_fixture(d, validators, codes, severity), directories):
            problems += found
            for code in shown & positive.keys():
                positive[code] += 1
            for code in hidden & negative.keys():
                negative[code] += 1
    problems += audit_coverage(codes, positive, negative)

    print(f"fixture: {len(directories)} 件")
    print("コードごとの陽性と陰性の数:")
    for code in codes:
        mark = "（陰性は除外）" if code in NEGATIVE_EXEMPT else "（陽性は fixture で作れない）" if code in POSITIVE_EXEMPT else ""
        print(f"  {code}: 陽性 {positive[code]}、陰性 {negative[code]}{mark}")
    print(f"問題: {len(problems)} 件")
    for problem in problems:
        print("  " + problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
