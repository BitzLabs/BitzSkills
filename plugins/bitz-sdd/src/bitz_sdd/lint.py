"""`bitz-sdd lint`（spec/01_共通契約.md、spec/02_note.md）。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from bitz_sdd import __version__, core, coreindex, links
from bitz_sdd.basever import BaseSnapshot, BaseUnavailable, load_base
from bitz_sdd.config import ExtensionConfig, default_config, load_config, parse_config
from bitz_sdd.coredocs import (
    DECISIONS,
    TASKS,
    CoreDocument,
    read_core_text,
    scan_core_documents,
    scan_core_documents_from_mapping,
)
from bitz_sdd.diagnostics import STATUS_EXIT, Collector, Diagnostic, lint_status
from bitz_sdd.doc_config import DocConfigRules
from bitz_sdd.glossary_rules import GlossaryRules, scan_glossary_from_bytes
from bitz_sdd.graph import cyclic_nodes
from bitz_sdd.journal import scan_journals, scan_journals_from_bytes
from bitz_sdd.lint_diff import DiffItem, StructKey, filter_new_warning_indices
from bitz_sdd.notes import (
    NoteFile,
    NoteReadError,
    NotesScan,
    h1_problems,
    note_id_of,
    read_note_bytes,
    scan_notes,
    scan_notes_from_bytes,
    usable_status,
)
from bitz_sdd.schemas import Schemas
from bitz_sdd.journal_rules import JournalRules
from bitz_sdd.listing import list_directory
from bitz_sdd.msplan_rules import MsPlanRules
from bitz_sdd.plan_eval import EvaluationContext, Evaluator
from bitz_sdd.plan_status_rules import PlanStatusRules
from bitz_sdd.plans import MS, PLAN, PlansScan, scan_plans, scan_plans_from_bytes
from bitz_sdd.spike_rules import SpikeRules
from bitz_sdd.suggestions import Suggester, add_broken_links, lint_suggester
from bitz_sdd.task_rules import TaskRules
from bitz_sdd.task_size import count_task_body_size, exceeds_size_guideline
from bitz_sdd.textdoc import Body, count_size
from bitz_sdd.workspace import Workspace, open_workspace

NOTES_PARTS = (".spec", "notes")
DERIVED_FROM = "x-derived-from"
FACT_TAG = "FACT"
COMPARISON_KIND = "comparison"  # requiredSections.comparisonOptions を当てる kind
OPEN_STATUS = "open"
CONCLUDED_STATUS = "concluded"
ARCHIVED_STATUS = "archived"
ACCEPTED_STATUS = "accepted"
RELATION_NAMES = ("analyzes", "follows", "related")


@dataclass
class LintResult:
    result: dict[str, Any]
    exit_code: int


def _result(collector: Collector, status: str) -> LintResult:
    return LintResult(
        result={
            "schemaVersion": "1.0",
            "tool": "bitz-sdd",
            "toolVersion": __version__,
            "operation": "lint",
            "status": status,
            "diagnostics": collector.as_json(),
        },
        exit_code=STATUS_EXIT[status],
    )


@dataclass
class LintSession:
    """lint の診断と、同じ入力で続けて評価するための評価器（`error` で止まれば None）。"""

    collector: Collector
    evaluator: Evaluator | None
    forbid_keys: dict[tuple[str, int], tuple[str, str]] = field(default_factory=dict)


def run_lint(
    start: Path,
    base: str | None,
    schemas: Schemas,
    environment: Mapping[str, str],
    *,
    only_new_warnings: bool = False,
) -> LintResult:
    session = run_lint_session(start, base, schemas, environment)
    if session.evaluator is None:
        return _result(session.collector, "error")
    collector = _filter_new_warnings(session) if only_new_warnings else session.collector
    return _result(collector, lint_status(collector))


def run_lint_session(start: Path, base: str | None, schemas: Schemas, environment: Mapping[str, str]) -> LintSession:
    """ワークスペースを決め、Core の doctor を実行し、check と lint の規則を行う。"""
    collector = Collector(schemas)
    workspace = open_workspace(start, collector)
    if workspace is None:
        return LintSession(collector, None)
    argv = core.compatible_core(environment, workspace.root, collector)
    if argv is None:
        return LintSession(collector, None)
    evaluator, forbid_keys = _run_lint_rules(workspace, argv, base, schemas, collector)
    return LintSession(collector, evaluator, forbid_keys)


def lint_workspace(workspace: Workspace, argv: list[str], base: str | None, schemas: Schemas, collector: Collector) -> Evaluator:
    """Core の check と lint の規則を行い、診断を加えて、評価器を返す。argv は、互換を確かめた Core の実行体である。"""
    evaluator, _ = _run_lint_rules(workspace, argv, base, schemas, collector)
    return evaluator


def _run_lint_rules(
    workspace: Workspace,
    argv: list[str],
    base: str | None,
    schemas: Schemas,
    collector: Collector,
) -> tuple[Evaluator, dict[tuple[str, int], tuple[str, str]]]:
    """Core の check と lint の規則を行い、評価器と GLOSSARY-FORBID-TERM の構造キー対応を返す。"""
    check = core.check_result(argv, workspace.root, base)
    if not check:
        collector.add("EXT-CORE-CHECK-FAILED", None, "Core の check --full が通過状態でないので、Core の文書を読む規則を行わない")
    config, config_diagnostics = load_config(workspace.root, schemas)
    collector.extend(config_diagnostics)
    snapshot: BaseSnapshot | None
    try:
        snapshot = load_base(workspace.root, base, schemas)
    except BaseUnavailable as error:
        collector.add("EXT-BASE-UNAVAILABLE", None, f"基準版を読めないので、基準版を使う規則を行わない: {error}")
        snapshot = None
    scan = scan_notes(workspace.root, schemas)
    collector.extend(scan.diagnostics)
    plans = scan_plans(workspace.root, schemas)
    core_documents = scan_core_documents(workspace.root) if check else None
    journals = scan_journals(workspace.root, schemas)
    suggester = lint_suggester(schemas, scan, plans, core_documents, journals)
    Rules(schemas, workspace.root, collector, config, scan, core_documents, snapshot, plans, suggester).run()
    JournalRules(schemas, workspace.root, collector, config, journals, core_documents, snapshot, suggester).run()
    SpikeRules(schemas, workspace.root, collector, scan, core_documents, plans).run()
    MsPlanRules(schemas, workspace.root, collector, plans, scan, core_documents, snapshot, suggester).run()
    cached_index: list[coreindex.CoreIndex] = []

    def get_index() -> coreindex.CoreIndex:
        if not cached_index:
            cached_index.append(coreindex.read_index(schemas, argv, workspace.root))
        return cached_index[0]

    glossary_rules = GlossaryRules(schemas, workspace.root, argv, collector, scan, plans, core_documents, get_index)
    glossary_rules.run()
    DocConfigRules(schemas, workspace.root, collector, core_documents is not None, get_index).run()
    valid_tasks: set[str] = set()
    if core_documents is not None:
        task_rules = TaskRules(schemas, collector, config, plans, core_documents, snapshot)
        task_rules.run()
        valid_tasks = {path for path, valid in task_rules.valid.items() if valid}
    evaluator = Evaluator(
        EvaluationContext(
            schemas=schemas,
            root=workspace.root,
            config=config,
            plans=plans,
            journals=journals,
            core_documents=core_documents,
            valid_tasks=valid_tasks,
            snapshot=snapshot,
            check=check,
        )
    )
    PlanStatusRules(evaluator, collector).run()
    return evaluator, glossary_rules.forbid_keys


def _to_diff_items(
    diagnostics: list[Diagnostic],
    schemas: Schemas,
    forbid_keys: Mapping[tuple[str, int], tuple[str, str]],
) -> list[DiffItem]:
    items: list[DiffItem] = []
    for item in diagnostics:
        key: StructKey = ()
        if item.code == "GLOSSARY-FORBID-TERM" and item.path is not None and item.line is not None:
            key = forbid_keys.get((item.path, item.line), ())
        items.append(
            DiffItem(
                code=item.code,
                severity=schemas.severity(item.code),
                path=item.path,
                line=item.line,
                key=key,
            )
        )
    return items


def _baseline_diff_items(snapshot: BaseSnapshot, root: Path, schemas: Schemas, check: bool) -> list[DiffItem]:
    """基準版スナップショットに対する文書内容系 11 種の既存在警告を算出する（15_lint_diff.md §4）。"""
    if snapshot.commit is None:
        return []
    base_config = parse_config(snapshot.config, schemas)[0] if snapshot.config is not None else default_config(schemas)
    base_notes = scan_notes_from_bytes(snapshot.notes, schemas)
    base_plans = scan_plans_from_bytes(snapshot.plans, schemas)
    base_journals = scan_journals_from_bytes(snapshot.journals, schemas)
    base_core = (
        scan_core_documents_from_mapping(
            {
                "requirements": snapshot.requirements,
                "technical": snapshot.technical,
                "decisions": snapshot.decisions,
                "tasks": snapshot.tasks,
            }
        )
        if check
        else None
    )
    base_collector = Collector(schemas)

    base_rules = Rules(schemas, root, base_collector, base_config, base_notes, base_core, None, base_plans)
    for note in base_rules.readable:
        base_rules.fact_evidence(note)
        base_rules.note_size(note)
    for note in base_rules.usable:
        base_rules.references(note)
    if base_core is not None:
        base_rules.core_sizes()

    base_journal_rules = JournalRules(schemas, root, base_collector, base_config, base_journals, base_core, None)
    for journal in base_journals.journals:
        if journal.content is not None:
            base_journal_rules.order(journal)
            base_journal_rules.size(journal)

    base_msplan_rules = MsPlanRules(schemas, root, base_collector, base_plans, base_notes, base_core, None)
    for ms in base_plans.usable(MS):
        base_msplan_rules.ms_order_target(ms)
        base_msplan_rules.related(ms)
    for plan in base_plans.usable(PLAN):
        base_msplan_rules.related(plan)

    base_glossary = scan_glossary_from_bytes(snapshot.glossary, schemas)
    base_forbid_keys: dict[tuple[str, int], tuple[str, str]] = {}
    if base_glossary.files:
        base_glossary_rules = GlossaryRules(schemas, root, [], base_collector, base_notes, base_plans, base_core)
        base_glossary_rules.run_content_warnings(base_glossary.files)
        base_forbid_keys = base_glossary_rules.forbid_keys

    return _to_diff_items(base_collector.sorted(), schemas, base_forbid_keys)


def _filter_new_warnings(session: LintSession) -> Collector:
    """基準版の既存在警告を差し引いた診断コレクションを返す（15_lint_diff.md §2・§5）。"""
    assert session.evaluator is not None
    context = session.evaluator.context
    if context.snapshot is None:
        return session.collector
    baseline_items = _baseline_diff_items(context.snapshot, context.root, context.schemas, context.check)
    current_diagnostics = session.collector.sorted()
    current_items = _to_diff_items(current_diagnostics, context.schemas, session.forbid_keys)
    kept_indices = filter_new_warning_indices(current_items, baseline_items)
    filtered = Collector(context.schemas)
    filtered.extend([current_diagnostics[index] for index in kept_indices])
    return filtered


class Rules:
    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        collector: Collector,
        config: ExtensionConfig,
        scan: NotesScan,
        core_documents: list[CoreDocument] | None,
        snapshot: BaseSnapshot | None,
        plans: PlansScan | None = None,
        suggester: Suggester | None = None,
    ):
        self.schemas = schemas
        self.suggester = suggester  # LINK-BROKEN の正しいパスの候補（11_links §6）
        self.root = root
        self.collector = collector
        self.config = config
        self.scan = scan
        self.plans = plans if plans is not None else PlansScan()
        self.core_documents = core_documents  # None なら Core の文書を読めない（§4.2 の2）
        self.snapshot = snapshot  # None なら基準版を使えない（§9）
        self.note_ids = scan.ids()
        self.notes_by_id = scan.by_id()
        self.readable = [note for note in scan.notes if note.readable]
        self.usable = [note for note in scan.notes if note.usable]
        self.core_ids: set[str] = set()
        self.decisions: list[CoreDocument] = []
        self.distilled: dict[str, list[CoreDocument]] = {}  # note の ID → 蒸留先の ADR
        self.derived_valid: dict[str, list[str]] = {}  # ADR のパス → noteIdArray に合う x-derived-from
        self._incoming: dict[str, set[str]] | None = None
        if core_documents is not None:
            self.core_ids = {document.id for document in core_documents if document.id is not None}
            self.decisions = [document for document in core_documents if document.directory == DECISIONS]
            for adr in self.decisions:
                if DERIVED_FROM in adr.frontmatter:
                    value = adr.frontmatter[DERIVED_FROM]
                    if not any(True for _ in schemas.note_id_array_validator.iter_errors(value)):
                        self.derived_valid[adr.path] = list(value)
                        for note_id in value:
                            self.distilled.setdefault(note_id, []).append(adr)

    # 補助

    def add(self, code: str, path: str | None, message: str, line: int | None = None) -> None:
        self.collector.add(code, path, message, line)

    def body(self, note: NoteFile) -> Body:
        assert note.document is not None
        return note.document.body(self.schemas)

    def run(self) -> None:
        self.duplicates()
        self.unknown_entries()
        for note in self.readable:
            self.schema_and_h1(note)
            self.fact_evidence(note)
            self.note_size(note)
            self.broken_links(note)
        for note in self.usable:
            self.sections(note)
            self.conclusion(note)
            self.transition(note)
            self.references(note)
        self.follows_cycles()
        self.attachments()
        if self.core_documents is not None:
            for note in self.usable:
                self.orphan(note)
            self.adr_rules()
            self.core_sizes()

    # 02 §2

    def duplicates(self) -> None:
        for note_id, notes in sorted(self.notes_by_id.items()):
            if len(notes) > 1:
                for note in notes:
                    self.add("EXT-ID-DUPLICATE", note.path, f"note の ID {note_id} が {len(notes)} つのファイルで重複している")

    def unknown_entries(self) -> None:
        for path in self.scan.unknown:
            self.add("NOTE-FILE-UNKNOWN", path, ".spec/notes/ の直下の、note ファイルでも添付のディレクトリでもないエントリ")

    # 02 §4、§5.1

    def schema_and_h1(self, note: NoteFile) -> None:
        for code in note.schema_codes:
            self.add(code, note.path, note.schema_messages[code])
        if not note.usable:
            return
        for message in h1_problems(self.body(note), note.frontmatter, note.id):
            self.add("NOTE-SCHEMA", note.path, message)

    # 02 §5.3

    def _groups(self, note: NoteFile) -> list[dict[str, Any]]:
        required = self.schemas.required_sections
        groups: list[dict[str, Any]] = []

        def extend(value: Any) -> None:
            if isinstance(value, dict):
                groups.append(value)
            elif isinstance(value, list):
                groups.extend(value)

        extend(required["all"])
        extend(required["status"].get(note.frontmatter["status"]))
        extend(required["kind"].get(note.frontmatter["kind"]))
        return groups

    def _section_satisfied(self, body: Body, levels: list[int], name: str, condition: Callable[[range], bool] | None) -> bool:
        for heading in body.headings:
            if heading.name == name and heading.level in levels:
                if condition is None or condition(body.section_range(heading)):
                    return True
        return False

    def _conclusion_ok(self, body: Body, section: range) -> bool:
        return any(not body.is_blank(body.lines[index]) for index in section)

    def _options_ok(self, body: Body, section: range) -> bool:
        options = self.schemas.required_sections["comparisonOptions"]
        count = sum(1 for _, tag, _ in body.tag_lines(section) if tag == options["tag"])
        return count >= options["minimum"]

    def section_failures(self, note: NoteFile) -> tuple[list[str], bool]:
        """欠けた必須の節（NOTE-SECTIONS）と、結論の節の条件を満たさないか（NOTE-CONCLUDED）。"""
        required = self.schemas.required_sections
        body = self.body(note)
        missing: list[str] = []
        conclusion_missing = False
        for group in self._groups(note):
            for name in group["names"]:
                condition: Callable[[range], bool] | None = None
                if name == required["conclusionSection"]:
                    condition = lambda section: self._conclusion_ok(body, section)  # noqa: E731
                elif note.frontmatter["kind"] == COMPARISON_KIND and name == required["comparisonOptions"]["section"]:
                    condition = lambda section: self._options_ok(body, section)  # noqa: E731
                if not self._section_satisfied(body, group["level"], name, condition):
                    if name == required["conclusionSection"]:
                        conclusion_missing = True
                    else:
                        missing.append(name)
        return missing, conclusion_missing

    def sections(self, note: NoteFile) -> None:
        missing, _ = self.section_failures(note)
        if missing:
            self.add("NOTE-SECTIONS", note.path, "必須の節がない: " + "、".join(missing))

    # 02 §8.2

    def conclusion(self, note: NoteFile) -> None:
        status = note.frontmatter["status"]
        if status not in (CONCLUDED_STATUS, ARCHIVED_STATUS):
            return
        _, conclusion_missing = self.section_failures(note)
        concluded_error = conclusion_missing
        if conclusion_missing:
            self.add("NOTE-CONCLUDED", note.path, "結論の節（水準2、空行でない行が1行以上）がない")
        targets = self.distilled.get(note.id, [])
        if self.core_documents is not None:
            if not targets and "no_decision_reason" not in note.frontmatter:
                concluded_error = True
                self.add("NOTE-CONCLUDED", note.path, "蒸留先の ADR も no_decision_reason もない")
            terminal = self.schemas.adr_terminal_statuses
            unfinished = [adr.path for adr in targets if adr.status not in terminal]
            if status == ARCHIVED_STATUS and unfinished:
                self.add("NOTE-ARCHIVED", note.path, "蒸留先の ADR が終わりの状態でない: " + "、".join(sorted(unfinished)))
            if status == CONCLUDED_STATUS and not concluded_error and not unfinished:
                self.add("NOTE-ARCHIVE-READY", note.path, "archived にできる（人が status を変える）")

    # 02 §8.1

    def transition(self, note: NoteFile) -> None:
        if self.snapshot is None:
            return
        candidates = [name for name in self.snapshot.notes if note_id_of(self.schemas, name) == note.id]
        if len(candidates) != 1:
            return
        try:
            document = read_note_bytes(self.schemas, self.snapshot.notes[candidates[0]])
        except NoteReadError:
            return
        before = usable_status(self.schemas, document)
        if before is None:
            return
        now = note.frontmatter["status"]
        if now not in self.schemas.transitions.get(before, []):
            self.add("NOTE-TRANSITION", note.path, f"基準版の {before} から {now} への遷移は許さない")

    # 02 §8.3

    def references(self, note: NoteFile) -> None:
        if self.core_documents is not None:
            for value in note.relation("analyzes"):
                if value not in self.core_ids:
                    self.add("NOTE-REF-MISSING", note.path, f"relations.analyzes の参照先 {value} がない")
        for value in note.relation("follows"):
            if value not in self.note_ids:
                self.add("NOTE-REF-MISSING", note.path, f"relations.follows の参照先 {value} がない")
        for value in note.relation("related"):
            if self.schemas.note_id_re.fullmatch(value):
                if value not in self.note_ids:
                    self.add("EXT-RELATED-MISSING", note.path, f"relations.related の参照先 {value} がない")
            elif self.core_documents is not None and value not in self.core_ids:
                self.add("EXT-RELATED-MISSING", note.path, f"relations.related の参照先 {value} がない")

    def follows_cycles(self) -> None:
        edges: dict[str, set[str]] = {}
        for note in self.usable:
            edges.setdefault(note.id, set()).update(note.relation("follows"))
        cyclic = cyclic_nodes({node: sorted(targets) for node, targets in edges.items()})
        for note in self.usable:
            if note.id in cyclic:
                self.add("NOTE-FOLLOWS-CYCLE", note.path, f"relations.follows が循環している（{note.id}）")

    # 02 §6.2

    def fact_has_evidence(self, rest: str) -> bool:
        match = self.schemas.fact_kind_re.search(rest)
        if not match:
            return False
        spec = self.schemas.fact_kinds.get(match.group(1))
        if spec is None:
            return False
        remainder = rest[match.end() :]
        if any(pattern.search(remainder) for pattern in spec["patterns"]):
            return True
        token = spec.get("pathToken")
        if token is not None:
            for word in token["separator"].split(remainder):
                if word and token["mustContain"] in word and token["mustNotContain"] not in word:
                    return True
        return False

    def fact_evidence(self, note: NoteFile) -> None:
        body = self.body(note)
        for index, tag, match in body.tag_lines():
            if tag != FACT_TAG:
                continue
            rest = body.lines[index][match.end() :].lstrip()
            if not self.fact_has_evidence(rest):
                self.add(
                    "NOTE-FACT-EVIDENCE",
                    note.path,
                    "[FACT] に根拠の種類（実測:、コード:、出典:）と参照がない",
                    body.line_number(index),
                )

    # 02 §10.3

    def _report_size(self, code: str, path: str, chars: int, lines: int, guideline_kind: str) -> None:
        guideline = self.config.size(guideline_kind)
        if exceeds_size_guideline(chars, lines, guideline.chars, guideline.lines):
            self.add(code, path, f"書き方の目安（{guideline.chars}字か{guideline.lines}行）を超えている（{chars}字、{lines}行）")

    def _size(self, code: str, path: str, text: str, guideline_kind: str) -> None:
        chars, lines = count_size(text)
        self._report_size(code, path, chars, lines, guideline_kind)

    def note_size(self, note: NoteFile) -> None:
        assert note.document is not None
        self._size("NOTE-SIZE", note.path, note.document.text, "note")

    def core_sizes(self) -> None:
        assert self.core_documents is not None
        for document in self.core_documents:
            if document.directory == DECISIONS:
                self._size("ADR-SIZE", document.path, document.document.text, "adr")
            elif document.directory == TASKS:
                chars, lines = count_task_body_size(document.document.text)
                self._report_size("TASK-SIZE", document.path, chars, lines, "task")

    # 02 §9.1

    def _directory_parts(self, path: str) -> tuple[str, ...]:
        return tuple(path.split("/")[:-1])

    def broken_links(self, note: NoteFile) -> None:
        add_broken_links(self.schemas, self.root, self.collector, note.path, self.body(note), self.suggester)

    # 02 §9.2

    def _incoming_link_sources(self) -> dict[str, set[str]]:
        """本文のリンク（画像でないもの）の位置 → リンクを持つ文書のパス。"""
        if self._incoming is not None:
            return self._incoming
        incoming: dict[str, set[str]] = {}
        sources: list[tuple[str, Body]] = [(note.path, self.body(note)) for note in self.readable]
        assert self.core_documents is not None
        sources += [(document.path, document.document.body(self.schemas)) for document in self.core_documents]
        sources += [(document.path, document.body(self.schemas)) for document in self.plans.documents if document.readable]
        for source, body in sources:
            directory = self._directory_parts(source)
            for link in body.links():
                if link.image:
                    continue
                resolution = links.resolve(self.schemas, directory, link.target)
                if resolution.kind == links.POSITION:
                    incoming.setdefault(resolution.path, set()).add(source)
        self._incoming = incoming
        return incoming

    def orphan(self, note: NoteFile) -> None:
        if any(note.relation(name) for name in RELATION_NAMES):
            return
        for other in self.usable:
            if other.path != note.path and (note.id in other.relation("follows") or note.id in other.relation("related")):
                return
        for document in self.plans.documents:
            if document.usable and note.id in document.relation("related"):
                return
        if self.distilled.get(note.id):
            return
        own_attachments = f"{NOTES_PARTS[0]}/{NOTES_PARTS[1]}/{note.id}"
        directory = self._directory_parts(note.path)
        for link in self.body(note).links():
            if link.image:
                continue
            resolution = links.resolve(self.schemas, directory, link.target)
            if resolution.kind != links.POSITION or not links.position_exists(self.root, resolution.parts):
                continue
            position = resolution.path
            if position == note.path or position == own_attachments or position.startswith(own_attachments + "/"):
                continue
            return
        if any(source != note.path for source in self._incoming_link_sources().get(note.path, ())):
            return
        self.add("DOC-ORPHAN", note.path, "関係もリンクも出入りがない note である")

    # 02 §7

    def _walk_attachment(self, directory: Path, relative: str, entries: list[tuple[str, str, int | None]]) -> None:
        """添付のディレクトリの中を、名前の順に再帰的に調べる。（.spec/notes/ からの相対パス、種類、大きさ）。"""
        for child in list_directory(directory):
            child_relative = f"{relative}/{child.name}"
            if child.is_link:
                entries.append((child_relative, "symlink", None))
            elif child.is_directory:
                self._walk_attachment(child.path, child_relative, entries)
            elif child.is_file:
                entries.append((child_relative, "file", child.info.st_size))
            else:
                entries.append((child_relative, "other", None))

    def attachments(self) -> None:
        notes_prefix = "/".join(NOTES_PARTS)
        for attachment in self.scan.attachments:
            orphan = attachment.id not in self.note_ids
            if orphan:
                self.add("NOTE-ATTACH-ORPHAN", attachment.path, f"添付のディレクトリに対応する note（{attachment.id}）がない")
            entries: list[tuple[str, str, int | None]] = []
            self._walk_attachment(self.root / ".spec" / "notes" / attachment.name, attachment.name, entries)
            total = 0
            regular: list[str] = []
            for name, kind, size in entries:
                path = f"{notes_prefix}/{name}"
                if kind != "file":
                    self.add("NOTE-ATTACH-TYPE", path, "添付に置けない種類のエントリ（シンボリックリンクか通常のファイルでない）")
                    continue
                assert size is not None
                regular.append(name)
                total += size
                if PurePosixPath(name).suffix not in self.schemas.attachment_extensions:
                    self.add("NOTE-ATTACH-TYPE", path, "添付に置けない拡張子のファイル")
                if size > self.schemas.attachment_file_max_bytes:
                    self.add("NOTE-ATTACH-LIMIT", path, f"添付のファイルが上限の {self.schemas.attachment_file_max_bytes} バイトを超えている")
            if total > self.schemas.attachment_total_max_bytes:
                self.add(
                    "NOTE-ATTACH-LIMIT",
                    attachment.path,
                    f"添付のファイルの合計が上限の {self.schemas.attachment_total_max_bytes} バイトを超えている",
                )
            if orphan:
                continue
            bodies = [note.document.body_text for note in self.notes_by_id.get(attachment.id, []) if note.document is not None]
            if not bodies:
                continue
            for name in regular:
                if not any(name in body for body in bodies):
                    self.add("NOTE-ATTACH-UNUSED", f"{notes_prefix}/{name}", f"本文から参照されない添付（{name}）")

    # 02 §10

    def _base_accepted_ids(self) -> set[str]:
        assert self.snapshot is not None
        accepted: set[str] = set()
        for data in self.snapshot.decisions.values():
            document = read_core_text(data)
            if document is None:
                continue
            identifier = document.frontmatter.get("id")
            if isinstance(identifier, str) and document.frontmatter.get("status") == ACCEPTED_STATUS:
                accepted.add(identifier)
        return accepted

    def adr_rules(self) -> None:
        for adr in self.decisions:
            if DERIVED_FROM in adr.frontmatter and adr.path not in self.derived_valid:
                self.add("ADR-DERIVED-FROM-INVALID", adr.path, "x-derived-from が note の ID の重複のない配列でない")
            for note_id in self.derived_valid.get(adr.path, []):
                if note_id not in self.note_ids:
                    self.add("NOTE-REF-MISSING", adr.path, f"x-derived-from の参照先の note {note_id} がない")
        if self.snapshot is None:
            return
        base_accepted = self._base_accepted_ids()
        for adr in self.decisions:
            if adr.status != ACCEPTED_STATUS or (adr.id is not None and adr.id in base_accepted):
                continue
            body = adr.document.body(self.schemas)
            tags = {tag for _, tag, _ in body.tag_lines()}
            missing = [tag for tag in self.schemas.adr_accept_required_tags if tag not in tags]
            if missing:
                self.add("ADR-ACCEPT-TAGS", adr.path, "承認する ADR にタグの行がない: " + "、".join(f"[{tag}]" for tag in missing))
            if adr.path not in self.derived_valid:
                continue
            sources = [
                note
                for note_id in self.derived_valid[adr.path]
                for note in self.notes_by_id.get(note_id, [])
                if note.usable
            ]
            if any(note.frontmatter["status"] == OPEN_STATUS for note in sources):
                self.add("ADR-ACCEPT-NOTE-OPEN", adr.path, "x-derived-from の note に open のものがある")
            if (
                any(note.frontmatter["kind"] in self.schemas.adr_accept_rejected_note_kinds for note in sources)
                and self.schemas.adr_accept_rejected_tag not in tags
            ):
                self.add(
                    "ADR-ACCEPT-REJECTED",
                    adr.path,
                    f"比較か構成の note から蒸留した ADR に [{self.schemas.adr_accept_rejected_tag}] のタグの行がない",
                )
