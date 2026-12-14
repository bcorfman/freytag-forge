"""Check that rebuilt frozen requests differ only by the intentional worry-source removals.

Usage: diff_requests.py <repo-relative payloads.jsonl>...   (compares HEAD:<file> with the working file)
Allowed differences per row: the `outline` payload entry (goal and/or pressure), the `just_shown` payload entry,
the user lines starting with "- Outline goal:", "- Pressure:", or "- Just shown:", and the system line
"Use the scene outline to guide the response."
Anything else is an error. Prints the number of rows that changed.
"""

import json
import subprocess
import sys

DROPPED_SYSTEM = "Use the scene outline to guide the response."
DROPPED_USER = ("- Outline goal:", "- Pressure:", "- Just shown:")


def strip(row):
    row = json.loads(json.dumps(row))
    payload = row.get("payload", {})
    payload.pop("outline", None)
    payload.pop("just_shown", None)
    row["system"] = "\n".join(line for line in row["system"].splitlines() if line != DROPPED_SYSTEM)
    user_lines = []
    skipping_just_shown = False
    user_source = row["user"].splitlines()
    section_headers = {"THINGS:", "PLACES:", "OPPORTUNITIES:", "OPEN THREADS:", "EARLIER IN THIS LINE:"}
    for index, line in enumerate(user_source):
        if line.startswith("- Just shown:"):
            skipping_just_shown = True
            continue
        if skipping_just_shown and not line.startswith("- "):
            if line in section_headers:
                skipping_just_shown = False
                user_lines.append(line)
                continue
            if line == "" and index + 1 < len(user_source) and user_source[index + 1] in section_headers:
                skipping_just_shown = False
                user_lines.append(line)
            continue
        skipping_just_shown = False
        if not line.startswith(DROPPED_USER):
            user_lines.append(line)
    row["user"] = "\n".join(user_lines)
    return row


def main(paths):
    bad = 0
    for path in paths:
        old = [json.loads(line) for line in subprocess.check_output(["git", "show", f"HEAD:{path}"], text=True).splitlines()]
        new = [json.loads(line) for line in open(path, encoding="utf-8")]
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
                print(f"{path}: row {before.get('case')} sample {before.get('sample')} changed beyond the dropped outline lines")
                bad += 1
        print(f"{path}: {changed} of {len(old)} rows changed only by the dropped outline lines")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
