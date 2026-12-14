"""`bitz-sdd plan pass` の、人が読む形（spec/10_plan_pass.md §7）。"""

from __future__ import annotations

import json
import shlex
from typing import Any

from bitz_sdd.history import PREVIOUS_PHASE
from bitz_sdd.pass_record import causes_text, printable, visible
from bitz_sdd.plan_eval import MANUAL_CONDITION

STATES = {
    "passed": "通過を記録した",
    "ready": "確認の項目のほかは満たしている。まだ記録していない",
    "error": "書いていない（理由は診断にある）",
}
CHECK_FAILED_CODE = "EXT-CORE-CHECK-FAILED"


def _state(result: dict[str, Any]) -> str:
    if result["status"] != "failed":
        return STATES[result["status"]]
    reasons = [] if result["ready"] else ["段階の条件を満たしていない"]
    codes = {item["code"] for item in result["diagnostics"]}
    if "EXT-CONFIRM-INVALID" in codes:
        reasons.append("人の確認が無効なので、下見からやり直す")
    elif "EXT-CONFIRM-MISSING" in codes:
        reasons.append("人の確認が足りない。診断にある番号の項目を確かめる")
    return "。".join([*reasons, "書いていない"])


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def shell_quoted(argument: str) -> str:
    """シェル（bash）で、元のバイト列の引数になる書き方。そのまま示せない文字があれば `$'…'` の形にして、1行に収める。"""
    if all(map(printable, argument)):
        return shlex.quote(argument)
    parts = []
    for character in argument:
        if character in "\\'":
            parts.append("\\" + character)
        elif printable(character):
            parts.append(character)
        else:
            parts += (f"\\x{byte:02x}" for byte in character.encode("utf-8", "surrogateescape"))
    return f"$'{''.join(parts)}'"


def pass_text(result: dict[str, Any], condition_lines: list[str]) -> list[str]:
    """診断のほかの行。condition_lines は、`plan status` と同じ形の、TASK と条件の行である。"""
    lines = [f"bitz-sdd plan pass: {result['status']}（{_state(result)}）"]
    if result["phase"] is None:
        return lines
    plan, phase, commit = result["plan"], result["phase"], result["commit"]
    since = result["since"]
    reason = "前の段階を通過したコミット" if since["reason"] == PREVIOUS_PHASE else "PLAN が active になったコミット"
    lines += [
        f"{plan['id']}（{plan['status']}） {plan['path']}",
        f"段階 {phase['id']} {visible(phase['title'])}",
        f"対象のコミット: {commit}",
        f"段階の始まり: {since['commit']}（{reason}）",
        *condition_lines,
    ]
    if len(result["exitHistory"]) > 1:
        lines.append("通過の条件の履歴（PLAN が active になってから）:")
        lines += [f"  {row['commit']}: {_compact(row['exit'])}" for row in result["exitHistory"]]
    if result["reviewConditions"]:
        lines.append("レビューが付けた条件（確認は求めない）:")
        for row in result["reviewConditions"]:
            lines.append(f"  {row['task']}: {visible(row['action'])}（担当 {visible(row['owner'])}、期限か判断の時点 {visible(row['dueOrDecisionPoint'])}）")
    if any(item["code"] == CHECK_FAILED_CODE for item in result["diagnostics"]):
        lines.append("Core の check --full が通過していないので、TASK と検査の変更を調べていない（下の確認の項目は、ほかにもありうる）。先に Core の診断を直す")
    lines += _confirmation_lines(result)
    if result["changeCommands"]:
        lines.append("検査の変更の中身は、ワークスペースのルートで次を実行して見る（間のコミットごとの変更と、始まりか使った記録のコミットとの差）:")
        lines += ["  " + " ".join(map(shell_quoted, command)) for command in result["changeCommands"]]
    if result["status"] == "ready":
        lines += _record_command(result)
    return lines


def _confirmation_lines(result: dict[str, Any]) -> list[str]:
    items = result["confirmations"]
    if not items:
        return ["人の確認が要る項目: なし"]
    lines = ["人の確認が要る項目:"]
    for item in items:
        match item["kind"]:
            case kind if kind == MANUAL_CONDITION:
                subject = f"人が確かめる条件: {visible(item['condition'])}"
            case "review":
                subject = f"レビューの判定が {item['decision']} である（{item['task']}）"
            case "check-change":
                subject = f"検査の変更（{len(item['paths'])} 件）"
            case "exit-change":
                subject = f"通過の条件の変更: {causes_text(item, len(result['exitHistory']))}"
            case _:
                subject = f"TASK の変更（{item['task']}）: {causes_text(item, len(result['exitHistory']))}"
        lines.append(f"  {item['number']}. {subject}")
        lines += [f"     {visible(path)}" for path in item["paths"]]
        if item["result"] is not None:
            lines.append(f"     確認: {item['result']}")
        elif result["status"] == "failed":
            lines.append("     確認: まだない")
    return lines


def _record_command(result: dict[str, Any]) -> list[str]:
    confirms = "".join(f" --confirm '{item['number']}=<文>'" for item in result["confirmations"])
    if result["confirmations"]:
        guide = "通過を記録するには、人が上の項目を確かめてから、次を実行する（<…> は、確かめた人の名前と結果の文に替える）:"
    else:
        guide = "確かめる項目はない。上の条件の結果を見て、次へ進めると人が判断してから、次を実行する（<名前> は、判断した人の名前に替える）:"
    return [
        guide,
        f"  bitz-sdd plan pass {result['plan']['id']} {result['phase']['id']} --by '<名前>' --commit {result['commit']}{confirms}",
    ]
