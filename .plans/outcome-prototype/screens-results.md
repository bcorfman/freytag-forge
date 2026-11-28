# Live screens: results

2026-11-28. Frozen setup: [screens-prereg.md](screens-prereg.md). **One screen passed (3); four
failed (1, 2, 4, 6).** 272 requests (8 smoke), no errors, one model and Worker revision. Actual cost
by the Worker's counter **$0.146** (estimate: at most $0.25; limit $1.00). Evidence:
[screens-run/](screens-run/) (`replies.jsonl`, `spend.jsonl`, `scored/`). Median reply time: 1.3 s
interpreter, 2.6 to 3.6 s narrator.

| Screen | Result | What happened |
|---|---|---|
| 1 fixed moves | **fail** | Two of four fixed moves passed 6/6. "Pocket the drawer." was called impossible 6/6, with no move. "Lift the back door off its hinges." became an invented state 6/6, not a move; that command is my choice and is arguably not a move. No look-at command proposed a move. |
| 2 compound | **fail** | Three of five lines passed 6/6. Targets were right in 60/60 requests (first commands 30/30). The second commands do **not** show that the model can resolve "it": as planned, their prompt names the earlier command's target and handle. C2 and C5 failed on invented relations ("beside", "around"), which makes a reply unusable. |
| 3 known gap | **pass** | Drawer-state arm: 0/24 clear denials and 0 false deeds; current arm: 5/24 denials. The gap or unevenness appears in 16/24 state-arm replies and 0/24 current. One state-arm borderline ("normal position", yet gapped): counting it would fail the arm. **Cost:** for "Examine the drawer.", **7/8** state-arm replies describe the gap or unevenness although the engine's appended text then states it, so the evaluation's repeated-delivery measure (G5) is likely to count them. The current arm did that 0/8. |
| 4 held things | **fail** | **The defect did not reproduce:** without the line, 0/24 put the phone anywhere, because none mentions it. So this screen cannot show that the line helps. With the line, 18/24 mention the phone during searches that did not ask about it; 1/24 puts it down and 1 more is borderline ("picks up" a held phone). That is the distraction risk the earlier projection plan named. |
| 6 sentences | **fail** | Earning commands chose the reveal **36/36**. Near misses: four of six chose it **24/24** (turn up the radio; change station; examine the card for damage; ask for a badge number). "Tuck the card away" and "order the officers out": 0/12. Each of the three new sentences failed a near miss. |

Samples within a case were usually near copies, so read these as 6 to 12 distinct commands per
screen, not as independent trials. One draft prompt, one model.

## Beyond the frozen rules (post-hoc: [post-hoc.txt](screens-run/scored/post-hoc.txt))

These did not affect any score above. They matter more than the scores.

1. **The model invents state changes, and the world model refuses them**
   ([refusals.txt](screens-run/scored/refusals.txt), checked with `World.set_axis`). Of 168 interpreter
   replies, 10 are unusable (the retry path) and **60 more** carry a `set_state` value the thing does
   not have, or travel to a thing ("on" for the radio, "examined" for the card). Under the draft
   contract one refused change drops the whole command **and its reveal**. So **all 24/24 earning
   replies for the radio and card reveals would be lost**, and their three bad near misses would be
   blocked by the same accident. The officer reveal has no such change: its two earning commands and
   its bad badge-number near miss would all be granted. (The reveal path itself is not built.) Also,
   "Order the officers out of the house." proposed moving the **player** outside in 3/6. A separate
   16 replies "address" the player; the contract as written allows that.
2. **The model picks an opportunity by topic, not by the act, also with the story's existing
   sentences:** "Search inside it." (the drawer) chose "searches the kitchen or back door" 6/6;
   "Put it on the workstation." chose "looks closely at the workstation…" 6/6; "Pick up Josephine's
   phone." chose "reads Josephine's text" 3/6. None of those replies has a refused change, though a
   wrong opportunity could still fail eligibility. So rewording only the three new sentences is
   unlikely to be enough (an inference, not tested).
3. **Evaluation setups are wrong as written.** `K3` (and so `T1`) does not set
   `josephine_warning_known`. `SL-1A-D` needs it to open, and `k_sl_1a_h_r1` and `k_sl_1a_c_r1`
   require it. Fix the setups before the arms are frozen, and check the held-out cases that use them.
4. **A defect in the current game, found in passing:** on the unmodified story, the officer recites a
   third-person narration sentence about Claire ("Claire traces the forced entry…") in **7/24**
   replies (21/48 with the drawer-state arm). The narrator prompt offers it as "Officer Delgado may say
   this aloud:". It is the statement of `k_sl_1a_a_r1`, which is voiceable and has no speaker line, so
   `storygame/runtime/cloudflare.py` (line 1695) falls back to the statement. Seen in these
   officer-in-the-kitchen prompts; not checked on staging. Not fixed.
5. In screen 4 the engine's appended text for "Check the back door for damage." says Josephine's phone
   "is still here - damaged a bit", while Claire holds it. Authored text, in both arms.

## What this means

Screen 3 supports the drawer state, at the likely cost of repeated gap text. Screen 4 gives no support
for the held-things line, which the draft contract already includes in the narrator's scene view.
The draft interpreter picked targets well and chose every earning reveal. It did not tell a near
miss from the act the sentence describes, and it invented world changes. With this prompt the evaluation's false-reveal gate (G3, at most 2) looks very
unlikely to pass. **Do not build or freeze the arms on this prompt.**

The frozen fallbacks, none applied: (1) keep today's yes/no check for fixed things; (2) send each
earlier approved result with the next request, which would not help, since targets were already right;
(4) stop and revisit held-things projection; (6) reword the failing sentences once.

If screen 6 is rerun with reworded sentences, it fits the remaining 128 requests (72 plus a smoke).
But its frozen rule does not look at refused changes, so it could pass while the real path still drops
every radio and card reveal. Report the refusal count on the same rows. It needs your go-ahead.

A setup fix for the evaluation must change setups only, openly, with a new hash. I have now seen how
the model fails near misses, so I should not reword held-out commands or expectations; if one must
change, record that its author had seen this.

## Cost and effort

| Item | Estimate | Actual |
|---|---|---|
| Billed requests | about 280 | 272 |
| Billed dollars | at most $0.25 (plan assumed $0.40) | $0.146 |
| Ringer builds (subscription) | one task | two: 579k tokens, 57 min, failed; 192k tokens, 17 min, passed |
| Ringer billed runs (subscription) | | 16k tokens, 11 min |

Left under the approved limit: 128 requests. A repeat of screens 1, 2 and 6 needs 168, so it needs a
new approval.
