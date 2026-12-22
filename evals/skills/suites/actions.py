"""開発用の行動対照例を全件検査し、出題用の入力だけを返す。"""

from pathlib import Path

from native_evidence import parse_json
from runtime.contract import require


# SA-001 から連続する2件ずつが1対。行動の内容は test_sdd_action_pairs で検査する。
_PAIRS = (
    ("sdd", "glossary", "sdd-plan"),
    ("sdd", "build", "sdd-implement"),
    ("sdd", "conflict", "sdd-implement"),
    ("sdd", "record", "sdd-track"),
    ("quality", "handoff", "quality-review"),
)
_CASES = {f"SA-{2 * i + side:03}": pair for i, pair in enumerate(_PAIRS) for side in (1, 2)}
_INPUT = ("caseId", "prompt", "context")


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _texts(value: object) -> bool:
    return isinstance(value, list) and bool(value) and all(map(_text, value))


def _validate_case(row: dict) -> str:
    require(isinstance(row, dict) and row.keys() == {*_INPUT, "pair", "expected"}, "対照例の項目が不正です")
    key = row["caseId"]
    require(isinstance(key, str) and key in _CASES, "未知の対照例です")
    _, pair, skill = _CASES[key]
    require(row["pair"] == pair, f"{key} の対が一致しません")
    require(_text(row["prompt"]) and _texts(row["context"]), f"{key} の入力が不正です")
    expected = row["expected"]
    require(isinstance(expected, dict) and expected.keys() == {"skill", "required", "forbidden"},
            f"{key} の期待値の項目が不正です")
    require(expected["skill"] == skill, f"{key} の担当が一致しません")
    require(_texts(expected["required"]) and _texts(expected["forbidden"]), f"{key} の行動が不正です")
    actions = expected["required"] + expected["forbidden"]
    require(len(actions) == len(set(actions)), f"{key} の行動に重複または矛盾があります")
    return key


def _project(rows: object, suite: str) -> list[dict]:
    require(suite in ("sdd", "quality"), "行動対照例の対象外です")
    require(isinstance(rows, list) and len(rows) == len(_CASES), "対照例の件数が不正です")
    cases = {_validate_case(row): row for row in rows}
    require(len(cases) == len(_CASES), "対照例のIDが重複しています")
    return [
        {field: cases[key][field] for field in _INPUT}
        for key, (owner, _, _) in _CASES.items() if owner == suite
    ]


def load_action_plan(evals_root: Path, suite: str) -> list[dict]:
    path = evals_root / "cases/regressions/sdd-action-pairs.json"
    return _project(parse_json(path.read_text(encoding="utf-8")), suite)
