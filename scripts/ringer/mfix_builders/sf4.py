from common import *
FILES = ["storygame/story_source/variables.py"]
SPEC = r'''TASK SF4 (owner-approved 2026-12-15, screenplay-form 1C trial, decisions 1, 2, 6B, 9): move 1C's shared phrases into scene `lines`, and every mention of what carries the captives' numbers into the catalog term block `number_carrier`, using the APPROVED 6B phrasings. Story source is edited ONLY with the story CLI (`.venv/bin/python -m storygame.story_cli --story continuity-initiative set <address> <value>`; for long text call it from a Python subprocess with a list of arguments so no shell quoting touches the text). Before each `set`, run `show` on the address (or `set` on a scratch copy) to confirm the address; when a match-file list cannot be addressed by index, set the whole list. No code file changes. Requires SF3 (scene lines), SF3B (catalog terms) and SF3C (`captive_numbers`) to be in HEAD.
STEP 1, the term block:
set catalog:terms.number_carrier '{one: blanket, many: blankets, marking: stenciled a hand high across the upper back, cover: under the fold of the raised hood, reveal: "her hood slides off, and her blanket spreads flat across her shoulders", shown_name: stenciled numbers, short_name: stencils}'
STEP 2, scene lines in 1C (set scene:1C.lines.<id> '<text>'), texts EXACTLY:
- warning_1c: the whole sentence that today ends V, B-r1 and B-r2, from `$theorist says, "Every guard is on the ramp.` through `we lose the entrance."` (copy it byte for byte from the current source of beat van_arrives_1c).
- van_unload_1c: A transfer van backs up to the top of the dock ramp. Guards walk captives out of it and down toward the service level: long grey sleeves, grey blankets, hoods up, groggy but alive. Each $number_carrier.one has a number $number_carrier.marking, $number_carrier.cover. At the top of the ramp one captive stumbles; $number_carrier.reveal under the floodlight: $designation_group-06. Right behind her walks a hooded woman, head down, her own number hidden the same way. $player checks her watch without thinking.
- stumble_06_1c: one stumbling captive's $number_carrier.one reads $designation_group-06
STEP 3, texts that use the lines (exact source values):
- beat van_arrives_1c say[0].text: An engine growls beyond the loading docks, and $theorist pulls $player down behind the water pallets. $lines.van_unload_1c $lines.warning_1c
- sl_1c_b r1 text: $lines.van_unload_1c $lines.warning_1c
- sl_1c_b r2 text: $player searches the ramp for $friend. The captives come down it in long grey sleeves and grey blankets, hoods up, groggy but alive, every face turned to the concrete. Each number sits $number_carrier.cover. Near the top one captive stumbles. For a moment $number_carrier.reveal under the floodlight: $designation_group-06. The woman right behind her keeps her hood up and her head down. $player's hand goes to her watch. $lines.warning_1c
- sl_1c_b r1 says: Guards walk living, sedated captives down the dock ramp; $lines.stumble_06_1c.
- sl_1c_b r2 says: $player searches the captives on the ramp for $friend; $lines.stumble_06_1c, and a hooded woman walks right behind her.
STEP 4, the other hide-and-show records (replace exactly the quoted source sentence; keep the rest of each value):
- scene brief: "Her blanket is stenciled $friend_designation." -> "Her $number_carrier.one carries $friend_designation, $number_carrier.marking." and "whose blanket number may match" -> "whose $number_carrier.one number may match"
- outline 1C.2 details[2]: "stenciled numbers hidden under raised hoods" -> "numbers $number_carrier.marking, $number_carrier.cover"; details[3]: "whose blanket reads" -> "whose $number_carrier.one reads"
- outline 1C.2 prose: "Each blanket has a number stenciled a hand high across the upper back, and the raised hood folds down over it, so from behind the water pallets $player can read none of them." -> "Each $number_carrier.one has a number $number_carrier.marking, $number_carrier.cover, so from behind the water pallets $player can read none of them."; "Her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: $designation_group-06." -> "$number_carrier.reveal.cap under the floodlight: $designation_group-06."; "A guard hauls her up and the hood goes back over it." -> "A guard hauls her up, and the number is hidden again."; "Her own number stays under her hood, and her face never shows." -> "Her own number stays hidden the same way, and her face never shows."
- placement captive_numbers text: "on each captive's $number_carrier.one, $number_carrier.marking, $number_carrier.cover"
- sl_1c_b guidance.pressure_role: "one stenciled number laid bare by a stumble" -> "one number laid bare by a stumble"
- catalog captive_numbers: name "$number_carrier.shown_name"; scoped_aliases ["$number_carrier.short_name", "$number_carrier.one numbers", "numbers"]
STEP 5, the remaining plain-noun mentions (only the carrier word changes):
- fact designation_compared purpose: "the blanket numbers" -> "the $number_carrier.one numbers"
- sl_1c_b notes.possible_realizations: "one blanket number shows" -> "one $number_carrier.one number shows"; notes.protected_boundary: "one readable blanket," -> "one readable $number_carrier.one," and "the blankets run in order" -> "the $number_carrier.many run in order"
- sl_1c_h notes.participants: "The one readable blanket number" -> "The one readable $number_carrier.one number"; notes.possible_realizations: "against the blankets." -> "against the $number_carrier.many."; notes.protected_boundary: "whether the blankets run in order" -> "whether the $number_carrier.many run in order"; r1 intent: "the stumbling captive's blanket" -> "the stumbling captive's $number_carrier.one"
- 1C.match.yaml: in k_sl_1c_b_r1 action_evidence "blankets" -> "$number_carrier.many"; in the leak_terms of k_sl_1c_b_r1, k_sl_1c_b_r2 and k_sl_1c_c_reach_her, "blankets in order" -> "$number_carrier.many in order" and "blankets in sequence" -> "$number_carrier.many in sequence"; in k_sl_1c_h_r1 action_evidence "blanket numbers" -> "$number_carrier.one numbers" and "stencils" -> "$number_carrier.short_name".
- Leave the clothing phrase "grey blankets" literal everywhere.
STEP 6: `.venv/bin/python -m storygame.runtime.entry_snapshots write`, then `.venv/bin/python -m storygame.runtime.sync_derived`. Then update tests/test_delivery_echo.py: its pinned outline detail "stenciled numbers hidden under raised hoods" becomes "numbers stenciled a hand high across the upper back, under the fold of the raised hood" (no other change there).
EXACT NEW TESTS (names exact) in tests/test_richer_1c.py (an existing file; no shard row needed). Write them FIRST and see each fail on its assertion; say what the first failure was; each must run under 10 s.
- test_1c_shared_lines_resolve_to_the_texts_they_replaced: story_text("beat:van_arrives_1c.say[0].text") ends with story_text of the resolved warning (read the line through the package or resolve the source line); the resolved sl_1c_b r1 text equals resolved van_unload_1c + " " + resolved warning_1c; the raw text of scenes/1C.yaml contains "$lines.warning_1c" exactly 3 times.
- test_1c_hide_and_show_texts_read_as_approved: the resolved V text contains "Each blanket has a number stenciled a hand high across the upper back, under the fold of the raised hood. At the top of the ramp one captive stumbles; her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: C-118-06. Right behind her walks a hooded woman, head down, her own number hidden the same way."; the resolved B-r2 text contains "Each number sits under the fold of the raised hood. Near the top one captive stumbles. For a moment her hood slides off, and her blanket spreads flat across her shoulders under the floodlight: C-118-06."; the resolved placement text of captive_numbers == "on each captive's blanket, stenciled a hand high across the upper back, under the fold of the raised hood".
- test_1c_has_no_literal_carrier_word_outside_the_clothing_phrase: in the raw text of scenes/1C.yaml every case-insensitive match of "blanket" is inside "grey blankets" and there is no "stencil"; the raw scenes/1C.match.yaml contains neither "blanket" nor "stencil"; the raw catalog record of captive_numbers contains neither.
- test_one_carrier_edit_rewrites_every_carrier_text: on a copy of the source tree, `set catalog:terms.number_carrier` to {one: wristband, many: wristbands, marking: printed along the inside of the band, cover: under the cuff of the long sleeve, reveal: "her sleeve rides up, and her wristband shows", shown_name: printed numbers, short_name: bands}; compile; none of the resolved V, B-r1, B-r2, outline 1C.2 prose and details, captive_numbers placement text, brief, captive_numbers name and aliases, k_sl_1c_h_r1 action evidence and k_sl_1c_b_r1 leak terms contains "stencil", and none contains "blanket" except inside "grey blankets"; the resolved V contains "wristband".
Edit only: data/stories/continuity-initiative/source/catalog.yaml, scenes/1C.yaml and scenes/1C.match.yaml (through the CLI), data/stories/continuity-initiative/entry/1C.json and entry/fingerprint.json (regenerated), tests/test_richer_1c.py and tests/test_delivery_echo.py. No code, plan or other file.
''' + "\n" + impact(FILES, ["number_carrier", "blanket_stencils", "captive_numbers"])
names = ["test_1c_shared_lines_resolve_to_the_texts_they_replaced", "test_1c_hide_and_show_texts_read_as_approved", "test_1c_has_no_literal_carrier_word_outside_the_clothing_phrase", "test_one_carrier_edit_rewrites_every_carrier_text"]
CHECK = r'''bad=$(git status --porcelain -- storygame scripts packages .plans || true)
[ -z "$bad" ] || { echo "no code or plan file may change: $bad"; exit 1; }
rm -rf $W/head && mkdir -p $W/head && git archive HEAD data | tar -x -C $W/head
cat > $W/dump.py <<'EOF'
import sys
from pathlib import Path
from storygame.story_package.loader import load_story_package
sys.stdout.write(load_story_package(Path(sys.argv[1])).model_dump_json())
EOF
$PY $W/dump.py $W/head/data/stories/continuity-initiative > $W/out/head.json
$PY $W/dump.py data/stories/continuity-initiative > $W/out/now.json
$PY - $W/out/head.json $W/out/now.json <<'EOF'
import sys
head = open(sys.argv[1], encoding="utf-8").read()
now = open(sys.argv[2], encoding="utf-8").read()
pairs = [
    ("Her blanket is stenciled C-118-07.", "Her blanket carries C-118-07, stenciled a hand high across the upper back."),
    ("stenciled numbers hidden under raised hoods", "numbers stenciled a hand high across the upper back, under the fold of the raised hood"),
    ("Each blanket has a number stenciled a hand high across the upper back, and the raised hood folds down over it, so from behind", "Each blanket has a number stenciled a hand high across the upper back, under the fold of the raised hood, so from behind"),
    ("A guard hauls her up and the hood goes back over it.", "A guard hauls her up, and the number is hidden again."),
    ("Her own number stays under her hood, and her face never shows.", "Her own number stays hidden the same way, and her face never shows."),
    ("stenciled a hand high across the upper back of each captive's blanket, where the raised hood folds down over it", "on each captive's blanket, stenciled a hand high across the upper back, under the fold of the raised hood"),
    ("Each blanket has a number stenciled across the upper back, and every raised hood folds down over it. At the top of the ramp one captive stumbles; her hood slides off and her blanket spreads flat under the floodlight:", "Each blanket has a number stenciled a hand high across the upper back, under the fold of the raised hood. At the top of the ramp one captive stumbles; her hood slides off, and her blanket spreads flat across her shoulders under the floodlight:"),
    ("head down, her own number under the fold.", "head down, her own number hidden the same way."),
    ("Their stenciled numbers sit under the folds of their hoods. Near the top one captive stumbles, and for a moment her blanket lies flat under the floodlight:", "Each number sits under the fold of the raised hood. Near the top one captive stumbles. For a moment her hood slides off, and her blanket spreads flat across her shoulders under the floodlight:"),
    ("one stenciled number laid bare by a stumble", "one number laid bare by a stumble"),
]
for old, new in pairs:
    assert old in head, f"approved source sentence not found in the HEAD package: {old[:60]}"
    head = head.replace(old, new)
assert head == now, "the compiled package differs by more than the approved 6B sentence replacements"
print("package equals HEAD plus exactly the approved replacements")
EOF
$PY - $W/head/data/stories/continuity-initiative/entry data/stories/continuity-initiative/entry <<'EOF'
import sys
from pathlib import Path
head, now = Path(sys.argv[1]), Path(sys.argv[2])
for path in sorted(head.glob("*.json")):
    if path.name in {"fingerprint.json", "1C.json"}:
        continue
    assert (now / path.name).read_bytes() == path.read_bytes(), f"entry/{path.name} changed"
print("entry snapshots other than 1C unchanged")
EOF
''' + DRY_SAME + r'''timeout 400 $PY -m storygame.runtime.sync_derived --check > $W/out/sync.log 2>&1 || { cat $W/out/sync.log; echo "sync_derived --check must be clean"; exit 1; }
timeout 120 $PY -m storygame.story_cli --story continuity-initiative fmt --check > $W/out/fmt.log 2>&1 || { cat $W/out/fmt.log; exit 1; }
timeout 120 $PY -m storygame.story_cli --story continuity-initiative names --check > $W/out/names.log 2>&1 || { cat $W/out/names.log; exit 1; }
timeout 600 $PY -m pytest -q -p no:cacheprovider -n 8 tests/test_richer_1c.py tests/test_delivery_echo.py tests/test_1c_clock.py tests/test_1c_offers.py tests/test_continuity_1c_incident.py tests/test_entry_snapshots.py tests/test_world_placements.py tests/test_late_scene_repro.py > $W/out/wide.log 2>&1 || { tail -30 $W/out/wide.log; exit 1; }
'''
allowed = "^data/stories/continuity-initiative/source/catalog\\.yaml$|^data/stories/continuity-initiative/source/scenes/1C(\\.match)?\\.yaml$|^data/stories/continuity-initiative/entry/(1C|fingerprint)\\.json$|^tests/test_richer_1c\\.py$|^tests/test_delivery_echo\\.py$"
write("sf4", manifest("sf4", SPEC, CHECK, allowed, "1C uses scene lines and the number_carrier term with the approved 6B phrasings; the package equals HEAD's plus exactly the approved sentence replacements; frozen requests byte-identical; sync_derived, fmt and names checks clean.", names, 3600, 8))
