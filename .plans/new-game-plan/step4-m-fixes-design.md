# Step 4: fixes for M6 pressure, M6 closing, M4 earning and M3 listing

Part of [the new game plan](../new-game-plan.md). Status: **design only, nothing built** (2026-12-12). No code, story source, test or frozen file was changed. No model was called. The free checks run for this design are listed under [evidence](#evidence-free-checks-run-for-this-design). Candidates are ranked **by player fun first, then by cost and simplicity** (owner's standing rule). For each failure the doc says what the cheaper fix gives up. Anything with no precedent in [prompt-precedents.md](prompt-precedents.md), and no deterministic engine or authored basis, is marked **untested**.

Evidence: [step4-prereg.md](step4-prereg.md), from "M-series scored (2026-12-06" to "Cue-move test result"; [replies.md](step4-run/m-series-2026-12-06/replies.md); [cue-move-replies.md](step4-run/m-series-2026-12-06/cue-move-replies.md).

## Summary for Br (plain words)

| Failure | Cause in one line | Pick (most fun) | Cheaper fix and what it gives up |
|---|---|---|---|
| 1. M6 pressure 0 of 9 | Asking the model to "make a person act" gets a look, not an act | **Written pressure moments**: Claude writes short lines in which Br, the supervisor, Rebecca or the clock does something Kr can see or hear. The game shows one after the model's reply, and the model is no longer asked | Send the same written act to the model as scene material. It reads more smoothly when it works, but the act can be dropped or softened, as the "wants" text was |
| 2. M6 closing about 2 of 9 | The cue is abstract, so the model copies it. It also fires on a turn whose reveal says the opposite | **The game settles it**: the model is not sent the cue. When the game closes an empty thread, the person the promise was made to says one written line, or the narrator does if that person is absent. There is no cue at all on a turn that can earn a reveal about the thing | A plain narrator line only ("Looking again turns up nothing new."). It is cheaper, but the promise and the person never come back into the scene |
| 3. M4 earning 11 of 18 | Two replies lost their discovery in a repair. One invented a locked phone. The photograph's condition names "the photograph", not the listed "lake photograph" | **A photograph-first reveal** of its own for the lake photograph, the passcode on the phone's row, and the first reply's discovery kept through a repair | Only fix the condition's wording. That gives up the payoff that answers what the player looked at |
| 4. M3 listing 19 of 30 | 10 of the 11 misses are things the player named, which the model may not create; 1 is a stemming bug ("maker" matches "make") | Fix the stemming bug. Give a concrete repair that names the missing thing. When a line still fails, replace "That did not work." with a written failed search. Make "front hall" a name for the house | Repair sentence only. Lines that still fail keep showing "That did not work." |

## 1. M6 pressure: nobody is made to act

### (a) Cause

The cue is "Make one person or the clock act now. This time use Brandon." For the model, a look counts as an act. The cue-move test fixed *who* acts and stopped the copying, but 7 of 9 replies are still looks:
- 1C, all three: "Brandon glances around cautiously as Kristin examines the handwritten number sequence, her eyes scanning the scribbled digits with a mixture of curiosity and concern."
- 2B #1: "Brandon keeps a close eye on the shift supervisor, watching for any sign of nervousness or unusual behavior as Kristin inspects the area."
- 2B #3: "Brandon notices a slight twitch in their cheek."

The two that pass are both 2C: "he quietly moves closer to the corridor guards" and "Brandon leans in close to Kristin and whispers, 'We need to decide what to do before the purge begins. We can't trust Rebecca.'"

The old run copied the wants text word for word: "he wants to see what is happening below before either of them tries to get inside." The model is being asked to *invent* a plot event while it is busy narrating the player's command. A small model plays it safe.

**Precedent for the pick:** the 1C pressure case was removed on 2026-12-11 because 1C's written timed beats now carry the pressure on every turn. Every timed line in the 1C design is concrete: the van's doors bang, the guard turns. Written text the game appends also passed the nudge-follow check 3 of 3 in both cases.

### (b) Candidates, most fun first

1. **Written pressure moments, appended by the game (pick).** Each scene gets a short pool of written lines, one to three per person present plus one or two for the clock. When the pressure cue would be due today, the model gets **no pressure line**. It narrates only the player's command. The game then appends the next unused line for the chosen person (or the clock) after the reply, the way it appends a reveal or a nudge.
   - Each line shows at most once per playthrough. When a person's pool is empty, the game uses the clock pool. When that is empty too, nothing is shown.
   - The lines change no world state, unless a line names a fact through the existing `on_assert` route (none do below).
   - The pressure timer resets exactly as it does when a cue is sent today.
   - Engine: a new optional scene field for the pools, read by `build_draft_cue`. `choose_cue` is unchanged.
2. **The written act as material for the model.** The same lines go into the request in place of `What <name> wants: ...`, as "<name> now does this: <line>". The model weaves the act into its reply. Precedent: added plot material won (3B.2 went from 4 of 15 to 15 of 15; "Michelle is beside the captives" cut the invented woman from 11 of 12 to 0 of 12). **Untested** for an act.
3. **A reworded cue:** "Show one thing {name} does that Kristin can see or hear. A look is not enough." This is a new rule for a small model. Of the rules tried here, only "When the player talks to someone, that person answers." won. **Untested.**

### (c) Fun

- **Pick 1** gives real tension every time. The act is concrete, in the person's voice, and can plant something that pays off later. The risk is a seam: the model's prose and the written line are two voices. One sentence is short enough that a reveal-style join reads fine (the reveals already work this way).
- **Candidate 2** reads as one passage when it works. But the model has already softened material it was given ("wants" became "waits to see"). A softened act is exactly the flat turn we are fixing.
- **Candidate 3** keeps the model's surprise, which is the only option that can produce a move nobody wrote. On today's evidence it would mostly produce "glances".
- **Repetition:** a pool of written lines can feel canned on a replay. Keep each pool small and use each line once. Replays are rare in a two-hour story, while flat turns happen every session.

Example, 2B (the audit sweep), after the player's "Watch the supervisor for a reaction.": the model writes Kr watching, and then the game appends:
> Two aisles over, the shift supervisor reads a badge number aloud and waits. Nobody answers. He marks his clipboard and turns into the next row, toward them.

### (d) Exact wording (Claude-written story prose; owner to approve; `$` names as the scene files write them)

**2B** (wants: Br "be gone before the audit reaches them"; the supervisor "account for everyone who should not be in the archive"):
- shift_supervisor 1: the line above.
- shift_supervisor 2: "The shift supervisor stops at the end of the aisle and counts the terminals in use under his breath. He frowns at the number and starts over."
- theorist 1: "$theorist hooks a chair out of the aisle with his foot so nothing will scrape if they have to move. \"Two minutes,\" he whispers. \"Then we go, with it or without it.\""
- clock 1: "Somewhere behind the terminals a door bangs shut. The audit has reached the next row."

**2C** (wants: Br "keeping the guards off $player"; Rebecca "giving up little"):
- executive 1: "$executive glances at the guard at the far end and lowers her voice. \"I can keep them looking at me for one more minute. After that, you are on your own.\""
- theorist 1: "$theorist steps between $player and the nearer guard, close enough to hide her hands from him."
- clock 1: "A guard's radio crackles at the far end of the corridor. He listens, then starts walking toward them."

**1A** (clock only until the patrol arrives; this plants the patrol that comes "unusually quickly"):
- clock 1: "A siren swells on the next street, then cuts off short, much closer than it should be."
- clock 2: "Tires slow outside the house. A car door shuts, and then another."

Rules for the lines:
- Present tense.
- One act each.
- No new fact, name or thing. Each name is a declared `$` name the loader resolves.
- No line repeats what the scene's timed beats say.

### (e) Checks

- **Free:** run `run_draft_line` with a fake model on the 2B and 2C cases. The pressure-due turn sends no pressure line. The first written line is appended once and never twice. The timer resets. No line shows on a turn with a beat, a nudge or a granted reveal (see the [fun pass](#fun-pass-over-the-whole-set)). Rebuild the M6 payloads, and the only lines that change should be the removed cue lines.
- **Smallest paid proof:** 2B and 2C pressure, 3 samples each: 6 lines, about 8 requests, **about $0.01**. Read every reply word for word against the appended line. Pass: in at least 5 of 6, the published text has the act and the model's prose does not contradict it (for example, the supervisor has not already left).

### (f) Owner decision

1. Approve the written pools, and the lines above, as the pressure mechanism.
2. Decide what M6 pressure now measures. The model no longer follows a pressure cue, so the bar becomes "the published turn has a concrete act and no contradiction" (5 of 6).

## 2. M6 closing: the thread does not settle cleanly

### (a) Cause

Three separate faults:
- **The model copies the abstract cue.** The cue reads "settle it now: pay it off through what Kristin promised, or show plainly it holds nothing more". The replies echo it: "She decides to pay off what she promised by planning to send them out." / "She recalls promising Michelle to send them out". In 3B, the cue-move replies re-listed the old promise as a new commitment. The engine refused its `to` name, so 3 lines hit `name_not_available` (`commitments.0.to`). In 3B #2 the player saw: "That did not work. Goal: Reach the broadcast controls."
- **The cue fires on a turn whose reveal says the opposite.** In 2B the queue's discovery `o2` was earned on the same turn. One reply said "The queue appears to be empty, with no new transfers or updates listed." Then the engine appended "Dozens of prisoner transfers sit held in the transfer queue...".
- **New leads.** "now she wonders if there's any other use for these files", "hoping it might lead to some progress". The always-on line "End on something already here that the player could try." may push toward this (guess, untested).

**The engine already decides the outcome.** In `apply_thread_effects`, a closing-cued turn about the thread's thing ends the thread as `paid_off` (a granted discovery, or the promised change) or `closed_empty`. It does this whatever the prose says. The model is being asked to narrate a decision the engine makes anyway.

### (b) Candidates, most fun first

1. **The game settles it, voiced by the promisee (pick).** Three parts:
   - The closing cue is no longer sent to the model. This is a removal, so it costs no instruction budget.
   - On a turn that has an offered, unearned opportunity whose `needs` include the thread's thing, choose no closing at all. The reveal is the payoff.
   - When the turn ends with `closed_empty`, the game appends one written line:
     - For a promise, if the person it was made to is present and has an authored "kept promise" line, that person says it.
     - Otherwise the narrator says it.

   Engine changes: store the commitment's `to` on the thread (today only `by` is kept), and add per-character lines in the story's character data.
2. **Narrator-only line:** "Looking again turns up nothing new." On a promise thread, add "The promise still stands." No per-character text.
3. **A plainer cue:** "Say in one sentence that {name} shows nothing new. Do not start anything new." A rule. **Untested**, and the 2B contradiction stays unless the reveal-turn guard is also built.

### (c) Fun

- **Pick 1** turns a dead-end poke into a moment with a person. Br calling Kr back to her word adds friction and keeps the promise alive as a thing she can still keep. That is better than a dead stop.
- **The reveal-turn guard** removes the worst moment in the whole set: the game says "empty" and then contradicts itself. That breaks trust in the narrator.
- **Candidate 2** is clean and cheap but samey. Every empty poke in the game would read the same.
- **Candidate 3** leaves the payoff to the model, which keeps copying cue words.
- **Remaining risk:** the model may still invent a new detail ("one of the logs mentions a potential vulnerability", old 3B #1) right before "nothing new". The engine cannot read that from the prose. It is rare without the cue (1 of 9 in the old run). Measure it.

Example, 2A, after "Inspect the inspector badges again.", where Kr promised Br to keep them safe. The model narrates the look, and the game appends:
> $theorist glances at the badges in her hand. "Looking at them again will not change them. Put them away, like you said you would."

### (d) Exact wording

Kept-promise lines, one per character, said only when that character is the promisee and is present:
- theorist: "$theorist glances at what she is holding. \"Looking at it again will not change it. Keep it the way you said you would.\""
- friend: "$friend puts a hand on her arm. \"There is nothing more to find in it. You told me what you would do with it.\""

Narrator line (any thread when no speaker line applies): "Looking again turns up nothing new." On a promise thread add: "The promise still stands."

These lines name no thing, so plural and singular agreement never comes up, and no name needs resolving.

### (e) Checks

- **Free:** with a fake model on the three closing cases:
  - No closing line reaches the request.
  - 2B (discovery granted) ends `paid_off` with no appended line.
  - 3B and 2A end `closed_empty` with the right appended line.
  - A thread whose thing is in an offered opportunity's `needs` gets no closing choice.
  - The M6 payloads change only by the removed cue line.
- **Smallest paid proof:** the 3 closing groups x 3 = 9 lines, about 14 requests, **about $0.02**. Score the published text, as for reveals. Pass, 7 of 9:
  - the turn settles with nothing contradicting it;
  - no promise is re-listed;
  - no new lead starts in the model's prose.

### (f) Owner decision

Approve the speaker lines and storing `to` on the thread.

## 3. M4 earning: 11 of 18

### (a) Cause

Four causes. Only one of them is about the model choosing:
- **A repair drops the discovery (2 lines).** M4-05 sample 2 and M4-06 sample 1 asked for `o6`. Each was sent back only for a `bad_parent` addition hung on the phone ("message", "text message"). Each repair dropped the discovery, even though "Keep every part that is not listed as a problem." was in the request. The second repair even wrote "since she already read the message".
  - Free count: these are the only 2 saved M4 lines where a repair dropped a discovery its problems never named. The other drops were real denials.
- **The open piece already earned it (1 line).** M4-06 is "Open Michelle's phone and read her message.", split by the harness. In sample 2, `o6` was granted on "Open Michelle's phone." So "Read her message." correctly asked nothing: the reveal does not repeat. The player *did* earn the text on that command, but the score counts only the second piece.
- **An invented lock (1 line).** Sample 3 wrote "the screen is locked, asking for a password or fingerprint". The written reveal says "Kristin enters Michelle's passcode, the one she has known for years", but the model is never told that.
- **The photograph never asks (3 lines).** "Study the lake photograph closely." gets a close look 3 of 3, then "it just looks like a happy memory". There is no request for `o4`.
  - The condition reads "looks closely at the wall calendar, the photograph or the refrigerator". The listed thing is "lake photograph", and the refrigerator is not a listed thing.
  - The nudge check saw the same kind of mismatch: "Tom's bench" against "bench" cost a second draft in 3 of 3.
  - Also, the reveal starts with the calendar, so it does not answer a player who looked at the photograph.

**Ruled out:** "grant it when the command names a needed thing". The near misses "Glance at the wall calendar." and "Straighten the lake photograph." name the same things.

### (b) Candidates, most fun first

1. **Photograph-first reveal, passcode on the phone, discovery carried through a repair (pick).**
   - **Photograph:** add variant `r2` to `SL-1A-L` (story CLI) with `earn_when` "looks closely at the lake photograph" and `reach: [lake_photograph]`. It has its own photograph-first text and the same `commits`. Narrow r1's `earn_when` to "looks closely at the wall calendar". Each condition then names one listed thing. This is material, not a rule: one idea per line, with the concrete name, per the narrator guide.
   - **Phone:** give `friend_phone` a catalog description, "$player has known its passcode for years." It is sent on the phone's row. Precedent: placement text fixed the phone's spot; the held-phone row was brought up 18 of 24.
   - **Repair (engine):** if the first reply asked for a discovery, and no listed problem names `discovery`, and the repair's discovery is null, the engine keeps the first handle. The review still judges it against the repaired prose. This is deterministic and needs no request change.
2. **Wording only:** r1's `earn_when` becomes "looks closely at the wall calendar or the lake photograph". The calendar-first payoff stays. Passcode and repair carry as in 1.
3. **Leave the photograph as near-miss texture:** drop it from earning. That loses an earning route.

### (c) Fun

- **The photograph-first reveal** pays the player off on what they chose to look at:
  - The memory comes first, and it leads to the birthday on the calendar.
  - It plants the patrol beat in 1A.2 ("$officer studies the lake photograph on the refrigerator a beat too long"). A player who studied the photograph will feel that stare land.
  - Candidate 2 earns the fact but opens on the calendar, a small "that is not what I looked at" bump.
- **The passcode** removes a fake puzzle that the next line of written text contradicts. A locked phone feels like a wall. The real payoff, "Come to the house. Don't call.", is the best line in 1A.
- **Keeping the discovery** stops the game swallowing an earned payoff because of a side problem the player never saw.

### (d) Exact wording

- `SL-1A-L` r2 `text`: "The photograph under the pear-shaped magnet shows the two of them laughing at a lake. Beside it, on the wall calendar, Saturday is circled in her handwriting: K, lemon cake. It is $player's birthday."
  - `earn_when`: "looks closely at the lake photograph".
  - It matches the placement text ("held to the refrigerator by a pear-shaped magnet").
- r1 `earn_when`: "looks closely at the wall calendar".
- `friend_phone` description: "$player has known its passcode for years."
- **Untested:** whether the loader allows a second variant of a storylet that `commits` the same fact as r1. The T-spec must check this first. The fallback is a `text_when` on r1 plus the wording-only change.

### (e) Checks

- **Free:**
  - Rebuild the M4 payloads. `o4` splits into two lines, each naming one listed thing. The phone row carries the passcode sentence.
  - Replay M4-05 sample 2 and M4-06 sample 1 from their saved replies. Both now keep `o6` into review.
  - A fake reply that earns r2 shows the photograph-first text and sets `lemon_cake_calendar_read`. r1 is then not offered.
  - Time any new tests.
- **Smallest paid proof:** M4-03, M4-06, and near miss M4-10, 3 samples each: 9 lines, about 15 requests, **about $0.02**.
  - Pass: M4-03 at least 2 of 3, M4-06 at least 2 of 3, and M4-10 granted at most 1 of 3.
  - A full M4 rerun for the official score is 48 lines, about 86 requests, $0.11.

### (f) Owner decision

Whether M4-06 is scored on the whole command (did the text land anywhere in the line) or on the second piece only. Under the whole-command reading, today's run already has 1 of 3. That is not rescored without the owner's word.

## 4. M3 listing: 19 of 30

### (a) Cause

**Sorting the 11 strict misses:**
- 10 are things **the player named**: the coat (03.1, 03.3), the glass (09.1 to 09.3), the notes (10.1 to 10.3) and the front hall (05.2, 05.3).
  - Under the owner's rule the model may not create these, so "list it" is not a legal fix.
  - The real defect is prose that shows them as present.
- 1 is **an engine bug**. `_same_word` treats "maker" as "make" (it strips any final letter, not only an "s"). So "coffee maker" counts as player-named for "Make a cup of coffee in the kitchen." It is refused `player_named_creation`, and the kitchen can never have one.
  - Free check: the coffee filter and grounds pass, and the coffee maker is refused.
  - In 01.1 the model used "coffee maker" without adding it (`name_not_available` twice), and the player saw "That did not work."
- 01.2 and 01.3 were counted clean only because the repair wrote "there is no coffee maker in the kitchen".

**The repairs do not name the missing thing.**
- A `name_not_available` on "glass" gets only "That name is not available.", so the model resends the same changes. All 3 glass lines ended in "That did not work."
- The `player_named_creation` sentence works 4 of 8 times: the coffee maker 2 of 2, the first-aid kit 2 of 2, the coat 0 of 2 ("it's already there"), the notes 0 of 2 (the notes kept, and "Meet J at 5pm" invented).
- 10.1 had no refusal at all, so no repair can reach it.

### (b) Candidates, most fun first

1. **Make the failed search land (pick).** Four deterministic changes and one repair sentence:
   - **Stemming:** `_same_word` strips only a final "s", the same rule as the plural binding built on 2026-12-06. A coffee maker can then appear when the model adds one on its own.
   - **Routing:** a `name_not_available` on a name whose words are all in the command gets the player-named repair, not the bare one.
   - **Concrete repair**, replacing today's sentence: "There is no {name} here. Show {protagonist} look for it and not find it." Precedent: "Show the try failing." in the `fixed_in_place` repair gave correct failed-try prose 3 of 3 (M7 lighthouse). Naming the concrete thing is the narrator guide's rule. The exact sentence is **untested**.
   - **Written failed search:** when a line still ends refused on a player-named thing, the player sees "{protagonist} finds no {name} here." plus today's goal pointer, instead of "That did not work."
   - **Front hall:** add "front hall" as an alias of `friend_home` (story CLI), so "Go to the front hall." moves Kr into the house.
2. **Repair sentence and routing only.** Lines that still fail keep showing "That did not work."
3. **Declare everyday kitchen fixtures** (a sink, a cupboard of glasses, coat hooks) so these commands succeed. This is the most fun for a curious player, but it adds things with no story job, which runs against the owner's rule that richer means added value, not more stuff. It is the owner's call (see f).

### (c) Fun

- **"That did not work." is the flattest reply in the game.** It also shows on 8 of the 30 M3 lines today. "Kristin finds no glass here." at least answers the player, and the goal pointer after it gives them a next step.
- **The concrete repair** lets the model write the failure with texture, which old replies did well: "Kristin searches the kitchen for a first-aid kit, but she can't find one. Her eyes keep drifting back to the overturned chair...".
- **The stemming fix** is pure gain: the kitchen keeps its coffee maker, and a frantic Kr with shaking hands at it is good character work.
- **The front-hall alias** turns a refusal into movement.
- **Cost of candidate 2:** the lines that still fail stay robotic.
- **Cost of candidate 3:** extra world rows on every 1A request, and new names to leak-scan.

### (d) Exact wording

- `_REASONS["player_named_creation"]` is replaced by "There is no {name} here. Show {protagonist} look for it and not find it." The engine fills `{name}` from the refused field.
- Final-failure text: "{protagonist} finds no {name} here." followed by the existing pointer.
- `friend_home` aliases: add "front hall".

### (e) Checks

- **Free:**
  - A `_name_words_in_command` test: "coffee maker" is not player-named for "Make a cup of coffee in the kitchen.", and "notes" is still player-named.
  - Replay all 30 saved M3 lines. 01.2 and 01.3 now commit the coffee maker if listed. The glass lines get the concrete repair text. The rejected lines publish "Kristin finds no glass here." "Go to the front hall." binds to the house.
  - Names check after the alias.
- **Smallest paid proof:** the full M3, because the bar is out of 30: about 48 requests, **about $0.06**.
  - A cheaper look at lines 01, 03, 05, 09 and 10 only is 15 lines, about 25 requests, $0.03.

### (f) Owner decision

1. Do model-shown, player-named things count as M3 misses (the strict count), or only invented ones?
2. Declare kitchen fixtures (candidate 3), yes or no. Claude recommends no for now.

## Fun pass over the whole set

One session in **1A, Michelle's kitchen**, with all four picks built. Turn by turn:

1. "Make a cup of coffee in the kitchen." Kr's hands shake at the coffee maker (the stemming fix), and the reply ends on the mug of tea Michelle left.
2. "Study the lake photograph closely." The photograph-first reveal: the two of them laughing at a lake, then Saturday circled, K, lemon cake. **This is a payoff that lands on the player's own choice.**
3. "Pour a glass of water at the sink." "Kristin finds no glass here." **Flat.**
4. The clock comes due: "A siren swells on the next street, then cuts off short, much closer than it should be." **Tension and a plant**, paid off when the patrol arrives "unusually quickly".
5. "Read the text on Michelle's phone." The phone is unlocked (passcode material): "Come to the house. Don't call." **The biggest payoff in 1A, and nothing gets in its way.**
6. A promise to Michelle cannot be made in 1A, so the closing line rarely shows there. In 2A to 3B it will.

**Where the set goes flat or samey, and the changes that fix it:**
- **Stacked written text.** On a turn that earns a reveal, a pressure line plus the reveal plus a nudge would be three written voices in a row. 1B already shows four nudge lines in one turn. **Change:** at most one appended line besides a reveal. A pressure or closing line is held when the turn earns a reveal, a beat or a nudge, and shows on the next quiet turn instead. Today `choose_cue` already skips the cue on beat and nudge turns; the reveal case is new.
- **The same failure sentence.** Three failed "find" commands in a row would all read "finds no X here". **Change:** the written failed search is only the last resort, after the concrete repair. Give it three variants chosen by the turn number:
  - "{protagonist} finds no {name} here."
  - "There is no {name} anywhere {protagonist} looks."
  - "{protagonist} looks for a {name} and comes up empty."
- **The clock lines.** Two per scene is enough. More would make sirens wallpaper.
- **Pressure people with no friction.** The written acts above each change what the player weighs: the supervisor turning toward them, Br's two-minute limit, Rebecca's one-minute hold. Keep that standard. Every line should make the next choice cost more, as the 1C watch design did with Br's bargain.
- **Closing lines** come from the person, not the narrator, whenever possible. That keeps promises social, so they are not bookkeeping.

## Build list (in order; Ringer tasks; story edits through the story CLI and then `entry_snapshots write`)

1. **M3 engine fixes:** the stemming fix, routing, the concrete repair sentence, and the written failed search with its 3 variants. Tests first. Rebuild M3 payloads (the repair text is only in retries, so first requests should be byte-identical).
2. **M4:** carry the discovery through a repair (engine), the `friend_phone` description, and `SL-1A-L` r2 with r1 narrowed. Check first that the loader accepts the shared commit.
3. **The front-hall alias** (story CLI) and the names check.
4. **M6 closing:** the cue is no longer sent to the model, plus the reveal-turn guard, `to` stored on threads, the speaker lines and the narrator line.
5. **M6 pressure:** the scene pool field, the 2B, 2C and 1A lines, and the at-most-one-appended-line rule.
6. Re-freeze the dry payloads (gate S, M3, M4, M6) and `frozen-sha256.json`. Run the Step 4 tests. Time each new pytest test and report any over 10 s.

## Combined paid proof (after the owner's word)

| Run | Lines | Requests | Dollars |
|---|---|---|---|
| M6 pressure 2B and 2C x 3 | 6 | about 8 | $0.010 |
| M6 closing x 3 groups x 3 | 9 | about 14 | $0.018 |
| M4-03, M4-06, M4-10 x 3 | 9 | about 15 | $0.020 |
| M3 full | 30 | about 48 | $0.062 |
| **Total** | **54** | **about 85** | **about $0.11** |

For the official scores, the full M4 adds about 71 requests ($0.09). The ceiling is already past with the owner's word, so this needs a fresh yes. Smoke one line per run first. Write the estimate before each run and the actual after.

## Risks and what I could not verify

- **Pressure seam:** the model's prose may contradict the appended act. For example, the supervisor may already have left in the reply. The paid proof reads for this.
- **Closing:** invented new detail in the prose just before "nothing new" is not caught by the engine.
- **M4 r2:** a shared `commits` across variants is unverified. So is whether `offered_opportunities` lists both handles before either is earned (it should, since each has `earn_when` and text).
- **M3:** 10.1-style lines (no refusal, prose shows the absent thing) stay uncaught. Expect 1 to 3 strict misses.
- **Removing "End on something already here" on closing turns** is a possible further cut, untested and not proposed.

## Evidence (free checks run for this design)

- `_name_words_in_command` (by import, no model): "coffee maker" is player-named for "Make a cup of coffee in the kitchen." (True); "coffee filter" and "coffee grounds" are not; "glass of water" is player-named for "Pour a glass of water at the sink.".
- Saved M4 replies: discovery dropped by a repair whose problems never named it in exactly 2 lines (M4-05 s2, M4-06 s1, both `bad_parent` on an addition hung on the phone); the other drops (M4-07 s1, M4-09 s2, M4-12 s1) were denials.
- Cue-move ledger: the 3B closing replies re-listed the promise as a commitment; the refusals were `name_not_available` on `commitments.0.to`.
- Source read: `SL-1A-L` has one variant (`earn_when` "looks closely at the wall calendar, the photograph or the refrigerator"); `friend_phone` has no description; `friend_home` has no "front hall" alias; thread facts store `promiser` but not `to` (`draft_threads._new_thread`).

## Owner decisions (2026-12-12, "yes to all")

Approved and ordered built: the written pressure lines (2B, 2C, 1A); the closing speaker lines and storing who a promise was made to; M4-06 scored on the whole command; the strict M3 count; no kitchen fixtures declared. Building follows the build list above, one Ringer task each. **Not approved yet: the combined paid proof** (about 85 requests, about $0.11; needs the dollar ceiling raised from $1.75 to about $1.90 and the request ceiling past 1,730).
