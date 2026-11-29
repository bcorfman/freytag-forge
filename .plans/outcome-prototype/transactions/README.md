# Transaction examples

Worked examples of [the contract](../contract.md), written before any code. They are the test data
for the [test-first ladder](../tdd.md). **No engine exists, and the scorer's first slice has scored only fake
records for six cases.** On
2026-11-28 an offline script checked only this: each compound line splits as `pieces` says with the
unchanged splitter ([script](../reconciliation-checks/check_examples.py)), each name in the Continuity Initiative drafts exists at entry or is introduced by
an example, and each cited screen reply is on disk.

| File | Content |
|---|---|
| `cases.json` | whole-line examples: setup, typed line, fake replies in call order, expected result |
| `scorer-bad-examples.json` | spoiled results the full-path scorer must fail, each for the stated reason |
| `captured-rejects.json` | recorded screen replies in the old format; refused, with no clue kept |

These commands are examples. They are **not** to be copied into any prompt. They were not compared
with the held-out file, which was not opened; the evaluation's setup check must confirm, without
showing the held-out text, that none of them matches a held-out command.

**Changed 2026-11-28 (owner approved):** T01 also expects `unmoved(Kristin)`. B04 takes its terms from
T01, and without this one it could not catch a result that moves Kristin.

The tests use copies in `tests/fixtures/draft_turn/` of `cases.json` and `scorer-bad-examples.json`, identical
on 2026-11-28. If an example changes, update its copy with it.

## A case

| Key | Meaning |
|---|---|
| `covers` | rungs in the ladder |
| `setup` | a setup from [evaluation.md](../evaluation.md#setups), `after:<case>`, or a named test condition |
| `line`, `pieces` | what is typed, and what the splitter returns |
| `calls` | fake replies in call order. `draft` and `review` carry `reply`, or `raw` when unusable; `error` is a transport failure |
| `player` | the choice made at a warning |
| `then` | steps taken afterwards, such as save and load |
| `expect.stops` | per piece that ran: null, or `clarification`, `fixed`, `warning`, `piece_failure`, `infrastructure`, `composed_rejected` |
| `expect.terms` | the evaluation's terms plus the ones below |

`o:<reveal id>` stands for whatever opaque handle the engine offered for that reveal. `o99` was never
offered. Review `fact` handles such as `f1` stand for a supplied fact.

## Added terms

| Term | Holds when |
|---|---|
| `created`, `role`, `description`, `commitment`, `downgraded` | the accepted entity or fact is stored as stated |
| `same_id`, `after_save_load` | identity and state are unchanged on a later line, and after save and load |
| `repair(reason)`, `no_repair`, `repair_dropped`, `flattened` | the record says so |
| `fallback`, `counted_failure` | the fallback line is published and the line counts as failed |
| `nothing_changed`, `nothing_published`, `restored(piece or line)` | state equals that checkpoint, every field |
| `published_once`, `delivered_once`, `not_published(text)` | publication happens once; delivery text appears once; the words never reach the player |
| `review_required(why)`, `no_review` | the engine's own decision |
| `repair_message_omits(what)` | the repair request names no hidden thing or secret text |

## The full-path scorer

Inputs: the case, the engine's per-piece records ([contract](../contract.md#the-record)), the state
before and after, the published text, and the call log.

It passes a case only if **all** of these hold: every piece's stop; counted turns; every model call,
including unusable replies and retries; each state term against facts, not against the reply; the
actor of each accepted change; reveals both eligible and granted by a committed transaction; clock,
warnings and custody in order across pieces; and the publication terms against the final composed
text. A correct target or opportunity inside a rejected transaction fails.

It reports each failed term. It never repairs a reply, and never feeds an expected result to a later
piece. It reads no command or prose for action words. Build it test-first: it must fail every row of
`scorer-bad-examples.json` for the stated reason before it is trusted to pass anything.

Prose quality is not scored here. See [fun.md §10](../fun.md) and the evaluation's reading rules.

## Not covered yet

- A completed detour (rung E10): its reply fields are not defined.
- Protection of written facts, such as that a person is alive: not in this trial. The protected list
  of people and things is T29, T30 and T31 (harm the draft adds on its own is repaired, not warned).
- Pacing, thread-closing and near-miss spacing across many turns: these are counter tests on fake
  records, in the ladder.
- The second genre has one case, against a lighthouse copy that is not built.
