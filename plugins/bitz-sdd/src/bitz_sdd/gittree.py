"""コミットの木から、一覧と内容を読む（spec/01_共通契約.md §9、spec/08_plan_status.md §2.2）。

どの関数も、Git から取り出せなければ gitutil.GitFailed を投げる。取り出せないことを「ない」として扱わない。
"""

from __future__ import annotations

from pathlib import Path

from bitz_sdd import gitutil

REGULAR_MODES = (b"100644", b"100755")


def list_regular_files(root: Path, commit: str, paths: tuple[str, ...], *, recursive: bool = True) -> dict[str, str]:
    """コミットの木の、paths とその配下の通常のファイル（パスからオブジェクトの ID へ）。シンボリックリンクとサブモジュールは入れない。"""
    options = ("-r", "-z") if recursive else ("-z",)
    output = gitutil.run_git(root, "--literal-pathspecs", "ls-tree", *options, f"{commit}^{{commit}}", "--", *paths)
    items: dict[str, str] = {}
    for record in output.split(b"\0"):
        if not record:
            continue
        meta, _, raw_path = record.partition(b"\t")
        parts = meta.split(b" ")
        if len(parts) != 3:
            raise gitutil.GitFailed("git ls-tree の出力の形が想定と違う")
        if parts[0] in REGULAR_MODES and parts[1] == b"blob":
            items[raw_path.decode("utf-8", "surrogateescape")] = parts[2].decode("ascii")
    return items


def read_blobs(root: Path, objects: list[str]) -> dict[str, bytes]:
    """オブジェクトの内容をまとめて読む（`git cat-file --batch`）。1つでも取り出せなければ失敗とする。"""
    if not objects:
        return {}
    unique = sorted(set(objects))
    output = gitutil.run_git(root, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in unique).encode("ascii"))
    result: dict[str, bytes] = {}
    position = 0
    for oid in unique:
        newline = output.find(b"\n", position)
        header = output[position:newline].split(b" ") if newline != -1 else []
        if len(header) != 3 or header[0] != oid.encode("ascii") or header[1] != b"blob" or not header[2].isdigit():
            raise gitutil.GitFailed(f"オブジェクトを取り出せない: {oid}")
        size = int(header[2])
        start = newline + 1
        if len(output) < start + size + 1:
            raise gitutil.GitFailed(f"オブジェクトの内容が途中で切れている: {oid}")
        result[oid] = output[start : start + size]
        position = start + size + 1
    return result
