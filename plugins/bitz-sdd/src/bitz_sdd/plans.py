"""MS と PLAN の置き場と探索、読み込み、フロントマターの検証（spec/06_ms.md §2〜§3、spec/07_plan.md §1〜§3）。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from bitz_sdd import timepoint
from bitz_sdd.diagnostics import Collector, Diagnostic
from bitz_sdd.listing import is_real_directory, list_directory, lstat_or_none
from bitz_sdd.notes import NoteReadError, classify_violations, h1_problems, read_note_bytes
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body, Document

MS = "MS"
PLAN = "PLAN"
MS_SCHEMA_CODE = "MS-SCHEMA"
PLAN_SCHEMA_CODE = "PLAN-SCHEMA"
SCHEMA_CODES = {MS: MS_SCHEMA_CODE, PLAN: PLAN_SCHEMA_CODE}
PASSED_KEY = "passed"


@dataclass
class PlanDocument:
    """MS ファイルか PLAN ファイル。"""

    kind: str  # MS か PLAN
    name: str
    path: str
    id: str  # ファイル名から決めた ID
    document: Document | None = None  # 読めた文書だけ
    data: bytes = b""  # 読んだ内容
    violations: dict[str, str] = field(default_factory=dict)  # 診断コード → 理由（スキーマと、PLAN の §3.2 の2つ目と3つ目）
    h1: list[str] = field(default_factory=list)  # H1 とファイル名との ID の不一致（値を使う文書だけ）
    target: timepoint.Period | None = None  # MS の target の期間（形に合う場合だけ）

    @property
    def readable(self) -> bool:
        return self.document is not None

    @property
    def usable(self) -> bool:
        """値を使える MS、PLAN（06_ms §2、07_plan §2）。"""
        return self.document is not None and SCHEMA_CODES[self.kind] not in self.violations

    @property
    def frontmatter(self) -> dict[str, Any]:
        assert self.document is not None
        return self.document.frontmatter

    def body(self, schemas: Schemas) -> Body:
        assert self.document is not None
        return self.document.body(schemas)

    def relation(self, name: str) -> list[str]:
        relations = self.frontmatter.get("relations")
        if not isinstance(relations, dict):
            return []
        values = relations.get(name)
        return [v for v in values if isinstance(v, str)] if isinstance(values, list) else []

    @property
    def phases(self) -> list[dict[str, Any]]:
        """PLAN の段階（値を使える PLAN では、スキーマにより段階のマッピングの配列である）。"""
        value = self.frontmatter.get("phases")
        return [phase for phase in value if isinstance(phase, dict)] if isinstance(value, list) else []

    def phase_ids(self) -> list[str]:
        return [phase["id"] for phase in self.phases if isinstance(phase.get("id"), str)]


@dataclass
class PlansScan:
    documents: list[PlanDocument] = field(default_factory=list)
    unknown: list[str] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def of_kind(self, kind: str) -> list[PlanDocument]:
        return [document for document in self.documents if document.kind == kind]

    def ids(self, kind: str) -> set[str]:
        return {document.id for document in self.of_kind(kind)}

    def by_id(self, kind: str) -> dict[str, list[PlanDocument]]:
        result: dict[str, list[PlanDocument]] = {}
        for document in self.of_kind(kind):
            result.setdefault(document.id, []).append(document)
        return result

    def usable(self, kind: str) -> list[PlanDocument]:
        return [document for document in self.of_kind(kind) if document.usable]


def classify_name(schemas: Schemas, name: str) -> str | None:
    if schemas.ms_file_re.fullmatch(name):
        return MS
    if schemas.plan_file_re.fullmatch(name):
        return PLAN
    return None


def id_of(schemas: Schemas, kind: str, name: str) -> str:
    pattern = schemas.ms_id_prefix_re if kind == MS else schemas.plan_id_prefix_re
    match = pattern.match(name)
    assert match is not None, name
    return match.group(0)


def is_pass_date(schemas: Schemas, text: str) -> bool:
    """通過の記録の `at` の形で、実在する日か（07_plan §3.2）。"""
    if not schemas.plan_passed_at_re.fullmatch(text):
        return False
    return timepoint.valid_date(int(text[0:4]), int(text[5:7]), int(text[8:10]), schemas.plan_year_range)


def plan_extra_violations(schemas: Schemas, frontmatter: dict[str, Any]) -> list[str]:
    """スキーマのほかの PLAN-SCHEMA の条件のうち、値を使えなくするもの（07_plan §3.2 の2つ目と3つ目）。"""
    problems: list[str] = []
    phases = frontmatter.get("phases")
    if not isinstance(phases, list):
        return problems
    seen: set[str] = set()
    for phase in phases:
        if not isinstance(phase, dict):
            continue
        identifier = phase.get("id")
        if isinstance(identifier, str):
            if identifier in seen:
                problems.append(f"段階の ID {identifier} が重複している")
            seen.add(identifier)
        passed = phase.get(PASSED_KEY)
        if isinstance(passed, dict):
            at = passed.get("at")
            if isinstance(at, str) and schemas.plan_passed_at_re.fullmatch(at):
                if not is_pass_date(schemas, at):
                    problems.append(f"通過の記録の at が実在する日でない: {at}")
    return problems


def evaluate(schemas: Schemas, item: PlanDocument) -> None:
    """読めた MS、PLAN のフロントマターを検証する。"""
    frontmatter = item.frontmatter
    if item.kind == MS:
        item.violations = classify_violations(schemas.ms_validator, frontmatter, MS_SCHEMA_CODE)
        target = frontmatter.get("target")
        if isinstance(target, str) and "MS-TARGET-FORMAT" not in item.violations:
            item.target = timepoint.target_period(schemas, target)
            if item.target is None:
                item.violations["MS-TARGET-FORMAT"] = f"target が範囲の外の値である: {target}"
    else:
        item.violations = classify_violations(schemas.plan_validator, frontmatter, PLAN_SCHEMA_CODE)
        extra = plan_extra_violations(schemas, frontmatter)
        if extra and PLAN_SCHEMA_CODE not in item.violations:
            item.violations[PLAN_SCHEMA_CODE] = extra[0]
    if item.usable:
        item.h1 = h1_problems(item.body(schemas), frontmatter, item.id)


def read_plan_document(schemas: Schemas, item: PlanDocument, data: bytes) -> Diagnostic | None:
    """02_note §3 の段で読む（07_plan §2）。止まれば診断を返す。"""
    item.data = data
    try:
        item.document = read_note_bytes(schemas, data)
    except NoteReadError as error:
        return Diagnostic(error.code, item.path, None, error.message)
    evaluate(schemas, item)
    return None


def scan_plans(root: Path, schemas: Schemas) -> PlansScan:
    """`.spec/plans/` の直下を名前のコードポイントの順に調べ、MS と PLAN を読む（07_plan §1、§2）。"""
    scan = PlansScan()
    directory = root.joinpath(*schemas.plans_dir.split("/"))
    if lstat_or_none(directory) is None:
        return scan
    if not is_real_directory(directory):
        scan.unknown.append(schemas.plans_dir)
        return scan
    for entry in list_directory(directory):
        path = f"{schemas.plans_dir}/{entry.name}"
        kind = classify_name(schemas, entry.name) if entry.is_file else None
        if kind is None:
            scan.unknown.append(path)
            continue
        item = PlanDocument(kind=kind, name=entry.name, path=path, id=id_of(schemas, kind, entry.name))
        scan.documents.append(item)
        if entry.info.st_size > schemas.document_max_bytes:
            scan.diagnostics.append(
                Diagnostic("EXT-DOC-TOO-LARGE", path, None, f"文書が上限の {schemas.document_max_bytes} バイトを超えている")
            )
            continue
        try:
            data = entry.path.read_bytes()
        except OSError as error:
            scan.diagnostics.append(Diagnostic("EXT-YAML-INVALID", path, None, f"文書を読めない: {error}"))
            continue
        problem = read_plan_document(schemas, item, data)
        if problem is not None:
            scan.diagnostics.append(problem)
    return scan


def scan_plans_from_bytes(contents: Mapping[str, bytes], schemas: Schemas) -> PlansScan:
    """ファイル名 → バイト列の写像から MS と PLAN を読む（基準版スナップショット用）。"""
    scan = PlansScan()
    for name, data in sorted(contents.items()):
        kind = classify_name(schemas, name)
        if kind is None:
            continue
        path = f"{schemas.plans_dir}/{name}"
        item = PlanDocument(kind=kind, name=name, path=path, id=id_of(schemas, kind, name))
        scan.documents.append(item)
        problem = read_plan_document(schemas, item, data)
        if problem is not None:
            scan.diagnostics.append(problem)
    return scan


def target_plan(scan: PlansScan, plan_id: str, collector: Collector) -> PlanDocument | None:
    """コマンドの対象の PLAN（08_plan_status §1 の3）。ちょうど1つの値を使える PLAN でなければ、診断を加えて None を返す。"""
    candidates = scan.by_id(PLAN).get(plan_id, [])
    if len(candidates) == 1 and candidates[0].usable:
        return candidates[0]
    if not candidates:
        collector.add("EXT-PLAN-UNAVAILABLE", None, f"{plan_id} の PLAN ファイルがない")
    for candidate in candidates:
        reason = "同じ ID の PLAN ファイルが2つ以上ある" if len(candidates) > 1 else "PLAN ファイルの値を使えない"
        collector.add("EXT-PLAN-UNAVAILABLE", candidate.path, reason)
    return None


def single_plans(schemas: Schemas, contents: Mapping[str, bytes]) -> dict[str, PlanDocument]:
    """ある版の PLAN（その ID のファイルがちょうど1つあり、値を使えるもの。08_plan_status §6.2）。contents は、置き場の直下のファイル名と内容である。"""
    names: dict[str, list[str]] = {}
    for name in sorted(contents):
        if classify_name(schemas, name) == PLAN:
            names.setdefault(id_of(schemas, PLAN, name), []).append(name)
    found: dict[str, PlanDocument] = {}
    for plan_id, files in names.items():
        if len(files) == 1:
            document = stored_plan(schemas, files[0], contents[files[0]])
            if document.usable:
                found[plan_id] = document
    return found


def stored_plan(schemas: Schemas, name: str, data: bytes) -> PlanDocument:
    """Git などから取り出した PLAN ファイルを読む。"""
    document = PlanDocument(kind=PLAN, name=name, path=f"{schemas.plans_dir}/{name}", id=id_of(schemas, PLAN, name))
    read_plan_document(schemas, document, data)
    return document


def base_status(schemas: Schemas, kind: str, data: bytes) -> str | None:
    """基準版の MS、PLAN の status（読めて語彙に合う場合だけ。06_ms §4、07_plan §4）。"""
    try:
        document = read_note_bytes(schemas, data)
    except NoteReadError:
        return None
    status = document.frontmatter.get("status")
    vocabulary = schemas.ms_statuses if kind == MS else schemas.plan_statuses
    return status if isinstance(status, str) and status in vocabulary else None
