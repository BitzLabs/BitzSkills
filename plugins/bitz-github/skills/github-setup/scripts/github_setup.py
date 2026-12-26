#!/usr/bin/env python3
"""`github-setup` スキルの道具の入口。

`python3 <スキル>/scripts/github_setup.py policy [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]`
`python3 <スキル>/scripts/github_setup.py check [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]`
`python3 <スキル>/scripts/github_setup.py start-check <ブランチの名前> [--repo <owner>/<repo>] [--format json|text]`
`python3 <スキル>/scripts/github_setup.py merge-check <PR の番号> [--repo <owner>/<repo>] [--expect-head <コミットの ID>] ...`
`python3 <スキル>/scripts/github_setup.py --help`

Python 3.12 以上の標準ライブラリと、`gh`、`git` だけを使う（ADR-110）。GitHub と作業ツリーに書き込まない。

このファイルは、古い Python 3 でも構文解析できる書き方に限る（f-string、型の注釈、`match` を使わない）。版の確認より先に
構文の誤りで止まると、必要な版を示せないためである。`bitz_github` は、版を確かめた後に import する。
"""

import sys

# スキルのディレクトリに `__pycache__` を作らないように、`bitz_github` の import より前に置く
sys.dont_write_bytecode = True

import os  # noqa: E402

REQUIRED_VERSION = (3, 12)
EXIT_UNRESOLVED = 3


def version_error(version):
    """Python の版が古ければ、必要な版を示す文を返す。足りていれば `None` を返す。"""
    if tuple(version[:2]) >= REQUIRED_VERSION:
        return None
    return "エラー: Python %d.%d 以上が必要である（この Python は %d.%d）" % (REQUIRED_VERSION + tuple(version[:2]))


def run(arguments):
    error = version_error(sys.version_info)
    if error is not None:
        sys.stderr.write(error + "\n")
        return EXIT_UNRESOLVED
    here = os.path.dirname(os.path.realpath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        from bitz_github.cli import main

        return main(arguments)
    except Exception as unexpected:
        # Python が例外で終わるときの終了コード1は、`check` の不一致と同じなので、そのまま終わらせない。例外の文は示さない
        sys.stderr.write("エラー: 想定外の例外が起きた: %s\n" % type(unexpected).__name__)
        return EXIT_UNRESOLVED


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
