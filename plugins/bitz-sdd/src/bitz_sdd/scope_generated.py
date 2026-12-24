"""`scope` の、今の版と基準版の生成物の一覧の読み取り（spec/14_scope.md §5.1）。"""

from __future__ import annotations

import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from bitz_sdd import gittree, gitutil
from bitz_sdd.diagnostics import Diagnostic
from bitz_sdd.doc_config import DocConfig, default_doc_config, load_doc_config, parse_doc_config
from bitz_sdd.doc_manifest import ManifestInvalid, parse_manifest
from bitz_sdd.listing import is_real_directory, lstat_or_none
from bitz_sdd.records import RecordInvalid, RecordMissing, open_regular
from bitz_sdd.schemas import Schemas
from bitz_sdd.scope_rules import Problem

CONFIG_INVALID = "DOC-CONFIG-SCHEMA"
MANIFEST_INVALID = "DOC-MANIFEST-INVALID"
LINKED_DIRECTORY = "章立てマニフェストの置き場がシンボリックリンクである"


@dataclass(frozen=True)
class GeneratedFiles:
    """1つの版の、管理マニフェストとその files のパス（ワークスペースのルートからの相対）と、読めない理由。"""

    paths: frozenset[str] = frozenset()
    problems: tuple[Problem, ...] = ()


def _listed(
    config: DocConfig, diagnostics: list[Diagnostic], read_manifest: Callable[[str], bytes | None], schemas: Schemas
) -> GeneratedFiles:
    """章立てマニフェストの outputDir の、管理マニフェストの一覧。値を使えなければ、出力先が決まらないので調べない。"""
    if not config.usable:
        return GeneratedFiles(problems=tuple(Problem(item.code, item.path, item.message) for item in diagnostics))
    manifest = f"{config.output_dir}/{schemas.doc_manifest_file_name}"
    try:
        data = read_manifest(config.output_dir)
        files = parse_manifest(data, schemas) if data is not None else None
    except (ManifestInvalid, RecordInvalid, OSError, ValueError, RecursionError) as error:
        return GeneratedFiles(problems=(Problem(MANIFEST_INVALID, manifest, str(error)),))
    if files is None:
        return GeneratedFiles()
    return GeneratedFiles(frozenset({manifest, *(f"{config.output_dir}/{name}" for name in files)}))


def worktree_generated(root: Path, schemas: Schemas) -> GeneratedFiles:
    """今の版の一覧。"""
    directory = schemas.doc_config_path.rpartition("/")[0]
    info = lstat_or_none(root / directory)
    if info is not None and stat.S_ISLNK(info.st_mode):
        return GeneratedFiles(problems=(Problem(CONFIG_INVALID, schemas.doc_config_path, LINKED_DIRECTORY),))

    def read_manifest(output_dir: str) -> bytes | None:
        parts = output_dir.split("/")
        # 途中のシンボリックリンクはたどらない。Git はリンク越しのパスを出さないので、管理マニフェストがないのと同じである
        if not all(is_real_directory(root.joinpath(*parts[:depth])) for depth in range(1, len(parts) + 1)):
            return None
        try:
            with open_regular(root, (*parts, schemas.doc_manifest_file_name)) as stream:
                return stream.read()
        except RecordMissing:
            return None

    return _listed(*load_doc_config(root, schemas), read_manifest, schemas)


def _commit_config(tree: gittree.CommitTree, schemas: Schemas) -> tuple[DocConfig, list[Diagnostic]]:
    path = schemas.doc_config_path
    directory = tree.entry(path.rpartition("/")[0])
    item = tree.entry(path)
    if directory is not None and directory.is_link:
        reason = LINKED_DIRECTORY
    elif item is None:
        return default_doc_config(schemas), []
    elif not item.is_file:
        reason = "章立てマニフェストが通常ファイルでない（シンボリックリンクは不可）"
    else:
        return parse_doc_config(tree.read(item), schemas, path)
    return default_doc_config(schemas, present=True, usable=False), [Diagnostic(CONFIG_INVALID, path, None, reason)]


def commit_generated(tree: gittree.CommitTree, root: Path, schemas: Schemas) -> GeneratedFiles:
    """基準版の一覧のうち、今の作業ツリーにないもの。"""

    def read_manifest(output_dir: str) -> bytes | None:
        item = tree.entry(f"{output_dir}/{schemas.doc_manifest_file_name}")  # 途中がディレクトリでなければ、ない
        if item is None:
            return None
        if not item.is_file:
            raise ManifestInvalid("管理マニフェストが通常ファイルでない")
        return tree.read(item)

    try:
        found = _listed(*_commit_config(tree, schemas), read_manifest, schemas)
    except gitutil.GitFailed as error:
        reason = f"生成物の一覧を取り出せない: {gitutil.summary(str(error))}"
        return GeneratedFiles(problems=(Problem("EXT-BASE-UNAVAILABLE", None, reason),))
    return GeneratedFiles(frozenset(path for path in found.paths if not _present(root, path)), found.problems)


def _present(root: Path, path: str) -> bool:
    """今の作業ツリーに、ファイルかシンボリックリンクがあるか。途中の要素がシンボリックリンクなら、ないものとする。"""
    *parents, name = path.split("/")
    current = root
    try:
        for component in parents:
            current = current / component
            if not is_real_directory(current):
                return False
        info = lstat_or_none(current / name)
    except ValueError:  # NUL など、ファイルの名前にできない文字を含む
        return False
    except OSError:  # 有無が分からなければ、あるものとして比べる
        return True
    return info is not None and not stat.S_ISDIR(info.st_mode)
