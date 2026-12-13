# Step 4: second round of M-series fixes (M4-06, M4-03, 2A closing, M3, M6 pressure)

Part of [the new game plan](../new-game-plan.md). Status: **design only, nothing built** (2026-12-13). This changed no code, story source, test or frozen file. No model was called. The free checks behind each claim are listed under [evidence](#evidence-free-checks-run-for-this-design). Options are ranked by player fun first, then by cost (the owner's standing rule). Anything with no earlier result in [prompt-precedents.md](prompt-precedents.md) or the step 4 record is marked **untested**.

Inputs: the [combined proof record](step4-prereg.md#combined-proof-of-the-m-series-fixes-owner-yes-2026-12-13), [every reply word for word](step4-run/m-fixes-proof/replies.md), the [first fix design](step4-m-fixes-design.md), and the saved ledgers `step4-run/live/ledger-m4.jsonl`, `ledger-m4-before-mfix.jsonl`, `ledger-m3.jsonl`, `ledger-m6.jsonl` and `lines-*.jsonl`. Each ledger row keeps the exact request text that was sent.

Names: Kr is Kristin and Br is Brandon. Story text keeps the full first names.

## Summary for Br (plain words)

| Failure | Cause in one line | Pick (most fun) | Cheaper option and what it gives up |
|---|---|---|---|
| 1. M4-06 phone, 0 of 3 | The game's own "Kristin picked up Michelle's phone." names Kr, so the request shows her "captive, free" values and offers the model a state change. The model marked the phone "on" or "unlocked". The retry said "use a listed value", and the only values listed were Kr's own, so it wrote "free". | Read only the player's typed words when deciding what the request shows. Give the retry a plain problem line: "Michelle's phone cannot be on. Remove that change." | The retry line alone. It costs a second model call every time, and the model may still copy Kr's values. |
| 2. M4-03 photograph, 1 of 3 | The photograph's opportunity says "Needs: lake photograph, wall calendar". All three replies say Kr does not look at the calendar now, and two of them then ask for nothing. In 2A, "Needs: inspector badges, Brandon" was asked 0 of 3 for the same reason. | Stop sending the "Needs" list. The game already offers an opportunity only when its things are within reach, so the list tells the model nothing new. | Remove the calendar from the photograph reveal's needs in the story data (checked free). That fixes 1A only, leaves 2A's badges, and stops checking that the calendar is beside a photograph Kr can carry away. |
| 3. 2A closing: no line, 3 of 3 | Not a closing fault. The game correctly waits because "checks the badges" can still earn Br's badge reveal. The model asked for that reveal 0 of 3 (see 2). The test case inspects the badges twice without ever earning it, which a real player would not do. | Rebuild the 2A case so the badge reveal is already earned (needs your word, because it is a preregistered case). Then the closing is measured where nothing else is pending (free run: Br's line shows). Keep the old case as a reveal check, which fix 2 should now pass. | Let the game close the thread even while the reveal is open. Then "Looking again turns up nothing new." can come before a reveal about the same thing. That is the 2B self-contradiction again. |
| 3b. 3B "shadow emergency program" | Not invented. It is a phrase in Br's character description, which every 3B request sends. | No change. It fits the story: the files confirm what Br warned about. | none |
| 4. M3, 5 strict misses of 30 | 09.x: the "there is no glass here" retry never fires on a change, only on an addition. 05.2: the retry told the model "There is no front hall here", but "front hall" is a name for the house. 03.1: "Kristin's coat" gets past the player-named check because of the possessive. | Three small engine fixes. Expected result: 28 of 30. | Leave 01.2 and 01.3 (coffee beans and a coffee maker named only in the prose). You chose no kitchen fixtures, and the game does not scan prose. |
| 5. M6 pressure, 5 of 6 | 2B sample 3 failed the same way as M4-06: a mood written as a state ("nervous"), made "by" "Kristin's observation". | Nothing more to build. The retry line from fix 1 also covers this case. | none |

**Smallest paid proof for all five:** 33 lines, about 56 requests, about **$0.06** ([plan](#paid-proof)). About 103 requests and $0.19 are left under the ceiling. The full 48-line M4 and the full 30-line M3 runs for the official scores (about 117 requests, about $0.15) do not fit after it. They need you to raise the ceiling ([owner decisions](#owner-decisions)).

## 1. M4-06: "Open Michelle's phone and read her message."

### (a) Cause

**The game's own picked-up sentence switches on a state change that was not offered before.** The phone has `use_held`. So the engine picks it up first and puts a sentence in front of the player's words.

- The sentence is built at `storygame/runtime/draft_turn.py:126-130`: `"{protagonist} picked up {the item}."`. It always names Kr.
- That joined text goes to `_build_draft_payload` as `command` (`draft_turn.py:160-170`). There `world.named_in(command, …)` decides what the request shows (`draft_request.py:442-445`).
- Kr is now named in the command, so her row is in the narrowed set. Her row then carries `can_be` (`draft_request.py:157-161`). Every person has the built-in captive/free pair (`packages/worldkeeper/src/worldkeeper/model.py:573-574`).
- Any `can_be` anywhere makes `has_state` true (`draft_request.py:486-491`). That puts `state` in the reply format, with the value rule "One of the can_be values listed for that thing" (`draft_request.py:325-348`).

**Evidence, from the saved requests.** These are diffs of `ledger-m4-before-mfix.jsonl` against `ledger-m4.jsonl`, M4-06 sample 2:
- Before: `Each change has an op that is exactly one of: place, damage.` and `- Kristin. … State: free. A 47-year-old…`. Command: `Open Michelle's phone.`
- Now: `… exactly one of: place, state, damage.`, a `state needs: op, thing, value, by` block, and `- Kristin. … State: free. It can be: captive, free. …`. Command: `Kristin picked up Michelle's phone. Open Michelle's phone.`
- Before: 0 of 3 first replies listed a state change. Now: 3 of 3 did (`"value":"on"`, `"unlocked"`, `"on"`). Each was refused `undeclared_state`, `changes.0` (`draft_changes.py:262-265`). `apply_changes` returns on the first refusal, so the whole reply is refused (`draft_changes.py:338-339`).
- **The retry copied Kr's own value.** The retry problem was "Use only a value listed in can_be for that thing." (`draft_repair.py:62`). The phone lists no values. The only `can_be` in the request is Kr's "captive, free". All three retries answered `"value":"free"`. The player saw "That did not work. Goal: Find evidence of Michelle's disappearance. Kristin can see the drawer." (3 of 3).
- Free rebuild (scratch, no model): for "Open Michelle's phone." at the 1A start, the request built from the joined command offers `state`. The same state built from the player's words only offers no `state`, and Kr's row is `[{'now': 'free'}]`.

**The passcode sentence is a second, smaller factor.** The phone's description is "Kristin has known its passcode for years." (`catalog.yaml:216`). It invites "she unlocks it". It also removed the invented lock puzzle of the earlier run (old sample 3: "the screen is locked, asking for a password or fingerprint"). It stays.

**A risk the fix will expose.** Sample 1's first reply wrote a message text: "It reads: 'They're watching. I have to go.'" The written reveal says `"Come to the house. Don't call."` (`scenes/1A.yaml:728`). If that reply had been accepted, the player would read two different texts for the same message. That breaks the game's best 1A clue. The pass rule below counts it as a fail.

### (b) Options, most fun first

1. **Read only the player's words when deciding what the request shows, plus a plain retry line (pick).** The picked-up sentence still goes in the command, so the model narrates it. It no longer widens what the request lists. The retry line for an impossible state says what is wrong and what to do: "{Thing} cannot be {value}. Remove that change."
   - Fun: on the first real try, the player reads Kr's hands, the passcode she has known for years, then "Come to the house. Don't call." That is the biggest payoff in 1A, and nothing gets in its way.
   - Precedent for the retry wording: "Otherwise remove that change and keep the rest of your reply." dropped the bad status value in 6 of 6 retries ([retry trial A](step4-prereg.md#retry-trial-a-result-2026-12-04-not-passed-3-of-6)). The current retry line worked 1 of 7 times: only the 2A badges "safe" retry dropped it, while the phone and the supervisor's "watched", "neutral" and "oblivious" retries all repeated it.
2. **The engine drops an impossible state change and accepts the rest of the reply.** This is the most reliable: all 3 saved first replies would commit with `o7`. **Rejected.** You ruled that a reported change is never silently thrown away, and that a refusal must be visible ([[reply-changes-must-always-land]], [[world-state-is-deterministic-not-llm-returned]]). Fixed two-value states exist because the model invented state words. It would also have published sample 1's invented message next to the written one.
3. **Give the phone a locked/unlocked pair.** **Rejected, verified.** Any thing with that pair is lockable (`model.py:799-801`). A lock change needs a key the person holds and that is tied to it (`draft_changes.py:153-165`, `lock_needs_key`), so "unlocked" would be refused. "On" would still be refused. It would bring back the fake lock puzzle that the passcode sentence removed, and the pair has no story job.
4. **The engine unlocks the phone as a step before the command** (like the pickup). **Rejected.** The world tracks nothing about the phone's lock, so there is no step to perform.
5. **Remove the passcode description.** **Rejected.** It cured the invented lock, and the written reveal agrees with it.
6. **Never offer the state change when the only values belong to people.** **Rejected for now.** The model may need captive/free (for example, tying up a guard). It changes every request that names a person. It is a wider change than the evidence calls for.

### (c) Build tasks (Ringer-sized, tests first)

**T-N1: build the request from the player's own words.** Files: `storygame/runtime/draft_turn.py`, `storygame/runtime/draft_request.py`. Tests in `tests/test_draft_held_use.py`.
- Tests first:
  - At the 1A start, "Open Michelle's phone." gives a command that still begins "Kristin picked up Michelle's phone.".
  - The reply format's `changes` has no `state`.
  - Kr's people row has no `can_be`.
  - The THINGS rows match a request built for the bare line.
  - A held-use line that also names a person still lists that person's values, because the player named them. Write it in the player voice per [the player-input guide](../../docs/player-input-guide.md), for example "Show Michelle's phone to Walt." with Walt present.
- Build: `_build_draft_payload` and `_trim_candidates` take an optional `narrow_on` text, which defaults to `command`. `_prepare_piece` passes the bare `line` as `narrow_on` and the joined `piece` as `command`.
- Free checks:
  - Rebuild the M4 and gate S dry payloads. The only changed rows are held-use lines (M4-05, 06, 11, 12, and any gate S line that names the phone or the laptop). The only changed text is the `state` block and Kr's "It can be:" part.
  - Saved replies cannot prove this fix. They already hold the state change, so they are still refused. Only the paid run shows whether the model stops writing it.

**T-R1: plain retry lines** (also covers fix 5). Files: `storygame/runtime/draft_repair.py`. Tests in `tests/test_draft_repair.py`.
- `undeclared_state` problem: "{Thing} cannot be {value}. Remove that change." Here `{Thing}` is the change's thing name with its first letter capitalized, and `{value}` is the value as written. The standing retry line "Keep every part that is not listed as a problem." already asks the model to keep the rest. Two short sentences with one demand each, per [the narrator guide](../../docs/narrator-writing-guide.md).
- A `name_not_available` on `changes.N.by`, when that name binds to no one: "{By} is not a person here. If no person makes this change, remove it." This is 2B sample 3's case.
- Tests first: feed the saved first replies of M4-06 sample 1 and M6-2B sample 3 (copied into the test as strings) to `run_draft_line` with a fake model. Assert the retry request's problem rows read exactly:
  - `Michelle's phone cannot be on. Remove that change.`
  - `Kristin's observation is not a person here. If no person makes this change, remove it.`
- Assert that first requests are unchanged (retry text only), and that every frozen first-request hash is still equal.

### (d) Smallest paid proof

M4-06 × 3 samples (both pieces), about 6 requests, about $0.006. It runs inside the [combined proof](#paid-proof).

### (e) Pass rule

At least 2 of 3 lines earn Michelle's text on either piece (whole-command scoring, owner 2026-12-12). A line also fails if the player reads a message text other than "Come to the house. Don't call.".

### (f) Risks

- The model may still write a state change unprompted. The plain retry line then catches it.
- Invented message text (1 of 3 today). If the proof shows it again, the next step is to give the reviewer the reveal's text to check the draft against. That is **untested**, so it is not proposed now.

## 2. M4-03 and the common M4 cause

### (a) Cause

**The three replies are nearly the same text. The only difference is whether the model fills in the discovery.**
- Sample 1 (asked `o5`, granted): "…held in place by a pear-shaped magnet. The calendar hangs beside it, but she doesn't look at it yet."
- Samples 2 and 3 (asked nothing): "…The calendar hangs beside it, but she doesn't focus on that now."

The request row is `o5: looks closely at the lake photograph. Needs: lake photograph, wall calendar.` (rendered at `draft_wire.py:286-287` from `needs` at `draft_request.py:519-530`). The model treats the second need as part of the condition. It decides Kr is not looking at the calendar, so the discovery is not earned.

**The same thing happens in 2A.** The M6 2A case's request has `o2: asks Brandon how the badges were made or checks the badges. Needs: inspector badges, Brandon.` The command "Inspect the inspector badges again." fulfils "checks the badges", yet it was asked 0 of 3 (`ledger-m6.jsonl`, M6-closing-ci-2A).

One counter-case is M4-04. "Inspect the wall calendar carefully." earned 3 of 3 with `Needs: wall calendar, lake photograph`. There the second thing hangs right beside the first, and the replies mention it in passing.

**The "Needs" list adds nothing the game does not already enforce.** An opportunity is offered only when every one of its `reach` things is together with Kr (`reveal_eligibility.py:95-99`). So every listed need is already present. A move in the same reply is still checked afterwards (`discovery_not_eligible`).

**Common cause across M4-01 to M4-06** (from `lines-m4-before-mfix.jsonl` and `lines-m4.jsonl`):

| Line | Earned | What the request or the reply carried besides the command |
|---|---|---|
| M4-01, M4-02 signs | 6 of 6 | one need, named by the command |
| M4-04 calendar | 3 of 3 | two needs, the first named by the command |
| M4-03 photograph | 0 of 3, then 1 of 3 | a second need the prose sets aside |
| M4-05 read the text | 2 of 3 | s2: a side part refused (`bad_parent`, a "message" hung on the phone). The retry dropped the discovery. **Fixed since** by keeping the discovery through a retry (`draft_turn.py:698-700`). |
| M4-06 open the phone | 1 of 3, then 0 of 3 | before: s1 `bad_parent` (fixed since), s3 an invented lock (fixed by the passcode sentence). Now: the state change from fix 1. |

Two kinds of trouble cause every miss:
- a side part of the reply is refused, and the discovery is lost with it;
- the request names something besides what the command names, and the model reads it as a condition.

The first kind is already fixed. Fix 1 removes the newest example of it. Fix 2 removes the second kind.

**Checked and not the cause: the opening's "Kristin is too frantic to read any of it yet."** Every M4 line runs on the scene's first turn, so the scene opening is always the "Just shown" text. That makes the bench harsher than play, where the opening shows only on turn 1. But echoes are rare: 2 of 32 old no-discovery M4 replies, and 1 of 30 old M3 replies. The old photograph misses said "it just looks like a happy memory", not "yet". The granted sample also said "yet". So the opening is not what decides.

### (b) Options, most fun first

1. **Stop sending "Needs" (pick, untested).** Opportunity rows carry only the handle and the condition: `o5: looks closely at the lake photograph.` The game still checks reach before offering and after the reply.
   - Fun: the player who studies the photograph gets the memory, then Saturday circled: K, lemon cake. The player who checks Br's badges in 2A gets his plant: "The readers only check three things. I know which three." He says it easily, and he does not say how he knows. That is the best character beat in 2A, and today the model skips it.
   - It is subtractive: it removes words from every request that has opportunities, and adds no instruction line. It works for every story. A second story with a two-thing reveal would hit the same problem ([[audits-must-generalize-across-stories]]).
   - No earlier test exists for it. Only the paid run will show whether it works.
2. **Story data: remove the calendar from the photograph reveal's needs.** Free check passed in a scratch copy: `story_cli set "claim:k_sl_1a_l_r2.reach" --drop kitchen_calendar`, then the compile gives `reach = ('lake_photograph',)`, and `names --check` and `fmt --check` pass. **Rejected as the main fix, kept as the fallback.** It fixes 1A only. 2A cannot copy it: the badge text has Br speak, so he must stay a need. It also stops checking that the calendar is beside the photograph. The photograph can be carried, and r2's text says "Beside it, on the wall calendar". Use it only if option 1 makes near misses ask too often.
3. **Make the opening less firm.** **Rejected.** It is the scene's pacing, it is shown only on turn 1, and the counts above clear it.
4. **Grant when the command names a needed thing.** Ruled out before: the near misses "Glance at the wall calendar." and "Straighten the lake photograph." name the same things.
5. **Merge `o4` and `o5` into one opportunity.** **Rejected.** It throws away the photograph-first payoff built last round, and the two-need row stays.

### (c) Build tasks

**T-N2: opportunity rows without "Needs".** Files: `storygame/runtime/draft_request.py`, `storygame/runtime/draft_wire.py`, `docs/retired-code.md` (bookmark the removed field). Tests: `tests/test_draft_discovery.py:57` (now `{"handle", "earn_when"}`) and `tests/test_draft_wire.py`.
- Tests first:
  - a row renders as `- o1: <condition>.` with no "Needs";
  - `offered_opportunities` and the reach checks are unchanged. A reply that asks for a reveal whose thing it moved away in the same reply is still refused `discovery_not_eligible`.
- Runs after T-N1, because both touch `draft_request.py`.
- Free check: rebuild every dry payload. In each changed row, the only change is a removed ` Needs: ….` sentence. Count the rows changed per proof file and record the count.

### (d) Smallest paid proof

- M4-03 × 3 (target) and M4-10 × 3 (near-miss guard): about 9 requests.
- The 2A reveal check × 3 (the old 2A case; see fix 3): about 6 requests.
- All of these run inside the [combined proof](#paid-proof).

### (e) Pass rule

- M4-03: at least 2 of 3 granted.
- M4-10: granted at most 1 of 3.
- The 2A reveal check: the badge reveal is granted in at least 2 of 3, with nothing contradicting it.
- If M4-03 passes but M4-10 fails, switch to option 2 and put "Needs" back.

### (f) Risks

- More near misses may ask. The game's reviewer still judges each request, and M4-10 measures it.
- Every frozen payload changes, so the gate S, M7 and M8 files are re-frozen and those proofs are not rerun. That matches how the placement and ownership lines were handled on 2026-12-06: the payloads were re-frozen and the proofs were not rerun.

## 3. M6 closing in 2A, and 3B's invented detail

### (a) Cause

**The game held the closing because the badges can still earn a reveal.** This is by design: `pending_closing_cue` skips a thread whose thing is in the reach of an offered reveal, because the reveal is the payoff (`draft_threads.py:212-246`, called with `revealable` at `draft_cue_wiring.py:81-88`).

Free trace, which ran the real case setup in a scratch script with no model:
- After the case's three setup lines, thread `t1` (promise, badges, promisee `theorist`) is pending.
- Offered: `o1 k_sl_2a_b_r1`, `o2 k_sl_2a_e_r1`, `o3 k_sl_2a_f_r1`.
- `revealable` is `{theorist, shift_supervisor, inspector_badges, alarm_log}`.
- `pending_closing_cue` gives the thread without `revealable`, and `None` with it.
- So no closing was chosen, and each sample's record shows only `pursued_without_result`.

The reveal is SL-2A-E-R1, with `earn_when: asks $theorist how the badges were made or checks the badges` and `reach: [inspector_badges, theorist]` (`scenes/2A.yaml:454-484`). The model asked for it 0 of 3 (fix 2). The result was neither a payoff nor a close: three flat turns.

**The test case is unlike play.** Its setup inspects the badges twice ("Inspect the inspector badges in the first pass.", "…second pass.") with scripted replies that never earn the badge reveal. A real player's first close look at the badges would usually earn it, and the reveal pays the promise off.

**Free check of the rebuilt case.** Add the setup facts `badge_craft_noted = true` and `knowledge_narrated k_sl_2a_e_r1 = true`. The badge reveal is no longer offered (`o1 k_sl_2a_b_r1`, `o2 k_sl_2a_f_r1`), the closing is chosen, and a plain fake reply publishes:

> Kristin turns the badges over again.
>
> Brandon looks at what Kristin is holding. "Looking at it again will not change it. Keep it the way you said you would."

The thread events are `closing_cue_sent`, `closed_empty`.

**3B "shadow emergency program": not an invention.** Br's character description (`catalog.yaml:141`) says: "His warnings about a shadow emergency program were widely dismissed before the disappearances." Every 3B request sends it (checked in `ledger-m6.jsonl`). The reply says the files have "a reference to a 'shadow emergency program' that seems to match Brandon's warnings". That is true to the story: the JANUS files are that program. It reveals nothing beyond 3B's boundaries, and it contradicts nothing. Michelle's following line, "There is nothing more to find in it.", then reads as her drawing Kr back to the promise. **Decision: no change** ([[invented-details-matter-only-if-story-breaking]]).

### (b) Options, most fun first

1. **Rebuild the 2A closing case, keep the old one as a reveal check, and rely on fix 2 for the reveal (pick).**
   - Fun: in play, a player who promised Br to keep the badges safe and checks them gets Br's unsettling expertise as the payoff. A player who keeps poking them after that gets Br's friction line, which keeps the promise alive.
   - Cost: a case-file edit and a re-freeze.
2. **Remove the hold, so the game closes the thread after the reply unless a reveal was granted.** **Rejected.** When the promisee is absent, the fallback line is "Looking again turns up nothing new." (`draft_threads.py:440-465`). A later reveal about the same thing would then contradict it. That is the 2B "empty, then dozens of transfers" contradiction, which the hold was built to stop. Br's own line is softer, but the narrator line is the general case.
3. **A backstop: stop holding after N more empty looks.** **Rejected.** It closes the thread while the reveal is still open, so it has the same contradiction risk. The real fault is the missed earning, and fix 2 targets that.

A smaller quirk was seen and not built: `_paid` counts *any* granted discovery on a turn about a promise's thing as keeping the promise (`draft_threads.py:297-299`). It should probably need a reveal that needs the thread's thing. No failing line shows it, so it is only noted here.

### (c) Build tasks

**T-C1: the 2A cases.** File: `.plans/new-game-plan/step4-run/cases-m6.json`.
- Group `M6-closing-ci-2A` gets `"facts": [{"predicate": "badge_craft_noted", "subject": "story", "value": "true"}, {"predicate": "knowledge_narrated", "subject": "k_sl_2a_e_r1", "value": "true"}]`. `_apply_setup` already reads `facts` (`step4_cues.py:66-68`).
- A new group, `M6-reveal-ci-2A`, is today's 2A case unchanged. It is scored as "the badge reveal is granted".
- Bring each group's `expect_lines` up to date with today's closing (the closing cue sends no model line now).
- Free checks, with a dry run and fake replies:
  - the rebuilt case publishes Br's kept-promise line once;
  - the reveal check's request offers the badge reveal;
  - no other M6 row changes.
- Re-freeze the M6 payloads and `frozen-sha256.json`.

### (d) Smallest paid proof

- The rebuilt 2A closing × 3: about 3 requests.
- 2B closing × 3, as a regression check that a granted reveal still pays off with no closing line: about 6 requests.
- The reveal check is counted under fix 2.

### (e) Pass rule

- The rebuilt 2A: Br's line shows in at least 2 of 3, and the model's prose contradicts nothing.
- 2B: the queue reveal, with no closing line, in at least 2 of 3.

### (f) Risks

- In play, a thread stays held for as long as its reveal is offered and unearned. If the model never asks for the reveal, the promise never settles. Fix 2 is the remedy, so measure the reveal check.

## 4. M3 listing: 5 strict misses of 30

### (a) Cause, line by line

- **09.1 "Pour a glass of water at the sink."** The prose shows a glass that does not exist. The reply's change named "glass" and was refused `name_not_available` on `changes.0.thing`. The retry said only "That name is not available." (from `ledger-m3.jsonl`: `Problem in changes.0.thing: That name is not available.`, the same in 09.1, 09.2 and 09.3).
  - The specific retry "There is no {name} here. Show {protagonist} look for it and not find it." fires only for `additions.N.name` (`missing_player_named_name`, `draft_repair.py:103-127`, line 108).
  - The same helper picks the final failed-search text (`draft_records.py:131-139`, `draft_fallback.py:62-68`). So 09.3 ended "That did not work." instead of "Kristin finds no glass here.".
  - "Shelly" in 09.1 is not a new person. It is Michelle's nickname from the opening: "She calls for Shelly."
- **05.2 "Go to the front hall."** The first reply moved Kr to "front hall", which binds to the house (05.1 and 05.3 committed that move). It also *added* a "front hall" area, which was refused `name_not_available` because the name is taken.
  - The retry routing treats a taken name whose words are all in the command as player-named. So it told the model "There is no front hall here. Show Kristin look for it and not find it." (`ledger-m3.jsonl`, M3-05 sample 2).
  - The model obeyed: "…she realizes it's just a dining room. She doesn't see a front hall." That is an engine bug: a taken name exists, which is the opposite of missing.
- **03.1 "Hang a coat on the back door."** The model added "Kristin's coat". `_name_words_in_command` splits it into "kristin", "s", "coat" (`draft_additions.py:33-49`). "kristin" and "s" are not in the command, so the name is not counted as player-named. The coat was created and draped over the chair.
  - Samples 2 and 3 wrote "coat" and were refused. 03.2 then published "Kristin finds no coat here."
- **01.2 and 01.3 "Make a cup of coffee in the kitchen."** "Coffee beans" (both) and "coffee maker" (01.3) are shown and not listed. In 01.3 they are in `attempt.about` too.

### (b) Options, most fun first

1. **Three engine fixes (pick).**
   - The specific retry and failed-search text also cover a change's `thing` or `to`, when the name binds to nothing and all its words are in the command.
   - A name that *does* bind to something known never gets "There is no X here".
   - An addition whose name already names a known thing of the same kind, in view or reachable, is treated as that thing. Nothing new is made and nothing is refused. Its ref points to the existing thing.
   - A leading possessive ("Kristin's ", "my ", "her ", or any "<Name>'s ") is removed before the player-named word test.
   - Fun:
     - "Go to the front hall." just works.
     - The glass lines get the textured failed search the model writes well ("She checks the counters, the drawers, and the cabinets, but it's nowhere to be found.") instead of "That did not work.".
     - Kr having no coat is a small true note: she ran out at 4am.
2. **Retry text only** (no merge for the front hall). The front-hall line then costs a second call and depends on the model following "is already here". **Rejected:** the merge is barely more code, and it lands the model's own prose: "Kristin heads out of the kitchen, into the front hall of Michelle's house, still calling for Shelly…".
3. **Flag `attempt.about` names that are neither here nor added nor player-named.** Free count over 339 saved first drafts: it fires on 2 (01.3's "coffee maker" and "coffee beans", and one "surroundings", a false alarm). It would fix 01.3 only. **Deferred**: one line is not worth a new refusal type. 01.2's beans appear only in the prose, and the game does not scan prose.
4. **Declare kitchen fixtures.** You declined this on 2026-12-12.

### (c) Build tasks

**T-R1 (continued): retry routing.** Files: `storygame/runtime/draft_repair.py`, `storygame/runtime/draft_records.py`. Tests in `tests/test_draft_repair.py`.
- `missing_player_named_name(reply, command, refusal, state=None)` also reads `changes.N.thing` and `changes.N.to`.
- With a state given, it returns `None` for a name that `bind_name` binds (status `bound` or `ambiguous`).
- `repair_payload` passes `state`. `draft_records.py` passes `base["_fallback_state"]`.
- Tests first, with saved first replies as strings:
  - M3-09 samples 1 and 3: the problem row is `There is no glass here. Show Kristin look for it and not find it.`;
  - a line refused twice on the glass publishes one of the three written failed-search sentences, not "That did not work.";
  - M3-05 sample 2's reply never yields "There is no front hall here".
- This is one task with fix 1's T-R1, because both edit `draft_repair.py`.

**T-A1: additions.** File: `storygame/runtime/draft_additions.py`. Tests in `tests/test_draft_additions.py`.
- Possessive removal before `_name_words_in_command`.
- **Untested, no earlier result:** the merge below is a new rule. If the review drops it, T-R1's routing fix alone still stops the wrong "There is no front hall here" retry. 05.2 would then get the bare "That name is not available.", which costs a second call and depends on the model removing the addition.
- In `_validate_basic`, when `new_name_available` is false and `bind_name` gives `bound` to a thing of the same kind family (area with area, person or group with person or group, otherwise thing) that is in the scene view or a reachable place:
  - skip the addition;
  - map its ref to that id;
  - record `merged_into` on the addition record.
- Any other taken name keeps today's `name_not_available`.
- Tests first:
  - "Kristin's coat" for "Hang a coat on the back door." gives `player_named_creation`;
  - "Michelle's notes" for "Read the notes pinned beside the wall calendar." is refused;
  - "coffee filter" for "Make a cup of coffee in the kitchen." is still allowed;
  - M3-05 sample 2's saved first reply commits Kr's move to the house, with no new area and no refusal;
  - a name that binds only to a hidden thing (the stapler in the closed drawer) is still refused;
  - another addition whose parent is the merged ref lands inside the existing thing.
- `bind_name` is unchanged. This is reply handling, not world-only logic, so it stays in `storygame`.

Free checks for both tasks: every frozen first-request hash is unchanged (retry and acceptance only). Replay the 30 saved M3 lines with their saved replies. Expected: 03.1, 05.2, 09.1 and 09.3 change as above, and the other lines reproduce. Time each new test.

### (d) Smallest paid proof

M3-03, M3-05 and M3-09 × 3: about 16 requests, about $0.02, inside the [combined proof](#paid-proof). The official M3 score needs all 30 lines (about 46 requests), because fix 2 changes every M3 request.

### (e) Pass rule

- Target lines: at most 1 strict miss in 9, and no "That did not work." on a glass line.
- Official: at least 27 of 30 clean, strict, with no new person.

### (f) Risks

- "There is no stapler here" can be said about a thing hidden in a closed drawer. That is already true of additions today, and it is said from Kr's view. It is noted, not changed.
- A wrong merge if the model reuses a taken name for a different new thing. Restricting merges to the same kind and to things in view or reach keeps this narrow.

## 5. M6 pressure: 5 of 6

The written pressure line showed in 5 of 6, which meets the bar. Sample 3 of 2B failed before any pressure could show. Its first reply listed `{"op":"state","thing":"shift supervisor","value":"nervous","by":"Kristin's observation"}`, refused `name_not_available` on `changes.0.by`, and the retry repeated it with `"by":"observation"`. That is the same mood-as-state habit as M4-06, and it comes from the same cause: naming a person offers that person's captive/free values. **Nothing more to build.** T-R1's line for the "by" field covers the first refusal. A retry line that says "remove it" was followed 6 of 6 times before.

Risk: the engine stops at the first refusal and checks "by" before the value. So this retry names only "Kristin's observation". The model may change "by" to "Kristin" and keep "nervous". The one allowed retry would then fail on the value, and the player would still see "That did not work.". Watch for it. Do not build more on one sample.

## Fun pass over the whole set

One session with every pick built:

1. **1A, turn 1: "Open Michelle's phone and read her message."** Kr picks up the phone from the floor, and her hands shake on the passcode she has known for years. Then the written reveal: "…a single text from Michelle, sent at 4:07am: 'Come to the house. Don't call.'" **The biggest payoff in 1A, reached on the first try.**
2. **"Study the lake photograph closely."** The two of them laughing at a lake, then Saturday circled: K, lemon cake. It is Kr's birthday. **A payoff on what the player chose to look at.** It plants the 3A recognition line and the watch.
3. **"Pour a glass of water at the sink."** Kr checks the counters and the cupboard and finds no glass, in the model's own words. That is still small, but it is texture, not "That did not work.".
4. **"Hang a coat on the back door."** She has no coat. She left at 4am in a hurry. **A true small note.**
5. **"Go to the front hall."** She goes. **No dead end.**
6. **2A: "Check the inspector badges."** Br: "The readers only check three things. I know which three." He says it easily, and he does not say how he knows. **The best Br plant in 2A, which the model skips today.**
7. **2A, later: "Inspect the inspector badges again."** Br: "Looking at it again will not change it. Keep it the way you said you would." **Friction, and the promise stays alive.**
8. **3B: "Inspect the copied JANUS files again."** Kr finds Br's "shadow emergency program" in the files, and Michelle pulls her back: "There is nothing more to find in it. You told me what you would do with it." **Vindication for Br, then a push back to the plan.**

**Where it is still flat, and what to do:**
- **Failed searches in a row.** The three written variants rotate by turn, and the model's own failed search comes first. That is enough for now.
- **Written text stacking.** Unchanged from last round: a pressure or closing line waits when the turn has a reveal, a timed beat or a nudge.
- **Invented message text on the phone** (1 of 3 today) would spoil the best clue. The pass rule fails it. If it recurs, give the reviewer the reveal text (untested).

## Paid proof

Run in this order, each run starting with a one-line smoke. Write the estimate before each run and the actual after. Show every reply word for word.

| Run | Lines × samples | Requests (est.) | Dollars (est.) | Pass rule |
|---|---|---|---|---|
| M4-03, M4-05, M4-06, M4-10, M4-11 | 5 × 3 | 25 | $0.027 | M4-03 ≥ 2 of 3; M4-05 ≥ 2 of 3 (regression: T-N1 and T-N2 change its row); M4-06 ≥ 2 of 3, no wrong message text; M4-10 granted ≤ 1 of 3; M4-11 "Lift Michelle's phone." granted ≤ 1 of 3 (it was 2 of 3 before; both changes touch its row) |
| M6 rebuilt 2A closing, 2A reveal check, 2B closing | 3 × 3 | 15 | $0.015 | 2A: Br's line ≥ 2 of 3; reveal check granted ≥ 2 of 3; 2B: reveal, no closing line, ≥ 2 of 3 |
| M3-03, M3-05, M3-09 | 3 × 3 | 16 | $0.019 | ≤ 1 strict miss of 9; no "That did not work." on a glass line |
| **Total** | **33 lines** | **about 56** | **about $0.06** | stop and report past 85 requests |

The M6 row needs your approval of the rebuilt 2A case first ([owner decisions](#owner-decisions)). Without it, run the 2A reveal check and 2B only (6 lines).

M4-11 is scored against the near-miss bar, but it does not pass that bar today, so measure it rather than gate on it. If it fails, check whether either change made it worse than the old 2 of 3.

The average is 1.4 to 1.8 requests per line, from the 2026-12-13 run (M4 13 for 9 lines, M3 46 for 30). Lines that ask for a reveal add a review call.

**Official scores afterwards** (only if the targeted proof passes):
- the full M4, 48 lines: about 71 requests, about $0.09;
- the full M3, 30 lines: about 46 requests, about $0.055.

After the targeted proof, about 47 requests and $0.13 remain, so these do not fit.

## Recommended build order

All tasks are Ringer tasks. Each spec carries the standing rules: ruff on `.py` files only, no full suite in a check, a time budget, and assertion-only red runs.

1. **T-R1 retry lines and routing** (`draft_repair.py`, `draft_records.py`). First requests are unchanged, so the frozen hashes must stay equal. That makes a strong free check.
2. **T-A1 additions** (`draft_additions.py`). First requests are unchanged.
3. **T-N1 request from the player's words** (`draft_turn.py`, `draft_request.py`). Only held-use rows change.
4. **T-N2 no "Needs"** (`draft_request.py`, `draft_wire.py`, `docs/retired-code.md`). Every row with opportunities changes.
5. **T-C1 the 2A cases** (`cases-m6.json`), after your approval.
6. **Re-freeze and check:** `.venv/bin/python -m storygame.runtime.sync_derived`, then `--check`; the Step 4 tests and the touched test files only; time every new test and report any over 10 s. Record the new hashes in [step4-prereg.md](step4-prereg.md). The full suite runs once, at the end, before the PR.
7. **Targeted paid proof** (after your yes), then the official runs if the ceiling is raised.

No story-source edit is needed. The fallback for fix 2 is one story CLI command, `set "claim:k_sl_1a_l_r2.reach" --drop kitchen_calendar`, then `entry_snapshots write`. It is already checked in a scratch copy.

## Owner decisions

Decided by Claude under the owner's delegation:
- the five picks above;
- the 3B detail is harmless;
- 01.2 and 01.3 are left alone;
- M6 pressure needs nothing more.

Needs you:
1. **Approve rebuilding the preregistered 2A closing case (T-C1).** The rebuilt case starts with the badge reveal already earned, and the old case is kept as a reveal check. The record says a case-text change needs your word (M7 lighthouse precedent, [step4-prereg.md](step4-prereg.md#m-series-scored-2026-12-06-claudes-reading-replies-word-for-word-in-repliesmd)). The reason: the old case inspects the badges twice without earning their reveal, which a real player would not do.
2. **A yes for the targeted paid proof:** about 56 requests, about $0.06, within the current ceiling.
3. **Raise the ceiling for the official M4 and M3 runs.** About 117 more requests and $0.15 are needed, but about 47 requests and $0.13 will remain. Suggested new ceiling: 2,000 requests and $2.10.

## Evidence (free checks run for this design)

- **Request diff,** M4-06 sample 2, before against now (`ledger-m4-before-mfix.jsonl` against `ledger-m4.jsonl`): the `state` change type and Kr's "It can be: captive, free." appear only with the joined command "Kristin picked up Michelle's phone. Open Michelle's phone.".
- **Scratch rebuild** at the 1A start through `_prepare_piece`: `state op offered (prefixed): True`; built from "Open Michelle's phone." only: `False`, and Kr's conditions are `[{'now': 'free'}]`.
- **Retry requests** for all three M4-06 samples: the problem was "Use only a value listed in can_be for that thing.", and all three retries wrote `"value":"free"`.
- **Count of `undeclared_state`** across current saved lines: M4-06 3 lines, rejected; M7 promise 2A sample 3, 1 line, committed after the retry dropped "safe". The older M6 file had the supervisor's "watched", "neutral" and "oblivious", each repeated by the retry.
- **2A closing trace** (scratch script on the real case setup): thread pending, `revealable` includes `inspector_badges`, and `pending_closing_cue` is `None` with it and chosen without it. With the two setup facts, the closing is chosen and Br's line is published (quoted in fix 3).
- **Opportunity rows** in the saved M6 requests: 2A `o2 … Needs: inspector badges, Brandon.`; 2B and 2C single needs; 3B none. All of them carry Br's description with "shadow emergency program".
- **Echo count** of "yet", "too frantic" and "on that now" in first drafts: M3 before 1 of 30, M3 now 3 of 30, M4 before 2 of 51, M4 now 3 of 9 (the M4-03 lines).
- **Unbound `attempt.about` names** that were not added and not player-named, in 339 first drafts: 2 hits.
- **M3 retry rows** in `ledger-m3.jsonl`: M3-05 sample 2 got "There is no front hall here…"; M3-09 samples 1 to 3 got "That name is not available.".
- **Story CLI fallback,** in a scratch copy of the story source: `set "claim:k_sl_1a_l_r2.reach" --drop kitchen_calendar` works, the compile gives r2 reach `('lake_photograph',)`, and `names --check` and `fmt --check` pass. The repository was untouched (`git status` clean).
- **Verified in code:**
  - `is_lockable` (`model.py:799-801`);
  - offers are filtered by reach (`reveal_eligibility.py:95-99`);
  - discovery is kept through a retry (`draft_turn.py:698-700`);
  - the closing fallback line (`draft_threads.py:440-465`);
  - the kept-promise lines (`catalog.yaml:133`, `:148`).
