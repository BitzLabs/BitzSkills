"""Core 1.1 文書索引。関係の検査やテストを実行せず、選択した文書の宣言を返す。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from . import activews, config, discovery, document, gitutil, index_inputs, indexdata, limits, messages, multiws
from .cliargs import ParsedArgs
from .errors import CliArgError
from .resultmodel import EXIT_CODE_BY_STATUS, sort_diagnostics, status_from_diagnostics
from .workspace import locate_workspace


@dataclass
class _Index:
    workspaces: list[dict] = field(default_factory=list)
    diagnostics: list[dict] = field(default_factory=list)
    documents: list[dict] = field(default_factory=list)
    size: int = 2

    def add_diagnostics(self, items: list[config.Diagnostic]) -> None:
        self.diagnostics.extend(item.to_dict() for item in items)

    def catalog(self, root: str, owner: str, bounds: limits.Limits, multi: bool) -> bool:
        try:
            index_inputs.watch_workspace(root, owner)
        except discovery.DiscoveryError as exc:
            self.add_diagnostics([exc.diagnostic(owner)])
            return False
        catalog = document.build_catalog(
            root, owner, limits=bounds, qualify_summary_ids=multi, declarations_only=True,
        )
        self.add_diagnostics(catalog.diagnostics)
        if catalog.stopped:
            return False
        index_inputs.verify_catalog(root, {os.path.join(root, entry.path) for entry in catalog.entries})
        valid = (entry for entry in catalog.entries if entry.counted and not entry.duplicate)
        for entry in sorted(valid, key=lambda entry: entry.doc_id):
            if "refs" in entry.frontmatter:
                self.add_diagnostics([config.Diagnostic(
                    "SPEC-RELATION-LEGACY-001", "error", "failed", messages.RELATION_LEGACY_REFS,
                    {"kind": "file", "workspaceId": owner, "path": entry.path, "key": "refs"},
                )])
            item = indexdata.document(entry, owner)
            self.size = indexdata.append_document(self.documents, item, self.size)
        return True

    def result(self, all_workspaces: bool) -> tuple[dict, int]:
        status = status_from_diagnostics(self.diagnostics)
        code = EXIT_CODE_BY_STATUS[status]
        return {
            "schemaVersion": "1.1",
            "operation": "index",
            "scope": "all-workspaces" if all_workspaces else "workspace",
            "status": status,
            "workspaces": self.workspaces,
            "diagnostics": sort_diagnostics(self.diagnostics),
            "documents": None if code else self.documents,
            "documentCount": None if code else len(self.documents),
        }, code


def _all(index: _Index, cwd: str, git: gitutil.GitInfo, env: dict[str, str]) -> None:
    pre = multiws.precheck(cwd, git, env, require_declaration=True)
    if pre.discovery_failed:
        raise CliArgError("index", "複合ワークスペースのルートワークスペースの設定を発見できません")
    if not pre.ok:
        index.add_diagnostics(pre.diagnostics)
        return
    owners = multiws.ordered_workspaces(pre)
    index.workspaces = [{"id": owner, "path": path} for owner, _, path in owners]
    bounds = limits.from_config(pre.root_config)
    for owner, root, _ in owners:
        outcome = config.read_config(os.path.join(root, config.CONFIG_PATH))
        index.add_diagnostics(outcome.diagnostics + outcome.warnings)
        if outcome.stop or not index.catalog(root, owner, bounds, True):
            return


def _single(index: _Index, requested: str | None, cwd: str, git: gitutil.GitInfo, env: dict[str, str]) -> None:
    loc = locate_workspace(cwd, git, env)
    selection = activews.select_active("index", [], requested, cwd, git, env, loc)
    if selection.stop:
        index.diagnostics.extend(selection.stop.diagnostics)
        return
    loc = selection.loc
    if loc.config_path is None:
        index.add_diagnostics([config.Diagnostic(
            "SPEC-WORKSPACE-MISSING-001", "error", "blocked", ".spec/bitz.yamlがありません",
            {"kind": "environment", "component": "workspace", "identifier": "."},
        )])
        return
    outcome = config.read_config(loc.config_path)
    activews.check_requested_workspace("index", requested, outcome)
    index.add_diagnostics(outcome.diagnostics + outcome.warnings)
    if outcome.stop:
        return
    assert outcome.workspace_id is not None and loc.root is not None
    index.workspaces.append({"id": outcome.workspace_id, "path": selection.rel_path})
    bounds = limits.from_config(selection.pre.root_config if selection.pre else outcome.config)
    index.catalog(loc.root, outcome.workspace_id, bounds, selection.multi_active)


def run(parsed: ParsedArgs, cwd: str, env: dict[str, str]) -> tuple[dict, int]:
    all_workspaces = "--all-workspaces" in parsed.flags
    git = gitutil.detect_git(cwd, env)
    index = _Index()
    with index_inputs.monitor() as inputs:
        try:
            try:
                if all_workspaces:
                    _all(index, cwd, git, env)
                else:
                    _single(index, parsed.single.get("--workspace"), cwd, git, env)
            except indexdata.IndexLimit:
                index.add_diagnostics([config.Diagnostic(
                    "SPEC-INDEX-LIMIT-001", "error", "failed", "文書索引の一覧が64 MiBを超えました",
                    {"kind": "invocation"},
                )])
            failure = inputs.verify()
            if failure:
                index.add_diagnostics([failure])
        except index_inputs.Changed:
            index.add_diagnostics([config.Diagnostic(
                "SPEC-INDEX-CHANGED-001", "error", "error", "索引の作成中に入力が変わりました",
                {"kind": "invocation"},
            )])
    return index.result(all_workspaces)
