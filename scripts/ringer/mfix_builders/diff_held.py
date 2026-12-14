"""Check that rebuilt frozen requests differ from the committed (HEAD) ones only by the removed pickup sentence.

Usage: diff_held.py <repo-relative payloads.jsonl>...   (compares HEAD:<file> with the working file)
Allowed difference per row: a leading "<Name> picked up <thing>[ from <place>]. " in the command text (the
`payload.command` entry and the player line of the user text). Anything else is an error.
"""

import json
import re
import subprocess
import sys

PICKUP = re.compile(r"(?:\b[A-Z][a-z]+ picked up [^.]*\. )+")


def strip(value):
    return PICKUP.sub("", json.dumps(value, ensure_ascii=False))


def main(paths):
    bad = 0
    for path in paths:
        old = [json.loads(x) for x in subprocess.check_output(["git", "show", f"HEAD:{path}"], text=True).splitlines()]
        new = [json.loads(x) for x in open(path, encoding="utf-8")]
        if len(old) != len(new):
            print(f"{path}: row count {len(old)} became {len(new)}")
            bad += 1
            continue
        changed = 0
        for before, after in zip(old, new, strict=True):
            if before == after:
                continue
            changed += 1
            if strip(before) != strip(after):
                print(f"{path}: row {before.get('case')} sample {before.get('sample')} changed beyond the pickup sentence")
                bad += 1
        print(f"{path}: {changed} of {len(old)} rows changed only by the removed pickup sentence")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
