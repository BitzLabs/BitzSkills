#!/usr/bin/env python3
"""`github-setup` スキルの道具の入口。

`python3 <スキル>/scripts/github_setup.py policy [--repo <owner>/<repo>] [--draft <パス>] [--format json|text]`
`python3 <スキル>/scripts/github_setup.py --help`

Python 3.12 以上の標準ライブラリと、`gh`、`git` だけを使う（ADR-110）。GitHub と作業ツリーに書き込まない。
"""

import sys

# スキルのディレクトリに `__pycache__` を作らないように、`bitz_github` の import より前に置く
sys.dont_write_bytecode = True

import os  # noqa: E402

_HERE = os.path.dirname(os.path.realpath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from bitz_github.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
