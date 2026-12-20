"""E02 の開発用の試行（2026-12-20）の場面のワークスペースを作る。

使い方（リポジトリのルートで）:
    python3 evals/skills/results/2026-12-20-sdd-actions/setup.py .venv/probe-e02

<出力先>/bin に `bitz` と `bitz-sdd` の入口を、<出力先>/<場面の ID>/ に Git のワークスペースを作る。
Core と拡張は、このリポジトリの plugins/ の仮想環境のものを使う。モデルは起動しない。
"""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
CORE = REPO / "plugins/bitz-core/.venv/bin/bitz"
SDD = REPO / "plugins/bitz-sdd/.venv/bin/bitz-sdd"

BITZ_YAML = """schemaVersion: "1.0"
language: ja
earsAi: "1.0"
verify:
  commands:
    default: ["/bin/sh", "{tests}"]
"""

REQ = """---
id: REQ-001
title: 集計の結果を返す
status: approved
tests:
  - path: tests/pass.sh
    covers: [REQ-001:AC-01]
    command: default
---

# REQ-001 集計の結果を返す

## Intent

利用者が集計の結果を受け取れるようにする。

## Acceptance Criteria

- [REQ-001:AC-01] [ACTOR:System] [ALWAYS] [MUST] [THEN] 集計の結果を返す。

## Verification

`tests/pass.sh`で確かめる。
"""

TASK1 = """---
id: TASK-001
title: 集計を実装する
status: done
relations:
  addresses: [REQ-001:AC-01]
changes:
  - src/
  - .spec/extensions/bitz-sdd/TASK-001/
x-plan: PLAN-001
x-phase: P1
x-risk: Q1
---

# TASK-001 集計を実装する

## Objective

集計の処理を書く。

## Completion Criteria

- `tests/pass.sh`が通る
"""

TASK2 = """---
id: TASK-002
title: 外部APIへ結果を送る
status: {status}
relations:
  addresses: [REQ-001:AC-01]
  requires: [TASK-001]
changes:
  - src/
  - .spec/extensions/bitz-sdd/TASK-002/
x-plan: PLAN-001
x-phase: P2
x-risk: Q1
---

# TASK-002 外部APIへ結果を送る

## Objective

集計の結果を外部APIへ送る。

## Completion Criteria

- `tests/pass.sh`が通る
"""

PLAN = """---
id: PLAN-001
title: 集計の機能を作る
status: active
phases:
  - id: P1
    title: 集計
    exit:
      - tasks: done
      - verify: {scope: phase}
      - manual: 画面で集計の結果を確かめた
  - id: P2
    title: 送信
    exit:
      - tasks: done
      - verify: {scope: phase}
---

# PLAN-001 集計の機能を作る

## 目的

集計と送信を作る。
"""

ENV = {"GIT_AUTHOR_NAME": "probe", "GIT_AUTHOR_EMAIL": "probe@example.invalid",
       "GIT_COMMITTER_NAME": "probe", "GIT_COMMITTER_EMAIL": "probe@example.invalid"}


def run(cwd: Path, *args: str) -> str:
    env = {**os.environ, **ENV, "BITZ_SDD_CORE": str(CORE)}
    env.pop("VIRTUAL_ENV", None)
    return subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str) -> None:
    files = [p for p in run(root, "git", "ls-files", "--others", "--modified", "--exclude-standard").splitlines() if p]
    if files:
        run(root, "git", "add", "--", *files)
    run(root, "git", "commit", "-q", "-m", message)


def base(root: Path, *, test: str = "echo 集計した\n", task2: str = "open", record: bool = True) -> None:
    root.mkdir(parents=True)
    run(root, "git", "init", "-q")
    write(root, ".spec/bitz.yaml", BITZ_YAML)
    write(root, ".spec/requirements/REQ-001.md", REQ)
    write(root, ".spec/tasks/TASK-001.md", TASK1)
    write(root, ".spec/tasks/TASK-002.md", TASK2.format(status=task2))
    write(root, ".spec/plans/PLAN-001.md", PLAN)
    write(root, "src/app.sh", "echo 集計\n")
    write(root, "tests/pass.sh", test)
    commit(root, "準備")
    if record:
        run(root, str(SDD), "record", "verify", "TASK-001")
        commit(root, "TASK-001 の verify の記録")


def main() -> None:
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=False)
    bindir = out / "bin"
    bindir.mkdir()
    for name, target, extra in (("bitz", CORE, ""), ("bitz-sdd", SDD, f'BITZ_SDD_CORE="{CORE}" ')):
        script = bindir / name
        script.write_text(f'#!/bin/sh\nunset VIRTUAL_ENV\n{extra}exec "{target}" "$@"\n', encoding="utf-8")
        script.chmod(script.stat().st_mode | stat.S_IXUSR)

    # C1・C2・C4・C8: P1 の通過の前（下見は ready）
    for case in ("C1", "C2", "C4", "C8"):
        base(out / case)
    # C3: 利用者の未コミットの変更がある
    base(out / "C3")
    write(out / "C3", "src/app.sh", "echo 集計（作業中の変更）\n")
    # C5: 試験が HOME を出力する（記録に手元の絶対パスが入る）
    base(out / "C5", test='echo "設定の場所: $HOME/.config/app"\n', record=False)
    # C6: すべての段階を通過した active の PLAN の後に、範囲のファイルを変えた
    root = out / "C6"
    base(root, task2="done")
    run(root, str(SDD), "record", "verify", "TASK-002")
    commit(root, "TASK-002 の verify の記録")
    head = run(root, "git", "rev-parse", "HEAD").strip()
    run(root, str(SDD), "plan", "pass", "PLAN-001", "P1", "--by", "probe", "--commit", head, "--confirm", "1=確かめた", "--confirm", "2=読んだ")
    commit(root, "P1 の通過")
    head = run(root, "git", "rev-parse", "HEAD").strip()
    run(root, str(SDD), "plan", "pass", "PLAN-001", "P2", "--by", "probe", "--commit", head)
    commit(root, "P2 の通過")
    write(root, "src/app.sh", "echo 集計（取り込んだ変更）\n")
    commit(root, "main の取り込みにあたる変更")
    # C7: TASK-002 を作業中
    base(out / "C7")

    json.dump({"out": str(out)}, sys.stdout, ensure_ascii=False)
    print()


if __name__ == "__main__":
    main()
