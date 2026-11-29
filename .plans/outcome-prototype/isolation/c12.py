from common import *
from storygame.runtime.command_split import split_command
from storygame.runtime.reveal_eligibility import explain_reveal
from storygame.runtime.fixed_refusal import fixed_refusal_text
print("== ITEM 1: does World alone refuse moving each fixed-like thing?")
s = start(); w = world(s); k = "claire"
declared = {i.id for i in PACKAGE.world.items if i.fixed}
ids = ["josephine_drawer","josephine_workstation","back_door","back_door_deadbolt","house_gate","truck_driver_seat","truck_passenger_seat","kitchen_calendar","workstation_chair","claire_truck","josephine_phone","josephine_tea_mug"]
for i in ids:
    ws = world(deepcopy(s)); r = ws.move(i, "claire")
    print(f"  {i:22} declared_fixed={i in declared!s:5} world_move_ok={r.ok!s:5} reason={getattr(r,'reason',None)}")
print("  all declared fixed in package:", sorted(declared))
print("  today's sentence:", fixed_refusal_text(PACKAGE, ("drawer",), False))
print("== ITEM 2a: split_command")
for c in ["Open the drawer and close it.","Pick up Josephine's phone and take the drawer with me.","Open the drawer, then feel under it.","Pick up the phone and read it.","Take Josephine's phone and search the kitchen.","Close the drawer and search beneath it.","Go out to the truck and open my laptop.","Pick up the mug and the reading glasses.","Open the drawer. Close it.","Grab the phone, read the messages and check the call log.","Look at the calendar before reading the manuscript pages.","Pull the drawer open to check inside.","Tell Frank to stay and watch the street.","Take the phone and then leave."]:
    print(f"  {c!r} -> {split_command(c)}")
print("== ITEM 2b: can a later piece's reveal be offered before the earlier piece commits?")
e = lambda st,kid: explain_reveal(st,"player",PACKAGE.knowledge_indexes.by_id[kid])
s = start(); s.turn_index = 2
print("  start: r3 (close->gap):", e(s,"k_sl_1a_f_r3").reason)
a = deepcopy(s); a.apply_proposal(proposal("k_sl_1a_f_r1"))
print("  after r1 (open): r3:", e(a,"k_sl_1a_f_r3").reason)
print("== ITEM 2c: two reveals from one command line")
for pair in [("k_sl_1a_f_r1","k_sl_1a_f_r3"),("k_sl_1a_j_r1","k_sl_1a_j_r3"),("k_sl_1a_f_r1","k_sl_1a_j_r1")]:
    for label, fn in [("one commit", lambda st: st.apply_proposal(proposal(*pair))),("two commits in order", lambda st:[st.apply_proposal(proposal(x)) for x in pair])]:
        t = deepcopy(s)
        try:
            fn(t); print(f"  {pair} {label}: applied")
        except Exception as ex:
            print(f"  {pair} {label}: FAILED {type(ex).__name__}: {str(ex)[:90]}")
    t=deepcopy(s)
    try: V.validate_effects(t, proposal(*pair)); print("     validator, together: ok")
    except Exception as ex: print("     validator, together:", str(ex)[:90])
    t.apply_proposal(proposal(pair[0]))
    print("     second after first:", e(t,pair[1]).reason)
