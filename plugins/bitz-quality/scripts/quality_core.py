"""Pure core logic for quality plan/review document helpers.

This module uses only the Python standard library and performs no I/O
(no filesystem, environment, clock, subprocess, or network access).
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
import datetime
import hashlib
import json
import re
from typing import Any, Sequence


SCHEMA_VERSION = "1.0"
COMMIT_RE = re.compile(r"^[0-9a-f]{40}\Z")
SHA256_RE = re.compile(r"^[0-9a-f]{64}\Z")
SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
REVALIDATED_DATE_RE = re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})\Z")
REVALIDATED_DATETIME_RE = re.compile(
    r"^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2})(?::([0-9]{2}))?(Z|([+-])([0-9]{2}):([0-9]{2}))\Z"
)

VALID_BANDS = ("Q0", "Q1", "Q2", "Q3")
RISK_AREAS = (
    "function",
    "data",
    "security",
    "compatibility",
    "reliability",
    "performance",
    "supply-chain",
    "operations",
)
VALID_OPERATIONS = (
    "doctor",
    "context",
    "check",
    "verify",
    "init",
    "new",
    "edit",
    "status",
    "index",
    "verify-plan",
    "verify-selected",
)
VALID_ROLES = ("current_gate", "historical", "expected_negative", "supplemental")
AUXILIARY_SUCCESS = {
    "verify-plan": "planned",
    "verify-selected": "selected_passed",
}
EXIT_CODES: dict[str | None, int] = {
    "passed": 0,
    "passed_with_warnings": 0,
    "failed": 1,
    "blocked": 2,
    "error": 3,
    None: 4,
    "planned": 5,
    "selected_passed": 5,
}
DEFAULT_REQUIRED_EVIDENCE_IDS = ("requirements", "diff-review")

_STATUS_OR_DECISION_EXACT_ERRORS = frozenset(
    {
        "unknown risk needs information or blocked status",
        "current Core non-success needs information or blocked planning status",
        "unresolved minor finding needs an explicit noncritical condition",
    }
)
_DECISION_MISMATCH_PREFIX = "decision contradicts declared facts;"


class QualityCoreError(ValueError):
    """Raised when pure validation or document construction fails."""

    def __init__(self, errors: str | list[str]) -> None:
        if isinstance(errors, str):
            self.errors = [errors]
        else:
            self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def sha256_bytes(data: bytes) -> str:
    """Compute lowercase 64-character SHA-256 hex digest from raw bytes."""
    return hashlib.sha256(data).hexdigest()


def is_valid_commit(value: object) -> bool:
    """Return True iff value is a lowercase 40-character hex commit hash."""
    return isinstance(value, str) and bool(COMMIT_RE.match(value))


def is_valid_sha256(value: object) -> bool:
    """Return True iff value is a lowercase 64-character hex SHA-256 digest."""
    return isinstance(value, str) and bool(SHA256_RE.match(value))


def is_valid_canonical_relative_path(value: object) -> bool:
    """Return True iff value is a canonical workspace-relative path for revalidated.checkedPaths."""
    if not isinstance(value, str) or not value:
        return False
    if any(ch in value for ch in ("\x00", "\n", "\r", "\\")):
        return False
    if value.startswith("/") or value.endswith("/") or "//" in value:
        return False
    return all(part not in ("", ".", "..") for part in value.split("/"))


def validate_canonical_relative_path(value: object) -> str:
    """Validate canonical relative path or raise QualityCoreError."""
    if not is_valid_canonical_relative_path(value):
        raise QualityCoreError(f"invalid canonical relative path in checkedPaths: {value!r}")
    assert isinstance(value, str)
    return value


def _is_valid_calendar_date(year_str: str, month_str: str, day_str: str) -> bool:
    try:
        datetime.date(int(year_str), int(month_str), int(day_str))
    except ValueError:
        return False
    return True


def is_valid_revalidated_at(value: object) -> bool:
    """Return True iff value is a real YYYY-MM-DD date or ISO 8601 datetime with timezone."""
    if not isinstance(value, str) or "\n" in value or "\r" in value:
        return False
    date_match = REVALIDATED_DATE_RE.match(value)
    if date_match is not None:
        return _is_valid_calendar_date(date_match.group(1), date_match.group(2), date_match.group(3))
    dt_match = REVALIDATED_DATETIME_RE.match(value)
    if dt_match is None or not _is_valid_calendar_date(dt_match.group(1), dt_match.group(2), dt_match.group(3)):
        return False
    hour, minute = int(dt_match.group(4)), int(dt_match.group(5))
    second = int(dt_match.group(6)) if dt_match.group(6) is not None else 0
    if not (0 <= hour <= 23 and 0 <= minute <= 59 and 0 <= second <= 59):
        return False
    if dt_match.group(7) == "Z":
        return True
    tz_hour, tz_minute = int(dt_match.group(9)), int(dt_match.group(10))
    return 0 <= tz_hour <= 23 and 0 <= tz_minute <= 59


def validate_revalidated_at(value: object) -> str:
    """Validate revalidated.at date/datetime or raise QualityCoreError."""
    if not is_valid_revalidated_at(value):
        raise QualityCoreError(f"invalid revalidated.at (expected real YYYY-MM-DD or timezone-aware ISO 8601): {value!r}")
    assert isinstance(value, str)
    return value


def is_status_or_decision_mismatch(error: str) -> bool:
    """Return True iff a validate_quality error only reflects decision/planningStatus lag."""
    return (
        error in _STATUS_OR_DECISION_EXACT_ERRORS
        or error.startswith(_DECISION_MISMATCH_PREFIX)
    )


def parse_safe_relative_path(raw_path: str) -> tuple[str, tuple[str, ...]]:
    """Validate and lexically normalize a workspace-relative path.

    Follows plugins/bitz-sdd/spec/08_plan_status.md section 3.2:
    - rejects empty strings, NUL bytes, URI schemes, and leading '/'
    - folds '.' and '..' lexically without decoding percent-encoding or stripping '#?'
    - rejects paths that escape the workspace root at any intermediate step
    - rejects paths that resolve to the workspace root itself
    """
    if not isinstance(raw_path, str) or not raw_path:
        raise QualityCoreError("evidence path must be a non-empty string")
    if "\x00" in raw_path:
        raise QualityCoreError(f"evidence path contains NUL character: {raw_path!r}")
    if SCHEME_RE.match(raw_path):
        raise QualityCoreError(f"evidence path must not start with a URI scheme: {raw_path}")
    if raw_path.startswith("/"):
        raise QualityCoreError(f"evidence path must not start with '/': {raw_path}")

    stack: list[str] = []
    for part in raw_path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not stack:
                raise QualityCoreError(f"evidence path escapes workspace root: {raw_path}")
            stack.pop()
        else:
            stack.append(part)

    if not stack:
        raise QualityCoreError(f"evidence path resolves to workspace root: {raw_path}")

    return "/".join(stack), tuple(stack)


def parse_evidence_spec(spec: str) -> tuple[str, str]:
    """Parse '<evidenceId>=<relativePath>' into (evidence_id, raw_path)."""
    if not isinstance(spec, str) or "=" not in spec:
        raise QualityCoreError(f"invalid --evidence format (expected '<evidenceId>=<path>'): {spec!r}")
    evidence_id, raw_path = spec.split("=", 1)
    if not evidence_id or not evidence_id.strip():
        raise QualityCoreError(f"evidenceId must be non-empty in --evidence: {spec!r}")
    if not raw_path:
        raise QualityCoreError(f"evidence path must be non-empty in --evidence: {spec!r}")
    return evidence_id, raw_path


def _validate_optional_commit(commit: str | None) -> str | None:
    if commit is None:
        return None
    if not is_valid_commit(commit):
        raise QualityCoreError(f"invalid commit hash (expected 40 lowercase hex chars): {commit!r}")
    return commit


def _validate_optional_band(band: str | None) -> str | None:
    if band is None:
        return None
    if band not in VALID_BANDS:
        raise QualityCoreError(f"invalid risk band: {band!r}")
    return band


def build_plan_template(
    *,
    subject_commit: str | None = None,
    origin_ids: list[str] | None = None,
    goal: str | None = None,
    band: str | None = None,
) -> dict[str, Any]:
    """Construct a schema-valid quality-plan template."""
    resolved_commit = _validate_optional_commit(subject_commit)
    resolved_band = _validate_optional_band(band)

    deduped_origins: list[str] = []
    seen_origins: set[str] = set()
    for item in origin_ids or []:
        if not isinstance(item, str) or not item.strip():
            raise QualityCoreError("originIds entries must be non-empty strings")
        if item not in seen_origins:
            seen_origins.add(item)
            deduped_origins.append(item)

    if goal is None:
        resolved_goal = "TODO: 変更の品質目標と検証対象を記述する"
    elif isinstance(goal, str) and goal.strip():
        resolved_goal = goal
    else:
        raise QualityCoreError("goal must be a non-empty string")

    if resolved_band in ("Q2", "Q3"):
        flow: str | None = "full"
        independent_review_planned = True
        band_rationale = f"TODO: リスク帯 {resolved_band} の根拠を一次資料から記述する"
    elif resolved_band in ("Q0", "Q1"):
        flow = "simple"
        independent_review_planned = False
        band_rationale = f"TODO: リスク帯 {resolved_band} の根拠を一次資料から記述する"
    else:
        flow = None
        independent_review_planned = False
        band_rationale = "TODO: 変更範囲と一次資料を確認し、リスク帯の根拠を記述する"

    areas = {
        area: {
            "minimumBand": None,
            "rationale": f"TODO: {area} 観点の評価根拠を記述する",
            "openQuestions": [f"TODO: {area} 観点の未確認事項を整理する"],
        }
        for area in RISK_AREAS
    }

    return {
        "schemaVersion": SCHEMA_VERSION,
        "kind": "quality-plan",
        "advisory": True,
        "planningStatus": "needs_information",
        "subjectCommit": resolved_commit,
        "originIds": deduped_origins,
        "goal": resolved_goal,
        "risk": {
            "band": resolved_band,
            "rationale": band_rationale,
            "areas": areas,
            "downgradeApproval": None,
        },
        "flow": flow,
        "independentReviewPlanned": independent_review_planned,
        "evidencePlan": [
            {
                "evidenceId": "requirements",
                "priority": "required",
                "reason": "TODO: 承認済み要件・AC との整合を確認する理由を記述する",
                "checksCondition": "TODO: 要件・AC の確認条件を記述する",
                "method": "TODO: 確認手順（例: bitz context・仕様文書の直接確認）を記述する",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": ["TODO: 作業対象リポジトリと対象コミットを確認する"],
                "owner": None,
            },
            {
                "evidenceId": "diff-review",
                "priority": "required",
                "reason": "TODO: 確定差分と変更境界・未検査範囲を確認する理由を記述する",
                "checksCondition": "TODO: 差分の確認条件を記述する",
                "method": "TODO: 確認手順（例: 独立文脈での差分直接検分）を記述する",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": ["TODO: 対象コミットを確定し非公開履歴を継承しない"],
                "owner": None,
            },
        ],
        "coreResults": [],
        "notRun": [],
        "openQuestions": ["TODO: 対象コミット・リスク観点・必須証拠を確定する"],
        "stopConditions": [
            "起点・承認状態・変更範囲が不明な場合は停止する",
            "承認済み要件の意味変更が必要な場合は利用者の承認を得るまで停止する",
        ],
        "humanDecisionPending": True,
    }


def _extract_plan_requirements(plan_doc: object) -> tuple[list[str], str | None]:
    if not isinstance(plan_doc, dict) or plan_doc.get("kind") != "quality-plan":
        raise QualityCoreError("plan document must be a JSON object with kind='quality-plan'")

    risk = plan_doc.get("risk")
    if not isinstance(risk, dict) or "band" not in risk:
        raise QualityCoreError("plan document is missing risk.band")
    plan_band = _validate_optional_band(risk["band"])

    evidence_plan = plan_doc.get("evidencePlan")
    if not isinstance(evidence_plan, list):
        raise QualityCoreError("plan document is missing evidencePlan array")

    required_ids: list[str] = []
    seen: set[str] = set()
    for item in evidence_plan:
        if not isinstance(item, dict):
            raise QualityCoreError("evidencePlan entries must be JSON objects")
        if item.get("priority") == "required":
            evidence_id = item.get("evidenceId")
            if not isinstance(evidence_id, str) or not evidence_id:
                raise QualityCoreError("required evidencePlan entry has invalid evidenceId")
            if evidence_id not in seen:
                seen.add(evidence_id)
                required_ids.append(evidence_id)

    if not required_ids:
        raise QualityCoreError("plan document has no required evidence items")

    return required_ids, plan_band


def build_review_template(
    *,
    subject_commit: str | None = None,
    plan_doc: object | None = None,
    band: str | None = None,
    impl_run_id: str | None = None,
    review_run_id: str | None = None,
) -> dict[str, Any]:
    """Construct a schema-valid quality-review template."""
    resolved_commit = _validate_optional_commit(subject_commit)
    resolved_cli_band = _validate_optional_band(band)

    if impl_run_id is None:
        resolved_impl_run_id = "TODO-implementation-run-id"
    elif isinstance(impl_run_id, str) and impl_run_id.strip():
        resolved_impl_run_id = impl_run_id
    else:
        raise QualityCoreError("impl_run_id must be a non-empty string")

    if review_run_id is None:
        resolved_review_run_id = "TODO-review-run-id"
    elif isinstance(review_run_id, str) and review_run_id.strip():
        resolved_review_run_id = review_run_id
    else:
        raise QualityCoreError("review_run_id must be a non-empty string")

    if plan_doc is not None:
        required_ids, risk_band = _extract_plan_requirements(plan_doc)
    else:
        required_ids = list(DEFAULT_REQUIRED_EVIDENCE_IDS)
        risk_band = resolved_cli_band

    not_rerun: list[dict[str, Any]] = []
    if risk_band in ("Q2", "Q3"):
        if "quality-plan" not in required_ids:
            required_ids.append("quality-plan")
        not_rerun.append(
            {
                "check": "品質計画の確認",
                "reason": "品質計画（quality-plan）の証拠が未収集である",
                "evidenceIds": ["quality-plan"],
                "evidenceAvailable": False,
            }
        )

    return {
        "schemaVersion": SCHEMA_VERSION,
        "kind": "quality-review",
        "advisory": True,
        "decision": "unknown",
        "subjectCommit": resolved_commit,
        "riskBand": risk_band,
        "riskAssessment": {
            "minimumBand": None,
            "rationale": "TODO: 一次資料を独立検分し、確認した最低リスク帯と根拠を記述する",
        },
        "qualityPlanPresent": False,
        "independence": {
            "independent": False,
            "implementationRunId": resolved_impl_run_id,
            "reviewRunId": resolved_review_run_id,
            "freshContext": False,
            "implementationPrivateHistoryInherited": False,
            "leadingConclusionProvided": False,
            "directChecks": [],
        },
        "requiredEvidenceIds": required_ids,
        "collectedEvidence": [],
        "missingEvidenceIds": list(required_ids),
        "coreResults": [],
        "findings": [],
        "conditions": [],
        "notRerun": not_rerun,
        "humanDecisionPending": True,
    }


@dataclass(frozen=True)
class CoreObservationInput:
    """Validated-on-use input parameters for adding a Core observation."""

    raw_bytes: bytes
    source: str
    operation: str | None = None
    exit_code: int | None = None
    role: str = "current_gate"
    role_reason: str | None = None
    argv: Sequence[str] | None = None
    cwd: str = "."
    subject_commit: str | None = None
    stderr: str = ""


def _validate_observation_target(document: object) -> dict[str, Any]:
    if (
        not isinstance(document, dict)
        or document.get("kind") not in ("quality-plan", "quality-review")
        or not isinstance(document.get("coreResults"), list)
    ):
        raise QualityCoreError("target document must be a quality-plan or quality-review JSON object")
    return document


def _validate_observation_inputs(obs: CoreObservationInput) -> tuple[str, str | None]:
    if not isinstance(obs.source, str) or not obs.source:
        raise QualityCoreError("source must be a non-empty string")
    if obs.role not in VALID_ROLES:
        raise QualityCoreError(f"invalid role: {obs.role!r}")
    if not isinstance(obs.cwd, str) or not obs.cwd:
        raise QualityCoreError("cwd must be a non-empty string")
    if not isinstance(obs.stderr, str):
        raise QualityCoreError("stderr must be a string")

    if obs.role_reason is None:
        resolved_role_reason = f"Core {obs.role} observation"
    elif isinstance(obs.role_reason, str) and obs.role_reason.strip():
        resolved_role_reason = obs.role_reason
    else:
        raise QualityCoreError("role_reason must be a non-empty string")

    resolved_cli_commit = _validate_optional_commit(obs.subject_commit)
    _validate_optional_exit_and_operation(obs.exit_code, obs.operation)
    return resolved_role_reason, resolved_cli_commit


def _validate_optional_exit_and_operation(exit_code: int | None, operation: str | None) -> None:
    if exit_code is not None and (
        isinstance(exit_code, bool) or not isinstance(exit_code, int) or not (0 <= exit_code <= 5)
    ):
        raise QualityCoreError(f"invalid exit code (expected integer 0..5): {exit_code!r}")
    if operation is not None and operation not in VALID_OPERATIONS:
        raise QualityCoreError(f"invalid operation: {operation!r}")


def _resolve_exit4_observation(
    obs: CoreObservationInput,
    cli_commit: str | None,
    doc_commit: object,
) -> tuple[str, None, int, None, object]:
    if obs.operation is None:
        raise QualityCoreError("--operation is required when --exit-code is 4")
    if not obs.stderr:
        raise QualityCoreError("--stderr must be non-empty when --exit-code is 4")
    if obs.role == "supplemental":
        raise QualityCoreError("supplemental role is reserved for exit code 5 auxiliary verify results")
    resolved_commit = cli_commit if cli_commit is not None else doc_commit
    return obs.operation, None, 4, None, resolved_commit


def _parse_core_json_bytes(raw_bytes: bytes) -> dict[str, Any]:
    try:
        decoded = raw_bytes.decode("utf-8")
        parsed = json.loads(decoded)
    except (UnicodeDecodeError, ValueError) as exc:
        raise QualityCoreError(f"Core output is not valid UTF-8 JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise QualityCoreError("Core output JSON must be an object")
    return parsed


def _resolve_core_operation(parsed: dict[str, Any], operation: str | None) -> str:
    raw_op = parsed.get("operation")
    if operation is not None:
        if raw_op != operation:
            raise QualityCoreError(
                f"--operation ({operation}) contradicts rawResult.operation ({raw_op!r})"
            )
        return operation
    if raw_op not in VALID_OPERATIONS:
        raise QualityCoreError(f"invalid or missing rawResult.operation: {raw_op!r}")
    return raw_op


def _resolve_core_status_and_exit(
    parsed: dict[str, Any],
    resolved_op: str,
    exit_code: int | None,
    role: str,
) -> tuple[str, int]:
    raw_status = parsed.get("status")
    if not isinstance(raw_status, str) or raw_status not in EXIT_CODES:
        raise QualityCoreError(f"invalid or missing rawResult.status: {raw_status!r}")

    expected_exit = EXIT_CODES[raw_status]
    if exit_code is not None and exit_code != expected_exit:
        raise QualityCoreError(
            f"--exit-code ({exit_code}) contradicts rawResult.status ({raw_status}, expected {expected_exit})"
        )
    resolved_exit = expected_exit

    if resolved_exit == 5:
        if resolved_op not in AUXILIARY_SUCCESS or raw_status != AUXILIARY_SUCCESS[resolved_op]:
            raise QualityCoreError("auxiliary verify status must match the operation for exit code 5")
    elif resolved_op in AUXILIARY_SUCCESS and resolved_exit == 0:
        raise QualityCoreError("auxiliary verify cannot report full success (exit code 0)")

    if role == "supplemental" and resolved_exit != 5:
        raise QualityCoreError("supplemental role is reserved for exit code 5 auxiliary verify results")
    return raw_status, resolved_exit


def _resolve_core_commit(parsed: dict[str, Any], cli_commit: str | None, doc_commit: object) -> object:
    revision = parsed.get("revision")
    if revision is not None and not isinstance(revision, dict):
        raise QualityCoreError("rawResult.revision must be an object or null")
    rev_commit = revision.get("commit") if isinstance(revision, dict) else None
    if rev_commit is None:
        return cli_commit if cli_commit is not None else doc_commit
    if not is_valid_commit(rev_commit):
        raise QualityCoreError(f"rawResult.revision.commit is not a valid 40-char commit hash: {rev_commit!r}")
    if cli_commit is not None and cli_commit != rev_commit:
        raise QualityCoreError(
            f"--commit ({cli_commit}) contradicts rawResult.revision.commit ({rev_commit})"
        )
    return rev_commit


def _resolve_observation_argv(argv: Sequence[str] | None, resolved_op: str) -> list[str]:
    if argv is None or len(argv) == 0:
        return ["bitz", resolved_op]
    if any(not isinstance(arg, str) for arg in argv):
        raise QualityCoreError("argv entries must be strings")
    return list(argv)


def _apply_core_observation_entry(
    document: dict[str, Any],
    entry: dict[str, Any],
    *,
    replace: bool,
) -> tuple[dict[str, Any], str]:
    updated = copy.deepcopy(document)
    results = updated["coreResults"]
    if not replace:
        results.append(entry)
        return updated, "appended"

    resolved_op = entry["operation"]
    role = entry["role"]
    matches = [
        idx
        for idx, item in enumerate(results)
        if isinstance(item, dict)
        and item.get("operation") == resolved_op
        and item.get("role") == role
    ]
    if len(matches) > 1:
        raise QualityCoreError(
            f"cannot --replace: multiple coreResults match operation={resolved_op!r}, role={role!r}"
        )
    if len(matches) == 1:
        results[matches[0]] = entry
        return updated, "replaced"
    results.append(entry)
    return updated, "appended"


def add_core_observation(
    document: object,
    observation: CoreObservationInput,
    *,
    replace: bool = False,
) -> tuple[dict[str, Any], str]:
    """Validate and append/replace a Core observation entry on a plan or review document."""
    target_doc = _validate_observation_target(document)
    resolved_role_reason, resolved_cli_commit = _validate_observation_inputs(observation)
    digest = sha256_bytes(observation.raw_bytes)
    doc_commit = target_doc.get("subjectCommit")

    if observation.exit_code == 4:
        resolved_op, resolved_status, resolved_exit, raw_result, resolved_commit = (
            _resolve_exit4_observation(observation, resolved_cli_commit, doc_commit)
        )
    else:
        raw_result = _parse_core_json_bytes(observation.raw_bytes)
        resolved_op = _resolve_core_operation(raw_result, observation.operation)
        resolved_status, resolved_exit = _resolve_core_status_and_exit(
            raw_result, resolved_op, observation.exit_code, observation.role
        )
        resolved_commit = _resolve_core_commit(raw_result, resolved_cli_commit, doc_commit)

    if observation.role == "current_gate" and resolved_commit != doc_commit:
        raise QualityCoreError(
            f"current_gate subjectCommit ({resolved_commit!r}) does not match document subjectCommit ({doc_commit!r})"
        )

    entry = {
        "operation": resolved_op,
        "status": resolved_status,
        "exitCode": resolved_exit,
        "source": observation.source,
        "sha256": digest,
        "subjectCommit": resolved_commit,
        "role": observation.role,
        "roleReason": resolved_role_reason,
        "argv": _resolve_observation_argv(observation.argv, resolved_op),
        "cwd": observation.cwd,
        "rawResult": raw_result,
        "stderr": observation.stderr,
    }
    return _apply_core_observation_entry(target_doc, entry, replace=replace)


def _validate_review_document(document: object) -> dict[str, Any]:
    if (
        not isinstance(document, dict)
        or document.get("kind") != "quality-review"
        or not isinstance(document.get("requiredEvidenceIds"), list)
        or not isinstance(document.get("collectedEvidence"), list)
        or not isinstance(document.get("notRerun"), list)
    ):
        raise QualityCoreError("target document must be a quality-review JSON object")
    return document


def _resolve_evidence_commit(doc_commit: object, subject_commit: str | None) -> str:
    cli_commit = _validate_optional_commit(subject_commit)
    if cli_commit is not None:
        if doc_commit is not None and cli_commit != doc_commit:
            raise QualityCoreError(
                f"--commit ({cli_commit}) contradicts document subjectCommit ({doc_commit})"
            )
        return cli_commit
    if is_valid_commit(doc_commit):
        return doc_commit
    raise QualityCoreError("subjectCommit is unresolved (pass --commit or set subjectCommit on review.json)")


def _normalize_evidence_entries(
    evidence_entries: list[dict[str, str]],
    resolved_commit: str,
) -> tuple[list[dict[str, str]], set[str]]:
    normalized: list[dict[str, str]] = []
    seen_in_call: set[str] = set()
    for entry in evidence_entries:
        if not isinstance(entry, dict):
            raise QualityCoreError("evidence entry must be an object")
        eid = entry.get("evidenceId")
        raw_source = entry.get("source")
        digest = entry.get("sha256")
        if not isinstance(eid, str) or not eid.strip():
            raise QualityCoreError(f"invalid evidenceId: {eid!r}")
        if eid in seen_in_call:
            raise QualityCoreError(f"duplicate evidenceId in update request: {eid!r}")
        seen_in_call.add(eid)
        norm_source, _ = parse_safe_relative_path(raw_source if isinstance(raw_source, str) else "")
        if not is_valid_sha256(digest):
            raise QualityCoreError(f"invalid sha256 for evidenceId {eid!r}: {digest!r}")
        normalized.append(
            {
                "evidenceId": eid,
                "source": norm_source,
                "sha256": digest,
                "subjectCommit": resolved_commit,
            }
        )
    return normalized, seen_in_call


def _merge_collected_evidence(
    collected: list[dict[str, Any]],
    normalized_entries: list[dict[str, str]],
) -> set[str]:
    index_by_id: dict[str, int] = {}
    for idx, item in enumerate(collected):
        if isinstance(item, dict) and isinstance(item.get("evidenceId"), str):
            index_by_id[item["evidenceId"]] = idx

    for entry in normalized_entries:
        eid = entry["evidenceId"]
        if eid in index_by_id:
            collected[index_by_id[eid]] = entry
        else:
            index_by_id[eid] = len(collected)
            collected.append(entry)

    return {
        item["evidenceId"]
        for item in collected
        if isinstance(item, dict) and isinstance(item.get("evidenceId"), str)
    }


def _prune_collected_not_rerun(not_rerun: list[Any], collected_in_call: set[str]) -> list[Any]:
    pruned: list[Any] = []
    for item in not_rerun:
        if (
            isinstance(item, dict)
            and item.get("evidenceAvailable") is False
            and isinstance(item.get("evidenceIds"), list)
        ):
            remaining = [eid for eid in item["evidenceIds"] if eid not in collected_in_call]
            if remaining:
                item["evidenceIds"] = remaining
                pruned.append(item)
        else:
            pruned.append(item)
    return pruned


def update_review_evidence(
    document: object,
    *,
    evidence_entries: list[dict[str, str]],
    subject_commit: str | None = None,
) -> dict[str, Any]:
    """Update collectedEvidence and synchronize missingEvidenceIds, qualityPlanPresent, and notRerun."""
    target_doc = _validate_review_document(document)
    doc_commit = target_doc.get("subjectCommit")
    resolved_commit = _resolve_evidence_commit(doc_commit, subject_commit)
    normalized_entries, seen_in_call = _normalize_evidence_entries(evidence_entries, resolved_commit)

    updated = copy.deepcopy(target_doc)
    if doc_commit is None:
        updated["subjectCommit"] = resolved_commit

    collected_ids = _merge_collected_evidence(updated["collectedEvidence"], normalized_entries)
    updated["missingEvidenceIds"] = [
        eid for eid in updated["requiredEvidenceIds"] if eid not in collected_ids
    ]
    updated["qualityPlanPresent"] = "quality-plan" in collected_ids
    updated["notRerun"] = _prune_collected_not_rerun(updated["notRerun"], seen_in_call)
    return updated


@dataclass(frozen=True)
class RevalidateEvidenceInput:
    """Validated-on-use input parameters for recording revalidated metadata."""

    evidence_ids: Sequence[str]
    commit: str
    by: str
    reason: str
    checked_paths: Sequence[str]
    at: str
    replace: bool = False


def _validate_unique_nonempty_ids(values: Sequence[str], label: str) -> list[str]:
    if not values:
        raise QualityCoreError(f"at least one {label} is required")
    seen: set[str] = set()
    result: list[str] = []
    for item in values:
        if not isinstance(item, str) or not item.strip():
            raise QualityCoreError(f"{label} must be a non-empty string: {item!r}")
        if item in seen:
            raise QualityCoreError(f"duplicate {label}: {item!r}")
        seen.add(item)
        result.append(item)
    return result


def _validate_unique_checked_paths(paths: Sequence[str]) -> list[str]:
    if not paths:
        raise QualityCoreError("at least one checkedPath is required")
    seen: set[str] = set()
    result: list[str] = []
    for raw in paths:
        validated = validate_canonical_relative_path(raw)
        if validated in seen:
            raise QualityCoreError(f"duplicate checkedPath: {validated!r}")
        seen.add(validated)
        result.append(validated)
    return result


def _validate_revalidation_request(
    request: RevalidateEvidenceInput,
) -> tuple[list[str], dict[str, Any]]:
    evidence_ids = _validate_unique_nonempty_ids(request.evidence_ids, "evidenceId")
    if not is_valid_commit(request.commit):
        raise QualityCoreError(f"invalid commit hash (expected 40 lowercase hex chars): {request.commit!r}")
    if not isinstance(request.by, str) or not request.by.strip():
        raise QualityCoreError("by must be a non-empty non-whitespace string")
    if not isinstance(request.reason, str) or not request.reason.strip():
        raise QualityCoreError("reason must be a non-empty non-whitespace string")
    validated_at = validate_revalidated_at(request.at)
    checked_paths = _validate_unique_checked_paths(request.checked_paths)
    revalidated_obj: dict[str, Any] = {
        "commit": request.commit,
        "by": request.by,
        "at": validated_at,
        "reason": request.reason,
        "checkedPaths": checked_paths,
    }
    return evidence_ids, revalidated_obj


def revalidate_evidence(
    document: object,
    request: RevalidateEvidenceInput,
) -> dict[str, Any]:
    """Record revalidated metadata on specified collectedEvidence entries without altering original fields."""
    target_doc = _validate_review_document(document)
    evidence_ids, revalidated_obj = _validate_revalidation_request(request)

    updated = copy.deepcopy(target_doc)
    collected = updated["collectedEvidence"]
    index_by_id: dict[str, int] = {}
    for idx, item in enumerate(collected):
        if isinstance(item, dict) and isinstance(item.get("evidenceId"), str):
            index_by_id[item["evidenceId"]] = idx

    for eid in evidence_ids:
        if eid not in index_by_id:
            raise QualityCoreError(f"evidenceId not found in collectedEvidence: {eid!r}")
        entry = collected[index_by_id[eid]]
        if entry.get("subjectCommit") == request.commit:
            raise QualityCoreError(
                f"revalidated.commit ({request.commit}) must differ from subjectCommit for evidenceId {eid!r}"
            )
        if "revalidated" in entry and not request.replace:
            raise QualityCoreError(
                f"evidenceId {eid!r} already has revalidated metadata (pass --replace to overwrite)"
            )
        entry["revalidated"] = copy.deepcopy(revalidated_obj)

    return updated
