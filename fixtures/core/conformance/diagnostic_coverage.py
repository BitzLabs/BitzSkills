"""レビュー済みの診断の網羅表の整合を検査する。散文から意味を推測しない。"""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "fixtures/core/conformance/diagnostic-coverage.json"
REGISTRY = "docs/03.詳細設計/00_共通契約/05_診断レジストリ.md"


def validate(ledger=None, root=ROOT):
    ledger = json.loads(LEDGER.read_text()) if ledger is None else ledger
    errors = []
    text = (root / REGISTRY).read_text()
    rows = re.findall(r"^\| `([^`]+)` \| ([^|]+) \| `([^`]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \| `([^`]+)` \| (\d+) \| (.*)\|$", text, re.M)
    actual = {row[0] for row in rows}
    if len(actual) != len(rows):
        errors.append("診断レジストリの条件が重複しています")
    mapped = [identifier for group in ledger["groups"] for identifier in group["conditionIds"]]
    if len(mapped) != len(set(mapped)):
        errors.append("条件の対応が重複しています")
    if set(mapped) != actual:
        errors.append(f"条件の対応が一致しません: 欠落={sorted(actual-set(mapped))}、未知={sorted(set(mapped)-actual)}")
    sources = ledger.get("sources")
    if not isinstance(sources, list) or not sources or not all(isinstance(p, str) and p for p in sources):
        errors.append("根拠文書の一覧が不正です")
        source_set = set()
    else:
        if len(sources) != len(set(sources)):
            errors.append("根拠文書の一覧が重複しています")
        source_set = set(sources)
        for path in sources:
            if not (root / path).is_file():
                errors.append(f"根拠文書が存在しません: {path}")
    for group in ledger["groups"]:
        if not group["rationale"] or not group["sources"] or any(p not in source_set for p in group["sources"]):
            errors.append(f"根拠文書または理由がありません: {group['id']}")
    # このレビューで解消した不整合について、独立に固定した期待値。
    expected_rows = {
        "INPUT-IO-DISCOVERY": ("parse", "error", "error", "stop-operation"),
        "MULTI-IO-DISCOVERY": ("all", "error", "error", "stop-multi-workspace"),
        "WORKSPACE-CONFIG-MISSING": ("context, check, verify, index", "error", "blocked", "stop-operation"),
        "WORKSPACE-ENTRY-UNKNOWN": ("check, index", "warning", "passed_with_warnings", "continue"),
        "INDEX-INPUT-CHANGED": ("index", "error", "error", "stop-operation"),
        "INDEX-OUTPUT-LIMIT": ("index", "error", "failed", "stop-operation"),
        "CTX-COVERAGE-TEST-MUST": ("context, verify", "error", "blocked", "skip-target"),
        "CTX-COVERAGE-TEST-MUST-IMPLEMENT": ("context", "warning", "passed_with_warnings", "continue"),
        "CTX-COVERAGE-TEST-SHOULD": ("context, verify", "warning", "passed_with_warnings", "continue"),
        "MULTI-DEPENDENCY": ("context, verify", "error", "blocked", "skip-target"),
        "MULTI-DEPENDENCY-DOCTOR": ("doctor", "error", "blocked", "skip-check"),
        "VERIFY-UNKNOWN": ("verify", "error", "blocked", "stop-operation"),
        "VERIFY-UNASSIGNED": ("verify", "error", "blocked", "stop-operation"),
        "VERIFY-CONFIG-UNTRACKED": ("verify", "error", "blocked", "skip-binding"),
        "VERIFY-TEST-OUTSIDE-CWD": ("verify", "error", "blocked", "skip-binding"),
        "MULTI-OWNERSHIP-CWD": ("verify", "error", "failed", "skip-binding"),
    }
    by_id = {row[0]: row for row in rows}
    for identifier, expected in expected_rows.items():
        row = by_id.get(identifier)
        if row is None or tuple(row[index].strip() for index in (1, 3, 4, 6)) != expected:
            errors.append(f"意味の回帰があります: {identifier}")
    issues = ledger["openIssues"]
    if ledger["reviewStatus"] not in {"Pending", "Passed"}:
        errors.append("`reviewStatus`が不正です")
    if issues and ledger["reviewStatus"] != "Pending":
        errors.append("未解決の論点が残る場合は完了にできません")
    return {"conditions": len(actual), "mappedConditions": len(set(mapped)), "sourceDocuments": len(source_set),
            "errors": errors, "semantic_coverage": "Passed" if not errors and not issues and ledger["reviewStatus"] == "Passed" else "Pending",
            "openIssues": issues}
