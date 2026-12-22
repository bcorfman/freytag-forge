# Staging proof run, 2026-12-22 (staging SHA 2ceaa4cd, PRs 995 to 1001 merged)

Seeded blind-player runs, one replicate per scene, plus a 3A smoke. Scripts: `scripts/ringer/middle-playthrough/run_scene_2.sh`. Raw reports: `/home/bcorfman/dev/ringer-work/middle-playthrough-2/`.
Estimate before: about $0.90 (smoke 13 turns about $0.10; full about 70 turns), cap 200 turns (about $2.40). Actual: 82 billed turns (13 smoke plus 69 across six scenes), about $0.65 to $0.90 estimated (the Worker returns no billing). Total wall time about 15 minutes.

| Scene | Turns | Left scene | Stuck turns |
| --- | --- | --- | --- |
| 3A smoke | 13 | turn 13 | 5 |
| 2A | 2 | turn 2 | 0 |
| 2B | 9 | turn 9 | 2 |
| 2C | 7 | turn 7 | 2 |
| 3A | 13 | turn 13 | 7 |
| 3B | 11 | turn 11 | 3 |
| 3C | 14 | ending, turn 14 | 10 |

Findings against the 2026-12-21 defects:
- 3B dead end: gone (exits turn 11). 3A authorization: runner delivers it at turn 10 and the player uses it. 3C: opening cue worked (player used the national controls on turn 2; broadcast credited turn 2, next beat turn 9, ending turn 14). 3A reunion plays at turn 2. 2C swap and hand-over read consistently.
- Opus read truncated replies and called 3C "not fixed"; the delivery log (SL-3C-A turn 2, SL-3C-B turn 9, SL-3C-C turn 14) shows it was credited.
- New finding, fixed in this PR: Michelle's 3A line said they "had him in the treatment wing tonight", so the player spent turns 3 to 10 searching a place the engine cannot enter. The line now says the official is sealed in and a runner is at his door.
- Not fixed, owner decisions or follow-ups: 3C turns 3 to 8 have no new cue between the broadcast and the pumps at turn 9 (the owner-decision "move the 3C nudge turn"); 3B "Rebecca's door" is sometimes denied then shown; 3A the narrator sometimes places Charles in the treatment chair; 3B and 2B exits fired on turns the player tried something that failed.
