"""Core 1.1 の書込み操作 §4・6。1回の操作で1ファイルを確定する。"""

from contextlib import ExitStack, contextmanager
import fcntl
import os
from pathlib import Path
import secrets
import stat

from .limits import ABSOLUTE_LIMITS


class StoreError(Exception):
    def __init__(self, message: str, *, code: int = 3, committed: bool = False):
        super().__init__(message)
        self.code = code
        self.committed = committed


_DIR = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
_READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK


def _parts(relative):
    parts = relative.split("/")
    if (len(parts) < 2 or parts[0] != ".spec" or "\x00" in relative
            or any(part in ("", ".", "..") for part in parts)):
        raise StoreError("保存先の相対パスが不正です。")
    return parts


def _same(parent, name, fd):
    current = os.stat(name, dir_fd=parent, follow_symlinks=False)
    return os.path.samestat(current, os.fstat(fd))


def _version(info):
    return info.st_dev, info.st_ino, info.st_ctime_ns, info.st_mtime_ns, info.st_size, info.st_mode


def _read(parent, name):
    fd = os.open(name, _READ, dir_fd=parent)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise StoreError("通常ファイルだけを更新できます。")
        limit = ABSOLUTE_LIMITS["specBytes"]
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise StoreError("仕様文書が上限を超えています。", code=1)
        if _version(info) != _version(os.fstat(fd)) or not _same(parent, name, fd):
            raise StoreError("読取り中に対象が変更されました。", code=2)
        return data, info


class Store:
    def __init__(self, root: Path, fd: int, dry_run: bool):
        self.root = root
        self.fd = fd
        self.dry_run = dry_run
        self.committed = False
        self._originals = {}

    def _remove_dir(self, parent, name, created):
        if self.committed:
            return
        try:
            current = os.stat(name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            return
        if os.path.samestat(current, created):
            os.rmdir(name, dir_fd=parent)

    def _parent(self, stack, parts, *, create=False):
        # 祖先の FD は確定と後始末が終わるまで保持する。
        chain = [(None, self.root, self.fd)]
        for index, part in enumerate(parts[:-1]):
            parent = chain[-1][2]
            created = None
            try:
                fd = os.open(part, _DIR, dir_fd=parent)
            except FileNotFoundError:
                if not create or index != len(parts) - 2:
                    raise
                if self.dry_run:
                    return None
                os.mkdir(part, dir_fd=parent)
                # umask 等により作成直後の open も失敗し得るので、再度開く前に後始末を登録する。
                created = os.stat(part, dir_fd=parent, follow_symlinks=False)
                stack.callback(self._remove_dir, parent, part, created)
                fd = os.open(part, _DIR, dir_fd=parent)
            stack.callback(os.close, fd)
            if created is not None:
                if not os.path.samestat(created, os.fstat(fd)):
                    raise StoreError("作成したディレクトリが変更されました。")
            elif create and parts == [".spec", "bitz.yaml"]:
                raise StoreError("既に .spec が存在します。", code=2)
            chain.append((parent, part, fd))
        return chain

    @staticmethod
    def _verify(chain):
        if not all(_same(*entry) for entry in chain):
            raise StoreError("保存先のディレクトリが変更されました。")

    def read(self, relative: str) -> bytes:
        parts = _parts(relative)
        with ExitStack() as stack:
            chain = self._parent(stack, parts)
            data, info = _read(chain[-1][2], parts[-1])
            self._verify(chain)
            self._originals[relative] = info
            return data

    def _check_original(self, parent, name, before, info):
        if before is None:
            try:
                os.stat(name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                return
            raise StoreError("保存先が既に存在します。", code=2)
        current, observed = _read(parent, name)
        if info is None or _version(info) != _version(observed) or current != before:
            raise StoreError("更新対象が変更されました。", code=2)

    def save(self, relative: str, before: bytes | None, after: bytes) -> None:
        parts = _parts(relative)
        name = parts[-1]
        info = self._originals.get(relative)
        with ExitStack() as stack:
            chain = self._parent(stack, parts, create=before is None)
            if chain is None:  # 下見で親がまだない場合
                return
            parent = chain[-1][2]
            self._verify(chain)
            self._check_original(parent, name, before, info)
            if self.dry_run:
                return

            temp = ".bitz-" + secrets.token_hex(16)
            flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
            fd = os.open(temp, flags, 0o600, dir_fd=parent)
            stack.callback(os.close, fd)
            moved = False
            try:
                with os.fdopen(fd, "wb", closefd=False) as stream:
                    stream.write(after)
                if before is not None:
                    os.fchmod(fd, info.st_mode & 0o777)
                os.fsync(fd)
                if not _same(parent, temp, fd):
                    raise StoreError("一時ファイルが変更されました。")
                self._verify(chain)
                if before is None:
                    # 既存の名前を上書きしない。確定後は一時名だけを除去する。
                    os.link(temp, name, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False)
                else:
                    self._check_original(parent, name, before, info)
                    os.replace(temp, name, src_dir_fd=parent, dst_dir_fd=parent)
                    moved = True
                self.committed = True
                self._verify(chain)
                if not _same(parent, name, fd):
                    raise StoreError("確定直後に保存先が変更されました。")
            finally:
                if not moved and _same(parent, temp, fd):
                    os.unlink(temp, dir_fd=parent)


@contextmanager
def locked(root: Path, dry_run: bool):
    """ディレクトリ自体をロックし、下見でも本実行でもロックファイルを残さない。"""
    store = None
    try:
        fd = os.open(root, _DIR)
        try:
            store = Store(root, fd, dry_run)
            if not dry_run:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise StoreError("他の書込み操作が実行中です。", code=2) from exc
            yield store
        finally:
            os.close(fd)
    except StoreError as exc:
        if store is not None and store.committed:
            exc.committed = True
        raise
    except OSError as exc:
        raise StoreError("書込み操作で入出力障害が発生しました。",
                         committed=store is not None and store.committed) from exc
