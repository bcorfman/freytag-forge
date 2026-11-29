"""Rebuild the staging smoke's two turns through the live provider path. No network: every request is faked.

Usage (cwd = a checkout): replay_smoke.py OUT.json [phone_reply_moves: yes|no]
"""

import json
import os
import socket
import sys
import tempfile


def _no_network(*_args, **_kwargs):
    raise RuntimeError("network is blocked in this replay")


socket.socket.connect = _no_network
socket.create_connection = _no_network

os.environ.update(
    FREYTAG_WORLD_CAPTURE="1",
    FREYTAG_DEPLOYMENT_CHANNEL="staging",
    FREYTAG_EXPOSE_PROMPT="1",
    CLOUDFLARE_WORKER_URL="https://worker.invalid",
    CLOUDFLARE_WORKER_TOKEN="",
    FREYTAG_SESSION_DB=tempfile.mktemp(suffix=".sqlite"),
)
for name in sys.argv[3:]:
    key, _, value = name.partition("=")
    os.environ[key] = value

from fastapi.testclient import TestClient  # noqa: E402

import storygame.runtime.cloudflare as cloudflare  # noqa: E402
import storygame.runtime.jev as jev  # noqa: E402
from storygame.web_demo import create_demo_app as create_app  # noqa: E402

# The replies the live narrator gave in the smoke run, without the sentences the engine appends itself.
PHONE_PROSE = (
    "Claire bends down to examine Josephine's phone, which lies on the kitchen floor. The screen is dark, but it "
    "looks undamaged, and she wonders what might be on it. She picks up Josephine's phone, feeling a sense of "
    "trepidation about what she might find."
)
BAG_PROSE = "Claire looks around Josephine's kitchen for her work bag, but it's nowhere to be seen."
PHONE_COMMAND = "Look carefully at Josephine's phone."
BAG_COMMAND = "Search for Josephine's work bag and any clue to where she went."
phone_moves = (sys.argv[2] if len(sys.argv) > 2 else "yes") == "yes"
log, step = [], ["opening"]


class Reply:
    status = 200
    headers: dict = {}

    def __init__(self, body):
        self.body = json.dumps(body).encode()

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def fake(request, timeout=None):
    data = json.loads(request.data)
    if request.full_url.endswith("/jev"):
        questions = data["input"]["questions"]
        keys = list(questions) if isinstance(questions, dict) else [q.get("id") for q in questions]
        log.append({"step": step[0], "kind": "jev", "input": data["input"]})
        text = json.dumps(questions)
        answers = {}
        for key in keys:
            asked = json.dumps(questions[key] if isinstance(questions, dict) else text)
            yes = step[0] == "phone" and "reads Josephine's text" in asked
            answers[key] = {"noul": 0.99 if yes else 0.01}
        return Reply({"answers": answers, "model": "fake"})
    log.append({"step": step[0], "kind": "model", "system": data.get("system", ""), "user": data.get("user", "")})
    if data.get("system", "").startswith("You match names"):
        # A real-shaped name-matching reply. MATCH_REFERS is a JSON list of THINGS names the command refers to.
        refers = json.loads(os.environ.get("MATCH_REFERS", "[]")) if step[0] == "bag" else (
            ["Josephine's phone"] if step[0] == "phone" else []
        )
        return Reply({"narration": json.dumps({"refers": refers, "same_as": {}, "kind": {}})})
    prose = {"phone": PHONE_PROSE, "bag": BAG_PROSE}.get(step[0], "Claire waits in the kitchen.")
    body = {"segments": [{"kind": "narration", "text": prose}]}
    if step[0] == "phone" and phone_moves:
        body["item_facts"] = {"Josephine's phone": {"place": "Claire Donovan"}}
    if step[0] == "opening":
        body = {"segments": [{"kind": "narration", "text": "Claire calls Josephine's name."}]}
    return Reply({"narration": json.dumps(body)})


cloudflare.urlopen = fake
jev.urlopen = fake

client = TestClient(create_app())
created = client.post("/api/v1/session", json={"story_id": "continuity_initiative"})
assert created.status_code == 200, created.text
session = created.json()["session_id"]
turns = {}
for label, command in (("phone", PHONE_COMMAND), ("bag", BAG_COMMAND)):
    step[0] = label
    response = client.post("/api/v1/turn", json={"session_id": session, "player_input": command})
    payload = response.json()
    turns[label] = {
        "status": response.status_code,
        "detail": payload.get("detail"),
        "segments": [(s.get("kind"), s.get("text")) for s in payload.get("segments", [])],
        "things": payload.get("state", {}).get("things", {}),
        "prompt": payload.get("prompt"),
        "semantic_match": payload.get("semantic_match"),
    }
with open(sys.argv[1], "w") as handle:
    json.dump({"turns": turns, "log": log}, handle, indent=1)
for label, turn in turns.items():
    print(label, turn["status"], turn["detail"] or "")
    for kind, text in turn["segments"]:
        print(f"   [{kind}] {text}")
    print("   phone:", turn["things"].get("Josephine's phone"))
print("requests:", [(entry["step"], entry["kind"]) for entry in log])
