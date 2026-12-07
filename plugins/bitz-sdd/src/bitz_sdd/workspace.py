"""ワークスペースの決定（spec/01_共通契約.md §2）。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bitz_sdd import gitutil, yamlstrict
from bitz_sdd.textdoc import BOM

CONFIG_RELATIVE = ".spec/bitz.yaml"
MULTI_WORKSPACE_KEY = "multiWorkspace"


@dataclass(frozen=True)
class Workspace:
    root: Path  # 絶対パス
    repository_root: Path | None  # ワークスペースを含む Git のリポジトリのルート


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
