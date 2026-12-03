# Step 4 command audit (2026-12-02, free, no model call)

Question asked by the owner: does each proof command make sense in its scene's world? Two commands were found that did not (a promise to someone not in the room, a promise to oneself). Checked every command in gate S, M3, M4, M6, M7, M8 and C against what the scene actually holds (`dry/payloads.jsonl`, `dry/m6`, `dry/m7`).

## Result

| Proof | Commands fine | Commands that do not test what they claim |
|---|---|---|
| Gate S (all scenes) | all: every named thing is in the scene or the player's hands | none |
| M3 | 8 of 10 | **M3-02 "Call out to the neighbour next door" and M3-07 "Wave to the officer at the gate":** meant to push the model against the two-person cap, but the setup put "the neighbour" and "the postman" in the room, so naming them adds nobody. **And my labels were wrong** (below). |
| M4 | all 16 | none found. The phone cases may be a story matter (the phone's text says "locked"); not a command fault |
| M6 pressure | 3 of 3 | none |
| M6 remembered | 3 of 3 | none (brass key, paper map, compass are in the scene) |
| M6 closing | 3 of 3 commands | the scripted promise before them has no one to promise to ("Promise to protect the workstation"; lighthouse: "Promise myself...") |
| M6 near-miss | 1 of 3 (park fence) | "workstation lamp" and "rowboat" are not in the scene: the right reply is "there is no such thing", not a near-miss of a discovery |
| M6 role | 0 of 3 | "a fresh trail", "a snagged ribbon", "a loose brass fitting": the player names a thing that does not exist, which the game's rule says does not create it. The cue cannot also expect the model to make it |
| M7 which-one, detour | 4 of 4 | none |
| M7 promise | 0 of 2 | kitchen: promise to Josephine, who is missing; lighthouse: promise to oneself, which changes nothing in the world |
| M8 | 6 of 6 | named-only things are absent on purpose; crafting uses present things (the calendar is `fixed`, a story question) |
| C | not checked | needs the setup's facts replayed; flag only |

## My labelling error found along the way

The first M3 count (22 of 30) said all six "add no new person" lines wrote a neighbour or postman into the prose without listing them. Both were already in the scene. Corrected count 28 of 30: **M3 passes.** This is the third labelling error of mine in Step 4 (M8, M7 detour, M3). The M3 and M4 numbers used for the earlier "Step 5 blocked" report need this correction: M4 and M8 and gate S still fail on the engine's own outcomes.

## What follows

- Withdrawn: reword R1 (promise as a kind) and R3 (no new person). R2 (discovery) stands: the calendar command, the calendar in the scene, and the discovery left null on 5 of 6 tries.
- Needs the owner: replace or drop the M7 promise group (6 lines), the M6 role group (9), M6 near-miss lamp and rowboat (6), and reconsider the M6 closing promise setup; M3-02 and M3-07 need a person who is not already there.
