# The bridge: one validated turn

Part of [the new game plan](../new-game-plan.md).

## 3. The bridge: propose fiction, validate commitments, publish one turn

Use the existing single-reply capture precedent, but remove competing mutation authorities from the experimental path. The model proposes **a complete draft turn**: what the player attempted, the resulting fiction, newly introduced elements, durable changes and any requested story delivery. Draft prose is private until the engine accepts the whole result.

```text
Command + current facts + scene outline + permitted opportunities
  + fun inputs: goal, pressure or closing cue, open threads, one remembered detail (section 5)
                             |
                  LLM drafts a creative turn
              (prose + proposed durable consequences)
                             |
                  Engine builds candidate state
             World checks + story/dependency checks
                             |
            Bounded semantic review where required
                             |
              Accept / repair once / warn / decline
                             |
                 Publish state and prose together
```

This deliberately replaces the draft's mandatory interpreter-then-renderer sequence. Interpretation and creative narration can occur in one model call, as current capture already does. We do not need a second interpretation of the same command to discover what changed. An additional render is needed only when the accepted result differs from the draft; otherwise validate and publish the original draft.

The engine owns the splitter, command order, turns, clocks, available scene material, names, IDs, inventory, placement, declared state, dependency checks and saves. It does not infer these from prose. Model output is untrusted input to that boundary.

For compound input, retain the unchanged splitter. Each piece uses the **actual candidate facts** resulting from earlier pieces. Keep draft fragments private and assemble one response per typed line. Never inject expected results. Internal piece acceptance is not external publication. Define earlier-piece retention on clarification, refusal and game-break exactly once in the transaction tests; preserve the accepted contract's earlier-success behavior and whole-line rollback on exhausted narration failure.

### Separate transient action from durable state

An observation or conversation can succeed without moving anything or setting an axis. The turn record can say what happened; it does not need to add an `examined` state to an object. An NPC's accepted promise can be a persistent narrative commitment without becoming a physical state axis.

Mechanical changes use a small vocabulary of World operations, **not a list of player actions**. Names resolve to existing scoped entities; ambiguous names do not become new entities. Placement uses parent/holder and an explicit under flag where required. World derives in/on from kind, as it already does. Do not ask the model to invent spatial relation enums. State changes select declared values; additions do not create arbitrary new mechanics for existing things.

Keep the attempted effect separate from its accepted result. The engine can validate an attempted relocation against fixedness and produce today's free fixed refusal. A model's unsupported “impossible” label is not a substitute for that check. Reliable recognition of the attempted effect remains a measured semantic requirement.
