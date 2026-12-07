"""spike の lint の規則（spec/05_spike.md §2）。"""

from __future__ import annotations

import os
import stat
from pathlib import Path

from bitz_sdd import links
from bitz_sdd.coredocs import CoreDocument
from bitz_sdd.diagnostics import Collector
from bitz_sdd.notes import NotesScan
from bitz_sdd.plans import PlansScan
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body

SPIKE_FIELD = "spike"
SPIKE_RETAINED_FIELD = "spike_retained"


class SpikeRules:
    def __init__(
        self,
        schemas: Schemas,
        root: Path,
        collector: Collector,
        notes: NotesScan,
        core_documents: list[CoreDocument] | None,
        plans: PlansScan | None = None,
    ):
        self.schemas = schemas
        self.root = root
        self.collector = collector
        self.notes = notes
        self.core_documents = core_documents
        self.plans = plans

    def run(self) -> None:
        usable = [note for note in self.notes.notes if note.usable]
        declared = {note.frontmatter[SPIKE_FIELD] for note in usable if isinstance(note.frontmatter.get(SPIKE_FIELD), str)}
        for path in self.spike_directories():
            if path not in declared:
                self.collector.add("SPIKE-NOTE", path, f"spike のディレクトリ {path} を spike に持つ note がない")
        for note in usable:
            frontmatter = note.frontmatter
            spike = frontmatter.get(SPIKE_FIELD)
            if (
                frontmatter.get("status") in self.schemas.spike_concluded_statuses
                and isinstance(spike, str)
                and SPIKE_RETAINED_FIELD not in frontmatter
                and links.position_exists(self.root, tuple(spike.split("/")))
            ):
                self.collector.add("SPIKE-LEFTOVER", note.path, f"結論の後に spike（{spike}）が残っている")
        self.references()

    def spike_directories(self) -> list[str]:
        """`sandbox/` の直下の、シンボリックリンクでないディレクトリ（05 §1）。"""
        root_name = self.schemas.spike_root
        directory = self.root / root_name
        try:
            if not stat.S_ISDIR(os.lstat(directory).st_mode):
                return []
            entries = sorted(os.scandir(directory), key=lambda entry: entry.name)
        except OSError:
            return []
        result: list[str] = []
        for entry in entries:
            try:
                if stat.S_ISDIR(entry.stat(follow_symlinks=False).st_mode):
                    result.append(f"{root_name}/{entry.name}")
            except OSError:
                continue
        return result

    def references(self) -> None:
        """SPIKE-REF: Core の文書（Core の文書を読めた場合だけ）と、読めた MS と PLAN の本文（05 §2）。"""
        sources: list[tuple[str, Body]] = []
        if self.core_documents is not None:
            sources += [(document.path, document.document.body(self.schemas)) for document in self.core_documents]
        if self.plans is not None:
            sources += [(document.path, document.body(self.schemas)) for document in self.plans.documents if document.readable]
        root_name = self.schemas.spike_root
        for path, body in sources:
            directory = tuple(path.split("/")[:-1])
            for link in body.links():
                resolution = links.resolve(self.schemas, directory, link.target)
                if resolution.kind != links.POSITION:
                    continue
                position = resolution.path
                if position == root_name or position.startswith(root_name + "/"):
                    self.collector.add("SPIKE-REF", path, f"規範の文書が sandbox の中（{position}）を参照している", link.line_number)
