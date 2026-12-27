"""`bitz-sdd ids next` と `ids check` の実行（spec/17_ids.md §1、§4）。

Git とファイルから値を集め、ids_rules で判定する。Core を呼び出さず、ファイル、参照、インデックスを変えない。
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import gitutil
from bitz_sdd.basever import BaseUnavailable
from bitz_sdd.diagnostics import STATUS_EXIT, Collector
from bitz_sdd.ids_documents import DocumentReader
from bitz_sdd.ids_places import Places, gather_places, merge_bases, open_repository, read_text
from bitz_sdd.ids_rules import (
    Directory,
    Found,
    Located,
    Rules,
    added_ids,
    check_error,
    check_result,
    document_ids,
    next_error,
    next_result,
    overlapping,
    same_content,
    same_ids,
)
from bitz_sdd.schemas import Schemas
from bitz_sdd.workspace import open_workspace


@dataclass
class IdsOutcome:
    result: dict[str, Any]
    exit_code: int


def _outcome(result: dict[str, Any]) -> IdsOutcome:
    return IdsOutcome(result, STATUS_EXIT[result["status"]])


def rules_of(schemas: Schemas) -> Rules:
    kinds = {kind: Directory(place["directory"], place["recursive"]) for kind, place in schemas.ids_kinds.items()}
    return Rules(kinds, schemas.ids_file_name_re, schemas.ids_minimum_digits)


def _git_unavailable(collector: Collector, error: gitutil.GitFailed) -> list[dict[str, object]]:
    collector.add("EXT-GIT-UNAVAILABLE", None, gitutil.summary(str(error)))
    return collector.as_json()


def _locate(places: Places, reader: DocumentReader) -> list[Located]:
    """手順4。場所ごとの文書。"""
    return [
        reader.locate(spot, "今のワークツリー" if spot.current else f"ワークツリー {spot.place.worktree} ")
        for spot in places.spots
    ]


def run_ids_next(start: Path, kind: str, count: int, schemas: Schemas) -> IdsOutcome:
    collector = Collector(schemas)
    workspace = open_workspace(start, collector)
    if workspace is None:
        return _outcome(next_error(kind, collector.as_json()))
    rules = rules_of(schemas)
    try:
        repository = open_repository(workspace.root)
        places = gather_places(repository)
        located = _locate(places, DocumentReader(repository, rules, (kind,)))
    except gitutil.GitFailed as error:
        return _outcome(next_error(kind, _git_unavailable(collector, error)))
    return _outcome(next_result(kind, count, located, places.view(), rules))


def run_ids_check(start: Path, base: str, schemas: Schemas) -> IdsOutcome:
    collector = Collector(schemas)
    workspace = open_workspace(start, collector)
    if workspace is None:
        return _outcome(check_error(collector.as_json()))
    try:
        return _outcome(_check(workspace.root, base, schemas))
    except BaseUnavailable as error:
        collector.add("EXT-BASE-UNAVAILABLE", None, str(error))
        return _outcome(check_error(collector.as_json()))
    except gitutil.GitFailed as error:
        return _outcome(check_error(_git_unavailable(collector, error)))


def _check(root: Path, revision: str, schemas: Schemas) -> dict[str, Any]:
    """手順2〜5。"""
    repository = open_repository(root)
    _require_full_history(root)
    rules = rules_of(schemas)
    reader = DocumentReader(repository, rules, tuple(rules.kinds))
    head, base = _resolve_base(root, revision, schemas)
    base_ids = _base_ids(reader, base)
    places = gather_places(repository)
    located = list(zip(places.spots, _locate(places, reader), strict=True))
    now = [document for spot, item in located if spot.current for document in item.documents]
    added = added_ids(now, base_ids)
    found = same_ids(added, [item for spot, item in located if not spot.current])
    overlaps = overlapping(found, _inherited(root, head, found, reader))
    return check_result(base, added, _compare(added, overlaps, places, reader), places.view())


# 基準版（§4.1）


def _require_full_history(root: Path) -> None:
    if read_text(root, "浅いクローンかを調べられない", "rev-parse", "--is-shallow-repository").strip() != "false":
        raise gitutil.GitFailed("浅いクローンでは merge base を正しく求められない。git fetch --unshallow で履歴を取ってから実行する")


def _resolve(root: Path, revision: str, schemas: Schemas) -> str:
    """リビジョンを1つのコミットの ID に直す。直せないか、Git が警告を出せば GitFailed。"""
    if not revision or revision.startswith("-"):
        raise gitutil.GitFailed("コミットを表す値でない")
    # 同じ名前のブランチとタグがあるときの警告を、利用者の設定によらず出させる
    command = ("-c", "core.warnAmbiguousRefs=true", "rev-parse", "--verify", f"{revision}^{{commit}}")
    value = gitutil.run_git_silent(root, *command).decode("ascii", "replace").removesuffix("\n")
    if not schemas.ids_base_commit_re.fullmatch(value):
        raise gitutil.GitFailed("1つのコミットを表す値でない")
    return value


def _resolve_base(root: Path, revision: str, schemas: Schemas) -> tuple[str, tuple[str, ...]]:
    """今の HEAD のコミットと、基準版のコミットのすべて。"""
    try:
        commit = _resolve(root, revision, schemas)
    except gitutil.GitFailed as error:
        raise BaseUnavailable(f"--base の値をコミットに直せない: {gitutil.summary(str(error))}") from error
    try:
        head = _resolve(root, "HEAD", schemas)
    except gitutil.GitFailed as error:
        reason = f"今のワークツリーの HEAD のコミットを読めない（まだコミットがない場合を含む）: {gitutil.summary(str(error))}"
        raise BaseUnavailable(reason) from error
    try:
        base = merge_bases(root, commit, head)
    except gitutil.GitFailed as error:
        raise BaseUnavailable(f"--base の値と HEAD の merge base を求められない: {gitutil.summary(str(error))}") from error
    if not base:
        raise BaseUnavailable("--base の値と HEAD に、merge base がない")
    return head, base


def _base_ids(reader: DocumentReader, base: Sequence[str]) -> list[frozenset[str]]:
    try:
        return [document_ids(reader.of_commit(commit)) for commit in base]
    except gitutil.GitFailed as error:
        raise BaseUnavailable(f"基準版の文書の一覧を読めない: {gitutil.summary(str(error))}") from error


# 重なり（§4.3、§4.4）


def _inherited(root: Path, head: str, found: Sequence[Found], reader: DocumentReader) -> dict[str, frozenset[str]]:
    """同じ ID の文書がある場所のコミットから、今の HEAD とのどれかの merge base にある ID への対応。"""
    inherited: dict[str, frozenset[str]] = {}
    for commit in sorted({item.commit for item in found if item.commit is not None}):
        try:
            shared = merge_bases(root, head, commit)
        except gitutil.GitFailed as error:
            raise gitutil.GitFailed(f"HEAD と {commit} の merge base を求められない: {gitutil.summary(str(error))}") from error
        inherited[commit] = frozenset().union(*(document_ids(reader.of_commit(base)) for base in shared))
    return inherited


def _compare(
    added: dict[str, tuple[str, ...]], overlaps: Collection[Found], places: Places, reader: DocumentReader
) -> dict[Found, bool | None]:
    """重なりの文書の中身が、今のワークツリーのものと同じか。"""
    directories = {spot.place: spot.directory for spot in places.spots}
    ours = {document_id: reader.current_contents(added[document_id]) for document_id in {item.document.id for item in overlaps}}
    return {
        item: same_content(ours[item.document.id], reader.content(item, directories[item.place])) for item in overlaps
    }
