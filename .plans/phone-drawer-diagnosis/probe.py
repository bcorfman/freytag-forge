#!/usr/bin/env python3
import argparse
import difflib
import json
import os
import sys
import urllib.error
import urllib.request


NOTE = " A drawer on Michelle's workstation has Kristin's initials, KMS, newly carved into it. Kristin did not carve them."
KMS_LINE = "- KMS initials carved in drawer\n"
KRISTIN_LINE = "- Kristin. Place: Michelle's kitchen."
PHONE_LINE = "- Michelle's phone. Held by: Kristin."


def fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def replace_exact(text, old, new, expected, label):
    count = text.count(old)
    if count != expected:
        fail(f"{label}: expected {expected} occurrences, found {count}")
    return text.replace(old, new)


def make_body(sources, arm):
    if arm == "M":
        return json.loads(json.dumps(sources["match"], ensure_ascii=False))
    body = json.loads(json.dumps(sources["narrator"], ensure_ascii=False))
    if arm == "B":
        body["user"] = replace_exact(body["user"], " (meaning the Michelle's phone)", "", 1, "B note")
    elif arm == "C":
        body["user"] = replace_exact(body["user"], " (meaning the Michelle's phone)", "", 1, "C note")
        body["user"] = replace_exact(
            body["user"],
            "THINGS:\n" + KRISTIN_LINE,
            "THINGS:\n" + KRISTIN_LINE + "\n" + PHONE_LINE,
            1,
            "C THINGS insertion",
        )
        body["user"] = replace_exact(
            body["user"],
            "PLAYER:\n" + KRISTIN_LINE,
            "PLAYER:\n" + KRISTIN_LINE + "\n" + PHONE_LINE,
            1,
            "C PLAYER insertion",
        )
    elif arm == "D":
        body["user"] = replace_exact(body["user"], NOTE, "", 1, "D note")
        body["user"] = replace_exact(body["user"], KMS_LINE, "", 1, "D KMS line")
    elif arm != "A":
        fail(f"unknown arm: {arm}")
    return body


def read_rows(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            rows = []
            for line_number, line in enumerate(f, 1):
                if not line.strip():
                    fail(f"{path}:{line_number}: blank row")
                rows.append(json.loads(line))
            return rows
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"cannot read existing replies: {exc}")


def response_fields(raw):
    text = raw
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict) and isinstance(parsed.get("narration"), str):
        text = parsed["narration"]
    prose = text
    try:
        parsed_text = json.loads(text)
        if isinstance(parsed_text, dict) and isinstance(parsed_text.get("segments"), list):
            prose = " ".join(seg.get("text", "") for seg in parsed_text["segments"] if isinstance(seg, dict))
    except json.JSONDecodeError:
        pass
    return text, prose


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--arms", required=True)
    parser.add_argument("--first", type=int, required=True)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--dry", action="store_true")
    args = parser.parse_args()
    if args.first > args.last or args.first < 0:
        fail("invalid sample range")
    arms = args.arms.split(",")
    if not arms or any(a not in "MABCD" for a in arms) or len(set(arms)) != len(arms):
        fail("--arms must be a comma-separated sequence of unique arms from M,A,B,C,D")
    try:
        with open(args.inputs, encoding="utf-8") as f:
            sources = json.load(f)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        fail(f"cannot read inputs: {exc}")
    if not isinstance(sources, dict) or not all(k in sources for k in ("match", "narrator")):
        fail("inputs must contain match and narrator")
    bodies = {arm: make_body(sources, arm) for arm in arms}
    os.makedirs(args.out, exist_ok=True)
    if args.dry:
        arm_dir = os.path.join(args.out, "arms")
        os.makedirs(arm_dir, exist_ok=True)
        for arm in arms:
            with open(os.path.join(arm_dir, arm + ".json"), "w", encoding="utf-8") as f:
                json.dump(bodies[arm], f, ensure_ascii=False, indent=2)
                f.write("\n")
            source = sources["match"] if arm == "M" else sources["narrator"]
            diff = difflib.unified_diff(
                source["user"].splitlines(keepends=True),
                bodies[arm]["user"].splitlines(keepends=True),
                fromfile=f"source/{arm}/user",
                tofile=f"arm/{arm}/user",
            )
            print("".join(diff), end="")
        return
    rows_path = os.path.join(args.out, "replies.jsonl")
    rows = read_rows(rows_path)
    planned = [(arm, sample) for sample in range(args.first, args.last + 1) for arm in arms]
    if len(rows) + len(planned) > 60:
        fail("planned requests exceed the 60-row cap")
    existing = {(row.get("arm"), row.get("sample")) for row in rows}
    duplicates = [pair for pair in planned if pair in existing]
    if duplicates:
        fail(f"planned row already exists: {duplicates[0][0]},{duplicates[0][1]}")
    url = os.environ.get("CLOUDFLARE_WORKER_URL")
    if not url:
        fail("CLOUDFLARE_WORKER_URL is empty")
    headers = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"}
    token = os.environ.get("CLOUDFLARE_WORKER_TOKEN", "")
    if token:
        headers["Authorization"] = "Bearer " + token
    for arm, sample in planned:
        status = None
        revision = None
        error = None
        try:
            request = urllib.request.Request(url, data=json.dumps(bodies[arm], ensure_ascii=False).encode(), headers=headers, method="POST")
            with urllib.request.urlopen(request, timeout=60) as response:
                status = response.status
                revision = response.headers.get("X-Worker-Revision")
                raw_bytes = response.read()
                try:
                    raw = raw_bytes.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise RuntimeError(f"unreadable response body: {exc}") from exc
                if not 200 <= status < 300:
                    raise RuntimeError(f"HTTP status {status}")
                text, prose = response_fields(raw)
        except urllib.error.HTTPError as exc:
            status = exc.code
            revision = exc.headers.get("X-Worker-Revision") if exc.headers else None
            try:
                raw_bytes = exc.read()
                raw = raw_bytes.decode("utf-8")
                text, prose = response_fields(raw)
            except UnicodeDecodeError as body_exc:
                text = prose = ""
                error = f"HTTP status {status}; unreadable response body: {body_exc}"
            except Exception as body_exc:
                text = prose = ""
                error = f"HTTP status {status}; unreadable response body: {body_exc}"
            else:
                error = f"HTTP status {status}"
        except Exception as exc:
            error = str(exc)
            text = prose = ""
        row = {"arm": arm, "sample": sample, "status": status, "text": text, "prose": prose, "worker_revision": revision, "error": error}
        try:
            with open(rows_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError as exc:
            fail(f"cannot append reply row: {exc}")
        if error is not None:
            fail(f"request failed for {arm},{sample}: {error}")
        print(arm, sample, status)


if __name__ == "__main__":
    main()
