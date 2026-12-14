"""通過の記録を、PLAN の段階のマッピングの終わりに足した内容を作り、読み直して確かめる（spec/10_plan_pass.md §8）。書かない。"""

from __future__ import annotations

import copy
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from ruamel.yaml.events import MappingStartEvent, ScalarEvent

from bitz_sdd import yamlstrict
from bitz_sdd.plan_eval import MANUAL_CONDITION
from bitz_sdd.plans import PASSED_KEY, PlanDocument, stored_plan
from bitz_sdd.schemas import Schemas
from bitz_sdd.writer import WriteRefused

RAW_LINE_RE = re.compile(r"[^\r\n]*(?:\r\n|\r|\n|\Z)")
INDENT = "  "
REPLACEMENT_CHARACTER = "\uFFFD"
LINE_SEPARATORS = "\u2028\u2029"
# 制御文字のほかに、YAML の二重引用符の中へそのまま書かない文字
ESCAPED = LINE_SEPARATORS + "\uFEFF\uFFFE\uFFFF"


def quoted(text: str) -> str:
    """YAML の二重引用符の文字列。"""
    characters = []
    for character in text:
        code = ord(character)
        if character in '\\"':
            characters.append("\\" + character)
        elif unicodedata.category(character) == "Cc" or character in ESCAPED:
            characters.append(f"\\x{code:02X}" if code <= 0xFF else f"\\u{code:04X}")
        else:
            characters.append(character)
    return '"' + "".join(characters) + '"'


# 確認の文


def printable(character: str) -> bool:
    """1行の中にそのまま示せる文字か（制御文字、行の区切りの文字、UTF-8 で表せない文字でないか）。"""
    return unicodedata.category(character) not in ("Cc", "Cs") and character not in LINE_SEPARATORS


def visible(text: str) -> str:
    """そのまま示せない文字を U+FFFD に置き換えた文（パスなどを1行で示すため）。"""
    return "".join(character if printable(character) else REPLACEMENT_CHARACTER for character in text)


def _cause(cause: dict[str, Any], risk: dict[str, Any] | None, history: int) -> str:
    ids = "、".join(cause["ids"])
    match cause["cause"]:
        case "history":
            return f"条件の履歴 {history} 件"
        case "removed-phase":
            return f"消えた段階 {ids}"
        case "plan-replaced":
            return f"置き換えた PLAN {ids}"
        case "joined":
            return f"{ids} から入った"
        case "left":
            return "段階から外れた"
        case "risk-lowered":
            assert risk is not None
            return f"帯を {risk['from']} から {risk['to']} へ下げた" if risk["to"] is not None else f"帯 {risk['from']} を消した"
        case other:
            raise ValueError(f"知らない変更の原因: {other}")


def causes_text(item: dict[str, Any], history: int) -> str:
    """確認の項目の原因。history は、通過の条件の履歴の項目の数である。"""
    return "、".join(_cause(cause, item["risk"], history) for cause in item["causes"])


def note(schemas: Schemas, item: dict[str, Any], history: int) -> str:
    """`manual` でない項目の、`notes` の文。"""
    match item["kind"]:
        case "review":
            subject = f"レビューの判定 {item['decision']}（{item['task']}）"
        case "check-change":
            limit = schemas.note_path_limit
            rest = f"、ほか {len(item['paths']) - limit} 件" if len(item["paths"]) > limit else ""
            subject = f"検査の変更（{'、'.join(visible(path) for path in item['paths'][:limit])}{rest}）"
        case "exit-change":
            subject = f"通過の条件の変更（{causes_text(item, history)}）"
        case "task-change":
            subject = f"TASK の変更（{item['task']}: {causes_text(item, history)}）"
        case other:
            raise ValueError(f"知らない確認の種類: {other}")
    return f"{subject}: {item['result']}"


def pass_value(schemas: Schemas, commit: str, at: str, by: str, confirmations: list[dict[str, Any]], history: int) -> dict[str, Any]:
    """`passed` の値。confirmations は、すべて確認した項目（番号の順）である。"""
    value: dict[str, Any] = {"commit": commit, "at": at, "by": by}
    manual = [{"condition": i["condition"], "result": i["result"]} for i in confirmations if i["kind"] == MANUAL_CONDITION]
    notes = [note(schemas, item, history) for item in confirmations if item["kind"] != MANUAL_CONDITION]
    if manual:
        value["manual"] = manual
    if notes:
        value["notes"] = notes
    return value


def pass_lines(value: dict[str, Any]) -> list[str]:
    """`passed` を書く行（字下げと改行を除く）。"""
    lines = [f"{PASSED_KEY}:", *(f"{INDENT}{key}: {quoted(value[key])}" for key in ("commit", "at", "by"))]
    if "manual" in value:
        lines.append(f"{INDENT}manual:")
        for item in value["manual"]:
            lines += [f"{INDENT * 2}- condition: {quoted(item['condition'])}", f"{INDENT * 3}result: {quoted(item['result'])}"]
    if "notes" in value:
        lines += [f"{INDENT}notes:", *(f"{INDENT * 2}- {quoted(text)}" for text in value["notes"])]
    return lines


# 足す位置


@dataclass
class _Node:
    """YAML の値の、フロントマターの中での位置（文字の添字）。"""

    start: int
    flow: bool = False
    end: int = 0  # 値の最後の文字の次。ブロックの形なら、最後の子の終わり
    mapping: bool = False
    scalar: str | None = None
    children: list[_Node] = field(default_factory=list)  # マッピングなら、キーと値が交互に並ぶ

    def value_of(self, key: str) -> _Node:
        return next(value for name, value in zip(self.children[::2], self.children[1::2], strict=True) if name.scalar == key)


def _tree(text: str) -> _Node:
    stack = [_Node(0)]
    for event in yamlstrict.parse_events(text):
        if isinstance(event, ScalarEvent):
            stack[-1].children.append(_Node(event.start_mark.index, end=event.end_mark.index, scalar=event.value))
        elif hasattr(event, "flow_style"):  # マッピングか並びの始まり
            node = _Node(event.start_mark.index, flow=bool(event.flow_style), mapping=isinstance(event, MappingStartEvent))
            stack[-1].children.append(node)
            stack.append(node)
        elif type(event).__name__ in ("MappingEndEvent", "SequenceEndEvent"):
            node = stack.pop()
            node.end = event.end_mark.index if node.flow or not node.children else node.children[-1].end
    return stack[0].children[0]


def _line_start(text: str, index: int) -> int:
    return text.rfind("\n", 0, index) + 1


class _CannotInsert(Exception):
    """決まった位置に足せない（§8 の2）。"""


def insert(schemas: Schemas, plan: PlanDocument, phase_id: str, lines: list[str]) -> bytes:
    """段階のマッピングの最後の値の、最後の空行でない行の次に、lines を足した内容。ほかのバイトは変えない。"""
    assert plan.document is not None
    text = "".join(f"{line}\n" for line in plan.document.lines[1 : plan.document.body_start - 1])
    phases = _tree(text).value_of("phases")
    if phases.flow:
        raise _CannotInsert("phases が流れの形（[…]）で書かれている")
    phase = phases.children[plan.phase_ids().index(phase_id)]
    if phase.flow:
        raise _CannotInsert(f"段階 {phase_id} が流れの形（{{…}}）で書かれている")
    indent = " " * (phase.start - _line_start(text, phase.start))
    # ブロックスカラーの終わりは、後に続く空行の次の行の先頭になるので、最後の空行でない行まで戻る
    last = _line_start(text, phase.end - 1)
    while schemas.blank_line_re.search(text[last : text.index("\n", last)]):
        last = _line_start(text, last - 1)
    number = text.count("\n", 0, last) + 1  # フロントマターの始まりの --- の行を足した、文書の行の添字
    raw = RAW_LINE_RE.findall(plan.data.decode("utf-8"))
    newline = "\r\n" if raw[number].endswith("\r\n") else raw[number][-1:]
    if newline not in ("\n", "\r\n"):
        raise _CannotInsert("足す位置の前の行の改行が、LF でも CRLF でもない")
    added = "".join(f"{indent}{line}{newline}" for line in lines)
    return "".join([*raw[: number + 1], added, *raw[number + 1 :]]).encode("utf-8")


def compose(schemas: Schemas, plan: PlanDocument, phase_id: str, value: dict[str, Any]) -> bytes:
    """通過の記録を足した PLAN の内容（§8 の2と3）。足せなければ WriteRefused。"""
    position = tuple(plan.path.split("/"))
    lines = pass_lines(value)
    by_hand = f"。段階 {phase_id} に手で足す内容:\n" + "\n".join(lines)
    try:
        data = insert(schemas, plan, phase_id, lines)
    except _CannotInsert as error:
        raise WriteRefused(position, f"通過の記録を足せない: {error}{by_hand}") from error
    except UnicodeEncodeError as error:
        raise WriteRefused(position, f"通過の記録に、UTF-8 で書けない文字がある{by_hand}") from error
    after = stored_plan(schemas, plan.name, data)
    expected = copy.deepcopy(plan.frontmatter)
    next(phase for phase in expected["phases"] if phase["id"] == phase_id)[PASSED_KEY] = value
    if not after.readable:
        raise WriteRefused(position, f"足した後の PLAN を読めない（大きさの上限を超えるなど）{by_hand}")
    problems = [*after.violations.values(), *after.h1]
    if problems:
        raise WriteRefused(position, f"足した後の PLAN が、PLAN の形に合わない: {problems[0]}{by_hand}")
    if after.frontmatter != expected:
        raise WriteRefused(position, f"足した後の PLAN を読み直すと、通過の記録のほかの値が変わる{by_hand}")
    return data
