# Card hand-over storyline: build plan

Story: [delgado-break-outline.md](delgado-break-outline.md). Text for owner review: [delgado-break-prose.md](delgado-break-prose.md).

## Resume here

Branch `feat/delgado-storyline`, not pushed. Tasks 1 and 2 are committed (quick suite passes; full suite not run). 70B comparisons 2026-12-30 ([v1](delgado-prose-compare.md) to [v6](delgado-prose-compare-v6.md)). Owner: do not recommend fixed text; solve misses in the outline first. That worked: see Outline rules below. Ending B went to 5 of 5 on every checked fact.

Outline rules: one fact per line; stage each as something said or done; give real names for anything it would otherwise invent; no line may contradict a later one ("both are quiet" before a speech ended the passage early); name the speaker, never a bare "he".

Task 3 progress 2026-12-30: passage notes feature built and committed (`passages` in story source, sent only while its conditions hold). On the real game prompt: full sentences as notes get copied word for word, so write short notes; hand-over warned 5 of 5 through the feature; recording (11 notes) accepted 4 of 5 and drops items, so split it. Not started: the passages and story break in story data, the other 1A changes, the second exit from 1A, stage 1.

Open problems (Opus review 2026-12-30), in fix order:
1. "hand over" is guarded wording from 2C (`2C.match.yaml`), and the whole-turn check reads discarded drafts, so turns get rejected.
2. A claimed discovery publishes only its authored text (`draft_judge.py`), so the recording's live prose is never shown. The earlier "4 of 5 accepted" says nothing about what the player saw. Score published text.
3. After continue: officer does not leave, turn 12 reads the card he holds, turn 13 goes to the park with it.
4. Only the source format limits a scene to one exit; the runtime takes several.

## Order (owner, 2026-12-30: start small)

1. The declared hand-over warning, with continue and go back.
2. Load the warning from story source.
3. The 1A changes and stage 1, using ordinary scenes. Owner reads the text first.
4. Later stages and endings. Ending C may run past the 120-turn ceiling.
5. Test on the 70B (cost estimate and owner's word first).

Then, as separate work: travel to player-named places, and warnings for breaks in general.

## Noted for later, not in this build

Full flexibility needs a stored outline in worldkeeper and a live planner. Scenes are fixed when the game loads, so a storyline planned mid-game cannot be added as scenes. Do this only if the 70B plays the hand-written storyline well.
