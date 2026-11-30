# TB: beats that belong to a place, rounds 49a to 49c

Part of [the new game plan](../new-game-plan.md). 2026-11-30, branch `draft-turn-request`, not pushed.
[Rulings](../outcome-prototype/contract.md#beat-place-rulings-tb). No model call. **No story data
uses it yet**, so today's game behaves as before.

| Round | Work | Result | Codex tokens |
|---|---|---|---|
| 49a (TB-a) | Story format: `where` on a beat, `elsewhere` on its lines, load rules, written back by the story tool | passed, attempt 1 | 95k |
| 49b (TB-b) | Both game paths: the whole beat waits, or shows its other line, judged after the move | passed, attempt 2 (attempt 1 missed that a sub-area counts) | 139k |
| 49c | A placed beat picked its line before its own effects, unlike other beats; two missing test timing entries | passed, attempt 1 | 51k |

**Tokens:** 285k against 80 to 150k (1.9 times the top; under the twice-the-top report line).
**Used about 5.46 million of 7.5; about 2.04 million left.** Left at estimates: TB-s, E5, E9, E10b and
TR2, about 0.39 to 0.69 million, or about 1.2 million at this overrun.

Final run, nightly tests included: 6170 passed, 34 skipped, 4 expected failures; ruff clean.
Worldkeeper 302 (unchanged by TB). The entry-snapshot check prints the same lines as on `main`.

## For TB-s (1A data)

- 1A's place-bound beats get `where`. Pressure beats also get `elsewhere` lines, which are story
  wording and go through the usual story-writing route.
- Write each beat's `elsewhere` lines **first** and its `where` **last** (the story tool re-checks the
  whole package after each edit).
- A beat with `where` must be all verbatim; `home_search_narrows_1a` is not.
- `entry_seed.py`, `personas.py` and `factory/checks/carry_matrix.py` run pacing without the pass that
  shows text, so a placed beat **never fires in them**. Check what they need before adding data.
- No beat in the story ends a scene.
- **Before any `elsewhere` line is written:** `tests/test_complication_text_safety.py` checks only each
  line's `text`, and beat text is trusted at run time. Extend it, and every story-gap and leak check that
  reads beat text, to `elsewhere`.
- `pacing_replay.replay_pacing` runs the text pass on the world before the move, so it can mispredict a
  placed beat's `delivers`. No 1A beat has `delivers`; do not tag one that does until replay handles it.
- Today's game saves the narrated move before the pass that fires beats (`engine.py`: `after_commit`
  comes before both text passes; read in code). TB's today's-game cases moved Kristin inside a fake
  provider. Add one case through `CloudflareTurnProvider` where the reply walks her out of `where`.
- Before tagging a beat, trace its effects to transitions, reveals and other beats' `when`; run the
  story-gap check and the carry matrix on a tagged temp copy (the nightly matrix never fires a placed
  beat); finish with `entry_snapshots write`.

## Found on the way

`inspector_badges` is `fixed: true` in the story catalog, though Kristin carries the badges. If that
is a mistake, both games refuse giving them to someone. Not changed; ask the owner.
