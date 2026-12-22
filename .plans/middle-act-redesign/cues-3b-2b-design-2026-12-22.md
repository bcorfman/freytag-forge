# Cues for 3B and 2B: design (2026-12-22)

Branch `story/middle-cues-3b-2b`. Read-only design. Source paths are relative to
`data/stories/continuity-initiative/source/scenes/`.

Owner priorities: maximum fun, no dead ends, a clear cue for the next step, no fake pressure,
no chores. Fun wins where it conflicts with the smallest change.

I checked every new line of prose below against `blocked_terms_for_scene(package, scene)` and
`knowledge_indexes.protected_terms` for its scene. None of them contains a guarded or protected
term. A negative control ("helped write JANUS", "real deluge") was caught, so the check works.

---

## Item 1. 3B: the screen chime points at a lever that does nothing

### Diagnosis

- `records_chime_3b` (3B.yaml:284-293) fires at turn 6. It ends on "the executive screen chimes,
  and $executive glances at it and goes pale". That is the strongest hook in the room, and it
  points at the screen.
- Before the bargain, the screen earns nothing:
  - SL-3B-D is the only storylet about the screen (3B.yaml:628-711; r2 `earn_when` is
    "answers the chime"). It is `available_while: detention_locations_secured: true`
    (3B.yaml:637-639).
  - At turn 6 that fact is false. Only the files and the list (SL-3B-B r1 and r2,
    3B.yaml:541-627) can earn.
  - So the cue sends the player to an object that is locked until turn 7.
- `bargain_fallback_3b` (3B.yaml:330-345, turn 7) then secures the list automatically, and
  `charles_speaks_3b` (3B.yaml:346-363, turn 9) plays Charles automatically. The player watches
  the whole office scene happen to them.
- From turn 8 SL-3B-D is live, but the replay's commands still miss it. Its words come from
  `k_sl_3b_d_r1` (3B.match.yaml:274-365):
  - "Activate the executive screen" misses: `activate` is not a verb there.
  - "Select Charles's channel" misses: `select` is not a verb there.
  - "Inspect Charles's feed" misses: `feed` is not an object there.
- How the screen is meant to matter: outline 3B.2 (3B.yaml:98) says "The executive screen
  carries a remote channel marked $antagonist.first". Outline 3B.3 (3B.yaml:109) has Charles
  speak through it. The catalog makes it a real fixed prop (catalog.yaml:847-854). So the screen
  is Charles's channel, and Rebecca is afraid of it.
- Charles stripping Rebecca of control is the content of SL-3B-D. That must not happen before
  she bargains.

### Decision: both. Make the screen a real lever over Rebecca, and point the cue at that lever

Rebecca goes pale at the chime because she knows who is calling. That fear is the lever. If
Kristin reaches for the screen before Rebecca has bargained, Rebecca breaks: she catches
Kristin's wrist and trades the marked site list to keep Charles out of the room. Once the list is
secured, answering the screen brings Charles on (SL-3B-D, unchanged), which gives two escalating
beats from one tempting prop.

The player's curiosity is rewarded twice and never turned into an errand. The files route
(r1, the confrontation) and the list route (r2) stay exactly as they are.

### YAML edits

**1a. 3B.yaml `beats[id=records_chime_3b].say[0].text`** (cue names the channel and shows
Rebecca's fear as something to use):

- old: `$friend stops at the desk. The treatment files lie open under $executive's signature. On the wall the executive screen chimes, and $executive glances at it and goes pale.`
- new: `$friend stops at the desk. The treatment files lie open under $executive's signature. On the wall the executive screen chimes, a channel marked $antagonist.first. $executive goes pale and puts herself between the screen and $player.`

**1b. 3B.yaml: new variant `reveals[id=sl_3b_b].variants.r3`** (insert after r2):

```yaml
    r3:
      realization_id: SL-3B-B-R3
      intent: $player turns toward the chiming executive screen before $executive has bargained, and $executive trades the marked site list to keep $antagonist.first out of the room.
      commits:
        detention_locations_offer_known: true
        detention_locations_secured: true
        case_recovered: true
      helps_exit: []
      claim_id: k_sl_3b_b_r3
      says: $player turns to the chiming executive screen, and $executive trades the marked site list to keep $antagonist.first from hearing them.
      entities: []
      reach: []
      relevance:
        entity_ids: []
        priority: 0
      audience:
        kind: public
        character_ids: []
        player_visible: true
      voiceable: true
      repeatable: false
      when:
        human_security_control: true
        executive_office_reached: true
        detention_locations_secured: false
      text: $player turns to the executive screen. $executive catches her wrist. "Don't let him in. Not yet." She shoves the marked site list across the desk at $friend. "Every site. Every transfer. Just don't let him hear you're here." $friend takes the list without trusting her. On the wall the chime keeps going.
      earn_when: reaches for, answers, switches on, or threatens to answer the executive screen while it chimes
      draft_exact_handoff: true
      text_when:
      - when:
        - case_handed_over
        text: $player turns to the executive screen. $executive catches her wrist. "Don't let him in. Not yet." She shoves the marked site list across the desk at $friend. "Every site. Every transfer. Just don't let him hear you're here." $friend takes the list without trusting her. On the blotter the $evidence_case.noun is waiting where $player left it. $executive says, "Take it. Then see what it buys you." $player lifts it from the desk and puts it back under her arm. On the wall the chime keeps going.
```

Why the `when` includes `detention_locations_secured: false` (this is required):

- `bargain_fallback_3b` sets that fact from a beat. It never adds SL-3B-B to `fired_event_ids`.
- `_activate_pacing` (engine.py:1528-1530) drops SL-3B-B only after turn 8 (its `latest_turn`).
- So at turn 8 SL-3B-B and SL-3B-D are both active. Without the false predicate, "Answer the
  executive screen" could replay a list Rebecca already handed over.
- The false predicate keeps r3 and D from ever being eligible together. Variant-level false
  predicates are already used by SL-2B-A (`audit_window_missed: false`).

r3 deliberately does not commit `executive_experiment_approval_confronted`. That stays r1's
reward, for the player who confronts her with the files. Like r1 and r2, it does not take the
`evidence_gap_marked_site_list` cost; only the passive fallback takes that.

**1c. 3B.match.yaml: new claim `k_sl_3b_b_r3`** (after `k_sl_3b_b_r2`):

```yaml
  k_sl_3b_b_r3:
    aliases:
    - detention locations offer known
    - detention locations secured
    action_evidence:
    - - answer
      - answers
      - activate
      - switch on
      - turn on
      - turn to
      - touch
      - reach for
      - select
      - use
      - open
      - access
      - pick up
      - threaten
      - inspect
      - examine
      - look at
      - check
    - - executive screen
      - screen
      - chime
      - the chime
      - channel
      - remote channel
      - $antagonist.first's channel
      - channel marked $antagonist.first
      - $antagonist.first's call
      - his call
      - $antagonist.first's feed
      - his feed
      - feed
    must_convey: []
```

Looking at the screen is included on purpose. The text opens with "turns to the executive
screen", so a look reads correctly, and Rebecca panicking at Kristin's attention is the point.

**1d. 3B.match.yaml `k_sl_3b_d_r1.action_evidence`** (the replay's turn 8-10 commands):

- Add to the verb group: `activate`, `select`, `switch on`, `turn on`, `reach for`, `touch`.
- Add to the object group: `screen`, `feed`, `his feed`, `$antagonist.first's feed`.
- Do not add `broadcast`. It belongs to SL-3B-C r2 ("begins the public broadcast").

**1e. 3B.yaml `reveals[id=sl_3b_d].variants.r1.earn_when`:**

- old: `answers or listens to $antagonist.first, or hears his remote voice`
- new: `answers, switches on, or listens to the executive screen or $antagonist.first, or hears his remote voice`

No beat changes. The turn contract in `test_3b_no_dead_end.py:170-192` stays as it is.
`bargain_fallback_3b` and `charles_speaks_3b` remain the stall safety net.

Then run `python -m storygame.runtime.entry_snapshots write`.

### Tests (write first, see them fail, then edit)

New file `tests/test_3b_screen_lever.py`. Use `tests/scene_harness.py` (`scene_engine`,
`authored_handoff`), with `true_facts=("human_security_control", "executive_office_reached")`.

1. `test_the_chime_cue_names_charless_channel_and_rebeccas_fear`: the source text of
   `records_chime_3b` contains `channel marked $antagonist.first` and `between the screen`.
2. `test_screen_lever_variant_commits_the_bargain_without_charles`:
   - SL-3B-B r3 commits exactly `{detention_locations_offer_known, detention_locations_secured, case_recovered}`.
   - Its `when` has `detention_locations_secured: False`.
   - It sets neither `antagonist_abandoned_executive` nor `evidence_gap_marked_site_list`.
3. `test_screen_commands_before_the_bargain_route_to_the_lever`, parametrized at `turn_index` 6:
   - "Answer the executive screen."
   - "Activate the executive screen."
   - "Select Charles's channel."
   - "Look at the executive screen."
   - Each `authored_handoff(...).candidate.id == "k_sl_3b_b_r3"`.
4. `test_screen_commands_after_the_bargain_route_to_charles`:
   - Same harness, plus `detention_locations_secured`, at `turn_index` 8.
   - Commands: "Answer the executive screen.", "Activate the executive screen.",
     "Select Charles's channel.", "Inspect Charles's feed.".
   - Each candidate id starts with `k_sl_3b_d_`, and none is `k_sl_3b_b_r3`.
5. `test_turn_eight_after_the_fallback_never_replays_the_lever`:
   - Start from the entry snapshot (`_start_3b` pattern in `test_3b_no_dead_end.py:47`) and
     stall to turn 7 so `bargain_fallback_3b` fires.
   - Then "Answer the executive screen." gives a `k_sl_3b_d_*` claim, and `k_sl_3b_b_r3` is not
     among the projected candidates.
6. `test_lever_earned_on_turn_seven_preempts_the_fallback`:
   - Stall to turn 6, then run "Answer the executive screen." on turn 7 through the live draft
     path (`run_draft_line` with `FakeModel`, as in `test_2b_heist_delivers_live.py:46`).
   - The published text contains `Don't let him in`.
   - The bargain fallback text ("Get me out of this") is absent.
   - `antagonist_abandoned_executive` is still false.
7. `test_answering_after_the_lever_brings_charles_on`:
   - After test 6's turn, "Answer the executive screen." on the next turn asserts
     `antagonist_abandoned_executive` and `facility_destruction_threat`.

Existing tests to update in the same change:

- `tests/test_markdown_story_package.py:724`: add `"k_sl_3b_b_r3"` to the expected set of
  claims with delivery text.
- `tests/test_evidence_gap_journeys.py:57`: change the tuple to
  `("k_sl_3b_b_r1", "k_sl_3b_b_r2", "k_sl_3b_b_r3")`. The file is `story_in_flux`, but the tuple
  must still withhold every way to secure the list.
- `test_no_middle_claim_text_carries_a_guarded_term_owned_by_a_same_scene_sibling`
  (`test_2b_heist_delivers_live.py:55`) covers r3's text automatically.

Time each new test, per `docs/testing-runbook/local-checks.md#timing-new-tests`.

### Risks

- `gap_rules` shared-`earn_when` check: r3's sentence is distinct from r1, r2, D r1 (new) and
  D r2. Run the story loader and the gap audit after the edit.
- r1 and r2 have no `detention_locations_secured: false` guard either, so after the fallback on
  turn 7 they could replay on turn 8. That is older than this change and out of scope, but it is
  worth one test or one follow-up line in the plan.
- "Use the screen to broadcast" before the bargain now earns r3. That is acceptable: Rebecca
  stops her. The broadcast itself stays SL-3B-C's.
- Canon journey (`test_canon_journey.py:124`) answers the screen after r1, so it still routes to
  D. No change is needed there.

---

## Item 2. 2B: the name choice is never put in front of the player

### Diagnosis

- The dilemma is described only in the reward:
  - SL-2B-A r1, r2 and r3 (2B.yaml:370, 404, 440) end on the photograph and the signed order.
    None of them mentions the brass plate or Brandon's thumb.
  - The plate, Brandon's name on it, and the choice appear only in SL-2B-B r4 and r5's own text
    (2B.yaml:516, 568). The player sees that text only after choosing.
  - Outline 2B.3 (2B.yaml:91) has the setup: "His thumb rests on its edge. He does not ask
    aloud." No shown text carries it.
- `audit_window_2b` (2B.yaml:263-276, turn 5) contradicts the heist. Neither of its lines checks
  `case_taken`, and both say "nobody is getting near the case while she stands there". After the
  heist:
  - Line 1 shows when no name is chosen, so the player is told the case is unreachable while
    holding it. That points them at the wrong problem, and it is how the replay player ended up
    hunting for panels and radios.
  - Line 2 shows only after a name choice, which implies the case is taken, so it is always
    wrong.
- The clock is real and already enforced:
  - `audit_nudge_2b` (turn 6) and `audit_recovery_2b` (turn 8, 2B.yaml:288-305) close the choice
    by keeping the name: "there is no time to scrape it off".
  - The sweep then lets them walk on Charles's order, and `sweep_let_them_walk` follows them into
    later scenes.
  - So the pressure is not fake. The player just never learns what it is pressing on.
- The replay player's "cooling-service panel" comes from the entry text (2B.yaml:35) and the
  setting line (2B.yaml:31). The panel is placed in `infrastructure_corridors` (2B.yaml:205-206),
  not in the archive. That is an older issue and stays out of scope here.

### Decision

Put the loaded moment into the heist itself.

1. The instant Kristin lifts the case, Brandon's thumbnail is under the plate that carries his
   name, and he whispers the choice. It is short, it is spoken, and it is under the sweep: a
   moral decision the player cannot miss.
2. Turn 5 and turn 6 keep the same question alive as the sweep closes in. They point at the
   choice instead of the empty chain.
3. Turn 8 is unchanged: if Kristin still has not answered, the sweep answers for her.

Walking out with the case without answering counts as keeping the name. She refuses him by not
letting him touch it, and that is a real choice made by action.

Hiding the case under the binders does not count. Concealment says nothing about the name, and
the turn-8 recovery still resolves it, with its real cost: they are caught, Charles's voice lets
them walk, and Rebecca learns they were let through.

### YAML edits

**2a. 2B.yaml `lines`: new line**

```yaml
  plate_choice_2b: A brass plate on the front of the case carries $theorist's name. His thumbnail is already under its edge. "Leave my name, or let me scrape it off," he whispers. "Before the sweep gets here."
```

Brandon's words are chosen so that the natural replies ("Leave his name", "Scrape it off") match
the claims' action evidence (see 2e).

**2b. 2B.yaml SL-2B-A `variants.r1.text`, `r2.text`, `r3.text`:** append ` $lines.plate_choice_2b`
after `$lines.file_kept_2b` at the end of each. (r2's full new text is in item 3.)

**2c. 2B.yaml `beats[id=audit_window_2b].say`:** keep the current line first and guard it, add a
taken-case line, and fix the chosen-name line.

```yaml
  say:
  - when:
      case_taken: false
      theorist_name_kept: false
      theorist_name_erased: false
    text: The audit sweep reaches the archive stacks. Footsteps are coming down the aisle. The clerk is on her feet now, watching the aisle, and nobody is getting near the case while she stands there.
    verbatim: true
  - when:
      case_taken: true
      theorist_name_kept: false
      theorist_name_erased: false
    text: The audit sweep reaches the archive stacks. Footsteps turn into the next aisle. $theorist has not moved his thumbnail from the brass plate. He is still waiting for her answer.
    verbatim: true
  - text: Footsteps are coming down the aisle. In the glass office the clerk is back at her desk, staring at the empty chain, and her hand goes to her radio.
    verbatim: true
```

Keeping the not-taken line at index 0 leaves `test_2b_affordances.py:50` passing unchanged.

**2d. 2B.yaml `beats[id=audit_nudge_2b].say`:** add a taken-case line first.

```yaml
  say:
  - when:
      case_taken: true
    text: The shift supervisor is one aisle over. Every word has to stay a whisper, and $theorist's thumbnail has not left the edge of the plate.
    verbatim: true
  - text: The shift supervisor is close to the archive stacks. Every word between $player and $theorist has to stay a whisper.
    verbatim: true
```

**2e. 2B.match.yaml action evidence**

- `k_sl_2b_b_r4`:
  - Verb group: add `walk out`, `walk off`, `walk away`, `head out`, `go`. (`leave` is already
    there.)
  - Object group: add `your name`, `my name`, `with the case`, `with the steel case`.
- `k_sl_2b_b_r5`:
  - Object group: add `your name`, `scrape it off`, `pry it off`, `take it off`.

"Leave the case under the binders" does not match r4: it has no name or plate word and no
"with the case". "Let Brandon carry the case" matches neither.

**2f. 2B.yaml SL-2B-B r4 `earn_when` and text:**

- `earn_when`:
  - old: `tells $theorist to leave his name on the brass plate`
  - new: `tells $theorist to leave his name on the brass plate, or walks off with the case before he can scrape it`
- In `text`, the old sentence `$player tells him to leave the plate where it is.` becomes the new
  sentence `$player shakes her head: leave the plate.`
- This reads right whether she said it or walked. It keeps the `must_convey` phrase
  "leave the plate", and the following "The case is hers now, and so is his name." is unchanged.

Then run `python -m storygame.runtime.entry_snapshots write`.

### Tests (write first)

New file `tests/test_2b_name_choice_cue.py`:

1. `test_every_heist_text_ends_on_the_plate_choice`: parametrized over `k_sl_2b_a_r1..r3`; each
   `delivery_text` contains `brass plate` and `Leave my name, or let me scrape it off`.
2. `test_the_cart_heist_delivers_the_choice_live`: `run_draft_line(state, "Shove the binder cart.", FakeModel(...))`
   publishes `Leave my name, or let me scrape it off`.
3. `test_the_choice_echoes_route_to_the_right_outcome`:
   - Use `scene_engine(PACKAGE, "2B", true_facts=("case_taken",), turn_index=3)` with
     `authored_handoff`, parametrized:
     - "Leave his name." → r4
     - "Leave your name on the plate." → r4
     - "Tell Brandon to keep his name." → r4
     - "Walk out with the case." → r4
     - "Let him scrape it off." → r5
     - "Scrape it off." → r5
     - "Let Brandon scrape his name off the plate." → r5
   - Each checks `candidate.id == "k_sl_2b_b_r4"` or `"k_sl_2b_b_r5"` as listed.
4. `test_hiding_the_case_is_not_the_name_choice`: "Hide the case under the binders." yields no
   r4 or r5 handoff.
5. `test_turn_five_after_the_heist_asks_for_the_answer`:
   - Stall a `case_taken` 2B state to turn 5.
   - The complication text contains `still waiting for her answer` and not
     `nobody is getting near the case`.
6. `test_turn_five_after_the_choice_shows_the_empty_chain`:
   - Same stall with `case_taken` and `theorist_name_kept`.
   - The text contains `empty chain` and not `nobody is getting near the case`.
7. `test_unanswered_choice_still_closes_at_turn_eight_with_the_name_kept`:
   - Same `case_taken` stall to turn 8.
   - Then `theorist_name_kept`, `sweep_let_them_walk` and `friend_reply_received` hold.
   - This pins the clock as real.

`test_2b_affordances.py:50` and `test_phase1_slice_playthroughs.py:52` should pass as they are.
Run them to confirm.

### Risks

- The heist turn now carries one more sentence. All three heist texts stay under about 110
  words. Watch the reply budget in a smoke run.
- The plate line names the plate and Brandon before SL-2B-B. It names neither the system nor his
  role, which stay SL-2B-B's reveal and pass the guarded-term check. It does tell the player that
  his name is on the case, which outline 2B.3 intends.
- `go` with `with the case` in r4 is broad: "Go with the case to Michelle" counts as walking out
  with it, which is the intended reading. Nothing else in 2B matches `with the case` after the
  heist.
- Two lines are chosen on turn 5 by `case_taken` and the name facts. Confirm that a missing fact
  matches `false`; the existing beats rely on this (`human_security_control: false` in 3B).

---

## Item 3. 2B: Brandon tips the cart twice

### Diagnosis

- SL-2B-A r2 (2B.yaml:404) says "When $player nods, he hooks a foot under its lowest shelf and
  tips it. Two hundred pounds of binders hit the floor...".
- Its `earn_when` (2B.yaml:405) earns on the player's own "pushes, shoves ... the binder cart". So
  the model often narrates Kristin tipping it, and then the authored text has Brandon tip it from
  upright, after a nod that never happened.

### Edit

2B.yaml `reveals[id=sl_2b_a].variants.r2.text`. It keeps "tips it" (pinned by
`test_2b_heist_delivers_live.py:40`), "binders" and "clerk" (`must_convey`), and avoids "wheel"
(`test_2b_affordances.py:36`).

- old: `$theorist has been looking at the binder cart the whole time. When $player nods, he hooks a foot under its lowest shelf and tips it. Two hundred pounds of binders hit the floor at the mouth of the aisle, and every head in the archive turns. The clerk is out of the glass office before the first binder stops sliding. $theorist's thumb is already in the seam of the lock he drew himself, and the chain drops. $player lifts the case. $lines.photo_under_case_2b $lines.file_kept_2b`
- new: `$theorist is already at the binder cart. He puts his shoulder to it and tips it, and whatever is still standing goes over. Binders skid across the mouth of the aisle, and every head in the archive turns. The clerk is out of the glass office before the first binder stops sliding. $theorist's thumb is already in the seam of the lock he drew himself, and the chain drops. $player lifts the case. $lines.photo_under_case_2b $lines.file_kept_2b $lines.plate_choice_2b`

If nothing had fallen yet, "whatever is still standing" is the whole cart. If Kristin already
spilled it, he finishes the job.

### Tests

- Extend test 2 in `test_2b_name_choice_cue.py`, or add one assertion: r2's delivery text contains
  `whatever is still standing goes over` and not `When $player nods`.
- The existing `tips it` live test stays as it is.

### Risks

None beyond prose length. "Two hundred pounds" is dropped because it repeated the model's own
spill description.

---

## Execution notes

- These are story-source edits, so make them through the story CLI or direct yamlio edits, per
  the direct-edit rule. Then regenerate entry snapshots and run the targeted files:
  - `test_3b_no_dead_end.py`, `test_3b_office_door.py`
  - `test_2b_affordances.py`, `test_2b_heist_delivers_live.py`
  - `test_markdown_story_package.py`, `test_pacing_links_story.py`
  - the two new files
- Smoke one staging replay of each scene before any wider bench.

## Summary

- **3B:** the chime cue pointed the player at the screen, but the screen's only storylet (SL-3B-D)
  is locked until the bargain, so the player's curiosity earned nothing while beats played the
  office scene for them.
  - The fix makes the screen a real lever over Rebecca. A new SL-3B-B r3 is guarded to the
    pre-bargain window: reaching for the chiming screen makes Rebecca catch Kristin's wrist and
    trade the marked site list to keep Charles out.
  - Answering it afterwards brings Charles on through the unchanged SL-3B-D, whose match words
    gain the replay's own verbs (activate, select) and "feed".
  - The cue line now names Charles's channel and shows Rebecca guarding it.
- **2B:** the name choice was set up only in its own reward text, and the turn-5 beat told a
  player holding the case that nobody could reach it.
  - Each heist text now ends on Brandon's whispered "Leave my name, or let me scrape it off.
    Before the sweep gets here."
  - Turns 5 and 6 keep that question alive under the real sweep. Turn 8 still answers it for her
    by keeping the name.
  - Walking out with the case counts as keeping the name; hiding it under the binders does not.
- **Binder cart:** the text now has Brandon finish whatever is still standing, so it reads right
  whether or not the model already tipped it.
- **Tests:** written first, in two new test files plus two one-line updates to existing
  expectations.
