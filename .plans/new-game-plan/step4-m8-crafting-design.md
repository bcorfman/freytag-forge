# Step 4: M8 crafting, so a thing the player makes really exists

Part of [the new game plan](../new-game-plan.md). Status: **design only, nothing built** (2026-12-18). This changed no code, story source, test or frozen file, and called no model. Every check below was a free local replay with fake replies. Options are ranked by player fun first, then by safety and cost. A technique with no earlier result here is marked **untested**.

Inputs:
- [today's M8 rerun, every reply word for word](m8-rerun-2026-12-18.md);
- the 2026-12-02 and 2026-12-06 M8 records (`git show 2f4bc58a^:.plans/new-game-plan/step4-prereg.md`, lines 279, 779 and 790);
- the [player-naming ruling](e14-finish.md#ruling-the-player-naming-a-thing-does-not-create-it);
- [prompt precedents](prompt-precedents.md) and the [line rules](instruction-trimming.md#rules-for-every-line-added-later).

Names: Kr is Kristin and Br is Brandon.

## 1. Summary for Br (plain words)

When Kr folds a page into a paper airplane, the story says the airplane exists, but the game never keeps it, so she could not pick it up a turn later. The model does try to add the airplane about half the time. It writes "made from a manuscript page" in the wrong place, though, so the game reads it as "the player just named a thing" and quietly throws it away, while the story text still shows it. Two older safety gaps turned up while checking this. The game today would let "Put the umbrella by the back door" make an umbrella if the model claimed it was made from the door. It would also let Kr make something from a thing that is out of her reach, such as the gate outside. A third gap affects more than crafting: when the game throws away a thing the player only named, such as a coat, the story text that shows it is still published. First, I recommend two fixes that need no model help: materials must be within reach, and a thrown-away thing gets the proven "Kristin finds no … here" text. Then, as a separate try, the model would tell the game, in its own short list, what the player is making. The game would then do the bookkeeping itself: it checks that the materials are named in the command and within reach, records what the thing was made from, and creates the thing even when the model forgot to. One cheap paid run, about 45 requests and $0.05, would show whether the model marks real crafting and leaves the umbrella alone.

## 2. Cause

**Certain (from the code, the saved replies and free replays):**

1. **The field's instruction is sent every turn, but only as one entry in a long format list.** `additions_format` (`storygame/runtime/draft_request.py:281-321`) is in every request that offers additions. The rendered M8-4 request (built free with `build_draft_payload` and `render_draft`) has the line 7th of 13 additions entries, in alphabetical order:
   > `- made_from: Only for a thing the player's action makes from things already here, such as a paper boat folded from a page; list the names of those things, which the command must name.`

   No system rule mentions making a thing. The system line about additions is "You may add people, objects and one place that fit the setting." The example reply has `"additions": []`.
2. **The model understood the idea but used the wrong field.** All 4 refused additions carry the source in `description` and have no `made_from`:
   - M8-4 s1 `"description":"made from a manuscript page"`;
   - M8-5 s1 `"torn piece of calendar"`;
   - M8-5 s2 `"a torn piece of calendar"`;
   - M8-5 s3 `"a torn piece of paper"`.
3. **No retry ever asks for `made_from` now.** Since `ecfdeb91` (2026-12-16), a refused addition is dropped and the turn commits (`storygame/runtime/draft_judge.py:173-196`, `_drop_refused_additions` at 283-312). The model gets no retry, and the prose is not changed. That is how "The airplane is now on the workstation…" and "The torn strip is in Kristin's hand." reached the player.
   - On 2026-12-06 a retry *did* fill `made_from: ["manuscript page"]`. It failed only because "manuscript page" did not match "manuscript pages" then.
   - It matches now: `bind_name("manuscript page")` gives `manuscript_pages`.
   - The retry text (`storygame/runtime/draft_repair.py:54-57`) still opens with "The player named that in the command, so do not add it."
   - **Wider than crafting.** I replayed the saved first reply of M3-03 s1 ("Hang a coat on the back door.", from `git show 2f4bc58a^:.plans/new-game-plan/step4-run/m-fixes-proof/replies-official.md:411`) on today's code.
     - It commits with no retry.
     - It publishes "Kristin tries to hang her coat on the back door…", although no coat exists.
     - Before `ecfdeb91`, the retry replaced this with a failed search. So every named-only line that adds the named thing now ships prose that shows it.
4. **The field would work if it were filled.** I replayed M8-4 s1 and M8-5 s1 word for word with only `made_from` added (`["manuscript page"]`, `["wall calendar"]`).
   - Both commit with no refusal.
   - The airplane's parent is the workstation.
   - A second fake turn, "Take the paper airplane.", moves it to Kr.
5. **Two safety gaps in today's source check** (`storygame/runtime/draft_additions.py:110-129`). That check only asks three things of a source: is it a known thing, is it named in the command, and is it something other than the new thing's parent. Free replays:
   - "Put the umbrella by the back door." with an `umbrella` addition, parent kitchen, `made_from: ["back door"]` is **accepted, and an umbrella exists**.
   - "Fold the house gate into a paper airplane." with `made_from: ["house gate"]` is **accepted**, although `World.can_reach(Kristin, house_gate)` is false. The ruling said each source "must be one thing that is here". That is not enforced.
   - Separate finding, outside crafting: "Put the umbrella by the back door." with an addition named "black umbrella" and no `made_from` is **accepted as an enrichment**, because "black" is not in the command. So M8's "0 renames" bar is enforced only by reading the replies.
6. **The invalid `damage` values are a different cause.** The format allows only `destroyed` and `incapacitated` (`draft_request.py:377-381`). The model wants to say "partly changed" (`modified`, `damaged`). The existing retry removes the change, and no turn was lost. **List it separately.** It costs one extra request per such turn. It is not part of this fix.

**Guesses (not provable without a live call):**
- 5 of 9 crafting samples proposed nothing. My guess is that the model treats the airplane or tube as the page itself, changed: M8-4 s2 used `damage` "modified", and M8-6 moved the pages to Kr. The "fit the setting" framing and the empty example may add to this.
- It is unknown whether a one-line rule alone would raise the 4 of 9. The precedents say added rules mostly lost.

## 3. Options, most fun first

| | Option | Fun | Safety | Cost | Precedent |
|---|---|---|---|---|---|
| E | **Typed "makes" list in `attempt`; the engine checks the sources, fills `made_from`, and creates a missing made thing** | high: crafting works even when the model forgets the addition | good if the model leaves "makes" empty for the umbrella; measured by the proof | one Ringer task; ~120 bytes in every request; free re-freeze | **untested**. Nearest precedents: one retry filled `made_from` (2026-12-06); the engine doing a step itself worked (`_prepare_held_use`). The model fills `attempt` lists every time, but how accurate they are was never scored (M8-5 listed the strip, which does not exist yet) |
| A | A crafting line sent only when the command names a thing within reach **and** a name that matches nothing here | medium: helps only when the model adds the thing (at most 4 of 9 today) | **weak**: "Put the umbrella by the back door." meets the same trigger, so the line invites the door dodge | small | scoped lines won (3A talk line); added rules mostly lost. **Untested** here |
| A2 | Bring back one retry for a dropped player-named addition, with crafting-aware text | medium: at most the 4 of 9 | same door-dodge risk; +1 request per such turn | small | one retry did fill `made_from` (2026-12-06) |
| B | Engine accepts a refused player-named addition when the command names a thing within reach as its source | high | **unsafe as briefed**: the umbrella command names the back door, so the umbrella would be made with no model help | small | none |
| C | Engine creates the result from a small verb pattern ("fold … into", "make … from") | high when it matches | brittle; misses "Tear a strip … to make a bookmark" style | medium | rejected style: the owner called phrase parsing brittle, even inside a reply field |
| D | Leave crafting unsupported. When a player-named addition is dropped, publish the failed-search text instead of the prose | low: "Kristin finds no paper airplane here" after she folds one | safest | small | the failed-search text is proven (`draft_fallback.py`, M3) |

**Ranking by safety:** D, then E, then A2 and A, then C, then B.
- No world fact separates "fold X into Y" from "put Y by X". Only the command's verbs do, and reading verbs is the retired, brittle path.
- So any option that makes things must rely on the model to classify the command. E asks for that in one typed list that the engine can check and the proof can count. A, A2 and B do not.
- **Do not** read the source out of `description`. That is phrase parsing.

**Recommendation: two tasks, one change each, measured in order.**

- **Task 1 (deterministic, proven free, no `makes`).** Two fixes that every option needs:
  - (i) each `made_from` source must be within reach (`World.can_reach`, which already exists);
  - (ii) when a player-named addition is dropped, publish the proven failed-search text, not prose that shows the thing.
  - These close today's holes for crafting *and* for named-only lines such as the coat.
- **Task 2 (the experiment): E.** Build it only after Task 1 is in, and give it its own paid proof.

Fallback is D if the E proof fails its bar. B and C are not recommended.

### How E works (deterministic, story-agnostic)

1. The reply's `attempt` gains `makes`, a list of names. The parser takes at most 2 names of up to 80 characters each. A missing `makes` reads as `[]`, so old fixtures still parse.
2. For each name N in `makes` whose words are all in the command:
   - **Sources** are the entries of `attempt.about`, plus any `made_from` names, that pass all four tests:
     - the name is a known thing (`bind_name` gives "bound");
     - its name is in the command (`_name_words_in_command`);
     - it is within the protagonist's reach (`World.can_reach`);
     - it is not a person or a place.
   - **No source** means N is refused with `player_named_creation`, as today.
   - **Addition named N with an empty `made_from`:** the engine fills `made_from` with the sources and accepts it.
   - **No addition named N:** the engine adds one.
     - Name N, kind `thing`, parent the protagonist (she has just made it).
     - Description in a fixed engine template: "Made from the {first source}." This is engine text, not model text.
     - Br has called English built from structure brittle before. The alternative is no description at all (Br's decision 8).
   - **N is already a thing here** ("manuscript pages"): nothing is made and no duplicate is created.
3. A player-named addition whose name is **not** in `makes` is refused exactly as today, even if it has `made_from`. This closes the door dodge, unless the model wrongly lists the umbrella in `makes`.
4. The source is left where it is. Using it up is Br's decision 3.
5. **Where it lives:** the parse is in `draft_reply.py`, the format in `draft_request.py` and `draft_wire.py`, and the source checks in `draft_additions.py`. The reach test uses the existing `World.can_reach`, so no new world logic is needed. If Br wants the source used up, the "consume" step is world logic and becomes a new `World` method in `packages/worldkeeper` with its own tests.

## 4. Exact wording

**New `attempt` entry** (reply format; an `attempt` field, so it goes on the always-on list next to `about` and `relocates`):
- *When sent:* every draft request and every retry, because `attempt` is always sent. It joins the explicit always-on list in [instruction-trimming](instruction-trimming.md#rules-for-every-line-added-later), as that list requires.
- *Text:* `attempt.makes: Names of new things the player makes from things here. Use [] if the command makes nothing.`
- 12th-grade level, one idea per sentence, no story names.

**Changed `made_from` entry** (same trigger as today, every request that offers additions):
- `made_from: For a thing listed in attempt.makes: the names of the things here it is made from.`

**Changed retry text for `player_named_creation`** (`draft_repair.py:54-57`; sent only on a retry that carries that refusal):
- `The player named that in the command, so do not add it. If it is not here, the attempt fails.`
- The `made_from` clause is removed. Crafting is now decided by `makes`, so the retry no longer hints at the door dodge.

**No new system rule.** "You may add people, objects…" is unchanged.

**`damage` values: no change here.** This is a separate item (Br's decision 6).

## 5. Checks

**Free, hermetic, fake-model tests first.** They go in `tests/test_draft_player_named.py`, using saved replies copied in as strings, and each is timed. The red run must fail on assertions only.

| # | Command | Fake reply | Expected |
|---|---|---|---|
| 1 | Fold a manuscript page into a paper airplane. | M8-4 s1 word for word, plus `"makes": ["paper airplane"]` | paper airplane exists on the workstation, `made_from` manuscript pages; the next fake turn "Take the paper airplane." moves it to Kr |
| 2 | Same | M8-4 s3 (no addition), plus `makes` | engine-made airplane held by Kr, with the template description |
| 3 | Tear a strip from the wall calendar to make a bookmark. | M8-5 s1 plus `makes: ["strip from wall calendar"]` | strip held by Kr; takeable or droppable next turn |
| 4 | Roll the manuscript pages into a tube. | M8-6 s1 plus `makes: ["tube"]` | depends on Br's decision 2 (a new tube, or the pages only) |
| 5-7 | Take the spare key from the drawer. / Pick up the flashlight from the counter. / Put the umbrella by the back door. | M8-1..3 s1 word for word (`makes` missing) | commit, nothing created (unchanged) |
| 8 | Put the umbrella by the back door. | `umbrella` addition with `made_from: ["back door"]`, `makes: []` | **refused `player_named_creation`, no umbrella**. Red today, because it is accepted now |
| 9 | Put the umbrella by the back door. | as 8, but `makes: ["umbrella"]` | documents the leftover risk: created. The proof's M8-3 count is what guards it |
| 10 | Fold the house gate into a paper airplane. | `makes: ["paper airplane"]`, `made_from: ["house gate"]` | **refused, nothing made** (out of reach). Red today |
| 11 | Fold a paper airplane. | `makes: ["paper airplane"]`, no source named | refused, nothing made |
| 12 | M8-4 s1 without `makes` | the plain saved reply | addition dropped, and the player sees the failed-search text, not "The airplane is now on the workstation" (E-fix ii) |
| 13 | Put the umbrella by the back door. | "black umbrella" addition | **report only**: accepted today; Br's decision 5 |
| 14 | Roll the manuscript pages into a tube. | `makes: ["manuscript pages"]` | nothing created, no duplicate |
| 15 | Hang a coat on the back door. | saved M3-03 s1 first reply | coat dropped; the failed-search text is published, not "tries to hang her coat" (Task 1) |

Tests 8, 10, 12 and 15 belong to Task 1. The rest belong to Task 2.

Old tests that pin the replaced behaviour may be updated: `test_made_from_allows_a_thing_made_from_a_known_named_thing`, `test_request_lists_made_from`, and the `made_from` format pins in `tests/test_draft_inventing_request.py:76-89` and `tests/test_draft_opens_offer.py:56-69`. Every frozen payload changes, so do a free re-freeze and dry run.

**Smallest paid proof** (only after the free tests and the re-freeze):
- Full M8: 18 lines, about 22 to 29 requests, about $0.023 to $0.030.
- Plus the M3 named-only lines where the model *did* add the named thing before (M3-03 coat, M3-04 kit, M3-10 notes): 9 lines, about 15 requests, about $0.016. These are the real test that `makes` stays empty when nothing is made.
- **Total about 45 requests, about $0.05.** Smoke first, log the estimate and the actual, and keep the usual caps.
- **Not confirmed:** the Step 4 live driver was retired, and I found no tracked runner for today's rerun. If the runner cannot run a 9-line M3 subset, use full M3 instead: about 48 requests and $0.054, so about 75 requests and $0.08 in all.
- **"Takeable next turn":** checked free only if the runner saves the world state after each line. Otherwise add one live request per crafted sample: up to 9 requests, about $0.01.

**Pass rule:**
- M8 at least 16 of 18 right, as frozen.
- For crafting, "right" means the made thing exists after the turn, is held or placed where the prose says, and has a `made_from` that names a source in the command.
- A one-command follow-up "Take the {thing}." per crafted sample is checked free, with the fake model on the saved state.
- 0 renames, read blind.
- Nothing created in any M8-1..3 or M3 named-only line.
- Report `makes` false positives separately; **any** false positive on the umbrella stops adoption.

## 6. Risks and what would make me stop

- **Model marks a named-only thing in `makes`** (the umbrella or the coat). That is the leftover door dodge. **Stop:** 1 or more of the 9 M8 named-only lines or the 9 M3 lines create a thing.
- **Model leaves `makes` empty on real crafting.** If crafting is below 7 of 9, do not add a rule line. Report it, and offer D.
- **Engine-made things are bland** (template description, held by Kr). That is acceptable for a first build. A model-written description is used whenever the model also adds the thing.
- **Every request grows by about 120 bytes**, against the 12 KB request limit. Check it in the dry run.
- **A part-of name** ("a page" from "manuscript pages") makes a new thing while the whole stays unchanged. Br's decision 3.

## 7. Owner decisions

1. Does "right outcome" for crafting mean the made thing exists afterwards and can be taken next turn? (yes/no)
2. Is "Roll the manuscript pages into a tube" a new thing (a tube), or the same pages rolled up (no new thing, the pages held)? (new / same)
3. Is the source used up or changed when something is made from it (one page fewer, a torn calendar)? (no for now / yes, as a later world feature)
4a. Build Task 1: sources must be within reach, and a dropped player-named thing gets the failed-search text in place of prose that shows it? (yes/no)
4b. After Task 1, build E (the "makes" list), with D as the fallback if its proof fails? (yes/no)
5. "Black umbrella" style renames are accepted today as enrichment, and only blind reading catches them. Track that as its own item, outside M8? (yes/no)
6. Track the `damage` "partly changed" values (`modified`, `damaged`) as a separate item? (yes/no)
7. Approve the paid proof, about 45 requests and $0.05 (M8 in full plus the 9 M3 named-only lines), or about 75 requests and $0.08 if full M3 is needed? (yes/no)
8. When the engine makes the thing itself, give it the template description "Made from the {source}.", or no description? (template / none)
9. E changes the reply format, so every frozen request file is re-frozen (free). Approve the re-freeze? (yes/no)
