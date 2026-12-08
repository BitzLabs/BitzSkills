"""検分済みの共通openat/NOFOLLOW読取りをSDD原証拠にも適用する。"""

from __future__ import annotations

import os
from pathlib import Path
import stat


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_regular(path: Path, *, owned: bool = False) -> bytes:
    """親ディレクトリもopenat/NOFOLLOWで辿り、regularな原ファイルだけを読む。"""
    _require(path.is_absolute(), "absolute trusted artifact root required")
    parts = path.parts[1:]
    _require(bool(parts) and all(p not in {".", "..", ""} for p in parts), "original path segments")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
    try:
        for name in parts[:-1]:
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        child = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        try:
            info = os.fstat(child)
            _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "regular single-link artifact required")
            if owned:
                _require(
                    info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o600,
                    "ledger ownership or mode",
                )
        except BaseException:
            os.close(child)
            raise
        with os.fdopen(child, "rb") as stream:
            return stream.read()
    finally:
        os.close(fd)


def read_original(path: Path | str) -> bytes:
    # resolveでリンクを辿らず、各親と末尾をdescriptorで開いて検査する。
    return read_regular(Path(path).absolute())
