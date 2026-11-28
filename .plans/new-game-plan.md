**The README points to a simpler architecture: let the model propose what happens, let the engine approve the consequences, then narrate the approved result.**

I would stop expanding the current word-matching system—including the narrow reference interpreter I just proposed. It addresses a symptom while leaving several components interpreting the same action independently.

The README’s strongest sentence is:

> “The narrator writes the outcome of whatever you try. The world model is the referee.”

That should become the actual turn contract.

**Why the current approach keeps producing repair loops**

Today, different mechanisms infer references, match reveal evidence, select prompt material, interpret movement, generate prose and capture changes. Their answers can disagree.

We just demonstrated that disagreement: the engine selects the phone reveal while the narrator receives “meaning the back door.” Both components can pass their individual tests.

Adding another semantic check creates another interpretation to reconcile. A larger stopword list cannot fix this boundary.

**Replace that with one proposed outcome**

```text
Player’s words + current scene facts
                 ↓
       Model proposes an outcome
                 ↓
   Engine validates a candidate transaction
                 ↓
       Model narrates the approved result
                 ↓
      Publish prose and state atomically
```

This uses two model stages with distinct responsibilities. The second stage does not reinterpret the player’s intention or propose additional world changes.

The first stage receives:

- The original command.
- A compact view of visible surroundings, present characters and current custody.
- Relevant established knowledge.
- Available story opportunities and their earning conditions.
- A small amount of explicit conversational context for references.

It returns a structured proposal identifying the things involved, proposed consequences, attempted story opportunities and any genuine ambiguity.

**There is no player-action enum.** The model can interpret “Wedge my coat under the door,” “Distract the officer with a ridiculous story,” or an action the author never anticipated.

The engine needs a vocabulary of consequences: moving an object, changing a declared state, addressing someone, introducing an allowed incidental object, advancing time or requesting a reveal. Those are world operations, not a parser’s verb list.

The distinction matters: authors describe their world and its constraints; they do not enumerate every way someone might act upon it.

**Give each decision one owner**

| Decision | Owner |
|---|---|
| What the player means and what their attempt could accomplish | Model’s outcome proposal |
| Whether objects exist, are reachable, movable or hidden | Worldkeeper |
| Whether a proposed consequence threatens a future dependency | Engine |
| Whether a story opportunity is currently eligible | Engine |
| Whether the player’s attempt satisfies a natural-language earning condition | Model judgment, subject to engine prerequisites |
| Which exact secret and effects an approved reveal delivers | Story package |
| Clock, pacing, transitions and persistence | Engine |
| How the accepted outcome reads | Narrator |

The engine cannot prove every natural-language judgment. Calling a model’s answer “typed” does not make it correct. Its value is that there is **one inspectable judgment**, with bounded consequences, rather than several hidden guesses.

**Reveals should be opportunities, not passwords made of words**

An author should express:

> Searching beneath the drawer can uncover the attached card.

The package also specifies the hard prerequisites, the exact delivery and the effects. The interpretation model proposes that an attempted action satisfies that condition. The engine checks reach, concealment rules, eligibility and prior consumption before granting anything.

“Run my fingers along the underside” should not require another alias patch. “Search the kitchen for the missing bag” should not recover the card merely because some word overlaps.

The interpreter need not receive the secret itself. It can receive the earning condition and an opaque opportunity handle. The exact secret goes to the presentation stage only after approval.

This replaces the present exact-action-evidence contract. It is an intentional architectural change, not a small adjustment to the existing matcher.

**Reference handling becomes part of understanding the action**

Do not first decide that a word means “drawer,” append it to the command, and ask another model to interpret the rewritten command.

Keep the command intact. Let the proposal identify its targets in context.

For genuine conversational references, retain a small structured record of what the player was just shown—for example, that the described gap belongs to the drawer. This is presentation context, not another mutable world model. It must not override current facts or explicit targets.

“Inspect my laptop” continues to mean the laptop even if the last sentence mentioned the drawer.

I would also replace command-only context filtering with a compact scene view that includes held objects. That deliberately revisits the earlier decision to omit unmentioned inventory. The README promises continuity; the narrator needs enough current state to honor it. This does not mean sending the whole world or transcript.

**The phone and drawer problems become straightforward**

After the phone pickup, custody is an engine fact.

On the bag search:

1. The interpreter sees the held phone and the missing bag.
2. It proposes the search outcome.
3. The engine validates it and schedules the eligible drawer cue.
4. The narrator receives the accepted search result and the designated authored cue slot.
5. The engine inserts the exact cue once.

The narrator is no longer simultaneously deciding whether the phone exists, whether a clue was earned and whether to repeat that clue.

Scheduling a delivery once does not mathematically prevent a model from paraphrasing it elsewhere. But it removes the competing sources that currently invite duplication.

**Keep what already works; replace the coordination layer**

Keep facts, Worldkeeper, package loading, authored deliveries, pacing, game-break decisions and atomic save/restore.

Retire—within the replacement path—the recent-word-overlap bridge, command rewriting, lexical reveal selection and post-narration inference of what changed. Do not run the old and new systems together as competing authorities.

The existing implementation plan already describes an outcome-first prototype in section 8. That is useful precedent, but its success remains unproven. I am recommending a tightly bounded experiment, not announcing that the redesign will work.

**Prevent another expensive development loop**

The next deliverable should be a small executable comparison, not a migration plan spanning every scene.

1. **Write one page defining the proposal and transaction boundary.** Include ordinary success, impossible attempts, ambiguity and game-break behavior. No new story schema unless the prototype demonstrates it is necessary.
2. **Build one isolated path:** the existing drawer-to-phone-to-truck sequence, plus a tiny second-genre fixture. Reuse the current engine state and package effects.
3. **Freeze independent acceptance cases before implementation.** Include unusual valid actions, explicit-target conflicts, near-miss reveals, hidden objects, custody changes and interruptions.
4. **Set a hard implementation and evaluation budget before starting.** One prototype, one measured evaluation, and at most one bounded correction round. Do not quietly replenish the budget or rewrite failing expectations.
5. **Adopt only if it improves ordinary play without increasing false reveals, invented consequences, clarification burden or unacceptable latency.** Otherwise stop the experiment and report the result.

Track total requests, latency, implementation effort and how many special-case rules were required—not just test passes. A design that succeeds only after adding action-specific exceptions has failed this experiment.

No full-suite runs inside repeated worker/check cycles. Use focused contract tests during construction and one broader gate once the candidate is stable.

Finally, **freeform generated prose cannot honestly promise zero semantic mistakes**. Engine state can obey strict invariants; arbitrary prose cannot receive the same guarantee from JSON validation. Preserve existing safety protections during evaluation, and distinguish state correctness from narration fidelity.

The direction I recommend is therefore: **one interpretation, one validated outcome, one rendering—and a fixed-cost experiment with a real stopping point.** That follows the README much more closely than continuing to teach the engine what individual words might mean.