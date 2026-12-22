# Playthrough findings, 2026-12-21 (staging SHA 994377c2, PR #993 merged)

Seeded blind-player runs, one replicate each, started cold from each scene's saved canonical entry state (so they are not whole-path evidence). Opus read the transcripts (`playthrough-2026-12-21-transcript.md`). Raw reports and logs: `/home/bcorfman/dev/ringer-work/middle-playthrough/<run>/` (outside the repo; may be cleaned). Run scripts: `scripts/ringer/middle-playthrough/`. Spend: 75 billed turns, about $0.60 to $0.80 estimated (the Worker returns no billing); cap was $2.40.

| Run | Turns | Left scene | Stuck turns |
| --- | --- | --- | --- |
| 3A smoke | 13 | yes, turn 13 | 3 |
| 2A | 2 | yes, turn 2 | 0 |
| 2B | 8 | yes, turn 8 | 4 |
| 2C | 8 | yes, turn 8 | 2 |
| 3A | 13 | yes, turn 13 | 1 |
| 3B | 16 | **no** (5 rejected, 8 stuck) | 8 |
| 3C | 15 | ending reached | 14 |

## Real defects, worst first (Opus ranking; only #1 verified by me against the story files)
1. **3A authorization given but not held.** Runner hands over a "one-use authorization" at turn 10; turns 11 and 13 say it is "nowhere to be found", turn 12 says she holds it. Cause (verified): catalog item `override_codes` is named "emergency override codes" with no alias for "authorization", so the narrator's command-referred things list never includes it. Fix: add aliases (authorization, one-use authorization, gate authorization, folded paper) and name the item by what the text calls it; gate-status panel accepts it. **Approved by owner 2026-12-21, in progress.**
2. **3B dead end.** No exit in 16 turns. Opening names "the inspection console" but every console command is rejected; no decoys, no Rebecca's office, no relay goal in prose; player fixated on the brass case for 9 turns. Cause: **plan unit U9 (3B decoys with the hands and console co-location) appears not to have landed**; check work-units U9 status first. **Approved by owner, queued next.**
3. **2C swap contradicts itself.** T2 "Kristin holds the data case" vs T5 "Brandon does"; empty twin handed to Rebecca at T4 yet "on his strap" at T8; carts roll after the swap with no reason; folded ticket dropped (T5) then absent (T6); "siren from the forced door" with no forced door. Cause: engine rule plus authored text. Fix: author what Rebecca does on seeing the twin; single-source case and twin holder facts.
4. **2B bridge wrong.** "slip out of the archive with the case under her arm" though the player never took the case; "Help Brandon open the steel case" does nothing; cart "nowhere to be found" at T3, back at T8. Fix: fallback exit narrates Brandon taking the case, or gate the line on the case being taken.
5. **3B badge ownership and "do you mean" loop.** Badge clipped to Kristin's jacket in the opening, "belongs to the county pump tech" at T9; "Do you mean the county badge or the brass plate?" twice when the command named both. Fix: ownership changes when taken; no clarification when the command names both nouns.
6. **Narrated things missing from the world:** 2B cart, 2C folded ticket, 3C evidence package ("ready to send" then "can't be found"). Fix: declare each with the exact name the text uses as an alias.
7. **3C broadcast not credited.** Narrator invents "Michelle's memory card", broadcast runs but nothing is credited; Kristin holds "the stolen radio" Michelle held; ending says Brandon "last seen at the relay" twice. Also explains the 14 stuck marks. Fix: link "broadcast/transmit through the controls or relay" to the broadcast fact.
8. **3A reunion deflated.** Michelle talks with Kristin T1 to T7, yet T8 says she is "waiting for Kristin to cross the floor" and T12 has the reunion; she holds out "the photograph" Kristin showed her at T6; she says "I'm not sure" who the organizer is. Fix: keep her out of speaking range until the reunion beat, or move the reunion to T1.
9. **2A ends in 2 turns.** Supervisor's question gives the answer away; T2 bridge keeps old-design console lines ("The limited console can report faults and cycle noncritical systems... the corridors run on to the inspection console"). Fix: add a supervisor test beat or doubt before sign-in; cut the console lines.

## Small-model wording noise (player would shrug off)
"Steel data case" capitalised; 2B T4 repeats the radio message; 3B T7 and T8 repeat "tries to pull out the brass plate"; 3C T12 repeats "progress bar"; 2C T3 "Brandon eyes her warily".

## Artefacts of the cold start
2B "pump tech badge missing" and 2C Rebecca's technician line contradict the 2A talk path only because each scene starts from the saved badge-path state (still check both lines are gated on the badge path); 3A opening's notched metal has no lead-in; 3B case fixation is partly the LLM player; harness repeats "turn 3" and counts rejected turns.

## Good (keep)
2B T2 options paragraph (clerk's radio, crooked-wheel cart, Brandon's eyes on it); 2C T2 decision prose ("If she hands it over... If she refuses... She has seconds."); 3A "two blocks stay shut... does not look at Kristin while she counts them"; Brandon's checkpoint-reader hint in 3A.

## Harness note
`frontend/e2e/canon-journey.js` still used the removed variable `$author_record` (2B line); replaced with "Let the theorist scrape his name off the plate." so Playwright loads. Staging turn cap was left alone (auto mode blocks railway writes).

## Fix order
1 and 2 now (owner yes, 2026-12-21); then 3, 7, 4, 5, 6, 8, 9. Each test-first, one change per Ringer task, then re-run the seeded scene to see the fix play.
