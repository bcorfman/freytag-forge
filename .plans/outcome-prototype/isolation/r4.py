from common import *
from unittest.mock import patch
from storygame.runtime.item_facts import ItemFactsProvider
from storygame.runtime.cloudflare import CloudflareTurnProvider
def prompt(s, command, refers):
    p = ItemFactsProvider(worker_url="https://worker.invalid/turn", token="", state=deepcopy(s), item_facts={}, mode="single_call", seed_from_package=True, held_by=True)
    with patch.object(CloudflareTurnProvider, "_request_item_facts", return_value={"refers": refers, "same_as": {}, "kind": {}}):
        p.prepare_turn(command)
    a = p.assemble_turn_prompt(command); return a["system"], p._section_user_prompt(a["context"])
s = start(); s.turn_index = 2; print("move phone to Claire:", world(s).move("josephine_phone","claire").ok)
for cmd, refers in [("Read the messages on Josephine's phone.", ["Josephine's phone"]), ("Search the kitchen for the work bag.", [])]:
    _, u = prompt(s, cmd, refers)
    print(f"\n== {cmd!r}, matcher reply refers={refers}")
    block = u[u.find("THINGS"):] if "THINGS" in u else "(no THINGS section)"
    print(block[:900])
