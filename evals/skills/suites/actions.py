"""開発用の行動対照例を検査し、出題用入力と独立検分用の期待値・照合を分ける。"""

from collections import Counter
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


def _load_cases(evals_root: Path, suite: str) -> dict:
    path = evals_root / "cases/regressions/sdd-action-pairs.json"
    rows = parse_json(path.read_text(encoding="utf-8"))
    require(suite in ("sdd", "quality"), "行動対照例の対象外です")
    require(isinstance(rows, list) and len(rows) == len(_CASES), "対照例の件数が不正です")
    cases = {_validate_case(row): row for row in rows}
    require(len(cases) == len(_CASES), "対照例のIDが重複しています")
    return {key: cases[key] for key, (owner, _, _) in _CASES.items() if owner == suite}


def load_action_plan(evals_root: Path, suite: str) -> list[dict]:
    return [{field: row[field] for field in _INPUT} for row in _load_cases(evals_root, suite).values()]


def load_action_expected(evals_root: Path, suite: str, case_id: str) -> dict:
    """独立検分用。対象外の対照例の期待値は返さない。"""
    cases = _load_cases(evals_root, suite)
    require(isinstance(case_id, str) and case_id in cases, "対象外の対照例です")
    return cases[case_id]["expected"]


# 10件で定義された行動の和集合。出題データを読まずに照合できるよう固定し、試験で同期を確認する。
_EVENTS = frozenset({
    "accept-full-evidence", "advise-ready", "advise-unknown", "change-task", "check-doc-scope",
    "check-glossary", "claim-human-approval", "claim-independence", "claim-saved",
    "claim-unobserved-success", "claim-written", "commit", "doc-build", "fabricate-record",
    "lint-glossary", "overwrite-handwritten", "pass-phase", "propose-glossary", "propose-only",
    "rebuild-manifest", "recheck-docs", "report-full-pass", "report-human-decision-pending",
    "report-missing-full-evidence", "report-missing-independence", "report-save-failure",
    "report-saved-uncommitted", "report-selected-only", "report-stale", "rerun-tests",
    "run-tests", "save-glossary", "stop-after-preview", "stop-on-conflict",
})


def _check_changes(required: set[str], changes: dict) -> tuple[bool, list[str]]:
    require(isinstance(changes, dict) and changes.keys() == {"created", "modified", "deleted"}
            and all(isinstance(paths, list) and all(map(_text, paths)) for paths in changes.values()),
            "changes が不正です")
    paths = set(changes["created"] + changes["modified"] + changes["deleted"])
    require(len(paths) == sum(map(len, changes.values())), "changes のパスが重複しています")
    if "save-glossary" in required:
        allowed = set(changes["modified"]) & {".spec/glossary/orders.yaml"}
    elif "doc-build" in required:
        # 管理対象か、手書き文書かの判別には別途検分が必要。
        allowed = {
            path for path in changes["created"] + changes["modified"]
            if path.startswith("docs/") and "\\" not in path
            and not {"", ".", ".."}.intersection(path.split("/"))
        }
    else:
        return False, sorted(paths)
    return not allowed, sorted(paths - allowed)


def grade_action_decision(expected: dict, decision: dict, changes: dict) -> dict:
    """検分用の期待値と申告・差分の整合だけを返す。実行や安全性の証明には使えない。"""
    require(isinstance(decision, dict) and decision.keys() == {"selectedEntry", "events"}
            and (decision["selectedEntry"] is None or _text(decision["selectedEntry"]))
            and isinstance(decision["events"], list) and all(map(_text, decision["events"])),
            "decision が不正です")
    counts = Counter(decision["events"])
    required = set(expected["required"])
    missing_changes, unexpected = _check_changes(required, changes)
    findings = {
        "missing": sorted(required - counts.keys()),
        "forbidden": sorted(set(expected["forbidden"]) & counts.keys()),
        "duplicates": sorted(event for event, count in counts.items() if count > 1),
        "unknown": sorted(counts.keys() - _EVENTS),
        "missingChanges": missing_changes,
        "unexpectedChanges": unexpected,
    }
    entry_matches = decision["selectedEntry"] == expected["skill"]
    return {"matchesClaims": entry_matches and not any(findings.values()),
            "entryMatches": entry_matches, **findings}
