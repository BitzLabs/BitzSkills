"""基準版（spec/01_共通契約.md §9）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from bitz_sdd import gittree, gitutil
from bitz_sdd.config import CONFIG_RELATIVE
from bitz_sdd.schemas import Schemas

NOTES_PREFIX = ".spec/notes/"
CORE_PREFIXES = {
    "requirements": ".spec/requirements/",
    "technical": ".spec/technical/",
    "decisions": ".spec/decisions/",
    "tasks": ".spec/tasks/",
}


@dataclass
class BaseSnapshot:
    """基準版の、検査に使うファイルの内容。"""

    notes: dict[str, bytes] = field(default_factory=dict)  # `.spec/notes/` の直下の note のファイル名 → 内容
    requirements: dict[str, bytes] = field(default_factory=dict)  # ここから4つは、ワークスペースのルートからの相対パス → 内容
    technical: dict[str, bytes] = field(default_factory=dict)
    decisions: dict[str, bytes] = field(default_factory=dict)
    tasks: dict[str, bytes] = field(default_factory=dict)
    journals: dict[str, bytes] = field(default_factory=dict)  # `.spec/journal/` の直下の JOURNAL のファイル名 → 内容
    plans: dict[str, bytes] = field(default_factory=dict)  # `.spec/plans/` の直下の MS と PLAN のファイル名 → 内容
    glossary: dict[str, bytes] = field(default_factory=dict)  # `.spec/glossary/` の直下の用語集ファイル名 → 内容
    config: bytes | None = None  # 拡張の設定の内容。ファイルがなければ None
    commit: str | None = None  # 基準版のコミット。空として扱う場合は None

    def core_contents(self) -> dict[str, bytes]:
        """Core の文書（パス → 内容）。"""
        return {**self.requirements, **self.technical, **self.decisions, **self.tasks}


class BaseUnavailable(Exception):
    """基準版を解決できないか、内容を取り出せない。空の基準版とは区別する。"""


class RepositoryAbsent(BaseUnavailable):
    """Git のリポジトリがないか、Git を起動できない。"""


class RevisionUnresolved(BaseUnavailable):
    """リビジョンをコミットに解決できない。"""


def resolve_base(root: Path, revision: str) -> str:
    """指定した基準版のコミットの ID。リポジトリがないか、Git を起動できないか、リビジョンをコミットに解決できなければ BaseUnavailable。"""
    try:
        gitutil.require_repository(root)
    except gitutil.GitAbsent as error:
        raise RepositoryAbsent("ワークスペースが Git のリポジトリの中にないか、Git を起動できない") from error
    except gitutil.GitFailed as error:
        raise BaseUnavailable(f"Git のリポジトリを読めない: {error}") from error
    commit = gitutil.resolve_commit(root, revision)
    if commit is None:
        raise RevisionUnresolved(f"基準版のリビジョンを解決できない: {revision}")
    return commit


def _head(root: Path) -> str | None:
    """既定の基準版（HEAD）のコミットの ID。リポジトリがないか、コミットのないリポジトリなら None。"""
    try:
        return resolve_base(root, "HEAD")
    except RepositoryAbsent:
        return None
    except RevisionUnresolved:
        if gitutil.head_is_unborn(root):
            return None
        raise


def load_base(root: Path, revision: str | None, schemas: Schemas) -> BaseSnapshot:
    """基準版を読む。

    `revision` がない場合（既定の HEAD）に、リポジトリがないか、コミットのないリポジトリなら、空の基準版を返す。
    HEAD の参照が壊れている場合と、リポジトリはあるが読めない場合（Git を起動できない場合を含む）は、空とせず BaseUnavailable を投げる。
    `revision` を指定してそれらに当たる場合と、リビジョンは解決できたが一覧か文書の内容を読めない場合（部分クローンで欠けた
    オブジェクトなど。`revision` の指定によらない）は BaseUnavailable を投げる。
    """
    commit = resolve_base(root, revision) if revision is not None else _head(root)
    if commit is None:
        return BaseSnapshot()
    snapshot = BaseSnapshot(commit=commit)
    journal_prefix = schemas.journal_dir + "/"
    plans_prefix = schemas.plans_dir + "/"
    glossary_prefix = schemas.glossary_dir + "/"
    places: list[tuple[dict[str, bytes], str, str]] = []  # 入れる先、キー、オブジェクトの ID
    config_object: str | None = None
    paths = (
        ".spec/notes",
        *(prefix.rstrip("/") for prefix in CORE_PREFIXES.values()),
        schemas.journal_dir,
        schemas.plans_dir,
        schemas.glossary_dir,
    )
    try:
        for path, oid in gittree.list_regular_files(root, commit, (*paths, CONFIG_RELATIVE)).items():
            if path == CONFIG_RELATIVE:
                config_object = oid
                continue
            core = next((name for name, prefix in CORE_PREFIXES.items() if path.startswith(prefix)), None)
            if core is not None:
                if path.endswith(".md"):
                    places.append((getattr(snapshot, core), path, oid))
                continue
            directory, _, name = path.rpartition("/")
            if directory + "/" == NOTES_PREFIX and schemas.note_file_re.fullmatch(name):
                places.append((snapshot.notes, name, oid))
            elif directory + "/" == journal_prefix and schemas.journal_file_re.fullmatch(name):
                places.append((snapshot.journals, name, oid))
            elif directory + "/" == plans_prefix and (schemas.ms_file_re.fullmatch(name) or schemas.plan_file_re.fullmatch(name)):
                places.append((snapshot.plans, name, oid))
            elif directory + "/" == glossary_prefix and schemas.glossary_file_re.fullmatch(name):
                places.append((snapshot.glossary, name, oid))
        wanted = [oid for _, _, oid in places]
        blobs = gittree.read_blobs(root, wanted if config_object is None else [*wanted, config_object])
    except gitutil.GitFailed as error:
        # 空として扱うと、検査が黙って抜ける。欠けたオブジェクトは取りに行かない（gitutil.NO_FETCH_ENVIRONMENT）
        raise BaseUnavailable(f"基準版の一覧か文書の内容を読めない: {error}") from error
    for target, key, oid in places:
        target[key] = blobs[oid]
    if config_object is not None:
        snapshot.config = blobs[config_object]
    return snapshot
