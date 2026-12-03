# Step 4 failures, by cause (2026-12-02)

Read from the saved lines (`step4-run/live/lines-*.jsonl`), no new request sent. Counts are refusal rows from the engine, over gate S (12 lines), M3 (30), M4 (48), M7 (18), M8 (18). Two of my first readings were wrong and are corrected in the labels (M8 judged from the draft, M7's detour); say so if a number below looks off.

## What went wrong, most common first

| # | Cause | Where | Rows | Kind of fix |
|---|---|---|---|---|
| 1 | The model copies a key from the reply format into its reply (`fields`, `PLACES`); the engine refuses unknown keys, so the piece fails or repairs | M3 15, M4 8, M8 10 | 33 | **Parser**: drop those two echoed keys, they carry no data (free, no model call to prove) |
| 2 | `changes` returned as an object (`{"move": [...]}`) instead of a list | gate S 3, M3 2, M4 5 | 10 | **Parser**: read an object keyed by op as the same list (free) |
| 3 | `additions.kind` not in the allowed list. In M7 every case is the model adding the promise itself as an item (`kind: "promise"`) next to a correct `commitments` entry (5 of 6 promise lines); rows count a refused line and its repair twice | M7 10, M3 2 | 12 | **Reword (corrected 2026-12-02):** add "A promise or relationship is not a thing; put it in commitments only", not a stricter kind list (see [reword sheet](step4-rewords-draft.md)) |
| 4 | `clarify` not an empty list or a list of names | M7 6, M8 3 | 9 | already reworded once; leave |
| 5 | M4: the model almost never asks for the discovery, even when the command says it (calendar 1 of 6, Josephine's text 0 of 6). The phone lines hedge ("it is unclear if she can access it", "it is locked") | M4 | 12 lines | **Reword** the discovery line to also say when to ask (say it, not only when not to); check the phone case in the story first |
| 6 | M3: the player names a person who is not here (neighbour, officer); the model puts that person in the prose without listing them | M3 02 and 07, 6 of 6 | 6 lines | **Reword or the review** (M5 is meant to catch these); not a parser fix |
| 7 | M8 crafting: the new thing is refused (`name_not_available`, `bad_parent`) or never made; the calendar is "fixed" so the move fails | M8 | 7 of 9 | **Story/engine first**: check how `made_from` names are resolved and whether the calendar should be `fixed` (I was wrong about the cart tags, so ask before changing) |
| 8 | M7: five of the six detour lines still ended in the fixed reply (`changes.0.value` bad_value, `additions.0.parent` bad_parent); the lines follow their instruction (M7 passes, 16 of 18), but the piece fails | M7 | 5 lines | **Parser or reword** to check: what a `value` and a `parent` must be |
| 9 | C: on today's matcher the new clue sentences get earning 6 of 9 | C | 3 of 9 missed | **Reword the clue sentence** (free to test: C is replay, no model) |
| 10 | M6 cue driver crashes when a near-miss review reply is invalid JSON (a bare `uncertain`) | M6 | 1 | **Driver**: record the line instead of raising (frozen file; needs your word) |

Counted M8's first label wrongly (from the draft, not the engine); corrected in [labels](step4-run/labels-claude.md). The engine refused every player-named thing, so the instruction to refuse works; crafting is the weak spot.

## Proposed package, in order of cost

1. **Free, build and test now**: fixes 1 and 2 (parser), 9 (C sentences, replayed free), 10 (driver, with your word). No model call; contract tests only.
2. **One reword each, frozen by hash**: 3, 5 and 6 (8 is the `value` and `parent` check). The prereg allows one reword of one line per proof, so these need your word.
3. **Checks before any paid rerun**: 7 (crafting) and the phone in M4 are story or engine questions, not wording.

## Cost of rerunning, and the ceiling

Step 4's ceiling is 480 requests and $1.10; **284 requests are spent, so 196 remain**. A full rerun is about 130 (rest of gate S) + 52 + 73 + 30 + 36 + 30 (M6) = about 350 requests, about $0.55, which is over the ceiling by about 150 requests. Each rerun also needs its own approval file. Options: rerun only gate S plus the proofs a fix touched (about 200 requests), or raise Step 4's ceiling; the hard cap of $4.00 / 2,000 requests is nowhere near.
