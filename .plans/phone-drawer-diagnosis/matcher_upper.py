from storygame.runtime.candidate_matcher import _matches_all
from storygame.story_package.loader import load_story_package
from storygame.story_package.default_root import default_package_root
p = load_story_package(default_package_root())
clues = [k for k in p.knowledge.knowledge if getattr(k, "action_evidence", None) and k.delivery_text]
print(f"(upper bound: all {len(clues)} clues with exact-match evidence in every scene, ignoring whether each was available)")
for cmd, owner in [("Search for Josephine's work bag and any clue to where she went.", "Josephine's phone"),
    ("Ask the senior official about the gate codes.", "Dr. Josephine Castillo"), ("Watch the processing line for Josephine.", "Daniel Voss"),
    ("head out to the truck", "drawer"), ("say what the card is to the officer", "drawer"),
    ("Tell the prisoners to start the uprising at the checkpoints.", "checkpoint reader"),
    ("Explain the pressure fault and the ventilation problem to the supervisor.", "return line")]:
    without = {k.id for k in clues if _matches_all(k.action_evidence, cmd)}
    with_ = {k.id for k in clues if _matches_all(k.action_evidence, f"{cmd} {owner}")}
    gained = sorted(with_ - without)
    print(f"{cmd[:60]:60} +{owner:22} newly matching: {gained or 'none'}")
