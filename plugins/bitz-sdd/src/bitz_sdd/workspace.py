"""ワークスペースの決定（spec/01_共通契約.md §2）。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any
import unicodedata

from ruamel.yaml import YAML

from bitz_sdd import gitutil, yamlstrict
from bitz_sdd.diagnostics import Collector
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import BOM

CONFIG_RELATIVE = ".spec/bitz.yaml"
MULTI_WORKSPACE_KEY = "multiWorkspace"
_MAJOR_V1_RE = re.compile(r"^1\.[0-9]+$")


@dataclass(frozen=True)
class Workspace:
    root: Path  # 絶対パス
    repository_root: Path | None  # ワークスペースを含む Git のリポジトリのルート


@dataclass(frozen=True)
class DocWorkspace:
    """`doc build` 向けのワークスペース決定結果（13_doc_build §7.1）。"""

    root: Path
    repository_root: Path | None
    is_multi: bool


def find_workspace(start: Path) -> Workspace | None:
    """start から親の方向へ `.spec/bitz.yaml` を探す。Git のリポジトリの中では、そのルートより上へは探さない。"""
    try:
        if not start.is_dir():
            return None
        current = start.resolve()
    except OSError:
        return None
    repository = gitutil.toplevel(current)
    repository_root = repository.resolve() if repository is not None else None
    while True:
        if (current / ".spec" / "bitz.yaml").is_file():
            return Workspace(root=current, repository_root=repository_root)
        if repository_root is not None and current == repository_root:
            return None
        parent = current.parent
        if parent == current:
            return None
        current = parent


def _declares_multi_workspace(path: Path) -> bool:
    """設定を §5 の規則で読み、トップレベルに multiWorkspace のキーがあるか。読めない設定はキーがないものとする。"""
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    if text.startswith(BOM):
        text = text[1:]
    try:
        value = yamlstrict.load_mapping(text)
    except yamlstrict.YamlInvalid:
        return False
    return MULTI_WORKSPACE_KEY in value


def multi_workspace_diagnostic_path(workspace: Workspace) -> tuple[bool, str | None]:
    """複合ワークスペースかと、EXT-MULTI-UNSUPPORTED のパス（ワークスペースのルートより上の設定なら None）を返す。"""
    own = workspace.root / ".spec" / "bitz.yaml"
    if _declares_multi_workspace(own):
        return True, CONFIG_RELATIVE
    repository = workspace.repository_root
    if repository is not None and repository != workspace.root:
        upper = repository / ".spec" / "bitz.yaml"
        if upper.is_file() and _declares_multi_workspace(upper):
            return True, None
    return False, None


def open_workspace(start: Path, collector: Collector) -> Workspace | None:
    """ワークスペースを決める（§2）。見つからないか複合ワークスペースなら、診断を加えて None を返す。"""
    workspace = find_workspace(start)
    if workspace is None:
        collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
        return None
    multi, multi_path = multi_workspace_diagnostic_path(workspace)
    if multi:
        collector.add("EXT-MULTI-UNSUPPORTED", multi_path, "複合ワークスペースは対象の外である")
        return None
    return workspace


def _read_bitz_config_typed(path: Path) -> dict[str, Any] | None:
    """`.spec/bitz.yaml` を厳格検査のうえ型付きマッピングとして読む。読めない場合は None。"""
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if text.startswith(BOM):
        text = text[1:]
    try:
        yamlstrict.load_mapping(text)
    except yamlstrict.YamlInvalid:
        return None
    try:
        loaded = YAML(typ="safe", pure=True).load(text)
    except Exception:
        return None
    return loaded if isinstance(loaded, dict) else None


def _is_valid_relative_dir_path(value: str, *, forbid_spec: bool = True) -> bool:
    """複合ワークスペース仕様 §2・13_doc_build §7.1 の有効な相対ディレクトリパス字句を満たすか。"""
    if not value or value.startswith("/") or value.endswith("/") or "//" in value:
        return False
    if any(ord(ch) <= 0x1F or ord(ch) == 0x7F or ch in "*?[]" for ch in value):
        return False
    segments = value.split("/")
    if any(seg in ("", ".", "..") for seg in segments):
        return False
    if forbid_spec and any(seg == ".spec" for seg in segments):
        return False
    return True


def _nfc_segments(path: str) -> tuple[str, ...]:
    return tuple(unicodedata.normalize("NFC", seg) for seg in path.split("/"))


def _trusted_excludes(config: dict[str, Any], schemas: Schemas) -> list[tuple[str, ...]] | None:
    """05_複合ワークスペース仕様 §2・§2.1 および 13_doc_build §7.1 の「除外を信用できる条件」を判定する。"""
    schema_ver = config.get("schemaVersion")
    ears_ai = config.get("earsAi")
    if not (isinstance(schema_ver, str) and _MAJOR_V1_RE.fullmatch(schema_ver)):
        return None
    if not (isinstance(ears_ai, str) and _MAJOR_V1_RE.fullmatch(ears_ai)):
        return None

    multi = config.get(MULTI_WORKSPACE_KEY)
    if not isinstance(multi, dict):
        return None
    members = multi.get("members")
    if not isinstance(members, list):
        return None
    if "maxMembers" not in multi:
        limit = schemas.doc_multi_max_members_default
    else:
        max_members = multi["maxMembers"]
        if isinstance(max_members, bool) or not isinstance(max_members, int):
            return None
        if not (1 <= max_members <= schemas.doc_multi_max_members_limit):
            return None
        limit = max_members
    if not (1 <= len(members) <= limit):
        return None

    exclude = multi.get("exclude")
    if not isinstance(exclude, list) or not (1 <= len(exclude) <= schemas.doc_multi_max_exclude_count):
        return None
    exclude_segs: list[tuple[str, ...]] = []
    for item in exclude:
        if not isinstance(item, str) or not _is_valid_relative_dir_path(item, forbid_spec=True):
            return None
        exclude_segs.append(_nfc_segments(item))
    for i in range(len(exclude_segs)):
        a = exclude_segs[i]
        for j in range(i + 1, len(exclude_segs)):
            b = exclude_segs[j]
            n = min(len(a), len(b))
            if a[:n] == b[:n]:
                return None

    for member in members:
        if not isinstance(member, dict):
            continue
        member_path = member.get("path")
        if not isinstance(member_path, str) or not _is_valid_relative_dir_path(member_path, forbid_spec=True):
            continue
        m_segs = _nfc_segments(member_path)
        for ex_segs in exclude_segs:
            if len(m_segs) >= len(ex_segs) and m_segs[: len(ex_segs)] == ex_segs:
                return None

    return exclude_segs


def _find_nearest_config(start_real: Path, stop_at: Path | None) -> Path | None:
    """start_real から stop_at（含む、None ならルートまで）の間で最も近い `.spec/bitz.yaml` の親を返す。"""
    current = start_real
    while True:
        if (current / ".spec" / "bitz.yaml").is_file():
            return current
        if stop_at is not None and current == stop_at:
            return None
        parent = current.parent
        if parent == current:
            return None
        current = parent


def resolve_doc_workspace(start: Path, schemas: Schemas, collector: Collector) -> DocWorkspace | None:
    """`doc build` 向けに単一・複合ワークスペース（入れ子・除外範囲を含む）を決定する（13_doc_build §7.1）。"""
    try:
        if not start.is_dir():
            collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
            return None
        start_real = start.resolve()
    except OSError:
        collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
        return None

    repo = gitutil.toplevel(start_real)
    repo_root = repo.resolve() if repo is not None else None

    if repo_root is None:
        nearest = _find_nearest_config(start_real, None)
        if nearest is None:
            collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
            return None
        is_multi = _declares_multi_workspace(nearest / ".spec" / "bitz.yaml")
        return DocWorkspace(root=nearest, repository_root=None, is_multi=is_multi)

    current_root = repo_root
    while True:
        root_cfg_path = current_root / ".spec" / "bitz.yaml"
        if not (root_cfg_path.is_file() and _declares_multi_workspace(root_cfg_path)):
            nearest = _find_nearest_config(start_real, current_root)
            if nearest is None:
                collector.add("EXT-WORKSPACE-MISSING", None, "ワークスペース（.spec/bitz.yaml）が見つからない")
                return None
            return DocWorkspace(root=nearest, repository_root=repo_root, is_multi=False)

        typed_config = _read_bitz_config_typed(root_cfg_path)
        excludes = _trusted_excludes(typed_config, schemas) if typed_config is not None else None
        if excludes is None or start_real == current_root:
            return DocWorkspace(root=current_root, repository_root=repo_root, is_multi=True)

        try:
            rel_parts = start_real.relative_to(current_root).parts
        except ValueError:
            return DocWorkspace(root=current_root, repository_root=repo_root, is_multi=True)

        start_nfc = tuple(unicodedata.normalize("NFC", part) for part in rel_parts)
        matched_ex: tuple[str, ...] | None = None
        for ex_segs in excludes:
            if len(start_nfc) >= len(ex_segs) and start_nfc[: len(ex_segs)] == ex_segs:
                matched_ex = ex_segs
                break
        if matched_ex is None:
            return DocWorkspace(root=current_root, repository_root=repo_root, is_multi=True)

        # 一致した ex に対応するディレクトリ（自身を含む）から start_real まで浅い順に確認
        path_dirs = [current_root.joinpath(*rel_parts[:i]) for i in range(len(matched_ex), len(rel_parts) + 1)]
        nested_multi_root: Path | None = None
        deepest_single_root: Path | None = None
        for candidate in path_dirs:
            cfg = candidate / ".spec" / "bitz.yaml"
            if cfg.is_file():
                if nested_multi_root is None and _declares_multi_workspace(cfg):
                    nested_multi_root = candidate
                deepest_single_root = candidate

        if nested_multi_root is not None:
            current_root = nested_multi_root
            continue
        if deepest_single_root is not None:
            return DocWorkspace(root=deepest_single_root, repository_root=repo_root, is_multi=False)
        return DocWorkspace(root=current_root, repository_root=repo_root, is_multi=True)
