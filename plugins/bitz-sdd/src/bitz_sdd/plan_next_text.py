"""`bitz-sdd plan next` の、止まった理由と次に行うことの文（spec/08_plan_status.md §8.2）。"""

from __future__ import annotations

from typing import Any

from bitz_sdd.pass_record import visible
from bitz_sdd.plan_status import (
    ALL_PHASES_PASSED,
    CORE_CHECK_FAILED,
    DISPLAY_CANCELLED,
    DISPLAY_DONE,
    INVALID_EXTENSION,
    NO_TASKS,
    PHASE_UNKNOWN,
    PLAN_NOT_ACTIVE,
    REQUIRES_OPEN,
    TASKS_CLOSED,
    TASKS_DONE,
    TASKS_WAITING,
)
from bitz_sdd.schemas import Schemas

# 理由ごとの、理由の文と、次に行うこと
GUIDES = {
    CORE_CHECK_FAILED: (
        "Core の check --full が通過していないので、TASK を読めない",
        "Core の check --full の診断を直す（--base を指定していれば、解決できるリビジョンかも確かめる）",
    ),
    PLAN_NOT_ACTIVE: (
        "PLAN の status が {status} である（着手できる TASK は、active の PLAN だけで求める）",
        "この PLAN を進めるなら、人が status を active にする",
    ),
    ALL_PHASES_PASSED: (
        "すべての段階の通過を記録した",
        "PLAN を終えるなら、人が status を done にする",
    ),
    NO_TASKS: (
        "今の段階の TASK がない",
        "TASK に x-plan と x-phase を書いて段階に入れる（下に、段階に結び付けられない TASK があれば直す）。"
        "TASK の要らない段階なら、bitz-sdd plan status {plan} で条件を見る",
    ),
    TASKS_DONE: (
        "今の段階の TASK がすべて終わっている",
        "bitz-sdd plan status {plan} で条件を見て、bitz-sdd plan pass {plan} {phase} の下見へ進む",
    ),
    TASKS_CLOSED: (
        "今の段階に open の TASK がなく、取りやめた TASK か、段階に結び付けられない TASK がある",
        "取りやめた TASK は x-plan と x-phase を消して段階から外し、結び付けられない TASK は直す（そのままでは tasks: done を満たせない）",
    ),
    TASKS_WAITING: (
        "open の TASK のすべてが、先行する TASK を待っている",
        "下に示す、先行する TASK を先に終わらせる（取りやめたものか、後の段階のものなら、relations.requires か段階を見直す）",
    ),
}


def next_lines(result: dict[str, Any], schemas: Schemas) -> list[str]:
    lines = []
    if result["nextTasksReason"] is not None:
        reason, action = GUIDES[result["nextTasksReason"]]
        values = {"plan": result["plan"]["id"], "status": result["plan"]["status"], "phase": result["currentPhase"]}
        lines += [f"理由: {reason.format(**values)}", f"次に行うこと: {action.format(**values)}"]
    if result["otherTasks"]:
        lines.append("今の段階の、ほかの TASK:")
        for row in result["otherTasks"]:
            lines.append(f"  {row['id']} {visible(row['path'])}: {_state(row, schemas)}")
            if any(item["status"] in schemas.cancelled_task_statuses for item in row["requires"]):
                lines.append("    取りやめた TASK は待っても終わらないので、relations.requires を見直す")
            if any(item["status"] is None for item in row["requires"]):
                lines.append("    文書がちょうど1つに決まらない TASK は待っても終わらないので、relations.requires の ID を確かめる")
    return lines


def _state(row: dict[str, Any], schemas: Schemas) -> str:
    match row["reason"]:
        case reason if reason == REQUIRES_OPEN:
            names = "、".join(f"{item['id']}（{item['status'] or '文書が決まらない'}）" for item in row["requires"])
            return f"先行する TASK が終わっていない: {names}"
        case reason if reason == INVALID_EXTENSION:
            return "段階に結び付けられない（拡張のフィールドに誤りがある。診断の TASK-EXT-INVALID）"
        case reason if reason == PHASE_UNKNOWN:
            return "段階に結び付けられない（x-phase の段階が PLAN にない）"
        case reason if reason in schemas.cancelled_task_statuses:
            return DISPLAY_CANCELLED
        case _:
            return DISPLAY_DONE
