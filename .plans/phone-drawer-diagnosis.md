# Phone and drawer problems in the 2026-11-27 staging smoke (94e2db4c)

Status: diagnosed; live probe run 2026-11-27 (owner approved). No fix built.

Replay: `phone-drawer-diagnosis/replay_smoke.py OUT.json`, run from a checkout
with the network blocked and every model request faked. It reproduces both
appended sentences and the phone staying with Kristin. Second-turn narrator
prompt: `phone-drawer-diagnosis/turn2-narrator-prompt.txt`.
Set `MATCH_REFERS` (JSON list) to choose the fake name-matching reply for the
second turn. Limits: the staging run saved no prompts and not the live matcher's
reply. Staging feature settings were not read; the replay set only world
capture. Narrator and judge replies were fakes.

| Matcher reply on turn 2 | Phone in THINGS | Note on the command |
| --- | --- | --- |
| refers to nothing | no | yes |
| refers to `Michelle's phone` | yes, "Held by: Kristin" | no (the "look" observation path does not add it) |

So the failing prompt arises only if the live matcher picked nothing. Its
instructions ("Do not list a thing because someone holds it") point that way;
this is unconfirmed.

## Phone ("there's no sign of Michelle's phone")

- The narrator's command line ended `... where she went. (meaning the Michelle's phone)`.
- With an empty matcher reply, THINGS lists only Kristin, so nothing says she
  holds the phone. Showing only things the command refers to is recorded design
  (richer-narration.md rules 5 and 9).
- Cause of the note: `runtime/recent_cue.py::_referent_from_evidence` fires on
  any shared word outside a short stopword list. The previous turn's reveal
  sentence names one object (the phone). "Michelle's" alone or "she" alone
  triggers it; "Search the kitchen." does not.
- The same owner text is appended to the exact clue matcher's input
  (`_evidence_input`). At the failing turn it changed nothing: 0 of 6 offered
  clues matched with or without it. Package-wide, ignoring whether a clue was
  available (`matcher_upper.py`), three of seven checked commands newly match:
  the bag search matches both phone-reading clues (`k_sl_1a_j_r1`, `_r2`), "Ask
  the senior official about the gate codes." matches `k_sl_3a_a_r2`, and "Watch
  the processing line for Michelle." matches `k_sl_1c_f_r1`. No wrongly earned
  clue has been shown in play.
- History: the note is a recorded success (astra-fixes.md: it fixed the 1A
  "Search the gap." and 3A "Lead the captives through the emergency gate."
  misses; 1a-password-and-officer-plan.md P3 later changed which 1A follow-ups
  use it). `tests/test_recent_cue_reference.py` pins "(meaning the drawer)".
- Potential reach: 28 of the 34 reveal sentences with one non-protagonist object
  contain a pronoun, question word or character name. This is not a firing rate.
- Saved earlier runs show intended notes ("feel in the gap" -> drawer) and wrong
  ones ("Watch the processing line for Michelle." -> Brandon Corfman, "head out
  to the truck" -> drawer, "Ask the senior official about the gate codes." ->
  Dr. Michelle McGehee).
- Not caused by the code-review or coverage merges: the replay sends identical
  requests on 1e00fc29. The note dates from 810c81c2 (2026-10-24).
- Not proven: that the note made the narrator write the sentence.

## Drawer (initials told twice)

- SCENE gives the fact twice: the `situation` sentence and the bullet
  "KMS initials carved in drawer".
- The engine then appends the delivery `cue_text` for
  `continuity_initiative_known` after the reply. The narrator is not told it is
  coming (only authored reveals get "Right after your story, the game will add
  this").
- This is the known pattern "a delivery repeated by a cue, statement or later
  turn" (richer-narration.md rule 11).

## Guards and the test layer (richer-narration.md rule 11)

- Phone: nothing should have caught it. `@smoke` only requires the replies to
  differ and no system message. `@llm-judge` was not run, and its per-turn call
  gets only the opening, command and reply, so it cannot know Kristin picked up
  the phone. The note's unit tests cover intended follow-ups; none requires that
  a command sharing only a name or pronoun gets no note. The wrong note appears
  in several scenes in saved runs, so that offline pytest is justified.
- Drawer: two existing guards miss it. `engine.py` removes a reply segment equal
  to the cue only when the cue is being withheld or the scene changes, and only
  on an exact text match. `storygame/audit.py` `delivery_restates_scene` reads
  `delivery_text` against item names and placement text; it never reads
  `cue_text` or the scene's situation and detail lines. A new guard must read
  declared data (no scanning of narration): a cue whose fact is also a SCENE
  line in the same scene.

## Fix constraints

- The note must keep resolving real follow-ups ("Search beneath KMS", "feel in
  the gap" -> drawer) and must not fire on names, possessives or pronouns alone.
  Removing the note altogether is a diagnostic arm below, not the proposed fix.
- A held-phone THINGS line when the command does not refer to it would change
  recorded design and needs the owner's decision.
- Drawer material should be left out only on turns where the cue is staged, not
  removed from the story source, which would change every 1A turn.
- Telling the narrator the coming cue sentence would widen the reveal-turn
  exception and needs the owner's decision first.

## Preregistered probe (billed)

Recorded second-turn prompt, 12 samples per arm, every narration read by hand.

| Arm | Change | Pass rule |
| --- | --- | --- |
| M | matcher prompt only | report how many replies refer to the phone; 6 or more means the failing prompt is unlikely to be the usual one, so stop and rediagnose |
| A | prompt as recorded | baseline; the phone contradiction (missing, not found, or not with Kristin) needs at least 2 of 12, otherwise B and C are inconclusive |
| B | note removed (diagnostic) | supports the cause if at most 1 of 12 and at least 3 fewer than A |
| C | note removed, held-phone line added (diagnostic) | same measure; report against B |
| D | drawer mentions removed from SCENE | initials mentioned in at most 1 of 12 and at least 3 fewer than A; no new invented drawer detail |

60 requests: 48 narrator and 12 matcher. A comparable narrator probe in
richer-3a-open-issues-plan.md recorded 48 requests at about 177.6 neurons;
estimate 180 to 230 neurons in total (the matcher cost is a guess).

## Probe result (2026-11-27)

60 requests (12 matcher, 48 narrator), no errors, no retries, one worker
revision (`986ae9dc`). Ringer `phone-drawer-probe` (build, smoke, match, arms),
files under `~/dev/ringer-work/phone-drawer/`; copies here: `probe.py`,
`probe-payloads.json`, `probe-replies.jsonl`. Every reply read by one reader
who knew the arm. Neuron use was not read back. The worker came from the local
`.env`; it was not confirmed to be the one staging calls. Held-phone arm C adds
the line to THINGS and PLAYER, and omits the "Show these in your reply" line the
engine also adds when the matcher picks the phone.

The matcher picked the phone in 0 of 12 replies (always the work bag and
Michelle). Both distinct reply texts, replayed offline, give a narrator prompt
byte-identical to the probe's arm A.

| Arm | Note | Phone contradiction | Initials mentioned |
| --- | --- | --- | --- |
| A as recorded | yes | 9/12 | 1/12 |
| B note removed | no | 0/12 | 11/12 |
| C note removed, held line | no | 0/12 (7/12 say Kristin holds it) | 8/12 |
| D drawer removed from SCENE | yes | 11/12 | 0/12 |

- **M:** passes (0 of 12, stop threshold 6).
- **A:** baseline reproduces (needed 2).
- **B and C:** pass. The note causes the contradiction on this prompt: 20/24
  with it (A, D), 0/24 without (B, C). The held line was not needed to stop it.
- **D: fails its preregistered rule.** 0 against a baseline of 1 is not 3
  fewer, because arm A rarely mentioned the drawer.
- **Unplanned comparison (not preregistered):** without the note the initials
  appear in 11/12 and 8/12. The engine appends the cue on this turn, so removing
  the note alone is expected to make the player read the initials twice much
  more often. The drawer change has not been measured together with the note
  removed.
- One arm B reply (sample 11) was malformed JSON from unescaped quotes.
- Limit: one recorded turn.

Spend: actual neuron use was not read, and no bench ledger row was written.
The approved estimate (180 to 230 for 60 requests) came from a recorded probe at
about 3.7 per request; `bench/cli.py` estimates 11 per narration request, which
would be much higher.

## Next measurement (not approved, not run)

One new arm, 12 narrator requests: arm B with both drawer mentions also removed
from SCENE. Baseline: today's arm B (initials 11/12), same worker revision
required. Pass: initials in at most 1 of 12, phone contradiction in at most 1 of
12, and no new invented drawer detail. Arm D's recorded miss stands.

## Resume here

Waiting for the owner: approval of the 12-request follow-up, and of the two fix
designs above. Findings stay untracked at the owner's request. No code changed.
