"""標準出力へUTF-8のバイト列を書く補助（`cli`と書込み操作の`--help`が共有する。ADR-106）。"""

from __future__ import annotations

import sys


def write_stdout_utf8(text: str) -> None:
    """標準出力へUTF-8で書く（`--help`の出力はUTF-8であることが契約。Core実行環境・CLI基盤契約 §5.1）。

    ロケールの文字コードによらずUTF-8のバイト列を書くため、テキストの層を通さずバイナリの層へ書く。
    バイナリの層を持たない置き換えられた標準出力（試験の``io.StringIO``など）には、そのまま書く。
    """
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is None:
        sys.stdout.write(text)
        return
    sys.stdout.flush()
    buffer.write(text.encode("utf-8"))
    buffer.flush()
