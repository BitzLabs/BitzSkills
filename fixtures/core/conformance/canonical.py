"""正規JSON（RFC 8785 互換）および木構造ダイジェストの共通ユーティリティ。"""
import hashlib
import json
import struct


def canonical_bytes(value):
    """JSON 値をキー昇順・空白なし・UTF-8（非 ASCII そのまま）の正規バイト列へ直列化する。"""
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8", "surrogatepass")


def digest(raw):
    """バイト列の SHA-256 を `sha256:<hex>` 形式で返す。"""
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def canonical_digest(value):
    """JSON 値の正規バイト列 SHA-256（`sha256:<hex>`）を返す。"""
    return digest(canonical_bytes(value))


def tree_digest_bytes(entries):
    """`(相対パス, バイト列)` の列から木構造の SHA-256 を計算する。

    相対パスの Unicode コードポイント辞書順で並べ、各要素の
    `utf8(path) + NUL + uint64_be(len) + content` を連結してハッシュ化する。
    """
    hasher = hashlib.sha256()
    for relative, content in sorted(entries, key=lambda item: item[0]):
        hasher.update(relative.encode("utf-8"))
        hasher.update(b"\x00")
        hasher.update(struct.pack(">Q", len(content)))
        hasher.update(content)
    return "sha256:" + hasher.hexdigest()
