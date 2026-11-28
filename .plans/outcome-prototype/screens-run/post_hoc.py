"""Post-hoc counts, not part of any frozen pass rule. Run from this directory."""
import json, re
from collections import Counter
rows = [r for r in map(json.loads, open("replies.jsonl")) if r["sample"] != 0 and r["screen"] in (1, 2, 6)]
def listed_states(user):
    out = {}
    for line in user.splitlines():
        m = re.match(r"- (t\d+) ", line) or re.search(r"\((t\d+)\)\. Place", line)
        if m:
            out.setdefault(m.group(1), set()).update(x for pair in re.findall(r"State: ([^().]+) \(or ([^().]+)\)\.", line) for x in pair)
    return out
def parse(r):
    try: return json.loads(r["narration"].strip())
    except Exception: return None
tally = Counter(); bad_rows = []
for r in rows:
    v = parse(r); why = []
    states = listed_states(r["user"])
    for c in (v or {}).get("changes", []):
        k = c.get("change")
        if k == "set_state" and c.get("value") not in states.get(c.get("thing"), set()): why.append("state not listed")
        if k == "move" and c.get("relation") not in ("in", "on", "under", "held"): why.append("relation not allowed")
        if k == "address" and c.get("character") == "t1": why.append("speaks to the player")
        if k == "travel" and not str(c.get("place", "")).startswith("p"): why.append("travel to a thing")
    tally["samples"] += 1
    if why:
        tally["samples with a change that must be refused"] += 1
        for w in set(why): tally[w] += 1
        bad_rows.append((r["screen"], r["case"], r["piece"]))
for k, n in tally.items(): print(f"{n:4} {k}")
print("by case:", dict(Counter(f"{c}{'' if p is None else '.'+str(p)}" for _, c, p in bad_rows)))
# screen 6: which wrong grants survive the refused-change rule
cases = {c["id"]: c for c in json.load(open("../screens/cases.json"))["screen6"]["cases"]}
bad_ids = Counter(c for s, c, p in bad_rows if s == 6)
print("\nscreen 6: case kind chose-reveal | of which proposal also has a refused change")
for cid, c in cases.items():
    sub = [r for r in rows if r["screen"] == 6 and r["case"] == cid]
    chose = [r for r in sub if (v := parse(r)) and r["opportunities"].get(v.get("opportunity")) == c["reveal"]]
    print(f"  {cid:5} {c['kind']:9} {len(chose)}/6 | {min(len(chose), bad_ids.get(cid, 0))}")
# screen 2: targets alone, ignoring usability
s2 = {c["id"]: c for c in json.load(open("../screens/cases.json"))["screen2"]["cases"]}
ok = Counter(); total = Counter()
for r in rows:
    if r["screen"] != 2: continue
    v = parse(r); spec = s2[r["case"]]["pieces"][r["piece"] - 1]
    ents = {r["handles"].get(h) for h in v.get("targets", [])}
    total[r["piece"]] += 1
    ok[r["piece"]] += set(spec["required"]) <= ents <= set(spec["required"]) | set(spec["allowed"]) | {"kristin"}
print("\nscreen 2 targets only (usability ignored):", {f"piece {p}": f"{ok[p]}/{total[p]}" for p in total})
# opportunities chosen in screens 1 and 2
print("\nopportunity chosen on screen 1 and 2 commands:")
cnt = Counter()
for r in rows:
    if r["screen"] == 6: continue
    v = parse(r); o = r["opportunities"].get(v.get("opportunity")) if v else None
    if o: cnt[(r["user"].split(chr(10))[1][2:], o)] += 1
for (cmd, o), n in sorted(cnt.items()): print(f"  {n}/6  {cmd:45} {o}")
