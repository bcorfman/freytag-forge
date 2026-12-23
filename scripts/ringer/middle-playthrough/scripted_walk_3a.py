"""Walk 2A -> 3A on staging with fixed commands (earning the badge clue in 2A), then watch the 3A checkpoint reader.

usage: scripted_walk_3a.py <out_dir>   (needs E2E_API_BASE_URL, FREYTAG_TEST_CLOCK_TOKEN); stops after MAX_TURNS.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

MAX_TURNS = 26
PLAN = {
    "2A": [
        "Ask Brandon about the badge reader.",
        "Check the badge reader.",
        "Show my work order to the shift supervisor.",
        "Follow the shift supervisor to the cooling manifold.",
        "Inspect the cooling manifold.",
        "Explain the failing return line and its consequences to the shift supervisor.",
        "Read the pressure gauge on the return line.",
        "Tell the shift supervisor the return line is failing and the vents are hiding it.",
        "Trace the vent above the manifold.",
        "Explain the failing return line and its consequences to the shift supervisor.",
    ],
    "2B": [
        "Distract the clerk.",
        "Show my badge to the handheld reader.",
        "Press the clerk's radio.",
        "Take the steel case.",
        "Warn the shift supervisor about the missing badge.",
        "Unlock the steel case.",
    ],
    "2C": [
        "Ask Rebecca where Michelle is.",
        "Swap my data case with Brandon's matching case.",
        "Hand my data case to Rebecca.",
        "Follow Michelle's route through the notched door.",
        "Open the notched door.",
        "Use my Transit token on the three-notch plate.",
    ],
    "3A": ["Go to Michelle.", "Watch the checkpoint reader.", "Check the checkpoint reader.", "Examine the checkpoint reader."],
}
out = Path(sys.argv[1])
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


session = post("/session", {"story_id": "continuity_initiative", "start_scene": "2A", "start_state": "canonical"})
(out / "session.txt").write_text(session["session_id"])
scene, used, log = "2A", {"2A": 0, "2B": 0, "2C": 0, "3A": 0}, {"turns": []}
for _ in range(MAX_TURNS):
    plan = PLAN.get(scene)
    if plan is None or used[scene] >= len(plan):
        break
    command = plan[used[scene]]
    used[scene] += 1
    reply = post("/turn", {"session_id": session["session_id"], "player_input": command})
    text = " ".join(item["text"] for item in reply.get("segments", []))
    after = (reply.get("state") or {}).get("scene_id", scene)
    log["turns"].append({"scene": scene, "command": command, "text": text, "scene_after": after})
    print("---", scene, "->", after, "|", command, "\n", text)
    scene = after
alltext = " ".join(t["text"] for t in log["turns"])
log["phrases"] = {p: p in alltext for p in ("Still three", "never add a fourth", "same ease he showed at the gate")}
log["reached_3a"] = any(t["scene"] == "3A" for t in log["turns"])
print("PHRASES", json.dumps(log["phrases"]), "reached_3a", log["reached_3a"])
(out / "scripted.json").write_text(json.dumps(log, indent=1))
