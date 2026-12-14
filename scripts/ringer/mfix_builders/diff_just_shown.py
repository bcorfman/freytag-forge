"""Check rebuilt frozen requests against HEAD: only the scripted opening's `Just shown` text may be removed.

Usage: diff_just_shown.py <repo-relative payloads.jsonl>...   (compares HEAD:<file> with the working file)
A row may differ only if its old request carried the scene-1A opening ("Not knowing was the worst of it") in its
`just_shown` payload entry / "- Just shown:" block; the new row must equal the old one with that entry and block
removed. Rows without that opening must be byte-identical. No new row may contain the opening's sentences.
"""

import json
import re
import subprocess
import sys

MARK = "Not knowing was the worst of it"
BLOCK = re.compile(r"(?m)^- Just shown:.*(?:\n(?!- |[A-Z]+:).*)*\n?")


def strip(row):
    row = json.loads(json.dumps(row))
    row.get("payload", {}).pop("just_shown", None)
    row["user"] = BLOCK.sub("", row["user"])
    return row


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
            tag = f"{path}: row {before.get('case')} sample {before.get('sample')}"
            had_opening = MARK in json.dumps(before.get("payload", {}).get("just_shown", ""))
            for word in ("Not knowing", "too frantic", "calls for Shelly"):
                if word in after["user"] and "Just shown" in after["user"].split(word)[0][-3000:]:
                    print(f"{tag}: still carries the opening text ({word})")
                    bad += 1
            if before == after:
                if had_opening:
                    print(f"{tag}: opening was not removed")
                    bad += 1
                continue
            changed += 1
            if not had_opening:
                print(f"{tag}: changed but had no scripted opening in its just_shown")
                bad += 1
            elif strip(before) != strip(after):
                print(f"{tag}: changed beyond the just_shown entry")
                bad += 1
        print(f"{path}: {changed} of {len(old)} rows lost the scripted opening and nothing else")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
