"""スキーマの読み込みと、スキーマから読む規則の定数（spec/README、ADR-091 の Decision 1）。

規則の定数（語彙、遷移、必須の節、字句の正規表現、添付の種類と上限、診断コードと重大度、設定の既定の値と上限）は
ここでスキーマから読み、ほかのモジュールに別に持たない。
"""

from __future__ import annotations

import json
import re
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

import jsonschema
from referencing import Registry, Resource

# 目標の時期の形の名前のうち、期間の意味を実装しているもの（spec/06_ms.md §3。timepoint._months）
KNOWN_TARGET_FORMS = frozenset({"day", "month", "quarter", "half", "year"})

NOTE_SCHEMA = "note-frontmatter.schema.json"
CONFIG_SCHEMA = "config.schema.json"
LINT_SCHEMA = "lint-result.schema.json"
REPORT_SCHEMA = "report-stale.schema.json"
JOURNAL_SCHEMA = "journal-entry.schema.json"
MS_SCHEMA = "ms-frontmatter.schema.json"
PLAN_SCHEMA = "plan-frontmatter.schema.json"
TASK_EXTENSION_SCHEMA = "task-extension.schema.json"
OVERDUE_SCHEMA = "report-overdue.schema.json"
PLAN_STATUS_SCHEMA = "plan-status.schema.json"
WRITE_SCHEMA = "write-result.schema.json"
PLAN_PASS_SCHEMA = "plan-pass-result.schema.json"
LINKS_SCHEMA = "links-result.schema.json"
GRAPH_SCHEMA = "graph-result.schema.json"
GLOSSARY_SCHEMA = "glossary.schema.json"
DOC_CONFIG_SCHEMA = "doc-config.schema.json"
DOC_MANIFEST_SCHEMA = "doc-manifest.schema.json"
DOC_BUILD_RESULT_SCHEMA = "doc-build-result.schema.json"
SCOPE_SCHEMA = "scope-result.schema.json"
TASK_DONE_SCHEMA = "task-done-result.schema.json"
IDS_SCHEMA = "ids-result.schema.json"
SCHEMA_FILES = (
    NOTE_SCHEMA,
    CONFIG_SCHEMA,
    LINT_SCHEMA,
    REPORT_SCHEMA,
    JOURNAL_SCHEMA,
    MS_SCHEMA,
    PLAN_SCHEMA,
    TASK_EXTENSION_SCHEMA,
    OVERDUE_SCHEMA,
    PLAN_STATUS_SCHEMA,
    WRITE_SCHEMA,
    PLAN_PASS_SCHEMA,
    LINKS_SCHEMA,
    GRAPH_SCHEMA,
    GLOSSARY_SCHEMA,
    DOC_CONFIG_SCHEMA,
    DOC_MANIFEST_SCHEMA,
    DOC_BUILD_RESULT_SCHEMA,
    SCOPE_SCHEMA,
    TASK_DONE_SCHEMA,
    IDS_SCHEMA,
)
QUALITY_PACKAGE_DIR = "quality_schemas"


def default_schema_dir() -> Traversable:
    """スキーマのディレクトリを返す。

    wheel ではビルドの設定で同梱した `bitz_sdd/schemas/` を読む。開発の実行（`uv run --project plugins/bitz-sdd`）の
    編集可能な導入ではパッケージの中に同梱されないので、`plugins/bitz-sdd/schemas/`（同じ実体）を読む。
    """
    packaged = resources.files("bitz_sdd").joinpath("schemas")
    if packaged.joinpath(NOTE_SCHEMA).is_file():
        return packaged
    source = Path(__file__).resolve().parents[2] / "schemas"
    if (source / NOTE_SCHEMA).is_file():
        return source
    raise FileNotFoundError("bitz-sdd のスキーマが見つからない（bitz_sdd/schemas/ も plugins/bitz-sdd/schemas/ もない）")


def default_quality_schema_dir(first_file: str) -> Traversable:
    """記録の形の正本（`bitz-quality` のスキーマ）のディレクトリを返す（08_plan_status §3。写しをリポジトリに持たない）。

    配布物ではビルドのフック（hatch_build.py）が同梱した `bitz_sdd/quality_schemas/` を、開発の実行では
    `plugins/bitz-quality/schemas/` を読む。
    """
    packaged = resources.files("bitz_sdd").joinpath(QUALITY_PACKAGE_DIR)
    if packaged.joinpath(first_file).is_file():
        return packaged
    source = Path(__file__).resolve().parents[3] / "bitz-quality" / "schemas"
    if (source / first_file).is_file():
        return source
    raise FileNotFoundError(
        "bitz-quality のスキーマが見つからない（bitz_sdd/quality_schemas/ も plugins/bitz-quality/schemas/ もない）"
    )


def _read_json(directory: Traversable | Path, name: str) -> dict[str, Any]:
    return json.loads(directory.joinpath(name).read_text(encoding="utf-8"))


def _defaults(schema: dict[str, Any]) -> dict[str, Any]:
    """スキーマの properties の default を、入れ子のまま集める。"""
    result: dict[str, Any] = {}
    for key, sub in schema.get("properties", {}).items():
        if not isinstance(sub, dict):
            continue
        if "default" in sub:
            result[key] = sub["default"]
        else:
            nested = _defaults(sub)
            if nested:
                result[key] = nested
    return result


def _unanchored(pattern: str) -> str:
    """`^...$` の形の字句の正規表現から、先頭の `^` と末尾の `$` を除く（文字列の先頭からの一致に使う）。"""
    if pattern.startswith("^"):
        pattern = pattern[1:]
    if pattern.endswith("$") and not pattern.endswith("\\$"):
        pattern = pattern[:-1]
    return pattern


def _task_done_status(plan_schema: dict[str, Any]) -> str:
    """完了した TASK の状態。PLAN のスキーマの、通過の条件 `tasks` の1語の形（`tasks: done`）の値を使う。"""
    for form in plan_schema["properties"]["phases"]["items"]["properties"]["exit"]["items"]["oneOf"]:
        tasks = form["properties"].get("tasks")
        if tasks is not None:
            return next(option["const"] for option in tasks["oneOf"] if "const" in option)
    raise ValueError("plan-frontmatter.schema.json に、通過の条件 tasks の形がない")


class Schemas:
    """拡張のスキーマと、記録の形の `bitz-quality` のスキーマと、そこから読んだ規則の定数。"""

    def __init__(self, documents: dict[str, dict[str, Any]], quality_documents: dict[str, dict[str, Any]]):
        self.documents = documents
        self.note = documents[NOTE_SCHEMA]
        self.config = documents[CONFIG_SCHEMA]
        self.lint = documents[LINT_SCHEMA]
        self.report = documents[REPORT_SCHEMA]
        self.journal = documents[JOURNAL_SCHEMA]
        self.ms = documents[MS_SCHEMA]
        self.plan = documents[PLAN_SCHEMA]
        self.task_extension = documents[TASK_EXTENSION_SCHEMA]
        self.overdue = documents[OVERDUE_SCHEMA]
        self.plan_status = documents[PLAN_STATUS_SCHEMA]
        self.write_result = documents[WRITE_SCHEMA]
        self.plan_pass = documents[PLAN_PASS_SCHEMA]
        self.links_result = documents[LINKS_SCHEMA]
        self.graph_result = documents[GRAPH_SCHEMA]
        self.glossary = documents[GLOSSARY_SCHEMA]
        self.doc_config = documents[DOC_CONFIG_SCHEMA]
        self.doc_manifest = documents[DOC_MANIFEST_SCHEMA]
        self.doc_build_result = documents[DOC_BUILD_RESULT_SCHEMA]
        self.scope_result = documents[SCOPE_SCHEMA]
        self.task_done_result = documents[TASK_DONE_SCHEMA]
        self.ids_result = documents[IDS_SCHEMA]
        registry = Registry().with_resources(
            [(name, Resource.from_contents(document)) for name, document in documents.items()]
        )
        validator = jsonschema.Draft202012Validator
        self.note_validator = validator(self.note, registry=registry)
        self.note_id_array_validator = validator({"$ref": f"{NOTE_SCHEMA}#/$defs/noteIdArray"}, registry=registry)
        self.config_validator = validator(self.config, registry=registry)
        self.lint_validator = validator(self.lint, registry=registry)
        self.report_validator = validator(self.report, registry=registry)
        self.journal_entry_validator = validator(self.journal, registry=registry)
        self.ms_validator = validator(self.ms, registry=registry)
        self.plan_validator = validator(self.plan, registry=registry)
        self.task_extension_validator = validator(self.task_extension, registry=registry)
        self.overdue_validator = validator(self.overdue, registry=registry)
        self.plan_status_validator = validator(self.plan_status, registry=registry)
        self.plan_next_validator = validator({"$ref": f"{PLAN_STATUS_SCHEMA}#/$defs/planNext"}, registry=registry)
        self.write_result_validator = validator(self.write_result, registry=registry)
        self.plan_pass_validator = validator(self.plan_pass, registry=registry)
        self.links_result_validator = validator(self.links_result, registry=registry)
        self.graph_result_validator = validator(self.graph_result, registry=registry)
        self.glossary_validator = validator(self.glossary, registry=registry)
        self.doc_config_validator = validator(self.doc_config, registry=registry)
        self.doc_relative_path_validator = validator({"$ref": f"{DOC_CONFIG_SCHEMA}#/$defs/relativePath"}, registry=registry)
        self.doc_manifest_validator = validator(self.doc_manifest, registry=registry)
        self.doc_build_result_validator = validator(self.doc_build_result, registry=registry)
        self.scope_result_validator = validator(self.scope_result, registry=registry)
        self.task_done_result_validator = validator(self.task_done_result, registry=registry)
        self.ids_result_validator = validator(self.ids_result, registry=registry)
        self.x_plan_validator = validator({"$ref": f"{TASK_EXTENSION_SCHEMA}#/properties/x-plan"}, registry=registry)
        self.plan_title_validator = validator({"$ref": f"{PLAN_SCHEMA}#/properties/title"}, registry=registry)
        self.phase_title_validator = validator(
            {"$ref": f"{PLAN_SCHEMA}#/properties/phases/items/properties/title"}, registry=registry
        )

        rules = self.note["$defs"]["rules"]["const"]
        self.rules = rules
        self.note_statuses: list[str] = list(self.note["properties"]["status"]["enum"])
        self.note_kinds: list[str] = list(self.note["properties"]["kind"]["enum"])
        self.note_id_re = re.compile(self.note["$defs"]["noteId"]["pattern"])
        self.core_id_re = re.compile(self.note["$defs"]["coreId"]["pattern"])

        self.note_file_re = re.compile(rules["noteFilePattern"])
        self.attachment_dir_re = re.compile(rules["attachmentDirPattern"])
        # note の ID は、ファイル名の先頭の、添付のディレクトリの名前の形に合う部分（数字の並び全体）とする（02 §2）
        self.note_id_prefix_re = re.compile(_unanchored(rules["attachmentDirPattern"]))
        self.document_max_bytes: int = rules["documentMaxBytes"]
        self.frontmatter_max_bytes: int = rules["frontmatterMaxBytes"]
        self.blank_line_re = re.compile(rules["blankLinePattern"])
        self.fence_re = re.compile(rules["fencePattern"])
        self.fence_close_template: str = rules["fenceClosePattern"]
        self.heading_re = re.compile(rules["headingPattern"])
        self.tag_line_re = re.compile(rules["tagLinePattern"])
        self.link_re = re.compile(rules["linkPattern"])
        self.link_skip_scheme_re = re.compile(rules["linkSkipSchemePattern"])
        self.transitions: dict[str, list[str]] = rules["transitions"]
        self.required_sections: dict[str, Any] = rules["requiredSections"]
        fact = rules["factEvidence"]
        self.fact_kind_re = re.compile(fact["kindPattern"])
        self.fact_kinds: dict[str, dict[str, Any]] = {}
        for kind, spec in fact["kinds"].items():
            compiled: dict[str, Any] = {"patterns": [re.compile(p) for p in spec.get("patterns", [])]}
            token = spec.get("pathToken")
            if token is not None:
                compiled["pathToken"] = {
                    "separator": re.compile(token["separator"]),
                    "mustContain": token["mustContain"],
                    "mustNotContain": token["mustNotContain"],
                }
            self.fact_kinds[kind] = compiled
        attachments = rules["attachments"]
        self.attachment_extensions: list[str] = list(attachments["extensions"])
        self.attachment_file_max_bytes: int = attachments["fileMaxBytes"]
        self.attachment_total_max_bytes: int = attachments["totalMaxBytes"]
        self.adr_terminal_statuses: list[str] = list(rules["adrTerminalStatuses"])
        accept = rules["adrAcceptTags"]
        self.adr_accept_required_tags: list[str] = list(accept["required"])
        self.adr_accept_rejected_tag: str = accept["rejected"]
        self.adr_accept_rejected_note_kinds: list[str] = list(accept["rejectedNoteKinds"])
        self.spike_root: str = rules["spikeRoot"]
        self.spike_concluded_statuses: list[str] = list(rules["spikeConcludedStatuses"])

        journal = self.journal["$defs"]["rules"]["const"]
        self.journal_rules = journal
        self.journal_dir: str = journal["journalDir"]
        self.journal_file_re = re.compile(journal["filePattern"])
        self.journal_h1_suffix: str = journal["h1Suffix"]
        self.journal_timestamp_re = re.compile(journal["timestampPattern"])
        self.journal_timestamp_ranges: dict[str, list[int]] = journal["timestampRanges"]
        self.journal_item_re = re.compile(journal["itemLinePattern"])
        self.journal_status_item: str = journal["statusItem"]
        self.journal_summary_item: str = journal["summaryItem"]
        self.journal_stop_reason_item: str = journal["stopReasonItem"]
        self.journal_correction_reason_item: str = journal["correctionReasonItem"]
        self.journal_correction_status: str = journal["correctionStatus"]
        self.journal_closed_allowed_statuses: list[str] = list(journal["closedAllowedStatuses"])
        self.closed_task_statuses: list[str] = list(journal["closedTaskStatuses"])
        self.open_task_status: str = journal["openTaskStatus"]
        self.journal_max_bytes: int = journal["documentMaxBytes"]

        ms = self.ms["$defs"]["rules"]["const"]
        self.ms_rules = ms
        self.ms_file_re = re.compile(ms["filePattern"])
        self.ms_id_re = re.compile(self.ms["properties"]["id"]["pattern"])
        self.ms_id_prefix_re = re.compile(_unanchored(self.ms["properties"]["id"]["pattern"]))
        self.ms_statuses: list[str] = list(self.ms["properties"]["status"]["enum"])
        self.ms_transitions: dict[str, list[str]] = ms["transitions"]
        self.ms_overdue_statuses: list[str] = list(ms["overdueStatuses"])
        self.ms_done_status: str = ms["doneStatus"]
        unknown_forms = sorted(set(ms["targetForms"]) - KNOWN_TARGET_FORMS)
        if unknown_forms:
            # 形の名前ごとの期間の意味はコードが持つ（timepoint._months）ので、知らない形を黙って月として扱わない
            raise ValueError(f"ms-frontmatter.schema.json の targetForms に、期間の意味を知らない形があります: {unknown_forms}")
        self.ms_target_forms: dict[str, re.Pattern[str]] = {name: re.compile(p) for name, p in ms["targetForms"].items()}
        self.ms_year_range: list[int] = list(ms["yearRange"])

        plan = self.plan["$defs"]["rules"]["const"]
        self.plan_rules = plan
        self.plans_dir: str = plan["plansDir"]
        self.plan_file_re = re.compile(plan["filePattern"])
        self.plan_id_re = re.compile(self.plan["properties"]["id"]["pattern"])
        self.plan_id_prefix_re = re.compile(_unanchored(self.plan["properties"]["id"]["pattern"]))
        self.plan_statuses: list[str] = list(self.plan["properties"]["status"]["enum"])
        self.plan_transitions: dict[str, list[str]] = plan["transitions"]
        self.plan_done_status: str = plan["doneStatus"]
        self.plan_cancelled_status: str = plan["cancelledStatus"]
        self.plan_year_range: list[int] = list(plan["yearRange"])
        phase = self.plan["properties"]["phases"]["items"]["properties"]
        self.phase_id_re = re.compile(phase["id"]["pattern"])
        self.plan_passed_at_re = re.compile(phase["passed"]["properties"]["at"]["pattern"])

        task = self.task_extension["$defs"]["rules"]["const"]
        self.task_extension_rules = task
        self.band_order: list[str] = list(task["bandOrder"])
        self.downgrade_keys: list[str] = list(task["downgradeKeys"])
        self.task_id_re = re.compile(task["taskIdPattern"])

        status = self.plan_status["$defs"]["rules"]["const"]
        self.plan_status_rules = status
        self.record_root: str = status["recordRoot"]
        self.verify_record_parts = (*self.record_root.split("/"), status["sddRecordDir"])
        self.quality_record_parts = (*self.record_root.split("/"), status["qualityRecordDir"])
        self.verify_record_dir: str = status["verifyRecordDir"]
        self.verify_record_re = re.compile(status["verifyRecordPattern"])
        self.quality_plan_file: str = status["qualityPlanFile"]
        self.quality_review_file: str = status["qualityReviewFile"]
        self.record_max_bytes: int = status["recordMaxBytes"]
        self.record_passing_statuses: list[str] = list(status["passingStatuses"])
        self.result_precedence: list[str] = list(status["resultPrecedence"])
        self.human_review_decisions: list[str] = list(status["humanReviewDecisions"])
        self.required_evidence_priority: str = status["requiredEvidencePriority"]
        self.independent_bands: list[str] = list(status["independentBands"])
        self.verify_bands: list[str] = list(status["verifyBands"])
        self.default_protected_paths: list[str] = list(status["defaultProtectedPaths"])
        self.extension_config_re = re.compile(status["extensionConfigPattern"])
        self.approved_spec_status: str = status["approvedSpecStatus"]
        self.regression_plan_statuses: list[str] = list(status["regressionPlanStatuses"])
        self.check_changed_plan_statuses: list[str] = list(status["checkChangedPlanStatuses"])
        self.check_changed_base_plan_statuses: list[str] = list(status["checkChangedBasePlanStatuses"])
        self.excluded_change_prefixes: list[str] = list(status["excludedChangePrefixes"])
        self.verify_operation: str = status["verifyOperation"]
        self.verify_role: str = status["verifyRole"]
        self.next_tasks_plan_statuses: list[str] = list(status["nextTasksPlanStatuses"])
        self.ready_planning_statuses: list[str] = list(status["readyPlanningStatuses"])
        self.journal_statuses: list[str] = list(self.journal["properties"][self.journal_status_item]["enum"])
        self.task_done_status: str = _task_done_status(self.plan)
        self.cancelled_task_statuses: list[str] = [s for s in self.closed_task_statuses if s != self.task_done_status]

        write = self.write_result["$defs"]["rules"]["const"]
        self.write_rules = write
        self.timeout_re = re.compile(write["timeoutPattern"])
        self.timeout_max: int = write["timeoutMax"]
        self.record_source: str = write["recordSource"]
        self.record_role: str = write["recordRole"]
        self.record_role_reason: str = write["recordRoleReason"]
        self.record_core_name: str = write["recordCoreName"]
        self.record_cwd: str = write["recordCwd"]
        self.recordable_results: dict[str, int] = dict(write["recordableResults"])
        self.record_commit_re = re.compile(self.write_result["$defs"]["recordVerify"]["properties"]["commit"]["pattern"])
        self.journal_options: list[tuple[str, str]] = [(option, item) for option, item in write["journalOptions"]]
        self.new_plan_status: str = write["planStatus"]
        self.single_phase_title: str = write["singlePhaseTitle"]
        self.plan_number_digits: int = write["planNumberDigits"]
        self.new_plan_exit: list[dict[str, Any]] = list(write["planExit"])

        passing = self.plan_pass["$defs"]["rules"]["const"]
        self.plan_pass_rules = passing
        self.pass_commit_re = re.compile(passing["commitPattern"])
        self.confirm_re = re.compile(passing["confirmPattern"])
        self.passable_plan_statuses: list[str] = list(passing["passablePlanStatuses"])
        self.note_path_limit: int = passing["notePathLimit"]
        self.confirmation_kinds: list[str] = list(passing["confirmationKinds"])
        self.confirm_decisions: list[str] = list(passing["confirmDecisions"])
        self.conditional_decision: str = passing["conditionalDecision"]

        connection = self.links_result["$defs"]["rules"]["const"]
        self.links_rules = connection
        self.document_id_re = re.compile(connection["idPattern"])
        self.depth_re = re.compile(connection["depthPattern"])
        self.default_depth: int = connection["defaultDepth"]
        self.mention_re = re.compile(connection["mentionPattern"])
        self.link_target_id_re = re.compile(connection["linkTargetIdPattern"])
        self.kind_by_prefix: dict[str, str] = dict(connection["kindByPrefix"])
        self.core_relations: list[str] = list(connection["coreRelations"])
        self.note_relations: list[str] = list(connection["noteRelations"])
        self.milestone_relations: list[str] = list(connection["milestoneRelations"])
        self.plan_relations: list[str] = list(connection["planRelations"])
        self.derived_from_relation: str = connection["derivedFromRelation"]
        self.plan_relation: str = connection["planRelation"]
        self.exit_relation: str = connection["exitRelation"]
        self.journal_relation: str = connection["journalRelation"]
        self.graph_excluded_relations: list[str] = list(connection["graphExcludedRelations"])
        self.mermaid_escaped: str = connection["mermaidEscaped"]
        self.missing_label: str = connection["missingLabel"]
        self.duplicate_label: str = connection["duplicateLabel"]
        self.suggestion_encoded: str = connection["suggestionEncoded"]
        self.mermaid_replaced_separators: str = connection["mermaidReplacedSeparators"]
        index = connection["coreIndex"]
        self.core_index_operation: str = index["operation"]
        self.core_index_schema_version: str = index["schemaVersion"]
        self.core_index_scope: str = index["scope"]
        self.core_index_passing_statuses: list[str] = list(index["passingStatuses"])

        glossary = self.glossary["$defs"]["rules"]["const"]
        self.glossary_rules = glossary
        self.glossary_dir: str = glossary["glossaryDir"]
        self.glossary_file_re = re.compile(glossary["glossaryFilePattern"])
        self.glossary_max_bytes: int = glossary["maxBytes"]
        self.glossary_quote_line_re = re.compile(glossary["quoteLinePattern"])
        self.glossary_defined_by_paren_re = re.compile(glossary["definedByParenPattern"])
        self.glossary_defined_by_excluded_statuses: list[str] = list(glossary["definedByExcludedStatuses"])
        self.glossary_defined_by_active_successor_status: dict[str, str] = dict(glossary["definedByActiveSuccessorStatus"])
        self.glossary_forbid_excluded_statuses: list[str] = list(glossary["forbidExcludedStatuses"])

        doc = self.doc_config["$defs"]["rules"]["const"]
        self.doc_rules = doc
        self.doc_config_path: str = doc["configPath"]
        self.doc_config_max_bytes: int = doc["configMaxBytes"]
        self.doc_default_output_dir: str = doc["defaultOutputDir"]
        self.doc_default_title: str = doc["defaultTitle"]
        self.doc_manifest_file_name: str = doc["manifestFileName"]
        self.doc_generated_marker: str = doc["generatedMarker"]
        self.doc_unclassified_chapter_id: str = doc["unclassifiedChapterId"]
        self.doc_unclassified_chapter_title: str = doc["unclassifiedChapterTitle"]
        self.doc_forbidden_output_prefixes: list[str] = list(doc["forbiddenOutputPrefixes"])
        self.doc_active_book_statuses: dict[str, str] = dict(doc["activeBookStatuses"])
        self.doc_archive_statuses: list[str] = list(doc["archiveStatuses"])
        self.doc_review_pending_statuses: list[str] = list(doc["reviewPendingStatuses"])
        self.doc_summary_heading_priority: list[str] = list(doc["summaryHeadingPriority"])
        self.doc_activation_labels: dict[str, str] = dict(doc["activationLabels"])
        self.doc_modality_labels: dict[str, str] = dict(doc["modalityLabels"])
        self.doc_operation_labels: dict[str, str] = dict(doc["operationLabels"])
        self.doc_ears_section_names: list[str] = list(doc["earsSectionNames"])
        self.doc_workspace_id_re = re.compile(doc["workspaceIdPattern"])
        self.doc_all_workspaces_scope: str = doc["allWorkspacesScope"]
        self.doc_multi_max_members_default: int = doc["multiMaxMembersDefault"]
        self.doc_multi_max_members_limit: int = doc["multiMaxMembersLimit"]
        self.doc_multi_max_exclude_count: int = doc["multiMaxExcludeCount"]
        doc_build_statuses = self.task_done_result["properties"]["docBuild"]["anyOf"][1]["properties"]["status"]["enum"]
        self.doc_build_planned_status: str = next(s for s in doc_build_statuses if s == "planned")

        ids = self.ids_result["$defs"]["rules"]["const"]
        self.ids_rules = ids
        self.ids_kinds: dict[str, dict[str, Any]] = dict(ids["kinds"])
        self.ids_file_name_re = re.compile(ids["fileNamePattern"])
        self.ids_minimum_digits: int = ids["minimumDigits"]
        self.ids_count_re = re.compile(ids["countPattern"])
        self.ids_default_count: int = ids["defaultCount"]
        self.ids_text_place_limit: int = ids["textPlaceLimit"]
        self.ids_base_commit_re = re.compile(self.ids_result["$defs"]["idsCheck"]["properties"]["base"]["items"]["pattern"])

        # 記録の形の検証は、bitz-quality のスキーマだけの登録簿で行う（参照は `$id` の名前による）
        quality_registry = Registry().with_resources(
            [(name, Resource.from_contents(document)) for name, document in quality_documents.items()]
        )
        names = status["qualitySchemas"]
        self.observation_validator = validator(quality_documents[names["observation"]], registry=quality_registry)
        self.quality_plan_validator = validator(quality_documents[names["plan"]], registry=quality_registry)
        self.quality_review_validator = validator(quality_documents[names["review"]], registry=quality_registry)

        self.severity_by_code: dict[str, str] = self.lint["$defs"]["severityByCode"]["const"]
        self.config_defaults: dict[str, Any] = _defaults(self.config)
        self.config_max_bytes: int = self.config["$defs"]["limits"]["const"]["maxBytes"]

        self._fence_close_cache: dict[tuple[str, int], re.Pattern[str]] = {}

    @classmethod
    def load(cls, directory: Traversable | Path | None = None, quality_directory: Traversable | Path | None = None) -> Schemas:
        base = default_schema_dir() if directory is None else directory
        documents = {name: _read_json(base, name) for name in SCHEMA_FILES}
        quality_names = sorted(documents[PLAN_STATUS_SCHEMA]["$defs"]["rules"]["const"]["qualitySchemas"].values())
        quality = default_quality_schema_dir(quality_names[0]) if quality_directory is None else quality_directory
        return cls(documents, {name: _read_json(quality, name) for name in quality_names})

    def fence_close_re(self, char: str, count: int) -> re.Pattern[str]:
        """フェンスを閉じる行の正規表現（fenceClosePattern の {c} を開いた文字に、{n} を開いた数に置き換える。02 §6.1）。"""
        key = (char, count)
        compiled = self._fence_close_cache.get(key)
        if compiled is None:
            pattern = self.fence_close_template.replace("{c}", re.escape(char)).replace("{n}", str(count))
            compiled = re.compile(pattern)
            self._fence_close_cache[key] = compiled
        return compiled

    def verify_record_directory(self, task_id: str) -> tuple[str, ...]:
        """TASK の verify の記録を置くディレクトリの位置（08_plan_status §3.1）。"""
        return (*self.verify_record_parts, task_id, self.verify_record_dir)

    def verify_record_name(self, commit: str) -> str:
        """verify の記録のファイル名。記録を探す正規表現の、コミットの ID の組を置き換えて作る。"""
        pattern = self.plan_status_rules["verifyRecordPattern"]
        name = re.sub(r"\([^()]*\)", commit, _unanchored(pattern), count=1).replace("\\", "")
        match = self.verify_record_re.fullmatch(name)
        if match is None or match.group(1) != commit:
            raise ValueError(f"plan-status.schema.json の verifyRecordPattern から、記録の名前を作れない: {pattern}")
        return name

    def severity(self, code: str) -> str:
        return self.severity_by_code[code]


_DEFAULT: Schemas | None = None


def default_schemas() -> Schemas:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = Schemas.load()
    return _DEFAULT
