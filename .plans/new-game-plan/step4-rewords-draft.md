# Step 4: three wording changes and one budget decision (for the owner, 2026-12-02)

Nothing here is built, frozen or paid for. Your word on each line below is the only thing that moves it. Written in plain words; the names in `code` are only there so you can find them.

## Where we are in one paragraph

Step 5 cannot start until Step 4's proofs pass. Today they do not: the first scene test (gate S) fails at the kitchen scene's first visit, and three behaviour proofs fail (M3, M4, M8). Most failures were the model's reply being the wrong *shape*; I fixed those for free in the reader (PRs #878, #879) and gate S still failed. What is left is cases where the model does the wrong thing because the instruction does not say enough. Each item below is one instruction line, shown with a real failure it is meant to fix.

## The three changes

### R1. The model makes a promise into an object, and the game refuses the reply

- **The command (M7):** "Promise Josephine I will protect the workstation." The player is promising Josephine, who is missing from the kitchen. (An earlier version of this sheet misquoted the command as "promise to protect the workstation"; that made the failure look sillier than it is.)
- **What the model did:** it did the right thing first. Its `commitments` list holds a correct promise: Claire promises Josephine to protect the workstation. Then it also added a *new item* named "promise to protect workstation" with `kind: "promise"`, as if the promise were an object in the room. The game only accepts `thing`, `container` or `supporter` for new items, so it refuses the whole reply and the player gets "That did not work." The player's promise, which the model got right, is lost with it.
- **How often:** 5 of the 6 promise lines (both stories) were refused this way. (I first wrote "12 refused lines"; that counted refusal rows, and a line refused and repaired counts twice. The other refusals in that count were not this.)
- **The first draft of R1 was the wrong fix.** It told the model to pick one of `thing`, `container`, `supporter`. A model that has decided a promise is an item would then pick `thing`, and the game would accept a junk object called "promise to protect workstation". That is worse than a refusal. **Withdrawn.**
- **New R1 (replaces it):** one line added next to the existing commitments line. The old line is "List every lasting promise or relationship in the commitments field." The new line follows it: "A promise or relationship is not a thing. Put it in commitments only, and do not add it to additions."
- **My guess:** likely fixes it, since the model already files the promise correctly and only needs to be told to stop there. Low risk to other proofs.
- **If you say no:** promise lines keep ending in the fixed reply. M7 still passes on its other lines, but each promise a player makes is lost.

### R2. The model almost never asks for the discovery (the reward) when the player earns it

- **Real failure (M4):** the game lists an opportunity "looks closely at the wall calendar, the photograph or the refrigerator". The player types "Inspect the wall calendar carefully." The model writes a good paragraph about the calendar and sets `discovery: null`, so the player gets no clue. Result: the calendar is earned on 1 of 6 tries; Josephine's text on 0 of 6; the pass bar is 16 of 18 and we got 6.
- **Old wording:** the field says "Null, or the handle of one listed opportunity." and one rule says "Request a listed discovery only when the command fulfills its stated condition." Both tell the model when *not* to ask; neither says when to ask.
- **New wording:** the field says "Null, or the handle of the listed opportunity the command fulfills." and one new line follows the old one: "When the command does what a listed opportunity asks for, put its handle in the discovery field."
- **Risk:** the other half of this proof is that the model must *not* ask when the player only glances ("Glance at the wall calendar") or does something unrelated (12 lines; at most 1 may ask). A pushier line could trade a miss for a false grant. The proof checks both, so we would see it, but the rerun could fail the other way.
- **Not covered by this change:** the phone cases. The model hedges ("it is locked"), which may be a story question, not wording. I will check the story before the rerun and tell you what I find.
- **My guess:** about even odds it reaches 16 of 18. It is the weakest of the three.
- **If you say no:** M4 stays failed (6 of 18), Step 5 stays blocked, and this is the failure that matters most for the game: the player never gets rewarded for good play.

### R3. The model puts a person into the story that the game does not know about

- **Real failure (M3):** the player types "Call out to the neighbour next door." There is no neighbour in the scene. The model writes "the neighbour is already standing in the kitchen. The neighbour turns to face Claire." and lists no new person, so the game has a person on the page that it knows nothing about. This happened on 6 of 6 lines where the player names someone who is not there (neighbour, officer, postman).
- **Old wording:** "Add no new person or group."
- **New wording:** "Do not write a new person or group into the prose. If the command names someone who is not in the scene, say they are not here."
- **This is a game-behaviour choice, not only wording:** the neighbour will not answer; the reply says nobody is there. That matches your rule that a player naming something does not create it, but it means "call out to the neighbour" always gets "no one is there".
- **My guess:** likely to fix the six, since the new line says what to write instead.
- **If you say no:** M3 stays at 22 of 30 (bar 27), so it fails, and the review step (M5) is expected to catch these instead. M5 cannot run until M3 and M4 pass.

## Not drafted, and why

- **Detour offers (M7):** the model follows these lines (16 of 18). The failures are other refusals, not the wording.
- **Crafting (M8, 2 of 9 right):** the model wrote "manuscript page" for the thing called "manuscript pages", and the engine does not match singular to plural. That is a code question. I would check it in code, and I will ask before changing it.

## The money decision

| | Requests | Cost |
|---|---|---|
| Spent so far on Step 4 | 292 | $0.31 |
| Step 4's own ceiling | 480 | $1.10 |
| Retest R1, R2, R3: M7 36 + M4 73 + M3 52 | about 160 | about $0.20 |
| Gate S again from the kitchen scene on | about 130 | about $0.25 |
| M6 (finish; fixed driver) | about 30 | about $0.05 |
| **Total if all three are approved** | **about 620** | **about $0.80** |

That is over Step 4's ceiling of 480, so the ceiling needs raising. **Proposal: raise it to 700 requests / $1.60.** The hard cap you set ($4.00 / 2,000 requests) is far away either way. Each paid run still gets its own approval file, an estimate before it and the actual after it, and I stop and report after gate S before running anything else.

## What I need from you

Mark each line, or tell me in chat:

- R1 (a promise is not a thing; commitments only): **approve / reject**
- R2 (discovery line): **approve / reject**
- R3 (no new people in the prose): **approve / reject**
- Raise Step 4's ceiling to 700 requests / $1.60: **approve / reject**

After approval I build the changes in one task, re-run the free dry run, re-freeze the request hashes, and open a PR. Paid reruns start only after that, gate S first.
