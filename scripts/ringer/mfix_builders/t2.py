from common import *
SPEC = r'''TASK (M4 fixes, owner-approved design: .plans/new-game-plan/step4-m-fixes-design.md section 3, read it first). Three parts. M3 work (draft_additions.py stemming, repair sentences, fallback_line) is already merged or being merged by another task: do not touch those pieces.

PART A, ENGINE: a repair must not lose a discovery. Today, when the model's first reply asks for a discovery handle and a repair is sent for an unrelated problem (for example a `bad_parent` on an addition hung on a phone), the repaired reply can drop the discovery even though the problems never named it, and the discovery is lost. Rule to build: when the first reply asked for a discovery handle, and none of the listed problems of the repair has a field that starts with "discovery", and the repaired reply's discovery is null or absent, the engine keeps the first reply's handle for the repaired reply. The review of the repaired reply still judges it as before. If a problem does name the discovery (for example `discovery_denied`), nothing is kept. Find the place where the repaired reply is parsed and judged (draft_repair.py, draft_judge.py, draft_turn.py) and build it there; the request sent to the model does not change.

PART B, STORY (story CLI only, then entry snapshots): give the item `friend_phone` the catalog description "$player has known its passcode for years." so the phone's row in the model's request carries it (check how an item description reaches the THINGS row of a request in storygame/runtime/draft_request.py; if the item's description is sent only for some things, use the existing field that reaches the row, and say which in your final message).

PART C, STORY (story CLI only, then entry snapshots): in scene 1A (data/stories/continuity-initiative/source/scenes/1A.yaml) the storylet SL-1A-L "The Walls of the Kitchen" has one variant r1 whose `earn_when` is "looks closely at the wall calendar, the photograph or the refrigerator". The lake photograph never earns it, because the listed thing is "lake photograph". Build:
 - r1 `earn_when` becomes "looks closely at the wall calendar".
 - a new variant r2 of SL-1A-L: `realization_id: SL-1A-L-R2`, a new unique `claim_id`, the same `commits` (lemon_cake_calendar_read: true), same `when`, `reach` [lake_photograph, kitchen_calendar], `entities`/`relevance` like r1, `earn_when`: "looks closely at the lake photograph", and `text`: "The photograph under the pear-shaped magnet shows the two of them laughing at a lake. Beside it, on the wall calendar, Saturday is circled in her handwriting: K, lemon cake. It is $player's birthday." Copy the other fields (intent, says, audience, voiceable, repeatable, helps_exit, from_outline) from r1, with `says` and `intent` reworded for the photograph. Use the story CLI (`story set`, `story new claim`, see `--help`; addresses look like `variant:SL-1A-L/r1`). Hand-editing YAML is not allowed.
 - IF the story CLI cannot add a second variant, or the loader refuses two variants committing the same fact, do NOT hand-edit and do not stop the task: instead set r1 `earn_when` to "looks closely at the wall calendar or the lake photograph", keep the rest of r1, and write in your final message exactly why the variant could not be added.

PART D, STORY (story CLI only): add "front hall" as another name (alias) of the place `friend_home` (the house), so a command naming the front hall binds to the house (see `story add-name --help` and `story set --help`; the player may have to go to the house first, that is the engine's job). Run `story names --check`.

TESTS (exact names, put them in existing test files near similar tests; fake model replies only, never a real call):
- test_repair_keeps_the_discovery_when_no_problem_names_it
- test_repair_drops_the_discovery_when_a_problem_names_it
- test_friend_phone_row_carries_the_passcode   (a 1A request lists the phone's row with "known its passcode for years")
- test_photograph_look_is_offered_the_calendar_reveal   (a 1A request for "Study the lake photograph closely." offers a reveal whose condition names the lake photograph; one for "Study the wall calendar closely." offers a reveal whose condition names the wall calendar; if you had to use the fallback, both conditions name both things)
- test_front_hall_names_the_house   (the name "front hall" binds to friend_home in 1A)
- test_photograph_reveal_text_is_player_visible   (a fake turn for "Study the lake photograph closely." whose first reply asks for that reveal publishes the reveal text with "lake" and sets lemon_cake_calendar_read)

''' + REFREEZE_SPEC
CHECK = r'''grep -qi "front hall" data/stories/continuity-initiative/source/catalog.yaml data/stories/continuity-initiative/source/scenes/*.yaml || { echo "front hall alias missing"; exit 1; }
grep -q "known its passcode for years" data/stories/continuity-initiative/source/catalog.yaml || { echo "phone description missing"; exit 1; }
grep -q "looks closely at the lake photograph\|lake photograph" data/stories/continuity-initiative/source/scenes/1A.yaml || { echo "photograph condition missing"; exit 1; }
.venv/bin/python -m storygame.story_cli --story continuity-initiative fmt --check > $W/out/fmt.log 2>&1 || { tail -20 $W/out/fmt.log; exit 1; }
.venv/bin/python -m storygame.story_cli --story continuity-initiative names --check > $W/out/names.log 2>&1 || { tail -20 $W/out/names.log; exit 1; }
before=$(git status --porcelain; git diff | md5sum)
.venv/bin/python -m storygame.runtime.entry_snapshots write > $W/out/snap.log 2>&1 || { tail -20 $W/out/snap.log; exit 1; }
after=$(git status --porcelain; git diff | md5sum)
[ "$before" = "$after" ] || { echo "entry snapshots were not rewritten after the story edits"; exit 1; }
''' + DRY_FROZEN
names=["test_repair_keeps_the_discovery_when_no_problem_names_it","test_repair_drops_the_discovery_when_a_problem_names_it","test_friend_phone_row_carries_the_passcode","test_photograph_look_is_offered_the_calendar_reveal","test_front_hall_names_the_house","test_photograph_reveal_text_is_player_visible"]
allowed="^storygame/runtime/|^tests/|^data/stories/continuity-initiative/|^\\.plans/new-game-plan/step4-run/dry/|^\\.plans/new-game-plan/step4-run/frozen-sha256\\.json$|^\\.plans/qualification/coverage-ledger\\.md$"
m = manifest("t2", SPEC, CHECK, allowed, "A repair keeps an unnamed discovery, the phone carries its passcode, the lake photograph earns the calendar reveal, all new tests pass and the frozen request files are rebuilt.", names, 3600)
write("t2", m)
