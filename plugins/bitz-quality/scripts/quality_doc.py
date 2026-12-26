#!/usr/bin/env python3
"""Standalone CLI helper for quality plan/review documents.

Mechanically initializes plan.json/review.json templates, records Core
observations with SHA-256 digests, and updates review evidence hashes.
Never certifies quality, risk adequacy, independence, or release approval.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from typing import Any, NoReturn


_SCRIPT_DIR = str(Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

import quality_core  # noqa: E402
import validate_quality  # noqa: E402


class _CliArgumentError(ValueError):
    """Raised when CLI argument parsing fails."""


class _JsonArgumentParser(argparse.ArgumentParser):
    """ArgumentParser that raises instead of printing plain text to stderr and exiting."""

    def error(self, message: str) -> NoReturn:
        raise _CliArgumentError(message)


def _read_json_file(path: Path, label: str) -> object:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise quality_core.QualityCoreError(f"cannot read {label} ({path}): {exc}") from exc
    except UnicodeDecodeError as exc:
        raise quality_core.QualityCoreError(f"{label} ({path}) is not valid UTF-8: {exc}") from exc
    try:
        return json.loads(text)
    except ValueError as exc:
        raise quality_core.QualityCoreError(f"{label} ({path}) is not valid JSON: {exc}") from exc


def _read_bytes_file(path: Path, label: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise quality_core.QualityCoreError(f"cannot read {label} ({path}): {exc}") from exc


def _resolve_safe_workspace_file(workspace: Path, raw_path: str) -> tuple[str, Path]:
    """Validate safe relative path lexically and verify no symlinks on disk."""
    norm_path, parts = quality_core.parse_safe_relative_path(raw_path)

    if not workspace.exists() or not workspace.is_dir():
        raise quality_core.QualityCoreError(f"workspace directory does not exist: {workspace}")

    current = workspace
    for part in parts[:-1]:
        current = current / part
        try:
            st = os.lstat(current)
        except OSError as exc:
            raise quality_core.QualityCoreError(
                f"evidence directory missing or inaccessible ({norm_path}): {exc}"
            ) from exc
        if stat.S_ISLNK(st.st_mode):
            raise quality_core.QualityCoreError(
                f"evidence path traverses a symbolic link ({norm_path}): {part}"
            )
        if not stat.S_ISDIR(st.st_mode):
            raise quality_core.QualityCoreError(
                f"evidence path intermediate component is not a directory ({norm_path}): {part}"
            )

    current = current / parts[-1]
    try:
        st = os.lstat(current)
    except OSError as exc:
        raise quality_core.QualityCoreError(
            f"evidence file missing or inaccessible ({norm_path}): {exc}"
        ) from exc
    if stat.S_ISLNK(st.st_mode):
        raise quality_core.QualityCoreError(
            f"evidence file must not be a symbolic link: {norm_path}"
        )
    if not stat.S_ISREG(st.st_mode):
        raise quality_core.QualityCoreError(
            f"evidence path is not a regular file: {norm_path}"
        )

    return norm_path, current


def _atomic_write_json(target: Path, document: dict[str, Any]) -> None:
    payload = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
    parent = target.parent
    try:
        parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise quality_core.QualityCoreError(f"cannot create output directory ({parent}): {exc}") from exc

    tmp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            tmp_path = handle.name
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
        tmp_path = None
    except OSError as exc:
        raise quality_core.QualityCoreError(f"failed to write output file ({target}): {exc}") from exc
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def _check_overwrite(output_path: Path, overwrite: bool) -> None:
    if not overwrite and (output_path.exists() or output_path.is_symlink()):
        raise quality_core.QualityCoreError(
            f"output file already exists (pass --overwrite to replace): {output_path}"
        )


def _validate_before_save(kind: str, document: dict[str, Any], *, allow_status_lag: bool) -> list[str]:
    validation_errors = validate_quality.validate(kind, document)
    if not allow_status_lag:
        if validation_errors:
            raise quality_core.QualityCoreError(validation_errors)
        return []

    blocking = [
        err for err in validation_errors if not quality_core.is_status_or_decision_mismatch(err)
    ]
    if blocking:
        raise quality_core.QualityCoreError(blocking)
    return validation_errors


def _handle_init_plan(args: argparse.Namespace) -> dict[str, Any]:
    output_path = Path(args.output)
    _check_overwrite(output_path, args.overwrite)
    doc = quality_core.build_plan_template(
        subject_commit=args.commit,
        origin_ids=args.origin,
        goal=args.goal,
        band=args.band,
    )
    validation_errors = _validate_before_save("plan", doc, allow_status_lag=False)
    _atomic_write_json(output_path, doc)
    return {
        "schemaVersion": quality_core.SCHEMA_VERSION,
        "operation": "init-plan",
        "status": "ok",
        "path": str(output_path),
        "certifiesQuality": False,
        "errors": [],
        "validationErrors": validation_errors,
    }


def _handle_init_review(args: argparse.Namespace) -> dict[str, Any]:
    output_path = Path(args.output)
    _check_overwrite(output_path, args.overwrite)
    plan_doc: object | None = None
    if args.plan is not None:
        plan_doc = _read_json_file(Path(args.plan), "plan document")
    doc = quality_core.build_review_template(
        subject_commit=args.commit,
        plan_doc=plan_doc,
        band=args.band,
        impl_run_id=args.impl_run_id,
        review_run_id=args.review_run_id,
    )
    validation_errors = _validate_before_save("review", doc, allow_status_lag=False)
    _atomic_write_json(output_path, doc)
    return {
        "schemaVersion": quality_core.SCHEMA_VERSION,
        "operation": "init-review",
        "status": "ok",
        "path": str(output_path),
        "certifiesQuality": False,
        "errors": [],
        "validationErrors": validation_errors,
    }


def _handle_add_core(args: argparse.Namespace) -> dict[str, Any]:
    doc_path = Path(args.document)
    doc = _read_json_file(doc_path, "target document")
    input_path = Path(args.input)
    raw_bytes = _read_bytes_file(input_path, "Core output file")
    source = args.source if args.source is not None else args.input

    observation = quality_core.CoreObservationInput(
        raw_bytes=raw_bytes,
        source=source,
        operation=args.operation,
        exit_code=args.exit_code,
        role=args.role,
        role_reason=args.role_reason,
        argv=args.argv,
        cwd=args.cwd,
        subject_commit=args.commit,
        stderr=args.stderr,
    )
    updated, action = quality_core.add_core_observation(
        doc,
        observation,
        replace=args.replace,
    )
    kind = "plan" if updated["kind"] == "quality-plan" else "review"
    validation_errors = _validate_before_save(kind, updated, allow_status_lag=True)
    _atomic_write_json(doc_path, updated)
    return {
        "schemaVersion": quality_core.SCHEMA_VERSION,
        "operation": "add-core",
        "status": "ok",
        "action": action,
        "path": str(doc_path),
        "certifiesQuality": False,
        "errors": [],
        "validationErrors": validation_errors,
    }


def _collect_refresh_targets(doc: dict[str, Any]) -> dict[str, str]:
    existing_collected = doc.get("collectedEvidence")
    if not isinstance(existing_collected, list):
        raise quality_core.QualityCoreError("review document is missing collectedEvidence array")
    targets: dict[str, str] = {}
    for item in existing_collected:
        if not isinstance(item, dict):
            raise quality_core.QualityCoreError("collectedEvidence entries must be objects")
        eid = item.get("evidenceId")
        src = item.get("source")
        if not isinstance(eid, str) or not eid or not isinstance(src, str) or not src:
            raise quality_core.QualityCoreError("collectedEvidence entry has invalid evidenceId or source")
        targets[eid] = src
    return targets


def _collect_evidence_targets(
    doc: dict[str, Any],
    *,
    refresh: bool,
    evidence_specs: list[str],
) -> dict[str, str]:
    targets = _collect_refresh_targets(doc) if refresh else {}
    seen_cli_ids: set[str] = set()
    for spec in evidence_specs:
        eid, raw_path = quality_core.parse_evidence_spec(spec)
        if eid in seen_cli_ids:
            raise quality_core.QualityCoreError(f"duplicate --evidence id: {eid!r}")
        seen_cli_ids.add(eid)
        targets[eid] = raw_path
    return targets


def _hash_workspace_evidence(workspace: Path, targets: dict[str, str]) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for eid, raw_path in targets.items():
        norm_path, file_path = _resolve_safe_workspace_file(workspace, raw_path)
        data = _read_bytes_file(file_path, f"evidence file '{eid}'")
        entries.append(
            {
                "evidenceId": eid,
                "source": norm_path,
                "sha256": quality_core.sha256_bytes(data),
            }
        )
    return entries


def _handle_update_evidence(args: argparse.Namespace) -> dict[str, Any]:
    doc_path = Path(args.document)
    doc = _read_json_file(doc_path, "review document")
    if not isinstance(doc, dict) or doc.get("kind") != "quality-review":
        raise quality_core.QualityCoreError("target document must be a quality-review JSON object")

    if not args.refresh and not args.evidence:
        raise quality_core.QualityCoreError("at least one of --evidence or --refresh is required")

    targets = _collect_evidence_targets(
        doc,
        refresh=args.refresh,
        evidence_specs=list(args.evidence or []),
    )
    entries = _hash_workspace_evidence(Path(args.workspace), targets)
    updated = quality_core.update_review_evidence(
        doc,
        evidence_entries=entries,
        subject_commit=args.commit,
    )
    validation_errors = _validate_before_save("review", updated, allow_status_lag=True)
    _atomic_write_json(doc_path, updated)
    return {
        "schemaVersion": quality_core.SCHEMA_VERSION,
        "operation": "update-evidence",
        "status": "ok",
        "updatedEvidenceIds": [e["evidenceId"] for e in entries],
        "path": str(doc_path),
        "certifiesQuality": False,
        "errors": [],
        "validationErrors": validation_errors,
    }


def _handle_revalidate_evidence(args: argparse.Namespace) -> dict[str, Any]:
    doc_path = Path(args.document)
    doc = _read_json_file(doc_path, "review document")
    at_value = (
        args.at
        if args.at is not None
        else datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    )
    request = quality_core.RevalidateEvidenceInput(
        evidence_ids=list(args.evidence_id),
        commit=args.commit,
        by=args.by,
        reason=args.reason,
        checked_paths=list(args.checked_path),
        at=at_value,
        replace=args.replace,
    )
    updated = quality_core.revalidate_evidence(doc, request)
    validation_errors = _validate_before_save("review", updated, allow_status_lag=False)
    _atomic_write_json(doc_path, updated)
    return {
        "schemaVersion": quality_core.SCHEMA_VERSION,
        "operation": "revalidate-evidence",
        "status": "ok",
        "revalidatedEvidenceIds": list(args.evidence_id),
        "path": str(doc_path),
        "certifiesQuality": False,
        "errors": [],
        "validationErrors": validation_errors,
    }


def _build_parser() -> _JsonArgumentParser:
    parser = _JsonArgumentParser(
        prog="quality_doc.py",
        description="Helper CLI for bitz-quality plan.json and review.json documents.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("init-plan", help="Initialize a quality-plan template.")
    p_plan.add_argument("--output", required=True, help="Output path for plan.json")
    p_plan.add_argument("--commit", default=None, help="Subject commit (40 lowercase hex chars)")
    p_plan.add_argument("--origin", action="append", default=[], help="Origin ID (repeatable)")
    p_plan.add_argument("--goal", default=None, help="Quality goal description")
    p_plan.add_argument("--band", choices=list(quality_core.VALID_BANDS), default=None, help="Initial risk band")
    p_plan.add_argument("--overwrite", action="store_true", help="Allow overwriting an existing output file")

    p_review = sub.add_parser("init-review", help="Initialize a quality-review template.")
    p_review.add_argument("--output", required=True, help="Output path for review.json")
    p_review.add_argument("--commit", default=None, help="Subject commit (40 lowercase hex chars)")
    p_review.add_argument("--plan", default=None, help="Path to plan.json to import required evidence and riskBand")
    p_review.add_argument("--band", choices=list(quality_core.VALID_BANDS), default=None, help="Initial risk band (used when --plan is omitted)")
    p_review.add_argument("--impl-run-id", default=None, help="Implementation run identifier")
    p_review.add_argument("--review-run-id", default=None, help="Independent review run identifier")
    p_review.add_argument("--overwrite", action="store_true", help="Allow overwriting an existing output file")

    p_core = sub.add_parser("add-core", help="Append or replace a Core observation in plan.json or review.json.")
    p_core.add_argument("document", help="Path to plan.json or review.json")
    p_core.add_argument("--input", required=True, help="Path to Core output file")
    p_core.add_argument("--source", default=None, help="Source path/label recorded in coreResults (defaults to --input)")
    p_core.add_argument("--operation", choices=list(quality_core.VALID_OPERATIONS), default=None, help="Core operation name")
    p_core.add_argument("--exit-code", type=int, default=None, help="Core exit code (0..5)")
    p_core.add_argument("--role", choices=list(quality_core.VALID_ROLES), default="current_gate", help="Observation role")
    p_core.add_argument("--role-reason", default=None, help="Reason for the observation role")
    p_core.add_argument("--argv", nargs="+", default=None, help="Command argv list (terminate with '--' if needed)")
    p_core.add_argument("--argv-json", default=None, help="Command argv as a JSON array of non-empty strings")
    p_core.add_argument("--cwd", default=".", help="Working directory recorded in observation")
    p_core.add_argument("--commit", default=None, help="Subject commit (40 lowercase hex chars)")
    p_core.add_argument("--stderr", default="", help="Captured stderr text")
    p_core.add_argument("--replace", action="store_true", help="Replace existing entry with same (operation, role)")

    p_ev = sub.add_parser("update-evidence", help="Update collectedEvidence hashes in review.json.")
    p_ev.add_argument("document", help="Path to review.json")
    p_ev.add_argument("--workspace", default=".", help="Workspace root directory for resolving relative evidence paths")
    p_ev.add_argument("--evidence", action="append", default=[], help="Evidence mapping '<evidenceId>=<relativePath>' (repeatable)")
    p_ev.add_argument("--refresh", action="store_true", help="Recompute hashes for all existing collectedEvidence entries")
    p_ev.add_argument("--commit", default=None, help="Subject commit (40 lowercase hex chars)")

    p_reval = sub.add_parser(
        "revalidate-evidence",
        help="Record revalidated metadata on collectedEvidence entries in review.json.",
    )
    p_reval.add_argument("document", help="Path to review.json")
    p_reval.add_argument("--evidence-id", action="append", required=True, help="Evidence ID to revalidate (repeatable)")
    p_reval.add_argument("--commit", required=True, help="Revalidated commit (40 lowercase hex chars)")
    p_reval.add_argument("--by", required=True, help="Reviewer / person who revalidated")
    p_reval.add_argument("--reason", required=True, help="Reason why original evidence remains valid")
    p_reval.add_argument("--checked-path", action="append", required=True, help="Canonical relative path checked (repeatable)")
    p_reval.add_argument("--at", default=None, help="Real YYYY-MM-DD or timezone-aware ISO 8601 datetime (defaults to current UTC)")
    p_reval.add_argument("--replace", action="store_true", help="Allow replacing existing revalidated metadata")

    return parser


_ADD_CORE_VALUE_FLAGS = frozenset(
    {
        "--input",
        "--source",
        "--operation",
        "--exit-code",
        "--role",
        "--role-reason",
        "--cwd",
        "--commit",
        "--stderr",
        "--argv-json",
    }
)

_ADD_CORE_KNOWN_FLAGS = _ADD_CORE_VALUE_FLAGS | frozenset(
    {
        "-h",
        "--help",
        "--argv",
        "--replace",
    }
)


def _parse_argv_json(raw_json: str) -> list[str]:
    try:
        parsed = json.loads(raw_json)
    except ValueError as exc:
        raise _CliArgumentError(f"--argv-json must be valid JSON: {exc}") from exc
    if not isinstance(parsed, list) or not parsed:
        raise _CliArgumentError("--argv-json must be a non-empty JSON array of strings")
    if any(not isinstance(item, str) or not item for item in parsed):
        raise _CliArgumentError("--argv-json entries must be non-empty strings")
    return parsed


def _consume_argv_values(argv: list[str], start: int) -> tuple[list[str], int]:
    """Collect tokens following --argv until explicit '--' terminator or known flag."""
    if "--" in argv[start:]:
        end = argv.index("--", start)
        values = argv[start:end]
        next_idx = end + 1
    else:
        values = []
        next_idx = start
        while next_idx < len(argv):
            candidate = argv[next_idx]
            if candidate.split("=", 1)[0] in _ADD_CORE_KNOWN_FLAGS:
                break
            values.append(candidate)
            next_idx += 1
    if not values:
        raise _CliArgumentError("--argv requires at least one value")
    return values, next_idx


def _extract_add_core_argv(argv: list[str]) -> tuple[list[str], list[str] | None]:
    """Extract --argv values for add-core so hyphenated flags like '--format' are preserved."""
    if not argv or argv[0] != "add-core":
        return argv, None
    cleaned: list[str] = []
    extracted: list[str] | None = None
    idx = 0
    while idx < len(argv):
        token = argv[idx]
        if token == "--argv":
            extracted, idx = _consume_argv_values(argv, idx + 1)
        elif token in _ADD_CORE_VALUE_FLAGS:
            if idx + 1 < len(argv):
                cleaned.append(f"{token}={argv[idx + 1]}")
                idx += 2
            else:
                cleaned.append(token)
                idx += 1
        else:
            cleaned.append(token)
            idx += 1
    return cleaned, extracted


def _resolve_add_core_cli_argv(args: argparse.Namespace, extracted_core_argv: list[str] | None) -> None:
    if args.command != "add-core":
        return
    if extracted_core_argv is not None and args.argv_json is not None:
        raise _CliArgumentError("--argv and --argv-json cannot be used together")
    if extracted_core_argv is not None:
        args.argv = extracted_core_argv
    elif args.argv_json is not None:
        args.argv = _parse_argv_json(args.argv_json)


_COMMAND_HANDLERS = {
    "init-plan": _handle_init_plan,
    "init-review": _handle_init_review,
    "add-core": _handle_add_core,
    "update-evidence": _handle_update_evidence,
    "revalidate-evidence": _handle_revalidate_evidence,
}


def run_cli(argv: list[str] | None = None) -> tuple[int, dict[str, Any]]:
    """Execute CLI logic and return (exit_code, result_dict)."""
    parser = _build_parser()
    raw_argv = list(argv) if argv is not None else []
    operation = raw_argv[0] if raw_argv and raw_argv[0] in _COMMAND_HANDLERS else None
    target_path: str | None = None

    try:
        parsed_argv, extracted_core_argv = _extract_add_core_argv(raw_argv)
        args = parser.parse_args(parsed_argv)
        _resolve_add_core_cli_argv(args, extracted_core_argv)
        operation = args.command
        target_path = getattr(args, "output", None) or getattr(args, "document", None)

        handler = _COMMAND_HANDLERS.get(args.command)
        if handler is None:
            raise _CliArgumentError(f"unknown command: {args.command}")
        return 0, handler(args)
    except _CliArgumentError as exc:
        return 2, {
            "schemaVersion": quality_core.SCHEMA_VERSION,
            "operation": operation,
            "status": "error",
            "path": target_path,
            "certifiesQuality": False,
            "errors": [str(exc)],
            "validationErrors": [],
        }
    except quality_core.QualityCoreError as exc:
        return 1, {
            "schemaVersion": quality_core.SCHEMA_VERSION,
            "operation": operation,
            "status": "error",
            "path": target_path,
            "certifiesQuality": False,
            "errors": exc.errors,
            "validationErrors": [],
        }


def main(argv: list[str] | None = None) -> int:
    code, result = run_cli(argv if argv is not None else sys.argv[1:])
    print(json.dumps(result, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
