"""`bitz-sdd plan new`（spec/09_write_commands.md §5）。Core を呼び出さない。"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from bitz_sdd import links, writer
from bitz_sdd.diagnostics import Collector
from bitz_sdd.listing import is_real_directory, list_directory, lstat_or_none
from bitz_sdd.plans import MS, PLAN, PLAN_SCHEMA_CODE, PlanDocument, id_of, read_plan_document, scan_plans
from bitz_sdd.schemas import Schemas
from bitz_sdd.suggestions import workspace_suggester
from bitz_sdd.workspace import open_workspace
from bitz_sdd.write_result import ERROR, WriteResult, make_result, refuse
from bitz_sdd.writer import Target, WriteRefused

OPERATION = "plan-new"


def next_plan_id(root: Path, schemas: Schemas) -> str:
    """新しい ID（§5.2）。名前の形に合うエントリの最も大きい番号に1を足す。種類によらず、欠けた番号は埋めない。"""
    directory = root.joinpath(*schemas.plans_dir.split("/"))
    numbers = [0]
    if lstat_or_none(directory) is not None:
        for entry in list_directory(directory):
            if schemas.plan_file_re.fullmatch(entry.name):
                numbers.append(int(id_of(schemas, PLAN, entry.name).removeprefix(f"{PLAN}-")))
    return f"{PLAN}-{max(numbers) + 1:0{schemas.plan_number_digits}d}"


def quoted(text: str) -> str:
    """YAML の二重引用符の文字列（§5.3）。"""
    escaped = text.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _condition(condition: dict[str, Any]) -> str:
    """通過の条件の1件。"""
    ((kind, value),) = condition.items()
    if isinstance(value, dict):
        value = "{" + ", ".join(f"{key}: {item}" for key, item in value.items()) + "}"
    return f"{kind}: {value}"


def template(schemas: Schemas, plan_id: str, title: str, phases: Sequence[str], serves: Sequence[str]) -> str:
    """ひな形（§5.3）。"""
    lines = ["---", f"id: {plan_id}", f"title: {quoted(title)}", f"status: {schemas.new_plan_status}"]
    if serves:
        lines += ["relations:", f"  serves: [{', '.join(serves)}]"]
    lines.append("phases:")
    for number, phase in enumerate(phases, start=1):
        lines += [f"  - id: P{number}", f"    title: {quoted(phase)}", "    exit:"]
        lines += [f"      - {_condition(condition)}" for condition in schemas.new_plan_exit]
    lines += ["---", "", f"# {plan_id} {title}"]
    return "".join(f"{line}\n" for line in lines)


def confirm(
    root: Path, schemas: Schemas, position: tuple[str, ...], plan: PlanDocument, title: str, phases: Sequence[str], data: bytes
) -> None:
    """作った内容を PLAN の規則で読み直して確かめる（§5.3）。"""
    problem = read_plan_document(schemas, plan, data)
    if problem is not None:
        raise WriteRefused(position, f"作った PLAN を読み直せない: {problem.message}")
    reasons = [*([plan.violations[PLAN_SCHEMA_CODE]] if PLAN_SCHEMA_CODE in plan.violations else []), *plan.h1]
    if reasons:
        raise WriteRefused(position, f"作った内容が PLAN の形に合わない: {reasons[0]}")
    if plan.frontmatter["title"] != title or [phase["title"] for phase in plan.phases] != list(phases):
        raise WriteRefused(position, "作った PLAN を読み直すと、題が指定したものと異なる")
    for broken in links.broken_links(schemas, root, plan.path, plan.body(schemas), planned=True):
        message = workspace_suggester(root, schemas).message(plan.path, broken)
        raise WriteRefused(position, f"題のリンクが切れている: {message}")


def run_plan_new(start: Path, title: str, phases: Sequence[str], serves: Sequence[str], schemas: Schemas) -> WriteResult:
    """phases は段階の題で、空なら1つの段階の PLAN（`--single-phase`）とする。"""
    collector = Collector(schemas)

    # 1. ワークスペース
    workspace = open_workspace(start, collector)
    if workspace is None:
        return make_result(OPERATION, ERROR, collector, {"plan": None})
    root = workspace.root

    # 2. 仕える MS
    if serves:
        present = scan_plans(root, schemas).ids(MS)
        missing = [ms_id for ms_id in serves if ms_id not in present]
        if missing:
            collector.add("EXT-TARGET-UNAVAILABLE", None, f"MS ファイルがない: {'、'.join(missing)}")
            return make_result(OPERATION, ERROR, collector, {"plan": None})

    # 3と4. ID を決め、確かめて書く
    titles = list(phases) or [schemas.single_phase_title]
    directory = tuple(schemas.plans_dir.split("/"))
    try:
        if lstat_or_none(root.joinpath(*directory)) is not None and not is_real_directory(root.joinpath(*directory)):
            writer.check(root, (*directory, PLAN))  # 置き場の要素で止まる（§5.2）
        plan_id = next_plan_id(root, schemas)
        plan = PlanDocument(kind=PLAN, name=f"{plan_id}.md", path=f"{schemas.plans_dir}/{plan_id}.md", id=plan_id)
        position = (*directory, plan.name)
        writer.check(root, position)
        data = template(schemas, plan_id, title, titles, serves).encode("utf-8")
        confirm(root, schemas, position, plan, title, titles, data)
        target = Target(position, data)
        writer.write(root, [target])
    except WriteRefused as error:
        refuse(collector, error)
        return make_result(OPERATION, ERROR, collector, {"plan": None})
    written = {"id": plan_id, "path": plan.path, "status": schemas.new_plan_status}
    return make_result(OPERATION, "passed", collector, {"plan": written}, [target])
