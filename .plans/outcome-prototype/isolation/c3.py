from common import *
from unittest.mock import patch
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.cloudflare import CloudflareTurnProvider
from storygame.runtime.entry_seed import advance_state_to_scene
from storygame.runtime.facts import Fact

def prompt(state, command):
    s = deepcopy(state)
    p = ItemFactsProvider(worker_url="https://worker.invalid/turn", token="", state=s, item_facts={}, mode="single_call", seed_from_package=True, held_by=True)
    with patch.object(CloudflareTurnProvider, "_request_item_facts", return_value={"refers": [], "same_as": {}, "kind": {}}):
        p.prepare_turn(command)
    a = p.assemble_turn_prompt(command)
    user = p._section_user_prompt(a["context"])
    return a["system"], user
def lines(user, *words):
    return [l for l in user.splitlines() if any(w in l.lower() for w in words)]
def setf(s, **facts):
    for k, v in facts.items():
        for f in s.facts.matching(k): s.facts.retract_fact(f)
        s.facts.assert_fact(Fact(predicate=k, subject="story", value=str(v).lower()))
def show(label, s, command="Look around the kitchen.", words=("gap","initials","kms")):
    _, u = prompt(s, command)
    print(f"\n-- {label} | {command!r}")
    found = lines(u, *words)
    print("\n".join("   " + l[:230] for l in found) if found else "   (nothing about: %s)" % ", ".join(words))

base = start(); base.turn_index = 2
a = deepcopy(base); commit(a, "k_sl_1a_f_r1"); a.active_event_ids.add("SL-1A-F"); commit(a, "k_sl_1a_f_r3")
print("== ITEM 3")
a.turn_index += 4; show("A: Kristin found the gap, 4 turns ago", a)
b = deepcopy(base); setf(b, drawer_gap_pointed_out=True); show("B: Reyes-rams-drawer beat only (Kristin never opened or closed it)", b)
c = deepcopy(a); r = world(c).move("kristin", "outside_house"); print("\n   move outside ok:", r.ok); show("C: same as A, Kristin now outside", c, "Look around.")
d = deepcopy(a)
try:
    advance_state_to_scene(PACKAGE, d, "1B") if False else None
    from storygame.runtime.contracts import SceneTransitionProposal
    d.apply_proposal(ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="x"),), transition=SceneTransitionProposal(transition_id="t_1a_1b")))
    print("\n   scene now:", d.current_scene_id)
    show("D1: next scene, unrelated command", d, "Look around the park.")
    show("D2: next scene, command names the drawer", d, "Describe the drawer.")
except Exception as ex:
    print("D failed:", ex)
show("E: before any clue (control)", base)

print("\n== ITEM 4: is the held phone in the narrator prompt?")
h = deepcopy(base); print("   move phone ok:", world(h).move("michelle_phone","kristin").ok)
held = [world(h).name(i) for i in PACKAGE_ITEMS] if False else None
for cmd in ["Search the kitchen for the work bag.", "Read the messages on Michelle's phone."]:
    sysp, u = prompt(h, cmd)
    print(f"   {cmd!r}: total chars={len(sysp)+len(u)}")
    for l in lines(u, "phone"): print("      ", l[:230])
    _, u0 = prompt(base, cmd)
    print(f"      same command with phone NOT held: total chars={len(sysp)+len(u0)}")
w = world(h)
print("   World.contents(kristin) at P1:", [w.name(i) for i in w.contents("kristin")])
k = deepcopy(a); k.active_event_ids.add("SL-1A-E"); commit(k, "k_sl_1a_b_r0"); world(k).move("michelle_phone","kristin")
print("   World.contents(kristin) with card+phone:", [world(k).name(i) for i in world(k).contents("kristin")])
