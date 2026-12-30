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

import yaml

from storygame.story_source.variables import resolve_text

SYSTEM_PROMPT = (
    "You narrate an interactive story in the present tense, third person, "
    "following Claire. Use only the facts in the brief. Show events through "
    "what people do and say; do not explain themes or announce what will "
    "happen later. Write only the passage, 60 to 150 words."
)
MOMENTS = (
    ("warning", "1A-1", "warning"),
    ("handover", "1A-2", "handover"),
    ("together", "1A-4", "hearing it together"),
    ("park", "1-3", "the park opening"),
    ("search_team", "1-6", "the search team"),
    ("door", "2-3", "the broken door"),
    ("van_doors", "3-2", "the van doors"),
    ("errand", "4-2", "the errand"),
    ("signature", "5-4", "the signature"),
    ("ending_a", "Ending A", "ending A"),
    ("ending_b", "Ending B", "ending B"),
    ("ending_c", "Ending C", "ending C"),
)


def moment_facts(text: str, moment_id: str, *, keep_conditions: bool) -> str:
    """Return normalized facts for one moment."""
    lines = text.splitlines()
    heading = f"## {moment_id}"
    start = next((index for index, line in enumerate(lines) if line == heading), None)
    if start is None:
        raise ValueError(f"missing heading {heading!r}")
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("#"):
            end = index
            break
    facts = []
    conditional = re.compile(r"^- If (?P<condition>[^:]+): (?P<fact>.+)$")
    for line in lines[start + 1 : end]:
        match = conditional.fullmatch(line)
        if match:
            if not keep_conditions and "has read the card" in match["condition"]:
                continue
            line = f"- {match['fact'][:1].upper()}{match['fact'][1:]}"
        facts.append(line)
    return "\n".join(facts).strip()


def resolve_cast(text: str, catalog: dict) -> str:
    """Resolve story variables using the default story catalog."""
    resolved = resolve_text(text, catalog)
    if "$" in resolved:
        raise ValueError("unresolved story variable")
    return resolved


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


def build_requests(root: Path, variant: str = "v1") -> list[dict[str, str]]:
    facts_text = (root / ".plans/delgado-moment-facts.md").read_text(encoding="utf-8")
    prose = (root / ".plans/delgado-break-prose.md").read_text(encoding="utf-8")
    catalog = yaml.safe_load(
        (root / "data/stories/continuity-initiative/source/catalog.yaml").read_text(encoding="utf-8")
    )
    system = SYSTEM_PROMPT
    if variant == "v2":
        sample = resolve_cast(prose_passage(prose, "2-2"), catalog)
        system = (
            (root / "scripts/ringer/prose-compare/system-v2.txt")
            .read_text(encoding="utf-8")
            .replace("{sample}", sample)
        )
    requests = []
    for moment_id, code, name in MOMENTS:
        facts = moment_facts(facts_text, moment_id, keep_conditions=moment_id != "warning")
        opus = resolve_cast(prose_passage(prose, code), catalog)
        user = resolve_cast(f"Write the passage for this moment: {name}.\n\n{facts}", catalog)
        if variant == "v2":
            words = max(60, round(len(opus.split()) / 10) * 10)
            user += f"\n\nLength: about {words} words."
        requests.append(
            {
                "id": moment_id,
                "system": system,
                "user": user,
                "opus": opus,
            }
        )
    return requests


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--variant", choices=("v1", "v2"), default="v1")
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be at least 1")
    return args


def request_model(url: str, token: str, system: str, user: str, max_tokens: int) -> tuple[str, str]:
    from storygame.runtime.cloudflare import BROWSER_USER_AGENT

    payload = json.dumps({"system": system, "user": user, "max_tokens": max_tokens}).encode()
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
    requests = build_requests(root, args.variant)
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
    max_tokens = 700 if args.variant == "v2" else 400
    for request in requests:
        for sample in range(1, sample_count + 1):
            key = f"{request['id']}/{sample}"
            if key in replies:
                record = replies[key]
                models.add(record.get("model", "unknown"))
                continue
            try:
                narration, model = request_model(url, token, request["system"], request["user"], max_tokens)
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
