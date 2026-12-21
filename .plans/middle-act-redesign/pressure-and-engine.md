# Real pressure, and what the engine can express

Part of [the middle-act redesign](../middle-act-redesign.md). Read this for
every clock in the span: what the engine tracks, what fires on timeout, how
the player recovers, and which parts need new engine support.

## The pressure rule

A pressure line is allowed only if all three of these hold:

1. A count goes down where the player can see it. It is said by a `verbatim`
   beat or shown in placement text.
2. The count's end sets a fact.
3. That fact is a cost, and a later scene reads it.

The lines that fail the rule are deleted, not reworded. They are the
theorist's "Two minutes" and "next minute" (2B `pressure_moments`), Rebecca's
"one more minute" (2C), "a few minutes" and "barely a minute" (2B entry), and
"will expire soon" (3A `override_deadline_3a`). Their replacements below are
counts.

## Clocks, scene by scene

| Scene | Count the narration reports | Facts (names proposed, by role) | Timeout fires | Recovery (never a dead end) | Read later by |
| --- | --- | --- | --- | --- | --- |
| 2A | The supervisor's patience: checks his watch, waves the guard over | existing `supervisor_impatient`, `inspection_window_missed` | Escort under watch; he keeps the work order | Existing `sl_2a_d`, unchanged | `cover_suspected`: 2B sweep starts close (a real row number, not only wording) |
| 2A to 2B | The hidden tech: found at a fixed 2B turn | `tech_knocked_out`, `tech_hidden`, `tech_left_in_open`, `tech_found` | 2B beat at turn 1 (left in the open) or turn 3 (hidden) radios the find, and the sweep starts | The sweep is the scene; no loss on its own | 2C Rebecca's leverage line; ending wording (optional) |
| 2B | Sweep row number: "Row nine", "Row seven", "The next row" | `sweep_far`, `sweep_near`, `sweep_here` (each beat sets its own) | The supervisor finds them | He lets them go and hands over Michelle's printed reply. Costs: `archive_alarm_raised`, `stolen_badge` taken back, name kept by default | 2C entry (Rebecca already told); 3A door fallback (no badge) |
| 2C | Carts leaving: "Two left", "One left" | `carts_rolling`, `carts_gone` | Last cart gone; the purge alarm drives them out | Existing `sl_2c_e` route, now with cost `carts_gone` | 3A entry; 3C ending wording |
| 2C to 3A | The stair door | `transfer_door_opened`, `transfer_door_forced` | Forced door: the alarm sounds | They still go down | 3A lockdown beats start two turns earlier |
| 3A | Blocks sealing: "Block F secured", "Block E secured" | existing `detention_lockdown_spreading` (gets readers), `blocks_sealed_late` | Michelle gives the signal herself | New incident `i_3a_signal`, recovery by Michelle; the codes go to her if not yet won | 3B entry ("two blocks never opened"); 3C ending wording |
| 3A to 3C | Gate panel "AUTHORITY TRANSFER" countdown | Shown in the gate-panel text in 3A; existing 3C expiry facts | Expiry in 3C (kept) | 3C's existing surge recovery | 3C (kept) |
| 3B | Relay lights failing | existing `relay_power_failing` (gets a reader), `theorist_hurt_at_relay` | The relay drops once | The theorist re-opens it, hurt; his confession stays whole (owner decision 7) | 3C wording about the theorist |

**Escalation chain.** This is the "body discovered later" thread the owner
asked for:

1. 2A: the knock-out sets `tech_knocked_out`.
2. 2B: the find starts the sweep.
3. 2B: if they are caught, `archive_alarm_raised` is set.
4. 2C: Rebecca names the tech and uses him.
5. 3C (optional): one ending line. Every step reads a fact that a real choice
   set. None of it blocks the route.

**Suspicion.** The supervisor's doubt (`cover_suspected`) becomes something he
does: in 2B his sweep starts two rows closer. Today it is one entry sentence.

## The stuck ladder, with existing fields

Each gate gets three steps:

1. **The world moves** at the scene's `turns.nudge`: a `verbatim` beat changes
   the gated thing visibly. The official turns to watch the panel. A cart
   rolls.
2. **A companion acts or argues**, using `pressure_moments` lines written as
   actions. Michelle puts the radio in Kristin's hand. The theorist starts
   toward the stair door. These lines are also the `nudge_text` of the gated
   facts.
3. **The world forces the issue** at the missed window, using the incident's
   recovery, with a cost.

None of this adds a narrator instruction. Each step is authored story text on
fields the loader already checks.

## What the engine can express today

| Need | Mechanism | Status |
| --- | --- | --- |
| A count reported each step | Ordered beats with `at_turn`, `when:` and `verbatim: true` say text | Proven (`supervisor_impatience_2a`, `audit_window_2b`) |
| A choice with a cost later scenes read | Incident outcomes with `advantages` and `costs`; `entry_additions`; `text_when` | Proven (`i_2a_real_leak`, `evidence_gap_*` read in 3C) |
| A consequence in a later scene | A beat in the next scene with `when: {fact: true}` | Proven; facts persist across scenes |
| A person who can be knocked out | A character with `axes` (`conscious` / `unconscious: [knocked out]`), as the theorist has | Proven pattern. The tech declares no `unavailable`, so knocking him out opens no game break |
| A badge held by a person, then taken | Placement `parent: pump_tech`; narrated taking is captured | Proven (`override_codes` held by `senior_official`, moved on a fact) |
| Harm by the player character | `protected_harm_refusals` blocks only harm *not* by the player, to protected entities | Proven; the tech is not protected |
| A missed window with a cost | The recovery storylet commits a non-outcome cost fact | **Verify** in the first unit: loader rules forbid the missed-window *event* granting outcome facts, and say nothing against a recovery committing a cost |
| A thing visible only after a fact | Placement `while_fact_true` / `while_fact_false` | Exists in the loader (`l1_scene.py`); check for prior use before relying on it |

## What the engine cannot express (flagged)

1. **"N turns after fact X."** Beats fire on scene-fixed turns only (`at_turn`
   is the only timing field in `_check_beats`).
   - Approximation, recommended: put the consequence at a fixed early turn of
     the *next* scene, guarded by the fact. The tech is found at 2B turn 1 or 3.
   - Real fix, untested: a worldkeeper `World` method that returns the turn a
     fact was asserted, plus a beat field such as `after: {fact, turns}` that
     the scene adapter reads. World-only logic lives in `packages/worldkeeper`,
     with its tests there.
2. **A condition on where something lies.** `when:` reads facts, not places.
   Whether the tech's body is in the shed or on the path is world-model place.
   - Approximation, recommended: the hiding command earns `tech_hidden` through
     a small storylet whose `earn_when` is "hides the tech in the pump shed or
     the pump truck". If he is left where he fell, a 2B entry beat guarded by `tech_knocked_out: true, tech_hidden: false` sets `tech_left_in_open`.
   - Real fix, untested: a worldkeeper place query (for example
     `World.is_within(entity_id, place_id)`) exposed to `when:` conditions.
     The generality is the point: any story could gate on "the key is still
     in the drawer".
3. **Numbers.** Facts are true or false. Counts are series of facts, one per
   step. That is fine for three or four steps, and nothing here needs more.

## Guardrails this design must keep

- **No strand** (the story-gap guide): every timeout above has a recovery that
  reaches the exit. Run `scripts/gap_rules.py` and `scripts/branch_report.py`
  on each new incident.
- **Plot facts stay reachable on every path.** RETAINED, the build record and
  Michelle's reply are all on the recovery path in 2B. The codes reach 3C by
  Kristin or by Michelle.
- **A character cites only what was narrated** (memory rule). Rebecca's tech
  line is guarded by `tech_found`, and that fact's beat narrates the find in
  2B first.
- **Established emotion is said once.** The theorist's shock at the knock-out
  is one line, not a running theme.
