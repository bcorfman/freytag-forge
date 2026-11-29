# Invention and protected discoveries

Part of [the new game plan](../new-game-plan.md).

### Make invention a transaction, not an afterthought

`World.create` already supports things, characters, groups and areas, validates parents/kinds/owners and allocates stable IDs. Reuse it. The missing work is the approval contract, richer persistent commitments and consistent projection—not a second world database.

A proposed new element includes its scoped name, kind, initial parent or holder, public description and any allowed initial properties. New-person proposals also include a bounded role and motivation. Engine-generated IDs bind later references. Temporary references may connect additions within one proposal; allocate and resolve them on a clone, reject collisions/cycles, and commit the batch atomically. Do not persist temporary references.

All mutable additions and narrative commitments live in the fact store. Textual descriptions and promises may be stored as facts for recall, but code must not interpret free text as a new mechanic. Mechanical affordances come from validated kinds and declared properties. Runtime inventions never rewrite authored source files.

Any new concrete thing, named person, usable location or lasting relationship in the draft must have a corresponding addition or existing identity. Atmosphere can stay prose. A model may omit a consequential invention from its structured output; that cannot be caught by schema validation alone. Review this alignment semantically and measure misses. Never promote whatever nouns a regex finds in narration.

Each addition also carries a `role`: scenery, a lead, or an obstacle. A lead or obstacle must point to the goal, an offered opportunity or an existing thing or person; otherwise the engine downgrades it to scenery rather than rejecting it. An invention never adds a requirement to an authored opportunity, exit or transition. Leads, obstacles and accepted promises are open threads that the engine closes when pursued without result (section 5).

New characters do not automatically know protected secrets. A generated object does not satisfy an authored dependency because its name resembles the required object. New areas need legal containment and explicit allowed connections; proximity in prose does not create traversal. Existing fixedness, concealment and unique identities remain authoritative.

### Preserve mysteries without making prose a password

The engine deterministically controls whether an opportunity is available, what protected text it delivers, its effects and whether it has already been consumed. The model judges whether the attempted interaction warrants that available opportunity. Those are separate claims.

The screens show that the second claim is unreliable in this draft. A short explanation or a second model vote is not proof. Request a semantic review for protected-reveal proposals, with the raw command, available condition and proposed effect; do not ask another model to rematch every command against the story. Review is a bounded risk check, not a new source of state.

A wrong-but-eligible reveal can still get through both models. Either the measured error rate is acceptable under a revised product promise, or this design fails. If zero semantic false reveals is non-negotiable, critical acquisitions need an explicit player confirmation or deterministic interaction mechanism; arbitrary free text alone cannot promise that guarantee. Do not quietly introduce confirmation for every clue.

A denied discovery is not a blank wall. Its draft is repaired anyway, and the repair answers the attempt without the discovery and shows one thing the player notices about a visible thing that opportunity needs. The engine picks that thing; the hint never carries secret text and is spaced out (section 5).

The narrator never sees unavailable secret text. The engine inserts exact approved deliveries once. Review the **composed response**, since a model can paraphrase the same discovery before the insertion. No regex repetition gate.
