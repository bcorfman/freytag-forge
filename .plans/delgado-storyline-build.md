# Card hand-over storyline: build plan

Story: [delgado-break-outline.md](delgado-break-outline.md). Text for owner review: [delgado-break-prose.md](delgado-break-prose.md).

## Resume here

Branch `feat/delgado-storyline`, not pushed. Tasks 1 and 2 are committed (quick suite passes; full suite not run). 70B comparisons 2026-12-30 ([v1](delgado-prose-compare.md) to [v6](delgado-prose-compare-v6.md)). Owner: do not recommend fixed text; solve misses in the outline first. That worked: see Outline rules below. Ending B went to 5 of 5 on every checked fact.

Outline rules: one fact per line; stage each as something said or done; give real names for anything it would otherwise invent; no line may contradict a later one ("both are quiet" before a speech ended the passage early); name the speaker, never a bare "he".

Task 3 progress 2026-12-30: passage notes feature built and committed (`passages` in story source, sent only while its conditions hold). On the real game prompt: full sentences as notes get copied word for word, so write short notes; hand-over warned 5 of 5 through the feature; recording (11 notes) accepted 4 of 5 and drops items, so split it. Not started: the passages and story break in story data, the other 1A changes, the second exit from 1A, stage 1.

Built 2026-12-30: the four open problems except the second exit; 1A hand-over warning, return and reading passages in story data. Full suite passed (one pin updated afterwards, its file rerun). Stage 1 and the second exit are NOT built.

Eval 2026-12-30, live 70B, partial games, scored by Opus (fun/coherence/continuity/pacing): hand-over 6/4/4/5, go-back control 6/7/7/7. Reading turn published live prose in the last run. Request count about 55, about $0.05.

Open defects from the eval, worst first:
1. Stall: if the returned card is never read, 1A never ends (confirmed offline to turn 27).
2. Officer still demands the card after having it or returning it: return beat applies before narration (try `trailing: true`); no hand-over fact reaches the request.
3. His reason for coming back is lost: his "tried the card" note became Claire's own screen.
4. The reading turn runs straight into the park; hold the exit for the Stage 1 choice.
5. Waiting in the kitchen then moves Claire into the truck at the return.
6. He dodges questions; "the officer, Frank" fusion (before hand-over); flat go-back line.

## Order (owner, 2026-12-30: start small)

1. The declared hand-over warning, with continue and go back.
2. Load the warning from story source.
3. The 1A changes and stage 1, using ordinary scenes. Owner reads the text first.
4. Later stages and endings. Ending C may run past the 120-turn ceiling.
5. Test on the 70B (cost estimate and owner's word first).

Then, as separate work: travel to player-named places, and warnings for breaks in general.

## Noted for later, not in this build

Full flexibility needs a stored outline in worldkeeper and a live planner. Scenes are fixed when the game loads, so a storyline planned mid-game cannot be added as scenes. Do this only if the 70B plays the hand-written storyline well.
