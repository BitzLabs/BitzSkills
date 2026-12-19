"""`record verify` が書いた記録の中の手元の絶対パス（spec/09_write_commands.md §3.5.1）。"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

ROOT = "root"
HOME = "home"
KIND_ORDER = (ROOT, HOME)
KIND_TEXT = {ROOT: "ワークスペースのルート", HOME: "ホームディレクトリ（環境変数 HOME）"}


def lexical_root(start: Path, root: Path) -> str | None:
    """ルートを決めたパス start から、字句の上で求めたルートの絶対パス（§3.5.1 の1）。ルートを指さなければ None。

    ルートは、start のシンボリックリンクを解決したパスから親の方向へ探して決まる（01_共通契約 §2）。
    字句の上でも同じ数だけ親へ上がる。start が相対なら、OS が返す現在のディレクトリを前に付ける（`PWD` は使わない）。
    途中にシンボリックリンクがあると、上がった先がルートでないディレクトリになりうる（`lnk -> ws/tests` で `--workspace lnk` など）。
    §3.5.1 の1は「ルートの絶対パス」なので、シンボリックリンクを解決してルートと等しくならない候補は使わない。
    """
    absolute = os.path.abspath(os.fspath(start))
    try:
        climbed = len(Path(start).resolve().parts) - len(root.parts)
    except (OSError, RuntimeError):
        return None
    for _ in range(max(climbed, 0)):
        absolute = os.path.dirname(absolute)
    try:
        return absolute if os.path.realpath(absolute) == os.fspath(root) else None
    except (OSError, ValueError):
        return None


def local_paths(lexical: str | None, resolved: str, environment: Mapping[str, str]) -> dict[str, set[str]]:
    """手元のパスを、JSON の文字列として書いた形（前後の引用符を除く）から、当たる種類への対応で返す。lexical が None なら、解決したルートだけを使う。"""
    found: dict[str, set[str]] = {}
    roots = [(ROOT, lexical)] if lexical is not None else []
    for kind, path in [*roots, (ROOT, resolved), *_home_paths(environment)]:
        text = _usable(path)
        if text is not None:
            found.setdefault(text, set()).add(kind)
    return found


def _home_paths(environment: Mapping[str, str]) -> list[tuple[str, str]]:
    """`HOME` の値が絶対パスなら、その値と、シンボリックリンクをすべて解決したパス（§3.5.1 の2）。解決できなければ値だけ。"""
    value = environment.get("HOME")
    if not isinstance(value, str) or not os.path.isabs(value):
        return []
    rows = [(HOME, value)]
    try:
        rows.append((HOME, os.path.realpath(value, strict=True)))
    except (OSError, RuntimeError, ValueError):
        pass
    return rows


def _usable(path: str) -> str | None:
    """末尾の `/` をすべて除き、JSON の文字列の形にする。空になるものと、UTF-8 として読めないものは使わない。"""
    trimmed = path.rstrip("/")
    if not trimmed:
        return None
    try:
        trimmed.encode("utf-8")
    except UnicodeEncodeError:  # surrogateescape で読んだ、UTF-8 でないバイト列
        return None
    return json.dumps(trimmed, ensure_ascii=False)[1:-1]


def matched_kinds(data: bytes, paths: Mapping[str, set[str]]) -> list[str]:
    """記録のバイト列が含む手元のパスの種類（KIND_ORDER の順）。含まなければ空。"""
    text = data.decode("utf-8", "replace")
    kinds: set[str] = set()
    for path, path_kinds in paths.items():
        if path in text:
            kinds |= path_kinds
    return [kind for kind in KIND_ORDER if kind in kinds]


def local_path_message(task_id: str, kinds: Sequence[str], status: str) -> str:
    """EXT-RECORD-LOCAL-PATH の message。手元のパスそのものは書かない。"""
    named = "と".join(KIND_TEXT[kind] for kind in kinds)
    failed = "（この記録は失敗の記録である）" if status == "failed" else ""
    return (
        f"{task_id} の記録に、{named}の絶対パスが入っている{failed}。コミットの前に記録の中身を確かめ、公開してよくなければ、"
        "記録を消し、原因（試験の出力や環境変数の誤りなど）を直してから採り直す。"
        "失敗の記録を消す場合は、理由を JOURNAL に書く。記録の中身は変えていない"
    )
