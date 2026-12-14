"""Check that rebuilt frozen requests differ from the committed (HEAD) ones only by the dropped outline lines.

Usage: diff_requests.py <repo-relative payloads.jsonl>...   (compares HEAD:<file> with the working file)
Allowed differences per row: the `outline` payload entry (goal and/or pressure), the user lines starting with
"- Outline goal:" or "- Pressure:", and the system line "Use the scene outline to guide the response."
Anything else is an error. Prints the number of rows that changed.
"""

import json
import subprocess
import sys

DROPPED_SYSTEM = "Use the scene outline to guide the response."
DROPPED_USER = ("- Outline goal:", "- Pressure:")


def strip(row):
    row = json.loads(json.dumps(row))
    payload = row.get("payload", {})
    payload.pop("outline", None)
    row["system"] = "\n".join(line for line in row["system"].splitlines() if line != DROPPED_SYSTEM)
    row["user"] = "\n".join(line for line in row["user"].splitlines() if not line.startswith(DROPPED_USER))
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
