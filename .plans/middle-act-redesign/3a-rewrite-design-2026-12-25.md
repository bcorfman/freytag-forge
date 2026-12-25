# 3A rewrite design, 2026-12-25

The owner asked: "terrible compared to 1A through 2C... the player needs to have actions that matter like they do in the other scenes."

This design turns 3A into a scene built on choices. It has one clock and three real decisions. It follows the bar set by 1C (hints that escalate, one deadline, a cost you can see) and by 2B (a person you have to win over, a sweep clock).

- Base: main 55f48be3.
- Story source only: 3A.yaml, 3A.match.yaml and catalog.yaml.
- No engine change.
- No 3B or 3C edits, so the 3C ending is untouched.

---

## 0. Engine facts this design relies on (read from code, not guessed)

- **When a beat fires** (`engine.py` ~1575-1640):
  - An event is due when `at_turn <= turns since entry` and its `when` matches. It fires once.
  - Events without a `where` are processed before events with one. Otherwise they keep file order.
  - Beats with an `equals: false` guard are put off until the pass after narration, so they see the facts the player's command just committed.
  - Only one beat text prints per turn.
- **Held text beats** (`_earlier_text_beat_due`, engine.py:1725):
  - A due text beat is held while any earlier text beat (lower `(at_turn, file position)`) is due, unfired and matching.
  - So one beat waiting for a quiet turn holds back every later beat. In today's 3A, a busy player can push the turn-8 lockdown back.
  - **This design removes `waits_for_quiet_turn` and `where` from every timed 3A beat.** The only exceptions are the two post-signal beats. Those sort first and only become due after the signal.
  - With that change, every clock beat fires on its turn. Two beats share a turn only when their `when` guards are mutually exclusive.
- **Beat-order validator:**
  - `beat_position_error` runs only on a *newly added* beat (`story_cli new beat --at-turn`; see tests/story_source/test_cmd_new.py). It does not check the whole file, which is why today's order (2,3,4,5,6,7,9,3,8,0,…) is legal.
  - Section 3.6 still gives the final order sorted by turn.
- **Authored handoffs** (`draft_turn.py:405-416`, `candidate_matcher.py:240`):
  - A claim whose realization has `draft_exact_handoff: true` fires its authored text only when its evidence groups cover the **whole command, in group order**.
  - The words `a`, `an`, `the` and `my` are dropped. Hyphens split words.
  - Exact matches win ties against loose ones.
  - Every evidence list in 3.8 was run through the real `_matches_whole_command` against every staging command, using the scratch script `/tmp/claude-1000/s/716789317763/scratchpad/ev3a.py`. The results are in 3.8.

---

## 1. The new scene in plain words

### Situation
Kristin and Brandon come down the transfer stairs into Michelle's block. These all play as they do today:
- the entry;
- the reunion (SL-3A-A);
- the watch payoff;
- the C-118-07 tag.

Michelle now states a **problem, not a plan** (changed `friend_points_3a`):
- the captives will rise on Kristin's word, but not into a sealed building;
- the surface gates need an authorization;
- the one man who has it thinks Michelle is another of their tests.

**The structural fix: everything the player acts on is in the room.**
- The senior official stands **behind the wired window of the treatment-wing door** at the far end of the floor. He can be seen and spoken to, and he can push a paper through the gap under the door.
- The transfer slip is clipped to that door.
- The conditioned captive is a man just brought back from treatment, now in the block.
- `medical_level` stays in the catalog as backstory, but nothing in 3A points there. That ends the dead-end trips.

### The clock
- **Turn 5:** the speaker says it plainly: "Lockdown of the lower blocks begins at the next count."
- **Turn 8:** the count comes. Two holding blocks boom shut, and the treatment-wing door is bolted from outside.

Anything the player wants to save has to happen before the count. After it, they can still win, but at a price that both 3B and 3C print.

### The three decisions

**Decision 1: win the official over to get the authorization.** He wants proof that this is not another test. There are three ways, each authored and hinted:
1. **The paper.** Show him his own entry in the data case. If the case went to Rebecca in 2C, recite the entry to him from memory instead.
2. **The voice he trusts.** Have Michelle vouch for Kristin. He has watched her all night.
3. **The word.** Say the changed word from the radio loop. This needs the player to have listened to the radio first (SL-3A-G).

When he is won over, he pushes the one-use authorization under the door.

Trying too early gets an authored refusal that is also a hint: "Show me something they did not write for me." This covers opening the door, freeing him, asking him for the codes, or just talking to him.

If he is never won over, he pushes the authorization under the door anyway at the count, as the door is bolted. The runner brings it to Kristin. She is late, and he is left behind.

**Decision 2: free him, at the price of two blocks.** This is open only after he believes her and before the count.
- Brandon can open the treatment-wing reader. It is the same make as the checkpoint reader he called "Good bones."
- **The price:** the door's alarm brings the count *now*. Two blocks seal at once.
- **The reward:** the man who can say his own name to the cameras. 3C's existing ending reads: "the framed senior official came up through the surface gates with the captives and gave the cameras his own name" (`antagonist_framed_officials_known`).
- The cost is people, and Michelle's reaction in the scene makes the trade felt.
- After the count it is too late: the door now has a padlock.

**Decision 3: when to give the signal.**
- **Before the count:** every block opens.
- **After the count:** two blocks stay shut (`blocks_sealed_late`, already read by 3B and 3C).
- **Before holding the authorization:** Michelle covers the key: "Not into a sealed building… Get me that authorization first."
- **Never:** Michelle's last call comes on turn 10 ("Say the word, or I will"). On turn 12 she keys it herself, through the existing recovery.

### What carries forward (all existing readers; no new ones)

| 3A outcome | Fact | 3B reads (existing) | 3C reads (existing) |
|---|---|---|---|
| Signal before the count, official not freed | `official_left_behind` (set by C-r2) | "came through a door that has not opened since" | "…Nobody had a code for his door." |
| Official freed | `antagonist_framed_officials_known`, `blocks_sealed_late` | the two-blocks line | official comes up through the gates; the two-blocks lines |
| Signal after the count, or Michelle keyed it | `blocks_sealed_late`, `official_left_behind` | both lines | both lines |
| Michelle never reached | `reunion_deferred` | — | the longer-hug line |
| Every path | `override_codes` and the radio with Kristin (existing on_asserts) | "the radio on Kristin's belt" | codes "folded in Kristin's pocket" |

`antagonist_framed_officials_known` and `official_left_behind` are mutually exclusive (section 3.7), so 3C never prints both official lines.

### Paths

| Path | Turns | Steps | Result |
|---|---|---|---|
| **Clean** | about 6 | reunion, win him over, signal | every block opens; he is left behind |
| **Hard choice** | about 6 | reunion, win him over, free him, signal | two blocks lost; he climbs with them |
| **Late** | 8 to 10 | codes arrive by runner at the count, then signal | two blocks lost; he is left behind |
| **Do nothing** | 12 | Michelle keys the signal herself | two blocks lost, he is left behind, and the reunion may be deferred |

No path dead-ends. Every path reaches 3B with the codes and the radio in Kristin's hands.

---

## 2. Turn-by-turn pacing

`turns: {min: 6, nudge: 11, handoff: 15}`. Today these are 13/14/17. The exit can fire as soon as it is earned, from turn 6.

| Turn | Beat (prints text) | Guard | Job |
|---|---|---|---|
| any | `watch_with_friend_3a` (textless, kept) | `possible_friend_reached` | watch payoff |
| any, after the signal | `uprising_moves_3a` **N** (P1), then `cameras_dark_3a` **N** (P2) | `detention_uprising_started: true`; `where: detention_level`; quiet-turn wait | fill turns up to `min` 6 after an early signal |
| 1 | — | | the player acts; the reunion usually lands here |
| 2 | `official_window_3a` **N** | `official_believes: false`, uprising false | **Hint 1** (the paper) |
| 3 | `friend_sees_player_3a` (kept) or `runner_report_3a` (changed) | Michelle not reached / reached | stakes: "His is on the list." |
| 4 | `loop_word_3a` (kept, both variants) | | **Hint 2** (the word) |
| 5 | `lockdown_called_3a` (changed from `blocks_numbered_3a`) | lockdown false, uprising false | **the clock**, said aloud |
| 6 | `theorist_eyes_reader_3a` (**kept word for word**) | lockdown false, uprising false | foreshadows Brandon's reader skill |
| 7 | `trust_or_door_3a` **N** (replaces `teams_done_counting_3a`) | lockdown false, uprising false; variants | **Hint 3** (the voice), or the official's want plus the price |
| 8 | `lockdown_unwon_3a` / `lockdown_won_3a` (changed `detention_lockdown_3a` and `treatment_wing_sealed_3a`) | mutually exclusive; lockdown false, uprising false | **the deadline** |
| 9 | `block_still_listening_3a` (merges `teams_done_counting_3a` and `sealed_block_listening_3a`) | uprising false | emotional cost |
| 10 | `signal_window_3a` (kept; was turn 11) | | last call |
| 11 | `reunion_under_fire_3a` (kept; was 12) / `signal_nudge_3a` (kept; was 12) | made exclusive | |
| 12 | `signal_recovery_3a` (kept; was 13) | | Michelle keys it |

On the do-nothing path, a beat prints on every turn from 2 to 12.

**Deleted beats:**
- `tag_hidden_3a`: non-comic texture, and SL-3A-F still covers the tags. **Flagged for owner review.**
- `override_deadline_3a`: flat text. The expiry is now stated in every hand-over.

---

## 3. YAML changes

Apply these with the story CLI, or by direct yamlio edits (the owner allows direct edits if they stay coherent). Then run `python -m storygame.runtime.entry_snapshots write`.

### 3.1 catalog.yaml

New entity:
```yaml
treatment_wing_reader:
  name: treatment-wing reader
  scoped_aliases: [reader on the treatment-wing door, door reader, treatment wing reader]
  kind: thing
  fixed: true
```
- It gets no bare `reader` alias, so "the reader" asks "Do you mean…". That is intended.
- Add these to `senior_official.aliases`: `man behind the window`, `man at the window`, `official at the window`.

### 3.2 3A.yaml header and items

- `turns: {min: 6, nudge: 11, handoff: 15}`.
- `items`: remove `records_cabinet`; add `treatment_wing_reader`.
- `brief` setting: "The detention sector, its holding blocks, and the sealed treatment-wing door at the far end of the floor."

### 3.3 Facts

**New:**
```yaml
official_freed_3a:
  purpose: $theorist opened the treatment-wing door and the senior official walked out to climb with $friend's people, at the price of two holding blocks.
  on_assert:
  - move: senior_official
    parent: detention_level
    text: out of the treatment wing, standing a little apart from $friend's people and watching the stairs
```

**Changed purposes:**
- `blocks_sealed_late`: "Two detention blocks sealed at the count before the signal came, and the prisoners in them could not be freed."
- `official_left_behind`: "The senior official stayed bolted in behind the treatment-wing door when the uprising went up."

**Changed `military_override_codes_available.delivery`:**
- fallback_text: `$lines.authorization_through_door_3a`
- cue_text: "Through the wired window in the treatment-wing door, the senior official watches $player."
- nudge_text: "The man behind the treatment-wing window is still watching $player. He has not looked away once."

**Removed facts:**
- `signal_given_after_warning`
- `tag_hidden_seen`
- `blocks_numbered`
- `runner_report_heard`
- `teams_done_counting`
- `sealed_block_still_listening`

A grep of all scenes, storygame and tests finds these only in 3A.yaml. The one exception is `signal_given_after_warning`, which is also in tests/test_richer_3a.py and gets updated there.

All other facts are kept. That includes `theorist_eyes_reader`, which the kept beat still sets.

### 3.4 Placements

| Thing | Parent | Text |
|---|---|---|
| `senior_official` | `detention_level` | "behind the wired window of the treatment-wing door, bolted in, a headset hanging unused around his neck" |
| `treatment_wing_door` | (unchanged) | "at the far end of the floor, with a wired window at head height and a gap under it" |
| `treatment_wing_reader` | `detention_level` | "beside the treatment-wing door, the same county make as the reader at the top of the block" |
| `records_transfer_slip` | `detention_level` | "clipped to the treatment-wing door" |

- Remove the `records_cabinet` placement.
- `override_codes` stays with `senior_official`. Its on_assert moves it to Kristin.

### 3.5 Storylets

**SL-3A-A (reunion):** unchanged, except that r2 uses `$lines.friend_points_3a` instead of `$lines.medical_point_3a`.

**SL-3A-B (conditioning):**
- `pressure_role`: "Let the player see the conditioning in a man just brought back from treatment, and find the slip that sends the proof upstairs."
- r1: `when: {friend_reached: true}`; text B-r1; earn_when "looks at, listens to or talks to the captive repeating the rescue line".
- r2: `when: {}`; text B-r2; earn_when "reads the transfer slip on the treatment-wing door". It keeps its commit.

**SL-3A-D: deleted.** SL-3A-J takes over the hand-over.

**SL-3A-J "Show Me Something They Did Not Write"** (title changed):
- `available_while: {official_believes: false, official_left_behind: false, detention_lockdown_spreading: false}`; window 0/4/8.
- Every realization commits `official_believes: true`, `military_override_codes_available: true` and `override_codes_deadline_known: true`.
- Every realization has `draft_exact_handoff: true`.

| Realization | Extra `when` | Text | earn_when |
|---|---|---|---|
| r1 | — | J-r1 (`text_when case_handed_over` gives J-r1b) | "shows the senior official his own entry in the $evidence_case.noun, or recites it to him" |
| r2 | `friend_reached: true` | J-r2 | "asks $friend to vouch for $player to the senior official" |
| r3 | `radio_loop_known: true` | J-r3 | "says the changed word from the radio loop to the senior official" |

**SL-3A-O "Another Test"** (new; the refusal hints). It commits nothing and has `draft_exact_handoff: true`.

| Realization | `when` | Repeatable | Text | earn_when |
|---|---|---|---|---|
| r1 | `official_believes: false`, `detention_lockdown_spreading: false` | true | O-r1 | "tries to open the treatment-wing door, free the senior official, ask him for the authorization, or talk to him before he believes her" |
| r2 | `detention_lockdown_spreading: true`, `official_freed_3a: false` | false | O-r2 | "tries to open the treatment-wing door or free the senior official after the count" |

O-r1 is repeatable because it is the refusal that carries the hint. Repeats print the same authored line and never dead-end. Whoever checks this doc should confirm that `repeatable` is allowed on an authored refusal (SL-3A-L sets the precedent for authored-only realizations).

**SL-3A-N "Good Bones, Loud Alarm"** (new; free him):
- `available_while: {official_believes: true, official_freed_3a: false, detention_lockdown_spreading: false, detention_uprising_started: false}`; window 0/6/8.
- r1:
  - commits `official_freed_3a: true`, `antagonist_framed_officials_known: true`, `detention_lockdown_spreading: true` and `blocks_sealed_late: true`;
  - `draft_exact_handoff: true`; text N-r1;
  - earn_when "has $theorist open the treatment-wing door or its reader, or frees the senior official after he believes her".
- Brandon reveals nothing about himself here. That keeps the 3B relay cost ("After that it will know exactly who I am") as the first time JANUS learns who he is.

**SL-3A-M "Not Into a Sealed Building"** (new):
- `available_while: {friend_reached: true, military_override_codes_available: false, detention_uprising_started: false}`.
- r1: commits nothing; `repeatable: true`; `draft_exact_handoff: true`; text M-r1; earn_when "tries to give the signal before $player holds the authorization".

**SL-3A-C (the signal):**
- Delete the old r2 (the warning variant).
- `available_while: {friend_reached: true, military_override_codes_available: true, detention_uprising_started: false}`.
- Every realization has `helps_exit: [t_3a_3b]`, `draft_exact_handoff: true` and earn_when "gives the signal on the radio, says the word, or tells $friend to start it, once $player holds the authorization".

| Realization | `when` | Commits | Text |
|---|---|---|---|
| r1 | `official_freed_3a: true` | `detention_uprising_started`, `signal_given_by_player` | C-r1 |
| r2 | `official_freed_3a: false`, `blocks_sealed_late: false` | the same, plus `official_left_behind: true` | C-r2 |
| r3 | `official_freed_3a: false`, `blocks_sealed_late: true` | `detention_uprising_started` | C-r3 |

**SL-3A-K (recovery):** unchanged.

**SL-3A-L:** set `target_turn` and `latest_turn` to 12. Otherwise unchanged; staging path S9 confirms it still matches.

**SL-3A-F, G, H and I:** unchanged. SL-3A-I keeps "Easy is how they find you" reachable (section 3.6, beat 9).

**Bridge:** `realized_by: [sl_3a_a, sl_3a_j, sl_3a_c]`.

**Incident `i_3a_signal`:**
- `outcomes: [r1, r2, r3]`.
- `observed_by: [k_sl_3a_c_r1, k_sl_3a_c_r2, k_sl_3a_c_r3, k_signal_recovery_ready, k_sl_3a_k_route_effects]`.
- `missed_window: signal_window_3a` and `recovery: sl_3a_k` are kept.

### 3.6 Beats: the final file order

Unless a beat below is marked otherwise, it has no `where` and no `waits_for_quiet_turn`.

1. `watch_with_friend_3a` (at 0): kept.
2. `uprising_moves_3a` (at 0):
   - `when: {detention_uprising_started: true}`
   - `where: detention_level`, `waits_for_quiet_turn: true`
   - says P1
3. `cameras_dark_3a` (at 0): same settings as beat 2; says P2.
4. `official_window_3a` (at 2):
   - `when: {official_believes: false, detention_uprising_started: false}`
   - says Beat-2
5. `friend_sees_player_3a` (at 3): kept as is.
6. `runner_report_3a` (at 3):
   - `when: {friend_reached: true, friend_sighted: false, detention_lockdown_spreading: false, detention_uprising_started: false}`
   - says Beat-3
   - Drop the `runner_report_heard` set, the `behavioral_experiments_known` guard, `where` and the quiet wait.
   - Keeping the `friend_sighted: false` guard means it can never share turn 3 with beat 5. If it is skipped, nothing is lost, because Beat-7 restates the stakes.
7. `loop_word_3a` (at 4): text and sets kept. Remove `where` and the quiet wait.
8. `lockdown_called_3a` (at 5; renamed from `blocks_numbered_3a`):
   - `when: {detention_lockdown_spreading: false, detention_uprising_started: false}`
   - no sets
   - says Beat-5
9. `theorist_eyes_reader_3a` (at 6):
   - **text and variants kept word for word**
   - Remove `where` and the quiet wait.
   - Its `checkpoint_opened` variant ("Easy is how they find you") stays reachable, because SL-3A-I sets `checkpoint_opened` before the signal.
10. `trust_or_door_3a` (at 7):
    - `when: {detention_lockdown_spreading: false, detention_uprising_started: false}`
    - say variants, in order:
      - `{official_believes: false}` → Beat-7a
      - `{official_believes: true}` → Beat-7b
    - If he has been freed, the lockdown is already spreading, so this beat does not fire.
11. `lockdown_unwon_3a` (at 8):
    - `when: {detention_lockdown_spreading: false, detention_uprising_started: false, military_override_codes_available: false}`
    - `sets: {detention_lockdown_spreading: true, blocks_sealed_late: true, official_left_behind: true, military_override_codes_available: true, override_codes_deadline_known: true}`
    - say variants:
      - `{friend_reached: false}` → Beat-8a-far
      - default → Beat-8a
12. `lockdown_won_3a` (at 8):
    - `when: {detention_lockdown_spreading: false, detention_uprising_started: false, military_override_codes_available: true}`
    - `sets: {detention_lockdown_spreading: true, blocks_sealed_late: true, official_left_behind: true}`
    - says Beat-8b
13. `block_still_listening_3a` (at 9):
    - `when: {detention_uprising_started: false}`
    - say variants:
      - `{watch_with_friend: true, friend_reached: true}` → Beat-9-watch
      - `{friend_reached: false}` → Beat-9-far (kept)
      - default → Beat-9 (kept)
14. `signal_window_3a` (at 10): text and sets kept. Remove `signal_given_after_warning` from its variant guards.
15. `reunion_under_fire_3a` (at 11): kept.
16. `signal_nudge_3a` (at 11):
    - text kept
    - `when: {signal_window_missed: true, detention_uprising_started: false, friend_reached: true}`
    - This makes it exclusive with beat 15, so it can never push the recovery back to turn 13.
17. `signal_recovery_3a` (at 12): text and sets kept.

**Deleted beats:**
- `tag_hidden_3a`
- `blocks_numbered_3a` (renamed)
- `teams_done_counting_3a` (merged)
- `detention_lockdown_3a`
- `override_deadline_3a`
- `sealed_block_listening_3a` (merged)
- `treatment_wing_sealed_3a`

**How turn 8 works:**
- Beats 11 and 12 exclude each other through `military_override_codes_available`.
- Each guards on `detention_lockdown_spreading: false`, so whichever fires first shuts the other out in the same pass.
- Each has an `equals: false` guard, so it runs after narration and sees any J or N the player committed on turn 8.
- If N fired, both are skipped. N-r1 carries its own lockdown text.

### 3.7 Why the two official endings are exclusive

- `antagonist_framed_officials_known` is set only by N-r1, which requires `detention_lockdown_spreading: false`.
- `official_left_behind` is set only by:
  - beats 11 and 12, which both require `detention_lockdown_spreading: false`;
  - C-r2, which requires `official_freed_3a: false`.
- N-r1 sets both `official_freed_3a` and `detention_lockdown_spreading`. After it fires, none of those three setters can fire, and the recovery does not set `official_left_behind`.
- Going the other way: J's `available_while` requires `official_left_behind: false`. N requires `official_believes`, which only J sets. So N can only come before any left-behind setter has fired.

### 3.8 3A.match.yaml

**Delete:** `k_sl_3a_d_r1`, `k_sl_3a_d_r2`, and the old `k_sl_3a_c_r2` body.

**Unchanged:** `deliveries`. Every J text and both lockdown beats convey the official, the surface gates, the one use and the expiry.

**Exact claims, groups in order:**

| Claim | Group 1 (verbs) | Group 2 (objects) |
|---|---|---|
| `k_sl_3a_j_r1` | show, hold up, open, press, read, recite, read out, tell | senior official his own entry in $evidence_case.noun · senior official his entry in $evidence_case.noun · senior official his own entry · senior official his entry · $evidence_case.noun for senior official · $evidence_case.noun to senior official · his own entry to senior official · his entry to senior official · senior official's entry to him · senior official's entry · his entry against window · $evidence_case.noun at window · his own entry from $evidence_case.noun |
| `k_sl_3a_j_r2` | ask, have, get, tell, let | $friend.first to vouch for me to senior official · $friend.first to vouch for me · $friend.first vouch for me · $friend.first to vouch for me with senior official · $friend.first to speak for me · $friend.first to talk to senior official · $friend.first talk to senior official · $friend.first to speak to senior official |
| `k_sl_3a_j_r3` | say, whisper, tell, repeat | changed word to senior official · changed word to official · changed word through window · loop word to senior official · word from loop to senior official · changed word from radio loop to senior official · senior official changed word · changed word |
| `k_sl_3a_c_r1`, `_c_r2`, `_c_r3`, `k_sl_3a_m_r1` (same lists) | give, send, key, say, start, use radio to give, use $secret_channel.noun to give, tell $friend.first to give, tell $friend.first to start, have $friend.first give, have $friend.first start | signal · signal on radio · signal on $secret_channel.noun · signal over radio · signal to prisoners · signal on radio to prisoners · word · go word · word on radio · uprising · revolt |
| `k_sl_3a_n_r1`, `k_sl_3a_o_r2` (same lists) | open, unlock, free, release, let, get, have $theorist.first open, ask $theorist.first to open, tell $theorist.first to open, have $theorist.first unlock, get $theorist.first to open | treatment wing door · treatment wing reader · door reader · reader on treatment wing door · senior official · senior official out · official · official out · him out · senior official from treatment wing |
| `k_sl_3a_o_r1` | the N verbs, plus ask, talk, speak, talk to, speak to, request | the N objects, plus senior official for authorization · senior official for gate authorization · senior official for codes · senior official for gate codes · him for authorization · him for codes · to senior official · with senior official · senior official for help |

**must_convey and leak_terms:**
- J realizations keep their current must_convey.
- N-r1 gets must_convey `[[name], [reader]]` and leak_terms `[official is free, walked out of the treatment wing]`.
- O and M get must_convey `[]`.

**Loose claims:**
- `k_sl_3a_b_r1`, group 2: drop `monitor`, `script`, `headsets`, `chair`, `treatment chair`. Add `repeating captive`, `captive repeating line`, `man from treatment`, `rescue line`.
- `k_sl_3a_b_r2`, group 2: drop the medical-level and cabinet words. Add `slip on treatment wing door`, `slip on door`, `treatment wing door slip`.

**Matcher results (real whole-command matcher):**

| Command | Matches |
|---|---|
| "Show the senior official his own entry in my data case." | J1 |
| "Open my data case for the senior official." | J1 |
| "Recite the senior official's entry to him." | J1 |
| "Ask Michelle to vouch for me to the senior official." | J2 |
| "Say the changed word to the senior official." | J3 |
| "Say the word." | signal only |
| "Give the signal on the radio." | signal |
| "Give the signal." | signal |
| "Use the radio to give the signal." | signal |
| "Tell Michelle to start the uprising." | signal |
| "Have Brandon open the treatment-wing door." | N/O |
| "Free the senior official." | N/O |
| "Open the treatment-wing door." | N/O |
| "Talk to the senior official." | O1 |
| "Ask the senior official for the authorization." | O1 |
| "Listen to the stolen radio." | none (goes to G's existing loose claim) |
| "Look around the holding blocks." | none |
| "Find Michelle." | none |

- When claims share a command (N with O-r1 and O-r2; C-r1/2/3 with M), their `when` guards are mutually exclusive, so only one is offered.
- Under loose matching, the same script showed collisions: "Say the changed word…" also matched the signal, and "Ask Michelle to vouch…" also matched O-r1. That is why every one of these claims is exact.

---

## 4. Prose, each line once

Legend: **N** new, **C** changed, **K** kept. Everything marked N or C goes to prose-review.md for the owner.

### Lines (3A `lines`)

- **C `friend_points_3a`**:
  > She lowers her voice. "They will rise on your word. But not into a sealed building. The surface gates need an authorization, and the one man down here who has it will not give it to me." She tips her head toward the treatment-wing door at the far end of the floor. "He is behind that window. He thinks I am another of their tests."
- **C `official_waits_3a`**:
  > Through the wired window in the treatment-wing door, the senior official watches $player with flat eyes.
- **N `authorization_through_door_3a`**:
  > He crouches and pushes a folded paper through the gap under the door: a one-use authorization for the emergency surface gates. "It opens them once," he says. "It expires the moment $antagonist.first's new authority goes live. Spend it well."
- **C `lockdown_in_order_3a`** (Brandon's existing joke, now one shared line):
  > $theorist is counting too. "In order," he says under his breath. "Nobody does anything in order unless somebody wrote it down first."
- `medical_point_3a`: deleted.

### Storylet texts

- **N J-r1**:
  > $player opens the $evidence_case.noun, finds the senior official's own entry, and holds it flat against the glass. He reads it twice. "They told the whole country I did this," he says. "Then someone was keeping count." $lines.authorization_through_door_3a
- **N J-r1b** (`case_handed_over`):
  > $player tells him the $evidence_case.noun is on $executive's desk now, and recites his own entry through the glass from memory. He makes her say it twice. "They told the whole country I did this," he says. "Then someone was keeping count." $lines.authorization_through_door_3a
- **N J-r2**:
  > $friend crosses to the treatment-wing door and puts her palm on the glass so their eyes are level. "You have watched me all night," she says. "You know what I am. She is who I was waiting for." The senior official studies $player for a long moment, then nods once. $lines.authorization_through_door_3a
- **N J-r3**:
  > $player says the changed word from the radio loop through the glass, quietly. The senior official's head comes up. "I have heard that word through the wall for weeks," he says. "I thought I was the only one who understood it." $lines.authorization_through_door_3a
- **N O-r1**:
  > The senior official steps back from the window. "Another test," he says through the glass. "The door opens, a man walks out, and the cameras film the traitor trying to run. No. Show me something they did not write for me."
- **N O-r2**:
  > The treatment-wing door is bolted from outside now, with a guard's padlock through the bolt. $theorist looks at it and does not even reach for the reader. "That one doesn't have a reader anymore," he says quietly. "That one has a padlock."
- **N N-r1**:
  > $theorist steps up to the treatment-wing reader. "Same make as the one at the top of the block," he murmurs. "Good bones." Two taps and a swipe of a card he should not have, and the lock gives on the first pass. Then the alarm goes, loud enough to shake the glass. Down the row two holding block doors boom shut, one after the other, and the armored teams come running. $lines.lockdown_in_order_3a The senior official walks out of the treatment wing, straight-backed, and takes his place among $friend's people. $friend looks at the two shut doors, then at him. "You had better be worth them," she says. He does not answer. He looks at the stairs.
- **N M-r1**:
  > $friend puts her hand over the key before $player can reach it. "Not into a sealed building," she says. "They rise, they reach the gates, and the gates stay shut. Get me that authorization first." Her eyes go to the treatment-wing door.
- **N C-r1** (official freed):
  > $friend hands $player the $secret_channel.noun, and $player gives the signal. Prisoners seize the checkpoints and open a fighting route toward the command and broadcast levels. Two blocks stay shut behind them. The senior official goes up the first stairs among $friend's people, saying his own name to every camera he passes.
- **N C-r2** (on time; official left behind):
  > $friend hands $player the $secret_channel.noun, and $player gives the signal. Every captive in the row stands at once. Prisoners seize the checkpoints and open a fighting route toward the command and broadcast levels. As the armored teams fall back, one of them bolts the treatment-wing door from outside. When $player looks back, the senior official's hand is flat on the glass.
- **N C-r3** (late):
  > $friend hands $player the $secret_channel.noun, and $player gives the signal. Prisoners seize the checkpoints and open a fighting route upward, but two blocks stay shut behind the lockdown. $friend does not look at $player while she counts them.
- **C B-r1**:
  > $friend stops $player beside a captive just brought back from the treatment wing. Faint marks from a headset still show at his temples, and he keeps saying one line in a calm voice: the rescue teams saved us. $player reaches for his shoulder, and $friend catches her wrist. "Not yet," she says. "He doesn't know he's saying it." $lines.conditioned_story_3a
- **C B-r2**:
  > $player reads the transfer slip clipped to the treatment-wing door: all C-series treatment files to the executive office, tonight. Whatever they did in there, the proof went upstairs. $theorist reads it over her shoulder. "Then that's where we're going anyway," he says.

### Beat texts

- **N Beat-2** (Hint 1, the paper):
  > Through the wired window in the treatment-wing door, a grey-haired man in a captive's long sleeves watches the floor, a headset hanging unused around his neck. When $player looks his way, he does not look away. "Another test," he says through the glass. "They told the whole country I did this. I would love to see who wrote that down."
- **C Beat-3** (`runner_report_3a`):
  > $friend's runner slips back from the treatment-wing door, bends to her ear and is gone again. "A second team just walked past his door," $friend tells $player. "They are counting the doors they mean to close. His is on the list."
- **K Beat-4** (`loop_word_3a`): both variants word for word.
- **C Beat-5** (the clock). The joke is word for word; only the speaker sentence is new:
  > Out on the floor an armored team walks the row reading the number over each holding block aloud. Overhead, the calm voice from the emergency statement says, "Lockdown of the lower blocks begins at the next count." "Roll call," $theorist murmurs. "Except they are calling the doors, not the people. That is never good news for the people."
- **K Beat-6** (`theorist_eyes_reader_3a`): both variants word for word.
- **N Beat-7a** (Hint 3, the voice):
  > $theorist follows $player's look to the window. "He doesn't trust you," he whispers. "He doesn't trust me either, which shows excellent judgment. So who down here has he been watching all night?"
- **N Beat-7b** (the official's want, and the price):
  > The senior official presses one hand flat to the glass. "If that door ever opens, I am walking up those stairs beside you," he says, "and I am saying my own name to the first camera I see." $theorist eyes the reader beside the door. "Readers like that one have alarms like that one," he mutters. "Just so we're all clear on what it costs."
- **C Beat-8a** (the count; he was never won over):
  > The count comes. Down the row two holding block doors boom shut, one after the other, and an armored team bolts the treatment-wing door from outside. At the last second a folded paper slides out through the gap under it. The runner scoops it up and brings it to $player at a sprint: the senior official's one-use authorization for the emergency surface gates. It opens them once, and it expires when $antagonist.first's new authority goes live. "He said you can thank him upstairs," the runner says. $lines.lockdown_in_order_3a
- **C Beat-8a-far** (never won over; Michelle not reached): Beat-8a's text without the final `$lines.lockdown_in_order_3a`, followed by the kept sentence "$friend is still standing among the captives, waiting for $player to cross the floor."
- **C Beat-8b** (the count; codes already in hand):
  > The count comes. Down the row two holding block doors boom shut, one after the other, and an armored team bolts the treatment-wing door from outside. The senior official does not step back from the window. He watches $player until the team moves on, then lifts one hand, as if to say she has what she came for. $lines.lockdown_in_order_3a
- **C Beat-9-watch** (the existing watch text, with its "voice reading block numbers" sentence cut):
  > $friend turns her wrist to read the time on $player's watch and leaves her thumb over the face. "Right on time," she says quietly. "You always were. Do not start being late now."
- **K Beat-9-far** and **K Beat-9**: the two existing `sealed_block_listening_3a` texts, word for word.
- **N P1** (`uprising_moves_3a`):
  > Up the row the block doors swing open one after another, and $friend's people move out in pairs toward the stairs, quiet and fast, the way people move when they have practiced it in their heads a hundred times.
- **N P2** (`cameras_dark_3a`):
  > One by one the cameras over the block go dark, and the captives cheer under their breath. "Thirty years I've wanted a camera to stop looking at me," $theorist whispers. "I thought it would feel bigger."

**Brandon's humor:**
- Every existing 3A joke is kept word for word:
  - both loop-word lines;
  - "Roll call";
  - "Good bones";
  - "Easy is how they find you";
  - "In order".
- New Brandon lines for review:
  - N-r1 ("Same make…");
  - Beat-7a;
  - Beat-7b;
  - O-r2;
  - P2.

---

## 5. Tests and staging

### Red tests first: new file `tests/test_3a_choices.py`

These are hermetic, use `_ScriptedProvider` (in the style of test_3a_no_dead_end), and run with `-n 0`. Time each one.

1. **The three ways to win him over.**
   - Each J command from 3.8 grants J, puts `override_codes` with Kristin, and prints the authored text.
   - Twin checks:
     - "Say the word." with no codes gives M-r1;
     - "Say the word." with codes gives C, never J-r3.
2. **The refusals.**
   - Before he is won over, "Open the treatment-wing door." and "Talk to the senior official." give O-r1 and change no facts.
   - After the count, the same commands give O-r2.
   - "Give the signal on the radio." with no codes gives M-r1, and `detention_uprising_started` stays false.
3. **Freeing him.** After J, "Have Brandon open the treatment-wing door." does all of this:
   - sets `official_freed_3a`, `antagonist_framed_officials_known`, `blocks_sealed_late` and `detention_lockdown_spreading`;
   - changes the official's placement text;
   - stops any lockdown beat from printing on turn 8.
4. **The count.**
   - A wait-only run prints Beat-8a on exactly turn 8.
   - It also does so when every earlier turn is busy (each turn an SL-3A-F/H/I command). This is the regression test for held beats.
   - With J on turn 8 itself, the count prints Beat-8b.
5. **Signal outcomes.**
   - C-r1 after freeing; C-r2 before the count (sets `official_left_behind`); C-r3 after the count.
   - Each leaves for 3B on turn max(signal turn, 6).
   - A signal on turn 3 prints P1 on turn 4 and P2 on turn 5, then leaves on turn 6.
6. **The endings stay exclusive.** On every path in tests 3 to 5 and 7, `official_left_behind` and `antagonist_framed_officials_known` are never both true.
7. **Pacing.**
   - A wait-only run prints exactly one beat text on each turn from 2 to 12, and no text twice.
   - It leaves on turn 12 through the recovery, with `blocks_sealed_late` and `official_left_behind` set.
8. **Reachability.** At entry, `senior_official`, `treatment_wing_door`, `treatment_wing_reader`, `records_transfer_slip` and `secret_channel` all have their area in `detention_level`.

### Existing tests to update (focused runs only)

| Test | Update |
|---|---|
| tests/test_3a_no_dead_end.py | New turns (recovery 12, window 10). The runner test now checks `lockdown_unwon_3a`. The last-call test expects `blocks_sealed_late` from the count. The scramble test expects C-r3. `friend_sighted` stays at turn 3. |
| tests/test_middle_act_costs.py | Three outcomes; window on turn 10. |
| tests/test_3a_official_ending_lines_exclusive.py | Retarget from SL-3A-D to N-r1 versus the lockdown beats and C-r2. |
| tests/test_3a_records_followup.py | The medical-entry routes are gone. Rewrite it as "the slip on the door", or retire it and bookmark it in docs/retired-code.md. |
| tests/test_richer_3a.py, test_official_wording.py, test_middle_act_u2.py, test_3a_authorization_cue.py, test_late_scene_repro.py, test_medical_records_alias.py | Pins for D, the medical level, `medical_point_3a`, `official_waits_3a` and `signal_given_after_warning`. |
| tests/test_speaker_text.py, test_speaker_lines.py, test_audit_unbound_item.py, test_2c_paths_repro.py, test_canon_journey.py, test_handoff_typed_tiebreak.py, test_markdown_story_package.py | SL-3A-D and C-r2 ids; drop the D and C-r2 speaker_text. |
| tests/test_quiet_turn_beats.py, test_3a_idle_lines.py, test_narrowed_idle_lines.py, test_timed_lines_never_lose_their_text.py, test_middle_act_u1.py, test_recovery_beats_respect_earned_outcomes.py | Renamed and merged beats; quiet waits removed. |
| tests/test_3a_treatment_wing_door_is_a_thing.py | Add the reader; the door text changed. |
| tests/test_audit_budget*.py, test_scene_relative_pacing.py | 3A handoff goes from 17 to 15. |
| tests/fixtures/scene_commands.json | The 3A commands that targeted D. |
| Entry snapshots | entry/3A.json and fingerprint.json, via `entry_snapshots write`. |

The parity and pre_3c fixtures are frozen snapshots. Leave them alone unless a focused run shows they read live 3A.

### Branching staging test (one multi-path run before 3A counts as done)

| Path | Commands | Expect |
|---|---|---|
| S1 hard choice | "Find Michelle." · "Show the senior official his own entry in my data case." · "Have Brandon open the treatment-wing door." · "Give the signal on the radio." | J-r1, N-r1, C-r1, P1/P2, then 3B, which prints the two-blocks line |
| S2 clean | "Find Michelle." · "Ask Michelle to vouch for me to the senior official." · "Give the signal." | J-r2, C-r2, then 3B with the left-behind line |
| S3 the word | "Find Michelle." · "Listen to the stolen radio." · "Say the changed word to the senior official." · "Use the radio to give the signal." | G, J-r3, C-r2 |
| S4 too early | "Find Michelle." · "Give the signal on the radio." · "Talk to the senior official." · "Open the treatment-wing door." · looks until turn 8 · "Give the signal on the radio." | M-r1, O-r1, O-r1, Beat-8a, C-r3 |
| S5 do nothing | 12 × "Look around the holding blocks." | A beat on every turn from 2 to 12; Beat-8a-far or Beat-8a; last call on 10; recovery on 12; 3B with its costs |
| S6 too late | "Find Michelle." · looks until turn 9 · "Have Brandon open the treatment-wing door." | O-r2 |
| S7 case handed over | Enter from the 2C hand-over · "Recite the senior official's entry to him." | J-r1b |
| S8 old habits | "Go into the treatment wing." · "Search the records cabinet." | No dead end: the model refuses entry or says the cabinet is not here, and the next beat follows |
| S9 authorization | After winning him over · "Give Michelle my one-use authorization." | L-r1 |

Run S1, S2, S4 and S5 chained through to the end of 3C once, to read the ending lines.

---

## 6. Risks to 3B and 3C, and the guards

- **The 3C ending changes.** There are no 3C edits. Its readers keep their meanings, and the two official lines are exclusive (section 3.7, test 6).
- **Brandon's 3B relay cost.** The price of freeing the official is two blocks, not Brandon being exposed. "After that it will know exactly who I am" stays first.
- **The authorization or radio not being with Kristin at 3B.**
  - Every grant goes through the codes fact's on_assert: J, the turn-8 beat and the recovery.
  - The signal fact's on_assert moves the radio, and the recovery sets that fact too.
- **3B's "a door that has not opened since"** prints only with `official_left_behind`. That fact is true only on paths where the door stayed shut.
- **3C's framed-official line.** Before, it printed whenever SL-3A-D fired, even though he was never said to leave. Now it prints only when he truly walks out. This is a fix.
- **The count slipping on busy turns.** The quiet waits are removed (section 0), and test 4 pins turn 8.
- **"Say the word" granting the wrong thing.** Matching is exact; see the matcher results in 3.8 and the twin in test 1.
- **The narrator putting Charles in the chair.**
  - No new text writes "official $antagonist.first", and test_official_wording.py still guards it.
  - The official is now on screen at the window, which leaves the narrator less room to invent.
- **Pacing budget.** 3A drops from 13 to 17 turns down to 6 to 12, with the handoff going from 17 to 15. Update the budget pins; the game stays inside 2 hours.
- **A beat text and a storylet text on the same turn.** This is intended: something happens every turn. Every beat variant is guarded on the facts the storylets commit, and beats run after narration, so each still reads correctly after authored text.

---

## 7. Scores

| Goal | Score | Why |
|---|---|---|
| Fun | **8.5** | A person to win over three ways, a moral trade (the man who can clear names, or two blocks of people), a deadline spoken aloud, refusals that double as hints, and Brandon on the hint turns. |
| Pacing | **8** | 6 to 12 turns, a beat on every turn from 2 to 12, no 13-turn floor, and waiting is no longer free. |
| Cohesion | **8.5** | Uses 2C's case outcome (J-r1b) and feeds only 3B/3C readers that already exist. The slip still points upstairs to Rebecca's office. Nothing changes in 3B or 3C. |
| Coherence | **8** | Everything the player acts on is in their own place. The official's fate is exclusive. The authorization and radio are where 3B and 3C say they are. |
| Agency | **9** | Three decisions with lasting results: how to win him over, whether to pay for him, and when to signal. Every early try gets a fair answer that moves the player forward. |

---

## Open questions for the coordinator (settle with the red tests, not by guessing)

1. Can a `draft_exact_handoff` realization also be earned through the model path (`earn_when`) when the command is worded outside its evidence? SL-3A-L is the precedent to check. If not, extend the evidence lists; never loosen them.
2. Is `repeatable: true` allowed on O-r1 and M-r1? If not, make them non-repeatable. Later tries would then go to the model, which has the official's placement and bio.
