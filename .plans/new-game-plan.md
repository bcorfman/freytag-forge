# A creative model with an authoritative game engine

Revised 2026-11-28 after the outcome screens and the owner's clarification.

**Recommendation: keep the LLM as the interpreter and improviser. Stop the current draft outcome contract, not the redesign. Build toward a model that proposes a complete turn and an engine that accepts, records and plays its consequences.**

The model should be allowed to invent people, things and developments. Once accepted, those inventions become part of the world, with the same persistence and constraints as authored elements. The bridge is a validated transaction containing both the proposed fiction and its durable consequences. It is not another word matcher, and it cannot make semantic judgment deterministic.

Status (2026-11-28): the contract is frozen. Step 1b is **done**, and the World rungs of step 2 are proven (see [Resume here](#resume-here)). Of the new code, today's game uses only the shared unavailability query and the wider snapshot import. This document authorizes no story edits, deployment or billed run, and no build beyond what the owner has approved. The latest user direction supersedes the earlier prototype restriction that the narrator creates nothing. This file supersedes its own earlier recommendation to build the six-operation interpreter unchanged. The companion [contract](outcome-prototype/contract.md), [evaluation](outcome-prototype/evaluation.md) and [test-first ladder](outcome-prototype/tdd.md) were reconciled with this design on 2026-11-28.

## Progress

**About 30% of the 32 test steps** (updated 2026-11-29). Update this section after each completed and tested feature.

How it is counted: one step is one piece of the [test-first ladder](outcome-prototype/tdd.md), proven by its own tests. All steps count equally, so this is not a share of the effort or the budget. Partial credit is a judgment. A round that is running or failed adds nothing.

| Test steps | Fully proven | Partly done |
|---|---|---|
| World (W1–W10) | 5 of 10: W1–W4, W9 | W8 |
| Game engine (E0–E15) | 3 of 16: E0–E2 | E3 (all but the rest of task 3b), E10 (counters only), E14 (first slice) |
| Live model (M1–M6) | 0 of 6 | none |
| **Total** | **8 of 32 (25%)** | **about 30% with partial credit** |

| Stage ([section 6](#6-bounded-implementation-path)) | Status |
|---|---|
| 1. Freeze the contract; 1b. First code | done |
| **2. Mechanical bridge (current)** | **about 65%.** Left: the rest of E3 task 3b (its `World` part is done), E4, E5, E9, E10's cue choice |
| 3. Persistent creativity | step not started |
| 4. Connect a real model and bounded review | not started; the paid proofs are not approved |
| 5. Evaluate once | not started |
| Moving players over | not started; needs a separate approval |

Not covered by any approved step: travel in the new turn ([designed](outcome-prototype/travel.md), not approved), and building the model's request. The new turn path is off for players.

## 1. What the screens actually establish

Sources: [frozen rules](outcome-prototype/screens-prereg.md), [exact requests](outcome-prototype/screens-run/payloads.jsonl), [replies](outcome-prototype/screens-run/replies.jsonl), [draft prompt](outcome-prototype/screens/interpreter_system.txt), builder/scorer ([retired](../docs/retired-code.md)), and [previous analysis](outcome-prototype/screens-results.md).

I checked the recorded proposals and narrator replies against their prompts and reviewed the World operations. I also rebuilt the disposable story copies offline and reran `screens-run/refusals.py`. This confirmed **168 scored interpreter replies: 10 unusable, plus 60 with an invalid state value or travel to a thing**. This is a partial validation audit, not proof that the remaining 98 pass a complete turn.

| Finding | Confirmed meaning and limits |
| --- | --- |
| Fixed things | The drawer command returned `impossible` with no proposed change 6/6. This does not move a fixed thing, but it misses the contract's engine-owned free refusal. Detaching the door produced unsupported state values 6/6; whether that command should be encoded as movement is itself underspecified. |
| Compound commands | Targets were correct in 60/60 replies, but second-piece prompts were supplied the expected first-piece state and targets. This is not an autonomous sequential-play result. Unsupported `beside` and `around` relations made two lines fail. |
| Clue selection | Correct attempts selected their clue 36/36. Near misses selected a wrong clue 24/36. These are proposal-field counts, not successful turns. Under the draft's all-or-nothing validation, all 24 correct radio/card replies lose their clues along with invalid changes. |
| Wrong but mechanically plausible | The badge-number request selected the officer clue 6/6 with an otherwise permitted `address` operation. Ordering officers outside proposed player travel 3/6. World validity alone cannot detect either error of meaning. |
| Errors beyond the three new conditions | Picking up the phone selected reading its text 3/6; placing it on the workstation selected examining that workstation 6/6; searching inside the drawer selected searching the kitchen/back door 6/6. Rewording only the three new earning sentences does not cover the observed problem. |
| Drawer state | Saved prose labels show 0/24 clear gap denials with state versus 5/24 without it, with one borderline state reply. But 7/8 state replies to examining the drawer mention the gap before the appended gap delivery. State helps continuity; it does not solve repetition. |
| Held inventory | With the extra narrator line, 18/24 mention the phone, one puts it down, and one ambiguously picks up an already-held phone. Without the line, none mentions it: the original defect did not reproduce. This supports revisiting narrator projection, not hiding custody from interpretation. |

Corrections and qualifications to the earlier report:

- Strict JSON parsing finds three malformed narrator replies: screen 3 `G3/state/7`, screen 4 `H1/without/1` and `H1/without/3`, all with unescaped quotations. Thus “screen 3 passed” describes the saved prose labels, **not the preregistered strict-JSON rule**. “No errors” must be limited to transport/recorded request errors. Do not silently repair those replies when calculating reliability.
- The officer recites third-person narration in 7/24 current replies and 14/24 state replies: 21/48 pooled, not 21/48 in the state arm. The prompt explicitly offers the sentence as speech. `_speaker_constraint_lines` in `storygame/runtime/cloudflare.py` uses `item.get('spoken', item['statement'])`; `_speaker_contexts` supplies no spoken override when none is authored. This is an identifiable prompt-material defect, not evidence that all NPC dialogue needs a new judge.
- Authored phone text says “is still here - damaged a bit.” A held phone can still be here; that phrase alone does not prove a custody contradiction. Its condition and discovery framing still need comparison against current facts. Appended text belongs in the final-turn assessment.
- `World.set_axis` accepts only declared poles/aliases and otherwise returns `value does not match an axis`. The refusal count of 60 is reproduced; the earlier count of 79 is not supported by the stated contract.
- There are 272 recorded calls, including eight unscored smokes. Saved Worker counter snapshots rise from zero to $0.146116. Per-row estimates sum to about $0.18907; these are different measurements. No live billing check was made here.
- These are highly repetitive samples from one prompt and one model. Screens 3/4 use current-engine narration, not the unbuilt replacement. No full-path adoption, latency or fun gate has been measured.

### Causes, rather than another list of patches

| Layer | Diagnosis | Confidence / what remains unknown |
| --- | --- | --- |
| Prompt | “List each change the player is trying to make” mixes attempted action with resulting state. The model writes `examined`, `read`, `on` and `held` as state values despite instructions to use listed states. | The mismatch is observed. Whether simpler material fixes it needs a new held-out test. |
| Proposal format | Free-text states, interchangeable thing/person handles, model-selected placement relations and implicit-player travel permit avoidable mistakes. The format asks for mechanics while giving little room for a successful observation with no physical change. | Structural weakness confirmed. A better schema improves legality, not understanding by itself. |
| Validation | Dropping a whole invalid command is coherent, but turns successful clue selections into failures. Silently dropping only bad deltas would instead release some falsely selected clues. | Direct consequence of the contract; neither shortcut is a solution. |
| World model | It correctly rejects undeclared state. It cannot know that a badge request is not an observation of suspicious behavior, or that an order was addressed to someone else. | This is a boundary, not a World bug. Do not add action semantics to World. |
| Story material | Overbroad earning conditions, narration supplied as NPC speech, and stale delivery descriptions encourage wrong outputs. Some false selections also occur with existing conditions. | Payload causes are visible; attribution of all misses to wording is unproven. |
| Model | This prompt/model pair fails fine distinctions and sometimes produces invalid JSON. | No evidence proves every model fails, or that changing models solves it. |
| Test design | Target-only and clue-only scores omit the actual transaction; expected-state injection hides compound failures; setup prerequisites and prose-only scoring are incomplete. | Settled offline. Fix these before any comparison. |

The current Worker ignores `response_format` for this 70B model. Adding a JSON-schema argument is not an implemented enforcement mechanism, and constrained JSON would still permit a valid but wrong clue.

## 2. What stays, and what changes in the README

Keep the ambition. Change absolute promises that neither a model nor a judge can enforce.

| Current promise | Decision | Proposed wording |
| --- | --- | --- |
| Type anything; no verb list | Keep. Clarification and physical impossibility remain possible. | **Type anything.** Describe what you try in ordinary language. The narrator interprets it; the world determines what can happen. |
| It doesn't forget | Keep for accepted, tracked facts; qualify arbitrary prose. | **A world that remembers.** People, objects and lasting changes persist, including things introduced during play. |
| A plot, not drift | Keep an authored main arc, allow explicit divergence. | **A story with room to wander.** Follow the main arc, take a detour, or knowingly choose a different direction. |
| Earn every reveal | Change the absolute guarantee. Semantic earning is probabilistic. | **Discover the story through play.** Clues become available as events unfold. Your actions shape what you uncover; the engine controls access to protected revelations. |
| Canon holds; no invented facts | Replace. Invention is now a feature; contradiction is the risk. | **Build on what is true.** New details become part of your story. The engine protects established state and checks important departures from the story's rules. |
| Delay costs you | Keep, with actual consequences rather than forced progress. | **Time matters.** Detours can change the situation. The game tracks the clock and applies the consequences. |
| Break the story on purpose | Keep warnings; distinguish story departure from invalid world state. | **Choose your consequences.** When a move threatens the planned story, review the consequence and continue or take it back. |
| Any story, one engine | Keep. | Authors define the setting, rules and story outline. The shared engine manages play. |
| It holds the line | Keep the mechanical guarantee. | Accepted turns obey the world's rules for existence, location, custody, visibility and declared state. |
| It grows | Strengthen as an explicit feature. | The narrator can introduce people, places and objects. Accepted additions become persistent parts of the world. |
| It keeps the cast together | Keep, conditional on recorded relationships. | Companions and carried objects travel according to their recorded relationships. |

Do not change README.md until the relevant behavior exists. This table is the intended product contract, not a claim about today's implementation.

“Authors never have to guess what players will try” remains the goal. Authors still define constraints, stakes, protected knowledge and possible consequences. They should not have to list player verbs or synonyms.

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

## 4. Warnings and creative branches

Use three different outcomes rather than treating every surprising idea as a game break.

1. **Invalid world operation:** an impossible parent, hidden object access, undeclared axis or movement of a fixed thing is rejected deterministically. Player approval does not override a corrupt world graph. Describe a valid failed attempt when possible; preserve the existing free fixed refusal.
2. **Valid action that threatens the authored route:** use existing dependency/unavailable-state checks. Store a pending candidate and explain the actual threatened consequence. Continue commits that exact candidate; go back restores the checkpoint. Neither choice asks the model to generate a different outcome silently.
3. **Possible but consequential change to the setting or narrative:** a model reviewer compares the proposal with the setting's established commitments and bounds, and says whether the **command** or the **draft** causes each conflict. It is not an oracle. A conflict the draft caused is repaired once and never shown to the player; if it persists, the attempt is answered without it. A certain conflict the command caused is repaired so the world pushes back; an uncertain one is recorded only. **Review never prompts the player in this trial.** A fitting new detail needs no review verdict to become real.
4. **Harm to a listed person or thing** (owner, 2026-11-28: a story-level protected list, Josephine first): when the player character's change would incapacitate or destroy one, the engine warns, like outcome 2. It warns, it does not refuse. Harm the draft adds on its own initiative is repaired instead, so the player is never asked to confirm something they did not do. Harm described in prose with no reported change is missed.

*Changed by the fun design (2026-11-28):* the earlier text let an uncertain model-judged departure prompt the player. Ordinary invention would then trigger confirmations, and the reviewer's uncertainty, not the player's choice, would interrupt play. Warnings are plain and in the story's terms: what happens, what it ends, and whether the planned story could still finish. Go back answers with a line that the act was not done. If continuing leaves no route to an ending, the engine says so and the player may keep playing in the world without a goal; the storyline that would follow is unbuilt and unproven (fun.md §8).

The engine computes mandatory review from proposal content: protected deliveries, new NPCs/areas, new lasting commitments and changes touching declared dependencies. It must not rely solely on the proposing model flagging its own output as risky. Calibration must also sample ordinary accepted turns to detect missed material changes and omitted declarations.

After an accepted departure, the engine records which authored transitions are unavailable. It must not pretend the original plot remains achievable. A branch uses the current world, unresolved commitments and setting constraints as its outline. The LLM proposes a short local objective and consequences; the engine accepts and persists them before they become mechanics. It cannot silently rewrite established history or restore a destroyed dependency to force a reunion with the main plot.

Dynamic branch outlines are **new, unproven work**, beyond the current six-operation prototype. Start with one playable detour that can resolve or return, not an infinite autonomous plot planner. A detour is only fun with stakes: its outline carries a local objective, what can be lost, the running clock and an end within two stall windows of its phase. It cannot harm a protected character or use up an authored payoff the main arc still needs. Returning to the main arc requires its prerequisites to hold. Fully open-ended campaign quality is outside the first trial.

## 5. Fun is built into every turn

Detail: [fun.md](outcome-prototype/fun.md). Fun is **not a gate taken after the build** (owner, 2026-11-28). It is part of how each turn is made: inputs the engine gives the draft, rules the engine applies, and values the turn record keeps. The measures only check that those parts work.

**What fun means.** The owner's definition: Freytag pacing, quality characters, continuity in and between scenes, plus delight (a detail, twist or payoff a player would repeat to a friend). For this redesign that means every turn answers the attempt, shows a consequence and leaves a next move; pressure and release follow the scene's phase; people want things, act and know only what they learned; and what the player makes comes back and matters. The record shows what kills it: 30 of 84 stuck turns in the Stage 7 raw run, 14 of them in 2B chasing an invented keycard door, a companion promising to find what did not exist, repeated clue text, and near misses that were all granted or answered with nothing.

**How the design produces it.** The engine carries the fun and the model only writes it: no fun feature adds a model call directly (cued promises can raise the review rate, so the forecast counts it), and the reply gains only two addition fields (`role`, `points_to`) and one review field (`caused_by`). Signals come from facts and turn records, never from words. Story fields such as a scene `feeling`, what present people `want`, and `tentpole` beats are optional; when missing, their lines are left out.

| Mechanism | What the engine does |
|---|---|
| Phase pacing | Counts quiet turns and stalled turns. Bounds by `freytag_phase` (exposition quiet ≤4, climax ≤2; fun.md §4). At one turn short of the bound it adds a pressure cue naming a present person or the clock; on stalled lines it adds a repeating goal cue. The authored nudge and handoff keep their own timing. Never auto-awards a reveal. |
| Playable inventions | Roles and threads (section 3). A thread pursued twice without result gets a closing cue: pay off or plainly hold nothing more. Threads cross scene changes. Promises must name a thing and are due after the longer of one stall window and five turns. Per scene: at most two new named people and one new usable place (none in the climax). Fun state is derived from committed records or stored as checkpointed facts, so go-back, rollback and save/load restore it exactly. |
| Remembering | At scene entry, one earlier player-made fact or invention linked by entity to the scene is offered to the draft. |
| Near misses | A denied discovery gets a spaced, engine-chosen hint (section 3). |
| Repair without flattening | **One repair per typed line**, shared across format, mechanics and semantic issues; no cascaded judges. The repair keeps every part not listed as a problem. The engine records what it dropped; a repair that keeps only the answer is recorded as flattened. |
| Fallback | If repair fails, keep the committed state and show a short line, the current goal and one relevant visible thing. Counted as a failure, never as a safe turn. No turn is charged for an infrastructure failure. |
| Warnings | Only the two deterministic checks prompt the player: a route threat, or the player character harming a listed person or thing. Review never does (section 4). |

Do not turn a harmless observation into a refusal because the model supplied an unneeded state change; repair it. Authors still supply intelligible leads and alternative routes. A deliberately chosen detour is not a stall; the record keeps the current objective.

**How it is measured, and who judges.** Code computes conformance checks (C1–C11 in fun.md) on every record: each mechanism did what it says, and the existing pacing classifier runs unchanged on the new records. These fail like a World invariant. Experience is read three ways: Opus compares matched replies blind, both orders, with engine-inserted text masked identically in both arms; the **owner** compares the twelve creativity journeys blind; and later Opus reads whole games (fun-requirements item 6: the owner's sole-judge decision, a calibrated reading and not a gate). Opus verdicts count only after it agrees with the owner on at least 24 of 30 labelled pairs from matched recorded replies (scripted `-x3` bench runs, screens 3–4) and flags five known-dull archive-door turns. Owner time: about 30 minutes labelling and 45 minutes on journeys. Opus judging uses about 1.7M input tokens on the subscription and no Worker dollars. All bars are proposed, not approved.

**Fun and adoption.** Adoption is decided by the existing G1–G10; this design adds no fun gate. The conformance checks are the fun mechanisms' own contract tests, proven test first like every other part: a failing one means that part of the design is not built yet, exactly as a failing World test would. The experience readings (X1–X8) have no pass bars. Each points at the mechanism it informs, so a dull reading sends the one correction to that mechanism, and all readings go to the owner beside G1–G10 for the separate migration decision. The earlier rule in section 7, that a faster but duller game has not succeeded, stays as the owner's judgment, informed by these readings. The samples are small. 120 near-copy samples are about 24 cases, and 9 of 12 journeys has a lower bound near 0.47. They can catch a duller design but cannot prove a better one. Single lines cannot test pacing at all: that rests on the fake-reply tests and the later whole-game reading.

Keep full relevant custody for interpretation and validation. Give prose only the selected scene material and context needed for this turn. **Owner-review item:** withdraw blanket narrator exposure of held inventory pending evidence; screen 4 argues against that earlier accepted choice. The contract's single draft call has to receive full custody, so on 2026-11-28 the owner accepted full custody for that call, with distraction to be measured ([contract](outcome-prototype/contract.md#settled)). Keep the accepted drawer-state idea, but do not call it a complete narration fix. The new creation/branching scope is explicitly requested by the owner's latest message.

## 6. Bounded implementation path

No more reword-and-screen loops on the abandoned draft. Use one isolated experiment, with the existing current path retained as control.

### Test first: prove each small piece before building on it

Owner requirement (2026-11-28). Every new or revised feature, fun mechanisms included, is proven alone by a test that was **first seen to fail for the stated reason**, run with no network or model, with fake replies or records. Refusal tests also show that nothing changed. **Nothing is built on a piece until it passes**; a failing piece stops the work above it rather than being patched from higher up. Rules, rungs and gaps: [tdd.md](outcome-prototype/tdd.md).

| Layer | Proves | Examples |
| --- | --- | --- |
| World (W1–W10, in `packages/worldkeeper`) | the world operations the new path relies on | shared names, hidden parents, reach, fixed inventions, connections, round trip, unavailability, the remembered-detail query |
| Engine (E0–E15, fake replies) | each turn behaviour, then their combinations | turn record, parsing, one-command transaction, discovery and near miss, inventions, warnings, compound lines, repair and fallback, pacing, threads, state restore, detour, scorer, judge packet |
| Live model (M1–M6, billed, **not approved**) | what fake replies cannot: that the model writes such replies | reply shape, attempted effect, declared additions, discovery choice, review, fun cues |

Offline probes on 2026-11-28 show why this comes first. `World` accepts a name two things share, a creation inside a hidden container, and a move from another area into the player's hands. A thing destroyed through `World.set_status` raises **no** dependency warning, because the check reads other records. New areas cannot be connected. Today's engine does not rely on these; the new path would.

The scorer is proven on spoiled results first: it must fail each one for the stated reason before it is trusted to pass anything.

| Order | Concrete work | May start when | Boundary and stop condition |
| --- | --- | --- | --- |
| 1. Freeze the contract offline | [Contract](outcome-prototype/contract.md), [evaluation](outcome-prototype/evaluation.md) and [transaction examples](outcome-prototype/transactions/README.md): written. Then answer the contract's open questions. Freeze the fun bounds and caps (proposed). | now (documents only) | No code in this step. No story-specific command rules. |
| 1b. First code | E0, E1 and the scorer's first bad examples, test first, through Ringer. | the contract is frozen, and the build is approved (**approved 2026-11-28**) | Do not build past these until the examples and full-path scorer agree. Agreement is needed on the terms the scorer covers; **shown for its first six cases** ([Resume here](#resume-here)). |
| 2. Implement the mechanical bridge | A new draft-turn provider/validator in `storygame/runtime/`; adapt to World through `runtime/world_model.py`. W1–W4 and W9; E2–E5, E9, E10. | step 1b is proven | Replay captured replies through it. It must reject the wrong shapes without silently salvaging their clues. Names and graph validation do not depend on LLM judges. |
| 3. Add persistent creativity | One new thing, one new NPC and one bounded detour end to end, with revisits, save/load and a changed objective. W5–W8, W10 and S1 (the protected list); E6–E8, E11–E13. Store commitments as facts; project them by explicit entity and scene links. | E3 is proven | No new searchable prose memory authority, arbitrary executable rules, or broad story rewrite. If minimal persistence requires a large new subsystem, stop and rescope. |
| 4. Wire one model proposal and bounded review | Replace the draft interpreter; retire lexical matching, command rewriting and post-prose capture from this isolated path. Then M1–M6, each alone with its own pass rule. | E0–E14 are proven; the owner approves the billed proofs | Any added player-verb or story-word exception fails the experiment. Review must not override World or independently mutate facts. A failed proof stops what depends on it. |
| 5. Evaluate once | The corrected full-path protocol below, including complete responses and subsequent turns, with the frozen judge packet (E15), the owner's 30 labels and the judge agreement check, and creativity journeys with a near miss, an invented lead, a promise and a deliberate detour. | every rung and model proof is green | One correction total; then stop on any failed adoption gate. No migration from isolated screen scores. |
| Migration | Whole-game blind playthroughs with the fun-requirements item 6 reading. | a separate approval | Outside the $4 ceiling. |

**Fun is built in the same steps, not after them.** The turn record, pacing counters, repair diff and fallback come with step 2. Invention roles, threads, promises, caps, the remembered detail and warning tiers come with step 3. The fun instruction lines are in every draft and repair path from step 4.

On 2026-11-28 the owner raised the two-build limit, which this ladder does not fit, and approved step 1b. It waits for the contract to be frozen. Billed ceilings are unchanged.

Existing precedents checked: `World.create`/`set_axis`, single-reply capture and placement-by-kind in the grounding guides, dependency warnings in runtime validation, atomic candidate facts, authored reveal delivery and the recorded archive-door failure. They support the mechanical foundation. None establishes reliable semantic clue qualification, safe unrestricted invention or enjoyable generated branches. Those remain explicit hypotheses.

### Exact initial model instruction text for the replacement trial

This is a proposed starting instruction, not a tested fix. The schema and engine-generated material must carry legal fields, names and values. Freeze both before the first paid sample. Do not add examples drawn from the failed commands.

> Interpret the player's command in the scene provided.
> Draft what happens next.
> Keep the player's intended target.
> Use the scene outline to guide the response.
> You may add details that fit the setting.
> List every new person, physical object and usable place in the additions field.
> Mark a new thing as fixed only when it is too heavy or impractical to move or carry.
> List every lasting promise or relationship in the commitments field.
> List proposed physical changes in the changes field.
> Use only the fields and values shown in the reply format.
> An observation or conversation may leave physical state unchanged.
> Keep what the player attempts separate from what succeeds.
> Request a listed discovery only when the command fulfills its stated condition.
> Leave protected discovery text to the game.
> Keep the draft consistent with the changes you propose.
> Mark each new thing as scenery, a lead or an obstacle.
> A lead must point to the goal, a listed discovery or something already here.
> An obstacle must name what gets past it.
> End on something already here that the player could try.
> Return only the requested JSON object.

Proposed semantic-review instruction, supplied with the raw command, complete draft, proposed changes, relevant established commitments and protected constraints:

> Check whether the draft answers the player's command.
> Check whether the listed changes match the draft.
> Check whether the draft changes an established fact without recording it.
> Check whether a requested discovery fulfills its condition.
> Check whether a new detail contradicts the supplied setting.
> Allow new details that fit what is established.
> Do not object to a new detail only because it is new.
> Say whether the command or the draft causes each conflict.
> Point to the conflicting statements for each problem you find.
> Say when the evidence is uncertain.
> Return only the requested review object.

The engine, not these sentences, defines review outcomes and enforcement. No judge may issue arbitrary fact edits. One generic repair message includes the exact rejected fields, validator reasons and unchanged scene, plus "Keep every part that is not listed as a problem." and, on a denied discovery, the near-miss lines in fun.md §7. Three cue lines are sent only on turns that carry that cue (fun.md §13). Apply each line to every path that sends a draft or repair request. No prompt-only claim of guaranteed correctness.

No new story wording is proposed here. Any eventual fixture/source changes must use the story CLI and regenerate entry snapshots. A neutral second genre tests the same contract.

## 7. Verification and spending boundary

### Offline first

The review's offline story-copy build and refusal audit completed successfully with the prescribed local Worker URL; no model/network call was made. Strict JSON parsing of all saved replies exposed the three failures above. No production or staging behavior was tested. The later reconciliation changed plan documents and example data only.

Before a new run:

- Prove each setup through real package effects and World calls. Fix the missing warning in K3/T1 and all dependent setups; distinguish the actual radio setup from O0. Preserve real reveal chronology rather than marking every setup reveal as just shown.
- Score actual sequential state, all changes, reveal eligibility, clock, warnings, custody and final prose together. A correct opportunity with a rejected transaction fails. A correct target with the wrong actor fails. Keep malformed responses and retries in the denominator.
- Test create/revisit/save/load, duplicate names, invalid parents, hidden identity collisions, cyclic batch additions, unavailable dependencies, warning continue/return, per-piece clocks and atomic publication with fake replies. Test model/story boundaries separately from World invariants.
- Freeze current and experimental arms, shared story data and held-inventory treatment. The current baseline is `phone-drawer-fix` at `ef43acb7`, hosted-style capture with its free fixed refusal enabled. **P1 and P2 changed the Scene 1A story data on 2026-11-28, so this baseline must be re-frozen on the new story before any comparison.** Document intended differences instead of normalizing them away.
- Keep the existing 24 hidden commands hidden. This review did not open their external file. Setup-only corrections require a new hash and provenance. If a command/expectation must change, use an independent author who has not written the new prompts. Restrict file access; searching worker logs afterward is not sufficient isolation.
- Add a separately hidden creativity set covering persistence, usable inventions, NPC continuity, ordinary additions without warnings, accepted plot departure and return, a near miss, an invented lead pursued twice and a character's promise. Score contradictory or unusable inventions, not invention itself. Keep novel near misses and successful unusual actions; do not tune against disclosed screen commands.
- Calibrate semantic review against human labels before using it as an acceptance judge. Use a different blinded evaluator for the evaluation; the runtime reviewer's own approval is not the score.

### Proposed paid comparison, not approved

Retain the accepted ceilings from `evaluation.md`: **2,000 requests and $4 total**, including smokes, review calls and correction; build tasks stated with an estimate each (the two-task limit was raised on 2026-11-28), one correction total, one measured evaluation plus at most one whole-set rerun. Do not borrow the remaining screen budget. Any further billed run needs owner approval under the supplied follow-up prompt.

Proposed arms: current and revised path, same 70B/Worker/story fixtures. Original set: 24 cases × 5 samples × 2 arms = 240 typed lines. Proposed additional creativity set: six independently authored three-turn journeys × 2 repeats × 2 arms = 72 typed lines. Four smoke lines total. Total planned: **316 typed lines**, with all constituent calls counted. The extra set and changed contract require preregistration; they are not covered merely because their cost fits a ceiling.

Measure maximum calls and token ceilings using fake transport before approval. Enforce an experimental cap of four model calls per typed line for the trial (compound cases limited by their actual splitter output); exceed it and the line fails rather than continuing retries. With both arms conservatively capped at four, one pass permits at most 1,264 calls. A full correction rerun may not fit the shared request or dollar budget: proceed only if its measured forecast fits, otherwise stop. Do not shrink the sample set to squeeze in a favorable rerun.

At an illustrative 2,500 input and 300 output tokens per call and the recorded rates, 1,264 calls cost about $1.78; actual contexts can make this materially larger. Allow roughly 60–90 minutes for serial evaluation and review, an estimate rather than measured end-to-end latency. Produce a dry-run token/cost forecast first. Both hard ceilings apply even if the set is unfinished; an incomplete set cannot justify adoption.

Keep existing G1–G10 unchanged unless the owner explicitly revises them **before** running: +18 state-correct samples over baseline, family non-regression, false reveals ≤2 and no worse, zero hidden/fixed/custody violations, no worse breaking prose or repeated delivery, bounded refusal/failure rates, median latency ≤1.25× and p95 ≤1.5×, zero action-specific rules, and ≥16/20 second-genre state successes. If baseline exceeds 102/120, the +18 gate is impossible; retain baseline under that rule.

Add proposed creativity measures, scored separately and not as gates (fun.md §12 lists the conformance checks C1–C11 and the experience readings X1–X8). These world checks are correctness, held like G4: all accepted created identities and placements survive revisit/save/load; no protected secret becomes available solely through an invented substitute; every deterministic dependency break warns before commit; every go-back restores the checkpoint; no warning for the frozen ordinary-addition cases. Readings, reported to the owner with no pass bar: how many of 12 experimental journeys reach their declared local objective within three turns, with any repeated non-answer, invented unsolvable access requirement or rephrasing demanded only to trigger a word match listed; and the owner's blind comparison of the 12 matched journeys for agency and responsiveness, as wins, ties and losses. *Changed by the fun design:* the earlier text made these pass rules ("at least 10/12", "prefer or tie in 9/12"). They were proposed, never approved, and the owner has since said fun is not a gate; ties also made "prefer or tie" pass a design that is never preferred. These are small exploratory samples, not a general fun guarantee.

Stop on budget exhaustion, a version/transport change, a failed hard gate after the one correction, or any need for action-specific exceptions. A faster but duller or more frequently blocked game has not succeeded. A good semantic review score cannot compensate for broken facts, and valid facts cannot compensate for an unusable story.

**Replaced work is deleted** (owner, 2026-11-29): when new code and tests replace and subsume old ones, remove the old ones, finished build steps and one-off probes included, and bookmark them in [retired code](../docs/retired-code.md). It covers work already done under this plan. Today's game keeps running until its replacement takes over ([cut-over list](../docs/retired-code.md#still-in-todays-game-to-remove-at-cut-over)). Manifest paths named below for finished rounds are retired.

## Resume here

**Resumed on 2026-11-29: E3 is done except task 3b, whose `World` part is done (rounds 26 and 26b; round 27 is next, [progress](#e3-resumed-2026-11-29)).** Before that, **stopped at my own E3 spending stop (2026-11-29).** Since resuming: P1 and P2 are in today's game (local commits), the missing turn-record tests exist, `World.move` keeps shut what surrounds the mover, and the scorer reads world state ([built since resuming](#built-since-resuming)). **Of E3 only the first of three tasks is done: no new engine code runs yet.** About 313k of the 1.6 million is left. Nothing was pushed then; the branch was pushed on 2026-11-29, unmerged. The owner then set the cap to 2.5 million and step 2 continued ([decision](#after-the-e3-stop-owner-2026-11-29)); it is **now 3 million, with about 1.109 million left**. **To resume, start at "Paused after round 29" in [E3 resumed](#e3-resumed-2026-11-29).** The table below predates this session.

| Item | State |
|---|---|
| Fun design, contract, evaluation, test-first ladder, 32 examples, 16 spoiled results, 6 old-format replies | written; contract **frozen** |
| Protected list (warns before harm by the player character; Josephine first) | designed; **not built**, and not yet in the story |
| E1 reply parsing | **proven**, every must-not rule tested since round 10: `storygame/runtime/draft_reply.py` |
| E0 turn record | **proven**: the seven kinds of nested entry are named fields that refuse unknown keys and position-only forms |
| E14 scorer, first slice | **proven**: `factory/draft_scorer.py`, seven spoiled results. E14 as a whole is complete only after E12 |
| W1, W2, W3, W4, W9 World rungs, and the part of W8 that W4 needs | **proven**, with every must-not rule tested ([build record](#world-rung-build)) |
| E2 name binding | **proven** at the binder level: `storygame/runtime/draft_names.py`, with `World.matching_ids` and `World.perceivable_ids`. T04 and T05 pass end to end only with E3, E6 and E9 |
| E10a pacing counters | **proven**: `storygame/runtime/draft_pacing.py`; the turn record gained bound targets, accepted commitments, objective change and each change's earlier value |
| E10b cue choice, and everything else in the ladder | not started |

**How the first slice was proven.** For B02, B06, B07, B09, B11, B12 and B14, the repository tests score an unspoiled result, which has no failure, and the same result with only that row's spoil, which fails exactly its own terms. Round 3 passed without those pairs because my check did not require them. Round 4 added them, corrected the B02, B06 and B11 spoils, and made delivery-text counting case-sensitive. Its check used 13 planted faults. Before the build, the old tests caught the four earlier faults and none of the nine new ones; one new fault per case fails only an unspoiled result, and one each for B02, B06 and B11 hides a failure only when the spoil has the described shape. The pair test also fails against a scorer that does nothing.

**Step 1b is complete.** The [ladder](outcome-prototype/tdd.md#what-each-later-step-waits-for) lets step 2 start when step 1b is proven and the scorer agrees with the examples **it covers**. On the terms it scores, the scorer agrees with all six cases. Only T10 scores `pass`; the other five score `incomplete`, which is expected at this stage and is not a disagreement. An unscored term never counts as passed. Each needs an input that a later rung supplies:

| Case | Unscored terms | Input comes with |
|---|---|---|
| T11 | who holds the card; the review saw the delivery | world state (W1 to W4, E3); request log (E5) |
| T25 | nothing changed; what the fallback names | world state (E3); fallback text (E9) |
| T22 | line restored; who holds the phone | world state (E3, E8) |
| T24 | the boat was not created | world state (E3, E6) |
| T08 | the created driver, commitment, thread and secrets | E6, E11 |

How the scorer reads world state is defined together with W1 to W4 and E3 ([proposal](outcome-prototype/scorer-world-state.md)).

**Rows not built, and what each needs first:**

| Rows | Needs |
|---|---|
| B01, B03, B04, B16 | a defined way to read world state before and after ([proposal](outcome-prototype/scorer-world-state.md)). B04 also needs a new expected term: the T01 terms it points to say nothing about where Claire is, so they cannot catch the wrong actor |
| B05, B13 | the text of each model request, including the repair message |
| B08 | the fun-state checkpoint |
| B10 | names for recorded additions; goes with rung E6 |
| B15 | the stall count after a failed piece: a record holds counts at turn start, so a one-line case cannot show it |

**Record formats the scorer now assumes** (the engine rungs must match): `discovery.requested` is the offered handle; `deliveries` lists reveal ids; `repair.repair_dropped` lists a dropped addition by name; the runner's call log has `kind`, `piece` and `usable` for every call, transport errors included.

**Checks run:** 174 focused tests (the three draft files, the pacing classifier, the shard list and the architecture boundaries), 223 independent cases, and ruff over the repository, all passing after round 4. `tests/shard_durations.json` gained the new test file. The full suite passed before commit `79931345` (5609 passed, 26 skipped); it passed again before the round 4 commit (5610 passed, 26 skipped).

**Builds** (Codex `gpt-5.6-luna`, no Workers AI calls): E0 fix 58k tokens, about 4 minutes; scorer 135k tokens, about 9 minutes; paired tests 99k tokens, about 5 minutes; all passed on attempt 1. Manifests: `scripts/ringer/draft-turn/` ([retired](../docs/retired-code.md)); inputs and checks: `~/dev/ringer-work/draft-turn-bridge/` (outside the repository). Round 3 ran on the fixed record before it was committed: its setup copied the file in, and its check confirmed it was unchanged.

### World-rung build

Approved on 2026-11-28 and started on the owner's word the same day. W3 followed once the owner settled its reach rule.

| Piece | What exists |
|---|---|
| W1 | `World.create(..., player_turn=True)` refuses a name that matches any entity, shared names included. **Limited to player turns**, as approved: today's narrated capture calls `create` whenever `resolve` finds nothing, which includes shared names, so refusing everywhere would change what it records. The default is unchanged |
| W2 | The same flag refuses a hidden place, or one inside something hidden. `World.stays_shut_away(parent, before, under=...)` is the two-state check: shut away before **and** after, even by a different container. E3 calls it |
| W3 | `World.can_reach(actor, target)`: only a character acts; held, or in the exact same area; nothing hidden or missing; the containers shutting in both must match, apart from a container the actor is inside. One refusal reason, "that is out of reach". It writes nothing and `move` is unchanged |
| W4 | `create(..., fixed=True)` writes the mark `World` already enforced |
| W8, part | `import_state` accepts a created entity whose kind and name are in the same snapshot |
| W9 | `World.unavailable_ids(poles)` counts status, `destroyed` and `incapacitated` facts, and declared poles; `missing` is not counted. `validation.unavailable_entity_ids` calls it, and destroying the card and the phone with `set_status` now names the memory card |

**Proof.** The first task failed both attempts: first, the player-turn name check still consulted a custom resolver; then its tests did not check that `missing` is not counted. Its saved failing run also did not count. All 7 `World` tests in it failed on a broken test setup (`SchemaError`), and my check let that through. I ran the final tests against do-nothing stand-ins instead: 8 fail on assertions about W1, W2, W4, W8 and W9. Tests for what must **not** happen pass on do-nothing stand-ins. The first record credited them to 13 planted faults, but those only showed that some test failed; the per-rule check below found rules with no test. My review found a regression my cases had missed: a snapshot with a non-text subject or kind crashed `import_state` where it was refused before. The follow-up task fixed it test first and passed on attempt 1: its 4 import tests were run before the fix and failed on that crash, a true test-first run. The full suite passed (5611 passed, 26 skipped), with Worldkeeper's 168 tests run separately; ruff, the story format check and the entry-snapshot check are clean.

**Builds** (Codex `gpt-5.6-luna`, no Workers AI calls): 135k tokens in about 9 minutes, then 57k in about 4 minutes: 192k, inside the 200 to 400k estimate. Manifests: `scripts/ringer/draft-turn/` rounds 5 and 6. Patch, notes and the verified failing run: `~/dev/ringer-work/draft-turn-bridge/out/world/`. The first worker twice tried to index the repository with a code-index tool from its own Codex setup; Codex's approval check refused both calls.

**Must-not tests and W3** (after the owner's condition). I wrote one stand-in per must-not rule for W1, W2, W4, W8 and W9, each breaking only that rule, and ran the existing tests against them: **12 of 44 rules had no test that failed**. One task added the missing tests, with no source change; all 44 now have a test that fails on its assertion. W3 was built with two-sided failing runs (a stand-in that allows everything and one that refuses everything), and the check also ran one stand-in per must-not rule. It passed, but my review found a hole that its tests and my cases both missed: someone shut in a closed container inside another closed container could reach the outer one. It also had two refusals with no test (a non-character acting, and two unplaced things). A follow-up fixed the hole test first, added the three tests, and a comparison over 24,000 random reach questions now agrees with the rules. The checks for these three tasks read why each test failed. The final tree passes the full suite (5612 passed, 26 skipped), the 211 Worldkeeper tests with the command CI now runs, ruff and both story checks. **CI itself is unverified until a push.**

**Builds for this part:** must-not tests with the CI step, runbook line and T01 term, 68k tokens, about 5 minutes; W3, 75k, about 5 minutes (run in parallel); the W3 fix, 43k, about 3 minutes; all passed on attempt 1. With the first two tasks, the whole World build used **378k** tokens, inside the 200 to 400k estimate. Manifests: rounds 7 and 8. Stand-ins, proof tables and checks: `~/dev/ringer-work/draft-turn-bridge/grader/` and `out/`.

**For E3 to handle:** `can_reach` lets only a character act, so a change made `by` a group is refused. It refuses any area but the actor's own: travel goes through the existing traversal code. It judges the state it is given, so a draft must open a drawer before taking from it.

**Known and left alone** (changing them changes today's game): `is_visible` ignores a hidden parent, so a thing inside a hidden container is visible (W2 stops a player turn from creating one). `takeable_items` and `fixed_visible_items` read only the declared fixed flag, so **E4 needs a query that also reads a created thing's mark**. The mark is stored in two shapes: `create` writes it as the fact's value, incidental props as its object. Both read as fixed today, and E4's query must accept either.

### E2 and E10a build

| Rounds | What happened | Codex tokens |
|---|---|---|
| 11, E2 | Failed. **A real bug the hidden cases caught:** authored things outside four of the story's lists counted as made during play, so the stapler in the closed drawer was "known". Six rules also had no test | 202k |
| 12, E10a | Failed. The code was right. An old hidden check I reused still expected the old record fields (my fault), and 11 of 60 rules had no test | 146k |
| 13 | E10a tests **passed** first time. E2: bug fixed, test first; three rules still uncaught, **all from my faults** (a stand-in too narrow; the spec offered `set_status`, which unplaces a thing, so such a test cannot see the rule) | 24k + 130k |
| 14, two E2 tests | Ringer recorded **failed**: 41 of 42, the one miss a second bug in my stand-in. Corrected, the full check passed on the worker's unchanged files, and my cases still catch all 42 | 66k |

Proof: 42 name rules and 60 counting rules, each with a worker test that fails on its assertion when the rule is switched off; hidden cases pass. Full suite 5812 passed, 26 skipped; Worldkeeper 240; ruff and both story gates clean. Manifests: rounds 11 to 14 (all Luna). Patches, notes and checks: `~/dev/ringer-work/draft-turn-bridge/out/`, `grader/e2/`, `grader/e10a/`.

**Choices made in E2** (mine, within step 2; for the owner's awareness). "Known to the player" is: what the protagonist can see or holds; their area, the areas above it and connected places; whatever told, player-visible knowledge names; and things created during play. Nothing hidden, or below anything hidden, ever binds. An unnamed person ("the man watching Claire") binds only by that label until named.

**Gap (E0):** the fields E10a added to the turn record do not all have must-not repository tests ([ladder](outcome-prototype/tdd.md)). A small test task, about 25k tokens, would close it; approved with the budget, not started.

**For E3 to handle:**
- Set `progress` and `progress_kind` from `progress_kind()`, and `npc_move` and `npc_move_actor` from `npc_move_actor()`: the stall and quiet counts read the stored values, so any other source would drift.
- Scoped aliases (such as "photograph" for the lake photograph) are not World name forms, so they do not bind. The request must show exact names; measure how often a shortened name costs the repair.
- **A leak in the step order.** Clarification (step 5) and the fixed check (step 6) run before names are bound (step 7), so a `clarify` naming the hidden card would be published in the engine's question. E3 needs a rule for each reply field's unbindable name, as a dated contract note: at least `clarify` (repair, never published), `attempt.about` and `relocates` (ignored), changes, parents and commitments (repair), `points_to` (downgrade).
- `World.create` does not know unnamed labels: call `new_name_available` before creating.
- E3 must write bound ids into the record's `about_ids`, changes (with `previous` and `axis`) and commitments, and give the counters the ids and start values that existed before play.
- Known limit: name checks are exact (W1 as approved), so a new "truck" or "Josephine's drawer" is accepted beside "Claire's truck" and "drawer".

**For E10b:** [fun.md §4 and §5](outcome-prototype/fun.md) as changed by the third pacing review. The caller supplies "an authored beat or nudge fires now" and "a beat is due next piece"; an authored beat is a pacing event that shows text. A phase with no bounds is an error. E11 still needs the `lapsed` thread event.

### Budget stop after E2 and E10a

For the next rungs: run **every** hidden file of a check, reused ones included, against the reference before launch; write each stand-in against the rule, not the reference's shape, and try it on a second, differently built test; and offer a worker only setups that were probed to expose the rule.

The owner was told 540 to 950k Codex tokens for step 2 (groups and opening not counted), with a stop before going over. **Used: about 706k** (audit 137k; E2 399k against 60 to 90k; E10a 170k, against 80 to 130k for all of E10). My check and spec faults caused part of it: round 14 and part of round 13.

| Remaining | Old estimate |
|---|---|
| E3 (three tasks) | 150 to 300k |
| E4, E5 | 130 to 200k |
| E9 | 80 to 150k |
| E10b (new line) | 150 to 250k |

**Forecast total: about 1.2 to 1.6 million**, and the two finished rungs ran at two to four times their estimates, so the upper end is the safer guess. **Cap of 1.6 million approved on 2026-11-28**, the missing E0 tests included, with a check-in after E3.

### Owner decisions after E2 and E10a (2026-11-28)

| # | Question | Owner's words | Read as |
|---|---|---|---|
| 1 | Budget cap of 1.6 million with the missing tests, and a check-in after E3 | "yes" | approved; stop and report after E3. No billed game-model run is in it |
| 2 | Josephine's code story edit ([delight.md](outcome-prototype/delight.md) P1, P2) | "yes" | approved. It changes today's game |
| 3 | The officer's list | "discover it" | Kr earns it; the near-miss risk and uncovering that hidden line are accepted |
| 4 | Delgado takes the photo (P4), with the 1B photo rename | "yes, although it would be nice to get a hint if Claire sees or remembers the photo first" | approved, with a hint. My reading, **not yet confirmed**: if Kr looks at the photo, or thinks of it, before Delgado takes it, she gets a hint that it shows her face and someone could use it. Confirm before building |
| 5 | `wants` and `feeling` in Scene 1A | "yes" | approved. New story fields: added test first, data only through the story CLI |

Not yet asked or approved: P5 (the calendar page), any other edit outside 1A, `tentpole`, and the delight judging question.

**Resumed on 2026-11-28.** Checked first: a story beat can depend only on story facts, not on where a thing is, so P4 needs a new engine rung. `claire_marked_by_patrol` already picks 1B's "pursuers already have a description" line, so 1B needs no edit for that. Today the look at the photo is earned only while the patrol is outside the house. Two answers (options chosen from my questions):

| Question | Owner's choice | Effect |
|---|---|---|
| When does the photo hint appear? (settles decision 4) | "Only when Kr looks" | the hint is added to the text of the existing look reveal (calendar, photo or refrigerator), and nowhere else. A player who never looks can be marked with no warning; the owner chose this knowing that |
| How do the story-work tokens count? | "Inside the 1.6 million" | one shared limit: about 706k used, 894k left. The Scene 1A story work was guessed at 300 to 500k (unproven), so the limit may run out before step 2 is done; stop and ask before passing it |

### Built since resuming

| Round | What | Result | Codex tokens (estimate) |
|---|---|---|---|
| 15 | The missing turn-record tests (E0) | passed on attempt 1; 14 must-not rules, none tested before, now each fail a test when switched off | 41k (25k) |
| 16 | P1 and P2, story data through the story CLI | passed on attempt 1; the compiled story differs by exactly the approved wording; both story gates, ruff and the full suite pass (5829 passed, 26 skipped). **Changes today's game.** One test hunk rejected in review: it lengthened a must-not-appear sentence, which weakens the check. No billed scene probe | 63k (60 to 100k) |
| 17 | A defect in round 16: the game's handoff could repeat "Josephine always knew where Claire would look" after the player had found the card | passed on attempt 1; full suite 5829 passed | 37k |
| 18 | E3's world prerequisite: a move keeps shut what surrounds the one moving; the two reach questions share their checks | passed on attempt 1; answers match the old code on random layouts | 54k (50 to 80k) |

P1's "the find" is in both ways of finding the card by hand, not the game's handoff (round 17). The owner has not yet read the composed 1A text. P2's dorm sentence is on the card text only. **Used: about 901k of 1.6 million; 699k left.**

**E3 started (owner: "Go on E3").** Three tasks, each with an estimate: the scorer's world-state reader (80 to 150k), the transaction with the fake model seam (100 to 180k), and names, changes, openings and the clarification (100 to 180k). **My stop for E3: 450k from here** (1.35 million in all); I report then even if E3 is unfinished. At that point what is left cannot cover E4, E5, E9 and E10b at their old estimates. Gap found while designing: **no rung owns building the draft call's request** (the contract's input table); it is needed before M1.

**Remaining story work, not started:** P3 (the officer's list), P4 with the photo rename and the look hint (new engine rung), and `wants` and `feeling`. Mine: E3 is built first, since the check-in follows it; the rest is priced again at that check-in.

The four rulings E3 needed are [dated in the contract](outcome-prototype/contract.md#e3-rulings): containers, the `engine_added` mark, parts not yet built, and names that cannot be bound.

### E3 stop (2026-11-29)

| Round | What | Result | Codex tokens (estimate) |
|---|---|---|---|
| 19 | The scorer reads world state | **failed**, two attempts. The worker re-made its saved failing run after the code. With a real one, my cases found two kinds of bug: a correct "nothing was created" result failed, and checks with missing saved states passed | 240k (80 to 150k) |
| 20 | Fix, starting from round 19's files; the check makes the failing run itself | **failed** on one repository architecture test: a private `World` read already in round 19's code. My spec did not tell either worker to run that test | 129k (50 to 80k) |
| 21 | Replace that one private read | passed; full suite 5858 passed, 26 skipped; Worldkeeper 248 | 17k |

**State reader:** 386k against 80 to 150k. It passes every case, term and missing-evidence check I have; its code is more tangled than it needs to be.

**Used: about 1.287 million of 1.6 million; 313k left.** E3 has used 386k of my 450k stop, and the next task (100 to 180k) would pass it.

| E3 left | Estimate |
|---|---|
| The transaction on a copy with private prose, and the fake model seam | 100 to 180k |
| Names, changes, reach, engine openings and the clarification | 100 to 180k |

**Fixed in round 22 (was an open fault in a repository test):** `test_state_bad_examples_have_pairs` writes B01 backwards (it reveals the card and checks `hidden`). The row means the clue is granted while the card stays hidden, so `holder(Josephine's memory card, Claire)` must fail with `wrong_holder`. My hidden cases show the scorer fails that term when the card is not held; the repository does not prove B01. Fix it in the next task that touches the scorer, before E3 claims B01.

For the next specs: tell the worker to run `tests/test_architecture_boundaries.py`, and have the check make the failing run itself (round 20's way). The E3 rulings and the stopgap for a rejected piece are [dated in the contract](outcome-prototype/contract.md#e3-rulings). The state reader's keys and reasons are in the round 19 spec ([retired](../docs/retired-code.md)).

### After the E3 stop (owner, 2026-11-29)

| Owner's words | Recorded as |
|---|---|
| "Record that I'm raising the cap, and that I'm not stopping step 2." | The 1.6 million cap is being raised. No amount was given with this. Step 2 is not stopped |
| "Set to 2.5 million" | **The cap is 2.5 million Codex tokens**, with about 1.287 million used and 1.213 million left. No E3-only limit was given, so it covers all of step 2 and the Scene 1A story work, as before |

Still in force, since nothing said otherwise: the report after E3. **My E3 stop, reset from the new cap:** 700k more, about 1.99 million in all; I report then even if E3 is unfinished. Neither message asked for a build, so none was started.

What the cap has to cover (estimates at face value; some tasks have run two to five times over, others under): used 1.287 million; E3 left 200 to 360k; E4 and E5 130 to 200k, E9 80 to 150k, E10b 150 to 250k. That is **about 1.85 to 2.25 million to finish those rungs**, before any overrun and without the remaining Scene 1A story work (officer's list, photo rule, `wants` and `feeling`), which also counts against the cap. The request-building work no rung owns is not estimated.

### E3 resumed (2026-11-29)

Resumed on "Resume". **Round 22** (E3's second task: the transaction on a copy with private prose, and the fake model seam): estimate **100 to 180k**, one Codex Luna task, no Workers AI calls. Before launch, a throwaway version passed all 24 hidden cases, and each of the 33 stand-ins that break one rule makes a case fail on an assertion. A [dated note](outcome-prototype/contract.md#e3-rulings) says what this task leaves to the third.

| Round | What | Result | Codex tokens (estimate) |
|---|---|---|---|
| 22 | The transaction and fake model seam; T01's two missing scorer terms; the backwards B01 test fixed | passed on attempt 2. **T01 now scores `pass` end to end.** My review found a defect that my cases missed: each accepted turn copied the whole loaded story | 215k (100 to 180k) |
| 23 | That defect, test first | passed on attempt 1; full suite 5877 passed, 26 skipped; Worldkeeper 248; ruff clean | 28k |

**Used: about 1.530 million of 2.5 million; 970k left.** E3 has used 243k of the 700k stop set after the cap was raised. Only E3's third task is left.

**Third task, split** ([rulings](outcome-prototype/contract.md#e3-rulings)). **Task 3a (names, changes, reach) is done:** estimate 150 to 280k, used **237k**.

| Round | What | Result | Codex tokens |
|---|---|---|---|
| 24 | 3a: `move`, `state` and `status` changes in the draft turn | **failed**, two attempts: the code passed all 50 hidden cases, but the worker wrote none of the required turn tests | 127k |
| 25 | Those tests, on round 24's unchanged code | passed on attempt 1; full suite 5902 passed, 26 skipped; Worldkeeper 248; ruff clean | 110k |

Checked afterwards: against the code from before 3a, 21 of the 137 turn and record tests fail, all on assertions. They were written after the code, so this is not test-first.

Before 3b is launched: split it in two (the `World` rules with openings and published order, then the clarification stop) with an estimate each, since the 80 to 180k price predates the `World` move. Its check makes the failing run itself, first confirms new tests exist, and allows the tests of replaced stopgaps to change. The three name and question helpers it needs sit in modules due for removal, so they move to a module that stays. Probe first: where the opening lines survive the end of turn, and whether a container to be opened can be one the player does not know.

**Used: about 1.767 million of 2.5 million; 733k left.** E3 has used 480k of the 700k stop; **220k is left before it**.

**Left in E3: task 3b** (the game opens containers for the player, published order, the "Do you mean…?" stop), estimate **80 to 180k**. It must also fix a fault in 3a that my spec caused: two rules that read only world state (which axis a value belongs to, and whether a closed destination must open) sit in `storygame`; they become `World` methods with their tests there.

**3b, started 2026-11-29** ("resume"). Both probes are done ([rulings](outcome-prototype/contract.md#e3-rulings)). Split in three:

| Round | Work | Estimate (Codex tokens) |
|---|---|---|
| 26 | 3b-i, `World`: the missing-container hole; the axis and move-opening rules become `World` methods | 60 to 110k |
| 27 | 3b-i, game: the game opens containers, the "opens" lines and published order, the text helpers move to a module that stays | 90 to 180k |
| 28 | 3b-ii: the "Do you mean…?" stop | 50 to 100k |

In all **200 to 390k, against 220k left before the E3 stop**: round 26 fits; the rest may not. The 3 million cap has room. Before launch, round 26's check passed a throwaway version (8 hidden cases, 21 required rules each caught by a stand-in; the check makes the old-code failing run itself).

| Round | Result (2026-11-29) | Codex tokens |
|---|---|---|
| 26 | passed on attempt 1. My review then found one required test that did not prove its rule (**my check's fault**: its stand-in was too narrow) and an unneeded ordering loop | 70k (60 to 110k) |
| 26b | Ringer recorded **failed**, two attempts, **my check's fault**: it rejected the one test the worker was told to rewrite. With that line corrected, the full check passed on the worker's unchanged files. Full suite 5902 passed, 26 skipped; Worldkeeper 269; ruff clean | 54k (none) |

Building the check also showed that the 3a rule treated an actor **under** a closed box as inside it, so a move could open the box with no record. Fixed. **Used: about 1.891 million of 3 million; 1.109 million left.** E3 has used about 604k of the 700k stop; **96k left, so round 27 (90 to 180k) would likely pass it.** Round 27 has not started.

**Test cleanup (owner asked, 2026-11-29; not started).** 5,928 tests are collected, against 2,423 after the [consolidation](test-suite-consolidation-plan.md)'s first batch (2026-10-23). By what their files import: 400 test the new turn; 1,892 are in files that import a module to be removed at cut-over (an import does not show that they test only it); about 1,300 test factory, build scripts, the bench, or no project module. 62 files naming `scripts/ringer` hold 499 tests. Nothing here is verified as safe to delete.

**Travel (designed 2026-11-29 by Opus; owner answers settled; steps not approved; update not yet reviewed; [travel.md](outcome-prototype/travel.md)).** The open feel and smooth scene changes come from narrated moves and authored bridge and entry text, not routes. Travel is a `move` to any place in the scene's ground or through an open route, with `World.move`; companions follow, and walking up to something is not a move. A try at a later scene's place gets an in-story answer with a lead. The 3B and 3C exits get locked routes gated by `evacuation_route_open`, added at cut-over. A character may leave where the player cannot follow. Each reported defect has a cause, a fix or stated limit, and an owning step. Steps: TW beside round 27, TC, TB, TR1 after round 28, TS, TB-s and TT, TR2 after E9 and E10b, TR3 in step 3; all before M1. Guess: 0.54 to 1.01 million Codex tokens, which fits with the rest of step 2 only at face value.

**Left alone from round 26:** `containers_to_open_for_move` works out "the actor is inside" itself instead of reusing `_closed_containers_surrounding`, which `World.move` uses. The two agree today; fold them together with the older `containers_to_open` duplication in the next `World` task.

Round 27's check must be run both ways before launch: pass on a throwaway version, fail on the unchanged tree for the stated reasons.

**Owner, 2026-11-29: "yes to decisions 1 and 2 also".** (1) List the finished experiments for approval, earlier plans included; a Ringer worker then deletes only what is approved: [candidates](test-cleanup-candidates.md), **not yet approved**. (2) Round 27 may go past the E3 stop. Travel: the owner asked for an Opus design that keeps today's open-world feel and the smooth flow between scenes (in progress).

**Slow tests, measured 2026-11-29 (owner asked; trials only, no file changed).** Full suite today 326 s (16 threads). 519 tests of 1 s or more hold 80% of summed test time.

| Trial | Result |
|---|---|
| Story reader (`story_source/reader.py`) on `yaml.CSafeLoader` (installed) instead of the pure-Python loader | full suite **208 s**, 5902 passed, 26 skipped. Same output on the valid story; on 9 broken files, 6 differ in message wording (the examples show the same line and column) |
| Same, plus skipping the real carry matrix, which three `free_gates` tests run by omitting `"carry_matrix": False` | full suite **200 s**; that file alone 68 s to 18 s |
| Cache `World` name matching | 20 s to 17 s on the audit tests: not worth it alone |

Largest left (untried): the prompt-snapshot round trip, 74 s under the full run (18 capture subprocesses); the CLI beat-position test over every scene, 47 s; `audit_budget` determinism, 24 s. **Neither fix is built or approved.**

**Two gaps the travel design reported, both confirmed by an offline probe (2026-11-29).** (1) Sub-areas of the player's own area do not bind (for example the holding block from the detention level), while the area above does. It follows the "known to the player" rule I chose for E2, so the rule has the gap; travel (TR1) needs it closed. (2) A recorded companion follows the player into the truck's only seat, leaving both in it: a `World` defect for travel's `World` step (TW). Neither step is approved. The cause of about 100 s of full-run wall time beyond evenly shared test time is unknown; collection takes about 6 s.

**Owner, 2026-11-29 (after the speed and travel report).**

| Topic | Owner's words | Recorded as |
|---|---|---|
| Travel | "1. yes, it should be blocked; 2. yes, add locked routes; 3. yes." | early travel to a later scene's place is blocked; 3B and 3C get locked routes; a character may walk off to a place the player cannot reach |
| Travel defects | "Opus's travel design should fix the defects if you weren't planning on it already" | sent back to Opus: every reported defect gets a fix, an owning step and tests |
| Budget | "raise to 2M" | **my reading, stated to the owner:** 2 million Codex tokens **left** (about 1.891 million used, so a cap of about 3.89 million). A total cap of 2 million would leave only 109k |
| Speed fixes | "yes, and update the timing file" | approved (round 29) |
| Push | "You can push the findings and travel design whenever you're ready." | push `draft-turn-step2`; nothing is merged |

**Round 29, speed fixes.** Estimate 60 to 130k. Beyond what was told the owner: in 20,000 damaged samples the fast parser **accepted 181 that today's reader rejects** and read 2 differently, so a fallback on errors alone is not enough. In 60,000 samples all 515 disagreements held a tab, `!`, `|` or a byte-order mark; no story file does. Such files stay on today's reader. The check compares old and new on 6,000 samples not used to find the rule (a throwaway version passed; one without the rule failed on 41). Samples cannot prove there is no other difference.

**Paused after round 29 (owner, 2026-11-29: "Pause after Ringer finishes"). Resume here.**

1. **Round 29 passed on attempt 1** (44k tokens against 60 to 130k), **but is not applied.** Patch: `~/dev/ringer-work/draft-turn-bridge/out/speed/change.patch`. My review found that one new test, `test_fast_and_slow_loaders_have_the_same_results`, **always skips**: it patches `_FAST_LOADER` on the `require_story_source()` proxy, which skips for a missing name. It must patch `storygame.story_source.reader`. **My check's fault:** it did not refuse skipped new tests. The hidden comparison with the old reader passed, so the reader is checked apart from that test. Fix it through Ringer (one test, a check that fails on a skip).
2. Then: apply, regenerate `tests/shard_durations.json`, run the full suite once, add the retired-code row, and remove the round 29 build files.
3. **Push `draft-turn-step2`** (owner allowed: "whenever you're ready"). **Nothing has been pushed yet.** The retired-code rows that say "no (local)" change after it.
4. [travel.md](outcome-prototype/travel.md) was updated by Opus with the owner's answers and a fix per defect. **I have not reviewed that update.** One owner question is open: two story-text edits (present tense; place-aware 1A beats).
5. Round 27 is approved and not started.

Used: about 1.935 million Codex tokens; by my reading of "raise to 2M", about 1.956 million left.

**Open:** travel is refused (`travel_not_built`) and no rung owns it; it is needed before play. A change that needs review or a warning is refused until E5, E7 and E9.

**Cap raised to 3 million (owner, 2026-11-29: "raise the cap to 3M").** About 1.767 million used, **1.233 million left**. As before, it covers all of step 2 and the Scene 1A story work. My E3 stop is unchanged (about 1.99 million in all, 220k left), since the message did not mention it.

### Settled on 2026-11-28

| # | Question | Owner's decision |
|---|---|---|
| 0 | Are W1, W2, W4 and W9 proven, given the failing run re-made after the build? | "You also must test things that must not happen." Read as: they count once every must-not rule has a test seen to fail. Now [rule 1 of the ladder](outcome-prototype/tdd.md#the-rule-for-every-rung) |
| 1a | W3: same place | the exact area; areas inside one another are not the same place |
| 1b | W3: a thing another present person holds | within reach |
| 1c | W3: across a vehicle's edge | within reach unless hidden or shut in by a closed state |
| 2 | [How the scorer reads world state](outcome-prototype/scorer-world-state.md) | approved; built with E3 |
| 3 | `unmoved(Claire)` in T01 | approved |
| 4 | CI runs the Worldkeeper tests | approved |
| 5 | Commit the World-rung work | approved and done (`827ecebc`); not pushed |

### Step 2: where to resume

**Owner's answers, 2026-11-28** (they answer the five questions put after the World rungs):

| # | Question | Owner's words | Read as |
|---|---|---|---|
| 1 | Does the game open a closed container for the player? | "yes" | the engine opens it ([contract change](outcome-prototype/contract.md#changes-since-the-freeze)) |
| 2 | Must each action be done by one person? | "an item can only be held by one person, but a group like \"the officers\" can move an item" | groups may act; only a person holds |
| 3 | Fix the pacing limits? | "You can redo pacing limits as needed. However, this should be run through Opus to make sure the fun factor stays intact" | limits may change; every change gets an Opus fun review first |
| 4 | Approve the rest of step 2? | "I approve whatever you need to finish out step 2 including my changes" | all of step 2, with these changes; no billed game-model calls are in it |
| 5 | Commit the new work? | "yes" | done: `78f9c589`; not pushed |

Local commits as pieces are proven are needed, because each build starts from the last commit. Pushing is not approved.

**Done since that approval:**
- The three rulings are dated notes in the contract. The engine publishing one plain line of its own for each container it opens is my choice there; tell the owner.
- **Pacing rules: adopted** (2026-11-28). I checked the review's claims against the story files, the splitter, the engine and the recorded Stage 7 run. All held but one (there are four rising-action scenes, not five). A second read-only Opus review ruled on what I would change: rising-action first pressure stays at turn 3; there is no second nudge at the stall limit; promises carry across scene changes and can lapse; and finding 10 could not be built as written ([the rulings](outcome-prototype/pacing-review.md#follow-up-and-adoption)). The current rules are in [fun.md](outcome-prototype/fun.md) §4, §5 and §7. Nothing is measured in play.
- **Audit of E0, E1 and the scorer's first slice:** I switched off one must-not rule at a time. **Only 72 of 161 rules had a repository test that failed; 89 had none.** The code obeyed them, but under [ladder rule 1](outcome-prototype/tdd.md#the-rule-for-every-rung) those three were not fully proven. It also found **one bug in E1**: the parser refused the whole reply for an empty, over-long or non-text `points_to`, which the contract says is not a parsing failure. **Round 10 added the tests and fixed the bug** (`25e304e5`; manifest [retired](../docs/retired-code.md)): all 161 rules now have a test that fails on its assertion. Ringer recorded it as **failed** after two attempts. The one rule left over was my check's fault: its stand-in for the invented thing's role only let through two particular values, and the worker had fairly tested a third. I made the stand-in switch the whole rule off and reran the full check on the worker's unchanged files: it passed. The final tree passes the full suite (5735 passed, 26 skipped), the 229 Worldkeeper tests and ruff. Stand-ins: `~/dev/ringer-work/draft-turn-bridge/grader/audit/`.
- **Groups and opening: proven** (`b9a08862`; round 9, one Codex Luna task, passed on attempt 1, 59k tokens against 60 to 100k, about 5 minutes). A group can reach but never holds. `World.containers_to_open(actor, target)` returns the closed containers to open, outermost first; `()` if already in reach; `None` if anything else blocks. Each of 18 may and must-not tests was seen to fail on its assertion; 229 Worldkeeper tests pass. The grader was run against a throwaway reference first (manifest [retired](../docs/retired-code.md)). **Left alone:** `containers_to_open` repeats `can_reach`'s hidden, place and closed-container checks instead of sharing them. The two agree on random layouts but could drift: fold in a shared helper with the next World task.

**Order of the rest, with estimates (Codex tokens):**

| Order | Work | Estimate | Actual |
|---|---|---|---|
| 1 | Groups and `containers_to_open` (World) | 60 to 100k | **59k**, done |
| 1, alongside | Audit E0, E1 and E14's first slice: one stand-in per must-not rule against the existing tests, then a task for the gaps (and the E1 bug). E2 to E5 build on E0 and E1 | 40 to 80k | **137k** (two attempts), done: over, because 89 rules were untested |
| 2 | E2 name binding | 60 to 90k | **399k** (rounds 11, 13, 14), done |
| 2, alongside | **E10a done, 170k; E10b not started.** E10 pacing to the adopted [fun.md §4](outcome-prototype/fun.md) ([ladder row](outcome-prototype/tdd.md)); tests do not hard-code the bounds. The estimate predates the review's rule changes and is likely low: re-estimate before building | 80 to 130k | |
| 3 | E3, **split into three tasks**: the transaction on a copy with private prose; names and changes, with reach and engine-added opens; the record and the [scorer state reader](outcome-prototype/scorer-world-state.md) | 150 to 300k | |
| 4 | E4 fixed refusal; E5 discovery and near miss | 50 to 80k; 80 to 120k | |
| 5 | E9 repair, fallback, call limit | 80 to 150k | |

The owner was told 540 to 950k for everything but item 1's first line, and that I would stop and say so before going over. **Used so far against that total: 137k.** E10's line is likely low (above).

**Settle in the specs, before building:**
- **E3, closed destination:** `World.move` already opens a closed container that something is moved into or out of, for **any** mover and without saying so (probed 2026-11-28). `containers_to_open(actor, box)` is `()` when the closed box is itself the destination, so "put it in the box" passes reach and the box then opens silently: no `engine_added` mark, no published line, and no repair when someone else does it. E3 needs its own rule for a closed destination (and for a closed source), applied before it calls `move`.
- **E3:** the engine opens containers only for a change `by` the player character; anyone else is repaired. The turn record needs an `engine_added` mark on a change. Decide what E3 does with a reply that has `additions` or `commitments` before W5 and E6 exist (for example a named repair reason). E3 is proven when the full-path scorer passes T01 and fails B01, B03 and B04.
- **E2:** what can be seen is a `World` query; what the player knows stays in `storygame`.
- **Shared once:** a fake model-call seam that plays a case's `calls` and writes the scorer's call log, transport errors included (E3, E5, E9). In every engine rung's check, an import scan showing the new modules never call what the [contract](outcome-prototype/contract.md#isolation) forbids.
- **Second story** (ladder rule 6): the lighthouse fixture is at `tests/fixtures/stories/lighthouse-keeper`. L01 needs the contract's copy with `earn_when` and placements, made with the story CLI.
- **Every check:** two-sided stand-ins and one per must-not rule, reading why each test failed; for rule-shaped queries, also a randomized comparison.
- **Before reusing the audit grader:** six stand-ins in `grader/audit/rules_audit.py` still add made-up values to an allowed list instead of switching the rule off (`e1_kind_enum`, `e1_commitment_kind_enum`, `e1_answers_enum`, `e1_changes_match_enum`, `e1_discovery_met_enum`, `e1_caused_by_enum`). All are caught today, but a fair new test using another value would fail the check, as happened to the role rule in round 10.

- **E10 code shape** ([review](outcome-prototype/pacing-review.md), "Rule changes that need more than a table"): needs the scene's history of entity, field and value changes, each fact's origin, pre-play actors, paid-off told apart from `closed_empty`, the authored beat schedule for the one-turn lookahead, and checkpointed cue history. The quiet count stays per piece; stalls and the cue are per typed line.
- **E11:** the turn record's thread events lack `lapsed`; adding it changes E0.

**Open on E4:** it needs a fixed-thing query that also reads a created thing's mark, in either stored shape ([build record](#world-rung-build)).

**Later:** not another billed wording screen. Preserve the raw screen evidence. Keep the working runtime available while this isolated alternative is tested. Revisit the README only after the replacement demonstrates persistent creativity, meaningful choices and fewer stalls within the agreed limits.
