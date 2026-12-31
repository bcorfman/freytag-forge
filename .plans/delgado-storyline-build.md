# Card hand-over storyline: build plan

Story: [delgado-break-outline.md](delgado-break-outline.md). Text for owner review: [delgado-break-prose.md](delgado-break-prose.md).

## Resume here

Branch `feat/delgado-storyline`, not pushed. Tasks 1 and 2 are committed (quick suite passes; full suite not run). 70B comparisons 2026-12-30 ([v1](delgado-prose-compare.md) to [v6](delgado-prose-compare-v6.md)). Owner: do not recommend fixed text; solve misses in the outline first. That worked: see Outline rules below. Ending B went to 5 of 5 on every checked fact.

Outline rules: one fact per line; stage each as something said or done; give real names for anything it would otherwise invent; no line may contradict a later one ("both are quiet" before a speech ended the passage early); name the speaker, never a bare "he".

Task 3 progress 2026-12-30: passage notes feature built and committed (`passages` in story source, sent only while its conditions hold). On the real game prompt: full sentences as notes get copied word for word, so write short notes; hand-over warned 5 of 5 through the feature; recording (11 notes) accepted 4 of 5 and drops items, so split it. Not started: the passages and story break in story data, the other 1A changes, the second exit from 1A, stage 1.

Built 2026-12-30: the four open problems except the second exit; 1A hand-over warning, return and reading passages in story data. Full suite passed (one pin updated afterwards, its file rerun). Stage 1 and the second exit are NOT built.

Eval 2026-12-30, live 70B, partial games, scored by Opus (fun/coherence/continuity/pacing): hand-over 6/4/4/5, go-back control 6/7/7/7. Reading turn published live prose in the last run. Request count about 55, about $0.05.

Fixed after the eval: the stall (new late beat `card_unread_returned_1a`), the return beat now prints after narration, reading passage no longer needs her to hold the card. Re-check live: reading showed live prose 6 of 6, his "tried the card" line stayed his 6 of 6.

Open defects, worst first:
1. FIXED 2026-12-31 (passage `officer_away_1a`, outline notes only): the narrator no longer puts him in the house; control 4 of 5, fixed 0 of 5. Owner cares only about this one; 2-7 are not wanted work.
2. The reading turn runs straight into the park (Stage 1 puts the choice in the park instead).
3. The late beat gives only one turn to read after the return.
4. "Play the recording" is not covered by the passage and shows old text.
5. Giving him the card again raises no warning, and the late beat can then say she has the files open.
6. Waiting in the kitchen moves Claire into the truck at the return.
7. He dodges questions; "the officer, Frank" fusion; flat go-back line.

Blocked on owner: Stage 1 ends by leaving for Stage 2, which does not exist. Temporary stop for testing, or build Stage 2 with it?

Stage 1, 2026-12-31 (branch `feat/delgado-stage1`, not merged): built inside 1B, no new scene. In the park the player may ask the officer to come (`officer_along`); not asking is "stay". Bring him: the man leaves, the bench find, a search team lets her go, then "This route stops here for now." (temporary stop; Stage 2 not built). Normal route offline: text and requests byte-identical to before. Passage `sets` now counts as a producer in gap rules. Full suite passed.

Added after review: he asks to come on the first park turn (`officer_asks_1b`); if the bench is not searched by scene turn 8 the search team takes what is under it, then releases her; he leaves the truck once Daniel has introduced himself on the stay route; no pursuit line once he is with her. Full suite 6761 passed, 1 skipped. Normal route offline identical.

Live 70B (replies in `.plans/delgado-stage1-live.md`): bring route asked, joined, man left, released, stopped (21 requests, about $0.02). That run printed a pursuit line after the release (fixed since, offline only). The bench-window and stay-route changes have not run live.

Open: 1A reading turn can fall back; the card ends up in the laptop (held by nobody) after some reading turns; his name stays unrecorded in 1B if the reading turn missed it.

## Order (owner, 2026-12-30: start small)

1. The declared hand-over warning, with continue and go back.
2. Load the warning from story source.
3. The 1A changes and stage 1, using ordinary scenes. Owner reads the text first.
4. Later stages and endings. Ending C may run past the 120-turn ceiling.
5. Test on the 70B (cost estimate and owner's word first).

Then, as separate work: travel to player-named places, and warnings for breaks in general.

## Noted for later, not in this build

Full flexibility needs a stored outline in worldkeeper and a live planner. Scenes are fixed when the game loads, so a storyline planned mid-game cannot be added as scenes. Do this only if the 70B plays the hand-written storyline well.
