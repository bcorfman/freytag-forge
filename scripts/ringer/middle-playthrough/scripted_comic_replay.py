"""Play fixed commands against staging from a seeded scene and report which comic lines appeared.

usage: scripted_comic_replay.py <scene> <start_state> <out_dir>   (needs E2E_API_BASE_URL, FREYTAG_TEST_CLOCK_TOKEN)
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

SCRIPTS = {
    "1B": (
        "canonical",
        [
            "Listen to the loudspeaker.",
            "Watch the man.",
            "Approach the man.",
            "Ask the man about Michelle.",
            "Ask the man his name.",
            "Follow Brandon through the service gate.",
            "Follow Brandon into the storm drain.",
        ],
        ["He shrugs", "disciplined", "I oil it every week", "Nobody else does"],
    ),
    "1C": (
        "thorough",
        ["Examine the water pallets.", "Read the label on the water bottles.", "Inspect the water pallets again."],
        ["Four letters", "pamphlet on managing stress"],
    ),
}
scene, start_state, out = sys.argv[1], None, Path(sys.argv[3])
start_state, commands, phrases = SCRIPTS[scene]
out.mkdir(parents=True, exist_ok=True)
base = os.environ["E2E_API_BASE_URL"].rstrip("/") + "/api/v1"
token = os.environ["FREYTAG_TEST_CLOCK_TOKEN"]


def post(path, body):
    request = urllib.request.Request(
        base + path,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "X-Freytag-Test-Clock-Token": token},
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read())


session = post("/session", {"story_id": "continuity_initiative", "start_scene": scene, "start_state": start_state})
log = {"scene": scene, "start_state": start_state, "opening": session["opening"]["text"], "turns": []}
for command in commands:
    reply = post("/turn", {"session_id": session["session_id"], "player_input": command})
    text = " ".join(item["text"] for item in reply.get("segments", []))
    log["turns"].append({"command": command, "text": text})
    print("---", command, "\n", text)
alltext = " ".join(t["text"] for t in log["turns"])
log["phrases"] = {p: p.lower() in alltext.lower() for p in phrases}
print("PHRASES", json.dumps(log["phrases"]))
(out / "scripted.json").write_text(json.dumps(log, indent=1))
