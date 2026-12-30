"""Compare model-written passages with the hand-written story passages."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SYSTEM_PROMPT = (
    "You narrate an interactive story in the present tense, third person, "
    "following Claire. Use only the facts in the brief. Show events through "
    "what people do and say; do not explain themes or announce what will "
    "happen later. Write only the passage, 60 to 150 words."
)
MOMENTS = (
    ("warning", "1A-1", "warning", ("## 2.",)),
    ("handover", "1A-2", "handover", ("## 2.",)),
    ("together", "1A-4", "hearing it together", ("## 2.", "## 3.")),
    ("park", "1-3", "the park opening", ("### Stage 1.",)),
    ("search_team", "1-6", "the search team", ("### Stage 1.",)),
    ("door", "2-3", "the broken door", ("### Stage 2.",)),
    ("van_doors", "3-2", "the van doors", ("### Stage 3.",)),
    ("errand", "4-2", "the errand", ("### Stage 4.",)),
    ("signature", "5-4", "the signature", ("### Stage 5.",)),
    ("ending_a", "Ending A", "ending A", ("**A.",)),
    ("ending_b", "Ending B", "ending B", ("**B.",)),
    ("ending_c", "Ending C", "ending C", ("**C.",)),
)


def section(text: str, heading: str) -> str:
    """Return a markdown section beginning at *heading*."""
    lines = text.splitlines()
    start = next((index for index, line in enumerate(lines) if line.startswith(heading)), None)
    if start is None:
        raise ValueError(f"missing heading {heading!r}")
    level = len(heading) - len(heading.lstrip("#")) if heading.startswith("#") else 0
    end = len(lines)
    if level:
        for index in range(start + 1, len(lines)):
            line = lines[index]
            if line.startswith("#") and len(line) - len(line.lstrip("#")) <= level:
                end = index
                break
    elif heading.startswith("**"):
        for index in range(start + 1, len(lines)):
            line = lines[index]
            if re.match(r"^\*\*[ABC]\.\s", line) or (line.startswith("#") and len(line) - len(line.lstrip("#")) <= 2):
                end = index
                break
    return "\n".join(lines[start:end]).strip()


def fair_outline(text: str) -> str:
    """Remove outline examples that could be copied into a model request."""
    kept: list[str] = []
    for line in text.splitlines():
        if line.lstrip().startswith(">"):
            continue
        kept.append(re.sub(r'"[^"\n]*"', "", line))
    return "\n".join(kept).strip()


def prose_passage(text: str, code: str) -> str:
    """Extract all fixed blockquote prose beneath a prose heading."""
    heading = re.compile(rf"^###\s+{re.escape(code)}\.")
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if heading.match(line)), None)
    if start is None:
        raise ValueError(f"missing prose heading {code!r}")
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("#"):
            end = i
            break
    passage = [line[1:].lstrip() if line.startswith(">") else "" for line in lines[start + 1 : end]]
    while passage and not passage[0]:
        passage.pop(0)
    while passage and not passage[-1]:
        passage.pop()
    return "\n".join(passage)


def build_requests(root: Path) -> list[dict[str, str]]:
    outline = (root / ".plans/delgado-break-outline.md").read_text(encoding="utf-8")
    prose = (root / ".plans/delgado-break-prose.md").read_text(encoding="utf-8")
    common = "\n\n".join(fair_outline(section(outline, heading)) for heading in ("## 1.", "## 5."))
    requests = []
    for moment_id, code, name, sources in MOMENTS:
        facts = "\n\n".join(fair_outline(section(outline, source)) for source in sources)
        user = f"Write the passage for this moment: {name}.\n\n{common}\n\n{facts}"
        requests.append(
            {
                "id": moment_id,
                "system": SYSTEM_PROMPT,
                "user": user,
                "opus": prose_passage(prose, code),
            }
        )
    return requests


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--samples", type=int, default=3)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be at least 1")
    return args


def request_model(url: str, token: str, system: str, user: str) -> tuple[str, str]:
    from storygame.runtime.cloudflare import BROWSER_USER_AGENT

    payload = json.dumps({"system": system, "user": user, "max_tokens": 400}).encode()
    request = Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "User-Agent": BROWSER_USER_AGENT,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:  # noqa: S310
            body = json.loads(response.read())
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"model request failed: {error}") from error
    if (
        not isinstance(body, dict)
        or not isinstance(body.get("narration"), str)
        or not isinstance(body.get("model"), str)
    ):
        raise RuntimeError("model response was not JSON with string narration and model fields")
    return body["narration"], body["model"]


def write_report(path: Path, requests: list[dict[str, str]], replies: dict[str, dict[str, str]]) -> None:
    chunks: list[str] = []
    for request in requests:
        chunks.extend([f"## {request['id']}", "", "### Opus", "", request["opus"], ""])
        for key, reply in replies.items():
            if key.startswith(f"{request['id']}/"):
                sample = key.rsplit("/", 1)[1]
                chunks.extend([f"### Sample {sample}", "", reply["narration"], ""])
    path.write_text("\n".join(chunks), encoding="utf-8")


def main() -> None:
    args = arguments()
    root = Path.cwd()
    args.out.mkdir(parents=True, exist_ok=True)
    requests = build_requests(root)
    if args.smoke:
        requests = requests[:1]
        sample_count = 1
    else:
        sample_count = args.samples
    (args.out / "requests.json").write_text(json.dumps(requests, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.dry_run:
        print("requests sent: 0; model: none; estimated cost: $0.000000")
        return

    url = os.environ.get("CLOUDFLARE_WORKER_URL")
    token = os.environ.get("CLOUDFLARE_WORKER_TOKEN")
    if not url or token is None:
        raise SystemExit("CLOUDFLARE_WORKER_URL and CLOUDFLARE_WORKER_TOKEN are required")
    replies_path = args.out / "replies.json"
    try:
        loaded = json.loads(replies_path.read_text(encoding="utf-8")) if replies_path.exists() else {}
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"could not read replies.json: {error}") from error
    if not isinstance(loaded, dict) or not all(
        isinstance(key, str) and isinstance(value, dict) for key, value in loaded.items()
    ):
        raise SystemExit("replies.json must contain an object of reply records")
    replies: dict[str, dict[str, str]] = loaded
    sent = 0
    input_chars = output_chars = 0
    models: set[str] = set()
    for request in requests:
        for sample in range(1, sample_count + 1):
            key = f"{request['id']}/{sample}"
            if key in replies:
                record = replies[key]
                models.add(record.get("model", "unknown"))
                continue
            try:
                narration, model = request_model(url, token, request["system"], request["user"])
            except RuntimeError as error:
                raise SystemExit(str(error)) from error
            replies[key] = {"narration": narration, "model": model}
            replies_path.write_text(json.dumps(replies, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            sent += 1
            input_chars += len(request["system"]) + len(request["user"])
            output_chars += len(narration)
            models.add(model)
    write_report(args.out / "report.md", requests, replies)
    input_cost = input_chars / 4 / 1_000_000 * 0.293
    output_cost = output_chars / 4 / 1_000_000 * 2.253
    model_name = ", ".join(sorted(models)) if models else "none"
    print(f"requests sent: {sent}; model: {model_name}; estimated cost: ${input_cost + output_cost:.6f}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1) from error
