# Draft and review instruction text

Part of [the new game plan](../new-game-plan.md).

2026-11-30: the draft lines the code sends are in `storygame/runtime/draft_request.py`, with the
[request rulings](../outcome-prototype/contract.md#request-rulings). The text below is the proposal.
**Not every line goes every turn:** see [send only the instructions a turn needs](instruction-trimming.md).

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
> When the command does what a listed opportunity asks for, put its handle in the discovery field.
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
