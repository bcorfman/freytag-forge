# Step 4 reword drafts (2026-12-02): for the owner to approve before any paid rerun

Written to the [narrator-writing guide](../../docs/narrator-writing-guide.md): short words, one idea per sentence. Nothing here is built or frozen yet. Each old line is quoted from `storygame/runtime/draft_request.py`.

| # | Fixes | Where | Old | New |
|---|---|---|---|---|
| R1 | `additions.kind` refused (M7 10, M3 2) | `additions_format`, `kind` | a list: `["thing","container","supporter"]` (+ `character`, `group`; + `area`) | the same words as a sentence: "Use exactly one of these words: thing, container, supporter. No other word is allowed." (the list follows the room for people and places, as today) |
| R2 | M4 never asks for the discovery (6 of 18) | `discovery` field text and the always-on discovery lines | "Null, or the handle of one listed opportunity." and "Request a listed discovery only when the command fulfills its stated condition." | field: "Null, or the handle of the listed opportunity the command fulfills." New line after the old one: "When the command does what a listed opportunity asks for, put its handle in the discovery field." |
| R3 | M3 puts people the player names into the prose without listing them (6 of 6 on the two people lines) | the `people_full` line | "Add no new person or group." | "Do not write a new person or group into the prose. If the command names someone who is not in the scene, say they are not here." |

Not drafted, with the reason:

- **Detour (M7):** the lines already follow (16 of 18); the failures are other refusals (`value`, `parent`).
- **M8 crafting:** 4 of 9 crafting lines were refused because the model wrote the singular `manuscript page` for the thing `manuscript pages` (`name_not_available` on `changes.0.thing`). That is a name-matching question for the engine, not a wording one; see [engine resolves narrated names](../../docs/world-model-grounding.md). I would check it in code before touching a prompt.

Each is one line of one proof's instruction, within the prereg's one-reword-per-line rule. Free checks before any run: the request stays under 12 KB (it does, by about 4.5 KB), the lines pass the reading-level guide, and the dry run re-freezes the payload hashes. Cost to test: M7 36 + M4 73 + M3 52 = about 160 requests, $0.20; the gate S rerun is on top of that, so the 480-request ceiling would need raising.
