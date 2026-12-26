"""開発用の行動評価で台帳・出力先・作業場所の分離を確かめる。"""

from dataclasses import dataclass
from itertools import combinations
from os.path import abspath
from pathlib import Path


def _repository_boundary(root: Path) -> Path:
    """規約の置き場にある worktree ではメインの作業ツリーまで保護する。"""
    while True:
        if root.parent.name == ".worktrees":
            root = root.parents[1]
        elif root.parent.parts[-2:] == (".claude", "worktrees"):
            root = root.parents[2]
        else:
            return root


@dataclass(frozen=True)
class _Directory:
    specified: Path
    resolved: Path
    identity: tuple[int, int]
    ancestors: frozenset[tuple[int, int]]


def _identity(path: Path) -> tuple[int, int]:
    info = path.stat()
    return info.st_dev, info.st_ino


def _directory(name: str, path: Path, *, repository: bool = False) -> _Directory:
    try:
        if not path.is_dir():
            raise ValueError(f"{name} には既存のディレクトリが必要です")
        specified = Path(abspath(path))
        resolved = path.resolve(strict=True)
        if repository:
            specified = _repository_boundary(specified)
            resolved = _repository_boundary(resolved)
        return _Directory(
            specified, resolved, _identity(resolved),
            frozenset(_identity(parent) for parent in resolved.parents),
        )
    except (OSError, RuntimeError) as exc:
        raise ValueError(f"{name} のディレクトリを確認できません") from exc


def _contains(parent: _Directory, child: _Directory) -> bool:
    # 指定上の包含、リンク解決後の包含、大小文字を区別しない環境の別名を調べる。
    return (
        child.specified.is_relative_to(parent.specified)
        or child.specified.is_relative_to(parent.resolved)
        or child.resolved.is_relative_to(parent.specified)
        or child.resolved.is_relative_to(parent.resolved)
        or parent.identity == child.identity
        or parent.identity in child.ancestors
    )


def validate_action_paths(
    *, repo_root: Path, ledger_root: Path, output_root: Path, workspace: Path,
) -> None:
    """検査時点の4か所の重複を読み取り専用で調べる。"""
    directories = {
        "repo_root": _directory("repo_root", repo_root, repository=True),
        "ledger_root": _directory("ledger_root", ledger_root),
        "output_root": _directory("output_root", output_root),
        "workspace": _directory("workspace", workspace),
    }
    for (left, first), (right, second) in combinations(directories.items(), 2):
        if _contains(first, second) or _contains(second, first):
            raise ValueError(f"{left} と {right} は同一または包含関係にできません")
