# Step 4: the story's timer handoff, how it reads, and the alarm log

Part of [the new game plan](../new-game-plan.md), section "Before step 5". Status: **design only, nothing built** (2026-12-14). No code, story source, test or frozen file was changed, and no model was called. Every finding below comes from reading the code and story, or from free runs that use a stand-in reply in place of the model. Kr is Kristin, Br is Brandon.

## Summary for the owner

**What I found**

- **The new turn never throws away the player's turn in this story.** None of the 8 facts without a nudge line can come due on the timer.
  - The three missed-window facts and the supervisor's escort are set by the scene's own timed beats. These move 2A on at turn 7, and 2B and 2C at turn 8. The scene timer is due at turn 11 or later, so the beats always come first.
  - The two prices of the 2C choice come with the player's own choice. So do the two 2A "being watched" facts, which otherwise arrive with the turn-7 move.
  - I played every scene in the new turn for 20 idle turns with a stand-in reply. The throw-away step never ran once.
- **But the player may not see why the scene moved.** The beat lines for the missed windows ("his patience ends", "the audit reaches the stacks", "the purge alarm forces them out") are left for the model to say. In 2B and 2C they are never sent to the model at all. In 2A they are sent only as things already known. With the stand-in reply, the player saw only the turn-3 warning in 2A, and then the scene moved.
- **Players still see the throw-away today, but only in the old game.** If they dawdle, the old game replaces their turn with a pile of written sentences and jumps on.
  - This happens in 1A at turn 15, 1B at 13, 3A at 13 and 3B at 14. It also happens in 2B at turn 15 and 2C at 16, but only after the scene's choice.
  - 3A is the worst: five paragraphs telling the reunion with Michelle and the uprising, none of it played.
- **The "three choppy sentences" problem is that same pile.** In the new turn it shows nowhere in this story. The lighthouse example is a test story.
- **The alarm log is already fixed.** Since 2026-12-06 the request says "It is on the tablet the supervisor carries", and both 2026-12-14 replies put the log on his tablet. Every "on the wall" reply predates that line. It is a small sample, and step 5 will show more.

**What I recommend (option A)**

- In the new turn, remove the throw-away step. When the timer is due the reply always stays: a fact with a nudge line gets its line once, and one without a line waits.
- Make the missed-window beats print their own written line, as the 1A, 1C and 2A turn-3 beats already do. Then the world's pressure is seen, not just felt as a jump.
- Player's view: never yanked, their try never ignored, and the pressure comes on time and visibly.
- The cost: a player who ignores every nudge can stay in a scene for good. That is already true today in 1A, 1B and 3A to 3C, and the 80% earned bar measures it.

**What I need from you**

1. Yes or no: in the new turn, the timer never replaces the reply or jumps the scene.
2. Yes or no: leave the old game alone until players move over, then delete its throw-away step.
3. Yes or no: may I make the six 2A, 2B and 2C window beats print written lines that I word with the story CLI?
4. What to call a scene change caused by a timed beat. Today the new turn says "forced" and the old game says "earned". I suggest "timer", so step 5's 80%-earned count is honest.
5. Optional: may I rewrite two choppy written lines (2A access; "Evidence not transmitted…")?

**Cost:** 4 small free Ringer tasks plus my story edit. No paid run is needed to prove the change. The beat wording is checked in step 5.

**Also seen:** after the 2B choice, a waiting player hears "Two minutes… then we go" seven times, and nothing goes.

## 1. The 8 facts without a nudge line: what happens today

**Method (free).** I loaded each scene from its saved entry state and played up to 20 turns of "Wait." twice:
- through the old game (`RuntimeEngine.turn`);
- through the new turn (`run_draft_line`), with a stand-in model reply of "Kristin waits and listens.". A spy on `_prepare_handoff` printed the facts staged each time it ran.

I also played variants with the scene's choice already made (2B name kept or erased, 2C transmit or rescue, 2A fault found or supervisor convinced).

I also read every bridge whose `when` names one of the 8:
- `bridge_2a_restricted_access` needs `executive_observing_infiltrators`;
- each scene's `*_missed_window_recovery` needs its window fact;
- no bridge needs the two 2C prices. 3A and 3B use those two only to choose entry text.

How staging works: the handoff stages only the first unmet bridge in the scene, and only when no choice is still open (`engine.py:1612-1620`).

| Fact | Scene | Kind | What delivers it today | Ever staged by the handoff? | Is a forced jump right, from the player's view? |
|---|---|---|---|---|---|
| `inspection_window_missed` | 2A | consequence of a missed window | beat `inspection_window_2a`, turn 5, which has no condition. It follows the turn-3 warning "He is waiting for an answer." | **No.** The recovery bridge moves the scene at turn 7, before the turn-11 timer, even with the fault found or the supervisor convinced. | Not needed: a beat is the right form (warned, sees the result, moves on). **But the turn-5 line is `verbatim: false` and is not in the turn-5 request.** The player may see only the turn-7 move. See H6. |
| `supervisor_escorting` | 2A | world reaction | beat `inspection_nudge_2a`, turn 6 | No. Same reason. | Not needed. |
| `executive_observing_infiltrators` | 2A | world reaction; hidden in the fiction, though the engine marks it public through the r5 and r6 claims | committed by the player's choice (r5 or r6), or by the turn-7 recovery bridge | **No.** It is named by `bridge_2a_restricted_access`, but a choice that resolves the scene also commits it and opens the exit. Otherwise the turn-7 recovery comes first. | A jump would be wrong. Kr must not learn who is watching, and no player action earns this fact (looking at the camera earns `camera_on_theorist_seen` instead), so a nudge would promise something the player cannot do. It belongs with the choice and the recovery, as now. |
| `cover_suspected` | 2A | price of the player's own choice (r6, the vague diagnosis) and of the recovery | the choice, or the recovery bridge | No. No bridge `when` names it. | Not needed. The price lands with the choice the player made. |
| `audit_window_missed` | 2B | consequence of a missed window | beat `audit_window_2b`, turn 5; the scene moves on at turn 8 | **No.** After a choice the first unmet bridge is `bridge_2b_archive_crisis`, whose facts have nudge lines. Probe: they were staged at turn 15 and nudged, with no jump. | Not needed. The beat line ("The audit reaches the archive stacks.") is `verbatim: false` and never reaches the request, so it is H6's job. |
| `purge_window_missed` | 2C | consequence of a missed window | beat `purge_window_2c`, turn 5; the scene moves on at turn 8 | **No.** After a choice the first unmet bridge is `bridge_2c_combined_plan`, whose facts have nudge lines. Probe: staged at turn 16 and nudged. | Not needed. Same silent-beat problem as 2B (H6). |
| `detention_sectors_sealed` | 2C | price of choosing to transmit | the choice itself (outcome cost) | No. No bridge names it. | Not needed. |
| `evidence_not_transmitted` | 2C | price of choosing the rescue | the choice itself (outcome cost) | No. No bridge names it. | Not needed. |

**Reading.** The plan says these 8 "keep the forced jump". In practice that jump never happens in the new turn. Each fact already arrives the way the player would want:
- a consequence comes after a warning beat;
- a world reaction comes as a beat;
- a price comes with the player's own choice.

So the forced path in the new turn is dead code for this story. It stays live only for some future story whose bridge needs a fact with no nudge line.

**Where players do meet the forced jump: the old game, which players run today.** Idle runs, written lines only:

| Scene | Turn it fires | What the player gets |
|---|---|---|
| 1A | 15 | "Kristin recovers Michelle's memory card from beneath the drawer and reads the files on it…", then the drive to the park and the 1B opening |
| 1B | 13 | 4 fallback lines ("…escaped through the storm-drain system…", "The man identified himself as Brandon Corfman…", …), then the bridge and the 1C opening |
| 2B, after the choice | 15 | 4 lines, including Br's JANUS confession, told and not played |
| 2C, after the choice | 16 | 3 lines, then the bridge and the 3A opening |
| 3A | 13 | 5 paragraphs: the reunion with Michelle, the gate authorization, the uprising, the fight upward |
| 3B | 14 | 6 paragraphs, including Br's confession and the broadcast start |

**Fun.** The player's typed action vanishes, and the biggest scenes of the story are told in a summary they did not play. That is the yank the owner named. Every one of these deliveries has a nudge line, but the old game does not use nudges.

## 2. Options for the forced path in the new turn

### A. Take the throw-away out (subtractive). Recommended.

When the timer is due in the new turn:
- the reply always stays;
- a staged fact with a nudge line gets it once, as today;
- a staged fact without one is skipped, which is what the early nudge window already does (`draft_nudge.py:85-88`);
- the scene moves on only when every staged fact is already conveyed in the reply. That path exists today and replaces nothing.

The replace branch in `_prepare_handoff` is then used only by the old game, and is deleted and bookmarked when players move over.

- **Fun, for:**
  - never yanked, and the player's try is always shown;
  - the pressure stays real because it comes from authored world beats, which already move 1C, 2A, 2B and 2C on time. With H6 the player also sees why;
  - a skipped scene's big moments (the reunion, the confessions) are not summarised away.
- **Fun, against:**
  - a player who ignores the nudge stays in the scene. That is already the case for every nudge-bearing scene (idle probes: 1A, 1B and 3A to 3C never move in 20 turns);
  - a future story fact with no nudge and no beat waits silently. Task H2 (the idle test) guards this story; a new story needs its own idle run.
- **Evidence it works:**
  - the nudge passed its paid check 3 of 3 for both cases (2026-12-11);
  - the free idle probes above show the branch is never needed for this story.
- **Cheapest proof:** free tests with the stand-in model. The idle probe becomes a test (about 2 s a scene). No paid run is needed: H1 changes nothing the model sees. H6 changes printed story text, so the frozen step 4 requests are rebuilt free and their changes listed. The new beat wording is first read live in step 5.

### B. Keep the jump, but add the written line after the player's reply instead of replacing it (old option a, with or without the failed-try gate)

- **Fun, for:**
  - the player's try is shown;
  - the story keeps a hard time limit.
- **Fun, against:**
  - on a failed try the written line contradicts the reply. The record has "it doesn't budge" followed by "Ada finds the brass key", and the gate catches only 3 of the 20 forced turns;
  - the jump still yanks;
  - the stacked lines still read as a list.
- **Evidence:** a model stitch gave Ada the key in 20 of 20, and dropped the required words in 15 of 20 (comparison run, 2026-12-07).
- **Proof:** free replays of the 20 saved forced turns (`step4-run/live/lines-*.jsonl`, lighthouse) would show the joined text. A paid run is needed only if a model joins the text.
- Not recommended.

### C. Leave the code and pin today's behaviour with a test

Add a test that idles every continuity scene in the new turn and asserts that the forced branch never runs.

- **Fun:** the same as A for this story today.
- **Risk:** the branch stays as live, untested-in-play code, against the rule that replaced work is deleted. A later story edit could revive it silently.
- **Proof:** free, the same test as A's H2.
- Acceptable if you want no behaviour change before step 5. A is the same test plus the removal.

## 3. Recommendation and build breakdown

**Recommend A**, plus visible window beats (H6, decision 3), with the old game left alone until players move over (decision 2) and the beat label fixed (decision 4). H6 is a story edit by Claude (decision 3). The others are code tasks, each test-first and free, run as Ringer tasks under the standing spec and check rules. Per [[run-full-suite-once-at-the-end]], the full suite runs once after the last task.

- **H1. New turn never forces** (`draft_nudge.py`, `draft_judge._commit`).
  - Red tests in `tests/test_draft_nudge.py`, with the lighthouse fixture:
    - a due handoff where one delivery has no nudge line keeps the reply, commits nothing, does not move, and nudges the deliveries that have a line;
    - all deliveries without a line: the reply is kept, with no jump and no line;
    - a reply that conveys every staged fact still moves the scene, with the reply kept.
  - Update `test_nudge_text_missing_delivery_field_forces_handoff` to expect "keeps reply". The spec must allow updating this old-behaviour test.
  - `test_nudge_text_old_engine_path_still_forces` stays as it is.
  - Time budget: the targeted file under 60 s.
- **H2. Idle-every-scene test** (new test file plus a `tests/shard_durations.json` entry).
  - For each continuity scene, load the entry snapshot and play "Wait." with a stand-in reply to the handoff turn plus 3. Assert that no turn's published text lacks the stand-in reply, and that no scene change happens on a turn where the timer staged a fact.
  - Include the 2B and 2C after-choice variants.
  - Time it; it must stay under 10 s in total.
- **H3. Dropped: a load-time "every stageable fact has a nudge" check.**
  - A simple rule (a fact named in a bridge `when`, with no nudge and no beat) flags `executive_observing_infiltrators` falsely. A nudge for it would point at an action that cannot earn it.
  - Exempting it correctly needs to know about choices and recovery bridges. That is more machinery than the risk is worth.
  - H2 is the guard instead.
- **H4. Honest scene-change label** (`draft_records.py:95`).
  - Today every new-turn scene change without a deadline event is labelled "forced", and the 1C, 2A, 2B and 2C beat moves are labelled "forced" too.
  - After A, "forced" cannot happen in the new turn, so the label becomes:
    - "timer" when a timed beat or recovery bridge caused the move;
    - "earned" otherwise.
  - The spec states the rule exactly:
    - a move is "timer" when its bridge became satisfied only by facts that a pacing beat set during this scene visit;
    - every other move is "earned".
  - Do not reuse the old game's `_deadline_transition_cause`. It labels the same 2A turn-7 move "earned", which is the wrong label.
  - Red tests: the 2A idle run (turn 7 = "timer") and a lighthouse search that earns the key ("earned").
  - Old-game labels are out of scope.
- **H6. Window beats print their own line (story source, decision 3; Claude edits with the story CLI, then runs `entry_snapshots write`).**
  - Set `verbatim: true` and reword these beats as narration:
    - `inspection_window_2a`, `inspection_nudge_2a`;
    - `audit_window_2b`, `audit_nudge_2b`;
    - `purge_window_2c`, `purge_nudge_2c`.
  - Some of today's lines read as instructions and need rewording, for example "$player must keep her confrontation with $theorist to a whisper." and "$player must follow it without making a commitment here."
  - This is a proven technique: verbatim beats already print reliably (the 1A patrol, the 1C watch, the 2A turn-3 "He is waiting for an answer" all showed with the stand-in reply), and the owner prefers authored text over model text.
  - Red test: in the H2 idle test, the 2A, 2B and 2C beat lines appear in the published text on their turns.
  - Check the established-emotion and richer-scene rules while wording.
- **H5 (optional, story text, Claude writes it with the story CLI and reruns `entry_snapshots write`).**
  - Make the `restricted_corridor_access` and `evidence_not_transmitted` fallback lines read as one passage.
  - These lines are only seen by old-game players or when a reply conveys the words, so this is low priority.
- **Later, at "moving players over":** delete the replace branch of `_prepare_handoff` and its old-game tests, and bookmark them in `docs/retired-code.md`.

## 4. Alarm log

**Recommend: no new request line. Close the plan item on the evidence below, and watch it in step 5.**

- **Story today:** `alarm_log` is placed at the facility perimeter with the text "on the tablet the supervisor carries". "tablet" is one of its aliases.
- **The request already sends** `- alarm log. Place: Facility perimeter. It is on the tablet the supervisor carries.` (frozen `dry/payloads.jsonl`, since the placement-text change of 2026-12-06).
- **Saved replies:**
  - Every "mounted on the wall / on the facility gate" reply is from a request without that sentence. That covers the ledgers `live/ledger-gate_s*.jsonl` of 2026-12-04 to 12-06; none of them contains "It is on the tablet".
  - In `gate-s-final/live-door` (2026-12-14), with the sentence, the two replies that place the log say "the alarm log on his tablet" and "on the supervisor's tablet". One of them added a "tablet" held by the supervisor, which the engine bound to the alarm log, correctly.
  - The one "mounted" match in that run is the security camera.
  - The sample is small: 2 replies.
- **Optional world-model correction, not required:**
  - The log is marked `fixed` at the perimeter although the supervisor carries it. The [world-model grounding guide](../../docs/world-model-grounding.md) says a thing's place is its most local container. Strictly, then, it should be held by the shift supervisor.
  - I do not recommend this now. Held rows drop the placement text, so the request would lose the word "tablet", and it is the placement text that fixed the wall. Revisit only if a step 5 reply moves the log or hangs it on a wall again.

## 5. Observed while probing (not in scope, reported for your call)

- **Repeated waiting line in 2B after the choice.** On the new turn, a player who keeps waiting after keeping or erasing Br's name sees "Brandon hooks a chair out of the aisle… 'Two minutes… Then we go, with it or without it.'" at turns 3, 8, 9, 13 and 17 to 20. Nothing goes. It is a repeated pressure moment with a broken promise. It is also the sharpest example of the cost of option A in a stalled scene.
- **Probe scripts** are throwaway files in the session scratchpad and are not in the repo. H2 turns the new-turn probe into a test.
