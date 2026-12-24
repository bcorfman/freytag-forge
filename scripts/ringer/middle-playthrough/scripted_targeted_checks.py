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
SCRIPTS["3A-q"] = ("canonical", ["Wait.", "Wait.", "Wait.", "Wait.", "Talk to Josephine.", "Wait."], ["tight embrace", "Roll call"], [])
SCRIPTS["1A-p"] = ("canonical", ["Go to the truck."] + ["Wait."] * 9 + ["Drive to the park."], ["pulls away from the curb"], [])
SCRIPTS["1A-x1"] = ("canonical", [
    "Look closely at Josephine's workstation.",
    "Examine the back door.",
    "Pull open Josephine's drawer.",
    "Close Josephine's drawer.",
    "Search the gap under Josephine's drawer.",
    "Read the text on Josephine's phone.",
    "Go out to my truck.",
    "Plug Josephine's memory card into my laptop.",
    "Talk to Frank.",
    "Listen to the emergency broadcast on my truck radio.",
    "Look at the front gate.",
    "Drive to the park.",
    "Drive to the park.",
], ["4:07am", "pulls away from the curb", "Other patrols are checking parked vehicles", "turning back toward"],
   ["still in one stack", "still parked", "Josephine's laptop", "Delgado"])

SCRIPTS["1A-x2"] = ("canonical", [
    "Call out for Josephine.",
    "Look closely at the manuscript pages.",
    "Look closely at the lake photograph.",
    "Open the refrigerator.",
    "Read the text on Josephine's phone.",
    "Listen at the front door.",
    "Watch the officer.",
    "Listen to the officer's questions about Josephine's research.",
    "Reach into the gap under Josephine's drawer.",
    "Put the memory card in my pocket.",
    "Look out the front window.",
    "Go out to my truck.",
    "Drive to the park.",
], ["rams it back", "What have you got there?", "description that is hers", "stops searching the house"],
   ["still in one stack", "still parked", "Josephine's laptop", "Delgado"])

SCRIPTS["1A-x3"] = ("canonical", [
    "Examine the back door.",
    "Close Josephine's drawer.",
    "Search the gap under Josephine's drawer.",
    "Go out to my truck.",
    "Get in my truck.",
    "Plug Josephine's memory card into my laptop.",
    "Talk to Frank.",
    "Turn on my truck radio.",
    "Drive to the park.",
    "Get back in the truck.",
    "Drive to the park.",
    "Watch the street.",
    "Drive to the park.",
], ["The patrol is still at the house", "The officer comes out of the house, and the patrol pulls away from the curb", "Other patrols are checking parked vehicles"],
   ["still in one stack", "still parked", "patrol car is still", "Josephine's laptop"])

SCRIPTS["1A-x4"] = ("canonical", [
    "Look around the kitchen.",
    "Call Josephine on my phone.",
    "Read the unread messages on Josephine's phone.",
    "Go into the back yard.",
    "Open the refrigerator.",
    "Ask Frank about Josephine.",
    "Make a cup of coffee.",
    "Ask the officer what happened to Josephine.",
    "Hide in the back hall.",
    "Leave through the back door.",
    "Climb over the fence.",
    "Look under the kitchen table.",
    "Pick up Josephine's reading glasses.",
], ["4:07am", "pulls away from the curb"],
   ["still in one stack", "kitchen table", "Josephine's laptop", "Josephine answers"])

SCRIPTS["1A-x5"] = ("canonical", ["Look around the kitchen."] + ["Wait."] * 12,
   ["stopped rising", "eyes go to the back door", "lemon cake", "rams it back", "white corner flicks", "pulls away from the curb", "something small and white", "turning back toward"],
   ["still in one stack", "Josephine's laptop", "still parked"])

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
