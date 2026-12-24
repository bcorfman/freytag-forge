"""Play fixed commands in one scene on staging and flag the phrases the run-3 fixes are meant to change.

usage: scripted_targeted_checks.py <scene> <out_dir>   (needs E2E_API_BASE_URL, FREYTAG_TEST_CLOCK_TOKEN)
Each script: (start_state, commands, must_appear, must_not_appear). Phrases are matched case-insensitively.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

SCRIPTS = {
    "1A": (
        "canonical",
        [
            "Inspect the drawer.",
            "Read the unread messages on Josephine's phone.",
            "Check the back door.",
            "Search the kitchen for anything Josephine left.",
            "Listen at the front door.",
            "Question the officer.",
            "Wait.",
            "Wait.",
        ],
        ["the officer", "4:07"],
        ["Delgado", "Frank", "comes up empty", "Two officers", "Officer Delgado"],
    ),
    "1B": (
        "canonical",
        [
            "Listen to the loudspeaker.",
            "Watch the man.",
            "Approach the man.",
            "Ask the man about Josephine.",
            "Ask Daniel about Josephine.",
        ],
        [],
        ["Delgado", "Frank"],
    ),
    "2B": (
        "canonical",
        [
            "Distract the clerk.",
            "Show my badge to the handheld reader.",
            "Press the clerk's radio.",
            "Take the steel case.",
            "Warn the shift supervisor about the missing badge.",
        ],
        [],
        ["Delgado", "Frank"],
    ),
    "2C": (
        "canonical",
        [
            "Ask Diana where Josephine is.",
            "Swap my data case with Daniel's matching case.",
            "Hand my data case to Diana.",
            "Wait.",
        ],
        [],
        ["The sweep let you walk"],
    ),
    "3A": (
        "canonical",
        ["Talk to Josephine."] + ["Wait."] * 10 + ["Give the signal on the radio.", "Wait."],
        [],
        ["keys the signal herself"],
    ),
    "3B": (
        "canonical",
        ["Look around the office."] + ["Wait."] * 9,
        ["Preston"],
        [],
    ),
}
SCRIPTS["1A-r"] = ("canonical", ["Inspect the drawer.", "Read the unread messages on Josephine's phone.", "Question the officer."], ["4:07"], ["old warehouse", "Frank Tillman", "Delgado"])
SCRIPTS["2C-r"] = ("canonical", ["Ask Diana where Josephine is.", "Swap my data case with Daniel's matching case.", "Hand my data case to Diana."], [], ["Claire now holding the empty twin"])
SCRIPTS["3A-r"] = ("canonical", ["Talk to Josephine.", "Wait."], [], ["begins to explain"])
scene, out = sys.argv[1], Path(sys.argv[2])
start_state, commands, must, must_not = SCRIPTS[scene]
scene = scene.split("-")[0]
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
log = {"scene": scene, "opening": session["opening"]["text"], "turns": []}
print("OPENING", log["opening"])
for command in commands:
    reply = post("/turn", {"session_id": session["session_id"], "player_input": command})
    text = " ".join(item["text"] for item in reply.get("segments", []))
    scene_after = (reply.get("state") or {}).get("scene_id")
    log["turns"].append({"command": command, "text": text, "scene_after": scene_after})
    print("---", command, "->", scene_after, "\n", text)
    if scene_after and scene_after != scene:
        break
alltext = " ".join(t["text"] for t in log["turns"]).lower()
log["must_appear"] = {p: p.lower() in alltext for p in must}
log["must_not_appear"] = {p: p.lower() in alltext for p in must_not}
print("MUST", json.dumps(log["must_appear"]), "MUST_NOT", json.dumps(log["must_not_appear"]))
(out / "scripted.json").write_text(json.dumps(log, indent=1))
