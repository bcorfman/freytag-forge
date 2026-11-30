# Send only the instructions a turn needs

Part of [the new game plan](../new-game-plan.md). 2026-11-30. **Approved** ("Resume building"); being built.
[Contract note](../outcome-prototype/contract.md#trimming-the-request). Estimate: 80 to 150k Codex tokens.

**Owner, 2026-11-30:** "you still need to be aggressive about applying only the instructions regarding
that scene and, if possible, the user's commands." Then: "the state of the items should apply. For
instance, if a prompt instruction only applies to closed items, and there are no closed items in the
scene currently, then don't include that rule in the prompt."

**Why:** the new turn sends 29 instruction lines every turn.
[fun.md §13](../outcome-prototype/fun.md#13-model-instruction-text) says the screens showed failures
at fifteen. The design below is mine, from those two answers.

## Step 1: drop what the game cannot act on yet (29 to 20)

- The seven lines about new things, people and promises, with the additions and commitments parts of
  the reply format. The game still refuses both.
- The two discovery lines. No discovery is offered until E5.

## Step 2: tighten the always-on lines (20 to 18)

Cut "Draft what happens next." and merge the two "return JSON" lines. **Ten lines go every turn:** the
command, its target, the scene outline, ending on something here, listing changes, the present tense,
leaving state unchanged being allowed, attempt apart from success, the draft matching the changes, and
returning only JSON in the reply format.

## Step 3: the other eight depend on the scene and its current state

| Lines or format part | Sent only when |
|---|---|
| Travel (3 lines) | there is a place the player character can reach now; a shut way alone does not count |
| Companions (2) | someone is with them, and there is such a place |
| Openings (1) | an opening is in view |
| Seats and vehicles (1) | a seat in view has a free place |
| Holding (1) | something here can change hands: a loose item, or a held one with another person there to take it |
| Seat side (format) | a seat with named sides has a free side |
| State change (format) | something in view has a state that can change |

Openings are limited by presence only. The back door in 1A, the one checked, has no open or closed
state in the story data.

## Step 4: the command narrows them further

The game looks only for **names** of visible things, people and places in the command. No verb list.

- A named thing keeps only the lines that fit its kind and current state.
- Travel and companion lines go when a reachable place or a companion is named.
- A command that names nothing the game knows ("Head out.") gets the step 3 rules.

**Item states:** the `can_be` lists in the scene data are sent only for what the command names, with the
same fallback.

**Risk:** "Sit down by the window." names only the window, so the seat line is left out. The story may
say the character sat while the game records them standing. The game checks every change the model
reports, but cannot catch one it leaves out. Make such commands live-model test cases (M2).

## Rules for every line added later

- It states when it is sent, including any item state. A line only about closed items is left out when
  nothing here is closed.
- A line sent every turn is on an explicit always-on list.
- A test fails for a line with neither.
- Applies to the draft, repair, review and cue text. When their rungs are built: discovery lines go only
  when a discovery is offered. Lines about new things are harder to limit, because the model decides when
  to invent; settle that with E6.

## Building it

- **Lines at the nine scene entries, real triggers** (offline throwaway, 2026-11-30), for a command
  that names nothing: 1A 16, 1B 13, 1C 17, 2A 12, 2B 11, 2C, 3A, 3B and 3C 16. "Open the drawer." 10,
  "Take Michelle's phone." 11, "Sit on the bench beside Brandon." 11. Nothing is measured on a model.
- **Scene state alone does not trim two parts:** the holding line and the state-change part (people
  always have states) are sent at all nine entries unless the command narrows them.
- **Names that fail:** "truck", "laptop" and "transit card" are not recognised names in this story (the
  card is "Transit token"). Such a command is not narrowed unless it also names another thing; then
  the lines for the unrecognised thing can be lost. Story short names would reduce this.
- **Needs a dated contract note:** it ends the rule that nothing but the command text varies with the
  command ([request rulings](../outcome-prototype/contract.md#request-rulings)), and lets the new path
  match names in the command. It still never matches verbs or story words, and no outcome is decided by
  the command's words.
- **Queries** that read only world state (free place, change of hands, has a state to change) are
  `World` methods.
- **Estimate:** 80 to 150k Codex tokens, the top more likely with the state tests. **Place:** before TB
  (proposed).
