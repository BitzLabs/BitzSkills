"""`bitz-sdd scope` の、人が読む形（spec/14_scope.md §6）。形は契約にしない。"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from bitz_sdd.pass_record import visible
from bitz_sdd.scope_rules import EXCLUDED_KINDS, GENERATED, JOURNAL, PLANS, RECORDS, TASK_DOCUMENTS

KIND_LABELS = {
    JOURNAL: "JOURNAL",
    PLANS: "計画",
    RECORDS: "比べる TASK の記録",
    TASK_DOCUMENTS: "TASK の文書",
    GENERATED: "生成物",
}


def _section(title: str, lines: Iterable[str]) -> list[str]:
    """見出しと件数と、1行ずつの項目。制御文字と行の区切りの文字は U+FFFD に替える。"""
    shown = [f"  {visible(line)}" for line in lines]
    return [f"{title}: {len(shown)} 件", *shown]


def _added_lines(result: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for item in result["added"]:
        origin = "基準版にない TASK" if item["new"] else "基準版にある TASK"
        lines += [f"{item['id']}（{origin}）: {change}" for change in item["changes"]]
        if not item["changes"]:
            lines.append(f"{item['id']}（{origin}）: 項目なし")
    return lines


def _task_lines(result: dict[str, Any]) -> list[str]:
    requested = "（指定した TASK）" if result["requested"] else ""
    if result["compared"]:
        lines = _section(f"比べた TASK{requested}", (f"{task['id']} {task['path']}" for task in result["compared"]))
    else:
        lines = ["比べる TASK がない（比べないファイルを除くすべての変えたファイルが、範囲の外になる）"]
    lines += _section(
        "待っている TASK（比べていない）",
        (f"{task['id']} {task['path']}（待っている相手: {'、'.join(task['requires'])}）" for task in result["waiting"]),
    )
    return lines + _section("変更範囲に加えた項目", _added_lines(result))


def _excluded_lines(excluded: dict[str, list[Any]]) -> list[str]:
    lines: list[str] = []
    for kind in EXCLUDED_KINDS:
        paths = excluded[kind] if kind != RECORDS else [item["path"] for item in excluded[RECORDS] if item["compared"]]
        lines += [f"{KIND_LABELS[kind]}: {path}" for path in paths]
    return lines


def scope_lines(result: dict[str, Any]) -> list[str]:
    """診断を除く行。"""
    lines = [f"bitz-sdd scope: {result['status']}"]
    if result["base"] is None:
        requested = f"（指定した TASK: {'、'.join(result['requested'])}）" if result["requested"] else ""
        return [*lines, f"比べていない{requested}。理由は診断にある"]
    lines.append(f"基準版: {result['base']}")
    lines += _section("範囲の外のファイル", result["outside"])
    lines += _section("ワークスペースの外のファイル（リポジトリのルートからのパス）", result["outsideWorkspace"])
    lines += _task_lines(result)
    records = [item for item in result["excluded"][RECORDS] if not item["compared"]]
    lines += _section("比べる TASK のものでない記録", (f"{item['path']}（{item['task'] or 'TASK の ID なし'}）" for item in records))
    lines += _section("範囲の中のファイル", (f"{item['path']}（{'、'.join(item['tasks'])}）" for item in result["inside"]))
    return lines + _section("ほかの比べないファイル", _excluded_lines(result["excluded"]))
