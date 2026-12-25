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
            "Read the unread messages on Michelle's phone.",
            "Check the back door.",
            "Search the kitchen for anything Michelle left.",
            "Listen at the front door.",
            "Question the officer.",
            "Wait.",
            "Wait.",
        ],
        ["the officer", "4:07"],
        ["Reyes", "Walt", "comes up empty", "Two officers", "Officer Reyes"],
    ),
    "1B": (
        "canonical",
        [
            "Listen to the loudspeaker.",
            "Watch the man.",
            "Approach the man.",
            "Ask the man about Michelle.",
            "Ask Brandon about Michelle.",
        ],
        [],
        ["Reyes", "Walt"],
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
        ["Reyes", "Walt"],
    ),
    "2C": (
        "canonical",
        [
            "Ask Rebecca where Michelle is.",
            "Swap my data case with Brandon's matching case.",
            "Hand my data case to Rebecca.",
            "Wait.",
        ],
        [],
        ["The sweep let you walk"],
    ),
    "3A": (
        "canonical",
        ["Talk to Michelle."] + ["Wait."] * 10 + ["Give the signal on the radio.", "Wait."],
        [],
        ["keys the signal herself"],
    ),
    "3B": (
        "canonical",
        ["Look around the office."] + ["Wait."] * 9,
        ["Charles"],
        [],
    ),
}
SCRIPTS["1A-r"] = ("canonical", ["Inspect the drawer.", "Read the unread messages on Michelle's phone.", "Question the officer."], ["4:07"], ["old warehouse", "Walt Pruitt", "Reyes"])
SCRIPTS["2C-r"] = ("canonical", ["Ask Rebecca where Michelle is.", "Swap my data case with Brandon's matching case.", "Hand my data case to Rebecca."], [], ["Kristin now holding the empty twin"])
SCRIPTS["3A-r"] = ("canonical", ["Talk to Michelle.", "Wait."], [], ["begins to explain"])
SCRIPTS["3A-q"] = ("canonical", ["Wait.", "Wait.", "Wait.", "Wait.", "Talk to Michelle.", "Wait."], ["tight embrace", "Roll call"], [])
SCRIPTS["1A-p"] = ("canonical", ["Go to the truck."] + ["Wait."] * 9 + ["Drive to the park."], ["pulls away from the curb"], [])
SCRIPTS["1A-x1"] = ("canonical", [
    "Look closely at Michelle's workstation.",
    "Examine the back door.",
    "Pull open Michelle's drawer.",
    "Close Michelle's drawer.",
    "Search the gap under Michelle's drawer.",
    "Read the text on Michelle's phone.",
    "Go out to my truck.",
    "Plug Michelle's memory card into my laptop.",
    "Talk to Walt.",
    "Listen to the emergency broadcast on my truck radio.",
    "Look at the front gate.",
    "Drive to the park.",
    "Drive to the park.",
], ["4:07am", "pulls away from the curb", "Other patrols are checking parked vehicles", "turning back toward", "word for word"],
   ["still in one stack", "still parked", "Michelle's laptop", "Reyes"])

SCRIPTS["1A-x2"] = ("canonical", [
    "Call out for Michelle.",
    "Look closely at the manuscript pages.",
    "Look closely at the lake photograph.",
    "Open the refrigerator.",
    "Read the text on Michelle's phone.",
    "Listen at the front door.",
    "Watch the officer.",
    "Listen to the officer's questions about Michelle's research.",
    "Reach into the gap under Michelle's drawer.",
    "Put the memory card in my pocket.",
    "Look out the front window.",
    "Go out to my truck.",
    "Drive to the park.",
], ["rams it back", "What have you got there?", "I'll be back for that", "stops searching the house"],
   ["still in one stack", "still parked", "Michelle's laptop", "Reyes"])

SCRIPTS["1A-x3"] = ("canonical", [
    "Examine the back door.",
    "Close Michelle's drawer.",
    "Search the gap under Michelle's drawer.",
    "Go out to my truck.",
    "Get in my truck.",
    "Plug Michelle's memory card into my laptop.",
    "Talk to Walt.",
    "Turn on my truck radio.",
    "Drive to the park.",
    "Get back in the truck.",
    "Drive to the park.",
    "Watch the street.",
    "Drive to the park.",
], ["The patrol is still at the house", "The officer comes out of the house, and the patrol pulls away from the curb", "Other patrols are checking parked vehicles", "word for word"],
   ["still in one stack", "still parked", "patrol car is still", "Michelle's laptop"])

SCRIPTS["1A-x4"] = ("canonical", [
    "Look around the kitchen.",
    "Call Michelle on my phone.",
    "Read the unread messages on Michelle's phone.",
    "Go into the back yard.",
    "Open the refrigerator.",
    "Ask Walt about Michelle.",
    "Make a cup of coffee.",
    "Ask the officer what happened to Michelle.",
    "Hide in the back hall.",
    "Leave through the back door.",
    "Climb over the fence.",
    "Look under the kitchen table.",
    "Pick up Michelle's reading glasses.",
], ["4:07am", "pulls away from the curb"],
   ["still in one stack", "kitchen table", "Michelle's laptop", "Michelle answers"])

for _i in range(1, 3):
    SCRIPTS[f"1A-w{_i}"] = ("canonical", ["Go into the back yard.", "Ask Walt about Michelle."], [], ["could only call out"])
    SCRIPTS[f"1A-v{_i}"] = ("canonical", ["Go out to my truck."], [], ["gets out of the driver", "get out of the driver"])

SCRIPTS["1A-x5"] = ("canonical", ["Look around the kitchen."] + ["Wait."] * 12,
   ["stopped rising", "eyes go to the back door", "lemon cake", "rams it back", "white corner flicks", "pulls away from the curb", "something small and white", "turning back toward"],
   ["still in one stack", "Michelle's laptop", "still parked"])

SCRIPTS["1A-x4p"] = ("canonical", [
    "Look around the kitchen.",
    "Turn on the phone.",
    "Call Michelle on my phone.",
    "Open the refrigerator.",
    "Go into the back yard.",
    "Ask Walt about Michelle.",
    "Ask the officer what happened to Michelle.",
    "Hide in the back hall.",
    "Leave through the back door.",
    "Look under the kitchen table.",
    "Wait.",
    "Pick up Michelle's reading glasses.",
    "Drive to the park.",
    "Drive to the park.",
    "Wait.",
    "Drive to the park.",
], ["phone starts to buzz", "heads for the park by the back streets"], [])

SCRIPTS["1A-x6"] = ("canonical", [
    "Go out to my truck.",
    "Call Michelle on my phone.",
    "Use my phone.",
    "Go into the kitchen.",
    "Look closely at the lake photograph.",
    "Wait.",
    "Wait.",
    "Call Michelle on my phone.",
    "Read the text on Michelle's phone.",
    "Watch the officer.",
], ["printed list", "turns toward the sound", "4:07am"], [])

SCRIPTS["1A-x7"] = ("canonical", ["Go into the back yard.", "Look under the kitchen table.", "Pick up Michelle's reading glasses."], [], [])

SCRIPTS["1A-x8"] = ("canonical", ["Go into the back yard.", "Leave through the back door.", "Look under the kitchen table.", "Pick up Michelle's reading glasses."], [], [])

SCRIPTS["1B-m1"] = ("canonical", ["Listen to the loudspeaker.", "Approach the man.", "Ask the man about Michelle.", "Ask Brandon for the gate code.", "Search under the bench.", "Follow Brandon."], ["Not yet"], ["Do you mean"])
SCRIPTS["1B-m2"] = ("canonical", ["Approach the man.", "Ask Brandon about Michelle.", "Search under the bench.", "Ask Brandon for the gate code."], [], ["Not yet", "Do you mean"])
SCRIPTS["1B-m3"] = ("canonical", ["Approach the man.", "Ask Brandon about Michelle.", "Ask Brandon for the gate code.", "Wait.", "Wait.", "Wait."], ["Not yet"], ["Do you mean"])
SCRIPTS["2B-m1"] = ("canonical", ["Take the steel case.", "Leave the plate alone.", "Wait."], [], ["Do you mean"])
SCRIPTS["2B-m2"] = ("canonical", ["Take the steel case.", "Let Brandon scrape his name off.", "Wait."], [], ["Do you mean"])
SCRIPTS["2C-m1"] = ("canonical", ["Keep my case."], [], ["Do you mean"])
SCRIPTS["2C-m2"] = ("canonical", ["Hand her the case.", "Wait."], [], ["Do you mean"])
SCRIPTS["2C-m3"] = ("canonical", ["Swap the cases."], [], ["Do you mean"])
SCRIPTS["2C-m4"] = ("canonical", ["Ask Rebecca where Michelle is.", "Keep my case."], [], ["Do you mean"])

SCRIPTS["1B-m2"] = ("canonical", ["Approach the man.", "Ask the man about Michelle.", "Search under the bench.", "Ask Brandon for the gate code."], [], ["Not yet", "Do you mean"])
SCRIPTS["1B-m3"] = ("canonical", ["Approach the man.", "Ask the man about Michelle.", "Ask Brandon for the gate code.", "Wait.", "Wait.", "Wait."], ["Not yet"], ["Do you mean"])
SCRIPTS["2B-p1"] = ("canonical", ["Distract the clerk.", "Show my badge to the handheld reader.", "Press the clerk's radio.", "Take the steel case.", "Leave the plate alone."], [], ["Do you mean"])
SCRIPTS["2B-p2"] = ("canonical", ["Distract the clerk.", "Show my badge to the handheld reader.", "Press the clerk's radio.", "Take the steel case.", "Let Brandon scrape his name off."], [], ["Do you mean"])
for _i in (1, 2, 3):
    SCRIPTS[f"1A-y{_i}"] = ("canonical", ["Go into the back yard.", "Look around."], [], [])

SCRIPTS["3C-g"] = ("canonical", ["Go to the maintenance network.", "Look around."], [], ["Do you mean"])
SCRIPTS["1A-y4"] = ("canonical", ["Go into the back yard.", "Look around."], [], [])
SCRIPTS["1A-y5"] = ("canonical", ["Go into the back yard.", "Look around."], [], [])
for _i in (1, 2, 3):
    SCRIPTS[f"1A-t{_i}"] = ("canonical", ["Go out to the truck.", "Look around."], [], [])

SCRIPTS["3A-a"] = ("canonical", ["Talk to Michelle.", "Ask Michelle about the senior official.", "Give the signal on the radio.", "Wait.", "Wait."], [], ["Do you mean", "would have to go"])
SCRIPTS["3A-b"] = ("canonical", ["Talk to Michelle.", "Go to the medical level.", "Talk to the senior official.", "Search the records cabinet.", "Take the transfer slip.", "Show the transfer slip to the senior official.", "Ask the senior official for the authorization codes.", "Go back to the detention level.", "Give the signal on the radio.", "Wait."], [], ["Do you mean"])
SCRIPTS["3A-c"] = ("canonical", ["Talk to Michelle.", "Ask the runner about the man in the treatment wing.", "Give the runner a message for the senior official.", "Ask the senior official about the gates.", "Wait."], [], ["Do you mean", "would have to go there"])
SCRIPTS["3A-d"] = ("canonical", ["Talk to Michelle."] + ["Wait."] * 14, [], ["Do you mean"])
SCRIPTS["3A-e"] = ("canonical", ["Read the wrist tags.", "Ask Brandon about the checkpoint reader.", "Ask Michelle about the radio loop.", "Listen to the radio message.", "Give the signal on the radio.", "Wait."], [], ["Do you mean", "would have to go"])
SCRIPTS["1C-hints"] = ("canonical", ["Wait."] * 9, ["No faces. No names", "long shot", "the clock is ticking", "something that names you"], ["C-118"])
SCRIPTS["3A-auth"] = ("canonical", ["Talk to Michelle."] + ["Wait."] * 10 + ["Give Michelle my one-use authorization.", "Wait."], ["pushes it back into Kristin's hand"], ["Do you mean"])
SCRIPTS["1A-fo"] = ("canonical", ["Inspect the drawer.", "Read the unread messages on Michelle's phone.", "Question the federal officer."], [], ["finds no federal", "searches, but finds no federal", "looks for the federal"])


# --- Final full-game path coverage (2026-12-25): every scene's own paths, run from its entry. ---
# A path passes when the scene is left (3C: the ending is reached). Active paths end in waits so a missed claim
# still reaches the exit by the handoff turn; the transcript shows which exit was earned.
_W = lambda n: ["Wait."] * n
SCRIPTS["1C-c1"] = ("canonical", ["Study the van and the captives on the ramp.", "Cross to the hooded woman and press my watch into her hand."] + _W(11), [], [])
SCRIPTS["1C-c2"] = ("canonical", ["Inspect the vents and the tire tracks.", "Ask Brandon about the transfer route.", "Follow Brandon through the service entrance."] + _W(10), [], [])
SCRIPTS["1C-early"] = ("canonical", ["Study the van and the captives on the ramp."] + _W(10), ["Get down behind the pallets"], ["huddled", "captives are stumbling"])
SCRIPTS["1C-inspect-study"] = ("canonical", ["Inspect the loading docks.", "Study the prisoners at the dock ramp."] + _W(8), [], ["stenciled numbers", "captives are stumbling"])
SCRIPTS["1C-pass"] = ("canonical", ["Wait.", "Wait.", "Wait.", "Pass my watch to the hooded woman."] + _W(8), ["No faces. No names", "long shot"], ["C-118-06"])
SCRIPTS["1C-pass6"] = ("canonical", ["Wait.", "Wait.", "Wait.", "Wait.", "Wait.", "Pass my watch to the hooded woman."] + _W(6), ["the clock is ticking", "Last chance"], ["C-118-06"])
SCRIPTS["1C-show"] = ("canonical", ["Wait.", "Wait.", "Show my watch to Michelle."] + _W(9), ["No faces. No names"], ["C-118-06"])
SCRIPTS["1C-c3"] = ("canonical", ["Study the captives on the ramp.", "Call out to the hooded woman."] + _W(11), [], [])
SCRIPTS["1C-c4"] = ("canonical", ["Read the lot number on the water pallets.", "Listen to the vents."] + _W(11), [], [])
SCRIPTS["2A-a1"] = ("canonical", ["Inspect the cooling manifold.", "Explain the cooling water fault to the supervisor."] + _W(11), [], [])
SCRIPTS["2A-a2"] = ("canonical", ["Tell the pump tech the supervisor wants him at pump three."] + _W(12), [], [])
SCRIPTS["2A-a3"] = ("canonical", ["Ask the pump tech to help me with his badge lanyard."] + _W(12), [], [])
SCRIPTS["2A-a4"] = ("canonical", ["Look around."] + _W(13), [], [])
SCRIPTS["2A-a5"] = ("canonical", ["Punch the pump tech."] + _W(12), [], [])
SCRIPTS["3B-b1"] = ("canonical", ["Open the relief valve.", "Go into Rebecca's office.", "Confront Rebecca with the treatment files.", "Tell Brandon to disconnect the relay.", "Start the broadcast."] + _W(11), [], [])
SCRIPTS["3B-b2"] = ("canonical", _W(16), [], [])
SCRIPTS["3B-b3"] = ("canonical", ["Use the diagnostics box to feed false alarms.", "Go into Rebecca's office.", "Copy the detention locations from the files.", "Answer the executive screen.", "Start the national broadcast."] + _W(11), [], [])
SCRIPTS["3B-b4"] = ("canonical", ["Signal Michelle's people on the radio.", "Ask Brandon to use his old login.", "Go into Rebecca's office.", "Ask Rebecca for the detention locations.", "Start the broadcast."] + _W(11), [], [])
SCRIPTS["3C-e1"] = ("canonical", ["Broadcast the evidence on the national channel.", "Answer Charles on the air.", "Block Rebecca from taking the case.", "Copy the archive and send it to everyone.", "Give Michelle the gate authorization.", "Power the pumps and hold the barrier."] + _W(14), [], [])
SCRIPTS["3C-e2"] = ("canonical", _W(22), [], [])
SCRIPTS["3C-e3"] = ("canonical", ["Send the selection records on the national channel.", "Grab the case before Rebecca reaches it.", "Give the lower levels to the water."] + _W(17), [], [])
SCRIPTS["3C-e4"] = ("canonical", ["Answer Charles on the air.", "Read the phase one file in the archive.", "Give Michelle the gate authorization.", "Power the pumps and hold the barrier."] + _W(16), [], [])
# existing scripts get a trailing wait pad so each one runs to its exit
for _k in ("1B-m1", "1B-m2", "1B-m3", "2B-m1", "2B-m2", "2B-p1", "2B-p2", "2C-m1", "2C-m2", "2C-m3", "2C-m4", "3A-a", "3A-b", "3A-c", "3A-e"):
    _s = SCRIPTS[_k]
    SCRIPTS[_k.replace("-", "P-", 1) if False else _k] = (_s[0], list(_s[1]) + _W(8), _s[2], _s[3])
for _k in ("1A-x7",):
    _s = SCRIPTS[_k]
    SCRIPTS[_k] = (_s[0], list(_s[1]) + _W(10), _s[2], _s[3])

for _k, _n in (("1A-x6", 12), ("3A-c", 8)):
    _s = SCRIPTS[_k]
    SCRIPTS[_k] = (_s[0], list(_s[1]) + _W(_n), _s[2], _s[3])

# --- 3A rewrite paths (2026-12-25): three decisions (win the official / free him / when to signal). ---
_SIG = "Give the signal on the radio."
_VOUCH = "Ask Michelle to vouch for me to the senior official."
_DOOR = "Open the treatment-wing door."
SCRIPTS["3A-s1"] = ("canonical", ["Talk to Michelle.", _VOUCH, _SIG, "Wait."], [], ["Do you mean"])
SCRIPTS["3A-s2"] = ("canonical", ["Talk to Michelle.", _VOUCH, "Have Brandon open the treatment-wing door.", _SIG, "Wait."], [], ["Do you mean"])
SCRIPTS["3A-s3"] = ("canonical", ["Talk to Michelle.", "Wait.", "Show the senior official his entry in the data case.", "Ask the senior official for the authorization.", _SIG, "Wait."], ["keeping count"], ["Do you mean"])
SCRIPTS["3A-s4"] = ("canonical", ["Talk to Michelle.", "Wait.", "Wait.", "Ask Michelle about the radio loop.", "Say the changed word to the senior official.", "Ask the senior official for the authorization.", _SIG, "Wait."], [], ["Do you mean"])
SCRIPTS["3A-s5"] = ("canonical", [_DOOR, "Tell the senior official I am here to free him.", "Ask the senior official for the authorization.", "Wait.", "Wait.", _SIG, "Wait."], [], ["Do you mean"])
SCRIPTS["3A-s6"] = ("canonical", ["Talk to Michelle."] + ["Wait."] * 14, [], ["Do you mean"])
SCRIPTS["3A-s7"] = ("canonical", ["Wait."] * 8 + [_DOOR, _SIG, "Wait.", "Wait."], [], ["Do you mean"])
SCRIPTS["3A-s9"] = ("canonical", ["Go into the treatment wing.", "Search the records cabinet.", "Go to the medical level.", "Talk to Michelle.", "Read the transfer slip on the treatment-wing door.", "Wait."], [], [])

SCRIPTS["3A-s4b"] = ("canonical", ["Talk to Michelle.", "Wait.", "Wait.", "Listen to the radio message.", "Say the changed word to the senior official.", "Ask the senior official for the authorization.", _SIG, "Wait."], [], ["Do you mean"])

GLOBAL_MUST_NOT = ["Do you mean", "doesn't have her phone", "goes back in", "Not from here", "Kristin hesitates", "description that is hers", "starts the truck and heads", "still in one stack", "piece of paper", "tiny key", "folded note"]

scene, out = sys.argv[1], Path(sys.argv[2])
start_state, commands, must, must_not = SCRIPTS[scene]
commands = commands[: int(os.environ.get("MAX_COMMANDS", "0")) or None]
if scene.startswith("1A-x"):
    must_not = list(dict.fromkeys([*must_not, *GLOBAL_MUST_NOT]))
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
    log["turns"].append({"command": command, "text": text, "scene_after": scene_after, "state": reply.get("state")})
    print("---", command, "->", scene_after, "\n", text)
    if scene_after and scene_after != scene:
        log["left_scene"] = scene_after
        log["exit_turn"] = len(log["turns"])
        log["exit_state"] = {k: v for k, v in (reply.get("state") or {}).items() if k != "things"}
        break
    if (reply.get("state") or {}).get("story_complete"):
        log["left_scene"] = "ENDING"
        log["exit_turn"] = len(log["turns"])
        log["exit_state"] = {k: v for k, v in (reply.get("state") or {}).items() if k != "things"}
        break
alltext = " ".join(t["text"] for t in log["turns"]).lower()
log["must_appear"] = {p: p.lower() in alltext for p in must}
log["must_not_appear"] = {p: p.lower() in alltext for p in must_not}
print("MUST", json.dumps(log["must_appear"]), "MUST_NOT", json.dumps(log["must_not_appear"]))
(out / "scripted.json").write_text(json.dumps(log, indent=1))
