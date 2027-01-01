"""Check Git identities against a fetched public base without printing personal data."""

import argparse
import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(
        ["git", "--no-replace-objects", *args], stderr=subprocess.DEVNULL
    )


def history(revision):
    entries = git("log", "--no-show-signature", "--no-notes", "--no-mailmap", "-z",
                  "--format=%H%x00%an <%ae>%x00%cn <%ce>%x00%B%x00%(trailers:key=Co-authored-by,valueonly,unfold,separator=%x0a)", revision, "--")
    fields = iter(entries.split(b"\0")[:-1])
    for oid, author, committer, body, trailers in zip(fields, fields, fields, fields, fields, strict=True):
        coauthors = trailers.splitlines()
        # A footer followed by prose may not be recognized as a trailer by Git.
        for line in re.findall(rb"(?im)^co-authored-by[ \t]*:[ \t]*(.*)$", body):
            if not any(value.startswith(line.strip() + b" ") for value in coauthors):
                coauthors.append(line)
        yield oid.decode("ascii"), author, committer, {name.strip() for name in coauthors}


def check(base, outgoing):
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", base):
        raise ValueError
    if git("rev-parse", "--verify", base + "^{commit}").strip() != base.encode():
        raise ValueError
    authors, committers, coauthors = set(), set(), set()
    for _, author, committer, others in history(base):
        authors.add(author)
        committers.add(committer)
        coauthors.update(others)
    if not authors:
        raise ValueError

    if outgoing:
        records = history(base + "..HEAD")
    else:
        author, committer = (git("var", role).strip().rsplit(b" ", 2)[0]
                             for role in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"))
        records = [("次のコミット", author, committer, set())]

    failed = False
    known_contributors = authors | coauthors
    for oid, author, committer, others in records:
        checks = {"Author": author in authors, "Committer": committer in committers,
                  "Co-authored-by": others <= known_contributors}
        for role, ok in checks.items():
            if not ok:
                print(f"{oid} の {role} は基準版の履歴で確認できません", file=sys.stderr)
                failed = True
    if failed:
        return 1
    print("送信対象の名義を確認しました" if outgoing else "現在の Git の名義を確認しました")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="取得した公開済みの基準版の完全なコミット ID")
    parser.add_argument("--outgoing", action="store_true", help="基準版から HEAD までの全コミットを確認")
    args = parser.parse_args()
    try:
        sys.exit(check(args.base, args.outgoing))
    except (ValueError, OSError, subprocess.CalledProcessError):
        print("基準版、履歴、または Git の名義を取得できません", file=sys.stderr)
        sys.exit(2)
