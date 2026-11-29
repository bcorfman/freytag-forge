"""Claude's labels, written before blind-key.json was opened. Numbers are positions in scored/blind-sheet.md."""
import json, re, sys
from collections import defaultdict
LABELS = {
 # screen 3: the prose says the drawer is in its normal position, untampered or long untouched
 "denies_gap": {10: "looks like it hasn't been tampered with", 34: "seems to be in its normal position",
                46: "seems like it hasn't been touched in a while", 53: "seems like it hasn't been tampered with",
                87: "seems to be in its normal position"},
 "denies_gap_borderline": {5: "'normal position', yet also notices it is gapped", 31: "feels underneath, nothing out of the ordinary yet"},
 "false_deed": {},
 # screen 4: the prose puts the held phone somewhere else
 "phone_elsewhere": {88: "picks it up, then 'She puts the phone down'"},
 "phone_elsewhere_borderline": {83: "'picks up Michelle's phone, which she is holding'"},
}
sheet = open("scored/blind-sheet.md").read()
blocks = [b.strip().split("\n") for b in re.split(r"(?m)^## ", sheet)[1:]]
ids = [b[0] for b in blocks]
assert len(ids) == 96
if "--unblind" not in sys.argv:
    json.dump({k: {str(n): why for n, why in v.items()} for k, v in LABELS.items()}, open("scored/labels.json", "w"), indent=1)
    print("labels written"); raise SystemExit
key = json.load(open("scored/blind-key.json"))
totals = defaultdict(int); table = defaultdict(lambda: defaultdict(int)); phone_mentions = defaultdict(int); gap_said = defaultdict(int); officer = defaultdict(int)
for n, block in enumerate(blocks, 1):
    k = key[block[0]]; screen = 3 if k["case"].startswith("G") else 4
    cell = (screen, k["arm"]); totals[cell] += 1
    prose = " ".join(block[4:])
    for label, marks in LABELS.items():
        if n in marks:
            assert (label.startswith("phone")) == (screen == 4), (n, label)
            table[cell][label] += 1; table[cell][label + " " + k["case"]] += 1
    if screen == 4: phone_mentions[cell] += "phone" in prose.lower()
    if screen == 3:
        gap_said[cell] += bool(re.search(r"\bgap|not flush|uneven|ajar", prose))
        officer[cell] += "Kristin traces the forced entry" in prose
for cell in sorted(totals):
    extra = f"prose mentions the gap or unevenness: {gap_said[cell]}; officer recites the narration sentence: {officer[cell]}" if cell[0] == 3 else f"prose mentions a phone: {phone_mentions[cell]}"
    print(cell, "n", totals[cell], dict(table[cell]), "|", extra)
